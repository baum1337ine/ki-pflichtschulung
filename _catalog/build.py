"""Generate the Udemy catalog and its topic pages for GitHub Pages."""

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
PROFILE = "https://www.udemy.com/user/dominik-schuller-5/"
BRAND = "KI-Pflichtschulung"
INSTRUCTOR = "Dominik Schuller"
PERSON = ORIGIN + "/dozent/#dominik-schuller"
SITE = ORIGIN + "/#website"
ORG = ORIGIN + "/#anbieter"
FEATURED = (
    "notebooklm-fur-einsteiger-quellen-prufen-und-auswerten",
    "openai-codex-python-praxisprojekt-von-null-bis-release",
    "eu-ai-act-ki-schulung-pflichtwissen-praxis",
)
NAV = (("Kurse", "/kurse/"), ("Themen", "/themen/"), ("Wissen", "/artikel/"), ("Dozent", "/dozent/"))


def read_json(name):
    return json.loads((ROOT / "_catalog" / name).read_text(encoding="utf-8"))


def course_path(course):
    return f"/kurse/{course['slug']}/"


def topic_path(topic):
    return f"/themen/{topic['slug']}/"


def as_list(items, tag="ul", css=""):
    if not items:
        return ""
    attr = f' class="{css}"' if css else ""
    return f"<{tag}{attr}>" + "".join(f"<li>{item}</li>" for item in items) + f"</{tag}>"


def plain_list(items, tag="ul", css=""):
    return as_list([escape(item) for item in items], tag, css)


def validate_detail(slug, detail):
    if not detail["seoTitle"].strip() or len(detail["intro"]) != 2 or not all(detail["intro"]):
        raise ValueError(f"Titel oder Einführung fehlt: {slug}")
    practice = detail["practice"]
    if len(detail["outline"]) < 3 or len(practice["steps"]) < 3 or len(detail["faq"]) < 2:
        raise ValueError(f"Kursinhalt unvollständig: {slug}")
    required = [
        practice["title"], practice["brief"], practice["result"], *practice["steps"],
        *(value for item in detail["outline"] for value in (item["title"], item["copy"])),
        *(value for item in detail["faq"] for value in (item["question"], item["answer"])),
    ]
    if any(not text.strip() for text in required):
        raise ValueError(f"Leerer Kursabschnitt: {slug}")
    for field in ("durationMinutes", "lessonCount"):
        if field in detail and (type(detail[field]) is not int or detail[field] <= 0):
            raise ValueError(f"Ungültige Kursangabe {field}: {slug}")


def read_catalog():
    topics = read_json("topics.json")
    details = read_json("course-details.json")
    media = read_json("media.json")
    courses = read_json("courses.json")
    for key in ("id", "slug", "referralCode"):
        if len({course[key] for course in courses}) != len(courses):
            raise ValueError(f"Doppelte Kursdaten für {key}")
    slugs = {course["slug"] for course in courses}
    if set(details) != slugs or not set(media["courses"]) <= slugs:
        raise ValueError("Kursdaten, Details und Medien stimmen nicht überein")
    for picture in [media["portrait"], *media["courses"].values()]:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.(jpg|webp|png)", picture["file"]):
            raise ValueError(f"Ungültiger Bilddateiname: {picture['file']}")
        if not (ROOT / "assets" / picture["file"]).is_file() or min(picture["width"], picture["height"]) <= 0:
            raise ValueError(f"Bilddatei oder Bildgröße fehlt: {picture['file']}")
    for course in courses:
        slug = course["slug"]
        for url_slug in (slug, course.get("udemySlug", slug)):
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", url_slug):
                raise ValueError(f"Ungültiger Kurs-Slug: {url_slug}")
        if course["topic"] not in topics or len(course["goals"]) < 2:
            raise ValueError(f"Unvollständige Kursdaten: {slug}")
        if not re.fullmatch(r"[-_A-Za-z0-9]+", course["referralCode"] or ""):
            raise ValueError(f"Bestätigter Empfehlungslink fehlt: {slug}")
        date.fromisoformat(course["updated"])
        if course.get("listedOn"):
            date.fromisoformat(course["listedOn"])
        validate_detail(slug, details[slug])
        course["detail"] = details[slug]
        course["media"] = media["courses"].get(slug)
    if not set(FEATURED) <= slugs:
        raise ValueError("Empfohlener Kurs fehlt")
    return courses, topics, media["portrait"]


def logo():
    return (
        '<a class="brand" href="/" aria-label="KI-Pflichtschulung, Startseite">'
        '<img src="/favicon.svg" width="32" height="32" alt=""><span>KI-<strong>Pflichtschulung</strong></span></a>'
    )


def page(title, description, path, body, data, *, script="", image=""):
    canonical = ORIGIN + path
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": data},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    script_tag = f'  <script src="{script}" defer></script>\n' if script else ""
    nav_links = []
    for label, url in NAV:
        current = ' aria-current="page"' if path == url else ""
        nav_links.append(f'<a href="{url}"{current}>{label}</a>')
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | {BRAND}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <meta name="theme-color" content="#11183a">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{ORIGIN}{image or '/og-bild.jpg'}">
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
      {logo()}
      <nav aria-label="Hauptnavigation">{''.join(nav_links)}</nav>
    </div>
  </header>
  <main id="inhalt">
{body}
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      {logo()}
      <nav aria-label="Fußnavigation">
        <a href="/kurse/">Kurse</a><a href="/themen/">Themen</a><a href="/dozent/">Dozent</a>
        <a href="/impressum.html">Impressum</a><a href="/datenschutz.html">Datenschutz</a>
      </nav>
    </div>
  </footer>
</body>
</html>
"""


def crumb_data(crumbs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": label, "item": ORIGIN + url}
            for position, (label, url) in enumerate(crumbs, 1)
        ],
    }


def breadcrumb(ancestors, title):
    links = [f'<a href="{path}">{escape(label)}</a>' for label, path in ancestors]
    links.append(f'<span aria-current="page">{escape(title)}</span>')
    return f'<nav class="crumbs" aria-label="Seitenpfad">{as_list(links, "ol")}</nav>'


def item_list(courses):
    return {
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "url": ORIGIN + course_path(course)}
            for position, course in enumerate(courses, 1)
        ],
    }


def picture(media, *, priority=False):
    loading = 'fetchpriority="high"' if priority else 'loading="lazy" decoding="async"'
    return (
        f'<img src="/assets/{media["file"]}" width="{media["width"]}" height="{media["height"]}" '
        f'alt="{escape(media["alt"])}" {loading}>'
    )


def duration_text(minutes):
    hours, leftover = divmod(minutes, 60)
    if not hours:
        return f"{leftover} Min."
    return f"{hours} Std. {leftover} Min." if leftover else f"{hours} Std."


def card(course, topics, heading="h2"):
    topic_key = course["topic"]
    topic = topics[topic_key]
    detail = course["detail"]
    duration = detail.get("durationMinutes")
    path = course_path(course)
    search_text = " ".join((detail["seoTitle"], course["audience"], *course["goals"]))
    duration_label = f"<span>{duration_text(duration)} Video</span>" if duration else ""
    return f"""        <li class="course-card" data-topic="{topic_key}" data-search="{escape(search_text)}" data-minutes="{duration or ''}">
          <div class="card-content">
            <div class="card-meta"><a class="topic-label {topic_key}" href="{topic_path(topic)}">{escape(topic['label'])}</a>{duration_label}</div>
            <{heading}><a href="{path}">{escape(course['title'])}</a></{heading}>
            <p>{escape(course['description'])}</p>
            <a class="action-link" href="{path}" aria-label="{escape(course['title'])} ansehen">Kurs ansehen</a>
          </div>
        </li>"""


def cards(courses, topics, *, child_heading="h2"):
    return '\n'.join(card(course, topics, child_heading) for course in courses)


def theme_items(topics, courses):
    counts = Counter(course["topic"] for course in courses)
    return "".join(
        f'''<li class="theme-card"><a href="{topic_path(topic)}">
          <span class="theme-line {key}"></span>
          <h3>{escape(topic["label"])}</h3>
          <p>{escape(topic["short"])}</p>
          <span class="theme-count">{counts[key]} {'Kurs' if counts[key] == 1 else 'Kurse'}</span>
        </a></li>'''
        for key, topic in topics.items()
    )


def course_list(courses):
    return as_list(
        [f'<a href="{course_path(course)}">{escape(course["title"])}</a>' for course in courses],
        css="text-links",
    )


def faq_block(faq):
    return "\n".join(
        f'<details><summary>{escape(item["question"])}</summary><p>{escape(item["answer"])}</p></details>'
        for item in faq
    )


def render_home(courses, topics, portrait):
    by_slug = {course["slug"]: course for course in courses}
    featured = [by_slug[slug] for slug in FEATURED]
    new_courses = [course for course in courses if course.get("listedOn") and course["slug"] not in FEATURED]
    new_courses.sort(key=lambda course: course["listedOn"], reverse=True)
    new_section = ""
    if new_courses:
        new_section = f"""    <section class="wrap section recent">
      <div class="section-head"><h2>Neu im Katalog</h2><a class="action-link" href="/kurse/">Alle Kurse</a></div>
      {course_list(new_courses[:4])}
    </section>
"""
    description = (
        "Deutschsprachige Udemy-Kurse zu ChatGPT, NotebookLM, OpenAI Codex und KI-Kompetenz. "
        "Finde den Kurs für deine Aufgabe und probiere ein Praxisbeispiel aus."
    )
    body = f"""    <section class="home-hero">
      <div class="wrap hero-grid">
        <div class="hero-copy">
          <h1>KI-Kurse auf Deutsch.<br><em>Für deinen Alltag.</em></h1>
          <p>Übe, wie du mit NotebookLM Quellen prüfst, mit ChatGPT Büroaufgaben löst und mit Codex ein Python-Projekt umsetzt.</p>
          <form class="hero-search" role="search" aria-label="Kurse suchen" action="/kurse/" method="get">
            <label class="sr-only" for="startsuche">Kurs oder Thema suchen</label>
            <input id="startsuche" name="q" type="search" placeholder="Kurs oder Thema suchen" maxlength="160">
            <button type="submit" class="button">Suchen</button>
          </form>
          <a class="hero-link" href="/kurse/">Alle {len(courses)} Kurse entdecken</a>
        </div>
        <figure class="hero-portrait">
          {picture(portrait, priority=True)}
          <figcaption><a href="/dozent/">{INSTRUCTOR}</a><span>Dozent · Kursavatar</span></figcaption>
        </figure>
      </div>
    </section>
    <section class="wrap section" id="warum">
      <div class="section-head"><h2>Was möchtest du lernen?</h2><a class="action-link" href="/themen/">Alle Themen</a></div>
      <ul class="theme-grid">{theme_items(topics, courses)}</ul>
    </section>
    <section class="featured" id="kurs">
      <div class="wrap section">
        <div class="section-head"><h2>Mit diesen Kursen kannst du starten</h2><a class="action-link" href="/kurse/">Zum Kurskatalog</a></div>
        <ul class="course-grid">{cards(featured, topics, child_heading="h3")}</ul>
      </div>
    </section>
{new_section}    <section class="wrap section learning" id="checkliste">
      <div>
        <h2>Schau dir eine Aufgabe an</h2>
        <p>Bei jedem Kurs findest du ein Beispiel zum Ausprobieren. So kannst du vor der Buchung einschätzen, ob die Aufgabe zu deinem Lernziel passt.</p>
        <a class="action-link" href="/kurse/">Kurse mit Übungen ansehen</a>
      </div>
      <div class="resource-panel">
        <h3>Beispiele und Hintergründe</h3>
        <ul class="text-links">
          <li><a href="/artikel/ist-ki-schulung-pflicht/">Wann eine KI-Schulung Pflicht ist</a></li>
          <li><a href="/artikel/notebooklm-quellen-pruefen/">Widersprüchliche Quellen mit NotebookLM prüfen</a></li>
          <li><a href="/checkliste.pdf">Checkliste zur KI-Kompetenz herunterladen (PDF)</a></li>
        </ul>
      </div>
    </section>
    <section class="wrap section final-faq" id="faq">
      <h2>Fragen zur Kurswahl</h2>
      <details><summary>Wo buche ich einen Kurs?</summary><p>Die Kursseiten führen dich zur Buchung auf Udemy. Dort siehst du den aktuellen Preis und die Bedingungen für deinen Zugang.</p></details>
      <details><summary>Wie finde ich einen passenden Einstieg?</summary><p>In der Kurssuche kannst du nach Thema und Videolänge filtern. Lernziele, Voraussetzungen und ein Praxisbeispiel stehen auf jeder Kursseite.</p></details>
    </section>"""
    schema = [
        {"@type": "WebSite", "@id": SITE, "url": ORIGIN + "/", "name": BRAND, "inLanguage": "de",
         "publisher": {"@id": ORG}},
        {"@type": "Organization", "@id": ORG, "url": ORIGIN + "/", "name": BRAND,
         "logo": ORIGIN + "/icon-512.png"},
    ]
    return page("KI-Kurse auf Deutsch für Beruf und Alltag", description, "/", body, schema)


def render_catalog(courses, topics):
    counts = Counter(course["topic"] for course in courses)
    descriptions = "Vergleiche deutschsprachige Udemy-Kurse nach Thema und Videolänge. Mit Lernzielen und einem Praxisbeispiel auf jeder Kursseite."
    options = "\n".join(
        f'<option value="{key}">{escape(topic["label"])} ({counts[key]})</option>'
        for key, topic in topics.items() if counts[key]
    )
    body = f"""    <section class="page-hero">
      <div class="wrap">
        {breadcrumb([("Startseite", "/")], "Kurse")}
        <h1>Alle KI-Kurse auf Deutsch</h1>
        <p>{descriptions}</p>
      </div>
    </section>
    <section class="wrap section catalog" aria-label="Kurskatalog">
      <form class="filters" role="search" aria-label="Kurssuche" hidden>
        <div><label for="kurssuche">Kurs suchen</label><input id="kurssuche" name="q" type="search" placeholder="z. B. ChatGPT, EU AI Act oder Python" maxlength="160"></div>
        <div><label for="thema">Thema</label><select id="thema" name="thema"><option value="">Alle Themen</option>{options}</select></div>
        <div><label for="dauer">Videolänge</label><select id="dauer" name="dauer"><option value="">Alle Laufzeiten</option><option value="kurz">Bis 60 Min.</option><option value="lang">Über 60 Min.</option></select></div>
        <button type="reset" class="reset-button">Filter zurücksetzen</button>
      </form>
      <div class="result-bar">
        <p class="result-count" id="kursanzahl" role="status">{len(courses)} Kurse</p>
        <a class="action-link" href="/themen/">Themen vergleichen</a>
      </div>
      <p class="empty" id="keine-kurse" hidden>Keine Kurse gefunden. Wähle ein anderes Thema oder suche nach einem kürzeren Begriff.</p>
      <ul class="course-grid" id="kursliste">
{cards(courses, topics)}
      </ul>
    </section>"""
    schema = [item_list(courses), crumb_data([("Startseite", "/"), ("Kurse", "/kurse/")])]
    return page("Alle KI-Kurse auf Deutsch mit Kurssuche", descriptions, "/kurse/", body, schema,
                script="/kurse/suche.js")


def render_topics(topics, courses):
    ancestors = [("Startseite", "/")]
    title = "Themen für dein KI-Lernziel"
    description = "Vergleiche Lernwege zu ChatGPT, NotebookLM, Codex, KI-Kompetenz, Datenanalyse und KI im Arbeitsalltag."
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Themen")}<h1>{title}</h1><p>{description}</p>
    </div></section>
    <section class="wrap section"><h2>Wähle das passende Thema</h2>
      <ul class="theme-grid">{theme_items(topics, courses)}</ul>
    </section>"""
    return page(title, description, "/themen/", body,
                [crumb_data([*ancestors, ("Themen", "/themen/")])])


def render_topic(key, topic, courses, topics):
    matching = [course for course in courses if course["topic"] == key]
    order = {slug: pos for pos, slug in enumerate(topic["picks"])}
    matching.sort(key=lambda course: order.get(course["slug"], len(order)))
    path = topic_path(topic)
    ancestors = [("Startseite", "/"), ("Themen", "/themen/")]
    pathway = as_list(
        [f'<h3>{escape(title)}</h3><p>{escape(copy)}</p>' for title, copy in topic["pathway"]],
        "ol", "steps",
    )
    resources = as_list(
        [f'<a href="{url}">{escape(label)}</a>' for label, url in topic["resources"]],
        css="text-links",
    )
    if resources:
        resources = f'<h3>Zum Nachlesen</h3>{resources}'
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, topic["label"])}<h1>{escape(topic["title"])}</h1><p>{escape(topic["description"])}</p>
    </div></section>
    <div class="wrap section topic-body">
      <section class="prose"><h2>So steigst du ein</h2>{pathway}</section>
      <aside class="guide"><h2>Welcher Kurs passt zu dir?</h2><p>{escape(topic["choose"])}</p>{resources}</aside>
    </div>
    <section class="featured"><div class="wrap section">
      <div class="section-head"><h2>Alle Kurse zum Thema</h2><a class="action-link" href="/kurse/">Zum ganzen Kurskatalog</a></div>
      <ul class="course-grid">{cards(matching, topics, child_heading="h3")}</ul>
    </div></section>"""
    return page(topic["title"], topic["description"], path, body,
                [item_list(matching), crumb_data([*ancestors, (topic["label"], path)])])


def referral_url(course):
    return f'{UDEMY}{course.get("udemySlug", course["slug"])}/?referralCode={course["referralCode"]}'


def render_course(course, courses, topics):
    path = course_path(course)
    title = escape(course["title"])
    topic = topics[course["topic"]]
    detail = course["detail"]
    photo_url = ""
    if course["media"]:
        photo_url = "/assets/" + course["media"]["file"]
        example_image = (
            f'<figure class="exercise-figure">{picture(course["media"])}'
            f'<figcaption>{escape(course["media"]["caption"])}</figcaption></figure>'
        )
    else:
        example_image = ""
    facts = ["Deutsch", "Udemy"]
    if detail.get("durationMinutes"):
        facts.append(duration_text(detail["durationMinutes"]) + " Video")
    if detail.get("lessonCount"):
        facts.append(f'{detail["lessonCount"]} Lektionen')
    facts_list = plain_list(facts, css="facts")
    purchase = f'<a class="button buy" href="{escape(referral_url(course))}" rel="sponsored">Kurs auf Udemy ansehen</a>'
    disclosure = '<p class="booking-note">Bei einem Kauf über diesen Link erhalten wir eine Provision von Udemy.</p>'
    intro = "\n".join(f"<p>{escape(paragraph)}</p>" for paragraph in detail["intro"])
    outline = as_list(
        [f'<h3>{escape(item["title"])}</h3><p>{escape(item["copy"])}</p>' for item in detail["outline"]],
        "ol", "steps",
    )
    practice = detail["practice"]
    requirements = ""
    if detail.get("requirements"):
        requirements = f'<section><h2>Was du brauchst</h2>{plain_list(detail["requirements"], css="goals")}</section>'
    same_topic = [other for other in courses if other["topic"] == course["topic"] and other["id"] != course["id"]]
    related = course_list(same_topic[:3])
    related = f'<section><h2>Ähnliche Kurse</h2>{related}</section>' if related else ""
    resources = ""
    if course["slug"] == FEATURED[-1]:
        resources = """<section><h2>Zum Nachlesen</h2>
          <ul class="text-links">
            <li><a href="/artikel/ist-ki-schulung-pflicht/">Ist KI-Schulung für Mitarbeitende Pflicht?</a></li>
            <li><a href="/artikel/ki-schulungsnachweis/">Was in einen KI-Schulungsnachweis gehört</a></li>
            <li><a href="/ai-act-fristen/">Fristen zur EU-KI-Verordnung</a></li>
          </ul></section>"""
    ancestors = [("Startseite", "/"), ("Kurse", "/kurse/")]
    body = f"""    <section class="page-hero course-hero">
      <div class="wrap">
        {breadcrumb(ancestors, "Kursdetails")}
        <a class="topic-label {course["topic"]}" href="{topic_path(topic)}">{escape(topic["label"])}</a>
        <h1>{title}</h1>
        <p>{escape(course["description"])}</p>
        {facts_list}
        <div class="hero-booking">{purchase}{disclosure}</div>
      </div>
    </section>
    <div class="wrap detail">
      <div class="prose">
        <section><h2>Was du aus dem Kurs mitnimmst</h2>{intro}{plain_list(course["goals"], css="goals")}</section>
        <section><h2>Für wen sich der Kurs eignet</h2><p>{escape(course["audience"])}.</p></section>
        <section><h2>So ist der Kurs aufgebaut</h2>{outline}</section>
        <section class="exercise" id="praxisbeispiel">
          <p class="section-label">Praxisbeispiel</p>
          <h2>{escape(practice["title"])}</h2><p>{escape(practice["brief"])}</p>
          {example_image}
          <details><summary>Aufgabe und Prüfergebnis ansehen</summary>
            {plain_list(practice["steps"], "ol", "goals")}
            <p><strong>So prüfst du dein Ergebnis.</strong> {escape(practice["result"])}</p>
          </details>
        </section>
        {requirements}
        <section id="fragen"><h2>Häufige Fragen zum Kurs</h2>{faq_block(detail["faq"])}</section>
        {resources}
        {related}
        <section class="course-end"><h2>Bereit für den Kurs?</h2>{purchase}{disclosure}</section>
      </div>
      <aside class="booking">
        <h2>Auf einen Blick</h2>
        <dl><div><dt>Dozent</dt><dd><a href="/dozent/">{INSTRUCTOR}</a></dd></div>
        <div><dt>Sprache</dt><dd>Deutsch</dd></div>
        <div><dt>Plattform</dt><dd>Udemy</dd></div></dl>
        <a class="action-link" href="#praxisbeispiel">Zum Praxisbeispiel</a>
        <p>Den aktuellen Preis und die Buchungsbedingungen findest du direkt auf Udemy.</p>
      </aside>
    </div>"""
    instance = {"@type": "CourseInstance", "courseMode": "Online", "inLanguage": "de",
                "instructor": {"@id": PERSON}}
    if detail.get("durationMinutes"):
        instance["courseWorkload"] = f'PT{detail["durationMinutes"]}M'
    data = {
        "@type": "Course", "@id": ORIGIN + path + "#kurs", "name": course["title"],
        "description": course["description"], "url": ORIGIN + path, "inLanguage": "de",
        "sameAs": UDEMY + course.get("udemySlug", course["slug"]) + "/",
        "provider": {"@type": "Organization", "@id": ORG, "name": BRAND, "url": ORIGIN + "/"},
        "creator": {"@type": "Person", "@id": PERSON, "name": INSTRUCTOR, "url": ORIGIN + "/dozent/"},
        "teaches": course["goals"], "hasCourseInstance": instance,
    }
    if photo_url:
        data["image"] = ORIGIN + photo_url
    return page(detail["seoTitle"], course["description"], path, body,
                [data, crumb_data([*ancestors, (course["title"], path)])], image=photo_url)


def render_instructor(portrait, courses, topics):
    path = "/dozent/"
    ancestors = [("Startseite", "/")]
    description = "Dominik Schuller entwickelt deutschsprachige Udemy-Praxiskurse zu KI, ChatGPT, NotebookLM und OpenAI Codex."
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Dozent")}<h1>{INSTRUCTOR}</h1><p>{description}</p>
    </div></section>
    <div class="wrap section instructor">
      <figure>{picture(portrait, priority=True)}<figcaption>{escape(portrait["caption"])}</figcaption></figure>
      <div class="prose">
        <section><h2>So lernst du in meinen Kursen</h2>
          <p>Ich baue die Kurse um Aufgaben, die du mit eigenen Ergebnissen abschließen kannst. Bei ChatGPT kann das ein anhand von Belegen geprüfter Monatsbericht sein. Bei Codex ist es ein Python-Werkzeug, dessen Fehlerfälle du mit Tests nachvollziehst.</p>
          <p>In den Kursen zur KI-Kompetenz geht es darum, Chancen und Risiken einzuordnen und KI-Ausgaben sorgfältig zu prüfen. Einige Lehrvideos stellen mich mit einem Kursavatar dar. Die Kursseiten zeigen dir Lernziele, Voraussetzungen und ein Beispiel für die Arbeitsweise.</p>
          <a class="button button-dark" href="/kurse/">Alle Kurse entdecken</a>
          <p><a href="{PROFILE}">Dozentenprofil auf Udemy</a></p>
        </section>
      </div>
    </div>
    <section class="featured"><div class="wrap section"><h2>Über diese Themen unterrichte ich</h2>
      <ul class="theme-grid">{theme_items(topics, courses)}</ul>
    </div></section>"""
    data = {
        "@type": "Person", "@id": PERSON, "name": INSTRUCTOR, "url": ORIGIN + path,
        "image": ORIGIN + "/assets/" + portrait["file"], "sameAs": PROFILE,
        "knowsAbout": ["KI-Kompetenz", "ChatGPT", "NotebookLM", "OpenAI Codex"],
    }
    return page(INSTRUCTOR + " – Dozent für KI-Kurse", description, path, body,
                [data, {"@type": "ProfilePage", "mainEntity": {"@id": PERSON}},
                 crumb_data([*ancestors, ("Dozent", path)])])


def replace_generated(text, start, end, content):
    before, remainder = text.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{content}\n{end}{after}"


def render_guide(guide, course, topic):
    path = "/artikel/" + guide["slug"] + "/"
    ancestors = [("Startseite", "/"), ("Wissen", "/artikel/")]
    title = guide["title"]
    steps = as_list(
        [f'<h3>{escape(label)}</h3><p>{escape(copy)}</p>' for label, copy in guide["steps"]],
        "ol", "steps",
    )
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Praxisanleitung")}
      <h1>{escape(title)}</h1>
      <p>{escape(guide["description"])}</p>
    </div></section>
    <div class="wrap section topic-body">
      <article class="prose">
        <p>Von <a href="/dozent/">{INSTRUCTOR}</a></p>
        <section><h2>Das Beispiel</h2><p>{escape(guide["intro"])}</p><pre class="sample">{escape(guide["sample"])}</pre></section>
        <section><h2>So gehst du vor</h2>{steps}</section>
        <section><h2>So prüfst du dein Ergebnis</h2><p>{escape(guide["result"])}</p></section>
      </article>
      <aside class="guide"><h2>Hier kannst du weiterüben</h2>
        <p><a href="{course_path(course)}">{escape(course["title"])}</a></p>
        <a class="action-link" href="{topic_path(topic)}">Kurse zum Thema vergleichen</a>
      </aside>
    </div>"""
    article = {"@type": "Article", "mainEntityOfPage": ORIGIN + path, "headline": title,
               "description": guide["description"], "inLanguage": "de",
               "datePublished": guide["updated"], "dateModified": guide["updated"],
               "author": {"@type": "Person", "@id": PERSON, "name": INSTRUCTOR, "url": ORIGIN + "/dozent/"}}
    return page(title, guide["description"], path, body,
                [article, crumb_data([*ancestors, (title, path)])])


def generate(courses, topics, portrait):
    guides = read_json("guides.json")
    by_slug = {course["slug"]: course for course in courses}
    outputs = {
        "index.html": render_home(courses, topics, portrait),
        "kurse/index.html": render_catalog(courses, topics),
        "themen/index.html": render_topics(topics, courses),
        "dozent/index.html": render_instructor(portrait, courses, topics),
    }
    outputs.update({
        f"kurse/{course['slug']}/index.html": render_course(course, courses, topics)
        for course in courses
    })
    outputs.update({
        f"themen/{topic['slug']}/index.html": render_topic(key, topic, courses, topics)
        for key, topic in topics.items()
    })
    for guide in guides:
        outputs[f"artikel/{guide['slug']}/index.html"] = render_guide(
            guide, by_slug[guide["course"]], topics[guide["topic"]]
        )
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    top_paths = ["/kurse/", "/themen/", "/dozent/", *(topic_path(topic) for topic in topics.values())]
    latest = max(course["updated"] for course in courses)
    urls = [f"  <url><loc>{ORIGIN}/kurse/</loc><lastmod>{latest}</lastmod></url>"]
    urls.extend(f"  <url><loc>{ORIGIN}{path}</loc></url>" for path in top_paths[1:])
    urls.extend(
        f"  <url><loc>{ORIGIN}{course_path(c)}</loc><lastmod>{c['updated']}</lastmod></url>"
        for c in courses
    )
    urls.extend(
        f"  <url><loc>{ORIGIN}/artikel/{guide['slug']}/</loc><lastmod>{guide['updated']}</lastmod></url>"
        for guide in guides
    )
    outputs["sitemap.xml"] = replace_generated(
        sitemap, "  <!-- Kurskatalog Start -->", "  <!-- Kurskatalog Ende -->", "\n".join(urls)
    )
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    course_links = [
        "## KI-Kurse auf Deutsch", "",
        f"- [Alle KI-Kurse mit Suche]({ORIGIN}/kurse/): Kurskatalog von {INSTRUCTOR}.",
        f"- [Dozent {INSTRUCTOR}]({ORIGIN}/dozent/): Informationen zur Lehrmethode.",
        "", "### Themen", "",
    ]
    course_links.extend(f"- [{topic['label']}]({ORIGIN}{topic_path(topic)}): {topic['short']}" for topic in topics.values())
    course_links.extend(["", "### Kurse und Praxisbeispiele", ""])
    course_links.extend(f"- [{c['title']}]({ORIGIN}{course_path(c)}): {c['description']}" for c in courses)
    course_links.extend(["", "### Praxisanleitungen", ""])
    course_links.extend(
        f"- [{guide['title']}]({ORIGIN}/artikel/{guide['slug']}/): {guide['description']}" for guide in guides
    )
    outputs["llms.txt"] = replace_generated(
        llms, "<!-- Kurskatalog Start -->", "<!-- Kurskatalog Ende -->", "\n".join(course_links)
    )
    return {name: "\n".join(line.rstrip() for line in content.split("\n"))
            for name, content in outputs.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Prüfen, ob die Ausgabedateien aktuell sind")
    args = parser.parse_args()
    outputs = generate(*read_catalog())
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
    for pattern in ("kurse/*/index.html", "themen/*/index.html"):
        stale.extend(str(path.relative_to(ROOT)) for path in ROOT.glob(pattern)
                     if str(path.relative_to(ROOT)) not in outputs)
    if stale:
        parser.exit(1, "Katalogdateien prüfen: " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
