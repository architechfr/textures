"""Générateur procédural — Gazon (vue de dessus, pelouse entretenue).

Usage : python outils/herbe.py <dossier_sortie> [graine]
"""
import sys
import numpy as np
import cv2
from commun import bruit, ecrire

LARGEUR_M = 1.0
N = 2048
BRINS_PAR_M2 = 260000
LONGUEUR_M = (0.012, 0.035)
LARGEUR_BRIN_PX = (2, 4)
TERRE = np.array([62, 52, 36], np.float32)

PX = N / LARGEUR_M
graine = int(sys.argv[2]) if len(sys.argv) > 2 else 9
rng = np.random.default_rng(graine)
B = lambda e, p=1.0: bruit(rng, N, e, p)

pad = int(LONGUEUR_M[1] * PX) + 4
M = N + 2 * pad
col = np.zeros((M, M, 3), np.float32)
haut = np.zeros((M, M), np.float32)

zones = B(160, 1.5)       # zones plus sèches / plus vertes
densite = B(60, 1.2)
n = int(BRINS_PAR_M2 * LARGEUR_M ** 2)
x = rng.uniform(0, N, n); y = rng.uniform(0, N, n)
zi = zones[y.astype(int), x.astype(int)]
di = densite[y.astype(int), x.astype(int)]
garde = rng.random(n) < (0.55 + 0.45 * di)
x, y, zi = x[garde], y[garde], zi[garde]
n = len(x)
ang = rng.uniform(0, 2 * np.pi, n)
lon = rng.uniform(*LONGUEUR_M, n) * PX
h0 = rng.uniform(0.3, 1.0, n)  # hauteur du brin (ordre de tracé)
ordre = np.argsort(h0)
# palette : vert franc -> vert jaune selon la zone
v = np.stack([
    rng.normal(58, 10, n) + 40 * zi,
    rng.normal(108, 14, n) + 22 * zi,
    rng.normal(38, 8, n) + 8 * zi], 1)
sec = rng.random(n) < 0.04  # quelques brins secs
v[sec] = [150, 140, 95]

for i in ordre:
    c = (v[i] * (0.65 + 0.45 * h0[i])).tolist()  # brins hauts plus clairs
    w = int(rng.integers(*LARGEUR_BRIN_PX))
    # copies décalées pour les brins proches des bords (raccord)
    dxs = [0] + ([N] if x[i] < pad else []) + ([-N] if x[i] > N - pad else [])
    dys = [0] + ([N] if y[i] < pad else []) + ([-N] if y[i] > N - pad else [])
    for ox in dxs:
        for oy in dys:
            x0, y0 = x[i] + pad + ox, y[i] + pad + oy
            x1, y1 = x0 + np.cos(ang[i]) * lon[i], y0 + np.sin(ang[i]) * lon[i]
            p0 = (int(x0 * 4), int(y0 * 4)); p1 = (int(x1 * 4), int(y1 * 4))
            cv2.line(col, p0, p1, c, w, cv2.LINE_AA, shift=2)
            cv2.line(haut, p0, p1, float(h0[i]), w, cv2.LINE_AA, shift=2)

col = col[pad:pad + N, pad:pad + N].copy()
haut = haut[pad:pad + N, pad:pad + N].copy()
vide = (haut <= 0.01)
terre = TERRE * (0.8 + 0.4 * B(3, 0.5))[..., None]
col[vide] = terre[vide]
col *= (0.88 + 0.2 * B(40, 1.2))[..., None]

rug = 0.75 + 0.15 * (1 - haut)
ecrire(sys.argv[1], col, haut, rug, force=3.0, ao_rayon=3, ao_gain=2.5)
