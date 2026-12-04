"""Shared crawl and indexing assertions for built and published pages."""

import re
import string
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit

SITEMAP = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ATOM = {"a": "http://www.w3.org/2005/Atom"}

NOINDEX_ROUTES = {
    "/404.html": "Fehlerseite",
    "/anfrage/": "Kontaktformular",
    "/datenschutz.html": "Datenschutzhinweise",
    "/impressum.html": "Anbieterkennzeichnung",
}


CRAWLERS = {
    "Googlebot": "Google-Suche",
    "Googlebot-Image": "Google-Bildersuche",
    "Googlebot-Video": "Google-Videosuche",
    "Bingbot": "Bing-Suche",
    "OAI-SearchBot": "ChatGPT-Suche",
    "Claude-SearchBot": "Claude-Suche",
    "PerplexityBot": "Perplexity-Suche",
    "Applebot": "Apple-Suche",
    "GPTBot": "OpenAI-Training",
    "ClaudeBot": "Anthropic-Training",
}


class CrawlPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.robots = []
        self.in_head = False

    @property
    def canonical(self):
        return self.canonicals[0] if len(self.canonicals) == 1 else None

    def handle_starttag(self, name, attrs):
        values = dict(attrs)
        if name == "head":
            self.in_head = True
        if name == "link" and self.in_head and "canonical" in (values.get("rel") or "").lower().split():
            self.canonicals.append(values.get("href"))
        if name == "meta" and (values.get("name") or "").lower() in {"robots", *(bot.lower() for bot in CRAWLERS)}:
            self.robots.append(values.get("content") or "")

    def handle_endtag(self, name):
        if name == "head":
            self.in_head = False

    @staticmethod
    def blocks_indexing(directives):
        return any(re.search(r"(?:^|[\s,:])(?:noindex|none)(?:$|[\s,])", rule, re.I) for rule in directives)

    def check_indexable(self, expected, headers=()):
        if self.canonical != expected or self.blocks_indexing([*self.robots, *headers]):
            raise ValueError(f"{expected}: Canonical={self.canonicals!r}, Meta-Robots={self.robots!r}, X-Robots-Tag={headers!r}")


def robots_path(value):
    def normalize_escape(match):
        character = chr(int(match.group(1), 16))
        return character if character in string.ascii_letters + string.digits + "-._~" else match.group().upper()

    encoded = quote(value, safe=":/?[]@!$&'()*+,;=%")
    return re.sub(r"%([A-Fa-f0-9]{2})", normalize_escape, encoded)


class RobotsRules:
    """Evaluate named crawler groups and most-specific paths as defined by RFC 9309."""

    def __init__(self, payload):
        self.groups = defaultdict(list)
        self.sitemaps = []
        agents = []
        rule_seen = False
        for line in payload.lstrip("\ufeff").splitlines():
            field, _, value = line.split("#", 1)[0].partition(":")
            field = field.strip().lower()
            value = value.strip()
            if field == "sitemap" and value:
                self.sitemaps.append(value)
            if field == "user-agent" and value:
                if rule_seen:
                    agents = []
                    rule_seen = False
                agent = value.lower().split("/", 1)[0].rstrip("*") or "*"
                agents.append(agent)
                self.groups.setdefault(agent, [])
            if field in ("allow", "disallow") and agents:
                rule_seen = True
                if value.startswith("/"):
                    rule = robots_path(value)
                    anchored = rule.endswith("$")
                    pattern = re.escape(rule.removesuffix("$")).replace(r"\*", ".*")
                    pattern += r"\Z" if anchored else ""
                    entry = (len(rule), field == "allow", re.compile(pattern))
                    for agent in agents:
                        self.groups[agent].append(entry)

    def can_fetch(self, bot, url):
        target = urlsplit(url)
        if target.path == "/robots.txt":
            return True
        path = robots_path((target.path or "/") + (("?" + target.query) if target.query else ""))
        matched = [(length, allow) for length, allow, pattern in self.groups.get(bot.lower(), self.groups.get("*", ()))
                   if pattern.match(path)]
        return max(matched, default=(0, True))[1]


def check_robots(payload, origin, paths, sitemaps):
    parser = RobotsRules(payload)
    if not parser.groups or payload.lstrip("\ufeff \t\r\n").startswith("<"):
        raise ValueError(f"{origin}/robots.txt liefert keine lesbaren Robots-Regeln.")
    if set(parser.sitemaps) != set(sitemaps):
        raise ValueError(f"{origin}/robots.txt: Sitemap-Liste weicht ab: {parser.sitemaps!r}")
    for bot, purpose in CRAWLERS.items():
        for path in paths:
            if not parser.can_fetch(bot, origin + path):
                raise ValueError(f"{bot} ({purpose}) darf {origin}{path} nicht abrufen.")
    return parser


def sitemap_entries(payload):
    root = ET.fromstring(payload)
    if root.tag != f'{{{SITEMAP["s"]}}}urlset':
        raise ValueError(f"Sitemap mit unerwartetem XML-Wurzelelement: {root.tag!r}")
    entries = root.findall("s:url", SITEMAP)
    urls = [entry.findtext("s:loc", default="", namespaces=SITEMAP) for entry in entries]
    if not all(urls) or len(urls) != len(set(urls)):
        raise ValueError("Sitemap enthält leere oder doppelte Zieladressen.")
    return dict(zip(urls, entries))


def check_atom(payload, url, *, expected_items=None, sitemap=None, landing_copy=None):
    root = ET.fromstring(payload)
    if root.tag != f'{{{ATOM["a"]}}}feed' or root.findtext("a:id", namespaces=ATOM) != url:
        raise ValueError(f"Atom-Feed hat eine falsche Kennung: {url}")
    self_links = [link.get("href") for link in root.findall("a:link", ATOM) if link.get("rel") == "self"]
    if self_links != [url]:
        raise ValueError(f"Atom-Feed hat kein eindeutiges Selbstziel: {url}")
    items = {}
    timestamps = []
    for entry in root.findall("a:entry", ATOM):
        target = entry.findtext("a:id", namespaces=ATOM)
        if not target or target in items or (sitemap is not None and target not in sitemap):
            raise ValueError(f"Atom-Feed {url} enthält ein doppeltes oder unbekanntes Ziel: {target!r}")
        link = entry.find("a:link", ATOM)
        title = entry.findtext("a:title", default="", namespaces=ATOM).strip()
        summary = entry.findtext("a:summary", default="", namespaces=ATOM).strip()
        if link is None or link.get("href") != target or not title or not summary:
            raise ValueError(f"Atom-Eintrag hat kein eindeutiges Ziel, keinen Titel oder keine Zusammenfassung: {target}")
        if landing_copy is not None and landing_copy.get(target) != (title, summary):
            raise ValueError(f"Titel oder Zusammenfassung im Atom-Feed weicht von der Zielseite ab: {target}")
        published = entry.findtext("a:published", default="", namespaces=ATOM)
        updated = entry.findtext("a:updated", default="", namespaces=ATOM)
        if not published or not updated or published > updated:
            raise ValueError(f"Atom-Eintrag hat widersprüchliche Datumsangaben: {target}")
        items[target] = title
        timestamps.append(updated)
    if expected_items is not None and list(items.items()) != list(expected_items.items()):
        raise ValueError(f"Titel oder Reihenfolge der Atom-Einträge stimmen nicht mit der Quelle überein: {url}")
    feed_updated = root.findtext("a:updated", default="", namespaces=ATOM)
    if not feed_updated or (timestamps and feed_updated != max(timestamps)):
        raise ValueError(f"Aktualisierungszeit des Feeds weicht vom letzten Eintrag ab: {url}")
    return items
