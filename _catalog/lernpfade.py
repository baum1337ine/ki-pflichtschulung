"""Einstiege aus den verknüpften Lernwegen, Praxisfällen und Katalogkursen."""
import re
from html import escape


# Beschriftung der Sprunglinks und Liniengrafiken für die drei Disziplinen.
_SYMBOLE = {
    "chatgpt": ("Quellen", "M14 21H5V3h10l4 4v4M14 3v5h5M8 11h4M8 15h2"
                           "M20 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0Zm-1 3 3 3"),
    "daten": ("Tabellen", "M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2Z"
                           "M3 9h18M3 15h18M10 9v12"),
    "entwicklung": ("Python", "M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16"),
}


def _slug(item):
    slug = item["slug"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Ungültiges Linkziel im Lernweg: {slug}")
    return slug


def _pfad(way, case, course):
    slug = _slug(way)
    label = escape(way["label"])
    topic = case["topic"]
    shortcut, symbol = _SYMBOLE.get(topic, (way["label"], "M4 12h16M12 4l8 8-8 8"))
    minutes = course["detail"].get("durationMinutes")
    duration = f" · {minutes} Min. Video" if minutes else ""
    icon = (f'<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8">'
            f'<path d="{symbol}"/></svg>')
    jump = f'<a href="#ziel-{slug}">{escape(shortcut)}</a>'
    card = f"""<article class="pfad" data-fach="{escape(topic)}" id="ziel-{slug}" aria-labelledby="zielname-{slug}">
      <h3 id="zielname-{slug}">{icon}{label}</h3>
      <p>{escape(way['result'])}</p>
      <ol role="list">
        <li><a href="/lernwege/{slug}/" data-journey="learning_open">
          <span class="pfad-nr" aria-hidden="true">1</span>
          <span>Einstiegsfrage lösen<span class="sr-only"> – {label}</span></span></a></li>
        <li><a href="/praxis/{_slug(case)}/#aufgabe" data-journey="resource_open" data-journey-course="{_slug(course)}">
          <span class="pfad-nr" aria-hidden="true">2</span>
          <span>{escape(case['short'])}</span></a></li>
      </ol>
      <a class="pfad-kurs" href="/kurse/{_slug(course)}/" data-journey="learning_course">
        <img width="96" height="54" src="/assets/{escape(course['cover']['small'])}" alt="" loading="lazy">
        <span><small>Udemy-Kurs{duration}</small>{escape(course['title'])}</span>
      </a>
    </article>"""
    return jump, card


def wege(ways, by_slug, cases):
    """Pro Weg den Praxisfall zum frühesten passenden Kurs der Lernfolge zeigen."""
    grouped = {}
    for case in cases:
        if case.get("learning"):
            grouped.setdefault(case["learning"], {}).setdefault(case["course"], case)

    jumps, cards, extras = [], [], []
    for way in ways:
        slug = _slug(way)
        matches = grouped.get(slug)
        if not matches:
            extras.append(f'<li><a href="/lernwege/{slug}/">{escape(way["label"])}</a>'
                          f'<p>{escape(way["result"])}</p></li>')
            continue
        course = next((key for key in way["courses"] if key in matches), None)
        if course is None:
            raise ValueError(f"Kein gemeinsamer Kurs für Lernweg und Praxisfall: {slug}")
        jump, card = _pfad(way, matches[course], by_slug[course])
        jumps.append(jump)
        cards.append(card)

    more = ""
    if extras:
        more = f"""<section class="pfad-extra" aria-labelledby="pfad-mehr">
      <h2 id="pfad-mehr">Einzeln weiterüben</h2>
      <ul class="option-grid learning-choices">{''.join(extras)}</ul>
    </section>"""
    return f"""<section class="wrap section lernpfade" id="einstieg" aria-labelledby="pfad-frage">
    <h2 id="pfad-frage">Womit möchtest du anfangen?</h2>
    <p>Für die Einstiegsfrage genügt dein Browser. Beide Übungen sind kostenlos. Der Kurs auf Udemy ist optional.</p>
    <nav aria-label="Direkt zum Lernweg">{''.join(jumps)}</nav>
    <div class="pfad-grid">{''.join(cards)}</div>
    {more}
    <a class="action-link" href="/kurse/#kurswahl">Über die geführte Kurswahl starten</a>
  </section>"""
