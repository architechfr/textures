"""Générateur procédural — Enrobé bitumineux (route, BBSG 0/10).

Usage : python outils/enrobe.py <dossier_sortie> [graine]
"""
import sys
import numpy as np
import cv2
from scipy.spatial import cKDTree
from commun import bruit, ecrire

LARGEUR_M = 1.0
N = 2048
GRANULAT_M = 0.007   # taille moyenne des gravillons
BITUME = np.array([66, 66, 68], np.float32)

PX = N / LARGEUR_M
graine = int(sys.argv[2]) if len(sys.argv) > 2 else 5
rng = np.random.default_rng(graine)
B = lambda e, p=1.0: bruit(rng, N, e, p)

# gravillons : cellules de Voronoï raccordables
n = int((LARGEUR_M / GRANULAT_M) ** 2 * 1.1)
g = rng.uniform(0, N, (n, 2))
dec = np.array([[i * N, j * N] for i in (-1, 0, 1) for j in (-1, 0, 1)])
arbre = cKDTree((g[None] + dec[:, None]).reshape(-1, 2))
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
w1 = (B(10, 1.2) - 0.5) * GRANULAT_M * PX * 0.8
w2 = (B(10, 1.2) - 0.5) * GRANULAT_M * PX * 0.8
d, k = arbre.query(np.stack([(xx + w1).ravel(), (yy + w2).ravel()], 1), k=2, workers=-1)
cell = (k[:, 0] % n).reshape(N, N)
bord = ((d[:, 1] - d[:, 0]) / 2).reshape(N, N).astype(np.float32)

taille = GRANULAT_M * PX
present = rng.random(n) < 0.88          # une partie des cellules = mastic bitumineux
present_c = present[cell]
retrait = taille * rng.uniform(0.03, 0.14, n).astype(np.float32)[cell]
est_g = np.clip((bord - retrait) / 1.5, 0, 1) * present_c
t = np.clip((bord - retrait) / (taille * 0.35), 0, 1)
dome = np.sqrt(t * (2 - t)) * present_c

ton = rng.choice([85, 105, 125, 145, 170], n, p=[0.2, 0.3, 0.28, 0.15, 0.07]).astype(np.float32)[cell]
grain = B(0.8, 0.2)
moyen = B(20, 1.0)
large = B(300, 1.5)

gravier = ton[..., None] * np.array([1.0, 0.99, 0.97], np.float32) * (0.9 + 0.2 * grain)[..., None]
gravier *= (0.75 + 0.35 * dome)[..., None]  # sommets usés plus clairs
bit = BITUME * (0.85 + 0.25 * grain)[..., None]
couleur = bit * (1 - est_g[..., None]) + gravier * est_g[..., None]
couleur *= (0.85 + 0.25 * large)[..., None] * (0.95 + 0.08 * moyen)[..., None]
# légères taches (huile, usure)
taches = np.clip(B(80, 1.3) - 0.62, 0, 1) * 2.5
couleur *= (1 - 0.18 * taches)[..., None]
# rapiéçages : zones rectangulaires d'enrobé plus récent (plus sombre, plus fin)
rapiece = np.zeros((N, N), np.float32)
for _ in range(rng.integers(1, 3)):
    w, h = rng.uniform(0.15, 0.45, 2) * N
    x0, y0 = rng.uniform(0, N, 2)
    dx = (xx - x0) % N; dy = (yy - y0) % N
    rapiece = np.maximum(rapiece, ((dx < w) & (dy < h)).astype(np.float32))
bord_r = rapiece - cv2.erode(np.pad(rapiece, 8, mode='wrap'), np.ones((9, 9), np.uint8))[8:-8, 8:-8]
couleur = couleur * (1 - 0.18 * rapiece[..., None]) - bord_r[..., None] * 12
# fissures : fines lignes sombres sinueuses
f = B(90, 1.4)
fissure = np.clip(1 - np.abs(f - 0.5) / 0.006, 0, 1) * (B(40, 1.0) > 0.55)
couleur *= (1 - 0.55 * fissure)[..., None]

hauteur = 0.25 + 0.10 * grain + 0.45 * dome * est_g * (1 - 0.6 * rapiece) + 0.05 * moyen - 0.15 * fissure
rug = (0.92 + 0.06 * grain) * (1 - est_g) + (0.80 + 0.1 * grain) * est_g
ecrire(sys.argv[1], couleur, hauteur, rug, force=3.0, ao_rayon=4, ao_gain=3.0)
