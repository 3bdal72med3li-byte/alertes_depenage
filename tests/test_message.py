import unittest
from datetime import datetime, timezone
from pathlib import Path

from alertes.datex import parse_datex
from alertes.i18n import TEXTS, Translator
from alertes.message import build_message, build_title

FIXTURE = Path(__file__).parent / "fixtures" / "sample_v3.xml"
NOW = datetime(2026, 12, 13, 9, 0, tzinfo=timezone.utc)  # 10:00 heure belge


class TestMessage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.incidents = {i.record_id: i for i in parse_datex(FIXTURE.read_bytes(), "verkeerscentrum")}

    def _message(self, tr, **kwargs):
        return build_message(self.incidents["1-M-VOB"], "لوفان", 0.5, "E40", "لا توجد كاميرا قريبة",
                             "Verkeerscentrum Vlaanderen (CC BY 4.0)", tr, now=NOW, **kwargs)

    def test_arabic_title_is_personalised(self):
        tr = Translator("ar", "حنان")
        self.assertEqual(build_title(self.incidents["1-M-VOB"], "لوفان", tr), "حنان، سيارة معطلة قرب لوفان")

    def test_arabic_message_translates_codes(self):
        msg = self._message(Translator("ar", "حنان"))
        self.assertIn("المسار: ممر الطوارئ", msg)
        self.assertIn("الاتجاه: الاتجاه السالب", msg)
        self.assertIn("منذ 20 د", msg)
        self.assertIn("\u2068E40\u2069", msg)  # texte latin isolé (bidi)
        self.assertNotIn("km du centre", msg)

    def test_depot_distance_only_when_configured(self):
        tr = Translator("fr", "Hanane")
        self.assertNotIn("dépôt", self._message(tr))
        self.assertIn("À 3.2 km du dépôt de Wavre", self._message(tr, nearest_depot=("Wavre", 3.2)))

    def test_languages_have_same_keys(self):
        self.assertEqual(set(TEXTS["fr"]), set(TEXTS["ar"]))
        for key in ("subtypes", "lanes", "bounds", "alertc"):
            self.assertEqual(set(TEXTS["fr"][key]), set(TEXTS["ar"][key]), key)

    def test_unknown_language_rejected(self):
        with self.assertRaises(ValueError):
            Translator("xx")


if __name__ == "__main__":
    unittest.main()
