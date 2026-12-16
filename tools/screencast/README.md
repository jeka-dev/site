# Terminal GIFs

The terminal demos of `landing-bold.html` (`assets/screencasts/*.gif`) are real recordings, rendered in one style
(GitHub Dark colors, JetBrains Mono, 90 columns, drawn at twice the size).

Requires asciinema, agg, ffmpeg, ImageMagick (`magick`), gifsicle, and `fortune` for the second demo.

- `lib.sh`: what the scenarios share. Commands are typed like a person would, then run for real. JeKa's logs (stderr)
  are shown in grey and comments in green, so that the application output stands out.
- `run-from-git.sh` (`run-from-git.gif`): a cold run of demo-cowsay from its Git repository, a warm run, a shorthand.
- `install-and-share.sh` (`install-and-share.gif`): an install on the PATH used in a pipe, kill8 installed from a
  catalog, a native install. The native compilation is sped up 6x, which its comment says.
- `render.sh`: renders a recording into a GIF.

Both are recorded in one isolated JeKa home, so that the first run is cold (clone, JDK and JeKa downloads, build) and
your `~/.jeka` is left untouched. The rendering shows that home as `~/.jeka`.

```shell
export JEKA_USER_HOME=$(mktemp -d)
asciinema rec --overwrite --cols 90 --rows 26 --command "bash tools/screencast/run-from-git.sh" run.cast
asciinema rec --overwrite --cols 90 --rows 26 --command "bash tools/screencast/install-and-share.sh" install.cast
bash tools/screencast/render.sh run.cast "$JEKA_USER_HOME" assets/screencasts/run-from-git.gif 90 26
bash tools/screencast/render.sh install.cast "$JEKA_USER_HOME" assets/screencasts/install-and-share.gif 90 26
```

`jeka.gif` (the build demo) comes from `race/record.sh` of the Commons Lang benchmark repository, with the same style.
