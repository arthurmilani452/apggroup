"""
A versão em blocos que ninguém chega a ver sai do arquivo do lugar.

Toda âncora leva a versão em blocos dela: é o que aparece enquanto o modelo não carrega, ou quando ele falha. No jogo, assim que o modelo entra, o
Swaps apaga esses blocos (CullRules.Leftover). Longe de quem joga eles não servem para nada: o horizonte fica fora dos muros invisíveis e as zonas
fechadas ficam atrás do muro da obra. Ali, quando o modelo já está no ar (Config.Models com ID), o arquivo leva só a âncora. O mesmo vale, em
qualquer lugar, para a miudeza que só enfeita (MIUDO) e em que ninguém esbarra: se um dia o modelo da florzinha não vier, falta uma florzinha. São
mais de duas mil peças a menos no arquivo.

E a pedra, o cone e o toco das zonas fechadas que ficam longe do muro da obra saem inteiros, com a âncora (unseen): o miúdo só aparece a até
Config.Details da câmera (ModelCull, com qualquer gráfico), e de dentro do muro ninguém chega a essa distância deles. Eram peças que o celular guardava e
nunca desenhava. Voltam sozinhos quando a zona deles, ou a de antes, abrir (ActiveZones).

Modelo com ID 0 fica com os blocos, seja onde for. O build.build(whole=True) monta o lugar inteiro, com todos os blocos (os testes que comparam a
âncora com a versão em blocos usam ele).
"""
import json
import os
import re

import common

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "Config.luau")
MODELS = os.path.join(HERE, "..", "art", "blender", "out", "models.json")
PARTS = ("Part", "WedgePart", "CornerWedgePart", "MeshPart", "SpawnLocation", "Seat", "TrussPart")
KEEP = {"Hitbox", "Anchor", "Hinge", "Panel", "Manhole", "Passagem"}  # (as listas do Shared/CullRules)
BLOCK_ONLY = {"NightGlow"}
SHAPES = {"SpecialMesh", "BlockMesh", "CylinderMesh"}
# flor, moita, toco, pedrinha, cone e coisa de praia: o que tem Hitbox (o banco, a lixeira, o hidrante) não entra, senão sobrava uma caixa invisível.
# Os da última linha, do pacote de 27/12, são o que se pendura no alto (o varal de luzes) e o que enfeita parede de lado, acima da cabeça: deram o
# lugar no arquivo às peças das seis lojas novas
MIUDO = {"Flores", "Canteiro", "TufoFlores", "Toco", "Arbusto1", "Arbusto2", "Arbusto3", "PlantaPraia", "Vaso", "Cone", "Pedra1", "Pedra2", "Pedra3",
         "PedraDeserto1", "PedraDeserto2", "BolaMato", "Ossada", "CaixaCorreio", "CadeiraPraia", "CasteloAreia", "GuardaSol", "ToalhaPraia",
         "VaralLuz", "JanelaLateral", "ArCondicionado", "Calha", "Cartaz", "CaixaLuz"}


def live_models():
    """Os modelos que já estão no ar: os de Config.Models com ID."""
    with open(CONFIG, encoding="utf-8") as f:
        block = re.search(r"^Config\.Models = \{(.*?)^\}", f.read(), re.S | re.M).group(1)
    return {name for name, number in re.findall(r"\b(\w+) = (\d+)", block) if number != "0"}


def out_of_reach(x, z):
    """(x, z) fica onde ninguém chega: fora dos muros invisíveis ou depois do muro da última zona aberta."""
    west, east, side = common.TERRAIN["Extent"]
    margin = 12  # o terreno passa isto dos muros (Config.Terrain.Extent e Edge)
    barrier = common.MAP["AvenueStartX"] + common.MAP["ActiveZones"] * common.MAP["ZoneLength"]
    return x > barrier or x < west + margin or x > east - margin or abs(z) > side - margin


def _stats():
    """({modelo: o maior lado, na escala 1}, o maior lado do miúdo, até onde ele aparece): do models.json e do Config.Details."""
    with open(MODELS, encoding="utf-8") as f:
        longest = {row["name"]: max(row["size"]) for row in json.load(f)}
    with open(CONFIG, encoding="utf-8") as f:
        line = re.search(r"^Config\.Details = \{([^}]*)\}", f.read(), re.M).group(1)
    cull = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", line)}
    return longest, cull["Size"], cull["ModelCullRange"] + cull["CullMargin"]


def unseen(name, x, scale, moves, live, stats):
    """O miúdo de uma zona fechada, tão atrás do muro que a tela nunca o desenha? (O que se mexe não entra: esse o ModelCull não esconde.)"""
    longest, tiny, reach = stats
    barrier = common.MAP["AvenueStartX"] + common.MAP["ActiveZones"] * common.MAP["ZoneLength"]
    size = longest.get(name, tiny + 1) * (scale if isinstance(scale, (int, float)) else max(scale))
    return name in live and not moves and size <= tiny and x > barrier + reach


def leftover(piece):
    """O bloco que o Swaps apaga quando o modelo entra: não colide, não sente toque, não é procurado pelo nome e não segura nada."""
    props = piece.props
    return (piece.cls in PARTS and piece.name not in KEEP and props.get("CanCollide") is False and props.get("CanTouch") is False
            and not set(piece.attributes) - BLOCK_ONLY and all(c.cls in SHAPES for c in piece.children))


def soft(node):
    """Ninguém esbarra na âncora `node`: nenhuma Hitbox nem outra peça que colide."""
    return all(c.name == "Anchor" or c.cls not in PARTS or c.props.get("CanCollide") is False for c in node.children)


def _hidden(node, live, stats):
    """A âncora `node` do gerador é das que nunca aparecem (unseen)?"""
    name = node.cls == "Model" and node.attributes.get("Model3D")
    if not name:
        return False
    ghost = next(c for c in node.children if c.name == "Anchor")
    scale = node.attributes.get("Model3DScale", 1)
    scale = scale if isinstance(scale, (int, float)) else (scale.x, scale.y, scale.z)
    return unseen(name, ghost.props["CFrame"].p[0], scale, any(k.startswith("Pivot_") for k in node.attributes), live, stats)


def _count(node):
    return 1 + sum(_count(c) for c in node.children)


def drop(node, live, stats):
    """Tira de `node` para baixo as âncoras que nunca aparecem; devolve quantas peças saíram."""
    away = [c for c in node.children if _hidden(c, live, stats)]
    node.children[:] = [c for c in node.children if not any(c is a for a in away)]
    return sum(_count(c) for c in away) + sum(drop(c, live, stats) for c in node.children)


def strip(node, live):
    """Tira os blocos das âncoras de `node` para baixo que ninguém alcança e os da miudeza; devolve quantos saíram."""
    if node.cls == "Model" and node.attributes.get("Model3D"):
        ghost = next(c for c in node.children if c.name == "Anchor")
        x, _, z = ghost.props["CFrame"].p
        name = node.attributes["Model3D"]
        if name not in live or not (out_of_reach(x, z) or name in MIUDO and soft(node)):
            return 0
        return clear(node)
    return sum(strip(c, live) for c in node.children)


def clear(node):
    gone = sum(clear(c) for c in node.children)
    keep = [c for c in node.children if not leftover(c)]
    gone += len(node.children) - len(keep)
    node.children[:] = keep
    return gone


def lean(roots):
    """Enxuga as raízes do mapa (o que o world.build_world devolve) no lugar; devolve quantas peças saíram."""
    live, stats = live_models(), _stats()
    return sum(drop(root, live, stats) + strip(root, live) for root in roots)
