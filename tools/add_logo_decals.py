# 2) add decal meshes (offset copies) with RGBA logo textures to the built GLB
import sys,io,numpy as np
sys.path.insert(0,'/home/claude/dpc/tools')
from glbio import *
from PIL import Image
src,dst=sys.argv[1],sys.argv[2]
J,B=load(src)
def add_png(path):
    b=io.BytesIO();Image.open(path).save(b,'PNG');b=b.getvalue()
    while len(B)%4:B.append(0)
    J['bufferViews'].append({'buffer':0,'byteOffset':len(B),'byteLength':len(b)});B.extend(b)
    J['images'].append({'bufferView':len(J['bufferViews'])-1,'mimeType':'image/png','name':path.rsplit('.',1)[0]})
    J['textures'].append({'source':len(J['images'])-1});return len(J['textures'])-1
def decal(mesh_name,newname,matname,png,rgb,off,uvsel=None):
    mi=[i for i,m in enumerate(J['meshes']) if m['name']==mesh_name][0];pr=J['meshes'][mi]['primitives'][0];A=pr['attributes']
    P=rd(J,B,A['POSITION']).astype(float);N=rd(J,B,A['NORMAL']).astype(float);U=rd(J,B,A['TEXCOORD_0']).astype(float);I=rd(J,B,pr['indices']).reshape(-1,3)
    if 'KHR_mesh_quantization' in str(J.get('extensionsUsed',[])) : pass
    if uvsel is not None:
        u0,u1,v0,v1=uvsel;c=U[I].mean(1);I=I[(c[:,0]>u0)&(c[:,0]<u1)&(c[:,1]>v0)&(c[:,1]<v1)]
    vs=np.unique(I);remap=-np.ones(len(P),int);remap[vs]=np.arange(len(vs))
    P2=P[vs]+N[vs]*off;F=remap[I]
    t=add_png(png)
    J['materials'].append({'name':matname,'pbrMetallicRoughness':{'baseColorTexture':{'index':t},'baseColorFactor':[(c/255)**2.2 for c in rgb]+[1],'metallicFactor':0,'roughnessFactor':0.8},'alphaMode':'MASK','alphaCutoff':0.4})
    J['meshes'].append({'name':newname,'primitives':[{'attributes':{'POSITION':add(J,B,P2.astype(np.float32),'VEC3',target=34962),'NORMAL':add(J,B,N[vs].astype(np.float32),'VEC3',target=34962),'TEXCOORD_0':add(J,B,U[vs].astype(np.float32),'VEC2',target=34962)},'indices':add(J,B,F.astype(np.uint32).ravel(),'SCALAR',5125,34963),'material':len(J['materials'])-1}]})
    # node: copy transform of the node using the source mesh, attach to same parent
    ni=[i for i,n in enumerate(J['nodes']) if n.get('mesh')==mi][0];n=J['nodes'][ni]
    nn={k:v for k,v in n.items() if k in ('matrix','translation','rotation','scale')};nn.update(name=newname,mesh=len(J['meshes'])-1)
    J['nodes'].append(nn);k=len(J['nodes'])-1
    par=[p for p in J['nodes'] if ni in p.get('children',[])]
    if par: par[0]['children'].append(k)
    else: J['scenes'][J.get('scene',0)]['nodes'].append(k)
    print(newname,len(vs),'verts',len(F),'tris')
decal('中底','鞋墊logo','logo__sockliner','sockliner_logo.png',(70,70,70),0.02,uvsel=(0.0,0.30,0.30,0.70))
decal('鞋舌标','鞋舌標logo','logo__tongue','tongue_logo.png',(30,30,30),0.012)
save(J,B,dst)
