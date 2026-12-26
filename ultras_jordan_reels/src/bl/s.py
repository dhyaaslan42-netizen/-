import bpy,sys,json,math,random
from mathutils import Vector
SH=sys.argv[1]; S="/tmp/claude-0/s/555668909978/scratchpad/"
F0=int(sys.argv[2]) if len(sys.argv)>2 else None; F1=int(sys.argv[3]) if len(sys.argv)>3 else None
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.render.engine="CYCLES"; c=sc.cycles; c.samples=10; c.use_denoising=True; c.max_bounces=2; c.use_adaptive_sampling=True
sc.render.resolution_x,sc.render.resolution_y=540,960; sc.render.fps=30; sc.render.threads_mode="FIXED"; sc.render.threads=4
sc.view_settings.view_transform="AgX"; sc.render.use_persistent_data=True
w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes["Background"]
def world(col,s): bg.inputs[0].default_value=(*col,1);bg.inputs[1].default_value=s
def mat(n,col=(.5,)*3,r=.6,m=0,em=None,es=0,tex=None,alpha=False):
  M=bpy.data.materials.new(n);M.use_nodes=True;t=M.node_tree;b=t.nodes["Principled BSDF"]
  b.inputs["Base Color"].default_value=(*col,1);b.inputs["Roughness"].default_value=r;b.inputs["Metallic"].default_value=m
  if em: b.inputs["Emission Color"].default_value=(*em,1);b.inputs["Emission Strength"].default_value=es
  if tex:
    i=t.nodes.new("ShaderNodeTexImage");i.image=bpy.data.images.load(tex);t.links.new(i.outputs[0],b.inputs["Base Color"])
    if alpha:t.links.new(i.outputs[1],b.inputs["Alpha"])
  return M
def plane(name,x,y,loc,M,rot=(0,0,0)):
  me=bpy.data.meshes.new(name);me.from_pydata([(-x/2,-y/2,0),(x/2,-y/2,0),(x/2,y/2,0),(-x/2,y/2,0)],[],[(0,1,2,3)])
  u=me.uv_layers.new();[setattr(u.data[i],"uv",v) for i,v in enumerate([(0,0),(1,0),(1,1),(0,1)])]
  o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;me.materials.append(M);return o
def light(t,loc,e,col=(1,1,1),size=1,tgt=(0,0,0),**k):
  l=bpy.data.lights.new("l",t);l.energy=e;l.color=col
  if t=="AREA":l.size=size
  if t=="SPOT":l.spot_size=k.get("a",.8);l.spot_blend=.6;l.shadow_soft_size=size
  o=bpy.data.objects.new("l",l);sc.collection.objects.link(o);o.location=loc
  o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat("-Z","Y").to_euler();return o
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c"));sc.collection.objects.link(cam);sc.camera=cam
def ck(f,loc,tgt,lens=35):
  cam.location=loc;cam.rotation_mode="QUATERNION";cam.rotation_quaternion=(Vector(tgt)-Vector(loc)).to_track_quat("-Z","Y");cam.data.lens=lens
  cam.keyframe_insert("location",frame=f);cam.keyframe_insert("rotation_quaternion",frame=f);cam.data.keyframe_insert("lens",frame=f)
if SH=="dossier":
  n=48; world((.01,.02,.05),.25)
  plane("desk",30,30,(0,0,-.02),mat("d",(.018,.02,.028),.38))
  man=mat("man",(.16,.21,.30),.75)
  plane("back",4.4,6,(0,0,0),man)
  piv=bpy.data.objects.new("p",None);sc.collection.objects.link(piv);piv.location=(-2.2,0,.05)
  cv=plane("cov",4.4,6,(2.2,0,0),man);cv.parent=piv
  lab=bpy.data.curves.new("t","FONT");lab.body="ULTRAS  /  JO";lab.size=.42;lab.align_x="CENTER"
  lo=bpy.data.objects.new("t",lab);sc.collection.objects.link(lo);lo.location=(2.2,1.2,.01);lo.parent=piv;lab.materials.append(mat("ink",(.01,.01,.015),.8))
  l2=lab.copy();l2.body="2008";l2.size=1.0;o2=bpy.data.objects.new("t2",l2);sc.collection.objects.link(o2);o2.location=(2.2,-.2,.01);o2.parent=piv
  pap=mat("pap",(.75,.77,.8),.8)
  plane("pp",3.9,5.4,(.05,0,.015),pap,(0,0,.03))
  plane("ph",3.3,2.47,(.05,.9,.03),mat("ph",tex=S+"as/oSt3cFxfyK8.hqdefault.png",r=.35),(0,0,-.05))
  plane("ph2",2.6,1.7,(.3,-1.45,.028),mat("ph2",tex=S+"as/QZ8hJUhPYW8.hq3.png",r=.35),(0,0,.09))
  piv.rotation_euler=(0,0,0);piv.keyframe_insert("rotation_euler",frame=5);piv.rotation_euler=(0,-math.radians(172),0);piv.keyframe_insert("rotation_euler",frame=26)
  light("SPOT",(1.5,-1,7),900,(.62,.78,1),.5,(0,.2,0),a=.85);light("AREA",(-5,4,3),60,(.2,.35,1),3)
  ck(1,(.2,-5.2,7.6),(0,-.1,0),40);ck(26,(0,-3.2,6.6),(0,.2,0),40);ck(n,(0,-2.2,6.0),(.05,.45,0),42)
if SH=="stadium":
  n=66; world((.005,.01,.03),.5); random.seed(3)
  plane("pitch",68,105,(0,0,0),mat("g",(.02,.11,.03),.8))
  plane("trk",140,190,(0,0,-.1),mat("t",(.12,.035,.02),.8))
  con=mat("con",(.10,.11,.13),.9); V=[];Fc=[];pts=[]
  R=26;seg=96
  def P(a,r): # rounded oval
    ca,sa=math.cos(a),math.sin(a);return (math.copysign(abs(ca)**.75,ca)*(48+r),math.copysign(abs(sa)**.75,sa)*(70+r))
  for i in range(R):
    for s in range(seg):
      a=2*math.pi*s/seg;b=2*math.pi*(s+1)/seg
      r0,r1=i*1.0,i*1.0+1;z=1.5+i*.95;k=len(V)
      for (aa,r,zz) in((a,r0,z-.95),(b,r0,z-.95),(b,r0,z),(a,r0,z),(b,r1,z),(a,r1,z)): x,y=P(aa,r);V.append((x,y,zz))
      Fc+=[(k,k+1,k+2,k+3),(k+3,k+2,k+4,k+5)]
      for q in range(5):
        if random.random()<.86:
          t=a+(b-a)*random.random();x,y=P(t,r0+.5);pts.append((x,y,z+.5,t))
  me=bpy.data.meshes.new("st");me.from_pydata(V,[],Fc);o=bpy.data.objects.new("st",me);sc.collection.objects.link(o);me.materials.append(con)
  # crowd: small faceless specks, coloured phone lights
  def cloud(name,sel,M,h):
    VV=[];FF=[]
    for x,y,z,t in sel:
      k=len(VV);d=.23
      for dx,dy,dz in((-d,-d,-h),(d,-d,-h),(d,d,-h),(-d,d,-h),(-d,-d,h),(d,-d,h),(d,d,h),(-d,d,h)):VV.append((x+dx,y+dy,z+dz))
      FF+=[tuple(k+i for i in f) for f in((4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    m=bpy.data.meshes.new(name);m.from_pydata(VV,[],FF);m.materials.append(M);oo=bpy.data.objects.new(name,m);sc.collection.objects.link(oo);return oo
  A=[p for p in pts if p[1]>0 and random.random()<.75];B=[p for p in pts if p[1]<=0 and random.random()<.75]
  random.shuffle(pts)
  0 and cloud("a",A,mat("a",(.02,.30,.09),.8),.45);0 and cloud("b",B,mat("b",(.10,.38,.75),.8),.45)
  phones=[(x,y,z+.55,t) for x,y,z,t in pts[:3000]]
  for g in range(9):
    e=mat("ph%d"%g,em=(1,.93,.8),es=0);es=e.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    es.default_value=0;es.keyframe_insert("default_value",frame=6+g*4);es.default_value=22;es.keyframe_insert("default_value",frame=9+g*4)
    cloud("p%d"%g,phones[g::9],e,.085)
  for i,(x,y) in enumerate(((62,88),(-62,88),(62,-88),(-62,-88))):
    l=light("SPOT",(x,y,46),0,(.85,.92,1),2,(x*.1,y*.1,0),a=1.5);l.data.energy=0;l.data.keyframe_insert("energy",frame=8+i*7);l.data.energy=330000;l.data.keyframe_insert("energy",frame=11+i*7)
    e=mat("fl%d"%i,em=(.9,.95,1),es=0);es=e.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"];es.default_value=0;es.keyframe_insert("default_value",frame=8+i*7);es.default_value=60;es.keyframe_insert("default_value",frame=11+i*7)
    p=plane("f",8,5,(x,y,46),e);p.rotation_euler=(Vector((0,0,5))-Vector((x,y,46))).to_track_quat("Z","Y").to_euler()
    bpy.ops.mesh.primitive_cylinder_add(radius=.6,depth=46,location=(x*1.01,y*1.01,23));bpy.context.object.data.materials.append(con)
  ck(1,(-16,-14,2.2),(8,80,16),24);ck(n,(4,16,12),(-14,88,22),24)
if SH=="map":
  n=78; world((.02,.03,.05),.35)
  G=json.load(open(S+"geo.json"));cx,cy=36.6,31.3;K=2.2
  def cty(nm,z,M,ed=None):
    for ring in G[nm]:
      cu=bpy.data.curves.new(nm,"CURVE");cu.dimensions="2D";cu.fill_mode="BOTH";cu.extrude=z
      sp=cu.splines.new("POLY");r=ring[:-1][::1 if nm=="Jordan" else 3];sp.points.add(len(r)-1)
      for p,q in zip(sp.points,r):p.co=((q[0]-cx)*K*.86,(q[1]-cy)*K,0,1)
      sp.use_cyclic_u=True;ob=bpy.data.objects.new(nm,cu);sc.collection.objects.link(ob);ob.location.z=z;cu.materials.append(M)
      if ed:
        c2=cu.copy();c2.fill_mode="NONE" if False else "BOTH";c2.dimensions="3D";c2.extrude=0;c2.bevel_depth=.022;c2.materials.clear();c2.materials.append(ed);o=bpy.data.objects.new("e",c2);sc.collection.objects.link(o);o.location.z=2*z+.01
  g=mat("n",(.035,.045,.06),.7)
  for nm in G:
    if nm!="Jordan":cty(nm,.06,g)
  plane("sea",60,60,(0,0,-.01),mat("s",(.008,.012,.02),.35))
  em=mat("e",em=(1,.62,.10),es=0);es=em.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"];es.default_value=0;es.keyframe_insert("default_value",frame=4);es.default_value=5;es.keyframe_insert("default_value",frame=22)
  cty("Jordan",.2,mat("j",(.20,.22,.25),.45,.1),em)
  ax,ay=(35.92-cx)*K*.86,(31.95-cy)*K
  pm=mat("pin",em=(1,.25,.05),es=9)
  bpy.ops.mesh.primitive_uv_sphere_add(radius=.09,location=(ax,ay,.75));b=bpy.context.object;b.data.materials.append(pm)
  bpy.ops.mesh.primitive_cylinder_add(radius=.015,depth=.36,location=(ax,ay,.55));d=bpy.context.object;d.data.materials.append(pm);d.parent=b;d.matrix_parent_inverse=b.matrix_world.inverted()
  b.location.z=6;b.keyframe_insert("location",frame=30);b.location.z=.75;b.keyframe_insert("location",frame=42)
  for k in range(2):
    bpy.ops.mesh.primitive_torus_add(major_radius=.3,minor_radius=.012,location=(ax,ay,.43));t=bpy.context.object;t.data.materials.append(pm)
    t.scale=(.01,)*3;t.keyframe_insert("scale",frame=42+k*12);t.scale=(3.2,3.2,.4);t.keyframe_insert("scale",frame=66+k*12)
  L=light("SPOT",(-3,-4,8),1500,(.8,.88,1),.6,(-1,-1,0),a=.7);
  L.rotation_euler=(Vector((-2.6,-2.6,0))-L.location).to_track_quat("-Z","Y").to_euler();L.keyframe_insert("rotation_euler",frame=1)
  L.rotation_euler=(Vector((.3,.6,0))-L.location).to_track_quat("-Z","Y").to_euler();L.keyframe_insert("rotation_euler",frame=26)
  light("AREA",(6,6,5),160,(.35,.5,1),5)
  ck(1,(1.0,-12.5,14),(.5,-.3,0),38);ck(34,(.6,-9.3,12.2),(.45,0,0),38);ck(n,(ax,-2.6+ay,4.1),(ax,ay+.05,.3),38)
if SH in("greens","uf","ugk"):
  n=40; world((.02,.03,.05),.4);c.samples=12;sc.render.film_transparent=True;sc.render.resolution_x=600;sc.render.resolution_y=600
  import bpy as _b
  im=bpy.data.images.load(S+f"as/L_{SH}.png");W,H=im.size;k=2.6/max(W,H)
  hold=bpy.data.objects.new("h",None);sc.collection.objects.link(hold)
  edge=mat("m",(.75,.77,.8) if SH!="uf" else (.9,.65,.25),.25,1)
  for i in range(9):
    M=mat("lg",tex=S+f"as/L_{SH}.png",r=.3,alpha=True)
    if i<8:
      M=mat("lg%d"%i,(.6,.62,.66),.3,1,tex=S+f"as/L_{SH}.png",alpha=True);t=M.node_tree
      for l in list(t.links):
        if l.to_socket.name=="Base Color":t.links.remove(l)
    p=plane("l",W*k,H*k,(0,0,.02*i),M);p.parent=hold
  hold.rotation_euler=(math.pi/2,0,-1.35);hold.keyframe_insert("rotation_euler",frame=1);hold.rotation_euler=(math.pi/2,0,.10);hold.keyframe_insert("rotation_euler",frame=20);hold.rotation_euler=(math.pi/2,0,.34);hold.keyframe_insert("rotation_euler",frame=n)
  light("AREA",(-3,-4,3),350,(1,1,1),2);light("AREA",(3.5,-1.5,-1),260,(.5,.7,1),1.5);light("AREA",(0,-5,0),120,size=4)
  c.transparent_max_bounces=24
  ck(1,(0,-6.2,0),(0,0,0),62);ck(n,(0,-5.7,0),(0,0,0),62)
sc.render.image_settings.file_format="PNG"
sc.frame_start,sc.frame_end=1,n
if F0:
  for f in range(F0,(F1 or F0)+1):
    if f>n:break
    sc.frame_set(f);sc.render.filepath=S+f"bl/{SH}_{f:03d}.png";bpy.ops.render.render(write_still=True)
