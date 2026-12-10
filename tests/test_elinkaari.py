"""Bucketin elinkaarisääntöjen tarkistuksen testit (paikka.elinkaari)."""

from __future__ import annotations

import json
from pathlib import Path

from paikka import elinkaari as t

# Bucketin versiot.json-avaimet: yksi tuote ja vanhan rakenteen jäänne (ei tuote).
ETULIITTEET = ["kiinteistot/versiot.json", "vanha/kiinteistot/versiot.json"]
MONIOSA = {
    "ID": "Default Multipart Abort Rule",
    "Status": "Enabled",
    "Filter": {"Prefix": ""},
    "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7},
}
ARKISTO = {
    "ID": "Arkistoversiot",
    "Status": "Enabled",
    "Filter": {"Prefix": "arkisto/"},
    "Expiration": {"Days": t.SAILYTYS_PAIVAA},
}


def _vakavuudet(havainnot: list[t.Havainto]) -> list[str]:
    return [h.vakavuus for h in havainnot]


def test_oikeat_saannot() -> None:
    havainnot = t.tarkista({"Rules": [MONIOSA, ARKISTO]}, ETULIITTEET[:1])
    assert _vakavuudet(havainnot) == ["ok"]


def test_ei_saantoja() -> None:
    assert "virhe" in _vakavuudet(t.tarkista(None, ETULIITTEET))


def test_tyhja_etuliite_poistaisi_kaiken() -> None:
    kaikki = {"ID": "Poista vanhat", "Status": "Enabled", "Filter": {"Prefix": ""}, "Expiration": {"Days": 30}}
    viestit = [h.viesti for h in t.tarkista({"Rules": [ARKISTO, kaikki]}, ETULIITTEET) if h.vakavuus == "virhe"]
    assert len(viestit) == 1 and "kiinteistot/uusin/" in viestit[0] and "versiot.json" in viestit[0]


def test_tuotekansion_saanto_on_virhe() -> None:
    tuote = {"ID": "x", "Status": "Enabled", "Prefix": "kiinteistot/", "Expiration": {"Days": 30}}  # vanha muoto
    assert "virhe" in _vakavuudet(t.tarkista({"Rules": [ARKISTO, tuote]}, ETULIITTEET))


def test_vaara_sailytysaika() -> None:
    lyhyt = {**ARKISTO, "Expiration": {"Days": 30}}
    viestit = [h.viesti for h in t.tarkista({"Rules": [lyhyt]}, ETULIITTEET) if h.vakavuus == "virhe"]
    assert any("sailytys_paivaa" in v for v in viestit)


def test_pois_kytketty_saanto_ei_haittaa() -> None:
    kaikki = {"ID": "x", "Status": "Disabled", "Filter": {"Prefix": ""}, "Expiration": {"Days": 1}}
    assert "virhe" not in _vakavuudet(t.tarkista({"Rules": [ARKISTO, kaikki]}, ETULIITTEET))


def test_vanhan_rakenteen_siivous_on_varoitus() -> None:
    siivous = {"ID": "Vanha rakenne", "Status": "Enabled", "Filter": {"Prefix": "vanha/"}, "Expiration": {"Days": 1}}
    havainnot = t.tarkista({"Rules": [ARKISTO, siivous]}, ETULIITTEET)
    assert _vakavuudet(havainnot) == ["ok", "varoitus"]


def test_main(tmp_path: Path, capsys) -> None:
    (tmp_path / "e.json").write_text(json.dumps({"Rules": [ARKISTO]}), encoding="utf-8")
    (tmp_path / "p.json").write_text(json.dumps(ETULIITTEET[:1]), encoding="utf-8")
    ei_asetuksia = str(tmp_path / "puuttuu.yaml")
    assert t.main([str(tmp_path / "e.json"), str(tmp_path / "p.json"), "--asetukset", ei_asetuksia]) == 0
    assert "✅" in capsys.readouterr().out
    (tmp_path / "tyhja.json").write_text("", encoding="utf-8")
    assert t.main([str(tmp_path / "tyhja.json"), str(tmp_path / "p.json")]) == 1


def test_julkaisut_ovat_suojattuja() -> None:
    for etuliite in ("julkaisut/", "julkaisut/v0.1.0/", "j"):
        saanto = {"ID": "x", "Status": "Enabled", "Filter": {"Prefix": etuliite}, "Expiration": {"Days": 30}}
        viestit = [h.viesti for h in t.tarkista({"Rules": [ARKISTO, saanto]}, ETULIITTEET) if h.vakavuus == "virhe"]
        assert viestit and "julkaisut/" in viestit[0], etuliite


def test_suojatut_avaimet() -> None:
    assert t.suojatut_avaimet(["kiinteistot/versiot.json", "julkaisut/versiot.json"]) == [
        "kiinteistot/uusin/",
        "kiinteistot/versiot.json",
        "katalogi.json",
        "julkaisut/",
    ]


def test_katalogi_on_suojattu() -> None:
    """Tyhjällä etuliitteellä tai k-alkuisella säännöllä katalogi poistuisi (#43)."""
    saanto = {"ID": "x", "Status": "Enabled", "Filter": {"Prefix": "kat"}, "Expiration": {"Days": 30}}
    viestit = [h.viesti for h in t.tarkista({"Rules": [ARKISTO, saanto]}, ETULIITTEET) if h.vakavuus == "virhe"]
    assert viestit and "katalogi.json" in viestit[0]


def test_projektin_sailytysaika() -> None:
    pitka = {**ARKISTO, "Expiration": {"Days": 28}}
    assert _vakavuudet(t.tarkista({"Rules": [pitka]}, ETULIITTEET[:1], sailytys_paivaa=28)) == ["ok"]
    assert "virhe" in _vakavuudet(t.tarkista({"Rules": [pitka]}, ETULIITTEET[:1]))


def test_main_lukee_sailytysajan_asetuksista(tmp_path: Path) -> None:
    (tmp_path / "e.json").write_text(json.dumps({"Rules": [{**ARKISTO, "Expiration": {"Days": 28}}]}), encoding="utf-8")
    (tmp_path / "p.json").write_text(json.dumps(ETULIITTEET[:1]), encoding="utf-8")
    (tmp_path / "julkaisu.yaml").write_text("sailytys_paivaa: 28\n", encoding="utf-8")
    argv = [str(tmp_path / "e.json"), str(tmp_path / "p.json"), "--asetukset", str(tmp_path / "julkaisu.yaml")]
    assert t.main(argv) == 0
    (tmp_path / "julkaisu.yaml").write_text("sailytys_paivaa: 14\n", encoding="utf-8")
    assert t.main(argv) == 1
