"""Split a sockliner logo baked into the base texture into its own recolorable decal layer, and/or swap the heel label image.
Works on a built (optimized, possibly quantized) GLB.
usage: python3 sockliner_logo_split.py in.glb out.glb [--heel new_heel_label.png] [--sock-mat inside__sockliner]
Adds material 'logo__sockliner' (alpha-masked, tint = logo colour) on an offset copy of the sockliner triangles under the logo.
"""
import sys,io,argparse,numpy as np,cv2
from PIL import Image
from glbio import load,save,rd,add
ap=argparse.ArgumentParser();ap.add_argument('src');ap.add_argument('dst');ap.add_argument('--heel');ap.add_argument('--sock-mat',default='inside__sockliner');ap.add_argument('--offset',type=float,default=0.02)
a=ap.parse_args();J,B=load(a.src)
def img_of(ti):
    bv=J['bufferViews'][J['images'][J['textures'][ti]['source']]['bufferView']];o=bv.get('byteOffset',0)
    return Image.open(io.BytesIO(bytes(B[o:o+bv['byteLength']])))
def put_img(im,fmt):
    b=io.BytesIO();im.save(b,fmt,**({'quality':90} if fmt=='JPEG' else {}));b=b.getvalue()
    while len(B)%4:B.append(0)
    J['bufferViews'].append({'buffer':0,'byteOffset':len(B),'byteLength':len(b)});B.extend(b)
    J['images'].append({'bufferView':len(J['bufferViews'])-1,'mimeType':'image/'+fmt.lower()})
    J['textures'].append({'source':len(J['images'])-1});return len(J['textures'])-1
mat=lambda n:[i for i,m in enumerate(J['materials']) if m['name']==n][0]
if a.heel:
    pb=J['materials'][mat('後跟標')]['pbrMetallicRoughness'];old=pb['baseColorTexture']
    pb['baseColorTexture']=dict(old,index=put_img(Image.open(a.heel).convert('RGB'),'JPEG'));print('heel label swapped')
mi=mat(a.sock_mat);pb=J['materials'][mi]['pbrMetallicRoughness'];bt=pb['baseColorTexture']
im=np.asarray(img_of(bt['index']).convert('RGB'));H,W=im.shape[:2]
bgm=cv2.medianBlur(im,51).astype(float);d=np.linalg.norm(im.astype(float)-bgm,axis=2)
alpha=np.clip((d-14)/26,0,1);alpha=cv2.GaussianBlur(alpha,(0,0),0.6)
seed=(d>45).astype(np.uint8);seed[:15,:]=seed[-15:,:]=0;seed[:,:15]=seed[:,-15:]=0
seed=cv2.morphologyEx(seed,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));seed=cv2.dilate(seed,np.ones((9,9),np.uint8))
n,lab,st,_=cv2.connectedComponentsWithStats(seed);big=1+np.argmax(st[1:,cv2.CC_STAT_AREA]);x,y,w,h=st[big,:4]
for k in range(1,n):
    X,Y,Wk,Hk,Ak=st[k]
    if Ak>30 and X<x+w+120 and X+Wk>x-120 and Y<y+h+120 and Y+Hk>y-120:
        x2,y2=max(x+w,X+Wk),max(y+h,Y+Hk);x,y=min(x,X),min(y,Y);w,h=x2-x,y2-y
keep=np.zeros(alpha.shape,bool);keep[max(0,y-45):y+h+45,max(0,x-45):x+w+45]=True
bgg=np.median(im[~keep],0);d2=np.linalg.norm(im.astype(float)-bgg,axis=2);alpha=np.clip((d2-22)/30,0,1)*keep;alpha=cv2.GaussianBlur(alpha.astype(np.float32),(0,0),0.6);m=alpha>0.5
ys,xs=np.where(m);print('logo px',m.sum(),'bbox',xs.min(),xs.max(),ys.min(),ys.max())
col=im[alpha>0.97].mean(0) if (alpha>0.97).any() else im[m].mean(0);print('logo colour',col.round())
md=cv2.dilate(m.astype(np.uint8),np.ones((7,7),np.uint8)).astype(bool)
dx=(w+90) if x+2*w+90<W else -(w+90)      # patch with fabric from beside the logo
src=np.roll(im,-dx,axis=1);base=im.copy();base[md]=src[md]
edge=cv2.dilate(md.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)&~cv2.erode(md.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
bl=cv2.GaussianBlur(base,(0,0),1.5);base[edge]=bl[edge]
pb['baseColorTexture']=dict(bt,index=put_img(Image.fromarray(base),'JPEG'))
logo=np.dstack([np.full((H,W,3),255,np.uint8),(alpha*255).astype(np.uint8)])
lt=put_img(Image.fromarray(logo,'RGBA'),'PNG')
print('UV dbg');u0,u1,v0,v1=(xs.min()-20)/W,(xs.max()+20)/W,(ys.min()-20)/H,(ys.max()+20)/H
for mesh_i,mesh in enumerate(list(J['meshes'])):
    for p in mesh['primitives']:
        if p.get('material')!=mi: continue
        A=p['attributes'];P=rd(J,B,A['POSITION']).astype(float);N=rd(J,B,A['NORMAL']).astype(float);U=rd(J,B,A['TEXCOORD_0']).astype(float);I=rd(J,B,p['indices']).reshape(-1,3).astype(np.int64)
        print('uv range',U.min(0).round(3),U.max(0).round(3),'logo uv',round(u0,3),round(u1,3),round(v0,3),round(v1,3))
        tu=U[I];tu=tu-np.floor(tu.mean(1,keepdims=True));lo_=tu.min(1);hi_=tu.max(1);sel=(hi_[:,0]>u0)&(lo_[:,0]<u1)&(hi_[:,1]>v0)&(lo_[:,1]<v1)
        if not sel.any(): continue
        I=I[sel];vs=np.unique(I);rm=-np.ones(len(P),np.int64);rm[vs]=np.arange(len(vs))
        ni=[i for i,n in enumerate(J['nodes']) if n.get('mesh')==mesh_i][0];nd=J['nodes'][ni]
        sc=np.linalg.norm(np.array(nd['matrix'][:3])) if 'matrix' in nd else (nd.get('scale',[1,1,1])[0])
        Nn=N/np.linalg.norm(N,axis=1,keepdims=True);P2=P[vs]+Nn[vs]*a.offset/sc
        newm={'name':'logo__sockliner','pbrMetallicRoughness':{'baseColorTexture':{k:v for k,v in bt.items() if k!='index'}|{'index':lt},'baseColorFactor':[float((x/255)**2.2) for x in col]+[1],'metallicFactor':0,'roughnessFactor':0.85},'alphaMode':'MASK','alphaCutoff':0.45,'doubleSided':True}
        J['materials'].append(newm)
        J['meshes'].append({'name':'sockliner_logo','primitives':[{'attributes':{'POSITION':add(J,B,P2.astype(np.float32),'VEC3',target=34962),'NORMAL':add(J,B,Nn[vs].astype(np.float32),'VEC3',target=34962),'TEXCOORD_0':add(J,B,U[vs].astype(np.float32),'VEC2',target=34962)},'indices':add(J,B,rm[I].astype(np.uint32).ravel(),'SCALAR',5125,34963),'material':len(J['materials'])-1}]})
        nn={k:v for k,v in nd.items() if k in ('matrix','translation','rotation','scale')};nn.update(name='sockliner_logo',mesh=len(J['meshes'])-1);J['nodes'].append(nn);k=len(J['nodes'])-1
        par=[q for q in J['nodes'] if ni in q.get('children',[])]
        (par[0]['children'] if par else J['scenes'][J.get('scene',0)]['nodes']).append(k)
        print('decal',len(vs),'verts',len(I),'tris')
for e in ('KHR_texture_transform',):
    pass
save(J,B,a.dst)
