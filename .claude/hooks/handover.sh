#!/usr/bin/env bash
# Tuo docs/handover.md:n Claude Code -session kontekstiin session alussa (SessionStart-hook, #199).
#
# SessionStart-hookin tuloste lisätään agentin kontekstiin, joten agentti näkee repon tilannekuvan
# heti ohjeiden jälkeen ilman erillistä lukukomentoa. Päivitysvelvoite on CLAUDE.md:n Handover-osiossa.
# Ei koskaan kaada sessiota: jos tiedosto puuttuu, tulostetaan varoitus.
set -u

TIEDOSTO="${CLAUDE_PROJECT_DIR:-.}/docs/handover.md"

if [ -r "$TIEDOSTO" ]; then
  echo "=== docs/handover.md (ehdoton sääntö: lue nyt, päivitä heti jokaisen muutoksen jälkeen ennen mitään muuta; ks. CLAUDE.md, Handover) ==="
  cat "$TIEDOSTO"
  echo "=== docs/handover.md päättyy ==="
else
  echo "VAROITUS: docs/handover.md puuttuu. Luo se ensimmäisenä (ks. CLAUDE.md, Handover)."
fi
exit 0
