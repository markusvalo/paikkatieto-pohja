"""Tarkista bucketin (esim. Cloudflare R2) elinkaarisäännöt julkaisurakennetta vasten.

Odotus (ks. ``paikka.julkaisu`` ja ADR 0006):
    * Käytössä on sääntö, joka poistaa etuliitteen ``arkisto/`` objektit
      projektin säilytysajan (``sailytys_paivaa`` julkaisun asetuksissa) jälkeen.
    * Mikään poistava sääntö ei osu tuotteiden kansioihin ``<tuote>/uusin/`` tai
      tiedostoihin ``<tuote>/versiot.json`` eikä jäädytettyihin releaseihin ``julkaisut/``.
    * Keskeneräisten moniosaisten latausten keskeytyssäännöt (myös tyhjällä etuliitteellä)
      ovat sallittuja, koska ne eivät poista valmiita objekteja.

Syötteet ovat AWS CLI:n JSON-tulosteita:
    aws s3api get-bucket-lifecycle-configuration --bucket B   > elinkaari.json
    aws s3api list-objects-v2 --bucket B --query "Contents[?ends_with(Key, '/versiot.json')].Key" > luettelot.json

Tuotteet tunnistetaan ylimmän tason versioluetteloista ``<tuote>/versiot.json`` (syvemmät eivät ole tuotteita).

Aja: ``python -m paikka.elinkaari elinkaari.json luettelot.json [--asetukset config/julkaisu.yaml]``
(paluukoodi 1 = virheitä).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paikka.rakenne import ARKISTO, ASETUKSET, JULKAISUT, KATALOGI, SAILYTYS_PAIVAA, lue_asetukset, lue_sailytys


@dataclass(frozen=True)
class Havainto:
    """Tarkistuksen tulos."""

    vakavuus: str  # "virhe" | "varoitus" | "ok"
    viesti: str


def _etuliite(saanto: dict[str, Any]) -> str:
    suodatin = saanto.get("Filter") or {}
    if "Prefix" in suodatin:
        return suodatin["Prefix"] or ""
    if "And" in suodatin:
        return suodatin["And"].get("Prefix", "") or ""
    return saanto.get("Prefix", "") or ""  # vanha S3-muoto


def _poistaa(saanto: dict[str, Any]) -> bool:
    return saanto.get("Status", "Enabled") == "Enabled" and bool(saanto.get("Expiration"))


def suojatut_avaimet(luettelot: list[str] | None) -> list[str]:
    """Avaimet, joita mikään sääntö ei saa poistaa: <tuote>/uusin/, <tuote>/versiot.json ja katalogi.json.

    Args:
        luettelot: bucketin versiot.json-avaimet; tuote on vain ylimmän tason <tuote>/versiot.json.
    """
    tuotteet = sorted({k.split("/")[0] for k in luettelot or [] if k.count("/") == 1 and k.endswith("/versiot.json")})
    tuoteavaimet = [a for t in tuotteet if t not in (ARKISTO, JULKAISUT) for a in (f"{t}/uusin/", f"{t}/versiot.json")]
    # Katalogi ja jäädytetyt releaset ovat aina suojattuja, vaikka niitä ei olisi vielä bucketissa.
    return [*tuoteavaimet, KATALOGI, f"{JULKAISUT}/"]


def tarkista(
    elinkaari: dict[str, Any] | None, luettelot: list[str] | None, sailytys_paivaa: int = SAILYTYS_PAIVAA
) -> list[Havainto]:
    """Vertaa elinkaarisääntöjä odotettuun rakenteeseen ja projektin säilytysaikaan."""
    saannot = (elinkaari or {}).get("Rules", [])
    havainnot: list[Havainto] = []
    suojatut = suojatut_avaimet(luettelot)
    if suojatut == [KATALOGI, f"{JULKAISUT}/"]:
        havainnot.append(
            Havainto("varoitus", "Bucketissa ei ole vielä tuotekansioita – suojattuja avaimia ei voitu tarkistaa.")
        )

    arkistosaannot = [s for s in saannot if _poistaa(s) and _etuliite(s) == f"{ARKISTO}/"]
    if not arkistosaannot:
        havainnot.append(
            Havainto(
                "virhe",
                f"Arkistoversioita ei vanheneta: lisää sääntö, etuliite '{ARKISTO}/', poisto {sailytys_paivaa} pv.",
            )
        )
    for s in arkistosaannot:
        paivat = (s.get("Expiration") or {}).get("Days")
        if paivat != sailytys_paivaa:
            havainnot.append(
                Havainto(
                    "virhe",
                    f"Säännön '{s.get('ID', '?')}' säilytysaika on {paivat or 'päivämäärä'}, "
                    f"asetuksissa {sailytys_paivaa} pv "
                    "(sailytys_paivaa). Versioluettelo ei vastaa arkistoa.",
                )
            )
        else:
            havainnot.append(Havainto("ok", f"'{ARKISTO}/' vanhenee {paivat} päivässä (sääntö '{s.get('ID', '?')}')."))

    for s in saannot:
        if not _poistaa(s):
            continue
        etuliite = _etuliite(s)
        osumat = [a for a in suojatut if a.startswith(etuliite)]
        if etuliite.startswith(f"{JULKAISUT}/") and f"{JULKAISUT}/" not in osumat:
            osumat.append(f"{etuliite} (jäädytetty release)")
        if osumat:
            havainnot.append(
                Havainto(
                    "virhe",
                    f"Sääntö '{s.get('ID', '?')}' (etuliite '{etuliite or '(tyhjä – koko bucket)'}') "
                    f"poistaisi: {', '.join(osumat)}",
                )
            )
        elif not etuliite.startswith(f"{ARKISTO}/"):
            havainnot.append(
                Havainto(
                    "varoitus", f"Poistava sääntö '{s.get('ID', '?')}' etuliitteellä '{etuliite}' – onko vielä tarpeen?"
                )
            )
    return havainnot


def main(argv: list[str] | None = None) -> int:
    """Komentorivi: tulosta havainnot Markdownina, paluukoodi 1 jos virheitä."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("elinkaari", type=Path)
    p.add_argument("luettelot", type=Path)
    p.add_argument("--asetukset", type=Path, default=ASETUKSET, help=f"Julkaisun asetukset (oletus: {ASETUKSET})")
    a = p.parse_args(argv)
    sailytys = lue_sailytys(lue_asetukset(a.asetukset))

    def lue(polku: Path) -> Any:
        teksti = polku.read_text(encoding="utf-8").strip() if polku.exists() else ""
        return json.loads(teksti) if teksti and teksti != "null" else None

    havainnot = tarkista(lue(a.elinkaari), lue(a.luettelot), sailytys)
    merkit = {"virhe": "❌", "varoitus": "⚠️", "ok": "✅"}
    print("### Bucketin elinkaarisäännöt\n")
    for h in havainnot:
        print(f"- {merkit[h.vakavuus]} {h.viesti}")
    return 1 if any(h.vakavuus == "virhe" for h in havainnot) else 0


if __name__ == "__main__":
    sys.exit(main())
