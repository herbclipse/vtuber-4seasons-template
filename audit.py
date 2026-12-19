"""Layer audit: each layer on a contrasting background + rest-pose composite diffed against the source art."""
import sys, os
import numpy as np
from PIL import Image
o = os.path.expanduser('~/.hermes/cache/scratch/')
L = 'layers/'
order = ['hair_back','body','outfit_spring','face_base','blush_L','blush_R','sclera_L','sclera_R','iris_L','iris_R','eyelash_L','eyelash_R','eyebrow_L','eyebrow_R','nose','mouth_closed','hair_front','ear_L','ear_R']
def comp(skip=()):
    c = Image.new('RGBA', (1024,1024), (255,255,255,255))
    for n in order:
        if n in skip: continue
        c.alpha_composite(Image.open(L+n+'.png').convert('RGBA'))
    return c.convert('RGB')
c = comp()
c.save(o+'rest.png')
src = Image.open('vtuber_base.jpg').convert('RGB')
d = np.abs(np.array(c).astype(int)-np.array(src).astype(int)).max(axis=2)
Image.fromarray(np.clip(d*3,0,255).astype('uint8')).crop((250,120,774,760)).save(o+'diff.png')
# overlap audit: pixels of dark ink present in >1 layer
ink = {}
for n in ['face_base','hair_front','ear_L','ear_R','eyelash_L','eyelash_R','eyebrow_L','eyebrow_R','nose','mouth_closed','body']:
    a = np.array(Image.open(L+n+'.png').convert('RGBA')); l = a[:,:,:3].mean(axis=2)
    ink[n] = (a[:,:,3] > 128) & (l < 90)
names = list(ink)
for i in range(len(names)):
    for j in range(i+1, len(names)):
        k = int((ink[names[i]] & ink[names[j]]).sum())
        if k > 20: print('INK OVERLAP', names[i], names[j], k)
# each layer on magenta/teal alternating
for grp, nm in [(['hair_front','face_base'],'a'),(['hair_back','ear_L','ear_R'],'b')]:
    pass
sheet = Image.new('RGB', (3*520, 2*520))
for i, n in enumerate(['hair_front','face_base','hair_back','body','ear_L','nose']):
    bg = Image.new('RGBA',(1024,1024),(90,200,150,255) if i%2==0 else (235,150,200,255)); bg.alpha_composite(Image.open(L+n+'.png').convert('RGBA'))
    sheet.paste(bg.convert('RGB').crop((250,120,774,760)).resize((520,520*640//524)).crop((0,0,520,520)), ((i%3)*520,(i//3)*520))
sheet.save(o+'layers_sheet.png')
