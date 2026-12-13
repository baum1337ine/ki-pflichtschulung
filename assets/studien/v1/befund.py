"""Offline aus den veröffentlichten Rohantworten neu zählen. Kein Modell erforderlich."""
from collections import Counter
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path

from vergleich import MODELS, TASKS, cases, freeze
from gegenprobe import decode, plan

ROOT = Path(__file__).resolve().parent
ORIGINAL = "99e552cae16c3ce1fd7c9f59f15980e0ec7ddc4ad1f5b4625ebcfe9783bf9f34"
CONTROL = "83a1fc708aee29f76ce3ff975ef151d84a925de62d3bf0520f6d8fa4b73263da"
MODES = ("json", "umgekehrt", "frei")


def results(folder=ROOT):
    meta = json.loads((folder / "versionen.json").read_text(encoding="utf-8"))
    assert ORIGINAL == meta["testplan_sha256"] == freeze(folder)
    assert CONTROL == hashlib.sha256((folder / "kontrollplan.json").read_bytes()).hexdigest()
    plan(folder)
    questions = {item["id"]: item for item in cases()}
    assert len(questions) == 64
    for task in TASKS:
        pairs = Counter((q["paar"], q["soll"]) for k, q in questions.items() if k.startswith(task + "-"))
        assert pairs == Counter((i, a) for i in range(1, 9) for a in ("ja", "nein"))
    rows = {}
    for filename in ["antworten.jsonl", "gegenprobe.jsonl"]:
        for line in (folder / filename).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            mode = r.get("modus", "json")
            k = (mode, r["modell"], r["id"])
            assert (mode == "json") == (filename == "antworten.jsonl")
            assert k not in rows and decode(mode, r["rohantwort"]) == r["antwort"]
            rows[k] = r["antwort"]
    assert set(rows) == {(mode, m, q) for mode in MODES for m in MODELS for q in questions}
    stream = StringIO()
    writer = csv.writer(stream, delimiter=";", lineterminator="\n")
    writer.writerow(("Modus", "Modell", "Fall", "Paar", "Frage", "Soll", "Antwort", "Richtig", "Prüfweg"))
    counts = {}
    for mode in MODES:
        for m in MODELS:
            group = counts[mode, m] = Counter()
            for name, question in questions.items():
                expected = question["soll"]
                answer = rows[mode, m, name]
                valid = int(answer == expected)
                group[answer] += 1
                group["richtig"] += valid
                group[name.split("-")[0]] += valid
                group["soll-" + expected] += valid
                writer.writerow((mode, m, name, question["paar"], question["aufgabe"], expected,
                                 answer, valid, question["kontrolle"]))
    return counts, b"\xef\xbb\xbf" + stream.getvalue().encode("utf-8")


if __name__ == "__main__":
    import sys
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    counts, data = results(folder)
    for key, c in counts.items():
        print(*key, "· richtig /64", c["richtig"], "· Ja", c["ja"], "· Nein", c["nein"], "· ungültig", c["ungültig"])
    if (folder / "ergebnisse.csv").exists():
        assert (folder / "ergebnisse.csv").read_bytes() == data
