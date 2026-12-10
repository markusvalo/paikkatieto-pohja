"""Jäädytyksen lähde- ja kohdekansion vertailu (paikka.kopiot)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from paikka import kopiot

LAHDE = "arkisto/kiinteistot/2026-11-18_0309/"
KOHDE = "julkaisut/v0.1.0/kiinteistot/"
JUURI = Path(__file__).resolve().parents[1]


def listaus(polku: Path, etuliite: str, tiedostot: dict[str, int]) -> Path:
    """Kirjoita list-objects-v2-tyylinen tuloste."""
    sisalto = {"Contents": [{"Key": etuliite + n, "Size": k} for n, k in tiedostot.items()]} if tiedostot else {}
    polku.write_text(json.dumps(sisalto), encoding="utf-8")
    return polku


@pytest.fixture
def lahde(tmp_path: Path) -> Path:
    return listaus(tmp_path / "lahde.json", LAHDE, {"a.parquet": 10, "b.gpkg": 200, "c.txt": 3})


def test_keskenerainen_listaa_puuttuvat(lahde: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    kohde = listaus(tmp_path / "kohde.json", KOHDE, {"c.txt": 3})
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 0
    assert capsys.readouterr().out.split() == ["a.parquet", "b.gpkg"]


def test_tyhja_kohde_ja_tyhja_tuloste(lahde: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    kohde = tmp_path / "kohde.json"
    kohde.write_text("", encoding="utf-8")
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 0
    assert len(capsys.readouterr().out.split()) == 3


def test_eri_koko_on_ristiriita(lahde: Path, tmp_path: Path) -> None:
    kohde = listaus(tmp_path / "kohde.json", KOHDE, {"c.txt": 4})
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 2


def test_ylimaarainen_kohteessa_on_ristiriita(lahde: Path, tmp_path: Path) -> None:
    kohde = listaus(tmp_path / "kohde.json", KOHDE, {"vieras.parquet": 1})
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 2


def test_vaadi_taydellinen(lahde: Path, tmp_path: Path) -> None:
    osittain = listaus(tmp_path / "k1.json", KOHDE, {"c.txt": 3})
    valmis = listaus(tmp_path / "k2.json", KOHDE, {"a.parquet": 10, "b.gpkg": 200, "c.txt": 3})
    assert kopiot.main([str(lahde), str(osittain), LAHDE, KOHDE, "--vaadi-taydellinen"]) == 1
    assert kopiot.main([str(lahde), str(valmis), LAHDE, KOHDE, "--vaadi-taydellinen"]) == 0


def test_tyhja_lahde_on_virhe(tmp_path: Path) -> None:
    lahde = listaus(tmp_path / "l.json", LAHDE, {})
    kohde = listaus(tmp_path / "k.json", KOHDE, {})
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 2


def test_vaara_etuliite_on_virhe(lahde: Path, tmp_path: Path) -> None:
    kohde = listaus(tmp_path / "k.json", "julkaisut/v9.9.9/kiinteistot/", {"c.txt": 3})
    assert kopiot.main([str(lahde), str(kohde), LAHDE, KOHDE]) == 2


def test_moduulina(lahde: Path, tmp_path: Path) -> None:
    """Työnkulku ajaa vertailun kirjaston moduulina."""
    kohde = listaus(tmp_path / "kohde.json", KOHDE, {"c.txt": 3})
    r = subprocess.run(
        [sys.executable, "-m", "paikka.kopiot", str(lahde), str(kohde), LAHDE, KOHDE],
        cwd=JUURI,
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(JUURI / "src"), os.environ.get("PYTHONPATH", "")])},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["a.parquet", "b.gpkg"]
