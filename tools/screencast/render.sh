#!/usr/bin/env bash
# Renders an asciinema cast into a GIF in the style of assets/screencasts/jeka.gif: GitHub Dark colors, JetBrains Mono,
# drawn at twice the size (sharp on high-density screens), in a square dark window with the three buttons.
# Options (environment): PROJECT_DIR=<folder to show as ~/name>, END_PAUSE=<seconds on the last frame, default 8>,
# POSTER_AT=<second of the video to use as start image, default: the last frame>, DROP_BLOCK=<regex of output to
# remove, see below>.
# Usage: render.sh <cast> <jeka-user-home-to-hide> <out.gif> [cols] [rows]

set -euo pipefail
CAST="$1"; HIDE="$2"; OUT="$3"; COLS="${4:-100}"; ROWS="${5:-26}"
WORK="$(mktemp -d "$(dirname "$CAST")/render.XXXX")"
SCALE=2; FONT_SIZE=14; FPS=25
TERM_BG="0d1117"
THEME="$TERM_BG,e6edf3,484f58,ff7b72,3fb950,d29922,58a6ff,bc8cff,39c5cf,b1bac4,6e7681,ffa198,56d364,e3b341,79c0ff,d2a8ff,56d4dd,ffffff"
FONT_DIR="/Applications/IntelliJ IDEA.app/Contents/jbr/Contents/Home/lib/fonts"
font_args=(); [ -f "$FONT_DIR/JetBrainsMono-Regular.ttf" ] && font_args=(--font-dir "$FONT_DIR")

# Show the default ~/.jeka instead of the isolated JeKa home used for the recording; hide the cursor.
python3 -I - "$CAST" "$WORK/display.cast" "$HIDE" "$COLS" <<'EOF'
import json, os, re, sys
src, dst, hide, cols = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
lines = open(src, encoding="utf-8").read().splitlines()
events = [json.loads(l) for l in lines[1:] if l]
def wrapped(path):
    """A regex matching path even when JeKa wraps it over several lines (a line break, then indentation)."""
    brk = r"(?:(?:\x1b\[[0-9;]*m)*\r?\n(?:\x1b\[[0-9;]*m)*[ \t]*)?"  # a line break, maybe within color codes
    return "".join(re.escape(c) + brk for c in path[:-1]) + re.escape(path[-1])
pdir = os.environ.get("PROJECT_DIR", "").rstrip("/")
# Merge the output written at the same instant (under 5 ms apart: the lines of one log message, written one by one by a
# filter), so that a path wrapped over several lines is in one event. Typing (25 ms per character) stays as it is.
merged = []
for e in events:
    if merged and e[1] == "o" and merged[-1][1] == "o" and e[0] - merged[-1][0] < 0.005:
        merged[-1][2] += e[2]
    else:
        merged.append(e)
events = merged
SGR = re.compile(r"\x1b\[[0-9;]*m")
def unwrap_paths(text):
    """Joins the lines JeKa cut inside a path: a full-width line whose last word is a path, followed by its
    continuation (indentation, then the rest). A line shorter than the terminal ended for real: kept as is."""
    out, last_full = [], False  # last_full: the last physical line of out[-1] was cut inside a path
    for line in re.split(r"(?<=\n)", text):
        cont = re.match(r"(?:\x1b\[[0-9;]*m)*[ \t]+(?=[^\s\x1b])", line)
        if out and last_full and cont:
            # drop the color codes around the break, so that the path is in one piece for the substitutions
            out[-1] = re.sub(r"(?:\x1b\[[0-9;]*m)*\r*\n\Z", "", out[-1]) + line[cont.end():]  # \r\r\n too
        else:
            out.append(line)
        visible = SGR.sub("", line.rstrip("\r\n"))
        last_full = (line.endswith("\n") and len(visible) == cols and "\r" not in visible
                     and "/" in visible.split(" ")[-1])
    return "".join(out)
# DROP_BLOCK: a regex (dot matches newlines) of output to remove, for JeKa logs that should not be shown; the README
# says which ones and why. It applies to the whole output, since one log entry, or its indent, can span several events.
drop_block = os.environ.get("DROP_BLOCK")
if drop_block:
    outs = [e for e in events if e[1] == "o"]
    text = "".join(e[2] for e in outs)
    keep = bytearray(b"\1") * len(text)
    dropped = 0
    for m in re.finditer(drop_block, text, flags=re.S | re.M):
        keep[m.start():m.end()] = bytes(m.end() - m.start())
        dropped += 1
    assert dropped, "DROP_BLOCK matched nothing"
    pos = 0
    for e in outs:
        n = len(e[2])
        e[2] = "".join(c for c, k in zip(e[2], keep[pos:pos + n]) if k)
        pos += n
for e in events:
    if e[1] == "o":
        e[2] = unwrap_paths(e[2])
        # PROJECT_DIR (optional): the project folder of the recording, shown as ~/<its name>
        if pdir:
            e[2] = re.sub(r"(?:file://)?" + wrapped(pdir), "~/" + os.path.basename(pdir), e[2])
        # also when JeKa prints it as a path relative to the current directory (../../../..<hide>)
        e[2] = re.sub(r"(?:\.\./)*\.\." + wrapped(hide), "~/.jeka", e[2])
        e[2] = re.sub(wrapped(hide), "~/.jeka", e[2])
        e[2] = (e[2].replace("$JEKA_USER_HOME", "~/.jeka")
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
# Download lines (JDK, GraalVM, JeKa distributions) in grey, whatever stream printed them: they are setup, not the demo
for e in events:
    if e[1] == "o":
        e[2] = re.sub(r"(?m)^([ \t]*)(Download[^\r\n]*)", lambda m: m.group(1) + "\x1b[90m"
                      + re.sub(r"\x1b\[[0-9;]*m", "", m.group(2)) + "\x1b[0m", e[2])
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
  -filter_complex "[1]tpad=stop_mode=clone:stop_duration=${END_PAUSE:-8}[t];[0][t]overlay=$PAD:$BAR:shortest=1,fps=$FPS,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=none" \
  "$OUT"
# Lossless frame optimization plus a light lossy pass: about 40 % smaller, no visible difference on terminal text
gifsicle -O3 --lossy=20 "$OUT" -o "$OUT"
# The page plays videos (lighter, with controls and a start image); the GIF stays for the READMEs.
BASE="${OUT%.gif}"
# ffmpeg shows the GIF's last frame for an instant only: pad it, then cut at the GIF's length, to keep the end pause.
GIF_DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
ffmpeg -v error -y -i "$OUT" -movflags +faststart -pix_fmt yuv420p \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=$FPS,tpad=stop_mode=clone:stop_duration=30" -t "$GIF_DURATION" \
  -c:v libx264 -crf 32 -preset slow -tune animation -an "$BASE.mp4"
if [ -n "${POSTER_AT:-}" ]; then   # start image: a chosen moment
  ffmpeg -v error -y -ss "$POSTER_AT" -i "$BASE.mp4" -frames:v 1 "$WORK/poster.png"
  magick "$WORK/poster.png" -quality 90 "$BASE-poster.webp"
else                               # start image: the end of the demo, results visible
  LAST=$(gifsicle -I "$OUT" | head -1 | awk '{print $3}')
  gifsicle --unoptimize "$OUT" "#$((LAST - 1))" > "$WORK/last.gif"
  magick "$WORK/last.gif" -quality 90 "$BASE-poster.webp"
fi
rm -rf "$WORK"
echo "$OUT: $(magick identify -format '%wx%h' "$OUT[0]"), $(wc -c < "$OUT") bytes; $BASE.mp4: $(wc -c < "$BASE.mp4") bytes; $BASE-poster.webp"
