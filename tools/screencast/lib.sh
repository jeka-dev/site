#!/usr/bin/env bash
# Shared helpers of the terminal demo scenarios (docker-native.sh, run-from-git.sh), played inside `asciinema rec`.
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
  # BLANK_BEFORE_COMMENT=1: a blank line before each comment but the first, to separate the steps
  if [ -n "${BLANK_BEFORE_COMMENT:-}" ] && [ -n "${_commented:-}" ]; then printf '\n'; fi
  _commented=1
  printf '\033[32m# %s\033[0m\n' "$1"
  sleep 1.2
}

# JeKa writes its logs (clone, downloads, build tasks) to stderr, and the application its output to stdout.
# Shows stderr in grey (the theme's bright black), without its own colors, so that the application output stands out.
dim_stderr() {
  # A spinner redraws its line with carriage returns: keep only what is visible after the last one.
  # A pseudo-terminal (see run_quiet) ends lines with \r\n: make them \n first.
  # Then drop every cursor and color code, and keep the last non-blank part of a line redrawn with carriage returns
  # (spinners, progress lines).
  # Lines end with \r\n: while script runs, the recording terminal is in raw mode, where \n alone doesn't go back to
  # the start of the line.
  # JeKa truncates a line it wrapped with "\r, move right n columns, erase to the end": keep its first n characters.
  perl -pe 'BEGIN { $| = 1 } s/\r\n\z/\n/; s/\e\[[0-9;]*m//g;
            1 while s/^([^\r]*)\r\e\[(\d+)C\e\[K/substr($1, 0, $2)/e;
            s/\e\[[0-9;?]*[A-Za-z]//g;
            my $nl = s/\n\z// ? "\r\n" : ""; my @parts = grep { /\S/ } split /\r/, $_;
            $_ = (@parts ? "\e[90m$parts[-1]\e[0m" : "") . $nl'
}

run() {  # run <command> [<text shown instead>]
  type_line "${2:-$1}"
  eval "$1" 2> >(dim_stderr >&2)
  sleep 1.5
}

run_quiet() {  # run <command>, all its output in grey: for JeKa commands that log on stdout (app: install...)
  type_line "$1"
  # 'script' runs it in a pseudo-terminal of the recording's size: JeKa then wraps its long lines and keeps their
  # indentation, which it only does on a terminal. Its output is greyed afterwards.
  script -q /dev/null bash -c "$1" 2>&1 | dim_stderr
  sleep 1.5
}

run_raw() {  # run <command> with its output as is, JeKa's own colors included
  type_line "$1"
  eval "$1"
  sleep 1.5
}
