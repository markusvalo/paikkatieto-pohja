"""Vertaa jäädytyksen lähde- ja kohdekansiota bucketissa ennen ja jälkeen kopioinnin.

Syötteet ovat AWS CLI:n tulosteita::

    aws s3api list-objects-v2 --bucket B --prefix arkisto/<tuote>/<versio>/    > lahde.json
    aws s3api list-objects-v2 --bucket B --prefix julkaisut/<vX.Y.Z>/<tuote>/  > kohde.json

Tulostaa kohteesta puuttuvien tiedostojen nimet (suhteessa kansioon), yksi per rivi.
Keskeneräinen jäädytys voidaan siis täydentää kopioimalla vain puuttuvat tiedostot.
Jäädytettyä dataa ei koskaan korvata: jos kohteessa on tiedosto, jota lähteessä ei ole,
tai saman niminen tiedosto on eri kokoinen, skripti päättyy virheeseen (koodi 2).

``--vaadi-taydellinen``: päättyy virheeseen (koodi 1), jos jotain puuttuu (kopioinnin jälkeinen tarkistus).

Vain vakiokirjasto. Aja:
``python -m paikka.kopiot lahde.json kohde.json <lahde-etuliite> <kohde-etuliite>``
"""

from __future__ import annotations

import argparse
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


def main(argv: list[str] | None = None) -> int:
    """Komentorivi."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("lahde", type=Path)
    p.add_argument("kohde", type=Path)
    p.add_argument("lahde_etuliite")
    p.add_argument("kohde_etuliite")
    p.add_argument("--vaadi-taydellinen", action="store_true")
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
    for n in puuttuvat:
        print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
