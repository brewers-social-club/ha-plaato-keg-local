# Carte du fût dans Home Assistant

La carte est facultative. L’intégration charge le module JavaScript local à l’ouverture de Home Assistant. Une fois la balance ajoutée, recharge la page ou ferme complètement l’application puis rouvre-la.

## Ajouter la carte

1. Dans **Paramètres → Appareils et services → Entités**, cherche **Volume restant** sur l’appareil PLAATO. Relève son identifiant.
2. Sur ton tableau de bord, passe en mode modification, puis choisis **Ajouter une carte → Manuel**.
3. Colle ce YAML en adaptant l’identifiant si besoin. La ligne `title` est facultative.

```yaml
type: custom:plaato-keg-local
entity: sensor.plaato_keg_1_volume
title: Fût 01 · Pale Ale
```

Enregistre puis quitte le mode édition pour activer les commandes. Avec plusieurs balances, ajoute une carte par balance. Chaque carte doit utiliser les entités du même appareil.

## Première pesée

1. Si la carte propose **Passer en kg**, confirme la demande et attends la réception d’une lecture en kilogrammes. En cas de doute, vérifie l’unité sur la page de l’appareil.
2. Laisse la balance seule sur un support rigide et horizontal. Attends que la lecture se stabilise au moins deux secondes. Appuie sur **Régler le zéro**. Cette action efface la tare précédente.
3. Facultatif, pour contrôler ou corriger la précision, ouvre **Réglages → Étalonnage par masse connue**. Indique la masse de référence réellement disponible et pose-la seule sur le plateau. Attends la stabilisation. Si la lecture est déjà correcte, ne change rien. Sinon, lance l’étalonnage et confirme, puis retire la masse. L’étalonnage efface aussi la tare.
4. Pose le fût vide avec ses raccords et sans traction des tuyaux. Attends la stabilisation puis confirme **Peser le fût vide**. Si tu connais déjà sa tare exacte, tu peux la saisir directement dans **Réglages** après avoir fait le zéro.
5. Ouvre **Réglages** puis touche les lignes de capacité et de masse volumique pour les adapter au fût et au liquide. Vérifie le poids avec une charge connue avant de te fier au volume.

Les commandes de pesée exigent une lecture récente. Si elle est trop ancienne, repose la charge ou reconnecte la balance et attends une nouvelle mesure. Évite de refaire le zéro ou la tare avec un fût plein.

## Lire la carte

- Le dessin et la jauge suivent le pourcentage de remplissage. Le volume en litres est calculé à partir du poids net et de la masse volumique. Les décimales affichées ne garantissent pas la précision.
- **En hausse** ou **En baisse** indique le sens de la variation. La valeur signée correspond au mouvement en cours. Une fois le poids stabilisé, la dernière variation reste visible. Une charge ajoutée ou un tuyau tendu peut modifier la mesure.
- **Poids total** comprend le fût. **Poids net** désigne uniquement le liquide après déduction de la tare. Touche le volume ou un poids pour ouvrir sa fiche et consulter son historique si l’enregistrement est activé dans Home Assistant.
- **En ligne** indique la connexion de la balance. **Mesure ancienne** signale que la dernière pesée remonte à au moins deux minutes par défaut. Un poids stable peut générer peu de transmissions. Touche l’heure pour afficher les détails. Hors ligne, la carte masque les valeurs courantes.
- Le seuil de variation dans **Réglages** se règle en grammes. Augmente-le si le bruit de mesure provoque des changements de sens injustifiés.

## Personnalisation facultative

La carte déduit le préfixe commun en retirant `sensor.` et `_volume` de `entity`. Si tu as renommé le capteur de volume, précise le préfixe des autres entités dans `prefix`. Le délai `stale_after` en secondes modifie uniquement l’avertissement visuel. Le champ `entities` permet de remplacer individuellement un identifiant. Exemple avec un capteur de volume et une entité de tare renommés sur le même appareil.

```yaml
type: custom:plaato-keg-local
entity: sensor.volume_biere
prefix: plaato_keg_1
title: Fût 01
stale_after: 300
entities:
  tare: number.tare_fut_inox
```

| Domaine | Clés acceptées dans `entities` |
| --- | --- |
| `sensor` | `poids`, `poids_net`, `niveau`, `tendance`, `variation`, `derniere_pesee`, `etat`, `lecture` |
| `number` | `capacite`, `tare`, `densite`, `seuil`, `reference` |
| `binary_sensor` | `connexion` |
| `button` | `zero`, `fut_vide`, `mode_kg`, `etalonnage` |

## Dépannage

Si Home Assistant affiche « Custom element doesn't exist », vérifie que l’intégration est chargée puis force le rechargement du navigateur. Sur l’application mobile, vide au besoin le cache de l’interface. Le module doit être accessible à l’adresse `/plaato_keg_local/plaato-keg-local.js?v=0.1.0` sur ton serveur Home Assistant. Si ce chemin renvoie une erreur 404, vérifie la présence de `custom_components/plaato_keg_local/frontend/plaato-keg-local.js` dans le dossier de configuration, redémarre Home Assistant et consulte ses journaux. Les entités restent utilisables sans la carte.
