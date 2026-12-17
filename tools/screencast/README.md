# Terminal GIFs

The terminal demos of `landing-bold.html` are real recordings, rendered in one style (GitHub Dark colors, JetBrains
Mono, 100 columns, drawn at twice the size). Each one exists as `assets/screencasts/<name>.mp4` and
`<name>-poster.webp` (its last frame), which the page plays, and as `<name>.gif`, kept for the READMEs.

Requires asciinema, agg, ffmpeg, ImageMagick (`magick`), gifsicle, Docker, and `fortune`.

- `lib.sh`: what the scenarios share. Commands are typed like a person would, then run for real. JeKa's logs (stderr)
  are shown in grey and comments in green, so that the application output stands out (except in docker-native.sh,
  where the build output is the point and keeps its colors).
- `docker-native.sh` (`docker-native.gif`): the Docker image of a Spring Boot 4 app, its native executable and its native
  Docker image (the native builds are sped up 10x, which their comments say). Each run shows only Spring Boot's
  startup line. Run it as an arm64 process on Apple Silicon (see below).
- `run-from-git.sh` (`run-from-git.gif`): demo-cowsay run from its Git repository (cold, warm), a shorthand, in a Docker
  container, an install on the PATH used with fortune, and kill8 installed from a catalog.
- `render.sh`: renders a recording into the GIF, then the MP4 and the start image next to it. Its options (end
  pause, start image, hidden block) are described at its top.

Each scenario is recorded in an empty, isolated JeKa home, so that the downloads (JDK, dependencies, GraalVM) happen
for real and your `~/.jeka` is left untouched. The rendering shows that home as `~/.jeka`.

```shell
# Docker & native, from a copy of sample-apps/taskboard of jeka-dev/benchmark-jeka-maven-gradle, without the
# jeka.version line of its jeka.properties: the JeKa installed on the PATH, a local build of the current master, runs
# it (it wraps long lines at word boundaries and keeps their indentation). That build looks for its plugins at version
# master-SNAPSHOT, so copy them into the isolated JeKa home first.
docker image rm -f taskboard:latest native-taskboard:latest
export JEKA_USER_HOME=$(mktemp -d)
mkdir -p $JEKA_USER_HOME/maven-publish-dir/dev/jeka
cp -R ~/.jeka/maven-publish-dir/dev/jeka/{springboot-plugin,jib-plugin} $JEKA_USER_HOME/maven-publish-dir/dev/jeka/
cd <copy of taskboard>
asciinema rec --overwrite --cols 100 --rows 26 \
    --command "arch -arm64 /bin/bash <this repo>/tools/screencast/docker-native.sh" docker.cast
PROJECT_DIR=$PWD bash <this repo>/tools/screencast/render.sh docker.cast "$JEKA_USER_HOME" \
    <this repo>/assets/screencasts/docker-native.gif 100 26

# Run from Git, from the root of this repo. The apps run from Git pin their own JeKa version: jeka.distrib.location,
# read by the jeka script from the environment, makes the local build of the current master run them instead.
export JEKA_USER_HOME=$(mktemp -d)
asciinema rec --overwrite --cols 100 --rows 26 \
    --command "env jeka.distrib.location=<jeka repo>/core/jeka-output/distrib bash tools/screencast/run-from-git.sh" run.cast
# POSTER_AT: the start image shows fortune | cowsay (about 66 s in), not the catalog at the end; check it after a
# new recording
POSTER_AT=66 bash tools/screencast/render.sh run.cast "$JEKA_USER_HOME" assets/screencasts/run-from-git.gif 100 26
```

`jeka.gif` (the build demo) comes from `race/record.sh` of the Commons Lang benchmark repository, with the same style:
`RACE_TOOLS=jeka RACE_COLS=100 RACE_ROWS=24 RACE_SCALE=2 RACE_FRAME=bare RACE_JEKA=jeka race/record.sh`. Its MP4 and
start image were made with the same ffmpeg and gifsicle commands as the end of `render.sh`.
