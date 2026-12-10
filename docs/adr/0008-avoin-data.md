# ADR 0008: Valinnainen politiikka – vain avoin data, karttakuvat suoraan lähteestä

**Tila:** malli (projekti ottaa käyttöön tai hylkää) · **Päivämäärä:** 2026-12-10 · **Issue:** #15

## Konteksti
Osa rajapinnoista vaatii ylläpitäjän henkilökohtaiset tai organisaation tunnukset. Jos tuotteet jäädytetään
ja jaetaan, niiden pitää perustua aineistoon, jonka kuka tahansa saa samoilla ehdoilla. Karttakuvat (WMS)
ovat katselua varten, eikä niistä saa luokkia luotettavasti takaisin.

## Päätös (kun projekti ottaa politiikan käyttöön)
- **Vain avoimesti jaettu data.** Tunnuksia vaativia rajapintoja ei käytetä, vaikka tunnukset olisivat olemassa.
  Avoimen datan rekisteröitymisavain (esim. MML:n avoimien rajapintojen API-avain) on sallittu.
- **Karttakuvat suoraan lähteestä.** Lähdetyyppi `wms` on vain QGIS-katselua varten (`qgis/tasot.json`,
  `"tyyppi": "wms"`). Dataa ei haeta putkissa, ei tallenneta bucketiin eikä jäädytetä; `lahteet.hae()` torjuu
  `wms`-lähteen. Katalogi kuvaa WMS-tasot viittauksina (ADR 0005).
- Lähde kirjataan silti rekisteriin lisensseineen ja attribuutioineen.
- Projekti kirjaa käyttöönoton omaan CLAUDE.md:hensä (*Tämä projekti*).

## Hylätyt vaihtoehdot
- **Tunnuksia vaativa vektorirajapinta:** tuotetta ei voisi toistaa eikä jakaa avoimena.
- **WMS-kuvan tallennus rasterina:** vanhenisi, eikä siitä saa luokkia takaisin.

## Seuraukset
- WMS-tasot näkyvät QGISissa aina ajantasaisina, mutta niitä ei voi kysyä eikä liittää, eivätkä ne ole
  jäädytetyssä releasessa.
