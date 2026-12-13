import unittest
from datetime import datetime, timezone
from pathlib import Path

from alertes.datex import parse_datex
from alertes.filters import Zone, is_active, matches_type, nearest_depot, nearest_zone

FIXTURE = Path(__file__).parent / "fixtures" / "sample_v3.xml"
TYPES = {"VehicleObstruction": ["brokenDownVehicle", "brokenDownHeavyLorry"]}
ZONES = [Zone("Louvain", 50.8798, 4.7005, 10), Zone("Wavre", 50.7172, 4.6144, 10)]
NOW = datetime(2026, 12, 13, 9, 0, tzinfo=timezone.utc)  # 10:00 heure belge


class TestFilters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.incidents = {i.record_id: i for i in parse_datex(FIXTURE.read_bytes(), "verkeerscentrum")}

    def test_parse_breakdown_fields(self):
        inc = self.incidents["1-M-VOB"]
        self.assertEqual(inc.record_type, "VehicleObstruction")
        self.assertIn("brokenDownVehicle", inc.subtypes)
        self.assertAlmostEqual(inc.lat, 50.8759, places=3)
        self.assertAlmostEqual(inc.lon, 4.6955, places=3)
        self.assertEqual(inc.lanes, ["hardShoulder"])
        self.assertEqual(inc.direction, "alertc:negative")

    def test_type_filter(self):
        self.assertTrue(matches_type(self.incidents["1-M-VOB"], TYPES))
        self.assertFalse(matches_type(self.incidents["2-M-VOB"], TYPES))  # véhicule d'entretien
        self.assertFalse(matches_type(self.incidents["4-M-RRW"], TYPES))  # travaux

    def test_empty_subtype_list_accepts_all(self):
        self.assertTrue(matches_type(self.incidents["2-M-VOB"], {"VehicleObstruction": []}))

    def test_zone_filter(self):
        zone, dist = nearest_zone(self.incidents["1-M-VOB"], ZONES)
        self.assertEqual(zone.name, "Louvain")
        self.assertLess(dist, 1)
        self.assertIsNone(nearest_zone(self.incidents["3-M-VOB"], ZONES))  # Herentals

    def test_linestring_position_and_direction(self):
        inc = self.incidents["4-M-RRW"]
        self.assertAlmostEqual(inc.lat, 50.8759, places=3)
        self.assertEqual(inc.direction, "bearing:2")  # est

    def test_nearest_depot(self):
        depots = [{"name": "Louvain", "lat": 50.860776, "lon": 4.695588},
                  {"name": "Wavre", "label": "وافر", "lat": 50.730997, "lon": 4.646078}]
        label, km = nearest_depot(50.7172, 4.6144, depots)  # centre de Wavre
        self.assertEqual(label, "وافر")
        self.assertAlmostEqual(km, 2.7, delta=0.1)
        self.assertIsNone(nearest_depot(50.0, 4.0, []))

    def test_is_active(self):
        self.assertTrue(is_active(self.incidents["1-M-VOB"], NOW))
        later = datetime(2026, 12, 13, 11, 0, tzinfo=timezone.utc)  # après la fin prévue
        self.assertFalse(is_active(self.incidents["1-M-VOB"], later))


if __name__ == "__main__":
    unittest.main()
