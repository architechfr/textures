"""Générateur procédural — Pierre de taille calcaire, appareil réglé.

Produit 4 cartes PBR raccordables (couleur, normale OpenGL, rugosité, AO)
couvrant une surface réelle de LARGEUR_M x HAUTEUR_M.

Usage : python outils/pierre_taille.py <dossier_sortie> [graine]
"""
import sys, json, os
import numpy as np
import cv2

# ---------- Paramètres physiques ----------
LARGEUR_M = 2.4      # largeur réelle couverte par la texture
HAUTEUR_M = 2.4
N = 2048             # résolution (px)
ASSISE_M = 0.30      # hauteur d'une assise
BLOC_MIN_M, BLOC_MAX_M = 0.55, 1.10
JOINT_M = 0.010      # joint de 1 cm
CHANFREIN_M = 0.022  # arrondi des arêtes
TEINTE = np.array([224, 214, 192], np.float32)  # calcaire beige (RVB)
MORTIER = np.array([200, 194, 180], np.float32)

PX = N / LARGEUR_M
graine = int(sys.argv[2]) if len(sys.argv) > 2 else 7
rng = np.random.default_rng(graine)


def bruit(echelle_px, puissance=1.0):
    """Bruit raccordable (filtrage fréquentiel), normalisé 0..1."""
    w = rng.standard_normal((N, N)).astype(np.float32)
    f = np.fft.fftfreq(N)
    r = np.sqrt(f[None, :] ** 2 + f[:, None] ** 2)
    r[0, 0] = 1
    filtre = np.exp(-(r * echelle_px) ** 2) / r ** puissance
    filtre[0, 0] = 0
    b = np.real(np.fft.ifft2(np.fft.fft2(w) * filtre)).astype(np.float32)
    b -= b.min(); b /= b.max()
    return b


# ---------- Appareil (rangs et blocs) ----------
n_rangs = round(HAUTEUR_M / ASSISE_M)
rang_px = N / n_rangs
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)

# Perturbation des bords (arêtes épaufrées)
pert = (bruit(6, 0.5) - 0.5) * 0.010 * PX

id_bloc = np.zeros((N, N), np.int32)
dist = np.zeros((N, N), np.float32)
for r in range(n_rangs):
    y0, y1 = r * rang_px, (r + 1) * rang_px
    # partition de la largeur en blocs
    largeurs = []
    reste = LARGEUR_M
    while reste > BLOC_MAX_M:
        w = rng.uniform(BLOC_MIN_M, min(BLOC_MAX_M, reste - BLOC_MIN_M))
        largeurs.append(w); reste -= w
    largeurs.append(reste)
    bords = np.concatenate([[0], np.cumsum(largeurs)]) * PX
    decal = rng.uniform(0, N)
    sel = (yy >= y0) & (yy < y1)
    xs = (xx[sel] - decal) % N
    k = np.searchsorted(bords, xs, side="right") - 1
    dx = np.minimum(xs - bords[k], bords[k + 1] - xs)
    dy = np.minimum(yy[sel] - y0, y1 - yy[sel])
    id_bloc[sel] = r * 100 + k
    dist[sel] = np.minimum(dx, dy)

dist = dist + pert
demi_joint = JOINT_M * PX / 2
est_pierre = np.clip((dist - demi_joint) / 1.5, 0, 1)
t = np.clip((dist - demi_joint) / (CHANFREIN_M * PX), 0, 1)
chanfrein = t * t * (3 - 2 * t)

# ---------- Valeurs par bloc ----------
ids = np.unique(id_bloc)
lut_teinte = {i: rng.normal(0, 1) for i in ids}  # chaud/froid
lut_angle = {i: rng.uniform(-0.6, 0.6) for i in ids}  # orientation de la taille
lut_clair = {i: rng.normal(1.0, 0.035) for i in ids}
idx = np.searchsorted(ids, id_bloc)
t_bloc = np.array([lut_teinte[i] for i in ids], np.float32)[idx]
a_bloc = np.array([lut_angle[i] for i in ids], np.float32)[idx]
c_bloc = np.array([lut_clair[i] for i in ids], np.float32)[idx]
# accidents : blocs remplacés (pierre neuve, plus claire) et blocs encrassés
REMPLACES, ENCRASSES = 0.08, 0.10
etat = rng.choice([0, 1, 2], len(ids), p=[1 - REMPLACES - ENCRASSES, REMPLACES, ENCRASSES])[idx]
neuf = (etat == 1).astype(np.float32)
sale = (etat == 2).astype(np.float32)

# ---------- Hauteur ----------
grain = bruit(1.2, 0.3)
moyen = bruit(10, 1.0)
large = bruit(120, 1.4)
pores = (bruit(0.7, 0.0) > 0.86).astype(np.float32)  # petits trous (calcaire coquillier)
pores = cv2.GaussianBlur(pores, (0, 0), 0.8)

# traces de taille (layage) : fines stries, orientation propre à chaque bloc
periode = 0.006 * PX
stries = 0.5 + 0.5 * np.sin((xx * np.sin(a_bloc) + yy * np.cos(a_bloc)) / periode * 2 * np.pi + 6 * moyen)
stries = stries * (0.6 + 0.4 * bruit(4, 0.5))
# épaufrures : éclats près des arêtes
eclat = np.clip((bruit(14, 1.0) - 0.74) * 7, 0, 1) * (1 - chanfrein) ** 0.5
h_pierre = 0.55 + 0.30 * chanfrein + 0.06 * moyen + 0.05 * grain + 0.025 * stries - 0.06 * pores * (1 - neuf) - 0.14 * eclat
h_mortier = 0.15 + 0.06 * grain
hauteur = h_mortier * (1 - est_pierre) + h_pierre * est_pierre

# ---------- Couleur ----------
taches = bruit(60, 1.2)
coulures = cv2.GaussianBlur(bruit(3, 0.5), (0, 0), sigmaX=1, sigmaY=40)  # trainées verticales
coul = TEINTE[None, None, :] * c_bloc[..., None]
coul += t_bloc[..., None] * np.array([4, 1.5, -3], np.float32)
coul *= (0.93 + 0.12 * large)[..., None]
coul *= (0.96 + 0.06 * moyen)[..., None]
coul *= (0.94 + 0.10 * grain)[..., None]
coul *= (1 - 0.06 * np.clip(taches - 0.55, 0, 1) * 3)[..., None]
coul *= (1 - 0.04 * coulures)[..., None]
coul *= (1 - 0.22 * pores * (1 - neuf))[..., None]
coul *= (1 + 0.07 * neuf)[..., None]
coul = coul * (1 - 0.14 * sale[..., None]) + sale[..., None] * np.array([-4, -2, 3], np.float32)
coul *= (1 + 0.06 * eclat)[..., None]
coul_m = MORTIER[None, None, :] * (0.92 + 0.12 * grain)[..., None]
couleur = coul_m * (1 - est_pierre[..., None]) + coul * est_pierre[..., None]
couleur = np.clip(couleur, 0, 255).astype(np.uint8)

# ---------- Normale (OpenGL, Y+) ----------
force = 4.0
hx = (np.roll(hauteur, -1, 1) - np.roll(hauteur, 1, 1)) * 0.5 * force * (N / 1024)
hy = (np.roll(hauteur, -1, 0) - np.roll(hauteur, 1, 0)) * 0.5 * force * (N / 1024)
nrm = np.dstack([-hx, hy, np.ones_like(hx)])
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
normale = ((nrm * 0.5 + 0.5) * 255).astype(np.uint8)

# ---------- Rugosité ----------
rug = (0.78 + 0.10 * grain - 0.05 * moyen) * est_pierre + (0.95) * (1 - est_pierre)
rugosite = np.clip(rug * 255, 0, 255).astype(np.uint8)

# ---------- Occlusion ambiante ----------
flou = cv2.GaussianBlur(np.pad(hauteur, 64, mode="wrap"), (0, 0), 10)[64:-64, 64:-64]
ao = np.clip(1 - np.clip(flou - hauteur, 0, 1) * 4.0, 0, 1)
ao = (np.clip(ao, 0.35, 1) * 255).astype(np.uint8)

# ---------- Écriture ----------
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
cv2.imwrite(f"{out}/couleur.jpg", couleur[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(f"{out}/normale.jpg", normale[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
cv2.imwrite(f"{out}/rugosite.jpg", rugosite, [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(f"{out}/ao.jpg", ao, [cv2.IMWRITE_JPEG_QUALITY, 90])
print("ok", out)
