# 题库记录 legacy-9e1247d50017：串联规则只在单一路径时成立
# 珠子密度 = 电流。2 A 经 12 Ω 后分到 18 Ω 与 36 Ω：4/3 A 与 2/3 A，所以间距为 1 : 1.5 : 3。瓷管长度按电阻 12:18:36
import os,sys;HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,"..","scripts"))
from scene import *
reset('#20242a',.45)
st=noise(mat('slate','#23262b',rough=.5),2.2,'#16181c','#30343a',bump=.25,bscale=34);box((0,0,-.3),(60,40,.6),st)
br=mat('brass','#c8964a',metal=1,rough=.24);am=mat('bead','#ff9d2e',rough=.05,trans=.7,ior=1.45,emit=.35,emitcol='#ff7a10');red=mat('redbead','#e0301c',rough=.05,trans=.6,ior=1.45,emit=.4,emitcol='#d01808')
ce=mat('ceramic','#ece6da',rough=.32,coat=.5,sss=.1)
bead=sphere((0,0,-9),.2,am,32);bead2=sphere((0,0,-9),.2,red,32)
def rail(P):
    P=np.array(P,float)
    for off in(-.21,.21):
        T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N_=np.c_[-T[:,1],T[:,0]];Q_=P+N_*off
        curve([(x,y,.12) for x,y in Q_],.045,br)
def arc(P):P=np.array(P);return P,np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
def beads(P,step,b,phase=0,skip=()):
    P,L=arc(P);d=phase
    while d<L[-1]:
        x,y=np.interp(d,L,P[:,0]),np.interp(d,L,P[:,1])
        if not any(a-.1<x<c+.1 for a,c in skip):inst(b,(x,y,.32))
        d+=step
def tube(x0,ohm,y):
    L=ohm*.115
    for r,h in((.42,L),):
        o=cyl((x0+L/2,y,.36),r,h,ce,(0,math.pi/2,0),64);b=o.modifiers.new('b','BEVEL');b.width=.09;b.segments=5;b.limit_method='ANGLE';smooth(o)
    for x in(x0+.03,x0+L-.03):cyl((x,y,.36),.46,.12,br,(0,math.pi/2,0),64)
    return(x0,x0+L)
line=lambda x0,x1,y:[(x,y) for x in np.linspace(x0,x1,60)]
d=.62;yt,yb=2.9,-1.0
a=tube(-5.6,12,yt);b=tube(1.4,18,yt);rail(line(-13,13,yt));beads(line(-13,13,yt),d,bead,.1,(a,b))
c=tube(-5.6,12,yb);e=tube(1.4,18,yb);rail(line(-13,13,yb))
xs,xe=-2.2,7.6;s=lambda t:t*t*(3-2*t);dy=2.35
br_=[(xs+2.4*t,yb-dy*s(t)) for t in np.linspace(0,1,40)]+[(x,yb-dy) for x in np.linspace(xs+2.5,xe-2.5,40)]+[(xe-2.4+2.4*t,yb-dy+dy*s(t)) for t in np.linspace(0,1,40)]
rail(br_);f=tube(.75,36,yb-dy)
beads(line(-13,xs,yb),d,bead,.1,(c,));beads(line(xs,xe,yb),d*1.5,bead,d*.6,(e,));beads(br_,d*3,bead2,d*1.9,(f,));beads(line(xe,13,yb),d,bead,d*1.1)
area((-9,-6,11),(0,0,0),1500,2.5,'#fff0dc');area((10,9,8),(0,0,0),700,6,'#a9c8ff');area((0,-12,7),(0,0,0),250,8)
cam((0,-15.5,13.6),(.6,-.55,0),50,6)
render('串联规则的单一路径前提',exp=.9)
