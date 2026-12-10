"""Releasen datan jäädytys: suunnittele kopiot arkistosta pysyvään ``julkaisut/<versio>/``-kansioon.

Muuttumatonta tuotetta ei kopioida uudelleen: jos tuotteen tiedostojen tiivisteet (paitsi kokonaisen
GeoPackagen) ovat samat kuin edellisessä jäädytetyssä releasessa, ``julkaisu.json`` viittaa sen kopioon
(``polku``). Tuotteen data on aina ``julkaisu.json``:n polussa, ei välttämättä ``julkaisut/<versio>/<tuote>/``:ssä.

Jos tuotteen uusin arkistoversio on jo vanhentunut, työnkulku kopioi saman version ``<tuote>/uusin/``-kansiosta
(varalähde) ja tarkistaa sen jälkeen, ettei uusi vienti ehtinyt vaihtaa versiota kesken kopioinnin.

Lukee bucketista ladatut versioluettelot ``<luettelokansio>/<tuote>/versiot.json`` ja valitsee
jokaisesta tuotteesta uusimman version. Tulos:

    suunnitelma.json   kopioitavat polut ja julkaisun kuvaus (työnkulku tekee kopiot)
    julkaisu.json      bucketiin tallennettava kuvaus: julkaisut/<versio>/julkaisu.json
    julkaisu.md        GitHub Releasen kuvaukseen lisättävä taulukko

Ei geopandas-riippuvuutta, joten moduuli toimii työnkulussa kevyellä asennuksella (ks. ``paikka.rakenne``).

Aja: ``python -m paikka.jaadytys <versio> <luettelokansio> <tuloskansio> --bucket <bucket>``
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from paikka.rakenne import AIKAVYOHYKE, ARKISTO, JULKAISUT

VERSIOMUOTO = re.compile(r"^v\d+\.\d+\.\d+$")


def lue_luettelot(kansio: Path) -> dict[str, list[dict]]:
    """Lue ylimmän tason ``<tuote>/versiot.json``-tiedostot (ei arkisto/ eikä julkaisut/)."""
    luettelot = {}
    for polku in sorted(kansio.glob("*/versiot.json")):
        tuote = polku.parent.name
        if tuote in (ARKISTO, JULKAISUT):
            continue
        luettelot[tuote] = json.loads(polku.read_text(encoding="utf-8"))
    return luettelot


def _avain(versio: str) -> tuple[int, ...]:
    return tuple(int(x) for x in versio[1:].split("."))


def lue_edellinen_julkaisu(kansio: Path, versio: str) -> dict | None:
    """Edellinen jäädytetty release: suurin ``<kansio>/julkaisut/<vX.Y.Z>/julkaisu.json`` ennen versiota."""
    ehdokkaat = [
        p
        for p in (kansio / JULKAISUT).glob("*/julkaisu.json")
        if VERSIOMUOTO.match(p.parent.name) and _avain(p.parent.name) < _avain(versio)
    ]
    if not ehdokkaat:
        return None
    uusin = max(ehdokkaat, key=lambda p: _avain(p.parent.name))
    return json.loads(uusin.read_text(encoding="utf-8"))


def sama_sisalto(uudet: list[dict], vanhat: list[dict]) -> bool:
    """Samat tiedostot ja tiivisteet, kokonaista GeoPackagea lukuun ottamatta (sen tavut muuttuvat joka ajossa)."""

    def tiivisteet(kuvaukset: list[dict]) -> dict[str, str | None]:
        return {t["tiedosto"]: t.get("sha256") for t in kuvaukset if not t["tiedosto"].endswith(".gpkg")}

    a, b = tiivisteet(uudet), tiivisteet(vanhat)
    return bool(a) and None not in a.values() and a == b


def suunnitelma(
    versio: str, luettelot: dict[str, list[dict]], hetki: datetime | None = None, edellinen: dict | None = None
) -> dict:
    """Muodosta jäädytyssuunnitelma.

    Args:
        edellinen: edellisen jäädytetyn releasen ``julkaisu.json``. Sen kanssa samasisältöiset tuotteet viittaavat
            sen kopioon eikä niitä kopioida (``kopioi`` False, ``polku`` edellisen kopio).

    Raises:
        ValueError: Jos versio ei ole muotoa vX.Y.Z, tuotteita ei ole tai tuotteella ei ole versioita.
    """
    if not VERSIOMUOTO.match(versio):
        raise ValueError(f"Releasen versio '{versio}' ei ole muotoa vX.Y.Z.")
    if not luettelot:
        raise ValueError("Bucketista ei löytynyt yhtään tuotteen versioluetteloa – mitään ei voi jäädyttää.")
    aiemmat = {t["tuote"]: t for t in (edellinen or {}).get("tuotteet", [])}
    tuotteet = []
    for tuote, versiot in sorted(luettelot.items()):
        if not versiot:
            raise ValueError(f"Tuotteella {tuote} ei ole julkaistuja versioita.")
        uusin = versiot[0]
        aiempi = aiemmat.get(tuote)
        if aiempi and sama_sisalto(uusin.get("tiedostot", []), aiempi.get("tiedostot", [])):
            tuotteet.append(
                {
                    **aiempi,
                    "polku": aiempi.get("polku") or aiempi["kohde"],
                    "kopioi": False,
                    "viittaus": aiempi.get("viittaus") or edellinen["versio"],
                }
            )
            continue
        kohde = f"{JULKAISUT}/{versio}/{tuote}/"
        tuotteet.append(
            {
                "tuote": tuote,
                "dataversio": uusin["versio"],
                "lahde": uusin.get("polku") or f"{ARKISTO}/{tuote}/{uusin['versio']}/",
                # Arkistoversio voi olla jo vanhentunut (harvoin ajetut tuotteet). Uusin/ on sama versio,
                # koska vienti synkronoi sen --delete-valinnalla ja päivittää versiot.json:n samalla.
                "varalahde": f"{tuote}/uusin/",
                "kohde": kohde,
                "polku": kohde,
                "kopioi": True,
                "dataversio_julkaistu": uusin.get("julkaistu"),
                "tasot": [
                    {"taso": t["taso"], "kohteita": t["kohteita"]} for t in uusin.get("tiedostot", []) if "taso" in t
                ],
                "tiedostot": [
                    {"tiedosto": t["tiedosto"], "sha256": t.get("sha256")} for t in uusin.get("tiedostot", [])
                ],
            }
        )
    return {
        "versio": versio,
        "jaadytetty": (hetki or datetime.now(AIKAVYOHYKE)).isoformat(timespec="seconds"),
        "tuotteet": tuotteet,
    }


def markdown(s: dict, bucket: str) -> str:
    """Releasen kuvaukseen liitettävä datan jäädytyksen kuvaus."""
    rivit = [
        "## Jäädytetty data",
        "",
        f"Jäädytetty pysyvästi bucketiin {s['jaadytetty'][:16].replace('T', ' ')}. QGIS: "
        f"`/vsis3/{bucket}/<polku><taso>.parquet` (polku Data-sarakkeesta tai `julkaisu.json`:sta)",
        "",
        "| Tuote | Dataversio | Tasot (kohteita) | Data |",
        "|---|---|---|---|",
    ]
    for t in s["tuotteet"]:
        tasot = ", ".join(f"`{x['taso']}` {x['kohteita']:,}".replace(",", " ") for x in t["tasot"])
        data = "kopioitu" if t.get("kopioi", True) else f"sama kuin {t['viittaus']}: `{t['polku']}`"
        rivit.append(f"| `{t['tuote']}` | `{t['dataversio']}` | {tasot} | {data} |")
    rivit += ["", "Muuttumattomat tuotteet viittaavat aiemman releasen kopioon (`julkaisu.json`: `polku`)."]
    return "\n".join(rivit) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Komentorivi."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("versio")
    p.add_argument("luettelot", type=Path)
    p.add_argument("tulos", type=Path)
    p.add_argument("--bucket", required=True, help="Bucketin nimi (vain kuvauksen QGIS-polkuun)")
    a = p.parse_args(argv)
    try:
        s = suunnitelma(a.versio, lue_luettelot(a.luettelot), edellinen=lue_edellinen_julkaisu(a.luettelot, a.versio))
    except ValueError as e:
        print(f"::error::{e}", file=sys.stderr)
        return 1
    a.tulos.mkdir(parents=True, exist_ok=True)
    kirjoita = {"suunnitelma.json": s, "julkaisu.json": s}
    for nimi, sisalto in kirjoita.items():
        (a.tulos / nimi).write_text(json.dumps(sisalto, ensure_ascii=False, indent=2), encoding="utf-8")
    (a.tulos / "julkaisu.md").write_text(markdown(s, a.bucket), encoding="utf-8")
    for t in (t for t in s["tuotteet"] if t["kopioi"]):
        print(f"{t['lahde']}\t{t['kohde']}\t{t['varalahde']}\t{t['dataversio']}")  # työnkulku lukee kopioparit
    return 0


if __name__ == "__main__":
    sys.exit(main())
