# Package SAV — borne tactile des offres d'occasion

Package info-beamer pour une borne tactile en libre-service du service après-vente : les clients parcourent les offres d'occasion par catégorie, agrandissent une offre et constituent une sélection (« Ma sélection ») qu'ils montrent à un vendeur. Au repos, la borne fait défiler les offres en grand, entrecoupées de pages d'informations SAV.

Matériel : Raspberry Pi 4 ou 5 sous info-beamer hosted, écran tactile Full HD en **paysage** (1920×1080).

## Utilisation quotidienne

Tout se fait dans le tableau de bord info-beamer, dans la configuration du package (éditeur « Catalogue »).

### Ajouter une offre

1. Préparer l'**image de l'offre** (voir « Préparer une affichette »).
2. Ouvrir l'éditeur, onglet « Offres » : choisir d'abord la **catégorie** dans le menu déroulant, puis cliquer sur « Ajouter une offre ».
3. Choisir l'image (PNG ou JPEG) dans la fenêtre de sélection. La borne attribue automatiquement le **code** (préfixe de la catégorie + numéro, par exemple `TV001`) et enregistre la date d'ajout.

Une offre = une seule image, au format **1440×1080 (4:3)**. Une image d'un autre format est affichée entière et centrée, avec des bandes, sans déformation.

Options d'une offre :
- **Retirer automatiquement le** : à partir de cette date, l'offre n'est plus affichée.
- Le badge **« Nouveau »** s'affiche automatiquement pendant 7 jours après l'ajout (durée réglable). Son texte se change dans *Réglages*, « Texte du badge ».
- Pendant cette même durée, l'offre apparaît **aussi** dans la catégorie automatique **« NOUVEAUTÉS »**, placée en bas au centre du sommaire (la plus récente d'abord). Elle en sort seule à la fin du délai et reste dans sa propre catégorie. Réglages : onglet *Réglages*, rubrique *Nouveautés* (durée, nom, affichage ou non ; 0 jour = désactivé).

Les codes sont attribués une seule fois : un code d'une offre retirée n'est **jamais réutilisé**.

### Retirer une offre

Dans la liste (filtrable par catégorie, avec le code affiché), supprimer l'offre en un clic, ou renseigner une date « Retirer automatiquement le » pour qu'elle disparaisse seule.

### Gérer les catégories

- Une catégorie a un nom, un **préfixe de code** (2 à 4 lettres, unique), une image de tuile facultative, et deux cases : « visible au sommaire » et « dans le défilement au repos ». L'ordre est modifiable.
- Le **préfixe** peut être changé à tout moment : les offres déjà créées **gardent leur code** (ex. `TV001`), les nouvelles prennent le nouveau préfixe. Un préfixe déjà utilisé par une autre catégorie est refusé, et un préfixe qui a déjà servi reprend sa numérotation (jamais de code en double).
- Une catégorie qui contient des offres **ne peut pas être supprimée** : retirer d'abord ses offres.
- Une catégorie de type **Informations** contient des pages sans code ni badge, intercalées au repos. Format des pages : **1920×980**. Si la case « visible au sommaire » est cochée, elle a aussi sa tuile au sommaire : un toucher ouvre ses pages en grand, une à une (flèches ou glissement). Elle n'a pas de préfixe, puisque ses pages n'ont pas de code.
- Le **type** (Offres / Informations) ne peut plus être changé une fois que la catégorie contient des offres ou des pages.

### Préparer une affichette avec les modèles

Le dossier `modeles/` contient quatre modèles à ouvrir dans un logiciel de retouche d'image (zones en gris clair à remplacer, ne pas les laisser dans l'image finale) :

- `offre-1440x1080.png` : zones « Photo du produit », « Prix », « Description / état / garantie ». Les deux zones hachurées en haut sont **réservées** : à gauche le badge « Nouveau » (220×90), à droite le code (260×90), ajoutés par la borne. Laisser ces zones libres.
- `info-1920x980.png` : modèle des pages d'informations (« Titre », « Visuel », « Texte »).
- `tuile-520x394.png` : image de tuile de catégorie du sommaire (zone hachurée du bas réservée au nom et à la quantité).
- `tuile-pleine-520x394.png` : la même tuile quand le nom et la quantité sont masqués (image entière visible).

Garder la marge de 40 px autour du contenu (sauf pour la tuile), puis exporter en PNG ou JPEG à la taille exacte du modèle.

### Dimensions des visuels

Taille d'affichage réelle sur l'écran 1920×1080 :

| Visuel | Fichier à fournir | Affiché à |
|---|---|---|
| Offre (affichette) | **1440×1080** (4:3) | 1307×980 au repos, 1213×910 en grand, 540×405 dans la grille 3×2 |
| Page d'informations | **1920×980** | 1920×980 au repos ; 1660×847 quand on l'ouvre depuis le sommaire |
| Tuile de catégorie | **520×394** (modèles `tuile-520x394.png` / `tuile-pleine-520x394.png`) | 260×197, quel que soit le nombre de catégories ; partie visible 260×153 avec nom ou quantité, 260×197 sans |
| Bandeau en image | **1920×100** | 1920×100 |
| Logo du bandeau | hauteur **80 px**, largeur ≤ 300 px | 80 px de haut maximum |

Le sommaire affiche **24 catégories par page** (6 colonnes × 4 rangées). Par défaut, **NOUVEAUTÉS** et les pages d'informations (Infos SAV) sont placées **en bas au centre, sur la 4e rangée** ; les autres catégories remplissent les rangées depuis le haut (réglable dans *Réglages*, « Sommaire »). Chaque tuile affiche le nom suivi de la quantité entre parenthèses, ex. « Téléviseurs (3) ». Au-delà de 24 tuiles, une page suivante s'ajoute (flèches ou glisser). La tuile garde **toujours la même taille** ; s'il y a moins de 24 catégories, les tuiles sont centrées. Le nom et la quantité sous une tuile s'affichent ou se masquent **par catégorie**, onglet *Catégories* (cases « Nom affiché sous la tuile » et « Quantité (X) affichée sous la tuile ») ; pour la tuile NOUVEAUTÉS, dans *Réglages*, section « Nouveautés ». Si au moins l'un des deux est affiché, les **88 px du bas** du modèle (44 px à l'écran) sont couverts par la bande blanche : garder le sujet au-dessus (zone visible 520×306 dans le fichier). Si les deux sont masqués, la bande disparaît et **l'image 520×394 est visible en entier**. Une image d'un autre format remplit quand même la case, recadrée au centre.

### Bandeau du bas

Le bandeau affiche le **logo**, le **nom** de l'enseigne et des **messages** courts qui alternent (heure à droite). On peut aussi le remplacer entièrement par **une seule image 1920×100**.

Le fond de l'écran et la barre du haut (70 px) sont **blancs**. Le texte de la barre du haut du sommaire (repris sur l'écran d'accueil du repos) se change dans l'onglet *Bandeau*, « Texte de la barre du haut » (vide : « Nos offres d'occasion »). Par défaut le bandeau est **transparent** : une image PNG avec couche alpha (logo détouré, par exemple) s'affiche directement sur le blanc, et les textes du bandeau sont sombres. Onglet *Bandeau*, « Fond du bandeau » : choisir « Sombre » pour revenir à une bande foncée avec texte blanc.

### Horaires (mode nuit)

Les horaires d'ouverture se règlent par jour de la semaine. En dehors de ces plages, la borne passe en **mode nuit** : écran noir.

### Emplacement et fuseau horaire

Renseigner l'**emplacement** de l'appareil (et donc son fuseau horaire) dans le tableau de bord info-beamer, page de l'appareil. C'est lui qui détermine « aujourd'hui » (badge « Nouveau », dates de retrait), le **mode nuit** et l'heure affichée dans le bandeau.

### Si la borne n'est pas à l'heure ou n'a pas de réseau

Le Pi n'a pas d'horloge sauvegardée : il lui faut le réseau pour connaître l'heure. Sans heure fiable, la borne se dégrade proprement :
- pas de badge « Nouveau » ;
- pas de mode nuit (l'écran reste allumé) ;
- les offres dont la date de retrait est passée restent affichées.

Vérifier la connexion réseau de la borne ; tout revient à la normale dès que l'heure est connue.

## Comportement de la borne

- Parcours : sommaire (catégories) → grille d'offres → offre agrandie → sélection.
- **Ma sélection** contient jusqu'à **12 offres** ; elle est **vidée** quand la borne revient au repos, pour qu'un client ne voie pas celle du précédent.
- Retour au repos après **90 s** sans contact. Au repos : **8 s** par offre, une page d'informations toutes les **5 offres** (valeurs réglables). Le premier contact pendant le repos ouvre le sommaire.

## Développement

```
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt   # Linux/macOS : .venv/bin/pip
.venv/Scripts/python -m pytest
```

Essayer l'éditeur avec des données factices :

```
python dev/serve.py
```

puis ouvrir <http://localhost:8765/config.html>.

Régénérer les modèles d'affichettes : `python tools/make_templates.py` (écrit dans `modeles/`).

## Origine et licence

Package dérivé du [Touch Player](https://github.com/info-beamer/package-touch-player) d'info-beamer (licence BSD). Voir le fichier `COPYRIGHT` pour les mentions et la licence.

La police DejaVu Sans (`DejaVuSans.ttf`) est incluse dans le package ; sa licence libre est reproduite dans `DejaVuSans-LICENSE.txt`.
