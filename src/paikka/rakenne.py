"""Bucketin julkaisurakenteen vakiot ja asetukset (vain vakiokirjasto ja PyYAML).

Kevyet moduulit (``elinkaari``, ``jaadytys``, ``kopiot``) tuovat vakiot täältä, joten ne toimivat
työnkuluissa ilman geopandasia (``pip install --no-deps`` ja PyYAML). Rakenne on kuvattu ADR 0005:ssä::

    <tuote>/uusin/                  aina viimeisin versio
    <tuote>/versiot.json            versioluettelo (uusin ensin)
    arkisto/<tuote>/<versio>/       arkistoversiot, VAIN tämä etuliite vanhenee
    julkaisut/<vX.Y.Z>/<tuote>/     jäädytetyt releaset, pysyviä
    katalogi.json                   tuotteiden ja tasojen katalogi
"""

from __future__ import annotations

from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ARKISTO = "arkisto"  # vain tämä etuliite vanhenee (elinkaarisääntö)
JULKAISUT = "julkaisut"  # jäädytetyt releaset, eivät koskaan vanhene
KATALOGI = "katalogi.json"  # bucketin juuressa, ei vanhene
# Oletus. Projektin arvo on asetuksissa (sailytys_paivaa), ja sen on vastattava bucketin elinkaarisääntöä.
SAILYTYS_PAIVAA = 14
AIKAVYOHYKE = ZoneInfo("Europe/Helsinki")
ASETUKSET = Path("config") / "julkaisu.yaml"  # suhteessa työhakemistoon (projektin juuri)


def lue_asetukset(polku: Path = ASETUKSET) -> dict:
    """Julkaisun asetukset (YAML). Puuttuva tiedosto tarkoittaa oletuksia."""
    return (yaml.safe_load(polku.read_text(encoding="utf-8")) or {}) if polku.exists() else {}


def lue_sailytys(asetukset: dict) -> int:
    """Arkiston säilytysaika asetuksista (oletus ``SAILYTYS_PAIVAA``).

    Raises:
        ValueError: Jos arvo ei ole positiivinen kokonaisluku.
    """
    arvo = asetukset.get("sailytys_paivaa", SAILYTYS_PAIVAA)
    if isinstance(arvo, bool) or not isinstance(arvo, int) or arvo < 1:
        raise ValueError(f"sailytys_paivaa on oltava positiivinen kokonaisluku, ei {arvo!r}.")
    return arvo
