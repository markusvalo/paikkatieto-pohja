"""R2-komentojen uudelleenyritys (paikka.r2, pohja #46)."""

from __future__ import annotations

import subprocess

import pytest

from paikka import r2


class Ajaja:
    """Palauttaa annetut tulokset järjestyksessä ja kirjaa komennot."""

    def __init__(self, *tulokset: tuple[int, bytes, bytes]) -> None:
        self.tulokset = list(tulokset)
        self.komennot: list[list[str]] = []

    def __call__(self, komento: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        self.komennot.append(komento)
        koodi, ulos, virhe = self.tulokset.pop(0)
        return subprocess.CompletedProcess(komento, koodi, ulos, virhe)


TILAPAINEN = (1, b"", b"An error occurred (409) when calling the ListObjectsV2 operation: Conflict\n")


def test_onnistuu_ensimmaisella(capfdbinary: pytest.CaptureFixture[bytes]) -> None:
    ajaja, nukutut = Ajaja((0, b'{"Contents": []}', b"")), []
    assert r2.aja(["s3api", "list-objects-v2"], ajaja=ajaja, nuku=nukutut.append) == 0
    assert ajaja.komennot == [["aws", "s3api", "list-objects-v2"]]
    assert nukutut == []
    assert capfdbinary.readouterr().out == b'{"Contents": []}'


def test_tilapainen_virhe_yritetaan_uudelleen(capfdbinary: pytest.CaptureFixture[bytes]) -> None:
    ajaja, nukutut = Ajaja(TILAPAINEN, TILAPAINEN, (0, b"valmis", b"")), []
    assert r2.aja(["s3", "sync", "a", "b"], ajaja=ajaja, nuku=nukutut.append) == 0
    assert nukutut == [30, 60]
    tuloste = capfdbinary.readouterr()
    assert tuloste.out.count(b"::warning::aws s3 sync: yritys") == 2
    assert tuloste.out.endswith(b"valmis")  # vain onnistuneen yrityksen tuloste


def test_kaatuu_viimeisen_yrityksen_jalkeen(capfdbinary: pytest.CaptureFixture[bytes]) -> None:
    ajaja, nukutut = Ajaja(*[TILAPAINEN] * 4), []
    assert r2.aja(["s3", "cp", "a", "b"], ajaja=ajaja, nuku=nukutut.append) == 1
    assert nukutut == list(r2.ODOTUKSET) == [30, 60, 120]
    assert len(ajaja.komennot) == 4
    assert b"::error::aws s3 cp" in capfdbinary.readouterr().err


@pytest.mark.parametrize(
    ("koodi", "virhe"),
    [
        (254, b"An error occurred (404) when calling the HeadObject operation: Not Found"),
        (254, b"An error occurred (NoSuchLifecycleConfiguration) when calling the GetBucketLifecycleConfiguration"),
        (254, b"An error occurred (AccessDenied) when calling the PutObject operation: Access Denied"),
        (252, b"usage: aws [options] <command>"),
    ],
)
def test_pysyvaa_virhetta_ei_yriteta_uudelleen(koodi: int, virhe: bytes) -> None:
    ajaja, nukutut = Ajaja((koodi, b"", virhe)), []
    assert r2.aja(["s3api", "head-object"], ajaja=ajaja, nuku=nukutut.append) == koodi
    assert nukutut == [] and len(ajaja.komennot) == 1


def test_vain_s3_komennot() -> None:
    assert r2.main(["sts", "get-caller-identity"]) == 2
    assert r2.main([]) == 2
