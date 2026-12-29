# Paikkatieto-pohja

Pohja paikkatietoprojekteille, joissa yhdistellään julkisia aineistoja ja tuotetaan analyyseja,
karttoja ja visualisointeja. Mittakaava ulottuu tontista koko Suomeen ja tarvittaessa
Eurooppaan. Tekoälyagentti (Claude Code, Copilot) tekee työn pilvessä, ja työkoneelta
tarvitaan vain QGIS ja selain.

```
Pilvi (Codespaces / Claude Code)           GitHub Actions                Työkone
──────────────────────────────            ───────────────────           ─────────────────
agentti kirjoittaa koodin,      ──push──▶  CI: testit + linttaus
testit, tyylit, skriptit                  Julkaisu (ajastettu):
                                           haku → tarkistus → tuotteet
                                           → Vienti (versiot)        ──▶ bucket (R2)
                                           → Tarkista bucket              │
                                                                           ├──▶ QGIS 3.44 (URL)
                                                                           ├──▶ Power BI (CSV)
                                                                           └┄┄▶ selain (MapLibre, valinnainen)
```

QGIS lukee GeoPackagen ja GeoParquetin suoraan bucketista. PMTiles-tiilet (tippecanoe) ja verkkokatselin
(`web/index.html`) ovat valinnainen verkkojakelu, ks. [Verkkokartta](#verkkokartta).

## Pikaopas

1. **Luo repo pohjasta:** *Use this template → Create a new repository* (yksityinen tai julkinen). Älä lataa
   ZIPiä ja pura sitä: template säilyttää rakenteen ja työnkulut, ja repo on heti GitHubissa.
   Ota kirjasto käyttöön tagilla, ks. [Kirjasto projekteissa](#kirjasto-projekteissa), ja aloita projektin README
   mallista [`docs/README-malli.md`](docs/README-malli.md). Korvaa ensimmäisenä `docs/handover.md` projektin omalla
   tilannekuvalla (CLAUDE.md, *Handover*) ja täydennä [`docs/arkkitehtuuri.md`](docs/arkkitehtuuri.md).
2. **Avaa Codespace:** *Code → Codespaces → Create codespace on main*. Ympäristö
   (GDAL, GeoPandas, DuckDB ja valinnaisiin tiiliin tippecanoe) asentuu automaattisesti, ja ensimmäinen kerta kestää muutaman minuutin.
3. **Varmista ympäristö:** `pixi run test`. Kaikkien testien pitää mennä läpi.
4. **Commitoi `pixi.lock`** ja vaihda CI:n `pixi install` → `pixi install --locked`.
5. **Tarkista lähteet** tiedostosta `config/lahteet.yaml`: esimerkkien URL-osoitteet ja
   tasonimet on tarkistettava ennen ensimmäistä ajoa.
6. **Salaisuudet ja muuttujat** (*Settings → Secrets and variables → Actions*):

   | Nimi | Laji | Tarvitaan, kun |
   |---|---|---|
   | `MML_API_KEY` | salaisuus | käytetään MML:n avoimia rajapintoja |
   | `R2_BUCKET` | muuttuja | tuotteet viedään bucketiin (ilman sitä vienti ohitetaan) |
   | `R2_ACCOUNT_ID` ja bucketin tunnukset | salaisuus | bucket on käytössä, ks. [Tunnukset](#ajot) |

7. **Ensimmäinen ajo:** paikallisesti `pixi run esimerkki`, sitten *Actions → Julkaisu → Run workflow*. Tarkista
   ajon yhteenveto ja tuotteiden `.txt`-raportit ennen kuin otat ajastuksen käyttöön.

## Rakenne

```
CLAUDE.md                 Agentin säännöt: CRS, merkistöt, lisenssit, kartografia ← lue ensin
config/lahteet.yaml       Lähderekisteri: URL, CRS, lisenssi, attribuutio
config/julkaisu.yaml      Pilvijulkaisun asetukset: etuliite, säilytysaika, tuotteet (ADR 0005)
src/paikka/               Python-paketti
  crs.py                  Profiilit (3879, 3067, 3035, 4326), muunnokset, akselitarkistus
  kiinteisto.py           Kiinteistötunnus (14 numeroa, esitysmuoto) ja kiinteistölaji
  merkisto.py             UTF-8/cp1252-tunnistus, mojibake (myös ISO-8859-15), NFC, suomalainen lajittelu, CSV
  tarkistus.py            Laatutarkistukset ennen analyysia ja vientiä
  tilastot.py             Trendit ja spatiaaliset keskittymät (docs/menetelmat/)
  lahteet.py              OGC API Features, WFS (2.0 sivutuksella, 1.0 / GML2) ja tiedostohaut
  mcp.py                  MCP-asiakas (esim. arkistojen hakupalvelut, sijainniton data)
  vienti.py               GeoParquet, GeoPackage, GeoJSON, Shapefile, Power BI
  julkaisu.py             Versioitu julkaisu bucketiin: versiot, arkisto, katalogi, tyylit (ADR 0005)
  jaadytys.py             Releasen jäädytys julkaisut/vX.Y.Z/, viittaus muuttumattomiin
  kopiot.py               Jäädytyksen kopioiden vertailu (koot ja SHA-256)
  elinkaari.py            Bucketin elinkaarisääntöjen tarkistus asetuksia vasten
  r2.py                   R2-kutsujen uudelleenyritys tilapäisissä virheissä (työnkulut)
  rakenne.py              Bucketin rakenteen vakiot ja asetusten luku
putket/                   Ajettavat putket (esimerkki: Helsingin rakennukset)
tests/                    pytest, ei verkkoa
qgis/                     Tasojen lataus URL:sta, Processing-tarkistus, tyylit
web/index.html            MapLibre + PMTiles -katselin (valinnainen verkkojakelu)
docs/adr/                 Arkkitehtuuripäätökset (CRS, merkistöt, tiedostomuodot, kirjaston jakelu, pilvijulkaisu,
                          tuoterakenne, release-käytäntö; mallit: avoin data, tietokanta; pohja _pohja.md)
docs/arkkitehtuuri.md     Arkkitehtuurin täydennettävä malli (Mermaid)
docs/handover.md          Tilannekuva agentille: luetaan ensin, päivitetään jokaisessa muutoksessa
docs/vaatimukset/         Vaatimusmäärittelyt (pohja: _pohja.md)
docs/menetelmat/          Menetelmäkuvaukset lähdeviitteineen
docs/release-tarkistuslista.md   Tarkistukset ennen jokaista releasea
docs/README-malli.md      Runko pohjasta luodun projektin README:lle
data/raw → processed → products   (ei Gitiin)
```

## Komentorivi

```bash
pixi run paikka lahteet                                   # listaa lähderekisteri
pixi run paikka kokoelmat hki_rakennukset                 # onko taso palvelussa, CRS:t, kentät, vuodet
pixi run paikka hae hki_rakennukset --rajaus 25496500 6673500 25497500 6674500
pixi run paikka tarkista aineisto.gpkg --alue suomi       # CRS, geometriat, ääkköset
pixi run paikka ehdota-crs aineisto.gpkg                  # gk25 / tm35 / laea laajuuden mukaan
pixi run paikka muunna aineisto.gpkg ulos.parquet --crs tm35
pixi run paikka vie ulos.parquet raportti.csv --muoto powerbi
```

Vuosittain tai jaksoittain vaihtuvat tasonimet kirjataan rekisteriin paikkamerkillä, esim.
`kokoelma: "ns:Ruudukko_{vuosi}"`. Putki valitsee arvon palvelun tasoista ja täydentää lähteen:

```python
nimet = lahteet.tasonimet(lahteet.hae_capabilities(lahde))
lahde_2024 = lahteet.taydenna(lahde, vuosi=lahteet.vuodet(nimet, lahde.kokoelma)[-1])
```

Puolivuotisjaksoille (`12026`, `I_2024`, `20170811`) on `lahteet.uusin_jakso()`.

## Koordinaattijärjestelmät lyhyesti

| | EPSG | Milloin |
|---|---|---|
| GK25FIN | 3879 | Pääkaupunkiseutu, tonttitaso |
| TM35FIN | 3067 | Koko Suomi, oletus |
| LAEA | 3035 | Eurooppa |
| WGS84 | 4326 | Vain jakelu: Power BI, GeoJSON, verkko |

Akselijärjestys korjataan automaattisesti, kun WFS tai OGC API palauttaa koordinaatit
järjestyksessä pohjoinen–itä. Tarkemmin: [ADR 0001](docs/adr/0001-koordinaattijarjestelmat.md).

## Merkistöt lyhyesti

UTF-8 ja NFC kaikkialla. CSV Power BI:hin ja Exceliin kirjoitetaan BOM:lla, jolloin ääkköset
toimivat. Vanhat cp1252-tiedostot tunnistetaan, ja mojibake (`Ã¤`, ISO-8859-15:nä luettuna `Ã€`)
on tarkistuksessa virhe.
Tarkemmin: [ADR 0002](docs/adr/0002-merkistot.md).

## Power BI

`paikka vie … --muoto powerbi` tuottaa CSV:n, jossa on sarakkeet `lat` ja `lon` (WGS84,
6 desimaalia) sekä `wkt`. Alueille lat/lon on sisäpiste (point on surface), joka on aina
alueen sisällä toisin kuin keskipiste.

## Verkkokartta

Valinnainen: QGIS ja Power BI eivät tarvitse tiiliä. `pixi run pmtiles` tuottaa tiedoston `data/products/tiilet.pmtiles`, ja *Julkaisu* lähettää sen bucketiin
(`tiilet/`), jos tunnukset on asetettu. Vie `web/index.html` samaan bucketiin tai GitHub Pagesiin ja avaa
`index.html?pmtiles=<url>&nimi=Rakennukset&lahde=Helsingin+kaupunki`.

## Ajot

Pilvijulkaisu on kuvattu [ADR 0005](docs/adr/0005-pilvijulkaisu.md):ssä, ja sen asetukset ovat tiedostossa
`config/julkaisu.yaml` (tuotteiden etuliite, arkiston säilytysaika, tuotteiden nimet ja lähteet).

| Työnkulku | Käynnistyy | Tekee |
|---|---|---|
| *Julkaisu* (`julkaisu.yml`) | maanantaisin ja käsin | putket → artefakti `tuotteet-<n>` (`<etuliite>_<tuote>.gpkg` ja `.txt`-raportti), PMTiles |
| *Vienti* (`vienti-esimerkki.yml` → `vienti.yml`) | onnistuneen Julkaisun jälkeen tai käsin ajon ID:llä | versio bucketiin: `arkisto/`, `uusin/`, `versiot.json`, `katalogi.json`; muuttumaton tuote ohitetaan |
| *Tarkista bucket* (`tarkistus-esimerkki.yml` → `tarkistus.yml`) | Viennin jälkeen, maanantaisin ja käsin | elinkaarisäännöt vastaavat asetusten säilytysaikaa, eikä mikään sääntö osu `uusin/`-, `julkaisut/`- tai katalogiavaimiin |
| *Jäädytä release* (`jaadytys-esimerkki.yml` → `jaadytys.yml`) | GitHub Release julkaistaan | uusimmat versiot pysyvään `julkaisut/<vX.Y.Z>/`-kansioon, muuttumattomat viittaavat edelliseen releaseen |

Vienti, tarkistus ja jäädytys ovat **uudelleenkäytettäviä työnkulkuja**. Projekti kutsuu niitä pohjan tagilla
eikä kopioi niitä ([ADR 0004](docs/adr/0004-kirjaston-jakelu.md)):

```yaml
jobs:
  vienti:
    if: ${{ vars.R2_BUCKET != '' && github.event.workflow_run.conclusion == 'success' }}
    uses: markusvalo/paikkatieto-pohja/.github/workflows/vienti.yml@v0.4.0
    with:
      pohja: v0.4.0 # sama tagi: kirjasto asennetaan samasta versiosta
      bucket: ${{ vars.R2_BUCKET }}
      ajo: ${{ github.event.workflow_run.id }}
    secrets:
      R2_ACCOUNT_ID: ${{ secrets.R2_ACCOUNT_ID }}
      R2_ACCESS_KEY_ID: ${{ secrets.R2_ACCESS_KEY_ID }}
      R2_SECRET_ACCESS_KEY: ${{ secrets.R2_SECRET_ACCESS_KEY }}
```

Pohjan `*-esimerkki.yml`-tiedostot kutsuvat saman commitin työnkulkuja (`./.github/workflows/…`). Pohjasta luodussa
projektissa vaihda ne tagiin kuten yllä ja poista `vienti.yml`, `tarkistus.yml` ja `jaadytys.yml`. Ilman muuttujaa
`R2_BUCKET` ketju ohitetaan, ja tuotteet jäävät ajon artefakteiksi.

**Tunnukset** (rajaa jokainen vain projektin bucketiin; kirjoittavaa admin-tunnusta ei käytetä):

| Salaisuus | Oikeus | Käyttäjä |
|---|---|---|
| `R2_ACCOUNT_ID` | tilin tunnus (32 heksamerkkiä) | kaikki |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Object Read & Write | Vienti, Jäädytä release, tiilet |
| `R2_ADMIN_READ_ACCESS_KEY_ID`, `R2_ADMIN_READ_SECRET_ACCESS_KEY` | Admin Read only | Tarkista bucket |
| QGISin lukutunnus | Object Read only | työkone, ei GitHubiin |

**Bucketin elinkaarisääntö** tehdään käsin: etuliite `arkisto/`, poisto `sailytys_paivaa` päivän jälkeen. Muita
poistavia sääntöjä ei tarvita.

**Vianetsintä:** epäonnistunut ajo avaa issuen.

| Oire | Syy | Korjaus |
|---|---|---|
| *Vienti*: `… puuttuu` tai `R2_ACCOUNT_ID ei ole 32-merkkinen` | salaisuus puuttuu tai siihen on liitetty koko osoite | lisää tai korjaa salaisuus ja aja uudelleen |
| lokissa `::warning::aws …: yritys 1 epäonnistui` | tilapäinen R2-virhe (esim. `409 Conflict`) | ei toimia: `paikka.r2` yrittää enintään kolme kertaa uudelleen (ADR 0005) |
| ajo kaatuu kolmen uuden yrityksen jälkeen | pitkäkestoinen yhteys- tai palveluvika | aja uudelleen myöhemmin, sama ajo on toistettava |
| *Tarkista bucket* kaatuu | säilytysaika poikkeaa asetuksista tai sääntö osuisi suojattuihin avaimiin | korjaa bucketin elinkaarisääntö käsin tai `config/julkaisu.yaml` |
| *Jäädytä release*: `on jo jäädytetty` | `julkaisu.json` on olemassa | tarkoituksellinen: jäädytettyä ei muuteta, tee uusi versio |
| *Jäädytä release*: `Kohteen sisältö ei vastaa versiokuvausta` | jäädytetyn kopion SHA-256 poikkeaa versioluettelosta (v0.4.0) | selvitä poikkeava tiedosto lokista ennen uutta ajoa: kopiota ei korvata automaattisesti |
| *Jäädytä release* keskeytyi | yhteysvika kesken kopioinnin | aja uudelleen samalla versiolla: puuttuvat täydennetään, mitään ei korvata |
| putki: `[VIRHE] teksti_mojibake` tai `[VIRHE] sarake_tyhja` aineistolla, joka ennen meni läpi | tarkistus tiukkeni v0.4.0:ssa: ISO-8859-15:nä luettu teksti tunnistetaan, ja tyhjä merkkijono pakollisessa sarakkeessa on puuttuva arvo | tarkista arvot lähteestä ja korjaa tietoisesti (`merkisto.korjaa_mojibake()` tai `tyhjenna_mojibake()`) |
| putki: `… ei ole EPSG:NNNN:n käyttöalueella. Onko CRS määritelty oikein?` | CRS tai akselit väärin, tai lähde julkaisee aineiston paikallisessa kaistassa käyttöalueen yli (esim. seudun ruudukko) | tarkista lähteen CRS; jos ylitys on ADR:ssä kirjattu poikkeus, välitä `salli_kayttoalueen_ulkopuolelle=True` hakuun ja tarkistukseen (ADR 0001, v0.3.2) |

## Mainin suojaus (ruleset)

Tiedosto `.github/rulesets/main.json` sisältää säännöt oletushaaralle:

- Force push ja haaran poisto on estetty.
- Muutokset tulevat PR:n kautta. Hyväksyjää ei vaadita, joten sääntö toimii myös yksin työskennellessä.
- CI-tarkistusten `testit` ja `paketti` on mentävä läpi.
- Repon ylläpitäjä voi ohittaa säännöt hätätilanteessa.

Template ei kopioi asetuksia, joten ruleset tuodaan jokaiseen uuteen repoon erikseen:

1. Lataa `.github/rulesets/main.json` koneellesi (avaa tiedosto GitHubissa → *Download raw file*).
2. *Settings → Rules → Rulesets → New ruleset → Import a ruleset* → valitse tiedosto.
3. Tarkista säännöt ja paina *Create*.

GitHubin ilmaisella henkilötilillä rulesetit ovat voimassa vain julkisissa repoissa.

## Kirjasto projekteissa

`src/paikka` on versioitu kirjasto ([ADR 0004](docs/adr/0004-kirjaston-jakelu.md)). Pohjasta luotu projekti
käyttää sitä riippuvuutena release-tagilla eikä pidä omaa kopiota:

1. `pixi.toml`:
   ```toml
   [pypi-dependencies]
   paikka = { git = "https://github.com/markusvalo/paikkatieto-pohja", tag = "v0.4.0" }
   ```
2. Poista projektista `src/paikka/`, kirjaston testit (`tests/test_capabilities.py`, `test_cli.py`,
   `test_crs.py`, `test_kiinteisto.py`, `test_lahteet.py`, `test_mcp.py`, `test_merkisto.py`,
   `test_tarkistus.py`, `test_tilastot.py`, `test_vienti.py`, `test_wfs_gml.py`, `test_julkaisu.py`, `test_jaadytys.py`,
   `test_kopiot.py`, `test_elinkaari.py`, `test_r2.py`), työnkulkujen testi `test_tyonkulut.py` ja `pyproject.toml`:n
   `[build-system]`-, `[project]`- ja `[tool.hatch…]`-osiot. Projektiin jäävät putket, `config/`, tyylit ja
   dokumentaatio.
3. Vaihda työnkulkujen kutsut pohjan tagiin (ks. [Ajot](#ajot)).
4. `pixi install` ja `pixi run test`.

**Päivitys:** vaihda tagi, aja `pixi install` ja testit, ja lue release notesista *Rikkovat muutokset*.
Komennot ajetaan projektin juuresta, koska lähderekisteri luetaan työhakemistosta (`config/lahteet.yaml`,
tai `paikka --rekisteri <polku>`). Versio: `paikka --versio`.

Yleishyödylliset parannukset tehdään tähän repoon ja tuodaan projektiin tagin vaihdolla. Projektissa voi
kokeilla ensin, mutta vakiintunut ratkaisu siirretään pohjaan issuena.

## Tehtävät ja releaset

Työ kulkee issuesta PR:ään ja releaseen:

1. **Issue** pohjalla *Tehtävä* (hyväksytty työ, milestone eli release) tai *Idea* (ei milestonea, ei toteuteta
   kesken muun työn). Virheet pohjalla *Bugi*.
2. **PR** omasta haarasta: rungossa `Closes #N`, sama milestone ja label kuin issuella (PR-pohja muistuttaa).
3. **Release:** milestonen viimeinen tehtävä on *Release-valmistelu vX.Y.Z* tarkistuslistan mukaan. Sen jälkeen
   ylläpitäjä tekee tagin ja GitHub Releasen; *Generate release notes* ryhmittelee PR:t labelien mukaan
   (`.github/release.yml`).

Labelien perussetti on tiedostossa `.github/labelit.yml`: `tehtävä`, `idea`, `bugi`, `rikkova`, `dokumentaatio`,
`infra`, `kirjasto` ja `qgis`. Projekti lisää omat tuotelabelinsa sekä listaan että release-kategorioihin.
Labelit luodaan tai päivitetään uuteen repoon kerralla (Codespacesissa tai missä `gh` on kirjautuneena):

```bash
python -c "import yaml,json;print(json.dumps(yaml.safe_load(open('.github/labelit.yml',encoding='utf-8'))))" \
  | jq -c '.[]' | while read -r l; do
      gh label create "$(jq -r .name <<<"$l")" --color "$(jq -r .color <<<"$l")" \
        --description "$(jq -r .description <<<"$l")" --force
    done
```

## Ennen ensimmäistä oikeaa projektia

- [ ] Valitse lisenssi koodille (esim. MIT) ja lisää `LICENSE`
- [ ] Tarkista työnantajan linjaukset tekoälypalveluista ja aineistojen viemisestä pilveen
- [ ] Tarkista lähteiden käyttöehdot, erityisesti kaupalliseen käyttöön ja ODbL-yhdistelmiin

## Tila

Python-paketti on testattu (pytest ja ruff, CI:ssä myös asennettuna pakettina). Esimerkkiputki
(`pixi run esimerkki`) ja rekisterin lähteet `hki_rakennukset` ja `espoo_kaupunginosat` on ajettu
oikeita palveluita vasten 21.11.2026. Julkaisun moduulit ja uudelleenkäytettävät työnkulut (v0.3.0,
R2-uudelleenyritys v0.3.1, käyttöalueen poikkeus haussa v0.3.2, tiedostolataus ja Gi*-keskittymät v0.3.3,
jäädytyksen SHA-256-tarkistus ja viennin kirjoitusjärjestys v0.4.0) on yleistetty tuotannossa käytetyistä
putkista ja testattu ilman verkkoa, mutta pohjassa itsessään ei ole bucketia, joten ketjua ei ole ajettu täältä.
QGIS-skriptejä, verkkokatselinta ja muiden lähteiden osoitteita ei ole ajettu, joten tarkista ne ensimmäisellä
käyttökerralla
(`pixi run paikka kokoelmat`).
