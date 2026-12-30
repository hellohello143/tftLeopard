"""Render local board-like model views with Blender's CPU renderer (no game assets bundled).
Run: blender -b -t 2 --python render_3d_references.py -- --key sett19
No use of live game or screen capture. Inputs are private, patch-pinned .glb models."""
import argparse, json, math, sys, time, hashlib
import numpy as np
from pathlib import Path
import bpy
from mathutils import Vector
PILOT_PATH=Path(__file__).resolve().parent
def configure():
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=12
    s.cycles.use_denoising=False
    s.render.threads_mode='FIXED'; s.render.threads=2
    s.render.resolution_x=128;s.render.resolution_y=128;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.film_transparent=True
    s.world=bpy.data.worlds.new('reference-world'); s.world.color=(.60,.60,.60)
    s.view_settings.view_transform='Standard'
    s.render.fps=30
    # Fixed lighting, not matching material shaders from live engine.
    for name,pos,energy,size in [('key',(3,-4,6),550,5),('fill',(-3,3,4),400,4),('rim',(2,4,5),300,3)]:
        dat=bpy.data.lights.new(name,'AREA');dat.energy=energy;dat.shape='DISK';dat.size=size
        ob=bpy.data.objects.new(name,dat);s.collection.objects.link(ob);ob.location=pos
        ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('reference-camera');cam=bpy.data.objects.new('reference-camera',data);s.collection.objects.link(cam);s.camera=cam
    data.type='ORTHO'
    return s,cam
def evaluated_bounds(model_key):
    depsgraph=bpy.context.evaluated_depsgraph_get(); pts=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.hide_render or not obj.name.lower().startswith(model_key.lower()):continue
        ob=obj.evaluated_get(depsgraph); pts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
    if not pts:raise RuntimeError('no source mesh vertices')
    a=np.asarray(pts,dtype=float)
    low,high=np.percentile(a,[2,98],axis=0);lo=Vector(low);hi=Vector(high)
    return lo,hi
def set_pose(s,which,frame):
    # Blender GLTF importer typically creates one animation NLA track per clip.
    # Keep unposed reference at frame 0, then pick an idle/attack track if named.
    selected=[]
    for obj in s.objects:
        ad=obj.animation_data
        if not ad:continue
        tracks=list(ad.nla_tracks)
        for t in tracks:t.mute=True
        if ad.action:ad.action=None
        if which!='bind':
            q=[t for t in tracks if which.lower() in t.name.lower()]
            if q:
                t=min(q,key=lambda t:(not t.name.lower().endswith(which.lower()),len(t.name)));t.mute=False;selected.append(t.name)
    s.frame_set(frame)
    bpy.context.view_layer.update()
    return selected
def render_model(row,output,angles):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s,cam=configure()
    p=PILOT_PATH/'private/3d'/row['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
    bpy.ops.import_scene.gltf(filepath=str(p))
    # Import can create its own camera. Keep our fixed camera.
    s.camera=cam
    for obj in s.objects:
        if obj.type=='MESH' and not obj.name.lower().startswith(row['key'].lower()): obj.hide_render=True
    rows=[];start=time.time()
    for phase,pose,elev,az,frame in angles:
        chosen=set_pose(s,pose,frame)
        if pose!='bind' and not chosen:continue
        low,high=evaluated_bounds(row['key']);center=(low+high)*.5;diag=max((high-low).length,.01)
        e=math.radians(elev); a=math.radians(az)
        unit=Vector((math.cos(e)*math.sin(a),-math.cos(e)*math.cos(a),math.sin(e)))
        cam.location=center+unit*diag*2.5
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=diag*1.42;cam.data.clip_end=max(100,diag*8)
        f=output/f"{row['key']}__{phase}__{pose}__e{elev}__a{az}__f{frame}.png";s.render.filepath=str(f)
        bpy.ops.render.render(write_still=True)
        b=f.read_bytes()
        rows.append({'model_key':row['key'],'canonical_id':row['canonical_id'],'phase':phase,'pose_request':pose,'frame':frame,'animation_tracks':chosen,'elevation_deg':elev,'azimuth_deg':az,'resolution':[128,128],'file':f.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
    print('MODEL_DONE',row['key'],len(rows),'seconds',round(time.time()-start,2),flush=True)
    return rows
def main():
    cli=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    p=argparse.ArgumentParser();p.add_argument('--key',action='append');p.add_argument('--quick',action='store_true');p.add_argument('--full',action='store_true');p.add_argument('--compact',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--progress',action='store_true');p.add_argument('--quality-extra',action='store_true');args=p.parse_args(cli)
    if args.full and args.progress:
        rows=[json.loads(l) for l in (PILOT_PATH/'private/3d-full-progress.jsonl').read_text().splitlines() if l.strip()]
    else:
        rows=json.loads((PILOT_PATH/'private'/('3d-full-manifest.json' if args.full else '3d-pilot-manifest.json')).read_text())
    rows=[r for r in rows if 'sha256' in r]
    out=PILOT_PATH/'private'/'3d-dense-renders';out.mkdir(exist_ok=True)
    angles=[
      ('gallery','bind',35,0,0),('gallery','bind',35,90,0),('gallery','bind',35,180,0),('gallery','bind',35,270,0),
      ('gallery','idle',45,45,3),('gallery','idle',45,135,10),('gallery','idle',45,225,17),('gallery','idle',45,315,24),
      ('gallery','attack',40,30,5),('gallery','attack',50,210,18),
      ('heldout','idle',40,15,13),('heldout','attack',60,205,9),('heldout','idle',65,280,26)]
    if args.quick: angles=angles[:2]+angles[4:5]
    if args.quality_extra: angles=[('gallery','bind',55,20,0),('gallery','bind',55,200,0)]
    for row in rows:
        if args.key and row['key'] not in args.key:continue
        mf=out/f"manifest-{row['key']}.json"
        if args.resume and mf.exists() and not args.quality_extra: continue
        try:
            rendered=render_model(row,out,angles)
            if args.quality_extra:
                old=json.loads(mf.read_text());assert all(r['file'] not in {o['file'] for o in old} for r in rendered);rendered=old+[r|{'quality_extra':True} for r in rendered]
            mf.write_text(json.dumps(rendered,indent=2)+'\n')
        except Exception as exc:
            print('MODEL_ERROR',row['key'],type(exc).__name__,str(exc),flush=True)
            (out/f"error-{row['key']}.json").write_text(json.dumps({'key':row['key'],'error':str(exc)}))
if __name__=='__main__':main()
