#!/usr/bin/env bash
# Asentaa rtk:n (https://github.com/rtk-ai/rtk) Claude Code -session alussa (SessionStart-hook).
#
# rtk tiivistää komentojen tulosteen (git, ls, pytest, gradle …) ennen kuin se menee
# tekoälyagentin kontekstiin. Komennot kirjoitetaan uudelleen rtk-hook.sh:ssa (PreToolUse).
#
# - Versio ja SHA-256-summat on kiinnitetty tähän tiedostoon: päivitys on tietoinen muutos
#   (vaihda RTK_VERSIO ja summat julkaisun checksums.txt-tiedostosta).
# - Ei koskaan kaada sessiota: virhetilanteessa tulostetaan varoitus ja jatketaan ilman rtk:ta.
# - Jos rtk on jo asennettu (esim. omalla koneella), mitään ei ladata.
set -u

RTK_VERSIO="v1.3.0"
BIN="$HOME/.local/bin"

varoita() { echo "rtk-asenna: $*" >&2; exit 0; }

# Bash-työkalu näkee ~/.local/bin:n (rtk-hook kirjoittaa komennot muotoon `rtk …`).
if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  echo "export PATH=\"$BIN:\$PATH\"" >> "$CLAUDE_ENV_FILE"
fi

if command -v rtk >/dev/null 2>&1 || [ -x "$BIN/rtk" ]; then
  exit 0
fi

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64|Linux-amd64)
    KOHDE="x86_64-unknown-linux-musl"
    SUMMA="cdef84131115926a1a9c42aa4ec24cdadfac430d757f90424d3c07876aa83163" ;;
  Linux-aarch64|Linux-arm64)
    KOHDE="aarch64-unknown-linux-musl"
    SUMMA="82c3f2e3e60dc11f7e2c55656ca262fd52108ebe521f5cd3cae90c6a17691dc9" ;;
  Darwin-x86_64)
    KOHDE="x86_64-apple-darwin"
    SUMMA="c60a043078b119053d9ddad781778007f1483e78e567900a3218dc5a48b6ee2f" ;;
  Darwin-arm64)
    KOHDE="aarch64-apple-darwin"
    SUMMA="f815ede4d19294150fb4d5cd6be337a2007ac621b8d3f669f5c9dce7996ef134" ;;
  *)
    # Esim. Windows: asenna käsin (winget install rtk-ai.rtk), muuten jatketaan ilman rtk:ta.
    exit 0 ;;
esac

TMP="$(mktemp -d)" || varoita "väliaikaiskansiota ei voitu luoda"
trap 'rm -rf "$TMP"' EXIT
URL="https://github.com/rtk-ai/rtk/releases/download/$RTK_VERSIO/rtk-$KOHDE.tar.gz"

curl -fsSL --retry 2 --max-time 60 "$URL" -o "$TMP/rtk.tar.gz" \
  || varoita "lataus epäonnistui ($URL), jatketaan ilman rtk:ta"

if command -v sha256sum >/dev/null 2>&1; then
  TODELLINEN="$(sha256sum "$TMP/rtk.tar.gz" | awk '{print $1}')"
else
  TODELLINEN="$(shasum -a 256 "$TMP/rtk.tar.gz" | awk '{print $1}')"
fi
[ "$TODELLINEN" = "$SUMMA" ] || varoita "tarkistussumma ei täsmää, rtk:ta ei asennettu"

tar -xzf "$TMP/rtk.tar.gz" -C "$TMP" rtk || varoita "purku epäonnistui"
mkdir -p "$BIN" && install -m 0755 "$TMP/rtk" "$BIN/rtk" || varoita "asennus kansioon $BIN epäonnistui"

# Pilvisessiossa (root) myös PATHissa valmiiksi olevaan kansioon.
if [ -w /usr/local/bin ]; then
  ln -sf "$BIN/rtk" /usr/local/bin/rtk 2>/dev/null || true
fi

echo "rtk-asenna: $("$BIN/rtk" --version) asennettu" >&2
exit 0
