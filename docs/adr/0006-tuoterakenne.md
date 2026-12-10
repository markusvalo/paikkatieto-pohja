# ADR 0006: Tuoterakenne – yksi GeoPackage per lähde ja päivityssykli

**Tila:** hyväksytty · **Päivämäärä:** 2026-12-10 · **Issue:** #15

## Konteksti
Projektit yhdistävät aineistoja, joilla on eri ylläpitäjät, lisenssit ja päivitystahdit. Jos kaikki
kootaan yhteen tiedostoon, yhden lähteen katko tai lisenssiehto koskee koko tuotetta, ja jokainen ajo
muuttaa kaiken.

## Päätös
- **Yksi tuote per lähde ja päivityssykli:** `<etuliite>_<tuote>.gpkg`, jossa yksi tai useampi taso. Etuliite on
  projektin tunnus (`config/julkaisu.yaml`), ja tuotteen nimi on kansion nimi bucketissa (ADR 0005).
- **Eri lisenssi, eri tuote.** Jakamisvelvoitteinen aineisto (esim. OpenStreetMap, ODbL) ja siitä johdettu
  aineisto ovat omana tuotteenaan, jotta velvoite ei leviä muihin.
- **Johdetut taulut erikseen:** sijainnittomat linkitystaulut (esim. `<etuliite>_<tuote>_rikastus.gpkg`) sisältävät
  vain lähdetuotteista laskettavaa tietoa, eivät raakadataa. Liitosavain dokumentoidaan vaatimukseen.
- **Jokaisella tuotteella** on oma putkensa, tarkistuksensa (`tarkistus.varmista`) ja raporttinsa
  `<etuliite>_<tuote>.txt` (lähde, attribuutio, lisenssi, kohdemäärät, poikkeamat).
- Harvoin päivittyvällä tai raskaalla lähteellä voi olla oma työnkulkunsa ja syklinsä.

## Hylätyt vaihtoehdot
- **Yksi kokoava GeoPackage:** helppo jakaa, mutta katko, lisenssi ja versio koskevat kaikkea. Jos jakeluun
  tarvitaan yksi tiedosto, se kootaan putken lopussa erillisenä jakeluversiona.

## Seuraukset
- Tuotteet ovat toisistaan riippumattomia: muuttumaton tuote ei kasvata arkistoa eikä releasea (ADR 0005).
- QGISissa liitokset tehdään tuotteiden välillä dokumentoidulla avaimella.
- Tuotteen nimi on osa julkista polkua. Sen muutos on rikkova muutos (label `rikkova`).
