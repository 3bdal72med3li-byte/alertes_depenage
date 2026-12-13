# Alertes dépannage : véhicules en panne autour de Louvain et Wavre

Ce script lit les flux officiels ouverts de trafic belges toutes les 5 minutes, sur GitHub Actions et sans serveur. Dès qu'un **véhicule en panne ou arrêté sur la chaussée** est signalé dans une de tes zones, il t'envoie une notification sur ton téléphone via [ntfy](https://ntfy.sh).

## Principe

```
GitHub Actions (cron 5 min)
   └─ check.py
        ├─ télécharge le flux DATEX II du Verkeerscentrum Vlaanderen (et, plus tard, celui de la Wallonie)
        ├─ garde les incidents de type « véhicule en panne / arrêté »
        ├─ convertit leur position en GPS et garde ceux dans un rayon autour de Louvain ou Wavre
        ├─ ignore ceux déjà notifiés (state.json)
        ├─ ajoute : nom de la route, sens, voie, heure, fraîcheur, caméra, liens Google Maps
        └─ envoie la notification (ntfy) puis le workflow sauvegarde state.json dans le dépôt
```

## Sources de données (vérifiées le 13/12/2026)

| Région | Flux | Accès | Licence |
|---|---|---|---|
| Flandre | `https://www.verkeerscentrum.be/uitwisseling/datex2v3full` (dataset transportdata.be « DATEX2 feed Verkeerscentrum Vlaanderen (full version) ») | **Libre**, sans clé ni compte | CC BY 4.0 (mention de la source obligatoire, incluse dans chaque alerte) |
| Wallonie | « Evénements routiers en Wallonie » (SPW), serveur `https://ws.sofico-trademex.be` | **Sur demande** : identifiant + mot de passe | Contrat avec le SPW |

Particularités du flux flamand :
- Format : XML DATEX II version 3, mis à jour chaque minute, environ 800 Ko.
- **Les coordonnées sont en Lambert 72 belge (EPSG:31370)**, pas en GPS. Les balises `<latitude>`/`<longitude>` contiennent en réalité des mètres (latitude = Y, longitude = X). Le script les convertit lui-même (précision inférieure au mètre, vérifiée avec la bibliothèque de référence pyproj).
- Le flux ne contient **pas le nom de la route**, seulement des codes ALERT-C. Le nom est donc retrouvé via OpenStreetMap (Nominatim, gratuit, 1 requête par alerte).
- Le sens est donné soit par la géométrie (« vers l'est »), soit par le code ALERT-C (« sens positif/négatif »), qui est moins parlant.

### Obtenir l'accès au flux wallon (à faire de ton côté)

1. Envoie un mail à **mobilite.infrastructures@spw.wallonie.be** (contact du dataset : Caroline Pourtois, Direction de l'Exploitation des Réseaux routiers, +32 81 21 95 08).
2. Objet : « Demande d'accès au flux Evénements routiers en Wallonie (transportdata.be) ». Explique ton usage : un dépanneur qui reçoit des alertes de véhicules en panne autour de Wavre.
3. Tu recevras une URL de flux, un identifiant et un mot de passe, peut-être avec un contrat à signer.
4. Ajoute-les comme secrets GitHub : `WALLONIE_FEED_URL`, `WALLONIE_USERNAME`, `WALLONIE_PASSWORD`.
5. Dans `config.yaml`, mets `sources.wallonie.enabled: true`.

> ⚠️ Le connecteur wallon suppose un flux DATEX II accessible en authentification HTTP Basic, ce qui est l'usage courant chez Sofico. Ce point n'a pas pu être vérifié sans identifiants. À tester avec `python check.py --dry-run` dès réception.

## Types d'incidents retenus

Configurables dans `config.yaml` (`incident_types`). Retenus par défaut : type DATEX II `VehicleObstruction` avec les sous-types suivants.

| Sous-type DATEX II | Libellé dans l'alerte |
|---|---|
| `brokenDownVehicle` | Véhicule en panne |
| `brokenDownHeavyLorry` | Poids lourd en panne |
| `brokenDownBus` | Bus en panne |
| `abandonedVehicle` | Véhicule abandonné |
| `damagedVehicle` | Véhicule endommagé |
| `vehicleStuck` | Véhicule immobilisé |
| `vehicleOnFire` | Véhicule en feu |
| `unlitVehicleOnTheRoad` | Véhicule non éclairé sur la chaussée |

Exclus volontairement :
- `slowMovingMaintenanceVehicle` (véhicule d'entretien lent), un cas fréquent dans le flux qui n'est pas une panne.
- `AbnormalTraffic`, qui signale des **files** et non des véhicules en panne.

Pour recevoir aussi les accidents, décommente `Accident: []` (une liste vide veut dire « tous les sous-types »).

## Contenu d'une alerte

Les messages sont **en arabe et personnalisés pour Hanane** (voir « Personnalisation »).

- **Titre** : « حنان، سيارة معطلة قرب لوفان » (« Hanane, véhicule en panne près de Louvain »).
- **Texte** : route, sens, voie concernée (ممر الطوارئ = bande d'arrêt d'urgence…), heure de début et **depuis combien de temps** l'incident est signalé (avertissement après 1 h), fin estimée, distance au dépôt le plus proche, distance au centre de la zone (le dépôt), caméra, source.
- **Boutons** : *خرائط Google* (itinéraire), *Waze* (itinéraire), *الكاميرا* (caméra) ou *الخريطة* (carte). Toucher la notification ouvre la carte.
- **Priorité** : haute ; **urgente** pour un poids lourd, un bus ou un véhicule en feu (configurable).

Exemple généré à partir d'un incident réel du flux du 13/12/2026 (zone et dépôt de test autour d'Herentals ; l'incident réel était un véhicule d'entretien, montré ici comme une panne) :

```
حنان، سيارة معطلة قرب هيرنتالس
الطريق: E313 – Koning Boudewijnsnelweg
الاتجاه: الاتجاه السالب (رمز ALERT-C)
البداية: 20:01 (منذ 4 س 54 د)
⚠ تم الإبلاغ عنه منذ أكثر من ساعة: ربما تمت إزالته بالفعل
على بعد 7.0 كم من مستودع هيرنتالس (خط مستقيم)
على بعد 0.1 كم من مركز هيرنتالس
لا توجد كاميرا قريبة (رابط صفحة كاميرات المنطقة)
المصدر: Verkeerscentrum Vlaanderen (CC BY 4.0)
```

Traduction : Route E313 – Sens négatif – Début 20:01 (depuis 4 h 54) – ⚠ signalé depuis plus d'une heure, peut-être déjà dégagé – à 7 km du dépôt d'Herentals – à 0,1 km du centre – pas de caméra proche – source.

## Personnalisation

Tout se règle dans `config.yaml` :

| Clé | Effet | Valeur actuelle |
|---|---|---|
| `language` | Langue des messages reçus : `ar` (arabe) ou `fr`. Le code et les logs restent en français. | `ar` |
| `recipient.name` | Prénom affiché dans chaque titre et dans le message de test | `حنان` (Hanane) |
| `zones[].label` | Nom de la zone affiché dans les messages | `لوفان` (Louvain), `وافر` (Wavre) |
| `depots` | Dépôts de dépannage : chaque alerte indique la distance à vol d'oiseau jusqu'au **plus proche** | Louvain (takeldienst4u, Naamsesteenweg 232, 3001 Heverlee) et Wavre (Chaussée de Wavre 503, 1390 Grez-Doiceau) |
| `max_age_minutes` | Ignore les incidents signalés depuis plus de N minutes (évite une rafale d'alertes au premier lancement) | `120` |
| `ntfy.priority_by_subtype` | Priorité par type de véhicule | `urgent` pour poids lourd / bus / feu |

Tous les textes fixes sont dans [`alertes/i18n.py`](alertes/i18n.py), un dictionnaire par langue. Pour corriger une formulation arabe, il suffit de modifier la phrase correspondante. Pour ajouter une langue, il faut ajouter un dictionnaire avec les mêmes clés (un test vérifie que les langues ont toutes les mêmes clés). Les textes latins insérés dans une phrase arabe (nom de route, heure) sont « isolés » (caractères Unicode FSI/PDI) pour que le téléphone ne les mélange pas avec le sens de lecture de droite à gauche.

### Limites à connaître

- Les flux officiels **ne contiennent aucune photo** de l'incident.
- **Caméras en Flandre** : les conditions du Verkeerscentrum *interdisent* de copier, télécharger ou rediffuser les images via des applis ou d'autres canaux. L'alerte ne contient donc qu'un **lien** vers https://www.verkeerscentrum.be/camerabeelden, jamais l'image.
- **Caméras en Wallonie** (Trafiroutes, par exemple A4 Wavre Nord ou Bierges) : aucune coordonnée publiée et pas de conditions de réutilisation claires, donc lien seulement par défaut.
- Aucune source ne publie la position des caméras. Si tu veux la « caméra la plus proche » (dans un rayon de 2 km), ajoute tes caméras à la main dans `cameras.yaml` (nom, coordonnées, lien). Sinon l'alerte indique « Pas de caméra proche » et met en lien la page caméras de la région.
- Les incidents apparaissent dans le flux avec un léger retard. De plus, GitHub peut retarder un cron de 5 à 15 minutes aux heures chargées.

## Mise en route (à faire de ton côté)

### 1. Créer le canal ntfy et installer l'appli

1. Installe l'appli **ntfy** sur ton téléphone ([Android / Google Play ou F-Droid](https://ntfy.sh), [iPhone / App Store](https://apps.apple.com/app/ntfy/id1625396347)).
2. Choisis un nom de canal **long et impossible à deviner**, car c'est lui qui protège tes alertes. Par exemple, génère-le avec :
   `python3 -c "import secrets; print('depannage-' + secrets.token_hex(16))"`
3. Dans l'appli : **+** → *S'abonner à un sujet* → colle ce nom (serveur `ntfy.sh`).
4. Android : dans les réglages de l'abonnement, autorise les notifications prioritaires pour qu'elles sonnent même en mode silencieux.

### 2. Créer le dépôt GitHub

1. Crée un compte sur https://github.com si besoin, et **active la double authentification** (Settings → Password and authentication).
2. Crée un nouveau dépôt **public** (les minutes Actions y sont illimitées, voir la section Sécurité) et pousse ce dossier :
   ```bash
   cd /home/aal/alertes-depannage
   git init -b main && git add . && git commit -m "Alertes dépannage"
   git remote add origin https://github.com/TON_COMPTE/alertes-depannage.git
   git push -u origin main
   ```

### 3. Ajouter le secret NTFY_TOPIC

Dépôt GitHub → **Settings → Secrets and variables → Actions → New repository secret** :
- Name : `NTFY_TOPIC`
- Secret : le nom de canal choisi à l'étape 1.

### 4. Tester

Dépôt GitHub → onglet **Actions** → *Alertes dépannage* → **Run workflow** → coche *Envoyer seulement une notification de test* → **Run**. Le téléphone doit sonner en moins d'une minute avec « مرحبا حنان 👋 … » (« Bonjour Hanane »).

Ensuite, le cron tourne tout seul toutes les 5 minutes.

## Modifier les zones

Dans `config.yaml`, section `zones` :

```yaml
zones:
  - name: Louvain
    label: لوفان
    lat: 50.860776     # dépôt takeldienst4u, Heverlee
    lon: 4.695588
    radius_km: 10
```

Les zones sont centrées sur les dépôts : une alerte est envoyée pour tout incident à moins de 10 km d'un dépôt. Tu peux changer le centre, le rayon, ou ajouter une zone. Si un incident est dans plusieurs zones, une seule alerte est envoyée, pour la zone la plus proche.

## Tester en local

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest -v                     # tests unitaires
.venv/bin/python check.py --dry-run                 # lit le vrai flux, affiche les alertes sans rien envoyer ni sauvegarder
NTFY_TOPIC=ton-canal .venv/bin/python check.py --test   # notification de test (ou TEST_NOTIFICATION=1)
.venv/bin/python check.py --dry-run --source-file verkeerscentrum=flux.xml   # rejoue un flux sauvegardé (curl -o flux.xml <url>)
```

## Déduplication

`state.json` mémorise, par source, les identifiants des incidents déjà notifiés :
- un incident déjà présent n'est jamais renvoyé ;
- un identifiant qui disparaît du flux est oublié ;
- si un flux est indisponible, la mémoire de cette source est conservée (pas de doublons au retour du flux) ;
- si l'envoi échoue, l'incident n'est pas mémorisé et sera retenté au passage suivant ;
- un incident trop ancien (`max_age_minutes`) est mémorisé sans alerte, pour ne pas être réexaminé.

Le workflow ne fait un commit que si `state.json` a changé.

## Passer à Telegram plus tard

L'envoi passe uniquement par l'interface `Notifier` (`alertes/notifiers/base.py`), avec une méthode `send(title, message, map_url, camera_url, priority, image_url, buttons)` (les `buttons` sont des boutons-liens dont le libellé est déjà traduit, utilisables tels quels comme boutons Telegram). Seule `NtfyNotifier` est implémentée. Pour ajouter Telegram :

1. Sur Telegram, parle à **@BotFather** → `/newbot` → récupère le **jeton du bot**. Envoie un message à ton bot, puis récupère ton **chat_id** via `https://api.telegram.org/bot<JETON>/getUpdates`.
2. Ajoute les secrets GitHub `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID`, et passe-les en `env:` dans `.github/workflows/check.yml`.
3. Crée `alertes/notifiers/telegram.py` avec une classe `TelegramNotifier(Notifier)` dont `send()` appelle `https://api.telegram.org/bot<jeton>/sendMessage` (texte + liens) ou `sendPhoto` si `image_url` est fourni.
4. Dans `alertes/notifiers/__init__.py`, à l'emplacement marqué, ajoute `if kind == "telegram": return TelegramNotifier(...)`.
5. Dans `config.yaml`, remplace `notifier: ntfy` par `notifier: telegram`.

## Sécurité

- **Dépôt public ou privé ?** Un dépôt privé n'a que 2000 minutes Actions gratuites par mois, alors qu'un cron toutes les 5 minutes en consomme environ 8600. Le dépôt est donc **public**. Ce qui reste caché : les secrets (`NTFY_TOPIC`, identifiants wallons), qui ne sont jamais visibles, même dans un dépôt public. Ce qui devient visible : le code, `config.yaml` (tes zones) et `state.json` (des identifiants d'incidents publics). Si tu préfères un dépôt **privé**, passe le cron à `*/30 * * * *` pour rester dans le gratuit.
- **Double authentification** activée sur le compte GitHub.
- **Aucun secret dans le code ni dans les logs** : le nom du canal ntfy est lu dans `NTFY_TOPIC`, et le script ne logge jamais l'URL ntfy.
- **En cas de fuite** : change simplement le nom du canal ntfy (nouveau secret + nouvel abonnement dans l'appli). Pour Telegram, révoque le jeton via @BotFather (`/revoke`).
- Dans un dépôt public, GitHub désactive les crons après 60 jours sans activité sur le dépôt. Si les alertes s'arrêtent, réactive le workflow dans l'onglet Actions.

## Structure

```
config.yaml            zones, types d'incidents, sources, canal de notification
cameras.yaml           caméras à ajouter à la main (optionnel)
state.json             mémoire des incidents notifiés (mis à jour par le workflow)
check.py               point d'entrée
alertes/
  datex.py             lecture DATEX II v2/v3 + conversion des positions
  geo.py               Haversine, Lambert 72 -> GPS, cap
  filters.py           filtre par type, activité et zone
  state.py             déduplication
  enrich.py            nom de route (Nominatim), caméra proche, liens Google Maps
  message.py           titre et texte des alertes
  i18n.py              textes fixes en arabe et en français
  sources.py           téléchargement des flux
  notifiers/           interface Notifier + NtfyNotifier
tests/                 tests unitaires (python -m unittest)
.github/workflows/     check.yml (cron 5 min) et tests.yml
```
