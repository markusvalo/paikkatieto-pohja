# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Tiedosto kertoo,
> missä työ on nyt. Pysyvät säännöt ovat `CLAUDE.md`:ssä, ja historia on Gitissä, issueissa ja PR:issä.
>
> Pohjasta luodussa projektissa tämä tiedosto korvataan heti projektin omalla tilalla.

**Päivitetty:** 29.12.2026, #25 (PR #86, release v0.4.0) · **main:** `1ec1bb3` (PR #85, 29.12.2026)

## Tila yhdellä silmäyksellä

- **Uusin release:** v0.4.0 (29.12.2026, `1ec1bb3`): tiukempi merkistö- ja pakollisten sarakkeiden tarkistus,
  SHA-256 jäädytyksessä, viennin kirjoitusjärjestys ja QGISin WMS-tasot. Projektit kutsuvat kirjastoa ja
  uudelleenkäytettäviä työnkulkuja tagilla.
- **Työn alla:** ei avointa milestonea. v0.4.0 suljettu 29.12.2026 (0 avointa tehtävää).
- Julkaistut milestonet v0.3.0, v0.3.1 ja v0.3.2 suljettu 16.12.2026 (0 avointa tehtävää).

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| – | Ei keskeneräistä työtä | Projektit siirtyvät v0.4.0:aan omissa PR:issään. |

## Odottaa ylläpitäjää

- Ei avoimia ylläpitäjän toimenpiteitä.

## Ympäristö

- Kirjasto `src/paikka` (ADR 0004) ja uudelleenkäytettävät työnkulut `vienti.yml`, `tarkistus.yml` ja
  `jaadytys.yml` (ADR 0005). Esimerkkikutsut ovat `*-esimerkki.yml`-tiedostoissa.
- CI: testit ja linttaus (`ci.yml`), *Handover* (`handover.yml`) sekä *Shortcut-yhteenveto*
  (`shortcut-summary.yml`). Dependabot päivittää Actions-versiot kuukausittain.
- Claude Code -sessioissa SessionStart-hookit asentavat rtk:n ja tuovat tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 29.12.2026 release v0.4.0 julkaistu ja milestone suljettu (#25).
- 29.12.2026 PR #85 yhdistetty: release-valmistelu v0.4.0 (#25) ja WMS-tasojen yhtenäinen muoto (#84).
- 29.12.2026 PR #82 yhdistetty (#81): ISO-8859-15:nä luettu UTF-8 (`Ã€` = ä) tunnistetaan ja korjataan oikein; QGIS-skriptissä sama lista.
- 21.12.2026 PR #78 yhdistetty: arkkitehtuuridokumentin malli (#16).
- 21.12.2026 PR #77 yhdistetty: QGISin WMS-tuki ja tyylitestit (#24).
- 21.12.2026 PR #76 yhdistetty: handover vastaavaan tilanteeseen (#61).
- 21.12.2026 PR #75 yhdistetty: releaskuvauksen päivitys on idempotentti ja valmismerkki kirjoitetaan viimeisenä (#61).
- 21.12.2026 PR #74 yhdistetty: vienti vaiheittain ja ehyen version lukupolku (#60).
- 21.12.2026 PR #73 yhdistetty: jäädytyksen kopioiden SHA-256-tarkistus (#62).
- 21.12.2026 PR #72 yhdistetty: raakatiiviste sisältää attribuutit (#59).

## Tiedossa olevat riskit ja huomiot

- v0.4.0 muuttaa käyttäytymistä: tarkistus hylkää tyhjän merkkijonon pakollisessa sarakkeessa (#63) ja
  ISO-8859-15-mojibaken (#81), ja raakatiiviste kattaa attribuutit (#59), joten ensimmäinen haku tallentaa
  raakadatan uudelleen.
- Tagissa v0.3.3 `paikka --versio` näyttää 0.3.2, koska versiota ei nostettu. Korjaantuu v0.4.0:ssa.
- Pohja on julkinen repo: handoveriin ei kirjoiteta yksityisten projektien tietoja.
- Kirjaston tai uudelleenkäytettävän työnkulun rikkova muutos vaatii projekteilta tagin vaihdon (label `rikkova`).
