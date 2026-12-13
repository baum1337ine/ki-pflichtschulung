"""Eine Git-Übung mit drei erfundenen Terminen. Nur im neuen Testordner arbeiten."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

TEST = '''from auswahl import sichtbar
from reihenfolge import ordnen

# Datum, Name, Preis in Euro
liste = [("2027-03-20", "Film", 6), ("2027-02-01", "Chor", 0),
         ("2027-03-03", "Lesung", 4)]
ergebnis = ordnen(sichtbar(liste))
namen = [eintrag[1] for eintrag in ergebnis]
print("Angezeigt werden " + ", ".join(namen))
print("Datumssortierung", "GRÜN" if ergebnis == sorted(ergebnis) else "ROT")
print("Gratis-Termin", "GRÜN" if "Chor" in namen else "ROT")
'''


def spielen():
    gitprogramm = shutil.which("git")
    if not gitprogramm:
        print("Git fehlt. Prüfe die Installation mit git --version.")
        return 1
    ort = Path(tempfile.mkdtemp(prefix="termine-"))
    umgebung = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    umgebung.update(HOME=str(ort), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                    GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")
    for rolle in ("AUTHOR", "COMMITTER"):
        umgebung["GIT_" + rolle + "_NAME"] = "Terminwerkstatt"
        umgebung["GIT_" + rolle + "_EMAIL"] = "demo@example.invalid"
        umgebung["GIT_" + rolle + "_DATE"] = "2026-01-01T12:00:00+00:00"

    def git(*args):
        return subprocess.run([gitprogramm, *args], cwd=ort, env=umgebung,
                              capture_output=True, check=True).stdout.decode().strip()

    def speichern(titel):
        git("add", "auswahl.py", "reihenfolge.py", "test.py")
        git("commit", "-qm", titel)
        return git("rev-parse", "HEAD")

    def pruefen(datum, gratis):
        ausgabe = subprocess.run([sys.executable, "-E", "-s", "-B", "-X", "utf8", "test.py"],
                                 cwd=ort, env=umgebung, capture_output=True, check=True).stdout.decode()
        print(ausgabe)
        if ausgabe.splitlines()[1:] != ["Datumssortierung " + datum, "Gratis-Termin " + gratis]:
            raise ValueError

    git("init", "--quiet", "--template=")
    if not (ort / ".git").is_dir() or git("remote"):
        raise ValueError
    auswahl, folge = ort / "auswahl.py", ort / "reihenfolge.py"
    (ort / "test.py").write_text(TEST, encoding="utf-8")
    auswahl.write_text("def sichtbar(liste):\n    return [t for t in liste if t[2] >= 0]\n")
    folge.write_text("def ordnen(liste):\n    return list(liste)\n")
    speichern("Terminkalender mit zwei Tests")
    print("Ausgangslage")
    pruefen("ROT", "GRÜN")

    auswahl.write_text("def sichtbar(liste):\n    return [t for t in liste if t[2] > 0]\n")
    a = speichern("A Preisauswahl anpassen")
    folge.write_text("def ordnen(liste):\n    return sorted(liste, key=lambda t: t[0])\n")
    b = speichern("B Termine nach Datum sortieren")
    print("Nach beiden Änderungen. t[0] ist das Datum, t[2] der Preis.")
    for nummer in (a, b):
        titel, *diff = git("show", "--format=%h %s", nummer).splitlines()
        print(titel)
        print("\n".join(z for z in diff if z.startswith(("- ", "+ "))))
    pruefen("GRÜN", "ROT")
    while True:
        wahl = input("Welchen Commit nimmst du zurück? A oder B? ").strip().upper()
        if wahl == "A":
            break
        print("Welcher Vergleich schließt einen Preis von null aus? Versuch es noch einmal.")
    print("\ngit revert --no-edit " + a[:7])
    git("revert", "--no-edit", a)
    pruefen("GRÜN", "GRÜN")
    if git("status", "--porcelain") or git("rev-list", "--count", "HEAD") != "4":
        raise ValueError
    print("Vier Commits, sauberer Arbeitsstand. Der neueste steht oben.")
    print(git("log", "--oneline"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(spielen())
    except (KeyboardInterrupt, EOFError):
        sys.exit("Abgebrochen. Starte für eine neue Runde das Skript erneut.")
    except (OSError, subprocess.CalledProcessError, ValueError):
        sys.exit("Probe gestoppt. Prüfe Git, Python 3 und den freien Platz im temporären Ordner.")
