# QGIS-tiedostot

Nämä toimivat työkoneen QGIS 3.44:ssä ilman lisäasennuksia.

| Tiedosto | Mitä se tekee |
|---|---|
| `lataa_tasot.py` | Lisää vektori-, rasteri- ja WMS-tasot projektiin; asetukset ovat tiedostossa `tasot.json`. |
| `processing/tarkista_aineisto.py` | Processing-työkalu, joka tarkistaa CRS:n, GK25-akselit, geometriat ja ääkköset. |
| `tyylit/*.qml` | Tasojen tyylit. Tallenna QGISissa: *Tason ominaisuudet → Tyyli → Tallenna tyyli → QGIS-tasotyylitiedosto*. |
| `mallit/*.model3` | Processing-mallit (graafinen mallintaja). |

## Työnkulku tekoälyagentin kanssa

1. Agentti (Codespaces tai Claude Code verkossa) kirjoittaa tyylin, mallin tai PyQGIS-skriptin tähän kansioon.
2. Lataat repon ZIP-tiedostona (*Code → Download ZIP*) tai pelkän tiedoston GitHubista.
3. Avaat tiedoston QGISissa. Jos skripti kaatuu, liitä virheilmoitus (*Näytä → Paneelit →
   Lokiviestit*) agentille.
4. Kun tyyli on viimeistelty QGISissa, tallenna se `.qml`-tiedostoksi ja vie takaisin repoon.
   Näin agentti näkee muutoksesi.

## Huomioita

- `/vsicurl/` toimii vain julkisille URL-osoitteille. Muuta kuin avointa dataa ei pidä
  viedä julkiseen bucketiin.
- Versioidut tuotteet ovat yksityisessä bucketissa (ADR 0005), ja `tasot.json` osoittaa niihin poluilla
  `/vsis3/<bucket>/<tuote>/uusin/<taso>.parquet`. Aseta lukutunnus kerran: *Asetukset → Valinnat → Järjestelmä →
  Ympäristö*, ja käynnistä QGIS uudelleen. Esimerkki Cloudflare R2:lle:

  | Muuttuja | Arvo |
  |---|---|
  | `AWS_ACCESS_KEY_ID` | lukutunnuksen Access Key ID (Object Read only, vain tämä bucket) |
  | `AWS_SECRET_ACCESS_KEY` | lukutunnuksen Secret Access Key |
  | `AWS_S3_ENDPOINT` | `<Account ID>.r2.cloudflarestorage.com` (ilman `https://`) |
  | `AWS_REGION` | `auto` |
  | `AWS_VIRTUAL_HOSTING` | `FALSE` |
- WMS-taso lisätään `tasot.json`-tiedostoon näin. Samat kentät luetaan myös bucketin katalogiin, joten `lahde` on
  `config/lahteet.yaml`-rekisterin tunniste (`tyyppi: wms`), ja ilman sitä *Vienti* kaatuu:

  ```json
  {
    "nimi": "<näyttönimi>",
    "tyyppi": "wms",
    "lahde": "<lähteen tunniste rekisterissä>",
    "url": "<palvelun osoite>",
    "wms_taso": "<palvelun tason nimi>",
    "peittavyys": 0.7
  }
  ```

  `lataa_tasot.py` lukee lisäksi valinnaiset kentät `styles`, `format` (oletus `image/png`) ja `crs` (oletus
  projektin EPSG). `peittavyys` on välillä 0–1. WMS näytetään suoraan lähteestä, eikä sitä tallenneta bucketiin.
- Jos ääkköset näkyvät väärin vanhassa Shapefilessa: *Ominaisuudet → Lähde → Datan
  koodaus*. Kokeile ensin UTF-8 ja sitten Windows-1252.
- Skriptejä ei ole ajettu QGISissa ennen julkaisua. Python-paketin testit eivät kata niitä.
