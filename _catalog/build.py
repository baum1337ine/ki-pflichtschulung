"""Generate the course catalog for the existing static site."""
import argparse
import json
import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://ki-pflichtschulung.online"
UDEMY = "https://www.udemy.com/course/"
BRAND = "KI-Pflichtschulung"
INSTRUCTOR = "Dominik Schuller"
TOPICS = {
    "compliance": "KI-Kompetenz & Sicherheit",
    "chatgpt": "ChatGPT & NotebookLM",
    "teams": "KI für Teams & Prozesse",
    "daten": "Daten & Berichte",
    "entwicklung": "Codex & Entwicklung",
}
FEATURED = (
    "eu-ai-act-ki-schulung-pflichtwissen-praxis",
    "notebooklm-fur-einsteiger-quellen-prufen-und-auswerten",
    "openai-codex-python-praxisprojekt-von-null-bis-release",
)


def course_path(course):
    return f"/kurse/{course['slug']}/"


def read_courses():
    courses = json.loads((ROOT / "_catalog/courses.json").read_text(encoding="utf-8"))
    for key in ("id", "slug"):
        if len({course[key] for course in courses}) != len(courses):
            raise ValueError(f"Doppelte Kursdaten für {key}")
    for course in courses:
        if any(
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
            for slug in (course["slug"], course.get("udemySlug", course["slug"]))
        ):
            raise ValueError(f"Ungültiger Kurs-Slug: {course['slug']}")
        if course["topic"] not in TOPICS or any(
            not course[field].strip() for field in ("title", "description", "audience")
        ):
            raise ValueError(f"Unvollständige Kursdaten: {course['slug']}")
        if course["referralCode"] is not None and not re.fullmatch(
            r"[-_A-Za-z0-9]+", course["referralCode"]
        ):
            raise ValueError(f"Ungültiger Empfehlungslink: {course['slug']}")
        if len(course["goals"]) < 2 or any(not goal.strip() for goal in course["goals"]):
            raise ValueError(f"Lernziele fehlen: {course['slug']}")
        date.fromisoformat(course["updated"])
    return courses


def schema_page(title, description, path, body, data, scripts=""):
    canonical = ORIGIN + path
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": data},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    script_tag = f"  {scripts}\n" if scripts else ""
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | {BRAND}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <meta name="theme-color" content="#141a45">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{ORIGIN}/og-bild.jpg">
  <meta property="og:site_name" content="{BRAND}">
  <meta property="og:locale" content="de_DE">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="stylesheet" href="/kurse/katalog.css">
  <script type="application/ld+json">{schema}</script>
{script_tag}</head>
<body>
  <a class="skip" href="#inhalt">Zum Inhalt springen</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="/"><img src="/favicon.svg" width="32" height="32" alt="">KI-<strong>Pflichtschulung</strong></a>
      <nav aria-label="Hauptnavigation">
        <a href="/kurse/"{' aria-current="page"' if path == "/kurse/" else ''}>Kurse</a>
        <a href="/artikel/">Wissen</a>
        <a href="/anfrage/">Für Unternehmen</a>
      </nav>
    </div>
  </header>
  <main id="inhalt">
{body}
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <a class="brand" href="/">KI-<strong>Pflichtschulung</strong></a>
      <nav aria-label="Fußnavigation">
        <a href="/kurse/">Kurse</a>
        <a href="/impressum.html">Impressum</a>
        <a href="/datenschutz.html">Datenschutz</a>
      </nav>
    </div>
  </footer>
</body>
</html>
"""


def breadcrumb_structured_data(crumbs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": label, "item": ORIGIN + path}
            for position, (label, path) in enumerate(crumbs, 1)
        ],
    }


def card(course):
    path = course_path(course)
    search_text = " ".join((course["audience"], *course["goals"]))
    return f"""        <li class="course-card" data-topic="{course['topic']}" data-search="{escape(search_text)}">
          <span class="topic">{escape(TOPICS[course['topic']])}</span>
          <h2><a href="{path}">{escape(course['title'])}</a></h2>
          <p>{escape(course['description'])}</p>
          <a class="details-link" href="{path}" aria-label="Zum Kurs {escape(course['title'])}">Zum Kurs</a>
        </li>"""


def render_catalog(courses):
    counts = Counter(course["topic"] for course in courses)
    options = "\n".join(
        f'            <option value="{key}">{escape(label)} ({counts[key]})</option>'
        for key, label in TOPICS.items()
        if counts[key]
    )
    title = "KI-Kurse auf Deutsch"
    description = (
        "Finde den passenden KI-Kurs auf Deutsch. Von KI-Kompetenz und ChatGPT für den Beruf "
        "bis zu NotebookLM, Datenanalyse und Praxisprojekten mit OpenAI Codex."
    )
    body = f"""    <section class="intro">
      <div class="wrap">
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </section>
    <section class="wrap catalog" aria-label="Kurskatalog">
      <form class="filters" role="search" aria-label="Kurssuche" hidden>
        <div>
          <label for="kurssuche">Kurs suchen</label>
          <input type="search" id="kurssuche" name="q" placeholder="z. B. ChatGPT, EU AI Act oder Python" maxlength="160">
        </div>
        <div>
          <label for="thema">Thema</label>
          <select id="thema" name="thema">
            <option value="">Alle Themen</option>
{options}
          </select>
        </div>
      </form>
      <p class="result-count" id="kursanzahl" role="status">{len(courses)} Kurse</p>
      <p class="empty" id="keine-kurse" hidden>Keine Kurse gefunden. Wähle ein anderes Thema oder suche nach einem kürzeren Begriff.</p>
      <ul class="course-grid" id="kursliste">
{chr(10).join(map(card, courses))}
      </ul>
    </section>"""
    listing = {
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": ORIGIN + course_path(course)}
            for i, course in enumerate(courses, 1)
        ],
    }
    crumbs = breadcrumb_structured_data([("Startseite", "/"), ("Kurse", "/kurse/")])
    return schema_page(title, description, "/kurse/", body, [listing, crumbs],
                       '<script src="/kurse/suche.js" defer></script>')


def render_course(course, courses):
    path = course_path(course)
    title = escape(course["title"])
    description = escape(course["description"])
    udemy_url = UDEMY + course.get("udemySlug", course["slug"]) + "/"
    promo_url = None
    if course["referralCode"]:
        promo_url = udemy_url + "?referralCode=" + course["referralCode"]

    purchase = '<p class="booking-note">Der Buchungslink wird ergänzt.</p>'
    if promo_url:
        purchase = (
            f'<a class="button" href="{escape(promo_url)}" rel="sponsored">Kurs auf Udemy buchen</a>\n'
            '          <p class="booking-note">Bei einem Kauf über diesen Link erhalten wir eine Provision von Udemy.</p>'
        )
    goals = "\n".join(f"            <li>{escape(goal)}</li>" for goal in course["goals"])
    related = [
        c for c in courses if c["topic"] == course["topic"] and c["id"] != course["id"]
    ][:3]
    alternatives = ""
    if related:
        alternatives = '<section class="related"><h2>Weitere Kurse zum Thema</h2><ul>' + "".join(
            f'<li><a href="{course_path(other)}">{escape(other["title"])}</a></li>'
            for other in related
        ) + "</ul></section>"
    resources = ""
    if course["slug"] == FEATURED[0]:
        resources = """        <section class="related"><h2>Zum Nachlesen</h2><ul>
            <li><a href="/artikel/ist-ki-schulung-pflicht/">Ist KI-Schulung für Mitarbeitende Pflicht?</a></li>
            <li><a href="/artikel/ki-schulungsnachweis/">Was in einen KI-Schulungsnachweis gehört</a></li>
            <li><a href="/ai-act-fristen/">Fristen zur EU-KI-Verordnung</a></li>
          </ul></section>\n"""
    body = f"""    <section class="intro">
      <div class="wrap">
        <nav class="crumbs" aria-label="Brotkrumennavigation">
          <a href="/">Startseite</a><span aria-hidden="true">/</span><a href="/kurse/">Kurse</a>
        </nav>
        <p class="topic">{escape(TOPICS[course['topic']])}</p>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </section>
    <div class="wrap detail">
      <div class="course-content">
        <section>
          <h2>Was du im Kurs lernst</h2>
          <ul class="goals">
{goals}
          </ul>
        </section>
        <section>
          <h2>Für wen sich der Kurs eignet</h2>
          <p>{escape(course['audience'])}</p>
        </section>
{resources}        {alternatives}
      </div>
      <aside class="booking" aria-label="Kursinformationen und Buchung">
        <h2>Kursinformationen</h2>
        <dl>
          <div><dt>Dozent</dt><dd>{INSTRUCTOR}</dd></div>
          <div><dt>Sprache</dt><dd>Deutsch</dd></div>
          <div><dt>Plattform</dt><dd>Udemy</dd></div>
        </dl>
        {purchase}
      </aside>
    </div>"""
    data = {
        "@type": "Course",
        "name": course["title"],
        "description": course["description"],
        "url": ORIGIN + path,
        "sameAs": udemy_url,
        "inLanguage": "de",
        "provider": {"@type": "Organization", "name": BRAND, "url": ORIGIN + "/"},
        "creator": {"@type": "Person", "name": INSTRUCTOR,
                    "sameAs": "https://www.udemy.com/user/dominik-schuller-5/"},
        "teaches": course["goals"],
        "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online"},
    }
    crumbs = breadcrumb_structured_data(
        [("Startseite", "/"), ("Kurse", "/kurse/"), (course["title"], path)]
    )
    return schema_page(course["title"], course["description"], path, body, [data, crumbs])


def replace_generated(text, start, end, content):
    before, remainder = text.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{content}\n{end}{after}"


def home_section(courses):
    by_slug = {course["slug"]: course for course in courses}
    items = "\n".join(
        f"""      <a class="home-course" href="{course_path(by_slug[slug])}">
        <h3>{escape(by_slug[slug]['title'])}</h3>
        <p>{escape(by_slug[slug]['description'])}</p>
      </a>"""
        for slug in FEATURED if slug in by_slug
    )
    return f"""<section class="home-catalog" aria-labelledby="home-kurse">
  <div class="wrap">
    <h2 id="home-kurse">Deutschsprachige KI-Kurse für die Praxis</h2>
    <p class="lead">Finde eine passende Schulung für dein Team oder übe selbst mit ChatGPT, NotebookLM und OpenAI Codex.</p>
    <div class="home-courses">
{items}
    </div>
    <a class="btn" href="/kurse/">Alle KI-Kurse entdecken</a>
  </div>
</section>"""


def generate(courses):
    outputs = {"kurse/index.html": render_catalog(courses)}
    outputs.update({
        f"kurse/{course['slug']}/index.html": render_course(course, courses)
        for course in courses
    })
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    outputs["index.html"] = replace_generated(
        index, "<!-- Kurskatalog Start -->", "<!-- Kurskatalog Ende -->", home_section(courses)
    )
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = [f"  <url><loc>{ORIGIN}/kurse/</loc></url>"]
    urls.extend(
        f"  <url><loc>{ORIGIN}{course_path(c)}</loc><lastmod>{c['updated']}</lastmod></url>"
        for c in courses
    )
    outputs["sitemap.xml"] = replace_generated(
        sitemap, "  <!-- Kurskatalog Start -->", "  <!-- Kurskatalog Ende -->", "\n".join(urls)
    )
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    course_links = [
        "## KI-Kurse auf Deutsch", "",
        f"- [Alle KI-Kurse mit Suche]({ORIGIN}/kurse/): Kurskatalog von {INSTRUCTOR}.", "",
    ]
    course_links.extend(f"- [{c['title']}]({ORIGIN}{course_path(c)}): {c['description']}" for c in courses)
    outputs["llms.txt"] = replace_generated(
        llms, "<!-- Kurskatalog Start -->", "<!-- Kurskatalog Ende -->", "\n".join(course_links)
    )
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Prüfen, ob die Ausgabedateien aktuell sind")
    args = parser.parse_args()
    outputs = generate(read_courses())
    stale = []
    for name, content in outputs.items():
        path = ROOT / name
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            continue
        if args.check:
            stale.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    detached = [str(path.relative_to(ROOT)) for path in ROOT.glob("kurse/*/index.html")
                if str(path.relative_to(ROOT)) not in outputs]
    if detached:
        stale.extend(detached)
    if stale:
        parser.exit(1, "Katalogdateien prüfen: " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
