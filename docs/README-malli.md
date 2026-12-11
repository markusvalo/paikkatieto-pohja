# README-malli pohjasta luodulle projektille

Kopioi alla oleva runko projektin `README.md`:ksi, kun luot repon pohjasta, ja täytä `<kulmasulkeissa>` olevat
kohdat. Poista osiot, joita projektissa ei ole (esim. pilvijulkaisu tai tietokanta). Pidä README ajan tasalla
jokaisessa release-valmistelussa (`docs/release-tarkistuslista.md`, kohta README).

Periaatteet:
- **Aloita käytöstä.** Lukija tulee yleensä tekemään jotakin: *Haluan…*-taulukko vie suoraan oikeaan kohtaan.
- **Taulukot listoiksi.** Tuotteet, ajot, tunnukset ja vianetsintä ovat taulukoita, joista näkee yhdellä silmäyksellä,
  mitä on, missä ja kenellä on oikeus.
- **Ei salaisuuksia eikä henkilötietoja.** Tunnuksista kirjataan nimi, paikka ja oikeus, ei arvoa.
- **Tila on päivätty.** Kohdemäärät ja dataversiot kertovat, milloin tuote on viimeksi tarkistettu.

---

```markdown
# <Projektin nimi>

<Yksi tai kaksi virkettä: mitä aineistoja projekti kokoaa, mille alueelle ja kenen käyttöön.>
Projekti on luotu [paikkatieto-pohjasta](https://github.com/markusvalo/paikkatieto-pohja), ja se käyttää
kirjastoa `paikka` tagilla `<vX.Y.Z>`. Analyysi-CRS: <EPSG:xxxx, perustelu tai ADR-linkki>.

## Haluan…

| Haluan… | Näin |
|---|---|
| avata tuotteet QGISissa | <esim. `qgis/README.md` → lataa tasot bucketista> |
| päivittää aineiston heti | *Actions → Julkaisu → Run workflow* |
| lisätä uuden lähteen | lisää se `config/lahteet.yaml`:iin, tarkista `pixi run paikka kokoelmat <lähde>`, tee putki ja testi |
| tietää, mistä luku on peräisin | [Tuotteet](#tuotteet) ja tuotteen `.txt`-raportti |
| selvittää epäonnistuneen ajon | [Vianetsintä](#vianetsintä) |
| tehdä releasen | [Releaset](#releaset) |

## Pikaopas

1. `pixi install` ja `pixi run test`.
2. Salaisuudet ja muuttujat: ks. [Tunnukset](#tunnukset).
3. Ensimmäinen ajo: *Actions → Julkaisu → Run workflow*, ja tarkista ajon yhteenveto.

## Tuotteet

| Tuote | Tila | Lähde (lisenssi) | Päivitys | Pilvipolku |
|---|---|---|---|---|
| `<etuliite>_<tuote>.gpkg` | <käytössä / kehitteillä / poistuva> | <lähde> (<CC BY 4.0>) | <viikoittain / käsin> | `<tuote>/uusin/` |

### <Tuote>

<Mitä tuote sisältää ja mihin se sopii. Linkki vaatimukseen `docs/vaatimukset/V-xxx.md`.>

| Taso | Geometria | Kohteita | Dataversio |
|---|---|---|---|
| `<taso>` | <alue / viiva / piste> | <1 234> | <2026-11-18_0517> |

Huomiot: <rajaukset, tunnetut puutteet, yhdistämisen lisenssiehdot (esim. ODbL)>.

## Ajot

| Työnkulku | Käynnistyy | Tekee |
|---|---|---|
| *Julkaisu* | <maanantaisin ja käsin> | putket → tuotteet ajon artefaktiksi |
| *Vienti* | onnistuneen Julkaisun jälkeen | versio bucketiin, katalogi |
| *Tarkista bucket* | Viennin jälkeen ja käsin | elinkaarisäännöt vastaavat asetuksia |
| *Jäädytä release* | GitHub Release | pysyvä kopio `julkaisut/<vX.Y.Z>/` |

## Tunnukset

| Tunnus | Missä | Oikeus | Kuka käyttää |
|---|---|---|---|
| `<SALAISUUS>` | repon *Actions secrets* | <Object Read & Write, vain tämä bucket> | <Vienti, Jäädytä release> |
| QGISin lukutunnus | työkone, ei GitHubiin | <Object Read only> | QGIS |

## Vianetsintä

| Oire | Syy | Korjaus |
|---|---|---|
| <ajo kaatuu: `... puuttuu`> | <salaisuus puuttuu> | <lisää salaisuus, aja uudelleen> |

## Releaset

Työ kulkee issuesta PR:ään ja releaseen (`docs/adr/0007-release-kaytanto.md`). Milestonen viimeinen tehtävä on
*Release-valmistelu vX.Y.Z* (`docs/release-tarkistuslista.md`). Releasen tekee ylläpitäjä.

| Release | Sisältö | Tila |
|---|---|---|
| `<vX.Y.Z>` | <pääkohdat> | <julkaistu pp.kk.vvvv / milestone auki> |

## Lisenssit ja attribuutio

Koodi: <lisenssi>. Aineistot: lähteiden lisenssit `config/lahteet.yaml`:ssa; jokaisessa kartassa on lähde- ja
lisenssiattribuutio.
```
