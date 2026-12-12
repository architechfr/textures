"""Générateur procédural — Pavés de granit (pavage parisien en rangées).

Usage : python outils/paves_granit.py <dossier_sortie> [graine]
"""
import sys
import numpy as np
import cv2
from commun import bruit, ecrire

LARGEUR_M = 1.2
N = 2048
RANG_M = 0.14                 # largeur d'une rangée de pavés
PAVE_MIN_M, PAVE_MAX_M = 0.11, 0.18
JOINT_M = 0.012
BOMBE_M = 0.03
GRANIT = np.array([138, 136, 134], np.float32)
SABLE = np.array([118, 108, 92], np.float32)

PX = N / LARGEUR_M
graine = int(sys.argv[2]) if len(sys.argv) > 2 else 3
rng = np.random.default_rng(graine)
B = lambda e, p=1.0: bruit(rng, N, e, p)

n_rangs = round(LARGEUR_M / RANG_M)
rang_px = N / n_rangs
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
# rangées légèrement ondulées
yy_o = yy + (B(200, 1.5) - 0.5) * 0.02 * PX
yy_o %= N

id_p = np.zeros((N, N), np.int32)
dist = np.zeros((N, N), np.float32)
for r in range(n_rangs):
    y0, y1 = r * rang_px, (r + 1) * rang_px
    larg, reste = [], LARGEUR_M
    while reste > PAVE_MAX_M + PAVE_MIN_M:
        w = rng.uniform(PAVE_MIN_M, PAVE_MAX_M); larg.append(w); reste -= w
    larg += [reste / 2, reste / 2] if reste > PAVE_MAX_M else [reste]
    bords = np.concatenate([[0], np.cumsum(larg)]) * PX
    dec = rng.uniform(0, N)
    sel = (yy_o >= y0) & (yy_o < y1)
    xs = (xx[sel] - dec) % N
    k = np.searchsorted(bords, xs, side="right") - 1
    dx = np.minimum(xs - bords[k], bords[k + 1] - xs)
    dy = np.minimum(yy_o[sel] - y0, y1 - yy_o[sel])
    id_p[sel] = r * 100 + k
    dist[sel] = np.minimum(dx, dy)

dist += (B(8, 0.6) - 0.5) * 0.008 * PX  # arêtes usées
demi = JOINT_M * PX / 2 * (0.8 + 0.5 * B(30, 0.8))
est = np.clip((dist - demi) / 2.0, 0, 1)
t = np.clip((dist - demi) / (BOMBE_M * PX), 0, 1)
bombe = np.sqrt(t * (2 - t))

ids = np.unique(id_p); idx = np.searchsorted(ids, id_p)
clair = rng.normal(1.0, 0.07, len(ids)).astype(np.float32)[idx]
chaud = rng.normal(0, 1, len(ids)).astype(np.float32)[idx]
etat = rng.choice([0, 1, 2], len(ids), p=[0.86, 0.08, 0.06])
rose = (etat == 1).astype(np.float32)[idx]      # pavé de remplacement en granit rosé
sombre = (etat == 2).astype(np.float32)[idx]    # pavé de remplacement sombre
affaisse = rng.uniform(0, 1, len(ids)).astype(np.float32)[idx] ** 6

grain = B(0.9, 0.2)
moyen = B(6, 1.0)
large = B(150, 1.4)
# cristaux du granit : points noirs (mica), blancs (quartz), rosés (feldspath)
cn = (B(1.0, 0.0) > 0.78).astype(np.float32)
cb = (B(1.0, 0.0) > 0.80).astype(np.float32)
cr = (B(1.3, 0.0) > 0.83).astype(np.float32)

coul = GRANIT * clair[..., None] + chaud[..., None] * np.array([4, 2, 0], np.float32)
coul += rose[..., None] * np.array([12, 3, -3], np.float32)
coul *= (1 - 0.25 * sombre)[..., None]
coul = coul * (1 - 0.45 * cn)[..., None] + cb[..., None] * 45 + cr[..., None] * np.array([28, 12, 6], np.float32)
coul *= (0.92 + 0.12 * moyen)[..., None] * (0.90 + 0.16 * large)[..., None]
poli = bombe ** 3  # sommets polis par le passage : plus clairs et lisses
coul *= (1 + 0.06 * poli)[..., None]
coul *= (1 - 0.15 * (1 - bombe))[..., None]  # encrassement des bords
sable = SABLE * (0.8 + 0.3 * grain)[..., None] * (0.9 + 0.15 * moyen)[..., None]
mousse = np.clip((B(25, 1.1) - 0.58) * 5, 0, 1) * (0.6 + 0.4 * grain)
sable = sable * (1 - mousse[..., None]) + mousse[..., None] * np.array([78, 92, 48], np.float32) * (0.8 + 0.4 * grain)[..., None]
couleur = sable * (1 - est[..., None]) + coul * est[..., None]

h_p = 0.5 + 0.35 * bombe + 0.04 * moyen + 0.02 * grain + 0.01 * (cb - cn) - 0.10 * affaisse
h_s = 0.12 + 0.10 * grain + 0.05 * moyen
hauteur = h_s * (1 - est) + h_p * est

rug = (0.70 - 0.25 * poli + 0.08 * grain) * est + 0.96 * (1 - est)
ecrire(sys.argv[1], couleur, hauteur, rug, force=4.0, ao_rayon=10)
