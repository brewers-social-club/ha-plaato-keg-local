# PLAATO Keg Local pour Home Assistant

[![Version](https://img.shields.io/github/v/release/brewers-social-club/ha-plaato-keg-local)](https://github.com/brewers-social-club/ha-plaato-keg-local/releases)
[![Guide de la carte](https://img.shields.io/badge/Carte-Lovelace-ffb448)](CARTE.md)

Le PLAATO Keg transmet les pesées directement à Home Assistant sur ton réseau local. La carte montre le poids total, le poids du liquide, le volume restant et le **débit de remplissage en L/min**. Tu peux régler une alerte sonore en litres directement sur la carte. Une même installation peut suivre plusieurs balances.

Le micrologiciel d’origine reste installé. Le récepteur TCP et la carte sont inclus. Aucune clé de l’ancien service, aucun serveur intermédiaire et aucun courtier MQTT ne sont nécessaires.

> **Version communautaire 0.2.0 de [Brewers Social Club](https://github.com/brewers-social-club).** Les tests logiciels incluent une capture du micrologiciel 2.0.10a. La précision et la fréquence de transmission sur ta balance restent à vérifier avec des masses connues.

## Mettre à jour depuis la version 0.1.0

Installe la **[version 0.2.0](https://github.com/brewers-social-club/ha-plaato-keg-local/releases/tag/0.2.0)** via le Marketplace ou HACS, puis redémarre Home Assistant. Recharge complètement le tableau de bord ou ferme et rouvre l’application. La carte existante se met à jour sans modifier son YAML. Si tu as ajouté manuellement une ressource JavaScript en `?v=0.1.0`, retire ce doublon pour laisser le composant charger la nouvelle carte.

Le jeton, le Wi-Fi, le zéro, la tare et l’étalonnage sont conservés. Une fois la balance reconnectée, passe directement au [réglage de l’alerte](#surveiller-le-remplissage).

## Installer le composant

[![Ajouter le dépôt PLAATO Keg Local dans Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=brewers-social-club&repository=ha-plaato-keg-local&category=integration)

1. [Ouvre le dépôt dans le Marketplace ou HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=brewers-social-club&repository=ha-plaato-keg-local&category=integration), puis installe **PLAATO Keg Local**. Connecte ton compte GitHub si l’interface le demande.
2. Redémarre Home Assistant si l’interface le propose. Recharge ensuite la page ou ferme complètement l’application puis rouvre-la.
3. [Lance la configuration de la balance](https://my.home-assistant.io/redirect/config_flow_start/?domain=plaato_keg_local).

Si le premier bouton ne fonctionne pas, utilise **Paramètres → Marketplace → Ajouter depuis un lien** ou, dans HACS, **⋮ → Dépôts personnalisés → Intégration**. Colle l’adresse suivante.

```text
https://github.com/brewers-social-club/ha-plaato-keg-local
```

<details>
<summary>Installation manuelle sans Marketplace ni HACS</summary>

[Télécharge le code de la version 0.2.0](https://github.com/brewers-social-club/ha-plaato-keg-local/archive/refs/tags/0.2.0.zip) et décompresse-le. Copie uniquement le dossier `custom_components/plaato_keg_local` et tout son contenu dans le dossier `custom_components` de la configuration de Home Assistant, à côté de `configuration.yaml`. Crée `custom_components` si nécessaire. Le chemin attendu est `/config/custom_components/plaato_keg_local/manifest.json`. Garde tes autres intégrations. Redémarre Home Assistant.

</details>

## Configurer une balance

[![Configurer une balance](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=plaato_keg_local)

1. Dans **Paramètres → Appareils et services → Ajouter une intégration**, recherche **PLAATO Keg Local**. Sélectionne ce nom complet.
2. Pour la première balance, garde le nom **PLAATO Keg 1** afin de réutiliser les exemples. Règle la capacité et la masse volumique. Le port TCP proposé est **1234**. Un autre port libre convient.
3. Copie le jeton affiché et note l’adresse et le port, puis **valide le dernier écran avant de quitter Home Assistant**. Le serveur démarre alors. Le menu **⋮ → Reconfigurer** de l’entrée permet de retrouver ces valeurs.
4. Pour ajouter une autre balance, crée une deuxième entrée avec un nom distinct. Le port peut être identique. Un nouveau jeton est généré pour chaque appareil.

## Appairage Wi-Fi

**Si le Wi-Fi PLAATO-XXXXX apparaît déjà, commence à l’étape 2.** Cette manipulation remplace la configuration de connexion de la balance. Si tu l’utilises avec un autre serveur local, note ses paramètres avant de changer de destination. L’appareil se connecte à une seule destination à la fois.

1. Alimente la balance sans charge. Maintiens la clé magnétique jaune dans **Reset**, sous la balance, environ 5 secondes. Retire-la lorsque les trois voyants s’éteignent puis se rallument. Un petit aimant de réfrigérateur peut aussi convenir. Si le réseau ne s’affiche pas, place la clé hors tension, branche la balance puis retire la clé après stabilisation des voyants.
2. Connecte ton téléphone au réseau **PLAATO-XXXXX** et accepte d’y rester même sans Internet. Ouvre **http://192.168.4.1/**. Désactive temporairement le basculement automatique vers les données mobiles si nécessaire.
3. Complète le formulaire en vérifiant les majuscules et les espaces.

| Champ | Valeur |
| --- | --- |
| Wi-Fi SSID et Password | Réseau du local en 2,4 GHz et mot de passe, saisis directement sur la balance |
| Auth token | Les 32 caractères générés par l’intégration pour cet appareil |
| Host | IPv4 locale de Home Assistant, par exemple `192.168.1.50`. Saisis uniquement l’adresse, sans protocole ni numéro de port |
| Port | `1234` ou celui choisi à l’étape précédente |

4. Valide **Apply**. Reconnecte le téléphone au réseau du local. Dans Home Assistant, ouvre l’appareil et contrôle **Connexion**, **État**, **Unité PLAATO** et **Lecture PLAATO**. Si l’unité est inconnue après le démarrage ou si le mode volume est actif, utilise **Passer en kg**. La balance se reconnecte après la commande. Attends que l’unité soit confirmée et qu’une pesée soit reçue.

Réserve l’IPv4 de Home Assistant dans le routeur si possible. Le réseau Wi-Fi doit pouvoir joindre cette IPv4 sur le port TCP choisi. Le récepteur accepte les adresses IPv4 privées usuelles et la boucle locale. Il écoute sur toutes les interfaces IPv4. Le protocole d’origine transmet le jeton en clair, garde ce port sur le réseau local de confiance et n’active aucune redirection Internet. Pour Home Assistant Container en mode bridge, publie le port TCP sur le réseau local de l’hôte et utilise l’IP de l’hôte. Vérifie toujours l’adresse proposée, en particulier avec plusieurs interfaces.

## Carte et historique

<img src="docs/carte.png" alt="Carte PLAATO Keg avec débit de remplissage, seuil réglable et commande du son" width="420">

[Télécharge la démo interactive](https://github.com/brewers-social-club/ha-plaato-keg-local/releases/download/0.2.0/PLAATO-Keg-Guide.html) et ouvre le fichier dans ton navigateur pour simuler le passage de 23,5 à 24,5 L. Active le son sur la carte avant de cliquer sur **Ajouter 1 L** pour écouter l’alerte.

Recharge la page ou ferme complètement l’application Home Assistant puis rouvre-la. La carte est enregistrée automatiquement. Choisis **Modifier le tableau de bord → Ajouter une carte → Manuel** et colle le contenu suivant.

```yaml
type: custom:plaato-keg-local
entity: sensor.plaato_keg_1_volume
title: Fût 01
```

Le fichier [carte-avec-historique.yaml](carte-avec-historique.yaml) ajoute les courbes de volume, de poids et de débit sur 4 heures. Utilise son contenu à la place du bloc ci-dessus. L’historique dépend de l’enregistrement des capteurs dans Home Assistant. Si tes identifiants sont différents, ajuste-les selon [CARTE.md](CARTE.md). La carte est facultative et tous les réglages sont aussi sur la fiche de l’appareil.

## Surveiller le remplissage

1. Sur la carte, règle **Seuil d’alerte** avec **−** et **+** ou touche la valeur pour la saisir au dixième de litre. Home Assistant la mémorise pour cette balance. Le réglage initial correspond à 96 % de la capacité, soit **24,0 L pour un fût de 25 L**. Saisis **0 L** pour désactiver l’alerte.
2. Appuie sur **Activer et tester le son** sur l’écran qui doit sonner. Vérifie que le carillon est audible et que **Son actif** apparaît. Garde la carte ouverte au premier plan. Si tu quittes la vue ou recharges la page, vérifie le son à nouveau.
3. Au franchissement du seuil en montée, la carte se colore et le son retentit une fois. Pour éviter les répétitions dues aux oscillations, l’alerte se réarme après une baisse à **0,25 L sous le seuil**, soit 23,75 L pour le réglage initial. Une première mesure déjà au-dessus du seuil ou l’abaissement du réglage sous le volume actuel ne déclenche pas la sonnerie.

**Enceinte du local, même écran éteint.** Dans **Paramètres → Appareils et services → PLAATO Keg Local → Configurer**, sélectionne une enceinte Home Assistant capable de lire un WAV depuis l’URL interne de Home Assistant. Sur la fiche de la balance, utilise **Tester l’alerte sur l’enceinte**. Le lecteur garde son volume et peut interrompre la musique en cours. Efface le lecteur dans les options pour couper ce son. La commande de son de la carte agit uniquement sur son écran.

Le **débit de remplissage** est estimé à partir de la variation du volume sur les quatre dernières secondes, avec au moins 0,75 s de mesures. Il revient à zéro au service ou après stabilisation. La détection du seuil utilise directement le volume et le sens du mouvement, sans attendre le calcul du débit. La précision dépend de la densité, du rythme des pesées et du Wi-Fi.

À 6 L/min, il reste environ **10 secondes** entre 24 et 25 L à débit constant. Avance le seuil si tu as besoin de plus de marge. Surveille le remplissage et reste prêt à fermer la vanne. L’alerte ne commande aucun arrêt.

## Régler la pesée

1. Place le plateau à l’horizontale sur un support rigide, sans contact avec les parois. Dégage les tuyaux. Laisse la lecture se stabiliser au moins deux secondes après chaque déplacement.
2. Plateau nu, appuie sur **Zéro plateau vide** ou **Régler le zéro** sur la carte. Le poids total doit alors être proche de zéro. Une valeur initiale négative peut refléter une ancienne tare intégrée au PLAATO.
3. Pour vérifier le résultat, pose une masse de référence connue, idéalement proche de la charge de travail. Ne dépasse jamais la limite de la balance. Si un écart se répète, renseigne **Masse de référence** en kg puis utilise **Étalonner avec la masse de référence**. Retire la charge et vérifie le zéro, puis une seconde masse différente. L’étalonnage corrige uniquement la pente dans Home Assistant. Un facteur en dehors de 0,8 à 1,2 est refusé pour éviter une grosse erreur de manipulation.
4. Pose le fût vide avec ses raccords en position d’utilisation. Appuie sur **Peser le fût vide** ou saisis la tare connue en kg après avoir fait le zéro. Quand tu changes de fût, adapte sa tare et sa capacité. Le zéro et l’étalonnage effacent la tare du fût. Le bouton **Effacer les corrections locales** efface également le coefficient et le zéro.
5. Pour un essai à l’eau, règle **Masse volumique** à 1,000 kg/L, puis ajoute 1 kg d’eau pesé indépendamment. Le volume doit augmenter d’environ 1 L. En retirant 500 g, la carte doit indiquer une baisse de 0,50 L environ. Remets la valeur adaptée à la bière avant utilisation.

### Ce que mesurent les capteurs

- **Poids total** = (lecture PLAATO en kg − zéro à vide) × coefficient. Le plateau nu sert de référence pour compenser une éventuelle tare interne constante.
- **Poids net** = poids total − tare du fût. **Volume** = poids net / masse volumique. **Niveau** = 100 × volume / capacité. La jauge est limitée à 100 %, tandis que le volume affiché peut dépasser la capacité configurée.
- Le réglage initial de **25 L** et **1,010 kg/L** est un exemple. Pour la bière, la densité finale exprimée en SG peut servir d’approximation numérique en kg/L. Pour une mesure plus rigoureuse, utilise la masse volumique du liquide à sa température de service. Le changement de masse du gaz, les tuyaux et les efforts mécaniques peuvent fausser le volume estimé.
- En cas de retrait du fût détecté ou avant la tare, le volume est inconnu. Une charge nettement inférieure à la tare indique un retrait. Toute modification physique du montage peut être interprétée comme du liquide ajouté ou enlevé.
- La tendance passe à `hausse` ou `baisse` dès que l’écart cumulé franchit le seuil réglable de **40 g**. Après **5 s** sans nouvelle progression, elle repasse à `stable`. La variation signée du dernier mouvement reste consultable jusqu’au prochain mouvement, réétalonnage, changement de référence ou débranchement. Les mouvements proches peuvent se regrouper. Le seuil ne limite pas la résolution de la pesée.
- L’intégration lit toutes les trames utiles et regroupe les publications Home Assistant sur **200 ms**. La fréquence effective dépend du micrologiciel et du Wi-Fi. Après deux minutes sans pesée, la carte signale son ancienneté, ce qui peut arriver à poids constant. Après 75 s sans aucune trame ou dès la fermeture de la connexion, la balance est hors ligne.
- La bibliothèque publiée par PLAATO traite le poids en pas de 10 g. Cette granularité et les décimales d’affichage ne garantissent pas la justesse de ton appareil. Contrôle les écarts sur plusieurs charges et plusieurs répétitions. Garde une marge suffisante avant le volume maximal du fût.

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| Intégration absente | Vérifier le chemin du fichier manifest.json, le redémarrage complet et le cache de l’interface |
| Hors ligne | Vérifier le jeton, l’hôte, le port, le Wi-Fi 2,4 GHz et l’isolation éventuelle du réseau invité |
| Port occupé | Choisir un autre port local libre dans Reconfigurer et reporter le même numéro sur le PLAATO |
| Unité inconnue ou aucun poids | Attendre le démarrage, demander le mode kg, vérifier la reconnexion, puis faire varier la charge |
| Lecture trop ancienne pour le zéro ou la tare | Faire varier la charge, remettre le plateau ou le fût dans le bon état, attendre la stabilisation puis réessayer |
| Volume incohérent | Contrôler le zéro sur plateau nu et une masse connue, puis la tare avec raccords, les tuyaux et la masse volumique |
| Diagnostic nécessaire | Depuis l’entrée d’intégration, télécharger les diagnostics si l’option est disponible. La partie fournie par le composant exclut le jeton et le Wi-Fi. Relire le rapport Home Assistant avant partage |

## Vérifications et sources techniques

Le récepteur Python parle directement le protocole Blynk du PLAATO Keg. Il accepte les connexions 29 et 2, les trames fractionnées ou regroupées et les messages de maintien en vie. Il suit V51 après confirmation de l’unité par V71, V75 ou V74. V49 ne détermine pas la direction. Seule l’action explicite **Passer en kg** envoie des réglages à la balance, V71 puis V75. Aucun envoi de micrologiciel ou de tare matérielle.

Essais réalisés avec Home Assistant Core 2025.12.5 et 2026.12.2 dans des environnements temporaires, l’énumération des interfaces réseau simulée et des connexions TCP locales. Les essais incluent la configuration, les commandes, les réglages persistants, plusieurs appareils, les reconnexions, le débit à cadence irrégulière, le déclenchement de l’alerte et les appels vers une enceinte simulée. La carte a été vérifiée dans Chromium avec des données simulées, et son chargement HTTP avec le frontend de Core 2026.12.2. Les données publiées du micrologiciel 2.0.10a ont été rejouées sur une socket locale. Le matériel de ton installation reste à valider.

- [Open Plaato Keg](https://github.com/DarkJaeger/open-plaato-keg) pour l’appairage, les échanges Blynk et les tests. Projet issu de [sklopivo](https://github.com/sklopivo/open-plaato-keg).
- [Bibliothèques de pesée et documentation de PLAATO](https://github.com/PLAATO-Technologies/plaato-keg).
- [Serveur d’origine publié par PLAATO](https://github.com/PLAATO-Technologies/plaato-b2c-server).
- [Autre séquence de démarrage avec la clé magnétique](https://help.taplist.io/article/105-plaato-keg-2025). Garde les paramètres locaux de Home Assistant.
- [Développement d’intégrations Home Assistant](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/).

Les tests de protocole et de calcul s’exécutent depuis ce dossier avec `python3 tests/test_keg.py` sous Python 3.11 ou supérieur. Le test `python3 tests/test_homeassistant.py` est destiné à un environnement de développement isolé avec Home Assistant Core, ses dépendances et ifaddr. La vérification HTTP est active si le frontend correspondant est installé. Ces tests ne sont pas nécessaires pour installer l’intégration.

Le fichier `tests/fixtures/keg-2.0.10a.dat` regroupe dans l’ordre les 117 blocs TCP de [local/bin](https://github.com/DarkJaeger/open-plaato-keg/tree/3463dd7e4bf65474ac0732803a3a69f81ab5b43a/local/bin), chacun précédé de sa longueur sur deux octets en ordre réseau. La licence amont est incluse dans `tests/fixtures/LICENSE`. Le jeton de démonstration de la capture ne doit pas servir à l’appairage.
