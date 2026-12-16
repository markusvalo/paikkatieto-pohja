# Ohjeet tekoälyagentille

Tämä on paikkatietoprojektien pohja. Ylläpitäjä on maanmittari, ja työt ovat paikkatietoa,
karttoja, visualisointeja ja analyyseja julkisista lähteistä. Lopputuotteet ovat yleensä
suomeksi tai suomenkielisestä aineistosta.

## Handover: tilannekuva `docs/handover.md` (ehdoton sääntö, ei poikkeuksia)

1. **Lue ensin.** Kun olet lukenut nämä ohjeet (ja työkansion mahdollisen oman `AGENTS.md`:n), lue
   `docs/handover.md` kokonaan ennen mitään muuta toimea. Jos tiedoston tieto on ristiriidassa repon, issueiden
   tai PR:ien kanssa, todellinen tila voittaa, ja korjaat tiedoston ensimmäisenä.
2. **Päivitä heti.** Kun teet muutoksen (alla oleva lista), päivitä `docs/handover.md` heti sen jälkeen ennen
   seuraavaa toimea. Repon muutoksissa päivitys on samassa commitissa kuin muutos. Jos muutos tapahtuu repon
   ulkopuolella (esim. PR yhdistetty, ajo ajettu, release julkaistu), päivitys tehdään omana committinaan työn
   alla olevaan haaraan tai, jos sellaista ei ole, omaan haaraansa ja PR:äänsä.
3. **Mitä päivitetään:** päivämäärä ja issue/PR rivillä *Päivitetty*, tila, keskeneräinen työ, ylläpitäjää
   odottavat asiat, ympäristö sekä *Viimeisimmät muutokset* (uusin ensin, enintään 10 riviä, vanhimmat pois).
   Kirjoita lyhyesti ja tosiasioina, ja viittaa issueihin ja PR:iin. Pysyvät säännöt kuuluvat tähän tiedostoon,
   eivät handoveriin, eikä handoveriin kirjoiteta salaisuuksia eikä henkilötietoja.
4. **Tekninen varmistus** (ylläpitäjän päätös 16.12.2026): Claude Coden SessionStart-hook
   (`.claude/hooks/handover.sh`) tuo tiedoston kontekstiin session alussa, ja työnkulku *Handover*
   (`.github/workflows/handover.yml`) kaataa PR:n, joka ei muuta `docs/handover.md`:tä. Muut työkalut (Copilot,
   Codex, Cursor) lukevat tiedoston itse `AGENTS.md`:n ohjeen mukaan.
   **Uusi projekti pohjasta:** pohjasta luodun repon ensimmäinen muutos on `docs/handover.md`:n korvaaminen
   uuden projektin omalla tilalla. Pohjan tilannekuva ei kuulu projektiin, mutta tämä sääntö, hook ja työnkulku
   kuuluvat.
5. **Muutokset, joiden jälkeen `docs/handover.md` on päivitettävä:**
   - kirjaston `src/paikka` muutos, erityisesti julkinen rajapinta tai käyttäytyminen, johon projektit nojaavat
     (label `rikkova`)
   - uudelleenkäytettävän työnkulun (`vienti.yml`, `tarkistus.yml`, `jaadytys.yml`) tai sen esimerkin muutos,
     koska projektit kutsuvat niitä pohjan tagilla
   - putken, testien, CI:n, `pixi.toml`:n, `config/`-tiedoston, QGIS-tyylin tai -skriptin tai verkkokatselimen (`web/`)
     muutos
   - ADR:n, vaatimuksen, menetelmäkuvauksen, `README-malli.md`:n, README:n tai agenttiohjeiden muutos
   - issue avattu, suljettu tai siirretty toiseen milestoneen, milestone luotu tai suljettu
   - PR avattu, yhdistetty, suljettu tai jumissa (CI kaatuu, konflikti, odottaa ylläpitäjää)
   - Release-valmistelu tai uusi tagi ja GitHub Release (projektit voivat ottaa sen käyttöön)
   - projektista tullut korjaus- tai ominaisuustarve, joka kuuluu pohjaan (yleishyödylliset korjaukset tehdään tänne)
   - ylläpitäjän päätös, linjaus tai käytäntö (myös keskustelussa tehty)
   - ylläpitäjältä tarvitaan toimenpide, tai aiemmin tarvittu toimenpide on tehty
   - havaittu vika, este tai riski, myös jos se kirjataan issueksi
   - työ jää kesken: istunto päättyy, työ siirretään toiselle tai odottaa jotain

## Ehdottomat säännöt

1. **Koordinaattijärjestelmä on aina tiedossa.** Älä koskaan arvaa tai aseta CRS:ää
   (`set_crs`) ilman lähteen dokumentaatiota. Muunna vain `paikka.crs.muunna()`-funktiolla.
2. **Sallitut järjestelmät** (ks. `docs/adr/0001-koordinaattijarjestelmat.md`):
   | Käyttö | Järjestelmä |
   |---|---|
   | Pääkaupunkiseutu, tontti- ja korttelitaso | ETRS-GK25FIN, **EPSG:3879** |
   | Koko Suomi, kunta- ja maakuntataso (oletus) | ETRS-TM35FIN, **EPSG:3067** |
   | Eurooppa-tason analyysi | ETRS89-LAEA, **EPSG:3035** |
   | Jakelu: Power BI, GeoJSON, verkko | WGS84, **EPSG:4326** |
   | Vain verkkotiilet | Web Mercator, EPSG:3857 |
   | Korkeudet | N2000, EPSG:3900 |
   - Pinta-alat, pituudet ja etäisyydet lasketaan **aina metrisessä** järjestelmässä,
     ei koskaan WGS84:ssä eikä Web Mercatorissa.
   - GK25FIN kattaa vain 24,5–25,5° itää. Jos aineisto ulottuu sen ulkopuolelle, käytä TM35FIN:ää.
   - KKJ- (EPSG:2391–2394, 3346) ja vanhat GK-kaistat muunnetaan heti hakuvaiheessa.
3. **Akselijärjestys:** koodissa aina x=itä/lon, y=pohjoinen/lat. EPSG:3879, 3035 ja 4326 ovat
   EPSG:n määritelmässä pohjoinen ensin, ja WFS 2.0 / OGC API (crs-parametri) voivat palauttaa
   ne niin. `lahteet.hae()` korjaa tämän automaattisesti; tarkista käsin haetut aineistot
   `crs.korjaa_akselit_tarvittaessa()`-funktiolla.
4. **Merkistö:** kaikki tiedostot UTF-8 ja NFC. Avaa tekstitiedostot aina `encoding="utf-8"`.
   Tuntemattomat tiedostot luetaan `merkisto.lue_teksti()`-funktiolla. CSV Exceliin ja
   Power BI:hin `merkisto.kirjoita_csv()` (UTF-8 BOM). Mojibakea (`Ã¤`, `Ã¶`) ei koskaan
   korjata hiljaa: se raportoidaan ja korjataan tietoisesti (`merkisto.korjaa_mojibake()`, tai jos arvoa ei voi
   palauttaa, `merkisto.tyhjenna_mojibake()`, joka palauttaa lokin raportoitavaksi).
5. **Suomalainen lajittelu:** `sorted(..., key=merkisto.suomi_lajitteluavain)` (å, ä, ö z:n jälkeen).
6. **Lisenssit:** jokainen lähde on kuvattu `config/lahteet.yaml`-tiedostossa lisenssin ja
   attribuution kanssa. Uutta lähdettä ei käytetä ennen kuin se on lisätty rekisteriin.
   OpenStreetMap (ODbL) sisältää jakamisvelvoitteen: ilmoita aina, jos sitä yhdistetään muuhun aineistoon.
7. **Henkilötiedot:** kiinteistöjen omistajatiedot, henkilöiden osoitteet ja tarkat
   sijaintihistoriat eivät kuulu tähän repoon. Aggregoi (ruudut, alueet) ennen julkaisua.
   Projekti voi tarkentaa sääntöä omassa *Tämä projekti* -osiossaan ylläpitäjän päätöksellä, esim. sallia
   luokittelutason tiedon (omistajaluokka ilman omistajan yksilöintiä) tai yli 100 vuotta vanhat
   arkistoaineistot. Ilman kirjattua päätöstä pohjan tiukka sääntö on voimassa.
8. **Salaisuudet:** API-avaimet vain ympäristömuuttujista. Ei koskaan koodiin, lokiin tai metatietoihin.
9. **Raakadataa ei muokata.** `data/raw` → `data/processed` → `data/products`.
   Data ei kuulu Gitiin (ks. `.gitignore`).

## Mittakaavat

Tontista (~10 m, millimetritarkkuus) koko Suomeen (~1 200 km) ja joskus Eurooppaan.
- Tonttitasolla geometrioiden tarkkuus on olennainen: älä yksinkertaista, älä pyöristä analyysissä.
- Koko Suomen aineistoissa käytä GeoParquetia ja DuckDB Spatialia, ja rajaa bboxilla jo haussa.
- Lopputuotteissa koordinaatit pyöristetään: `crs.pyorista()` (1 mm / ~1 cm).
- Visualisoinnissa yleistä mittakaavan mukaan (tippecanoe hoitaa tiilet).

## Työnkulku

- Ympäristö: `pixi install`, testit `pixi run test`, linttaus `pixi run lint`.
- Komentorivi: `pixi run paikka --help`.
- Jokainen uusi analyysi tai putki saa testin. Testit eivät käytä verkkoa.
- Aineisto tarkistetaan aina ennen vientiä: `tarkistus.varmista(tarkistus.tarkista(gdf, ...))`.
- Vaatimukset: `docs/vaatimukset/`, arkkitehtuuripäätökset: `docs/adr/` (uusi päätös pohjasta `docs/adr/_pohja.md`),
  menetelmäkuvaukset: `docs/menetelmat/`.
- Uuden lähteen kokoelma, CRS-tuki ja kentät tarkistetaan ennen putken kirjoittamista: `pixi run paikka kokoelmat <lähde>`.
- Kiinteistötunnukset käsitellään `paikka.kiinteisto`-moduulilla (14 numeroa, esitysmuoto, laji), trendit ja
  keskittymät `paikka.tilastot`-moduulilla (menetelmät: `docs/menetelmat/trendit-ja-keskittymat.md`).
- `src/paikka` on versioitu kirjasto, jota projektit käyttävät git-tagilla (ADR 0004). Pidä se
  geneerisenä: ei projektikohtaisia arvoja eikä oletuksia repon hakemistorakenteesta.
- Commitit Conventional Commits -muodossa (`feat(lahteet): …`), rungossa *miksi*.

## Tehtävät, releaset ja ajot (ADR 0007)

- **Ei PR:ää ilman issueta.** PR:ään kirjoitetaan `Closes #N`, ja sillä on sama milestone (release) ja label kuin
  issuella. Uudet ideat ja sivuhavainnot kirjataan issueiksi labelilla `idea` ilman milestonea, eikä niitä
  toteuteta kesken muun työn.
- Jokainen muutos tehdään omaan haaraansa, ja siitä avataan PR. Releasen (tagi ja GitHub Release) tekee ylläpitäjä.
- **Dokumentaatio ennen releasea:** milestonen viimeinen tehtävä on *Release-valmistelu vX.Y.Z*
  `docs/release-tarkistuslista.md`:n mukaan omassa PR:ssään, ja PR:ään kirjoitetaan raportti (mitä tarkistettiin,
  mitä muutettiin, mitä jäi auki). Älä kehota julkaisemaan releasea ennen kuin tämä PR on yhdistetty.
- **Skriptit ajetaan repon juuresta moduuleina** (`python -m putket.<nimi>`), ja testit kattavat saman
  käynnistystavan.
- **Työnkulkujen on kaaduttava virheeseen eikä peitettävä sitä.** Esimerkiksi `echo "$(komento)"` ei kaadu: sijoita
  tulos muuttujaan (`x=$(komento)`) tai käytä `set -o pipefail`.
- **Pilvijulkaisu (ADR 0005):** jäädytettyä dataa (`julkaisut/`) ei koskaan muuteta eikä poisteta. Arkiston
  säilytysaika on `config/julkaisu.yaml`:ssa, ja sen on vastattava bucketin elinkaarisääntöä. Bucketin asetukset
  muuttaa ylläpitäjä käsin, eikä kirjoittavaa admin-tunnusta lisätä. Vienti, tarkistus ja jäädytys kutsutaan pohjan
  tagilla (`uses: …/vienti.yml@vX.Y.Z`), ei kopioina.
- **Tietokanta (valinnainen, ADR 0009):** skeemaa muutetaan vain migraatioina PR:n kautta, ajettuja migraatioita ei
  muuteta, ja putket käyttävät rajattuja rooleja, eivät pääkäyttäjätunnusta.
- **Vain avoin data (valinnainen politiikka, ADR 0008):** jos projekti ottaa sen käyttöön, tunnuksia vaativia
  rajapintoja ei käytetä, ja karttakuvat (WMS) näytetään QGISissa suoraan lähteestä tallentamatta.

## Kartografia

- Värisokeille sopivat paletit (ColorBrewer, viridis). Ei punainen–vihreä-vastakkainasettelua.
- Jokaisessa kartassa on lähde- ja lisenssiattribuutio, mittakaava ja tarvittaessa pohjoisnuoli.
- Luokittelumenetelmä (luonnolliset luokat, kvantiilit, tasavälit) perustellaan.
- Teemakartoissa normalisoi (per asukas, per km²): absoluuttiset määrät koropleetteinä johtavat harhaan.
- Tekstit ja selitteet suomeksi, desimaalierotin pilkku, tuhaterotin välilyönti (1 234,5).
- QGIS-tyylit tallennetaan `qgis/tyylit/<aineisto>.qml`.

## QGIS MCP:n kautta (kaatumisten välttäminen)

QGIS-MCP:n `execute_code` ajaa koodin QGISin pääsäikeessä, joten virheellinen kutsu kaataa koko ohjelman ja
tallentamaton työ katoaa. Säännöt perustuvat todettuihin kaatumisiin (QGIS 4, Qt6):

1. **Älä käytä osoitinta väliaikaisen olion sisään.** `constGet()` ja viittauksen palauttavat metodit (esim.
   `textFormat()`) jäävät roikkumaan, kun Python vapauttaa väliaikaisen olion. Sido väliolio ensin muuttujaan ja
   kopioi se: `p = f.geometry().pointOnSurface()`, `ls = QgsLegendStyle(lg.style(st)); tf = QgsTextFormat(ls.textFormat())`.
   Geometriatesteissä käytä `QgsGeometry`-metodeja (`within`, `intersects`) GEOS-moottorin sijaan.
2. **Älä poista asettelun selitteen mallista solmuja.** Rajaa selite näin: `lg.setAutoUpdateModel(False)` ja
   `rootGroup().removeLayer(taso)`.
3. **Yksi raskas muutos kutsua kohti, ja odota piirron loppumista.** Tyhjennä projekti ja lisää tasot eri kutsuissa,
   ja kutsu `iface.mapCanvas().waitWhileRendering()` ennen `clear()`- ja `write()`-kutsua. Lisää taso suoraan oikeaan
   kohtaan (`addMapLayer(taso, False)` ja `root.insertLayer(i, taso)`), älä siirrä tasoja `clone()`-ketjulla.
4. **Ei verkkohakuja eikä pitkiä silmukoita QGISissa.** Hae ja laske aineisto pixin Pythonilla, kirjoita se
   GeoPackageen ja lisää QGISiin valmis tiedosto.
5. **Jos projektissa on tallentamatonta työtä**, ehdota tallennusta ennen riskialtista kutsua.
6. **Versiot:** QGIS 3.x kaatuu, kun se lukee QGIS 4:llä tallennettuja projekteja ja asetteluja. Älä avaa niitä ilman
   käyttöliittymää ajettavalla vanhemmalla QGISilla. Qt6:ssa enumit kirjoitetaan täysin nimettyinä
   (`Qt.PenStyle.SolidLine`).
7. `execute_code`-kutsujen nimiavaruus ei säily, joten tuo luokat jokaisessa kutsussa. Kuvakaappaus otetaan vasta
   kutsujen `refreshAllLayers()` ja `waitWhileRendering()` jälkeen.

## Kun et ole varma

Kysy ennen kuin valitset koordinaattijärjestelmää, yhdistät eri lisenssien aineistoja tai
julkaiset mitään, mikä saattaa sisältää henkilötietoja.

## Komentojen tuloste (rtk)

@.claude/RTK.md
