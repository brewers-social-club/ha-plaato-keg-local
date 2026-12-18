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

## Suivre le remplissage et recevoir une alerte

1. Règle **Seuil d’alerte** en litres, directement sur la carte. Pour un fût de 25 L, la valeur initiale est de 24 L. Utilise les boutons **−** et **+** par pas de 0,1 L, ou touche la valeur et saisis par exemple `23,5` puis valide avec Entrée ou en quittant le champ. La valeur maximale correspond à la capacité du fût. **0 L désactive l’alerte** pour cette balance sur tous les appareils.
2. Touche **Activer et tester le son** sur le téléphone, la tablette ou l’ordinateur qui doit sonner. Vérifie que le test s’entend et que le bouton affiche **Son actif · Désactiver**. Ce bouton coupe uniquement le son de cette carte. Le seuil reste enregistré dans Home Assistant.
3. Commence le remplissage en dessous du seuil. **Débit** donne une estimation de la vitesse de remplissage en L/min, calculée sur les pesées reçues pendant les quatre dernières secondes au maximum. Le calcul demande au moins deux pesées espacées de 0,75 s ou plus. Une transmission irrégulière peut laisser le débit à zéro, même si le volume monte. Touche la ligne pour ouvrir l’historique.
4. Au franchissement à la hausse, le cadre passe en orange, **Seuil atteint** apparaît et le son actif retentit une fois. Les mises à jour suivantes ne répètent pas le son. Pour un seuil de 24 L, une descente à 23,75 L ou moins réarme l’alerte. Ouvrir la carte au-dessus du seuil, se reconnecter ou déplacer le seuil sous le niveau actuel ne déclenche aucun son automatique.

**Pour le son sur cet écran**, garde la carte ouverte au premier plan et le volume des médias audible. Après un rechargement, un changement de vue ou une suspension du navigateur, vérifie le bouton et réactive le son si nécessaire. L’aperçu en mode édition reste silencieux.

**Pour une enceinte indépendante**, ouvre **Paramètres → Appareils et services → PLAATO Keg Local → Configurer**, puis sélectionne l’enceinte du local. Sur la fiche de la balance, utilise **Tester l’alerte sur l’enceinte**. Le lecteur doit pouvoir lire le fichier WAV depuis Home Assistant. La lecture peut interrompre la musique en cours. L’enceinte fonctionne aussi lorsque la carte est fermée. Les deux sorties peuvent sonner ensemble si elles sont activées.

Garde une marge suffisante avant le plein et surveille le transfert. Le délai des pesées, du réseau et de l’audio peut retarder l’avertissement. L’alerte ne commande aucune vanne ni pompe.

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
| `sensor` | `poids`, `poids_net`, `niveau`, `tendance`, `variation`, `debit_remplissage`, `derniere_pesee`, `etat`, `lecture` |
| `number` | `capacite`, `tare`, `densite`, `seuil`, `reference`, `seuil_alerte` |
| `binary_sensor` | `connexion`, `alerte_remplissage` |
| `button` | `zero`, `fut_vide`, `mode_kg`, `etalonnage` |

## Dépannage

Si Home Assistant affiche « Custom element doesn't exist », vérifie que l’intégration est chargée puis force le rechargement du navigateur. Sur l’application mobile, vide au besoin le cache de l’interface. Le module doit être accessible à l’adresse `/plaato_keg_local/plaato-keg-local.js?v=0.2.0` sur ton serveur Home Assistant. Si ce chemin renvoie une erreur 404, vérifie la présence de `custom_components/plaato_keg_local/frontend/plaato-keg-local.js` dans le dossier de configuration, redémarre Home Assistant et consulte ses journaux. Les entités restent utilisables sans la carte.
