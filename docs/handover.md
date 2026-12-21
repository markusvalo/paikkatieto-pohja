# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Tiedosto kertoo,
> missä työ on nyt. Pysyvät säännöt ovat `CLAUDE.md`:ssä, ja historia on Gitissä, issueissa ja PR:issä.
>
> Pohjasta luodussa projektissa tämä tiedosto korvataan heti projektin omalla tilalla.

**Päivitetty:** 21.12.2026, #61 / fix/jaadytys-idempotentti (jäädytyksen uusinta-ajo) · **main:** `e23f722` (PR #74, 21.12.2026)

## Tila yhdellä silmäyksellä

- **Uusin release:** v0.3.3 (21.12.2026): yhteinen tiedostolataus ja Gi*-permutaatiot usealle naapurustolle
  (PR #68, #69). Projektit kutsuvat kirjastoa ja uudelleenkäytettäviä työnkulkuja tagilla.
- **Työn alla:** milestone v0.4.0 – Pilvijulkaisu (8 avointa, 3 suljettua).
- Julkaistut milestonet v0.3.0, v0.3.1 ja v0.3.2 suljettu 16.12.2026 (0 avointa tehtävää).

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #16 Arkkitehtuuridokumentin malli (Mermaid) | Issue avoinna, v0.4.0 | Ei aloitettu. |
| #24 QGIS: tasojen lataus WMS-tuella, tyylitestit ja Pilvitasot-plugin | Issue avoinna, v0.4.0 | Ei aloitettu. |
| #25 Release-valmistelu v0.4.0 | Issue avoinna, v0.4.0 | Viimeisenä, kun muut on yhdistetty. |
| #59–#63 Auditoinnin löydökset | #59, #60, #62, #63 yhdistetty; #61 PR avoinna | Ks. issueet ja korjausehdotukset. |
| #66 / feat/lahteet-lataa-tiedosto | Yhdistetty PR #68 | – |
| #67 / perf/tilastot-gi-useat | Yhdistetty PR #69 | – |
| #70 / chore/ponytail-pr-checks | Yhdistetty PR #58 | – |
| #63 / fix/tarkistus-pakollinen-tyhja | Yhdistetty PR #71 | – |
| #59 / fix/lahteet-raaka-tiiviste | Yhdistetty PR #72 | – |
| #62 / fix/kopiot-sha256 | Yhdistetty PR #73 | – |
| #60 / fix/vienti-julkaisu-jarjestys | Yhdistetty PR #74 | – |
| #61 / fix/jaadytys-idempotentti | PR avoinna | Releasen kuvaus päivitetään idempotentisti ennen `julkaisu.json`-valmismerkkiä. |

## Odottaa ylläpitäjää

- Ei avoimia ylläpitäjän toimenpiteitä.

## Ympäristö

- Kirjasto `src/paikka` (ADR 0004) ja uudelleenkäytettävät työnkulut `vienti.yml`, `tarkistus.yml` ja
  `jaadytys.yml` (ADR 0005). Esimerkkikutsut ovat `*-esimerkki.yml`-tiedostoissa.
- CI: testit ja linttaus (`ci.yml`), *Handover* (`handover.yml`) sekä *Shortcut-yhteenveto*
  (`shortcut-summary.yml`). Dependabot päivittää Actions-versiot kuukausittain.
- Claude Code -sessioissa SessionStart-hookit asentavat rtk:n ja tuovat tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 21.12.2026 PR #72 yhdistetty: raakatiiviste sisältää attribuutit (#59).
- 21.12.2026 PR #73 yhdistetty: jäädytyksen kopioiden SHA-256-tarkistus (#62).
- 21.12.2026 PR #74 yhdistetty: vienti vaiheittain ja ehyen version lukupolku (#60).
- 21.12.2026 #61: jäädytyksen releaskuvaus idempotentiksi ja valmismerkki viimeiseksi (PR avoinna).
- 21.12.2026 PR #71 yhdistetty: pakollinen sarake hylkää tyhjän merkkijonon (#63).
- 21.12.2026 PR #58 yhdistetty: Ponytail-tarkistukset ja Shortcut-yhteenveto (#70).
- 21.12.2026 release v0.3.3 julkaistu (#66, #67).
- 21.12.2026 PR #69 yhdistetty: `gi_tahti_useat` usealle naapurustolle (#67).
- 21.12.2026 PR #68 yhdistetty: yhteinen tiedostolatauksen apuri `paikka.lahteet`-kirjastoon (#66).
- 21.12.2026 PR #65 yhdistetty: auditoinnin löydökset ja handover (#64).
- 21.12.2026: koko repon auditointi; löydökset issueina #59–#63 ja handover #64.
- 16.12.2026 PR #56 yhdistetty: #55 ja #57 (#57 testi korjattu, handover-käytäntö).
- 16.12.2026 PR #56: *Handover*-tarkistus kaatuu myös, jos `docs/handover.md` poistetaan tai tyhjennetään; hookin otsakkeesta väärä issue-viite pois.
- 13.12.2026 PR #54: release-valmistelu v0.3.2.
- 13.12.2026 PR #52: käyttöalueen poikkeus myös hakuun.

## Tiedossa olevat riskit ja huomiot

- Auditoinnin avoin riski: #61 (PR avoinna; R2-jäädytyksen uusinta-ajon eheys).
- Pohja on julkinen repo: handoveriin ei kirjoiteta yksityisten projektien tietoja.
- Kirjaston tai uudelleenkäytettävän työnkulun rikkova muutos vaatii projekteilta tagin vaihdon (label `rikkova`).
