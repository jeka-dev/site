#!/usr/bin/env bash
# Renders an asciinema cast into a GIF in the style of assets/screencasts/jeka.gif: GitHub Dark colors, JetBrains Mono,
# drawn at twice the size (sharp on high-density screens), in a square dark window with the three buttons.
# Usage: render.sh <cast> <jeka-user-home-to-hide> <out.gif> [cols] [rows]

set -euo pipefail
CAST="$1"; HIDE="$2"; OUT="$3"; COLS="${4:-90}"; ROWS="${5:-26}"
WORK="$(mktemp -d "$(dirname "$CAST")/render.XXXX")"
SCALE=2; FONT_SIZE=14; FPS=25
TERM_BG="0d1117"
THEME="$TERM_BG,e6edf3,484f58,ff7b72,3fb950,d29922,58a6ff,bc8cff,39c5cf,b1bac4,6e7681,ffa198,56d364,e3b341,79c0ff,d2a8ff,56d4dd,ffffff"
FONT_DIR="/Applications/IntelliJ IDEA.app/Contents/jbr/Contents/Home/lib/fonts"
font_args=(); [ -f "$FONT_DIR/JetBrainsMono-Regular.ttf" ] && font_args=(--font-dir "$FONT_DIR")

# Show the default ~/.jeka instead of the isolated JeKa home used for the recording; hide the cursor.
python3 -I - "$CAST" "$WORK/display.cast" "$HIDE" <<'EOF'
import json, sys
src, dst, hide = sys.argv[1:4]
lines = open(src, encoding="utf-8").read().splitlines()
events = [json.loads(l) for l in lines[1:] if l]
for e in events:
    if e[1] == "o":
        e[2] = (e[2].replace(hide, "~/.jeka").replace("$JEKA_USER_HOME", "~/.jeka")
                .replace("⏱️", "◷").replace("⏱", "◷").replace("\x1b[?25h", ""))
# Speed up the parts announced by a comment containing "(sped up <n>x)", until the next comment
import re
factor, shift, prev = 1.0, 0.0, 0.0
for e in events:
    t = e[0]
    shift += (t - prev) - (t - prev) / factor
    prev = t
    e[0] = round(t - shift, 6)
    if e[1] == "o" and "# " in e[2] and "\x1b[32m" in e[2]:
        m = re.search(r"\(sped up (\d+)x\)", e[2])
        factor = float(m.group(1)) if m else 1.0
events.insert(0, [0.0, "o", "\x1b[?25l"])
open(dst, "w", encoding="utf-8").write("\n".join([lines[0]] + [json.dumps(e, ensure_ascii=False) for e in events]) + "\n")
EOF

agg --cols "$COLS" --rows "$ROWS" --font-family "JetBrains Mono,SF Mono,Menlo" "${font_args[@]}" \
  --font-size $((FONT_SIZE * SCALE)) --fps-cap "$FPS" --idle-time-limit 3 --last-frame-duration 4 \
  --theme "$THEME" "$WORK/display.cast" "$WORK/term.gif"

W=$(ffprobe -v error -show_entries stream=width -of csv=p=0 "$WORK/term.gif")
H=$(ffprobe -v error -show_entries stream=height -of csv=p=0 "$WORK/term.gif")
PAD=$((8 * SCALE)); BAR=$((28 * SCALE))
WIN_W=$((W + 2 * PAD)); WIN_H=$((H + BAR + PAD))
magick -size "${WIN_W}x${WIN_H}" "xc:#$TERM_BG" \
  -fill '#ff453a' -draw "circle $((16 * SCALE)),$((14 * SCALE)) $((22 * SCALE)),$((14 * SCALE))" \
  -fill '#ffd60a' -draw "circle $((36 * SCALE)),$((14 * SCALE)) $((42 * SCALE)),$((14 * SCALE))" \
  -fill '#32d74b' -draw "circle $((56 * SCALE)),$((14 * SCALE)) $((62 * SCALE)),$((14 * SCALE))" \
  "$WORK/window.png"
ffmpeg -v error -y -loop 1 -i "$WORK/window.png" -i "$WORK/term.gif" \
  -filter_complex "[1]tpad=stop_mode=clone:stop_duration=4[t];[0][t]overlay=$PAD:$BAR:shortest=1,fps=$FPS,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=none" \
  "$OUT"
# Lossless frame optimization plus a light lossy pass: about 40 % smaller, no visible difference on terminal text
gifsicle -O3 --lossy=20 "$OUT" -o "$OUT"
rm -rf "$WORK"
echo "$OUT: $(magick identify -format '%wx%h' "$OUT[0]"), $(gifsicle -I "$OUT" | head -1 | awk '{print $3}') frames, $(wc -c < "$OUT") bytes"
