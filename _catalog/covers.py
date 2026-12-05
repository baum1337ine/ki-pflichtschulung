"""Import publicly verified Udemy cover images into the website catalog."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "_catalog"
INDEX = CATALOG / "course-covers.json"
COVER_DIR = ROOT / "assets" / "kurscover"
CDN = "img-c.udemycdn.com"
LARGE = (750, 422)
SMALL = (360, 203)


def source_course_id(source):
    value = urlsplit(source)
    match = re.fullmatch(r"/course/(?:750x422|480x270)/([1-9][0-9]*)_[a-z0-9_]+\.jpg", value.path)
    if value.scheme != "https" or value.netloc != CDN or value.query or value.fragment or not match:
        raise ValueError(f"Erwartet wird ein öffentlich bestätigtes Udemy-Kurscover: {source}")
    return int(match[1])


def download(source):
    with urlopen(Request(source, headers={"User-Agent": "KI-Pflichtschulung-Kurskatalog/1.0"}), timeout=20) as response:
        if response.geturl() != source or response.headers.get_content_type() != "image/jpeg":
            raise ValueError(f"Unerwartete Antwort für {source}")
        data = response.read(2_000_001)
    if not data.startswith(b"\xff\xd8\xff") or len(data) > 2_000_000:
        raise ValueError(f"Kurscover ist kein geeignetes JPEG: {source}")
    return data


def import_cover(source, course, staging):
    slug = course["slug"]
    filename = slug + ".jpg"
    small = slug + "-360.jpg"
    try:
        data = download(source)
    except HTTPError as error:
        if error.code not in (403, 404) or "/750x422/" not in source:
            raise
        source = source.replace("/750x422/", "/480x270/")
        data = download(source)
    large = (480, 270) if "/480x270/" in source else LARGE
    original = staging / (slug + ".original.jpg")
    original.write_bytes(data)
    for (width, height), target in ((large, filename), (SMALL, small)):
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "78", "-z", str(height), str(width),
                        str(original), "--out", str(staging / target)], check=True, stdout=subprocess.DEVNULL)
    return slug, {"source": source, "file": filename, "width": large[0], "height": large[1], "small": small,
                  "smallWidth": SMALL[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="+", help="Öffentlich bestätigte Udemy-CDN-Adressen der Originalcover")
    args = parser.parse_args()
    courses = {row["id"]: row for row in json.loads((CATALOG / "courses.json").read_text())}
    sources = {source_course_id(source): source for source in args.source}
    if len(args.source) != len(sources) or not sources.keys() <= courses.keys():
        parser.error("Mindestens eine Kurs-ID ist doppelt oder fehlt im Website-Katalog.")
    covers = json.loads(INDEX.read_text()) if INDEX.exists() else {}
    COVER_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    with TemporaryDirectory(dir=COVER_DIR) as temporary:
        staging = Path(temporary)
        with ThreadPoolExecutor(max_workers=5) as pool:
            jobs = {number: pool.submit(import_cover, source, courses[number], staging) for number, source in sources.items()}
            files = []
            for number, job in jobs.items():
                try:
                    files.append(job.result())
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    failed.append(f"{number} · {error}")
        for slug, record in files:
            for name in (record["file"], record["small"]):
                (staging / name).replace(COVER_DIR / name)
            covers[slug] = record
        index = staging / INDEX.name
        index.write_text(json.dumps(covers, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        index.replace(INDEX)
    print(f"{len(files)} Kurscover importiert. {len(covers)} Covers im Website-Katalog.")
    if failed:
        parser.exit(1, "Offene Kurscover\n" + "\n".join(failed) + "\n")


if __name__ == "__main__":
    main()
