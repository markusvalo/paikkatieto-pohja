"""Versioitu julkaisu S3-yhteensopivaan bucketiin (esim. Cloudflare R2): versiot, arkisto ja katalogi.

Jokaisesta tuotteesta ``<etuliite>_<tuote>.gpkg`` muodostetaan hakemisto::

    <kohde>/<tuote>/<versio>/<taso>.parquet           jokainen taso GeoParquetina (sijainnittomat taulut Parquetina)
    <kohde>/<tuote>/<versio>/<etuliite>_<tuote>.gpkg  kokonainen GeoPackage
    <kohde>/<tuote>/<versio>/<etuliite>_<tuote>*.txt|csv   attribuutio ja lokit
    <kohde>/<tuote>/<versio>/<taso>.qml               tason QGIS-tyyli, versioituu datan mukana
    <kohde>/<tuote>/versiot.json                      versioluettelo (uusin ensin, SHA-256 ja kohdemäärät)
    <kohde>/katalogi.json                             bucketin katalogi: kaikki tuotteet, tasot, nimet ja tyylit

Työnkulku lähettää ne bucketiin näin::

    arkisto/<tuote>/<versio>/   arkistoversiot – VAIN tämä etuliite vanhenee (elinkaarisääntö)
    <tuote>/uusin/              aina viimeisin versio, QGIS osoittaa tänne
    <tuote>/versiot.json        versioluettelo
    katalogi.json               katalogi: QGIS-plugin lukee tuotteet ja tasot tästä

Muuttumatonta tuotetta ei arkistoida uudelleen (``sama_sisalto``). Katalogi kootaan kaikkien tuotteiden
uusimmista versioista (tämän ajon tuotteet ja ``--edelliset``), joten se on ajan tasalla, vaikka ajo vie
vain osan tuotteista. Asetukset (etuliite, säilytysaika, tuotteiden kuvaukset) ovat projektin
``config/julkaisu.yaml``-tiedostossa ja tasojen näyttönimet ``qgis/tasot.json``-tiedostossa.

Kirjasto ei oleta omaa sijaintiaan (ADR 0004): polut annetaan argumentteina, ja oletukset ovat suhteessa
työhakemistoon (projektin juuri). Aja: ``python -m paikka.julkaisu <tuotekansio> <kohde> [--edelliset <kansio>]``
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path

import geopandas as gpd
import pyogrio

from paikka import lahteet, vienti
from paikka.rakenne import (
    AIKAVYOHYKE,
    ARKISTO,
    ASETUKSET,
    JULKAISUT,
    KATALOGI,
    SAILYTYS_PAIVAA,
    lue_asetukset,
    lue_sailytys,
)

LISATIEDOSTOT = ("*.txt", "*.csv")
# Oletuspolut suhteessa työhakemistoon (projektin juuri).
TYYLIT = Path("qgis") / "tyylit"
TASOT_JSON = Path("qgis") / "tasot.json"
REKISTERI = Path("config") / "lahteet.yaml"
WMS_VALINNAISET = ("ryhma", "tausta", "mittakaava_loitoin", "mittakaava_tarkin", "nakyvissa")
TASO_VALINNAISET = ("ryhma", "nakyvissa")  # tasot.jsonista katalogin tasoille
KATALOGIN_MUOTO = 1  # kasvatetaan, jos rakenne muuttuu rikkovasti

logger = logging.getLogger(__name__)


def versiotunnus(hetki: datetime | None = None) -> str:
    """Versiotunnus Suomen aikaa, esim. '2026-11-18_0027'. Lajittuu aikajärjestykseen."""
    return (hetki or datetime.now(AIKAVYOHYKE)).astimezone(AIKAVYOHYKE).strftime("%Y-%m-%d_%H%M")


def voimassa(versio: str, nyt: datetime, sailytys_paivaa: int = SAILYTYS_PAIVAA) -> bool:
    """Onko arkistoversio vielä säilytysajan sisällä. Tuntematon muoto säilytetään."""
    try:
        julkaistu = datetime.strptime(versio, "%Y-%m-%d_%H%M").replace(tzinfo=AIKAVYOHYKE)
    except ValueError:
        return True
    return (nyt - julkaistu).days < sailytys_paivaa


def sha256(polku: Path) -> str:
    """Tiedoston SHA-256, luetaan 1 Mt:n paloissa (ei koko tiedostoa muistiin)."""
    tiiviste = hashlib.sha256()
    with polku.open("rb") as f:
        for pala in iter(lambda: f.read(1 << 20), b""):
            tiiviste.update(pala)
    return tiiviste.hexdigest()


def sama_sisalto(tiedostot: list[dict], edellinen: dict | None, gpkg_nimi: str) -> bool:
    """Onko versio sisällöltään sama kuin edellinen.

    Verrataan kaikkien tiedostojen tiivisteitä paitsi kokonaisen GeoPackagen, jonka tavut muuttuvat joka ajossa
    (aikaleimat), vaikka tasot olisivat samat. Tasot ovat mukana Parquetina, joten muutos näkyy niissä.
    Puuttuva tai tiivisteetön edellinen versio tulkitaan muuttuneeksi.
    """
    if not edellinen or not edellinen.get("tiedostot"):
        return False

    def tiivisteet(kuvaukset: list[dict]) -> dict[str, str | None]:
        return {t["tiedosto"]: t.get("sha256") for t in kuvaukset if t["tiedosto"] != gpkg_nimi}

    uudet, vanhat = tiivisteet(tiedostot), tiivisteet(edellinen["tiedostot"])
    return bool(uudet) and None not in vanhat.values() and uudet == vanhat


def valmistele_tuote(
    gpkg: Path,
    kohde: Path,
    versio: str,
    edellinen_luettelo: Path | None = None,
    tyylit: Path | None = TYYLIT,
    etuliite: str = "",
    sailytys_paivaa: int = SAILYTYS_PAIVAA,
) -> dict | None:
    """Kirjoita yhden tuotteen versiohakemisto ja päivitä versioluettelo.

    Tason tyyli ``<tyylit>/<taso>.qml`` kopioidaan versioon, jos se on olemassa, ja tason kuvaukseen
    tulee ``tyyli``. Näin arkistoversio ja jäädytetty release saavat oman aikansa tyylin.

    Jos sisältö on sama kuin edellisessä versiossa (``sama_sisalto``), uutta versiota ei tehdä: tuotteen
    kansio poistetaan kohteesta, joten työnkulku ei lähetä sitä, ja ``uusin/`` ja ``versiot.json`` pysyvät
    ennallaan. Näin muuttumaton tuote ei kasvata arkistoa.

    Args:
        etuliite: tuotetiedostojen nimen alku (``<etuliite>_<tuote>.gpkg``), joka ei kuulu tuotteen nimeen.
        sailytys_paivaa: arkiston säilytysaika; vanhemmat versiot poistuvat luettelosta.

    Returns:
        Uuden version kuvaus (sama, joka lisätään versiot.json-tiedostoon), tai None, jos sisältö ei muuttunut.

    Raises:
        ValueError: Jos GeoPackagessa ei ole tasoja tai versio on jo luettelossa.
    """
    tuote = gpkg.stem.removeprefix(f"{etuliite}_") if etuliite else gpkg.stem
    tuotekansio = kohde / tuote
    versiokansio = tuotekansio / versio
    versiokansio.mkdir(parents=True, exist_ok=True)

    tasot = pyogrio.list_layers(gpkg)
    if len(tasot) == 0:
        raise ValueError(f"{gpkg} ei sisällä tasoja.")

    tiedostot = []
    for taso, _geometriatyyppi in tasot:
        gdf = gpd.read_file(gpkg, layer=taso, engine="pyogrio")
        if isinstance(gdf, gpd.GeoDataFrame):
            ulos = vienti.vie_geoparquet(gdf, versiokansio / f"{taso}.parquet")
            epsg = gdf.crs.to_epsg()
        else:  # sijainniton taulu, esim. rikastuksen linkitystaulut
            ulos = vienti.vie_taulu_parquet(gdf, versiokansio / f"{taso}.parquet")
            epsg = None
        kuvaus = {"tiedosto": ulos.name, "taso": taso, "kohteita": len(gdf), "epsg": epsg}
        tyyli = tyylit / f"{taso}.qml" if tyylit else None
        if tyyli and tyyli.exists():
            shutil.copy2(tyyli, versiokansio / tyyli.name)
            kuvaus["tyyli"] = tyyli.name
        tiedostot.append(kuvaus)
    tiedostot += [{"tiedosto": t["tyyli"]} for t in list(tiedostot) if "tyyli" in t]

    # Esim. x_kiinteistot_rikastus.* kuuluu omaan tuotteeseensa, ei x_kiinteistot-tuotteeseen.
    pidemmat = [m.stem for m in gpkg.parent.glob(f"{gpkg.stem}_*.gpkg")]
    lisat = (
        m
        for kuvio in LISATIEDOSTOT
        for m in gpkg.parent.glob(f"{gpkg.stem}{kuvio}")
        if not any(m.name.startswith(f"{pidempi}.") or m.name.startswith(f"{pidempi}_") for pidempi in pidemmat)
    )
    kopioitavat = [gpkg, *lisat]
    for lahde in kopioitavat:
        shutil.copy2(lahde, versiokansio / lahde.name)
        tiedostot.append({"tiedosto": lahde.name})

    for kuvaus in tiedostot:
        polku = versiokansio / kuvaus["tiedosto"]
        kuvaus.update(koko_tavua=polku.stat().st_size, sha256=sha256(polku))

    luettelo: list[dict] = []
    if edellinen_luettelo and edellinen_luettelo.exists():
        luettelo = json.loads(edellinen_luettelo.read_text(encoding="utf-8"))
    if any(v["versio"] == versio for v in luettelo):
        raise ValueError(f"Versio {versio} on jo julkaistu tuotteelle {tuote}.")
    if sama_sisalto(tiedostot, luettelo[0] if luettelo else None, gpkg.name):
        shutil.rmtree(versiokansio)
        if not any(tuotekansio.iterdir()):
            tuotekansio.rmdir()
        logger.info("%s: ei muutoksia versioon %s, uutta versiota ei tehdä", tuote, luettelo[0]["versio"])
        return None

    nyt = datetime.now(AIKAVYOHYKE)
    uusi = {
        "versio": versio,
        "polku": f"{ARKISTO}/{tuote}/{versio}/",
        "julkaistu": nyt.isoformat(timespec="seconds"),
        "tiedostot": tiedostot,
    }
    # Säilytysajan ylittäneet versiot poistuvat luettelosta samaan tahtiin kuin elinkaarisääntö poistaa ne.
    luettelo = [uusi, *(v for v in luettelo if voimassa(v["versio"], nyt, sailytys_paivaa))]
    (tuotekansio / "versiot.json").write_text(json.dumps(luettelo, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("%s %s: %d tiedostoa", tuote, versio, len(tiedostot))
    return uusi


def lue_luettelot(*kansiot: Path | None) -> dict[str, list[dict]]:
    """Lue ``<kansio>/<tuote>/versiot.json``-luettelot. Myöhempi kansio korvaa aiemman saman tuotteen."""
    luettelot: dict[str, list[dict]] = {}
    for kansio in kansiot:
        if not kansio or not kansio.exists():
            continue
        for polku in sorted(kansio.glob("*/versiot.json")):
            if polku.parent.name in (ARKISTO, JULKAISUT):
                continue
            luettelo = json.loads(polku.read_text(encoding="utf-8"))
            if luettelo:
                luettelot[polku.parent.name] = luettelo
    return luettelot


def kokoa_katalogi(
    luettelot: dict[str, list[dict]],
    asetukset: dict,
    tasoluettelo: dict,
    rekisteri: dict[str, lahteet.Lahde],
    hetki: datetime | None = None,
) -> dict:
    """Bucketin katalogi: tuotteet uusimpine versioineen, tasot näyttönimineen ja tyyleineen, WMS- ja PostGIS-tasot.

    Polut ovat suhteessa bucketin juureen. Tuotteet ovat asetusten järjestyksessä, ja asetuksista
    puuttuvat tuotteet tulevat loppuun tunnisteellaan nimettyinä.

    Raises:
        KeyError: Jos asetuksissa viitataan lähteeseen, jota ei ole rekisterissä.
    """
    nimet: dict[tuple[str, str], str] = {}
    ryhmitys: dict[tuple[str, str], dict] = {}  # tasoryhmä ja näkyvyys
    jarjestys_json: dict[tuple[str, str], int] = {}  # tasot tuotteen sisällä tasot.jsonin järjestyksessä
    wms = []
    for t in tasoluettelo.get("tasot", []):
        if t.get("tyyppi") == "wms":
            lahde = rekisteri[t["lahde"]]
            wms.append(
                {
                    "nimi": t["nimi"],
                    "url": t["url"],
                    "wms_taso": t["wms_taso"],
                    "peittavyys": t.get("peittavyys", 1.0),
                    "attribuutio": lahde.attribuutio,
                    "lisenssi": lahde.lisenssi,
                    # Valinnaiset: QGISin ryhmä (polku /-merkein), taustakartta tasopuun alimmaksi,
                    # mittakaavarajat (QGISin minimum- ja maximumScale) ja näkyvyys lisättäessä.
                    **{a: t[a] for a in WMS_VALINNAISET if a in t},
                }
            )
        elif "/uusin/" in t["url"]:
            tuote, taso = t["url"].split("/uusin/")[0].rsplit("/", 1)[1], t["url"].rsplit("/", 1)[1]
            avain = (tuote, taso.removesuffix(".parquet"))
            nimet[avain] = t["nimi"]
            ryhmitys[avain] = {a: t[a] for a in TASO_VALINNAISET if a in t}
            jarjestys_json[avain] = len(jarjestys_json)

    maaritellyt = asetukset.get("tuotteet", {})
    jarjestys = [t for t in maaritellyt if t in luettelot] + sorted(t for t in luettelot if t not in maaritellyt)
    tuotteet = []
    for tuote in jarjestys:
        uusin = luettelot[tuote][0]
        maaritys = maaritellyt.get(tuote, {})
        lahde_idt = maaritys.get("lahteet", [])
        tasot = [
            {
                "taso": t["taso"],
                "nimi": nimet.get((tuote, t["taso"]), t["taso"]),
                "tiedosto": t["tiedosto"],
                "taulu": t.get("epsg") is None,
                "epsg": t.get("epsg"),
                "kohteita": t.get("kohteita"),
                "tyyli": t.get("tyyli"),
                **ryhmitys.get((tuote, t["taso"]), {}),
            }
            for t in sorted(
                (t for t in uusin["tiedostot"] if "taso" in t),
                key=lambda t: jarjestys_json.get((tuote, t["taso"]), len(jarjestys_json)),
            )
        ]
        tuotteet.append(
            {
                "tuote": tuote,
                "nimi": maaritys.get("nimi", tuote),
                "kuvaus": maaritys.get("kuvaus", ""),
                "attribuutio": "; ".join(dict.fromkeys(rekisteri[i].attribuutio for i in lahde_idt)),
                "lisenssi": ", ".join(dict.fromkeys(rekisteri[i].lisenssi for i in lahde_idt)),
                "versio": uusin["versio"],
                "julkaistu": uusin.get("julkaistu"),
                "uusin": f"{tuote}/uusin/",
                "versiot": f"{tuote}/versiot.json",
                "tasot": tasot,
            }
        )
    # Tietokannan tasot (valinnainen): plugin lisää ne ryhmiin; tyylit tyylituotteen uusimmasta versiosta.
    postgis = [
        {
            "kokonaisuus": tunniste,
            "nimi": m.get("nimi", tunniste),
            "kuvaus": m.get("kuvaus", ""),
            "attribuutio": "; ".join(dict.fromkeys(rekisteri[i].attribuutio for i in m.get("lahteet", []))),
            "lisenssi": ", ".join(dict.fromkeys(rekisteri[i].lisenssi for i in m.get("lahteet", []))),
            "skeema": m["skeema"],
            "ryhma": m.get("ryhma", ""),
            "epsg": m.get("epsg") or asetukset.get("projektin_epsg"),
            "tyylit": f"{m['tyylituote']}/uusin/" if m.get("tyylituote") else None,
            "ryhmittely": m["ryhmittely"],
            "ryhmat": [{"arvo": arvo, "nimi": nimi} for arvo, nimi in m["ryhmat"].items()],
            "tasot": [{"taulu": taulu, "nimi": nimi, "tyyli": f"{taulu}.qml"} for taulu, nimi in m["tasot"].items()],
        }
        for tunniste, m in (asetukset.get("postgis") or {}).items()
    ]
    return {
        "muoto": KATALOGIN_MUOTO,
        "otsikko": asetukset.get("otsikko", ""),
        "projektin_epsg": asetukset.get("projektin_epsg"),
        "teemat": list(asetukset.get("teemat") or []),  # ylimpien tasoryhmien järjestys
        "paivitetty": (hetki or datetime.now(AIKAVYOHYKE)).isoformat(timespec="seconds"),
        # Polkumallit: plugin korvaa {tuote}, {versio} ja {julkaisu}. Julkaisut löytyvät listaamalla julkaisut/.
        "polut": {
            "uusin": "{tuote}/uusin/",
            "versiot": "{tuote}/versiot.json",
            "arkisto": f"{ARKISTO}/{{tuote}}/{{versio}}/",
            "julkaisu": f"{JULKAISUT}/{{julkaisu}}/{{tuote}}/",
            "julkaisun_kuvaus": f"{JULKAISUT}/{{julkaisu}}/julkaisu.json",
        },
        "tuotteet": tuotteet,
        "wms": wms,
        "postgis": postgis,
    }


def kirjoita_katalogi(
    kohde: Path,
    edelliset: Path | None,
    asetukset: dict,
    tasot_json: Path = TASOT_JSON,
    rekisteri: Path = REKISTERI,
) -> Path:
    """Kokoa katalogi edellisistä ja tämän ajon luetteloista ja kirjoita ``<kohde>/katalogi.json``."""
    tasoluettelo = json.loads(tasot_json.read_text(encoding="utf-8")) if tasot_json.exists() else {}
    katalogi = kokoa_katalogi(
        lue_luettelot(edelliset, kohde), asetukset, tasoluettelo, lahteet.lataa_rekisteri(rekisteri)
    )
    polku = kohde / KATALOGI
    polku.write_text(json.dumps(katalogi, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Katalogi: %d tuotetta, %d WMS-tasoa", len(katalogi["tuotteet"]), len(katalogi["wms"]))
    return polku


def main(argv: list[str] | None = None) -> int:
    """Komentorivi: valmistele kaikki tuotekansion ``<etuliite>_*.gpkg``-tuotteet ja katalogi."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("tuotekansio", type=Path, help="Julkaisuajon tuotteet (GeoPackage ja sivutiedostot)")
    p.add_argument("kohde", type=Path, help="Hakemisto, joka lähetetään bucketin juureen")
    p.add_argument("--edelliset", type=Path, help="Bucketista ladatut aiemmat versiot.json-tiedostot (sama rakenne)")
    p.add_argument("--versio", default=versiotunnus())
    p.add_argument("--asetukset", type=Path, default=ASETUKSET, help=f"Julkaisun asetukset (oletus: {ASETUKSET})")
    p.add_argument("--tyylit", type=Path, default=TYYLIT, help=f"Tasojen tyylit (oletus: {TYYLIT})")
    p.add_argument("--tasot", type=Path, default=TASOT_JSON, help=f"Tasojen näyttönimet (oletus: {TASOT_JSON})")
    p.add_argument("--rekisteri", type=Path, default=REKISTERI, help=f"Lähderekisteri (oletus: {REKISTERI})")
    a = p.parse_args(argv)

    asetukset = lue_asetukset(a.asetukset)
    etuliite = asetukset.get("etuliite", "")
    sailytys = lue_sailytys(asetukset)
    kuvio = f"{etuliite}_*.gpkg" if etuliite else "*.gpkg"
    tuotteet = sorted(a.tuotekansio.glob(kuvio))
    if not tuotteet:
        logger.error("Tuotekansiossa %s ei ole %s-tiedostoja.", a.tuotekansio, kuvio)
        return 1
    for gpkg in tuotteet:
        tuote = gpkg.stem.removeprefix(f"{etuliite}_") if etuliite else gpkg.stem
        edellinen = a.edelliset / tuote / "versiot.json" if a.edelliset else None
        valmistele_tuote(gpkg, a.kohde, a.versio, edellinen, a.tyylit, etuliite, sailytys)
    kirjoita_katalogi(a.kohde, a.edelliset, asetukset, a.tasot, a.rekisteri)
    print(a.versio)  # työnkulku lukee versiotunnuksen
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", stream=sys.stderr)
    sys.exit(main())
