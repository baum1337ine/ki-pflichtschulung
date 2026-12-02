import unittest


def freie_plaetze(kapazitaet, status):
    return kapazitaet - len(status)


class KapazitaetsTest(unittest.TestCase):
    def test_storno_gibt_platz_frei(self):
        self.assertEqual(freie_plaetze(2, ["aktiv", "storniert"]), 1)

    def test_zwei_aktive_buchungen(self):
        self.assertEqual(freie_plaetze(2, ["aktiv", "aktiv"]), 0)

    def test_keine_buchungen(self):
        self.assertEqual(freie_plaetze(2, []), 2)
