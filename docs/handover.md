# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Tiedosto kertoo,
> missä työ on nyt. Pysyvät säännöt ovat `CLAUDE.md`:ssä, ja historia on Gitissä, issueissa ja PR:issä.
>
> Pohjasta luodussa projektissa tämä tiedosto korvataan heti projektin omalla tilalla.

**Päivitetty:** 21.12.2026, #67 / perf/tilastot-gi-useat (Gi*-permutaatiot usealle naapurustolle) · **main:** `dfe16f8` (PR #68, 21.12.2026)

## Tila yhdellä silmäyksellä

- **Uusin release:** v0.3.2 (13.12.2026): käyttöalueen nimetty poikkeus myös hakuun (PR #52). Projektit
  kutsuvat kirjastoa ja uudelleenkäytettäviä työnkulkuja tagilla.
- **Työn alla:** milestone v0.4.0 – Pilvijulkaisu (8 avointa, 2 suljettu).
- Julkaistut milestonet v0.3.0, v0.3.1 ja v0.3.2 suljettu 16.12.2026 (0 avointa tehtävää).

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #16 Arkkitehtuuridokumentin malli (Mermaid) | Issue avoinna, v0.4.0 | Ei aloitettu. |
| #24 QGIS: tasojen lataus WMS-tuella, tyylitestit ja Pilvitasot-plugin | Issue avoinna, v0.4.0 | Ei aloitettu. |
| #25 Release-valmistelu v0.4.0 | Issue avoinna, v0.4.0 | Viimeisenä, kun muut on yhdistetty. |
| #59–#63 Auditoinnin löydökset | Issueet avoinna, v0.4.0 | Ks. issueet ja korjausehdotukset. |
| #66 / feat/lahteet-lataa-tiedosto | Yhdistetty PR #68 | – |
| #67 / perf/tilastot-gi-useat | PR avoinna | `gi_tahti_useat` arpoo permutaatioindeksit kerran solua kohti usealle naapurustolle. |

## Odottaa ylläpitäjää

- Ei avoimia ylläpitäjän toimenpiteitä.

## Ympäristö

- Kirjasto `src/paikka` (ADR 0004) ja uudelleenkäytettävät työnkulut `vienti.yml`, `tarkistus.yml` ja
  `jaadytys.yml` (ADR 0005). Esimerkkikutsut ovat `*-esimerkki.yml`-tiedostoissa.
- CI: testit ja linttaus (`ci.yml`) sekä *Handover* (`handover.yml`). Dependabot päivittää Actions-versiot
  kuukausittain.
- Claude Code -sessioissa SessionStart-hookit asentavat rtk:n ja tuovat tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 21.12.2026 #67: `gi_tahti_useat` laskee Gi*:n usealle naapurustolle samassa kierroksessa (PR avoinna).
- 21.12.2026 PR #68 yhdistetty: yhteinen tiedostolatauksen apuri `paikka.lahteet`-kirjastoon (#66).
- 21.12.2026 PR #65 yhdistetty: auditoinnin löydökset ja handover (#64).
- 21.12.2026: koko repon auditointi; löydökset issueina #59–#63 ja handover #64.
- 16.12.2026 PR #56 yhdistetty: #55 ja #57 (#57 testi korjattu, handover-käytäntö).
- 16.12.2026 PR #56: *Handover*-tarkistus kaatuu myös, jos `docs/handover.md` poistetaan tai tyhjennetään; hookin otsakkeesta väärä issue-viite pois (katselmointi).
- 13.12.2026 PR #54: release-valmistelu v0.3.2.
- 13.12.2026 PR #52: käyttöalueen poikkeus myös hakuun.
- 11.12.2026 PR #49, #50: release-valmistelu v0.3.1, README-malli ja pikaopas ajan tasalle.
- 11.12.2026 PR #47: uudelleenyritys tilapäisiin R2-virheisiin.
- 10.12.2026 PR #44, #45: pilvijulkaisu, uudelleenkäytettävät työnkulut ja release-valmistelu v0.3.0.
- 10.12.2026 PR #43: käyttöalueen nimetty poikkeus, `vain_2d`, gtfs- ja osm_pbf-lähteet.

## Tiedossa olevat riskit ja huomiot

- Auditoinnin korkean prioriteetin avoimet riskit: #59 (raakatiivisteen attribuuttisokeus); keskitaso #60–#63 (R2-julkaisun eheys ja jäädytyksen tarkistus).
- Pohja on julkinen repo: handoveriin ei kirjoiteta yksityisten projektien tietoja.
- Kirjaston tai uudelleenkäytettävän työnkulun rikkova muutos vaatii projekteilta tagin vaihdon (label `rikkova`).
