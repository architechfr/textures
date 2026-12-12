"""Générateur procédural — Mur en moellons calcaires hourdés au mortier.

Pierres irrégulières (pavage de Voronoï raccordable, aplati en assises),
faces bombées, joints larges et beurrés.
4 cartes PBR raccordables : couleur, normale OpenGL, rugosité, AO.

Usage : python outils/moellons.py <dossier_sortie> [graine]
"""
import sys, os
import numpy as np
import cv2
from scipy.spatial import cKDTree

# ---------- Paramètres physiques ----------
LARGEUR_M = 2.4
HAUTEUR_M = 2.4
N = 2048
PIERRE_M = 0.32        # taille moyenne d'un moellon
APLATISSEMENT = 1.7    # moellons plus larges que hauts (lits horizontaux)
JOINT_M = 0.022        # largeur moyenne des joints
BOMBE_M = 0.05         # zone d'arrondi des faces
TEINTES = np.array([   # palette calcaire (RVB) : beige, ocre clair, gris, crème
    [212, 196, 166], [200, 178, 142], [190, 182, 166], [222, 210, 186], [196, 176, 146], [208, 192, 158]
], np.float32)
MORTIER = np.array([190, 182, 166], np.float32)

PX = N / LARGEUR_M
graine = int(sys.argv[2]) if len(sys.argv) > 2 else 11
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


# ---------- Germes des pierres (en assises irrégulières) ----------
pas_y = PIERRE_M / APLATISSEMENT * 1.15
n_rangs = max(1, round(HAUTEUR_M / pas_y))
pas_y = HAUTEUR_M / n_rangs
germes = []
for r in range(n_rangs):
    x = rng.uniform(0, LARGEUR_M)
    x0 = x
    while x < x0 + LARGEUR_M - PIERRE_M * 0.5:
        germes.append([x % LARGEUR_M, (r + 0.5 + rng.uniform(-0.25, 0.25)) * pas_y])
        x += PIERRE_M * rng.uniform(0.6, 1.5)
germes = np.array(germes) * PX
ng = len(germes)

# copies 3x3 pour le raccord
dec = np.array([[i * N, j * N] for i in (-1, 0, 1) for j in (-1, 0, 1)])
tous = (germes[None, :, :] + dec[:, None, :]).reshape(-1, 2)
ech = np.array([1.0, APLATISSEMENT])
arbre = cKDTree(tous * ech)

# coordonnées perturbées (contours irréguliers)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
dx_p = (bruit(70, 1.5) - 0.5) * 0.07 * PX + (bruit(6, 0.5) - 0.5) * 0.006 * PX
dy_p = (bruit(70, 1.5) - 0.5) * 0.07 * PX + (bruit(6, 0.5) - 0.5) * 0.006 * PX
pts = np.stack([(xx + dx_p).ravel(), (yy + dy_p).ravel()], 1) * ech
d, k = arbre.query(pts, k=2, workers=-1)
id_pierre = (k[:, 0] % ng).reshape(N, N)
bord = ((d[:, 1] - d[:, 0]) / 2).reshape(N, N).astype(np.float32)  # ~ distance au joint
bord /= APLATISSEMENT ** 0.5

# ---------- Masques ----------
largeur_joint = JOINT_M * PX * (0.7 + 0.6 * bruit(40, 0.8))
demi = largeur_joint / 2
est_pierre = np.clip((bord - demi) / 2.0, 0, 1)
t = np.clip((bord - demi) / (BOMBE_M * PX), 0, 1)
bombe = np.sqrt(t * (2 - t))  # profil arrondi

# ---------- Valeurs par pierre ----------
teinte_idx = rng.integers(0, len(TEINTES), ng)
clarte = rng.normal(1.0, 0.05, ng).astype(np.float32)
relief = rng.uniform(0.7, 1.2, ng).astype(np.float32)
c_pierre = TEINTES[teinte_idx][id_pierre]
c_pierre = c_pierre * clarte[id_pierre][..., None]
rel = relief[id_pierre]

# ---------- Hauteur ----------
grain = bruit(1.2, 0.3)
moyen = bruit(8, 1.0)
cassures = bruit(30, 1.2)  # facettes de cassure
large = bruit(150, 1.4)
pores = cv2.GaussianBlur((bruit(0.7, 0.0) > 0.85).astype(np.float32), (0, 0), 0.8)

h_pierre = 0.45 + 0.30 * bombe * rel + 0.10 * cassures + 0.06 * moyen + 0.04 * grain - 0.05 * pores
h_mortier = 0.12 + 0.08 * moyen + 0.06 * grain
hauteur = h_mortier * (1 - est_pierre) + h_pierre * est_pierre

# ---------- Couleur ----------
coul = c_pierre.copy()
coul *= (0.92 + 0.14 * large)[..., None]
coul *= (0.93 + 0.12 * moyen)[..., None]
coul *= (0.93 + 0.12 * grain)[..., None]
coul *= (0.95 + 0.08 * cassures)[..., None]
coul *= (1 - 0.25 * pores)[..., None]
salissure = np.clip(1 - bombe, 0, 1) * 0.10  # encrassement près des joints
coul *= (1 - salissure)[..., None]
coul_m = MORTIER[None, None, :] * (0.88 + 0.18 * grain)[..., None] * (0.95 + 0.08 * moyen)[..., None]
couleur = coul_m * (1 - est_pierre[..., None]) + coul * est_pierre[..., None]
couleur = np.clip(couleur, 0, 255).astype(np.uint8)

# ---------- Normale (OpenGL, Y+) ----------
force = 5.0
hx = (np.roll(hauteur, -1, 1) - np.roll(hauteur, 1, 1)) * 0.5 * force * (N / 1024)
hy = (np.roll(hauteur, -1, 0) - np.roll(hauteur, 1, 0)) * 0.5 * force * (N / 1024)
nrm = np.dstack([-hx, hy, np.ones_like(hx)])
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
normale = ((nrm * 0.5 + 0.5) * 255).astype(np.uint8)

# ---------- Rugosité ----------
rug = (0.80 + 0.10 * grain - 0.05 * bombe) * est_pierre + (0.94 + 0.04 * grain) * (1 - est_pierre)
rugosite = np.clip(rug * 255, 0, 255).astype(np.uint8)

# ---------- Occlusion ambiante ----------
flou = cv2.GaussianBlur(np.pad(hauteur, 64, mode="wrap"), (0, 0), 12)[64:-64, 64:-64]
ao = np.clip(1 - np.clip(flou - hauteur, 0, 1) * 4.0, 0.35, 1)
ao = (ao * 255).astype(np.uint8)

# ---------- Écriture ----------
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
cv2.imwrite(f"{out}/couleur.jpg", couleur[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(f"{out}/normale.jpg", normale[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
cv2.imwrite(f"{out}/rugosite.jpg", rugosite, [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(f"{out}/ao.jpg", ao, [cv2.IMWRITE_JPEG_QUALITY, 90])
print("ok", out)
