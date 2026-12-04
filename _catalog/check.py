"""Check generated routes, discoverability, assets and Udemy referral links."""
import gzip
import json
import sys
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

sys.dont_write_bytecode = True

from build import (
    CATALOG_INDEX, CATALOG_PAGE_SIZE, COMPARISON_INDEX,
    EDITORIAL, GLOSSARY, LEARNING, LEGACY_ROUTES, ORIGIN, PRACTICE, PRACTICE_FEED, ROOT,
    VIDEO_SITEMAP_PATH, article_video_path, course_booking_positions, course_path, generate,
    learning_path, practice_path, read_catalog, read_json, referral_url, site_header, watch_path,
)
from practice_checks import check_area_material, check_practice_material


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.canonical = None
        self.title = ""
        self.in_title = False
        self.headlines = 0
        self.booking_positions = {}
        self.structured_data = []
        self.json_ld = None

    def handle_starttag(self, name, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            assert attributes["id"] not in self.ids, f"Doppelte ID: {attributes['id']}"
            self.ids.add(attributes["id"])
        if name == "script" and attributes.get("type") == "application/ld+json":
            self.json_ld = []
        if name == "a" and "href" in attributes:
            self.links.append((attributes["href"], attributes.get("rel", "")))
            if "data-cta-position" in attributes:
                marker = (attributes["data-udemy-course"], attributes["data-cta-position"])
                assert marker not in self.booking_positions, marker
                self.booking_positions[marker] = attributes["href"]
        if name in ("img", "script", "source", "track") and "src" in attributes:
            self.links.append((attributes["src"], ""))
        if name == "video" and "poster" in attributes:
            self.links.append((attributes["poster"], ""))
        if name == "img" and "srcset" in attributes:
            self.links.extend((candidate.strip().split()[0], "") for candidate in attributes["srcset"].split(","))
        if name == "link" and attributes.get("rel") in ("stylesheet", "alternate"):
            self.links.append((attributes["href"], ""))
        if name == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
        if name == "meta" and attributes.get("property") == "og:image":
            self.links.append((attributes["content"], ""))
        if name == "h1":
            self.headlines += 1
        if name == "title":
            self.in_title = True

    def handle_endtag(self, name):
        if name == "title":
            self.in_title = False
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


def main():
    courses, topics, portrait = read_catalog()
    expected = generate(courses, topics, portrait)
    budgets = {
        "index.html": 8, "kurse/index.html": 22, "kurse/vergleichen/index.html": 18,
        "lernwege/daten-pruefen/index.html": 7, "videos/ki-schulung-artikel-4/index.html": 7,
        "praxis/excel-listen-fuehrende-nullen-abgleichen/index.html": 8,
        "kurse/katalog.css": 12, "assets/analytics.js": 7,
    }
    for filename, limit in budgets.items():
        compressed_kib = len(gzip.compress((ROOT / filename).read_bytes(), mtime=0)) / 1024
        assert compressed_kib <= limit, f"{filename}: {compressed_kib:.1f} KiB überschreiten das {limit}-KiB-Ladebudget"
    sitemap = ET.fromstring(expected["sitemap.xml"])
    locations = [element.text for element in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert len(locations) == len(set(locations)), "Sitemap enthält doppelte URLs"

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
        assert not re.search(r'<script[^>]+src="https://[^"]*(?:googletagmanager|google-analytics)', contents), filename
        pages[route] = page
    assert len({page.title for page in pages.values()}) == len(pages), "Mehrdeutige Seitentitel"
    cases = read_json("praxisfaelle.json")
    check_practice_material(ROOT / "assets" / "uebungen", cases)
    check_area_material(ROOT / "assets" / "uebungen", read_json("arbeitsbereiche.json"))
    practice_routes = [practice_path(case) for case in cases]
    feed = ET.fromstring(expected[PRACTICE_FEED.lstrip("/")])
    atom = {"a": "http://www.w3.org/2005/Atom"}
    assert [entry.text for entry in feed.findall("a:entry/a:id", atom)] == [ORIGIN + p for p in practice_routes]
    assert len(set(practice_routes)) == len(cases)
    assert {PRACTICE, GLOSSARY, EDITORIAL} <= pages.keys()
    robots_parser = RobotFileParser()
    robots_parser.parse(robots.splitlines())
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

    host = urlsplit(ORIGIN).hostname
    for route, page in pages.items():
        for link, _ in page.links:
            target = urlsplit(urljoin(ORIGIN + route, link))
            if target.hostname != host:
                continue
            path = ROOT / target.path.lstrip("/")
            assert path.is_file() or (path / "index.html").is_file(), f"{route} führt zu {link}"
            if target.fragment and target.path in pages:
                assert target.fragment in pages[target.path].ids, f"{route} führt zu {link}"

    catalog_routes = {path for path in pages if path == "/kurse/" or path.startswith("/kurse/seite/")}
    catalog_links = {link for path in catalog_routes for link, _ in pages[path].links}
    for route in catalog_routes:
        page_courses = {link for link, _ in pages[route].links if re.fullmatch(r"/kurse/[a-z0-9-]+/", link)
                        and link != "/kurse/vergleichen/"}
        assert 0 < len(page_courses) <= CATALOG_PAGE_SIZE, route
    comparison_data = json.loads(expected[COMPARISON_INDEX.lstrip("/")])
    assert set(comparison_data) == {course["slug"] for course in courses}
    indexed = json.loads(expected[CATALOG_INDEX.lstrip("/")])
    assert [re.search(r'data-course="([a-z0-9-]+)"', card)[1] for card in indexed] == [
        course["slug"] for course in courses[CATALOG_PAGE_SIZE:]
    ]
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
        assert path in catalog_links and {"praxisbeispiel", "praxis-ergebnis", "gegenprobe"} <= course_page.ids, path
        assert path in inbound, f"Kurs hat außerhalb des Katalogs keinen Einstieg: {path}"
        assert {"buchungsfragen", "course_fit_feedback"} <= course_page.ids, path
        for chapter in course["detail"]["outline"]:
            assert chapter["anchor"] in course_page.ids, path
            assert chapter.get("legacyAnchor", chapter["anchor"]) in course_page.ids, path
        course_record, = [item for item in course_page.structured_data if item["@type"] == "Course"]
        assert course_record["url"] == course_page.canonical and course_record["name"] == course["title"], path
        assert course_record["teaches"] == course["goals"] and course_record["inLanguage"] == "de", path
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
