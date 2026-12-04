"""Check the live sitemap, course links and launch markers after a website release."""

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
from html.parser import HTMLParser
from urllib.parse import urlsplit

sys.dont_write_bytecode = True

from build import (
    COMPARISON, COMPETENCE_DOCUMENT, COMPETENCE_PLAN, CSV_TOOL, FEATURED, LEARNING, ORIGIN, PRACTICE, ROOT,
    VIDEO_SITEMAP_PATH, course_booking_positions, course_path, demo_path, read_catalog, read_json,
    referral_url, versioned_asset, video_poster, watch_path,
)


class LivePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = None
        self.links = {}

    def handle_starttag(self, name, attrs):
        values = dict(attrs)
        if name == "link" and values.get("rel") == "canonical":
            self.canonical = values["href"]
        if name == "a" and "data-cta-position" in values:
            self.links[values["data-cta-position"]] = values["href"]


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "KI-Pflichtschulung-Websitecheck/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(request, timeout=16) as response:
        if response.geturl() != url:
            raise ValueError(f"{url} leitet weiter auf {response.geturl()}")
        return response.read()


def check_course(course):
    url = ORIGIN + course_path(course)
    page = LivePage()
    page.feed(get(url).decode("utf-8"))
    expected = referral_url(course)
    if page.canonical != url:
        raise ValueError(f"Live-Canonical {page.canonical!r}, erwartet {url}")
    if page.links != dict.fromkeys(course_booking_positions(course), expected):
        mismatches = [position for position in set(page.links) | set(course_booking_positions(course))
                      if page.links.get(position) != expected or position not in course_booking_positions(course)]
        raise ValueError(f"Empfehlungslink weicht ab: {url} · {', '.join(sorted(mismatches))}")
    return url


def sitemap_urls(payload):
    root = ET.fromstring(payload)
    return {element.text for element in root.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}


def smoke(courses):
    for path, markers in (
        ("/", ('id="startsuche"', f'href="{LEARNING}"')),
        ("/kurse/?q=python", ('id="kurswahl"', 'id="suchvorschlaege"', versioned_asset("/kurse/suche.js"), versioned_asset("/kurse/auswahl.js"))),
        (COMPARISON + "?kurse=" + ",".join(FEATURED[:2]), ('id="vergleich-liste"', 'id="vergleich-unterschiede"')),
        (LEARNING, ('href="/lernwege/daten-pruefen/"',)),
        (LEARNING + "daten-pruefen/", ('id="aufgabe"', 'id="loesung"', versioned_asset("/assets/lernen.js"))),
        (CSV_TOOL, ('data-csv-tool', 'data-csv-example', "connect-src 'none'", versioned_asset("/assets/csv-abgleich.js"))),
        (PRACTICE + "excel-listen-fuehrende-nullen-abgleichen/", (
            'id="xverweis"', 'id="power-query"', 'id="csv-werkzeug"', 'Excel-Listenabgleich-Paket.zip',
        )),
        (COMPETENCE_PLAN, (COMPETENCE_DOCUMENT, 'id="beispiel"')),
        (PRACTICE + "lieferantenangebote-auf-100-stueck-umrechnen/", ('id="loesung"', 'data-cta-position="practice_end"', "166,60")),
        (PRACTICE + "pdf-monatsbericht-anhand-csv-pruefen/", ('id="loesung"', "100,00")),
        ("/themen/ki-im-einkauf/", ('id="aufgabe"', "180,00")),
        ("/themen/ki-im-personal/", ('id="aufgabe"', "Bedarf insgesamt")),
        ("/themen/ki-im-controlling/", ('id="aufgabe"', "Gebuchter Gesamtstand")),
    ):
        response = get(ORIGIN + path).decode("utf-8")
        page = LivePage()
        page.feed(response)
        if page.canonical != ORIGIN + path.split("?")[0] or not all(mark in response for mark in markers):
            raise ValueError(f"Wesentlicher Website-Weg fehlerhaft: {path}")
    check_course(next(course for course in courses if course["slug"] == FEATURED[0]))


def check_public_media(courses, *, all_assets=False):
    parser = RobotFileParser()
    parser.parse(get(ORIGIN + "/robots.txt").decode("utf-8").splitlines())
    items = [(watch_path(course), course["video"]) for course in courses if course["video"]]
    items.extend((demo_path(video), video) for video in read_json("demo-videos.json"))
    if not all_assets:
        items = items[:1] + items[-1:]
    for path, video in items:
        watch = get(ORIGIN + path).decode("utf-8")
        media = "/assets/vorschauen/" + video["file"]
        if media not in watch or 'id="transkript"' not in watch:
            raise ValueError(f"Vorschau fehlt: {path}")
        poster = video_poster(video)
        captions = "/assets/vorschauen/" + video["captions"]
        for bot in ("Googlebot-Video", "Bingbot", "OAI-SearchBot"):
            for url in (path, media, poster, captions):
                if not parser.can_fetch(bot, ORIGIN + url):
                    raise ValueError(f"{bot} darf {url} nicht lesen.")
        request = urllib.request.Request(ORIGIN + media, headers={"Range": "bytes=0-2047", "User-Agent": "KI-Pflichtschulung-Websitecheck/1.0"})
        with urllib.request.urlopen(request, timeout=16) as response:
            if response.status != 206 or response.headers.get_content_type() != "video/mp4" or b"ftyp" not in response.read(64):
                raise ValueError(f"MP4-Teilabruf ist fehlerhaft: {media}")
        if not get(ORIGIN + poster).startswith(b"\xff\xd8") or not get(ORIGIN + captions).startswith(b"WEBVTT"):
            raise ValueError(f"Poster oder Untertitel für {path} fehlerhaft")
    if not get(ORIGIN + "/assets/uebungen/Excel-Listenabgleich-Paket.zip").startswith(b"PK"):
        raise ValueError("Das öffentliche Excel-Paket ist ungültig.")
    print(f"{len(items)} veröffentlichte Video-Assets und ein Übungsdownload geprüft.")

def check_index_variants():
    for path, target in (
        ("/kurse/?q=excel&werkzeug=chatgpt&sort=kurz", "/kurse/"),
        ("/kurse/vergleichen/?kurse=" + ",".join(FEATURED[:2]), COMPARISON),
        ("/kurse/index.html", "/kurse/"),
        ("/kurse/seite/2", "/kurse/seite/2/"),
    ):
        request = urllib.request.Request(ORIGIN + path, headers={"User-Agent": "KI-Pflichtschulung-Websitecheck/1.0"})
        with urllib.request.urlopen(request, timeout=16) as response:
            page = LivePage()
            page.feed(response.read().decode("utf-8"))
            if page.canonical != ORIGIN + target:
                raise ValueError(f"Unerwartete kanonische Zieladresse für {path}")
    try:
        get(ORIGIN + "/kurse/website-check-fehlerseite/")
    except HTTPError as error:
        if error.code == 404:
            markers = ('id="fehlersuche"', 'href="/themen/"', 'href="/praxis/"')
            content = error.read().decode("utf-8")
            if all(marker in content for marker in markers):
                return
        raise
    raise ValueError("Ein unbekannter Kurspfad liefert keine 404.")


def write_indexnow(paths, sitemap):
    found = list(ROOT.glob("*.txt"))
    keys = [path for path in found if re.fullmatch(r"[a-f0-9]{32}", path.stem)]
    if len(keys) != 1 or keys[0].read_text().strip() != keys[0].stem:
        raise ValueError("Keine eindeutige IndexNow-Schlüsseldatei")
    key = keys[0].stem
    urls = list(dict.fromkeys(ORIGIN + path for path in paths))
    if not set(urls) <= sitemap:
        raise ValueError("IndexNow erwartet geprüfte kanonische Pfade aus der Live-Sitemap")
    key_url = ORIGIN + "/" + key + ".txt"
    if get(key_url).decode().strip() != key:
        raise ValueError("Schlüsseldatei auf der Live-Domain stimmt nicht überein")
    print(json.dumps({"host": urlsplit(ORIGIN).hostname, "key": key, "keyLocation": key_url, "urlList": urls}))


def changed_routes(base, sitemap):
    changed = subprocess.run(
        ["git", "diff", "--diff-filter=AM", "--name-only", "-z", base, "--", "*.html"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.split("\0")
    candidates = sorted({"/" + name.removesuffix("index.html") if name.endswith("/index.html") or name == "index.html"
                         else "/" + name for name in changed if name})
    for path in candidates:
        if ORIGIN + path not in sitemap:
            continue
        live = get(ORIGIN + path)
        file = ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
        if file.read_bytes() != live:
            raise ValueError(f"Für IndexNow wartet {path} noch auf die neue Veröffentlichung.")
        yield path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--indexnow", nargs="+", metavar="/PFAD/", help="JSON für geänderte Live-Pfade ausgeben")
    parser.add_argument("--indexnow-since", metavar="GIT-REF", help="Geänderte, exakt live verfügbare Webseiten seit dieser Git-Referenz")
    parser.add_argument("--smoke", action="store_true", help="Wesentliche öffentliche Wege und Varianten prüfen")
    parser.add_argument("--media", action="store_true", help="Auch alle veröffentlichten Videodateien, Poster und Untertitel prüfen")
    args = parser.parse_args()
    live_sitemap = sitemap_urls(get(ORIGIN + "/sitemap.xml"))
    if args.indexnow:
        write_indexnow(args.indexnow, live_sitemap)
        return
    if args.indexnow_since:
        paths = list(changed_routes(args.indexnow_since, live_sitemap))
        if paths:
            write_indexnow(paths, live_sitemap)
        return
    courses, _, _ = read_catalog()
    if args.smoke:
        smoke(courses)
        check_public_media(courses)
        print("Öffentliche Wege: Kurssuche, Vergleich, Lernübungen, CSV-Werkzeug, KI-Kompetenzplan und Udemy-Empfehlungsziel geprüft.")
        return
    check_index_variants()
    if args.media:
        check_public_media(courses, all_assets=True)
    local_sitemap = sitemap_urls((ROOT / "sitemap.xml").read_bytes())
    live_videos = get(ORIGIN + VIDEO_SITEMAP_PATH)
    expected_videos = (ROOT / VIDEO_SITEMAP_PATH.lstrip("/")).read_bytes()
    if live_videos != expected_videos:
        raise ValueError("Live-Video-Sitemap entspricht noch nicht dem geprüften Stand")
    if live_sitemap != local_sitemap:
        raise ValueError("Live-Sitemap entspricht noch nicht dem geprüften Stand")
    smoke(courses)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(check_course, courses))
    for url in sorted(live_sitemap - set(checked)):
        page = LivePage()
        page.feed(get(url).decode("utf-8"))
        if page.canonical != url:
            raise ValueError(f"Kanonische URL fehlt oder weicht ab: {url}")
    print(f"{len(checked)} Empfehlungsziele und {len(live_sitemap)} kanonische Live-URLs geprüft.")


if __name__ == "__main__":
    main()
