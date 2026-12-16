"""Pilvijulkaisun valmistelun testit (paikka.julkaisu, ei verkkoa)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Point, box

from paikka import julkaisu, lahteet
from paikka.rakenne import SAILYTYS_PAIVAA

X0, Y0 = 25_490_000.0, 6_675_000.0
ETULIITE = "x"
REKISTERI_YAML = """
lahteet:
  mml_palstat:
    nimi: Palstat
    tyyppi: ogc_api_features
    url: https://example.invalid/features
    epsg: 3067
    lisenssi: CC BY 4.0
    attribuutio: Sisältää Maanmittauslaitoksen aineistoa
  esim_wms_a:
    nimi: WMS A
    tyyppi: wms
    url: https://example.invalid/wms
    epsg: 3879
    lisenssi: CC BY 4.0
    attribuutio: Esimerkkikunta A
  esim_wms_b:
    nimi: WMS B
    tyyppi: wms
    url: https://example.invalid/wms
    epsg: 3879
    lisenssi: CC BY 4.0
    attribuutio: Esimerkkikunta B
"""


@pytest.fixture
def projekti(tmp_path: Path) -> Path:
    """Projektin asetukset, tyylit, tasoluettelo ja lähderekisteri väliaikaisessa hakemistossa."""
    juuri = tmp_path / "projekti"
    (juuri / "config").mkdir(parents=True)
    (juuri / "qgis" / "tyylit").mkdir(parents=True)
    (juuri / "config" / "julkaisu.yaml").write_text(
        "etuliite: x\nsailytys_paivaa: 14\notsikko: Testi\nprojektin_epsg: 3879\n"
        "tuotteet:\n  kiinteistot:\n    nimi: Kiinteistöjako\n    lahteet: [mml_palstat]\n",
        encoding="utf-8",
    )
    (juuri / "config" / "lahteet.yaml").write_text(REKISTERI_YAML, encoding="utf-8")
    for taso in ("kiinteistot_alue", "kiinteistot_piste"):
        (juuri / "qgis" / "tyylit" / f"{taso}.qml").write_text(f"<qgis>{taso}</qgis>", encoding="utf-8")
    (juuri / "qgis" / "tasot.json").write_text(
        json.dumps({"tasot": [{"nimi": "Korttelit", "url": "/vsis3/bucket/aluejaot/uusin/korttelit.parquet"}]}),
        encoding="utf-8",
    )
    return juuri


def _valmistele(gpkg: Path, kohde: Path, versio: str, edellinen: Path | None = None, tyylit: Path | None = None):
    return julkaisu.valmistele_tuote(gpkg, kohde, versio, edellinen, tyylit, etuliite=ETULIITE)


def _argv(projekti: Path, *argv: str) -> list[str]:
    asetukset = ("--asetukset", "--tyylit", "--tasot", "--rekisteri")
    polut = ("config/julkaisu.yaml", "qgis/tyylit", "qgis/tasot.json", "config/lahteet.yaml")
    return [*argv, *(x for a, p in zip(asetukset, polut, strict=True) for x in (a, str(projekti / p)))]


@pytest.fixture
def tuotekansio(tmp_path: Path) -> Path:
    kansio = tmp_path / "artefakti"
    kansio.mkdir()
    gpkg = kansio / "x_kiinteistot.gpkg"
    gpd.GeoDataFrame(
        {"kiinteistotunnus": ["04940100050012"]}, geometry=[box(X0, Y0, X0 + 10, Y0 + 10)], crs=3879
    ).to_file(gpkg, layer="kiinteistot_alue")
    gpd.GeoDataFrame(
        {"kiinteistotunnus": ["04940100050012"], "osoite": ["Ääkköstie 1"]}, geometry=[Point(X0 + 5, Y0 + 5)], crs=3879
    ).to_file(gpkg, layer="kiinteistot_piste")
    (kansio / "x_kiinteistot.txt").write_text("Sisältää MML:n aineistoa", encoding="utf-8")
    (kansio / "x_kiinteistot_tyhjennetyt_arvot.csv").write_text("taso;sarake\n", encoding="utf-8-sig")
    (kansio / "muu.txt").write_text("ei kuulu tuotteeseen", encoding="utf-8")
    return kansio


def test_versiotunnus_suomen_ajassa() -> None:
    # 22.27 UTC 17.11. on Suomessa jo 18.11. klo 00.27
    assert julkaisu.versiotunnus(datetime(2026, 11, 17, 22, 27, tzinfo=UTC)) == "2026-11-18_0027"


def test_valmistele_tuote(tuotekansio: Path, projekti: Path, tmp_path: Path) -> None:
    kohde, tyylit = tmp_path / "dist", projekti / "qgis" / "tyylit"
    uusi = _valmistele(tuotekansio / "x_kiinteistot.gpkg", kohde, "2026-11-18_0027", tyylit=tyylit)
    versiokansio = kohde / "kiinteistot" / "2026-11-18_0027"
    nimet = sorted(p.name for p in versiokansio.iterdir())
    assert nimet == [
        "kiinteistot_alue.parquet",
        "kiinteistot_alue.qml",
        "kiinteistot_piste.parquet",
        "kiinteistot_piste.qml",
        "x_kiinteistot.gpkg",
        "x_kiinteistot.txt",
        "x_kiinteistot_tyhjennetyt_arvot.csv",
    ]
    piste = gpd.read_parquet(versiokansio / "kiinteistot_piste.parquet")
    assert piste.crs.to_epsg() == 3879 and piste["osoite"].iloc[0] == "Ääkköstie 1"
    tasot = {t["taso"]: t for t in uusi["tiedostot"] if "taso" in t}
    assert tasot["kiinteistot_alue"]["kohteita"] == 1 and tasot["kiinteistot_alue"]["epsg"] == 3879
    assert tasot["kiinteistot_alue"]["tyyli"] == "kiinteistot_alue.qml"  # projektin tyyli versioituu datan mukana
    assert (versiokansio / "kiinteistot_alue.qml").read_bytes() == (tyylit / "kiinteistot_alue.qml").read_bytes()
    assert all(len(t["sha256"]) == 64 and t["koko_tavua"] > 0 for t in uusi["tiedostot"])


def test_versioluettelo_yhdistetaan_uusin_ensin(tuotekansio: Path, tmp_path: Path) -> None:
    kohde, edelliset = tmp_path / "dist", tmp_path / "edelliset"
    vanha = edelliset / "kiinteistot" / "versiot.json"
    vanha.parent.mkdir(parents=True)
    vanha.write_text(
        json.dumps([{"versio": "2099-11-11_0517", "tiedostot": []}, {"versio": "2020-01-01_0000"}]), encoding="utf-8"
    )
    _valmistele(tuotekansio / "x_kiinteistot.gpkg", kohde, "2026-11-18_0517", vanha)
    luettelo = json.loads((kohde / "kiinteistot" / "versiot.json").read_text(encoding="utf-8"))
    # uusin ensin; säilytysajan ylittänyt (2020) poistuu luettelosta kuten arkistosta
    assert [v["versio"] for v in luettelo] == ["2026-11-18_0517", "2099-11-11_0517"]
    assert luettelo[0]["polku"] == "arkisto/kiinteistot/2026-11-18_0517/"


def test_samaa_versiota_ei_julkaista_kahdesti(tuotekansio: Path, tmp_path: Path) -> None:
    vanha = tmp_path / "versiot.json"
    vanha.write_text(json.dumps([{"versio": "2026-11-18_0517"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="jo julkaistu"):
        _valmistele(tuotekansio / "x_kiinteistot.gpkg", tmp_path / "dist", "2026-11-18_0517", vanha)


def test_main_ilman_tuotteita(projekti: Path, tmp_path: Path) -> None:
    assert julkaisu.main(_argv(projekti, str(tmp_path), str(tmp_path / "dist"))) == 1


def test_toisen_tuotteen_tiedostot_eivat_sekoitu(tuotekansio: Path, projekti: Path, tmp_path: Path) -> None:
    rikastus = tuotekansio / "x_kiinteistot_rikastus.gpkg"
    gpd.GeoDataFrame({"a": [1]}, geometry=[Point(X0, Y0)], crs=3879).to_file(rikastus, layer="x")
    (tuotekansio / "x_kiinteistot_rikastus.txt").write_text("rikastus", encoding="utf-8")
    assert julkaisu.main(_argv(projekti, str(tuotekansio), str(tmp_path / "dist"), "--versio", "2026-11-18_0100")) == 0
    kiinteistot = {p.name for p in (tmp_path / "dist/kiinteistot/2026-11-18_0100").iterdir()}
    rikastukset = {p.name for p in (tmp_path / "dist/kiinteistot_rikastus/2026-11-18_0100").iterdir()}
    assert "x_kiinteistot_rikastus.txt" not in kiinteistot
    assert rikastukset == {"x_kiinteistot_rikastus.gpkg", "x_kiinteistot_rikastus.txt", "x.parquet"}


def test_voimassa() -> None:
    nyt = datetime(2026, 11, 18, 12, 0, tzinfo=julkaisu.AIKAVYOHYKE)
    raja = nyt - timedelta(days=SAILYTYS_PAIVAA)
    assert julkaisu.voimassa((raja + timedelta(days=1)).strftime("%Y-%m-%d_%H%M"), nyt)
    assert not julkaisu.voimassa((raja - timedelta(days=1)).strftime("%Y-%m-%d_%H%M"), nyt)
    assert julkaisu.voimassa("ei-paivays", nyt)


def test_ajettavissa_moduuleina() -> None:
    """Työnkulut ajavat julkaisun vaiheet kirjaston moduuleina."""
    import os
    import subprocess
    import sys

    juuri = Path(__file__).resolve().parents[1]
    ymparisto = {**os.environ, "PYTHONPATH": os.pathsep.join([str(juuri / "src"), os.environ.get("PYTHONPATH", "")])}
    for moduuli in ("paikka.julkaisu", "paikka.elinkaari", "paikka.jaadytys", "paikka.kopiot"):
        tulos = subprocess.run(
            [sys.executable, "-m", moduuli, "--help"],
            cwd=juuri,
            env=ymparisto,
            capture_output=True,
            text=True,
            check=False,
        )
        assert tulos.returncode == 0, tulos.stderr


def test_sijainniton_taulu_parquetiksi(tmp_path: Path) -> None:
    """Rikastuksen linkitystaulut ovat sijainnittomia: Parquet ilman geometriaa, epsg None."""
    import pandas as pd

    from paikka import vienti

    tuotteet = tmp_path / "tuotteet"
    gpkg = tuotteet / "x_kiinteistot_rikastus.gpkg"
    vienti.vie_taulu_geopackage(pd.DataFrame({"kiinteistotunnus": ["04901200160002"], "rakennuksia": [2]}), gpkg, "t")
    uusi = _valmistele(gpkg, tmp_path / "dist", "2026-11-18_0900")
    taso = next(t for t in uusi["tiedostot"] if t.get("taso") == "t")
    assert taso["epsg"] is None and taso["kohteita"] == 1
    luettu = pd.read_parquet(tmp_path / "dist" / "kiinteistot_rikastus" / "2026-11-18_0900" / "t.parquet")
    assert luettu["kiinteistotunnus"].tolist() == ["04901200160002"]


def test_ilman_tyylikansiota_ei_tyyleja(tuotekansio: Path, tmp_path: Path) -> None:
    uusi = _valmistele(tuotekansio / "x_kiinteistot.gpkg", tmp_path / "dist", "2026-11-18_0027")
    assert not any("tyyli" in t or t["tiedosto"].endswith(".qml") for t in uusi["tiedostot"])


def _rekisteri(tmp_path: Path) -> dict:
    polku = tmp_path / "lahteet.yaml"
    polku.write_text(REKISTERI_YAML, encoding="utf-8")
    return lahteet.lataa_rekisteri(polku)


def test_kokoa_katalogi(tmp_path: Path) -> None:
    luettelot = {
        "muu": [{"versio": "v2", "tiedostot": [{"tiedosto": "a.parquet", "taso": "a", "kohteita": 1, "epsg": None}]}],
        "kiinteistot": [
            {
                "versio": "2026-11-19_1915",
                "julkaistu": "2026-11-19T19:15:00+02:00",
                "tiedostot": [
                    {
                        "tiedosto": "kiinteistot_alue.parquet",
                        "taso": "kiinteistot_alue",
                        "kohteita": 3,
                        "epsg": 3879,
                        "tyyli": "kiinteistot_alue.qml",
                    },
                    {"tiedosto": "kiinteistot_alue.qml"},
                    {"tiedosto": "x_kiinteistot.gpkg"},
                ],
            },
            {"versio": "2026-11-18_1127", "tiedostot": []},
        ],
    }
    asetukset = {
        "otsikko": "T",
        "projektin_epsg": 3879,
        "tuotteet": {"kiinteistot": {"nimi": "Kiinteistöjako", "lahteet": ["mml_palstat"]}},
    }
    tasoluettelo = {
        "tasot": [
            {"nimi": "Kiinteistöt (alue)", "url": "/vsis3/bucket/kiinteistot/uusin/kiinteistot_alue.parquet"},
            {
                "nimi": "WMS",
                "url": "https://x/wms",
                "tyyppi": "wms",
                "wms_taso": "L",
                "lahde": "esim_wms_a",
                "peittavyys": 0.6,
            },
            {
                "nimi": "Tausta",
                "url": "https://x/wms",
                "tyyppi": "wms",
                "wms_taso": "K",
                "lahde": "esim_wms_b",
                "ryhma": "Taustakartat/Harmaa kantakartta",
                "tausta": True,
                "mittakaava_loitoin": 6000,
                "nakyvissa": False,
            },
        ]
    }
    k = julkaisu.kokoa_katalogi(luettelot, asetukset, tasoluettelo, _rekisteri(tmp_path))
    assert k["muoto"] == 1 and k["projektin_epsg"] == 3879
    assert [t["tuote"] for t in k["tuotteet"]] == ["kiinteistot", "muu"]  # asetusten järjestys, tuntemattomat loppuun
    kt = k["tuotteet"][0]
    assert kt["versio"] == "2026-11-19_1915" and kt["uusin"] == "kiinteistot/uusin/"
    assert "Maanmittauslaitoksen" in kt["attribuutio"] and kt["lisenssi"] == "CC BY 4.0"
    assert kt["tasot"] == [
        {
            "taso": "kiinteistot_alue",
            "nimi": "Kiinteistöt (alue)",
            "tiedosto": "kiinteistot_alue.parquet",
            "taulu": False,
            "epsg": 3879,
            "kohteita": 3,
            "tyyli": "kiinteistot_alue.qml",
        }
    ]
    assert k["tuotteet"][1]["nimi"] == "muu" and k["tuotteet"][1]["tasot"][0]["taulu"] is True
    assert k["wms"][0]["wms_taso"] == "L" and k["wms"][0]["attribuutio"] == "Esimerkkikunta A"
    assert not set(julkaisu.WMS_VALINNAISET) & set(k["wms"][0])  # valinnaiset vain, jos annettu
    tausta = k["wms"][1]
    assert tausta["ryhma"] == "Taustakartat/Harmaa kantakartta" and tausta["tausta"] is True
    assert tausta["mittakaava_loitoin"] == 6000 and tausta["nakyvissa"] is False
    assert "mittakaava_tarkin" not in tausta and tausta["lisenssi"] == "CC BY 4.0"
    assert k["polut"]["arkisto"].format(tuote="kiinteistot", versio="v") == "arkisto/kiinteistot/v/"
    assert k["polut"]["julkaisu"].format(julkaisu="v0.7.0", tuote="t") == "julkaisut/v0.7.0/t/"


def test_esimerkkiasetukset_kelpaavat() -> None:
    """Pohjan config/julkaisu.yaml: säilytysaika kelpaa ja tuotteiden lähteet ovat rekisterissä."""
    juuri = Path(__file__).resolve().parents[1]
    asetukset = julkaisu.lue_asetukset(juuri / "config" / "julkaisu.yaml")
    assert julkaisu.lue_sailytys(asetukset) >= 1 and asetukset["etuliite"]
    rekisteri = lahteet.lataa_rekisteri(juuri / "config" / "lahteet.yaml")
    for maaritys in asetukset["tuotteet"].values():
        assert maaritys["nimi"] and maaritys["lahteet"]
        assert all(i in rekisteri for i in maaritys["lahteet"])


def test_virheellinen_sailytysaika() -> None:
    for arvo in (0, -1, "14", 1.5, True):
        with pytest.raises(ValueError, match="sailytys_paivaa"):
            julkaisu.lue_sailytys({"sailytys_paivaa": arvo})
    assert julkaisu.lue_sailytys({}) == SAILYTYS_PAIVAA


def test_main_kirjoittaa_katalogin_edellisista_ja_uusista(tuotekansio: Path, projekti: Path, tmp_path: Path) -> None:
    edelliset = tmp_path / "edelliset"
    (edelliset / "aluejaot").mkdir(parents=True)
    (edelliset / "aluejaot" / "versiot.json").write_text(
        json.dumps(
            [
                {
                    "versio": "2026-11-19_1915",
                    "tiedostot": [{"tiedosto": "korttelit.parquet", "taso": "korttelit", "kohteita": 2, "epsg": 3879}],
                }
            ]
        ),
        encoding="utf-8",
    )
    (edelliset / "arkisto" / "x").mkdir(parents=True)
    kohde = tmp_path / "dist"
    assert (
        julkaisu.main(
            _argv(projekti, str(tuotekansio), str(kohde), "--edelliset", str(edelliset), "--versio", "2026-11-20_0100")
        )
        == 0
    )
    k = json.loads((kohde / "katalogi.json").read_text(encoding="utf-8"))
    versiot = {t["tuote"]: t["versio"] for t in k["tuotteet"]}
    assert versiot == {"kiinteistot": "2026-11-20_0100", "aluejaot": "2026-11-19_1915"}
    assert next(t for t in k["tuotteet"] if t["tuote"] == "aluejaot")["tasot"][0]["nimi"] == "Korttelit"


def test_muuttumatonta_tuotetta_ei_arkistoida(tuotekansio: Path, tmp_path: Path) -> None:
    """Sama sisältö kuin edellisessä versiossa: ei uutta versiota, tuote puuttuu kohteesta."""
    # Versiot nykyhetkestä: kiinteä päivämäärä vanhenisi säilytysajan ulkopuolelle ja testi kaatuisi (#57).
    nyt = datetime.now(UTC)
    eka, toka = julkaisu.versiotunnus(nyt - timedelta(days=7)), julkaisu.versiotunnus(nyt)
    ensimmainen = _valmistele(tuotekansio / "x_kiinteistot.gpkg", tmp_path / "eka", eka)
    edelliset = tmp_path / "eka" / "kiinteistot" / "versiot.json"
    kohde = tmp_path / "dist"
    assert _valmistele(tuotekansio / "x_kiinteistot.gpkg", kohde, toka, edelliset) is None
    assert not (kohde / "kiinteistot").exists()
    # Muuttunut taso tekee uuden version
    gpd.GeoDataFrame(
        {"kiinteistotunnus": ["04940100050013"]}, geometry=[box(X0, Y0, X0 + 20, Y0 + 20)], crs=3879
    ).to_file(tuotekansio / "x_kiinteistot.gpkg", layer="kiinteistot_alue", mode="w")
    uusi = _valmistele(tuotekansio / "x_kiinteistot.gpkg", kohde, toka, edelliset)
    assert uusi is not None and ensimmainen is not None
    luettelo = json.loads((kohde / "kiinteistot" / "versiot.json").read_text(encoding="utf-8"))
    assert [v["versio"] for v in luettelo] == [toka, eka]


def test_sama_sisalto() -> None:
    t = [{"tiedosto": "a.parquet", "sha256": "1"}, {"tiedosto": "x_x.gpkg", "sha256": "2"}]
    assert julkaisu.sama_sisalto(t, {"tiedostot": [{**t[0]}, {"tiedosto": "x_x.gpkg", "sha256": "9"}]}, "x_x.gpkg")
    assert not julkaisu.sama_sisalto(t, {"tiedostot": [{"tiedosto": "a.parquet", "sha256": "3"}]}, "x_x.gpkg")
    assert not julkaisu.sama_sisalto(t, {"tiedostot": [{"tiedosto": "a.parquet"}]}, "x_x.gpkg")  # ei tiivistettä
    assert not julkaisu.sama_sisalto(t, None, "x_x.gpkg")
    assert not julkaisu.sama_sisalto(t, {"tiedostot": []}, "x_x.gpkg")


def test_ilman_etuliitetta_tuote_on_tiedoston_nimi(tuotekansio: Path, tmp_path: Path) -> None:
    uusi = julkaisu.valmistele_tuote(
        tuotekansio / "x_kiinteistot.gpkg", tmp_path / "dist", "2026-11-18_0027", tyylit=None
    )
    assert uusi["polku"] == "arkisto/x_kiinteistot/2026-11-18_0027/"


def test_kevyet_moduulit_ilman_geopandasia() -> None:
    """Jäädytys, elinkaari ja kopiot toimivat työnkulussa ilman geopandasia (pip install --no-deps + PyYAML)."""
    import subprocess
    import sys

    juuri = Path(__file__).resolve().parents[1]
    koodi = (
        "import sys; sys.modules['geopandas'] = None; sys.modules['pyogrio'] = None; "
        "import paikka.jaadytys, paikka.elinkaari, paikka.kopiot"
    )
    tulos = subprocess.run(
        [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(juuri / 'src')!r}); {koodi}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert tulos.returncode == 0, tulos.stderr
