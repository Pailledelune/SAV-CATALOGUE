# Borne interactive SAV — catalogue des produits d'occasion

Date : 2026-12-05
Base : copie renommée de [info-beamer/package-touch-player](https://github.com/info-beamer/package-touch-player) (licence BSD, `COPYRIGHT` conservé), dans ce dossier.

## 1. Intention

Le service après-vente du centre E.Leclerc de Sarrebourg vend des produits d'occasion (HiFi, informatique, TV, gros et petit électroménager…). Il veut une **borne tactile en libre-service** où les clients consultent les offres en cours par catégorie, en agrandissent une, et constituent une sélection qu'ils montrent ensuite à un vendeur.

Au repos, la borne doit **attirer l'œil** en faisant défiler les offres en grand, entrecoupées de pages d'information SAV (horaires, services).

Le personnel SAV doit pouvoir **ajouter ou retirer une offre en quelques gestes** depuis le tableau de bord info-beamer : c'est l'opération quotidienne, elle doit être simple et sans risque d'erreur.

## 2. Objectifs

- Parcours client : sommaire (catégories) → grille d'offres paginée → offre agrandie → sélection → retour sommaire.
- Gestion : catégories et offres éditables librement ; une offre = une image + une catégorie.
- Mode repos attractif, retour automatique au repos après inactivité.
- Bandeau permanent en bas (logo, nom, messages, heure).

## 3. Non-objectifs

- Pas de mise en page des offres par la borne : l'offre est une **image toute faite** (photo, prix, texte déjà dessus).
- Pas de prix, de stock ni de fiche produit en données structurées.
- Pas de QR code.
- Pas de paiement, de réservation, d'impression, ni d'envoi de la sélection vers un vendeur ou un serveur.
- Pas d'écran portrait ; pas d'autre résolution que 1920×1080 à prévoir.

## 4. Anti-objectifs (ce qui serait un échec même si « ça marche »)

- Ajouter une offre demande de créer des pages ou des liens à la main (le modèle du Touch Player d'origine).
- Un client voit la sélection ou l'écran laissé par le client précédent.
- Deux offres portent le même code, ou un code est réutilisé après retrait d'une offre.
- Une image mal dimensionnée est déformée ou rognée.
- Navigation lente ou saccadée sur Pi 4.

## 5. Contraintes

- **Matériel** : Raspberry Pi 4 ou Pi 5 sous info-beamer hosted, écran tactile Full HD **paysage** (1920×1080), USB (evdev).
- **Plateformes** du `package.json` : à mettre à jour pour couvrir Pi 4 et Pi 5 (vérifier l'identifiant de plateforme Pi 5 chez info-beamer).
- **Heure** : badge « Nouveau », date de fin et mode nuit dépendent de l'heure réelle. Le Pi n'a pas d'horloge sauvegardée : la borne doit avoir accès au réseau (NTP / info-beamer) ou ces fonctions se dégradent proprement (voir §8.6).
- **Licence BSD** : garder `COPYRIGHT` et les mentions existantes.
- Interface d'administration et textes de la borne **en français**.

## 6. Approches envisagées

1. **Base Touch Player, affichage et éditeur réécrits** — *retenue par le client.*
   On garde le service Python (lecture tactile evdev, GPIO, clavier, P2P), `hosted.js`/`hosted` et le principe d'éditeur personnalisé (`custom_ui`). On réécrit `node.lua` (toute l'interface borne) et `config.html`/`config.js` (gestionnaire de catalogue). Gestion la plus simple et la plus sûre (menus déroulants, codes automatiques), mais le plus de travail.
2. **Éditeur standard info-beamer** (listes déclarées dans `node.json`, sans `custom_ui`). Deux fois moins de travail, mais catégorie saisie en texte libre et code à taper à la main → contraire à l'exigence de gestion simple. Écartée.
3. **Page web plein écran**. info-beamer sur Pi n'est pas fait pour afficher du web fluide ; on perdrait l'acquis du Touch Player. Écartée.

## 7. Ce que le client a décidé

### 7.1 Offres
- Une offre = **une image PNG ou JPEG**, format **4:3 paysage, 1440×1080**, une seule image par offre (sert de vignette et de vue agrandie).
- À l'ajout, l'offre est **affectée à une catégorie**.
- Chaque offre reçoit un **code court** (ex. `TV001`) pour que le client l'identifie auprès d'un vendeur.
- Options retenues : **date de fin** (l'offre disparaît seule), **badge « Nouveau »**, **nombre d'offres sur les tuiles du sommaire**, **mode nuit**.

### 7.2 Catégories
- Libres : on en ajoute / retire à volonté (HiFi, Informatique, TV, GEM, PEM ne sont que des exemples).
- Une catégorie spéciale de type « Infos SAV » **n'apparaît pas au sommaire** mais alimente le défilement au repos.

### 7.3 Parcours
- Sommaire → choix d'une catégorie → offres de la catégorie, plusieurs par page, défilement → toucher une offre l'agrandit → retour au sommaire possible partout.
- **Sélection (« Ma sélection »)** : le client ajoute des offres depuis la vue agrandie ; un écran liste les offres choisies avec leurs codes, à montrer au vendeur.

### 7.4 Repos
- Défilement **aléatoire** des offres en grand, avec **pages d'infos SAV** intercalées.

### 7.5 Bandeau bas
- Logo, nom de l'enseigne, informations diverses. Le client hésitait image vs texte ; proposition acceptée implicitement à confirmer : voir §8.4.

## 8. Conception détaillée (propositions de Claude, non contestées par le client)

### 8.1 Écran et zones (1920×1080)
| Zone | Hauteur | Contenu |
|---|---|---|
| En-tête | ~100 px | bouton « ◀ Sommaire », titre de l'écran, bouton « Ma sélection (n) », indicateur de page |
| Contenu | ~880 px | sommaire / grille / vue agrandie / sélection |
| Bandeau | ~100 px | logo, nom, messages, heure |

Pendant le repos, l'offre plein cadre occupe en-tête + contenu ; le bandeau reste visible.

### 8.2 Écrans
- **Sommaire** : une tuile par catégorie « visible au sommaire » ayant au moins une offre active, avec image de catégorie (optionnelle, sinon couleur + nom), nom et nombre d'offres. Grille de tuiles calculée selon le nombre de catégories.
- **Grille d'offres** : 3 × 2 = **6 offres par page** par défaut (réglable : colonnes × lignes). Vignettes ~560×420, code en surimpression, badge « Nouveau » le cas échéant. Changement de page par **glissement horizontal** ou **flèches** ◀ ▶. Ordre : plus récentes d'abord.
- **Offre agrandie** : image 1440×1080 mise à l'échelle dans la zone de contenu (≈1173×880), code en grand, bouton **♡ Ajouter à ma sélection** (bascule « Retirer »), boutons précédente / suivante dans la catégorie, fermeture (retour grille).
- **Ma sélection** : vignettes des offres choisies avec code, bouton retirer par offre, bouton « Vider », message « Montrez cet écran à un vendeur du SAV ». Taille max : 12 offres (proposition).
- Les images d'un format autre que 4:3 sont affichées **entières, centrées, sans déformation** (bandes).

### 8.3 Repos et inactivité
- Après **90 s** sans contact (réglable) : la sélection est vidée et la borne passe au repos.
- Repos : offres actives de toutes les catégories cochées « dans le défilement au repos », ordre aléatoire (mélange complet, pas de répétition avant d'avoir tout montré), **8 s** par offre (réglable), une page Infos SAV **toutes les 5 offres** (réglable), transition en fondu.
- Un message discret « Touchez l'écran pour découvrir nos offres ».
- Premier contact pendant le repos → sommaire (le contact ne déclenche pas d'autre action).

### 8.4 Bandeau
- **Logo** : image chargée une fois.
- **Nom** : texte (ex. « E.Leclerc Sarrebourg — SAV »).
- **Messages** : liste de phrases courtes saisies en texte, qui alternent (ou défilent).
- **Heure** à droite.
- Réglage alternatif : remplacer tout le bandeau par une image 1920×100.

### 8.5 Gestion (éditeur `custom_ui` dans le tableau de bord)
- **Catégories** : nom, préfixe de code (2 à 4 lettres, unique), image de tuile (optionnelle), cases « visible au sommaire » et « dans le défilement au repos », ordre (glisser ou flèches), suppression (interdite ou avec avertissement si elle contient des offres).
- **Offres** : ajout par sélection d'une image (sélecteur d'assets info-beamer) + choix de la catégorie dans un **menu déroulant**. Code attribué **automatiquement** `<PRÉFIXE><n° sur 3 chiffres>` via un compteur par catégorie stocké dans la configuration, **jamais décrémenté** (un code retiré n'est jamais réutilisé). Date d'ajout enregistrée automatiquement. Date de fin optionnelle. Suppression en un clic. Filtre par catégorie et affichage du code dans la liste, pour retrouver une offre.
- Ajout en lot souhaitable : choisir plusieurs images d'un coup pour une même catégorie.
- **Réglages** : grille (colonnes × lignes), délais (inactivité, durée par offre au repos, fréquence infos SAV), durée du badge « Nouveau » (7 jours), horaires du mode nuit par jour de semaine, bandeau.

### 8.5 bis Catégories d'informations et unicité des codes *(choix de Claude après relecture)*
- Chaque catégorie a un **type** : « Offres » (par défaut) ou « Informations ».
- Une catégorie **Informations** n'apparaît jamais au sommaire. Ses pages n'ont **ni code, ni badge « Nouveau »**, mais acceptent une date de fin optionnelle. Il peut y en avoir plusieurs : leurs pages sont regroupées dans un même ensemble, intercalé au repos toutes les N offres, et tourne dans l'ordre.
- Format des pages d'informations : **1920×980** (zone repos = en-tête + contenu). Un second modèle est fourni pour ce format.
- Les **compteurs de code sont stockés par préfixe**, indépendamment des catégories, et ne sont jamais supprimés ni décrémentés. Supprimer puis recréer « TV » repart après le dernier code TV déjà émis.
- Le **préfixe d'une catégorie est verrouillé** dès qu'une offre a été créée avec lui. Deux catégories ne peuvent pas partager un préfixe.

### 8.5 ter Volume
- Le client prévoit **plus de 100 offres actives** simultanément : on dimensionne pour **300 offres**.
- Les **vignettes sont générées à l'avance** (≈ 560×420) et non réduites à la volée par `node.lua`. Le plus probable : le service Python les génère sur la borne et les met en cache, régénérées quand une offre change. À valider par le constructeur selon ce que l'OS info-beamer permet (bibliothèque d'image disponible, espace de stockage).
- `node.lua` ne garde en mémoire que la page courante et ses voisines ; les images 1440×1080 ne sont chargées qu'à l'agrandissement et au repos (la suivante préchargée).
- L'éditeur doit rester utilisable avec 300 offres : filtre par catégorie, recherche par code, liste paginée ou virtualisée.
- **Sommaire paginé** au-delà de 12 catégories (choix de Claude : nombre de catégories non précisé, la pagination coûte peu).

### 8.6 Options
- **Date de fin** : l'offre n'est plus affichée à partir de cette date (comparaison avec l'heure du Pi). Sans heure fiable : l'offre reste affichée.
- **Badge « Nouveau »** : offres ajoutées depuis moins de N jours. Sans heure fiable : pas de badge.
- **Nombre d'offres** sur les tuiles du sommaire.
- **Mode nuit** : en dehors des plages horaires configurées, écran noir (ou extinction HDMI si disponible). Sans heure fiable : jamais en mode nuit.

### 8.7 Tactile
Le service Python existant envoie l'état complet du contact (`x`, `y`, `down`) à `node.lua` via `/event/touch`. La reconnaissance appui / glissement se fait dans `node.lua` (seuil de déplacement ~40 px). GPIO, clavier et P2P sont conservés tels quels mais non exposés dans la nouvelle interface.

### 8.8 Livrables annexes
- **Modèle d'affichette** 1440×1080 (zones photo / prix / texte / emplacement du code réservé) pour le personnel SAV.
- README en français décrivant la gestion quotidienne.

## 9. Laissé au constructeur

- Structure interne de `node.lua` (machine à états des écrans, chargement/déchargement des images, cache des vignettes).
- Choix d'implémentation de l'éditeur (garder Vue 2 déjà présent ou non).
- Animations et transitions précises, typographie, couleurs (sobre, lisible à 1 m ; police à choisir parmi celles disponibles librement).
- Fichiers du Touch Player à supprimer (icônes, captures `doc-*`, `easing.lua` si inutile).
- Le `service` existant est en Python 2 ; vérifier ce qu'offre l'OS info-beamer sur Pi 5 et le porter en Python 3 si nécessaire.
- Gestion mémoire : précharger la page courante et les voisines ; on vise Pi 4 comme référence de fluidité.
