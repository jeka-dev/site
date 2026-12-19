#!/usr/bin/env bash
# Scenario of the "Docker & native" demo, played inside `asciinema rec` from the root of a Spring Boot project:
# a copy of sample-apps/taskboard of the benchmark repository (jeka-dev/benchmark-jeka-maven-gradle).
# JEKA_USER_HOME must point to an empty, isolated folder: the JDK, dependencies and GraalVM are then fetched for real.
# On Apple Silicon, run it as an arm64 process (arch -arm64 /bin/bash docker-native.sh): from an x86_64 (Rosetta)
# shell, JeKa fetches an x86_64 GraalVM, whose native-image crashes under emulation.

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
BLANK_BEFORE_COMMENT=1
# No Docker CLI hints: stopping the container on purpose would end with "What's next: Debug this container error..."
export DOCKER_CLI_HINTS=false

native_run() {
  # Stop the app, unseen, 2 seconds after its process appears (whatever the typing takes)
  (until pgrep -f 'jeka-output/taskboard' > /dev/null; do sleep 0.2; done; sleep 2; pkill -INT -f 'jeka-output/taskboard') &
  comment "Starts in milliseconds"
  run "./jeka-output/taskboard | grep -o \"Started .* seconds\""
}
# NATIVE_RUN_ONLY=1: only this last step, to record it again on its own
if [ "${NATIVE_RUN_ONLY:-}" = 1 ]; then native_run; sleep 2; exit 0; fi

clear
comment "A Spring Boot 4 app: build its Docker image, no Dockerfile to write"
run_raw "jeka docker: build --duration"
# Stop the container, unseen, once it has started
(until docker logs taskboard 2>/dev/null | grep -q 'Started '; do sleep 0.5; done; sleep 1; docker stop taskboard > /dev/null 2>&1) &
comment "Run the image: only the startup line is shown"
run "docker run --rm --name taskboard taskboard | grep -o \"Started .* seconds\""

# render.sh plays the part from a comment containing "(sped up <n>x)" to the next comment <n> times faster
comment "Or compile it to a native executable: GraalVM is fetched for you (sped up 10x)"
run_raw "jeka native: compile --duration"
# macOS checks a new executable on its first launch: launch it once, unseen, so that the run below shows the startup
# of the app, not this one-time check.
# SIGTERM: a background process of a non-interactive shell ignores SIGINT.
(./jeka-output/taskboard > /dev/null 2>&1 &); sleep 4; pkill -f 'jeka-output/taskboard'
wait_port_free() { while lsof -nP -iTCP:8080 -sTCP:LISTEN > /dev/null 2>&1; do sleep 0.3; done; }
wait_port_free
native_run

wait_port_free
comment "Or ship it as a native Docker image (sped up 10x)"
run_raw "jeka docker: buildNative --duration"
# Stop the container, unseen, once it has started
(until docker logs taskboard-native 2>/dev/null | grep -q 'Started '; do sleep 0.5; done; sleep 1; docker stop taskboard-native > /dev/null 2>&1) &
comment "The native image starts in milliseconds too"
run "docker run --rm --name taskboard-native native-taskboard | grep -o \"Started .* seconds\""
sleep 2
