# Textures — ARCHI-TECH-FR

Bibliothèque de matières PBR pour les maquettes 3D (Cadence, Templum, Ferrières…).

## Règles

- Chaque matière = un dossier `famille/id/` avec 4 cartes : `couleur.jpg`, `normale.jpg` (OpenGL, Y+), `rugosite.jpg`, `ao.jpg`, plus `apercu.jpg`.
- Toutes les textures sont **raccordables** (répétables sans couture).
- Chaque matière déclare sa **taille réelle** (`dimensions_m`) dans `catalogue.json` : la maquette calcule la répétition à partir des dimensions de la surface, jamais « à l'œil ».
- Licence : uniquement CC0 ou matières maison.

## Familles

| Dossier | Contenu |
|---|---|
| `pierres/` | Pierres de façade : pierre de taille, moellons, calcaire, grès |
| `sols/` | Sols extérieurs : pavés, enrobé, gazon |

Chaque matière existe en plusieurs variantes (graines différentes) avec des accidents : blocs remplacés ou encrassés, épaufrures, pavés de remplacement, mousse dans les joints, rapiéçages et fissures d'enrobé.

## Utilisation : module `textures.js` (recommandé)

Projette les matières sur n'importe quel objet three.js, **sans coordonnées de texture** (projection triplanaire en mètres réels). La couleur d'origine de l'objet teinte la matière.

```html
<script src="https://raw.githubusercontent.com/architechfr/textures/main/textures.js"></script>
```
```js
const TX = TexturesAT(THREE);
await TX.charger();
TX.appliquer(materiauFacade, 'pierre-taille-calcaire-01', { vieillissement: .5, toit: 'uni' });
TX.appliquer(materiauVoirie, 'enrobe-01', { teinte: false });
TX.mode(2);   // 0 = couleurs d'origine, 1 = matières brutes, 2 = matières + variance
```

Options : `vieillissement` (0–1, pied de mur encrassé + coulures), `contraste` (0–1, défaut 0,55), `toit: 'uni'` (dessus sans motif), `teinte: false` (couleur réelle de la matière), `relief` (0–1), `sol` (altitude du sol en m).

Variance (mode 2) : anti-répétition pour les matières « stochastiques », variation à grande échelle, teinte différente par îlot (~13 m), vieillissement selon la hauteur.

Les variantes d'une même matière (`-01`, `-02`, `-03`) se répartissent entre objets pour éviter que tout soit identique.

## Ajouter une matière procédurale

```
python outils/pierre_taille.py pierres/<id> <graine>   (pierre de taille)
python outils/moellons.py pierres/<id> <graine>       (moellons)
python outils/paves_granit.py sols/<id> <graine>     (pavés granit)
python outils/enrobe.py sols/<id> <graine>           (enrobé)
python outils/herbe.py sols/<id> <graine>            (gazon)
python outils/apercu.py pierres/<id>
```
puis déclarer l'entrée dans `catalogue.json`.
