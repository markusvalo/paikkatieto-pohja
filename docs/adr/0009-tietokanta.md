# ADR 0009: Valinnainen tietokanta (PostgreSQL + PostGIS) – skeema migraatioina, data tuotteista

**Tila:** malli (projekti ottaa käyttöön tai hylkää) · **Päivämäärä:** 2026-12-10 · **Issue:** #15

## Konteksti
Osa käytöstä (verkkoanalyysi, suuret taulut QGISissa, kyselyt) hyötyy tietokannasta. Hallinnoitujen palveluiden
ilmaistasot ovat pieniä (esim. Supabase: 0,5 Gt, ei varmuuskopioita), ja suora muutos tietokantaan katoaa
historiasta.

## Päätös (kun projekti ottaa tietokannan käyttöön)
- **Bucket ja jäädytetyt releaset ovat virallinen lähde** (ADR 0005). Tietokannan sisältö ladataan tuotteista
  putkella ja voidaan rakentaa niistä uudelleen.
- **Skeemamuutokset vain migraatioina** (`supabase/migrations/<aikaleima>_<nimi>.sql` tai vastaava) PR:n kautta.
  Ajettuja migraatioita ei muuteta, vaan korjaus tehdään uutena migraationa. Suoraan tietokantaan tehty muutos
  kirjataan heti migraatioksi. Jos usea repo käyttää samaa tietokantaa, migraatiot ovat yhdessä repossa, ja
  jokainen skeema on yhden repon omistama.
- **Laajennukset `extensions`-skeemaan**, jotta ne eivät näy automaattisessa REST-rajapinnassa. Tietoturvan
  tarkistus (esim. Supabasen advisorit) jokaisen muutoksen jälkeen.
- **Rajatut roolit:** putki kirjoittaa omalla roolillaan vain omaan skeemaansa, ja QGIS lukee lukuroolilla.
  Pääkäyttäjätunnusta (`postgres`) ei käytetä putkissa eikä QGISissa. Salasanat ovat vain salaisuuksissa.
- **Samat datasäännöt kuin muualla:** avoin data, ei henkilötietoja, projektin CRS (ADR 0001).
- Tietokantavientiä ei ole pohjan kirjastossa, koska roolit, skeemat ja yhteydet ovat tilikohtaisia. Katalogi voi
  kuvata tietokannan tasot (`postgis` julkaisun asetuksissa), jotta QGIS-plugin löytää ne.

## Hylätyt vaihtoehdot
- **Tietokanta ainoana jakelupaikkana:** versiointi pitää rakentaa itse, ja ilmaistaso täyttyy.
- **Muutokset hallintapaneelista:** nopeita, mutta historia ja toistettavuus katoavat.

## Seuraukset
- Tietokannan koko seurataan (ilmaistaso), ja raskaat taulut pidetään vain tuotteissa.
- Migraatio yhdistetään ennen putken muutosta, joka kirjoittaa uuteen rakenteeseen.
