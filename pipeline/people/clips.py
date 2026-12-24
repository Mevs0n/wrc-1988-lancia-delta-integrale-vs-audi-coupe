"""Movements of the Rocketbox avatars: turn of every bone and place of the hips, 15 a second.
   python3 clips.py <folder with *.fbx> <folder for c_*.npz>        needs bpy (pip install bpy)"""
import bpy, glob, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bones import BONES, PREFIX

SRC, OUT = sys.argv[1:3]
for f in sorted(glob.glob(SRC + '/*.fbx')):
    n=os.path.basename(f)[:-4]
    if os.path.exists(f'{OUT}/c_{n}.npz'): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); S=bpy.context.scene
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; r=a.animation_data.action.frame_range; N=min(int(r[1]),360); Q=[];P=[]
    for k in range(1,N+1,2):
        S.frame_set(k); W=a.matrix_world; q=[];
        for b in BONES: q.append(tuple((W@a.pose.bones[PREFIX + b].matrix).to_quaternion()))
        Q.append(q); P.append(tuple((W@a.pose.bones[PREFIX + 'Pelvis'].matrix).translation))
    np.savez(f'{OUT}/c_{n}.npz',q=np.array(Q,'f4'),p=np.array(P,'f4'),total=r[1]); print('CLIP',n,r[1],len(Q),flush=True)
