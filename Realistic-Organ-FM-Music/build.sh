#!/bin/sh
# Build the two harness programs.
#   PORT  = a checkout of NHL94Genesis-C-Port with its submodules initialised
#   NUKED = a checkout of Nuked-OPN2 (https://github.com/nukeykt/Nuked-OPN2, LGPL-2.1)
# Usage: PORT=../NHL94Genesis-C-Port NUKED=../Nuked-OPN2 ./build.sh
set -e
: "${PORT:?set PORT}" "${NUKED:?set NUKED}"
HERE=$(cd "$(dirname "$0")" && pwd)
MDRT=$(sed -n 's/^MDRT *?= *//p' "$PORT/Makefile")
mkdir -p "$HERE/bin"
cc -O2 -I"$NUKED" -o "$HERE/bin/ymrender" "$HERE/harness/ymrender.c" "$NUKED/ym3438.c"
cd "$PORT"
cc -std=gnu11 -O2 -w -Isrc -Itest -Inative -I"$MDRT/include" -o "$HERE/bin/songrender" \
  $(ls src/*.c) mods/anims.c mods/cartridge.c mods/fight.c mods/moves.c mods/padx.c \
  mods/season_gen.c mods/season_hooks.c mods/season_pics.c mods/season_rt.c mods/ticker.c \
  native/ratings.c native/rules.c native/ext_none.c \
  "$HERE/harness/songrender.c" "$HERE/harness/fm_hal.c" -Wl,--unresolved-symbols=ignore-all -lm
echo "built bin/songrender and bin/ymrender"
