#!/usr/bin/env bash
# Scenario of the "Run an app straight from Git" demo, played inside `asciinema rec`.
# Commands are typed with a short delay per character, like a person would, then run for real.
# JEKA_USER_HOME must point to an empty, isolated folder: the first run is then fully cold.

set -uo pipefail
REPO=https://github.com/jeka-dev/demo-cowsay

type_line() {  # prints the prompt and types the text
  printf '\033[1;35m❯\033[0m '
  local text="$1" i
  for ((i = 0; i < ${#text}; i++)); do
    printf '%s' "${text:i:1}"
    sleep 0.025
  done
  sleep 0.4
  printf '\n'
}

comment() {
  printf '\033[32m# %s\033[0m\n' "$1"
  sleep 1.2
}

# JeKa writes its logs (clone, downloads, build tasks) to stderr, and the application its output to stdout.
# Shows stderr in grey (the theme's bright black), without its own colors, so that the application output stands out.
dim_stderr() {
  # A spinner redraws its line with carriage returns: keep only what is visible after the last one.
  perl -pe 'BEGIN { $| = 1 } s/\e\[[0-9;]*m//g; s/.*\r//; s/^(.+)$/\e[90m$1\e[0m/'
}

run() {  # run <command> [<text shown instead>]
  type_line "${2:-$1}"
  eval "$1" 2> >(dim_stderr >&2)
  sleep 1.5
}

run_quiet() {  # run <command>, all its output in grey: for JeKa commands that log on stdout (app: install...)
  type_line "$1"
  eval "$1" 2>&1 | dim_stderr
  sleep 1.5
}

clear
comment "Run a Java app straight from its Git repository: nothing installed but jeka"
run "jeka -r $REPO -p \"Hello JeKa!\""

comment "Second run: the clone and the build are reused"
run "jeka -r $REPO -p \"Built once, starts at once\""

comment "Give it a short name of your own"
run "jeka setup: addShorthand content=\"cowsay=-r $REPO -p\""
run "jeka ::cowsay \"Hello from a shorthand\""

# Installed apps go to $JEKA_USER_HOME/apps, which users add to their PATH once
export PATH="$JEKA_USER_HOME/apps:$PATH"
comment "Or install it as a command on your PATH"
run_quiet "jeka app: install repo=$REPO name=cowsay tag=0.11.75"
comment "Then use it like any other command, in a pipe"
run "fortune -s | cowsay -f kitty"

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
