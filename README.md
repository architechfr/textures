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

## Utilisation (three.js)

```js
const BASE = 'https://raw.githubusercontent.com/architechfr/textures/main/';
const cat = await (await fetch(BASE + 'catalogue.json')).json();

async function materiau(id, largeurSurface, hauteurSurface) {
  const m = cat.materiaux.find(x => x.id === id);
  const L = new THREE.TextureLoader();
  const charge = (cle, srgb) => {
    const t = L.load(BASE + m.cartes[cle]);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(largeurSurface / m.dimensions_m[0], hauteurSurface / m.dimensions_m[1]);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  return new THREE.MeshStandardMaterial({
    map: charge('couleur', true),
    normalMap: charge('normale'),
    roughnessMap: charge('rugosite'),
    aoMap: charge('ao'),
  });
}
```

## Ajouter une matière procédurale

```
python outils/pierre_taille.py pierres/<id> <graine>
python outils/apercu.py pierres/<id>
```
puis déclarer l'entrée dans `catalogue.json`.
