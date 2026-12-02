"""Check generated routes, discoverability, assets and Udemy referral links."""
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

sys.dont_write_bytecode = True

from build import ORIGIN, ROOT, course_path, generate, read_catalog, referral_url


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.canonical = None
        self.title = ""
        self.in_title = False
        self.headlines = 0

    def handle_starttag(self, name, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if name == "a" and "href" in attributes:
            self.links.append((attributes["href"], attributes.get("rel", "")))
        if name in ("img", "script") and "src" in attributes:
            self.links.append((attributes["src"], ""))
        if name == "link" and attributes.get("rel") == "stylesheet":
            self.links.append((attributes["href"], ""))
        if name == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes["href"]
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
        route = "/" + filename.removesuffix("index.html")
        assert page.canonical == ORIGIN + route and page.canonical in locations, filename
        assert page.headlines == 1 and page.title.strip(), filename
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
    for course in courses:
        path = course_path(course)
        assert path in catalog_links and "praxisbeispiel" in pages[path].ids, path
        bookings = [(link, rel) for link, rel in pages[path].links if link.startswith("https://www.udemy.com/course/")]
        assert len(bookings) == 2 and all(link == referral_url(course) and "sponsored" in rel.split()
                                          for link, rel in bookings), path
        assert ORIGIN + path in expected["llms.txt"], path

    print(f"{len(courses)} Kursseiten und Empfehlungslinks, {len(pages)} Vorlagenseiten und "
          f"{len(locations)} Sitemap-URLs geprüft.")


if __name__ == "__main__":
    main()
