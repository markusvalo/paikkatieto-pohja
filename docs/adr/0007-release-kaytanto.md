# ADR 0007: Release-käytäntö – kehitys kohdistuu releaseen, joka jäädytetään

**Tila:** hyväksytty · **Päivämäärä:** 2026-12-10 · **Issue:** #15

## Konteksti
Tehtäviä ja ideoita kertyy enemmän kuin ehtii tehdä. Kehityksen halutaan kohdistuvan suunniteltuihin
releaseihin. Data päivittyy lähteistä jatkuvasti ja arkistoversiot vanhenevat (ADR 0005), joten pelkkä koodin
tagi ei jäädytä dataa.

## Päätös
- **Idea** = issue, label `idea`, ei milestonea. Kirjataan heti, ei toteuteta kesken muun työn.
- **Tehtävä** = issue, label `tehtävä` tai `bugi` sekä tuote-, kirjasto- tai infra-label, ja milestone = release.
- **Release** = milestone `vX.Y.Z – Nimi`. Kaikki kehitys kohdistuu johonkin milestoneen.
- **Muutos** = PR omasta haarasta, jossa `Closes #N` sekä sama milestone ja label. Ei PR:ää ilman issueta.
- **Dokumentaatio ennen julkaisua:** milestonen viimeinen tehtävä on *Release-valmistelu vX.Y.Z*
  (`docs/release-tarkistuslista.md`) omassa PR:ssään. Agentti ei kehota julkaisemaan ennen sen yhdistämistä.
- **Julkaisu:** ylläpitäjä tekee tagin ja GitHub Releasen mainista. *Generate release notes* ryhmittelee PR:t
  labelien mukaan (`.github/release.yml`), rikkovat muutokset ensin.
- **Jäädytys** (projekteissa, joissa on pilvijulkaisu): *Jäädytä release* kopioi tuotteiden uusimmat versiot
  pysyvään kansioon `julkaisut/vX.Y.Z/` ja kirjoittaa `julkaisu.json`:n viimeisenä. Jäädytettyä dataa ei koskaan
  muuteta eikä poisteta, eikä samaa versiota jäädytetä uudelleen.
- **Release-haaroja ei käytetä.** Julkaistun version korjaus julkaistaan patch-versiona.
- **Versionumerot:** MAJOR = rikkova muutos (taso, kenttä, polku tai julkinen rajapinta muuttuu; ennen v1.0.0:aa
  MINOR), MINOR = uusi tuote, taso tai ominaisuus, PATCH = korjaus.

## Hylätyt vaihtoehdot
- **Jatkuva julkaisu ilman milestoneja:** data ja dokumentaatio eivät koskaan vastaisi toisiaan tiettynä hetkenä.
- **Datan jäädytys Gitiin tai Releasen liitteeksi:** data ei kuulu Gitiin, ja QGIS ei lue yksityisen repon liitteitä.

## Seuraukset
- Jäädytetyn releasen data on pysyvästi saatavilla `julkaisu.json`:n polusta.
- Ennen releasea kannattaa ajaa julkaisuputki, jotta jäädytettävä data on tuoretta.
- `julkaisut/` kasvaa vain muuttuneiden tuotteiden verran. Vanhoja releaseja ei poisteta automaattisesti.
