#!/usr/bin/env bash
# Scenario of the "Run an app from Git" demo, played inside `asciinema rec`.
# JEKA_USER_HOME must point to an empty, isolated folder: the first run is then fully cold.

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
REPO=https://github.com/jeka-dev/demo-cowsay

clear
comment "Run a Java app straight from its Git repository: nothing installed but jeka"
run "jeka -r $REPO -p \"Hello JeKa!\""

comment "Second run: the clone and the build are reused"
run "jeka -r $REPO -p \"Built once, starts at once\""

comment "Give it a short name of your own"
run "jeka setup: addShorthand content=\"cowsay=-r $REPO -p\""
run "jeka ::cowsay \"Hello from a shorthand\""
sleep 2
