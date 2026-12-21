"""Parte E, Task 1: as paredes de fora das lojas (as duas laterais e o fundo) ganham detalhes (janela, calha, ar-condicionado,
caixa de luz e cartaz), cada um uma âncora de troca (Model3D) na pasta WallDetails da loja, rente à parede, com a versão em blocos
por baixo (sem colisão). Nada aqui sorteia: o desenho de cada loja é uma tabela do shops.py."""
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import shops as shops_mod  # noqa: E402
from test_blender_models import WALL_DETAILS, rows  # noqa: E402
from test_builder import (PART_CLASSES, _attrs, _corners, _flag, _kids, _name, _pos, _prop, _shop_frame, _walk,  # noqa: E402
                          _workspace)

MAX_BARE = 14.0  # nenhuma parede de fora passa disso sem detalhe
MIN_DETAILS = 6
EMBED = 0.15  # o que o detalhe entra na parede (o fundo do modelo)
REACH = 3.0  # o que o detalhe sai da parede, no máximo (o telhado passa 2 da parede)


def _details(tmp_path):
    """{loja: [(Model, kind, (u, y, d), ry, AABB local (u0, u1, y0, y1, d0, d1))]}: o AABB do modelo (models.json) já na
    posição da âncora, em coordenadas da loja (u em X a partir do caixa, d a partir da frente, y do mundo)."""
    stats = rows()
    out = {}
    for sid, shop in _kids(_kids(_workspace(tmp_path))["Shops"]).items():
        assert "WallDetails" in _kids(shop), f"{sid}: sem a pasta WallDetails"
        xc, s = _shop_frame(shop)
        found = []
        for m in _kids(_kids(shop)["WallDetails"]).values():
            kind = _attrs(m).get("Model3D")
            assert m.get("class") == "Model" and kind in WALL_DETAILS, (sid, _name(m), kind)
            ax, ay, az = _pos(_kids(m)["Anchor"])
            # o giro da âncora (a Anchor é a peça fantasma): LookVector = -Z da peça
            r = _prop(_kids(m)["Anchor"], "CFrame")
            r00, r02 = float(r.find("R00").text), float(r.find("R02").text)
            ry = math.degrees(math.atan2(r02, r00))
            row = stats[kind]
            sc = _attrs(m).get("Model3DScale", 1.0)  # a janela grande é a janela esticada por inteiro
            pts = []
            for mx in (row["min"][0], row["max"][0]):
                for my in (row["min"][1], row["max"][1]):
                    for mz in (row["min"][2], row["max"][2]):
                        c, sn = math.cos(math.radians(ry)), math.sin(math.radians(ry))
                        mx_, my_, mz_ = mx * sc, my * sc, mz * sc
                        pts.append((ax + mx_ * c + mz_ * sn, ay + my_, az - mx_ * sn + mz_ * c))
            box = (min(p[0] for p in pts) - xc, max(p[0] for p in pts) - xc, min(p[1] for p in pts), max(p[1] for p in pts),
                   min(s * p[2] for p in pts) - shops_mod.EDGE, max(s * p[2] for p in pts) - shops_mod.EDGE)
            found.append((m, kind, (ax - xc, ay, s * az - shops_mod.EDGE), ry, box))
        out[sid] = found
    return out


_FACADE_CACHE = {}


def facade_blockers(sid):
    """O que o modelo Fachada<ShopId> (Fachadas.py) já põe nas paredes de fora (painéis emoldurados, pilastras, o celular e o
    raio de neon, o controle, os postes de bambu, o batente da porta dos fundos...): são peças do Blender, que o .rbxlx não
    tem, então o teste constrói o modelo. Devolve {"L"|"R"|"B": [(t0, t1, y0, y1)]} em coordenadas da loja (t: o d nas
    laterais e o u no fundo; y acima do piso): as caixas das faces que saem mais de 0,15 da parede, de 1 a 16,1 de altura
    (os frisos compridos, de 30 studs ou mais, e o rodapé de baixo não contam: um detalhe pode ficar por cima de um friso)."""
    if sid in _FACADE_CACHE:
        return _FACADE_CACHE[sid]
    pytest.importorskip("bpy")
    sys.path.insert(0, os.path.join(HERE, "..", "art", "blender"))
    import Fachadas

    model = {m.name: m for m in Fachadas.build()}["Fachada" + sid]
    (w, d), s = shops_mod.size(sid), shops_mod.SIDE[sid]
    res = {"L": [], "R": [], "B": []}
    for g in model.groups.values():
        if g.get("exact"):
            continue
        for f in g["bm"].faces:
            xs, ys, zs = zip(*[tuple(v.co) for v in f.verts])
            if max(ys) < 1.0 or min(ys) > 16.1:
                continue
            us = [x * s for x in xs]  # s < 0: a fachada gira 180 graus e o X dela inverte
            for wall, out in (("L", [-u - w / 2 for u in us]), ("R", [u - w / 2 for u in us])):
                if max(out) > 0.15 and min(out) > -0.3 and max(zs) - min(zs) < 30 and -0.5 < min(zs) and max(zs) < d + 0.5:
                    res[wall].append((min(zs), max(zs), min(ys), max(ys)))
            back = [z - d for z in zs]
            if max(back) > 0.15 and min(back) > -0.3 and max(us) - min(us) < 30 and max(abs(u) for u in us) < w / 2:
                res["B"].append((min(us), max(us), min(ys), max(ys)))
    _FACADE_CACHE[sid] = res
    return res


def _facade_features(sid, wall):
    """As peças grandes que a Fachada já põe na parede (juntando as caixas que se encostam): pelo menos 3 de largura e 3 de
    altura e no máximo 14 de largura (um friso comprido não é um enfeite)."""
    rects = []
    for r in sorted(facade_blockers(sid)[wall]):
        for o in rects:
            if r[0] <= o[1] + 0.2 and r[1] >= o[0] - 0.2 and r[2] <= o[3] + 0.2 and r[3] >= o[2] - 0.2:
                o[0], o[1], o[2], o[3] = min(o[0], r[0]), max(o[1], r[1]), min(o[2], r[2]), max(o[3], r[3])
                break
        else:
            rects.append(list(r))
    return [tuple(r) for r in rects if 3 <= r[1] - r[0] <= 14 and r[3] - r[2] >= 3]


def _wall_of(sid, ry, s):
    """A parede em que o detalhe está pelo giro da âncora: o -Z do modelo (a frente dele) aponta para fora da parede."""
    out_x, out_z = -math.sin(math.radians(ry)), -math.cos(math.radians(ry))
    if abs(out_x) > 0.99:
        return "L" if out_x < 0 else "R"
    if abs(out_z) > 0.99:
        return "B" if out_z * s > 0 else "F"
    return "?"


def test_every_shop_has_wall_details(tmp_path):
    """Cada loja tem pelo menos 6 detalhes nas laterais e no fundo, de pelo menos 3 tipos, e todos os 5 tipos aparecem no mapa."""
    kinds = set()
    for sid, found in _details(tmp_path).items():
        s = shops_mod.SIDE[sid]
        assert len(found) >= MIN_DETAILS, (sid, len(found))
        assert len({k for _, k, _, _, _ in found}) >= 3, (sid, [k for _, k, _, _, _ in found])
        walls = {_wall_of(sid, ry, s) for _, _, _, ry, _ in found}
        assert walls == {"L", "R", "B"}, (sid, walls)  # nenhum na frente; os três lados de fora têm
        kinds |= {k for _, k, _, _, _ in found}
    assert kinds == set(WALL_DETAILS), kinds


def test_no_outer_wall_is_bare_for_more_than_20_studs(tmp_path):
    """Em cada parede de fora (a lateral esquerda, a direita e o fundo), entre dois detalhes (ou o canto, ou a porta dos fundos)
    não passa de 20 studs."""
    ws = _workspace(tmp_path)
    shops = _kids(_kids(ws)["Shops"])
    for sid, found in _details(tmp_path).items():
        (w, d), s = shops_mod.size(sid), shops_mod.SIDE[sid]
        xc, _ = _shop_frame(shops[sid])
        spans = {"L": [], "R": [], "B": []}
        for _, kind, _, ry, box in found:
            wall = _wall_of(sid, ry, s)
            spans[wall].append((box[4], box[5]) if wall in "LR" else (box[0], box[1]))
        door = _kids(shops[sid])["BackDoor"]
        pts = _corners(door)
        spans["B"].append((min(p[0] for p in pts) - xc, max(p[0] for p in pts) - xc))
        for wall in spans:  # o que a Fachada já põe na parede (painel, pilastra, celular de neon...) também cobre
            spans[wall] += [(a, b) for a, b, y0, y1 in _facade_features(sid, wall)]
        for wall, length in (("L", d), ("R", d), ("B", w)):
            start = 0.0 if wall in "LR" else -w / 2
            edge, worst = start, 0.0
            for a, b in sorted(spans[wall]):
                worst = max(worst, a - edge)
                edge = max(edge, b)
            worst = max(worst, start + length - edge)
            assert worst <= MAX_BARE + 1e-6, (sid, wall, round(worst, 2), sorted(round(x, 1) for sp in spans[wall] for x in sp))


def test_wall_details_clear_doors_and_windows(tmp_path):
    """Nenhum detalhe cobre a porta da frente, a porta dos fundos (BackDoor), a vitrine, a luz de alarme nem o totem; nenhum
    passa da parede (nem entra no vizinho, nem na rua, nem sobe até o telhado); fica rente à parede (entra no máximo 0,15 e sai
    no máximo 3), sem colidir (a versão em blocos é só enfeite) e nada fica flutuando."""
    ws = _workspace(tmp_path)
    shops = _kids(_kids(ws)["Shops"])
    for sid, found in _details(tmp_path).items():
        shop = shops[sid]
        (w, d), s = shops_mod.size(sid), shops_mod.SIDE[sid]
        wall = shops_mod.scale(sid)
        top = shops_mod.FLOOR_TOP + shops_mod.H
        xc, _ = _shop_frame(shop)
        # o que não pode ser coberto: tudo da loja que não é a casca nem um detalhe (a porta dos fundos, o alarme, a porta e a
        # placa FECHADO da frente, o caixa...) e, da casca, as vitrines, as peças da frente e o totem
        blockers = []
        for n, kid in _kids(shop).items():
            if n in ("WallDetails", "Shell", "Rooms", "GuardPosts", "Lasers", "Cameras", "Interior", "Loot", "Placa" + sid):
                continue
            for p in _walk(kid):
                if p.get("class") in PART_CLASSES:
                    blockers.append((f"{n}/{_name(p)}", _corners(p)))
        for p in _walk(_kids(shop)["Shell"]):
            if p.get("class") in PART_CLASSES and _name(p).startswith(("Window", "Totem", "Front", "Lintel", "Sill", "Head", "Skirt")):
                blockers.append((f"Shell/{_name(p)}", _corners(p)))
        facade = facade_blockers(sid)
        for m, kind, (u, y, dd), ry, (u0, u1, y0, y1, d0, d1) in found:
            tag = (sid, _name(m), kind)
            wl = _wall_of(sid, ry, s)
            assert wl in ("L", "R", "B"), (tag, wl)
            plane = {"L": -w / 2, "R": w / 2}.get(wl)
            if wl in "LR":
                assert abs(u - plane) < 0.06, (tag, "rente à parede", u, plane)
                assert u0 >= -w / 2 - REACH - 1e-6 and u1 <= w / 2 + REACH + 1e-6, (tag, u0, u1)
                assert d0 >= wall + 1.0 and d1 <= d - wall + 0.5, (tag, "no comprimento da parede, longe da frente", d0, d1)
                reach = (-w / 2 - u0) if wl == "L" else (u1 - w / 2)
            else:
                assert abs(dd - d) < 0.06, (tag, "rente ao fundo", dd, d)
                assert u0 >= -w / 2 + 0.5 and u1 <= w / 2 - 0.5, (tag, "dentro da largura", u0, u1)
                assert d1 <= d + REACH + EMBED + 1e-6, tag
                reach = d1 - d
            assert reach <= REACH + 1e-6, (tag, "sai demais da parede", reach)
            assert y0 >= shops_mod.FLOOR_TOP - 0.05 and y1 <= top - 0.3, (tag, "entre o piso e o telhado", y0, y1)
            assert y0 <= shops_mod.FLOOR_TOP + 11, (tag, "não passa da altura que se vê da calçada", y0)
            # nada cobre: o AABB do detalhe, sem o que entra na parede, não toca nenhuma dessas peças
            su0, su1, sd0, sd1 = u0 + (EMBED if wl == "R" else 0), u1 - (EMBED if wl == "L" else 0), d0 + (EMBED if wl == "B" else 0), d1
            for nm, pts in blockers:
                bx0, bx1 = min(q[0] for q in pts) - xc, max(q[0] for q in pts) - xc
                by0, by1 = min(q[1] for q in pts), max(q[1] for q in pts)
                bd = [s * q[2] - shops_mod.EDGE for q in pts]
                hit = bx0 < su1 and bx1 > su0 and by0 < y1 and by1 > y0 + 0.02 and min(bd) < sd1 and max(bd) > sd0
                assert not hit, (tag, "cobre", nm)
            # nem o que a Fachada (o modelo do Blender, que o .rbxlx não tem) já põe na parede: painéis, pilastras, celular...
            t0, t1 = (sd0, sd1) if wl in "LR" else (su0, su1)
            for a, b, fy0, fy1 in facade[wl]:
                assert not (a < t1 - 0.1 and b > t0 + 0.1 and fy0 < y1 - 0.05 and fy1 > y0 + 0.05), (tag, "cobre a Fachada", (a, b, fy0, fy1))
        # nenhum fica em cima de outro
        boxes = [(b, _name(m)) for m, _, _, _, b in found]
        for i, (a, na) in enumerate(boxes):
            for b, nb in boxes[i + 1:]:
                assert not (a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2] and a[4] < b[5] and a[5] > b[4]), (sid, na, nb)


def test_wall_details_keep_blocks_underneath(tmp_path):
    """Sem o modelo, a versão em blocos aparece: cada âncora tem pelo menos uma peça visível além da Anchor, nenhuma colide nem
    entra na consulta (o detalhe é enfeite), e a Anchor é a peça fantasma de sempre (transparente, no pé do detalhe)."""
    ws = _workspace(tmp_path)
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        for m in _kids(_kids(shop)["WallDetails"]).values():
            kids = _kids(m)
            parts = [p for n, p in kids.items() if n != "Anchor" and p.get("class") in PART_CLASSES]
            assert parts, (sid, _name(m), "sem a versão em blocos")
            for p in parts:
                assert not _flag(p, "CanCollide") and not _flag(p, "CanQuery") and not _flag(p, "CanTouch"), (sid, _name(m), _name(p))
            assert _prop(kids["Anchor"], "Transparency").text == "1", (sid, _name(m))
