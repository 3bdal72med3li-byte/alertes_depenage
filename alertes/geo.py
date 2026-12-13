"""Calculs géographiques : distance Haversine, conversion Lambert 72 -> WGS84, cap."""
import math

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def lambert72_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convertit des coordonnées Belge Lambert 72 (EPSG:31370, mètres) en (lat, lon) WGS84.

    Lambert conique conforme inverse sur l'ellipsoïde de Hayford, puis
    transformation de Helmert BD72 -> WGS84 (EPSG:15929). Précision < 1 m.
    """
    a = 6378388.0
    f = 1 / 297.0
    e2 = 2 * f - f * f
    e = math.sqrt(e2)
    lat1 = math.radians(49 + 50 / 60 + 0.00204 / 3600)
    lat2 = math.radians(51 + 10 / 60 + 0.00204 / 3600)
    lat0 = math.radians(90)
    lon0 = math.radians(4 + 22 / 60 + 2.952 / 3600)
    x0, y0 = 150000.013, 5400088.438

    def m(p):
        return math.cos(p) / math.sqrt(1 - e2 * math.sin(p) ** 2)

    def t(p):
        return math.tan(math.pi / 4 - p / 2) / ((1 - e * math.sin(p)) / (1 + e * math.sin(p))) ** (e / 2)

    n = (math.log(m(lat1)) - math.log(m(lat2))) / (math.log(t(lat1)) - math.log(t(lat2)))
    big_f = m(lat1) / (n * t(lat1) ** n)
    r0 = a * big_f * t(lat0) ** n

    dx = x - x0
    dy = r0 - (y - y0)
    r = math.copysign(math.hypot(dx, dy), n)
    theta = math.atan2(dx, dy)
    tt = (r / (a * big_f)) ** (1 / n)
    lon = theta / n + lon0
    lat = math.pi / 2 - 2 * math.atan(tt)
    for _ in range(10):
        lat = math.pi / 2 - 2 * math.atan(tt * ((1 - e * math.sin(lat)) / (1 + e * math.sin(lat))) ** (e / 2))

    # Géodésique (Hayford) -> cartésien
    nn = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    cx = nn * math.cos(lat) * math.cos(lon)
    cy = nn * math.cos(lat) * math.sin(lon)
    cz = nn * (1 - e2) * math.sin(lat)

    # Helmert BD72 -> WGS84 (convention « position vector »)
    tx, ty, tz = -106.8686, 52.2978, -103.7239
    rx, ry, rz = (math.radians(v / 3600) for v in (0.3366, -0.457, 1.8422))
    s = 1 - 1.2747e-6
    wx = tx + s * (cx - rz * cy + ry * cz)
    wy = ty + s * (rz * cx + cy - rx * cz)
    wz = tz + s * (-ry * cx + rx * cy + cz)

    # Cartésien -> géodésique (WGS84)
    a2 = 6378137.0
    f2 = 1 / 298.257223563
    e22 = 2 * f2 - f2 * f2
    lon_w = math.atan2(wy, wx)
    p = math.hypot(wx, wy)
    lat_w = math.atan2(wz, p * (1 - e22))
    for _ in range(10):
        n2 = a2 / math.sqrt(1 - e22 * math.sin(lat_w) ** 2)
        lat_w = math.atan2(wz + e22 * n2 * math.sin(lat_w), p)
    return math.degrees(lat_w), math.degrees(lon_w)


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360

