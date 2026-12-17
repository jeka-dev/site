#!/usr/bin/env bash
# Scenario of the "Run from Git" demo, played inside `asciinema rec`: run, shorthand, Docker container, install,
# catalog.
# JEKA_USER_HOME must point to an empty, isolated folder: the first run is then fully cold.

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
BLANK_BEFORE_COMMENT=1
# Commands greyed by run_quiet run in a pseudo-terminal, where JeKa animates its progress lines; once filtered, their
# cursor moves would erase other lines. Turn the animations off for every jeka command, in the isolated JeKa home.
echo 'jeka.cmd._append=-la=false' >> "$JEKA_USER_HOME/global.properties"
REPO=https://github.com/jeka-dev/demo-cowsay

clear
comment "Run a Java app straight from its Git repository: nothing installed but jeka"
run "jeka -r $REPO -p \"Hello JeKa!\""

comment "Second run: the clone and the build are reused"
run "jeka -r $REPO -p \"Built once, starts at once\""

comment "Give it a short name of your own"
run "jeka setup: addShorthand content=\"cowsay=-r $REPO -p\""
run "jeka ::cowsay \"Hello from a shorthand\""

comment "Or run it in a Docker container, isolated from your machine (the build still runs here)"
run_quiet "jeka -r $REPO docker: build"
run "docker run --rm github.com_jeka-dev_demo-cowsay:latest \"Hello from a container\""

# Installed apps go to $JEKA_USER_HOME/apps, which users add to their PATH once
export PATH="$JEKA_USER_HOME/apps:$PATH"
comment "Or install it as a command on your PATH"
run_quiet "jeka app: install repo=$REPO name=cowsay tag=0.11.75"
comment "Then use it like any other command, in a pipe"
run "fortune -s | cowsay -f kitty"

comment "Publish your apps in a catalog: others run or install them by name"
run "jeka app: catalog name=djeang"
comment "Apps from outside jeka-dev need your trust first"
run "jeka app: trustUrl url=github.com/djeang/kill8"
run_quiet "jeka app: install repo=kill8@djeang"
# Something for kill8 to stop: a server on port 8081, started unseen. In a subshell, so that bash doesn't report
# its end ("Killed: 9") in the recording.
(python3 -m http.server 8081 > /dev/null 2>&1 &)
sleep 1
comment "kill8 frees a port held by a forgotten process"
run "kill8 8081"
sleep 2
