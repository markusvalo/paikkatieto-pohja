"""Uudelleenkäytettävät työnkulut (ADR 0004, 0005): kutsurajapinta, asennus tagista ja R2-yhteensopivuus."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

TYONKULUT = Path(__file__).resolve().parents[1] / ".github" / "workflows"
UUDELLEENKAYTETTAVAT = ("vienti.yml", "tarkistus.yml", "jaadytys.yml")
ESIMERKIT = {"vienti-esimerkki.yml": "vienti.yml", "tarkistus-esimerkki.yml": "tarkistus.yml"}
ESIMERKIT["jaadytys-esimerkki.yml"] = "jaadytys.yml"


def _lue(nimi: str) -> dict:
    return yaml.safe_load((TYONKULUT / nimi).read_text(encoding="utf-8"))


def _koodi(nimi: str) -> str:
    """Työnkulku ilman kommenttirivejä."""
    rivit = (TYONKULUT / nimi).read_text(encoding="utf-8").splitlines()
    return "\n".join(r for r in rivit if not r.lstrip().startswith("#"))


@pytest.mark.parametrize("nimi", UUDELLEENKAYTETTAVAT)
def test_kutsuttava_tagilla(nimi: str) -> None:
    tyonkulku = _lue(nimi)
    kutsu = tyonkulku[True]["workflow_call"]  # YAML 1.1: avain on lukee totuusarvona
    assert {"pohja", "bucket"} <= set(kutsu["inputs"])
    assert kutsu["inputs"]["pohja"]["required"] is True
    assert set(kutsu["secrets"]) >= {"R2_ACCOUNT_ID"}
    koodi = _koodi(nimi)
    assert "markusvalo/paikkatieto-pohja@${POHJA}" in koodi  # kirjasto samasta versiosta kuin työnkulku
    assert "putket." not in koodi and "vars.R2_BUCKET" not in koodi  # ei kutsujan rakennetta eikä muuttujia


@pytest.mark.parametrize("nimi", ["tarkistus.yml", "jaadytys.yml"])
def test_kevyt_asennus(nimi: str) -> None:
    assert "pip install --no-deps" in _koodi(nimi)


@pytest.mark.parametrize(("esimerkki", "kutsuttava"), ESIMERKIT.items())
def test_esimerkki_kutsuu_ja_ohittaa_ilman_bucketia(esimerkki: str, kutsuttava: str) -> None:
    tyot = _lue(esimerkki)["jobs"]
    (tyo,) = tyot.values()
    assert tyo["uses"] == f"./.github/workflows/{kutsuttava}"
    assert "vars.R2_BUCKET != ''" in tyo["if"]
    assert set(tyo["secrets"]) == set(_lue(kutsuttava)[True]["workflow_call"]["secrets"])


def test_vienti_vain_onnistuneesta_julkaisusta() -> None:
    tyonkulku = _lue("vienti-esimerkki.yml")
    assert tyonkulku[True]["workflow_run"]["workflows"] == [_lue("julkaisu.yml")["name"]]
    assert "conclusion == 'success'" in tyonkulku["jobs"]["vienti"]["if"]
    assert _lue("tarkistus-esimerkki.yml")[True]["workflow_run"]["workflows"] == [tyonkulku["name"]]


def test_jaadytys_tarkistaa_kopioiden_tiivisteet() -> None:
    koodi = _koodi("jaadytys.yml")
    assert "--tiivisteet tulos/julkaisu.json --tuote" in koodi and "--kohdekansio tarkistus" in koodi
    assert 's3 sync "s3://${R2_BUCKET}/${kohde}" tarkistus/' in koodi


def test_jaadytys_julkaisujson_on_valmismerkki_ja_releaseteksti_idempotentti() -> None:
    koodi = _koodi("jaadytys.yml")
    release = koodi.index("gh api -X PATCH")
    valmismerkki = koodi.index("s3 cp tulos/julkaisu.json")
    assert release < valmismerkki
    assert "paikka-jaadytys:alku" in koodi and "paikka-jaadytys:loppu" in koodi
    assert "if (alku in vanha) != (loppu in vanha)" in koodi


def test_vienti_paivittaa_uusin_ennen_versioluetteloita_ja_katalogia() -> None:
    koodi = _koodi("vienti.yml")
    assert koodi.count("for tuote in dist/*/; do") == 2
    uusin = koodi.index('sync "${tuote}${VERSIO}/"')
    versiot = koodi.index('s3 cp "${tuote}versiot.json"')
    katalogi = koodi.index("s3 cp dist/katalogi.json")
    assert uusin < versiot < katalogi


def test_jaadytys_kopioi_r2_yhteensopivasti() -> None:
    """R2 ei tue `aws s3 cp`:n bucketista bucketiin -kopion tagikäsittelyä."""
    koodi = _koodi("jaadytys.yml")
    assert "s3api copy-object" in koodi
    assert "--copy-props" not in koodi
    assert 's3 cp "s3://' not in koodi


def test_kaatuvat_virheeseen() -> None:
    """Komennon tulos sijoitetaan muuttujaan tai putki ajetaan pipefaililla, ettei virhe peity."""
    assert "versio=$(python -m paikka.julkaisu" in _koodi("vienti.yml")
    assert "set -o pipefail" in _koodi("tarkistus.yml")


@pytest.mark.parametrize("nimi", UUDELLEENKAYTETTAVAT)
def test_r2_kutsut_uudelleenyrityksen_kautta(nimi: str) -> None:
    """Jokainen R2-kutsu kulkee paikka.r2:n kautta, Python-vaiheet eivät (#46)."""
    koodi = _koodi(nimi)
    assert re.search(r"\baws s3(api)? ", koodi) is None
    assert "python -m paikka.r2 s3" in koodi
    assert "paikka.r2 python" not in koodi and "paikka.r2 -m" not in koodi
    env = next(iter(_lue(nimi)["jobs"].values()))["env"]
    assert env["AWS_RETRY_MODE"] == "adaptive" and int(env["AWS_MAX_ATTEMPTS"]) >= 3
