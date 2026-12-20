"""Check the live sitemap, course links and launch markers after a website release."""

import argparse
import json
import math
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.parse import urlsplit

sys.dont_write_bytecode = True

from build import (
    COMPARISON, COMPETENCE_DOCUMENT, COMPETENCE_PLAN, COURSE_FEED, CSV_TOOL, FEATURED, HELP, LEARNING, ORIGIN, PRACTICE,
    PROFILE,
    PRACTICE_FEED, ROOT,
    VIDEO_SITEMAP_PATH, course_booking_positions, course_path, demo_path, read_catalog, read_json,
    referral_url, versioned_asset, video_poster, watch_path,
)
from crawl_checks import CRAWLERS, NOINDEX_ROUTES, SITEMAP, CrawlPage, RobotsRules, check_atom, check_robots, sitemap_entries


class LivePage(CrawlPage):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.images = {}

    def handle_starttag(self, name, attrs):
        super().handle_starttag(name, attrs)
        values = dict(attrs)
        if name == "a" and "data-cta-position" in values:
            self.links[values["data-cta-position"]] = values["href"]
        if name == "img" and values.get("src"):
            self.images[values["src"]] = values.get("alt", "")


RETRY_DELAYS = (2, 5)
TRANSIENT_ERRORS = (502, 503, 504)
# Aussagekräftige Antwortdaten für die Fehlersuche, keine Cookies oder Nutzdaten.
DIAGNOSTIC_HEADERS = (
    "Date", "Retry-After", "Server", "Via", "X-GitHub-Request-Id", "X-Served-By",
    "X-Cache", "X-Cache-Hits", "Age", "X-Timer", "X-Request-Id", "CF-Ray",
)


def retry_delay(value, minimum):
    if not value:
        return minimum
    value = value.strip()
    if value.isascii() and value.isdecimal():
        return max(minimum, int(value)) if len(value) < 10 else None
    try:
        until = parsedate_to_datetime(value)
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
        return max(minimum, math.ceil((until - datetime.now(timezone.utc)).total_seconds()))
    except (TypeError, ValueError, OverflowError):
        return minimum


def log_attempt(response, attempt, wait=None):
    url = urlsplit(response.geturl())
    headers = response.headers or {}
    record = {
        "utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "url": f"{url.scheme}://{url.hostname}{url.path}",
        "http": response.code, "attempt": attempt,
        "headers": {key: headers[key][:200] for key in DIAGNOSTIC_HEADERS if key in headers},
    }
    if wait is not None:
        record["retry_seconds"] = wait
    print(json.dumps(record, ensure_ascii=False), file=sys.stderr, flush=True)


def response_for(url, opener=urllib.request, *, agent="KI-Pflichtschulung-Websitecheck/1.0", headers=None):
    open_url = opener.urlopen if opener is urllib.request else opener.open
    for attempt in range(1, len(RETRY_DELAYS) + 2):
        # Auch nach Weiterleitungen mit einer neuen GET-Anfrage am ursprünglichen Pfad beginnen.
        request = urllib.request.Request(url, headers={"User-Agent": agent, "Cache-Control": "no-cache", **(headers or {})})
        try:
            response = open_url(request, timeout=16)
        except HTTPError as error:
            wait = None
            if error.code in TRANSIENT_ERRORS and attempt <= len(RETRY_DELAYS):
                wait = retry_delay((error.headers or {}).get("Retry-After"), RETRY_DELAYS[attempt - 1])
                if wait is not None and wait > 30:
                    wait = None  # Keine vorzeitige Anfrage bei längerer serverseitiger Sperrfrist.
            if error.code >= 500 or error.code == 429 or attempt > 1:
                log_attempt(error, attempt, wait)
            if wait is None:
                raise
            error.close()
            time.sleep(wait)
        else:
            if attempt > 1:
                log_attempt(response, attempt)
            return response


def get(url, *, indexable_as=None):
    with response_for(url) as response:
        if response.geturl() != url:
            raise ValueError(f"{url} leitet weiter auf {response.geturl()}")
        payload = response.read()
        if indexable_as:
            page = CrawlPage()
            page.feed(payload.decode("utf-8"))
            page.check_indexable(indexable_as, response.headers.get_all("X-Robots-Tag", []))
            print(f"{response.status} · {url} · Canonical={page.canonical} · "
                  f"Meta-Robots={page.robots or 'keine'} · X-Robots-Tag={response.headers.get_all('X-Robots-Tag', []) or 'keiner'}")
        return payload


def check_course(course):
    url = ORIGIN + course_path(course)
    page = LivePage()
    page.feed(get(url, indexable_as=url).decode("utf-8"))
    expected = referral_url(course)
    if page.canonical != url:
        raise ValueError(f"Live-Canonical {page.canonical!r}, erwartet {url}")
    if page.links != dict.fromkeys(course_booking_positions(course), expected):
        mismatches = [position for position in set(page.links) | set(course_booking_positions(course))
                      if page.links.get(position) != expected or position not in course_booking_positions(course)]
        raise ValueError(f"Empfehlungslink weicht ab: {url} · {', '.join(sorted(mismatches))}")
    return url


def smoke(courses):
    checked = set()
    for path, markers in (
        ("/", ('id="startsuche"', f'href="{LEARNING}"', f'href="{HELP}#anbieter"')),
        ("/kurse/?q=python", ('id="kurswahl"', 'id="suchvorschlaege"', versioned_asset("/kurse/suche.js"), versioned_asset("/kurse/auswahl.js"))),
        (COMPARISON + "?kurse=" + ",".join(FEATURED[:2]), ('id="vergleich-liste"', 'id="vergleich-unterschiede"')),
        (LEARNING, ('href="/lernwege/daten-pruefen/"',)),
        (LEARNING + "daten-pruefen/", ('id="aufgabe"', 'id="loesung"', versioned_asset("/assets/lernen.js"))),
        (CSV_TOOL, ('data-csv-tool', 'data-csv-example', "connect-src 'none'", versioned_asset("/assets/csv-abgleich.js"))),
        (PRACTICE + "excel-listen-fuehrende-nullen-abgleichen/", (
            'id="xverweis"', 'id="power-query"', 'id="csv-werkzeug"', 'Excel-Listenabgleich-Paket.zip',
        )),
        (COMPETENCE_PLAN, (COMPETENCE_DOCUMENT, 'id="beispiel"')),
        ("/ai-act-fristen/", ('id="weitere-fristen"', 'id="quellen"')),
        ("/artikel/ki-schulungsnachweis/", ('id="muster"', "KI-Schulungsnachweis-Vorlage-und-Muster.docx")),
        ("/artikel/notebooklm-quellen-pruefen/", ('id="fundstellen"', "notebooklm-lehruebung.txt")),
        (PRACTICE + "lieferantenangebote-auf-100-stueck-umrechnen/", ('id="loesung"', 'data-cta-position="practice_end"', "166,60")),
        (PRACTICE + "pdf-monatsbericht-anhand-csv-pruefen/", ('id="loesung"', "100,00")),
        ("/themen/ki-im-einkauf/", ('id="aufgabe"', "180,00")),
        ("/themen/ki-im-personal/", ('id="aufgabe"', "Bedarf insgesamt")),
        ("/themen/ki-im-controlling/", ('id="aufgabe"', "Gebuchter Gesamtstand")),
    ):
        response = get(ORIGIN + path, indexable_as=ORIGIN + path.split("?")[0]).decode("utf-8")
        if not all(mark in response for mark in markers):
            raise ValueError(f"Wesentlicher Website-Weg fehlerhaft: {path}")
        if "?" not in path:
            checked.add(ORIGIN + path)
    checked.add(check_course(next(course for course in courses if course["slug"] == FEATURED[0])))
    check_provider_routes()
    return checked


def check_provider_routes():
    provider = ORIGIN + HELP
    for agent in ("KI-Pflichtschulung-Websitecheck/1.0", "OAI-SearchBot", "ChatGPT-User", "Bingbot"):
        with response_for(provider, agent=agent) as response:
            body = response.read().decode("utf-8")
            page = CrawlPage()
            page.feed(body)
            page.check_indexable(provider, response.headers.get_all("X-Robots-Tag", []))
            if response.geturl() != provider or not all(mark in body for mark in ('id="anbieter"', PROFILE, "/impressum.html")):
                raise ValueError(f"Betreiberangaben fehlen für {agent}: {response.geturl()}")
    www = "https://www." + urlsplit(ORIGIN).hostname
    with response_for(www + HELP) as response:
        if response.geturl() != provider:
            raise ValueError(f"www führt nicht zur kanonischen Anbieteradresse: {response.geturl()}")
    if b'content="0;url=/impressum.html"' not in get(ORIGIN + "/impressum/"):
        raise ValueError("Impressum-Kurzpfad führt nicht zur Anbieterkennzeichnung.")
    if b"Dominik Schuller" not in get(ORIGIN + "/impressum.html"):
        raise ValueError("Betreiber fehlt im erreichbaren Impressum.")


def check_sitemap_release(entries, expected):
    """Compare canonical paths first, then the content date per path, independent of XML order."""
    missing = expected.keys() - entries.keys()
    extra = entries.keys() - expected.keys()
    if missing or extra:
        raise ValueError(f"Live-Sitemap: {len(missing)} fehlende und {len(extra)} zusätzliche URLs.")
    for url, item in expected.items():
        stamp = item.findtext("s:lastmod", namespaces=SITEMAP)
        actual = entries[url].findtext("s:lastmod", namespaces=SITEMAP)
        if not stamp or actual != stamp:
            raise ValueError(f"Live-Sitemap: lastmod für {url} ist {actual!r}, erwartet {stamp!r}.")


def check_public_discovery(live_sitemap):
    videos = sitemap_entries(get(ORIGIN + VIDEO_SITEMAP_PATH))
    if not videos or not videos.keys() <= live_sitemap:
        raise ValueError("Video-Sitemap enthält keine Videos oder verweist auf URLs außerhalb der HTML-Sitemap.")
    counts = []
    for path in (PRACTICE_FEED, COURSE_FEED):
        url = ORIGIN + path
        items = check_atom(get(url), url, sitemap=live_sitemap)
        if not items:
            raise ValueError(f"Öffentlicher Feed ohne Einträge: {url}")
        counts.append(f"{path} {len(items)}")
    print(f"XML geprüft · HTML-Sitemap {len(live_sitemap)} · Video-Sitemap {len(videos)} · " + " · ".join(counts))


def check_public_media(courses, *, all_assets=False):
    parser = RobotsRules(get(ORIGIN + "/robots.txt").decode("utf-8"))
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
        with response_for(ORIGIN + media, headers={"Range": "bytes=0-2047"}) as response:
            if response.status != 206 or response.headers.get_content_type() != "video/mp4" or b"ftyp" not in response.read(64):
                raise ValueError(f"MP4-Teilabruf ist fehlerhaft: {media}")
        if not get(ORIGIN + poster).startswith(b"\xff\xd8") or not get(ORIGIN + captions).startswith(b"WEBVTT"):
            raise ValueError(f"Poster oder Untertitel für {path} fehlerhaft")
    if not get(ORIGIN + "/assets/uebungen/Excel-Listenabgleich-Paket.zip").startswith(b"PK"):
        raise ValueError("Das öffentliche Excel-Paket ist ungültig.")
    print(f"{len(items)} veröffentlichte Video-Assets und ein Übungsdownload geprüft.")

class RedirectAudit(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        self.chain = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        expected_host = urlsplit(ORIGIN).hostname
        if urlsplit(newurl).hostname not in (expected_host, "www." + expected_host):
            raise ValueError(f"Unerwartetes Weiterleitungsziel: {newurl}")
        self.chain.append((code, newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_crawler_access():
    host = urlsplit(ORIGIN).hostname
    paths = ("/", "/kurse/", "/artikel/", "/praxis/", "/assets/navigation.css",
             "/sitemap.xml", VIDEO_SITEMAP_PATH)
    for origin in (ORIGIN, f"https://www.{host}"):
        audit = RedirectAudit()
        with response_for(origin + "/robots.txt", urllib.request.build_opener(audit)) as response:
            if response.status != 200 or response.headers.get_content_type() != "text/plain":
                raise ValueError(f"{origin}/robots.txt: HTTP {response.status}, {response.headers.get('Content-Type')}")
            check_robots(response.read().decode("utf-8-sig"), origin, paths,
                         (ORIGIN + "/sitemap.xml", ORIGIN + VIDEO_SITEMAP_PATH))
            print(f"{origin}/robots.txt · {audit.chain} · HTTP {response.status} · {response.geturl()}")
    print("Crawl-Matrix bestanden: " + ", ".join(f"{bot} ({purpose})" for bot, purpose in CRAWLERS.items()))
    for origin in (f"http://{host}", f"https://www.{host}"):
        audit = RedirectAudit()
        with response_for(origin + "/kurse/", urllib.request.build_opener(audit)) as response:
            if response.geturl() != ORIGIN + "/kurse/" or response.status != 200:
                raise ValueError(f"Unerwarteter letzter Hop ab {origin}/kurse/: {response.geturl()}")
            print(f"{origin}/kurse/ · {audit.chain} · HTTP {response.status}")
    for path in ("/_catalog/", "/kurse/website-check-unbekannt.css"):
        try:
            get(ORIGIN + path)
        except HTTPError as error:
            if error.code == 404:
                print(f"{path} · HTTP 404")
                continue
            raise
        raise ValueError(f"{path}: HTTP 404 erwartet.")


def check_crawl_evidence(courses, live_sitemap):
    parser = RobotsRules(get(ORIGIN + "/robots.txt").decode("utf-8-sig"))
    paths = ("/", "/kurse/", *(course_path(course) for course in courses if course["slug"] in (
        "mit-chatgpt-zwei-datenlisten-abgleichen",
        "openai-codex-python-praxisprojekt-von-null-bis-release",
    )))
    agents = {
        "Veröffentlichungsprüfung": "KI-Pflichtschulung-Websitecheck/1.0",
        "Bingbot-Kennung": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    }
    for path in paths:
        url = ORIGIN + path
        allowed = parser.can_fetch("Bingbot", url)
        if not allowed or url not in live_sitemap:
            raise ValueError(f"{url}: Bingbot-Regel erlaubt={allowed}, in Sitemap={url in live_sitemap}")
        for label, agent in agents.items():
            audit = RedirectAudit()
            with response_for(url, urllib.request.build_opener(audit), agent=agent) as response:
                page = CrawlPage()
                page.feed(response.read().decode("utf-8"))
                headers = response.headers.get_all("X-Robots-Tag", [])
                print(json.dumps({"url": url, "probe": label, "robots_bingbot": allowed,
                                  "sitemap": url in live_sitemap, "http": response.status,
                                  "type": response.headers.get_content_type(), "final_url": response.geturl(),
                                  "redirects": audit.chain, "canonical": page.canonical,
                                  "meta_robots": page.robots, "x_robots_tag": headers}, ensure_ascii=False))
                if response.status != 200 or response.geturl() != url or response.headers.get_content_type() != "text/html":
                    raise ValueError(f"Unerwartete Antwort für {url}")
                page.check_indexable(url, headers)
    for path, purpose in NOINDEX_ROUTES.items():
        if path == "/404.html":
            continue
        url = ORIGIN + path
        page = CrawlPage()
        page.feed(get(url).decode("utf-8"))
        if url in live_sitemap or page.canonicals or not page.blocks_indexing(page.robots):
            raise ValueError(f"{path}: abweichende Indexierungsvorgabe für {purpose}")
        print(json.dumps({"url": url, "purpose": purpose, "meta_robots": page.robots,
                          "sitemap": False}, ensure_ascii=False))


def check_image_sample(entries):
    namespace = {"image": "http://www.google.com/schemas/sitemap-image/1.1"}
    images = [(url, item.text) for url, entry in entries.items() for item in entry.findall("image:image/image:loc", namespace)]
    for url, image in images[:3]:
        if not image.startswith(ORIGIN + "/"):
            raise ValueError(f"Unerwarteter Host für Bild aus der Sitemap: {image}")
        page = LivePage()
        page.feed(get(url, indexable_as=url).decode("utf-8"))
        if not (page.images.get(urlsplit(image).path) or page.images.get(image)):
            raise ValueError(f"{url}: Sitemap-Bild {image} fehlt im HTML oder hat keinen Alternativtext.")
        expected = "image/png" if image.endswith(".png") else "image/jpeg"
        with response_for(image) as response:
            if response.status != 200 or response.geturl() != image or response.headers.get_content_type() != expected:
                raise ValueError(f"{image}: Bilddatei oder MIME-Typ weicht ab.")
            print(f"{image} · {response.status} · {expected} · Bild und Alternativtext im HTML geprüft")


def check_index_variants():
    for path, target in (
        ("/kurse/?q=excel&werkzeug=chatgpt&sort=kurz", "/kurse/"),
        ("/kurse/?q=&werkzeug=unbekannt&utm_source=website-check", "/kurse/"),
        ("/kurse/vergleichen/?kurse=" + ",".join(FEATURED[:2]), COMPARISON),
        ("/kurse/index.html", "/kurse/"),
        ("/kurse/seite/2", "/kurse/seite/2/"),
    ):
        with response_for(ORIGIN + path) as response:
            page = LivePage()
            page.feed(response.read().decode("utf-8"))
            page.check_indexable(ORIGIN + target, response.headers.get_all("X-Robots-Tag", []))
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
    parser.add_argument("--crawl-evidence", action="store_true", help="Öffentliche Crawl-Signale ohne Aussage zum Bing-Index erfassen")
    parser.add_argument("--media", action="store_true", help="Auch alle veröffentlichten Videodateien, Poster und Untertitel prüfen")
    args = parser.parse_args()
    entries = sitemap_entries(get(ORIGIN + "/sitemap.xml"))
    live_sitemap = set(entries)
    if args.indexnow:
        write_indexnow(args.indexnow, live_sitemap)
        return
    if args.indexnow_since:
        paths = list(changed_routes(args.indexnow_since, live_sitemap))
        if paths:
            write_indexnow(paths, live_sitemap)
        return
    courses, _, _ = read_catalog()
    if args.crawl_evidence:
        check_crawl_evidence(courses, live_sitemap)
        check_image_sample(entries)
        return
    check_sitemap_release(entries, sitemap_entries((ROOT / "sitemap.xml").read_bytes()))
    if args.smoke:
        check_crawler_access()
        check_index_variants()
        check_public_discovery(live_sitemap)
        smoke(courses)
        check_public_media(courses)
        print("Öffentliche Wege: Kurssuche, Vergleich, Lernübungen, CSV-Werkzeug, KI-Kompetenzplan und Udemy-Empfehlungsziel geprüft.")
        return
    check_crawler_access()
    check_index_variants()
    check_public_discovery(live_sitemap)
    if args.media:
        check_public_media(courses, all_assets=True)
    live_videos = get(ORIGIN + VIDEO_SITEMAP_PATH)
    expected_videos = (ROOT / VIDEO_SITEMAP_PATH.lstrip("/")).read_bytes()
    if live_videos != expected_videos:
        raise ValueError("Live-Video-Sitemap entspricht noch nicht dem geprüften Stand")
    # Einzeln und mit Abstand prüfen. Direkte Abrufe aus dem Kurztest zählen mit,
    # Suchvarianten ersetzen dabei nie die Prüfung einer kanonischen URL.
    checked = smoke(courses)
    for course in courses:
        if ORIGIN + course_path(course) not in checked:
            time.sleep(0.15)
            checked.add(check_course(course))
    for url in sorted(live_sitemap - checked):
        time.sleep(0.15)
        get(url, indexable_as=url)
    print(f"{len(courses)} Empfehlungsziele und {len(live_sitemap)} kanonische Live-URLs geprüft.")


if __name__ == "__main__":
    main()
