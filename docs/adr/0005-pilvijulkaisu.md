# ADR 0005: Versioitu pilvijulkaisu S3-yhteensopivaan bucketiin

**Tila:** hyväksytty · **Päivämäärä:** 2026-12-10 · **Issue:** #20, #21, #22

## Konteksti
Tuotteiden pitää olla versioituina paikassa, josta QGIS lukee ne suoraan ilman erillistä latausta
ja ilman lisäasennuksia. Ilmaistasot ovat pieniä (esim. Cloudflare R2: 10 Gt koko tilille), joten
rakenteen on kestettävä toistuvat ajot ilman, että tila täyttyy. Sama rakenne halutaan kaikkiin
pohjasta luotuihin projekteihin, jotta lukija (QGIS-plugin) ei tarvitse projektikohtaista tietoa.

## Päätös
- **Palvelu:** mikä tahansa S3-yhteensopiva bucket. Esimerkkinä Cloudflare R2, koska tiedonsiirrosta
  ei peritä maksua. Bucket on yksityinen, ja jokaisella projektilla on oma bucketinsa.
- **Muoto:** jokainen taso GeoParquetina etälukua varten (sijainnittomat taulut Parquetina, GeoPackage on
  hidas etäkäytössä) ja lisäksi kokonainen GeoPackage sekä sivutiedostot (`.txt`, `.csv`).
- **Rakenne** (`paikka.rakenne`):

  | Polku | Sisältö | Vanhenee |
  |---|---|---|
  | `<tuote>/uusin/` | aina viimeisin versio, QGIS osoittaa tänne | ei |
  | `<tuote>/versiot.json` | versioluettelo uusin ensin (SHA-256, koko, kohdemäärät) | ei |
  | `arkisto/<tuote>/<versio>/` | arkistoversiot | **kyllä**, `sailytys_paivaa` |
  | `julkaisut/<vX.Y.Z>/` | jäädytetyt releaset ja `julkaisu.json` | ei koskaan |
  | `katalogi.json` | tuotteet, tasot, näyttönimet, tyylit, attribuutio, polkumallit | ei |

  Elinkaarisääntö rajataan vain etuliitteellä, joten vanheneva data on omassa `arkisto/`-etuliitteessään.
- **Itsekuvaava bucket:** `katalogi.json` kootaan jokaisessa viennissä kaikkien tuotteiden uusimmista
  versioista, ja jokaisen version mukana ovat tasojen QGIS-tyylit (`<taso>.qml`), joten tyyli vastaa aina
  datan versiota.
- **Tila säästyy kahdella tavalla:**
  - Muuttumatonta tuotetta ei arkistoida uudelleen. Uusi versio tehdään vain, jos jonkin tiedoston
    tiiviste muuttui. Kokonaisen GeoPackagen tiivistettä ei verrata, koska sen tavut muuttuvat joka ajossa.
  - Releasen jäädytys ei kopioi tuotetta, joka on sisällöltään sama kuin edellisessä releasessa.
    `julkaisu.json` kertoo silloin tuotteen polun (`polku`) ja releasen, johon se viittaa (`viittaus`).
    Lukijan on haettava tuotteen data `julkaisu.json`:n polusta.
- **Arkisto on puskuri, ei historia.** Pysyvä historia on `julkaisut/`. Jäädytys kopioi vanhentuneen
  arkistoversion tilalle saman version `<tuote>/uusin/`-kansiosta ja tarkistaa, ettei vienti vaihtanut
  versiota kesken kopioinnin.
- **Vienti ei ole atominen.** Se kirjoittaa kaikkien tuotteiden version `uusin/`-hakemistoihin ennen
  `versiot.json`-osoittimien päivitystä ja `katalogi.json`-tiedostoa viimeisenä. Johdonmukaista
  versiotallennetta tarvitseva lukija käyttää `versiot.json`:n yksittäisen version `polku`-arvoa
  (`arkisto/<tuote>/<versio>/`), ei muuttuvaa `uusin/`-hakemistoa.
- **Asetukset** ovat projektin `config/julkaisu.yaml`-tiedostossa (etuliite, säilytysaika, tuotteiden
  kuvaukset ja lähteet). Bucketin nimi ja tunnukset ovat repon muuttujissa ja salaisuuksissa, eivät koodissa.
- **Tunnukset:** CI:llä luku- ja kirjoitustunnus vain projektin bucketiin, QGISilla lukutunnus.
  Elinkaarisääntöjen tarkistus käyttää asetusten lukutunnusta. Kirjoittavaa admin-tunnusta ei käytetä,
  koska sitä ei voi rajata yhteen bucketiin, joten bucketin asetukset muuttaa ylläpitäjä käsin.
- **Tilapäiset R2-virheet** (#46): työnkulut ajavat jokaisen `aws s3`- ja `aws s3api`-kutsun
  `paikka.r2`:n kautta. Se yrittää tilapäisen virheen jälkeen uudelleen enintään kolme kertaa (30, 60 ja 120 s)
  ja kaatuu sen jälkeen. Pysyviä virheitä (puuttuva kohde, oikeudet) ja Python-vaiheita ei yritetä uudelleen,
  jotta repo- ja datavirheet kaatavat ajon heti. Kutsut ovat toistettavia, ja katalogi lähetetään viimeisenä.
- **Valvonta:** `paikka.elinkaari` vertaa bucketin elinkaarisääntöjä asetuksiin, koska ne muutetaan käsin.
- **Toteutus kirjastossa:** `paikka.julkaisu` (valmistelu ja katalogi), `paikka.jaadytys` (jäädytyssuunnitelma),
  `paikka.kopiot` (kopioiden vertailu), `paikka.elinkaari` (sääntöjen tarkistus) ja `paikka.r2` (uudelleenyritys).
  Neljä viimeistä eivät
  tarvitse geopandasia, joten ne toimivat työnkulussa kevyellä asennuksella.

## Hylätyt vaihtoehdot
- **Kart tai muu datan versionhallinta:** vaatii asennuksen ja kloonaa datan työkoneelle.
- **Pilvi-PostGIS jakelupaikkana:** versiointi pitää rakentaa itse, ja ilmaistasot ovat ahtaita.
  Tietokanta voi olla lisäjakelu, jonka sisältö rakennetaan bucketista.
- **GitHub Releases:** QGIS ei lue yksityisen repon tiedostoja suoraan.
- **Tiedostotason viittaukset arkistossa:** viitattu arkistoversio vanhenisi säilytysajan jälkeen.

## Seuraukset
- Uusi tuote saa automaattisesti oman kansionsa ja arkistonsa, eikä uusia sääntöjä tarvita.
- Säilytysajan muutos tehdään kahteen paikkaan: `config/julkaisu.yaml` ja bucketin elinkaarisääntö.
  Tarkistus kaatuu, jos ne eroavat.
- Jäädytettyä dataa ei koskaan muuteta eikä poisteta. Jäädytys täydentää keskeneräisen kopion, mutta ei
  korvaa olemassa olevaa tiedostoa.
- Tietokantavienti (esim. PostGIS) ei kuulu pohjaan, koska roolit, skeemat ja yhteydet ovat tilikohtaisia.
  Katalogiin voi kuitenkin kuvata tietokannan tasot (`postgis`), jotta plugin löytää ne.
