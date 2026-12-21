"""Check generated routes, discoverability, assets and Udemy referral links."""
import argparse
import gzip
import json
import sys
import re
import subprocess
from collections import Counter, defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPConnection
from itertools import combinations
from unittest.mock import patch
from urllib.parse import urljoin, urlsplit

sys.dont_write_bytecode = True

from build import (
    QUICK_INDEX, CATALOG_INDEX, CATALOG_PAGE_SIZE, COMPARISON_INDEX, COURSE_FEED,
    EDITORIAL, GLOSSARY, LEARNING, LEGACY_ROUTES, MATERIALS, MATERIAL_UPDATED, RESOURCE_UPDATED,
    NEW_COURSES, ORIGIN, PRACTICE, PRACTICE_FEED, ROOT, VIDEO_SITEMAP_PATH,
    article_video_path, course_booking_positions, course_path, demo_path, generate,
    guide_package_updated, learning_path, overview_stamp, practice_path, read_catalog, read_json, referral_url, recently_listed,
    render_course_feed, render_instructor, render_practice_feed, site_header, versioned_generated_asset, watch_path,
)
from live_checks import check_http_retries, check_sitemap_comparison
from practice_checks import check_area_material, check_bank_material, check_practice_material
from crawl_checks import CRAWLERS, NOINDEX_ROUTES, SITEMAP, CrawlPage, RobotsRules, check_atom, check_robots, sitemap_entries
from lernmaterial import LESSONS, PATH, PHYSICS, STUDY, STUDY_PUBLISHED, TOOLS

IMAGE_NAMESPACE = {"image": "http://www.google.com/schemas/sitemap-image/1.1"}


class Page(CrawlPage):
    def __init__(self):
        super().__init__()
        self.links = []
        self.content_links = []
        self.crawl_links = []
        self.in_main = False
        self.ids = set()
        self.title = ""
        self.description = ""
        self.in_title = False
        self.in_time = False
        self.images = {}
        self.feed_links = []
        self.breadcrumbs = []
        self.breadcrumb_tag = None
        self.breadcrumb_depth = 0
        self.video_posters = []
        self.video_sources = []
        self.embedded_frames = []
        self.headlines = 0
        self.second_headings = []
        self.in_second_heading = False
        self.booking_positions = {}
        self.hero_practice = None
        self.catalog_practices = {}
        self.library_practices = {}
        self.instructor_course_links = []
        self.instructor_index_depth = 0
        self.structured_data = []
        self.json_ld = None

    def handle_starttag(self, name, attributes):
        super().handle_starttag(name, attributes)
        attributes = dict(attributes)
        if name == "main":
            self.in_main = True
        if attributes.get("aria-label") == "Seitenpfad" and (name == "nav" or attributes.get("role") == "navigation"):
            assert not self.breadcrumb_tag, "Verschachtelte Seitenpfade"
            self.breadcrumbs.append([])
            self.breadcrumb_tag = name
        if self.breadcrumb_tag:
            if name == self.breadcrumb_tag:
                self.breadcrumb_depth += 1
            current = attributes.get("aria-current") == "page"
            if current or (name == "a" and "href" in attributes):
                self.breadcrumbs[-1].append((attributes.get("href", ""), current))
        if name == "section" and (self.instructor_index_depth or attributes.get("id") == "alle-kurse"):
            self.instructor_index_depth += 1
        if "id" in attributes:
            assert attributes["id"] not in self.ids, f"Doppelte ID: {attributes['id']}"
            self.ids.add(attributes["id"])
        if name == "script" and attributes.get("type") == "application/ld+json":
            self.json_ld = []
        if name == "a" and "href" in attributes:
            self.links.append((attributes["href"], attributes.get("rel", "")))
            if "nofollow" not in (attributes.get("rel") or "").lower().split():
                self.crawl_links.append(attributes["href"])
            if self.in_main:
                self.content_links.append(attributes["href"])
            if self.instructor_index_depth:
                assert "nofollow" not in (attributes.get("rel") or "").lower().split(), attributes["href"]
                self.instructor_course_links.append(attributes["href"])
            if "data-cta-position" in attributes:
                marker = (attributes["data-udemy-course"], attributes["data-cta-position"])
                assert marker not in self.booking_positions, marker
                self.booking_positions[marker] = attributes["href"]
            if "data-catalog-practice" in attributes:
                slug = attributes["data-catalog-practice"]
                assert slug not in self.catalog_practices, slug
                self.catalog_practices[slug] = attributes["href"]
            if "data-practice-library-course" in attributes:
                slug = attributes["data-practice-library-course"]
                assert slug not in self.library_practices, slug
                self.library_practices[slug] = attributes["href"]
            if attributes.get("data-practice-position") == "hero":
                assert self.hero_practice is None
                self.hero_practice = attributes["href"]
        if name in ("img", "script", "source", "track") and "src" in attributes:
            self.links.append((attributes["src"], ""))
        if name == "video" and "poster" in attributes:
            self.links.append((attributes["poster"], ""))
            self.video_posters.append(attributes["poster"])
        if name == "source" and attributes.get("type") == "video/mp4":
            self.video_sources.append(attributes["src"])
        if name == "iframe" and "src" in attributes:
            self.embedded_frames.append(attributes["src"])
        if name == "img" and "src" in attributes:
            self.images[attributes["src"]] = attributes.get("alt") or ""
        if name == "img" and "srcset" in attributes:
            self.links.extend((candidate.strip().split()[0], "") for candidate in attributes["srcset"].split(","))
        if name == "link" and attributes.get("rel") in ("stylesheet", "alternate"):
            self.links.append((attributes["href"], ""))
        if name == "link" and attributes.get("type") == "application/atom+xml":
            assert self.in_head and attributes.get("rel") == "alternate" and attributes.get("title"), attributes
            self.feed_links.append(attributes["href"])
        if name == "meta" and attributes.get("property") == "og:image":
            self.links.append((attributes["content"], ""))
        if name == "meta" and attributes.get("name") == "description":
            self.description = attributes["content"]
        if name == "h1":
            self.headlines += 1
        if name == "h2":
            self.second_headings.append("")
            self.in_second_heading = True
        if name == "title":
            self.in_title = True
        if name == "time":
            assert not self.in_time, "Verschachtelte Zeitangabe"
            self.in_time = True

    def handle_endtag(self, name):
        super().handle_endtag(name)
        if name == "main":
            self.in_main = False
        if name == self.breadcrumb_tag:
            self.breadcrumb_depth -= 1
            if not self.breadcrumb_depth:
                self.breadcrumb_tag = None
        if name == "section" and self.instructor_index_depth:
            self.instructor_index_depth -= 1
        if name == "title":
            self.in_title = False
        if name == "h2":
            self.in_second_heading = False
        if name == "time":
            self.in_time = False
        if name == "script" and self.json_ld is not None:
            record = json.loads("".join(self.json_ld))
            assert record["@context"] == "https://schema.org", record.get("@context")
            self.structured_data.extend(record["@graph"] if "@graph" in record else [record])
            self.json_ld = None

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_second_heading:
            self.second_headings[-1] += data
        if self.json_ld is not None:
            self.json_ld.append(data)


def check_breadcrumbs(page, route):
    lists = [item["itemListElement"] for item in page.structured_data if item["@type"] == "BreadcrumbList"]
    assert len(lists) == len(page.breadcrumbs) == 1 and not page.breadcrumb_tag, (
        f"{route}: Genau ein Seitenpfad und eine BreadcrumbList erforderlich"
    )
    # Der aktuelle Eintrag darf ein unverlinkter Text sein. Nur der letzte Eintrag ist aktuell.
    crumbs = lists[0]
    assert len(crumbs) >= 2, f"{route}: Startpunkt und aktuelle Seite erforderlich"
    expected = [(item["item"], i == len(crumbs)) for i, item in enumerate(crumbs, 1)]
    actual = [(urljoin(page.canonical, href), current) for href, current in page.breadcrumbs[0]]
    assert actual == expected, f"{route}: Seitenpfad oder aria-current weicht von der BreadcrumbList ab"


def check_instructor_course_index(page, courses):
    assert "alle-kurse" in page.ids and "#alle-kurse" in page.content_links
    expected = Counter(course_path(course) for course in courses)
    actual = Counter(page.instructor_course_links)
    assert actual == expected, (
        f"Vollständige Kursliste auf der Dozentenseite: "
        f"fehlend {sorted((expected - actual).elements())}, "
        f"doppelt oder veraltet {sorted((actual - expected).elements())}"
    )


def check_sitemap_reachability(pages, locations):
    canonical_routes = {urlsplit(location).path: location for location in locations}
    distance = {"/": 0}
    pending = deque(["/"])
    while pending:
        route = pending.popleft()
        for href in pages[route].crawl_links:
            target = urlsplit(urljoin(ORIGIN + route, href))
            destination = target.path
            if target.query or destination in distance or destination not in pages:
                continue
            if canonical_routes.get(destination) != target._replace(fragment="").geturl():
                continue
            distance[destination] = distance[route] + 1
            pending.append(destination)
    missing = sorted(canonical_routes.keys() - distance.keys())
    assert not missing, f"Sitemap-Ziele ohne HTML-Linkpfad von der Startseite: {', '.join(missing)}"
    maximum = max(distance.values())
    deepest = sorted(route for route, depth in distance.items() if depth == maximum)
    print(f"Sitemap-Verlinkung · maximal {maximum} Klicks · {len(deepest)} Ziele · {', '.join(deepest[:3])}")


def check_robot_rule_precedence():
    policy = RobotsRules("""User-agent: *
Allow: /
Disallow: /api/
Disallow: /*.csv$
User-agent: Bingbot
Disallow: /abgleich/
Allow: /abgleich/beispiel
User-agent: Bingbot
Disallow: /ics/
""")
    assert not policy.can_fetch("Googlebot", ORIGIN + "/api/termine")
    assert policy.can_fetch("Bingbot", ORIGIN + "/api/termine")
    assert policy.can_fetch("Bingbot", ORIGIN + "/abgleich/beispiel")
    assert not policy.can_fetch("Bingbot", ORIGIN + "/abgleich/intern")
    assert not policy.can_fetch("Bingbot", ORIGIN + "/ics/")
    assert not policy.can_fetch("Googlebot", ORIGIN + "/export.csv")
    assert policy.can_fetch("Googlebot", ORIGIN + "/export.csv?version=1")


def check_stable_slugs(courses, base):
    baseline = subprocess.run(
        ["git", "show", f"{base}:_catalog/courses.json"], cwd=ROOT, check=True, capture_output=True, text=True
    )
    existing = {str(c["id"]): c["slug"] for c in json.loads(baseline.stdout)}
    for course in courses:
        key = str(course["id"])
        if key in existing and course["slug"] != existing[key]:
            raise ValueError(f'Kurs {key} hat bereits die Website-Adresse /kurse/{existing[key]}/. Verwende udemySlug für die Zieladresse.')


def report_sitemap_diff(base, dates, images_by_url, video_urls):
    locations = set(dates)
    names = ("sitemap.xml", VIDEO_SITEMAP_PATH.lstrip("/"))
    old_site, old_videos = (sitemap_entries(subprocess.run(
        ["git", "show", f"{base}:{name}"], cwd=ROOT, check=True, capture_output=True,
    ).stdout) for name in names)
    old_images = sum(len(entry.findall("image:image", IMAGE_NAMESPACE)) for entry in old_site.values())
    print(f"Sitemap-Bestand · HTML {len(old_site)} → {len(locations)} · "
          f"Bilder {old_images} → {sum(map(len, images_by_url.values()))} · Videos {len(old_videos)} → {len(video_urls)}")
    changes = {url: old_site[url].findtext("s:lastmod", namespaces=SITEMAP)
               for url in locations & old_site.keys()}
    moved = sorted(url for url, previous in changes.items() if previous != dates[url])
    print(f"Sitemap-Änderungsdaten · {len(moved)} geänderte Bestandsseiten")
    for url in moved[:10]:
        print(f"{url} · {changes[url]} → {dates[url]}")
    for label, before, now in (("HTML", old_site, locations), ("Video", old_videos, video_urls)):
        for marker, urls in (("+", set(now) - before.keys()), ("-", before.keys() - set(now))):
            for url in sorted(urls):
                print(f"{marker} {label} {url}")


def check_new_routes_in_preview(base, port):
    baseline = subprocess.run(
        ["git", "show", f"{base}:sitemap.xml"], cwd=ROOT, check=True, capture_output=True,
    ).stdout
    before = sitemap_entries(baseline)
    now = sitemap_entries((ROOT / "sitemap.xml").read_bytes())
    added = sorted(now.keys() - before.keys())
    connection = HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        for url in added:
            target = urlsplit(url)
            connection.request("GET", target.path)
            response = connection.getresponse()
            payload = response.read()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise ValueError(f"{url}: Lokale Vorschau liefert {response.status} · {response.headers.get_content_type()}")
            page = CrawlPage()
            page.feed(payload.decode("utf-8"))
            page.check_indexable(url, response.headers.get_all("X-Robots-Tag", []))
            print(f"Neue Sitemap-Adresse lokal geprüft: {url}")
    finally:
        connection.close()
    print(f"{len(added)} neue Sitemap-Adressen über lokalen HTTP-Abruf geprüft.")


def report_catalog_gaps(courses, evidence):
    for course in courses:
        detail = course["detail"]
        missing = [label for item, label in (
            (detail.get("durationMinutes"), "Videolänge"), (detail.get("lessonCount"), "Lektionszahl"),
            (course["slug"] in evidence, "ausgearbeitete Arbeitsprobe"), (course["video"], "Vorschau"),
        ) if not item]
        if missing:
            print(f'{course_path(course)}: prüfen: {", ".join(missing)}.')
    for a, b in combinations(courses, 2):
        if a["topic"] != b["topic"]:
            continue
        left, right = [{token for token in re.findall(r"\w+", c["title"].lower()) if len(token) >= 4} for c in (a, b)]
        if len(left & right) >= 4 and len(left & right) / len(left | right) >= .7:
            print(f'Ähnliche Kursaufgaben prüfen: {course_path(a)} und {course_path(b)}.')


def check_portal_paths(pages, courses, topics):
    """Check direct links, not only global reachability through the instructor index."""
    by_id = {int(course["id"]): course_path(course) for course in courses}
    all_course_paths = set(by_id.values())
    for key, topic in topics.items():
        path = f'/themen/{topic["slug"]}/'
        expected = {course_path(c) for c in courses if c["topic"] == key}
        visible = set(pages[path].content_links) & all_course_paths
        listing, = [d for d in pages[path].structured_data if d["@type"] == "ItemList"]
        items = listing["itemListElement"]
        assert [item["position"] for item in items] == list(range(1, len(expected) + 1)), path
        assert {item["url"] for item in items} == {ORIGIN + url for url in expected}, path
        assert visible == expected, f"{path}: Themenauswahl stimmt nicht mit Kursen überein: {visible ^ expected}"
    for source, pair in read_json("kursverweise.json").items():
        page = pages[by_id[int(source)]]
        assert {by_id[target] for target in pair} <= set(page.content_links), source
    for slug, links in read_json("weiterlesen.json").items():
        page = pages[f"/artikel/{slug}/"]
        assert all(f"/artikel/{target}/" in page.content_links for target, _ in links), slug
    for path in ("/themen/", LEARNING, "/artikel/", "/vorschauen/", PRACTICE):
        collection, = [d for d in pages[path].structured_data if d["@type"] == "CollectionPage"]
        entries = collection["mainEntity"]["itemListElement"]
        targets = [entry["url"] for entry in entries]
        visible = {urljoin(ORIGIN + path, link).partition("#")[0] for link in pages[path].content_links}
        assert targets and len(set(targets)) == len(targets) and set(targets) <= visible, path
    for way in read_json("lernwege.json"):
        page = pages[learning_path(way)]
        resource, = [d for d in page.structured_data if d["@type"] == "LearningResource"]
        url = "/assets/uebungen/" + way["file"]
        assert resource["isAccessibleForFree"] is True and resource["url"] == page.canonical
        assert resource["associatedMedia"]["contentUrl"] == ORIGIN + url and url in page.content_links
    for case in read_json("praxisfaelle.json"):
        quiz = case["quickCheck"]
        assert len(quiz["choices"]) == 2 and quiz["prompt"].strip() and quiz["title"].strip()
        assert all(option["question"].strip() and option["answer"].strip() for option in quiz["choices"])


def check_overview_dates(baseline, expected):
    """Check actual page changes against the inherited dates, without writing fixtures."""
    stamp = (date.fromisoformat(max(baseline.values())) + timedelta(days=1)).isoformat()
    routes = json.loads(expected["_catalog/uebersichtsstand.json"])

    def compare(result, required, unchanged=()):
        dates = {url: entry.findtext("s:lastmod", namespaces=SITEMAP)
                 for url, entry in sitemap_entries(result["sitemap.xml"]).items()}
        assert dates.keys() == baseline.keys()
        for path in routes:
            filename = path.lstrip("/") + "index.html"
            changed = result[filename] != expected[filename]
            wanted = stamp if changed else baseline[ORIGIN + path]
            assert dates[ORIGIN + path] == wanted, (path, wanted, dates[ORIGIN + path])
        for path in required:
            assert dates[ORIGIN + path] == stamp, path
        for path in unchanged:
            assert dates[ORIGIN + path] == baseline[ORIGIN + path], path

    # A small edit to a detail page must not refresh every course collection.
    courses, topics, portrait = read_catalog()
    course = courses[0]
    course["detail"]["intro"][0] += " Zusatz nur für diese Kursseite."
    course["updated"] = stamp
    compare(generate(courses, topics, portrait), [course_path(course)], routes)

    # A changed title on the final page also changes the versioned search index.
    courses, topics, portrait = read_catalog()
    course = courses[-1]
    course["title"] += " (Titelprobe)"
    course["updated"] = stamp
    compare(generate(courses, topics, portrait), [course_path(course), "/kurse/", "/dozent/"], ["/themen/"])

    # Listing can follow course creation. A changed card must use the later date.
    courses, topics, portrait = read_catalog()
    course = courses[0]
    course["listedOn"] = stamp
    course["title"] += " (Aufnahmeprobe)"
    topic = "/themen/" + topics[course["topic"]]["slug"] + "/"
    compare(generate(courses, topics, portrait), [course_path(course), topic, "/kurse/"])

    # Detail edits and changes to a displayed practice link are different events.
    for filename, field in (("praxisfaelle.json", "steps"), ("praxisfaelle.json", "title"),
                            ("guides.json", "change")):
        def edited(name):
            items = read_json(name)
            if name == filename:
                items[0]["updated"] = stamp
                if field == "steps":
                    items[0]["steps"][0][1] += " Nur in der Musterlösung."
                else:
                    items[0][field] += " Änderungsprobe."
            return items

        entry = edited(filename)[0]
        route = practice_path(entry) if filename == "praxisfaelle.json" else f'/artikel/{entry["slug"]}/'
        with patch("build.read_json", side_effect=edited):
            result = generate(*read_catalog())
        if field == "title":
            compare(result, [route, PRACTICE])
        else:
            compare(result, [route], routes)

    # No moving backward on removal, and no change from shared head assets alone.
    main = '<main id="inhalt">Inhalt</main>'
    first = overview_stamp(main, "2026-12-10", None)
    assert overview_stamp('<link href="style.css?v=2">' + main, stamp, first) == first
    revised = overview_stamp(main.replace("Inhalt", "Kürzer"), "2026-12-05", first)
    assert revised["inherited"] == first["inherited"] and revised["content"] != first["content"]


def check_resource_dates(catalog, baseline, expected):
    """Exercise the real generator in memory. No simulated date is written to disk."""
    # Bei diesen drei Einstiegen betrifft der Redaktionsstand allein die Sitemap.
    overviews = ("/", "/kurse/", LEARNING)
    for changed in (*overviews, TOOLS, STUDY):
        stamp = (date.fromisoformat(baseline[ORIGIN + changed]) + timedelta(days=1)).isoformat()
        result = generate(*catalog, resource_dates={**RESOURCE_UPDATED, changed: stamp})
        dates = {url: entry.findtext("s:lastmod", namespaces=SITEMAP)
                 for url, entry in sitemap_entries(result["sitemap.xml"]).items()}
        assert dates == {**baseline, ORIGIN + changed: stamp}, f"Fremde Sitemap-Daten verändert durch {changed}"
        differences = {name for name in result.keys() | expected.keys() if result.get(name) != expected.get(name)}
        if changed in overviews:
            assert differences == {"sitemap.xml"}, (changed, differences)
            continue
        assert differences == {"sitemap.xml", changed[1:] + "index.html"}, (changed, differences)
        for route in (TOOLS, STUDY, PATH, PHYSICS):
            page = Page()
            page.feed(result[route[1:] + "index.html"])
            item, = (record for record in page.structured_data if record.get("url") == ORIGIN + route
                     and "dateModified" in record)
            assert item["dateModified"] == dates[ORIGIN + route], f"JSON-LD weicht von Sitemap ab: {route}"
            if route == STUDY:
                assert item["datePublished"] == STUDY_PUBLISHED <= item["dateModified"], route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Git-Referenz zur Prüfung bestehender Kursadressen")
    parser.add_argument("--preview-port", type=int, help="Neue Sitemap-Adressen auf der lokalen HTTP-Vorschau prüfen")
    args = parser.parse_args()
    if args.preview_port is not None:
        if not args.base or not 1 <= args.preview_port <= 65535:
            parser.error("--preview-port benötigt einen gültigen Port und --base")
        check_new_routes_in_preview(args.base, args.preview_port)
        return
    check_robot_rule_precedence()
    check_http_retries()
    check_sitemap_comparison()
    courses, topics, portrait = read_catalog()
    if args.base:
        check_stable_slugs(courses, args.base)
    expected = generate(courses, topics, portrait)
    evidence = read_json("course-evidence.json")
    report_catalog_gaps(courses, evidence)
    budgets = {
        "index.html": 8, "kurse/index.html": 22, "kurse/vergleichen/index.html": 18,
        "lernwege/daten-pruefen/index.html": 7, "videos/ki-schulung-artikel-4/index.html": 7,
        "praxis/excel-listen-fuehrende-nullen-abgleichen/index.html": 8,
        "kurse/katalog.css": 12, "assets/analytics.js": 7, "kurse/suche.js": 8, "kurse/vergleich.js": 4,
        QUICK_INDEX.lstrip("/"): 2 + len(courses) * .10,
        CATALOG_INDEX.lstrip("/"): 2 + max(0, len(courses) - CATALOG_PAGE_SIZE) * .32,
        COMPARISON_INDEX.lstrip("/"): 2 + len(courses) * .22,
        "assets/notebooklm-quellen-reihenfolge-480.png": 65,
        "assets/dominik-ki-kompetenz-kursmotiv-112.jpg": 12,
    }
    for filename, limit in budgets.items():
        compressed_kib = len(gzip.compress((ROOT / filename).read_bytes(), mtime=0)) / 1024
        assert compressed_kib <= limit, f"{filename}: {compressed_kib:.1f} KiB überschreiten das {limit}-KiB-Ladebudget"
    sitemap = sitemap_entries(expected["sitemap.xml"])
    sitemap_namespace = {**SITEMAP, **IMAGE_NAMESPACE}
    locations = set(sitemap)
    lastmod_by_url = {url: entry.findtext("s:lastmod", namespaces=sitemap_namespace)
                      for url, entry in sitemap.items()}
    today = datetime.now(timezone.utc).date()
    for url, lastmod in lastmod_by_url.items():
        day = date.fromisoformat(lastmod)
        assert day <= today + timedelta(days=1), f"Sitemap-Änderungsdatum liegt in der Zukunft: {url} · {day}"
        if day > today:
            print(f"Sitemap-Änderungsdatum {day} für {url} liegt einen Kalendertag nach UTC.")
    images_by_url = {
        url: [image.text for image in entry.findall("image:image/image:loc", sitemap_namespace)]
        for url, entry in sitemap.items()
        if entry.find("image:image", sitemap_namespace) is not None
    }

    video_namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
                       "v": "http://www.google.com/schemas/sitemap-video/1.1"}
    videos = sitemap_entries(expected[VIDEO_SITEMAP_PATH.lstrip("/")])
    video_urls = []
    video_payloads = {}
    for url, entry in videos.items():
        assert url in locations and url.startswith((ORIGIN + "/vorschauen/", ORIGIN + "/videos/")), url
        video_urls.append(url)
        payload = entry.find("v:video", video_namespace)
        video_payloads[url] = payload
        thumbnail = payload.findtext("v:thumbnail_loc", namespaces=video_namespace)
        assert thumbnail.startswith(ORIGIN + "/") and (ROOT / thumbnail.removeprefix(ORIGIN + "/")).is_file(), thumbnail
        if url.startswith(ORIGIN + "/vorschauen/"):
            media = payload.findtext("v:content_loc", namespaces=video_namespace)
            assert media.startswith(ORIGIN + "/assets/") and (ROOT / media.removeprefix(ORIGIN + "/")).is_file(), media
        else:
            player = payload.findtext("v:player_loc", namespaces=video_namespace)
            assert re.fullmatch(r"https://www\.youtube-nocookie\.com/embed/[a-zA-Z0-9_-]{11}", player), player
        assert 0 < int(payload.findtext("v:duration", namespaces=video_namespace)) <= 28800, url
    article_videos = read_json("article-videos.json")
    expected_video_urls = [ORIGIN + watch_path(c) for c in courses if c["video"]]
    expected_video_urls.extend(ORIGIN + article_video_path(video) for video in article_videos)
    demos = read_json("demo-videos.json")
    for video in [*(c["video"] for c in courses if c["video"]), *demos]:
        if video.get("kind") != "work_sample":
            continue
        assets = ROOT / "assets" / "vorschauen"
        size = (assets / video["file"]).stat().st_size
        assert size <= video["durationSeconds"] * 25_000 + 100_000, f"Video überschreitet das Medienbudget: {video['file']}"
        poster = assets / (video["file"].removesuffix(".mp4") + ".jpg")
        assert poster.stat().st_size <= 225_000, f"Poster überschreitet das Medienbudget: {poster.name}"
        subtitles = (assets / video["captions"]).read_text(encoding="utf-8").strip().split("\n\n")
        assert subtitles.pop(0).startswith("WEBVTT") and subtitles, video["captions"]
        for cue in subtitles:
            time, *lines = cue.splitlines()
            assert " --> " in time and 1 <= len(lines) <= 2 and max(map(len, lines)) <= 44, video["captions"]
    expected_video_urls.extend(ORIGIN + demo_path(video) for video in demos)
    assert sorted(video_urls) == sorted(expected_video_urls)
    if args.base:
        report_sitemap_diff(args.base, lastmod_by_url, images_by_url, video_urls)
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    bots = tuple(CRAWLERS)

    pages = {}
    for filename, contents in expected.items():
        assert (ROOT / filename).read_text(encoding="utf-8") == contents, f"Veraltete Ausgabe: {filename}"
        if not filename.endswith(".html"):
            continue
        page = Page()
        page.feed(contents)
        route = LEGACY_ROUTES.get(filename, "/" + filename.removesuffix("index.html"))
        if route in NOINDEX_ROUTES:
            assert page.blocks_indexing(page.robots), f"{route}: noindex fehlt ({NOINDEX_ROUTES[route]})"
            assert not page.canonicals, f"{route}: noindex und Canonical widersprechen der vorgesehenen Ausgabe"
            assert ORIGIN + route not in locations, filename
        else:
            page.check_indexable(ORIGIN + route)
            assert page.canonical in locations, filename
            if route != "/":
                check_breadcrumbs(page, route)
        assert contents.count('aria-label="Hauptnavigation"') == 1 and site_header(route) in contents, filename
        assert contents.count('aria-label="Fußnavigation"') == 1, filename
        assert page.headlines == 1 and page.title.strip(), filename
        assert len(page.title.strip()) < 70, f"Seitentitel redaktionell kürzen: {route} · {page.title}"
        definitions = [record["@id"] for record in page.structured_data if "@id" in record and "@type" in record]
        assert len(definitions) == len(set(definitions)), f"JSON-LD definiert eine Entität mehrfach: {route}"
        for item in page.structured_data:
            if item["@type"] == "BreadcrumbList":
                crumbs = item["itemListElement"]
                assert crumbs[-1]["item"] == page.canonical, route
                assert all(crumb["position"] == i and crumb["name"].strip() and crumb["item"] in locations
                           for i, crumb in enumerate(crumbs, 1)), route
            if item["@type"] == "Article":
                assert item["headline"].strip() and item["datePublished"] <= item["dateModified"], route
                if page.canonical:
                    assert lastmod_by_url[page.canonical] == item["dateModified"][:10], f"Stand weicht von Sitemap ab: {route}"
        assert not re.search(r'<script[^>]+src="https://[^"]*(?:googletagmanager|google-analytics)', contents), filename
        pages[route] = page
    assert len({page.title for page in pages.values()}) == len(pages), "Mehrdeutige Seitentitel"
    video_descriptions = [record.description.strip() for route, record in pages.items() if ORIGIN + route in videos]
    assert all(video_descriptions) and len(set(video_descriptions)) == len(video_descriptions), "Mehrdeutige Video-Beschreibungen"
    # Offline regression check. The models are never invoked in CI.
    subprocess.run([sys.executable, "-B", str(ROOT / "assets/studien/v1/befund.py")], check=True)
    check_resource_dates((courses, topics, portrait), lastmod_by_url, expected)
    check_overview_dates(lastmod_by_url, expected)
    assert len({lesson[0] for lesson in LESSONS}) == 20
    assert all(lesson[0] in pages[PATH].ids for lesson in LESSONS)
    for route in (PATH, TOOLS, STUDY, PHYSICS):
        assert ORIGIN + route in locations
        assert "analytics.js" not in expected[route[1:] + "index.html"]
    check_sitemap_reachability(pages, locations)
    check_portal_paths(pages, courses, topics)
    from lernangebote import BROWSER_TOOLS
    course_urls = {int(c["id"]): course_path(c) for c in courses}
    for path, number in (("/werkzeuge/projektuebergabe/", 7466313), ("/werkzeuge/n8n-wiederanlauf/", 7481017)):
        assert path in BROWSER_TOOLS and path in pages[PRACTICE].content_links, path
        assert path in pages[course_urls[number]].content_links, number
        assert any(url.partition("#")[0] == course_urls[number] for url in pages[path].content_links), path
        source = expected[path.lstrip("/") + "index.html"]
        assert "connect-src 'none'" in source and "analytics.js" not in source, path
    for number, package in ((7501463, "sql-umsatzpruefung"), (7469273, "git-ruecknahme")):
        assert f"/assets/uebungen/{package}.zip" in pages[course_urls[number]].content_links, number
    from belegabgleich import BELEG_TOOL, COURSE as BELEG_COURSE, DOWNLOAD as BELEG_DOWNLOAD
    for source in (PRACTICE, MATERIALS, BELEG_COURSE, "/themen/ki-in-der-buchhaltung/", "/themen/ki-im-einkauf/"):
        assert BELEG_TOOL in pages[source].content_links, source
    assert BELEG_COURSE in pages[BELEG_TOOL].content_links
    assert BELEG_DOWNLOAD in pages[BELEG_TOOL].content_links
    assert "connect-src 'none'" in expected[BELEG_TOOL.lstrip("/") + "index.html"]
    assert "analytics.js" not in expected[BELEG_TOOL.lstrip("/") + "index.html"]
    for line in expected["assets/uebungen/unterricht-quellen.txt"].splitlines():
        if line.startswith("https:"):
            assert line.partition("#")[0] in locations, line
    assert "import-kontrolle" in pages["/praxis/excel-listen-fuehrende-nullen-abgleichen/"].ids
    instructor_page = pages["/dozent/"]
    check_instructor_course_index(instructor_page, courses)
    added_course = {
        "id": max(int(course["id"]) for course in courses) + 1,
        "slug": "regressionsprobe-neuer-katalogkurs",
        "title": "Regressionsprobe für einen neuen Katalogkurs",
        "topic": courses[0]["topic"],
        "video": None,
    }
    extended_catalog = [*courses, added_course]
    extended_instructor = Page()
    extended_instructor.feed(render_instructor(portrait["startseite"], extended_catalog, topics))
    check_instructor_course_index(extended_instructor, extended_catalog)
    recent = recently_listed(courses)
    if recent:
        newest_day = recent[0]["listedOn"]
        newest_paths = {course_path(course) for course in recent if course["listedOn"] == newest_day}
        assert "#neue-kurse" in instructor_page.content_links and "neue-kurse" in instructor_page.ids
        assert newest_paths <= set(instructor_page.content_links), "Neueste Kursseiten fehlen auf der Dozentenseite."
        assert NEW_COURSES in instructor_page.content_links
    cases = read_json("praxisfaelle.json")
    check_practice_material(ROOT / "assets" / "uebungen", cases)
    bank_practice = read_json("course-details.json")["bankumsatze-mit-offenen-posten-abgleichen"]["practice"]
    check_bank_material(ROOT / "assets" / "uebungen", bank_practice)
    check_area_material(ROOT / "assets" / "uebungen", read_json("arbeitsbereiche.json"))
    practice_routes = [practice_path(case) for case in cases]
    # The feed and the individual articles retain their own dates even when the
    # overview is unchanged. check_overview_dates tests both directions.
    assert lastmod_by_url[ORIGIN + PRACTICE] >= RESOURCE_UPDATED[PRACTICE]
    package_dates = [guide_package_updated(guide) for guide in read_json("guides.json") if guide.get("package")]
    assert lastmod_by_url[ORIGIN + MATERIALS] == max([MATERIAL_UPDATED, RESOURCE_UPDATED[MATERIALS], *package_dates]), (
        "Das Änderungsdatum der Materialübersicht weicht von ihren Übungspaketen ab."
    )
    practice_copy = {item["url"]: (item["headline"], item["description"])
                     for route in practice_routes for item in pages[route].structured_data if item["@type"] == "Article"}
    course_copy = {item["url"]: (item["name"], item["description"])
                   for course in courses for item in pages[course_path(course)].structured_data if item["@type"] == "Course"}
    check_atom(expected[PRACTICE_FEED.lstrip("/")], ORIGIN + PRACTICE_FEED,
               expected_items={ORIGIN + practice_path(case): case["title"] for case in cases}, sitemap=locations,
               landing_copy=practice_copy)
    check_atom(expected[COURSE_FEED.lstrip("/")], ORIGIN + COURSE_FEED,
               expected_items={ORIGIN + course_path(course): course["title"] for course in recently_listed(courses)[:40]},
               sitemap=locations, landing_copy=course_copy)
    check_atom(render_practice_feed([]), ORIGIN + PRACTICE_FEED, expected_items={})
    check_atom(render_course_feed([]), ORIGIN + COURSE_FEED, expected_items={})
    practice_feed_routes = {"/", "/artikel/", PRACTICE, *practice_routes}
    course_feed_routes = {"/", "/kurse/", NEW_COURSES}
    for route, record in pages.items():
        expected_feeds = ([PRACTICE_FEED] if route in practice_feed_routes else [])
        if route in course_feed_routes:
            expected_feeds.append(COURSE_FEED)
        assert record.feed_links == expected_feeds, f"{route}: Atom-Einstiege {record.feed_links!r}"
    assert len(set(practice_routes)) == len(cases)
    assert {PRACTICE, GLOSSARY, EDITORIAL} <= pages.keys()
    robots_parser = check_robots(robots, ORIGIN,
                                 [*(urlsplit(url).path for url in locations), "/sitemap.xml", VIDEO_SITEMAP_PATH,
                                  "/assets/navigation.css", "/kurse/suche.js"],
                                 [ORIGIN + "/sitemap.xml", ORIGIN + VIDEO_SITEMAP_PATH])
    expected_images = {
        ORIGIN + course_path(course): [f'{ORIGIN}/assets/{image["file"]}'
                                      for image in (course["cover"], course["media"]) if image]
        for course in courses
    }
    result_figures = read_json("result-figures.json")
    assert images_by_url == expected_images, "Bildeinträge passen nicht zu den Kursabbildungen"
    for url, illustrations in images_by_url.items():
        page = pages[urlsplit(url).path]
        for image_url in illustrations:
            image_path = urlsplit(image_url).path
            assert page.images.get(image_path, "").strip(), f"Abbildung oder Alternativtext fehlt: {image_url}"
            assert (ROOT / image_path.lstrip("/")).is_file(), image_url
            assert robots_parser.can_fetch("Googlebot-Image", image_url), image_url
    for route in [PRACTICE, *practice_routes]:
        for bot in ("Googlebot", "Bingbot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Applebot"):
            assert robots_parser.can_fetch(bot, ORIGIN + route), (bot, route)
        assert (PRACTICE_FEED, "") in pages[route].links, route
    for case in cases:
        route = practice_path(case)
        case_page = pages[route]
        assert {"kurzantwort", "aufgabe", "loesung", "pruefweg", "gegenprobe", "weiterlernen"} <= case_page.ids, route
        article, = [item for item in case_page.structured_data if item["@type"] == "Article"]
        learning, = [item for item in case_page.structured_data if item["@type"] == "LearningResource"]
        assert article["url"] == case_page.canonical and learning["url"] == case_page.canonical + "#aufgabe", route
        assert (route, "") in pages[PRACTICE].links and len({row[0] for row in case["rows"]}) == len(case["rows"]), route
        assert all(len(row) == len(case["columns"]) for row in case["rows"]), route
        assert all((f"/assets/uebungen/{filename}", "") in case_page.links for filename, _ in case["files"]), route
        assert (f'/kurse/{case["course"]}/', "") in case_page.links and (case["guide"], "") in case_page.links, route
        assert all((f"{GLOSSARY}#{key}", "") in case_page.links for key in case["terms"]), route
    for video in article_videos:
        route = article_video_path(video)
        source = f'/artikel/{video["article"]}/'
        assert route in {link for link, _ in pages[source].links}, route
        media, = [item for item in pages[route].structured_data if item["@type"] == "VideoObject"]
        payload = video_payloads[ORIGIN + route]
        assert media["embedUrl"] == payload.findtext("v:player_loc", namespaces=video_namespace), route
        assert media["thumbnailUrl"] == payload.findtext("v:thumbnail_loc", namespaces=video_namespace), route
        assert pages[route].images.get(urlsplit(media["thumbnailUrl"]).path) is not None, route
        assert [frame.split("?", 1)[0] for frame in pages[route].embedded_frames] == [media["embedUrl"]], route
    for url, payload in video_payloads.items():
        file_url = payload.findtext("v:content_loc", namespaces=video_namespace)
        if file_url is None:
            continue
        route = urlsplit(url).path
        assert pages[route].canonical == url
        assert pages[route].video_sources == [urlsplit(file_url).path], route
        poster = payload.findtext("v:thumbnail_loc", namespaces=video_namespace)
        assert pages[route].video_posters == [urlsplit(poster).path], route
    for video in demos:
        route = demo_path(video)
        exercise_route = urlsplit(video["exercise"]).path
        assert pages[route].description and pages[route].description != pages[exercise_route].description, route
        assert (route, "") in pages[exercise_route].links, route
        media, = [item for item in pages[route].structured_data if item["@type"] == "VideoObject"]
        clips = media["hasPart"]
        assert len(clips) == len(video["chapters"]) and clips[0]["startOffset"] == 0, route
        assert all(clip["startOffset"] < clip["endOffset"] for clip in clips), route
        assert media["contentUrl"] == video_payloads[ORIGIN + route].findtext("v:content_loc", namespaces=video_namespace), route
        assert (video["exercise"], "") in pages[route].links, route
    for url in re.findall(r"\]\((https://ki-pflichtschulung\.online/[^)]+)\)", expected["llms.txt"]):
        target = urlsplit(url)
        assert target.path in pages or (ROOT / target.path.lstrip("/")).exists(), url
        if target.fragment and target.path in pages:
            assert target.fragment in pages[target.path].ids, url

    host = urlsplit(ORIGIN).hostname
    content_inbound = defaultdict(set)
    for route, page in pages.items():
        for link in page.content_links:
            target = urlsplit(urljoin(ORIGIN + route, link))
            if target.hostname == host and route != target.path:
                content_inbound[target.path].add(route)
        for link, _ in page.links:
            target = urlsplit(urljoin(ORIGIN + route, link))
            if target.hostname != host:
                continue
            path = ROOT / target.path.lstrip("/")
            assert path.is_file() or (path / "index.html").is_file(), f"Internes 404-Ziel: {route} → {link}"
            if target.path != "/" and (path / "index.html").is_file() and not target.path.endswith("/"):
                raise ValueError(f"Interner Link löst eine Weiterleitung aus: {route} → {link}")
            if target.fragment and target.path in pages:
                assert target.fragment in pages[target.path].ids, f"Internes Ankerziel fehlt: {route} → {link}"
    weak_links = [route for route in sorted(pages) if route != "/" and pages[route].canonical and not content_inbound[route]]
    for route in weak_links:
        print(f"Interne Verlinkung: {route} hat keinen eingehenden Link im Seiteninhalt.")
    for course in courses:
        if course["video"]:
            video_route = watch_path(course)
            assert len(content_inbound[video_route]) >= 3, f"Videoseite schwach erschlossen: {video_route}"

    catalog_routes = {path for path in pages if path == "/kurse/" or path.startswith("/kurse/seite/")}
    catalog_links = {link for path in catalog_routes for link, _ in pages[path].links}
    catalog_practices = {}
    for route in catalog_routes:
        page_courses = {link for link, _ in pages[route].links if re.fullmatch(r"/kurse/[a-z0-9-]+/", link)
                        and link != "/kurse/vergleichen/"}
        assert 0 < len(page_courses) <= CATALOG_PAGE_SIZE, route
        practices = pages[route].catalog_practices
        assert {"/kurse/" + slug + "/" for slug in practices} == page_courses, route
        assert not practices.keys() & catalog_practices.keys(), route
        catalog_practices.update(practices)
    comparison_data = json.loads(expected[COMPARISON_INDEX.lstrip("/")])
    assert set(comparison_data) == {course["slug"] for course in courses}
    assert pages[PRACTICE].library_practices == catalog_practices
    hint_source = expected[QUICK_INDEX.lstrip("/")]
    hints = json.loads(hint_source)
    assert [(row["slug"], row["title"]) for row in hints] == [(c["slug"], c["title"]) for c in courses]
    assert all(row["keywords"] and row["level"] for row in hints)
    assert f'data-hints="{versioned_generated_asset(QUICK_INDEX, hint_source)}"' in expected["index.html"]
    indexed = json.loads(expected[CATALOG_INDEX.lstrip("/")])
    assert [card["course"] for card in indexed] == [
        course["slug"] for course in courses[CATALOG_PAGE_SIZE:]
    ]
    assert all(card["practiceHref"] == catalog_practices[card["course"]] for card in indexed)
    for page_name, route in (("kurse/index.html", CATALOG_INDEX), ("kurse/vergleichen/index.html", COMPARISON_INDEX)):
        asset = versioned_generated_asset(route, expected[route.lstrip("/")])
        assert f'data-index="{asset}"' in expected[page_name], page_name
    assert {"kurswahl", "kurswahl-vorschlaege", "kurswahl-status", "einrichtung", "vergleich-auswahl"} <= pages["/kurse/"].ids
    for way in read_json("lernwege.json"):
        route = learning_path(way)
        assert any(link == route for link, _ in pages[LEARNING].links), route
        assert {"aufgabe", "material", "loesung", "transfer", "unterricht"} <= pages[route].ids
    assert any(link == LEARNING for link, _ in pages["/"].links)
    inbound = {
        urlsplit(urljoin(ORIGIN + route, link)).path
        for route, page in pages.items()
        if route.startswith(("/themen/", "/artikel/", LEARNING, "/kurse/seite/"))
        for link, _ in page.links
    }
    by_slug = {course["slug"]: course for course in courses}
    for route, page in pages.items():
        for (slug, position), link in page.booking_positions.items():
            assert link == referral_url(by_slug[slug]), (route, position)
            assert any(link == anchor and "sponsored" in rel.split() for anchor, rel in page.links), route
    for case in cases:
        page = pages[practice_path(case)]
        assert set(page.booking_positions) == {(case["course"], "practice_end")}, case["slug"]
        assert {"pruefweg", "gegenprobe", "weiterlernen"} <= page.ids, case["slug"]
    for course in courses:
        path = course_path(course)
        course_page = pages[path]
        slug = course["slug"]
        target = urlsplit(catalog_practices[slug])
        assert course_page.hero_practice and urljoin(path, course_page.hero_practice) == target.geturl(), path
        target_page = pages[target.path]
        assert target.fragment in target_page.ids, path
        if target.path.startswith(PRACTICE):
            position, next_step = "practice_end", "weiterlernen"
        elif target.path.startswith("/artikel/"):
            position, next_step = "guide_result", "weiterlernen"
        else:
            assert target.path == path, path
            position, next_step = "exercise", "nach-arbeitsprobe"
        assert next_step in target_page.ids and "#" + next_step in target_page.content_links, path
        assert target_page.booking_positions[(slug, position)] == referral_url(course), path
        assert comparison_data[slug]["sampleAccess"] == course["sample_access"], path
        headings = [" ".join(heading.split()).casefold() for heading in course_page.second_headings]
        assert len(headings) == len(set(headings)), f"Doppelte Abschnittsüberschrift: {path}"
        assert {"mitmachbeispiel", "mitmach-ergebnis", "kurs-ausgangsdaten", "nach-arbeitsprobe", "arbeitsproben-link"} <= course_page.ids, path
        assert (ORIGIN + path + "#mitmachbeispiel", "") in course_page.links, path
        assert "#nach-arbeitsprobe" in course_page.content_links, path
        if course["slug"] in evidence:
            record = evidence[course["slug"]]
            assert all(record.get(key, "").strip() for key in ("result", "tools", "time", "url", "label")), path
        assert path in catalog_links and {"praxisbeispiel", "praxis-ergebnis", "gegenprobe"} <= course_page.ids, path
        assert path in inbound, f"Kurs hat außerhalb des Katalogs keinen Einstieg: {path}"
        assert {"buchungsfragen", "course_fit_feedback"} <= course_page.ids, path
        for chapter in course["detail"]["outline"]:
            assert chapter["anchor"] in course_page.ids, path
            assert chapter.get("legacyAnchor", chapter["anchor"]) in course_page.ids, path
        course_record, = [item for item in course_page.structured_data if item["@type"] == "Course"]
        assert course_record["url"] == course_page.canonical and course_record["name"] == course["title"], path
        assert course_record["image"] == expected_images[course_page.canonical], path
        markup = expected[path.lstrip("/") + "index.html"]
        rating = course["rating"]
        assert ("data-udemy-rating" in markup) == bool(rating), path
        if rating:
            assert (rating["source"], "") in course_page.links and "aggregateRating" not in course_record, path
            assert f'datetime="{rating["checkedOn"]}"' in markup, path
        if result := result_figures.get(course["slug"]):
            image = course["media"]
            image_file = ROOT / "assets" / image["file"]
            assert image_file.name == f'ergebnis-{course["slug"]}.png' and image_file.stat().st_size <= 75_000, path
            with image_file.open("rb") as png:
                header = png.read(24)
            assert header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR", path
            assert (int.from_bytes(header[16:20]), int.from_bytes(header[20:24])) == (image["width"], image["height"]), path
            assert all(value in image["alt"] for _, value in result["rows"]), path
        assert (ROOT / "assets" / course["cover"]["small"]).stat().st_size <= 48_000, path
        assert (ROOT / "assets" / course["cover"]["file"]).stat().st_size <= 150_000, path
        assert course_record["teaches"] == course["goals"] and course_record["inLanguage"] == "de", path
        assert course_record["creator"]["url"] == ORIGIN + "/dozent/", path
        instance = course_record["hasCourseInstance"]
        if duration := course["detail"].get("durationMinutes"):
            assert instance["courseWorkload"] == f"PT{duration}M", path
        if video := course["video"]:
            video_paths = [watch_path(course), "/assets/vorschauen/" + video["file"], "/assets/vorschauen/" + video["captions"]]
            poster = video_payloads[ORIGIN + watch_path(course)].findtext("v:thumbnail_loc", namespaces=video_namespace)
            for resource in [*(ORIGIN + route for route in video_paths), poster]:
                for bot in bots:
                    assert robots_parser.can_fetch(bot, resource), (bot, resource)
        bookings = [(link, rel) for link, rel in pages[path].links if link.startswith("https://www.udemy.com/course/")]
        positions = course_booking_positions(course)
        assert len(bookings) == len(positions) and all(link == referral_url(course) and "sponsored" in rel.split()
                                          for link, rel in bookings), path
        assert set(pages[path].booking_positions) == {
            (course["slug"], position) for position in positions
        }, path
        if course["lesson_example"]:
            assert {"mitmachbeispiel", "mitmach-ergebnis"} <= course_page.ids, path
        if course["video"]:
            preview = watch_path(course)
            preview_links = {link for link, _ in course_page.links}
            captions = "/assets/vorschauen/" + course["video"]["captions"]
            assert {preview, "#vorschau", captions} <= preview_links and "vorschau" in course_page.ids, path
            media, = [item for item in pages[preview].structured_data if item["@type"] == "VideoObject"]
            assert course_record["subjectOf"] == {"@id": media["@id"]}, preview
            assert {"video", "transkript"} <= pages[preview].ids, preview
            payload = video_payloads[ORIGIN + preview]
            assert media["name"] == payload.findtext("v:title", namespaces=video_namespace), preview
            assert media["contentUrl"] == payload.findtext("v:content_loc", namespaces=video_namespace), preview
            assert media["thumbnailUrl"] == payload.findtext("v:thumbnail_loc", namespaces=video_namespace), preview
        assert ORIGIN + path in expected["llms.txt"], path

    print(f"{len(courses)} Kursseiten und Empfehlungslinks, {len(pages)} Vorlagenseiten und "
          f"{len(locations)} Sitemap-URLs und {len(video_urls)} Videoeinträge geprüft.")


if __name__ == "__main__":
    main()
