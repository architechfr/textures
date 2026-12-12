"""Fonctions communes aux générateurs de matières."""
import os
import numpy as np
import cv2


def bruit(rng, N, echelle_px, puissance=1.0):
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


def ecrire(out, couleur, hauteur, rugosite, force=4.0, ao_rayon=10, ao_gain=4.0):
    """Écrit couleur / normale (OpenGL) / rugosité / AO à partir de la hauteur (0..1)."""
    N = hauteur.shape[0]
    hx = (np.roll(hauteur, -1, 1) - np.roll(hauteur, 1, 1)) * 0.5 * force * (N / 1024)
    hy = (np.roll(hauteur, -1, 0) - np.roll(hauteur, 1, 0)) * 0.5 * force * (N / 1024)
    nrm = np.dstack([-hx, hy, np.ones_like(hx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    normale = ((nrm * 0.5 + 0.5) * 255).astype(np.uint8)
    p = ao_rayon * 6
    flou = cv2.GaussianBlur(np.pad(hauteur, p, mode="wrap"), (0, 0), ao_rayon)[p:-p, p:-p]
    ao = (np.clip(1 - np.clip(flou - hauteur, 0, 1) * ao_gain, 0.35, 1) * 255).astype(np.uint8)
    os.makedirs(out, exist_ok=True)
    c = np.clip(couleur, 0, 255).astype(np.uint8)
    cv2.imwrite(f"{out}/couleur.jpg", c[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(f"{out}/normale.jpg", normale[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(f"{out}/rugosite.jpg", np.clip(rugosite * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(f"{out}/ao.jpg", ao, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("ok", out)
