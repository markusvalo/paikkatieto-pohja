"""Esimerkkiputki: käynnistyy moduulina repon juuresta, ja sen tuote vastaa julkaisun asetuksia (ei verkkoa)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from paikka.rakenne import lue_asetukset

JUURI = Path(__file__).resolve().parents[1]


def test_esimerkki_tuotiavissa_moduulina() -> None:
    ymparisto = {**os.environ, "PYTHONPATH": os.pathsep.join([str(JUURI / "src"), os.environ.get("PYTHONPATH", "")])}
    tulos = subprocess.run(
        [sys.executable, "-c", "import putket.esimerkki_helsinki as e; assert callable(e.aja)"],
        cwd=JUURI,
        env=ymparisto,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tulos.returncode == 0, tulos.stderr


def test_esimerkin_tuote_on_asetuksissa() -> None:
    asetukset = lue_asetukset(JUURI / "config" / "julkaisu.yaml")
    koodi = (JUURI / "putket" / "esimerkki_helsinki.py").read_text(encoding="utf-8")
    for tuote in asetukset["tuotteet"]:
        assert f'"{asetukset["etuliite"]}_{tuote}.gpkg"' in koodi
