#!/usr/bin/env bash
# Scenario of the "Install & share" demo, played inside `asciinema rec`.
# Record it after run-from-git.sh, with the same JEKA_USER_HOME: the JDK and JeKa are already there, as for a user
# who carries on.

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
REPO=https://github.com/jeka-dev/demo-cowsay

clear
# Installed apps go to $JEKA_USER_HOME/apps, which users add to their PATH once
export PATH="$JEKA_USER_HOME/apps:$PATH"
comment "Install a Java app from Git as a command on your PATH"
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

# render.sh plays the part from a comment containing "(sped up <n>x)" to the next comment <n> times faster
comment "Make it a native executable: GraalVM is fetched for you (sped up 6x)"
run_quiet "jeka app: uninstall name=cowsay"
run_quiet "jeka app: install repo=$REPO name=cowsay tag=0.11.75 runtime=NATIVE"
# macOS checks a new executable on its first launch (about 0.9 s): launch it once, unseen, so that the timed run
# shows the startup of the app (about 0.01 s), not this one-time check.
cowsay warm-up > /dev/null 2>&1
comment "Starts in milliseconds"
run "time cowsay \"Native now\""
sleep 2
