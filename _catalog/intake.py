"""Reconcile a read-only Udemy inventory with the website's catalog."""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


FIELDS = {"course_id", "status", "language", "public_url", "recommendation_url"}
COURSE_PATH = re.compile(r"/course/([a-z0-9]+(?:-[a-z0-9]+)*)/?")
REFERRAL_CODE = re.compile(r"[-_A-Za-z0-9]+")


def udemy_link(value):
    parts = urlsplit(value)
    if parts.scheme != "https" or parts.netloc != "www.udemy.com" or parts.fragment:
        raise ValueError("Erwartet wird eine öffentliche HTTPS-Kurs-URL von Udemy")
    match = COURSE_PATH.fullmatch(parts.path)
    if not match:
        raise ValueError("Die URL führt nicht auf eine Udemy-Kursseite")
    return match[1], parse_qs(parts.query, keep_blank_values=True)


def read_inventory(path):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not FIELDS <= set(reader.fieldnames or ()):
            raise ValueError(f'Erwartete Spalten: {", ".join(sorted(FIELDS))}')
        for line, source in enumerate(reader, 2):
            row = {field: (source.get(field) or "").strip() for field in FIELDS}
            number = row["course_id"]
            if not re.fullmatch(r"[1-9][0-9]*", number) or int(number) in rows or not row["status"]:
                raise ValueError(f"Zeile {line}: Kurs-ID oder Veröffentlichungsstatus prüfen")
            rows[int(number)] = row
    return rows


def reconcile(catalog, inventory):
    listed = {int(course["id"]): course for course in catalog}
    slugs = {slug for course in catalog for slug in (course["slug"], course.get("udemySlug", course["slug"]))}
    codes = {course["referralCode"] for course in catalog}
    result = {"listed_live": [], "ready_for_editorial": [], "pending": [], "review_listed": []}
    candidates = []

    for number, row in inventory.items():
        if row["status"].casefold() not in {"live", "veröffentlicht", "published"}:
            if number in listed:
                result["review_listed"].append({"id": number, "status": row["status"]})
            continue
        if number in listed:
            result["listed_live"].append(number)
            continue
        try:
            if row["language"].casefold() not in {"de", "de-de", "deutsch", "german"}:
                raise ValueError("Deutschsprachige öffentliche Kursseite prüfen")
            slug, public_query = udemy_link(row["public_url"])
            recommended_slug, query = udemy_link(row["recommendation_url"])
            codes_found = query.get("referralCode", [])
            if (public_query or slug != recommended_slug or set(query) != {"referralCode"}
                    or len(codes_found) != 1 or not REFERRAL_CODE.fullmatch(codes_found[0])):
                raise ValueError("Öffentliche Kursseite und offiziellen Empfehlungslink abgleichen")
            code = codes_found[0]
            if slug in slugs or code in codes:
                raise ValueError("Der Kurs-Slug oder Empfehlungslink ist bereits zugeordnet")
        except ValueError as error:
            result["pending"].append({"id": number, "reason": str(error)})
        else:
            candidates.append({"id": number, "slug": slug, "referralCode": code})

    incoming_slugs = Counter(course["slug"] for course in candidates)
    incoming_codes = Counter(course["referralCode"] for course in candidates)
    for course in candidates:
        if incoming_slugs[course["slug"]] > 1 or incoming_codes[course["referralCode"]] > 1:
            result["pending"].append({"id": course["id"], "reason": "Konflikt mit einer weiteren neuen Kurs-ID"})
        else:
            result["ready_for_editorial"].append(course)

    result["review_listed"].extend({"id": number, "status": "in der Bestandsaufnahme nicht gesehen"}
                                   for number in sorted(listed.keys() - inventory.keys()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--expected-total", type=int, required=True,
                        help="Im Dozentenbereich abgeglichene Gesamtzahl über alle Status")
    args = parser.parse_args()
    try:
        inventory = read_inventory(args.inventory)
        if not inventory or len(inventory) != args.expected_total:
            raise ValueError(f"Bestandsaufnahme unvollständig: {len(inventory)} von {args.expected_total} Kursen")
        catalog = json.loads(Path(__file__).with_name("courses.json").read_text(encoding="utf-8"))
        result = reconcile(catalog, inventory)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
