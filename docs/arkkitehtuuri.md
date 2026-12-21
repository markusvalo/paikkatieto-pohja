# Paikkatieto-projektin arkkitehtuurimalli

Tämä dokumentti on pohjasta luodun projektin täydennettävä runko. Poista käyttämättömät osat ja korvaa
kulmasulkeissa olevat arvot projektikohtaisilla tiedoilla. Älä lisää salaisuuksien arvoja, henkilötietoja
tai dataa tähän dokumenttiin.

## Järjestelmäkuva

```mermaid
flowchart LR
    Lahteet["Aineistolähteet<br/>config/lahteet.yaml"] --> Putket["Haku, muunnos ja tarkistus<br/>putket/"]
    Repo["Projektirepo<br/>asetukset, koodi ja testit"] --> CI["GitHub Actions<br/>CI ja ajastetut ajot"]
    CI --> Putket
    Putket --> Artefaktit["Ajon tuotteet<br/>GitHub artifact"]
    Artefaktit --> Vienti["Vienti ja katalogi<br/>paikka-kirjasto"]
    Vienti --> Bucket["S3-yhteensopiva bucket<br/>uusin, arkisto, julkaisut"]
    Bucket --> QGIS["QGIS<br/>luku /vsis3/:lla"]
    Bucket --> BI["Power BI tai muu lukija<br/>projektin toteutuksen mukaan"]
    Lahteet -. "WMS, jos käytössä" .-> QGIS
```

| Komponentti | Vastuu | Projektin toteutus |
|---|---|---|
| Aineistolähteet | Alkuperäisaineistot, lisenssit ja attribuutio | `config/lahteet.yaml`, `<lähteet>` |
| Putket | Aineiston haku, muunnos ja tarkistus | `putket/`, `<tarkistukset>` |
| GitHub Actions | Testit, julkaisuajot ja artefaktit | `.github/workflows/` |
| Paikkatieto-kirjasto | Yhteiset tarkistus- ja julkaisutoiminnot | `pixi.toml`, `paikka`-tagi `<vX.Y.Z>` |
| Bucket | Tuotteiden versioitu tallennus ja jakelu | `<palvelu ja bucketin tunnus, ei salaisuuksia>` |
| Lukijat | Tuotteiden käyttö ja visualisointi | `<QGIS, Power BI, sovellus>` |

## Tietovirta

```mermaid
flowchart TD
    A["Lähde ja lisenssi<br/>config/lahteet.yaml"] --> B["Haku<br/>data/raw"]
    B --> C["Muunnos ja validointi<br/>data/processed"]
    C --> D["Tuotekohtainen tarkistus<br/>CRS, geometria, kentät"]
    D --> E["Tuote ja raportti<br/>data/products"]
    E --> F["CI-artifact"]
    F --> G["Versiointi ja vienti"]
    G --> H["Bucketin katalogi ja tuotteet"]
```

Jokaiselle tuotteelle kirjataan tässä projektissa käytetyt lähteet, päivitystahti, tarkistukset ja
tuotekohtainen liitosavain. Data kulkee raakadatasta käsiteltyyn dataan ja tuotteisiin; raakadataa ei
muokata eikä lisätä Git-repositorioon.

## Julkaisun kulku

```mermaid
sequenceDiagram
    actor Yllapitaja as Ylläpitäjä tai ajastus
    participant Actions as GitHub Actions
    participant Putket as Projektin putket
    participant Artifact as Ajon artifact
    participant Kirjasto as paikka-kirjasto
    participant Bucket as S3-bucket
    Yllapitaja->>Actions: Käynnistä julkaisu
    Actions->>Putket: Hae, muunna ja tarkista tuotteet
    Putket-->>Artifact: Tallenna onnistuneet tuotteet
    Actions->>Kirjasto: Valmistele julkaisu ja katalogi
    Kirjasto->>Bucket: Kirjoita tuoteversiot ja uusin/
    Kirjasto->>Bucket: Päivitä versiot.json
    Kirjasto->>Bucket: Päivitä katalogi.json viimeisenä
    Bucket-->>Actions: Viennin tulos
```

Käytä tässä kohdassa projektin oikeita workflow-nimiä ja käynnistystapoja. Vienti ei ole atominen:
lukijan, joka tarvitsee muuttumattoman version, pitää seurata `versiot.json`-tiedoston version polkua,
ei `uusin/`-polkua. Release jäädytetään erikseen ja ylläpitäjän päätöksellä.

## Tietomalli ja liitosavaimet

```mermaid
erDiagram
    LAHDE ||--o{ TUOTE : "tuottaa"
    TUOTE ||--|{ TASO : "sisaltaa"
    TUOTE ||--o{ TUOTEVERSIO : "versioituu"
    TASO }o--o{ TASO : "liittyy dokumentoidulla avaimella"
    TUOTEVERSIO ||--o{ RELEASEVIITTAUS : "jaadytetaan tai viitataan"
    LAHDE {
        string lahdetunnus PK
        string lisenssi
        string paivitystahti
    }
    TUOTE {
        string tuotetunnus PK
        string lahdetunnus FK
        string tarkistus
    }
    TASO {
        string tasotunnus PK
        string tuotetunnus FK
        string liitosavain
        string crs
    }
    TUOTEVERSIO {
        string tuotetunnus FK
        string versio PK
        string sha256
        string polku
    }
    RELEASEVIITTAUS {
        string release PK
        string tuotetunnus FK
        string versio
        string viittauspolku
    }
```

Täydennä liitosavaimet tuotekohtaisesti: `<taulu A.kenttä>` ↔ `<taulu B.kenttä>`. Älä käytä nimeä
liitosavaimena, jos aineistossa on yksilöivä ja vakaa tunniste. Tuotteen ja tason tunnukset sekä polut
ovat osa julkista rajapintaa; niiden muuttaminen voi rikkoa lukijoita.

## Bucketin rakenne ja elinkaari

| Polku | Sisältö | Säilytys |
|---|---|---|
| `<tuote>/uusin/` | Viimeisin data ja tasotiedostot | Säilyy, korvataan viennissä |
| `<tuote>/versiot.json` | Tuotteen versiot, tiivisteet ja polut | Säilyy, päivitetään viennissä |
| `arkisto/<tuote>/<versio>/` | Muuttuneet aiemmat versiot | Vanhenee `<sailytys_paivaa>` päivän jälkeen |
| `julkaisut/<vX.Y.Z>/` | Jäädytetyn releasen tuotteet ja manifesti | Ei koskaan automaattista poistoa |
| `katalogi.json` | Tuotteet, tasot, attribuutiot ja polkumallit | Säilyy, kirjoitetaan viennissä viimeisenä |

Kirjaa toteutunut säilytysaika myös `config/julkaisu.yaml`:iin. Ylläpitäjän muuttama bucketin
elinkaarisääntö tarkistetaan työnkululla; älä aseta elinkaarta kattamaan `julkaisut/`-etuliitettä.

## Yhteydet ja tunnukset

| Lähtö | Kohde | Protokolla | Tunnus / oikeus | Käyttö |
|---|---|---|---|---|
| GitHub Actions | `<aineistolähteet>` | HTTPS | `<salaisuuden nimi tai ei tunnusta>`; vain tarvittava luku | Aineiston haku |
| GitHub Actions | `<bucket>` | S3 API / HTTPS | `<salaisuuksien nimet>`; rajattu luku ja kirjoitus omaan bucketiin | Vienti ja tarkistus |
| QGIS-työasema | `<bucket>` | S3 API / HTTPS | QGISin ympäristömuuttujissa; vain luku | Tuotteiden etäluku |
| QGIS | `<WMS, jos käytössä>` | HTTPS / WMS | `<ei tunnusta tai tunnuksen sijainti>` | Karttakuvan katselu |

Kirjaa vain tunnuksen nimi, säilytyspaikka ja oikeustaso, ei arvoa. Älä käytä kirjoittavaa ylläpitotunnusta
CI:ssä tai QGISissa. Poista taulukosta yhteydet, joita projekti ei käytä.

## Kaavioiden tarkistus

Kaaviot ovat Markdownin `mermaid`-lohkoissa. Tarkista jokainen lohko ennen PR:ää GitHubin
Markdown-esikatselussa tai muualla, missä käytetään samaa Mermaid-renderöijää. Pohjan CI ei asenna
`mmdc`-työkalua eikä tarkista kaavioita automaattisesti; projektin voi lisätä tarkistuksen, jos sille
on ylläpidetty ja lukittu ajonaikainen riippuvuus.
