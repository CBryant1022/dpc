# 1) base textures without logos + RGBA logo layers (same UV layout)
import numpy as np,sys,io
from PIL import Image
def tint(im,rgb):
    c=Image.new('RGBA',im.size,rgb+(255,));c.putalpha(im.split()[3]);return c
def tv2uv(A): return np.ascontiguousarray(A[::-1,:].transpose(1,0,2))
logo=Image.open('ksp/offthewall.png').convert('RGBA');logo=logo.crop(logo.split()[3].getbbox())
# tongue label 3.16(z) x 3.89(x) top view
Wz,Hx=632,778;l=tint(logo,(255,255,255)).rotate(180,expand=True);l.thumbnail((int(Wz*.62),int(Hx*.5)),Image.LANCZOS)
T=Image.new('RGBA',(Wz,Hx),(255,255,255,0));T.alpha_composite(l,((Wz-l.width)//2,int(Hx*0.55)-l.height//2))
Image.fromarray(tv2uv(np.asarray(T))).save('tongue_logo.png')
Image.fromarray(tv2uv(np.asarray(Image.new('RGB',(Wz,Hx),(244,243,239))))).save('tongue_label.png')
# sockliner 9.26 x 26.37
Wz,Hx=372,1060;s=Image.open('ksp/sockliner.png').convert('RGBA');s=s.crop(s.split()[3].getbbox());s.thumbnail((int(Wz*.27),int(Hx*.2)),Image.LANCZOS)
T=Image.new('RGBA',(Wz,Hx),(255,255,255,0));T.alpha_composite(tint(s,(255,255,255)),((Wz-s.width)//2,int(Hx*.75)))
# 2x resolution for the logo layer
T2=T.resize((Wz*3,Hx*3),Image.LANCZOS)
s3=Image.open('ksp/sockliner.png').convert('RGBA');s3=s3.crop(s3.split()[3].getbbox());s3.thumbnail((int(Wz*3*.27),int(Hx*3*.2)),Image.LANCZOS)
T2=Image.new('RGBA',(Wz*3,Hx*3),(255,255,255,0));T2.alpha_composite(tint(s3,(255,255,255)),((Wz*3-s3.width)//2,int(Hx*3*.75)))
Image.fromarray(tv2uv(np.asarray(T2))).save('sockliner_logo.png')
Image.fromarray(tv2uv(np.asarray(Image.new('RGB',(Wz,Hx),(200,190,166))))).save('sockliner_tex.png')
print('textures ok')
