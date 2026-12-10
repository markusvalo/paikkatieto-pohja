"""Releasen datan jäädytyksen testit."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from paikka import jaadytys

VERSIO = {
    "versio": "2026-11-18_0214",
    "polku": "arkisto/kiinteistot/2026-11-18_0214/",
    "julkaistu": "2026-11-18T02:14:00+02:00",
    "tiedostot": [
        {"tiedosto": "kiinteistot_alue.parquet", "taso": "kiinteistot_alue", "kohteita": 35280, "sha256": "a" * 64},
        {"tiedosto": "x_kiinteistot.gpkg", "sha256": "b" * 64},
    ],
}


@pytest.fixture
def luettelokansio(tmp_path: Path) -> Path:
    for tuote, versiot in {
        "kiinteistot": [VERSIO, {"versio": "2026-11-11_0517"}],
        "arkisto": [],
        "julkaisut": [],
    }.items():
        (tmp_path / tuote).mkdir()
        (tmp_path / tuote / "versiot.json").write_text(json.dumps(versiot), encoding="utf-8")
    return tmp_path


def test_suunnitelma_valitsee_uusimman(luettelokansio: Path) -> None:
    s = jaadytys.suunnitelma("v0.1.0", jaadytys.lue_luettelot(luettelokansio), datetime(2026, 11, 18, 3, 0))
    assert [t["tuote"] for t in s["tuotteet"]] == ["kiinteistot"]  # arkisto/ ja julkaisut/ ohitetaan
    t = s["tuotteet"][0]
    assert t["dataversio"] == "2026-11-18_0214"
    assert t["lahde"] == "arkisto/kiinteistot/2026-11-18_0214/"
    assert t["varalahde"] == "kiinteistot/uusin/"
    assert t["kohde"] == "julkaisut/v0.1.0/kiinteistot/"
    assert t["tasot"] == [{"taso": "kiinteistot_alue", "kohteita": 35280}]


@pytest.mark.parametrize("versio", ["0.1.0", "v0.1", "v0.1.0-rc1", "latest"])
def test_versiomuoto(versio: str, luettelokansio: Path) -> None:
    with pytest.raises(ValueError, match=r"vX\.Y\.Z"):
        jaadytys.suunnitelma(versio, jaadytys.lue_luettelot(luettelokansio))


def test_ei_tuotteita(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="yhtään"):
        jaadytys.suunnitelma("v0.1.0", jaadytys.lue_luettelot(tmp_path))


def test_markdown_suomalainen_lukumuoto(luettelokansio: Path) -> None:
    s = jaadytys.suunnitelma("v0.1.0", jaadytys.lue_luettelot(luettelokansio), datetime(2026, 11, 18, 3, 0))
    md = jaadytys.markdown(s, "bucket")
    assert "`kiinteistot_alue` 35 280" in md
    assert "/vsis3/bucket/<polku>" in md and "| kopioitu |" in md


def test_main(luettelokansio: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert jaadytys.main(["v0.1.0", str(luettelokansio), str(tmp_path / "ulos"), "--bucket", "bucket"]) == 0
    assert capsys.readouterr().out.strip() == (
        "arkisto/kiinteistot/2026-11-18_0214/\tjulkaisut/v0.1.0/kiinteistot/\tkiinteistot/uusin/\t2026-11-18_0214"
    )
    assert {p.name for p in (tmp_path / "ulos").iterdir()} == {"suunnitelma.json", "julkaisu.json", "julkaisu.md"}
    assert jaadytys.main(["huono", str(luettelokansio), str(tmp_path / "ulos"), "--bucket", "bucket"]) == 1


def _julkaisu(kansio: Path, versio: str, sisalto: dict) -> None:
    polku = kansio / "julkaisut" / versio / "julkaisu.json"
    polku.parent.mkdir(parents=True)
    polku.write_text(json.dumps(sisalto), encoding="utf-8")


def test_muuttumaton_tuote_viittaa_edelliseen(luettelokansio: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Samasisältöistä tuotetta ei kopioida, vaan julkaisu.json viittaa edellisen releasen kopioon."""
    vanha = jaadytys.suunnitelma("v0.9.0", jaadytys.lue_luettelot(luettelokansio))
    # Vanha muoto (ennen viittauksia): ei polkua; GeoPackagen tiiviste eri, se ei ratkaise.
    for t in vanha["tuotteet"]:
        t.pop("polku"), t.pop("kopioi")
        t["tiedostot"][1]["sha256"] = "c" * 64
    _julkaisu(luettelokansio, "v0.9.0", vanha)
    _julkaisu(luettelokansio, "v0.10.0", {**vanha, "versio": "v0.10.0", "tuotteet": []})  # ilman tuotetta
    _julkaisu(luettelokansio, "v0.11.0", {"versio": "v0.11.0", "tuotteet": []})  # uudempi kuin jäädytettävä
    edellinen = jaadytys.lue_edellinen_julkaisu(luettelokansio, "v0.10.1")
    assert edellinen["versio"] == "v0.10.0"  # semver-järjestys, ei merkkijono
    edellinen = jaadytys.lue_edellinen_julkaisu(luettelokansio, "v0.9.1")
    s = jaadytys.suunnitelma("v0.9.1", jaadytys.lue_luettelot(luettelokansio), edellinen=edellinen)
    t = s["tuotteet"][0]
    assert (t["kopioi"], t["polku"], t["viittaus"]) == (False, "julkaisut/v0.9.0/kiinteistot/", "v0.9.0")
    # Ketju litistyy: seuraava release viittaa suoraan alkuperäiseen kopioon
    s2 = jaadytys.suunnitelma("v0.9.2", jaadytys.lue_luettelot(luettelokansio), edellinen=s)
    assert (s2["tuotteet"][0]["polku"], s2["tuotteet"][0]["viittaus"]) == ("julkaisut/v0.9.0/kiinteistot/", "v0.9.0")
    assert "sama kuin v0.9.0" in jaadytys.markdown(s, "bucket")


def test_muuttunut_tuote_kopioidaan(luettelokansio: Path) -> None:
    vanha = jaadytys.suunnitelma("v0.9.0", jaadytys.lue_luettelot(luettelokansio))
    vanha["tuotteet"][0]["tiedostot"][0]["sha256"] = "d" * 64  # taso muuttui
    s = jaadytys.suunnitelma("v0.9.1", jaadytys.lue_luettelot(luettelokansio), edellinen=vanha)
    assert (s["tuotteet"][0]["kopioi"], s["tuotteet"][0]["polku"]) == (True, "julkaisut/v0.9.1/kiinteistot/")


def test_main_ei_tulosta_viittauksia(luettelokansio: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _julkaisu(luettelokansio, "v0.1.0", jaadytys.suunnitelma("v0.1.0", jaadytys.lue_luettelot(luettelokansio)))
    assert jaadytys.main(["v0.2.0", str(luettelokansio), str(tmp_path / "ulos"), "--bucket", "bucket"]) == 0
    assert capsys.readouterr().out == ""  # ei kopioitavaa
    julkaisu = json.loads((tmp_path / "ulos" / "julkaisu.json").read_text(encoding="utf-8"))
    assert julkaisu["tuotteet"][0]["polku"] == "julkaisut/v0.1.0/kiinteistot/"
