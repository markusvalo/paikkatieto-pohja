# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Tiedosto kertoo,
> missä työ on nyt. Pysyvät säännöt ovat `CLAUDE.md`:ssä, ja historia on Gitissä, issueissa ja PR:issä.
>
> Pohjasta luodussa projektissa tämä tiedosto korvataan heti projektin omalla tilalla.

**Päivitetty:** 21.12.2026, #16 / task/pohja-architecture (arkkitehtuuridokumentti) · **main:** `9e0909a` (PR #77, 21.12.2026)

## Tila yhdellä silmäyksellä

- **Uusin release:** v0.3.3 (21.12.2026): yhteinen tiedostolataus ja Gi*-permutaatiot usealle naapurustolle
  (PR #68, #69). Projektit kutsuvat kirjastoa ja uudelleenkäytettäviä työnkulkuja tagilla.
- **Työn alla:** milestone v0.4.0 – Pilvijulkaisu (3 avointa, 23 suljettua).
- Julkaistut milestonet v0.3.0, v0.3.1 ja v0.3.2 suljettu 16.12.2026 (0 avointa tehtävää).

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #16 Arkkitehtuuridokumentin malli (Mermaid) | PR #78 avoinna | `docs/arkkitehtuuri.md`: järjestelmä-, tietovirta-, julkaisu-, ER-, bucket- ja yhteysmalli; manuaalinen Mermaid-tarkistusohje. |
| #24 QGIS: WMS-tasojen lataus ja tyylitestit | Yhdistetty PR #77 | WMS-lataus, peittävyys, tuplien esto, QML-rakennetestit ja esimerkkiohje. |
| #25 Release-valmistelu v0.4.0 | Issue avoinna, v0.4.0 | Viimeisenä, kun muut on yhdistetty. |
| #59–#63 Auditoinnin löydökset | Yhdistetty PR:issä #71–#75 | – |
| #66 / feat/lahteet-lataa-tiedosto | Yhdistetty PR #68 | – |
| #67 / perf/tilastot-gi-useat | Yhdistetty PR #69 | – |
| #70 / chore/ponytail-pr-checks | Yhdistetty PR #58 | – |
| #63 / fix/tarkistus-pakollinen-tyhja | Yhdistetty PR #71 | – |
| #59 / fix/lahteet-raaka-tiiviste | Yhdistetty PR #72 | – |
| #62 / fix/kopiot-sha256 | Yhdistetty PR #73 | – |
| #60 / fix/vienti-julkaisu-jarjestys | Yhdistetty PR #74 | – |
| #61 / fix/jaadytys-idempotentti | Yhdistetty PR #75 | – |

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
- 21.12.2026 #24 rajattu: WMS-lataus ja tyylitestit; Pilvitasot-plugin jätetty pois Espoo #45:een asti.
- 21.12.2026 #24: WMS-providerin lähteen muodostus, peittävyys ja duplikaattien ohitus toteutettu paikallisesti.
- 21.12.2026 #24: WMS-lähteen muodostuksen ja QML-tyylien eheystestit lisätty.
- 21.12.2026 #24: WMS-esimerkki ja asetusten dokumentaatio lisätty.
- 21.12.2026 #24: QGISin latauspolun peittävyys ja duplikaatin ohitus testattu stubeilla.
- 21.12.2026 #24: ruff ja koko testiajo tarkistettu; vain tunnettu paikallisen `paikka`-version ristiriita jäi.
- 21.12.2026 #24:n rajatut tehtävät merkitty valmiiksi issuen kuvaukseen.
- 21.12.2026 PR #77 avattu: WMS-tasot, duplikaattien esto ja QML-rakennetestit (#24).
- 21.12.2026 PR #77 yhdistetty: QGISin WMS-tuki ja tyylitestit (#24).
- 21.12.2026 #16: arkkitehtuuridokumentin malli työn alla.
- 21.12.2026 #16: geneerisen arkkitehtuurirungon luonnos lisätty.
- 21.12.2026 #16:n tehtävät merkitty valmiiksi issuen kuvaukseen.
- 21.12.2026 PR #78 avattu: arkkitehtuuridokumentin malli (#16).
- 21.12.2026 PR #73 yhdistetty: jäädytyksen kopioiden SHA-256-tarkistus (#62).
- 21.12.2026 PR #75 yhdistetty: releaskuvauksen päivitys on idempotentti ja valmismerkki kirjoitetaan viimeisenä (#61).
- 21.12.2026 PR #74 yhdistetty: vienti vaiheittain ja ehyen version lukupolku (#60).
- 21.12.2026 PR #71 yhdistetty: pakollinen sarake hylkää tyhjän merkkijonon (#63).
- 21.12.2026 PR #58 yhdistetty: Ponytail-tarkistukset ja Shortcut-yhteenveto (#70).
- 21.12.2026 release v0.3.3 julkaistu (#66, #67).
- 21.12.2026 PR #69 yhdistetty: `gi_tahti_useat` usealle naapurustolle (#67).
- 21.12.2026 PR #68 yhdistetty: yhteinen tiedostolatauksen apuri `paikka.lahteet`-kirjastoon (#66).
- 13.12.2026 PR #54: release-valmistelu v0.3.2.
- 13.12.2026 PR #52: käyttöalueen poikkeus myös hakuun.

## Tiedossa olevat riskit ja huomiot

- Milestonen avoimet asiat #16, #24 ja #25 ovat odottamassa; release-valmistelu #25 tehdään viimeisenä.
- Pohja on julkinen repo: handoveriin ei kirjoiteta yksityisten projektien tietoja.
- Kirjaston tai uudelleenkäytettävän työnkulun rikkova muutos vaatii projekteilta tagin vaihdon (label `rikkova`).
