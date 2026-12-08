"""Rotate UV islands of given meshes so the texture direction matches the panel's main island.
Fixes bands where one island (e.g. a heel strip) is laid out 90deg rotated, so the weave runs the other way.
usage: python3 align_uv_islands.py in.glb out.glb mesh1,mesh2 [min_deg=20]
"""
import sys,numpy as np,glbio
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def tangent_angles(P,U,I):
    a=P[I];u=U[I]
    dp1=a[:,1]-a[:,0];dp2=a[:,2]-a[:,0];du1=u[:,1]-u[:,0];du2=u[:,2]-u[:,0]
    det=du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0];ok=np.abs(det)>1e-14
    T=(dp1*du2[:,1:2]-dp2*du1[:,1:2])/np.where(ok,det,1)[:,None]
    Bt=(dp2*du1[:,0:1]-dp1*du2[:,0:1])/np.where(ok,det,1)[:,None]
    return T,Bt,ok

def main(src,dst,names,mind=20):
    J,B=glbio.load(src);names=set(names.split(','))
    for m in J['meshes']:
        if m['name'] not in names: continue
        for pr in m['primitives']:
            P=glbio.rd(J,B,pr['attributes']['POSITION']).astype(float)
            U=glbio.rd(J,B,pr['attributes']['TEXCOORD_0']).astype(float)
            I=glbio.rd(J,B,pr['indices']).reshape(-1,3).astype(np.int64)
            key=np.concatenate([np.round(P*1000),np.round(U*1e5)],1)
            _,wid=np.unique(key,axis=0,return_inverse=True);wid=wid.ravel();W=wid[I]
            n=wid.max()+1;e=np.concatenate([W[:,[0,1]],W[:,[1,2]],W[:,[2,0]]])
            g=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n))
            k,lab=connected_components(g,directed=False)
            T,Bt,ok=tangent_angles(P,U,I)
            Nf=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]);A=np.linalg.norm(Nf,axis=1)/2
            tl=lab[W[:,0]];areas=np.bincount(tl,A,k);main=int(np.argmax(areas))
            # reference: an up-ish world direction projected onto surface, measured in UV space per triangle
            def uvdir(sel):
                # direction in UV of world +Y (vertical) projected on surface: solve via T,Bt (dP/du,dP/dv)
                t=T[sel];b=Bt[sel];y=np.array([0,1.,0])
                M=np.stack([np.einsum('ij,ij->i',t,t),np.einsum('ij,ij->i',t,b),np.einsum('ij,ij->i',b,b)],1)
                r=np.stack([t@y,b@y],1);det=M[:,0]*M[:,2]-M[:,1]**2
                du=(M[:,2]*r[:,0]-M[:,1]*r[:,1])/np.where(np.abs(det)>1e-20,det,1)
                dv=(M[:,0]*r[:,1]-M[:,1]*r[:,0])/np.where(np.abs(det)>1e-20,det,1)
                w=A[sel];ang=np.arctan2(dv,du)
                return np.degrees(np.angle(np.sum(w*np.exp(1j*ang))))
            ref=uvdir(ok&(tl==main));U2=U.copy()
            for isl in range(k):
                s=ok&(tl==isl)
                if isl==main or areas[isl]<1e-6 or s.sum()<3: continue
                d=ref-uvdir(s);d=(d+180)%360-180
                q=round(d/90)*90  # snap to 90deg steps (weave is square)
                if abs(d)<mind or q==0 or abs(d-q)>20: continue
                vs=np.unique(I[tl==isl]);c=U[vs].mean(0);th=np.radians(q)
                R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
                U2[vs]=(U[vs]-c)@R.T+c
                print(f"{m['name']}: island {isl} area {areas[isl]:.1f} cm2 rotated {q} deg (measured {d:.0f})")
            ai=pr['attributes']['TEXCOORD_0']=glbio.add(J,B,U2.astype(np.float32),'VEC2')
    glbio.save(J,B,dst)

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]) if len(sys.argv)>4 else 20)
