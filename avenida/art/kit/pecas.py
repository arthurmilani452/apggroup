"""
As peças do kit de telas da Avenida (o mesmo desenho do kit_avenida.ai): traço de nanquim com grossura que varia, cor chapada e retícula
de quadrinho. Aqui saem só as peças que o jogo usa, uma imagem por peça, para o Skin.luau montar botão, painel, aba e balão.

  python3 avenida/art/kit/pecas.py            # desenha tudo de novo em avenida/art/kit/*.png (precisa do node e do Chromium do ambiente)
  python3 tools/roblox_assets.py upload avenida/art/kit --creator group:869887016 --kind image --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau

  kit_chapa, kit_aro      o miolo (branco: a tela pinta) e o contorno (branco: a tela pinta de tinta) dos botões; kit_lisa: o miolo sem
                          a sombra, dos cartões e plaquinhas
  kit_aba, kit_aba_aro    a aba de pasta; kit_balao, kit_balao_aro: o balão de fala, com a ponta embaixo, na esquerda
  kit_painel_aro          o contorno grosso do painel, mais pesado embaixo
  kit_brilho              a pincelada de luz do canto de cima
  kit_reticula            a faixa de pontinhos dos botões; kit_pontos: a dos painéis (as duas se repetem para os lados)
  kit_raios, kit_estouro  os raios do cartão da loja e o estouro do ASSALTO!
  kit_i_<nome>            os ícones do canto da tela e da fuga
As que esticam são cortadas em nove (9-slice), pelos números de MARGEM, SOBRA e RAIO. O Skin.luau usa os mesmos números
(test_kit.py confere).
"""
import json, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
INK, NIGHT, NIGHT2, NIGHT3, PAPER, PAPER2 = "#0E1027", "#171B39", "#242C54", "#3B4785", "#FFF5DA", "#F0D9A8"
YEL, YEL2, YEL3, GRN, GRN2, GRN3 = "#FFCE22", "#F08C00", "#FFF0A0", "#35D97C", "#12934F", "#B6FFD2"
RED, RED2, RED3, BLU, BLU2, BLU3 = "#FF3455", "#B3123A", "#FFB0B8", "#3D8BFF", "#1B4FC4", "#BFE0FF"
PUR, PUR2, PUR3, GRY, GRY2, GRY3 = "#A35BFF", "#6426C2", "#E3C8FF", "#8390BC", "#56609A", "#C9D2F0"
WHITE = "#FFFFFF"
CIFRAO = "M8.12 4.12C8.24 3.51 8.35 2.90 8.47 2.29C8.58 1.75 8.71 1.18 8.87 0.57C9.02 -0.04 9.19 -0.61 9.38 -1.14C8.01 -1.26 6.63 -1.72 5.23 -2.52C3.84 -3.32 2.50 -4.54 1.20 -6.18C2.57 -8.96 3.95 -11.75 5.32 -14.53C5.66 -13.84 6.16 -13.13 6.81 -12.39C7.46 -11.64 8.16 -11.01 8.92 -10.50C9.69 -9.98 10.39 -9.73 11.04 -9.73C12.03 -9.73 12.93 -10.04 13.73 -10.67C14.53 -11.30 14.93 -12.40 14.93 -13.96C14.93 -14.95 14.43 -15.99 13.42 -17.08C12.40 -18.16 11.30 -19.28 10.07 -20.37C8.77 -21.51 7.64 -22.78 6.66 -24.17C5.69 -25.56 5.21 -27.02 5.21 -28.55C5.21 -30.15 5.64 -31.62 6.52 -32.95C7.40 -34.29 8.57 -35.49 10.04 -36.56C11.51 -37.62 13.08 -38.52 14.76 -39.24C15.06 -40.66 15.34 -41.82 15.59 -42.73C15.84 -43.65 16.11 -44.60 16.42 -45.59C19.03 -45.90 21.64 -46.21 24.26 -46.51C23.49 -44.58 22.73 -42.66 21.97 -40.73C24.10 -40.66 25.87 -40.06 27.26 -38.93C28.65 -37.81 29.35 -36.06 29.35 -33.70C29.35 -33.43 29.34 -33.17 29.32 -32.92C29.30 -32.68 29.27 -32.42 29.23 -32.15C29.20 -31.88 29.16 -31.63 29.12 -31.38C29.08 -31.13 29.04 -30.85 29.00 -30.55C26.26 -29.94 23.51 -29.33 20.77 -28.72C20.80 -29.14 20.85 -29.45 20.94 -29.63C20.98 -29.71 21.00 -29.82 21.00 -29.98C21.00 -31.16 20.78 -32.00 20.34 -32.49C19.90 -32.99 19.37 -33.24 18.76 -33.24C18.34 -33.24 17.86 -33.11 17.31 -32.87C16.75 -32.62 16.28 -32.26 15.88 -31.78C15.47 -31.30 15.27 -30.70 15.27 -29.98C15.27 -29.10 15.82 -28.24 16.91 -27.40C17.99 -26.56 19.18 -25.64 20.48 -24.66C21.74 -23.70 22.91 -22.42 24.00 -20.80C25.09 -19.17 25.63 -17.16 25.63 -14.76C25.63 -12.74 25.21 -10.87 24.37 -9.15C23.53 -7.44 22.37 -5.96 20.88 -4.72C19.39 -3.48 17.70 -2.56 15.79 -1.95C15.64 -0.88 15.51 0.19 15.42 1.26C15.32 2.33 15.27 3.07 15.27 3.49C12.89 3.70 10.51 3.91 8.12 4.12Z"  # o cifrão da Bangers em curvas (letra livre, licença OFL)
out, clips = [], 0

# ---------------------------------------------------------------- o traço (as contas são as do kit)
def rs(p,step=4.0):
    p=np.asarray(p,float); q=np.vstack([p,p[:1]]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    n=max(12,int(d[-1]/step)); t=np.linspace(0,d[-1],n,endpoint=False); return np.c_[np.interp(t,d,q[:,0]),np.interp(t,d,q[:,1])]
def cat(pts,k=10):
    P=np.asarray(pts,float); n=len(P); o=[]
    for i in range(n):
        a,b,c,d=P[i-1],P[i],P[(i+1)%n],P[(i+2)%n]
        for t in np.linspace(0,1,k,endpoint=False):
            o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return rs(o,3)
def corner(pts,r=10,k=6):
    P=np.asarray(pts,float); n=len(P); R=r if hasattr(r,'__len__') else [r]*n; o=[]
    for i in range(n):
        a,b,c=P[i-1],P[i],P[(i+1)%n]; u=(a-b)/np.hypot(*(a-b)); v=(c-b)/np.hypot(*(c-b)); q=min(R[i],np.hypot(*(a-b))/2.05,np.hypot(*(c-b))/2.05)
        s,e=b+u*q,b+v*q
        for t in np.linspace(0,1,k): o.append((1-t)**2*s+2*t*(1-t)*b+t*t*e)
    return rs(o,3)
def ell(x,y,a,b,rot=0):
    t=np.linspace(0,2*math.pi,60,endpoint=False); c,s=math.cos(rot),math.sin(rot); X,Y=a*np.cos(t),b*np.sin(t); return np.c_[x+X*c-Y*s,y+X*s+Y*c]
def wob(n,seed,amp):
    r=np.random.default_rng(seed); t=np.linspace(0,2*math.pi,n,endpoint=False); return amp*sum(r.normal()*np.sin(k*t+r.uniform(0,6.28))/k for k in (2,3,5,7))/1.6
def norm(p):
    d=np.roll(p,-2,0)-np.roll(p,2,0); d/=np.maximum(np.hypot(*d.T),1e-9)[:,None]; n=np.c_[d[:,1],-d[:,0]]
    a=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]); return n if a>0 else -n
def off(p,w): return p+norm(p)*np.asarray(w).reshape(-1,1) if np.ndim(w) else p+norm(p)*w
def d(p,step=9):
    q=rs(p,step); n=len(q); s=f"M{q[0][0]:.1f} {q[0][1]:.1f}"
    for i in range(n):
        a,b,c,e=q[i-1],q[i],q[(i+1)%n],q[(i+2)%n]; h1=b+(c-a)/6; h2=c-(e-b)/6; s+=f"C{h1[0]:.1f} {h1[1]:.1f} {h2[0]:.1f} {h2[1]:.1f} {c[0]:.1f} {c[1]:.1f}"
    return s+"Z"
def add(s): out.append(s)
def fill(p,c,step=6,**k): add(f'<path d="{d(p,step)}" fill="{c}"'+''.join(f' {a.replace("_","-")}="{b}"' for a,b in k.items())+'/>')
def ink(p,w=5,bias=2.4,seed=1,amp=.7,step=6):
    n=norm(p); W=w+bias*(n@np.array([.45,.89]))+wob(len(p),seed,amp); fill(p+n*W[:,None],INK,step)
class clip:
    def __init__(s,p,step=6): s.p=p; s.step=step
    def __enter__(s):
        global clips; clips+=1; add(f'<clipPath id="corte{clips}"><path d="{d(s.p,s.step)}"/></clipPath><g clip-path="url(#corte{clips})">')
    def __exit__(s,*a): add('</g>')
class g:
    def __init__(s,n,t=''): s.n=n; s.t=t
    def __enter__(s): add(f'<g id="{s.n}"'+(f' transform="{s.t}"' if s.t else '')+'>')
    def __exit__(s,*a): add('</g>')
def brush(pts,w,c,tail=.0):
    P=np.asarray(pts,float); n=len(P); o=[]
    if n>2:
        Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]])
        for i in range(1,n):
            a,b,cc,e=Q[i-1],Q[i],Q[i+1],Q[i+2]
            for t in np.linspace(0,1,10,endpoint=False): o.append(.5*((2*b)+(-a+cc)*t+(2*a-5*b+4*cc-e)*t*t+(-a+3*b-3*cc+e)*t**3))
        o.append(P[-1])
    else: o=[P[0]+(P[1]-P[0])*t for t in np.linspace(0,1,20)]
    o=np.array(o); T=np.gradient(o,axis=0); T/=np.hypot(*T.T)[:,None]; N=np.c_[-T[:,1],T[:,0]]; t=np.linspace(0,1,len(o)); W=w/2*np.sin(np.pi*np.clip(t*(1-tail)+tail*.5,0.02,.98))**.55
    fill(np.vstack([o+N*W[:,None],(o-N*W[:,None])[::-1]]),c,4)
def dots(x0,y0,x1,y1,c,gap=13,big=4.6,up=True,op=.35):
    s=[]
    for j,y in enumerate(np.arange(y0,y1,gap*.87)):
        k=(y-y0)/(y1-y0); r=big*(k if up else 1-k)
        if r<.7: continue
        for x in np.arange(x0+(gap/2 if j%2 else 0),x1,gap): s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}"/>')
    add(f'<g fill="{c}" opacity="{op}">'+''.join(s)+'</g>')
def plate(x,y,w,h,r=16,t=(0,0,0,0,0,0,0,0),seed=1):
    # chapa torta de propósito: cada canto sai um pouco do lugar
    a=t; p=corner([(x+a[0],y+a[1]),(x+w+a[2],y+a[3]),(x+w+a[4],y+h+a[5]),(x+a[6],y+h+a[7])],r); return off(p,wob(len(p),seed,.8))

# ---------------------------------------------------------------- ícones (cada um num quadro de 100 x 100)
def i_bomba():
    b=ell(47,60,31,31); ink(b,4.6,2.4,1); neck=corner([(56,24),(74,35),(67,47),(49,37)],4)
    ink(neck,4.4,2,2); fill(b,'#3E4780')
    with clip(b): fill(ell(38,50,33,33),'#59659F'); dots(48,52,84,94,INK,8,2.6,True,.45)
    fill(neck,YEL); 
    with clip(neck): fill(corner([(66,28),(80,36),(70,52),(60,44)],2),YEL2)
    brush([(66,31),(74,20),(84,20)],7.5,INK,.35); brush([(67,30),(74,21),(83,21)],3.2,PAPER,.35)
    s=[]; 
    for k in range(16): r=[15,6.6][k%2]*[1,.82,1.12,.9][(k//2)%4]; a=k*math.pi/8+.2; s.append((86+r*math.cos(a),17+r*math.sin(a)))
    st=corner(s,1.2,3); ink(st,3.4,1.2,4,.3,3); fill(st,RED,3); fill(np.array(st)*.56+np.array([86,17])*.44,YEL,3)
    brush([(24,59),(26,46),(36,37)],5.5,WHITE); brush([(41,34.5),(44,33.6)],4.5,WHITE)
    fill(np.vstack([ell(40,69,6.5,6.2)]),WHITE,3); fill(ell(49,63,8.5,8.5),WHITE,3); fill(ell(59,67,7.4,7),WHITE,3); fill(corner([(35,66),(65,66),(65,74.6),(36,75)],4),WHITE,3)
def i_casca():
    gom=[[(50,30),(35,37),(17,56),(7,74),(9,83),(19,81),(31,72),(46,52),(56,40)],[(50,30),(64,36),(83,54),(94,72),(93,81),(83,80),(69,70),(54,52),(44,40)]]
    P=[cat(q) for q in gom]; mid=cat([(41,38),(35,60),(38,83),(48,95),(58,92),(65,72),(62,50),(58,37)]); st=corner([(43,8),(53,5),(59,34),(44,40)],3)
    for k,p in enumerate(P): ink(p,4.6,2.2,k+3)
    ink(mid,4.6,2.2,6); ink(st,4.4,2,7)
    for k,p in enumerate(P):
        fill(p,YEL)
        with clip(p): fill(cat([(50,44),(33,66),(6,84),(20,96),(52,70)] if k==0 else [(52,44),(69,66),(96,82),(80,96),(50,70)]),PAPER)
    fill(mid,YEL)
    with clip(mid): fill(cat([(56,36),(59,62),(48,98),(76,92),(74,50)]),YEL2,opacity=.75); dots(38,58,66,98,YEL2,7,1.9,True,.6)
    fill(st,YEL); 
    with clip(st): fill(corner([(51,4),(62,4),(64,40),(54,40)],1),YEL2,opacity=.75)
    fill(corner([(43,8),(53,5),(54.5,12),(44,15)],2),'#7A4A1E',3)
    fill(ell(48,92,4.6,3.4,-.2),'#7A4A1E',3); fill(ell(11,80,3.6,3,.5),'#7A4A1E',3); fill(ell(90,78,3.6,3,-.5),'#7A4A1E',3)
    brush([(43,46),(41,60),(42,72)],4.4,YEL3); brush([(27,51),(20,60)],3.6,YEL3); brush([(47,17),(49,26)],3,YEL3)
def i_skate():
    dk=cat([(5,30),(9,23),(17,26),(27,37),(60,52),(78,60),(90,58),(96,62),(94,70),(84,75),(70,72),(50,64),(22,51),(10,40)]); wh=[(28,64),(76,87)]
    for x,y in wh: ink(ell(x,y,10,10),4.4,2,int(x))
    ink(dk,4.6,2.4,9); 
    for x,y in wh:
        fill(ell(x,y,10,10),'#2EE6D6'); 
        with clip(ell(x,y,10,10)): fill(ell(x+4,y+6,11,9),'#0F9C98')
        fill(ell(x,y,4.2,4.2),PAPER,3); brush([(x-7,y-1),(x-4,y-6.5)],2.6,WHITE)
    fill(dk,RED)
    top=cat([(7,29),(10,25),(17,28),(27,39),(60,54),(78,62),(90,60),(94,63),(92,65),(80,68),(56,60),(24,46),(11,36)]); fill(top,'#3E4780')
    with clip(top): dots(8,24,96,72,INK,7,2,True,.45)
    fill(corner([(40,45),(52,49),(50,53),(64,57),(47,57),(49,53),(38,50)],.6,3),YEL,3); brush([(15,30),(26,41),(36,45)],2.8,GRY3)
def i_malote():
    b=cat([(38,34),(22,50),(10,72),(16,90),(46,95),(78,91),(88,74),(76,50),(60,34)]); n=cat([(33,14),(42,18),(50,12),(58,18),(67,13),(62,32),(50,35),(37,32)])
    ink(n,4.4,2,3); ink(b,4.8,2.6,4); fill(n,GRN); fill(b,GRN)
    with clip(b): fill(cat([(66,36),(74,60),(62,84),(14,92),(30,110),(100,104),(100,50)]),GRN2,opacity=.65); dots(40,56,92,96,GRN2,8,2.4,True,.6)
    r=corner([(35,29),(64,28),(66,38),(34,39)],4); ink(r,2.6,1,5,.3); fill(r,YEL); brush([(21,68),(25,56),(33,46)],5,GRN3)
    fill(ell(49,68,16.5,16.5),INK); fill(ell(48.6,67.4,13.8,13.8),YEL)
    add(f'<path transform="translate(41.4 77) scale(.44)" d="{CIFRAO}" fill="{INK}"/>')
def i_casa():
    w=corner([(20,46),(80,44),(78,90),(22,92)],4); rf=corner([(50,8),(97,46),(88,57),(50,28),(12,58),(3,47)],5); ch=corner([(68,10),(80,9),(80,34),(68,26)],2)
    ink(ch,4.2,1.6,2); ink(w,4.6,2.4,3); ink(rf,4.6,2.2,4); fill(ch,RED2); fill(w,PAPER)
    with clip(w): fill(corner([(20,40),(80,40),(80,58),(50,34),(20,62)],1),PAPER2); fill(rs([(66,40),(84,40),(84,96),(62,96)]),PAPER2)
    fill(rf,BLU)
    with clip(rf): fill(corner([(50,20),(99,60),(80,66),(50,38),(20,64),(6,58)],1),BLU2,opacity=.7)
    dr=corner([(40,60),(57,59),(57,92),(40,92)],[7,7,1,1]); fill(off(dr,2.6),INK,3); fill(dr,RED,3); fill(ell(52,77,2,2),YEL,2); brush([(16,45),(34,29),(47,18)],4.6,BLU3)
def i_celular():
    p=corner([(29,8),(74,5),(77,91),(31,95)],11); ink(p,4.8,2.6,3); fill(p,'#3E4780'); s=corner([(35,17),(69,15),(71,77),(36,80)],4); fill(off(s,1.8),INK,3); fill(s,BLU3)
    with clip(s): fill(rs([(30,60),(80,52),(80,90),(30,90)]),'#7FDB6A'); fill(corner([(48,90),(56,50),(66,50),(70,90)],1),GRY); dots(34,14,74,40,BLU,7,2,False,.6)
    pin=cat([(53,60),(42,42),(45,30),(55,27),(64,32),(65,43)]); ink(pin,2.8,1.4,5,.3,4); fill(pin,RED,4); fill(ell(54.5,38,4.4,4.4),PAPER,3); fill(ell(54,87,4.4,3.4),GRY3,3); brush([(33,60),(32.5,30),(33,18)],2.8,GRY3)
def i_estrela():
    s=[]
    for k in range(10): r=[43,21][k%2]; a=-math.pi/2+k*math.pi/5+.06; s.append((50+r*math.cos(a),54+r*math.sin(a)))
    p=corner(s,7); ink(p,4.8,2.8,3); fill(p,YEL)
    with clip(p): fill(corner([(54,8),(52,56),(24,92),(80,100),(104,40)],1),YEL2,opacity=.6); dots(50,40,96,98,YEL2,8,2.2,True,.7)
    brush([(21,45),(37,42),(45,24)],5,YEL3)
def i_cadeado():
    o=cat([(24,48),(24,26),(36,9),(63,8),(77,25),(77,48),(65,48),(65,29),(58,20),(42,20),(36,30),(36,48)]); b=corner([(13,44),(88,42),(85,92),(17,94)],11); ink(o,4.4,2,2); fill(o,GRY3)
    with clip(o): fill(rs([(56,4),(82,4),(82,54),(68,54)]),GRY)
    ink(b,4.8,2.8,3); fill(b,YEL)
    with clip(b): fill(rs([(10,74),(40,78),(92,70),(92,98),(10,98)]),YEL2,opacity=.75); dots(14,54,90,76,YEL2,8,2.2,True,.65)
    k=np.vstack([ell(50,64,7,7)]); fill(k,INK,3); fill(corner([(47,66),(53,66),(56,83),(44,83)],1.5),INK,3); brush([(20,68),(20,55),(30,50),(40,49)],4.6,YEL3)

def i_ajustes():
    # a engrenagem: oito dentes tortinhos e o furo
    s = []
    for k in range(8):
        a = k * math.pi / 4 + .1
        for da, r in ((-.27, 32), (-.17, 45), (.17, 45), (.27, 32)):
            s.append((50 + r * math.cos(a + da), 51 + r * math.sin(a + da)))
    p = corner(s, 4, 4); ink(p, 4.8, 2.6, 3, .4, 4); fill(p, GRY3, 4)
    with clip(p, 4): fill(cat([(66, 0), (72, 40), (50, 74), (8, 84), (20, 110), (110, 110), (110, 0)]), GRY); dots(40, 52, 96, 98, GRY2, 8, 2.3, True, .7)
    fill(ell(50, 51, 17.5, 17.5), INK, 3); fill(ell(50, 52, 12.5, 12.5), NIGHT3, 3); brush([(23, 53), (26, 38), (38, 27)], 5, WHITE)
def i_opiniao():
    # o balão de fala com a estrela
    b = cat([(14, 20), (34, 11), (66, 10), (88, 19), (95, 42), (88, 64), (66, 73), (48, 73), (34, 90), (24, 95), (27, 72), (12, 62), (6, 42)]); ink(b, 4.8, 2.6, 3); fill(b, WHITE)
    with clip(b): fill(cat([(80, 0), (84, 44), (56, 64), (10, 60), (10, 110), (110, 110), (110, 0)]), GRY3); dots(30, 46, 98, 80, GRY, 8, 2.2, True, .7)
    s = []
    for k in range(10): r = [25, 12][k % 2]; a = -math.pi / 2 + k * math.pi / 5 + .06; s.append((51 + r * math.cos(a), 43 + r * math.sin(a)))
    p = corner(s, 4, 3); ink(p, 3.2, 1.4, 5, .3, 3); fill(p, YEL, 3)
    with clip(p, 3): fill(corner([(53, 14), (52, 43), (34, 70), (80, 70), (90, 30)], 1), YEL2, opacity=.6)
ICONES = dict(casa=i_casa, celular=i_celular, malote=i_malote, ajustes=i_ajustes, opiniao=i_opiniao, estrela=i_estrela, cadeado=i_cadeado,
              fumaca=i_bomba, casca_banana=i_casca, skate=i_skate)

# ---------------------------------------------------------------- as peças
# por família: (esquerda, cima, direita, baixo). MARGEM: a borda que não estica; SOBRA: quanto a imagem passa do retângulo do botão
MARGEM = {"chapa": (46, 46, 46, 46), "aba": (46, 46, 46, 30), "balao": (86, 48, 48, 74), "painel": (84, 84, 84, 90)}
SOBRA = {"chapa": (14, 14, 14, 14), "aba": (14, 14, 14, 14), "balao": (14, 14, 14, 38), "painel": (34, 34, 34, 34)}
RAIO = {"chapa": 32, "aba": 32, "balao": 32, "painel": 48}  # o canto redondo, em pixels da imagem


def anel(p, fora, dentro, pesa, seed, chao=0.0):
    """O contorno: a faixa entre dois traços do mesmo caminho, mais grossa embaixo e na direita (pesa) e, no painel, bem mais embaixo (chao)."""
    n = norm(p); w = fora + pesa * (n @ np.array([.45, .89])) + chao * np.clip(n[:, 1], 0, 1) ** 1.5 + wob(len(p), seed, .8)
    a, b = p + n * w[:, None], off(p, -(dentro + wob(len(p), seed + 7, .4)))
    add(f'<path fill-rule="evenodd" d="{d(a, 6)}{d(b, 6)}" fill="{WHITE}"/>')


def miolo(p, w, h, faixa=.66):
    """A cor: branca, com a parte de baixo um pouco mais escura e a divisa ondulada (a sombra chapada do kit)."""
    fill(p, WHITE)
    with clip(p):
        fill(rs([(-20, h * (faixa + .01)), (w * .3, h * (faixa + .05)), (w * .7, h * (faixa - .02)), (w + 20, h * (faixa + .04)), (w + 20, h + 20), (-20, h + 20)], 4), "#D6D6D6")


def pecas():
    """[(nome, largura, altura, função que desenha)]"""
    m = SOBRA["chapa"][0]
    W, H = 176, 144
    chapa = plate(m, m, W - 2 * m, H - 2 * m, 32, (1, 2, -2, -1, 2, 1, -1, -2), 3)
    aba = off(corner([(m + 7, m), (W - m - 8, m + 1), (W - m, H - m), (m, H - m)], [30, 30, 5, 5]), 0)
    X, Y = 208, 168  # o balão tem a ponta para baixo: ela mora no canto de baixo da esquerda e passa SOBRA + 24 do retângulo
    balao = corner([(m + 1, m + 2), (X - m - 2, m), (X - m, Y - 38), (74, Y - 38), (38, Y - 6), (44, Y - 38), (m, Y - 40)], [32, 32, 32, 7, 2, 7, 32])
    q = SOBRA["painel"][0]
    painel = plate(q, q, 288 - 2 * q, 288 - 2 * q, 48, (1, 1, -2, -1, 1, 1, -1, -1), 5)

    def brilho():
        brush([(7, 47), (9, 20), (30, 9), (78, 7)], 10, WHITE); brush([(92, 7.4), (99, 7.8)], 8.5, WHITE)

    def faixa(w, h, gap, big, lo=.7):
        # uma volta de pontinhos que encosta na próxima: linhas pares e ímpares desencontradas, crescendo para baixo
        n = int(h / (gap * .87)); s = []
        for j in range(n):
            r = lo + (big - lo) * (j + .5) / n; y = (j + .5) * h / n
            for x in np.arange(-gap + (gap / 2 if j % 2 else 0), w + gap, gap): s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}"/>')
        add(f'<g fill="{WHITE}">' + "".join(s) + "</g>")

    def raios():
        for k in range(14):
            a = k * math.pi / 7 + .1; b = a + math.pi / 14
            add(f'<path d="M256 256L{256 + 420 * math.cos(a):.1f} {256 + 420 * math.sin(a):.1f}L{256 + 420 * math.cos(b):.1f} {256 + 420 * math.sin(b):.1f}Z" fill="{WHITE}"/>')

    def estouro():
        s = []; rr = np.random.default_rng(4)
        for k in range(30): r = (1 if k % 2 else .70) * rr.uniform(.92, 1.08); a = k * math.pi / 15; s.append((320 + 278 * r * math.cos(a), 176 + 150 * r * math.sin(a)))
        p = corner(s, 3, 3); ink(p + [4, 8], 8, 4, 2, .4, 4); fill(p, RED, 4)
        with clip(p, 4): dots(30, 158, 610, 338, RED2, 15, 5.5, True, .8)
        fill(np.array(p) * .80 + np.array([320, 176]) * .20, YEL, 4)

    def icone(f):
        def g_():
            add('<g transform="translate(14 14)">'); f(); add("</g>")
        return g_

    lista = [("kit_chapa", W, H, lambda: miolo(chapa, W, H)), ("kit_lisa", W, H, lambda: fill(chapa, WHITE)), ("kit_aro", W, H, lambda: anel(chapa, 8.5, 2, 3.5, 4)),
             ("kit_aba", W, H, lambda: miolo(aba, W, H, .74)), ("kit_aba_aro", W, H, lambda: anel(aba, 7, 2, 2, 6)),
             ("kit_balao", X, Y, lambda: fill(balao, WHITE)), ("kit_balao_aro", X, Y, lambda: anel(balao, 8, 2, 3, 8)),
             ("kit_painel_aro", 288, 288, lambda: anel(painel, 13, 5, 5, 9, 12)),
             ("kit_brilho", 108, 54, brilho), ("kit_reticula", 64, 42, lambda: faixa(64, 42, 16, 4.4)), ("kit_pontos", 80, 312, lambda: faixa(80, 312, 40, 13, 1)),
             ("kit_raios", 512, 512, raios), ("kit_estouro", 640, 352, estouro)]
    return lista + [("kit_i_" + n, 128, 128, icone(f)) for n, f in ICONES.items()]


def main(argv):
    global clips
    lista = [p for p in pecas() if not argv or p[0] in argv]
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for nome, w, h, f in lista:
            out.clear(); clips = 0; f()
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">' + "".join(out) + "</svg>"
            escala = 2 if nome.startswith("kit_i_") else 1
            jobs.append([svg, w, h, escala, os.path.join(tmp, nome + ".png")])
        with open(os.path.join(tmp, "jobs.json"), "w") as f: json.dump(jobs, f)
        js = """const {createRequire}=require('module');const {chromium}=createRequire('/opt/')('playwright');const fs=require('fs');(async()=>{const b=await chromium.launch();
for(const [svg,w,h,s,f] of JSON.parse(fs.readFileSync(process.argv[1]))){const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:s});
await p.setContent('<style>body{margin:0}svg{display:block}</style>'+svg);await p.screenshot({path:f,omitBackground:true});await p.close()}await b.close()})()"""
        subprocess.run(["node", "-e", js, os.path.join(tmp, "jobs.json")], check=True)
        for nome, w, h, _ in lista:
            im = np.array(Image.open(os.path.join(tmp, nome + ".png")).convert("RGBA"))
            if not nome.startswith("kit_i_") and nome != "kit_estouro":
                im[..., :3][im[..., 3] < 255] = np.where(im[..., :3][im[..., 3] < 255] < 200, 255, im[..., :3][im[..., 3] < 255])  # a beira transparente é branca: sem risco escuro quando estica
                im[..., :3][im[..., 3] == 0] = 255
            else:
                im[..., :3][im[..., 3] == 0] = (14, 16, 39)  # aqui a beira é a tinta do contorno
            Image.fromarray(im).save(os.path.join(HERE, nome + ".png"), optimize=True)
    print(f"{len(lista)} peças em {HERE}")


if __name__ == "__main__":
    main(sys.argv[1:])
