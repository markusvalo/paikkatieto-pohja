"""Aja AWS CLI:n R2-komento ja yritä tilapäisen virheen jälkeen uudelleen (pohja #46).

R2 palauttaa toisinaan tilapäisiä virheitä (esim. ``409 Conflict`` listauskutsuun), jotka menevät
läpi uudella yrityksellä. Ajastetussa ajossa yksittäinen virhe jättäisi viennin kesken, joten
työnkulut ajavat jokaisen ``aws s3`` / ``aws s3api`` -kutsun tämän kautta::

    python -m paikka.r2 s3 cp tiedosto s3://bucket/avain --endpoint-url "$R2_ENDPOINT"

Uudelleenyritys koskee vain R2-komentoja. Python-vaiheita (versiointi, tarkistus, katalogi) ei
yritetä uudelleen, jotta repo- ja datavirheet kaatavat ajon heti.

- Epäonnistunut kutsu yritetään uudelleen enintään ``len(ODOTUKSET)`` kertaa (30 s, 60 s, 120 s),
  ja jokainen uusi yritys kirjataan lokiin varoituksena (``::warning::``).
- Pysyviä virheitä (puuttuva kohde, oikeudet, tunnus, komennon kirjoitusvirhe) ei yritetä uudelleen:
  ne ovat joko odotettuja (``head-object`` → 404) tai korjattavia vain käsin.
- Viimeisen epäonnistumisen jälkeen paluukoodi on AWS CLI:n oma, eli virhe ei peity.
- Tuloste kirjoitetaan vasta onnistuneesta yrityksestä, joten epäonnistuneen yrityksen osittainen
  tuloste ei päädy tiedostoon (``> listaus.json``).

Kutsujen on oltava toistettavia: ``cp`` ja ``sync`` korvaavat saman sisällön, ``copy-object`` kopioi
saman lähteen, ja katalogi lähetetään viimeisenä. Lisäksi työnkulut asettavat AWS CLI:n omat
uudelleenyritykset (``AWS_RETRY_MODE=adaptive``, ``AWS_MAX_ATTEMPTS``).

Vain vakiokirjasto.
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence

ODOTUKSET: tuple[int, ...] = (30, 60, 120)
"""Odotus sekunteina ennen kutakin uutta yritystä."""

PYSYVA_VIRHE = re.compile(
    r"\((404|403|NoSuch\w*|AccessDenied|InvalidAccessKeyId|SignatureDoesNotMatch|InvalidArgument)\)"
)
"""AWS CLI:n virheilmoitukset, joita ei yritetä uudelleen."""

PYSYVAT_KOODIT = frozenset({252, 253})
"""AWS CLI: 252 komennon jäsennysvirhe, 253 asetus- tai tunnusvirhe."""


def aja(
    argumentit: Sequence[str],
    *,
    odotukset: Sequence[float] = ODOTUKSET,
    ajaja: Callable[..., subprocess.CompletedProcess[bytes]] = subprocess.run,
    nuku: Callable[[float], object] = time.sleep,
) -> int:
    """Aja ``aws <argumentit>`` ja palauta paluukoodi. Tuloste välitetään onnistuneesta yrityksestä."""
    komento = ["aws", *argumentit]
    kuvaus = " ".join(argumentit[:2])
    for yritys in range(len(odotukset) + 1):
        tulos = ajaja(komento, capture_output=True, check=False)
        if tulos.returncode == 0:
            sys.stdout.buffer.write(tulos.stdout)
            sys.stdout.buffer.flush()
            sys.stderr.buffer.write(tulos.stderr)
            return 0
        virhe = tulos.stderr.decode("utf-8", errors="replace")
        sys.stderr.write(virhe)
        if tulos.returncode in PYSYVAT_KOODIT or PYSYVA_VIRHE.search(virhe):
            return tulos.returncode
        if yritys == len(odotukset):
            print(
                f"::error::aws {kuvaus} epäonnistui {yritys + 1} yrityksen jälkeen (koodi {tulos.returncode}).",
                file=sys.stderr,
            )
            return tulos.returncode
        odotus = odotukset[yritys]
        rivi = virhe.strip().splitlines()[-1] if virhe.strip() else f"koodi {tulos.returncode}"
        print(
            f"::warning::aws {kuvaus}: yritys {yritys + 1} epäonnistui ({rivi}). Uusi yritys {odotus:g} s kuluttua.",
            flush=True,
        )
        nuku(odotus)
    raise AssertionError("ei saavuteta")  # pragma: no cover


def main(argv: Sequence[str] | None = None) -> int:
    argumentit = list(sys.argv[1:] if argv is None else argv)
    if not argumentit or argumentit[0] not in {"s3", "s3api"}:
        print("Käyttö: python -m paikka.r2 {s3|s3api} <aws-cli:n argumentit>", file=sys.stderr)
        return 2
    return aja(argumentit)


if __name__ == "__main__":
    sys.exit(main())
