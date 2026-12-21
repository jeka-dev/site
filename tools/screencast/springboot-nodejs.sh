#!/usr/bin/env bash
# Scenario of the "Spring Boot + Node.js" demo, played inside `asciinema rec` from the root of a trimmed copy of
# jeka-dev/demo-project-springboot-angular: no Custom KBean, no end-to-end test (test/e2e, which that KBean excludes
# from the unit tests), no JaCoCo nor SonarQube, so that the two build files fit on the screen, and in the standard
# layout (src/main/java, src/main/resources, src/test/java) instead of the SIMPLE one. See README.md.
# JEKA_USER_HOME must point to an empty, isolated folder, and npm_config_cache to a folder inside it: the JDK,
# Node.js, the npm packages and the dependencies are then fetched for real.
# Requires Google Chrome, for the Angular tests (headless), jq, tree, and bat, which shows the build files in color
# (bat/themes/jeka-cards.tmTheme: property names orange, values green; for jeka.project.deps, bat/syntaxes: sections
# orange, coordinates white, versions green).
# On Apple Silicon, run it as an arm64 process (arch -arm64 /bin/bash springboot-nodejs.sh): from an x86_64 (Rosetta)
# shell, JeKa fetches an x86_64 JDK, which runs emulated, several times slower.
# render.sh drops two logs (see README.md) until JeKa stops showing them: https://github.com/jeka-dev/jeka/issues/656
# (the tar command of the nodejs plugin) and https://github.com/jeka-dev/jeka/issues/657 (Spring shutdown logs).

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
BLANK_BEFORE_COMMENT=1
BAT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/bat"
export BAT_CONFIG_PATH="$BAT_DIR/config" BAT_CACHE_PATH="$(mktemp -d)"
BAT_CONFIG_DIR="$BAT_DIR" bat cache --build --source "$BAT_DIR" > /dev/null

stop_app() { lsof -nP -tiTCP:8080 -sTCP:LISTEN 2>/dev/null | xargs kill 2>/dev/null; }

clear
comment "A Spring Boot 4 app with an Angular front end: two files configure its build"
run_raw "bat jeka.properties"
sleep 6

clear
run_raw "bat jeka.project.deps"
sleep 5
clear
# tree colors the folders in bold blue
export LS_COLORS="di=01;34"
# the folders down to src/main/java, plus the JeKa files, the resources (application.properties, logback.xml) and
# the Node.js build files of the Angular app (app-js/package.json, app-js/angular.json)
run_raw "tree -L 4 --dirsfirst --noreport -P 'jeka*|*.properties|*.xml|package.json|angular.json' -I 'com|model|service|user-*'"
sleep 5

# render.sh plays the part from a comment containing "(sped up <n>x)" to the next comment <n> times faster
comment "Build: JDK, Node.js, npm packages, Angular and Java tests, one JAR (sped up 10x)"
run_raw "jeka project: test pack --duration"

comment "The Angular build (@nodejs.buildDir), copied into the JAR (@nodejs.targetResourceDir)"
run_raw "tree --noreport app-js/dist/client/browser jeka-output/classes/static"
sleep 5
comment "Run it: one JAR serves the REST API and the Angular app"
run_raw "jeka -p | grep -o \"Started .* seconds\" &"
# Wait, unseen, until the app answers
until curl -s -o /dev/null localhost:8080; do sleep 0.3; done; sleep 0.5
run_raw "curl -s localhost:8080/users | jq -r '.[].name'"
run_raw "curl -s localhost:8080 | grep -o \"<title>.*</title>\""
sleep 2
stop_app
