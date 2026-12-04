"""Check generated routes, discoverability, assets and Udemy referral links."""
import argparse
import gzip
import json
import sys
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from itertools import combinations
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

sys.dont_write_bytecode = True

from build import (
    CATALOG_INDEX, CATALOG_PAGE_SIZE, COMPARISON_INDEX, COURSE_FEED,
    EDITORIAL, GLOSSARY, LEARNING, LEGACY_ROUTES, ORIGIN, PRACTICE, PRACTICE_FEED, ROOT,
    VIDEO_SITEMAP_PATH, article_video_path, course_booking_positions, course_path, demo_path, generate,
    learning_path, practice_path, read_catalog, read_json, referral_url, recently_listed,
    site_header, versioned_generated_asset, watch_path,
)
from practice_checks import check_area_material, check_practice_material


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.content_links = []
        self.crawl_links = []
        self.in_main = False
        self.ids = set()
        self.canonical = None
        self.title = ""
        self.description = ""
        self.in_title = False
        self.in_time = False
        self.images = {}
        self.headlines = 0
        self.booking_positions = {}
        self.structured_data = []
        self.json_ld = None

    def handle_starttag(self, name, attributes):
        attributes = dict(attributes)
        if name == "main":
            self.in_main = True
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
            if "data-cta-position" in attributes:
                marker = (attributes["data-udemy-course"], attributes["data-cta-position"])
                assert marker not in self.booking_positions, marker
                self.booking_positions[marker] = attributes["href"]
        if name in ("img", "script", "source", "track") and "src" in attributes:
            self.links.append((attributes["src"], ""))
        if name == "video" and "poster" in attributes:
            self.links.append((attributes["poster"], ""))
        if name == "img" and "src" in attributes:
            self.images[attributes["src"]] = attributes.get("alt") or ""
        if name == "img" and "srcset" in attributes:
            self.links.extend((candidate.strip().split()[0], "") for candidate in attributes["srcset"].split(","))
        if name == "link" and attributes.get("rel") in ("stylesheet", "alternate"):
            self.links.append((attributes["href"], ""))
        if name == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        if name == "meta" and attributes.get("property") == "og:image":
            self.links.append((attributes["content"], ""))
        if name == "meta" and attributes.get("name") == "description":
            self.description = attributes["content"]
        if name == "h1":
            self.headlines += 1
        if name == "title":
            self.in_title = True
        if name == "time":
            assert not self.in_time, "Verschachtelte Zeitangabe"
            self.in_time = True

    def handle_endtag(self, name):
        if name == "main":
            self.in_main = False
        if name == "title":
            self.in_title = False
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
        if self.json_ld is not None:
            self.json_ld.append(data)


def check_sitemap_reachability(pages, locations):
    canonical_routes = {urlsplit(location).path: location for location in locations}
    visited = {"/"}
    pending = ["/"]
    while pending:
        route = pending.pop()
        for href in pages[route].crawl_links:
            target = urlsplit(urljoin(ORIGIN + route, href))
            destination = target.path
            if target.query or destination in visited or destination not in pages:
                continue
            if canonical_routes.get(destination) != target._replace(fragment="").geturl():
                continue
            visited.add(destination)
            pending.append(destination)
    missing = sorted(canonical_routes.keys() - visited)
    assert not missing, f"Sitemap-Ziele ohne HTML-Linkpfad von der Startseite: {', '.join(missing)}"


def check_stable_slugs(courses, base):
    baseline = subprocess.run(
        ["git", "show", f"{base}:_catalog/courses.json"], cwd=ROOT, check=True, capture_output=True, text=True
    )
    existing = {str(c["id"]): c["slug"] for c in json.loads(baseline.stdout)}
    for course in courses:
        key = str(course["id"])
        if key in existing and course["slug"] != existing[key]:
            raise ValueError(f'Kurs {key} hat bereits die Website-Adresse /kurse/{existing[key]}/. Verwende udemySlug für die Zieladresse.')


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Git-Referenz zur Prüfung bestehender Kursadressen")
    args = parser.parse_args()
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
        "kurse/katalog.css": 12, "assets/analytics.js": 7,
        CATALOG_INDEX.lstrip("/"): 2 + max(0, len(courses) - CATALOG_PAGE_SIZE) * .32,
        COMPARISON_INDEX.lstrip("/"): 2 + len(courses) * .22,
        "assets/notebooklm-quellen-reihenfolge-480.png": 65,
        "assets/dominik-ki-kompetenz-kursmotiv-112.jpg": 12,
    }
    for filename, limit in budgets.items():
        compressed_kib = len(gzip.compress((ROOT / filename).read_bytes(), mtime=0)) / 1024
        assert compressed_kib <= limit, f"{filename}: {compressed_kib:.1f} KiB überschreiten das {limit}-KiB-Ladebudget"
    sitemap = ET.fromstring(expected["sitemap.xml"])
    sitemap_namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
                         "image": "http://www.google.com/schemas/sitemap-image/1.1"}
    entries = sitemap.findall("s:url", sitemap_namespace)
    locations = [entry.findtext("s:loc", namespaces=sitemap_namespace) for entry in entries]
    assert len(locations) == len(set(locations)), "Sitemap enthält doppelte URLs"
    lastmod_by_url = {url: entry.findtext("s:lastmod", namespaces=sitemap_namespace)
                      for url, entry in zip(locations, entries)}
    images_by_url = {
        url: [image.text for image in entry.findall("image:image/image:loc", sitemap_namespace)]
        for url, entry in zip(locations, entries)
        if entry.find("image:image", sitemap_namespace) is not None
    }

    video_namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
                       "v": "http://www.google.com/schemas/sitemap-video/1.1"}
    videos = ET.fromstring(expected[VIDEO_SITEMAP_PATH.lstrip("/")])
    video_urls = []
    video_payloads = {}
    for entry in videos.findall("s:url", video_namespace):
        url = entry.findtext("s:loc", namespaces=video_namespace)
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
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {ORIGIN}{VIDEO_SITEMAP_PATH}" in robots.splitlines()

    pages = {}
    for filename, contents in expected.items():
        assert (ROOT / filename).read_text(encoding="utf-8") == contents, f"Veraltete Ausgabe: {filename}"
        if not filename.endswith(".html"):
            continue
        page = Page()
        page.feed(contents)
        route = LEGACY_ROUTES.get(filename, "/" + filename.removesuffix("index.html"))
        if page.canonical is not None:
            assert page.canonical == ORIGIN + route and page.canonical in locations, filename
        else:
            assert filename in LEGACY_ROUTES and re.search(r'name="robots" content="noindex', contents), filename
        assert contents.count('aria-label="Hauptnavigation"') == 1 and site_header(route) in contents, filename
        assert contents.count('aria-label="Fußnavigation"') == 1, filename
        assert page.headlines == 1 and page.title.strip(), filename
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
    check_sitemap_reachability(pages, locations)
    cases = read_json("praxisfaelle.json")
    check_practice_material(ROOT / "assets" / "uebungen", cases)
    check_area_material(ROOT / "assets" / "uebungen", read_json("arbeitsbereiche.json"))
    practice_routes = [practice_path(case) for case in cases]
    feed = ET.fromstring(expected[PRACTICE_FEED.lstrip("/")])
    atom = {"a": "http://www.w3.org/2005/Atom"}
    assert [entry.text for entry in feed.findall("a:entry/a:id", atom)] == [ORIGIN + p for p in practice_routes]
    course_feed = ET.fromstring(expected[COURSE_FEED.lstrip("/")])
    assert (PRACTICE_FEED, "") in pages["/"].links, "Praxis-Feed fehlt auf der Startseite"
    for route in ("/", "/kurse/"):
        assert (COURSE_FEED, "") in pages[route].links, f"Kurs-Feed fehlt auf {route}"
    assert [entry.text for entry in course_feed.findall("a:entry/a:id", atom)] == [
        ORIGIN + course_path(course) for course in recently_listed(courses)[:40]
    ]
    assert len(set(practice_routes)) == len(cases)
    assert {PRACTICE, GLOSSARY, EDITORIAL} <= pages.keys()
    robots_parser = RobotFileParser()
    robots_parser.parse(robots.splitlines())
    expected_images = {
        ORIGIN + course_path(course): [f'{ORIGIN}/assets/{course["media"]["file"]}']
        for course in courses if course["media"]
    }
    assert images_by_url == expected_images, "Bildeinträge passen nicht zu den Kursabbildungen"
    for url, (image_url,) in images_by_url.items():
        image_path = urlsplit(image_url).path
        page = pages[urlsplit(url).path]
        assert page.images.get(image_path, "").strip(), f"Abbildung oder Alternativtext fehlt: {image_url}"
        assert (ROOT / image_path.lstrip("/")).is_file(), image_url
        assert robots_parser.can_fetch("Googlebot-Image", image_url), image_url
    bots = ("Googlebot", "Googlebot-Video", "Bingbot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Applebot")
    for route in ["/", "/kurse/", "/sitemap.xml", VIDEO_SITEMAP_PATH]:
        for bot in bots:
            assert robots_parser.can_fetch(bot, ORIGIN + route), (bot, route)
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
    for video in demos:
        route = demo_path(video)
        guide_route = f'/artikel/{video["guide"]}/'
        assert pages[route].description and pages[route].description != pages[guide_route].description, route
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
            assert path.is_file() or (path / "index.html").is_file(), f"{route} führt zu {link}"
            if target.fragment and target.path in pages:
                assert target.fragment in pages[target.path].ids, f"{route} führt zu {link}"
    weak_links = [route for route in sorted(pages) if route != "/" and pages[route].canonical and not content_inbound[route]]
    for route in weak_links:
        print(f"Interne Verlinkung: {route} hat keinen eingehenden Link im Seiteninhalt.")
    for course in courses:
        if course["video"]:
            video_route = watch_path(course)
            assert len(content_inbound[video_route]) >= 3, f"Videoseite schwach erschlossen: {video_route}"

    catalog_routes = {path for path in pages if path == "/kurse/" or path.startswith("/kurse/seite/")}
    catalog_links = {link for path in catalog_routes for link, _ in pages[path].links}
    for route in catalog_routes:
        page_courses = {link for link, _ in pages[route].links if re.fullmatch(r"/kurse/[a-z0-9-]+/", link)
                        and link != "/kurse/vergleichen/"}
        assert 0 < len(page_courses) <= CATALOG_PAGE_SIZE, route
    comparison_data = json.loads(expected[COMPARISON_INDEX.lstrip("/")])
    assert set(comparison_data) == {course["slug"] for course in courses}
    indexed = json.loads(expected[CATALOG_INDEX.lstrip("/")])
    assert [card["course"] for card in indexed] == [
        course["slug"] for course in courses[CATALOG_PAGE_SIZE:]
    ]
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
        example = course["lesson_example"]
        if example:
            assert {"mitmachbeispiel", "mitmach-ergebnis", "kurs-ausgangsdaten"} <= course_page.ids, path
            assert all(example.get(key, "").strip() for key in ("input", "result", "counterexample", "heroResult")), path
            assert len(example["steps"]) >= 2, path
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
