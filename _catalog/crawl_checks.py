"""Shared crawl and indexing assertions for built and published pages."""

import re
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser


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


def check_robots(payload, origin, paths, sitemaps):
    lines = payload.splitlines()
    if not any(re.match(r"^\s*user-agent\s*:", line, re.I) for line in lines) or payload.lstrip().startswith("<"):
        raise ValueError(f"{origin}/robots.txt liefert keine lesbaren Robots-Regeln.")
    parser = RobotFileParser()
    parser.parse(lines)
    if set(parser.site_maps() or ()) != set(sitemaps):
        raise ValueError(f"{origin}/robots.txt: Sitemap-Liste weicht ab: {parser.site_maps()!r}")
    for bot, purpose in CRAWLERS.items():
        for path in paths:
            if not parser.can_fetch(bot, origin + path):
                raise ValueError(f"{bot} ({purpose}) darf {origin}{path} nicht abrufen.")
    return parser
