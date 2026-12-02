"""Check generated routes, discoverability, assets and Udemy referral links."""
import sys
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

sys.dont_write_bytecode = True

from build import LEGACY_ROUTES, ORIGIN, ROOT, course_booking_positions, course_path, generate, read_catalog, referral_url, site_header, watch_path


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

    def handle_starttag(self, name, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            self.ids.add(attributes["id"])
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
        if name == "link" and attributes.get("rel") == "stylesheet":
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

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def main():
    courses, topics, portrait = read_catalog()
    expected = generate(courses, topics, portrait)
    sitemap = ET.fromstring(expected["sitemap.xml"])
    locations = [element.text for element in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert len(locations) == len(set(locations)), "Sitemap enthält doppelte URLs"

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
        assert not re.search(r'<script[^>]+src="https://[^"]*(?:googletagmanager|google-analytics)', contents), filename
        pages[route] = page
    assert len({page.title for page in pages.values()}) == len(pages), "Mehrdeutige Seitentitel"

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

    catalog_links = {link for link, _ in pages["/kurse/"].links}
    by_slug = {course["slug"]: course for course in courses}
    for route, page in pages.items():
        for (slug, position), link in page.booking_positions.items():
            assert link == referral_url(by_slug[slug]), (route, position)
            assert any(link == anchor and "sponsored" in rel.split() for anchor, rel in page.links), route
    for course in courses:
        path = course_path(course)
        assert path in catalog_links and "praxisbeispiel" in pages[path].ids, path
        bookings = [(link, rel) for link, rel in pages[path].links if link.startswith("https://www.udemy.com/course/")]
        positions = course_booking_positions(course)
        assert len(bookings) == len(positions) and all(link == referral_url(course) and "sponsored" in rel.split()
                                          for link, rel in bookings), path
        assert set(pages[path].booking_positions) == {
            (course["slug"], position) for position in positions
        }, path
        if course["lesson_example"]:
            assert "mitmachbeispiel" in pages[path].ids, path
        if course["video"]:
            assert watch_path(course) in {link for link, _ in pages[path].links}, path
            assert "vorschau" in pages[path].ids, path
        assert ORIGIN + path in expected["llms.txt"], path

    print(f"{len(courses)} Kursseiten und Empfehlungslinks, {len(pages)} Vorlagenseiten und "
          f"{len(locations)} Sitemap-URLs geprüft.")


if __name__ == "__main__":
    main()
