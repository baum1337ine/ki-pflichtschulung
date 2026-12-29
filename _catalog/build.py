"""Generate the Udemy catalog and its topic pages for GitHub Pages."""

import argparse
import json
import re
from collections import Counter
from datetime import date
from functools import cache
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile, ZipInfo

import lernmaterial as material
import lernpfade
import rechenwerkstatt
import prueflabor
from werkzeugquellen import enhance
from lernangebote import BROWSER_TOOLS, extra_practice, render_browser_tools
from belegabgleich import BELEG_TOOL, COURSE as BELEG_COURSE, render_beleg_tool
from covers import source_course_id
from excel_package import CSV_FILES, PACKAGE, POWER_QUERY, XLOOKUP, make_downloads, split_csv
from practice_checks import csv_rows

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://ki-pflichtschulung.online"
UDEMY = "https://www.udemy.com/course/"
UDEMY_RATING_SOURCE = "https://www.udemy.com/user/dominik-schuller-5/#all-courses-heading"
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
CSV_COURSE = "daten-mit-chatgpt-prufen-von-der-csv-zum-monatsbericht"
COMPARISON = "/kurse/vergleichen/"
NEW_COURSES = "/kurse/neu/"
COURSE_FEED = "/kurse.atom"
CATALOG_PAGE_SIZE = 24
CATALOG_INDEX = "/kurse/suchindex.json"
COMPARISON_INDEX = "/kurse/vergleichsdaten.json"
SITE_STRUCTURE_UPDATED = "2026-12-02"
INSTRUCTOR_UPDATED = "2026-12-13"
COURSE_PRESENTATION_UPDATED = "2026-12-05"
TOPIC_PRESENTATION_UPDATED = "2026-12-13"
COURSE_LINKS_UPDATED = "2026-12-13"
AREA_PRESENTATION_UPDATED = "2026-12-09"
VIDEO_SITEMAP_PATH = "/sitemap-videos.xml"
LEARNING = "/lernwege/"
HELP = "/hilfe/"
OFFER_DETAILS_UPDATED = "2026-12-09"
PRACTICE = "/praxis/"
EXCEL_PRACTICE = "excel-listen-fuehrende-nullen-abgleichen"
EXCEL_PRACTICE_PATH = PRACTICE + EXCEL_PRACTICE + "/"
EXCEL_COURSE = "mit-chatgpt-zwei-datenlisten-abgleichen"
CSV_TOOL = "/werkzeuge/csv-abgleich/"
COMPETENCE_PLAN = "/artikel/ki-kompetenzplan/"
COMPETENCE_DOCUMENT = "/assets/uebungen/KI-Kompetenzplan-Vorlage-und-Beispiel.docx"
MATERIALS = "/unterrichtsmaterial/"
MATERIAL_DOWNLOAD = "/assets/uebungen/KI-Unterrichtsmaterial.zip"
MATERIAL_UPDATED = "2026-12-03"
MATERIAL_ITEMS = (
    ("excel", "Zwei Excel-Listen abgleichen",
     "Führende Nullen erhalten, Mehrfachtreffer erkennen und die fehlenden Positionen in beiden Listen prüfen.",
     PRACTICE + EXCEL_PRACTICE + "/#import-test",
     ("Excel-Listenabgleich.xlsx", "excel-schluesselvergleich.csv")),
    ("quellen", "KI-Antworten an Quellen prüfen",
     "In etwa 15 Minuten erst einen Termin belegen und dann prüfen, warum eine neue Nachricht nur den Raum ändert.",
     "/artikel/notebooklm-quellen-pruefen/#ausgangsdaten", ("notebooklm-lehruebung.txt",)),
    ("python", "Einen Python-CSV-Import abnehmen",
     "Mit vier Sollwerten prüfen, ob Anzahl, Komma im Text, Null und leere Zelle korrekt übernommen werden.",
     "/praxis/ki-generierten-python-csv-import-pruefen/#loesung",
     ("python-csv-abnahme.csv", "python-csv-abnahme-arbeitsblatt.txt")),
    ("ki-kompetenz", "Eine KI-Übung im Kundenservice dokumentieren",
     "In einer ausgefüllten Word-Vorlage nachvollziehen, wie Lernziel, Beobachtung und nächste Gegenprobe zusammenpassen.",
     "/artikel/ki-schulungsnachweis/#vorlage", ("KI-Schulungsnachweis-Vorlage-und-Muster.docx",)),
)
MATERIAL_USAGE = (
    "Das Quellen-Arbeitsblatt und seine fiktiven Texte dürfen für Unterricht und Weiterbildung kostenlos kopiert, "
    "bearbeitet und mit Nennung von KI-Pflichtschulung und der Originalseite weitergegeben werden. "
    "Die übrigen Materialien stehen kostenlos zum Ausprobieren bereit. Verwende zum Weitergeben ihre öffentlichen Links."
)
GLOSSARY = "/pruefbegriffe/"
EDITORIAL = "/redaktion/"
# Only advance the pages whose content changed. Package and publication dates are independent.
RESOURCE_UPDATED = {
    # UTC-Veröffentlichung der Einstiegsaufgaben, Katalogauswahl und Lernpfade.
    "/": "2026-12-16",  # Freie Fallauswahl im KI-Check und überarbeitete Excel-Aufgabe.
    "/kurse/": "2026-12-15",
    LEARNING: "2026-12-15",
    material.STUDY: "2026-12-14",
    material.TOOLS: "2026-12-14",
    material.PATH: "2026-12-14",
    material.PHYSICS: "2026-12-14",
    rechenwerkstatt.PATH: "2026-12-14",
    prueflabor.PATH: "2026-12-14",
    "/werkzeuge/n8n-wiederanlauf/": "2026-12-14",
    "/werkzeuge/projektuebergabe/": "2026-12-14",
    CSV_TOOL: "2026-12-14",
    BELEG_TOOL: "2026-12-14",
    GLOSSARY: "2026-12-14",
    EDITORIAL: "2026-12-14",
    MATERIALS: "2026-12-14",
    PRACTICE: "2026-12-16",
    "/artikel/": "2026-12-16",
}
PRACTICE_FEED = "/praxis.xml"
PRACTICE_PUBLISHED = "2026-12-03"
TRAINING_UPDATED = "2026-12-16"
LEARNING_UPDATED = "2026-12-03"
WATCH_UPDATED = "2026-12-03"
YOUTUBE_CHANNEL = "https://www.youtube.com/@KI-Pflichtschulung"
TOOLS = {"chatgpt": "ChatGPT", "gemini-notebook": "Gemini Notebook (NotebookLM)",
         "codex": "OpenAI Codex", "ollama": "Ollama", "andere": "Weitere Themen und Werkzeuge"}
LEVELS = {"einstieg": "Einstieg", "praxis": "Praxis mit Vorkenntnissen"}
DEFAULT_SAMPLE_ACCESS = "Aufgabe und Musterlösung im Browser lesbar."
SETUPS = {
    "browser": "Übung im Browser möglich",
    "dateien": "Mit Arbeitsdateien oder Office-Programm",
    "lokal": "Lokale Einrichtung für Teile der Übung",
    "geraet": "Am eigenen Gerät",
}
LOCAL_SETUP = {
    "ollama-im-buro-dokumente-lokal-prufen-und-belegen", "softwaretests-mit-codex-vom-fehler-zum-regressionstest",
    "openai-codex-python-praxisprojekt-von-null-bis-release", "rag-zum-nachbauen-mit-einem-lokalen-handbuch",
    "mit-codex-sql-abfragen-an-einer-sqlite-datenbank-prufen", "einen-lokalen-mcp-server-mit-openai-codex-verbinden",
    "ein-bestehendes-python-projekt-mit-codex-ubernehmen", "json-ausgaben-mit-chatgpt-erzeugen-und-prufen",
    "mit-agents-dateien-verlassliche-codex-auftrage-bauen", "mit-openai-codex-ein-gepruftes-webformular-bauen",
    "mit-codex-und-git-ki-anderungen-prufen-und-zurucknehmen", "codex-furs-buro-dateien-prufen-und-auftragsmappen-erstellen",
    "lokale-ki-mit-ollama-modelle-fair-vergleichen", "mcp-werkzeuge-mit-codex-und-vertragstests-prufen",
    "mit-codex-eine-web-app-mehrsprachig-machen", "mit-codex-eine-api-dokumentation-bauen-und-testen",
    "mit-codex-eine-browser-app-offline-bereitstellen", "mit-codex-pdf-berichte-aus-tabellen-bauen-und-prufen",
}
BROWSER_SETUP = {
    "eu-ai-act-ki-schulung-pflichtwissen-praxis", "chatgpt-fur-einsteiger-10-alltagsaufgaben-mit-mitmachheft",
    "chatgpt-projekte-fur-einsteiger-wissensprojekte-bauen", "notebooklm-fur-einsteiger-quellen-prufen-und-auswerten",
    "widerspruchliche-dokumente-mit-chatgpt-am-original-prufen", "ki-agenten-im-buro-mit-freigabepunkten-steuern",
    "neuronale-netze-verstehen-und-im-browser-trainieren", "ki-fur-customer-success-abwanderung-fruh-erkennen",
    "mit-chatgpt-lieferantenangebote-vergleichbar-machen",
    "gemini-notebook-forschungsstand-mit-quellen-prufen", "ki-kompetenz-im-job-ausgaben-und-datennutzung-prufen",
    "ki-agenten-im-schichtbetrieb-ruckstande-und-ubergaben", "personalplanung-mit-ki-skills-und-lernbudget-prufen",
    "ki-im-finanzteam-plan-ist-forecast-und-anomalien", "ki-im-personalwesen-kompetenzen-und-feedback-prufen",
}
NAV = (("Kurse", "/kurse/"), ("Themen", "/themen/"), ("Wissen", "/artikel/"), ("Dozent", "/dozent/"))
LEGACY_ROUTES = {
    "404.html": "/404.html",
    "ai-act-fristen/index.html": "/ai-act-fristen/",
    "anfrage/index.html": "/anfrage/",
    "artikel/ai-act-risikoklassen/index.html": "/artikel/ai-act-risikoklassen/",
    "artikel/ist-ki-schulung-pflicht/index.html": "/artikel/ist-ki-schulung-pflicht/",
    "artikel/ki-schulungsnachweis/index.html": "/artikel/ki-schulungsnachweis/",
    "artikel/kundendaten-in-chatgpt/index.html": "/artikel/kundendaten-in-chatgpt/",
    "artikel/verbotene-ki-praktiken/index.html": "/artikel/verbotene-ki-praktiken/",
    "datenschutz.html": "/datenschutz.html",
    "impressum.html": "/impressum.html",
    "selbsttest/index.html": "/selbsttest/",
}
HEADER_START = "<!-- Navigation Kopf Start -->"
HEADER_END = "<!-- Navigation Kopf Ende -->"
FOOTER_START = "<!-- Navigation Fuß Start -->"
FOOTER_END = "<!-- Navigation Fuß Ende -->"
MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember")
TOPIC_PREVIEWS = {
    "chatgpt": "/assets/notebooklm-quellen-reihenfolge.png",
    "entwicklung": "/assets/codex-python-pruefbericht.jpg",
    "daten": "/assets/datenkompetenz-vergleich.png",
    "teams": "/assets/ki-pilot-auswertung.png",
    "compliance": "/artikel/ist-ki-schulung-pflicht/video-vorschau.jpg",
}
SHARE_IMAGES = {
    "/": "start",
    "/kurse/": "kurssuche",
    "/artikel/": "wissen",
    CSV_TOOL: "csv",
    MATERIALS: "unterricht",
    COMPARISON: "vergleich",
    LEARNING: "lernwege",
    COMPETENCE_PLAN: "kompetenzplan",
}
PRACTICE_TERMS = {
    "schluessel": ("Schlüssel", "Ein Feld oder eine Feldkombination, mit der Einträge eindeutig zugeordnet werden.",
                   "Die Artikelnummer 0042 bleibt als Text ein anderer Schlüssel als 42, wenn die Stammdaten beide Nummern unterscheiden."),
    "dubletten": ("Dublette", "Ein Eintrag, der nach einer festgelegten Vergleichsregel mehrfach vorkommt.",
                  "Zwei Lieferzeilen für 7A sind ein Mehrfachtreffer. Erst der Abgleich mit der Quelle zeigt, ob eine Zeile doppelt ist oder beide dazugehören."),
    "soll-ergebnis": ("Soll-Ergebnis", "Der vor der Prüfung festgelegte Wert oder Zustand, den eine Eingabe oder Aktion ergeben soll.",
                      "Ein CSV-Import mit drei Nutzdatenzeilen soll drei Datensätze liefern. Der Feldinhalt wird in einem eigenen Prüfpunkt kontrolliert."),
    "fundstelle": ("Fundstelle", "Eine genaue Stelle in der Originalquelle, an der sich eine einzelne Aussage überprüfen lässt.",
                   "Der Änderungsvermerk B2 belegt 15:30 Uhr. Ohne den konkreten Wortlaut lässt sich die Uhrzeit nicht verlässlich prüfen."),
    "gegenprobe": ("Gegenprobe", "Eine gezielt geänderte Eingabe oder Annahme mit einem begründeten anderen Soll-Ergebnis.",
                   "Wird der Dezemberbeleg absichtlich mitgezählt, steigt die Summe im Übungsbericht von 260,00 auf 275,00 Euro."),
    "offener-pruefpunkt": ("Offener Prüfpunkt", "Eine Information oder Entscheidung, für die der aktuelle Stand noch keinen belastbaren Nachweis enthält.",
                          "Eine geplante Buchung ohne Betrag bleibt offen. Der fehlende Betrag wird nicht als Null eingetragen."),
}


def read_json(name):
    return json.loads((ROOT / "_catalog" / name).read_text(encoding="utf-8"))


def course_path(course):
    return f"/kurse/{course['slug']}/"


def topic_path(topic):
    return f"/themen/{topic['slug']}/"


def practice_path(case):
    return PRACTICE + case["slug"] + "/"


def practice_links(cases, heading):
    if not cases:
        return ""
    links = as_list(
        [f'<a href="{practice_path(case)}">{escape(case["short"])}</a>' for case in cases],
        css="text-links",
    )
    return f"<div><h3>{escape(heading)}</h3>{links}</div>"


def visible_date(value, include_year=False):
    day = date.fromisoformat(value)
    year = f" {day.year}" if include_year else ""
    return f'<time datetime="{day.isoformat()}">{day.day}. {MONTHS[day.month - 1]}{year}</time>'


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
    anchors = [item["anchor"] for item in detail["outline"]]
    legacy_anchors = [item["legacyAnchor"] for item in detail["outline"] if "legacyAnchor" in item]
    if (len(set(anchors + legacy_anchors)) != len(anchors + legacy_anchors)
        or not all(re.fullmatch(r"kursabschnitt-[a-z][a-z0-9]*(?:-[a-z0-9]+)*", anchor) for anchor in anchors)
        or not all(re.fullmatch(r"kursabschnitt-[1-9][0-9]*", anchor) for anchor in legacy_anchors)):
        raise ValueError(f"Ungültige Kapitelanker: {slug}")
    required = [
        practice["title"], practice["brief"], practice["result"], *practice["steps"],
        *(value for item in detail["outline"] for value in (item["title"], item["copy"])),
        *(value for item in detail["faq"] for value in (item["question"], item["answer"])),
    ]
    if any(not text.strip() for text in required):
        raise ValueError(f"Leerer Kursabschnitt: {slug}")
    extension = practice.get("extension", {})
    if not all(extension.get(key, "").strip() for key in ("task", "check")):
        raise ValueError(f"Gegenprobe oder Soll-Ergebnis fehlt: {slug}")
    for field in ("durationMinutes", "lessonCount"):
        if field in detail and (type(detail[field]) is not int or detail[field] <= 0):
            raise ValueError(f"Ungültige Kursangabe {field}: {slug}")


def course_lesson_example(slug, practice, existing):
    if existing is None:
        existing = {
            "title": practice["title"], "intro": practice["brief"],
            "input": practice.get("input"), "steps": practice["steps"], "result": practice["result"],
            "counterexample": practice["extension"]["check"], "heroResult": practice["result"],
            "download": practice.get("download"),
            "basedOnPractice": True,
        }
    fields = ("title", "intro", "input", "result", "counterexample", "heroResult")
    steps = existing.get("steps", [])
    if (not all(isinstance(existing.get(key), str) and existing[key].strip() for key in fields)
            or not isinstance(steps, list) or len(steps) < 2
            or not all(isinstance(step, str) and step.strip() for step in steps)):
        raise ValueError(f"Arbeitsprobe mit Ausgangsdaten, Aufgabe, Musterlösung und Gegenprobe fehlt: {slug}")
    return existing


def read_catalog():
    topics = read_json("topics.json")
    details = read_json("course-details.json")
    media = read_json("media.json")
    result_figures = read_json("result-figures.json")
    covers = read_json("course-covers.json")
    ratings = read_json("udemy-ratings.json")
    courses = read_json("courses.json")
    classification = read_json("classification.json")
    videos = read_json("videos.json")
    lesson_examples = read_json("lesson-examples.json")
    practice_chapters = read_json("exercise-chapters.json")["course"]
    for key in ("id", "slug", "referralCode"):
        if len({course[key] for course in courses}) != len(courses):
            raise ValueError(f"Doppelte Kursdaten für {key}")
    slugs = {course["slug"] for course in courses}
    if set(covers) != slugs:
        raise ValueError(f"Kurscover stimmen nicht mit dem Katalog überein. Fehlend: {', '.join(sorted(slugs - covers.keys()))}")
    if set(details) != slugs or not (set(media["courses"]) | set(videos) | set(classification) | set(lesson_examples) | set(ratings)) <= slugs:
        raise ValueError("Kursdaten, Details und Medien stimmen nicht überein")
    if set(result_figures) != {slug for slug, image in media["courses"].items() if image.get("practiceResult")}:
        raise ValueError("Ergebnisbilder stimmen nicht mit ihren Vorlagen überein")
    for picture in [media["portrait"], media["portrait"]["startseite"], *media["courses"].values()]:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.(jpg|webp|png)", picture["file"]):
            raise ValueError(f"Ungültiger Bilddateiname: {picture['file']}")
        if not (ROOT / "assets" / picture["file"]).is_file() or min(picture["width"], picture["height"]) <= 0:
            raise ValueError(f"Bilddatei oder Bildgröße fehlt: {picture['file']}")
    for course in courses:
        slug = course["slug"]
        if not re.fullmatch(r"[1-9][0-9]*", str(course["id"])):
            raise ValueError(f"Ungültige Udemy-Kurs-ID: {slug}")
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
        course["result_figure"] = result_figures.get(slug)
        rating = ratings.get(slug)
        if rating:
            score, count = rating["ratingTenths"], rating["count"]
            if (rating["udemyId"] != int(course["id"]) or rating["source"] != UDEMY_RATING_SOURCE
                    or type(score) is not int or not 1 <= score <= 50
                    or type(count) is not int or count < 1):
                raise ValueError(f"Bewertung stimmt nicht mit dem Udemy-Kurs überein: {slug}")
            date.fromisoformat(rating["checkedOn"])
        course["rating"] = rating
        cover = covers[slug]
        if (source_course_id(cover["source"]) != int(course["id"]) or cover["file"] != slug + ".jpg"
                or cover["small"] != slug + "-360.jpg" or (cover["width"], cover["height"]) not in {(750, 422), (480, 270)}
                or cover["smallWidth"] != 360
                or not all((ROOT / "assets/kurscover" / cover[key]).is_file() for key in ("file", "small"))):
            raise ValueError(f"Öffentliches Udemy-Kurscover oder Bilddatei stimmt nicht: {slug}")
        course["cover"] = {**cover, "file": "kurscover/" + cover["file"], "small": "kurscover/" + cover["small"],
                           "alt": f'Udemy-Titelbild zum Kurs {course["title"]}'}
        course["video"] = videos.get(slug)
        course["lesson_example"] = course_lesson_example(slug, details[slug]["practice"], lesson_examples.get(slug))
        course["practice_chapter"] = practice_chapters.get(slug)
        flags = classification.get(slug, {})
        course["level"] = flags.get("level", "einstieg")
        course["tools"] = flags.get("tools") or detect_tools(course)
        if course["level"] not in LEVELS or not set(course["tools"]) <= TOOLS.keys():
            raise ValueError(f"Ungültige Einstufung für {slug}")
        course["setup"] = flags.get("setup", "lokal" if slug in LOCAL_SETUP else "browser" if slug in BROWSER_SETUP else "")
        if course["setup"] and course["setup"] not in SETUPS:
            raise ValueError(f"Unbekannte Übungsumgebung: {slug}")
    if not set(FEATURED) <= slugs:
        raise ValueError("Empfohlener Kurs fehlt")
    return courses, topics, media["portrait"]


def detect_tools(course):
    text = " ".join((course["slug"], course["title"])).lower()
    markers = {"chatgpt": ("chatgpt",), "gemini-notebook": ("notebooklm", "gemini-notebook"),
               "codex": ("codex",), "ollama": ("ollama",)}
    return [tool for tool, keywords in markers.items() if any(word in text for word in keywords)] or ["andere"]


def logo():
    return (
        '<a class="brand" href="/" aria-label="KI-Pflichtschulung, Startseite">'
        '<img src="/favicon.svg" width="32" height="32" alt=""><span>KI-<strong>Pflichtschulung</strong></span></a>'
    )


def navigation_links(path):
    section = path
    if path.startswith("/vorschauen/"):
        section = "/kurse/"
    elif path.startswith(("/videos/", PRACTICE, LEARNING, material.TOOLS, "/studien/", MATERIALS)) or path in BROWSER_TOOLS or path in (GLOSSARY, EDITORIAL, CSV_TOOL, BELEG_TOOL, MATERIALS):
        section = "/artikel/"
    elif path in ("/ai-act-fristen/", "/selbsttest/"):
        section = "/artikel/"
    links = []
    for label, url in NAV:
        current = ""
        if path == url:
            current = ' aria-current="page"'
        elif section.startswith(url):
            current = ' aria-current="location"'
        links.append(f'<a href="{url}"{current}>{label}</a>')
    return "".join(links)


def site_header(path):
    show_bookmarks = path in ("/", "/kurse/") or (
        re.fullmatch(r"/kurse/[a-z0-9-]+/", path) and path not in (NEW_COURSES, COMPARISON)
    )
    saved = ('<a data-saved-link href="/kurse/#merkliste" hidden>Merkliste</a>' if show_bookmarks else "")
    return f"""  <a class="skip" href="#inhalt">Zum Inhalt springen</a>
  <header class="site-header">
    <div class="wrap header-inner">
      {logo()}
      <nav aria-label="Hauptnavigation">{navigation_links(path)}</nav>
      {saved}<a class="find-course" href="/kurse/#kurswahl" data-journey="finder_open">Kurs finden<span aria-hidden="true">↗</span></a>
    </div>
  </header>"""


def site_footer():
    return f"""  <footer class="site-footer">
    <div class="wrap footer-inner">
      {logo()}
      <nav aria-label="Fußnavigation">
        {navigation_links("")}
        <a href="{LEARNING}">Lernwege</a><a href="{PRACTICE}">Praxisfälle</a><a href="/vorschauen/">Videos</a><a href="{HELP}">Hilfe</a>
        <a href="/impressum.html">Impressum</a><a href="/datenschutz.html">Datenschutz</a>
        <button type="button" data-analytics-settings hidden>Statistik-Einstellungen</button>
      </nav>
    </div>
  </footer>"""


@cache
def versioned_asset(path):
    digest = sha256((ROOT / path.lstrip("/")).read_bytes()).hexdigest()[:10]
    return f"{path}?v={digest}"

def versioned_generated_asset(path, contents):
    digest = sha256(contents.encode("utf-8")).hexdigest()[:10]
    return f"{path}?v={digest}"


def search_title(title):
    """Keep the task intact. Omit the site suffix if it would exceed Bing’s advisory."""
    branded = f"{title} | {BRAND}"
    return branded if len(branded) < 70 else title


def lernfigur(motif):
    return (f'<span class="orbit" aria-hidden="true"><canvas class="lernfigur" '
            f'data-figur="{escape(motif)}"></canvas></span>')


@cache
def training_script(section):
    """Build one self-contained local deck per section. No network call on answer."""
    practice = section == "praxis"
    questions = read_json("fallproben.json" if practice else "ratgeberproben.json")
    for slug, tasks in questions.items():
        if len(tasks) != (2 if practice else 1):
            raise ValueError(f"Aufgabenzahl prüfen bei {slug}")
        for task in tasks:
            choices = task["choices"]
            if (not all(task[k].strip() for k in ("title", "evidence", "question"))
                    or type(task["correct"]) is not int or not 0 <= task["correct"] < 3
                    or len(choices) != 3 or len({c["label"] for c in choices}) != 3
                    or any(not c["feedback"].strip() or not c["label"].strip() for c in choices)):
                raise ValueError(f"Ungültige Antworten bei {slug}")
    engine = (ROOT / "_catalog/kurztest.js").read_text(encoding="utf-8")
    data = json.dumps(questions, ensure_ascii=False, separators=(",", ":"))
    return engine.replace("/* FRAGEN */ {}", data)


def training_tag(section):
    url = versioned_generated_asset(f"/assets/{section}fragen.js", training_script(section))
    return f'  <script src="{url}" defer></script>\n'


def page(title, description, path, body, data, *, script="", styles=(), image="", image_alt="", article_dates=None, feed=False,
         local_tool=False):
    canonical = ORIGIN + path
    share_image = SHARE_IMAGES.get(path)
    if not image and share_image:
        image = f"/assets/teilung/{share_image}.jpg"
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": data},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    scripts = (script,) if isinstance(script, str) else script
    if 'class="lernfigur"' in body:
        scripts = (*scripts, "/assets/lernfigur.js", "/assets/lernlicht.js")
    script_tag = "".join(f'  <script src="{versioned_asset(src)}" defer></script>\n' for src in scripts if src)
    if "/assets/kurskomfort.js" in scripts:
        styles = (*styles, "/assets/kurskomfort.css")
    if path.startswith("/kurse/"):
        styles = (*styles, "/assets/innenwelt.css")
    elif path == "/" or path.startswith(("/artikel/", "/praxis/", "/themen/", "/dozent/")):
        styles = (*styles, "/assets/lesebereich.css")
    if 'class="page-hero' in body and not local_tool:
        styles = (*styles, "/assets/lernlicht.css")
    if path.startswith(("/artikel/", "/praxis/", "/lernwege/")):
        styles = (*styles, "/assets/lernraum.css")
    if path in ("/artikel/", "/praxis/"):
        script_tag += f'  <script src="{versioned_asset("/assets/wegweiser.js")}" defer></script>\n'
    if 'id="selbst-pruefen"' in body or path == PRACTICE:
        script_tag += training_tag(path.split("/")[1])
    if 'id="mitmachbeispiel"' in body or 'id="praxisbeispiel"' in body:
        styles = (*styles, "/assets/schrittplan.css")
        script_tag += f'  <script src="{versioned_asset("/assets/schrittplan.js")}" defer></script>\n'
    style_tags = "".join(f'  <link rel="stylesheet" href="{versioned_asset(src)}">\n' for src in styles)
    analytics = "" if local_tool else analytics_tags()
    local_policy = (
        '  <meta http-equiv="Content-Security-Policy" content="default-src \'self\'; connect-src \'none\'; '
        'object-src \'none\'; form-action \'none\'; base-uri \'none\'">\n' if local_tool else ""
    )
    kind = "article" if article_dates else "website"
    articles = ""
    if article_dates:
        published, updated = article_dates
        articles = (f'  <meta property="article:published_time" content="{published}">\n'
                    f'  <meta property="article:modified_time" content="{updated}">\n')
    discovery = (f'  <link rel="alternate" type="application/atom+xml" title="Neue Praxisfälle" href="{PRACTICE_FEED}">\n'
                 if feed else "")
    if path in ("/", "/kurse/", NEW_COURSES):
        discovery += f'  <link rel="alternate" type="application/atom+xml" title="Neue KI-Kurse" href="{COURSE_FEED}">\n'
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
{local_policy}  <title>{escape(search_title(title))}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <meta name="theme-color" content="#0d0c0c">
  <meta property="og:type" content="{kind}">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{ORIGIN}{image or '/og-bild.jpg'}">
  <meta property="og:image:alt" content="{escape(image_alt or title)}">
  <meta property="og:site_name" content="{BRAND}">
  <meta property="og:locale" content="de_DE">
  <meta name="twitter:card" content="summary_large_image">
{articles}{discovery}  <link rel="preload" href="/assets/instrument-serif.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{versioned_asset('/kurse/katalog.css')}">
  <link rel="stylesheet" href="{versioned_asset('/assets/navigation.css')}">
{style_tags}  <script type="application/ld+json">{schema}</script>
{analytics}{script_tag}</head>
<body>
{site_header(path)}
  <main id="inhalt">
{body}
  </main>
{site_footer()}
</body>
</html>
"""


def analytics_tags():
    measurement_id = read_json("analytics.json")["measurementId"]
    if not measurement_id:
        return ""
    if not re.fullmatch(r"G-[A-Z0-9]+", measurement_id):
        raise ValueError("Ungültige Analytics-Mess-ID")
    return (f'  <link rel="stylesheet" href="{versioned_asset("/assets/analytics.css")}">\n'
            f'  <script src="{versioned_asset("/assets/analytics.js")}" data-measurement-id="{measurement_id}" defer></script>\n')


def crumb_data(crumbs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": label, "item": ORIGIN + url}
            for position, (label, url) in enumerate(crumbs, 1)
        ],
    }


def breadcrumb(ancestors, title, *, current_class=""):
    links = [f'<a href="{path}">{escape(label)}</a>' for label, path in ancestors]
    styling = f' class="{escape(current_class)}"' if current_class else ""
    links.append(f'<span aria-current="page"{styling}>{escape(title)}</span>')
    return f'<nav class="crumbs" aria-label="Seitenpfad">{as_list(links, "ol")}</nav>'


def collection_page(path, title, description, links):
    return {
        "@type": "CollectionPage", "@id": ORIGIN + path, "url": ORIGIN + path,
        "name": title, "description": description, "inLanguage": "de", "isPartOf": {"@id": SITE},
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i, "url": ORIGIN + href, "name": label}
            for i, (href, label) in enumerate(links, 1)
        ]},
    }


def item_list(courses):
    return {
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "url": ORIGIN + course_path(course)}
            for position, course in enumerate(courses, 1)
        ],
    }


def picture(media, *, priority=False, sizes=None):
    loading = 'fetchpriority="high"' if priority else 'loading="lazy" decoding="async"'
    small = media.get("small")
    responsive = ""
    if small:
        tiny = f'/assets/{media["tiny"]} {media["tinyWidth"]}w, ' if "tiny" in media else ""
        responsive = (
            f' srcset="{tiny}/assets/{small} {media.get("smallWidth", 480)}w, /assets/{media["file"]} {media["width"]}w"'
            f' sizes="{sizes or ("(max-width: 700px) 90vw, " + ("340px" if priority else "650px"))}"'
        )
    return (
        f'<img src="/assets/{media["file"]}" width="{media["width"]}" height="{media["height"]}"{responsive} '
        f'alt="{escape(media["alt"])}" {loading}>'
    )


def duration_text(minutes):
    hours, leftover = divmod(minutes, 60)
    if not hours:
        return f"{leftover} Min."
    return f"{hours} Std. {leftover} Min." if leftover else f"{hours} Std."


def card_data(course, topics):
    topic_key = course["topic"]
    topic = topics[topic_key]
    detail = course["detail"]
    duration = detail.get("durationMinutes")
    path = course_path(course)
    tools = course["tools"]
    practice_title = detail["practice"]["title"]
    outcome = course.get("catalog_outcome", practice_title)
    practice_titles = " ".join(dict.fromkeys((practice_title, outcome)))
    search_text = " ".join((detail["seoTitle"], practice_titles, course["audience"],
                            course.get("task_search", ""), course.get("query_search", ""), *course["goals"],
                            *(TOOLS[tool] for tool in tools)))
    access = " ".join(label for label, pattern in (
        ("google", r"Google-Konto"), ("chatgpt", r"ChatGPT-Konto|Zugang zu ChatGPT|Zugang zu .*ChatGPT"),
    ) if any(re.search(pattern, line, re.I) for line in detail["requirements"]))
    row = {
        "course": course["slug"], "topic": topic_key, "topicLabel": topic["label"], "topicHref": topic_path(topic),
        "tools": " ".join(tools), "level": course["level"], "levelLabel": LEVELS[course["level"]],
        "search": search_text, "intent": course.get("query_search", ""), "access": access,
        "minutes": duration or "", "duration": duration_text(duration) + " Video" if duration else "",
        "listed": course.get("listedOn", ""), "setup": course["setup"], "tasks": " ".join(course.get("task_keys", ())),
        "path": path, "title": course["title"], "description": course["description"], "outcome": outcome,
    }
    if "catalog_practice" in course:
        row["practiceHref"] = course["catalog_practice"]
        row["sampleAccess"] = course["sample_access"]
    return row


def card(course, topics, heading="h2", *, compare=False):
    row = card_data(course, topics)
    duration_label = f'<span>{row["duration"]}</span>' if row["duration"] else ""
    compare_control = ('<button type="button" class="reset-button compare-toggle" data-compare-toggle '
                       f'aria-label="Zum Vergleich auswählen: {escape(course["title"])}" aria-pressed="false" hidden>Vergleichen</button>') if compare else ""
    practice = (
        f'<p><a class="action-link" data-catalog-practice="{row["course"]}" href="{escape(row["practiceHref"])}" '
        f'aria-label="Arbeitsprobe starten: {escape(row["title"])}">Arbeitsprobe starten</a></p>'
        f'<small data-sample-access>{escape(row["sampleAccess"])}</small>'
        if "practiceHref" in row else ""
    )
    keys = ("topic", "tools", "level", "search", "intent", "access", "minutes", "listed", "setup", "course", "tasks")
    attrs = "".join(f' data-{key}="{escape(str(row[key]))}"' for key in keys)
    cover = (f'<img class="card-cover" width="360" height="203" alt="" loading="lazy" '
             f'src="/assets/{escape(course["cover"]["small"])}">' if compare else "")
    return f"""        <li class="course-card"{attrs}>
          {cover}<div class="card-content">
            <div class="card-meta"><a class="topic-label {row["topic"]}" href="{row["topicHref"]}">{escape(row["topicLabel"])}</a>{duration_label}<span>{row["levelLabel"]}</span></div>
            <{heading}><a href="{row["path"]}">{escape(row["title"])}</a></{heading}>
            <p>{escape(row["description"])}</p>
            <p class="card-outcome"><strong>Praxisaufgabe.</strong> {escape(row["outcome"])}</p>{practice}
            {compare_control}
            {'<button type="button" class="reset-button" data-bookmark aria-pressed="false" hidden>Merken</button>' if compare else ''}
          </div>
        </li>"""


def cards(courses, topics, *, child_heading="h2", compare=False):
    return '\n'.join(card(course, topics, child_heading, compare=compare) for course in courses)


def theme_items(topics, courses, *, icons=False, interactive=False):
    counts = Counter(course["topic"] for course in courses)
    motif = ' data-motiv="{key}"' if interactive else ""
    marker = ('<span class="topic-label theme-icon {key}" aria-hidden="true"' + motif + '></span>' if icons
              else '<span class="theme-line {key}"></span>')
    return "".join(
        f'''<li class="theme-card"><a href="{topic_path(topic)}">
          {marker.format(key=key)}
          <h3>{escape(topic["label"])}</h3>
          <p>{escape(topic["short"])}</p>
          <span class="theme-count">{counts[key]} {'Kurs' if counts[key] == 1 else 'Kurse'}</span>
        </a></li>'''
        for key, topic in topics.items()
    )


def course_list(courses, *, show_date=False):
    return as_list(
        [
            f'<a href="{course_path(course)}">{escape(course["title"])}</a>'
            + (f' <span class="listed-on">Seit {visible_date(course["listedOn"])} im Katalog</span>' if show_date else "")
            for course in courses
        ],
        css="text-links",
    )


def faq_block(faq):
    return "\n".join(
        f'<details><summary>{escape(item["question"])}</summary><p>{escape(item["answer"])}</p></details>'
        for item in faq
    )


def instructor_data(portrait):
    return {
        "@type": "Person", "@id": PERSON, "name": INSTRUCTOR, "url": ORIGIN + "/dozent/",
        "image": ORIGIN + "/assets/" + portrait["file"], "sameAs": [PROFILE],
        "knowsAbout": ["KI-Kompetenz", "ChatGPT", "NotebookLM", "OpenAI Codex"],
    }


def home_example():
    rows = csv_rows(ROOT / "assets" / "uebungen", "excel-schluesselvergleich.csv")
    example = [row for row in rows if row["liste"] == "bestand" and row["artikelnummer"] in ("0042", "42")]
    if [row["artikelnummer"] for row in example] != ["0042", "42"]:
        raise ValueError("Daten der Einstiegsaufgabe stimmen nicht mit der Excel-Übung überein")
    cells = "".join(
        f'<tr><td><code>{escape(row["artikelnummer"])}</code></td><td>{escape(row["bezeichnung"])}</td>'
        f'<td><code>{int(row["artikelnummer"])}</code></td></tr>' for row in example
    )
    return f"""<section class="sample-sheet" id="excel-demo" aria-labelledby="probe-frage">
          <p class="sheet-label">Excel · Testdaten</p>
          <h2 id="probe-frage">Fällt dir der Fehler auf?</h2>
          <p>Die KI meldet eine doppelte Artikelnummer. Vergleiche die Originale mit dem Ergebnis des Imports.</p>
          <table><caption class="sr-only">Artikelnummern vor und nach dem Import</caption>
            <thead><tr><th scope="col">Original</th><th scope="col">Artikel</th><th scope="col">Import</th></tr></thead>
            <tbody>{cells}</tbody></table>
          <div data-mini hidden>
            <p id="importfrage">Wie würdest du die Artikelnummern importieren?</p>
            <div role="group" aria-labelledby="importfrage">
              <button type="button" data-import-choice="zahl" aria-pressed="false">Als Zahl</button>
              <button type="button" data-import-choice="text" aria-pressed="false">Als Text</button>
            </div>
            <p class="mini-feedback" role="status"></p>
          </div>
          <details><summary>Fehler aufdecken</summary>
            <p>Die kurzen und langen Schrauben haben verschiedene Nummern. Beim Import als Zahl verliert 0042 die Nullen. Importiere die Spalte als Text und vergleiche erst dann die Mengen.</p>
          </details>
          <a class="sheet-action" href="{EXCEL_PRACTICE_PATH}#import-test" data-journey="resource_open"
             data-journey-course="{EXCEL_COURSE}">Import selbst testen <span aria-hidden="true">→</span></a>
        </section>"""


QUICK_INDEX = "/kurse/direktsuche.json"


def home_challenge():
    """Drei kurze Übungsfragen aus den öffentlichen Arbeitsblättern, ohne Konten oder Punktespeicher."""
    cases = (
        ("menge", "11 bestellt. 11 geliefert.", "Die Lieferung stimmt.", False,
         """<table aria-label="Lieferung"><thead><tr><th>Ordner</th><th>Bestellt</th><th>Geliefert</th></tr></thead>
            <tbody><tr><th scope="row">Rot</th><td>6</td><td>5</td></tr>
            <tr><th scope="row">Blau</th><td>5</td><td>6</td></tr></tbody></table>""",
         "Ein roter Ordner fehlt, ein blauer ist zu viel. Die Summe verdeckt beide Fehler.", ("Rot  −1", "Blau  +1")),
        ("beschluss", "Steht der Termin fest?", "Der Start ist noch offen.", True,
         "<ul><li>Tom schlägt den 7. Juni als Start vor.</li><li>Das Team will am 5. Juni entscheiden.</li></ul>",
         "Der 7. Juni ist ein Vorschlag. Im Protokoll steht noch kein Beschluss.", ("Vorschlag  7. Juni", "Beschluss  offen")),
        ("anteil", "Wie gut war die Schulung?", "80 % des Teams sind überzeugt.", False,
         "<ul><li>40 Eingeladene, 10 Antworten.</li><li>8 Rückmeldungen sind positiv.</li></ul>",
         "80 % der Antworten sind positiv. Was die übrigen 30 Eingeladenen denken, wissen wir nicht.", ("10 Antworten", "8 davon positiv")),
    )
    panels = []
    for index, (slug, title, claim, valid, evidence, explanation, takeaway) in enumerate(cases):
        panels.append(f"""<div class="fall" data-richtig="{int(valid)}"{' hidden' if index else ''}>
          <h3 tabindex="-1">{title}</h3>
          <div class="belege">{evidence}</div>
          <p class="aussage"><b>KI</b> „{claim}“</p>
          <details><summary>Antwort prüfen</summary><p>{'Ja' if valid else 'Nein'}. {explanation}</p>
            <div class="bilanz"><span>{takeaway[0]}</span><span>{takeaway[1]}</span></div>
            <a href="/unterrichtsmaterial/arbeitsblaetter/#{slug}">Am Beispiel weiterüben</a></details>
        </div>""")
    return f"""<section class="wrap ki-check" aria-labelledby="check-name" id="ki-check">
        <div class="check-leiste">
          <p class="check-label">Interaktive Übung</p>
          <h2 id="check-name">Hat die KI <em>recht?</em></h2>
          <p>Vergleiche die Antwort der KI mit den Fakten.</p>
          <div class="fall-auswahl" hidden>
            <div class="fall-wahl" role="group" aria-label="Fall auswählen">
              <button type="button">Lieferung</button>
              <button type="button">Termin</button>
              <button type="button">Umfrage</button>
            </div>
            <canvas class="fallbild" aria-hidden="true"></canvas>
          </div>
        </div>
        <div class="check-task">
          <div class="fall-seiten" hidden>
            <button type="button" aria-label="Vorherige Aufgabe">‹</button>
            <span role="status" aria-atomic="true">1 / 3</span>
            <button type="button" aria-label="Nächste Aufgabe">›</button>
          </div>
        {''.join(panels)}
        <div class="antworten" hidden>
          <button type="button" data-wahl="1"><span aria-hidden="true">✓</span>Stimmt</button>
          <button type="button" data-wahl="0"><span aria-hidden="true">×</span>Stimmt nicht</button>
        </div>
        <div class="feedback" hidden>
          <h3 tabindex="-1"></h3><p></p><div class="beispiel-zahlen"></div>
          <div><a href="#kurs">Zur Übung</a><button type="button">Weiter</button></div>
        </div>
        </div>
      </section>"""


def quick_index(courses, suggestions):
    """Slim, on-demand course hints. The main search form still handles free queries."""
    aliases = {}
    for suggestion in suggestions:
        for slug in suggestion["courses"]:
            aliases.setdefault(slug, []).extend(suggestion.get("queries", ()))
    entries = []
    for course in courses:
        slug = course["slug"]
        minutes = course["detail"].get("durationMinutes")
        terms = [course["practice_title"], *(task["label"] for task in course["tasks"].values()),
                 *aliases.get(slug, [])]
        entries.append({
            "slug": slug, "title": course["title"], "level": LEVELS[course["level"]],
            "duration": duration_text(minutes) if minutes else "",
            "keywords": " ".join(dict.fromkeys(terms)),
        })
    return json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + "\n"


def render_home(courses, topics, portrait, starts, areas, hint_url):
    by_slug = {course["slug"]: course for course in courses}
    start_cards = []
    for start in sorted(starts, key=lambda item: item["order"]):
        course = by_slug[start["course"]]
        exercise = PRACTICE + start["case"] + "/#aufgabe"
        label = escape(start["label"])
        start_cards.append(
            f'<div class="resource-card"><div class="case-art {course["topic"]}" aria-hidden="true">'
            f'<img src="/assets/fall-{course["topic"]}.svg" loading="lazy" alt="" width="300" height="138"></div>'
            f'<span class="topic-label {course["topic"]}">{escape(start["entry"])}</span>'
            f'<h3>{escape(start["outcome"])}</h3><p>{escape(start["proof"])}</p>'
            f'<a class="task-link" href="{exercise}" data-journey="resource_open" '
            f'data-journey-course="{course["slug"]}">{label}<span aria-hidden="true">→</span></a>'
            f'<a class="follow-course" href="{course_path(course)}" data-journey="learning_course" '
            f'data-journey-course="{course["slug"]}">Zum Kurs<span class="sr-only"> {escape(course["title"])}</span></a></div>'
        )
    new_courses = recently_listed(courses)
    new_section = ""
    if new_courses:
        new_section = f"""    <section class="wrap section recent">
      <div class="section-head"><h2>Neu im Katalog</h2><a class="action-link" href="{NEW_COURSES}">Alle neuen Katalogeinträge</a></div>
      {course_list(new_courses[:4], show_date=True)}
    </section>
"""
    description = (
        "KI-Kurse auf Deutsch für Büro, Buchhaltung und Programmierung. Übe ohne Anmeldung mit Excel-Listen, "
        "ChatGPT und Python. Vergleiche dein Ergebnis mit der Lösung."
    )
    body = f"""    <section class="home-hero">
      <div class="wrap hero-grid">
        <div class="hero-copy">
          <p class="hero-label"><a href="/kurse/">{len(courses)} KI-Kurse auf Deutsch</a></p>
          <h1>KI lernen.<br>Direkt <em>anwenden.</em></h1>
          <p class="hero-benefit">Von der Excel-Liste bis zur eigenen KI-App. Zu jedem unserer Udemy-Kurse gibt’s eine kostenlose Übung mit Lösung.</p>
          <form class="hero-search" role="search" aria-label="Kurse suchen" action="/kurse/" method="get" data-hints="{hint_url}">
            <label class="sr-only" for="startsuche">Kurs oder Thema suchen</label>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="7.2"/><path d="m16 16 5 5"/></svg>
            <input id="startsuche" name="q" type="search" placeholder="Was willst du lernen?" maxlength="160">
            <button type="submit" class="button">Suchen<span aria-hidden="true">→</span></button>
            <div class="course-hints" hidden>
              <p id="direkt-label">Direkt zum Kurs</p>
              <div id="direkt-kurse" role="listbox" aria-labelledby="direkt-label"></div>
              <button type="submit">Alle Suchergebnisse anzeigen <span aria-hidden="true">→</span></button>
            </div>
            <span class="sr-only hint-status" role="status"></span>
          </form>
          <nav class="direkt" aria-label="Direkt zum Thema">
            <a class="direkt-excel" href="#excel-demo"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 9h18M3 14.5h18M10 9v11"/></svg>Excel</a>
            <a class="direkt-chat" href="/themen/chatgpt-und-notebooklm/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 18a7.8 7.8 0 0 1-4-7C3 6 7 3 12 3s9 3 9 8-4 8-9 8H11l-5 2Z"/><path d="M8.5 11h.1M12 11h.1M15.5 11h.1" stroke-width="2.6"/></svg>ChatGPT</a>
            <a class="direkt-python" href="/themen/codex-und-python/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 7-5 5 5 5M17 7l5 5-5 5M14 4l-4 16"/></svg>Python</a>
          </nav>
        </div>
        <a class="kern" href="#ki-check">
          <img src="/assets/kern-600.webp" width="1254" height="1254" alt="" fetchpriority="high"
            srcset="/assets/kern-600.webp 600w, /assets/kern-1254.webp 1254w" sizes="(max-width: 760px) 335px, (max-width: 1200px) 53vw, 650px">
          <canvas class="lichtfeld" aria-hidden="true"></canvas>
          <span>KI-Check starten <svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.6" fill="none" aria-hidden="true"><path d="M12 2v19m-7-7 7 7 7-7"/></svg></span>
        </a>
      </div>
    </section>
    <div class="labor">
      {home_challenge()}
    </div>
    <section class="featured" id="kurs">
      <div class="wrap section">
        <div class="section-head"><div><h2>Was willst du ausprobieren?</h2>
          <p>Starte ohne Anmeldung. Vergleiche dein Ergebnis mit der Musterlösung.</p></div>
          <nav class="start-links" aria-label="Weitere Einstiege">
            <a href="/lernwege/#einstieg">Lernwege</a><a href="/vorschauen/">Videos</a>
            <a class="action-link" href="{PRACTICE}">Alle {len(courses)} Arbeitsproben <span aria-hidden="true">→</span></a>
          </nav></div>
        {as_list(start_cards, css="course-grid")}
      </div>
    </section>
    <section class="wrap section try-now" aria-labelledby="try-title">
      <div>
        <p class="section-label">Deine erste Arbeitsprobe</p>
        <h2 id="try-title">Zwei Artikel. Eine Nummer?</h2>
        <p>Auf dem Lieferschein stehen zwei verschiedene Schrauben. Schau dir an, was beim Einlesen der Liste in Excel passiert, und prüfe die Antwort der KI.</p>
        <figure class="teacher">
          {picture(portrait, sizes="64px")}
          <figcaption>Dein Dozent <a href="/dozent/">{INSTRUCTOR}</a>
            <a class="teacher-info" href="{HELP}#anbieter">Anbieter und Buchung</a></figcaption>
        </figure>
      </div>
      {home_example()}
    </section>
    {render_area_links(areas, grouped=True)}
    <section class="wrap section topic-directory" id="warum">
      <div class="section-head"><h2>Was möchtest du lernen?</h2><a class="action-link" href="/themen/">Alle Themen</a></div>
      <ul class="theme-grid">{theme_items(topics, courses, icons=True)}</ul>
    </section>
{new_section}    <section class="wrap section learning" id="checkliste">
      <div>
        <h2>Welcher KI-Kurs passt zu dir?</h2>
        <p>Wenn du gerade anfängst, probiere eine Aufgabe mit <a href="/artikel/chatgpt-im-buero-lernen/">ChatGPT im Büro</a>.
          Arbeitest du mit mehreren Dokumenten, übe den <a href="/artikel/notebooklm-quellen-pruefen/">Quellenvergleich mit NotebookLM</a>.
          Für eigene Programme starte mit einem <a href="/lernwege/python-aenderungen-testen/">Python-Test</a>.</p>
        <a class="action-link" data-journey="learning_open" href="{LEARNING}">Die Lernwege vergleichen</a>
        <p><a href="/vorschauen/">Video zu deiner Aufgabe ansehen</a></p>
      </div>
      <div class="resource-panel">
        <h3>Beispiele und Hintergründe</h3>
        <ul class="text-links">
          <li><a href="/artikel/">Wissen und Übungen zum Nachmachen</a></li>
          <li><a href="/artikel/ist-ki-schulung-pflicht/">Wann eine KI-Schulung Pflicht ist</a></li>
          <li><a href="/selbsttest/">Den eigenen KI-Einsatz einordnen</a></li>
          <li><a href="/artikel/notebooklm-quellen-pruefen/">Widersprüchliche Quellen mit NotebookLM prüfen</a></li>
          <li><a href="/checkliste.pdf">Checkliste zur KI-Kompetenz herunterladen (PDF)</a></li>
        </ul>
      </div>
    </section>
    <section class="wrap section final-faq" id="faq">
      <h2>Vor deiner ersten Übung</h2>
      <details><summary>Wer steht hinter KI-Pflichtschulung?</summary>
        <p><a href="/dozent/">{INSTRUCTOR}</a> betreibt ki-pflichtschulung.online und unterrichtet die hier vorgestellten Kurse auf
        <a href="{PROFILE}">Udemy</a>. Hier findest du das <a href="/impressum.html">Impressum</a> und unsere
        <a href="{EDITORIAL}">Prüfmethode für Arbeitsproben</a>.</p></details>
      <details><summary>Was kann ich kostenlos nutzen?</summary>
        <p>Du kannst die Arbeitsproben und Lösungen im Browser lesen und <a href="{MATERIALS}">Übungsdateien herunterladen</a>.
        Wenn du selbst mit einem KI-Dienst arbeitest, kann dafür ein eigenes Konto oder ein kostenpflichtiger Zugang nötig sein.</p></details>
      <details><summary>Wo buche ich einen Kurs?</summary><p>Die Kursseiten führen dich zur Buchung auf Udemy. Dort siehst du den aktuellen Preis und die Bedingungen für deinen Zugang. Wenn du über einen Empfehlungslink kaufst, erhalten wir eine Provision von Udemy.</p></details>

    </section>"""
    schema = [
        {"@type": "WebPage", "@id": ORIGIN + "/#startseite", "url": ORIGIN + "/",
         "name": "KI lernen. Direkt anwenden.", "description": description, "inLanguage": "de",
         "isPartOf": {"@id": SITE}, "publisher": {"@id": ORG}, "about": {"@id": PERSON}},
        instructor_data(portrait),
        {"@type": "WebSite", "@id": SITE, "url": ORIGIN + "/", "name": BRAND, "inLanguage": "de",
         "publisher": {"@id": ORG}},
        {"@type": "Organization", "@id": ORG, "url": ORIGIN + "/", "name": BRAND,
         "logo": ORIGIN + "/icon-512.png", "sameAs": [YOUTUBE_CHANNEL],
         "founder": {"@id": PERSON}, "contactPoint": {"@type": "ContactPoint",
             "contactType": "Kurswahl und Arbeitsmaterial", "url": ORIGIN + HELP + "#anbieter",
             "email": "kontakt@ki-pflichtschulung.online", "availableLanguage": "de"}},
    ]
    return page("KI-Kurse auf Deutsch mit kostenlosen Übungen", description, "/", body, schema,
                styles=("/assets/themen.css", "/assets/startseitenfoto.css"),
                script=("/assets/kurskomfort.js", "/assets/einstieg.js", "/assets/ki-check.js", "/assets/lichtfeld.js", "/assets/fallbild.js"), feed=True)


def recently_listed(courses):
    return sorted((course for course in courses if course.get("listedOn")),
                  key=lambda course: (course["listedOn"], course["id"]), reverse=True)


def render_new_courses(courses):
    recent = recently_listed(courses)
    title = "Neu im Katalog · Deutschsprachige KI-Kurse"
    description = "Diese KI-Kurse sind neu im Website-Katalog. Jeder Eintrag führt zu Kursdetails und einer Arbeitsprobe."
    ancestors = [("Startseite", "/"), ("Kurse", "/kurse/")]
    body = f'''    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Neu im Katalog")}{lernfigur("themen")}<h1>{title}</h1><p>{description}</p>
    </div></section>
    <section class="wrap section"><h2>Zuletzt aufgenommene Kurse</h2>
      <p>Das Datum zeigt, seit wann wir den Kurs im Website-Katalog führen.</p>
      <p><a href="{COURSE_FEED}">Neue Kurse als Feed abonnieren</a></p>
      {course_list(recent, show_date=True) if recent else '<p>Die Kurse findest du im vollständigen Katalog.</p>'}
      <p><a href="/kurse/">Zum vollständigen Katalog</a></p>
    </section>'''
    return page(title, description, NEW_COURSES, body,
                [item_list(recent), crumb_data([*ancestors, ("Neu im Katalog", NEW_COURSES)])])


def catalog_page_path(number):
    return "/kurse/" if number == 1 else f"/kurse/seite/{number}/"


def catalog_pagination(number, total):
    if total < 2:
        return ""
    links = []
    if number > 1:
        links.append(f'<a href="{catalog_page_path(number - 1)}" rel="prev">Vorherige Kursseite</a>')
    links.append(f'<span>Seite {number} von {total}</span>')
    nearby = sorted({1, total, *range(max(1, number - 2), min(total, number + 2) + 1)})
    for candidate in nearby:
        if candidate == number:
            links.append(f'<span aria-current="page">{candidate}</span>')
        else:
            links.append(f'<a href="{catalog_page_path(candidate)}" aria-label="Katalogseite {candidate}">{candidate}</a>')
    if number < total:
        links.append(f'<a href="{catalog_page_path(number + 1)}" rel="next">Nächste Kursseite</a>')
    return '<nav class="hero-links course-jump" aria-label="Katalogseiten">' + "".join(links) + "</nav>"


def search_practice_card(resource, href, access):
    journey = resource["journey"]
    slug = resource["slug"]
    return f"""      <section class="resource-card" data-search-practice="{slug}" aria-labelledby="suchpraxis-{slug}" hidden>
        <h2 id="suchpraxis-{slug}">{escape(journey["title"])}</h2>
        <p><a class="button button-dark" href="{href}">Kostenlose Arbeitsprobe starten</a></p>
        <p><small>{escape(access)}</small></p>
        <p>{escape(journey["summary"])}</p>
      </section>"""


def render_catalog(courses, topics, tasks, suggestions, practice_resources):
    counts = Counter(course["topic"] for course in courses)
    descriptions = f"Vergleiche {len(courses)} KI-Kurse nach Thema, Niveau und Dauer. Teste eine Aufgabe kostenlos, bevor du auf Udemy buchst."
    options = "\n".join(
        f'<option value="{key}">{escape(topic["label"])} ({counts[key]})</option>'
        for key, topic in topics.items() if counts[key]
    )
    tool_options = "".join(f'<option value="{key}">{label}</option>' for key, label in TOOLS.items())
    level_options = "".join(f'<option value="{key}">{label}</option>' for key, label in LEVELS.items())
    setup_options = "".join(f'<option value="{key}">{label}</option>' for key, label in SETUPS.items())
    task_options = "".join(f'<option value="{key}">{escape(task["label"])}</option>' for key, task in tasks.items())
    task_json = json.dumps(tasks, ensure_ascii=False).replace("<", "\\u003c")
    suggestions_json = json.dumps(suggestions, ensure_ascii=False).replace("<", "\\u003c")
    materials_json = json.dumps(read_json("suchmaterial.json"), ensure_ascii=False).replace("<", "\\u003c")
    query_aliases = {}
    for suggestion in suggestions:
        for slug in suggestion["courses"]:
            query_aliases.setdefault(slug, []).extend(suggestion.get("queries", ()))
    catalog_courses = []
    for course in courses:
        slug = course["slug"]
        catalog_courses.append({
            **course, "task_keys": course["tasks"],
            "task_search": " ".join(task["search"] for task in course["tasks"].values()),
            "query_search": " ".join(query_aliases.get(slug, ())),
            "catalog_practice": absolute_sample_path(course, course["evidence"]),
            "catalog_outcome": course["practice_title"],
        })
    chunks = [catalog_courses[offset:offset + CATALOG_PAGE_SIZE]
              for offset in range(0, len(courses), CATALOG_PAGE_SIZE)]
    additional_cards = [card_data(course, topics) for course in catalog_courses[CATALOG_PAGE_SIZE:]]
    index = json.dumps(additional_cards, ensure_ascii=False, separators=(",", ":")) + "\n"
    index_url = versioned_generated_asset(CATALOG_INDEX, index)
    featured = {suggestion.get("practice") for suggestion in suggestions}
    sample_access = {course["slug"]: course["sample_access"] for course in courses}
    practice_cards = "\n".join(search_practice_card(resource, href, resource.get("access", sample_access[resource["course"]]))
                               for slug, (resource, href) in practice_resources.items() if slug in featured)
    body = f"""    <section class="page-hero catalog-hero">
      <div class="wrap">
        {breadcrumb([("Startseite", "/")], "Kurse")}
        {lernfigur("suche")}
        <h1>KI-Kurse auf Deutsch</h1>
        <p>Wähle aus {len(courses)} Kursen. Zu jedem gibt es eine <a href="{PRACTICE}">kostenlose Arbeitsprobe</a>.</p>
      </div>
    </section>
    <section class="wrap section catalog" aria-label="Kurskatalog">
      <script type="application/json" id="kurswahl-daten">{task_json}</script>
      <script type="application/json" id="suchvorschlag-daten">{suggestions_json}</script>
      <script type="application/json" id="suchmaterial-daten">{materials_json}</script>
      <form class="filters" role="search" aria-label="Kurssuche" hidden>
        <div class="query-field"><label for="kurssuche">Kurse und Materialien suchen</label><input id="kurssuche" name="q" type="search" placeholder="Excel, ChatGPT, Python …" maxlength="160" list="suchaufgaben">
        <datalist id="suchaufgaben"></datalist>
        <a class="to-results" href="#kursanzahl">Zu den Treffern <span aria-hidden="true">↓</span></a></div>
        <button type="button" class="reset-button filter-toggle" aria-expanded="false" aria-controls="kursfilter">Filter öffnen</button>
        <div class="course-starts" aria-label="Schnellauswahl" role="group" hidden>
          <button type="button" data-pick="niveau=einstieg">Für Einsteiger</button>
          <button type="button" data-pick="niveau=einstieg&amp;dauer=kurz">Einstieg bis 60 Min.</button>
          <button type="button" data-pick="aufgabe=listen-abgleichen">Excel-Listen</button>
          <button type="button" data-pick="aufgabe=ki-einsatz-einordnen">KI im Beruf</button>
          <button type="button" data-pick="aufgabe=quellen-pruefen">Quellen prüfen</button>
        </div>
        <div class="filter-options" id="kursfilter">
        <div><label for="thema">Thema</label><select id="thema" name="thema"><option value="">Alle Themen</option>{options}</select></div>
        <div><label for="aufgabe">Aufgabe</label><select id="aufgabe" name="aufgabe"><option value="">Alle Aufgaben</option>{task_options}</select></div>
        <div><label for="werkzeug">Werkzeug</label><select id="werkzeug" name="werkzeug"><option value="">Alle Werkzeuge</option>{tool_options}</select></div>
        <div><label for="niveau">Niveau</label><select id="niveau" name="niveau"><option value="">Alle Niveaus</option>{level_options}</select></div>
        <div><label for="dauer">Videolänge</label><select id="dauer" name="dauer"><option value="">Alle Laufzeiten</option><option value="kurz">Bis 60 Min.</option><option value="lang">Über 60 Min.</option></select></div>
        <div><label for="einrichtung">Einrichtung</label><select id="einrichtung" name="einrichtung"><option value="">Alle Varianten</option>{setup_options}</select></div>
        <div><label for="zugang">Benötigter Zugang</label><select id="zugang" name="zugang"><option value="">Alle Zugänge</option><option value="chatgpt">Zugang zu ChatGPT angegeben</option><option value="google">Google-Konto angegeben</option></select></div>
        <div><label for="sortierung">Sortierung</label><select id="sortierung" name="sort"><option value="">Relevanz</option><option value="neu">Neu im Katalog</option><option value="kurz">Kürzeste Laufzeit</option></select></div>
        <button type="reset" class="reset-button">Filter zurücksetzen</button>
        </div>
      </form>
      <nav id="excel-suchaufgaben" class="resource-card" aria-label="Excel-Aufgaben" data-search-practice="{EXCEL_PRACTICE}" hidden>
        <h2>Zwei Excel-Listen abgleichen</h2>
        <p><a class="button button-dark" href="{EXCEL_PRACTICE_PATH}#import-test">Kostenlose Excel-Arbeitsprobe starten</a></p>
        <p><small>{escape(sample_access[EXCEL_COURSE])}</small></p>
        <p>Vergleiche neun fiktive Zeilen und prüfe führende Nullen, Mehrfachtreffer und Mengenabweichungen.</p>
        <div class="course-jump">
          <a class="action-link" href="{CSV_TOOL}">Eigene Dateien abgleichen</a>
          <a class="action-link" href="{EXCEL_PRACTICE_PATH}#power-query">Führende Nullen mit Power Query erhalten</a>
        </div>
      </nav>
{practice_cards}
      <p id="suchtreffer-arbeitsprobe" hidden><a class="button button-dark" data-result-practice>Arbeitsprobe starten</a></p>
      <section id="suchmaterial" class="resource-card search-material" aria-labelledby="suchmaterial-titel" hidden>
        <h2 id="suchmaterial-titel">Kostenlose Materialien auf dieser Website</h2><ul class="text-links"></ul>
      </section>
      <p id="suche-teilbestand" role="status" hidden>Die Suche zeigt die erste Katalogseite. Weitere Kurse findest du über die Seitennavigation.</p>
      <button type="button" class="reset-button" id="suche-erneut-laden" hidden>Weitere Kurse erneut laden</button>
      <div id="kurswahl">
        <noscript><p>Durchsuche den Katalog über die Seitennavigation oder öffne <a href="/themen/">die Themenübersicht</a>.
          <a href="{EXCEL_PRACTICE_PATH}#loesung">Die Excel-Arbeitsprobe mit Musterlösung lesen</a>.</p>
          <p>Weitere Übungen findest du unter <a href="{PRACTICE}">Praxisfälle mit Musterlösungen</a>
          und <a href="/artikel/">Praxisanleitungen</a>.</p></noscript>
        <details class="course-finder compare-picker" id="kurswahl-assistent" hidden>
          <summary>Welcher Kurs passt zu mir?</summary>
          <form id="kurswahl-form">
            <div class="compare-fields">
              <div><label for="kurswahl-aufgabe">Was möchtest du üben?</label><select id="kurswahl-aufgabe" name="aufgabe" required><option value="">Aufgabe auswählen</option>{task_options}</select></div>
              <div><label for="kurswahl-niveau">Welche Vorkenntnisse bringst du mit?</label><select id="kurswahl-niveau" name="niveau"><option value="">Beides passt</option>{level_options}</select></div>
              <div><label for="kurswahl-zeit">Wie viel Videozeit hast du?</label><select id="kurswahl-zeit" name="dauer"><option value="">Flexibel</option><option value="kurz">Bis 60 Min.</option><option value="lang">Mehr als 60 Min.</option></select></div>
            </div>
            <button type="submit" class="button button-dark">Kurse vorschlagen</button>
          </form>
          <div id="kurswahl-ergebnis" tabindex="-1" hidden>
            <p id="kurswahl-status" role="status"></p><ul id="kurswahl-vorschlaege"></ul>
            <button type="button" class="reset-button" id="kurswahl-filter" hidden>Alle passenden Kurse anzeigen</button>
          </div>
        </details>
      </div>
      <div class="result-bar">
        <p class="result-count" id="kursanzahl" tabindex="-1">{len(courses)} Kurse</p>
        <p id="kursanzahl-live" class="sr-only" role="status"></p>
        <a class="action-link" href="{COMPARISON}">Kurse vergleichen</a>
        <button type="button" class="reset-button" id="suche-teilen" hidden>Suchlink kopieren</button>
        <p id="suche-teilen-status" class="sr-only" role="status"></p>
      </div>
      <ul class="filter-chips" id="aktive-filter" aria-label="Aktive Filter" hidden></ul>
      <section id="vergleich-auswahl" class="compare-picker compare-selection" aria-labelledby="vergleich-auswahl-titel" hidden>
        <h2 id="vergleich-auswahl-titel">Für den Vergleich ausgewählt</h2>
        <ul id="vergleich-auswahl-liste" class="filter-chips"></ul>
        <div class="compare-actions">
          <a class="button button-dark" id="vergleich-oeffnen" data-journey="compare_open" href="{COMPARISON}" hidden>Auswahl vergleichen</a>
          <button type="button" class="reset-button" id="vergleich-teilen" hidden>Auswahllink kopieren</button>
          <button type="button" class="reset-button" id="vergleich-merken">Auf diesem Gerät merken</button>
        </div>
      </section>
      <p class="sr-only" id="vergleich-auswahl-status" role="status"></p>
      <details class="compare-picker compare-selection" id="merkliste" hidden>
        <summary>Merkliste</summary>
        <ul class="text-links" id="merkliste-kurse"></ul>
        <button type="button" class="reset-button" id="merkliste-leeren">Merkliste leeren</button>
      </details>
      <a class="button button-dark compare-dock" id="vergleich-direkt" data-journey="compare_open" href="{COMPARISON}" hidden></a>
      <div class="empty" id="keine-kurse" hidden>
        <p>Kein Kurs passt zu allen Suchbegriffen und Filtern. Ändere die Suche oder öffne ein verwandtes Thema.</p>
        <button type="button" class="reset-button" id="filter-lockern" hidden></button>
        <section id="suchvorschlaege" aria-labelledby="suchvorschlaege-titel" hidden>
          <h2 id="suchvorschlaege-titel">Vorschläge zu deiner Aufgabe</h2>
          <ul class="text-links" data-suggested-courses hidden></ul>
          <ul class="text-links" data-suggested-resources hidden></ul>
        </section>
        <ul class="text-links">
          <li><a href="/praxis/">Kostenlose Praxisaufgaben mit Musterlösungen</a></li>
          <li><a href="/themen/chatgpt-und-notebooklm/">ChatGPT und Gemini Notebook</a></li>
          <li><a href="/themen/codex-und-python/">Codex und Python</a></li>
          <li><a href="/themen/datenanalyse-mit-ki/">Datenanalyse mit KI</a></li>
        </ul>
      </div>
      <ul class="course-grid" id="kursliste" data-count="{len(courses)}" data-index="{index_url}" data-page-size="{CATALOG_PAGE_SIZE}">
{cards(chunks[0], topics, compare=True)}
      </ul>
      <template id="suchkarte"><li class="course-card"><img class="card-cover" width="360" height="203" alt="" loading="lazy"><div class="card-content">
        <div class="card-meta"><a class="topic-label"></a><span data-duration></span><span data-level></span></div>
        <h2><a></a></h2><p data-description></p><p class="card-outcome"><strong>Praxisaufgabe.</strong> <span data-outcome></span></p>
        <p><a class="action-link" data-catalog-practice>Arbeitsprobe starten</a></p>
        <small data-sample-access hidden></small>
        <button type="button" class="reset-button compare-toggle" data-compare-toggle aria-pressed="false" hidden>Vergleichen</button>
        <button type="button" class="reset-button" data-bookmark aria-pressed="false" hidden>Merken</button>
      </div></li></template>
      <div class="course-jump" id="katalog-mehr" hidden><button type="button" class="reset-button">Weitere Kurse anzeigen</button></div>
      <div id="katalog-seiten">{catalog_pagination(1, len(chunks))}</div>
    </section>"""
    schema = [item_list(chunks[0]), crumb_data([("Startseite", "/"), ("Kurse", "/kurse/")])]
    first_page = page("KI-Kurs finden nach Thema, Niveau und Dauer", descriptions, "/kurse/", body, schema,
                      script=("/kurse/suche.js", "/assets/kurskomfort.js", "/kurse/auswahl.js", "/kurse/einstiege.js", "/assets/kursansicht.js"),
                      styles=("/assets/kurssuche.css", "/assets/kursansicht.css"))
    outputs = {"kurse/index.html": first_page, CATALOG_INDEX.lstrip("/"): index}
    for number, chunk in enumerate(chunks[1:], 2):
        path = catalog_page_path(number)
        title = f"KI-Kurskatalog · Seite {number}"
        ancestors = [("Startseite", "/"), ("Kurse", "/kurse/")]
        description = f"Weitere deutschsprachige Udemy-Kurse mit Lernzielen und Arbeitsproben auf Seite {number} des KI-Kurskatalogs."
        body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, f"Seite {number}")}{lernfigur("suche")}
<h1>{title}</h1><p>{description}</p></div></section>
<section class="wrap section" aria-label="Weitere Kurse">
<p><a class="action-link" href="/kurse/#kurssuche">Zur Kurssuche und den Filtern</a></p>
{catalog_pagination(number, len(chunks))}
<ul class="course-grid">{cards(chunk, topics)}</ul>
{catalog_pagination(number, len(chunks))}
</section>"""
        outputs[path.lstrip("/") + "index.html"] = page(
            title, description, path, body,
            [item_list(chunk), crumb_data([*ancestors, (f"Seite {number}", path)])],
        )
    return outputs


def render_topics(topics, courses, areas):
    ancestors = [("Startseite", "/")]
    title = "KI-Kurse nach Thema und Beruf"
    description = "Vergleiche Lernwege zu ChatGPT, NotebookLM, Codex, KI-Kompetenz, Datenanalyse und KI im Arbeitsalltag."
    tool_links = as_list([
        f'<a href="/kurse/?werkzeug={key}">{label}</a> für {escape(example)}'
        for key, label, example in (
            ("chatgpt", TOOLS["chatgpt"], "Textentwürfe und Tabellenprüfung"),
            ("gemini-notebook", TOOLS["gemini-notebook"], "Quellen und Studien"),
            ("codex", TOOLS["codex"], "Programmierung und Tests"),
            ("ollama", TOOLS["ollama"], "lokale Dokumentarbeit"),
        )
    ], css="text-links")
    body = f"""    <section class="page-hero topic-heading"><div class="wrap">
      {breadcrumb(ancestors, "Themen")}{lernfigur("themen")}<h1>{title}</h1>
      <p>Finde einen Lernweg oder übe an einer Aufgabe aus deinem Arbeitsbereich.</p>
      <nav class="topic-jumps" aria-label="Einstieg wählen">
        <a href="#themen" data-motiv="themen">Themen</a>
        <a href="#arbeitsbereiche" data-motiv="teams">Berufe</a>
        <a href="#werkzeuge" data-motiv="entwicklung">Werkzeuge</a>
      </nav>
    </div></section>
    <section class="wrap section topic-directory" id="themen"><h2>Wähle das passende Thema</h2>
      <ul class="theme-grid">{theme_items(topics, courses, icons=True, interactive=True)}</ul>
    </section>
    {render_area_links(areas, grouped=True)}
    <section class="wrap section" id="werkzeuge"><h2>Mit einem bestimmten Werkzeug üben</h2>{tool_links}</section>"""
    return page(title, description, "/themen/", body,
                [collection_page("/themen/", title, description,
                                 [(topic_path(t), t["label"]) for t in topics.values()] +
                                 [(area_path(slug), area["label"]) for slug, area in areas.items()]),
                 crumb_data([*ancestors, ("Themen", "/themen/")])],
                styles=("/assets/themen.css",))


def area_path(slug):
    return f"/themen/{slug}/"


def render_area_links(areas, *, grouped=False):
    links = []
    for slug, area in areas.items():
        label = escape(area["label"])
        task = escape(area["taskTitle"].rstrip("."))
        href = area_path(slug) + "#aufgabe"
        links.append(
            f'<a href="{href}"><strong>{label}</strong> <span>{task}</span></a>' if grouped
            else f'<a class="action-link" href="{href}">{label}: {task}</a>'
        )
    if grouped:
        return ('<section class="topic-areas" id="arbeitsbereiche"><div class="wrap section">'
                '<h2>KI nach Arbeitsbereich</h2>' + as_list(links, css="topic-area-links") + '</div></section>')
    links = as_list(links, css="text-links")
    return f'<section class="wrap section" id="arbeitsbereiche"><h2>KI nach Arbeitsbereich</h2>{links}</section>'


def render_area(slug, area, by_slug):
    path = area_path(slug)
    canonical = ORIGIN + path
    ancestors = [("Startseite", "/"), ("Themen", "/themen/")]
    title, description = area["title"], area["description"]
    published = area.get("published", PRACTICE_PUBLISHED)
    updated = area.get("updated", AREA_PRESENTATION_UPDATED)
    data_file = "/assets/uebungen/" + area["file"]
    selected = [by_slug[key] for key in area["courses"]]
    courses = as_list([
        f'<div class="resource-card"><h3><a data-journey="learning_course" data-journey-course="{course["slug"]}" '
        f'href="{course_path(course)}">{escape(course["title"])}</a></h3>'
        f'<p>{escape(area["courses"][course["slug"]])}</p>{practice_course_format(course)}'
        f'<p><strong>Fürs Mitmachen</strong> '
        f'{escape(course["detail"].get("requirementSummary") or course["detail"]["requirements"][0])}</p>'
        f'<p><a class="action-link" href="{absolute_sample_path(course, course["evidence"])}">Arbeitsprobe zum Kurs</a></p></div>'
        for course in selected
    ], css="course-grid")
    related = as_list([f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in area["related"]], css="text-links")
    if slug in {"ki-in-der-buchhaltung", "ki-im-einkauf"}:
        related += (f'<p><a href="{BELEG_TOOL}">Drei-Wege-Abgleich im Browser üben</a> · '
                    'Gleiche Rechnung, Bestellung und Wareneingang ab. Wo stecken trotz gleicher Gesamtsumme die Fehler?</p>')
    follow_up = area["followUp"]
    course_next_step = ""
    if selected:
        preferred = selected[0]
        course_next_step = (f'<p><a class="action-link" href="{course_path(preferred)}">'
                            f'Mit „{escape(preferred["title"])}“ weiterüben</a></p>')
    steps = plain_list(area["steps"], "ol", "goals") if area.get("steps") else ""
    prompt = (
        '<details><summary>Prüfauftrag für einen KI-Assistenten</summary>'
        + copyable_data(area["prompt"], "pruefauftrag", label="Prüfauftrag")
        + '</details>'
    ) if area.get("prompt") else ""
    solution_summary = (
        f'<p class="guide-summary"><strong>{escape(area["solutionSummary"])}</strong></p>'
        if area.get("solutionSummary") else ""
    )
    access = f'<p class="sample-access">{escape(area["access"])}</p>' if area.get("access") else ""

    def exercise_table(columns, rows, caption, *, arrival_status=None):
        head = "".join(f'<th scope="col">{escape(label)}</th>' for label in columns)
        body = []
        for label, *values in rows:
            cells = [f"<td>{escape(value)}</td>" for value in values]
            if arrival_status:
                status = arrival_status[label]
                status_label = {"confirmed": "Ankunft bestätigt", "open": "Ankunft offen"}[status]
                cells[-1] = (f'<td><span class="area-status area-status-{status}">{status_label}</span>'
                             f'<span class="area-decision">{escape(values[-1])}</span></td>')
            body.append(f'<tr><th scope="row">{escape(label)}</th>{"".join(cells)}</tr>')
        return (f'<div class="table-wrap area-table" role="region" aria-label="{escape(caption)}" tabindex="0">'
                f'<table class="practice-results"><caption>{escape(caption)}</caption>'
                f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')

    body = f"""<section class="page-hero topic-heading"><div class="wrap">{breadcrumb(ancestors, area["label"])}{lernfigur(selected[0]["topic"] if selected else "themen")}
      <h1>{escape(title)}</h1><p>{escape(area.get("scenario", area["task"]))}</p>
      <nav class="hero-links topic-actions" aria-label="Aufgaben und Kurse">
        <a class="button" href="#aufgabe">Kostenlose Arbeitsprobe starten</a>
        <a class="action-link" href="#loesung">Musterlösung ansehen</a>
        <a class="action-link" href="#kurse">Passende Kurse ansehen</a></nav>
    </div></section>
    <article class="wrap section prose learning-prose" id="artikel">
      <p class="guide-byline">Arbeitsprobe der <a href="{EDITORIAL}">Redaktion von {BRAND}</a>
        · Datenstand {visible_date(updated, include_year=True)}.</p>
      <p>{escape(area["intro"])}</p>
      <section class="topic-task" id="aufgabe"><h2>{escape(area["taskTitle"])}</h2><p>{escape(area["task"])}</p>
        {access}
        <p><a href="{data_file}" class="action-link" download>Fiktive Quelldaten als CSV herunterladen</a></p>
        <p class="area-scroll-note">Scrolle die Tabellen seitlich, um weitere Spalten zu sehen.</p>
        {exercise_table(area["columns"], area["inputs"], "Fiktive Ausgangsdaten")}
        {steps}{prompt}
        <p><a href="#loesung">Zur Musterlösung</a></p>
      </section>
      <section class="topic-solution" id="loesung"><h2>Musterlösung</h2>
        {solution_summary}
        {exercise_table(area["solutionColumns"], area["results"], "Erwartetes Ergebnis", arrival_status=area.get("arrivalStatus"))}
        <h3 id="gegenprobe">Gegenprobe</h3><p>{escape(area["check"])}</p>
        {course_next_step}
        <p><a class="action-link" href="#zweite-aufgabe">Zweite Arbeitsprobe öffnen</a></p>
      </section>
      <section id="zweite-aufgabe" class="exercise topic-task"><h2>{escape(follow_up["title"])}</h2>
        <p>{escape(follow_up["task"])}</p>{copyable_data(follow_up["data"], "zweite-ausgangsdaten")}
        <details><summary>Ergebnis abgleichen</summary><p>{escape(follow_up["result"])}</p></details>
      </section>
    </article>
    <section class="topic-courses topic-area-courses" id="kurse"><div class="wrap section">
      <h2>Passende Udemy-Kurse für diese Aufgaben</h2>{courses}
      <p><a class="action-link" href="{COMPARISON}?kurse={','.join(area["courses"])}">Diese Kurse im Detail vergleichen</a></p>
      <h3>Weitere kostenlose Arbeitsproben</h3>{related}
    </div></section>"""
    return page(title, description, path, body, [
        {"@type": "LearningResource", "@id": canonical + "#aufgabe", "url": canonical + "#aufgabe",
         "name": area["taskTitle"], "description": area["task"], "inLanguage": "de",
         "isAccessibleForFree": True, "learningResourceType": "Übungsaufgabe",
         "author": {"@type": "Organization", "@id": ORG, "name": BRAND},
         "datePublished": published, "dateModified": updated,
         "associatedMedia": {"@type": "MediaObject", "contentUrl": ORIGIN + data_file, "encodingFormat": "text/csv"}},
        item_list(selected), crumb_data([*ancestors, (area["label"], path)]),
    ], image=area["image"], styles=("/assets/arbeitsbereiche.css", "/assets/themen.css"), script="/assets/uebung.js",
        article_dates=(published, updated))


def render_topic(key, topic, courses, topics):
    matching = [course for course in courses if course["topic"] == key]
    order = {slug: pos for pos, slug in enumerate(topic["picks"])}
    matching.sort(key=lambda course: order.get(course["slug"], len(order)))
    picks = [course for course in matching if course["slug"] in order][:3]
    visible_courses = matching[:CATALOG_PAGE_SIZE]
    show_all = len(matching) > len(visible_courses)
    listing_title = f"{len(matching)} Kurse im Überblick"
    more_courses = ""
    if show_all:
        rest = matching[len(visible_courses):]
        more_courses = (f'<details class="topic-more"><summary>{len(rest)} '
                        f'{"weitere Kurse" if len(rest) > 1 else "weiteren Kurs"} anzeigen</summary>'
                        + course_list(rest) + '</details>')
    listing_link = (f'/kurse/?thema={key}', "Im Katalog filtern") if show_all else ("/kurse/", "Zum ganzen Kurskatalog")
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
    demos = as_list([
        f'<a href="{watch_path(course)}">{escape(course["video"]["title"])}</a>'
        for course in matching if course["video"]
    ], css="text-links")
    first = next(iter(picks or matching), None)
    learning = ""
    if first:
        sample = absolute_sample_path(first, first["evidence"])
        sample_route = sample.partition("#")[0]
        if sample_route.startswith(PRACTICE):
            solution_id = "loesung"
        elif sample_route.startswith("/artikel/"):
            solution_id = "soll-ergebnis"
        else:
            solution_id = "praxis-ergebnis" if first["lesson_example"].get("basedOnPractice") else "mitmach-ergebnis"
        second = next((course for course in matching if course is not first), None)
        next_course = (f'<p><a href="{course_path(second)}">Vertiefung: {escape(second["title"])}</a></p>'
                       if second else '<p><a href="/kurse/">Zum vollständigen Katalog</a></p>')
        learning = f"""<section class="wrap section" id="lernfolge">
          <h2>Mit einer Aufgabe beginnen</h2>
          <ol class="topic-path">
            <li class="topic-task"><a href="{sample}">Arbeitsprobe mit Ausgangsdaten</a></li>
            <li class="topic-solution"><a href="{sample_route}#{solution_id}">Musterlösung und Prüfweg</a></li>
            <li class="topic-courses"><a href="{course_path(first)}">Kursinhalt und Voraussetzungen</a></li>
          </ol>
          {next_course}
        </section>"""
    task_link = (f'<nav class="hero-links topic-actions" aria-label="Arbeitsprobe und Kurse">'
                 f'<a class="button" href="{sample}">Arbeitsprobe starten</a>'
                 '<a class="action-link" href="#themen-kurse">Passende Kurse ansehen</a>'
                 f'<a class="action-link" href="#alle-themenkurse">Alle {len(matching)} Kurse</a></nav>' if first else "")
    body = f"""    <section class="page-hero topic-heading"><div class="wrap">
      {breadcrumb(ancestors, topic["label"], current_class=f"topic-label {key}")}{lernfigur(key)}
      <h1>{escape(topic["title"])}</h1><p>{escape(topic["description"])}</p>
      {task_link}
    </div></section>
    {learning}
    <div class="wrap section topic-body topic-overview">
      <section class="prose"><h2>So steigst du ein</h2>{pathway}</section>
      <aside class="guide"><h2>Welcher Kurs passt zu dir?</h2><p>{escape(topic["choose"])}</p>{resources}</aside>
    </div>
    <div id="themen-kurse" class="topic-course-options">{render_course_options(picks, "Einstiege im direkten Vergleich")}</div>
    <section class="wrap section" id="themen-videos"><details><summary>Videos zu diesen Aufgaben</summary>{demos}</details></section>
    <section class="topic-courses" id="alle-themenkurse"><div class="wrap section">
      <div class="section-head"><h2>{listing_title}</h2><a class="action-link" href="{listing_link[0]}">{listing_link[1]}</a></div>
      <ul class="course-grid">{cards(visible_courses, topics, child_heading="h3")}</ul>{more_courses}
    </div></section>"""
    return page(topic["title"], topic["description"], path, body,
                [item_list(matching), crumb_data([*ancestors, (topic["label"], path)])],
                image=TOPIC_PREVIEWS.get(key, ""), styles=("/assets/themen.css",))


def referral_url(course):
    return f'{UDEMY}{course.get("udemySlug", course["slug"])}/?referralCode={course["referralCode"]}'


def course_booking_positions(course):
    positions = ("hero", "course_end", "mobile")
    return (*positions, "exercise") if course["lesson_example"] else positions


def booking_link(course, position, css="button buy", label="Kurs und Preis auf Udemy ansehen"):
    accessible_name = f' aria-label="{escape(label + " · " + course["title"])}"' if position == "comparison" else ""
    return (f'<a class="{css}" href="{escape(referral_url(course))}" rel="sponsored" '
            f'data-udemy-course="{course["slug"]}" data-cta-position="{position}"{accessible_name}>'
            f'{escape(label)}</a>')


DISCLOSURE = '<p class="booking-note">Bei einem Kauf über diesen Link erhalten wir eine Provision von Udemy.</p>'


def video_poster(video):
    return f'/assets/vorschauen/{video["file"].removesuffix(".mp4")}.jpg'


def video_player(course, *, preload="none", video_id=""):
    video = course["video"]
    poster = video_poster(video)
    if not (ROOT / poster.lstrip("/")).is_file():
        raise ValueError(f"Vorschaubild fehlt: {poster}")
    src = "/assets/vorschauen/"
    portrait = ' class="portrait-video"' if video["height"] > video["width"] else ""
    anchor = f' id="{video_id}"' if video_id else ""
    player = (
        f'<video{anchor}{portrait} controls playsinline preload="{preload}" width="{video["width"]}" height="{video["height"]}" '
        f'poster="{poster}" aria-label="{escape(video["title"])}">'
        f'<source src="{src + video["file"]}" type="video/mp4">'
        f'<track src="{src + video["captions"]}" kind="captions" srclang="de" label="Deutsch" default></video>'
    )
    return player


def watch_path(course):
    return f'/vorschauen/{course["slug"]}/'


def article_video_path(video):
    return f'/videos/{video["slug"]}/'


def article_video_poster(video):
    return f'/artikel/{video["article"]}/video-vorschau.jpg'


def article_video_player_url(video):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video["id"]):
        raise ValueError(f'Ungültige YouTube-ID für {video["slug"]}')
    return "https://www.youtube-nocookie.com/embed/" + video["id"]


def copyable_data(data, target_id, *, label="Ausgangsdaten"):
    return (
        f'<pre id="{target_id}" class="sample" tabindex="0" aria-label="{escape(label)}">{escape(data)}</pre>'
        f'<button type="button" class="reset-button copy-data" data-copy="{target_id}" hidden>{escape(label)} kopieren</button>'
        f'<span id="{target_id}-status" class="data-status" role="status"></span>'
    )


def practice_share(path, tracked_course=""):
    href = escape(ORIGIN + path)
    tracking = f'data-copy-course="{escape(tracked_course)}"' if tracked_course else "data-copy-untracked"
    return (
        '<details class="exercise-share"><summary>Arbeitsprobe teilen</summary>'
        f'<p><a id="arbeitsproben-link" href="{href}">{href}</a></p>'
        '<button type="button" class="reset-button" data-copy="arbeitsproben-link" data-copy-kind="link" '
        f'{tracking} hidden>Link kopieren</button>'
        '<p id="arbeitsproben-link-status" role="status"></p></details>'
    )


def practice_share_image(course, variant=""):
    path = f'/assets/teilung/arbeitsprobe-{course["slug"]}{variant}.jpg'
    return path if (ROOT / path.lstrip("/")).is_file() else ""


def outline_link(course, title, *, from_guide=False):
    chapter = next(item for item in course["detail"]["outline"] if item["title"] == title)
    prefix = course_path(course) if from_guide else ""
    return f'<a href="{prefix}#{chapter["anchor"]}">{escape(title)}</a>'


def render_lesson_example(course, *, figure="", next_task=""):
    example = course["lesson_example"]
    if not example:
        return ""
    guide = example.get("guidePath")
    guide_link = f'<p><a href="{escape(guide)}">Ausführliche Praxisanleitung</a></p>' if guide else ""
    download_link = ""
    if download := example.get("download"):
        filename, label = download
        download_link = f'<p><a href="/assets/uebungen/{escape(filename)}" download>{escape(label)}</a></p>'
    chapter = example.get("chapter") or next(
        (item for item in course["detail"]["outline"] if item["title"] == course["practice_chapter"]),
        course["detail"]["outline"][0],
    )
    practice = example.get("basedOnPractice")
    legacy = '<span id="praxisbeispiel"></span>' if practice else ""
    result_alias = '<span id="mitmach-ergebnis"></span>' if practice else ""
    result_id = "praxis-ergebnis" if practice else "mitmach-ergebnis"
    sample_url = absolute_sample_path(course, course["evidence"])
    sample_access = course["sample_access"] if sample_url.startswith(course_path(course) + "#") else DEFAULT_SAMPLE_ACCESS
    if practice:
        extension = course["detail"]["practice"]["extension"]
        counterexample = f'''<section aria-labelledby="gegenprobe"><h3 id="gegenprobe">Gegenprobe</h3>
            <p>{escape(extension["task"])}</p>
            <details><summary>Erwartetes Ergebnis anzeigen</summary><p>{escape(extension["check"])}</p></details>
          </section>'''
    else:
        counterexample = f'<h3>Gegenprobe</h3><p>{escape(example["counterexample"])}</p>'
    return f"""
        <section class="exercise" id="mitmachbeispiel">
          {legacy}
          <h2>{escape(example["title"])}</h2><p>{escape(example["intro"])}</p>
          <p class="sample-access">{escape(sample_access)}</p>
          <h3>Ausgangsdaten</h3>{copyable_data(example["input"], "kurs-ausgangsdaten")}{download_link}
          <h3>Aufgabe</h3>{plain_list(example["steps"], "ol", "goals")}
          <p><a class="action-link" href="#{result_id}">Zur Musterlösung</a></p>
          {figure}{result_alias}
          <details id="{result_id}"><summary>Eigenes Ergebnis mit der Musterlösung abgleichen</summary>
            <p>{escape(example["result"])}</p>
            <p><a class="action-link" href="#nach-arbeitsprobe">Im passenden Kurs weiterüben</a></p>
          </details>
          {counterexample}{guide_link}{next_task}{practice_share(course_path(course) + "#mitmachbeispiel")}
          <section class="chapter-bridge" id="nach-arbeitsprobe">
            <h3>Im Kurs weiterüben</h3>
            <p>{outline_link(course, chapter["title"])}</p><p>{escape(chapter["copy"])}</p>
            {practice_course_format(course)}
            <div class="course-end" data-inline-booking>{booking_link(course, "exercise", "button button-dark")}{DISCLOSURE}</div>
          </section>
        </section>"""


def related_courses(course, courses):
    if course.get("related_ids"):
        by_id = {int(item["id"]): item for item in courses}
        return [by_id[item] for item in course["related_ids"]]
    # New courses can go live before editorial pairings exist.
    tasks = course["tasks"].keys()
    ignore = {"mit", "und", "von", "zur", "eine", "einen", "einer", "fur", "auf", "oder", "prufen", "bauen"}
    terms = set(course["slug"].split("-")) - ignore

    def relevance(other):
        return (
            len(tasks & other["tasks"].keys()),
            4 * len(terms.intersection(other["slug"].split("-")))
            + 3 * len(set(course["tools"]) & set(other["tools"]) - {"andere"})
            + 2 * (course["topic"] == other["topic"])
            + (course["level"] == other["level"]),
        )

    matches = [
        (relevance(other), other) for other in courses if other["id"] != course["id"]
    ]
    ranked = [other for (common, score), other in
              sorted(matches, key=lambda match: (-match[0][0], -match[0][1], match[1]["slug"]))
              if common or score >= 2]
    return ranked[:2]


def render_course_options(courses, heading, *, compared_course=None):
    if not courses:
        return ""
    rows = []
    for candidate in courses:
        duration = candidate["detail"].get("durationMinutes")
        level = LEVELS[candidate["level"]]
        facts = f'{level} · {duration_text(duration)} Video' if duration else level
        rows.append(
            '<li><div class="option-facts">' + escape(facts) + '</div>'
            f'<h3><a href="{course_path(candidate)}">{escape(candidate["title"])}</a></h3>'
            f'<p>{escape(candidate["goals"][0])}</p></li>'
        )
    comparable = ([compared_course] if compared_course else []) + courses
    pair = ",".join(item["slug"] for item in comparable)
    link = (f'<p><a class="action-link" href="{COMPARISON}?kurse={pair}">Diese Kurse im Detail vergleichen</a></p>'
            if len(comparable) >= 2 else "")
    wrapper = "course-options" if compared_course else "wrap course-options"
    return (
        f'<section class="{wrapper}"><h2>{escape(heading)}</h2>'
        f'<ul class="option-grid">{"".join(rows)}</ul>{link}</section>'
    )


def comparison_links(questions):
    return as_list([
        f'<a href="{COMPARISON}?kurse={",".join(item["courses"])}">{escape(item["question"])}</a>'
        f'<p>{escape(item["explanation"])}</p>'
        for item in questions
    ], css="comparison-questions")


def feedback_form(action, question, options, course=""):
    choices = "".join(
        f'<option value="{value}">{escape(label)}</option>' for value, label in options
    )
    return f"""<form class="learning-feedback" data-feedback="{action}" data-course="{course}" hidden>
  <label for="{action}">{escape(question)}</label>
  <div class="feedback-controls"><select id="{action}" required><option value="">Antwort auswählen</option>{choices}</select>
  <button type="submit" class="reset-button">Antwort senden</button></div>
  <small>Freiwillig. Die Antwort wird mit erlaubter Statistik ohne Freitext gezählt.</small>
  <p data-feedback-status role="status"></p>
</form>"""


def learning_path(way):
    return LEARNING + way["slug"] + "/"


def render_learning_index(ways, by_slug, cases):
    title = "Kostenlose KI-Übungen und Lernwege"
    description = "Prüfe eine Quelle, werte eine Tabelle aus oder entwirf einen Python-Test. Starte mit einer kostenlosen Übung und wähle danach deinen Kurs."
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb([("Startseite", "/")], "Lernwege")}{lernfigur("themen")}
<h1>{title}</h1><p>{description}</p></div></section>
{lernpfade.wege(ways, by_slug, cases)}"""
    return page(title, description, LEARNING, body, [
        collection_page(LEARNING, title, description, [(learning_path(way), way["label"]) for way in ways]),
        crumb_data([("Startseite", "/"), ("Lernwege", LEARNING)]),
    ], styles=("/assets/lernpfade.css",))


def render_learning_way(way, by_slug, cases):
    path = learning_path(way)
    if not (ROOT / "assets" / "uebungen" / way["file"]).is_file():
        raise ValueError(f'Übungsdatei fehlt: {way["slug"]}')
    correct = way["correct"].split(",")
    multiple = len(correct) > 1
    valid = set(correct) <= way["answers"].keys() if multiple else set(way["answers"]) == {"a", "b", "c"} and correct[0] in way["answers"]
    if not valid:
        raise ValueError(f'Ungültige Aufgabe: {way["slug"]}')
    input_attributes = 'type="checkbox"' if multiple else 'type="radio" required'
    options = "".join(
        f'<label class="quiz-option"><input {input_attributes} name="answer" value="{value}"> {escape(answer[0])}</label>'
        for value, answer in way["answers"].items()
    )
    legend = "Markiere alle fehlerhaften Zeilen" if multiple else "Wähle die passende Antwort"
    solution = escape(way["solution"] if multiple else way["answers"][correct[0]][1])
    answers = json.dumps({key: value[1] for key, value in way["answers"].items()}, ensure_ascii=False).replace("<", "\\u003c")
    steps = []
    for label, slug in zip(("Einstieg", "Nächste Stufe", "Vertiefung"), way["courses"], strict=True):
        course = by_slug[slug]
        steps.append(
            f'<strong>{label}</strong> · <a data-journey="learning_course" href="{course_path(course)}">{escape(course["title"])}</a>'
            f'<p>{escape(course["goals"][0])}</p>'
        )
    compare = ",".join(way["courses"])
    next_course = by_slug[way["courses"][0]]
    ancestors = [("Startseite", "/"), ("Lernwege", LEARNING)]
    preview = f'<details><summary>Testdaten vor dem Download ansehen</summary><pre class="sample">{escape(way["preview"])}</pre></details>' if way.get("preview") else ""
    variation = f'<details><summary>Zweite Variante ausprobieren</summary><p>{escape(way["variation"][0])}</p><details><summary>Soll-Ergebnis öffnen</summary><p>{escape(way["variation"][1])}</p></details></details>' if way.get("variation") else ""
    download = ROOT / "assets" / "uebungen" / way["file"]
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, way["label"])}{lernfigur(by_slug[way["courses"][0]]["topic"])}
<h1>{escape(way["title"])}</h1><p>{escape(way["result"])}</p></div></section>
<article class="wrap section prose learning-prose">
  <section class="exercise" id="aufgabe" aria-labelledby="aufgabe-titel">
    <h2 id="aufgabe-titel">Probier es selbst aus</h2><p>{escape(way["task"])}</p>
    <details><summary>Hinweis anzeigen</summary><p>{escape(way["hint"])}</p></details>
    <form class="exercise-quiz" data-correct="{way["correct"]}" data-solution="{solution}" hidden>
      <fieldset><legend>{legend}</legend>{options}</fieldset>
      <button type="submit" class="button button-dark">Antwort prüfen</button>
      <p data-quiz-result role="status"></p>
      <button type="button" class="reset-button" data-quiz-retry hidden>Erneut versuchen</button>
    </form>
    <script type="application/json" id="antworten">{answers}</script>
    <details id="loesung"><summary>Musterlösung ansehen</summary><p>{solution}</p></details>
    {variation}
    <div class="compare-actions" data-learning-progress hidden>
      <button type="button" class="reset-button" data-remember-learning>Auf diesem Gerät merken</button>
      <button type="button" class="reset-button" data-reset-learning hidden>Fortschritt löschen</button>
      <button type="button" class="reset-button" data-export-learning hidden>Prüfergebnis als Text speichern</button>
      <span role="status" data-learning-status></span>
    </div>
    <div class="quiz-next" data-quiz-next hidden>
      <p><strong>Dein nächster Schritt.</strong> {escape(next_course["goals"][0])}</p>
      <a class="button button-dark" data-journey="learning_course" href="{course_path(next_course)}">Zum passenden Kurs</a>
    </div>
    {feedback_form("learning_feedback", "Konntest du die Aufgabe danach selbst lösen?", (
        ("self_solved", "Ja, ohne Hilfe"), ("solved_with_help", "Ja, mit Hinweis"), ("unclear_task", "Die Aufgabe war unklar"),
        ("unclear_solution", "Ich verstehe die Lösung noch nicht")))}
  </section>
  <section id="material"><h2>Arbeitsmaterial für die nächste Aufgabe</h2>
    <p><a data-journey="resource_open" href="/assets/uebungen/{escape(way["file"])}" download>{escape(way["fileLabel"])}</a>
    · {download.stat().st_size} Bytes
    · <a href="{escape(way["guide"])}">Ausführliche Praxisanleitung</a></p>
    {preview}
    <p><a href="/hilfe/#material">Hilfe bei einer fehlenden oder beschädigten Datei</a></p>
  </section>
  <section id="transfer"><h2>Übertrage die Methode auf deinen Alltag</h2><p>{escape(way["transfer"])}</p>
    <p><a href="{path}#transfer">Direktlink zu dieser Aufgabe</a></p>
    {practice_links(cases, "An einem ausführlichen Fall weiterüben")}
  </section>
  <section id="weiterlernen"><h2>Passende Kurse auf Udemy</h2>
    {as_list(steps, "ol", "steps")}
    <p><a class="button button-dark" data-journey="compare_open" href="{COMPARISON}?kurse={compare}">Diese Kurse vergleichen</a></p>
  </section>
  <section class="teaching-sheet" id="unterricht"><h2>Arbeitsblatt für Weiterbildung und Unterricht</h2>
    <p><strong>Zeit:</strong> etwa 30 Minuten. 5 Minuten zum Einstieg, 15 Minuten für die Aufgabe, 10 Minuten zum Besprechen.</p>
    <p>{escape(way["teaching"])}</p><p><strong>Aufgabe:</strong> {escape(way["task"])}</p>
    <p class="print-solution"><strong>Musterlösung:</strong> {solution}</p>
    <p>Original und aktuelle Fassung unter {ORIGIN + path}</p>
    <p>Dieses Arbeitsblatt darf mit Quellenangabe in der Weiterbildung verwendet werden.</p>
    <button type="button" class="reset-button" data-print-worksheet="exercise" hidden>Aufgabe drucken</button>
    <button type="button" class="reset-button" data-print-worksheet="solution" hidden>Musterlösung drucken</button>
  </section>
</article>"""
    return page(way["title"], way["description"], path, body,
                [{"@type": "LearningResource", "@id": ORIGIN + path + "#aufgabe", "url": ORIGIN + path,
                  "name": way["title"], "description": way["description"], "teaches": way["result"],
                  "inLanguage": "de", "learningResourceType": "Übungsaufgabe", "isAccessibleForFree": True,
                  "isPartOf": {"@id": ORIGIN + LEARNING}, "publisher": {"@id": ORG},
                  "associatedMedia": {"@type": "MediaObject", "name": way["fileLabel"],
                                      "contentUrl": ORIGIN + "/assets/uebungen/" + way["file"]}},
                 crumb_data([*ancestors, (way["label"], path)])], script="/assets/lernen.js")


def render_help():
    title = "Anbieter, Udemy-Buchung und Kontakt"
    description = "Dominik Schuller betreibt KI-Pflichtschulung und unterrichtet die Kurse. Arbeitsproben sind frei zugänglich. Buchung und Zahlung laufen über Udemy."
    ancestors = [("Startseite", "/")]
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, "Hilfe")}
<h1>{title}</h1><p>{description}</p>
<p><a href="#anbieter">Betreiber und Kontakt prüfen</a> · <a href="#buchung">So buchst du einen Kurs</a></p></div></section>
<article class="wrap section prose learning-prose">
  <section id="anbieter"><h2>Wer betreibt KI-Pflichtschulung?</h2>
    <p>{INSTRUCTOR} ist Betreiber dieser Website und Dozent der hier angebotenen Udemy-Kurse.</p>
    <ul class="text-links">
      <li><a href="/impressum.html">Vollständiges Impressum und Anschrift</a></li>
      <li><a href="/dozent/">Dozent und Lehrmethode auf dieser Website</a></li>
      <li><a href="{PROFILE}">Öffentliches Dozentenprofil bei Udemy</a></li>
      <li><a href="{YOUTUBE_CHANNEL}">Öffentliche Kursvorschauen auf YouTube</a></li>
      <li><a href="mailto:kontakt@ki-pflichtschulung.online">kontakt@ki-pflichtschulung.online</a></li>
    </ul>
    <p>Bei Udemy findest du auch die dort veröffentlichten Bewertungen, zum Beispiel auf der
      <a href="{UDEMY}eu-ai-act-ki-schulung-pflichtwissen-praxis/">Kursseite zum EU AI Act</a>.</p>
    <p>KI-Pflichtschulung ist der Name dieses Lernangebots. Ob und welche Maßnahmen zur KI-Kompetenz für einen konkreten Einsatz nötig sind, erläutert die
      <a href="https://digital-strategy.ec.europa.eu/en/faqs/ai-literacy-questions-answers">Europäische Kommission</a>.
      Unsere Kurse sind freiwillige Lernangebote. Auf dieser Website gibt es keinen Verkauf separater Zertifikate.</p>
  </section>
  <section id="kurswahl-hilfe"><h2>Welcher Kurs passt?</h2><p>Starte mit der <a href="/kurse/#kurswahl">geführten Kurswahl</a>,
  <a href="{COMPARISON}">vergleiche die Voraussetzungen</a> oder probiere eine <a href="{LEARNING}">freie Aufgabe</a> aus.
  Wenn du zwischen zwei Kursen schwankst, <a href="mailto:kontakt@ki-pflichtschulung.online?subject=Frage%20zur%20Kurswahl">schreib uns zur Kurswahl</a> und nenne deine Aufgabe, die Kursnamen und deine Vorkenntnisse.</p></section>
  <section id="material"><h2>Eine Übungsdatei fehlt?</h2><p>Material zur freien Aufgabe steht auf dem jeweiligen Lernweg. Zu einem gebuchten Kurs findest
  du die dort angebotenen Ressourcen in der betreffenden Lektion auf Udemy. Melde einen defekten Website-Link über den
  <a href="mailto:kontakt@ki-pflichtschulung.online?subject=Fehlende%20%C3%9Cbungsdatei">Website-Kontakt für Übungsdateien</a> und nenne Seite und Dateiname. Viele Dateien findest du auch gesammelt im <a href="{MATERIALS}">Unterrichtsmaterial</a>.</p></section>
  <section id="buchung"><h2>Kauf, Bezahlung und Zugang</h2>
    <p>Die <a href="{PRACTICE}">kostenlosen Arbeitsproben</a> kannst du ohne Kursbuchung und ohne Konto auf dieser Website nutzen.
    Preis, Zahlung und Kurszugang verwaltet Udemy. Die Kurslinks führen zu <strong>udemy.com</strong>.
    Bei einer Buchung über einen Empfehlungslink erhalten wir eine Provision von Udemy.</p>
    <ul class="text-links">
      <li><a href="https://www.udemy.com/home/my-courses/learning/">Meine Kurse auf Udemy öffnen</a></li>
      <li><a href="https://support.udemy.com/hc/de/articles/1500010880021">Kaufkonto überprüfen, wenn ein Kurs fehlt</a></li>
      <li><a href="https://support.udemy.com/hc/de/articles/235652488">Bei Udemy den Status einer Erstattung klären</a></li>
      <li><a href="https://support.udemy.com/hc/de/articles/229233387">Eine Inhaltsfrage im Udemy-Kurs stellen</a></li>
    </ul>
  </section>
</article>"""
    return page(title, description, HELP, body, [
        {"@type": "AboutPage", "name": title, "url": ORIGIN + HELP, "inLanguage": "de",
         "mainEntity": {"@type": "Organization", "@id": ORG, "name": BRAND, "url": ORIGIN + "/",
                        "founder": {"@type": "Person", "@id": PERSON, "name": INSTRUCTOR,
                                    "url": ORIGIN + "/dozent/", "sameAs": [PROFILE]}}},
        crumb_data([*ancestors, ("Hilfe", HELP)]),
    ])


def render_practice_index(cases, courses, topics):
    title = "Kostenlose KI-Übungen mit Lösungen"
    description = (f"Probiere {len(courses)} Aufgaben mit Beispieldaten aus. Vergleiche Excel-Listen, "
                   "prüfe Quellen mit NotebookLM oder teste Python-Code. Ohne Anmeldung auf dieser Website.")
    by_path = {practice_path(case): case for case in cases}
    materials = {}
    for _, label, target, terms in read_json("suchmaterial.json"):
        materials.setdefault(target.partition("#")[0], []).extend([label, terms])
    cards = as_list([
        f'<a href="{practice_path(case)}">'
        f'{escape(case["title"])}</a><button hidden type="button" data-fall="{case["slug"]}" '
        f'data-motiv="{case["topic"]}" aria-expanded="false" aria-controls="selbst-pruefen">Kurztest starten</button>'
        for case in cases
    ], css="example-grid")
    groups = []
    for key, topic in topics.items():
        items = []
        for course in courses:
            if course["topic"] != key:
                continue
            href = absolute_sample_path(course, course["evidence"])
            tools = " · ".join(TOOLS[tool] for tool in course["tools"])
            route = href.partition("#")[0]
            tags = list(materials.get(route, []))
            if case := by_path.get(route):
                tags.extend([case["title"], case["description"], case["quickCheck"]["title"], route.split("/")[-2]])
            extras = f' data-terms="{escape(" ".join(tags))}"' if tags else ""
            items.append(
                f'<li data-practice-item data-tools="{" ".join(course["tools"])}" data-level="{course["level"]}"{extras}>'
                f'<a href="{escape(href)}" data-practice-library-course="{course["slug"]}">{escape(course["practice_title"])}</a>'
                f'<p>{escape(tools)} · {escape(LEVELS[course["level"]])}</p>'
                f'<p class="practice-library-course">{escape(course["title"])}</p></li>'
            )
        if items:
            groups.append(f'<section data-practice-group data-motiv="{key}"><h2>{escape(topic["label"])}</h2><ul>{"".join(items)}</ul></section>')
    tools = "".join(f'<option value="{key}">{escape(label)}</option>' for key, label in TOOLS.items())
    levels = "".join(f'<option value="{key}">{escape(label)}</option>' for key, label in LEVELS.items())
    body = f"""<section class="page-hero practice-hero"><div class="wrap">{breadcrumb([("Startseite", "/")], "Praxisfälle")}{lernfigur("daten")}
      <h1>{title}</h1><p>Übe ohne Anmeldung mit Beispieldaten und vergleiche dein Ergebnis mit der Musterlösung.</p>
      <nav class="hero-links" aria-label="Übungen und Material"><a href="#praxisfaelle">Zu den {len(cases)} Praxisfällen</a>
        <a href="{MATERIALS}">Arbeitsblätter herunterladen</a>
        <a href="{BELEG_TOOL}">Rechnungsprüfung üben</a>
        <a href="#weitere-werkzeuge">Alle Werkzeuge und KI-Test</a></nav></div></section>
    <section class="wrap section practice-index" aria-label="Praxisfälle">
      <form class="filters practice-filters" id="praxis-filter" role="search" aria-label="Arbeitsproben filtern" hidden>
        <div><label for="praxis-aufgabe">Aufgabe suchen</label><input id="praxis-aufgabe" name="aufgabe" type="search" maxlength="160" placeholder="z. B. Excel-Listen oder Quellen"></div>
        <div><label for="praxis-werkzeug">Werkzeug</label><select id="praxis-werkzeug" name="werkzeug"><option value="">Alle Werkzeuge</option>{tools}</select></div>
        <div><label for="praxis-niveau">Niveau</label><select id="praxis-niveau" name="niveau"><option value="">Alle Niveaus</option>{levels}</select></div>
        <button type="reset" class="reset-button">Filter zurücksetzen</button>
      </form>
      <section class="practice-cases" id="praxisfaelle">
        <h2>Mit einem Praxisfall starten</h2>
        <div id="selbst-pruefen" hidden></div>{cards}
      </section>
      <section class="mehr-werkzeuge" aria-labelledby="weitere-werkzeuge">
        <h2 id="weitere-werkzeuge">Mit einem kostenlosen Werkzeug weiterarbeiten</h2>
        <p><a href="{material.TOOLS}">Alle 14 Werkzeuge und Übungen</a> · <a href="{material.STUDY}">Wie gut prüfen kleine KI-Modelle Bürodaten?</a>
        · <a href="{material.PATH}">20 Arbeitsblätter mit Lösungen</a></p>
        <ul class="text-links">
          <li><a href="/werkzeuge/projektuebergabe/">Projektübergabe mit Belegen erstellen und als Text speichern</a></li>
          <li><a href="/werkzeuge/n8n-wiederanlauf/">n8n nach einem Abbruch ohne Doppelungen neu starten</a></li>
        </ul>
      </section>
      <p class="result-count" id="praxis-anzahl" role="status">{len(courses)} Arbeitsproben</p>
      <div class="practice-library" id="praxis-aufgaben">{"".join(groups)}</div>
      <p><a href="{CSV_TOOL}">Eigene CSV-Dateien im Browser abgleichen</a>
      · <a href="{BELEG_TOOL}">Rechnung mit Bestellung und Wareneingang abgleichen</a>
      · <a href="{MATERIALS}">Arbeitsblätter für Unterricht und Weiterbildung</a>
      · <a href="{GLOSSARY}">Prüfbegriffe nachschlagen</a> · <a href="{EDITORIAL}">So prüfen wir die Beispiele</a>
      · <a href="{PRACTICE_FEED}">Neue Fälle als Atom-Feed abonnieren</a></p>
    </section>"""
    collection = ORIGIN + PRACTICE
    return page(title, description, PRACTICE, body, [
        {"@type": "CollectionPage", "@id": collection, "name": title, "url": collection,
         "inLanguage": "de", "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i, "url": ORIGIN + practice_path(case), "name": case["title"]}
             for i, case in enumerate(cases, 1)
         ]}},
        crumb_data([("Startseite", "/"), ("Praxisfälle", PRACTICE)]),
    ], script="/assets/praxisfilter.js", styles=("/assets/praxisfilter.css",), feed=True)


def material_zip():
    buffer = BytesIO()
    prefix = "KI-Unterrichtsmaterial"
    readme = [
        "KI-Unterrichtsmaterial für den Berufsalltag",
        "KI-Pflichtschulung", f"Stand {MATERIAL_UPDATED}", ORIGIN + MATERIALS, "",
        MATERIAL_USAGE, "Originalseite zum Quellen-Arbeitsblatt:", ORIGIN + "/artikel/notebooklm-quellen-pruefen/", "",
    ]
    stamp = (*date.fromisoformat(MATERIAL_UPDATED).timetuple()[:3], 0, 0, 0)
    practice = {case["slug"]: case for case in read_json("praxisfaelle.json")}
    solution_cases = {"excel": EXCEL_PRACTICE, "python": "ki-generierten-python-csv-import-pruefen"}
    with ZipFile(buffer, "w") as archive:
        for key, title, summary, url, files in MATERIAL_ITEMS:
            readme.extend((title, summary, ORIGIN + url, ", ".join(files), ""))
            for filename in files:
                data = (ROOT / "assets" / "uebungen" / filename).read_bytes()
                archive.writestr(ZipInfo(f"{prefix}/{key}/{filename}", stamp), data)
            if key in solution_cases:
                case = practice[solution_cases[key]]
                solution = "\n".join([
                    case["title"], "", case["task"], "",
                    *(" | ".join(row) for row in case["rows"]),
                    "", ORIGIN + practice_path(case) + "#loesung", "",
                ])
                archive.writestr(ZipInfo(f"{prefix}/{key}/Musterloesung.txt", stamp), solution.encode("utf-8"))
        archive.writestr(ZipInfo(f"{prefix}/START-HIER.txt", stamp), "\n".join(readme).encode("utf-8"))
    return buffer.getvalue()


def guide_package_path(guide):
    return f'/assets/uebungen/{guide["slug"]}-uebungspaket.zip'


def guide_package_updated(guide):
    return guide.get("packageUpdated", guide["updated"])


def guide_package(guide):
    buffer = BytesIO()
    url = f'{ORIGIN}/artikel/{guide["slug"]}/'
    updated = guide_package_updated(guide)
    stamp = (*date.fromisoformat(updated).timetuple()[:3], 0, 0, 0)
    with ZipFile(buffer, "w") as archive:
        files = {
            "Aufgabe.txt": "\n".join([guide["title"], f"Stand {updated}", url, "",
                                        *(f"{title}\n{copy}\n" for title, copy in guide["steps"])]),
            "Ausgangsdaten.txt": guide["sample"],
            "Musterloesung.txt": "\n\n".join((guide["result"], guide["pitfall"], url + "#soll-ergebnis")),
            "Weiterlernen.txt": "\n".join((url, ORIGIN + "/kurse/" + guide["course"] + "/", MATERIAL_USAGE)),
        }
        for name, content in files.items():
            archive.writestr(ZipInfo(name, stamp), (content.rstrip() + "\n").encode())
    return buffer.getvalue()


def render_materials(guides):
    title = "KI-Unterrichtsmaterial mit Aufgaben und Lösungen"
    description = "Vier kostenlose Unterrichtsmaterialien zu Excel, Quellenprüfung, Python-CSV-Import und KI-Kompetenz. Mit Testdaten, Lösungen und Vorlagen zum Download."
    sections = []
    items = []
    for key, label, summary, url, files in MATERIAL_ITEMS:
        usage = (
            'Für Unterricht und Weiterbildung kopierbar und anpassbar. Bei der Weitergabe KI-Pflichtschulung '
            'und die <a href="/artikel/notebooklm-quellen-pruefen/">Originalseite</a> nennen.'
            if key == "quellen" else f'Zum Ausprobieren herunterladen. Zum Weitergeben <a href="{url}">die öffentliche Aufgabenseite verlinken</a>.'
        )
        downloads = as_list([
            f'<a href="/assets/uebungen/{escape(filename)}" download>{escape(filename)}</a>' for filename in files
        ], css="text-links")
        sections.append(f'<section id="{key}"><h2>{escape(label)}</h2><p>{escape(summary)}</p>'
                        f'<p><a href="{url}">Aufgabe und Lösung öffnen</a></p>{downloads}<p>{usage}</p></section>')
        items.append({"@type": "ListItem", "position": len(items) + 1, "name": label, "url": ORIGIN + url})
    ancestors = [("Startseite", "/"), ("Praxisfälle", PRACTICE)]
    package_links = as_list([
        f'<a href="{guide_package_path(guide)}" download>{escape(guide["title"])} (ZIP)</a>'
        f' · <a href="/artikel/{guide["slug"]}/">Arbeitsprobe öffnen</a>'
        for guide in guides if guide.get("package")
    ], css="text-links")
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, "Unterrichtsmaterial")}
      <h1>{title}</h1><p>{description}</p></div></section>
    <article class="wrap section prose learning-prose">
      <p><a class="button button-dark" href="{MATERIAL_DOWNLOAD}" download>Alle vier Materialien als ZIP laden</a></p>
      <p class="guide-byline">Von <a href="/dozent/">{INSTRUCTOR}</a> · Sammelpaket vom {visible_date(MATERIAL_UPDATED, include_year=True)}</p>
      <p>Für den Unterricht gibt es außerdem <a href="{material.PATH}">20 Arbeitsblätter mit separatem Lösungsheft</a>,
      <a href="{material.PATH}#schaubilder">15 Schaubilder</a> und ein <a href="{material.PHYSICS}">Experiment mit Messdaten in Excel</a>.</p>
      {"".join(sections)}
      <section id="unterricht"><h2>Eine kurze Unterrichtseinheit planen</h2>
        <p>Die folgenden Übungen laufen direkt im Browser. Für eine Partnerarbeit kannst du jeweils 15 Minuten einplanen.</p>
        <ol class="steps">
          <li><strong>3 Minuten allein.</strong> Jede Person notiert, ob sie den vermeintlichen Treffer bestätigen würde.</li>
          <li><strong>8 Minuten zu zweit.</strong> Eine Person prüft die Daten, die andere sucht eine Zeile, die das Ergebnis widerlegen könnte.</li>
          <li><strong>4 Minuten gemeinsam.</strong> Zeigt die Fundstelle und sagt, welcher Beleg für eine Entscheidung noch fehlt.</li>
        </ol>
        <ul class="text-links">
          <li><a href="{EXCEL_PRACTICE_PATH}#import-test">Tabellenkalkulation</a> · Was passiert, wenn aus 0042 die Zahl 42 wird?</li>
          <li><a href="{BELEG_TOOL}">Rechnungswesen</a> · Wie kann sich ein Preisfehler in der Gesamtsumme verstecken?</li>
          <li><a href="{CSV_TOOL}">Datenprüfung</a> · Was verrät eine doppelte Artikelnummer über die Lieferung?</li>
        </ul>
        <p>Für eine nachvollziehbare Lösung nennt jedes Paar die betroffene Zeile, den Vergleichswert und die nächste Rückfrage.</p>
      </section>
      <section id="uebungspakete"><h2>Übungspakete nach Thema</h2>
        <p>Jedes Paket enthält Aufgabenblatt, Testdaten, Musterlösung und den passenden Kurslink.</p>
        {package_links}
      </section>
      <section id="nutzung"><h2>Material verwenden und weitergeben</h2><p>Für die <a href="{material.PATH}#nutzung">20 Arbeitsblätter und 15 Schaubilder</a> gelten die Hinweise der eigenen Sammlung.</p><p>{escape(MATERIAL_USAGE)}</p>
      <p><a href="/artikel/notebooklm-quellen-pruefen/">Originalseite zum Quellen-Arbeitsblatt</a></p>
      <h3>Die Sammlung verlinken</h3>
      <p>Zitiere die Sammlung als <a href="{ORIGIN}{MATERIALS}">„{title}“ von KI-Pflichtschulung</a>.</p>
      <p><a href="/assets/uebungen/unterricht-quellen.txt" download>Quellenangaben für Kursplan und Lernplattform herunterladen (TXT)</a></p></section>
    </article>"""
    return page(title, description, MATERIALS, body, [
        {"@type": "CollectionPage", "name": title, "url": ORIGIN + MATERIALS, "inLanguage": "de",
         "mainEntity": {"@type": "ItemList", "itemListElement": items}},
        crumb_data([*ancestors, ("Unterrichtsmaterial", MATERIALS)]),
    ])


def render_csv_tool():
    title = "Zwei CSV-Dateien online abgleichen"
    description = "Vergleiche CSV-, TSV- oder Excel-Dateien anhand einer Schlüsselspalte. Prüfe Dubletten, fehlende Einträge und Mengen lokal im Browser."
    ancestors = [("Startseite", "/"), ("Praxisfälle", PRACTICE)]
    samples = list(split_csv(ROOT / "assets" / "uebungen").values())
    sample_json = json.dumps(samples, ensure_ascii=False).replace("<", "\\u003c")
    fields = []
    for side in ("a", "b"):
        fields.append(f"""<fieldset data-csv-source>
          <legend>Liste {side.upper()}</legend>
          <label for="csv-file-{side}">CSV-, TSV- oder XLSX-Datei auswählen</label>
          <input id="csv-file-{side}" type="file" aria-describedby="csv-file-{side}-feedback" accept=".csv,.tsv,.xlsx,text/csv,text/tab-separated-values,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet">
          <p id="csv-file-{side}-feedback" data-file-feedback role="status"></p>
          <div hidden><label for="csv-sheets-{side}">Tabellenblatt</label>
          <select id="csv-sheets-{side}" aria-describedby="csv-file-{side}-feedback" data-sheets></select></div>
          <label for="csv-separator-{side}">Trennzeichen</label>
          <select id="csv-separator-{side}" data-separator>
            <option value="auto">Automatisch erkennen</option><option value="semicolon">Semikolon</option>
            <option value="comma">Komma</option><option value="tab">Tabulator</option>
          </select>
          <label for="csv-key-{side}">Schlüsselspalte</label>
          <select id="csv-key-{side}" data-key aria-describedby="csv-meldung" disabled><option value="">Spalte auswählen</option></select>
          <label for="csv-amount-{side}">Mengenspalte (optional)</label>
          <select id="csv-amount-{side}" data-amount aria-describedby="csv-meldung" disabled><option value="">Keine Mengenprüfung</option></select>
        </fieldset>""")
    columns = ("Schlüssel", "Ergebnis", "Zeile A", "Zeile B", "Menge A", "Menge B", "Differenz B − A")
    headings = "".join(f'<th scope="col">{escape(label)}</th>' for label in columns)
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, "CSV-Abgleich")}
      <h1>{title}</h1><p>{description}</p>
      <p><button class="button" type="button" data-csv-example hidden>Beispiel mit zwei Listen starten</button></p>
    </div></section>
    <script type="application/json" id="csv-beispieldaten">{sample_json}</script>
    <div class="wrap section prose learning-prose">
      <section><h2>Dateien und Spalten wählen</h2>
        <p>Wähle zwei Dateien mit Spaltennamen in der ersten Zeile. Als Schlüssel eignen sich Artikelnummern, Personalnummern oder andere eindeutige IDs. Pro Datei sind bis zu 2 MB, 10.000 Datenzeilen und 80 Spalten möglich.</p>
        <noscript><p>Aktiviere JavaScript für den lokalen Abgleich. <a href="{PRACTICE}{EXCEL_PRACTICE}/#loesung">Die Musterlösung der Excel-Arbeitsprobe ansehen</a></p></noscript>
        <form class="csv-panel" data-csv-tool data-xlsx-reader="{versioned_asset('/assets/vendor/sheetjs-0.20.3.mini.js')}" hidden>
          <div class="csv-pair">{"".join(fields)}</div>
          <p>Schlüssel werden exakt verglichen. Großschreibung, Leerzeichen und führende Nullen bleiben erhalten. Mengen können ein Dezimalkomma oder einen Dezimalpunkt und bis zu sechs Nachkommastellen enthalten. Verwende keine Tausendertrennzeichen.</p>
          <details><summary>Excel-Dateien und ältere Formate</summary><p>Wähle für den direkten Import ein XLSX-Blatt mit Überschriften in Zeile 1 aus. Verwende für IDs Text oder ein reines Nullformat wie 0000. Bei Formeln liest das Werkzeug den zuletzt in der Datei gespeicherten Wert. Speichere ältere Dateien in Excel als XLSX oder das gewünschte Blatt als CSV UTF-8.</p></details>
          <p class="csv-actions"><button type="submit" class="button button-dark" disabled>Listen abgleichen</button></p>
          <p id="csv-meldung" role="status" data-csv-message></p>
          <section data-csv-output hidden aria-labelledby="csv-results">
            <h2 id="csv-results" tabindex="-1">Ergebnis des Abgleichs</h2>
            <p data-csv-totals></p>
            <label for="csv-filter">Befund filtern</label>
            <select id="csv-filter" data-csv-filter><option value="">Alle Befunde</option></select>
            <p id="csv-tabellenhinweis" hidden>Scrolle seitlich, um alle Tabellenspalten zu sehen.</p>
            <div class="csv-table" role="region" aria-label="Ergebnistabelle" aria-describedby="csv-tabellenhinweis">
              <table class="practice-results"><caption>Abgleich nach Schlüssel</caption>
                <thead><tr>{headings}</tr></thead><tbody data-csv-preview></tbody>
              </table>
            </div>
            <ul class="csv-result-cards" data-csv-cards aria-label="Befunde zum Abgleich"></ul>
            <p data-csv-preview-note role="status" tabindex="-1"></p>
            <p><button class="reset-button" type="button" data-csv-more hidden>Weitere Befunde anzeigen</button></p>
            <ul class="text-links" aria-label="Nächste Schritte zum Ergebnis">
              <li data-csv-next="duplicate missing" hidden><a href="{PRACTICE}{EXCEL_PRACTICE}/#pruefprotokoll">Dubletten und fehlende Schlüssel am Original prüfen</a></li>
              <li data-csv-next="changed invalid" hidden><a href="{PRACTICE}{EXCEL_PRACTICE}/#loesung">Mengenänderungen am Beispiel nachvollziehen</a></li>
              <li data-csv-next="left right" hidden><a href="{PRACTICE}{EXCEL_PRACTICE}/#pruefweg">Einträge prüfen, die nur in einer Liste stehen</a></li>
            </ul>
            <p><button class="button button-dark" type="button" data-csv-download>Ergebnis als CSV speichern</button></p>
            <p>Importiere die Ergebnisdatei in Excel über „Daten“ und „Aus Text/CSV“. Setze die Schlüsselspalte auf Text, damit Excel führende Nullen beibehält.</p>
            <p><a class="action-link" href="{EXCEL_PRACTICE_PATH}#loesung">Musterlösung ansehen und mit dem passenden Kurs weiterüben</a></p>
          </section>
        </form>
      </section>
      <section><h2>So liest du das Ergebnis</h2>
        <p>Ein Schlüssel, der in mindestens einer Liste mehrfach vorkommt, bleibt als Dublette offen. Die Zeilennummern führen zu allen Fundstellen. Bei zwei eindeutigen Zeilen vergleicht das Werkzeug auf Wunsch die Mengen. Die Differenz ist Menge B minus Menge A.</p>
        <p><a href="{PRACTICE}{EXCEL_PRACTICE}/#import-test">Mit den fiktiven Excel-Listen üben</a></p>
        <p><a href="/kurse/{EXCEL_COURSE}/">Kursinhalt und Voraussetzungen zum Listenabgleich ansehen</a></p>
      </section>
    </div>"""
    canonical = ORIGIN + CSV_TOOL
    return page(title, description, CSV_TOOL, body, [
        {"@type": "WebApplication", "@id": canonical + "#werkzeug", "name": title, "url": canonical,
         "description": description, "applicationCategory": "BusinessApplication",
         "operatingSystem": "Browser", "inLanguage": "de", "isAccessibleForFree": True},
        crumb_data([*ancestors, ("CSV-Abgleich", CSV_TOOL)]),
    ], script=("/assets/csv-abgleich-core.js", "/assets/csv-xlsx.js", "/assets/csv-abgleich.js"),
        styles=("/assets/csv-abgleich.css",), local_tool=True)


def render_competence_plan(course):
    title = "KI-Kompetenzplan als Word-Vorlage mit Beispiel"
    description = "Plane Maßnahmen zur KI-Kompetenz für eine konkrete Arbeitsaufgabe. Kostenlose Word-Vorlage mit sechs Feldern und ausgefülltem Beispiel aus dem Kundenservice."
    canonical = ORIGIN + COMPETENCE_PLAN
    ancestors = [("Startseite", "/"), ("Wissen", "/artikel/")]
    commission = "https://digital-strategy.ec.europa.eu/en/faqs/ai-literacy-questions-answers"
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, "KI-Kompetenzplan")}{lernfigur("compliance")}
      <h1>{title}</h1><p>{description}</p>
    </div></section>
    <article class="wrap section prose learning-prose" id="artikel">
      <section id="vorlage"><h2>Vorlage herunterladen und bearbeiten</h2>
        <p><a class="button button-dark" href="{COMPETENCE_DOCUMENT}" download>KI-Kompetenzplan als Word-Datei herunterladen</a></p>
        <p>Auf Seite 1 trägst du deinen Einsatzfall ein. Seite 2 zeigt einen ausgefüllten Plan für den fiktiven Kundenservice der Werkstatt Auensteg.</p>
      </section>
      <div id="selbst-pruefen" hidden></div>
      <section id="plan"><h2>Was du pro Einsatzfall einträgst</h2>
        <ol class="steps">
          <li><h3>Einsatz und Grenzen</h3><p>Beschreibe Aufgabe, System, erlaubte Eingaben, betroffene Personen und Freigabe.</p></li>
          <li><h3>Rollen und Vorwissen</h3><p>Halte fest, wer mit dem System arbeitet, wer prüft und welche Vorkenntnisse das Team mitbringt.</p></li>
          <li><h3>Fehlerfall und Lernziel</h3><p>Wähle einen plausiblen Fehler und beschreibe, woran du das richtige Verhalten erkennst.</p></li>
          <li><h3>Übung und Soll-Ergebnis</h3><p>Verwende einen Testfall mit einer überprüfbaren Entscheidung, etwa einer belegten Zusage oder einer Rückfrage.</p></li>
          <li><h3>Beobachtung und Nachweis</h3><p>Halte fest, was das Team bei der Übung gezeigt hat und wo der Nachweis liegt.</p></li>
          <li><h3>Nächster Prüfanlass</h3><p>Lege fest, wer die Übung nach einer Änderung des Systems oder Arbeitsablaufs erneut durchführt.</p></li>
        </ol>
      </section>
      <section id="beispiel"><h2>Beispiel aus dem Kundenservice</h2>
        <p>Ein KI-Entwurf nennt einen Liefertermin. Das Serviceteam prüft die Zusage am Vorgang. Fehlt die Bestätigung, markiert es den Termin als Rückfrage. Die Teamleitung wiederholt die Übung, sobald sich Werkzeug oder Versandablauf ändern.</p>
        <p><a href="{PRACTICE}ki-einsatz-freigabe-pruefen/#aufgabe">Drei fiktive Freigabefälle zur Übung öffnen</a></p>
      </section>
      <section id="artikel-4"><h2>Was Artikel 4 für die Planung bedeutet</h2>
        <p>Bei den Maßnahmen zur KI-Kompetenz zählen Vorwissen, Erfahrung, Ausbildung und der konkrete Einsatz. Auch die vom KI-Einsatz betroffenen Personen oder Gruppen spielen eine Rolle. Die Vorlage hilft dir, diese Punkte für einen konkreten Arbeitsablauf festzuhalten.</p>
        <p><a href="{commission}">Hinweise der EU-Kommission zu KI-Kompetenz</a></p>
        <p><a href="/selbsttest/">Eigenen KI-Einsatz einordnen</a> · <a href="/artikel/ki-schulungsnachweis/#vorlage">Formblatt für den Schulungsnachweis öffnen</a></p>
        <p><a class="action-link" href="{course_path(course)}">Kursinhalt und Voraussetzungen ansehen</a></p>
        <p>{booking_link(course, "guide_result", "button button-dark", label="KI-Kompetenzkurs auf Udemy ansehen")}</p>
        {DISCLOSURE}
      </section>
    </article>"""
    return page(title, description, COMPETENCE_PLAN, body, [
        {"@type": "Article", "@id": canonical + "#artikel", "headline": title,
         "description": description, "url": canonical, "mainEntityOfPage": canonical, "inLanguage": "de",
         "datePublished": PRACTICE_PUBLISHED, "dateModified": TRAINING_UPDATED,
         "author": {"@type": "Organization", "@id": ORG, "name": BRAND}, "publisher": {"@id": ORG},
         "citation": commission, "hasPart": {"@type": "MediaObject", "contentUrl": ORIGIN + COMPETENCE_DOCUMENT,
             "name": "KI-Kompetenzplan mit ausgefülltem Beispiel",
             "encodingFormat": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}},
        crumb_data([*ancestors, ("KI-Kompetenzplan", COMPETENCE_PLAN)]),
    ], article_dates=(PRACTICE_PUBLISHED, TRAINING_UPDATED))


def render_excel_methods():
    resources = "/assets/uebungen/"
    return f"""<section id="methoden">
        <h2>Drei Methoden mit denselben Testdaten</h2>
        <p>Alle drei Wege vergleichen dieselben neun Zeilen. Die fünf Ergebnisse unter <a href="#loesung">Musterlösung</a> sind deine Kontrolle.</p>
        <ul class="text-links">
          <li><a href="#import-kontrolle">Zellwert und Anzeige unterscheiden</a></li>
          <li><a href="#xverweis">XVERWEIS in Excel testen</a></li>
          <li><a href="#power-query">Power Query in Excel verwenden</a></li>
          <li><a href="#csv-werkzeug">Im Browser abgleichen</a></li>
        </ul>
        <section id="import-kontrolle">
          <h3>Hat Excel die führenden Nullen nur ausgeblendet?</h3>
          <p>Klicke in die Zelle und prüfe den Wert in der Bearbeitungsleiste. Bei einer Kennung in A2 helfen zwei Formeln.</p>
          <ul>
            <li><code>=ISTTEXT(A2)</code> ergibt bei der Textkennung <code>0042</code> WAHR. Bei der Zahl <code>42</code> mit vierstelligem Anzeigeformat ergibt es FALSCH.</li>
            <li><code>=LÄNGE(A2)</code> liefert im ersten Fall 4 und im zweiten Fall 2. Prüfe zusätzlich den Originalwert in der CSV-Datei.</li>
          </ul>
          <p>Ist die Kennung schon zu einer Zahl geworden, importiere die Originaldatei erneut und wähle für die Spalte den Datentyp Text. Pauschales Auffüllen würde hier den langen Schrauben ebenfalls die Nummer der kurzen geben.</p>
        </section>
        <section id="xverweis">
          <h3>XVERWEIS für eindeutige Treffer</h3>
          <p>Öffne die Arbeitsmappe im Blatt „Abgleich“. Die Felder in E und F enthalten bereits die geprüften Mengen. Kopiere diese zusätzliche Formel in J8 und ziehe sie bis J12. Verwende eine Excel-Version mit XVERWEIS.</p>
          <pre class="sample" id="excel-xverweis-formel" tabindex="0">{escape(XLOOKUP)}</pre>
          <button type="button" class="reset-button" data-copy="excel-xverweis-formel" data-copy-kind="formula" hidden>Formel kopieren</button>
          <p id="excel-xverweis-formel-status" role="status"></p>
          <p>Die Formel berechnet die Differenz nur bei zwei geprüften Mengen. Für 0042 erhältst du 0, für 42 erhältst du +1. Bei 7A und bei einseitigen Treffern bleibt das Feld leer. Die Einordnung steht in Spalte H. XVERWEIS unterscheidet beim Textvergleich nicht zwischen Groß- und Kleinschreibung.</p>
        </section>
        <section id="power-query">
          <h3>Power Query für wiederkehrende Abgleiche</h3>
          <p>Öffne die Arbeitsmappe in Excel mit Power Query. Erstelle eine leere Abfrage, öffne den Erweiterten Editor und ersetze den Inhalt durch die Vorlage. Lade das Ergebnis in ein neues Blatt.</p>
          <p><a class="action-link" href="{resources}{POWER_QUERY}" download>Power-Query-Abfrage herunterladen</a></p>
          <p>Die Abfrage liest die Tabelle „Listen“, gruppiert nach Artikelnummer und zählt beide Seiten. Dadurch bleibt 7A ein offener Mehrfachtreffer. Auch 9B und 11C erscheinen im Ergebnis. Die Abfrage behandelt Artikelnummern als Text und berücksichtigt die Großschreibung.</p>
        </section>
        <section id="csv-werkzeug">
          <h3>CSV-Dateien im Browser vergleichen</h3>
          <p>Öffne den lokalen CSV-Abgleich und starte das eingebaute Beispiel. Für deinen eigenen Import wählst du Bestand als Liste A und Lieferung als Liste B. Setze „Artikelnummer“ als Schlüssel und „Menge“ als Mengenspalte. Die Dateien bleiben im Browser.</p>
          <ul class="text-links">
            <li><a href="{CSV_TOOL}">Lokalen CSV-Abgleich öffnen</a></li>
            <li><a href="{resources}{CSV_FILES["bestand"]}" download>Bestandsliste als CSV herunterladen</a></li>
            <li><a href="{resources}{CSV_FILES["lieferung"]}" download>Lieferliste als CSV herunterladen</a></li>
          </ul>
        </section>
      </section>"""


def render_quick_check(check):
    if not check:
        return ""
    return (f'<div class="exercise" data-quick-check><p><strong>{escape(check["title"])}</strong></p>'
            f'<p>{escape(check["prompt"])}</p>{faq_block(check["choices"])}</div>')


def render_excel_import_demo(quick_check):
    rows = csv_rows(ROOT / "assets" / "uebungen", "excel-schluesselvergleich.csv")
    labels = {"bestand": "Bestand", "lieferung": "Lieferung"}
    input_rows = "".join(
        f'<tr data-list="{row["liste"]}"><td>{labels[row["liste"]]}</td>'
        f'<td data-article>{escape(row["artikelnummer"])}</td><td>{escape(row["bezeichnung"])}</td>'
        f'<td data-quantity>{int(row["menge"])}</td></tr>'
        for row in rows
    )
    return f"""<section id="import-test" class="excel-import" data-excel-import>
        <h2>Führende Nullen im Browser testen</h2>
        {quick_check}
        <p>Teste jetzt mit denselben neun fiktiven Zeilen, wie die Importregel das Ergebnis verändert.</p>
        <fieldset data-import-options hidden>
          <legend>Artikelnummern importieren</legend>
          <label><input type="radio" name="excel-import-mode" value="text" checked> Als Text</label>
          <label><input type="radio" name="excel-import-mode" value="number"> Mit Zahlenerkennung</label>
        </fieldset>
        <div data-import-output hidden>
          <p role="status" data-import-message></p>
          <table class="practice-results excel-import-table">
            <caption>Abgleich nach der gewählten Importregel</caption>
            <thead><tr><th scope="col">Artikel</th><th scope="col">Bestand</th><th scope="col">Lieferung</th><th scope="col">Ergebnis</th></tr></thead>
            <tbody data-import-results></tbody>
          </table>
        </div>
        <details>
          <summary>Neun Originalzeilen ansehen</summary>
          <table class="practice-results excel-source-table">
            <caption>Originaldaten aus der Beispieldatei</caption>
            <thead><tr><th scope="col">Liste</th><th scope="col">Artikel</th><th scope="col">Bezeichnung</th><th scope="col">Menge</th></tr></thead>
            <tbody data-import-source>{input_rows}</tbody>
          </table>
        </details>
        <p class="course-jump">
          <a class="action-link" href="#loesung">Fünf Prüffälle mit der Musterlösung abgleichen</a>
          <a href="{CSV_TOOL}">Eigene Excel- oder CSV-Listen abgleichen</a>
        </p>
      </section>"""


def practice_course_format(course, *, include_tools=False):
    duration = course["detail"].get("durationMinutes")
    level = escape(LEVELS[course["level"]])
    length = f"{duration_text(duration)} Video · " if duration else ""
    tools = course["detail"].get("requirementSummary") if include_tools else ""
    requirements = f' · {escape(tools.rstrip("."))}' if tools else ""
    return f"<p>{length}{level}{requirements}</p>"


def checklist_path(case):
    return f"/assets/uebungen/{case['slug']}-checkliste.txt"


def render_practice_checklist(case):
    checklist = case.get("checklist")
    if not checklist:
        return ""
    return (
        f'<section id="checkliste"><h2>{escape(checklist["title"])}</h2>'
        f'<p>{escape(checklist["intro"])}</p>{plain_list(checklist["steps"], "ol", "goals")}'
        f'<p><strong>Zeile für das Prüfprotokoll</strong><br>{escape(checklist["fields"])}</p>'
        f'<p><a class="action-link" href="{checklist_path(case)}" download>'
        'Checkliste zur Quellenprüfung herunterladen (TXT)</a></p>'
        '<p>Für eigene Prüfungen und den Unterricht kopierbar. Bei der Weitergabe bitte '
        f'<a href="{practice_path(case)}#checkliste">die Originalfassung</a> nennen.</p></section>'
    )


def falllabor(case):
    directory = ROOT / "assets/uebungen"
    source = case["files"][0][0]
    kind = {
        "monatsbericht-pruefdaten.csv": "ledger",
        "pdf-monatsbericht-quelldaten.csv": "ledger",
        "lieferantenvergleich-angebote.csv": "offers",
        "python-csv-abnahme.csv": "csv",
        "quellen-fundstellen-werkstatt.txt": "workshop",
        "ki-freigabe-testfaelle.txt": "pilot",
    }.get(source)
    if not kind:
        return ""
    if kind in ("ledger", "offers"):
        delimiter = "," if source == "monatsbericht-pruefdaten.csv" else ";"
        rows = csv_rows(directory, source, delimiter=delimiter)
    else:
        rows = (directory / source).read_text(encoding="utf-8-sig")
    data = json.dumps({"kind": kind, "rows": rows}, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script id="falldaten" type="application/json">{data}</script><div id="falllabor" hidden></div>'


def render_practice_case(case, course, start=None):
    path = practice_path(case)
    canonical = ORIGIN + path
    title = case["title"]
    published = case.get("publishedOn", PRACTICE_PUBLISHED)
    updated = case.get("updated", published)
    issue = quote(f"Website-Arbeitsprobe\nSeite: {canonical}\nStand: {updated}\nBetroffene Stelle:\nErwartetes Ergebnis:\n")
    authorship = (
        f'Veröffentlicht von <a href="{EDITORIAL}">{BRAND}</a> am {visible_date(published, include_year=True)}'
        f' · Stand {visible_date(updated, include_year=True)}'
    )
    terms = " · ".join(f'<a href="{GLOSSARY}#{key}">{escape(PRACTICE_TERMS[key][0])}</a>' for key in case["terms"])
    assets = [(filename, f"/assets/uebungen/{filename}", label) for filename, label in case["files"]]
    links = []
    for index, (filename, url, label) in enumerate(assets, 1):
        event = case.get("downloadEvents", {}).get(filename)
        tracking = f' data-journey-download="{escape(event)}"' if event else ""
        length = (ROOT / url.lstrip("/")).stat().st_size
        size = f"{length / 1000:.1f}".replace(".", ",") + " kB" if length >= 1000 else f"{length} Byte"
        file_type = Path(filename).suffix.lstrip(".").upper()
        description = size if file_type in label.upper() else f"{file_type} · {size}"
        links.append(f'<a href="{url}" data-journey="resource_open" data-journey-course="{course["slug"]}"'
                     f'{tracking} aria-describedby="datei-info-{index}" download>{escape(label)}</a>'
                     f' · <span id="datei-info-{index}">{description}</span>')
    downloads = as_list(links, css="text-links")
    decision_styles = ("/kurse/kursentscheidung.css",) if course["comparison_questions"] else ()
    sources = as_list([f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in case.get("references", [])],
                      css="text-links")
    head = "".join(f'<th scope="col">{escape(label)}</th>' for label in case["columns"])
    rows = "".join(
        "<tr>" + f'<th scope="row">{escape(key)}</th>' + "".join(f"<td>{escape(value)}</td>" for value in cells) + "</tr>"
        for key, *cells in case["rows"]
    )
    steps = as_list([f'<h3>{escape(label)}</h3><p>{escape(copy)}</p>' for label, copy in case["steps"]], "ol", "steps")
    ancestors = [("Startseite", "/"), ("Praxisfälle", PRACTICE)]
    booking = (
        '<div class="compare-actions">'
        f'<a class="action-link" data-journey="practice_to_course" data-journey-course="{course["slug"]}" '
        f'href="{course_path(course)}">Kursinhalt und Voraussetzungen</a>'
        f'{booking_link(course, "practice_end", "button button-dark")}'
        f'</div>{DISCLOSURE}'
    )
    next_step = ""
    share = practice_share(path + ("#import-test" if case["slug"] == EXCEL_PRACTICE else "#aufgabe"),
                           course["slug"] if case.get("share") else "")
    if start:
        next_step = f'\n        <p><a href="{escape(start["next"])}" data-journey="learning_open" data-journey-course="{course["slug"]}">Mit einer weiteren Aufgabe üben</a></p>'
    next_task = case.get("nextTask")
    if next_task:
        label, target = next_task
        next_step += f'<p><a href="{escape(target)}">{escape(label)}</a></p>'
    video_step = f'<p><a href="{watch_path(course)}">Video-Arbeitsprobe zum Kurs ansehen</a></p>' if course["video"] else ""
    protocol = ""
    excel_demo = case["slug"] == EXCEL_PRACTICE
    quick_check = render_quick_check(case.get("quickCheck"))
    summary = f'<section id="kurzantwort"><h2>Kurzantwort</h2><p>{escape(case["answer"])}</p></section>'
    solution_summary = ""
    course_proof = ""
    if quick_check:
        summary = ""
        solution_summary = f'<p id="kurzantwort"><strong>Kurzantwort</strong> {escape(case["answer"])}</p>'
        course_proof = (render_udemy_rating(course["rating"]) + render_instructor_note(course)
                        + (render_course_figure(course["media"]) if course["media"] else ""))
    journey = case.get("journey")
    intro_link, task_link, solution_next, course_time = "", "", "", ""
    method_picker = ""
    course_heading = "Mit dem passenden Kurs weiterüben"
    if excel_demo:
        intro_link = (
            '<p><a class="button button-dark" href="#import-test">Excel-Arbeitsprobe im Browser starten</a></p>'
            '<p><a href="#uebungsdateien">Excel-Datei mit fünf Soll-Ergebnissen</a> · '
            '<a href="#loesung">Musterlösung ansehen</a></p>'
            '<p><strong>Soll-Ergebnis</strong> <code>0042</code> bleibt ein eigener Artikel und hat in beiden Listen '
            'Menge 8. Bei <code>42</code> enthält die Lieferung ein Stück mehr.</p>'
        )
        method_picker = (
            '<nav id="methodenwahl" aria-label="Methoden"><a href="#xverweis">XVERWEIS</a> · '
            '<a href="#power-query">Power Query</a> · <a href="#csv-werkzeug">Browser-Abgleich</a></nav>'
        )
        task_link = '<p><a class="action-link" href="#import-test">Mit den Testdaten direkt im Browser üben</a></p>'
        course_heading = "Eigene Listen mit einem Prüfprotokoll abgleichen"
    elif journey:
        intro_link = '<p><a class="button button-dark" href="#aufgabe">Zur kostenlosen Arbeitsprobe</a></p>'
        task_link = '<p><a class="action-link" href="#loesung">Ergebnis mit der Musterlösung vergleichen</a></p>'
        course_heading = journey["outcome"]
    if excel_demo or journey:
        solution_next = ' · <a class="action-link" href="#weiterlernen">Im passenden Kurs weiterüben</a>'
        course_time = practice_course_format(course, include_tools=bool(quick_check))
    package_link = (
        f'<p><a class="button button-dark" href="/assets/uebungen/{PACKAGE}" download>Excel-Paket herunterladen (ZIP)</a></p>'
        if excel_demo else ""
    )
    task_actions = f'{task_link}<div id="uebungsdateien">{downloads}{package_link}</div>' if excel_demo else downloads + task_link
    # Erst das Beispiel, dann ein konkreter nächster Lernschritt. Die Lösung bleibt frei zugänglich.
    early_choices = {
        "excel-listen-fuehrende-nullen-abgleichen": "Im Kurs eigene Listen abgleichen und jede Abweichung belegen",
        "csv-monatsbericht-nachrechnen": "Im Kurs aus geprüften CSV-Daten einen Monatsbericht erstellen",
        "ki-antworten-mit-fundstellen-pruefen": "Im Kurs widersprüchliche Aussagen an der Originalstelle prüfen",
        "ki-generierten-python-csv-import-pruefen": "Im Kurs den Wareneingangsprüfer in Python selbst bauen",
        "lieferantenangebote-auf-100-stueck-umrechnen": "Im Kurs drei Angebote in einer Vergleichstabelle prüfen",
        "pdf-monatsbericht-anhand-csv-pruefen": "Im Kurs mit Codex einen prüfbaren PDF-Bericht bauen",
    }
    if label := early_choices.get(case["slug"]):
        task_actions += (
            f'<p class="practice-next"><a class="action-link" href="{course_path(course)}" '
            f'data-journey="practice_to_course" data-journey-value="after_task" '
            f'data-journey-course="{course["slug"]}">{escape(label)}</a></p>'
        )
    checklist = render_practice_checklist(case)
    if checklist:
        intro_link += '<p><a href="#checkliste">Zur Checkliste für die Quellenprüfung</a></p>'
    if demo := case.get("demo"):
        task_actions += f'<p><a class="action-link" href="{demo_path(demo)}">Schritt-für-Schritt-Demo ansehen</a></p>'
    related_checks = {
        "excel-listen-fuehrende-nullen-abgleichen": [
            ("Wie ein SQL-Join aus 17 Teilen 34 macht", "/kurse/datenmodelle-mit-dbt-und-duckdb-bauen-und-prufen/#dbt-join")],
        "csv-monatsbericht-nachrechnen": [
            ("Den Monatswert gegen einen PDF-Bericht prüfen", "/praxis/pdf-monatsbericht-anhand-csv-pruefen/#aufgabe"),
            ("Warum eine Verknüpfung den Bericht verdoppelt", "/kurse/datenmodelle-mit-dbt-und-duckdb-bauen-und-prufen/#dbt-join")],
        "pdf-monatsbericht-anhand-csv-pruefen": [
            ("Wie du einen fehlerhaften CSV-Import vor dem Bericht erkennst", "/praxis/ki-generierten-python-csv-import-pruefen/#aufgabe")],
        "ki-generierten-python-csv-import-pruefen": [
            ("Wie die Zahlenerkennung zwei Artikel zusammenlegt", "/praxis/excel-listen-fuehrende-nullen-abgleichen/#import-test")],
        "lieferantenangebote-auf-100-stueck-umrechnen": [
            ("Nach der Bestellung die Liefermengen je Artikel prüfen", "/praxis/excel-listen-fuehrende-nullen-abgleichen/#import-test")],
        "ki-antworten-mit-fundstellen-pruefen": [
            ("Welche Dokumentversion gilt für welchen Raum?", "/artikel/ki-dokumentversionen-pruefen/")],
    }
    if more := related_checks.get(case["slug"]):
        next_step += '<h3>Ähnliche Fehler selbst finden</h3><ul class="text-links">' + "".join(
            f'<li><a href="{href}">{escape(text)}</a></li>' for text, href in more
        ) + "</ul>"
    methods = "\n      " + render_excel_methods() if excel_demo else ""
    demo = "\n      " + render_excel_import_demo(quick_check) if excel_demo else ""
    lab = falllabor(case)
    task_check = "" if excel_demo else quick_check
    if case.get("protocol"):
        content = case["protocol"]
        protocol = (
            '\n      <section id="pruefprotokoll"><h2>Prüfprotokoll für Excel und KI-Ausgaben</h2>'
            f'<p>{escape(content["method"])}</p>{plain_list(content["checks"], "ol", "goals")}'
            f'<p><strong>Auswertung.</strong> {escape(content["score"])}</p>'
            f'<p><a href="{path}#pruefprotokoll">Prüfprotokoll direkt verlinken</a></p></section>'
        )
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors, case["short"])}{lernfigur(case["topic"])}
      <h1>{escape(title)}</h1><p>{escape(case["description"])}</p>{intro_link}<a class="probe-weg" hidden href="#selbst-pruefen">Zwei Fragen zum Fall</a></div></section>
    <article class="wrap section prose learning-prose practice-case" id="artikel">
      <p class="guide-byline">{authorship}</p>
      {summary}
      <p><a href="#aufgabe">Zur Aufgabe und den Testdaten</a> · <a href="#loesung">Zur Musterlösung</a></p>
      <section id="aufgabe"><h2>Deine Aufgabe</h2>{task_check}<p>{escape(case["task"])}</p>{lab}
        <p class="sample-access">{escape(course["sample_access"])}</p>{task_actions}{share}</section>{demo}<div id="selbst-pruefen" hidden></div>{method_picker}{checklist}
      <section id="loesung"><h2>Musterlösung</h2>
        <table class="practice-results"><caption>Die erwarteten Ergebnisse für diesen Fall</caption>
        <thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>{solution_summary}
        <p><a href="{path}#loesung">Direktlink zu dieser Musterlösung</a> · <a href="#pruefweg">Ergebnis selbst nachprüfen</a>{solution_next}</p>
      </section>
      <section id="weiterlernen"><h2>{escape(course_heading)}</h2><p>{escape(case["related"])}</p>{course_time}{booking}{course_proof}
      {comparison_links(course["comparison_questions"])}
        <p><a href="{escape(case["guide"])}">Zur passenden Praxisanleitung</a></p>{video_step}{next_step}
      </section>{methods}
      <section id="pruefweg"><h2>So prüfst du dein Ergebnis</h2>{steps}
        <p class="guide-byline">Testdaten und Soll-Ergebnis geprüft von der <a href="{EDITORIAL}">Redaktion von {BRAND}</a>
          am {visible_date(PRACTICE_PUBLISHED, include_year=True)}.
          <a href="{path}#pruefweg">Diesen Prüfweg verlinken</a></p>
      </section>
      <section id="gegenprobe"><h2>Häufiger Fehler und Gegenprobe</h2><p>{escape(case["mistake"])}</p>
        <p><strong>Grenzen des Beispiels.</strong> {escape(case["limit"])}</p>
        {sources}<p>Prüfbegriffe · {terms}</p>
        <p><a href="mailto:kontakt@ki-pflichtschulung.online?subject=Hinweis%20zur%20Arbeitsprobe&amp;body={issue}">Fehler in dieser Arbeitsprobe melden</a></p>
      </section>{protocol}
    </article>"""
    publisher = {"@type": "Organization", "@id": ORG, "name": BRAND, "url": ORIGIN + "/"}
    preferred = absolute_sample_path(course, course["evidence"]).partition("#")[0] == path
    result_image = practice_share_image(course, "-extern") if preferred else ""
    if excel_demo:
        body = re.sub(r">\n +<", "><", body)
    return page(title, case["description"], path, body, [
        {"@type": "Article", "@id": canonical + "#artikel", "headline": title,
         "description": case["description"], "url": canonical, "image": ORIGIN + case["image"],
         "mainEntityOfPage": canonical, "isPartOf": {"@id": ORIGIN + PRACTICE}, "author": publisher,
         "publisher": {"@id": ORG}, "inLanguage": "de", "datePublished": published, "dateModified": updated},
        {"@type": "LearningResource", "@id": canonical + "#aufgabe", "url": canonical + "#aufgabe",
         "name": case["short"], "description": case["task"], "learningResourceType": "Übungsaufgabe",
         "educationalUse": "Üben und Ergebnis prüfen", "isAccessibleForFree": True, "inLanguage": "de",
         "isPartOf": {"@id": canonical + "#artikel"}, "teaches": case["answer"],
         "associatedMedia": [{"@type": "MediaObject", "contentUrl": ORIGIN + url, "name": label} for _, url, label in assets]},
        crumb_data([*ancestors, (case["short"], path)]),
    ], script=("/assets/uebung.js", "/assets/excel-import.js" if excel_demo else "",
               "/assets/falllabor.js" if lab else ""),
        styles=decision_styles + (("/assets/excel-import.css",) if excel_demo else ()), image=result_image or case["image"],
        image_alt=(course["evidence"] or {}).get("result", "") if result_image else "",
        article_dates=(published, updated), feed=True)


def render_glossary(cases):
    title = "Prüfbegriffe für KI und Daten"
    description = "Elf Prüfbegriffe mit Beispielen für Datenabgleich, Quellenprüfung und Tests von KI-Antworten."
    definitions = []
    terms = {**PRACTICE_TERMS, **material.TERMS}
    for key, (label, definition, example) in terms.items():
        case = next((case for case in cases if key in case["terms"]), None)
        task = f'<p><a href="{practice_path(case)}#pruefweg">Im Praxisfall anwenden</a></p>' if case else (f'<p><a href="{material.PHYSICS if key=="abweichung" else material.STUDY}">Beispiel prüfen</a></p>' if key in material.TERMS else "")
        definitions.append(f'<div id="{key}"><dt><a href="#{key}">{escape(label)}</a></dt>'
                           f'<dd><p>{escape(definition)}</p><p>{escape(example)}</p>{task}</dd></div>')
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb([("Startseite", "/")], "Prüfbegriffe")}
      <h1>{title}</h1><p>{description}</p></div></section>
    <section class="wrap section prose learning-prose"><dl class="practice-terms">{"".join(definitions)}</dl>
      <p><a href="{PRACTICE}">Begriffe an den Praxisfällen anwenden</a></p></section>"""
    return page(title, description, GLOSSARY, body, [
        {"@type": "DefinedTermSet", "@id": ORIGIN + GLOSSARY, "name": title, "inLanguage": "de",
         "hasDefinedTerm": [{"@type": "DefinedTerm", "name": term[0], "description": term[1],
                             "url": ORIGIN + GLOSSARY + "#" + key} for key, term in terms.items()]},
        crumb_data([("Startseite", "/"), ("Prüfbegriffe", GLOSSARY)]),
    ])


def render_editorial():
    title = "So entstehen und prüfen wir die Praxisfälle"
    description = "Die Übungsdaten, Ergebnisse und Quellen unserer Praxisfälle zur KI-Nutzung sollen sich unabhängig überprüfen lassen."
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb([("Startseite", "/")], "Redaktion")}
      <h1>{title}</h1><p>{description}</p></div></section>
    <article class="wrap section prose learning-prose">
      <section><h2>Vergleich mit offenen Daten</h2><p>Beim <a href="{material.STUDY}">KI-Test mit 64 Aufgaben</a>
      legen wir Sollwerte, Rohantworten, Skripte und nachträgliche Gegenproben offen. Das Ergebnis gilt für die dort dokumentierten Modelle und Einstellungen.</p></section>
      <section><h2>Aufgabe und Nachweis</h2><p>Für jeden Fall veröffentlichen wir die fiktiven Ausgangsdaten, das erwartete Ergebnis und den Weg zur Kontrolle.
      Die Musterlösung bezieht sich auf genau die bereitgestellte Fassung. Eine Gegenprobe zeigt, welche Annahme das Ergebnis verändert.</p></section>
      <section><h2>Quellen und Änderungen</h2><p>Bei Produktfunktionen verweisen wir, soweit vorhanden, auf die Dokumentation des Anbieters.
      Fiktive Regeln und Daten markieren wir als solche. Das Änderungsdatum bezieht sich auf Änderungen an der veröffentlichten Aufgabe oder ihren Belegen.</p></section>
      <section id="beispiel"><h2>Ein Ergebnis selbst nachprüfen</h2>
        <p>Die <a href="{EXCEL_PRACTICE_PATH}#import-kontrolle">Excel-Übung</a> beginnt mit neun Datenzeilen. Für <code>42</code> stehen 3 Stück im Bestand und 4 in der Lieferung. Die Differenz ist +1. Bei <code>7A</code> stehen zwei Lieferzeilen mit je 3 Stück. Die Summe passt, aber ohne Beleg bleibt offen, ob beide Zeilen gültig sind.</p>
        <p>Vergleiche die <a href="/assets/uebungen/excel-schluesselvergleich.csv" download>Originalzeilen (CSV)</a> mit der <a href="{EXCEL_PRACTICE_PATH}#loesung">Musterlösung</a>. So kannst du jede Entscheidung nachvollziehen.</p>
      </section>
      <section><h2>Wer dahintersteht</h2><p>{INSTRUCTOR} betreibt {BRAND} und unterrichtet die verlinkten Udemy-Kurse. Mehr über die Arbeitsweise findest du auf der
      <a href="/dozent/">Dozentenseite</a>. Einen konkreten Fehler kannst du über den <a href="/impressum.html">Kontakt im Impressum</a> melden.
      Nenne die Seitenadresse, die betroffene Stelle und den erwarteten Wert.</p></section>
      <p><a href="{PRACTICE}">Zu den Praxisfällen und Testdaten</a></p>
    </article>"""
    return page(title, description, EDITORIAL, body,
                [crumb_data([("Startseite", "/"), ("Redaktion", EDITORIAL)])])


def render_practice_feed(cases):
    def timestamp(value):
        return f"{value}T00:00:00Z"

    updated = max((case.get("updated", case.get("publishedOn", PRACTICE_PUBLISHED)) for case in cases),
                  default=PRACTICE_PUBLISHED)
    entries = []
    for case in cases:
        url = ORIGIN + practice_path(case)
        published = case.get("publishedOn", PRACTICE_PUBLISHED)
        modified = case.get("updated", published)
        entries.append(f"""  <entry>
    <id>{url}</id>
    <title>{escape(case["title"])}</title>
    <link href="{url}"/>
    <published>{timestamp(published)}</published>
    <updated>{timestamp(modified)}</updated>
    <summary>{escape(case["description"])}</summary>
  </entry>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="de">
  <id>{ORIGIN}{PRACTICE_FEED}</id>
  <title>KI-Praxisfälle von {BRAND}</title>
  <link rel="self" href="{ORIGIN}{PRACTICE_FEED}"/>
  <link href="{ORIGIN}{PRACTICE}"/>
  <updated>{timestamp(updated)}</updated>
  <author><name>{BRAND}</name></author>
{chr(10).join(entries)}
</feed>
"""


def render_course_feed(courses):
    entries = []
    current = recently_listed(courses)
    updated = current[0]["listedOn"] if current else SITE_STRUCTURE_UPDATED
    for course in current[:40]:
        url = ORIGIN + course_path(course)
        entries.append(f"""  <entry>
    <id>{url}</id>
    <title>{escape(course["title"])}</title>
    <link href="{url}"/>
    <published>{course["listedOn"]}T00:00:00Z</published>
    <updated>{max(course["listedOn"], course["updated"])}T00:00:00Z</updated>
    <summary>{escape(course["description"])}</summary>
  </entry>""")
    updated = max([updated, *(course["updated"] for course in current[:40])])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="de">
  <id>{ORIGIN}{COURSE_FEED}</id>
  <title>Neue KI-Kurse bei {BRAND}</title>
  <link rel="self" href="{ORIGIN}{COURSE_FEED}"/>
  <link href="{ORIGIN}{NEW_COURSES}"/>
  <updated>{updated}T00:00:00Z</updated>
  <author><name>{BRAND}</name></author>
{chr(10).join(entries)}
</feed>
"""


def default_course_evidence(course):
    detail = course["detail"]
    practice = detail["practice"]
    example = course["lesson_example"]
    sample_path = "#mitmachbeispiel" if example else "#praxisbeispiel"
    setup = detail["requirements"]
    tools = detail.get("requirementSummary") or (setup[0] if setup else "Die Aufgabe und ihre Lösung kannst du im Browser lesen.")
    minutes = "10 bis 15" if len(practice["steps"]) <= 3 else "15 bis 25"
    return {
        "result": example["heroResult"] if example else practice["result"],
        "tools": tools,
        "time": f"Für die erste Arbeitsprobe kannst du etwa {minutes} Minuten einplanen, zusätzlich zur Einrichtung.",
        "url": sample_path,
        "label": "Aufgabe und Gegenprobe öffnen",
    }


def render_course_evidence(course, evidence):
    duration = course["detail"].get("durationMinutes")
    video_time = f'<div><dt>Video auf Udemy</dt><dd>{duration_text(duration)}</dd></div>' if duration else ""
    result_figure = ""
    demo = (f'<p><a class="action-link" href="{demo_path(course["demo"])}">Ausführliche Video-Demo ansehen</a></p>'
            if course.get("demo") else "")
    if result := course["result_figure"]:
        items = "".join(f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in result["rows"])
        result_figure = (render_course_figure(course["media"])
                         + f'<details><summary>Ergebnis als Text lesen</summary><dl>{items}</dl></details>')
    elif course["detail"].get("purchaseLead") and course["media"]:
        result_figure = render_course_figure(course["media"])
    return f"""<section class="exercise" id="arbeitsprobe">
          <h2>Die kostenlose Arbeitsprobe</h2>
          <dl class="course-decision-facts">
            <div><dt>Zugang zur Arbeitsprobe</dt><dd>{escape(course["sample_access"])}</dd></div>
            <div><dt>Was du brauchst</dt><dd>{escape(evidence["tools"])}</dd></div>
            <div><dt>Zeit für die Arbeitsprobe</dt><dd>{escape(evidence["time"])}</dd></div>
            {video_time}
          </dl>
          <p><a class="action-link" href="{escape(evidence["url"])}" data-journey="resource_open"
             data-journey-course="{course["slug"]}">{escape(evidence["label"])}</a></p>
          {demo}{result_figure}
        </section>"""


def render_course_figure(media):
    return (f'<figure class="exercise-figure">{picture(media)}'
            f'<figcaption>{escape(media["caption"])}</figcaption></figure>')


def render_udemy_rating(rating):
    if not rating:
        return ""
    whole, tenth = divmod(rating["ratingTenths"], 10)
    count = f'{rating["count"]:,}'.replace(",", ".")
    label = "Bewertung" if rating["count"] == 1 else "Bewertungen"
    checked = rating["checkedOn"]
    return (f'<p class="hero-prerequisites" data-udemy-rating><strong>{whole},{tenth} von 5</strong>'
            f' aus {count} {label} auf Udemy · Stand {visible_date(checked, include_year=True)} · '
            f'<a class="hero-text-link" href="{escape(rating["source"])}">Quelle auf Udemy</a></p>')


def render_instructor_note(course):
    note = course["detail"].get("instructorNote")
    if not note:
        return ""
    return (f'<p class="hero-prerequisites" data-instructor-note>„{escape(note)}“'
            f' <a class="hero-text-link" href="/dozent/">{INSTRUCTOR}</a></p>')


def render_course(course, courses, topics, guides, ways, cases, evidence=None):
    path = course_path(course)
    title = escape(course["title"])
    topic = topics[course["topic"]]
    detail = course["detail"]
    purchase_lead = detail.get("purchaseLead")
    lead_text = purchase_lead or course["description"]
    lead = f'\n            <p class="hero-prerequisites" data-purchase-lead>{escape(lead_text)}</p>'
    proof_link = '\n              <a class="hero-text-link" href="#arbeitsprobe">Ergebnisansicht ansehen</a>' if purchase_lead else ""
    instructor_note = render_instructor_note(course)
    note_line = "\n            " + instructor_note if instructor_note else ""
    photo_url = ""
    example_image = ""
    if course["media"]:
        photo_url = "/assets/" + course["media"]["file"]
        if not course["media"].get("practiceResult") and not purchase_lead:
            example_image = render_course_figure(course["media"])
    facts = ["Deutsch", LEVELS[course["level"]], "Udemy"]
    if detail.get("durationMinutes"):
        facts.append(duration_text(detail["durationMinutes"]) + " Video")
    if detail.get("lessonCount"):
        facts.append(f'{detail["lessonCount"]} Lektionen')
    facts_list = plain_list(facts, css="facts")
    prerequisite = sorted(detail["requirements"], key=requirement_order)
    details_link = ' <a class="hero-text-link" href="#voraussetzungen">Alle Voraussetzungen</a>' if len(prerequisite) > 1 else ""
    short_prerequisite = (
        f'<p class="hero-prerequisites"><strong>Was du brauchst</strong> '
        f'{escape(detail.get("requirementSummary", prerequisite[0]))}{details_link}</p>'
        if prerequisite else ""
    )
    intro = "\n".join(f"<p>{escape(paragraph)}</p>" for paragraph in detail["intro"])
    chapters = []
    for item in detail["outline"]:
        anchor = item["anchor"]
        previous = f'<span id="{item["legacyAnchor"]}"></span>' if "legacyAnchor" in item else ""
        chapters.append(
            f'<h3 id="{anchor}">{previous}<a class="chapter-link" href="#{anchor}">{escape(item["title"])}</a></h3>'
            f'<p>{escape(item["copy"])}</p>'
        )
    outline = as_list(chapters, "ol", "steps")
    practice = detail["practice"]
    extension = practice["extension"]
    explanation = practice.get("explanation")
    term = f'<p class="exercise-note">{escape(explanation)}</p>' if explanation else ""
    practice_chapter = course["practice_chapter"]
    practice_followup = (
        f'<p class="chapter-bridge"><strong>Passender Kursabschnitt.</strong> {outline_link(course, practice_chapter)}</p>'
        if practice_chapter else ""
    )
    requirements = ""
    if detail.get("requirements"):
        requirements = f'<section id="voraussetzungen"><h2>Was du brauchst</h2>{plain_list(prerequisite, css="goals")}</section>'
    related = render_course_options(related_courses(course, courses), "Verwandte Kurse im Vergleich", compared_course=course)
    questions = comparison_links(course["comparison_questions"])
    compare_section = f'<section><h2>Welcher Kurs passt zur Aufgabe?</h2>{questions}</section>' if questions else ""
    links = [(guide["title"], f'/artikel/{guide["slug"]}/') for guide in guides if guide["course"] == course["slug"]]
    links.extend((case["short"], practice_path(case)) for case in cases if case["course"] == course["slug"])
    links.extend((area["label"] + " am Praxisfall", area_path(slug)) for slug, area in course["work_areas"])
    if course["slug"] == FEATURED[-1]:
        links.extend([
            ("Ist KI-Schulung für Mitarbeitende Pflicht?", "/artikel/ist-ki-schulung-pflicht/"),
            ("Was in einen KI-Schulungsnachweis gehört", "/artikel/ki-schulungsnachweis/"),
            ("KI-Kompetenzplan mit ausgefülltem Beispiel", COMPETENCE_PLAN),
            ("Fristen zur EU-KI-Verordnung", "/ai-act-fristen/"),
        ])
    resources = ""
    if links:
        resources = '<section><h2>Zum Nachlesen</h2>' + as_list(
            [f'<a href="{url}">{escape(label)}</a>' for label, url in links], css="text-links"
        ) + "</section>"
    preview = ""
    cover_target = "#arbeitsprobe"
    cover_action = "Arbeitsprobe ansehen"
    if course["video"]:
        video = course["video"]
        length = f'{round(video["durationSeconds"])} Sek.'
        heading = "Video zur kostenlosen Arbeitsprobe" if video.get("kind") == "work_sample" else "Schau dir den Kurseinstieg an"
        credit = '<p class="booking-note">Redaktionelle Arbeitsprobe mit synthetischer Sprecherstimme.</p>' if video.get("syntheticVoice") else ""
        preview = (
            f'<section id="vorschau" class="course-video"><h2>{heading}</h2>'
            f'{video_player(course)}{credit}<p><a href="{watch_path(course)}">Vorschau mit Transkript · {length}</a></p></section>'
        )
        cover_target = "#vorschau"
        cover_action = "Videovorschau ansehen · " + length.replace(" ", "\u00a0")
    evidence = evidence or default_course_evidence(course)
    sample_path = escape(evidence["url"])
    cover_image = picture(course["cover"], priority=True, sizes="(max-width: 760px) 132px, 360px")
    cover_url = "/assets/" + course["cover"]["file"]
    learning_links = [way for way in ways if course["slug"] in way["courses"]]
    open_tasks = "".join(
        f'<p><a data-journey="learning_open" href="{learning_path(way)}#aufgabe">Kostenlose Einstiegsaufgabe: {escape(way["label"])}</a></p>'
        for way in learning_links
    )
    course_goal = escape(course["goals"][1])
    timing = '<p>Die angegebene Laufzeit zählt das Video. Plane für Übungen und Wiederholung zusätzliche Zeit ein.</p>' if detail.get("durationMinutes") else ""
    ancestors = [("Startseite", "/"), ("Kurse", "/kurse/")]
    completion = (
        '<p class="booking-note" data-completion-note>Der Kurs enthält einen Abschlusstest und ein Udemy-Kurszertifikat. '
        f'<a class="hero-text-link" href="{COMPETENCE_PLAN}#artikel-4">Maßnahmen zur KI-Kompetenz nach Artikel 4 einordnen</a>.</p>'
        if course["slug"] == FEATURED[-1] else ""
    )
    work_sample = render_course_evidence(course, evidence)
    practice_example = ""
    if (course["lesson_example"] or {}).get("basedOnPractice"):
        lesson_example = render_lesson_example(course, figure=term + example_image, next_task=open_tasks)
    else:
        lesson_example = render_lesson_example(course)
        practice_example = f"""
        <section class="exercise" id="praxisbeispiel">
          <p class="section-label">Praxisbeispiel</p>
          <h2>{escape(practice["title"])}</h2><p>{escape(practice["brief"])}</p>
          {term}{example_image}{plain_list(practice["steps"], "ol", "goals")}
          <details id="praxis-ergebnis"><summary>Eigenes Ergebnis mit der Musterlösung abgleichen</summary>
            <p>{escape(practice["result"])}</p>
          </details>
          <section aria-labelledby="gegenprobe"><h3 id="gegenprobe">Gegenprobe</h3>
            <p>{escape(extension["task"])}</p>
            <details><summary>Erwartetes Ergebnis anzeigen</summary><p>{escape(extension["check"])}</p></details>
          </section>
          {practice_followup}
          <p><strong>Im vollständigen Kurs geht es weiter.</strong> {course_goal}</p>
          {open_tasks}
        </section>"""
    if course_path(course) == BELEG_COURSE:
        practice_example += f"""
        <section><h2>Gleiche Summe, andere Fehler</h2>
          <p>Bestellung und Rechnung ergeben je 220 Euro. Prüfe vier Positionen einzeln und speichere deine Differenzliste.</p>
          <a class="action-link" href="{BELEG_TOOL}">Drei-Wege-Abgleich im Browser starten</a>
        </section>"""
    practice_example += extra_practice(int(course["id"]))
    dbt_demo = int(course["id"]) == 7501463
    demo_jump = ""
    if dbt_demo:
        practice_example += (ROOT / "_catalog" / "dbt-join.html").read_text(encoding="utf-8")
        demo_jump = '<a class="hero-text-link" href="#dbt-join">17 oder 34 Stück? SQL-Join ausprobieren</a>'

    body = f"""    <section class="page-hero course-hero">
      <div class="wrap">
        {breadcrumb(ancestors, course["title"])}
        <div class="course-hero-grid">
          <div class="course-hero-copy">
            <h1>{title}</h1>{lead}
            <div class="hero-booking" data-inline-booking>
              <a class="button button-outline" data-practice-course="{course["slug"]}" data-practice-position="hero" href="{sample_path}">Arbeitsprobe starten</a>
              {booking_link(course, "hero", label="Kurs & Preis auf Udemy")}
              {DISCLOSURE}{completion}
            </div>
          </div>
          <a class="course-cover" href="{cover_target}" aria-label="{escape(cover_action)}">
            {cover_image}
            <span>{escape(cover_action)}</span>
          </a>
          <div class="course-proof">
            {facts_list}
            {render_udemy_rating(course["rating"])}
            <div class="fit-check">
              <p><strong>Für wen?</strong> {escape(course["audience"].rstrip("."))}.</p>
              {short_prerequisite}
            </div>
            <details class="hero-outcome"><summary>Ergebnis der Arbeitsprobe</summary><p>{escape(evidence["result"])}</p></details>
            <div class="course-jump">
              <a class="topic-label {course["topic"]}" href="{topic_path(topic)}">{escape(topic["label"])}</a>{proof_link}{demo_jump}
              <a class="hero-text-link" href="#buchungsfragen">Fragen zu Dauer und Buchung</a>
            </div>
          </div>
          <div class="course-sample-info">
            {lernfigur(course["topic"])}
            <h2>Kostenlos ausprobieren</h2>
            <p>{escape(course["sample_access"])}</p>
            <p>{escape(evidence["time"])}</p>
            <div class="course-save">
              <button type="button" data-save-course="{course["slug"]}" aria-pressed="false" hidden>Kurs merken</button>
              <span class="save-status" role="status"></span>
            </div>
          </div>
        </div>
      </div>
    </section>
    <nav class="wrap course-map" aria-label="In diesem Kurs">
      {'<a href="#vorschau">Vorschau</a>' if preview else ''}
      <a href="#arbeitsprobe">Arbeitsprobe</a>
      <a href="#lernziele">Lernziele</a>
      <a href="#kursaufbau">Kursinhalt</a>
      <a href="#fragen">Häufige Fragen</a>
      <a href="#alternativen">Ähnliche Kurse</a>
    </nav>
    <div class="wrap detail">
      <div class="prose">
        {preview}{work_sample}{lesson_example}{practice_example}
        <section id="lernziele"><h2>Was du aus dem Kurs mitnimmst</h2>{intro}{plain_list(course["goals"], css="goals")}{note_line}</section>
        {requirements}
        <section id="kursaufbau"><h2>So ist der Kurs aufgebaut</h2>{outline}</section>
        <section id="fragen"><h2>Häufige Fragen zum Kurs</h2>{faq_block(detail["faq"])}</section>
        {resources}
        {compare_section}
        <div id="alternativen">{related}</div>
        <section class="course-end" data-inline-booking id="buchungsfragen">
          <h2>Auf Udemy weiterlernen</h2>
          {timing}
          <p>Den aktuellen Preis, die Zugangsbedingungen und Angaben zum Kursnachweis findest du auf Udemy.
          <a href="{HELP}#buchung">Hilfe zu Buchung und Zugang</a></p>
          {booking_link(course, "course_end", "button button-dark")}{DISCLOSURE}
        </section>
        {feedback_form("course_fit_feedback", "Was brauchst du noch für deine Kursentscheidung?", (
            ("criteria_clear", "Die Angaben reichen mir"), ("level_unclear", "Ich bin beim Niveau unsicher"),
            ("tool_unclear", "Ich bin beim Werkzeug unsicher"), ("time_unclear", "Der Zeitaufwand ist unklar")), course["slug"])}
      </div>
      <aside class="booking">
        <h2>Auf einen Blick</h2>
        <dl><div><dt>Dozent</dt><dd><a href="/dozent/">{INSTRUCTOR}</a></dd></div>
        <div><dt>Sprache</dt><dd>Deutsch</dd></div>
        <div><dt>Plattform</dt><dd>Udemy</dd></div></dl>
        <a class="action-link" data-practice-course="{course["slug"]}" data-practice-position="aside" href="{sample_path}">Zum Praxisbeispiel</a>
        <p>Den aktuellen Preis und die Buchungsbedingungen findest du direkt auf Udemy.</p>
      </aside>
    </div>
    <aside class="mobile-booking" aria-label="Udemy-Buchung" hidden>
      {booking_link(course, "mobile", "button button-dark", label="Kurs & Preis auf Udemy")}{DISCLOSURE}
    </aside>"""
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
        "educationalLevel": LEVELS[course["level"]], "coursePrerequisites": prerequisite,
        "isPartOf": {"@type": "WebPage", "url": ORIGIN + topic_path(topic), "name": topic["title"]},
        "mainEntityOfPage": ORIGIN + path,
    }
    data["image"] = [ORIGIN + image for image in (cover_url, photo_url) if image]
    if not prerequisite:
        del data["coursePrerequisites"]
    if course["video"]:
        data["subjectOf"] = {"@id": ORIGIN + watch_path(course) + "#video"}
    result_image = practice_share_image(course)
    return page(detail["seoTitle"], detail.get("snippet", course["description"]), path, body,
                [data, crumb_data([*ancestors, (course["title"], path)])],
                image=result_image or cover_url,
                image_alt=course["lesson_example"]["heroResult"] if result_image else "",
                styles=("/kurse/kursentscheidung.css", "/assets/kursnavigation.css") + (("/assets/dbt-join.css",) if dbt_demo else ()),
                script=("/kurse/buchung.js", "/assets/lernen.js", "/assets/kurskomfort.js", "/assets/kursnavigation.js")
                       + (("/assets/uebung.js",) if lesson_example else ())
                       + (("/assets/dbt-join.js",) if dbt_demo else ()))


def render_comparison(by_slug, evidence, questions):
    title = "KI-Kurse auf Udemy vergleichen"
    description = "Vergleiche Lernziele, Niveau, Voraussetzungen und Laufzeit deiner Auswahl. Drei Beispielkurse helfen beim Einstieg."
    picks = [
        (by_slug[FEATURED[0]], "Widersprüche zwischen Dokumenten mit Fundstellen klären"),
        (by_slug[CSV_COURSE], "Eine CSV prüfen und einen belegbaren Monatsbericht erstellen"),
        (by_slug[FEATURED[1]], "Einen Python-Prüfer vom Briefing bis zum Release bauen"),
    ]
    rows = []
    overview = []
    defaults = [course["slug"] for course, _ in picks]
    placeholder = '<option value="">Kurs auswählen</option>'
    selectors = "".join(
        f'<div><label for="vergleich-{i}">Kurs {i}{" (optional)" if i == 3 else ""}</label>'
        f'<select id="vergleich-{i}" name="kurs"{" required" if i < 3 else ""}>{placeholder}</select></div>'
        for i in range(1, 4)
    )
    compare_data = {
        c["slug"]: {"title": c["title"], "goal": c["goals"][0], "path": course_path(c), "level": LEVELS[c["level"]],
                    "requires": sorted(c["detail"]["requirements"], key=requirement_order),
                    "duration": duration_text(c["detail"]["durationMinutes"]) + " Video" if c["detail"].get("durationMinutes") else "Siehe Kursseite",
                    "trial": evidence.get(c["slug"], default_course_evidence(c))["time"],
                    "sample": absolute_sample_path(c, evidence.get(c["slug"])),
                    "sampleAccess": c["sample_access"],
                    "watch": watch_path(c) if c["video"] else "",
                    "tools": ", ".join(TOOLS[tool] for tool in c["tools"]),
                    "udemy": referral_url(c)}
        for c in by_slug.values()
    }
    compare_json = json.dumps(compare_data, ensure_ascii=False, separators=(",", ":")) + "\n"
    index_url = versioned_generated_asset(COMPARISON_INDEX, compare_json)
    for course, outcome in picks:
        detail = course["detail"]
        row = compare_data[course["slug"]]
        conditions = plain_list(row["requires"], css="compare-requirements") or "Siehe Kursseite"
        if row["requires"]:
            conditions += (f'<a class="action-link" href="{row["path"]}#voraussetzungen" '
                           f'aria-label="Voraussetzungen auf der Kursseite · {escape(row["title"])}">'
                           'Voraussetzungen auf der Kursseite</a>')
        sample_link = f'<a class="action-link" href="{escape(row["sample"])}">Arbeitsprobe</a>'
        overview.append(f"""<li class="compare-brief">
          <h3><a href="{row["path"]}">{escape(row["title"])}</a></h3>
          <p data-compare-brief-meta>{escape(row["level"])} · {escape(row["duration"])}</p>
          <p data-compare-brief-goal>{escape(outcome)}</p>
          <p data-compare-brief-tools>{escape(row["tools"])}</p>
          <a class="action-link" href="{escape(row["sample"])}" data-compare-brief-sample>Arbeitsprobe starten</a>
          <p class="sample-access" data-compare-brief-access>{escape(row["sampleAccess"])}</p>
        </li>""")
        video_link = f' · <a class="action-link" href="{row["watch"]}">Video</a>' if row["watch"] else ""
        rows.append(f"""<tr role="row">
          <th scope="row" role="rowheader"><a href="{course_path(course)}">{escape(course["title"])}</a></th>
          <td role="cell" data-compare-field="goal"><span class="comparison-key">Ergebnis</span>{outcome}</td>
          <td role="cell" data-compare-field="level"><span class="comparison-key">Für wen</span>{LEVELS[course["level"]]}</td>
          <td role="cell" data-compare-field="tools"><span class="comparison-key">Werkzeuge</span>{escape(row["tools"])}</td>
          <td role="cell" data-compare-field="requires"><span class="comparison-key">Voraussetzungen</span>{conditions}</td>
          <td role="cell" data-compare-field="duration"><span class="comparison-key">Videolänge</span>{duration_text(detail["durationMinutes"])} Video</td>
          <td role="cell" data-compare-field="trial"><span class="comparison-key">Arbeitsprobe</span>{escape(row["trial"])}</td>
          <td role="cell" data-compare-field="sampleAccess"><span class="comparison-key">Zugang zur Probe</span>{escape(row["sampleAccess"])}</td>
          <td role="cell">{sample_link}{video_link}</td>
          <td role="cell">{booking_link(course, "comparison", "action-link")}</td>
        </tr>""")
    ancestors = [("Startseite", "/"), ("Kurse", "/kurse/")]
    body = f"""    <section class="page-hero comparison-hero"><div class="wrap">{breadcrumb(ancestors, "Kurse vergleichen")}{lernfigur("themen")}
      <h1>{title}</h1><p>{description}</p>
    </div></section>
    <section class="wrap section compare-page">
      <section id="vergleich-ueberblick" aria-labelledby="vergleich-ueberblick-titel">
        <h2 class="sr-only" id="vergleich-ueberblick-titel">Die Kurse auf einen Blick</h2>
        <ul class="compare-brief-list" id="vergleich-kurzliste">{"".join(overview)}</ul>
        <p><a class="action-link" href="#vergleich-details">Alle Unterschiede und Voraussetzungen ansehen</a></p>
      </section>
      <template id="vergleich-kurzkarte"><li class="compare-brief">
        <h3><a></a></h3>
        <p data-compare-brief-meta></p><p data-compare-brief-goal></p><p data-compare-brief-tools></p>
        <a class="action-link" data-compare-brief-sample>Arbeitsprobe starten</a>
        <p class="sample-access" data-compare-brief-access></p>
      </li></template>
      <details class="comparison-presets"><summary>Vergleich nach Arbeitsaufgabe wählen</summary>
        {comparison_links(questions)}
      </details>
      <form class="compare-picker" id="kursvergleich-auswahl" data-defaults="{','.join(defaults)}" data-index="{index_url}" hidden>
        <details id="vergleich-kurse-waehlen"><summary>Kursauswahl ändern</summary>
        <p><label for="vergleich-suche">Kurse nach Titel oder Werkzeug filtern</label>
        <input type="search" id="vergleich-suche" maxlength="160" autocomplete="off"></p>
        <fieldset><legend>Eigene Kurse vergleichen</legend><div class="compare-fields">{selectors}</div></fieldset>
        <div class="compare-actions">
          <button type="submit" class="button button-dark">Auswahl vergleichen</button>
          <button type="button" class="reset-button" id="vergleich-leeren">Auswahl leeren</button>
        </div>
        </details>
        <label class="compare-actions"><input id="vergleich-unterschiede" type="checkbox"> Nur Unterschiede anzeigen</label>
        <p id="vergleich-unterschiede-status" role="status"></p>
        <p id="vergleich-status" role="status"></p>
      </form>
      <p id="vergleich-ladestatus" role="status" hidden></p>
      <a class="action-link" id="vergleich-neuladen" href="{COMPARISON}" hidden>Auswahl erneut laden</a>
      <div id="vergleich-leer" class="empty" hidden>
        <a class="action-link" href="/kurse/">Im Katalog passende Kurse auswählen</a>
        <p><a href="/kurse/?niveau=einstieg">Mit einem Einstiegskurs beginnen</a></p>
      </div>
      <p>Vergleiche zuerst Lernziel und Voraussetzungen. Die Videolänge gibt dir einen Anhaltspunkt für die Kurswahl.
      Für die Arbeitsprobe sowie Üben und Wiederholen kannst du zusätzliche Zeit einplanen.</p>
      <div class="table-wrap" id="vergleich-details">
        <table class="comparison" role="table"><caption>Lernziel, Einstieg und Zeitaufwand</caption>
          <thead role="rowgroup"><tr role="row"><th scope="col">Kurs</th><th scope="col" data-compare-field="goal">Ergebnis</th><th scope="col" data-compare-field="level">Für wen</th>
          <th scope="col" data-compare-field="tools">Werkzeuge</th><th scope="col" data-compare-field="requires">Voraussetzungen</th>
          <th scope="col" data-compare-field="duration">Videolänge</th>
          <th scope="col" data-compare-field="trial">Arbeitsprobe</th><th scope="col" data-compare-field="sampleAccess">Zugang zur Probe</th><th scope="col">Ausprobieren</th><th scope="col">Buchung</th></tr></thead>
          <tbody id="vergleich-liste" role="rowgroup">{''.join(rows)}</tbody>
        </table>
      </div>
      {DISCLOSURE}
      <p>Vergleiche nach Aufgabe. <a href="{COMPARISON}?kurse={FEATURED[0]},notebooklm-fur-einsteiger-quellen-prufen-und-auswerten,ollama-im-buro-dokumente-lokal-prufen-und-belegen">Quellen mit drei Werkzeugen prüfen</a></p>
      <p><a href="/kurse/">Zum vollständigen Katalog</a> · <a href="/artikel/chatgpt-notebooklm-quellen-vergleich/">Zwei Werkzeuge an derselben Quellenaufgabe vergleichen</a></p>
    </section>"""
    rendered = page(title, description, COMPARISON, body, [
        item_list([course for course, _ in picks]),
        crumb_data([*ancestors, ("Kursvergleich", COMPARISON)]),
    ], script="/kurse/vergleich.js", styles=("/assets/vergleich.css", "/kurse/kursentscheidung.css"))
    return rendered, compare_json


def requirement_order(text):
    match = re.search(r"Browser|Installation|Windows|macOS|Linux|Konto|Zugang|Tarif", text, re.I)
    if not match:
        return 2
    return 1 if match[0].lower() in {"konto", "zugang", "tarif"} else 0


def absolute_sample_path(course, evidence=None):
    sample = (evidence or default_course_evidence(course))["url"]
    return course_path(course) + sample if sample.startswith("#") else sample


def demo_path(video):
    return f'/vorschauen/{video["slug"]}/'


def render_watch(course, evidence=None, demo=None):
    video = demo or course["video"]
    path = demo_path(video) if demo else watch_path(course)
    title = video["title"]
    description = video["description"]
    poster = video_poster(video)
    ancestors = [("Startseite", "/"), ("Kurse", "/kurse/"), ("Kursdetails", course_path(course))]
    seconds = round(video["durationSeconds"])
    sample_link = ""
    if video.get("kind") == "work_sample":
        sample_url = demo["exercise"] if demo else absolute_sample_path(course, evidence)
        label = "Mit den Daten aus dem Video üben" if demo else "Zur passenden Arbeitsprobe"
        sample_link = f'<p class="watch-exercise"><a class="button button-dark" href="{escape(sample_url)}">{label}</a></p>'
    transcript_parts = video["transcript"].split("\n\n")
    headings = [chapter["label"] for chapter in video.get("chapters", [])]
    if not headings and video.get("kind") == "work_sample" and len(transcript_parts) == 3:
        headings = ["Aufgabe", "Ergebnis", "Gegenprobe"]
    transcript = "".join(
        (f'<h3 id="transkript-{i + 1}">{escape(headings[i])}</h3>' if i < len(headings) else "")
        + f'<p>{escape(paragraph)}</p>' for i, paragraph in enumerate(transcript_parts)
    )
    credit = '<p class="booking-note">Redaktionelle Arbeitsprobe mit synthetischer Sprecherstimme.</p>' if video.get("syntheticVoice") else ""
    if source := video.get("voiceSource"):
        credit = (f'<p class="booking-note">Redaktionelle Arbeitsprobe mit synthetischer Sprecherstimme. '
                  f'<a href="{escape(source)}">Quelle der Stimme</a></p>')
    if video.get("visualOnly"):
        credit = '<p class="booking-note">Bildschirm-Demo mit Texteinblendungen, deutschen Untertiteln und Transkript.</p>'
    schema = {"@type": "VideoObject", "@id": ORIGIN + path + "#video", "name": title, "description": description,
              "duration": f"PT{seconds}S", "thumbnailUrl": ORIGIN + poster,
              "uploadDate": video["uploadedOn"], "contentUrl": ORIGIN + "/assets/vorschauen/" + video["file"],
              "transcript": video["transcript"], "inLanguage": "de"}
    chapters = ""
    if demo:
        entries = video["chapters"]
        clips = []
        links = []
        for i, entry in enumerate(entries):
            start = entry["second"]
            stop = entries[i + 1]["second"] if i + 1 < len(entries) else seconds
            href = f'{path}?t={start}#video'
            clips.append({"@type": "Clip", "name": entry["label"], "startOffset": start, "endOffset": stop, "url": ORIGIN + href})
            links.append(f'<a href="{href}" data-video-start="{start}">{start // 60}:{start % 60:02d} · {escape(entry["label"])}</a>'
                         f' · <a href="#transkript-{i + 1}" aria-label="Kapitel lesen · {escape(entry["label"])}">Kapitel lesen</a>')
        schema["hasPart"] = clips
        chapters = f'<nav aria-label="Videokapitel">{as_list(links, css="text-links")}</nav>'
    playback_help = (
        '\n      <div id="video-ladefehler" class="resource-card" hidden>'
        '<p role="status">Das Video konnte nicht geladen werden. Die Erklärung steht im Transkript.</p>'
        '<div class="compare-actions"><button type="button" class="reset-button">Video erneut laden</button>'
        '<a href="#transkript">Transkript lesen</a></div></div>' if demo else ""
    )
    followup = (
        f'<p><a href="{demo_path(course["demo"])}">Ausführliche Video-Demo ansehen</a></p>'
        if not demo and course.get("demo") else ""
    )
    body = f"""    <section class="page-hero watch-heading"><div class="wrap">{breadcrumb(ancestors, "Vorschau")}
      <h1>{escape(title)}</h1>
    </div></section>
    <article class="wrap section prose course-video watch-page">
      {video_player({**course, "video": video}, preload="metadata", video_id="video")}{playback_help}
      {sample_link}
      <p>{escape(description)}</p>
      {credit}
      {followup}{chapters}
      <p><a href="/assets/vorschauen/{escape(video["file"])}">Video als MP4 öffnen</a></p>
      <section id="transkript"><h2>Transkript</h2>{transcript}</section>
      <section><h2>Zum vollständigen Kurs</h2><p><a href="{course_path(course)}">{escape(course["title"])}</a></p>
      {booking_link(course, "watch", "button button-dark")}{DISCLOSURE}</section>
    </article>"""
    return page(title, description, path, body,
                [schema, crumb_data([*ancestors, (title, path)])], image=poster,
                script="/assets/video-kapitel.js" if demo else "")


def render_article_video(video, course):
    path = article_video_path(video)
    title = video["heading"]
    poster = article_video_poster(video)
    article = f'/artikel/{video["article"]}/'
    source = "https://www.youtube.com/watch?v=" + video["id"]
    player = article_video_player_url(video)
    ancestors = [("Startseite", "/"), ("Wissen", "/artikel/"), (video["articleTitle"], article)]
    schema = {"@type": "VideoObject", "name": video["title"], "description": video["description"],
              "duration": f'PT{video["durationSeconds"]}S', "thumbnailUrl": ORIGIN + poster,
              "uploadDate": video["uploadedOn"], "embedUrl": player, "inLanguage": "de"}
    body = f"""    <section class="page-hero"><div class="wrap">{breadcrumb(ancestors, "Video")}
      <h1>{escape(title)}</h1><p>{escape(video["description"])}</p>
    </div></section>
    <article class="wrap section prose course-video watch-page">
      <div class="watch-embed">
        <img src="{poster}" width="1280" height="720" alt="" fetchpriority="high">
        <button type="button" class="button button-dark" data-video-player hidden>Video auf dieser Seite abspielen</button>
        <template><iframe src="{player}?autoplay=1" title="{escape(video["title"])}" width="1280" height="720"
          allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></template>
      </div>
      <p>Beim Abspielen auf dieser Seite lädt der Player von YouTube. <a href="{source}">Direkt auf YouTube ansehen</a></p>
      <p>Veröffentlicht am {visible_date(video["uploadedOn"], include_year=True)}.</p>
      <section><h2>Zum Thema weiterlesen</h2><p>{escape(video["lesson"])}</p>
        <p><a href="{article}">{escape(video["articleTitle"])}</a></p></section>
      <section><h2>Den sicheren KI-Einsatz üben</h2>{booking_link(course, "article_video", "button button-dark")}{DISCLOSURE}</section>
    </article>"""
    return page(title, video["description"], path, body,
                [schema, crumb_data([*ancestors, (title, path)])],
                script="/assets/video-wiedergabe.js", image=poster)


def render_instructor(portrait, courses, topics):
    path = "/dozent/"
    ancestors = [("Startseite", "/")]
    description = "Dominik Schuller entwickelt deutschsprachige Udemy-Praxiskurse zu KI, ChatGPT, NotebookLM und OpenAI Codex."
    recent = recently_listed(courses)
    newest_jump = ""
    newest_section = ""
    if recent:
        newest_date = recent[0]["listedOn"]
        newest = [course for course in recent if course["listedOn"] == newest_date]
        newest_jump = '<a class="action-link" href="#neue-kurse">Neueste Kurse ansehen</a>'
        further = newest[4:]
        further_courses = ""
        if further:
            label = "Weiteren Kurs anzeigen" if len(further) == 1 else f"{len(further)} weitere Kurse anzeigen"
            further_courses = f'<details><summary>{label}</summary>{course_list(further)}</details>'
        newest_section = f'''<section id="neue-kurse" class="recent" aria-labelledby="neue-kurse-titel">
          <h2 id="neue-kurse-titel">Neueste Kurse</h2>
          <p>In den Katalog aufgenommen am {visible_date(newest_date, include_year=True)}.</p>
          {course_list(newest[:4])}
          {further_courses}
          <p><a href="{NEW_COURSES}">Alle Neuheiten im Katalog</a></p>
        </section>'''
    course_groups = []
    umlauts = str.maketrans("äöü", "aou")
    for key, topic in topics.items():
        group = sorted(
            (course for course in courses if course["topic"] == key),
            key=lambda course: course["title"].casefold().translate(umlauts),
        )
        if group:
            course_groups.append(
                f'<details><summary>{escape(topic["label"])} ({len(group)})</summary>'
                f'{course_list(group)}</details>'
            )
    demos = [course for course in courses if course["video"]]
    sample_groups = []
    for key, topic in topics.items():
        links = [f'<a href="{watch_path(course)}">{escape(course["video"]["title"])}</a>'
                 for course in demos if course["topic"] == key]
        if links:
            sample_groups.append(f'<details><summary>{escape(topic["label"])} ({len(links)})</summary>'
                                 f'{as_list(links, css="text-links")}</details>')
    samples = "".join(sample_groups)
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Dozent")}{lernfigur("teams")}<h1>{INSTRUCTOR}</h1><p>{description}</p>
      <nav class="hero-links" aria-label="Kurse auf der Dozentenseite">
        <a class="action-link" href="#alle-kurse">Alle {len(courses)} Kurse</a>
        {newest_jump}
      </nav>
    </div></section>
    <div class="wrap section instructor">
      <figure>{picture(portrait, priority=True)}<figcaption>{escape(portrait["caption"])}</figcaption></figure>
      <div class="prose">
        <section><h2>So lernst du in meinen Kursen</h2>
          <p>Ich baue die Kurse um Aufgaben, die du mit eigenen Ergebnissen abschließen kannst. Bei ChatGPT kann das ein anhand von Belegen geprüfter Monatsbericht sein. Bei Codex ist es ein Python-Werkzeug, dessen Fehlerfälle du mit Tests nachvollziehst.</p>
          <p>In den Kursen zur KI-Kompetenz geht es darum, Chancen und Risiken einzuordnen und KI-Ausgaben sorgfältig zu prüfen. Einige Lehrvideos stellen mich mit einem Kursavatar dar. Die Kursseiten zeigen dir Lernziele, Voraussetzungen und ein Beispiel für die Arbeitsweise.</p>
          <a class="button button-dark" href="/kurse/">Alle Kurse entdecken</a>
          <p><a href="{PROFILE}">Dozentenprofil auf Udemy</a> · <a href="{YOUTUBE_CHANNEL}">Kursdemos auf YouTube</a>
            · <a href="{HELP}#anbieter">Anbieter und Kontakt</a></p>
        </section>
        <section id="arbeitsweise"><h2>Woran du meine Arbeitsweise erkennst</h2>
          <p>Bei einer passenden Summe frage ich zuerst, welche Zeilen sie erklären. In meiner Excel-Übung ergibt zweimal drei genau sechs. Trotzdem lasse ich den Fall offen. Denn eine Zeile könnte beim Export doppelt entstanden sein.</p>
          <p><a href="{EDITORIAL}#beispiel">Die neun Originalzeilen und meinen Prüfweg ansehen</a></p>
          <p>Ich betreibe ki-pflichtschulung.online. Die Beispiele kannst du hier ohne Konto ausprobieren. Bei einer Buchung über meine Empfehlungslinks erhalte ich eine Provision von Udemy. <a href="/impressum.html">Impressum und Kontakt</a></p>
          <p>Für den Unterricht findest du <a href="{MATERIALS}#unterricht">einen Ablauf für 15 Minuten</a> und zugehörige Quellenangaben.</p>
        </section>
        {newest_section}
        <section><h2>So sehen die Kursaufgaben aus</h2>
          <ul class="text-links">
            <li><a href="{PRACTICE}excel-listen-fuehrende-nullen-abgleichen/#loesung">Excel-Abgleich</a> · Prüftabelle gegen fiktive Einzelzeilen abgleichen.</li>
            <li><a href="{PRACTICE}ki-antworten-mit-fundstellen-pruefen/#pruefweg">Quellenprüfung</a> · Eine Aussage am Originalsatz belegen.</li>
            <li><a href="{PRACTICE}ki-generierten-python-csv-import-pruefen/#gegenprobe">Python-CSV-Import</a> · Fehler anhand fester Testdaten wiederholen.</li>
          </ul>
          {samples}<p><a href="/vorschauen/">Alle Videos durchsuchen</a> · <a href="{EDITORIAL}">So prüfen wir die Praxisfälle</a></p>
        </section>
        <section id="vor-ort"><h2>Vor-Ort-Schulung auf Anfrage</h2>
          <p>Für größere Unternehmen sind Vor-Ort-Termine nach individueller Vereinbarung möglich. Schreib uns, in welcher Stadt, für wie viele Teilnehmende und zu welchen Aufgaben ihr eine Schulung sucht.</p>
          <p><a href="/anfrage/">Anfrage für einen Vor-Ort-Termin stellen</a></p>
        </section>
      </div>
    </div>
    <section id="alle-kurse" class="wrap section prose recent" aria-labelledby="alle-kurse-titel">
      <h2 id="alle-kurse-titel">Alle {len(courses)} Kurse</h2>
      <p>Öffne ein Thema. Die Kurse darin sind alphabetisch sortiert.</p>
      {"".join(course_groups)}
    </section>
    <section class="featured"><div class="wrap section"><h2>Über diese Themen unterrichte ich</h2>
      <ul class="theme-grid">{theme_items(topics, courses)}</ul>
    </div></section>"""
    data = instructor_data(portrait)
    data.update({"jobTitle": "Dozent für KI-Kurse", "description": description,
                 "subjectOf": {"@id": ORIGIN + path + "#profil"}})
    return page(INSTRUCTOR + " – Dozent für KI-Kurse", description, path, body,
                [data, {"@type": "ProfilePage", "@id": ORIGIN + path + "#profil", "url": ORIGIN + path,
                         "name": INSTRUCTOR + " – Dozent für KI-Kurse", "inLanguage": "de",
                         "mainEntity": {"@id": PERSON},
                         "relatedLink": [PROFILE, YOUTUBE_CHANNEL, ORIGIN + EDITORIAL, ORIGIN + MATERIALS]},
                 crumb_data([*ancestors, ("Dozent", path)])],
                image="/assets/" + portrait["file"])


def replace_generated(text, start, end, content):
    before, remainder = text.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{content}\n{end}{after}"


def legacy_page(filename, route):
    source = (ROOT / filename).read_text(encoding="utf-8")
    source = replace_generated(source, HEADER_START, HEADER_END, site_header(route))
    source = re.sub(r"<title>([^<]+) \| KI-Pflichtschulung</title>",
                    lambda match: "<title>" + search_title(match[1]) + "</title>", source, count=1)
    assets = ("/assets/uebung.js", "/assets/navigation.css")
    if route not in ("/datenschutz.html", "/impressum.html"):
        assets += ("/assets/analytics.js", "/assets/analytics.css")
    if route.startswith("/artikel/"):
        if '/assets/lesebereich.css' not in source:
            source = source.replace('</head>', '  <link rel="stylesheet" href="/assets/lesebereich.css">\n</head>')
        assets += ("/assets/lesebereich.css", "/assets/lernfigur.js", "/assets/lernlicht.js",
                   "/assets/lernlicht.css", "/assets/lernraum.css")
        if 'id="selbst-pruefen"' not in source:
            source = source.replace('<div class="head-outer"><div class="wrap"><div class="head">',
                                    '<div class="head-outer page-hero"><div class="wrap">' +
                                    lernfigur("compliance") + '<div class="head">', 1)
            source = source.replace('<article><div class="col">',
                                    '<article><div class="col"><div id="selbst-pruefen" hidden></div>', 1)
            source = source.replace('</head>', '  <link rel="stylesheet" href="/assets/lernlicht.css">\n'
                                    '  <link rel="stylesheet" href="/assets/lernraum.css">\n'
                                    '  <script src="/assets/lernfigur.js" defer></script>\n'
                                    '  <script src="/assets/lernlicht.js" defer></script>\n'
                                    '  <script src="/assets/artikelfragen.js" defer></script>\n</head>', 1)
        source = re.sub(r'  <script src="/assets/artikelfragen[.]js(?:[?]v=[a-f0-9]+)?" defer></script>\n',
                        lambda _: training_tag("artikel"), source)
    for asset in assets:
        source = re.sub(re.escape(asset) + r"(?:\?v=[a-f0-9]+)?(?=\")", versioned_asset(asset), source)
    return replace_generated(source, FOOTER_START, FOOTER_END, site_footer())


def render_knowledge(guides):
    path = "/artikel/"
    title = "KI im Beruf anwenden"
    description = "Anleitungen für Excel, ChatGPT, NotebookLM und Python mit Beispieldaten und Lösungen. Finde Vorlagen und Antworten zur KI-Kompetenz im Beruf."
    legal = (
        ("Ist eine KI-Schulung Pflicht?", "Für wen Artikel 4 gilt und welche Maßnahmen zur KI-Kompetenz zum konkreten Einsatz passen.",
         "/artikel/ist-ki-schulung-pflicht/"),
        ("Die Risikoklassen des EU AI Act", "Ordne KI-Anwendungen anhand praktischer Beispiele ein.",
         "/artikel/ai-act-risikoklassen/"),
        ("Kundendaten in ChatGPT", "Prüfe, welche Anforderungen beim Umgang mit vertraulichen Angaben gelten.",
         "/artikel/kundendaten-in-chatgpt/"),
        ("Verbotene KI-Praktiken", "Lerne die Verbote nach Artikel 5 der KI-Verordnung kennen.",
         "/artikel/verbotene-ki-praktiken/"),
        ("Maßnahmen zur KI-Kompetenz dokumentieren", "Halte Einsatzfälle, Zielgruppen und Maßnahmen nachvollziehbar fest.",
         "/artikel/ki-schulungsnachweis/"),
        ("KI-Kompetenzplan mit ausgefülltem Beispiel", "Plane eine Maßnahme für eine konkrete Aufgabe und halte den nächsten Prüfanlass fest.",
         COMPETENCE_PLAN),
    )
    practice = [(g["title"], g["description"], f'/artikel/{g["slug"]}/') for g in guides]

    def article_cards(entries):
        return as_list([
            f'<div class="resource-card"><h3><a href="{url}">{escape(label)}</a></h3>'
            f'<p>{escape(copy)}</p></div>' for label, copy, url in entries
        ], css="course-grid")

    ancestors = [("Startseite", "/")]
    body = f"""    <section class="page-hero knowledge-intro"><div class="wrap">
      {breadcrumb(ancestors, "Wissen")}{lernfigur("chatgpt")}
      <h1>{title}</h1><p>Wie prüfst du eine KI-Antwort? Welche Daten kannst du verwenden?
        Hier findest du Anleitungen, Beispieldateien und Vorlagen für deinen Arbeitsalltag.</p>
      <nav class="hero-links" aria-label="Wissenseinstiege">
        <a class="action-link" data-motiv="daten" href="#daten-pruefen">Excel, CSV und PDF</a>
        <a class="action-link" data-motiv="chatgpt" href="#quellen">Antworten prüfen</a>
        <a class="action-link" data-motiv="compliance" href="#eu-ai-act">EU AI Act</a>
        <a class="action-link" data-motiv="themen" href="#praxisanleitungen">Alle Anleitungen</a>
      </nav>
    </div></section>
    <div class="wrap wissenssuche" role="search" hidden>
      <label for="wissen-suche">Was möchtest du üben?</label>
      <div><input type="search" id="wissen-suche" placeholder="Excel, Quellen, Python …" maxlength="120" autocomplete="off">
        <button type="button" hidden>Alle anzeigen</button></div>
      <p role="status"></p>
    </div>
    <section class="wrap section knowledge-section" id="daten-pruefen">
      <h2>PDF, Excel und CSV in der Praxis</h2>
      {article_cards((
          ("PDF-Monatsbericht anhand einer CSV prüfen", "Belege nachrechnen und Abweichungen zur Berichtssumme finden.",
           PRACTICE + "pdf-monatsbericht-anhand-csv-pruefen/#aufgabe"),
          ("Excel-Listen mit führenden Nullen abgleichen", "Prüfe mit Testdaten, welche Artikelnummern beim Import ihre Nullen behalten.",
           PRACTICE + EXCEL_PRACTICE + "/#import-test"),
          ("Eigene CSV-Dateien im Browser vergleichen", "Vergleiche zwei Listen nach ID und sieh, welche Zeilen fehlen oder doppelt vorkommen.", CSV_TOOL),
      ))}
    </section>
    <section class="wrap section knowledge-section" id="quellen">
      <h2>Welche Quelle stimmt?</h2>
      {article_cards((
          ("Die KI nennt den falschen Raum", "Welche Angabe zählt, wenn sich eine E-Mail und die Freigabe widersprechen?",
           PRACTICE + "ki-antworten-mit-fundstellen-pruefen/#aufgabe"),
          ("Quellen mit NotebookLM prüfen", "Vergleiche vier Dokumente und korrigiere den Raum im Briefing.",
           "/artikel/notebooklm-quellen-pruefen/#ausgangsdaten"),
          ("ChatGPT und NotebookLM vergleichen", "Prüfe, wie viele Plätze tatsächlich bestätigt sind.",
           "/artikel/chatgpt-notebooklm-quellen-vergleich/#ausgangsdaten"),
      ))}
    </section>
    <section class="wrap section knowledge-section" id="praxisanleitungen">
      <div class="section-head"><h2>Praxisanleitungen</h2><a class="action-link" href="{MATERIALS}">Unterrichtsmaterial herunterladen</a></div>
      {article_cards(practice)}
    </section>
    <section class="featured" id="eu-ai-act"><div class="wrap section">
      <div class="section-head"><h2>EU AI Act</h2><a class="action-link" href="/ai-act-fristen/">Fristen zur EU-KI-Verordnung</a></div>
      <nav class="knowledge-links" aria-label="Vorlagen und Orientierung">
        <a href="/selbsttest/">KI-Einsatz einordnen</a>
        <a href="/artikel/ki-schulungsnachweis/#vorlage">Word-Vorlage für den Schulungsnachweis</a>
        <a href="/artikel/kundendaten-in-chatgpt/">Welche Daten darf ich verwenden?</a>
      </nav>
      {article_cards(legal)}
    </div></section>
    <section class="wrap section">
      <h2>Selbst weiterlernen</h2>
      <nav class="knowledge-links" aria-label="Lernangebote">
        <a href="{material.STUDY}">KI im Vergleich mit 64 Testfällen</a>
        <a href="{material.TOOLS}">Kostenlose Werkzeuge</a>
        <a href="{material.PATH}">Arbeitsblätter und Schaubilder</a>
        <a href="/vorschauen/">Aufgaben als Video anschauen</a>
        <a href="{PRACTICE}">Praxisfälle mit Musterlösungen</a>
        <a href="{GLOSSARY}">Prüfbegriffe erklärt</a>
        <a data-journey="learning_open" href="{LEARNING}">Kostenlose Aufgaben und Lernwege</a>
        <a href="/kurse/#kurswahl">Wie finde ich einen passenden Kurs?</a>
      </nav>
      <h3>Checkliste zur KI-Kompetenz</h3>
      <p>27 Prüfpunkte für Bestandsaufnahme, Maßnahmen und Dokumentation.</p>
      <p><a class="action-link" href="/checkliste.pdf">Checkliste als PDF herunterladen</a></p>
    </section>"""
    return page(title, description, path, body, [
        collection_page(path, title, description, [(url, label) for label, _, url in (*practice, *legal)]),
        crumb_data([*ancestors, ("Wissen", path)]),
    ], feed=True, styles=("/assets/wissen.css",))


def render_guide(guide, course, topic, cases):
    path = "/artikel/" + guide["slug"] + "/"
    ancestors = [("Startseite", "/"), ("Wissen", "/artikel/")]
    title = guide["title"]
    preferred = absolute_sample_path(course, course["evidence"]).partition("#")[0] == path
    access = (
        f'<p class="sample-access">{escape(course["sample_access"])}</p>'
        if preferred else ""
    )
    further = as_list([
        f'<a href="/artikel/{other}/">{escape(label)}</a>' for other, label in guide["reading"]
    ], css="text-links")
    if further:
        further = f'<section class="guide-next"><h2>Eine ähnliche Aufgabe lösen</h2>{further}</section>'
    author_name = BRAND if guide.get("editorial") else INSTRUCTOR
    author_url = EDITORIAL if guide.get("editorial") else "/dozent/"
    author_id = ORG if guide.get("editorial") else PERSON
    author_type = "Organization" if guide.get("editorial") else "Person"
    steps = as_list(
        [f'<h3>{escape(label)}</h3><p>{escape(copy)}</p>' for label, copy in guide["steps"]],
        "ol", "steps",
    )
    downloads = []
    if guide.get("package"):
        downloads.append(f'<p><a href="{guide_package_path(guide)}" download>Aufgabe, Testdaten und Lösung als ZIP</a></p>')
    for field in ("download", "worksheet", "teaching"):
        asset = guide.get(field)
        if not asset:
            continue
        if not re.fullmatch(r"uebungen/[a-z0-9][a-z0-9.-]+", asset["file"]):
            raise ValueError("Ungültiger Übungsdownload")
        file = ROOT / "assets" / asset["file"]
        size = f"{file.stat().st_size / 1000:.1f}".replace(".", ",")
        kind = escape(file.suffix.lstrip(".").upper())
        downloads.append(f'<p><a href="/assets/{asset["file"]}" download>{escape(asset["label"])} · {kind} · {size} kB</a></p>')
    changes = (
        f'<section id="aenderungen"><h2>Was sich geändert hat</h2>'
        f'<p>{visible_date(guide["updated"], include_year=True)} · {escape(guide["change"])}</p></section>'
        if guide.get("change") else ""
    )
    run = guide.get("observedRun")
    observation = (
        f'<section id="testlauf"><h2>Was im Testlauf herauskam</h2>'
        f'<p>{visible_date(run["date"], include_year=True)} · {escape(run["setup"])}</p>'
        f'{plain_list(run["observations"], css="goals")}'
        f'<p>{escape(run["followup"])}</p><p>{escape(run["limit"])}</p></section>\n        '
        if run else ""
    )
    sources = ""
    inline_source = ""
    if guide.get("links"):
        source_links = []
        for source in guide["links"]:
            label, url = (source["label"], source["url"]) if isinstance(source, dict) else source
            if not url.startswith("https://"):
                raise ValueError("Quellenlinks benötigen HTTPS")
            source_links.append(f'<a href="{escape(url)}">{escape(label)}</a>')
        sources = '<section id="quellen"><h2>Offizielle Quellen</h2>' + as_list(source_links, css="text-links") + '</section>'
        inline_source = f'<p class="guide-byline">Produkt- und Verfahrensgrundlage. {source_links[0]}.</p>'
    pitfall = f'<p><strong>Häufiger Fehler.</strong> {escape(guide["pitfall"])}</p>' if guide.get("pitfall") else ""
    chapter = guide.get("chapter")
    guide_followup = (
        f'<p><strong>Passender Kursabschnitt.</strong> {outline_link(course, chapter, from_guide=True)}</p>'
        if chapter else ""
    )
    summary = f'<p class="guide-summary" id="kurzantwort"><strong>Kurzantwort.</strong> {escape(guide["summary"])}</p>' if guide.get("summary") else ""
    version_note = f'<p class="guide-byline">{escape(guide["versionNote"])}</p>' if guide.get("versionNote") else ""
    alternate_task = ""
    source_comparison = ""
    if guide["slug"] == "datenlisten-mit-chatgpt-abgleichen":
        alternate_task = (f'<p>Du arbeitest in Excel? <a href="{EXCEL_PRACTICE_PATH}#uebungsdateien">'
                          'Lade die Excel-Arbeitsmappe und prüfe, ob führende Nullen erhalten bleiben</a>.</p>')
    if guide["slug"] == "notebooklm-quellen-pruefen":
        alternate_task = (
            f'<p><a href="{PRACTICE}ki-antworten-mit-fundstellen-pruefen/#checkliste">'
            'Checkliste zum Prüfen von KI-Antworten anhand der Originalquelle</a></p>'
        )
        source_comparison = """<section id="fundstellen" aria-labelledby="fundstellen-titel">
          <h2 id="fundstellen-titel">Welche Quelle belegt den Raum?</h2>
          <dl class="text-links">
            <dt><strong>E2 · Werkraum A freigegeben</strong></dt>
            <dd>„Der Werkstatttermin findet am 19. Mai um 18 Uhr in Werkraum A statt.“</dd>
            <dt><strong>R3 · Ersatzraum B angefragt</strong></dt>
            <dd>„Werkraum B ist als Ersatz angefragt. Eine Zusage steht aus.“ Bis dahin gilt E2.</dd>
            <dt><strong>R4 · Werkraum B bestätigt</strong></dt>
            <dd>„Für den 19. Mai um 18 Uhr ist Werkraum B bestätigt.“ Der Raum wechselt, Datum und Uhrzeit bleiben.</dd>
          </dl>
          <p><a href="#durchfuehrung">Fundstellen in Gemini Notebook nachprüfen</a></p>
        </section>"""
    preview = (
        f'<p><a class="action-link" href="{watch_path(course)}">Passende Videovorschau mit Transkript</a></p>'
        if course["video"] else ""
    )
    if guide.get("demo"):
        preview = f'<p><a class="action-link" href="{demo_path(guide["demo"])}">Diese Aufgabe als ausführliche Video-Demo</a></p>' + preview
    sources_jump = ' · <a href="#quellen">Quellen</a>' if sources else ""
    journey = guide.get("journey")
    intro_link, task_link, solution_link = "", "", ""
    offer = (
        f'<div class="compare-actions"><a class="action-link" href="{course_path(course)}">Lernziel des Kurses prüfen</a>\n'
        f'          {booking_link(course, "guide_result", "button button-dark")}</div>{DISCLOSURE}'
    )
    if journey:
        intro_link = '<p><a class="button button-dark" href="#ausgangsdaten">Zur kostenlosen Arbeitsprobe</a></p>'
        task_link = '<p><a class="action-link" href="#durchfuehrung">Aufgabe Schritt für Schritt bearbeiten</a></p>'
        solution_link = ' · <a class="action-link" href="#soll-ergebnis">Ergebnis mit der Musterlösung vergleichen</a>'
        offer = (
            '<p><a class="action-link" href="#weiterlernen">Im passenden Kurs weiterüben</a></p>\n'
            f'          <section id="weiterlernen"><h3>{escape(journey["outcome"])}</h3>'
            f'<p>{escape(journey["copy"])}</p>{practice_course_format(course)}{offer}</section>'
        )
    if source_comparison:
        intro_link = (
            f'<p><a class="button button-dark" href="/assets/{escape(guide["teaching"]["file"])}" download>'
            'Quellen und Musterlösung herunterladen</a></p>'
            '<p><a href="#fundstellen">Die drei entscheidenden Fundstellen ansehen</a> · '
            '<a href="#ausgangsdaten">Zur kostenlosen Arbeitsprobe</a></p>'
        )
    body = f"""    <section class="page-hero"><div class="wrap">
      {breadcrumb(ancestors, "Praxisanleitung")}{lernfigur(guide["topic"])}
      <h1>{escape(title)}</h1>
      <p>{escape(guide["description"])}</p>{intro_link}
      <a class="probe-weg" hidden href="#selbst-pruefen">Am Beispiel testen</a>
    </div></section>
    <div class="wrap section topic-body">
      <article class="prose">
        <p class="guide-byline">Von <a href="{author_url}">{escape(author_name)}</a> · Stand {visible_date(guide["updated"], include_year=True)}
          · <a href="{EDITORIAL}">So prüfen wir die Beispiele</a></p>
        {source_comparison}{summary}{version_note}{inline_source}{alternate_task}
        <nav aria-label="Abschnitte der Praxisanleitung"><a href="#ausgangsdaten">Ausgangsdaten</a>
          · <a href="#durchfuehrung">Prüfweg</a> · <a href="#soll-ergebnis">Soll-Ergebnis</a>{sources_jump}</nav>
        <section id="ausgangsdaten"><h2>Das Beispiel</h2><p>{escape(guide["intro"])}</p>{access}{"".join(downloads)}{preview}{copyable_data(guide["sample"], "anleitung-ausgangsdaten")}{task_link}{practice_share(path + "#ausgangsdaten")}</section>
        <div id="selbst-pruefen" hidden></div>
        <section id="durchfuehrung"><h2>So gehst du vor</h2>{steps}
          <p><a href="{path}#durchfuehrung">Diesen Prüfweg verlinken</a>{solution_link}</p></section>
        <section id="soll-ergebnis"><h2>So prüfst du dein Ergebnis</h2><p>{escape(guide["result"])}</p>{pitfall}{guide_followup}
          <p><a href="{path}#soll-ergebnis">Direkt zum Soll-Ergebnis</a>
          <span id="soll-ergebnis-url" hidden>{ORIGIN}{path}#soll-ergebnis</span>
          <button type="button" class="reset-button" data-copy="soll-ergebnis-url" hidden>Link zum Soll-Ergebnis kopieren</button>
          <span id="soll-ergebnis-url-status" class="data-status" role="status"></span></p>
          {offer}</section>
        {practice_links(cases, "An einem ausführlichen Fall weiterüben")}
        {further}
        {observation}{sources}
        {changes}
      </article>
      <aside class="guide"><h2>Hier kannst du weiterüben</h2>
        <p><a href="{course_path(course)}">{escape(course["title"])}</a></p>
        {booking_link(course, "guide", "button button-dark")}{DISCLOSURE}
        <a class="action-link" href="{topic_path(topic)}">Kurse zum Thema vergleichen</a>
      </aside>
    </div>"""
    article = {"@type": "Article", "mainEntityOfPage": ORIGIN + path, "headline": title,
               "description": guide["description"], "inLanguage": "de",
               "datePublished": guide.get("published", guide["updated"]), "dateModified": guide["updated"],
               "author": {"@type": author_type, "@id": author_id, "name": author_name, "url": ORIGIN + author_url}}
    result_image = practice_share_image(course, "-extern") if preferred else ""
    return page(title, guide["description"], path, body,
                [article, crumb_data([*ancestors, (title, path)])],
                script="/assets/uebung.js", image=result_image or TOPIC_PREVIEWS.get(guide["topic"], ""),
                image_alt=(course["evidence"] or {}).get("result", "") if result_image else "")


def render_video_index(courses, topics, demos, article_videos):
    path = "/vorschauen/"
    title = "KI-Videovorschauen und Praxis-Demos"
    description = "Sieh dir konkrete Arbeitsaufgaben zu Quellen, Daten und Programmierung an. Mit deutschen Untertiteln, Transkripten und Testdaten."

    def length(video):
        minutes, seconds = divmod(round(video["durationSeconds"]), 60)
        return f"{minutes}:{seconds:02d} Min."

    groups = []
    for key, topic in topics.items():
        items = []
        for course in courses:
            if course["topic"] != key or not course["video"]:
                continue
            tools = " ".join(TOOLS[tool] for tool in course["tools"])
            items.append(f'<a href="{watch_path(course)}" data-video-terms="{escape(course["title"] + " " + tools)}">'
                         f'{escape(course["video"]["title"])}</a> · {length(course["video"])}')
        if items:
            groups.append(f'<section><h2>{escape(topic["label"])}</h2>{as_list(items, css="text-links")}</section>')
    more = as_list([f'<a href="{demo_path(video)}">{escape(video["title"])}</a> · {length(video)}'
                    for video in demos], css="text-links")
    overview = as_list([f'<a href="{article_video_path(video)}">{escape(video["heading"])}</a> · {length(video)}'
                        for video in article_videos], css="text-links")
    article_links = f'<h2>Videos zu KI-Kompetenz und Datenschutz</h2>{overview}' if overview else ""
    body = f"""<section class="page-hero"><div class="wrap">{breadcrumb([("Startseite", "/")], "Videos")}{lernfigur("themen")}
      <h1>{title}</h1><p>{description}</p></div></section>
      <section class="wrap section prose"><h2>Ausführliche Demos</h2>{more}
      {article_links}
      <p id="video-filter" hidden><label for="video-suche">Kurze Videos nach Aufgabe oder Werkzeug suchen</label>
      <input id="video-suche" type="search" maxlength="160" aria-controls="video-liste"></p>
      <p id="video-suche-status" role="status"></p><div id="video-liste">{"".join(groups)}</div></section>"""
    video_links = ([(demo_path(v), v["title"]) for v in demos]
                   + [(article_video_path(v), v["heading"]) for v in article_videos]
                   + [(watch_path(c), c["video"]["title"]) for key in topics
                      for c in courses if c["topic"] == key and c["video"]])
    return page(title, description, path, body, [
        collection_page(path, title, description, video_links),
        crumb_data([("Startseite", "/"), ("Videos", path)]),
    ], script="/assets/video-kapitel.js")


def render_video_sitemap(courses, article_videos, demos):
    sources = []
    hosted = [(watch_path(course), course["video"]) for course in courses]
    hosted.extend((demo_path(video), video) for video in demos)
    for path, video in hosted:
        fields = {
            "thumbnail_loc": ORIGIN + video_poster(video),
            "title": video["title"],
            "description": video["description"],
            "content_loc": ORIGIN + "/assets/vorschauen/" + video["file"],
            "duration": str(round(video["durationSeconds"])),
            "publication_date": video["uploadedOn"],
        }
        sources.append((path, fields))
    for video in article_videos:
        sources.append((article_video_path(video), {
            "thumbnail_loc": ORIGIN + article_video_poster(video),
            "title": video["title"], "description": video["description"],
            "player_loc": article_video_player_url(video), "duration": str(video["durationSeconds"]),
            "publication_date": video["uploadedOn"],
        }))
    entries = []
    for path, fields in sources:
        tags = "\n".join(f"      <video:{key}>{escape(value)}</video:{key}>" for key, value in fields.items())
        entries.append(f"  <url>\n    <loc>{ORIGIN}{path}</loc>\n    <video:video>\n{tags}\n    </video:video>\n  </url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
        + "\n".join(entries) + "\n</urlset>\n"
    )


def overview_stamp(document, candidate, previous):
    """An inherited date may advance only for a change in this overview itself."""
    # The main region includes the versioned search/comparison data. Shared styles,
    # scripts, navigation and generated dates in the head are not editorial changes.
    _, opening, rest = document.partition('<main id="inhalt">')
    body, closing, _ = rest.partition('</main>')
    if not opening or not closing or not body.strip():
        raise ValueError("Hauptinhalt für den Datumsvergleich fehlt")
    metadata = re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>', document)
    content = "\n".join(line.rstrip() for line in "\n".join([*metadata, body]).splitlines())
    fingerprint = sha256(content.encode("utf-8")).hexdigest()
    if previous:
        prior = date.fromisoformat(previous["inherited"]).isoformat()
        candidate = prior if previous["content"] == fingerprint else max(prior, candidate)
    return {"content": fingerprint, "inherited": candidate}


def generate(courses, topics, portrait, *, resource_dates=None):
    if resource_dates is None:
        resource_dates = RESOURCE_UPDATED
    tasks = read_json("kurswahl.json")
    suggestions = read_json("suchvorschlaege.json")
    areas = read_json("arbeitsbereiche.json")
    guides = read_json("guides.json")
    ways = read_json("lernwege.json")
    cases = read_json("praxisfaelle.json")
    evidence = read_json("course-evidence.json")
    starts = read_json("einstiege.json")
    article_videos = read_json("article-videos.json")
    demos = read_json("demo-videos.json")
    for name, entries, extra in (
        ("fallproben.json", cases, set()),
        ("ratgeberproben.json", guides, {COMPETENCE_PLAN.split("/")[2]} |
         {route.split("/")[2] for route in LEGACY_ROUTES.values() if route.startswith("/artikel/")}),
    ):
        expected = {item["slug"] for item in entries} | extra
        if mismatch := read_json(name).keys() - expected:
            raise ValueError(f"{name} mit den Seiten abgleichen: {sorted(mismatch)}")
    guide_chapters = read_json("exercise-chapters.json")["guide"]
    by_slug = {course["slug"]: course for course in courses}
    by_id = {int(course["id"]): course for course in courses}
    for source, targets in read_json("kursverweise.json").items():
        if (int(source) not in by_id or int(source) in targets or len(targets) != 2
                or len(set(targets)) != 2 or not set(targets) <= by_id.keys()):
            raise ValueError(f"Ungültige Kursverweise zu {source}")
        by_id[int(source)]["related_ids"] = targets
    reading = read_json("weiterlesen.json")
    guide_slugs = {guide["slug"] for guide in guides}
    for slug, links in reading.items():
        destinations = {other for other, _ in links}
        if (slug not in guide_slugs or len(links) != len(destinations) or slug in destinations
                or not destinations <= guide_slugs or any(not label.strip() for _, label in links)):
            raise ValueError(f"Ungültige Leseempfehlung für {slug}")
    for guide in guides:
        guide["reading"] = reading.get(guide["slug"], [])
    questions = read_json("vergleichsfragen.json")
    for item in questions:
        if (len(item["courses"]) != 2 or len(set(item["courses"])) != 2
                or not set(item["courses"]) <= by_slug.keys() or not item["question"].strip() or not item["explanation"].strip()):
            raise ValueError(f'Ungültige Vergleichsfrage: {item["question"]}')
    demos_by_guide = {video["guide"]: video for video in demos if video.get("guide")}
    demos_by_exercise = {video["exercise"].partition("#")[0]: video for video in demos}
    for video in demos:
        by_slug[video["course"]]["demo"] = video
    for key, task in tasks.items():
        if not re.fullmatch(r"[a-z0-9-]+", key) or not task["courses"] or not task["courses"].keys() <= by_slug.keys():
            raise ValueError(f"Ungültige Kurswahl-Aufgabe: {key}")
    practice_resources = [(case, practice_path(case) + "#aufgabe") for case in cases]
    practice_resources.extend((guide, f'/artikel/{guide["slug"]}/#ausgangsdaten') for guide in guides)
    practice_resources.extend(
        ({"slug": slug, "course": next(iter(area["courses"])), "access": area["access"],
          "journey": {"title": area["taskTitle"], "summary": area["scenario"]}}, area_path(slug) + "#aufgabe")
        for slug, area in areas.items() if area.get("access")
    )
    practice_resources = {resource["slug"]: (resource, href)
                          for resource, href in practice_resources if resource.get("journey")}
    practice_titles = {href: resource["journey"]["title"] for resource, href in practice_resources.values()}
    practice_titles[EXCEL_PRACTICE_PATH + "#import-test"] = "Zwei Excel-Listen abgleichen"
    practice_owners = {slug: resource["course"] for slug, (resource, _) in practice_resources.items()}
    practice_owners[EXCEL_PRACTICE] = EXCEL_COURSE
    for suggestion in suggestions:
        if not set(suggestion["courses"]) <= by_slug.keys():
            raise ValueError("Ein Suchvorschlag verweist auf einen unbekannten Kurs")
        practice = suggestion.get("practice")
        if practice and (practice not in practice_owners or practice_owners[practice] != suggestion["courses"][0]):
            raise ValueError(f"Suchvorschlag und Arbeitsprobe müssen zum selben Kurs führen: {practice}")
        if practice:
            owner = practice_owners[practice]
            target = EXCEL_PRACTICE_PATH + "#import-test" if practice == EXCEL_PRACTICE else practice_resources[practice][1]
            if practice not in areas and absolute_sample_path(by_slug[owner], evidence.get(owner)) != target:
                raise ValueError(f"Kurssuche und Kurskopf brauchen dieselbe Arbeitsprobe: {owner}")
    for course in courses:
        course["tasks"] = {key: task for key, task in tasks.items() if course["slug"] in task["courses"]}
        course["evidence"] = evidence.get(course["slug"])
        course["sample_access"] = (course["evidence"] or {}).get("sampleAccess", DEFAULT_SAMPLE_ACCESS)
        sample = absolute_sample_path(course, course["evidence"])
        course["practice_title"] = practice_titles.get(sample, course["lesson_example"]["title"])
        course["work_areas"] = [(slug, area) for slug, area in areas.items() if course["slug"] in area["courses"]]
        course["comparison_questions"] = [item for item in questions if course["slug"] in item["courses"]]
    starts_by_case = {start["case"]: start for start in starts}
    starts_by_course = {start["course"]: start for start in starts}
    case_courses = {case["slug"]: case["course"] for case in cases}
    if len(starts_by_case) != len(starts) or len(starts_by_course) != len(starts):
        raise ValueError("Jeder Einstieg braucht einen eigenen Kurs und Praxisfall")
    for start in starts:
        if case_courses.get(start["case"]) != start["course"] or start["course"] not in by_slug:
            raise ValueError(f'Kurs und Praxisfall stimmen für den Einstieg {start["label"]} nicht überein')
    # Repeated renders with the same catalog must not accumulate links to exercises.
    topics = {key: {**topic, "resources": list(topic["resources"])} for key, topic in topics.items()}
    guide_tests = read_json("ratgeberproben.json")
    case_tests = read_json("fallproben.json")
    for guide in guides:
        if guide["slug"] in guide_tests and guide["updated"] < TRAINING_UPDATED:
            if guide.get("package"):
                guide.setdefault("packageUpdated", guide["updated"])
            guide.setdefault("published", guide["updated"])
            guide["updated"] = TRAINING_UPDATED
            guide["change"] = "Ein Kurztest zum Beispiel erklärt jede Antwort und führt zurück zum Prüfweg."
        guide["chapter"] = guide_chapters.get(guide["slug"])
        guide["demo"] = demos_by_guide.get(guide["slug"])
        topic = topics[guide["topic"]]
        path = f'/artikel/{guide["slug"]}/'
        if not any(url == path for _, url in topic["resources"]):
            topic["resources"].append([guide["title"], path])
    for case in cases:
        topic = topics[case["topic"]]
        topic["resources"].append([case["short"], practice_path(case)])
        case["demo"] = demos_by_exercise.get(practice_path(case))
        if case["slug"] in case_tests:
            case["updated"] = max(case.get("updated", PRACTICE_PUBLISHED), TRAINING_UPDATED)
        if by_slug[case["course"]]["comparison_questions"]:
            case["updated"] = max(case.get("updated", case.get("publishedOn", PRACTICE_PUBLISHED)), COURSE_PRESENTATION_UPDATED)
    comparison, comparison_index = render_comparison(by_slug, evidence, questions)
    hints = quick_index(courses, suggestions)
    outputs = {
        QUICK_INDEX.lstrip("/"): hints,
        "index.html": render_home(courses, topics, portrait["startseite"], starts, areas,
                                  versioned_generated_asset(QUICK_INDEX, hints)),
        NEW_COURSES.lstrip("/") + "index.html": render_new_courses(courses),
        COURSE_FEED.lstrip("/"): render_course_feed(courses),
        "themen/index.html": render_topics(topics, courses, areas),
        "dozent/index.html": render_instructor(portrait["startseite"], courses, topics),
        "kurse/vergleichen/index.html": comparison,
        COMPARISON_INDEX.lstrip("/"): comparison_index,
        "artikel/index.html": render_knowledge(guides),
        "lernwege/index.html": render_learning_index(ways, by_slug, cases),
        "hilfe/index.html": render_help(),
        "praxis/index.html": render_practice_index(cases, courses, topics),
        "vorschauen/index.html": render_video_index(courses, topics, demos, article_videos),
        CSV_TOOL.lstrip("/") + "index.html": render_csv_tool(),
        **render_browser_tools(page, breadcrumb, crumb_data, ORIGIN),
        **material.render(page, breadcrumb, crumb_data, ORIGIN, resource_dates),
        **material.schaubilder.assets(),
        rechenwerkstatt.PATH[1:] + "index.html": rechenwerkstatt.render(page, breadcrumb, crumb_data, ORIGIN),
        prueflabor.PATH[1:] + "index.html": prueflabor.render(page, breadcrumb, crumb_data, ORIGIN),
        **render_beleg_tool(page, breadcrumb, crumb_data, ORIGIN),
        COMPETENCE_PLAN.lstrip("/") + "index.html": render_competence_plan(by_slug[FEATURED[-1]]),
        MATERIALS.lstrip("/") + "index.html": render_materials(guides),
        "assets/uebungen/unterricht-quellen.txt": "\n".join(
            [f"{INSTRUCTOR} · {BRAND}", "Kostenlose Übungen mit Musterlösungen", ""]
            + [f"{label}\n{ORIGIN}{path}\n" for label, path in [
                ("KI-Unterrichtsmaterial mit Aufgaben und Lösungen", MATERIALS),
                ("20 Arbeitsblätter und 15 Schaubilder", material.PATH),
                ("Messdaten in Excel auswerten", material.PHYSICS),
                ("KI-Vergleich mit Daten und Sollwerten", material.STUDY),
                ("Interaktive Übungen und Werkzeuge", material.TOOLS),
                ("Excel-Listen abgleichen und führende Nullen erhalten", EXCEL_PRACTICE_PATH),
                ("CSV-Dateien im Browser abgleichen", CSV_TOOL),
                ("Drei-Wege-Abgleich für Rechnungen", BELEG_TOOL),
                ("KI-Antworten an Fundstellen prüfen", PRACTICE + "ki-antworten-mit-fundstellen-pruefen/")]]
            + ["Hinweise zur Weitergabe der Materialien", ORIGIN + MATERIALS + "#nutzung", ""]),

        "pruefbegriffe/index.html": render_glossary(cases),
        "redaktion/index.html": render_editorial(),
        PRACTICE_FEED.lstrip("/"): render_practice_feed(cases),
    }
    catalog_outputs = render_catalog(courses, topics, tasks, suggestions, practice_resources)
    for section in ("praxis", "artikel"):
        outputs[f"assets/{section}fragen.js"] = training_script(section)
    outputs.update(catalog_outputs)
    outputs.update({
        area_path(slug).lstrip("/") + "index.html": render_area(slug, area, by_slug)
        for slug, area in areas.items()
    })
    outputs.update({filename: legacy_page(filename, route) for filename, route in LEGACY_ROUTES.items()})
    outputs.update({
        f"kurse/{course['slug']}/index.html": render_course(
            course, courses, topics, guides, ways, cases, evidence.get(course["slug"])
        )
        for course in courses
    })
    outputs.update({
        learning_path(way).lstrip("/") + "index.html": render_learning_way(
            way, by_slug, [case for case in cases if case.get("learning") == way["slug"]]
        )
        for way in ways
    })
    outputs.update({
        practice_path(case).lstrip("/") + "index.html": render_practice_case(
            case, by_slug[case["course"]], starts_by_case.get(case["slug"])
        )
        for case in cases
    })
    for case in cases:
        if checklist := case.get("checklist"):
            steps = [f"{number}. {step}" for number, step in enumerate(checklist["steps"], 1)]
            outputs[checklist_path(case).lstrip("/")] = "\n".join([
                checklist["title"], "", checklist["intro"], "", *steps, "",
                checklist["fields"], "", "Für eigene Prüfungen und den Unterricht kopierbar.",
                "Bei der Weitergabe bitte die Originalfassung nennen:",
                ORIGIN + practice_path(case) + "#checkliste", "",
            ])
    videos = [course for course in courses if course["video"]]
    outputs.update({watch_path(course).lstrip("/") + "index.html": render_watch(course, evidence.get(course["slug"])) for course in videos})
    outputs.update({demo_path(video).lstrip("/") + "index.html": render_watch(by_slug[video["course"]], demo=video)
                    for video in demos})
    outputs.update({article_video_path(video).lstrip("/") + "index.html": render_article_video(video, by_slug[FEATURED[-1]])
                    for video in article_videos})
    outputs.update({
        f"themen/{topic['slug']}/index.html": render_topic(key, topic, courses, topics)
        for key, topic in topics.items()
    })
    for guide in guides:
        guide_path = f'/artikel/{guide["slug"]}/'
        outputs[f"artikel/{guide['slug']}/index.html"] = render_guide(
            guide, by_slug[guide["course"]], topics[guide["topic"]],
            [case for case in cases if case["guide"] == guide_path]
        )
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    previous = read_json("uebersichtsstand.json")
    overview_stamps = {}

    def inherited(path, candidate):
        document = outputs[path.lstrip("/") + "index.html"]
        stamp = overview_stamp(document, candidate, previous.get(path))
        overview_stamps[path] = stamp
        return stamp["inherited"]

    latest_course = max((course["updated"] for course in courses), default=SITE_STRUCTURE_UPDATED)
    newest = max((course["listedOn"] for course in recently_listed(courses)), default=SITE_STRUCTURE_UPDATED)
    last_course_video_change = max(
        (course["video"].get("updatedOn", course["video"]["uploadedOn"]) for course in videos),
        default=WATCH_UPDATED,
    )
    # Ein neuer Katalogeintrag ändert auch den sichtbaren Bestand auf der Startseite.
    home_updated = max(resource_dates["/"], newest)
    catalog_updated = max(resource_dates["/kurse/"], inherited("/kurse/", max(latest_course, newest)))
    urls = [
        f"  <url><loc>{ORIGIN}/</loc><lastmod>{home_updated}</lastmod></url>",
        f"  <url><loc>{ORIGIN}/kurse/</loc><lastmod>{catalog_updated}</lastmod></url>",
    ]
    urls.append(f"  <url><loc>{ORIGIN}{NEW_COURSES}</loc><lastmod>{newest}</lastmod></url>")
    for number, start in enumerate(range(CATALOG_PAGE_SIZE, len(courses), CATALOG_PAGE_SIZE), 2):
        page_courses = courses[start:start + CATALOG_PAGE_SIZE]
        # New cards may also shift page boundaries or add a pagination link.
        slice_date = max(newest, *(course["updated"] for course in page_courses))
        path = catalog_page_path(number)
        urls.append(f"  <url><loc>{ORIGIN}{path}</loc><lastmod>{inherited(path, slice_date)}</lastmod></url>")
    last_topic_change = {
        topic_path(topic): max((
            TOPIC_PRESENTATION_UPDATED,
            topic.get("updated", TOPIC_PRESENTATION_UPDATED),
            *(max(course["updated"], course.get("listedOn") or SITE_STRUCTURE_UPDATED)
              for course in courses if course["topic"] == key),
            *(guide["updated"] for guide in guides if guide["topic"] == key),
            *(case.get("updated", PRACTICE_PUBLISHED) for case in cases if case["topic"] == key),
        ))
        for key, topic in topics.items()
    }
    course_change = max(latest_course, newest)
    instructor_updated = max(INSTRUCTOR_UPDATED, OFFER_DETAILS_UPDATED,
                             inherited("/dozent/", max(course_change, last_course_video_change)))
    comparison_updated = max(COURSE_PRESENTATION_UPDATED, inherited(COMPARISON, course_change))
    area_dates = {slug: area.get("updated", AREA_PRESENTATION_UPDATED) for slug, area in areas.items()}
    topics_updated = max(TOPIC_PRESENTATION_UPDATED,
                         inherited("/themen/", max(newest, *last_topic_change.values(), *area_dates.values())))
    urls.extend([
        f"  <url><loc>{ORIGIN}/themen/</loc><lastmod>{topics_updated}</lastmod></url>",
        f"  <url><loc>{ORIGIN}/dozent/</loc><lastmod>{instructor_updated}</lastmod></url>",
    ])
    for path, updated in last_topic_change.items():
        topic_updated = max(TOPIC_PRESENTATION_UPDATED, inherited(path, updated))
        urls.append(f"  <url><loc>{ORIGIN}{path}</loc><lastmod>{topic_updated}</lastmod></url>")
    urls.append(f"  <url><loc>{ORIGIN}{COMPARISON}</loc><lastmod>{comparison_updated}</lastmod></url>")
    urls.append(f"  <url><loc>{ORIGIN}{LEARNING}</loc><lastmod>{resource_dates[LEARNING]}</lastmod></url>")
    urls.extend(f"  <url><loc>{ORIGIN}{learning_path(way)}</loc><lastmod>{LEARNING_UPDATED}</lastmod></url>"
                for way in ways)
    urls.append(f"  <url><loc>{ORIGIN}{HELP}</loc><lastmod>{OFFER_DETAILS_UPDATED}</lastmod></url>")
    urls.append(f"  <url><loc>{ORIGIN}{COMPETENCE_PLAN}</loc><lastmod>{TRAINING_UPDATED}</lastmod></url>")
    urls.extend(f"  <url><loc>{ORIGIN}{path}</loc><lastmod>{resource_dates[path]}</lastmod></url>"
                for path in (GLOSSARY, *material.TITLES, rechenwerkstatt.PATH, prueflabor.PATH, EDITORIAL))
    package_dates = [guide_package_updated(guide) for guide in guides if guide.get("package")]
    materials_updated = max([MATERIAL_UPDATED, resource_dates[MATERIALS], *package_dates])
    urls.append(f"  <url><loc>{ORIGIN}{MATERIALS}</loc><lastmod>{materials_updated}</lastmod></url>")
    urls.extend(f"  <url><loc>{ORIGIN}{area_path(slug)}</loc><lastmod>{updated}</lastmod></url>"
                for slug, updated in area_dates.items())
    practice_dates = {practice_path(case): case.get("updated", case.get("publishedOn", PRACTICE_PUBLISHED))
                      for case in cases}
    practice_updated = max(resource_dates[PRACTICE], PRACTICE_PUBLISHED, COURSE_PRESENTATION_UPDATED,
                           inherited(PRACTICE, max([course_change, *practice_dates.values()])))
    urls.append(f"  <url><loc>{ORIGIN}{PRACTICE}</loc><lastmod>{practice_updated}</lastmod></url>")
    for tool in (*BROWSER_TOOLS, BELEG_TOOL, CSV_TOOL):
        urls.append(f"  <url><loc>{ORIGIN}{tool}</loc><lastmod>{resource_dates[tool]}</lastmod></url>")
    urls.extend(f"  <url><loc>{ORIGIN}{path}</loc><lastmod>{updated}</lastmod></url>"
                for path, updated in practice_dates.items())
    for course in courses:
        updated = max(course["updated"], course.get("listedOn") or SITE_STRUCTURE_UPDATED,
                      COURSE_PRESENTATION_UPDATED, COURSE_LINKS_UPDATED)
        if course["rating"]:
            updated = max(updated, course["rating"]["checkedOn"])
        entry = f"  <url><loc>{ORIGIN}{course_path(course)}</loc><lastmod>{updated}</lastmod>"
        for image in (course["cover"], course["media"]):
            if image:
                image_url = escape(f'{ORIGIN}/assets/{image["file"]}')
                entry += f"<image:image><image:loc>{image_url}</image:loc></image:image>"
        urls.append(entry + "</url>")
    urls.extend(
        f"  <url><loc>{ORIGIN}/artikel/{guide['slug']}/</loc><lastmod>{guide['updated']}</lastmod></url>"
        for guide in guides
    )
    urls.extend(
        f'  <url><loc>{ORIGIN}{watch_path(course)}</loc><lastmod>{max(course["video"].get("updatedOn", course["video"]["uploadedOn"]), WATCH_UPDATED)}</lastmod></url>'
        for course in videos
    )
    article_video_dates = {article_video_path(video): max(video["uploadedOn"], video.get("updated", SITE_STRUCTURE_UPDATED))
                           for video in article_videos}
    demo_dates = {demo_path(video): video["uploadedOn"] for video in demos}
    video_index_updated = max(WATCH_UPDATED, last_course_video_change, *article_video_dates.values(), *demo_dates.values())
    urls.append(f'  <url><loc>{ORIGIN}/vorschauen/</loc><lastmod>{video_index_updated}</lastmod></url>')
    urls.extend(f'  <url><loc>{ORIGIN}{path}</loc><lastmod>{updated}</lastmod></url>'
                for path, updated in (*article_video_dates.items(), *demo_dates.items()))
    guide_change = max((guide["updated"] for guide in guides), default=SITE_STRUCTURE_UPDATED)
    knowledge_updated = max(resource_dates["/artikel/"], inherited("/artikel/", guide_change))
    outputs["_catalog/uebersichtsstand.json"] = json.dumps(overview_stamps, sort_keys=True, indent=2) + "\n"
    sitemap = re.sub(r"(<loc>" + re.escape(ORIGIN) + r"/artikel/</loc><lastmod>)[0-9-]+",
                     lambda match: match[1] + knowledge_updated, sitemap)
    outputs["sitemap.xml"] = replace_generated(
        sitemap, "  <!-- Kurskatalog Start -->", "  <!-- Kurskatalog Ende -->", "\n".join(urls)
    )
    outputs[VIDEO_SITEMAP_PATH.lstrip("/")] = render_video_sitemap(videos, article_videos, demos)
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    course_links = [
        "## KI-Kurse auf Deutsch", "",
        f"- [KI-Pflichtschulung]({ORIGIN}/): {INSTRUCTOR} betreibt das Portal. Übungen und Lösungen sind frei zugänglich, Kursbuchungen erfolgen auf Udemy.",
        f"- [Alle KI-Kurse mit Suche]({ORIGIN}/kurse/): Kurskatalog von {INSTRUCTOR}.",
        f"- [Udemy-Kurse vergleichen]({ORIGIN}{COMPARISON}): Aufgaben, Laufzeiten und Voraussetzungen.",
        f"- [Freie KI-Übungen und Lernwege]({ORIGIN}{LEARNING}): Aufgaben, Musterlösungen und Kursfolgen.",
        f"- [Arbeitsproben zu allen Kursen]({ORIGIN}{PRACTICE}): Nach Aufgabe, Werkzeug und Niveau filterbare Übungen mit Testdaten und Musterlösungen.",
        f"- [KI-Unterrichtsmaterial]({ORIGIN}{MATERIALS}): Vier Aufgaben mit Testdaten, Lösungen und Vorlagen.",
        *(f"- [{label}]({ORIGIN}{path}): {description}" for path, (label, description) in material.TITLES.items()),
        *(f"- [{tool.TITLE}]({ORIGIN}{tool.PATH}): {tool.DESCRIPTION}" for tool in (rechenwerkstatt, prueflabor)),
        *(f"- [{label}]({ORIGIN}{path}): {description}" for path, (label, description) in BROWSER_TOOLS.items()),
        f"- [Drei-Wege-Abgleich für Rechnungen]({ORIGIN}{BELEG_TOOL}): Übe mit Bestellung, Wareneingang und Rechnung. Mit CSV, Lösung und Gegenprobe.",
        f"- [CSV-Dateien im Browser abgleichen]({ORIGIN}{CSV_TOOL}): Lokaler Vergleich nach Schlüsseln und Mengen.",
        f"- [KI-Kompetenzplan]({ORIGIN}{COMPETENCE_PLAN}): Bearbeitbare Word-Vorlage mit ausgefülltem Beispiel.",
        f"- [Prüfbegriffe]({ORIGIN}{GLOSSARY}): Definitionen anhand der Beispiele.",
        f"- [Redaktionelle Prüfmethodik]({ORIGIN}{EDITORIAL}): Herkunft und Prüfbarkeit der Inhalte.",
        f"- [Dozent {INSTRUCTOR}]({ORIGIN}/dozent/): Informationen zur Lehrmethode.",
        f"- [Anbieter, Udemy-Buchung und Kontakt]({ORIGIN}{HELP}#anbieter): {INSTRUCTOR} betreibt die Website. Arbeitsproben sind frei zugänglich, bezahlte Kurse werden auf Udemy gebucht.",
        f"- [Videovorschauen und Demos]({ORIGIN}/vorschauen/): Videos nach Thema mit Transkripten.",
        "", "### Themen", "",
    ]
    course_links.extend(
        f'- [{area["label"]}]({ORIGIN}{area_path(slug)}): {area["description"]}' for slug, area in areas.items()
    )
    course_links.extend(f"- [{topic['label']}]({ORIGIN}{topic_path(topic)}): {topic['short']}" for topic in topics.values())
    course_links.extend(["", "### Arbeitsaufgaben zum Einstieg", ""])
    course_links.extend(f'- [{start["label"]}]({ORIGIN}{PRACTICE}{start["case"]}/#aufgabe): {start["outcome"]}'
                        for start in starts)
    course_links.extend(["", "### Kurse und Praxisbeispiele", ""])
    course_links.extend(f"- [{c['title']}]({ORIGIN}{course_path(c)}): {c['description']}" for c in courses)
    course_links.extend(["", "### Lernwege mit Arbeitsmaterial", ""])
    course_links.extend(f"- [{way['label']}]({ORIGIN}{learning_path(way)}): {way['result']}" for way in ways)
    course_links.extend(["", "### Praxisfälle mit Musterlösungen", ""])
    course_links.extend(
        f"- [{case['title']}]({ORIGIN}{practice_path(case)}#loesung): {case['answer']}" for case in cases
    )
    course_links.extend(["", "### Praxisanleitungen", ""])
    course_links.extend(
        f"- [{guide['title']}]({ORIGIN}/artikel/{guide['slug']}/): {guide['description']}" for guide in guides
    )
    course_links.extend(["", "### Ausführliche Videodemonstrationen", ""])
    course_links.extend(
        f"- [{video['title']}]({ORIGIN}{demo_path(video)}): {video['description']}" for video in demos
    )
    outputs["llms.txt"] = replace_generated(
        llms, "<!-- Kurskatalog Start -->", "<!-- Kurskatalog Ende -->", "\n".join(course_links)
    )
    for name in list(outputs):
        if re.fullmatch(r"werkzeuge/[^/]+/index\.html", name):
            outputs[name] = enhance(outputs[name], name.split("/")[1])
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
    packages = make_downloads(ROOT / "assets" / "uebungen")
    binary_outputs = {
        **material.downloads(),
        MATERIAL_DOWNLOAD.lstrip("/"): material_zip(),
        **{f"assets/uebungen/{name}": content for name, content in packages.items()},
        **{guide_package_path(guide).lstrip("/"): guide_package(guide)
           for guide in read_json("guides.json") if guide.get("package")},
    }
    for name, content in binary_outputs.items():
        path = ROOT / name
        if path.is_file() and path.read_bytes() == content:
            continue
        if args.check:
            stale.append(name)
        else:
            path.write_bytes(content)
    for pattern in ("kurse/*/index.html", "kurse/seite/*/index.html", "themen/*/index.html", "lernwege/*/index.html", "praxis/*/index.html",
                    "vorschauen/*/index.html", "videos/*/index.html"):
        stale.extend(str(path.relative_to(ROOT)) for path in ROOT.glob(pattern)
                     if str(path.relative_to(ROOT)) not in outputs)
    if stale:
        parser.exit(1, "Katalogdateien prüfen: " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
