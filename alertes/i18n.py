"""Textes fixes des notifications, par langue (« language » dans config.yaml).

Les logs et le code restent en français ; seul ce qui arrive sur le téléphone est traduit.
Les clés {name}, {zone}… sont remplacées à l'exécution.
"""
from __future__ import annotations

# Isolation bidi (FSI … PDI) : empêche un texte latin (nom de route, heure)
# d'être réordonné de travers au milieu d'une phrase arabe.
_FSI, _PDI = "\u2068", "\u2069"

TEXTS: dict[str, dict[str, object]] = {
    "fr": {
        "rtl": False,
        "title": "{name}, {label} près de {zone}",
        "test_title": "{name}, test des alertes dépannage",
        "test_message": "Bonjour {name} ! Ceci est une notification de test : tes alertes dépannage fonctionnent ✅",
        "road": "Route : {value}",
        "road_unknown": "non précisée",
        "direction": "Sens : {value}",
        "lane": "Voie : {value}",
        "lanes_restricted": "Voies touchées : {value}",
        "start": "Début : {time} (signalé depuis {age})",
        "stale": "⚠ Signalé depuis plus d'une heure : peut-être déjà dégagé",
        "end": "Fin estimée : {time} (dans {remaining})",
        "zone_distance": "À {km} km du centre de {zone}",
        "depot_distance": "À {km} km du dépôt de {depot} (à vol d'oiseau)",
        "camera": "Caméra : {camera} ({km} km)",
        "no_camera": "Pas de caméra proche",
        "no_camera_link": "Pas de caméra proche (page caméras de la région en lien)",
        "info": "Info : {value}",
        "source": "Source : {value}",
        "minutes": "{m} min",
        "hours": "{h} h {m:02d}",
        "btn_navigation": "Itinéraire",
        "btn_waze": "Waze",
        "btn_map": "Carte",
        "btn_camera": "Caméra",
        "subtypes": {
            "brokenDownVehicle": "véhicule en panne",
            "brokenDownHeavyLorry": "poids lourd en panne",
            "brokenDownBus": "bus en panne",
            "abandonedVehicle": "véhicule abandonné",
            "damagedVehicle": "véhicule endommagé",
            "vehicleStuck": "véhicule immobilisé",
            "vehicleOnFire": "véhicule en feu",
            "unlitVehicleOnTheRoad": "véhicule non éclairé sur la chaussée",
        },
        "record_types": {
            "VehicleObstruction": "véhicule arrêté sur la chaussée",
            "Accident": "accident",
        },
        "lanes": {
            "hardShoulder": "bande d'arrêt d'urgence",
            "emergencyLane": "bande d'arrêt d'urgence",
            "rightLane": "voie de droite",
            "leftLane": "voie de gauche",
            "middleLane": "voie du milieu",
            "centralLane": "voie centrale",
            "rightHandTurningLane": "voie de tourne-à-droite",
            "leftHandTurningLane": "voie de tourne-à-gauche",
            "busLane": "bande bus",
            "allLanesCompleteCarriageway": "toutes les voies",
            "lane1": "voie 1", "lane2": "voie 2", "lane3": "voie 3", "lane4": "voie 4",
            "entrySlipRoad": "bretelle d'entrée",
            "exitSlipRoad": "bretelle de sortie",
            "connectingCarriageway": "bretelle de liaison",
            "parallelCarriageway": "chaussée parallèle",
        },
        "bearings": ["vers le nord", "vers le nord-est", "vers l'est", "vers le sud-est",
                     "vers le sud", "vers le sud-ouest", "vers l'ouest", "vers le nord-ouest"],
        "bounds": {
            "northBound": "vers le nord", "southBound": "vers le sud",
            "eastBound": "vers l'est", "westBound": "vers l'ouest",
            "clockwise": "sens horaire", "anticlockwise": "sens antihoraire",
            "inboundTowardsTown": "vers le centre-ville", "outboundFromTown": "en sortant de la ville",
        },
        "alertc": {"positive": "sens positif (code ALERT-C)", "negative": "sens négatif (code ALERT-C)"},
    },
    "ar": {
        "rtl": True,
        "title": "{name}، {label} قرب {zone}",
        "test_title": "{name}، تجربة تنبيهات ",
        "test_message": "مرحبا {name} 👋 هذا إشعار تجريبي: نظام تنبيهات يعمل بشكل جيد ✅",
        "road": "الطريق: {value}",
        "road_unknown": "غير محدد",
        "direction": "الاتجاه: {value}",
        "lane": "المسار: {value}",
        "lanes_restricted": "عدد المسارات المتأثرة: {value}",
        "start": "البداية: {time} (منذ {age})",
        "stale": "⚠ تم الإبلاغ عنه منذ أكثر من ساعة: ربما تمت إزالته بالفعل",
        "end": "النهاية المتوقعة: {time} (بعد {remaining})",
        "zone_distance": "على بعد {km} كم من مركز {zone}",
        "depot_distance": "على بعد {km} كم من مستودع {depot} (خط مستقيم)",
        "camera": "الكاميرا: {camera} ({km} كم)",
        "no_camera": "لا توجد كاميرا قريبة",
        "no_camera_link": "لا توجد كاميرا قريبة (رابط صفحة كاميرات المنطقة)",
        "info": "معلومة: {value}",
        "source": "المصدر: {value}",
        "minutes": "{m} د",
        "hours": "{h} س {m:02d} د",
        "btn_navigation": "خرائط Google",
        "btn_waze": "Waze",
        "btn_map": "الخريطة",
        "btn_camera": "الكاميرا",
        "subtypes": {
            "brokenDownVehicle": "سيارة معطلة",
            "brokenDownHeavyLorry": "شاحنة ثقيلة معطلة",
            "brokenDownBus": "حافلة معطلة",
            "abandonedVehicle": "سيارة متروكة",
            "damagedVehicle": "سيارة متضررة",
            "vehicleStuck": "سيارة عالقة",
            "vehicleOnFire": "سيارة تحترق",
            "unlitVehicleOnTheRoad": "سيارة غير مضاءة على الطريق",
        },
        "record_types": {
            "VehicleObstruction": "سيارة متوقفة على الطريق",
            "Accident": "حادث",
        },
        "lanes": {
            "hardShoulder": "ممر الطوارئ",
            "emergencyLane": "ممر الطوارئ",
            "rightLane": "المسار الأيمن",
            "leftLane": "المسار الأيسر",
            "middleLane": "المسار الأوسط",
            "centralLane": "المسار المركزي",
            "rightHandTurningLane": "مسار الانعطاف يمينًا",
            "leftHandTurningLane": "مسار الانعطاف يسارًا",
            "busLane": "مسار الحافلات",
            "allLanesCompleteCarriageway": "جميع المسارات",
            "lane1": "المسار 1", "lane2": "المسار 2", "lane3": "المسار 3", "lane4": "المسار 4",
            "entrySlipRoad": "مدخل الطريق السريع",
            "exitSlipRoad": "مخرج الطريق السريع",
            "connectingCarriageway": "طريق رابط",
            "parallelCarriageway": "طريق موازٍ",
        },
        "bearings": ["نحو الشمال", "نحو الشمال الشرقي", "نحو الشرق", "نحو الجنوب الشرقي",
                     "نحو الجنوب", "نحو الجنوب الغربي", "نحو الغرب", "نحو الشمال الغربي"],
        "bounds": {
            "northBound": "نحو الشمال", "southBound": "نحو الجنوب",
            "eastBound": "نحو الشرق", "westBound": "نحو الغرب",
            "clockwise": "باتجاه عقارب الساعة", "anticlockwise": "عكس اتجاه عقارب الساعة",
            "inboundTowardsTown": "نحو وسط المدينة", "outboundFromTown": "خارج المدينة",
        },
        "alertc": {"positive": "الاتجاه الموجب (رمز ALERT-C)", "negative": "الاتجاه السالب (رمز ALERT-C)"},
    },
}

KNOWN_LANES = set(TEXTS["fr"]["lanes"])


class Translator:
    def __init__(self, lang: str = "fr", name: str = ""):
        if lang not in TEXTS:
            raise ValueError(f"langue non supportée : {lang!r} (disponibles : {', '.join(TEXTS)})")
        self.lang = lang
        self.texts = TEXTS[lang]
        self.name = name

    def isolate(self, value: str) -> str:
        """Isole un texte latin dans une phrase arabe (sans effet en français)."""
        return f"{_FSI}{value}{_PDI}" if self.texts["rtl"] and value else value

    def __call__(self, key: str, **kwargs) -> str:
        kwargs.setdefault("name", self.name)
        return str(self.texts[key]).format(**kwargs)

    def table(self, key: str) -> dict | list:
        return self.texts[key]
