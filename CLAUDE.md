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
- `assets/screencasts/` holds the source material (scenarios, `.cast` files, videos, Keynote files) for the demos embedded from asciinema.org. Its `README.MD` lists the recording tools.
- `README.md` lists background-image generators used for the SVG backgrounds in `img/` (bgjar.com, svgbackgrounds.com).
