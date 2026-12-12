"""Aperçu de contrôle d'une matière : éclairage rasant, tuilage 2x2.
Usage : python outils/apercu.py <dossier_matiere>"""
import cv2, numpy as np, sys
d=sys.argv[1]
c=cv2.imread(d+'/couleur.jpg')[...,::-1].astype(np.float32)/255
n=cv2.imread(d+'/normale.jpg')[...,::-1].astype(np.float32)/255*2-1
ao=cv2.imread(d+'/ao.jpg',0).astype(np.float32)/255
r=cv2.imread(d+'/rugosite.jpg',0).astype(np.float32)/255
L=np.array([-0.6,0.55,0.58]);L/=np.linalg.norm(L)
dif=np.clip((n*L).sum(2),0,1)
H=L+np.array([0,0,1]);H/=np.linalg.norm(H)
spec=np.clip((n*H).sum(2),0,1)**(2/(r**4+1e-3))*(1-r)*0.4
img=c*(0.45*ao+0.75*dif)[...,None]+spec[...,None]
img=(np.clip(img,0,1)**(1/1.0)*255).astype(np.uint8)
t=np.tile(img,(2,2,1)); t=cv2.resize(t,(1600,1600),interpolation=cv2.INTER_AREA)
cv2.imwrite(d+'/apercu.jpg',t[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,88])
