"""QGIS-tyylien eheys ja lataa_tasot.py:n WMS-lähteen muodostus."""

from __future__ import annotations

import importlib.util
import json
import sys
import types
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import parse_qs

from paikka import julkaisu, lahteet
from paikka.rakenne import lue_asetukset

JUURI = Path(__file__).resolve().parents[1]


def _lataaja():
    qgis = types.ModuleType("qgis")
    core = types.ModuleType("qgis.core")
    for nimi in (
        "Qgis",
        "QgsCoordinateReferenceSystem",
        "QgsMessageLog",
        "QgsProject",
        "QgsRasterLayer",
        "QgsVectorLayer",
    ):
        setattr(core, nimi, type(nimi, (), {}))
    qgis.core = core
    sys.modules["qgis"] = qgis
    sys.modules["qgis.core"] = core
    spec = importlib.util.spec_from_file_location("test_lataa_tasot", JUURI / "qgis" / "lataa_tasot.py")
    assert spec and spec.loader
    moduuli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(moduuli)
    return moduuli


def test_qml_tyylit_ovat_kelvollisia_ja_niissa_on_symboli() -> None:
    tyylit = list((JUURI / "qgis" / "tyylit").glob("*.qml"))
    assert tyylit
    for polku in tyylit:
        juuri = ET.parse(polku).getroot()
        assert juuri.tag == "qgis"
        assert juuri.find(".//renderer-v2") is not None
        assert juuri.findall(".//symbol/layer")
        for symboli in juuri.findall(".//symbol"):
            for ominaisuus in symboli.findall(".//Option[@name='color']"):
                assert len(ominaisuus.attrib["value"].split(",")) in {3, 4}


def test_qml_mittakaavarajat_ja_kenttaviitteet_ovat_jarkevia() -> None:
    for polku in (JUURI / "qgis" / "tyylit").glob("*.qml"):
        juuri = ET.parse(polku).getroot()
        for attribuutti in ("scaleBasedVisibility",):
            for solmu in juuri.iter():
                if attribuutti in solmu.attrib:
                    assert solmu.attrib[attribuutti] in {"0", "1"}
        for solmu in juuri.iter():
            for nimi in ("minimumScale", "maximumScale"):
                if nimi in solmu.attrib:
                    assert float(solmu.attrib[nimi]) > 0


def test_pohjan_tasoluettelosta_syntyy_katalogi() -> None:
    """Vienti lukee saman tasot.jsonin kuin lataa_tasot.py, joten esimerkki ei saa kaataa katalogia."""
    katalogi = julkaisu.kokoa_katalogi(
        {},
        lue_asetukset(JUURI / "config" / "julkaisu.yaml"),
        json.loads((JUURI / "qgis" / "tasot.json").read_text(encoding="utf-8")),
        lahteet.lataa_rekisteri(JUURI / "config" / "lahteet.yaml"),
    )
    assert katalogi["wms"] == []


def test_wms_lahde_koodaa_asetukset_qgisille() -> None:
    lataaja = _lataaja()
    lahde = parse_qs(
        lataaja._wms_lahde(
            {"url": "https://example.org/ows?service=WMS", "wms_taso": "tausta,rajat", "peittavyys": 0.5},
            3879,
        )
    )
    assert lahde["url"] == ["https://example.org/ows?service=WMS"]
    assert lahde["layers"] == ["tausta,rajat"]
    assert lahde["crs"] == ["EPSG:3879"]
    assert lahde["format"] == ["image/png"]


def test_wms_lataus_asettaa_peittavyyden_ja_ohittaa_tuplan(tmp_path: Path) -> None:
    lataaja = _lataaja()
    asetustiedosto = tmp_path / "tasot.json"
    asetustiedosto.write_text(
        '{"projektin_epsg":3879,"tasot":[{"nimi":"WMS","url":"https://example.org/ows",'
        '"wms_taso":"tausta","tyyppi":"wms","peittavyys":0.4}]}',
        encoding="utf-8",
    )
    lisatyt = []

    class Kerros:
        def __init__(self, lahde, nimi, provider):
            self.lahde, self.provider = lahde, provider
            self.opacity = 1

        def isValid(self):  # noqa: N802 - QGIS API
            return True

        def source(self):
            return self.lahde

        def providerType(self):  # noqa: N802 - QGIS API
            return self.provider

        def setOpacity(self, arvo):  # noqa: N802 - QGIS API
            self.opacity = arvo

    class Projekti:
        def setCrs(self, _crs):  # noqa: N802 - QGIS API
            pass

        def mapLayers(self):  # noqa: N802 - QGIS API
            return {str(i): kerros for i, kerros in enumerate(lisatyt)}

        def addMapLayer(self, kerros):  # noqa: N802 - QGIS API
            lisatyt.append(kerros)

    lataaja.ASETUKSET = asetustiedosto
    lataaja.QgsProject.instance = staticmethod(Projekti)
    lataaja.QgsRasterLayer = Kerros
    lataaja.QgsCoordinateReferenceSystem = lambda _epsg: object()
    lataaja.QgsMessageLog.logMessage = lambda *_args: None
    lataaja.Qgis.Warning, lataaja.Qgis.Info = 1, 0

    lataaja.lataa()
    lataaja.lataa()
    assert len(lisatyt) == 1
    assert lisatyt[0].opacity == 0.4
