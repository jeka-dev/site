#!/usr/bin/env bash
# Shared helpers of the terminal demo scenarios (run-from-git.sh, install-and-share.sh), played inside `asciinema rec`.
# Commands are typed with a short delay per character, like a person would, then run for real.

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
