"""Canton Tower | 广州塔 · Blender 5.3  /  blender --background --factory-startup --python build_tower.py
Self-contained procedural architectural study. All units in metres. Run as a separate background process.
"""
import bpy, os, sys, random, math, time, bisect
from math import sin, cos, pi, sqrt, atan2, radians, tan
from mathutils import Vector as V, Matrix
from pathlib import Path
if not bpy.app.background:
    raise RuntimeError("请在 Blender 后台的独立进程中运行本脚本。")
out=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene
sc.name='广州塔  |  Canton Tower'
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1
sc.unit_settings.length_unit='METERS'
sc.frame_start=1
sc.frame_end=5
rng=random.Random(2718)
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
T=pi*2
def polar(a,r=1,z=0):return V((r*cos(a),r*sin(a),z))
def ang(i,n):return T*i/n
def lerp(a,b,f):return a+(b-a)*f
def ran(n):return range(n)
def col(name, parent=None, color=None):
    c=bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    if color:c.color_tag='COLOR_%02d'%color
    return c
root=col('广州塔   /   CANTON TOWER     •     600 m',color=4)
shell=col('01   外筒钢结构  |  Diagrid',root,4)
shafts=col('01a   24 根锥形钢管柱',shell)
braces=col('01b   连续斜撑与斜环梁',shell)
core=col('02   核心筒与蜘蛛侠栈道  |  Skywalk',root,5)
floors=col('03   幕墙与功能区  |  Occupied floors',root,5)
roof=col('04   塔顶观景台  |  Sky terrace',root,3)
wheel=col('05   摩天轮  |  Bubble tram',root,2)
pods=col('05a   16 个球舱  |  Cabins',wheel)
mast=col('06   天线与云霄 488  |  Mast',root,1)
base=col('07   广场与裙楼  |  Podium study',root,3)
studio=col('摄影棚   /   STUDIO',color=7)
cams=col('机位   /   CAMERAS',color=6)

# Lighting presets. Socket keyframes are native data, independent of external drivers.
def flip(s,day,night):
    for f,value in [(1,day),(2,night),(3,day)]:
        s.default_value=value
        s.keyframe_insert(data_path="default_value",frame=f)
    s.default_value=day
def node(nt,kind,x,y,label=''):
    n=nt.nodes.new(kind)
    n.location=(x,y)
    if label:n.label=label
    return n
def link(nt,a,b):
    nt.links.new(a,b)
def mathnode(nt,op,A,B,x,y):
    n=node(nt,'ShaderNodeMath',x,y)
    n.operation=op
    for s,val in zip(n.inputs,(A,B)):
        if isinstance(val,(float,int)):s.default_value=val
        else:link(nt,val,s)
    return n.outputs[0]
def ramp(nt,inval,stops,x,y):
    n=node(nt,'ShaderNodeValToRGB',x,y)
    r=n.color_ramp
    r.interpolation='EASE'
    r.elements.remove(r.elements[1])
    for i,(p,c) in enumerate(stops):
        e=r.elements.new(p) if i else r.elements[0]
        e.position=p
        e.color=(*c,1)
    link(nt,inval,n.inputs[0])
    return n.outputs[0]
def mix(nt,a,b,f,x,y):
    n=node(nt,'ShaderNodeMixRGB',x,y)
    for s,val in zip(n.inputs,(f,a,b)):
        if isinstance(val,tuple):s.default_value=(*val,1)
        elif isinstance(val,float):s.default_value=val
        else:link(nt,val,s)
    return n
def paint(name,c,metal=0,rough=.38,night=None,level=0,day=0,glass=0,show=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*(show or c),1)
    nt=m.node_tree
    s=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    s.inputs['Base Color'].default_value=(*c,1)
    s.inputs['Metallic'].default_value=metal
    s.inputs['Roughness'].default_value=rough
    if glass:
        s.inputs['Transmission Weight'].default_value=glass
        s.inputs['IOR'].default_value=1.46
        s.inputs['Coat Weight'].default_value=.32
    if night:
        s.inputs['Emission Color'].default_value=(*night,1)
        flip(s.inputs['Emission Strength'],day,level)
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m
def led(name,c,amount):
    m=paint(name,c,.32,.31)
    nt=m.node_tree
    pr=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    geo=node(nt,'ShaderNodeNewGeometry',-1320,340)
    sep=node(nt,'ShaderNodeSeparateXYZ',-1110,350)
    link(nt,geo.outputs['Position'],sep.inputs[0])
    shift=mathnode(nt,'MULTIPLY',sep.outputs['X'],1.19,-935,765)
    zh=mathnode(nt,'ADD',sep.outputs['Z'],shift,-724,760)
    height=mathnode(nt,'DIVIDE',zh,600,-522,756)
    stops=[(0,(1,.036,.012)),(.115,(1,.13,.002)),(.214,(1,.5,.002)),(.306,(.012,.84,.053)),(.395,(.002,.77,.8)),(.492,(.001,.079,1)),(.57,(.085,.002,1)),(.66,(.65,.001,.94)),(.76,(1,.012,.167)),(.805,(1,.21,.044)),(.835,(1,.56,.34)),(.91,(.79,.83,1)),(1,(.58,.89,1))]
    colr=ramp(nt,height,stops,-285,760)
    # Luminaires light the verticals in strips. Reduce brightness at grazing angles.
    fr=node(nt,'ShaderNodeLayerWeight',-930,-120)
    fr.inputs[0].default_value=.4
    fall=mathnode(nt,'MULTIPLY',fr.outputs['Facing'],-.97,-680,-120)
    strength=mathnode(nt,'ADD',fall,1,-475,-120)
    product=node(nt,'ShaderNodeMath',-265,-130,'夜景亮度  |  Floodlights')
    product.operation='MULTIPLY'
    plane=mathnode(nt,'MULTIPLY',sep.outputs['X'],.203,-1460,-470)
    plane2=mathnode(nt,'MULTIPLY',sep.outputs['Y'],.189,-1460,-630)
    h=mathnode(nt,'ADD',plane,plane2,-1260,-490)
    h=mathnode(nt,'ADD',h,sep.outputs['Z'],-1060,-490)
    h=mathnode(nt,'SUBTRACT',h,3.1,-860,-490)
    h=mathnode(nt,'MULTIPLY',h,2*pi*45/450.9,-660,-490)
    h=mathnode(nt,'COSINE',h,0,-460,-490)
    h=mathnode(nt,'MULTIPLY',h,.34,-260,-490)
    h=mathnode(nt,'ADD',h,.85,-70,-490)
    val=mathnode(nt,'MULTIPLY',h,strength,-280,-300)
    product.location=(-75,-191)
    link(nt,val,product.inputs[0])
    flip(product.inputs[1],0,amount)
    link(nt,colr,pr.inputs['Emission Color'])
    link(nt,product.outputs[0],pr.inputs['Emission Strength'])
    return m
white=led('01  珍珠白氟碳涂层 · 主柱',(.76,.797,.84),2.22)
brace=led('02  结构银白 · 斜撑',(.675,.726,.796),1.37)
ring=led('03  斜环 · 亚光银',(.39,.475,.56),.58)
ledpin=led('04  泛光灯阵列',(.83,.9,.98),12.0)
silver=paint('05  拉丝铝',(.5,.59,.68),.71,.28,(.22,.34,.51),.08)
enamel=paint('06  暖白搪瓷',(.87,.858,.81),.17,.29,(.8,.865,1),1.85)
dark=paint('07  枪灰',(.048,.075,.11),.65,.34)
black=paint('08  阴影槽',(.013,.024,.042),.26,.53)
gold=paint('09  香槟铜',(.66,.377,.15),.68,.27,(1,.44,.14),.22)
tube=led('10  核心筒铝板',(.226,.236,.258),.33)
coreglass=paint('11  电梯竖井',(.025,.076,.105),.53,.18,(.34,.66,1),.11)
lit=paint('12  暖光灯带',(.95,.755,.47),.12,.33,(1,.54,.21),4.5,.19)
cool=paint('13  冷白灯带',(.79,.91,1),.18,.25,(.47,.76,1),3.1,.12)
warn=paint('14  航空灯',(.85,.035,.009),.26,.2,(1,.012,.002),12,.43)
panes=[paint('15.%02d  低辐射幕墙'%(i+1),c,.48+.025*i,.185+i*.012,cc,lv,0,.06) for i,(c,cc,lv) in enumerate([
    ((.021,.066,.105),(.2,.44,.93),.12),((.045,.111,.166),(.53,.74,1),.34),
    ((.063,.163,.204),(1,.49,.17),.86),((.021,.069,.105),(.97,.78,.48),.45),
    ((.034,.084,.124),(.53,.78,1),.15)])]
red=paint('16  朱红安全漆',(.69,.032,.017),.20,.34,(1,.085,.02),1.04)
sunset=paint('17  球舱 · 珊瑚橙',(.91,.18,.035),.4,.23,(1,.13,.02),.92)
blue=paint('18  球舱 · 宝蓝',(.012,.095,.32),.39,.17,(.05,.25,1),.71)
crystal=paint('19  弧面观景玻璃',(.29,.54,.63),.14,.1,(.64,.85,1),.38,.016,.64)
stone=paint('20  浅灰花岗岩',(.57,.569,.547),.085,.57)
deck=paint('21  木饰面',(.56,.344,.202),.1,.49)
tile=paint('22  青灰石材',(.27,.318,.35),.14,.45)
lawn=paint('23  屋顶绿化',(.16,.31,.16),0,.8)
leaves=[paint('24.%02d  绿化树冠'%j,q,0,.72) for j,q in enumerate([(.079,.206,.11),(.13,.277,.116),(.25,.365,.156),(.072,.24,.161)])]

# Shape library. Smooth tube sides and hard end caps, constant section handrails, mesh objects by trade.
class Mesh:
    def __init__(s):
        s.v=[];s.f=[];s.id=[];s.smooth=[];s.mats=[]
    def add(s,vs):
        i=len(s.v);s.v.extend(vs);return i
    def face(s,idx,m,soft=False):
        if m not in s.mats:s.mats.append(m)
        s.f.append(idx);s.id.append(s.mats.index(m));s.smooth.append(soft)
    def join(s,i,j,n,m,soft=False):
        for k in ran(n if n>2 else 1):
            h=(k+1)%n
            s.face((i+k,i+h,j+h,j+k),m,soft)
    def skin(s,rows,m,soft=False,caps=True,loop=False):
        n=len(rows[0]);beg=len(s.v)
        for q,row in enumerate(rows):
            i=s.add(row)
            if q:s.join(i-n,i,n,m,soft)
        if loop:s.join(i,beg,n,m,soft)
        elif caps:
            s.face(tuple(reversed(range(beg,beg+n))),m)
            s.face(tuple(range(i,i+n)),m)
    def rod(s,a,b,r,m,n=10,r2=None,soft=True):
        a=V(a);b=V(b);d=(b-a).normalized()
        if d.length<.1:return
        u=(Z if abs(d.z)<.96 else X).cross(d).normalized()
        v=d.cross(u)
        vec=[u*x+v*y for x,y in unit(n)]
        s.skin([[a+p*r for p in vec],[b+p*(r2 if r2!=None else r) for p in vec]],m,soft)
    def cyl(s,x,y,z1,z2,r,m,n=48,r2=None,soft=True,phase=0):
        s.skin([[polar(ang(k,n)+phase,R,h)+V((x,y,0)) for k in ran(n)] for R,h in ((r,z1),(r2 if r2!=None else r,z2))],m,soft)
    def box(s,p,dims,m,a=0):
        x,y,z=V(dims)*.5;u=polar(a,x);v=polar(a+pi/2,y);w=Z*z
        p=V(p)
        s.skin([[p+h-u-v,p+h+u-v,p+h+u+v,p+h-u+v] for h in (-w,w)],m)
    def wire(s,pts,r,m,n=8,close=False):
        pts=list(map(V,pts));rows=[]
        for k,p in enumerate(pts):
            a=pts[k-1] if close or k else p
            b=pts[(k+1)%len(pts)] if close or k<len(pts)-1 else p
            d=(b-a).normalized()
            u=Z.cross(d).normalized() if abs(d.z)<.99 else X.cross(d).normalized()
            v=d.cross(u)
            rows.append([p+(u*x+v*y)*r for x,y in unit(n)])
        s.skin(rows,m,True,True,close)
    def sphere(s,p,r,m,n=20,l=12,low=-1.565,high=1.565,soft=True):
        rx,ry,rz=(r,r,r) if isinstance(r,(float,int)) else r
        s.skin([[V(p)+V((x*rx*cos(t),y*ry*cos(t),rz*sin(t))) for x,y in unit(n)] for t in (lerp(low,high,j/l) for j in ran(l+1))],m,soft)
    def obj(s,name,group,pivot=None):
        if not s.v:return
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(s.v,[],s.f)
        for m in s.mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',s.id)
        mesh.polygons.foreach_set('use_smooth',s.smooth)
        o=bpy.data.objects.new(name,mesh)
        group.objects.link(o)
        if pivot is not None:
            mesh.transform(Matrix.Translation(-V(pivot)));o.location=pivot
        mesh.update()
        return o
from functools import lru_cache
@lru_cache(None)
def unit(n):return [(cos(ang(k,n)),sin(ang(k,n))) for k in ran(n)]
def ellipse(a,b,z,rot=0,center=(0,0),n=128):
    u=polar(rot,a);v=polar(rot+pi/2,b);p=V((*center,z))
    return [p+u*x+v*y for x,y in unit(n)]
def rim(m,pts,r,mat,n=8):
    m.wire(pts,r,mat,n,True)
def cir(m,p,r,t,mat,n=48,b=8):
    rim(m,[V(p)+polar(ang(k,n),r) for k in ran(n)],t,mat,b)
def trim(m,pts,h,t,mat,step=3):
    for j in (h,h*.48):rim(m,[p+Z*j for p in pts],t,mat)
    for p in pts[::step]:m.rod(p,p+Z*h,t*1.1,mat,7)
def looppts(fn,n):return [fn(ang(i,n)) for i in ran(n)]


# Exterior. 24 generators are straight in three dimensions. The inclined ring planes intersect
# those lines at different elevations. Diameters taper from 2.0 m to 1.2 m.
H=454.0
turn=radians(-133.5)
u0=V((40,0,0)); v0=V((0,30,0))
u1=polar(turn,27.5);v1=polar(turn+pi/2,20.5)
slope=polar(radians(223),tan(radians(15.5)))
def axis(z):return V((1.32*(z/H-.6),-.56*(z/H-.6),z))
def uv(t,z):return lerp(u0,u1,z/H)*cos(t)+lerp(v0,v1,z/H)*sin(t)
def edge(t,z,inset=0):
    d=uv(t,z)
    return axis(z)+d-d.normalized()*inset
def joint(t,j,inset=0):
    a=axis(0)+uv(t,0);b=axis(H)+uv(t,H)
    k=min(j/3.5,1)
    z=(3.1+(H-3.1)*j/45+k*slope.dot(a))/(1-k*slope.dot(b-a)/H)
    return edge(t,z,inset)
def taper(z):return 1-.40*z/H
def lattice(j,i,inset=0):return joint(ang(i,24),j,inset)
def hanger(j,i):
    h=lattice(j,i).z
    return lattice(j,i,taper(h)*.98)
for i in ran(24):
    m=Mesh();a=edge(ang(i,24),-.08);b=lattice(45,i);d=(b-a).normalized()
    m.rod(a,b,1,white,32,taper(b.z))
    m.rod(b-d*.08,b+d*.07,taper(b.z)+.02,white,32)
    m.rod(a,a+d*.53,1.18,silver,32,1.07)
    m.rod(a,a+d*.16,1.31,dark,32)
    for j in range(2,45,3):
        p=lattice(j,i)
        m.rod(p-d*.028,p+d*.028,taper(p.z)+.015,ring,24)
    o=m.obj('主柱  %02d  |  CFT'%(i+1),shafts,a)
    o['column']=i+1
for lo,hi in [(0,9),(9,16),(16,33),(33,37),(37,46)]:
    d=Mesh();r=Mesh();l=Mesh()
    for j in range(lo,hi):
        for i in ran(24):
            p=lattice(j,i);q=hanger(j,i);a=hanger(j,i+1)
            f=p.z/H
            # Inset ring, short corbel and luminaire at each node
            r.rod(q,a,.40,ring,12)
            r.rod(p,q,.35,ring,10)
            radial=(p-q).normalized()
            l.rod(q+Z*.28,q+Z*.57,.218,dark,8,.26)
            l.rod(q+Z*.57,q+Z*.61,.234,ledpin,8)
            if j<45:
                t=ang(i,24)+.011
                pt=edge(t,p.z+.01,-taper(p.z)*.96)
                l.rod(pt-radial*.135,pt+radial*.04,.177,ring,9)
                l.rod(pt+radial*.041,pt+radial*.079,.141,ledpin,9)
            if j<45:
                b=lattice(j+1,i+1,.22)
                d.rod(lattice(j,i,.22),b,.427-.077*f,brace,14)
    z=(lo+hi)*5
    for part,title in ((r,'内置斜环梁'),(d,'外网斜撑'),(l,'节点灯具')):
        part.obj('%s  |  %02d–%02d'%(title,lo+1,hi),braces,(0,0,z))
print('Outside diameters with columns / m')
for z in (0,280,454):
    a=uv(0,z);b=uv(pi/2,z)
    u=math.hypot(a.x+b.y,a.y-b.x);v=math.hypot(a.x-b.y,a.y+b.x)
    print(z,round(u+v+2*taper(z),2),round(u-v+2*taper(z),2))

# The fixed concrete core and external glazed lift banks
ca=radians(-70)
def shaft(t,z,extra=0):
    return polar(ca,(8.5+extra)*cos(t))+polar(ca+pi/2,(7+extra)*sin(t),z)
def band(m,fn,a,b,ma,n=96,soft=True):
    m.skin([looppts(lambda t:fn(t,h),n) for h in [a,b]],ma,soft)
m=Mesh()
band(m,shaft,0,450,tube)
for i in ran(48):
    t=ang(i,48)
    mat=dark if i%24 in (3,4,5,6,7,8,9) else silver
    m.rod(shaft(t,0,.02),shaft(t,448,.02),.065,mat,8)
    if i%24 in (3,4,5,6,7,8):
        m.skin([[shaft(tt,z,.08) for tt in (t,t+T/48)] for z in (0,448)],coreglass,False,False)
for k in ran(86):
    z=k*5.2+1.6
    rim(m,looppts(lambda t:shaft(t,z,.027),72),.058,silver,6)
m.obj('椭圆核心筒  |  17 × 14 m',core,(0,0,226))
m=Mesh()
for i in (5,7,29,31):
    t=ang(i,48)
    m.rod(shaft(t,0,.128),shaft(t,444,.128),.072,ring,8)
    for z in (53,198,315):
        pt=shaft(t,z,.16)
        m.box(pt,(1.93,.48,3.13),dark,ca+t+pi/2)
        m.box(pt+Z*1.17,(1.94,.56,.15),lit,ca+t+pi/2)
m.obj('高速观光梯与导轨',core,(0,0,226))

# Facades use the principal axes of each interpolated ellipse. Points are matched by
# outward direction rather than generator, so the mullions stay close to plumb.
def envelope(t,z,cut=2.1):
    a=uv(0,z);b=uv(pi/2,z);u=polar(t)
    r=(a.x*b.y-a.y*b.x)/math.hypot(u.x*b.y-u.y*b.x,a.x*u.y-a.y*u.x)
    return axis(z)+u*(r-cut)
zones=[('A   大厅与展览',.2,32.8,6,144),('B   影厅',84.8,116,6,112),('C   观景区',147.2,168,4,80),('D   空中茶室',334.4,355.2,4,64),('E   旋转餐厅与观光厅',376,444.4,13,96)]
for idx,(name,low,high,count,n) in enumerate(zones):
    c=col(name,floors)
    glass=Mesh(); mull=Mesh(); slabs=Mesh(); ribs=Mesh(); pivot=(0,0,(low+high)/2)
    def wall(t,h,delta=0):
        return envelope(t,h,2.12-.32*h/H+delta)
    levels=[lerp(low,high,k/count) for k in ran(count+1)]
    for k,z in enumerate(levels):
        rad=0 if k!=0 else -.07
        band(slabs,lambda t,h:wall(t,h,rad-.085),z-.15,z+.15,silver,n)
        rim(slabs,looppts(lambda t:wall(t,z-.1,rad-.17),n),.042,lit if k%3==1 else dark,6)
        if not k:continue
        s=levels[k-1]; h=z-s
        # Opaque service levels are interspersed with recessed dark curtain glazing.
        opaque=idx==1 or (idx==4 and k in [2,3,4,12]) or (idx==0 and k==6)
        a=s+h*(.19 if not opaque else .07)
        b=z-h*.08
        band(slabs,lambda t,h:wall(t,h,.005),s+.12,a,ring if not opaque else silver,n)
        band(slabs,lambda t,h:wall(t,h,.01),b,z-.10,dark,n)
        for i in ran(n):
            t=ang(i,n);t1=ang(i+1,n)
            p=wall(t,a);q=wall(t1,a);v=wall(t,b);w=wall(t1,b)
            mat=(tube if (i//4+k)%3 else silver) if opaque else rng.choices(panes,[42,17,7,11,23])[0]
            g=glass.add((p,q,w,v));glass.face((g,g+1,g+2,g+3),mat)
            mull.rod(wall(t,s+.1,-.028),wall(t,z-.10,-.028),.056,silver,6)
            if not opaque and idx in (3,4,0):
                mull.rod(p if i%2 else q,w if i%2 else v,.046,silver,6)
            if not opaque and i%5==0:
                mull.rod(p+Z*.043,q+Z*.043,.036,lit if i%3 else cool,6)
        if not opaque:
            for ht in [a,b,(a+b)*.5]:
                rim(mull,looppts(lambda t:wall(t,ht,-.025),n),.047,silver,6)
    for k in ran(24):
        t=ang(k,24)
        for z in (low,high):
            p=uv(t,z);a0=atan2(p.y,p.x)
            ribs.rod(p.normalized()*6+Z*(z-.36),edge(t,z,.52),.23,dark,10)
            ribs.rod(wall(a0,z-.24,.1),edge(t,z,.29),.21,silver,10)
            if low>34 and z==low:
                ribs.rod(envelope(a0,z,2.45)-Z*.23,p.normalized()*6.6+Z*(z-1.65),.146,silver,8)
    for part,title in [(glass,'幕墙分格'),(mull,'窗框与斜梃'),(slabs,'层间楼板'),(ribs,'放射支承')]:
        part.obj(name[0]+'  /  '+title,c,pivot)
# cantilevered glass viewing boxes at the observatory
m=Mesh()
for k in (1,7,13,19):
    ta=ang(k+.52,24)
    u=uv(ta,428).normalized();a=atan2(u.y,u.x)
    p=edge(ta,428)
    for z in (0,3.15):
        m.box(p+u*.36+Z*z,(5.7,3.55,.175),silver,a)
        m.box(p+u*3.227+Z*z,(.067,3.41,.11),cool,a)
    m.box(p+u*.47+Z*1.57,(5.3,3.43,3.03),crystal,a)
    for v in (-1.7,1.7):
        for j in (1.35,3.13):
            q=p+u*j+polar(a+pi/2,v)
            m.rod(q,q+Z*3.14,.063,silver,8)
m.obj('悬空观光廊  |  428 m',floors,(0,0,428))

# Helical open-air staircase. Individual treads, landings, rails and supporting spokes
def sky(t,w):
    z=168+166.4*t
    a=-.44+T*5.3*t
    u=polar(a);v=polar(ca)
    r=1/math.hypot(u.dot(v)/8.5,u.dot(polar(ca+pi/2))/7)
    avail=(envelope(a,z,1.36)-axis(z)).length-r
    depth=max(.78,min(1.52,avail-.27))
    return polar(a,r+.22+w*depth,z)
m=Mesh();g=Mesh()
steps=1068
for j in ran(steps):
    f=j/steps;h=(j+1)/steps
    row=[sky(f,0),sky(f,1),sky(h,1)-Z*(166.4/steps),sky(h,0)-Z*(166.4/steps)]
    m.skin([[p-Z*.158 for p in row],row],silver)
    if j%4==0:
        for w in (0,1):
            a=sky(f,w);g.rod(a,a+Z*1.14,.034,silver,6)
    if j%12==0:
        a=sky(f,1);b=sky(f,-.7)
        m.rod(a-Z*.1,b-Z*.94,.094,ring,7)
        g.rod(a+Z*.21,a+Z*.35,.06,lit,6)
for w in (0,1):
    for height in (-.16,.48,.8,1.14):
        g.wire([sky(j/steps,w)+Z*height for j in range(0,steps+1,3)],.09 if height<0 else .041,silver if height!=1.14 else gold,6)
m.obj('环形栈道  |  168–334.4 m',core,(0,0,251))
g.obj('栈道护栏与灯具',core,(0,0,251))
print('STRUCTURE',len(sc.objects),flush=True)

# Inclined sky garden, concentric terraces and tram track
def crown(t,cut=0,h=0):
    p=joint(t,45,cut);p.z=H+slope.dot(p)+h
    return p
def terrace(t,q):
    p=crown(t,3.6,.08)
    u=V((p.x,p.y,0)).normalized()
    a=u*8.55+Z*450
    return a.lerp(p,q)
m=Mesh();d=Mesh();q=Mesh()
def parapet(pts,mt):
    m.skin([looppts(fn,144) for fn in pts],mt,False,False,True)
parapet([lambda t:edge(t,444.29,2.05),lambda t:crown(t,2.05,-1.17),lambda t:crown(t,2.29,-1.17),lambda t:edge(t,444.29,2.29)],coreglass)
parapet([lambda t:crown(t,2.04,-1.19),lambda t:crown(t,2.04,-.34),lambda t:crown(t,2.34,-.34),lambda t:crown(t,2.34,-1.19)],silver)
parapet([lambda t:crown(t,2.04,-.41),lambda t:crown(t,2.04,.012),lambda t:crown(t,3.62,.012),lambda t:crown(t,3.62,-.41)],dark)
# Closed ring profile from outer fascia up over the tilted surface to the central lift lobby
m.skin([looppts(lambda t:crown(t,3.58,-.42),144),looppts(lambda t:crown(t,3.58,.09),144),
        looppts(lambda t:terrace(t,0),144),looppts(lambda t:terrace(t,0)-Z*1.17,144)],stone,False,False,True)
m.cyl(0,0,444,450.071,8.57,tile,112)
m.cyl(0,0,450.075,450.125,8.41,stone,112)
for rr in (7.3,7.93,8.38):
    cir(d,(0,0,450.13),rr,.022,gold,96)
for i in ran(24):
    d.rod(polar(ang(i,24),6,450.13),polar(ang(i,24),8.4,450.13),.016,tile,5)
for j in range(1,14):
    rim(d,looppts(lambda t:terrace(t,j/14)+Z*.014,144),.019,tile,5)
for k in ran(96):
    t=ang(k,96)
    d.rod(terrace(t,0),terrace(t,1),.014,tile,5)
for k in ran(24):
    t=ang(k,24)
    d.rod(crown(t,.18,-.5),crown(t,4.4,-.5),.17,silver,10)
    d.rod(crown(t,.36,-.42),crown(t,2,-1.85),.095,silver,8)
    d.rod(crown(t,2.08,-.68),edge(t,444,2.05),.115,silver,10)
for j in range(5):
    # stepped timber gallery on the high side
    for k in range(-27,28):
        t=ang(k,144);t1=ang(k+1,144)
        p=terrace(t,.29+.118*j);w=terrace(t1,.29+.118*j)
        v=terrace(t,.29+.118*(j+1));u=terrace(t1,.29+.118*(j+1))
        p.z=v.z+.06;w.z=u.z+.06;v.z+=.06;u.z+=.06
        row=[p,v,u,w]
        m.skin([[a-Z*1.13 for a in row],row],deck)
        d.rod(p,w,.036,gold,6)
trim(q,looppts(lambda t:terrace(t,.992),144),1.18,.049,silver,2)
trim(q,looppts(lambda t:terrace(t,.009),96),1.16,.046,gold,2)
for j in range(144):
    if j in (27,28,29,55,56,57,83,84,85):continue
    t=ang(j,144);u=ang(j+1,144)
    q.skin([[terrace(a,.988)+Z*h for a in (t,u)] for h in (.1,1.12)],crystal,False,False)
m.obj('斜切屋面与木看台',roof,(0,0,450))
d.obj('铺装分缝与屋架',roof,(0,0,450))
q.obj('玻璃栏板 · 内外环',roof,(0,0,450))

m=Mesh();g=Mesh()
m.skin([looppts(lambda t:crown(t,c,h),192) for c,h in [(.81,-.32),(.81,-.015),(3.26,-.015),(3.26,-.32)]],dark,False,False,True)
for cut,h,r,mat in [(.8,0,.117,enamel),(1.29,.12,.093,silver),(2.31,.12,.093,silver),(2.82,.055,.08,dark),(3.21,.11,.06,lit),(.73,-.25,.059,lit)]:
    rim(m,looppts(lambda t:crown(t,cut,h),240),r,mat,10)
for i in ran(240):
    t=ang(i,240)
    m.rod(crown(t,.86,.047),crown(t,2.77,.047),.07,silver,6)
    g.rod(crown(t,2.73,.075),crown(t,3.38,.075),.105,deck,6)
trim(g,looppts(lambda t:crown(t,.7),192),.96,.033,dark,2)
m.obj('双轨与枕梁  |  15.5°',wheel,(0,0,454))
g.obj('检修步道与安全栏',wheel,(0,0,454))
# Equal arc-length parametrisation on the sloping 3D curve
L=[0.0];prev=crown(0,1.82)
for i in range(1,961):
    p=crown(ang(i,960),1.82);L.append(L[-1]+(p-prev).length);prev=p
for j in ran(16):
    length=L[-1]*(j+.22)/16
    i=bisect.bisect_left(L,length)
    t=ang(i-1+(length-L[i-1])/(L[i]-L[i-1]),960)
    p=crown(t,1.82,2.13)
    dr=crown(t+.001,1.82)-crown(t-.001,1.82)
    a=atan2(dr.y,dr.x)-pi/2
    m=Mesh()
    def cyl(lo,hi,r,mat,r2=None):
        m.cyl(p.x,p.y,p.z+lo,p.z+hi,r,mat,36,r2)
    m.box(p-Z*1.69,(1.34,1.31,.49),dark,a)
    cyl(-1.59,-1.32,.63,silver,.85)
    cyl(-1.37,-1.19,.84,sunset,1.09)
    cyl(-1.19,-1.09,1.1,enamel,1.18)
    cyl(-1.085,-1.02,1.15,deck)
    cyl(-1.02,-.72,.49,red)
    cyl(-.72,-.62,.89,deck)
    m.sphere(p,(1.6,1.6,1.57),crystal,36,17,-.799,.874)
    for k in ran(8):
        az=a+ang(k+.5,8)
        m.wire([p+polar(az,1.612*cos(h),1.587*sin(h)) for h in [lerp(-.801,.901,l/16) for l in ran(17)]],.059 if k%2==0 else .04,sunset if k%2==0 else silver,7)
    for z,r,th,mt in [(-1.08,1.18,.069,sunset),(-.35,1.576,.028,silver),(1.15,1.108,.093,sunset),(1.27,.98,.035,lit),(1.45,.63,.041,silver)]:
        cir(m,p+Z*z,r,th,mt,36)
    cyl(1.14,1.26,1.1,sunset,1.03)
    cyl(1.26,1.45,1.035,enamel,.689)
    cyl(1.45,1.52,.699,enamel,.61)
    cyl(1.52,1.564,.553,blue,.49)
    m.box(p+Z*1.57,(.61,.127,.017),enamel,a+.35)
    cab=m.obj('球舱  %02d  |  Ø 3.2 m'%(j+1),pods,p)
    cab['diameter_m']=3.2

# Octagonal lattice mast, outdoor observation station and twin guided drop tracks
m=Mesh();f=Mesh();e=Mesh()
for za,zb,ra,rb,span,r,closed in [(444,488,6.75,5.82,10,.516,True),(488,506,5.82,5.24,4,.421,False),(506,535,4.24,3.82,7,.29,False),(535,542,2.68,2.45,2,.218,False)]:
    m.cyl(0,0,za,zb,ra-.39 if closed else ra*.62,tube if closed else dark,8,rb-.39 if closed else rb*.62,False,pi/8)
    for i in ran(8):
        a=ang(i+.5,8);b=a+pi/4
        m.rod(polar(a,ra,za),polar(a,rb,zb),r,white,16,r*.91)
        for j in ran(span):
            z0=lerp(za,zb,j/span);z1=lerp(za,zb,(j+1)/span)
            r0=lerp(ra,rb,j/span);r1=lerp(ra,rb,(j+1)/span)
            m.rod(polar(a,r0,z0),polar(b,r0,z0),.43*r,ring,8)
            m.rod(polar(a if j%2 else b,r0,z0),polar(b if j%2 else a,r1,z1),r*.51,brace,10)
            if not closed:
                m.rod(polar(b if j%2 else a,r0,z0),polar(a if j%2 else b,r1,z1),r*.22,silver,8)
            else:
                m.rod(polar(a,r0-.39,z0),polar(b,r1-.39,z1),r*.09,dark,6)
                m.rod(polar(b,r0-.39,z0),polar(a,r1-.39,z1),r*.09,dark,6)
for h,r in [(488,9.62),(493.45,6.75),(505.93,6.18),(519.3,4.85),(535,4.94),(541.72,3.12)]:
    f.cyl(0,0,h-.56,h,r*.91,enamel,8,r,False,pi/8)
    f.cyl(0,0,h,h+.13,r,gold if h==488 else dark,8,None,False,pi/8)
    rim(f,ellipse(r,r,h-.21,pi/8,n=8),.074,lit if h==488 else cool)
    for i in ran(8):
        a=ang(i+.5,8);b=a+pi/4
        for z in (.62,1.18):
            f.rod(polar(a,r*.99,h+z),polar(b,r*.99,h+z),.045,gold if h==488 else silver,7)
        for k in ran(4):
            p=polar(a,r*.99,h).lerp(polar(b,r*.99,h),k/4)
            f.rod(p,p+Z*1.2,.049,silver,6)
        if h in (488,505.93,535):
            f.rod(polar(a,r*.64,h-2.52),polar(a,r*.97,h-.19),.127,silver,9)
        if i%2==0:f.sphere(polar(a,r*.985,h+1.28),.142,warn,10,6)
f.cyl(0,0,488.09,492.36,6.69,panes[1],8,None,False,pi/8)
f.cyl(0,0,492.36,493.25,6.77,enamel,8,None,False,pi/8)
for i in ran(8):
    a=ang(i+.5,8);b=a+pi/4
    for k in ran(4):
        p=polar(a,6.73,488.1).lerp(polar(b,6.73,488.1),k/4)
        f.rod(p,p+Z*4.32,.083,enamel,8)
    for z in (488.62,492.28):
        f.rod(polar(a,6.82,z),polar(b,6.82,z),.065,lit,8)
for a in (pi,0):
    for w in (-.81,.81):
        p=polar(a,6.93,454)+polar(a+pi/2,w)
        e.rod(p,p+Z*31.7,.115,dark,10)
        e.rod(p+polar(a,.09),p+polar(a,.09)+Z*31.7,.041,gold,7)
    for j in ran(45):
        p=polar(a,6.86,454+j*.703);v=polar(a+pi/2,.91)
        e.rod(p-v,p+v,.075,dark,6)
    p=polar(a,7.11,456.1 if a==0 else 478.2)
    e.box(p,(.55,2.14,2.68),sunset,a)
    for i in ran(4):
        q=p+polar(a,.46,-.46)+polar(a+pi/2,(i-1.5)*.55)
        e.box(q,(.75,.47,.19),dark,a)
        e.box(q+Z*.51,(.19,.435,1.02),red,a)
m.obj('八边形格构桅杆',mast,(0,0,494))
f.obj('云霄 488 与检修平台',mast,(0,0,488))
e.obj('极速云霄 · 轨道与座舱',mast,(0,0,470))

m=Mesh();g=Mesh()
for za,zb,ra,rb,div in [(541.83,565,2.12,1.92,4),(565,582.6,1.51,1.37,3),(582.6,595.2,1.02,.94,2)]:
    for j in ran(div):
        a=lerp(za,zb,j/div);b=lerp(za,zb,(j+1)/div)
        r=lerp(ra,rb,j/div);w=lerp(ra,rb,(j+1)/div)
        mat=red if (j%2==0)==(za==541.83) else enamel
        m.cyl(0,0,a,b,r,mat,12,w,False)
        m.cyl(0,0,a,a+.133,r+.07,mat,16)
        for k in ran(8):
            t=ang(k,8)
            g.rod(polar(t,r,a),polar(t,w,b),.066,mat,6)
    for i in ran(2):
        z=zb-i*2.14
        m.cyl(0,0,z-.23,z,ra+.69,red,16)
        cir(m,(0,0,z),ra+.68,.076,silver,24)
        for k in ran(8):
            a=ang(k,8)
            g.rod(polar(a,ra+.63,z-2.15),polar(a,ra+.63,z),.076,red,7)
            if i==0 and k%2==0:g.sphere(polar(a,ra+.52,z+.22),.16,warn,10,7)
m.cyl(0,0,595.12,599.57,.4,red,16,.19)
m.cyl(0,0,599.51,600,.16,silver,12,.08)
m.sphere((0,0,599.56),.283,warn,16,10)
m.obj('红白天线  |  600 m',mast,(0,0,542))
g.obj('天线支承与航空障碍灯',mast,(0,0,542))
print('CROWN',len(sc.objects),flush=True)

# A small, removable podium and garden. Architecture around the tower is interpreted as a maquette.
m=Mesh();d=Mesh();g=Mesh()
def disk(a,b,z,h,mat,expand=0):
    m.skin([ellipse(a,b,z,n=192),ellipse(a+expand,b+expand,z+h,n=192)],mat,True)
disk(78,65,-.09,.49,tile,-.37)
disk(77.6,64.6,.401,.19,stone)
disk(66,50,.57,.57,dark)
disk(65.6,49.6,1.14,3.87,panes[0])
disk(66.3,50.3,4.92,.48,silver,1.87)
disk(68.17,52.17,5.4,.26,enamel)
disk(68,52,5.66,.33,stone)
for a,b,z,r,mat in [(76.8,63.8,.61,.086,tile),(68,52,.618,.048,gold),(66.1,50.1,1.09,.071,lit),(66.64,50.64,4.99,.088,lit),(68.1,52.1,5.74,.077,silver),(43.5,34.5,6,.104,tile),(45.1,35.9,6,.065,gold)]:
    rim(d,ellipse(a,b,z,n=192),r,mat)
for a in (ang(i,168) for i in ran(168)):
    p=V((65.67*cos(a),49.67*sin(a),1.09))
    d.rod(p,p+Z*3.93,.108,silver,8)
    if int(round(168*a/T))%3==0:
        d.rod(p+polar(a,.52),p+polar(a,1.25)+Z*4,.18,enamel,10)
for j in (-1,1):
    # entry stairs on the axial approaches
    for k in ran(33):
        b=.594+k*.1634
        y=60.47-.387*k
        m.box((0,j*(y+3.61),.587+(b+.1614-.587)/2),(24.4,.389,b+.1624-.587),stone)
        if k==32:
            m.box((0,j*50.165,5.759),(24.4,3.04,.462),stone)
        if k%4==0:m.box((0,j*(y+3.806),b+.112),(24.24,.018,.037),lit)
    for x in (-12.16,-6,0,6,12.16):
        a=V((x,j*64.24,.64));b=V((x,j*51.61,6.01))
        for k in ran(10):
            p=a.lerp(b,k/9)
            d.rod(p,p+Z*.91,.062,silver,7)
            if abs(x)>10:
                m.box((x,p.y,(p.z+.96)/2),(.65,1.409,p.z-.22),tile)
        d.rod(a+Z*.91,b+Z*.91,.071,gold,8)
    # Entrance canopy, edge bands, glazed vestibule and doors
    m.box((0,j*31.35,9),(12.85,7.1,6.1),panes[1])
    for a in (-5.94,5.94):
        d.rod((a,j*36.8,6),(a,j*35.52,12.25),.169,silver,10)
        d.rod((a,j*36.8,6),(a,j*38.82,12.25),.14,silver,10)
    for k in ran(11):
        x=(k-5)*1.21
        d.rod((x,j*34.96,6),(x,j*34.96,12.2),.062,gold,6)
    for x in (-3.11,3.11):
        m.cyl(x,j*35.16,6.03,9.31,1.56,crystal,32)
        m.cyl(x,j*35.16,9.31,9.55,1.6,gold,32)
        for k in ran(4):
            p=V((x,j*35.16,6.03))+polar(ang(k,4),1.57)
            d.rod(p,p+Z*3.28,.049,silver,6)
        cir(d,(x,j*35.16,9.48),1.615,.037,lit)
    m.box((0,j*35.45,12.28),(16,9.3,.4),silver)
    m.box((0,j*35.45,12.31),(16.09,9.37,.11),lit)
    for x in (-18.6,18.6):
        for k in ran(5):
            p=V((x,j*(33+3.4*k),5.99))
            d.rod(p,p+Z*2.42,.08,dark,8)
            d.rod(p+Z*2.42,p+Z*3.11,.122,lit,8)
    for x in (-1,1):
        for k in ran(15):
            t=math.asin(.317)+.079*k
            p=V((x*67.35*sin(t),j*51.35*cos(t),6))
            q=V((x*67.35*sin(t+.079),j*51.35*cos(t+.079),6))
            d.rod(p+Z*1.04,q+Z*1.04,.057,silver,7)
            for l in ran(3):
                r=p.lerp(q,l/3);d.rod(r,r+Z*1.04,.044,dark,6)
for j in ran(4):
    a0=(.14,.37,.14,.37)[j]+j*pi/2
    a1=(1.19,1.43,1.19,1.43)[j]+j*pi/2
    def arc(a,b,z):
        return [V((a*cos(t),b*sin(t),z)) for t in (lerp(a0,a1,k/48) for k in ran(49))]
    for a,b,c,dd,z,ma in [(64.5,48.5,49,38,6.36,tile),(64,48,49.5,38.5,6.42,lawn)]:
        pts=arc(a,b,z)+arc(c,dd,z)[::-1]
        m.skin([[p-Z*(z-5.975) for p in pts],pts],ma)
    for k in ran(17):
        t=lerp(a0+.05,a1-.05,k/16)
        v=rng.uniform(0,1)
        p=V(((53+8*v)*cos(t),(40+6*v)*sin(t),6.39))
        ht=rng.uniform(2.1,4.1)
        g.rod(p,p+Z*ht,.112,deck,6,.073)
        for i in ran(5):
            w=rng.uniform(.65,1.37)
            v=p+Z*(ht+rng.uniform(-.44,.67))+polar(ang(i,5),rng.uniform(.3,.95))
            g.rod(p+Z*ht*.57,v,.076,deck,5,.04)
            g.sphere(v,(w*1.13,w,w*rng.uniform(.79,1.28)),rng.choice(leaves),8,5,soft=False)
# Radiating pavement joints
for i in ran(72):
    t=ang(i,72)
    d.rod((43.7*cos(t),34.7*sin(t),5.991),(67.5*cos(t),51.5*sin(t),5.991),.022,tile,5)
    d.rod((66.2*cos(t),50.2*sin(t),.59),(76.8*cos(t),63.8*sin(t),.59),.027,tile,5)
m.obj('入口裙房与弧形广场',base)
d.obj('入口雨篷支架、栏杆与照明',base)
g.obj('屋顶花园 · 乔木',base)

# Environment lighting and sky. The world is continuous to the horizon; shadow surface can be hidden.
world=bpy.data.worlds.new('珠江天光  |  River sky')
sc.world=world
nt=world.node_tree
nt.nodes.clear()
wout=node(nt,'ShaderNodeOutputWorld',620,120)
bk=node(nt,'ShaderNodeBackground',391,120)
tc=node(nt,'ShaderNodeTexCoord',-1270,150)
sep=node(nt,'ShaderNodeSeparateXYZ',-1080,180)
link(nt,tc.outputs['Normal'],sep.inputs[0])
alt=mathnode(nt,'MULTIPLY',sep.outputs['Z'],-2.23,-895,135)
alt=mathnode(nt,'ADD',alt,.12,-711,120)
dc=ramp(nt,alt,[(0,(1.075,.769,.588)),(.132,(.75,.744,.789)),(.38,(.278,.5,.733)),(.79,(.064,.228,.46)),(1,(.044,.129,.285))],-484,301)
nc=ramp(nt,alt,[(0,(.038,.034,.106)),(.17,(.023,.042,.116)),(.48,(.005,.015,.054)),(.86,(.002,.004,.014)),(1,(.001,.002,.008))],-484,-36)
sky=mix(nt,dc,nc,0.,-128,220)
flip(sky.inputs[0],0,1)
link(nt,sky.outputs[0],bk.inputs['Color'])
light_ray=node(nt,'ShaderNodeLightPath',-142,-105)
mul=mathnode(nt,'MULTIPLY',light_ray.outputs['Is Camera Ray'],.59,64,-57)
bgpower=mathnode(nt,'ADD',mul,.335,242,-129)
link(nt,bgpower,bk.inputs['Strength'])
link(nt,bk.outputs[0],wout.inputs['Surface'])
ground=paint('展台 · 雾蓝灰',(.47,.55,.62),.105,.39)
nt=ground.node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
flip(bs.inputs['Base Color'],(.47,.55,.62,1),(.047,.078,.154,1))
flip(bs.inputs['Roughness'],.43,.205)
geo=node(nt,'ShaderNodeNewGeometry',-1010,260)
dist=node(nt,'ShaderNodeVectorMath',-790,260)
dist.operation='LENGTH'
link(nt,geo.outputs[0],dist.inputs[0])
f=mathnode(nt,'DIVIDE',dist.outputs[1],1120,-569,251)
soft=ramp(nt,f,[(.1,(0,0,0)),(.92,(1,1,1))],-363,279)
mx=node(nt,'ShaderNodeMixShader',375,405)
tr=node(nt,'ShaderNodeBsdfTransparent',60,575)
link(nt,soft,mx.inputs[0]);link(nt,bs.outputs[0],mx.inputs[1]);link(nt,tr.outputs[0],mx.inputs[2])
surface=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
surface.location=(650,370);link(nt,mx.outputs[0],surface.inputs[0])
p=Mesh()
p.cyl(0,0,-1.1,-.075,3500,ground,128)
plane=p.obj('摄影棚地坪  |  Studio floor',studio)
plane.hide_set(True)
def sunshine(name,az,alt,power,night,angle,color):
    data=bpy.data.lights.new(name,'SUN')
    o=bpy.data.objects.new(name,data)
    studio.objects.link(o)
    o.location=polar(radians(az),490,310+490*tan(radians(alt)))
    o.rotation_euler=(V((0,0,310))-o.location).to_track_quat('-Z','Y').to_euler()
    data.angle=radians(angle);data.color=color
    for k,v in ((1,power),(2,night),(3,power)):
        data.energy=v;data.keyframe_insert(data_path='energy',frame=k)
    o.hide_set(True)
sunshine('日光  |  Key',-151,28,5.04,.047,5.5,(1,.812,.623))
sunshine('轮廓光  |  Rim',35,34,2.48,.19,9,(.66,.825,1))
def camera(title,az,dist,height,aim,vsize):
    d=bpy.data.cameras.new(title)
    c=bpy.data.objects.new(title,d)
    cams.objects.link(c)
    c.location=polar(radians(az),dist,height)
    c.rotation_euler=(V((0,0,aim))-c.location).to_track_quat('-Z','Y').to_euler()
    d.sensor_fit='VERTICAL'
    d.sensor_height=36
    d.lens=(c.location-V((0,0,aim))).length*36/vsize
    d.clip_start=.15;d.clip_end=9000;d.display_size=8
    d.passepartout_alpha=1
    c.hide_set(True)
    return c
day=camera('01   全塔  |  Elevation',-96,1120,185,284,690)
night=camera('02   灯光  |  Evening',-96,1120,185,284,690)
detail=camera('03   摩天轮  |  Roof',19,89,528,458,86)
detail2=camera('04   塔腰  |  Lattice',-88,88,222,241,122)
detail3=camera('05   从广场仰望  |  Ascending',-106,89,9,89,190)
for k,c in enumerate((day,night,detail,detail2,detail3),1):
    marker=sc.timeline_markers.new(c.name,frame=k);marker.camera=c
sc.camera=day
sc.frame_set(1)
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=24
sc.cycles.max_bounces=5
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=4
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.034
sc.cycles.adaptive_min_samples=4
sc.render.resolution_x=1440;sc.render.resolution_y=2400;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
sc.render.filepath='//CantonTower_'
try:sc.view_settings.look='AgX - Medium High Contrast'
except TypeError:pass
sc.view_settings.exposure=.06
sc.render.filter_size=1.15
sc.render.compositor_device='CPU'
sc.render.compositor_denoise_device='CPU'
comp=bpy.data.node_groups.new("夜色  |  Optical bloom",'CompositorNodeTree')
sc.compositing_node_group=comp
comp.interface.new_socket(name="Image",in_out='OUTPUT',socket_type='NodeSocketColor')
source=node(comp,'CompositorNodeRLayers',-360,0)
glow=node(comp,'CompositorNodeGlare',-40,0)
glow.inputs['Type'].default_value='Fog Glow'
glow.inputs['Size'].default_value=.46
glow.inputs['Quality'].default_value='High'
glow.inputs['Threshold'].default_value=.67
glow.inputs['Saturation'].default_value=1.29
flip(glow.inputs['Strength'],.007,.46)
output=node(comp,'NodeGroupOutput',290,0)
link(comp,source.outputs['Image'],glow.inputs['Image'])
link(comp,glow.outputs['Image'],output.inputs[0])
# Saved inspection view. Neither camera or studio geometry interferes with orbiting.
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            for s in a.spaces:
                if s.type!='VIEW_3D':continue
                s.clip_start=.1;s.clip_end=10000;s.lens=53
                s.region_3d.view_rotation=(V((0,0,295))-V((145,-1070,287))).to_track_quat('-Z','Y')
                s.region_3d.view_perspective='ORTHO'
                s.region_3d.view_distance=950
                s.region_3d.view_location=V((0,0,295))
                if screen.name=='Layout':
                    s.camera=day
                    s.region_3d.view_perspective='CAMERA'
                    s.region_3d.view_camera_zoom=-2
                s.overlay.show_overlays=False
                s.shading.type='SOLID';s.shading.light='STUDIO'
                s.shading.studio_light='paint.sl';s.shading.color_type='MATERIAL'
                s.shading.show_cavity=True;s.shading.cavity_type='BOTH'
                s.shading.cavity_ridge_factor=1.25;s.shading.cavity_valley_factor=1.45
                s.shading.show_specular_highlight=True
                s.shading.background_type='VIEWPORT';s.shading.background_color=(.037,.061,.091)
                s.shading.show_object_outline=False
bpy.context.view_layer.update()
print('SCENE',len(sc.objects),sum(len(o.data.polygons) for o in sc.objects if o.type=='MESH'),flush=True)
def render(i,w,h,samples,path):
    sc.frame_set(i)
    print('RENDER',i,sc.camera.name,w,h,samples,flush=True)
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.cycles.samples=samples
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
if 'draft' in args:
    for i in (int(k) for k in args[1:]):
        w,h=[(520,1100),(520,1100),(630,860),(530,860),(540,850)][i-1]
        render(i,w,h,4,Path('/private/tmp/gzt-model-ref')/('draft%d.png'%i))


if 'draft' not in args:
    sc.frame_set(1)
    sc.camera=day
    sc['说明']='切换帧 1–5 选择机位、日夜，F12 渲染。请查看文本编辑器内的《广州塔 · 使用说明》。'
    sc['整体高度 m']=600.0
    sc['参考标高 m']=454.0
    sc['斜柱数量']=24
    sc['斜环数量']=46
    sc['球舱数量']=16
    sc['模型用途']='建筑外观展示。未按施工图测绘。'
    note=bpy.data.texts.new('广州塔 · 使用说明')
    note.write("""广州塔    CANTON TOWER                                     1 m / unit
──────────────────────────────────────────────────────────────────────
在时间轴上切换帧，按 F12 渲染该帧。五帧是固定视图预设。
  01    全塔日景
  02    全塔夜景 · 渐变灯光
  03    塔冠俯视 · 摩天轮、屋面看台和云霄 488
  04    塔腰 · 斜撑、环梁与环绕核心筒的栈道
  05    地面仰视

在相机视图中旋转即可自由查看。若没有数字小键盘，可用“视图 → 摄像机 → 活动摄像机”返回构图。
默认实体预览使用材质色。查看夜景请在第 2 帧使用渲染预览或 F12。
所有灯光与材质均已包含在文件内。无需插件和外链贴图，无需执行脚本。
需要单独使用建筑时，选择或追加“广州塔 / CANTON TOWER”集合。
摄影棚地面、灯光和相机在工作视图里隐藏，渲染时正常工作。
第 07 组可单独隐藏。主柱和球舱可以逐件编辑，其余重复构件按部位合并为网格。

造型说明
  地面原点为塔轴，天线尖端标高 600 m。塔冠以 454 m 为参考，外缘随坡度起伏。
  24 根渐缩直柱贯通上下两个错位椭圆，配 46 道内收斜环梁、45 层斜撑。
  通过截面尺寸和实景校准转角及偏心。280 m 处外轮廓约为 27.2 × 20.7 m。
  16 个直径 3.2 m 的座舱沿倾斜 15.5° 的椭圆轨道按弧长均布。
  外观参考公开资料。幕墙分格、楼板、节点、内部栈道、设备、基座和景观为视觉简化，
  不是实测工程模型。未制作真实室内、地下工程和周边城市。灯光为展示方案。

结构资料与照片参考
  广州市英文网站 · 外筒与总高
  https://www.eguangzhou.gov.cn/globalgzpastandpresence/content/post_31123.html
  ASCE Journal of Structural Engineering · 截面尺寸与结构概况
  https://doi.org/10.1061/(ASCE)ST.1943-541X.0002085
  绿建资讯网 · 功能分区标高
  https://www.gbwindows.org/news/201911/13601.html
  广州日报 · 轨道与球舱
  https://news.sina.com.cn/o/2011-09-02/091623094042.shtml
  港铁高速铁路 · 塔顶实拍
  https://www.highspeed.mtr.com.hk/tc/travel/theme-detail.html?article=84
  海心沙江景 · Wikimedia Commons
  https://commons.wikimedia.org/wiki/File:Canton_Tower_near_Haixinsha_Port.jpg
""")
    for a in bpy.data.screens:
        for area in a.areas:
            if area.type=='TEXT_EDITOR':area.spaces.active.text=note
    # Mesh.validate checks indices and degenerate faces before the file is saved.
    invalid=[]
    for obj in sc.objects:
        if obj.type=='MESH' and obj.data.validate(verbose=False):
            invalid.append(obj.name)
    print('Mesh corrections:',invalid)
    print('Layout',[(a.name,[s.spaces.active.region_3d.view_perspective for s in a.areas if s.type=='VIEW_3D']) for a in bpy.data.screens[:3]])
    bpy.context.view_layer.update()
    assert len(pods.objects)==16 and len(shafts.objects)==24
    assert abs(max((o.matrix_world@V(c)).z for o in root.all_objects for c in o.bound_box)-600)<.002
    # Avoid overwriting an edited original on a later rebuild.
    target=out/'广州塔_CantonTower.blend'
    if target.exists():target=out/('广州塔_CantonTower_'+time.strftime('%Y%m%d_%H%M%S')+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    print('SAVED',target,flush=True)
    if 'final' in args:
        for k,w,h,s,n in [(1,1440,2640,22,'01_日景'),(2,1440,2640,24,'02_夜景'),(3,1440,1920,24,'03_塔顶'),(5,1080,1620,16,'05_仰视'),(4,1080,1620,16,'04_塔腰')]:
            render(k,w,h,s,out/(n+'.png'))

