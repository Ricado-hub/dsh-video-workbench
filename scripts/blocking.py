"""Editable, orthographic L2 blocking from joint marks, Blender 4.5+."""
import bpy as b,sys,json,math
from mathutils import Vector
from pathlib import Path
job=Path(sys.argv[-1]);data=json.loads((job/'stage.json').read_text(encoding='utf8'))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.frame_start=1;s.frame_end=data['frames']
s.render.resolution_x=data['width'];s.render.resolution_y=data['height'];s.render.resolution_percentage=100
s.render.fps=round(data['fps']);s.render.fps_base=round(data['fps'])/data['fps']
s.render.engine='BLENDER_WORKBENCH';s.display.shading.color_type='OBJECT'
s.display.shading.light='STUDIO';s.display.shading.show_shadows=True
s.display.shading.background_type='WORLD';s.world=b.data.worlds.new('Gray');s.world.color=(.45,.47,.5)
w=4*data['width']/data['height']
b.ops.object.camera_add(location=(0,-12,2),rotation=(math.pi/2,0,0))
s.camera=b.context.object;s.camera.data.type='ORTHO';s.camera.data.ortho_scale=max(4,w)
def mesh(label,col,ball=False):
 if ball:b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,radius=.5)
 else:b.ops.mesh.primitive_cube_add(size=1)
 o=b.context.object;o.name=label;o.color=(*col,1);o.rotation_mode='QUATERNION';return o
def pos(x):return Vector(((x[0]-.5)*w,x[2] if len(x)>2 else 0,(1-x[1])*4))
for j,box in enumerate(data.get('boxes',[])):
 obj=mesh('Set %d'%j,(.39,.42,.46));obj.location=pos(box['center']);obj.scale=box['size']
pal=[(.64,.075,.04),(.04,.16,.63),(.98,.58,.045),(.12,.45,.25)]
for n,actor in enumerate(data['actors']):
 prefix='Actor %02d | '%(n+1);obs={};col=pal[n%len(pal)]
 for item in actor:
  frame=item['frame']+1;s.frame_set(frame)
  def key(label,p,size,axis=None,ball=False,color=col):
   if label not in obs:obs[label]=mesh(prefix+label,color,ball)
   o=obs[label];o.location=p;o.scale=size
   if axis is not None and axis.length>0.0001:
    q=axis.to_track_quat('Z','Y');q.make_compatible(o.rotation_quaternion);o.rotation_quaternion=q
   for field in ['location','scale','rotation_quaternion']:o.keyframe_insert(data_path=field,frame=frame)
  P={k:pos(v) for k,v in item['points'].items()}
  top=(P['ls']+P['rs'])/2;mid=(P['lh']+P['rh'])/2
  h=max(.01,(top-mid).length);center=(mid+top)/2
  key('Torso',center,(h*.78,h*.42,h),top-mid)
  key('Mark',center+Vector((0,-.224*h,0)),(.39*h,.04*h,.19*h),top-mid,color=(.88,.62,.075))
  key('Head',P['head'],(.6*h,)*3,ball=True)
  key('Face',P['head']+Vector((0,-.293*h,0)),(.44*h,.045*h,.075*h),color=(.05,.12,.2))
  for side in 'lr':
   for a,end,thick in [('s','e',.197),('e','w',.17),('h','k',.26),('k','a',.2)]:
    x,y=P[side+a],P[side+end];key(side+a+end,(x+y)/2,(thick*h,thick*h,max(.02,(x-y).length)),x-y)
   for j in 'sewhka':key(side+j,P[side+j],(.20*h,)*3,ball=True)
   key(side+' shoe',P[side+'a']+Vector((0,-.08*h,-.044*h)),(.2*h,.38*h,.13*h))
 for o in obs.values():
  act=o.animation_data.action
  for layer in act.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for curve in bag.fcurves:
      for point in curve.keyframe_points:point.interpolation='LINEAR'
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(job/'blocking.blend'),compress=True)
