#!/bin/sh
# PreToolUse-hook Bash-komennoille: rtk kirjoittaa tuetut komennot muotoon `rtk <komento>`,
# jolloin tuloste tiivistetään. Jos rtk:ta ei ole asennettu, komento ajetaan sellaisenaan.
RTK="$(command -v rtk 2>/dev/null)"
if [ -z "$RTK" ] && [ -x "$HOME/.local/bin/rtk" ]; then
  RTK="$HOME/.local/bin/rtk"
fi
if [ -z "$RTK" ]; then
  cat >/dev/null
  exit 0
fi
exec "$RTK" hook claude
