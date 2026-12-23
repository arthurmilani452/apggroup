"""
Peças de tela em 3D de brinquedo (o mesmo jeito das esteiras): plástico brilhante, cantos fofos e contorno escuro, tudo modelado e
renderizado no Blender (Cycles, CPU), visto de frente, com fundo transparente. As medidas são em pixels da tela (1 px = 0,01):
x para a direita, y para BAIXO, z para quem olha. Quem usa: pecas.py, nesta pasta.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
import bpy
import addon_utils
addon_utils.enable('cycles', default_set=True)
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import numpy as np
U = 0.01
MATS = {}

def start():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()

def lin(c):
    if isinstance(c, str): c = tuple(int(c.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
    return [(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4) for v in (x/255 for x in c)]

def mat(c, kind='plastico'):
    key = (c, kind)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(str(key)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(c), 1)
    b.inputs['Roughness'].default_value = {'plastico': .3, 'fosco': .7, 'metal': .28, 'papel': .85, 'luz': .5, 'cortica': .95, 'madeira': .5, 'vidro': .08}[kind]
    if kind in ('plastico', 'madeira'): b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .12
    if kind == 'metal': b.inputs['Metallic'].default_value = .55
    if kind == 'luz': b.inputs['Emission Color'].default_value = (*lin(c), 1); b.inputs['Emission Strength'].default_value = 1.1
    if kind == 'vidro': b.inputs['Alpha'].default_value = .28; b.inputs['Coat Weight'].default_value = 1
    if kind == 'cortica':
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexVoronoi'); n.inputs['Scale'].default_value = 5.5
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 7; n2.inputs['Detail'].default_value = 3
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .1; r.color_ramp.elements[1].position = .34
        dark = [v*.62 for v in lin(c)]; r.color_ramp.elements[0].color = (*dark, 1); r.color_ramp.elements[1].color = (*lin(c), 1)
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; nt.links.new(n.outputs['Distance'], mx.inputs[0]); nt.links.new(n2.outputs['Fac'], mx.inputs[1]); mx.use_clamp = True
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 2.2; nt.links.new(mx.outputs[0], m2.inputs[0]); nt.links.new(m2.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    MATS[key] = m
    return m

def rr(x, y, w, h, r, k=10):
    """retângulo de cantos redondos (x, y = canto de cima à esquerda)"""
    r = min(r, w/2, h/2); o = []
    for cx, cy, a0 in ((x+w-r, y+r, -90), (x+w-r, y+h-r, 0), (x+r, y+h-r, 90), (x+r, y+r, 180)):
        for i in range(k+1):
            a = math.radians(a0 + 90*i/k); o.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return o

def rpoly(pts, r, k=6):
    """polígono qualquer com os cantos arredondados; r número ou um por canto"""
    o = []; n = len(pts); rs = r if isinstance(r, (list, tuple)) else [r]*n
    for i in range(n):
        p0, p, p1 = [np.array(pts[(i+d) % n], float) for d in (-1, 0, 1)]
        a, b = p0-p, p1-p; la, lb = np.hypot(*a), np.hypot(*b); q = min(rs[i], la*.48, lb*.48); s, e = p+a/la*q, p+b/lb*q
        for t in np.linspace(0, 1, k+1): o.append(tuple((1-t)**2*s + 2*t*(1-t)*p + t*t*e))
    return o

def ell(cx, cy, a, b=None, k=40):
    b = a if b is None else b
    return [(cx+a*math.cos(2*math.pi*i/k), cy+b*math.sin(2*math.pi*i/k)) for i in range(k)]

def slab(pts, z, depth, c, bevel=6, kind='plastico', holes=(), rot=0, pivot=None, res=5):
    """chapa grossa com a beirada redonda; z = de onde ela nasce, depth = o quanto sai para a frente"""
    cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    if rot:
        px, py = pivot or np.mean(pts, axis=0); a = math.radians(rot); R = lambda p: (px+(p[0]-px)*math.cos(a)-(p[1]-py)*math.sin(a), py+(p[0]-px)*math.sin(a)+(p[1]-py)*math.cos(a))
        pts = [R(p) for p in pts]; holes = [[R(p) for p in h] for h in holes]
    for loop in (pts, *holes):
        sp = cu.splines.new('POLY'); sp.points.add(len(loop)-1); sp.use_cyclic_u = True
        for q, (x, y) in zip(sp.points, loop): q.co = (x*U, -y*U, 0, 1)
    bevel = min(bevel, depth*.48)
    cu.extrude = (depth/2-bevel)*U; cu.bevel_depth = bevel*U; cu.bevel_resolution = res; cu.offset = -bevel*U
    ob = bpy.data.objects.new('s', cu); ob.location.z = (z+depth/2)*U; cu.materials.append(mat(c, kind)); bpy.context.scene.collection.objects.link(ob)
    return ob

def box(x, y, w, h, z, depth, c, r=14, bevel=6, **k): return slab(rr(x, y, w, h, r), z, depth, c, bevel, **k)

def ball(x, y, z, r, c, kind='plastico', sz=1.0, sx=1.0, sy=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r*U, segments=40, ring_count=24, location=(x*U, -y*U, z*U)); o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.shade_smooth(); o.data.materials.append(mat(c, kind)); return o

def tube(pts, r, c, kind='plastico', cyc=False):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('NURBS' if len(pts) > 2 else 'POLY'); sp.points.add(len(pts)-1)
    for q, p in zip(sp.points, pts): q.co = (p[0]*U, -p[1]*U, p[2]*U, 1)
    sp.use_endpoint_u = True; sp.order_u = 3 if len(pts) > 2 else 2; sp.use_cyclic_u = cyc
    cu.bevel_depth = r*U; cu.bevel_resolution = 6; cu.use_fill_caps = True; cu.resolution_u = 16
    ob = bpy.data.objects.new('t', cu); cu.materials.append(mat(c, kind)); bpy.context.scene.collection.objects.link(ob); return ob

def screw(x, y, z, r=9, c='#C9D3E6'):
    ball(x, y, z, r, c, 'metal', sz=.55); box(x-r*.62, y-r*.14, r*1.24, r*.28, z+r*.42, r*.2, '#4A5470', r=1, bevel=.5, rot=35, pivot=(x, y))

def buraco(a):
    """O que fica dentro da moldura: tudo que não se alcança pelo canto da imagem."""
    fora = a.copy(); ImageDraw.floodfill(fora, (0, 0), 128)
    return fora.point(lambda v: 255 if v == 0 else 0)


def render(path, x, y, w, h, scale=1.0, samples=32, outline=6, ink=(27, 17, 40), furo=True):
    sc = bpy.context.scene
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(w, h)*U; cam.data.clip_end = 200
    cam.location = ((x+w/2)*U, -(y+h/2)*U, 40); sc.collection.objects.link(cam); sc.camera = cam
    def sun(e, rx, ry, a, col=(1, 1, 1)):
        s = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); s.data.energy = e; s.data.angle = a; s.data.color = col; s.rotation_euler = (math.radians(rx), math.radians(ry), 0); sc.collection.objects.link(s)
    sun(2.5, -44, -24, .22, (1, .97, .92)); sun(.55, 30, 40, .8, (.8, .88, 1))
    W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes['Background']
    # um céu de estúdio: claro em cima, escuro embaixo (dá o reflexo de plástico)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Y'], mr.inputs['Value']); nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements; e[0].position = .3; e[0].color = (.42, .42, .55, 1); e[1].position = .74; e[1].color = (1, 1, 1, 1); bg.inputs[1].default_value = .72
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.film_transparent = True
    sc.render.resolution_x = int(w*scale); sc.render.resolution_y = int(h*scale); sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('T', '4'))
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert('RGBA')
    if outline:
        a = im.getchannel('A').point(lambda v: 255 if v > 110 else 0); n = outline*scale
        if not furo:  # sem contorno na beirada de dentro: o buraco conta como cheio
            dentro = buraco(a); a = ImageChops.lighter(a, dentro)
        big = a.filter(ImageFilter.GaussianBlur(n*.62)).point(lambda v: min(255, max(0, (v-10)*16))); b = Image.new('RGBA', im.size, (*ink, 0)); b.putalpha(big); b.alpha_composite(im)
        if not furo:  # e a moldura faz sombra no que está atrás dela
            alto = im.getchannel('A'); som = ImageChops.multiply(ImageChops.offset(alto, 0, round(5*scale)).filter(ImageFilter.GaussianBlur(6*scale)), dentro).point(lambda v: v*.62)
            b.putalpha(ImageChops.lighter(ImageChops.subtract(b.getchannel('A'), ImageChops.subtract(dentro, alto)), som)); b.alpha_composite(im)
        im = b
    im.save(path)
