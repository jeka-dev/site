"""Generate landing-bold.html.

The dependencies example is extracted verbatim from index.html; the other code examples (CODE_CARDS) are the
page's own, taken from the JeKa docs (docs/how-to/customize-build.md).
Usage (from the repo root): python3 tools/gen_landing.py .
It asks GitHub for the release count and dates of JeKa; offline, it reuses those of tools/releases.json.
"""
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

root = Path(sys.argv[1])
index = (root / "index.html").read_text(encoding="utf-8-sig")

# ---------------------------------------------------------------- shared content
grid = index[index.index('class="row g-4 snippet-grid"'):index.index('<section id="about">')]
SNIPPETS = []
for title, legend, code in re.findall(
        r'snippet-carousel-title[^>]*>(.*?)</span>\s*<span class="snippet-carousel-legend">(.*?)</span>'
        r'.*?<pre class="snippet-carousel-body"><code>(.*?)</code></pre>', grid, re.S):
    SNIPPETS.append(dict(title=title.strip(), legend=legend.strip(), code=code.rstrip()))
assert len(SNIPPETS) == 4, SNIPPETS
FILES = ["jeka.properties", "jeka.project.deps", "jeka-src/Custom.java", "jeka-src/Task.java"]
for s, f in zip(SNIPPETS, FILES):
    s["file"] = f

# Syntax notes added under the legends on landing-bold.html only, for readers who have never seen JeKa.
SYNTAX_NOTES = {
    "Dependencies Declaration": "<code>[version]</code> pins versions: <code>*</code> covers a whole group and "
                                "<code>@pom</code> imports a BOM. An indented <code>!</code> line excludes a "
                                "transitive dependency.",
}
assert set(SYNTAX_NOTES) <= {s["title"] for s in SNIPPETS}, "a SYNTAX_NOTES key no longer matches a snippet title"
for s in SNIPPETS:
    if s["title"] in SYNTAX_NOTES:
        s["note"] = SYNTAX_NOTES[s["title"]]

def _tok(line):
    """Highlight one line of a properties or deps file with the snippet-token classes."""
    if not line:
        return ""
    if line.startswith("["):
        return f'<span class="snippet-token-section">{line}</span>'
    parts = line.split(":")
    if len(parts) == 3 and "=" not in line:  # group:artifact:version[@type]
        return f'{parts[0]}:{parts[1]}:<span class="snippet-token-version">{parts[2]}</span>'
    if "=" in line:
        k, v = line.split("=", 1)
        return f'<span class="snippet-token-key">{k}</span>=' + (f'<span class="snippet-token-value">{v}</span>' if v else "")
    return line


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _props(src):
    """Highlight a properties file: comments, keys and values, with backslash line continuations."""
    out, continued = [], False
    for line in src.split("\n"):
        if continued:  # the rest of a value split with a trailing backslash
            out.append(f'<span class="snippet-token-value">{_esc(line)}</span>')
        elif line.startswith("#"):
            out.append(f'<span class="snippet-token-comment">{_esc(line)}</span>')
        else:
            out.append(_tok(_esc(line)))
        continued = line.endswith("\\") and not line.startswith("#")
    return "\n".join(out)


_JAVA = re.compile(r'(?P<comment>//[^\n]*)|(?P<string>"[^"\n]*")|(?P<annotation>@\w+)'
                   r'|(?P<type>\b(?:class|extends|private|public|static|void|boolean|new|return|throws|true|false)\b)'
                   r'|(?P<method>\b[a-z]\w*(?=\())')


def _java(src):
    """Highlight Java: strings, annotations, keywords and method calls (enough for short examples)."""
    out, pos = [], 0
    for m in _JAVA.finditer(src):
        out.append(_esc(src[pos:m.start()]))
        out.append(f'<span class="snippet-token-{m.lastgroup}">{_esc(m.group())}</span>')
        pos = m.end()
    out.append(_esc(src[pos:]))
    return "".join(out)


# The code cards of "Show me the code". Keys and APIs are checked against the JeKa docs and sources (~/IdeaProjects/jeka):
# jeka.properties keys (docs/reference, DockerKBean.jvmBaseImage); JkInject (in 0.12.4), KBean.init, JkDep, JkPropValue, JkGit.getCurrentCommit,
# JkPathFile.write, JkProjectFlatFacade.getClassDir, JkRunnables.append(Runnable...) (core/src/main/java). Library versions are
# the latest on Maven Central when written (Gson 2.15.0, Flyway 13.15.0, PostgreSQL driver 42.7.15).
PROPS_EXAMPLE = """# JeKa and the JDK are downloaded on the fly if missing
jeka.version=0.12.4
jeka.java.version=25

# plugins, by their Maven coordinates
jeka.classpath=dev.jeka:springboot-plugin dev.jeka:jacoco-plugin

# activate KBeans, then set their fields
@springboot=on
@jacoco=on
@project.gitVersioning.enable=true
@docker.jvmBaseImage=amazoncorretto:25

# add the OpenTelemetry agent to the Docker image
@docker.jvmAgents.otel.coordinate=\\
    io.opentelemetry.javaagent:opentelemetry-javaagent:2.16.0
@docker.jvmAgents.otel.optionLine=\\
    -Dotel.traces.exporter=otlp,-Dotel.metrics.exporter=otlp"""

CUSTOM_EXAMPLE = """@JkDep("com.google.code.gson:gson:2.15.0")
class Custom extends KBean {

    @JkInject
    private ProjectKBean projectKBean;

    // Adds a step to the build, run after each compilation
    @Override
    protected void init() {
        projectKBean.project.compilation.postCompileActions
                .append(this::writeInfo);
    }

    private void writeInfo() {
        JkProject project = projectKBean.project;
        String json = new Gson().toJson(Map.of(
                "version", project.getVersion().toString(),
                "commit", JkGit.of().getCurrentCommit()));
        Path file = project.flatFacade.getClassDir()
                .resolve("build-info.json");
        JkPathFile.of(file).write(json);
    }
}"""

COMMAND_EXAMPLE = """@JkDep("org.flywaydb:flyway-database-postgresql:13.15.0")
@JkDep("org.postgresql:postgresql:42.7.15")
class Db extends KBean {

    @JkPropValue("DB_URL")
    public String url = "jdbc:postgresql://localhost/app";

    @JkPropValue("DB_PASSWORD")
    public String password;

    @JkDoc("Applies the pending SQL migrations")
    public void migrate() {
        Flyway.configure()
                .dataSource(url, "app", password)
                .locations("filesystem:db/migration")
                .load()
                .migrate();
    }
}"""

# The "Your CI, in Java." section: the workflow keeps its steps, each one a JeKa call, and the logic is a KBean
# published as an artifact (com.acme:ci, made up), which each step puts on the classpath with -cp=<coordinate>
# (docs/reference/command-line.md); the artifact brings its own dependencies (Jackson for ObjectMapper). Checked against
# the JeKa docs: './jeka' in GitHub Actions and no setup-java step (docs/how-to/network-ci.md), a KBean named after its
# class ('Ci' is 'ci'), public void methods as commands, possibly throwing checked exceptions (docs/tutorials/basics.md),
# @JkInject, @JkPropValue, @JkDoc, JkProject.getVersion (core/src/main/java).
CI_YAML = """# .github/workflows/ci.yml, or .gitlab-ci.yml
steps:
  - uses: actions/checkout@v4
  - run: ./jeka project: test pack   # build and test
  # the CI logic: a Java artifact, shared by your repos
  - run: ./jeka -cp=com.acme:ci:1.4 ci: checkRelease
  - run: ./jeka -cp=com.acme:ci:1.4 ci: deploy"""

CI_JAVA = """public class Ci extends KBean {

    @JkInject
    private ProjectKBean projectKBean;

    @JkPropValue("DEPLOY_TOKEN")
    public String token;

    @JkDoc("Fails if the changelog misses this version")
    public void checkRelease() throws IOException {
        String log = Files.readString(Path.of("CHANGELOG.md"));
        if (!log.contains("## " + version())) {
            throw new IllegalStateException("No changelog entry");
        }
    }

    @JkDoc("Deploys this version to staging")
    public void deploy() throws Exception {
        String body = new ObjectMapper().writeValueAsString(
                Map.of("app", "shop", "version", version()));
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create("https://deploy.acme.com/api"))
                .header("Authorization", "Bearer " + token)
                .POST(BodyPublishers.ofString(body))
                .build();
        HttpClient.newHttpClient()
                .send(request, BodyHandlers.discarding());
    }

    private String version() {
        return projectKBean.project.getVersion().getValue();
    }
}"""

CI_ONE_STEP = """- run: >
    ./jeka -cp=com.acme:ci:1.4
    project: test pack ci: checkRelease ci: deploy"""

CI_STEPS = """- run: ./jeka project: test pack
- run: ./jeka -cp=com.acme:ci:1.4 ci: checkRelease
- run: ./jeka -cp=com.acme:ci:1.4 ci: deploy"""


def _yaml(src):
    """Highlight a short YAML file: comments, keys and values."""
    out = []
    for line in src.split("\n"):
        if line.lstrip().startswith("#"):
            indent = line[:len(line) - len(line.lstrip())]
            out.append(indent + f'<span class="snippet-token-comment">{_esc(line.lstrip())}</span>')
            continue
        code, _, comment = line.partition("#")
        comment = f'<span class="snippet-token-comment">#{_esc(comment)}</span>' if (comment or "#" in line) else ""
        m = re.match(r"^(\s*-?\s*)([\w-]+)(:)(.*)$", code)
        if m:
            code = (_esc(m.group(1)) + f'<span class="snippet-token-key">{_esc(m.group(2))}</span>:'
                    + (f'<span class="snippet-token-value">{_esc(m.group(4))}</span>' if m.group(4) else ""))
        else:
            code = f'<span class="snippet-token-value">{_esc(code)}</span>' if code.strip() else _esc(code)
        out.append(code + comment)
    return "\n".join(out)


CI_CARDS = [
    dict(file=".github/workflows/ci.yml", title="Your CI keeps its stages",
         legend="Each step is one JeKa call, so the CI still shows the stages and their progress. <code>-cp</code> "
                "fetches the CI logic from your Maven repository. Switching CI provider changes these few lines, not "
                "the logic.",
         code=_yaml(CI_YAML)),
    dict(file="com.acme:ci &middot; src/main/java/Ci.java", title="The logic is Java",
         legend="No more <code>curl | jq | sed</code>: plain Java with any library from Maven Central, in a project of "
                "its own, unit-tested and published like any library, then shared by all your repos. "
                "<code>jeka -cp=com.acme:ci:1.4 ci: deploy</code> on your laptop does what the pipeline does.",
         code=_java(CI_JAVA)),
]

CI_SPLIT_CARDS = [
    dict(file="One step", title="Simple, as on your laptop",
         legend="JeKa chains the commands in one call. A failure means reading one log.",
         code=_yaml(CI_ONE_STEP)),
    dict(file="One step per stage", title="See where it breaks",
         legend="The CI shows each stage, its time, and can rerun one.",
         code=_yaml(CI_STEPS)),
]

for _ex in (PROPS_EXAMPLE, CUSTOM_EXAMPLE, COMMAND_EXAMPLE, CI_YAML, CI_JAVA, CI_ONE_STEP, CI_STEPS):
    _long = [l for l in _ex.split("\n") if len(l) > 66]
    assert not _long, f"lines too long for a code card: {_long}"

_DEPS = next(s for s in SNIPPETS if s["title"] == "Dependencies Declaration")
CODE_CARDS = [
    dict(file="jeka.properties", title="Build Configuration",
         legend="Pick the JeKa and Java versions, add plugins by their coordinates, and configure them, down to the agents of the Docker image.",
         note="A key starting with <code>@</code> configures a KBean, JeKa's unit of build logic: a Java class whose "
              "public fields are settings and whose public methods are commands. "
              "<code>@project.gitVersioning.enable=true</code> sets the <code>gitVersioning.enable</code> field of the "
              "<code>project</code> KBean. <code>otel</code> is a name of your choice: add as many agents as you need.",
         code=_props(PROPS_EXAMPLE)),
    dict(file="jeka.project.deps", title=_DEPS["title"], legend=re.sub(r"\s*<br\s*/?>\s*", " ", _DEPS["legend"]), note=_DEPS.get("note"),
         code=_DEPS["code"]),
    dict(file="jeka-src/Db.java", title="Your Own Commands",
         legend="Public methods are commands: <code>jeka db: migrate</code> runs Flyway, on your machine or in CI. "
                "<code>@JkPropValue</code> reads settings from properties or environment variables, as the database "
                "password here. No plugin to write or publish: JeKa compiles <code>jeka-src</code> for you.",
         code=_java(COMMAND_EXAMPLE)),
    dict(file="jeka-src/Custom.java", title="Your Logic in the Build",
         legend="Hook any Java code into the build, with any library from Maven Central: <code>@JkDep</code> puts it on "
                "the build's classpath. Here, each compilation writes a <code>build-info.json</code> with the version "
                "and the Git commit.",
         code=_java(CUSTOM_EXAMPLE)),
]


# The complete build files of the benchmark's Spring Boot app (jeka-dev/benchmark-jeka-maven-gradle, measured
# commit c95ef7e). jeka.project.deps is verbatim but writes the BOM with the @pom syntax. jeka.properties drops the lines the build does not need
# (jeka.java.distrib, jeka.dep.engine, jeka.kbean.default) and moves to the latest JeKa release (0.12.4), where the native dependency
# engine is the default. Non-blank lines: 4 + 8 = 12.
# Don't compare with the pom.xml and build.gradle of the benchmark: they are not trimmed the same way.
BENCH_PROPS = """jeka.version=0.12.4
jeka.java.version=25

jeka.classpath=dev.jeka:springboot-plugin
@springboot=on"""
BENCH_DEPS = """[version]
org.springframework.boot:spring-boot-dependencies:4.2.0@pom

[compile]
org.springframework.boot:spring-boot-starter-webmvc
org.springframework.boot:spring-boot-starter-graphql
org.springdoc:springdoc-openapi-starter-webmvc-ui:3.2.1

[test]
org.springframework.boot:spring-boot-starter-test"""
HERO_PROPS = "\n".join(_tok(l) for l in BENCH_PROPS.split("\n"))
HERO_DEPS = "\n".join(_tok(l) for l in BENCH_DEPS.split("\n"))
BUILD_LINES = sum(1 for l in (BENCH_PROPS + "\n" + BENCH_DEPS).split("\n") if l.strip())

TITLE = "The build tool that speaks Java"
SUBTITLE = "Configure with properties. Customize with Java."
QUICK_START = "https://jeka-dev.github.io/jeka/quick-start"
# The command of the hero, as in docs/installation.md
INSTALL = "curl -sL https://jeka.dev/install.sh | bash -s - install check"
DOCS_URL = "https://jeka-dev.github.io/jeka"
BENCH_URL = "https://jeka-dev.github.io/benchmark-jeka-maven-gradle/"
AGENT_BENCH_URL = "https://jeka-dev.github.io/benchmark-agent-dev-loop/"

NAV = [("GitHub", "https://github.com/jeka-dev/jeka", True),
       ("Demo", "#demo", False),
       ("Examples", "https://jeka-dev.github.io/jeka/examples/", True),
       ("Documentation", "https://jeka-dev.github.io/jeka", True)]

# The original arguments, regrouped into 4 pillars.
PILLARS = [
    dict(icon="bi-braces", title="Properties first, Java when you need it",
         text="Start with zero configuration and tune standard needs in a properties file. When no plugin does what "
              "you need, write it in plain Java in your repo's <code>jeka-src</code> folder, or let your coding agent "
              "write it: no plugin project to set up, nothing to publish.",
         tags=["Zero-config", "Properties", "Pure Java"]),
    dict(icon="bi-robot", title="Made for CI runners and AI agents",
         text="JeKa fetches the JDK, GraalVM and Node.js a build needs: a fresh CI runner or agent sandbox builds "
              "with nothing preinstalled. <code>jeka --llms</code> gives agents a guide of the installed version, offline: they "
              "read the real API instead of recalling it. "
              '<a href="#agents">See the agent benchmark&nbsp;&rarr;</a>',
         tags=["Zero install", "CI", "Agent-friendly"]),
    dict(icon="bi-cloud-arrow-up", title="Batteries included, open ecosystem",
         text="Compilation, dependencies, tests, uber JARs, Git versioning, native executables and optimized Docker "
              "images out of the box. A lean component model makes plugins easy: Spring Boot, Node.js, SonarQube, "
              "JaCoCo, Nexus, Protobuf, OpenAPI. Open source under the Apache 2.0 license.",
         tags=["Native", "Docker", "Apache 2.0"]),
    dict(icon="bi-terminal", title="Your CI logic, as a tested Java project",
         text="Move the bash out of your pipeline: each CI step calls a method, written in plain Java with any library "
              "from Maven Central, unit-tested and run the same on your laptop and in CI. Your CI keeps its stages; "
              "switching CI provider changes a few lines of YAML. One step or many: chain the commands in one call, "
              'or give each its own CI step to see where it breaks. Same Java either way. <a href="#ci">See how</a>.',
         tags=["CI", "Pure Java", "Tested"]),
]

# Short facts shown under the hero: (icon, figure, caption, anchor in the benchmark report or None).
# They must not repeat the pillars, and benchmark figures must match BENCH below.
FACTS = [("bi-feather", "&lt; 2 MB", "single zero-dependency JAR, no daemon", None),
         ("bi-stopwatch", "11.0 s", "first test run in a fresh sandbox (Maven 14.9 s, Mill 19.7 s, Gradle 27.7 s)", "#agent"),
         ("bi-box-seam", "16 s", "JVM Docker image with Jib on a fresh CI runner (Maven 21 s, Mill 33 s, Gradle 34 s)", "#ci")]

# Figures from the published benchmark (campaign of 14 December 2026, JeKa 0.11.81). Only quote its own numbers,
# and keep the "no tool wins everywhere" caveat next to them. Gradle and Mill run with their daemon, as in the
# report. Values are (tool, number used for the bar, label). The report no longer compares the size Docker reports
# (its unpacked sizes give JeKa's JVM image 24 % smaller), so the page doesn't quote image sizes. The Docker figures are
# those with Jib: the default image builds don't compare, as Maven and Gradle run buildpacks, JeKa and Mill a Dockerfile.
BENCH = [
    dict(title="Cold start", ctx="First test run in a fresh sandbox, as an AI agent starts",
         rows=[("Maven", 14.9, "14.9 s"), ("JeKa", 11.0, "11.0 s"), ("Gradle", 27.7, "27.7 s"), ("Mill", 19.7, "19.7 s")]),
    dict(title="JVM Docker image", ctx="With Jib for all, GitHub Actions, no cache, median of 3 jobs",
         rows=[("Maven", 21, "21 s"), ("JeKa", 16, "16 s"), ("Gradle", 34, "34 s"), ("Mill", 33, "33 s")]),
    dict(title="JAR build, warm", ctx="Workstation, caches and daemons warm",
         rows=[("Maven", 5.4, "5.4 s"), ("JeKa", 4.3, "4.3 s"), ("Gradle", 4.0, "4.0 s"), ("Mill", 7.1, "7.1 s")]),
]

# Figures from the agent benchmark (campaigns of 25 December 2026, JeKa 0.12.4, medium effort, 5 sessions per tool and
# model). The bars are the medians with Opus 5.6; those with Sonnet 5.6 are in the text under them. Always show the
# tokens with the times: JeKa uses the most. No figure on the size of a build's output: agents filter it.
AGENT_BENCH = [
    dict(title="Time in builds", ctx="All the build commands run by the agent",
         rows=[("Maven", 287, "287 s"), ("JeKa", 216, "216 s"), ("Gradle", 292, "292 s")]),
    dict(title="Whole session", ctx="From the first prompt to the last",
         rows=[("Maven", 803, "803 s"), ("JeKa", 639, "639 s"), ("Gradle", 715, "715 s")]),
    dict(title="Tokens", ctx="Whole session, cache reads included",
         rows=[("Maven", 1.76, "1.76M"), ("JeKa", 2.25, "2.25M"), ("Gradle", 1.61, "1.61M")]),
]

# Each card links to the README of the JeKa plugin, extension or example when there is one, else to the
# technology's site.
README = "https://github.com/jeka-dev/{}/blob/HEAD/README.md"
# Each card links to what JeKa does with the technology: a plugin README, or a page of the JeKa docs.
TECHS = [("Maven", f"{DOCS_URL}/reference/kbeans-maven/", "maven.png"),
         ("Git", f"{DOCS_URL}/how-to/versioning/#infer-the-version-from-git", "git.png"),
         ("Nexus", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.nexus/README.md", "nexus.png"),
         ("Kotlin", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.kotlin/README.md", "kotlin.png"),
         ("Spring Boot", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.springboot/README.md", "spring-boot-logo-300x158.png"),
         # No Micronaut plugin: the card points to the example listed in the JeKa docs (docs/examples.md).
         ("Micronaut", "https://github.com/djeang/micronaut-jeka-template/blob/HEAD/README.md", "micronaut.svg"),
         ("Docker", f"{DOCS_URL}/how-to/docker-native/", "docker.png"),
         ("GraalVM", f"{DOCS_URL}/how-to/docker-native/#compile-a-native-executable", "graal.png"),
         ("Node.js", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.nodejs/README.md", "node.png"),
         ("OpenAPI", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.openapi/README.md", "open.png"),  # open.png is the OpenAPI Initiative logo
         ("SonarQube", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.sonarqube/README.md", "sonar.png"),
         ("Protobuf", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.protobuf/README.md", "protobuf.png"),
         # Plugins on master, not released yet (not on Maven Central in 0.12.0): drop the "Soon" badge once they are.
         ("Spotless", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.spotless/README.md", "spotless.svg", "Soon"),
         ("OWASP Dependency-Check", "https://github.com/jeka-dev/jeka/blob/master/plugins/plugins.owasp/README.md",
          "dependency-check.svg", "Soon"),
         ("IntelliJ IDEA", README.format("intellij-jeka"), "intellij-idea.svg"),
         # The official VS Code icon, with its name. TODO: link to the JeKa extension on the VS Code Marketplace once
         # it is published.
         ("Visual Studio Code", README.format("vscode-jeka"), "vscode.png"),
         # Plugins maintained in their own repository (see "Official Plugins" in the JeKa docs).
         ("JavaFX", README.format("javafx-plugin"), "javafx.png"),
         ("SpotBugs", README.format("spotbugs-plugin"), "spotbugs.png"),
         ("Checkstyle", README.format("checkstyle-plugin"), "checkstyle.png"),
         ("PMD", README.format("pmd-plugin"), "pmd.png"),
         ("PIT", README.format("pitest-plugin"), "pitest.png")]
# An entry can take an optional 4th field, a badge shown on the card (e.g. "Preview").
# Only list technologies JeKa supports today, or about to with a "Soon" badge (Spotless, OWASP): Android stays out until
# its plugin is released.
# The cards wrap in centred rows (CSS .techs), so any count works: an incomplete last row is centred.


# ---------------------------------------------------------------- "Built to last" block
# Only facts anyone can check. The maintainer confirmed the OW2 wording and logo. Left out until backed
# (jeka-dev/jeka#681): "no lock-in" (needs a tested migration back to Maven or Gradle).
REPO_URL = "https://github.com/jeka-dev/jeka"


def releases():
    """Count, first and last dates of JeKa's GitHub releases, saved in tools/releases.json for offline runs."""
    saved = root / "tools" / "releases.json"
    api = "https://api.github.com/repos/jeka-dev/jeka/releases?per_page=100&page="
    try:
        dates, page = [], 1
        while True:
            with urllib.request.urlopen(f"{api}{page}", timeout=15) as response:
                batch = json.load(response)
            dates += [r["published_at"][:10] for r in batch if not r["draft"]]
            if len(batch) < 100:
                break
            page += 1
        data = dict(count=len(dates), first=min(dates), last=max(dates))
    except (OSError, ValueError) as e:  # offline, rate limit, bad answer
        data = json.loads(saved.read_text(encoding="utf-8"))
        print(f"WARNING: GitHub releases not refreshed ({e}): using {data}", file=sys.stderr)
        return data
    saved.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


MONTHS = ("January February March April May June July August September October November December").split()
RELEASES = releases()
_first, _last = date.fromisoformat(RELEASES["first"]), date.fromisoformat(RELEASES["last"])

# (icon or image, figure, caption, link)
LASTING = [
    ("bi-calendar-check", "Since 2015", "On GitHub since April 2015, first under the name Jerkar.",
     f"{REPO_URL}/graphs/contributors"),
    ("bi-tags", f'{RELEASES["count"]} releases',
     f"Published since {MONTHS[_first.month - 1]} {_first.year}, the last on "
     f"{_last.day} {MONTHS[_last.month - 1]} {_last.year}.", f"{REPO_URL}/releases"),
    ("bi-shield-check", "Apache 2.0", "Use it, fork it, ship it: the license lets you.", f"{REPO_URL}/blob/master/LICENSE"),
    ("img/OW2_Logo_Evolution_FullColors_Marged_RGB-01.svg", "Supported by OW2", "The open-source software consortium.",
     "https://projects.ow2.org/view/jeka"),
]
LASTING_AGENTS = ("<b>Maintained with AI agents.</b> The project's knowledge, rules and release checks are written down in "
                  "the repo, so anyone, human or agent, can pick them up.")

# Advice, not a result: no claim about success, tests or JARs without published migrations (jeka-dev/jeka#680).
MIGRATING = ("<b>Coming from Maven or Gradle?</b> Ask your coding agent to migrate the build: <code>jeka --help</code> gives "
             "it the documentation. Your current build files can stay in place while you compare.")


# ---------------------------------------------------------------- shared HTML helpers
DESCRIPTION = "JeKa, the build tool that speaks Java. Drop XML and DSLs: configure with properties, customize with Java."


def structured_data():
    """The schema.org block of index.html, copied verbatim."""
    index = (root / "index.html").read_text(encoding="utf-8-sig")
    start = index.index('<script type="application/ld+json">')
    return index[start:index.index("</script>", start) + len("</script>")]


def head(title_suffix, fonts, css):
    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1.0">
    <title>JeKa: {TITLE}</title>
    <meta name="description" content="{DESCRIPTION}">
    <link rel="canonical" href="https://jeka.dev/">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="JeKa">
    <meta property="og:url" content="https://jeka.dev/">
    <meta property="og:title" content="JeKa: {TITLE}">
    <meta property="og:description" content="{DESCRIPTION}">
    <meta property="og:image" content="https://jeka.dev/img/social-card.png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:site" content="@JekaBuildTool">
    {structured_data()}
    <link rel="shortcut icon" href="img/plain-logo.svg">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
    <link rel="stylesheet" href="css/icon.min.css">
    <style>{css}</style>
</head>
"""


def nav_links(cls=""):
    out = []
    for label, href, ext in NAV:
        tgt = ' target="_blank" rel="noopener"' if ext else ""
        out.append(f'<a class="{cls}" href="{href}"{tgt}>{label}</a>')
    return "\n            ".join(out)


def cta_buttons(primary_cls, secondary_cls):
    return f"""<a class="{primary_cls}" href="{QUICK_START}" target="_blank" rel="noopener"><i class="bi bi-cloud-arrow-down-fill"></i> Quick Start</a>
            <a class="{secondary_cls}" href="#demo"><i class="bi bi-play-circle"></i> See it run</a>"""


def code(c):
    return f'<pre class="code"><code>{c}</code></pre>'


def techs(cls="tech"):
    def card(name, href, img, badge=None):
        tag = f'<span class="tech-badge">{badge}</span>' if badge else ""
        return (f'<a class="{cls}" href="{href}" target="_blank" rel="noopener" title="{name}">'
                f'<img src="img/3rdParty/{img}" alt="{name}">{tag}</a>')
    return "\n            ".join(card(*t) for t in TECHS)


def footer(cls):
    return f"""<footer class="{cls}">
    <div class="wrap footer-grid">
        <div>
            <a class="footer-brand" href="#"><img src="img/Icon_app.png" alt=""> JeKa</a>
            <p><img alt="Maven Central" src="https://img.shields.io/maven-central/v/dev.jeka/jeka-core.svg?label=Latest+Version&amp;color=34D058"></p>
            <p class="social">
                <a href="mailto:support@jeka.dev" aria-label="Email"><i class="bi bi-envelope"></i></a>
                <a href="https://github.com/jeka-dev/jeka" target="_blank" rel="noopener" aria-label="GitHub"><i class="bi bi-github"></i></a>
                <a href="https://twitter.com/JekaBuildTool" target="_blank" rel="noopener" aria-label="X"><i class="bi bi-twitter-x"></i></a>
                <a href="https://www.youtube.com/channel/UCatTnHVkq0UVGdbvDVtsm1w" target="_blank" rel="noopener" aria-label="YouTube"><i class="bi bi-youtube"></i></a>
                <a href="https://projects.ow2.org/view/jeka" target="_blank" rel="noopener"><img class="ow2" src="img/OW2_Logo_Evolution_FullColors_Marged_RGB-01.svg" alt="OW2"></a>
            </p>
        </div>
        <div>
            <h4>Links</h4>
            <a href="https://github.com/jeka-dev/jeka">GitHub</a>
            <a href="https://www.youtube.com/@JeKaBuildTool">Videos</a>
            <a href="https://jeka-dev.github.io/jeka">Documentation</a>
            <a href="https://jeka-dev.github.io/jeka/examples/">Examples</a>
            <a href="https://github.com/jeka-dev/jeka/releases">Release notes</a>
        </div>
        <div>
            <h4>Need help?</h4>
            <a href="https://github.com/jeka-dev/jeka/issues">GitHub Issues</a>
            <a href="https://github.com/orgs/jeka-dev/discussions">GitHub Discussions</a>
            <a href="https://jeka-dev.github.io/jeka/faq/">FAQ</a>
        </div>
        <div>
            <h4>Contributing to JeKa</h4>
            <p>Fixing bugs, suggesting features, or improving documentation, your input is invaluable.</p>
            <a href="https://github.com/jeka-dev/jeka/blob/master/CONTRIBUTING.md" target="_blank" rel="noopener"><img src="img/mascot.png" width="40" alt=""> Collaborate Now <i class="bi bi-chevron-right"></i></a>
        </div>
    </div>
    <div class="wrap copyright">Copyright © <b>JeKa</b>. Open source under the <a href="https://www.apache.org/licenses/LICENSE-2.0">Apache License 2.0</a>. Icons by <a href="https://icons.getbootstrap.com">Bootstrap Icons</a>.</div>
</footer>
"""


# Audience, without cookie: https://jeka.goatcounter.com. GoatCounter names a page after its canonical URL, which is the
# home page here: the real path tells the two pages apart.
COUNTER = """<script>window.goatcounter = {path: function () { return location.pathname; }};</script>
<script data-goatcounter="https://jeka.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
"""

SMOOTH = """<script>
document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
        var id = a.getAttribute('href');
        if (id.length < 2) return;
        var t = document.querySelector(id);
        if (t) { e.preventDefault(); t.scrollIntoView({behavior: 'smooth'}); }
    });
});
</script>"""

DEMO_JS = """<script>
(function () {
    // The video of the shown tab plays while the demo section is on screen, and starts over when its tab is chosen.
    var section = document.getElementById('demo');
    var tabs = document.querySelectorAll('.demo-tabs [role=tab]');
    var visible = false;
    function activeVideo() { return document.querySelector('.demo-pane.on video'); }
    function playActive(restart) {
        var v = activeVideo();
        if (!v) return;
        if (restart) v.currentTime = 0;
        var p = v.play();
        if (p && p.catch) p.catch(function () {});  // autoplay refused: the poster and the controls remain
    }
    tabs.forEach(function (tab) {
        tab.addEventListener('click', function () {
            tabs.forEach(function (t) {
                var on = t === tab;
                t.setAttribute('aria-selected', on);
                var pane = document.getElementById(t.getAttribute('aria-controls'));
                pane.classList.toggle('on', on);
                if (!on) pane.querySelector('video').pause();
            });
            playActive(true);
        });
    });
    // Links such as 'Watch it run' show the demo section on the tab they name
    document.querySelectorAll('[data-demo-tab]').forEach(function (link) {
        link.addEventListener('click', function () {
            var tab = document.getElementById(link.getAttribute('data-demo-tab'));
            if (tab) tab.click();
        });
    });
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (entries) {
            visible = entries[0].isIntersecting;
            if (visible) playActive(false); else { var v = activeVideo(); if (v) v.pause(); }
        }, { threshold: 0.35 }).observe(section);
    }
})();
(function () {
    // A code block wider than its card fades out on the right until scrolled to the end: on a phone, it shows that
    // the lines go on.
    var blocks = document.querySelectorAll('pre.code');
    function update(pre) { pre.classList.toggle('more', pre.scrollLeft + pre.clientWidth < pre.scrollWidth - 2); }
    blocks.forEach(function (pre) { pre.addEventListener('scroll', function () { update(pre); }, { passive: true }); });
    function all() { blocks.forEach(update); }
    all(); window.addEventListener('resize', all);
})();
</script>"""

MENU_JS = """<script>
(function () {
    var header = document.querySelector('body > header');
    var btn = header.querySelector('.menu-btn');
    var icon = btn.querySelector('i');
    function setOpen(open) {
        header.classList.toggle('open', open);
        btn.setAttribute('aria-expanded', open);
        icon.className = open ? 'bi bi-x-lg' : 'bi bi-list';
    }
    btn.addEventListener('click', function () { setOpen(!header.classList.contains('open')); });
    header.querySelectorAll('nav a').forEach(function (a) {
        a.addEventListener('click', function () { setOpen(false); });
    });
})();
</script>"""

COPY_JS = """<script>
(function () {
    var btn = document.querySelector('.copy-btn'), cmd = document.getElementById('install-cmd');
    var icon = btn.querySelector('i');
    btn.addEventListener('click', function () {
        function done() {
            icon.className = 'bi bi-check-lg';
            btn.setAttribute('aria-label', 'Copied');
            setTimeout(function () {
                icon.className = 'bi bi-clipboard';
                btn.setAttribute('aria-label', 'Copy the install command');
            }, 2000);
        }
        // Without clipboard access, select the command: the reader copies it with the keyboard.
        function select() { window.getSelection().selectAllChildren(cmd); }
        if (navigator.clipboard) navigator.clipboard.writeText(cmd.textContent).then(done, select); else select();
    });
})();
</script>"""

BASE_CSS = """
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;overflow-x:hidden}
img{max-width:100%}
a{color:inherit}
.wrap{max-width:var(--maxw,1120px);margin:0 auto;padding:0 24px}
pre.code.more{-webkit-mask-image:linear-gradient(to left,transparent,#000 56px);mask-image:linear-gradient(to left,transparent,#000 56px)}
pre.code{margin:0;overflow-x:auto;font-family:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;line-height:1.65;tab-size:4}
pre.code code{font-family:inherit;white-space:pre}
figure{margin:0}
.footer-grid{display:grid;grid-template-columns:1.3fr 1fr 1fr 1.3fr;gap:32px;padding-top:56px;padding-bottom:32px}
.footer-grid h4{margin:0 0 12px;font-size:15px}
.footer-grid a{display:block;text-decoration:none;margin-bottom:8px}
.footer-grid .social a{display:inline-block;margin-right:12px;font-size:18px;vertical-align:middle}
.footer-grid .ow2{width:63px;vertical-align:middle}
.footer-brand{font-weight:700;font-size:22px;display:flex!important;align-items:center;gap:8px}
.footer-brand img{width:36px}
.copyright{padding-top:20px;padding-bottom:28px;font-size:13px;text-align:center}
.copyright a{display:inline}
.pillar code{font:.9em 'JetBrains Mono',monospace;padding:1px 6px;border-radius:5px;background:rgba(127,127,127,.16);white-space:nowrap}
@media (max-width:860px){.footer-grid{grid-template-columns:1fr 1fr}}
@media (max-width:520px){.wrap{padding:0 16px}.footer-grid{grid-template-columns:1fr}}
"""


def write(name, html):
    (root / name).write_text(html, encoding="utf-8")
    print("wrote", name, len(html), "bytes")


# ================================================================= BOLD LAYOUT
BOLD_CSS = BASE_CSS + """
:root{--ink:#0d0b1f;--paper:#ffffff;--lilac:#f3efff;--violet:#6d4aff;--pink:#ff4f8b;--coral:#ff6472;--yellow:#ffd23f;
 --navy:#12102b;--muted:#5d5a72;--maxw:1200px}
body{background:var(--paper);color:var(--ink);font:17px/1.6 'Inter',system-ui,sans-serif;-webkit-font-smoothing:antialiased}
h1,h2,h3,.display{font-family:'Space Grotesk','Inter',sans-serif}
header{position:absolute;top:0;left:0;right:0;z-index:10}
header .wrap{display:flex;align-items:center;justify-content:space-between;height:92px;color:#fff}
.brand{display:flex;align-items:center;gap:15px;font:700 42px 'Space Grotesk',sans-serif;text-decoration:none}
.brand img{height:64px}
nav{display:flex;gap:26px}
nav a{text-decoration:none;font-weight:600;font-size:15px;opacity:.9}
nav a:hover{opacity:1;text-decoration:underline;text-underline-offset:6px}
.hero{background:linear-gradient(125deg,#4b2bd6 0%,var(--violet) 35%,#c044d6 70%,var(--coral) 100%);color:#fff;padding:170px 0 120px;position:relative;overflow:hidden}
.hero::after{content:'';position:absolute;right:-180px;top:-120px;width:620px;height:620px;border-radius:50%;background:rgba(255,255,255,.08)}
.hero .wrap{position:relative;z-index:1;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:56px;align-items:center}
h1{font-size:clamp(46px,7.4vw,96px);line-height:.95;letter-spacing:-.045em;margin:26px 0 24px;font-weight:700}
.lead{font-size:clamp(19px,2.2vw,24px);margin:0;opacity:.95;font-weight:500}
.ctas{display:flex;gap:14px;flex-wrap:wrap;margin-top:40px}
.btn{display:inline-flex;align-items:center;gap:10px;padding:17px 30px;border-radius:999px;font:700 16px 'Inter',sans-serif;text-decoration:none;transition:transform .15s,box-shadow .15s}
.btn:hover{transform:translateY(-2px)}
.btn-primary{background:#fff;color:var(--violet);box-shadow:0 12px 30px rgba(13,11,31,.25)}
.btn-dark{background:var(--ink);color:#fff}
.btn-outline{border:2px solid rgba(255,255,255,.7);color:#fff}
.install{display:flex;align-items:center;gap:10px;max-width:570px;margin-top:28px;padding:6px 6px 6px 18px;border-radius:14px;background:rgba(13,11,31,.82)}
.install code{flex:1;min-width:0;font:12.5px/1.6 'JetBrains Mono',ui-monospace,monospace;color:#e9e6ff;overflow-wrap:anywhere}
.copy-btn{appearance:none;flex:none;width:44px;height:44px;border:0;border-radius:10px;background:rgba(255,255,255,.12);color:#fff;font-size:18px;cursor:pointer}
.copy-btn:hover{background:rgba(255,255,255,.24)}
.install-note{margin:10px 0 0;font-size:15px;opacity:.92}
.install-note a{color:#fff;text-underline-offset:3px}
.hero-cards{display:flex;flex-direction:column;gap:14px}
.card-code{background:rgba(13,11,31,.82);border-radius:16px;overflow:hidden;box-shadow:0 24px 60px rgba(13,11,31,.35)}
.card-code .fname{padding:10px 18px;font:600 12px 'JetBrains Mono',monospace;color:#b9b4d9;border-bottom:1px solid rgba(255,255,255,.08)}
.card-code pre.code{padding:16px 18px;color:#e9e6ff}
.hero-cards pre.code{font-size:12px}
.hero-cards .card-code:first-child{width:min(100%,370px);margin-left:auto}
.hero-note{margin:4px 0 0;font-size:15px;opacity:.92}
.hero-note a{color:#fff;text-underline-offset:3px}
.hero-note b{font-weight:700}
.stats{background:var(--yellow);color:var(--ink)}
.stats .wrap{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;padding-top:44px;padding-bottom:44px}
a.stat{text-decoration:none;color:inherit}a.stat:hover b{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:6px}
.stat{display:grid;grid-template-columns:auto 1fr;column-gap:16px;align-items:center}
.stat i{grid-row:span 2;font-size:38px;color:var(--violet)}
.stat b{font:700 clamp(30px,3.6vw,44px)/1 'Space Grotesk',sans-serif;letter-spacing:-.03em}
.stat span{font-weight:600;font-size:15px;opacity:.8}
.demo{background:var(--ink);color:#fff;text-align:center}
.demo .sec-sub{margin:0 auto;color:#c9c5e4}
.demo-tabs{display:inline-flex;flex-wrap:wrap;justify-content:center;gap:6px;padding:6px;margin:8px 0 28px;border-radius:999px;background:rgba(255,255,255,.07)}
.demo-tabs button{appearance:none;border:0;cursor:pointer;padding:11px 22px;border-radius:999px;background:none;color:#c9c5e4;font:600 15px 'Inter',sans-serif;transition:background .15s,color .15s}
.demo-tabs button:hover{color:#fff}
.demo-tabs button[aria-selected=true]{background:var(--yellow);color:var(--ink)}
.demo-pane{display:none}.demo-pane.on{display:block}
.demo .sec-sub code{font:.9em 'JetBrains Mono',monospace;padding:2px 8px;border-radius:6px;background:rgba(255,255,255,.08);color:var(--yellow);white-space:nowrap}
.demo-frame{margin:48px auto 0;max-width:860px;border-radius:16px;overflow:hidden;border:1px solid #2c2860;box-shadow:0 30px 80px rgba(0,0,0,.55)}
.demo-frame video{display:block;width:100%;height:auto;background:#0d1117}
.demo-hint{display:none;margin:12px 0 0;font-size:14px;color:#8e88b8}
section{padding:120px 0}
.sec-title{font-size:clamp(36px,5.2vw,64px);line-height:1;letter-spacing:-.04em;margin:0 0 18px;font-weight:700}
.sec-sub{font-size:20px;color:var(--muted);max-width:52ch;margin:0}
.pillars{display:grid;grid-template-columns:repeat(2,1fr);gap:22px;margin-top:60px}
.pillar{border-radius:24px;padding:40px 38px;position:relative;overflow:hidden}
.pillar .n{font:700 64px/1 'Space Grotesk',sans-serif;opacity:.22;position:absolute;right:28px;top:22px}
.pillar i{font-size:34px}
.pillar h3{font-size:28px;line-height:1.1;letter-spacing:-.025em;margin:18px 0 12px;max-width:16ch}
.pillar p{margin:0;font-size:16.5px}
.p0{background:var(--violet);color:#fff}.p1{background:var(--yellow);color:var(--ink)}
.p2{background:var(--ink);color:#fff}.p3{background:var(--pink);color:#fff}
.p0 p,.p2 p,.p3 p{opacity:.9}
.lasting{margin-top:96px}
.lasting h3{font:700 clamp(28px,3.6vw,40px)/1.05 'Space Grotesk',sans-serif;letter-spacing:-.03em;margin:0}
.lasting-facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px;margin-top:28px}
.lasting-fact{display:block;border:2px solid #ece8fb;border-radius:24px;padding:26px 24px;text-decoration:none;transition:border-color .2s}
.lasting-fact:hover{border-color:var(--violet)}
.lasting-fact i,.lasting-fact img{display:block;height:32px;font-size:28px;line-height:32px;color:var(--violet)}
.lasting-fact b{display:block;margin:10px 0 6px;font:700 24px/1.1 'Space Grotesk',sans-serif;letter-spacing:-.025em}
.lasting-fact span{display:block;font-size:15px;color:var(--muted)}
.code-sec{background:var(--navy);color:#fff}
.code-sec .sec-sub{color:#b9b4d9}
.code-sec.light{background:var(--lilac);color:var(--ink)}
.code-sec.light .sec-sub{color:var(--muted)}
.code-card{color:#fff}
.code-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px;margin-top:60px}
.code-card{background:#1b1840;border-radius:20px;overflow:hidden;display:flex;flex-direction:column;border:1px solid #2c2860}
.code-card header{position:static;padding:24px 26px 18px;border-bottom:1px solid #2c2860}
.code-card h3{margin:0 0 6px;font-size:22px;letter-spacing:-.02em}
.code-card header p{margin:0;color:#b9b4d9;font-size:15px}
.code-card header p code{font:13px 'JetBrains Mono',monospace;color:var(--yellow)}
.code-card header p.note{margin-top:12px;padding:10px 14px;border-radius:10px;background:rgba(255,210,63,.08);border-left:3px solid var(--yellow);font-size:14px;color:#d8d4ee}
.code-card .fname{font:600 11px 'JetBrains Mono',monospace;color:var(--yellow);text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px;display:block}
.code-card pre.code{padding:20px 26px;flex:1;color:#e9e6ff}
.bench{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;margin-top:60px}
.bench.three{grid-template-columns:repeat(3,minmax(0,1fr))}
.bench-card{border:2px solid #ece8fb;border-radius:24px;padding:30px 32px}
.bench-card h3{margin:0;font-size:24px;letter-spacing:-.02em}
.bench-card .ctx{margin:4px 0 22px;font-size:15px;color:var(--muted)}
.bench-card .ctx code{font:.9em 'JetBrains Mono',monospace}
.bar{display:grid;grid-template-columns:64px 1fr 78px;align-items:center;gap:12px;margin-top:10px;font-size:15px;font-weight:600}
.bar .track{height:14px;border-radius:999px;background:#f1eff8;overflow:hidden}
.bar .fill{height:100%;border-radius:999px;background:#c9c4dc;min-width:6px}
.bar .val{text-align:right;color:var(--muted);font-variant-numeric:tabular-nums}
.bar.jeka{color:var(--violet)}.bar.jeka .fill{background:var(--violet)}.bar.jeka .val{color:var(--violet);font-weight:700}
.bench-note{display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap;margin-top:22px;padding:24px 32px;border-radius:24px;background:var(--lilac)}
.bench-note p{margin:0;max-width:70ch}
.bench-note code{font:.9em 'JetBrains Mono',monospace}
.bench-note a{font-weight:700;color:var(--violet);white-space:nowrap}
.note-links{display:flex;flex-direction:column;gap:8px}
.note-links a{white-space:normal}
#migrating p{flex:1 1 280px}
.bar span:first-child{white-space:nowrap}
.case{display:flex;gap:28px;align-items:center;margin-top:96px}
.case-icon{font-size:72px;line-height:1;color:var(--yellow);flex-shrink:0}
.case-icon.violet{color:var(--violet)}
.bonus .case{margin-top:0}
.bonus{background:var(--ink);color:#fff}
.bonus .case .sec-sub{color:#c9c5e4}
.bonus .case .sec-sub a{color:var(--yellow)}
.bonus .sec-sub code{font:.9em 'JetBrains Mono',monospace;padding:2px 8px;border-radius:6px;background:rgba(255,255,255,.08);color:var(--yellow);white-space:nowrap}
.ci-split{margin-top:56px;max-width:none}
.ci-split-grid{margin-top:24px}
.case h3{font:700 clamp(28px,3.6vw,40px)/1.05 'Space Grotesk',sans-serif;letter-spacing:-.03em;margin:0 0 12px}
.case .sec-sub{font-size:17px;max-width:none}
.case .sec-sub a{color:var(--violet);font-weight:600}
.case-tag{display:inline-block;vertical-align:middle;margin:0 8px 6px 0;padding:4px 10px;border-radius:999px;background:var(--yellow);color:var(--ink);font:700 12px 'Inter',sans-serif;letter-spacing:.06em;text-transform:uppercase}
.case + .bench{margin-top:36px}
.tech{position:relative}
.tech-badge{position:absolute;top:8px;right:8px;font:700 10px 'Inter',sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:3px 7px;border-radius:999px;background:var(--yellow);color:var(--ink)}
@media (max-width:520px){.case{flex-direction:column;align-items:flex-start;gap:14px}}
.pillar p a{color:inherit;text-underline-offset:3px}
.techs{--cols:6;display:flex;flex-wrap:wrap;justify-content:center;gap:18px;margin-top:56px}
.tech{flex:0 0 calc((100% - (var(--cols) - 1) * 18px) / var(--cols));display:flex;align-items:center;justify-content:center;height:110px;border-radius:18px;border:2px solid #ece8fb;transition:all .2s}
@media (max-width:980px){.techs{--cols:4}}
@media (max-width:720px){.techs{--cols:3}}
@media (max-width:520px){.techs{--cols:2}}
.tech:hover{border-color:var(--violet);transform:translateY(-3px)}
.tech img{max-height:52px;max-width:75%}
.final{background:linear-gradient(110deg,var(--violet),var(--pink));color:#fff;text-align:center;padding:110px 0}
.final h2{font-size:clamp(40px,6.4vw,80px);letter-spacing:-.045em;line-height:.98;margin:0}
.final .ctas{justify-content:center}
footer{background:var(--ink);color:#b9b4d9;font-size:15px}
footer h4,.footer-brand{color:#fff}
footer a:hover{color:#fff}
.snippet-token-key{color:#8bd5ff}.snippet-token-value{color:#ffd23f}.snippet-token-type{color:#ff8fc1}
.snippet-token-method{color:#7ef0c2}.snippet-token-string{color:#c3f584}.snippet-token-section{color:#ffb35c}
.snippet-token-annotation{color:#d9bdff}.snippet-token-comment{color:#8580ad;font-style:italic}.snippet-token-version{color:#74d68a}
@media (max-width:980px){.hero .wrap{grid-template-columns:minmax(0,1fr)}
 .code-grid,.bench,.bench.three,.pillars,.lasting-facts{grid-template-columns:minmax(0,1fr)}
 .hero-cards .card-code:first-child{width:auto;margin-left:0}}
@media (max-width:720px){.stats .wrap{grid-template-columns:1fr;gap:20px}.pillars{grid-template-columns:1fr}.hero{padding:130px 0 80px}section{padding:80px 0}
 .demo-frame{overflow-x:auto;-webkit-overflow-scrolling:touch;margin-top:36px}
 .demo-frame video{width:720px;max-width:none}
 .demo-hint{display:block}
 .pillar{padding:30px 24px}nav{gap:14px}nav a{font-size:14px}}
.menu-btn{display:none;appearance:none;background:none;border:0;color:#fff;font-size:30px;line-height:1;padding:6px;cursor:pointer}
@media (max-width:520px){.btn{padding:15px 24px}
 .menu-btn{display:block}
 nav{display:none;position:absolute;top:84px;left:16px;right:16px;flex-direction:column;gap:0;padding:8px;border-radius:16px;background:var(--ink);box-shadow:0 20px 50px rgba(13,11,31,.4)}
 header.open nav{display:flex}
 nav a{padding:14px 16px;font-size:16px;opacity:1}
 .demo .sec-sub code,.bonus .sec-sub code{white-space:normal}
 pre.code{font-size:11.5px}.card-code pre.code{padding:14px 14px}.code-card pre.code{padding:16px 16px}
 .demo-tabs{display:grid;grid-template-columns:1fr 1fr;gap:2px;padding:4px;border-radius:22px}.demo-tabs button{padding:9px 10px;font-size:14px}.tab-ico{display:none}}
"""


def bold():
    facts_bold = "\n        ".join(
        (f'<a class="stat" href="{BENCH_URL}{anchor}">' if anchor else '<div class="stat">')
        + f'<i class="bi {ic}"></i><b>{big}</b><span>{small}</span>' + ("</a>" if anchor else "</div>")
        for ic, big, small, anchor in FACTS)
    pillars = "\n            ".join(
        f'<div class="pillar p{i}"><span class="n">0{i + 1}</span><i class="bi {p["icon"]}"></i><h3>{p["title"]}</h3><p>{p["text"]}</p></div>'
        for i, p in enumerate(PILLARS))
    def icon(ic):
        return f'<img src="{ic}" alt="">' if ic.startswith("img/") else f'<i class="bi {ic}"></i>'
    lasting = "\n                ".join(
        f'<a class="lasting-fact" href="{href}" target="_blank" rel="noopener">{icon(ic)}<b>{big}</b><span>{small}</span></a>'
        for ic, big, small, href in LASTING)
    cards = "\n            ".join(f"""<article class="code-card">
                <header><span class="fname">{s["file"]}</span><h3>{s["title"]}</h3><p>{s["legend"]}</p>{f'<p class="note">{s["note"]}</p>' if s.get("note") else ""}</header>
                {code(s["code"])}
            </article>""" for s in CODE_CARDS)

    def card(s):
        return f"""<article class="code-card">
                <header><span class="fname">{s["file"]}</span><h3>{s["title"]}</h3><p>{s["legend"]}</p></header>
                {code(s["code"])}
            </article>"""
    ci_cards = "\n            ".join(card(c) for c in CI_CARDS)
    ci_split_cards = "\n            ".join(card(c) for c in CI_SPLIT_CARDS)

    def bench_card(b):
        top = max(v for _, v, _ in b["rows"])
        bars = "".join(
            f'<div class="bar{" jeka" if tool == "JeKa" else ""}"><span>{tool}</span>'
            f'<span class="track"><span class="fill" style="display:block;width:{v / top * 100:.1f}%"></span></span>'
            f'<span class="val">{label}</span></div>' for tool, v, label in b["rows"])
        return f'<div class="bench-card"><h3>{b["title"]}</h3><p class="ctx">{b["ctx"]}</p>{bars}</div>'
    bench = "\n            ".join(bench_card(b) for b in BENCH)
    agent_bench = "\n            ".join(bench_card(b) for b in AGENT_BENCH)
    return head("bold", "family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&family=JetBrains+Mono:wght@400;600", BOLD_CSS) + f"""<body>
<header>
    <div class="wrap">
        <a class="brand" href="#"><img src="img/knight-gradient.svg" alt=""> JeKa</a>
        <button class="menu-btn" type="button" aria-label="Menu" aria-expanded="false" aria-controls="site-nav"><i class="bi bi-list"></i></button>
        <nav id="site-nav">
            {nav_links()}
        </nav>
    </div>
</header>

<main>
<section class="hero">
    <div class="wrap">
        <div>
            <h1>{TITLE}</h1>
            <p class="lead">{SUBTITLE}</p>
            <div class="ctas">
                {cta_buttons("btn btn-primary", "btn btn-outline")}
            </div>
            <div class="install">
                <code id="install-cmd">{INSTALL}</code>
                <button type="button" class="copy-btn" aria-label="Copy the install command"><i class="bi bi-clipboard"></i></button>
            </div>
            <p class="install-note">Installs JeKa on macOS and Linux, no JDK needed. <a href="{DOCS_URL}/installation/" target="_blank" rel="noopener">Windows and other ways</a></p>
        </div>
        <div class="hero-cards">
            <div class="card-code"><div class="fname">jeka.properties</div>{code(HERO_PROPS)}</div>
            <div class="card-code"><div class="fname">jeka.project.deps</div>{code(HERO_DEPS)}</div>
            <p class="hero-note">The complete build of a <a href="{BENCH_URL}#config">Spring Boot 4.2 microservice</a>:
                <b>{BUILD_LINES} lines.</b></p>
        </div>
    </div>
</section>

<div class="stats">
    <div class="wrap">
        {facts_bold}
    </div>
</div>

<section id="why">
    <div class="wrap">
        <h2 class="sec-title">Why JeKa</h2>
        <p class="sec-sub">Everything you need to build, run and ship Java, without the ceremony.</p>
        <div class="pillars">
            {pillars}
        </div>
        <div class="bench-note" id="migrating">
            <p>{MIGRATING}</p>
            <div class="note-links">
                <a href="{DOCS_URL}/how-to/migrate-from-maven/" target="_blank" rel="noopener">Maven migration guide &rarr;</a>
                <a href="{DOCS_URL}/comparison/" target="_blank" rel="noopener">Gradle to JeKa: files and commands &rarr;</a>
            </div>
        </div>
        <div class="lasting" id="built-to-last">
            <h3>Built to last.</h3>
            <div class="lasting-facts">
                {lasting}
            </div>
            <div class="bench-note">
                <p>{LASTING_AGENTS}</p>
                <a href="{REPO_URL}/tree/master/.claude" target="_blank" rel="noopener">See the agents' playbook &rarr;</a>
            </div>
        </div>
    </div>
</section>

<section class="code-sec light" id="code">
    <div class="wrap">
        <h2 class="sec-title">Show me the code.</h2>
        <p class="sec-sub">Properties for the usual, plain Java for the rest. That's the whole model.</p>
        <div class="code-grid">
            {cards}
        </div>
    </div>
</section>

<section class="demo" id="demo">
    <div class="wrap">
        <h2 class="sec-title">See it run.</h2>
        <div class="demo-tabs" role="tablist" aria-label="Demos">
            <button type="button" role="tab" id="tab-build" aria-controls="pane-build" aria-selected="true">Library build</button>
            <button type="button" role="tab" id="tab-web" aria-controls="pane-web" aria-selected="false"><span class="tab-ico">&#9654; </span>Spring Boot + Node.js</button>
            <button type="button" role="tab" id="tab-docker" aria-controls="pane-docker" aria-selected="false"><span class="tab-ico">&#9654; </span>Docker &amp; native</button>
            <button type="button" role="tab" id="tab-git" aria-controls="pane-git" aria-selected="false"><span class="tab-ico">&#9654; </span>Run from Git</button>
        </div>
        <div class="demo-pane on" id="pane-build" role="tabpanel" aria-labelledby="tab-build">
            <p class="sec-sub"><code>jeka project: test pack --clean</code> on a Java library from the benchmark:
                265 source files, 24,944 tests, from clean to JAR, in real time.</p>
            <div class="demo-frame">
                <video class="demo-video" width="1746" height="1052" poster="assets/screencasts/jeka-poster.webp"
                       muted loop playsinline controls preload="none" aria-label="Terminal recording of jeka project: test pack --clean --duration: compiles 265 sources, runs 24,944 tests and creates the JAR in about 12 seconds.">
                    <source src="assets/screencasts/jeka.mp4" type="video/mp4">
                </video>
            </div>
        </div>
        <div class="demo-pane" id="pane-web" role="tabpanel" aria-labelledby="tab-web">
            <p class="sec-sub">A Spring Boot 4 app with an Angular front end, configured by two files.
                <code>jeka project: test pack</code> fetches the JDK and Node.js, runs the Java and Angular tests and packs
                both into one JAR; <code>jeka -p</code> runs it.</p>
            <div class="demo-frame">
                <video class="demo-video" width="1745" height="1130" poster="assets/screencasts/springboot-nodejs-poster.webp"
                       muted loop playsinline controls preload="none" aria-label="Terminal recording: the jeka.properties and jeka.project.deps of a Spring Boot and Angular app, its folders, JeKa files and resources (Java in src/main and src/test, Angular in app-js), then jeka project: test pack --duration, which downloads the JDK and Node.js, runs the Java and Angular tests and creates a bootable JAR, with the Angular build copied into its static resources; jeka -p starts it, and it serves both its REST API and the Angular page.">
                    <source src="assets/screencasts/springboot-nodejs.mp4" type="video/mp4">
                </video>
            </div>
        </div>
        <div class="demo-pane" id="pane-docker" role="tabpanel" aria-labelledby="tab-docker">
            <p class="sec-sub">A Spring Boot 4 app: <code>jeka docker: build</code> makes its image without a Dockerfile, and
                <code>jeka native: compile</code> turns it into a native executable, with the GraalVM it needs;
                <code>jeka docker: buildNative</code> ships it as a native image.</p>
            <div class="demo-frame">
                <video class="demo-video" width="1745" height="1130" poster="assets/screencasts/docker-native-poster.webp"
                       muted loop playsinline controls preload="none" aria-label="Terminal recording: jeka docker: build makes the Docker image of a Spring Boot app, which starts in about a second; jeka native: compile makes a native executable, and jeka docker: buildNative a native image, both starting in under a tenth of a second.">
                    <source src="assets/screencasts/docker-native.mp4" type="video/mp4">
                </video>
            </div>
        </div>
        <div class="demo-pane" id="pane-git" role="tabpanel" aria-labelledby="tab-git">
            <p class="sec-sub">Ship apps from source: <code>jeka -r &lt;repo&gt; -p</code> clones, builds and runs a Java app, fetching
                the JDK it needs. Run it in a Docker container instead, install it as a command on your PATH, or share it
                in a catalog.</p>
            <div class="demo-frame">
                <video class="demo-video" width="1744" height="1130" poster="assets/screencasts/run-from-git-poster.webp"
                       muted loop playsinline controls preload="none" aria-label="Terminal recording: jeka -r runs the demo-cowsay app from its GitHub repository, cold then warm, then through a shorthand and in a Docker container; jeka app: install puts it on the PATH, used with fortune; kill8 is installed from a catalog and frees a port.">
                    <source src="assets/screencasts/run-from-git.mp4" type="video/mp4">
                </video>
            </div>
        </div>
        <p class="demo-hint">Swipe to see the full output &rarr;</p>
    </div>
</section>

<section id="benchmark">
    <div class="wrap">
        <h2 class="sec-title">Fast from a cold start.</h2>
        <p class="sec-sub"><b>No daemon to start, nothing to warm up: JeKa is light by design.</b> An open benchmark builds the same Spring Boot 4.2 microservice with Maven, JeKa, Gradle and Mill, each with its defaults. Cold runs start on a fresh machine with no daemon running: Gradle and Mill start theirs within the measured time. Warm runs keep their daemons alive. Shorter bars are better.</p>
        <div class="bench three">
            {bench}
        </div>
        <div class="bench-note">
            <p><b>No tool wins everywhere.</b> Warm, Gradle and its daemon are fastest to compile, build the JAR and test after an edit, but JeKa stays within a second, with no daemon. From cold, on a new CI runner or sandbox, JeKa leads. Change one source and JeKa recompiles them all: there is no incremental compilation.</p>
            <a href="{BENCH_URL}">Read the full report &rarr;</a>
        </div>

        <div class="case" id="agents">
            <i class="bi bi-robot case-icon violet"></i>
            <div>
                <h3>In the hands of an AI agent.</h3>
                <p class="sec-sub">Another <a href="{AGENT_BENCH_URL}">open benchmark</a> gives the same work to a coding agent with each tool: create a Spring Boot app, then make it evolve, in 8 steps, starting with empty caches. Medians of 5 sessions with Opus 5.6.</p>
            </div>
        </div>
        <div class="bench three">
            {agent_bench}
        </div>
        <div class="bench-note">
            <p><b>Less time, more tokens.</b> Sonnet 5.6 gives the same picture: 244&nbsp;s in builds with JeKa, 398&nbsp;s with Maven, 369&nbsp;s with Gradle, for 2.66M tokens against 2.49M and 2.20M. The models know Maven and Gradle far better than JeKa, whose guide they read along the way. Times vary from one session to another, and their ranges overlap.</p>
            <a href="{AGENT_BENCH_URL}">Read the agent report &rarr;</a>
        </div>
    </div>
</section>

<section class="code-sec light" id="ci">
    <div class="wrap">
        <h2 class="sec-title">Your CI, in Java.</h2>
        <p class="sec-sub">Pipelines full of bash are hard to test and impossible to run as they run in CI. With JeKa, the
            YAML only calls commands; the logic is a Java project you can test and run anywhere.</p>
        <div class="code-grid">
            {ci_cards}
        </div>
        <p class="sec-sub ci-split">One step or many: same Java either way, only the YAML decides how it's split.</p>
        <div class="code-grid ci-split-grid">
            {ci_split_cards}
        </div>
    </div>
</section>

<section class="bonus" id="from-source">
    <div class="wrap">
        <div class="case">
            <i class="bi bi-git case-icon"></i>
            <div>
                <h3><span class="case-tag">Bonus</span> Ship tools from source.</h3>
                <p class="sec-sub">Run an application straight from its Git repository: <code>jeka -r &lt;repo&gt; -p &lt;args&gt;</code>
                    clones and builds it on the first run, with the JDK it needs, then reuses the build.
                    <code>jeka app: install</code> turns it into a command on your PATH, as a JVM app or a native executable,
                    and <code>app: update</code> keeps it current. Repositories outside <code>jeka-dev</code> run only once
                    you've trusted them. <a href="#demo" data-demo-tab="tab-git">Watch it run</a> or
                    <a href="{DOCS_URL}/tutorials/source-runnable-apps/">read the tutorial</a>.</p>
            </div>
        </div>
    </div>
</section>

<section>
    <div class="wrap">
        <h2 class="sec-title">Plays well with your stack</h2>
        <div class="techs">
            {techs()}
        </div>
    </div>
</section>

<section class="final">
    <div class="wrap">
        <h2>Try JeKa on your next build.</h2>
        <div class="ctas">
            {cta_buttons("btn btn-primary", "btn btn-outline")}
        </div>
    </div>
</section>
</main>

{footer("")}
{SMOOTH}
{MENU_JS}
{COPY_JS}
{DEMO_JS}
{COUNTER}</body>
</html>
"""


write("landing-bold.html", bold())
