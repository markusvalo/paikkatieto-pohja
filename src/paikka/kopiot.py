"""Vertaa jäädytyksen lähde- ja kohdekansiota bucketissa ennen ja jälkeen kopioinnin.

Syötteet ovat AWS CLI:n tulosteita::

    aws s3api list-objects-v2 --bucket B --prefix arkisto/<tuote>/<versio>/    > lahde.json
    aws s3api list-objects-v2 --bucket B --prefix julkaisut/<vX.Y.Z>/<tuote>/  > kohde.json

Tulostaa kohteesta puuttuvien tiedostojen nimet (suhteessa kansioon), yksi per rivi.
Keskeneräinen jäädytys voidaan siis täydentää kopioimalla vain puuttuvat tiedostot.
Jäädytettyä dataa ei koskaan korvata: jos kohteessa on tiedosto, jota lähteessä ei ole,
tai saman niminen tiedosto on eri kokoinen, skripti päättyy virheeseen (koodi 2).

``--vaadi-taydellinen``: päättyy virheeseen (koodi 1), jos jotain puuttuu (kopioinnin jälkeinen tarkistus).
``--tiivisteet``: vertaa kohdekansiosta ladattujen tiedostojen SHA-256-tiivisteitä julkaisu.json:n
versiokuvaukseen. Kokotarkistus säilyy halpana esisuodattimena; tiivisteet havaitsevat samankokoisen
väärän sisällön.

Vain vakiokirjasto. Aja:
``python -m paikka.kopiot lahde.json kohde.json <lahde-etuliite> <kohde-etuliite>``
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def lue_listaus(polku: Path, etuliite: str) -> dict[str, int]:
    """Lue ``list-objects-v2``-tuloste muotoon {suhteellinen nimi: koko tavuina}.

    Tyhjä tiedosto tai tuloste ilman ``Contents``-kenttää tarkoittaa tyhjää kansiota.

    Raises:
        ValueError: Jos objekti ei ole annetun etuliitteen alla.
    """
    teksti = polku.read_text(encoding="utf-8").strip()
    if not teksti:
        return {}
    objektit = json.loads(teksti).get("Contents") or []
    tulos = {}
    for o in objektit:
        avain = o["Key"]
        if not avain.startswith(etuliite):
            raise ValueError(f"Objekti {avain} ei ole etuliitteen {etuliite} alla.")
        tulos[avain[len(etuliite) :]] = int(o["Size"])
    return tulos


def vertaa(lahde: dict[str, int], kohde: dict[str, int]) -> tuple[list[str], list[str]]:
    """Palauta (puuttuvat, ristiriidat).

    Puuttuvat ovat lähteen tiedostoja, joita kohteessa ei ole. Ristiriitoja ovat kohteen tiedostot,
    joita lähteessä ei ole, ja eri kokoiset samannimiset tiedostot.
    """
    puuttuvat = sorted(set(lahde) - set(kohde))
    ristiriidat = sorted(f"{n}: ei lähteessä" for n in set(kohde) - set(lahde))
    ristiriidat += sorted(
        f"{n}: koko {kohde[n]} ≠ lähteen {lahde[n]}" for n in set(lahde) & set(kohde) if lahde[n] != kohde[n]
    )
    return puuttuvat, ristiriidat


def sha256_tiedosto(polku: Path) -> str:
    """Tiedoston SHA-256 paloissa."""
    tiiviste = hashlib.sha256()
    with polku.open("rb") as f:
        for pala in iter(lambda: f.read(1 << 20), b""):
            tiiviste.update(pala)
    return tiiviste.hexdigest()


def lue_odotetut_tiivisteet(polku: Path, tuote: str) -> dict[str, str | None]:
    """Lue julkaisu.json:sta tuotteen tiedostojen odotetut SHA-256-tiivisteet.

    Raises:
        ValueError: Jos tuotetta ei löydy julkaisusta.
    """
    julkaisu = json.loads(polku.read_text(encoding="utf-8"))
    for kuvaus in julkaisu.get("tuotteet", []):
        if kuvaus.get("tuote") == tuote:
            return {t["tiedosto"]: t.get("sha256") for t in kuvaus.get("tiedostot", [])}
    raise ValueError(f"Tuotetta {tuote} ei löydy julkaisusta.")


def tarkista_tiivisteet(kohdekansio: Path, odotetut: dict[str, str | None]) -> list[str]:
    """Palauta SHA-256-poikkeamat ladatusta kohdekansiosta odotettuihin tiivisteisiin."""
    ristiriidat = []
    for nimi, odotettu in sorted(odotetut.items()):
        polku = kohdekansio / nimi
        if not polku.is_file():
            ristiriidat.append(f"{nimi}: puuttuu kohteesta")
        elif not odotettu:
            ristiriidat.append(f"{nimi}: tiiviste puuttuu versiokuvauksesta")
        elif (todellinen := sha256_tiedosto(polku)) != odotettu:
            ristiriidat.append(f"{nimi}: SHA-256 {todellinen} ≠ {odotettu}")
    return ristiriidat


def main(argv: list[str] | None = None) -> int:
    """Komentorivi."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("lahde", type=Path)
    p.add_argument("kohde", type=Path)
    p.add_argument("lahde_etuliite")
    p.add_argument("kohde_etuliite")
    p.add_argument("--vaadi-taydellinen", action="store_true")
    p.add_argument("--tiivisteet", type=Path, help="julkaisu.json, jonka SHA-256-tiivisteet tarkistetaan")
    p.add_argument("--tuote", help="tuote, jonka tiivisteet tarkistetaan")
    p.add_argument("--kohdekansio", type=Path, help="ladattu kohdekansio, josta tiivisteet lasketaan")
    a = p.parse_args(argv)
    try:
        lahde = lue_listaus(a.lahde, a.lahde_etuliite)
        kohde = lue_listaus(a.kohde, a.kohde_etuliite)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"::error::Listausta ei voi lukea: {e}", file=sys.stderr)
        return 2
    if not lahde:
        print(f"::error::Lähdekansio {a.lahde_etuliite} on tyhjä.", file=sys.stderr)
        return 2
    puuttuvat, ristiriidat = vertaa(lahde, kohde)
    if ristiriidat:
        for r in ristiriidat:
            print(f"::error::{a.kohde_etuliite}{r}", file=sys.stderr)
        print("::error::Kohde ei vastaa lähdettä. Jäädytettyä dataa ei korvata – selvitä käsin.", file=sys.stderr)
        return 2
    if a.vaadi_taydellinen and puuttuvat:
        print(f"::error::Kohteesta puuttuu {len(puuttuvat)} tiedostoa: {', '.join(puuttuvat)}", file=sys.stderr)
        return 1
    if a.tiivisteet:
        if not a.tuote or not a.kohdekansio:
            print("::error::--tiivisteet vaatii --tuote ja --kohdekansio.", file=sys.stderr)
            return 2
        try:
            odotetut = lue_odotetut_tiivisteet(a.tiivisteet, a.tuote)
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            print(f"::error::Tiivisteitä ei voi lukea: {e}", file=sys.stderr)
            return 2
        if not odotetut:
            print(f"::error::Tuotteelle {a.tuote} ei löytynyt tiivisteitä.", file=sys.stderr)
            return 2
        tiiviste_ristiriidat = tarkista_tiivisteet(a.kohdekansio, odotetut)
        if tiiviste_ristiriidat:
            for r in tiiviste_ristiriidat:
                print(f"::error::{r}", file=sys.stderr)
            print("::error::Kohteen sisältö ei vastaa versiokuvausta.", file=sys.stderr)
            return 2
    for n in puuttuvat:
        print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
