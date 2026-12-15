"""Vertex-clustering decimation for very dense meshes with no UVs (e.g. embossed heel labels).
Drops UVs, recomputes smooth normals.
usage: python3 cluster_decimate.py in.glb out.glb mesh=cell_cm [mesh=cell_cm ...]
"""
import sys, numpy as np, glbio

def main(src, dst, specs):
    J, B = glbio.load(src)
    for s in specs:
        name, cell = s.split('='); cell = float(cell)
        for m in J['meshes']:
            if m['name'] != name: continue
            p = m['primitives'][0]; A = p['attributes']
            P = glbio.rd(J, B, A['POSITION']).astype(float); I = glbio.rd(J, B, p['indices']).reshape(-1, 3).astype(np.int64)
            q = np.floor((P - P.min(0)) / cell).astype(np.int64)
            _, cid = np.unique(q, axis=0, return_inverse=True); cid = cid.ravel(); n = cid.max() + 1
            V = np.zeros((n, 3)); np.add.at(V, cid, P); V /= np.bincount(cid, minlength=n)[:, None]
            F = cid[I]; keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F = F[keep]
            _, ui = np.unique(np.sort(F, 1), axis=0, return_index=True); F = F[np.sort(ui)]
            fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            N = np.zeros_like(V)
            for k in range(3): np.add.at(N, F[:, k], fn)
            N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
            m['primitives'] = [dict(p, attributes={'POSITION': glbio.add(J, B, V.astype(np.float32), 'VEC3', target=34962),
                                                     'NORMAL': glbio.add(J, B, N.astype(np.float32), 'VEC3', target=34962)},
                                    indices=glbio.add(J, B, F.astype(np.uint32).ravel(), 'SCALAR', 5125, 34963))]
            print(f'{name}: {len(P)} -> {len(V)} verts, {len(I)} -> {len(F)} tris')
    glbio.save(J, B, dst)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
