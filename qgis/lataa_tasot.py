"""Lataa julkaistut tasot QGISiin suoraan URL-osoitteista ja käytä repon tyylejä.

Käyttö (QGIS 3.44): Lisäosat → Python-konsoli → Näytä editori → Avaa tämä tiedosto → Suorita.
Tasot luetaan tiedostosta ``tasot.json`` tämän skriptin vieressä. Jos QGIS ei tunnista
skriptin sijaintia, aseta ASETUKSET-muuttujaan polku käsin.

Aineistoja ei ladata koneelle: QGIS lukee GeoParquetin ja COG:n URL:sta (GDAL /vsicurl/) tai yksityisestä
bucketista (/vsis3/, lukutunnus QGISin ympäristömuuttujissa, ks. qgis/README.md).
Kun julkaisuputki päivittää aineiston, seuraava avaus näyttää uuden version.
"""

import json
from pathlib import Path
from urllib.parse import urlencode

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsMessageLog,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
)

ASETUKSET: Path | None = None  # esim. Path(r"C:\Projektit\paikkatieto-pohja\qgis\tasot.json")
LOKI = "Paikkatieto-pohja"


def _wms_lahde(taso: dict, epsg: int) -> str:
    """Muodosta QGISin WMS-providerille lähdeosoite asetuksista."""
    parametrit = {
        "url": taso["url"],
        "layers": taso["wms_taso"],
        "styles": taso.get("styles", ""),
        "format": taso.get("format", "image/png"),
        "crs": taso.get("crs", f"EPSG:{epsg}"),
    }
    return urlencode(parametrit)


def _asetustiedosto() -> Path:
    if ASETUKSET is not None:
        return ASETUKSET
    try:
        return Path(__file__).resolve().with_name("tasot.json")
    except NameError as e:
        raise RuntimeError("Aseta ASETUKSET-muuttujaan tasot.json-tiedoston polku.") from e


def lataa() -> None:
    """Lue tasot.json ja lisää tasot nykyiseen projektiin."""
    polku = _asetustiedosto()
    asetukset = json.loads(polku.read_text(encoding="utf-8"))
    projekti = QgsProject.instance()
    projekti.setCrs(QgsCoordinateReferenceSystem(f"EPSG:{asetukset.get('projektin_epsg', 3067)}"))

    for taso in asetukset["tasot"]:
        tyyppi = taso.get("tyyppi", "vektori")
        if tyyppi == "wms":
            lahde = _wms_lahde(taso, asetukset.get("projektin_epsg", 3067))
            provider = "wms"
        else:
            lahde = taso["url"] if not taso["url"].startswith("http") else f"/vsicurl/{taso['url']}"
            provider = "gdal" if tyyppi == "rasteri" else "ogr"
        duplikaatti = any(
            kerros.source() == lahde and kerros.providerType() == provider for kerros in projekti.mapLayers().values()
        )
        if duplikaatti:
            QgsMessageLog.logMessage(f"Ohitetaan jo lisätty taso: {taso['nimi']}", LOKI, Qgis.Info)
            continue
        if tyyppi in {"rasteri", "wms"}:
            kerros = QgsRasterLayer(lahde, taso["nimi"], provider)
            if tyyppi == "wms":
                peittavyys = float(taso.get("peittavyys", 1))
                if not 0 <= peittavyys <= 1:
                    raise ValueError(f"WMS-tason peittävyyden pitää olla välillä 0–1: {taso['nimi']}")
                kerros.setOpacity(peittavyys)
        else:
            kerros = QgsVectorLayer(lahde, taso["nimi"], "ogr")
            kerros.setProviderEncoding("UTF-8")
        if not kerros.isValid():
            QgsMessageLog.logMessage(f"Tasoa ei voitu avata: {taso['nimi']} ({taso['url']})", LOKI, Qgis.Warning)
            continue
        if tyyli := taso.get("tyyli"):
            viesti, ok = kerros.loadNamedStyle(str(polku.parent / tyyli))
            if not ok:
                QgsMessageLog.logMessage(f"Tyyli epäonnistui ({tyyli}): {viesti}", LOKI, Qgis.Warning)
        projekti.addMapLayer(kerros)
        QgsMessageLog.logMessage(f"Lisätty: {taso['nimi']}", LOKI, Qgis.Info)


if __name__ == "__main__":
    lataa()
