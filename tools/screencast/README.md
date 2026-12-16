# Terminal GIFs

The terminal demos of `landing-bold.html` (`assets/screencasts/*.gif`) are real recordings, rendered in one style
(GitHub Dark colors, JetBrains Mono, 90 columns, drawn at twice the size).

Requires asciinema, agg, ffmpeg, ImageMagick (`magick`) and gifsicle.

## Run from Git (`run-from-git.gif`)

Recorded in an empty, isolated JeKa home, so that the first run is cold (clone, JDK and JeKa downloads, build) and your
`~/.jeka` is left untouched. The rendering shows that home as `~/.jeka`. The script shows JeKa's logs (stderr) in grey
and its comments in green, so that the application output stands out.

```shell
HOME_DIR=$(mktemp -d)
JEKA_USER_HOME=$HOME_DIR asciinema rec --overwrite --cols 90 --rows 26 \
    --command "bash tools/screencast/run-from-git.sh" run-from-git.cast
bash tools/screencast/render.sh run-from-git.cast "$HOME_DIR" assets/screencasts/run-from-git.gif 90 26
```

`jeka.gif` (the build demo) comes from `race/record.sh` of the Commons Lang benchmark repository, with the same style.
