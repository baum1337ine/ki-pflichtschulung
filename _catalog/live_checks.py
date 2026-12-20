"""Offline checks for the HTTP retry and diagnostic policy used by live.py."""

from contextlib import redirect_stderr
from datetime import datetime, timezone
from email.message import Message
from email.utils import formatdate
from io import BytesIO, StringIO
from json import loads
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.response import addinfourl

import live


def _simulate(*codes, retry_after=None):
    url = "https://example.invalid/ai-act-fristen/?q=private-query"
    attempts = []
    delays = []
    log = StringIO()

    def open_request(request, timeout):
        assert request.full_url == url and request.get_method() == "GET"
        assert timeout == 16
        assert len(attempts) < len(codes), f"Unerwartete Wiederholung nach {attempts}"
        code = codes[len(attempts)]
        attempts.append(code)
        headers = Message()
        headers["X-GitHub-Request-Id"] = "TEST:ABCD:1234"
        headers["Set-Cookie"] = "session=private-cookie"
        if retry_after is not None and code == 503:
            headers["Retry-After"] = retry_after
        body = BytesIO(b"private-body")
        if code >= 400:
            raise HTTPError(url, code, "HTTP error", headers, body)
        return addinfourl(body, headers, url, code)

    opener = Mock(spec=["open"])
    opener.open.side_effect = open_request
    with redirect_stderr(log), patch("live.time.sleep", side_effect=delays.append), \
            patch("urllib.request.urlopen", side_effect=AssertionError("Netzzugriff im Offline-Test")):
        try:
            with live.response_for(url, opener) as response:
                assert response.status == codes[-1] == 200
                assert response.read() == b"private-body"
        except HTTPError as error:
            with error:
                assert error.code == codes[-1] and error.code >= 400
                if error.code == 404:
                    assert error.read() == b"private-body", "Fehlerseite muss prüfbar bleiben"

    assert attempts == list(codes), (attempts, codes)
    assert len(delays) == len(codes) - 1, (delays, codes)
    text = log.getvalue()
    assert not any(private in text for private in ("private-query", "private-cookie", "private-body"))
    if 503 in codes:
        records = [loads(line) for line in text.splitlines()]
        assert [record["http"] for record in records] == list(codes)
        assert [record["attempt"] for record in records] == list(range(1, len(codes) + 1))
        for marker in ("/ai-act-fristen/", "503", "TEST:ABCD:1234"):
            assert marker in text, marker
        if codes[-1] == 200:
            assert "200" in text, "Erholung fehlt im Protokoll"
    return delays


def check_http_retries():
    """Transient failures may recover. Persistent and unexpected statuses must surface."""
    _simulate(200)
    for code in (403, 404, 429):
        _simulate(code)
    for code in (502, 503, 504):
        waits = _simulate(code, code, 200)
        assert waits[0] >= 2 and waits[1] >= 5, waits
    _simulate(503, 503, 503)
    _simulate(503, 404)

    waits = _simulate(503, 200, retry_after="12")
    assert 12 <= waits[0] <= 30, waits
    now = datetime(2026, 12, 15, 19, 49, 14, tzinfo=timezone.utc)
    with patch("live.datetime", wraps=datetime) as clock:
        clock.now.return_value = now
        date = formatdate(now.timestamp() + 15, usegmt=True)
        assert _simulate(503, 200, retry_after=date) == [15]
    assert _simulate(503, 200, retry_after="unbekannt") == [2]
    _simulate(503, retry_after="31")


def check_sitemap_comparison():
    def entries(*pairs):
        rows = "".join(f"<url><loc>https://example.invalid/{path}</loc><lastmod>{day}</lastmod></url>"
                       for path, day in pairs)
        return live.sitemap_entries(f'<urlset xmlns="{live.SITEMAP["s"]}">{rows}</urlset>')

    first = ("a", "2026-12-15")
    second = ("b", "2026-12-16")
    expected = entries(first, second)
    live.check_sitemap_release(entries(second, first), expected)
    for sample, reason in (
        (entries(first, ("c", second[1])), "URLs"),
        (entries(("a", second[1]), ("b", first[1])), "lastmod"),
        (entries(first, ("b", "")), "lastmod"),
    ):
        try:
            live.check_sitemap_release(sample, expected)
        except ValueError as error:
            assert reason in str(error), error
        else:
            raise AssertionError(f"Fehler im Sitemap-Vergleich unentdeckt: {reason}")


if __name__ == "__main__":
    check_http_retries()
    check_sitemap_comparison()
