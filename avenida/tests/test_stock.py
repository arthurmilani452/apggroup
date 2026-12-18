"""Estoque das lojas e relógio do servidor (parte D, Task 1): o Config.ShopStock (a rodada de 5 minutos, 3 roubos por loja), o
ShopStock ligado antes do Shops no Main e a placa FECHADA na porta de cada loja gerada: apagada no lugar (o servidor acende
quando a loja fica sem estoque), virada para a rua, no vão da porta entre a parede e o vidro das folhas, acima da cabeça."""
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
CONFIG = os.path.join(SRC, "ReplicatedStorage", "Shared", "Config.luau")
MAIN = os.path.join(SRC, "ServerScriptService", "Main.server.luau")
sys.path.insert(0, HERE)

from test_builder import _attrs, _box, _door_gap, _flag, _kids, _local_box, _prop, _workspace  # noqa: E402
import shops as shops_mod  # noqa: E402  (o test_builder põe o builder no sys.path)

FACE_FRONT = 5  # Enum.NormalId.Front: a face da SurfaceGui (a frente da peça, que olha para a rua)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def shops(tmp_path_factory):
    return _kids(_kids(_workspace(tmp_path_factory.mktemp("estoque")))["Shops"])


def test_config_shop_stock():
    m = re.search(r"^Config\.ShopStock = \{(.*?)\}", _read(CONFIG), re.M)
    assert m, "Config.ShopStock não achado"
    nums = dict(re.findall(r"(\w+) = (\d+)", m.group(1)))
    assert nums == {"Round": "300", "PerRound": "3"}, nums


def test_shop_stock_starts_before_shops():
    systems = re.findall(r'"(\w+)"', re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", _read(MAIN)).group(1))
    # o Loot (itens das vitrines, Task 4) vem logo depois do ShopStock, de quem recebe a virada da rodada, e ainda antes do Shops
    assert "ShopStock" in systems and systems.index("Loot") == systems.index("ShopStock") + 1, systems
    assert systems.index("ShopStock") < systems.index("Shops"), systems


def test_every_shop_has_the_closed_sign_off(shops):
    assert sorted(shops) == sorted(shops_mod.SIDE)
    for sid, shop in shops.items():
        kids = _kids(shop)
        assert "FechadoSign" in kids, sid  # direto na loja: fora da casca (o Swaps esconderia as peças da âncora)
        sign = kids["FechadoSign"]
        assert sign.get("class") == "Part", sid
        # apagada: invisível, sem colisão, toque nem consulta
        assert float(_prop(sign, "Transparency").text) == 1, sid
        assert not _flag(sign, "CanCollide") and not _flag(sign, "CanTouch") and not _flag(sign, "CanQuery"), sid
        guis = [i for i in sign.findall("Item") if i.get("class") == "SurfaceGui"]
        assert len(guis) == 1, sid
        gui = guis[0]
        assert _prop(gui, "Enabled").text == "false", (sid, "o texto aparece mesmo na peça invisível: começa desligado")
        assert int(_prop(gui, "Face").text) == FACE_FRONT, sid
        labels = [i for i in gui.findall("Item") if i.get("class") == "TextLabel"]
        assert len(labels) == 1 and _attrs(labels[0]).get("TextKey") == "SHOP_FECHADA", sid
        lights = [i for i in sign.findall("Item") if i.get("class") == "PointLight"]
        assert len(lights) == 1 and _prop(lights[0], "Enabled").text == "false", (sid, "a luz vermelha começa apagada")
        r, g, b = (float(_prop(lights[0], "Color").find(c).text) for c in "RGB")
        assert r > 0.9 and g < 0.3 and b < 0.3, (sid, "luz vermelha", r, g, b)


def test_closed_sign_faces_the_street_in_the_doorway(shops):
    """Virada para a rua (a frente da peça, onde fica o texto, olha para a pista), no meio do vão da porta, entre a parede (a
    frente da loja, d = 0) e o vidro das folhas fechadas (não bate na folha que abre para dentro; a que abre para fora só
    passa por ela no giro), acima da cabeça de quem entra e abaixo da verga."""
    floor = shops_mod.FLOOR_TOP
    for sid, shop in shops.items():
        s = shops_mod.SIDE[sid]
        sign = _kids(shop)["FechadoSign"]
        look = [-a for a in _box(sign)[1][2]]  # LookVector = -Z da peça
        assert look[2] * s < -0.99, (sid, "olha para a pista", look)
        u0, u1, top, d0, d1 = _door_gap(shop)
        su0, su1, sy0, sy1, sd0, sd1 = _local_box(shop, sign)
        assert abs((su0 + su1) / 2 - (u0 + u1) / 2) < 1e-6, (sid, "no meio do vão")
        assert u0 + 2 <= su0 and su1 <= u1 - 2, (sid, "longe dos batentes", su0, su1)
        assert su1 - su0 >= 8, (sid, "dá para ler de longe", su1 - su0)
        assert sy1 <= top - 0.2 and sy0 >= floor + 7, (sid, "acima da cabeça, abaixo da verga", sy0, sy1, top)
        panel = _local_box(shop, _kids(_kids(_kids(shop)["FrontDoor"])["Leaf1"])["Panel"])
        assert d0 < sd0 and sd1 < panel[4], (sid, "entre a frente da parede e o vidro", sd0, sd1, d0, panel[4])
