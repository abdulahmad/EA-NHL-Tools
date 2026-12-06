#!/bin/sh
# Render one song id from a ROM to MP3.
# Usage: ./render.sh ROM SONGID(hex, e.g. 5A) FRAMES OUT.mp3 [PATCH]
#   PATCH: 60 hex chars replacing FM patch 11 (the organ), e.g. one from patches/.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROM=$1; SID=$2; FR=$3; OUT=$4; PATCH=$5
TMP=$(mktemp -d)
"$HERE/bin/songrender" "$ROM" $((0x$SID)) "$FR" "$TMP/ym.log" $PATCH
"$HERE/bin/ymrender" "$TMP/ym.log" "$TMP/out.f32"
ffmpeg -loglevel error -y -f f32le -ar 53267 -ac 2 -i "$TMP/out.f32" \
  -af "highpass=f=15,aresample=44100,loudnorm=I=-16:TP=-1.5" -ar 44100 -b:a 192k "$OUT"
rm -r "$TMP"
