from __future__ import annotations

import ast
import unicodedata
from pathlib import Path

import pandas as pd
import pytest

from paikka import merkisto


def test_mojibake_tunnistus_ja_korjaus() -> None:
    rikki = "Päijänne".encode().decode("cp1252")
    assert rikki == "PÃ¤ijÃ¤nne"
    assert merkisto.on_mojibake(rikki)
    assert merkisto.korjaa_mojibake(rikki) == "Päijänne"


@pytest.mark.parametrize("vaara_koodaus", ["iso8859-15", "latin-1", "cp1252"])
@pytest.mark.parametrize(
    "oikea", ["Päijänne", "Kääntöpaikka", "röykkä", "Müller", "Äänekoski", "Övrig", "Åbo", "Skogsbölevägen"]
)
def test_mojibake_eri_valikoodauksista(oikea: str, vaara_koodaus: str) -> None:
    rikki = oikea.encode().decode(vaara_koodaus)
    assert merkisto.on_mojibake(rikki)
    assert merkisto.korjaa_mojibake(rikki) == oikea


def test_qgis_skriptin_tunnusmerkit_vastaavat_kirjastoa() -> None:
    # QGIS-skripti toimii ilman kirjastoa, joten sillä on oma kopio listasta.
    skripti = Path(__file__).parents[1] / "qgis" / "processing" / "tarkista_aineisto.py"
    puu = ast.parse(skripti.read_text(encoding="utf-8"))
    lista = next(
        ast.literal_eval(solmu.value)
        for solmu in puu.body
        if isinstance(solmu, ast.Assign) and getattr(solmu.targets[0], "id", None) == "MOJIBAKE"
    )
    assert set(lista) == set(merkisto.MOJIBAKE_MERKIT)


def test_ehjaa_tekstia_ei_muuteta() -> None:
    for teksti in ("Päijänne", "Åland", "Öljysatama", "", "Ünal"):
        assert merkisto.korjaa_mojibake(teksti) == teksti


def test_lue_windows1252_tiedosto(tmp_path: Path) -> None:
    polku = tmp_path / "vanha.csv"
    polku.write_bytes("kunta;nimi\n091;Hämeenlinnantie\n".encode("cp1252"))
    teksti, koodaus = merkisto.lue_teksti(polku)
    assert koodaus == "cp1252"
    assert "Hämeenlinnantie" in teksti


def test_lue_utf8_bom(tmp_path: Path) -> None:
    polku = tmp_path / "bom.csv"
    polku.write_bytes("﻿nimi\nÄänekoski\n".encode())
    teksti, koodaus = merkisto.lue_teksti(polku)
    assert koodaus == "utf-8-sig"
    assert teksti.startswith("nimi")


def test_nfc_normalisointi() -> None:
    hajotettu = unicodedata.normalize("NFD", "Ähtäri")
    assert hajotettu != "Ähtäri"
    assert merkisto.normalisoi(hajotettu) == "Ähtäri"


def test_suomalainen_lajittelu() -> None:
    nimet = ["Öljy", "Åke", "Ärrä", "Zeta", "auto", "Ylläs", "Ümit", "Élise", "Ewa"]
    tulos = sorted(nimet, key=merkisto.suomi_lajitteluavain)
    assert tulos == ["auto", "Élise", "Ewa", "Ylläs", "Ümit", "Zeta", "Åke", "Ärrä", "Öljy"]


def test_tarkista_tekstit_loytaa_ongelmat() -> None:
    df = pd.DataFrame(
        {
            "nimi": ["Kallio", "PÃ¤ijÃ¤nne", unicodedata.normalize("NFD", "Ähtäri"), "rivi\x00"],
            "luku": [1, 2, 3, 4],
        }
    )
    tyypit = [o.tyyppi for o in merkisto.tarkista_tekstit(df)]
    assert tyypit == ["mojibake", "ei_nfc", "ohjausmerkki"]


def test_rikkinainen_sarakenimi_havaitaan() -> None:
    df = pd.DataFrame({"KerrosalaÃ¤": [1]})
    assert merkisto.tarkista_tekstit(df)[0].sarake == "<sarakenimet>"


def test_csv_powerbi_bom_ja_aakkoset(tmp_path: Path) -> None:
    polku = tmp_path / "pbi.csv"
    merkisto.kirjoita_csv(pd.DataFrame({"kunta": ["Hämeenlinna"], "ala": [1.5]}), polku)
    data = polku.read_bytes()
    assert data.startswith(b"\xef\xbb\xbf")
    assert "Hämeenlinna,1.5" in data.decode("utf-8-sig")


def test_csv_excel_fi_desimaalipilkku(tmp_path: Path) -> None:
    polku = tmp_path / "excel.csv"
    merkisto.kirjoita_csv(pd.DataFrame({"kunta": ["Åänekoski"], "ala": [1.5]}), polku, murre="excel_fi")
    assert "Åänekoski;1,5" in polku.read_text(encoding="utf-8-sig")


def test_tyhjenna_mojibake_kirjaa_lokiin() -> None:
    df = pd.DataFrame({"nimi": ["Ã„ÃÃ„", "Ähtäri", None], "muu": ["MÃ¤ki", "a", "b"]}, index=[10, 11, 12])
    tulos, loki = merkisto.tyhjenna_mojibake(df, ["nimi"])
    assert tulos["nimi"].isna().tolist() == [True, False, True] and tulos["nimi"].iloc[1] == "Ähtäri"
    assert tulos["muu"].iloc[0] == "MÃ¤ki"  # vain annetut sarakkeet
    assert df["nimi"].iloc[0] == "Ã„ÃÃ„"  # alkuperäinen ennallaan
    assert loki == [{"rivi": 10, "sarake": "nimi", "alkuperainen_arvo": "Ã„ÃÃ„"}]
    with pytest.raises(KeyError, match="puuttuva"):
        merkisto.tyhjenna_mojibake(df, ["puuttuva"])
