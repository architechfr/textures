/* textures.js — Bibliothèque de matières ARCHI-TECH-FR pour three.js (r150+)
 *
 * Projette les matières du catalogue sur n'importe quel objet, SANS coordonnées
 * de texture : projection triplanaire en coordonnées du monde, à l'échelle réelle
 * (1 unité = 1 mètre). La couleur d'origine de l'objet teinte la matière.
 *
 *   const TX = TexturesAT(THREE);                 // ou TexturesAT(T)
 *   await TX.charger();                           // lit catalogue.json
 *   TX.appliquer(materiau, 'pierre-taille-calcaire-01', { vieillissement: .5, contraste: .55 });
 *   Options : vieillissement (0-1), contraste (0-1), toit: 'uni' (dessus sans motif),
 *             teinte: false (couleur réelle de la matière au lieu de la couleur de l'objet),
 *             relief (0-1), sol (altitude du sol, m), echelle.
 *   TX.mode(2);  // 0 = couleurs d'origine, 1 = matières brutes, 2 = matières + variance
 *
 * Variance (mode 2) :
 *   - anti-répétition (matières « stochastiques ») : mélange de décalages aléatoires
 *   - variation à grande échelle : zones plus claires / plus sombres sur plusieurs mètres
 *   - variation par îlot (~13 m) : deux bâtiments voisins n'ont pas la même teinte
 *   - vieillissement : pied de mur encrassé, coulures verticales
 */
(function (global) {
  const BASE = 'https://raw.githubusercontent.com/architechfr/textures/main/';

  const GLSL_COMMUN = /* glsl */`
    uniform sampler2D tCouleurAT, tNormaleAT, tRugAT, tAoAT;
    uniform vec2 uDimAT;          // taille réelle d'une répétition (m)
    uniform vec3 uMoyAT;          // teinte moyenne linéaire de la matière
    uniform float uModeAT, uAntiRepAT, uVieilAT, uSolAT, uForceNAT, uEchelleAT, uContrasteAT, uToitUniAT, uTeinteAT;
    varying vec3 vWPosAT;
    float hashAT(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float bruitAT(vec2 p){
      vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hashAT(i), hashAT(i + vec2(1, 0)), f.x),
                 mix(hashAT(i + vec2(0, 1)), hashAT(i + vec2(1, 1)), f.x), f.y);
    }
    // Échantillonne couleur + normale + rugosité + AO sur un plan de projection
    void planAT(vec2 p, vec2 gx, vec2 gy, float anti, out vec3 c, out vec3 n, out float r, out float ao){
      vec2 uv = mod(p, 240.0) / uDimAT;          // 240 m : multiple de toutes les dimensions
      vec2 dx = gx / uDimAT, dy = gy / uDimAT;
      vec2 oa = vec2(0.0), ob = vec2(0.0); float t = 0.0;
      if (anti > 0.5) {
        float k = bruitAT(p / uDimAT * 0.55) * 8.0;
        float i = floor(k), f = fract(k);
        oa = sin(vec2(3.0, 7.0) * i); ob = sin(vec2(3.0, 7.0) * (i + 1.0));
        t = smoothstep(0.25, 0.75, f);
      }
      vec3 ca = textureGrad(tCouleurAT, uv + oa, dx, dy).rgb, cb = textureGrad(tCouleurAT, uv + ob, dx, dy).rgb;
      vec3 na = textureGrad(tNormaleAT, uv + oa, dx, dy).rgb, nb = textureGrad(tNormaleAT, uv + ob, dx, dy).rgb;
      float ra = textureGrad(tRugAT, uv + oa, dx, dy).r, rb = textureGrad(tRugAT, uv + ob, dx, dy).r;
      float aa = textureGrad(tAoAT, uv + oa, dx, dy).r, ab = textureGrad(tAoAT, uv + ob, dx, dy).r;
      c = mix(ca, cb, t); n = mix(na, nb, t) * 2.0 - 1.0; r = mix(ra, rb, t); ao = mix(aa, ab, t);
    }
  `;

  const GLSL_COULEUR = /* glsl */`
    #include <map_fragment>
    vec3 nWAT = vec3(0.0, 1.0, 0.0); vec3 nTexAT = vec3(0.0, 1.0, 0.0); float rAT = 1.0;
    if (uModeAT > 0.5) {
      vec3 pW = vWPosAT * uEchelleAT;
      vec3 dpx = dFdx(pW), dpy = dFdy(pW);
      nWAT = normalize(cross(dpx, dpy));
      if (dot(nWAT, cameraPosition - vWPosAT) < 0.0) nWAT = -nWAT;   // face visible
      vec3 w = pow(abs(nWAT), vec3(4.0)); w /= (w.x + w.y + w.z);
      float anti = (uModeAT > 1.5) ? uAntiRepAT : 0.0;
      vec3 cX, cY, cZ, nX, nY, nZ; float rX, rY, rZ, aX, aY, aZ;
      planAT(pW.zy, dpx.zy, dpy.zy, anti, cX, nX, rX, aX);
      planAT(pW.xz, dpx.xz, dpy.xz, anti, cY, nY, rY, aY);
      planAT(pW.xy, dpx.xy, dpy.xy, anti, cZ, nZ, rZ, aZ);
      // toits et dessus : matière unie (pas d'assises de pierre sur un toit)
      float tu = uToitUniAT * smoothstep(0.55, 0.85, abs(nWAT.y));
      cY = mix(cY, uMoyAT, tu); aY = mix(aY, 1.0, tu); rY = mix(rY, 0.8, tu); nY = mix(nY, vec3(0.0, 0.0, 1.0), tu);
      vec3 c = cX * w.x + cY * w.y + cZ * w.z;
      float ao = aX * w.x + aY * w.y + aZ * w.z;
      rAT = rX * w.x + rY * w.y + rZ * w.z;
      // normales des trois plans ramenées dans le repère du monde
      vec3 s = sign(nWAT);
      vec3 mX = vec3(nX.z * s.x, nX.y, nX.x * s.x);
      vec3 mY = vec3(nY.x, nY.z * s.y, nY.y);
      vec3 mZ = vec3(nZ.x * s.z, nZ.y, nZ.z * s.z);
      nTexAT = normalize(mX * w.x + mY * w.y + mZ * w.z);
      // la couleur d'origine de l'objet teinte la matière
      c = mix(uMoyAT, c, uContrasteAT);                                // contraste réglable
      // teinte : la couleur d'origine de l'objet colore la matière ; sinon couleur réelle de la matière
      c = (uTeinteAT > 0.5) ? c / max(uMoyAT, vec3(0.001)) : c;
      if (uModeAT > 1.5) {
        vec2 q = vWPosAT.xz;
        float m1 = bruitAT(q / 11.0 + vWPosAT.y / 23.0), m2 = bruitAT(q / 47.0 + 3.7);
        c *= (0.90 + 0.20 * m2) * (0.95 + 0.10 * m1);
        vec2 ilot = floor(q / 13.0);
        float h1 = hashAT(ilot), h2 = hashAT(ilot + 17.0);
        c *= (0.93 + 0.14 * h2) * (1.0 + (h1 - 0.5) * vec3(0.10, 0.03, -0.08));
        float mur = 1.0 - abs(nWAT.y);
        float pied = (1.0 - smoothstep(0.0, 2.5, vWPosAT.y - uSolAT)) * mur;
        float coul = smoothstep(0.62, 0.95, bruitAT(vec2((vWPosAT.x + vWPosAT.z) * 2.5, vWPosAT.y * 0.12))) * mur;
        c *= 1.0 - uVieilAT * (0.30 * pied + 0.18 * coul);
        rAT = min(1.0, rAT + 0.05 * uVieilAT * pied);
      }
      vec3 base = (uTeinteAT > 0.5) ? diffuseColor.rgb : vec3(1.0);
      diffuseColor.rgb = base * c * mix(1.0, ao, 0.7);
    }
  `;

  function TexturesAT(T, base = BASE) {
    const charge = new T.TextureLoader(); charge.setCrossOrigin('anonymous');
    const cache = {}, liste = [];
    const etat = { mode: { value: 2 }, catalogue: null, base };

    function texture(url, srgb) {
      if (cache[url]) return cache[url];
      const t = charge.load(base + url);
      t.wrapS = t.wrapT = T.RepeatWrapping;
      t.anisotropy = 8;
      if (srgb) t.colorSpace = T.SRGBColorSpace;
      return (cache[url] = t);
    }

    async function charger() {
      const r = await fetch(base + 'catalogue.json', { cache: 'no-cache' });
      if (!r.ok) throw new Error('catalogue.json introuvable (' + r.status + ')');
      etat.catalogue = await r.json();
      return etat.catalogue;
    }

    function appliquer(mat, id, o = {}) {
      const m = etat.catalogue.materiaux.find(x => x.id === id);
      if (!m) { console.warn('Matière inconnue :', id); return mat; }
      const u = {
        tCouleurAT: { value: texture(m.cartes.couleur, true) },
        tNormaleAT: { value: texture(m.cartes.normale) },
        tRugAT: { value: texture(m.cartes.rugosite) },
        tAoAT: { value: texture(m.cartes.ao) },
        uDimAT: { value: new T.Vector2(...m.dimensions_m) },
        uMoyAT: { value: new T.Vector3(...m.moyenne_lineaire) },
        uModeAT: etat.mode,
        uAntiRepAT: { value: m.antirepetition === 'stochastique' ? 1 : 0 },
        uVieilAT: { value: o.vieillissement ?? 0.4 },
        uSolAT: { value: o.sol ?? 0 },
        uForceNAT: { value: o.relief ?? 1 },
        uEchelleAT: { value: o.echelle ?? 1 },
        uContrasteAT: { value: o.contraste ?? 0.55 },
        uToitUniAT: { value: o.toit === 'uni' ? 1 : 0 },
        uTeinteAT: { value: o.teinte === false ? 0 : 1 },
      };
      const avant = mat.onBeforeCompile;
      mat.onBeforeCompile = (sh, r) => {
        avant?.(sh, r);
        Object.assign(sh.uniforms, u);
        sh.vertexShader = 'varying vec3 vWPosAT;\n' + sh.vertexShader.replace('#include <project_vertex>',
          '#include <project_vertex>\n vWPosAT = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        let f = GLSL_COMMUN + sh.fragmentShader.replace('#include <map_fragment>', GLSL_COULEUR);
        f = f.replace('#include <roughnessmap_fragment>',
          '#include <roughnessmap_fragment>\n if (uModeAT > 0.5) roughnessFactor = rAT;');
        f = f.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          if (uModeAT > 0.5) {
            vec3 nV = normalize((viewMatrix * vec4(normalize(mix(nWAT, nTexAT, uForceNAT)), 0.0)).xyz);
            normal = nV;
          }`);
        sh.fragmentShader = f;
      };
      const cle = mat.customProgramCacheKey?.bind(mat);
      mat.customProgramCacheKey = () => (cle ? cle() : '') + '|AT';
      mat.needsUpdate = true;
      liste.push({ mat, id, u });
      return mat;
    }

    return {
      charger, appliquer, etat,
      mode(n) { if (n !== undefined) etat.mode.value = n; return etat.mode.value; },
      materiaux: () => etat.catalogue?.materiaux ?? [],
    };
  }

  global.TexturesAT = TexturesAT;
})(typeof window !== 'undefined' ? window : globalThis);
