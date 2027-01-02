# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

The JeKa landing page, served at https://jeka.dev/ by GitHub Pages (see `CNAME`). It is a plain static site: there is no build step, no package manager, no tests, and no linter. Changes go live when pushed to `master`.

To preview locally, serve the repo root with any static server, for example `python3 -m http.server 8000`, then open http://localhost:8000.

## Structure

- `index.html` is the whole site: a single long page. It contains:
  - a large inline `<style>` block at the top (about lines 26–313) holding all custom styles for the site, mostly the `snippet-*` code-card styles and the hero snippet. Put new custom CSS here, not in `css/`.
  - sections in page order: hero with particles, feature highlights, code snippet cards, `#about`, the asciinema screencasts (`#seeinaction`), `#download`, and the footer (`#contact`).
  - a small inline script at the bottom for smooth scrolling to `#` anchors.
- `css/*.min.css`, `js/vendors.min.js`, `js/main.js`, `js/jquery.js`, and `fonts/` are minified third-party template code (Bootstrap, Swiper, particles, and so on). Treat them as vendor code and don't edit them. The page relies on the template's utility classes (`pt-0`, `fw-600`, `alt-font`, `text-dark-gray`, ...) and on `data-*` attributes (`data-particle`, `data-slider-options`) that `main.js` reads at runtime.
- Code snippets in the cards are hand-highlighted HTML inside `<pre class="snippet-carousel-body"><code>`, using `snippet-token-*` spans (`annotation`, `string`, `comment`, `key`, `value`, `version`, `section`, ...). There is no syntax-highlighting library. When you edit a snippet, wrap tokens in these spans by hand and keep the whitespace exact, because the content sits inside `<pre>`. The colors for each token class are defined in the inline `<style>` block.
- `install.sh` and `install.ps1` are the public JeKa installer scripts, served from this domain (`https://jeka.dev/install.sh`). They download JeKa from Maven Central. Changing them affects every user who installs JeKa.
- `license-free.txt` and `license-premium.txt` are served as public license texts.
- `_layouts/redirect.html` is a Jekyll layout for meta-refresh redirects (`page.redirect_to`).
- `old-site/` is the previous version of the site, kept for archive and reference. It isn't linked from the current page.
- `assets/screencasts/` holds the source material (scenarios, `.cast` files, videos, Keynote files) for the demos embedded from asciinema.org. Its `README.MD` lists the recording tools. `jeka.gif` there is the terminal recording shown on `landing-bold.html`.
- `landing-bold.html` is the next landing page: it will soon replace `index.html` (decided by the maintainer on 25 December 2026). Work on it first, and put in both pages what must survive the switch (metadata, structured data, analytics). Before the switch, move out of `index.html` what `tools/gen_landing.py` reads from it: the schema.org block. It is **generated**: edit `tools/gen_landing.py` and run `python3 tools/gen_landing.py .` from the repo root, never edit the HTML by hand. In the script:
  - the "Show me the code" section is `CODE_CARDS`. Its four examples (`PROPS_EXAMPLE`, `DEPS_EXAMPLE`, `COMMAND_EXAMPLE`, `CUSTOM_EXAMPLE`) are the page's own, highlighted by `_props`, `_tok` and `_java`. Keep them short, with an obvious result (decided by the maintainer on 26 December 2026). The Java ones show what properties can't do: your own commands, with third-party libraries through `@JkDep`, and custom logic in the build. Check any key or API you put there against the JeKa docs or sources (`~/IdeaProjects/jeka`). Lines over 66 characters don't fit a card: an assert rejects them; split long property values with a trailing `\`. The properties card has no comments and a one-sentence note linking to the docs (decided by the maintainer on 26 December 2026, to keep it light). Multi-value keys take a meaningful name (`@docker.jvmImage.agents.otel.…`), not an index.
  - the hero's build files (`BENCH_PROPS`, `BENCH_DEPS`) are the benchmark's Spring Boot app, not the `index.html` examples. The page compares their line count with the Gradle and Maven files of `minimal-builds/` in `jeka-dev/benchmark-jeka-maven-gradle` (`MINIMAL_BUILDS`): three equivalent builds, checked by a workflow there. Never compare with the benchmark's own `pom.xml` and `build.gradle`, which do more.
  - the yellow band (`FACTS`) and the benchmark section (`BENCH`) quote the published benchmark; keep them consistent with each other. The band has the JAR size (check it at each release), a cold time, a warm one (decided by the maintainer on 26 December 2026) and the time in builds of an agent's session, with its cost in tokens: next to the warm one, always give Gradle with its daemon, which is faster, and without. The Docker image figures are those with Jib for every tool: the default builds don't compare (buildpacks for Maven and Gradle, a Dockerfile for JeKa and Mill).
  - the hero puts three messages forward (`HERO_POINTS`, decided by the maintainer on 1 January 2027): light, fast, optimized for AI agents. Each links to its proof on the page. Keep them to a few words.
  - the speed line (`SPEED`) heads the yellow band, next to the figures that prove it (moved from the hero by the maintainer on 26 December 2026), and links to `#benchmark`. The hero's bottom padding is small so that this line shows on the first screen. Keep it short, and keep "from the first command": JeKa leads from cold, and warm Gradle stays slightly ahead.
  - the menu's logo is JeKa's usual pink and violet knight (`img/plain-logo.svg`), as on GitHub and the plugin banners (decided by the
    maintainer on 26 December 2026). Keep its white tile: without it, the knight's base fades into the violet background.
  - the hero shows no install command (decided by the maintainer on 26 December 2026, to keep it light): "Get started" opens the
    installation page of the docs, which leads to the Quick Start.
  - `AGENT_BENCH`, the "In the hands of an AI agent." block, quotes the agent benchmark: update its bars and the Sonnet sentence of its note with each new campaign. Opus is the reference (decided by the maintainer on 2 January 2027); keep the sentence on Sonnet, where Gradle is the fastest with JeKa 0.12.5.
  - Android has no place on the page while its plugin is experimental and not released: no block, no card in the tech grid (`TECHS` lists only what JeKa supports today). The figures of the AntennaPod port are in `JEKA_PORT.md` of `jeka-dev/port-AntennaPod`. Revisit once the plugin is released.
  - the "Why JeKa" block (`PILLARS`) gives three reasons, one or two short sentences each (decided by the maintainer on 26 December
    2026, to keep it light): Java instead of XML or a DSL (keep there that custom classes, a
    complete plugin or the whole CI logic can live in the repo, tested, with no separate project: the maintainer wants this argument), blank machines
    (with apps run from their Git repo or installed on the PATH, also wanted by the maintainer), AI agents (offline guide
    and online documentation in one file, `llms-full.txt`). The rest has its own section. The advice on
    migrations (`MIGRATING`) sits at the bottom, under the tech grid.
  - the "Your CI, in Java." section (`#ci`) has three cards: two short workflows stacked on the left (one step, one step per stage) and
    the Java they call on the right (decided by the maintainer on 26 December 2026: no third YAML card).
  - no section on running apps from Git (removed by the maintainer on 26 December 2026): the second "Why JeKa" card says it, and links
    to its video in the demo tabs (`data-demo-tab="tab-git"`).
  - the "Open source" block (`LASTING`, under the "Why JeKa" pillars) shows the license and OW2 only: no age of the project, no number or date of releases (decided by the maintainer on 26 December 2026, to keep it light). The maintainer confirmed the OW2 wording ("Supported by OW2") and logo. A "no lock-in" line stays out until a migration back to Maven or Gradle is tested (jeka-dev/jeka#681).
  - the "See it run." section (`#demo`) shows four terminal videos in tabs (`DEMO_JS`): `assets/screencasts/jeka.mp4` (the build), `springboot-nodejs.mp4` (the build files, folder tree, build and run of a Spring Boot + Angular app), `docker-native.mp4` (Docker image, native executable and native image of a Spring Boot app) and `run-from-git.mp4` (run, install and share apps from Git, a side feature: one tab only), each with a `-poster.webp` start image (the last frame, except for `run-from-git`: a frame that shows its message, not the catalog's trust step), and their pixel size in the `<video>` tags; update `width`/`height` when one changes. Videos load nothing until shown (`preload="none"`); the one of the shown tab plays while the section is on screen and starts over when its tab is chosen. The `.gif` files stay in the repo for READMEs; the page doesn't use them. Keep the videos one at a time at full width: side by side, their 100-column text gets too small to read. The four are recorded at 100 columns, so their text has the same size. Re-record `springboot-nodejs`, `docker-native` and `run-from-git` (GIF, MP4 and start image) with the scripts and instructions in `tools/screencast/`; keep the commands in line with the JeKa docs.

  The page is standalone: it uses `css/icon.min.css` for icons and files from `img/` and `assets/`, but none of the template CSS or JS. Under 520px wide, the nav collapses behind a menu button and the demo tabs form a 2 × 2 grid.
- `README.md` lists background-image generators used for the SVG backgrounds in `img/` (bgjar.com, svgbackgrounds.com).

## Indexing

- `robots.txt` lets every crawler in, AI ones included, except in `old-site/`. `sitemap.xml` lists the canonical pages of this domain only. `llms.txt` sends AI agents to the documentation: keep it short, its details live in the `llms.txt` of `jeka-dev/jeka`.
- `google*.html` proves to Google Search Console that the maintainer owns the site: never delete it.
- `landing-bold.html` declares `https://jeka.dev/` as its canonical URL, as `index.html` does: the two present the same product, and search engines should keep one. Nothing to change when it replaces `index.html`.
- The schema.org block (`application/ld+json`) is written in `index.html`; `gen_landing.py` copies it. Run it again after a change.
- `img/social-card.png` (1200 × 630) is the preview shown when a page is shared: a screenshot of the hero of `landing-bold.html`, without its menu and buttons.

## Audience

- Both pages load the GoatCounter script (account `jeka`): at the end of `index.html`, and from `COUNTER` in `tools/gen_landing.py`. `README.md` tells where to read the traffic.

## Landing page messaging

- Core positioning: "The build tool that speaks Java", "Drop XML and DSLs", "Configure with properties. Customize with Java."
- Speed and size claims must quote the published benchmark (https://jeka-dev.github.io/benchmark-jeka-maven-gradle/), with the context each figure was measured in, and keep its caveat nearby: no tool wins everywhere, and a warm Gradle daemon is fastest on short local actions and in the edit-and-test loop. No unqualified "fast" or "faster than…". In `landing-bold.html` the figures live in `BENCH` in `tools/gen_landing.py`; update them with each new benchmark campaign.
- Make no social-proof claims (users, teams, adoption) that the page can't back with evidence.
- Claims about agents using JeKa rest on two facts: `jeka --llms` prints the guide of the installed version, and the times of the agent benchmark (https://jeka-dev.github.io/benchmark-agent-dev-loop/). Quote these times with their caveats: ranges overlap, and JeKa used the most tokens. The "Why JeKa" card gives no figure and no caveat, but links to `#agents`, where the tokens stay next to the times (decided by the maintainer on 26 December 2026). Don't quote the token counts of the build benchmark's "typical test loop": they suppose an agent that reads the whole output, while agents filter it. In real sessions they read about as much build output with JeKa as with the others; the extra tokens come mostly from reading JeKa's guide. The one about agents maintaining JeKa rests on the rules, agents and skills published in the `.claude` folder of `jeka-dev/jeka`: link to it, and claim nothing about speed or quality. For migrations from Maven or Gradle, the page only advises to ask a coding agent (`MIGRATING`): claim no result (success, same tests, same JARs) until migrations of real projects are published. On hallucinations, describe the mechanism (the built-in help documents the installed version, so agents read the real API instead of recalling it) rather than a reduction: none has been measured.
- To preview, serve the repo root (`python3 -m http.server 8000`). Opening the files directly breaks the YouTube embeds. To check the phone layout with headless Chrome, which can't render narrower than about 500px, screenshot a wrapper page holding the landing page in a 390px-wide `<iframe>`.
- For a critical review of the page, use the `landing-skeptic` agent (`.claude/agents/landing-skeptic.md`).
