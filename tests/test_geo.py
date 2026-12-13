import unittest

from alertes.geo import haversine_km, lambert72_to_wgs84


class TestGeo(unittest.TestCase):
    def test_haversine_leuven_wavre(self):
        # Louvain -> Wavre : ~19 km à vol d'oiseau
        self.assertAlmostEqual(haversine_km(50.8798, 4.7005, 50.7172, 4.6144), 19.0, delta=0.5)

    def test_haversine_zero(self):
        self.assertEqual(haversine_km(50.0, 4.0, 50.0, 4.0), 0.0)

    def test_lambert72_reference_points(self):
        # Valeurs de référence calculées avec pyproj (EPSG:31370 -> EPSG:4326)
        lat, lon = lambert72_to_wgs84(173000, 174000)
        self.assertAlmostEqual(lat, 50.875912, places=5)
        self.assertAlmostEqual(lon, 4.695541, places=5)
        lat, lon = lambert72_to_wgs84(184455.86, 204516.1)
        self.assertAlmostEqual(lat, 51.149650, places=5)
        self.assertAlmostEqual(lon, 4.861184, places=5)


if __name__ == "__main__":
    unittest.main()
