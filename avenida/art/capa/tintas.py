"""
As tintas das fotos da capa: cada peça do jogo tem uma cor só (a do nome dela); aqui a cor ganha o acabamento do que ela é (a madeira com
veio, o asfalto com pedrinha, a folha com tons, o pano com trama, a tinta de carro com verniz), sem mudar a cor que a pessoa vê no jogo.

tinta(cor, jeito, ...) devolve o material (um por combinação). As malhas (malhas.py) trazem dois atributos que ela usa: "ilha" (um sorteio
por forma solta) e "veio" (o ponto nos eixos da própria forma, o comprido primeiro).

Tudo o que a câmera vê passa pela neblina: longe, a peça vai virando a cor do céu na direção dela (o mesmo degradê do mundo). O céu é uma
conta (ceu_no), igual para o fundo, a neblina e a luz ambiente.
"""
import math
import re

import bpy
import numpy as np
from mathutils import Vector

from estudio import hexa, lin

# ---------------------------------------------------------------------------------------------------------------------
# nós
# ---------------------------------------------------------------------------------------------------------------------


def no(t, tipo, op=None, **entradas):
    """Cria um nó já ligado. entradas: nome da entrada (espaço vira _) ou _0, _1... pela posição; o valor é um número ou a saída de outro nó."""
    n = t.nodes.new("ShaderNode" + tipo)
    if op:
        n.operation = op
    for k, v in entradas.items():
        soq = n.inputs[int(k[1:])] if re.fullmatch(r"_\d+", k) else n.inputs[k.replace("_", " ")]
        if isinstance(v, bpy.types.NodeSocket):
            t.links.new(v, soq)
        else:
            soq.default_value = v
    return n


def conta(t, op, a, b=0.0, c=None, prende=False):
    n = no(t, "Math", op, _0=a, _1=b) if c is None else no(t, "Math", op, _0=a, _1=b, _2=c)
    n.use_clamp = prende
    return n.outputs[0]


def soma(t, *termos):
    """A soma de números, saídas de nós e pares (saída, peso)."""
    out = None
    for q in termos:
        q = conta(t, "MULTIPLY", *q) if isinstance(q, tuple) else q
        out = q if out is None else conta(t, "ADD", out, q)
    return out


def mistura(t, fator, a, b, modo="MIX"):
    """Mistura de duas cores."""
    n = t.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", modo
    for soq, v in ((n.inputs[0], fator), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, bpy.types.NodeSocket):
            t.links.new(v, soq)
        else:
            soq.default_value = v
    return n.outputs[2]


def faixa(t, v, de0, de1, para0=0.0, para1=1.0, macio=True):
    """v de [de0, de1] para [para0, para1], preso nas pontas."""
    n = t.nodes.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHSTEP" if macio else "LINEAR"
    for i, x in enumerate((v, de0, de1, para0, para1)):
        if isinstance(x, bpy.types.NodeSocket):
            t.links.new(x, n.inputs[i])
        else:
            n.inputs[i].default_value = x
    return n.outputs[0]


# ---------------------------------------------------------------------------------------------------------------------
# o céu
# ---------------------------------------------------------------------------------------------------------------------

# elevação em graus -> cor: o fim de tarde do art/ceu/make.py ("tarde"), um pouco mais cheio (o jogo passa um filtro de cor por cima)
CEU = [(-90, (120, 92, 150)), (-8, (214, 150, 176)), (0, (255, 206, 158)), (4, (255, 190, 160)), (10, (250, 158, 172)), (20, (222, 142, 206)),
       (32, (176, 130, 226)), (52, (118, 108, 222)), (90, (76, 82, 196))]
SOL = {"rumo": (0.985, 0.13, -0.10), "cor": (255, 176, 92), "forca": 1.0}  # o clarão do sol que acabou de baixar (Roblox: x, y, z)


def _grupo_ceu():
    """Grupo de nós: direção (Blender) -> a cor do céu, sem nuvem."""
    if "CeuDaTarde" in bpy.data.node_groups:
        return bpy.data.node_groups["CeuDaTarde"]
    g = bpy.data.node_groups.new("CeuDaTarde", "ShaderNodeTree")
    g.interface.new_socket("Rumo", in_out="INPUT", socket_type="NodeSocketVector")
    g.interface.new_socket("Cor", in_out="OUTPUT", socket_type="NodeSocketColor")
    ent, sai = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    d = no(g, "VectorMath", "NORMALIZE", _0=ent.outputs[0]).outputs[0]
    z = no(g, "SeparateXYZ", _0=d).outputs[2]
    alt = conta(g, "ARCSINE", z)
    rampa = g.nodes.new("ShaderNodeValToRGB")
    g.links.new(conta(g, "DIVIDE", conta(g, "ADD", alt, math.pi / 2), math.pi), rampa.inputs[0])
    els = rampa.color_ramp.elements
    xs = [a for a, _ in CEU]
    pontos = [-90, -30, -8, -4, 0, 2, 4, 7, 10, 13, 16, 20, 24, 28, 32, 38, 45, 52, 62, 75, 90]
    while len(els) < len(pontos):
        els.new(0.5)
    for el, a in zip(els, pontos):
        el.position = (a + 90) / 180
        el.color = lin(tuple(float(np.interp(a, xs, [c[k] for _, c in CEU])) for k in range(3)))
    # o clarão: largo e baixo, colado no horizonte, e um miolo mais forte
    s = Vector((SOL["rumo"][0], -SOL["rumo"][2], SOL["rumo"][1])).normalized()
    ponto = conta(g, "MAXIMUM", no(g, "VectorMath", "DOT_PRODUCT", _0=d, _1=tuple(s)).outputs[1], 0.0)
    baixo = faixa(g, alt, math.radians(-6), math.radians(30), 1.0, 0.0)
    clarao = soma(g, (conta(g, "POWER", ponto, 7.0), 0.30), (conta(g, "POWER", ponto, 70.0), 0.55))
    clarao = conta(g, "MULTIPLY", conta(g, "MULTIPLY", clarao, baixo), SOL["forca"])
    g.links.new(mistura(g, clarao, rampa.outputs[0], (*lin(SOL["cor"])[:3], 1), "ADD"), sai.inputs[0])
    return g


def ceu_no(t, rumo):
    n = t.nodes.new("ShaderNodeGroup")
    n.node_tree = _grupo_ceu()
    t.links.new(rumo, n.inputs[0])
    return n.outputs[0]


NEBLINA = {"k": 0.00095, "teto": 0.86}


def _grupo_neblina():
    if "Neblina" in bpy.data.node_groups:
        return bpy.data.node_groups["Neblina"]
    g = bpy.data.node_groups.new("Neblina", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    ent, sai = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    dist = no(g, "CameraData").outputs["View Distance"]
    q = conta(g, "MULTIPLY", dist, NEBLINA["k"])
    f = conta(g, "SUBTRACT", 1.0, conta(g, "EXPONENT", conta(g, "MULTIPLY", conta(g, "MULTIPLY", q, q), -1.0)))
    f = conta(g, "MULTIPLY", conta(g, "MULTIPLY", f, NEBLINA["teto"]), no(g, "LightPath").outputs["Is Camera Ray"])
    rumo = no(g, "VectorMath", "SCALE", _0=no(g, "NewGeometry").outputs["Incoming"], Scale=-1.0).outputs[0]
    e = no(g, "Emission", Color=ceu_no(g, rumo), Strength=0.96)
    m = no(g, "MixShader", _0=f, _1=ent.outputs[0], _2=e.outputs[0])
    g.links.new(m.outputs[0], sai.inputs[0])
    return g


# ---------------------------------------------------------------------------------------------------------------------
# as tintas
# ---------------------------------------------------------------------------------------------------------------------

_TINTAS = {}


def esquece():
    _TINTAS.clear()


def _novo(chave):
    m = bpy.data.materials.new(str(chave)[:60])
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    return m, t


def _fecha(t, shader, neblina=True):
    out = t.nodes.new("ShaderNodeOutputMaterial")
    if neblina:
        n = t.nodes.new("ShaderNodeGroup")
        n.node_tree = _grupo_neblina()
        t.links.new(shader, n.inputs[0])
        shader = n.outputs[0]
    t.links.new(shader, out.inputs["Surface"])


def _atributo(t, nome):
    n = t.nodes.new("ShaderNodeAttribute")
    n.attribute_name = nome
    return n


def _ruido(t, escala, detalhe=3.0, aspereza=0.55, vetor=None, distorce=0.0):
    n = no(t, "TexNoise", Scale=escala, Detail=detalhe, Roughness=aspereza, Distortion=distorce)
    t.links.new(vetor if vetor is not None else no(t, "TexCoord").outputs["Object"], n.inputs["Vector"])
    return n.outputs[0]


def _relevo(t, altura, forca, dist=0.05, normal=None):
    n = no(t, "Bump", Strength=forca, Distance=dist, Height=altura)
    if normal is not None:
        t.links.new(normal, n.inputs["Normal"])
    return n.outputs[0]


def _escala(cor, k):
    return tuple(max(0.0, min(4.0, c * k)) for c in cor[:3]) + (1.0,)


def tinta(cor, jeito="plastico", brilho=0.0, alfa=1.0, imagem=None, forca_luz=None, neblina=True):
    """O material de uma peça. cor: (r, g, b) de 0 a 255 ou o hex; jeito: o acabamento; brilho: a luz própria que a câmera vê (1 = a cor cheia);
    forca_luz: a que ela joga em volta (padrão: a mesma)."""
    if isinstance(cor, str):
        cor = hexa(cor)
    k = (tuple(cor), jeito, round(brilho, 3), round(alfa, 3), forca_luz, neblina)
    if k in _TINTAS:
        return _TINTAS[k]
    m, t = _novo(f"{jeito} {'%02X%02X%02X' % tuple(int(c) for c in cor)}")
    c = lin(cor)
    if brilho:
        _fecha(t, _acesa(t, c, brilho, forca_luz), neblina)
    else:
        b = no(t, "BsdfPrincipled", Base_Color=c, Roughness=0.45)
        JEITOS.get(jeito, plastico)(t, b, c)
        sh = b.outputs[0]
        if alfa < 1.0:
            sh = no(t, "MixShader", _0=alfa, _1=no(t, "BsdfTransparent").outputs[0], _2=sh).outputs[0]
        _fecha(t, sh, neblina)
    _TINTAS[k] = m
    return m


def _acesa(t, c, brilho, forca_luz=None):
    """Luz própria: a câmera vê `brilho`, o resto da cena recebe `forca_luz`."""
    f = brilho
    if forca_luz is not None and forca_luz != brilho:
        f = conta(t, "ADD", forca_luz, conta(t, "MULTIPLY", no(t, "LightPath").outputs["Is Camera Ray"], brilho - forca_luz))
    return no(t, "Emission", Color=c, Strength=f).outputs[0]


def _tom(t, b, c, ilha=0.06, mancha=0.05, escala=0.5):
    """A cor com um tom por forma solta e manchas largas bem leves."""
    i = _atributo(t, "ilha").outputs["Fac"]
    v = soma(t, 1 - ilha - mancha, (i, 2 * ilha), (_ruido(t, escala, 2), 2 * mancha))
    cor = no(t, "VectorMath", "SCALE", _0=c[:3], Scale=v).outputs[0]
    t.links.new(cor, b.inputs["Base Color"])
    return cor


def plastico(t, b, c):
    _tom(t, b, c, 0.04, 0.03)
    t.links.new(faixa(t, _ruido(t, 1.7, 3), 0.3, 0.7, 0.36, 0.5), b.inputs["Roughness"])
    t.links.new(_relevo(t, _ruido(t, 5.0, 2), 0.035), b.inputs["Normal"])


def fosco(t, b, c):
    _tom(t, b, c, 0.05, 0.05)
    b.inputs["Roughness"].default_value = 0.8
    t.links.new(_relevo(t, _ruido(t, 14.0, 4), 0.12), b.inputs["Normal"])


def pintado(t, b, c):
    """Lataria: a tinta e o verniz por cima."""
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.08
    t.links.new(_relevo(t, _ruido(t, 0.9, 1), 0.02, 0.2), b.inputs["Normal"])


def madeira(t, b, c):
    """O veio corre no comprido da tábua; cada tábua tem o tom dela."""
    veio = _atributo(t, "veio").outputs["Vector"]
    i = _atributo(t, "ilha").outputs["Fac"]
    v = no(t, "VectorMath", "MULTIPLY", _0=veio, _1=(0.16, 1.9, 1.9)).outputs[0]
    v = no(t, "VectorMath", "ADD", _0=v, _1=no(t, "CombineXYZ", X=conta(t, "MULTIPLY", i, 19.0), Y=conta(t, "MULTIPLY", i, 7.0)).outputs[0]).outputs[0]
    largo = _ruido(t, 0.9, 4, 0.6, v, 0.9)
    fino = _ruido(t, 1.0, 5, 0.7, no(t, "VectorMath", "MULTIPLY", _0=v, _1=(0.6, 7.0, 7.0)).outputs[0], 0.2)
    aneis = conta(t, "ABSOLUTE", conta(t, "SUBTRACT", conta(t, "FRACT", conta(t, "MULTIPLY", largo, 7.0)), 0.5))  # 0 no risco escuro, 0,5 no claro
    risco = faixa(t, aneis, 0.0, 0.32)
    claro = soma(t, 0.60, (risco, 0.30), (fino, 0.34), (i, 0.18))
    t.links.new(no(t, "VectorMath", "SCALE", _0=c[:3], Scale=claro).outputs[0], b.inputs["Base Color"])
    t.links.new(faixa(t, fino, 0.3, 0.7, 0.52, 0.72), b.inputs["Roughness"])
    alt = soma(t, (risco, 0.6), (fino, 0.7))
    t.links.new(_relevo(t, alt, 0.42, 0.05), b.inputs["Normal"])


def metal(t, b, c):
    _tom(t, b, c, 0.03, 0.03)
    b.inputs["Metallic"].default_value = 0.85
    t.links.new(faixa(t, _ruido(t, 2.2, 4), 0.3, 0.7, 0.22, 0.40), b.inputs["Roughness"])
    t.links.new(_relevo(t, _ruido(t, 3.0, 2), 0.03), b.inputs["Normal"])


def ouro(t, b, c):
    """Ouro de brinquedo: guarda a cor cheia mesmo quando o que ele espelha é escuro (o metal puro viraria ferrugem)."""
    _tom(t, b, c, 0.05, 0.03)
    b.inputs["Metallic"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.4
    b.inputs["Coat Roughness"].default_value = 0.12
    t.links.new(faixa(t, _ruido(t, 2.2, 3), 0.3, 0.7, 0.28, 0.42), b.inputs["Roughness"])


def ferro(t, b, c):
    """Ferro pintado de escuro (o poste, a grade)."""
    _tom(t, b, c, 0.03, 0.06)
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.2
    t.links.new(_relevo(t, _ruido(t, 9.0, 3), 0.06), b.inputs["Normal"])


def pedra(t, b, c):
    _tom(t, b, c, 0.07, 0.09, 0.35)
    b.inputs["Roughness"].default_value = 0.82
    alt = soma(t, _ruido(t, 2.2, 5, 0.6), (_ruido(t, 11.0, 3), 0.4))
    t.links.new(_relevo(t, alt, 0.22, 0.08), b.inputs["Normal"])


def rocha(t, b, c):
    _tom(t, b, c, 0.05, 0.12, 0.02)
    b.inputs["Roughness"].default_value = 0.9
    t.links.new(_relevo(t, _ruido(t, 0.12, 6, 0.6), 0.6, 3.0), b.inputs["Normal"])


def folha(t, b, c):
    """A copa: tons por bola e folhagem em relevo."""
    i = _atributo(t, "ilha").outputs["Fac"]
    r = _ruido(t, 1.6, 5, 0.65)
    v = soma(t, 0.66, (i, 0.22), (r, 0.46))
    t.links.new(no(t, "VectorMath", "SCALE", _0=c[:3], Scale=v).outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62
    t.links.new(_relevo(t, soma(t, r, (_ruido(t, 6.0, 4, 0.6), 0.6)), 0.75, 0.22), b.inputs["Normal"])


def pano(t, b, c):
    _tom(t, b, c, 0.03, 0.05)
    b.inputs["Roughness"].default_value = 0.88
    b.inputs["Sheen Weight"].default_value = 0.25
    b.inputs["Sheen Roughness"].default_value = 0.4
    t.links.new(_relevo(t, _ruido(t, 26.0, 3), 0.18, 0.03), b.inputs["Normal"])


def vidro(t, b, c):
    """Vidro de janela e de carro: escuro por dentro, com o céu refletido."""
    t.links.new(no(t, "VectorMath", "SCALE", _0=c[:3], Scale=0.22).outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02


def vitrine(t, b, c):
    """Vidro que deixa ver a loja: passa a luz e só reflete de lado."""
    b.inputs["Base Color"].default_value = _escala(c, 0.5)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Alpha"].default_value = 0.22


def tela(t, b, c):
    b.inputs["Base Color"].default_value = _escala(c, 0.35)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.5
    b.inputs["Coat Roughness"].default_value = 0.08


def neve(t, b, c):
    _tom(t, b, c, 0.02, 0.03)
    b.inputs["Roughness"].default_value = 0.75
    b.inputs["Subsurface Weight"].default_value = 0.35
    b.inputs["Subsurface Radius"].default_value = (0.5, 0.7, 1.0)
    b.inputs["Subsurface Scale"].default_value = 0.3
    t.links.new(_relevo(t, soma(t, _ruido(t, 1.1, 4), (_ruido(t, 9.0, 2), 0.25)), 0.25, 0.15), b.inputs["Normal"])


def pelo(t, b, c):
    """O pelo curto do caramelo: massinha com risquinho."""
    _tom(t, b, c, 0.02, 0.05, 1.2)
    b.inputs["Roughness"].default_value = 0.72
    b.inputs["Sheen Weight"].default_value = 0.3
    t.links.new(_relevo(t, _ruido(t, 7.0, 5, 0.7), 0.16, 0.06), b.inputs["Normal"])


def borracha(t, b, c):
    b.inputs["Roughness"].default_value = 0.7
    t.links.new(_relevo(t, _ruido(t, 12.0, 3), 0.08), b.inputs["Normal"])


def lona(t, b, c):
    """O pano grosso do saco: a trama larga, as dobras e o sujinho."""
    _tom(t, b, c, 0.02, 0.10, 1.5)
    coord = no(t, "TexCoord").outputs["Object"]
    o = [no(t, "TexWave", Scale=s, Distortion=0.8, Detail=1.0, Vector=coord) for s in (9.0, 9.0)]
    o[1].bands_direction = "Z"
    trama = soma(t, (o[0].outputs[1], 0.5), (o[1].outputs[1], 0.5))
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Sheen Weight"].default_value = 0.2
    # as pregas correm para o gargalo
    prega = _ruido(t, 1.0, 3, 0.55, no(t, "VectorMath", "MULTIPLY", _0=coord, _1=(3.2, 3.2, 0.9)).outputs[0], 0.6)
    n = _relevo(t, prega, 0.55, 0.10)
    t.links.new(_relevo(t, trama, 0.22, 0.012, n), b.inputs["Normal"])


JEITOS = {f.__name__: f for f in (plastico, fosco, pintado, madeira, metal, ouro, ferro, pedra, rocha, folha, pano, vidro, vitrine, tela, neve, pelo,
                                  borracha, lona)}


# ---------------------------------------------------------------------------------------------------------------------
# que acabamento cada peça tem: (modelo, rótulo, jeito), a primeira regra que bate
# ---------------------------------------------------------------------------------------------------------------------

REGRAS = [(re.compile(a), re.compile(b), c) for a, b, c in [
    ("ArcoBairro", "Tabua|Poste|Escora", "madeira"), ("ArcoBairro", "Pelo|Rabo|Orelha|Pata|Caramelo|Focinho", "pelo"), ("ArcoBairro", "Pneu", "borracha"),
    ("ArcoBairro", "Tenis|Pipa|Rabiola", "pano"), ("ArcoBairro", "Plaquinha", "fosco"), ("ArcoBairro", "Boteco", "fosco"), ("ArcoBairro", "Corda", "pano"),
    ("Malote|Saco", "Bag|Saco", "lona"), ("Malote", "Rope", "pano"), ("Malote", "Sign|Bill", "fosco"),
    ("Viatura|^Carro|Picape|Onibus", "Body|Capo|Corpo|Lataria|Teto", "pintado"), ("Viatura|^Carro|Onibus", "Tire|Pneu|Chassis", "borracha"),
    ("Viatura|^Carro|Onibus", "Bumper|Hub|Barra", "metal"), ("Helicoptero", "Corpo|Faixa", "pintado"),
    ("Montanha|Morro|Mesa$|Vulcao|^Pedra", "Rock|Stone|Sand|Stripe|Pedra", "rocha"), ("Montanha", "Snow", "neve"), ("Morro", "Grass|Bush", "folha"),
    ("ArvoreNatal", "Neve", "neve"), ("ArvoreNatal", "Bola|Estrela|Festao", "metal"), ("GorroNatal|LadraoNoel", "Gorro|Pele|Casaco|Saco", "pano"),
    ("", "^Leaves|Folha|Arbusto|Bush|Grass|^Mato|Copa(?!_)|Topiario|Palma|Avesso", "folha"),
    ("", "Trunk|Tronco|Madeira|Wood|^Tabua|Ripa|Viga|Deck|Deque|Cruzeta|Lenha|Caixote|Crate|Box", "madeira"),
    ("", "Iron|Ferro|Grade|Haste|Cabo|Fio|Corrimao|Post$|Poste", "ferro"), ("", "Gold|Ouro|Aro|Cromo|Latao|Coroa", "metal"),
    ("", "Tela|Screen|Painel|Monitor", "tela"), ("", "Glass|Vidro|Janela", "vidro"), ("", "Neve|Snow", "neve"),
    ("", "Pedra|Stone|Marmore|Laje|Barro|Areia|Onda|Rejunte|Soleira|Tijolo|Telha|Telhado|Roof|Base|Rodape|Chamine|Sarjeta|Parede|Muro|Racha", "pedra"),
    ("", "Lona|Toldo|Bandeira|Corda|Almofada|Tapete", "pano"),
]]
MATERIAL = {m: j for j, ms in {
    "metal": "Metal DiamondPlate Foil", "ferro": "CorrodedMetal", "madeira": "Wood WoodPlanks", "pano": "Fabric", "rocha": "Slate Rock", "neve": "Snow",
    "vidro": "Glass Ice",
    "pedra": "Concrete Marble Granite Brick Pebble Cobblestone Sandstone Sand Ground Mud Asphalt", "folha": "Grass LeafyGrass"}.items() for m in ms.split()}


def jeito_de(modelo, rotulo, material=""):
    """O acabamento da peça `rotulo` do modelo."""
    if material and material not in ("Plastic", "SmoothPlastic", "Neon"):
        if material == "Glass" and re.search("Fachada|Loja|Sala|Dentro|Vitrine|Quiosque", modelo):
            return "vitrine"
        return MATERIAL.get(material, "plastico")
    for a, b, j in REGRAS:
        if a.search(modelo) and b.search(rotulo):
            return j
    return "plastico"
