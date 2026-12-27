"""
PostesVidro: os postes da avenida, da praça e das bases com a luminária de VIDRO (27/12, pedido do dono: "as luminarias tem que ser
transparente tambem"). São os mesmos postes de Rua.py, RuaZonas.py e Cofrao.py, no mesmo frame, com outro nome (os de antes estão no ar e
não mudam): sai o bloco aceso, entra o globo transparente (peça Vidro; a transparência é do mapa, decor.GLASS) com a lâmpada dentro (peça
Lampada, que de noite a tela acende) no soquete da cor do ferro. Nenhum pesa mais que o de antes: o que o vidro gasta sai do que é redondo
demais para o tamanho que tem na tela.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py PostesVidro"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Cofrao  # noqa: E402,I001
import lowpoly as lp  # noqa: E402
import Rua  # noqa: E402
import RuaZonas  # noqa: E402

GLASS = lp.rgb(214, 236, 255)
WARM = lp.rgb(255, 224, 138)
FIRE = lp.rgb(255, 150, 40)
OLD = {"Bulb", "Lantern"}  # a luz de antes, um bloco fechado: não é desenhada


class Poste(lp.Model):
    """O Model de sempre, sem a luz de antes. slim: {rótulo: lados} das peças de torno que podem ter menos lados."""
    slim = {}

    def add(self, label, color, builder, matrix=None, material="", **kw):
        if label in OLD:
            return
        most = self.slim.get(label)
        if most and kw.get("segments", 0) > most:
            kw["segments"] = most
        super().add(label, color, builder, matrix, material, **kw)

    def globe(self, profile, z=0.0, segments=10, stretch=1.0):
        self.lathe("Vidro", GLASS, profile, pos=(0, 0, z), scale=(1.0, 1.0, stretch), segments=segments)

    def bulb(self, y, z=0.0, down=False, size=1.0, socket=None, neon=False):
        """A lâmpada de rosca: o soquete (peça `socket`, da cor dela) e a pera, em pé em y ou pendurada dele."""
        s = -size if down else size
        light = dict(material="Neon") if neon else {}
        if socket:
            label, color = socket
            ring = [(0.0, y), (0.13 * size, y), (0.13 * size, y + 0.2 * s), (0.0, y + 0.2 * s)]
            self.lathe(label, color, ring[::-1] if down else ring, pos=(0, 0, z), segments=6)
        pear = [(0.09, 0.18), (0.2, 0.36), (0.25, 0.54), (0.17, 0.74), (0.0, 0.8)]
        pear = [(r * size, y + h * s) for r, h in pear]
        self.lathe("Lampada", WARM, pear[::-1] if down else pear, pos=(0, 0, z), segments=7, **light)


def again(draw, name, slim=None):
    """O poste de antes, desenhado pela mesma função, sem a luz fechada."""
    base = lp.Model
    lp.Model = type("PosteSlim", (Poste,), {"slim": slim or {}})
    try:
        m = draw()
    finally:
        lp.Model = base
    m.name, m.limit = name, m.limit + 60  # como desenhado: as faces que ninguém vê saem depois
    return m


def jardim():
    m = again(Rua.poste_jardim, "PosteJardimVidro", {"Iron": 8, "Gold": 8})
    m.globe([(0.3, 7.84), (0.5, 8.0), (0.57, 8.4), (0.5, 8.8), (0.33, 8.96)])
    m.bulb(7.84, size=1.2, socket=("Gold", Rua.GOLD), neon=True)
    return m


def rua():
    m = again(Rua.poste_rua, "PosteRuaVidro", {"Iron": 9, "Gold": 8})
    m.globe([(0.0, 11.36), (0.34, 11.42), (0.6, 11.68), (0.68, 12.0), (0.6, 12.29)], z=-3.2)
    m.bulb(12.3, z=-3.2, down=True, size=1.12, socket=("Gold", Rua.GOLD), neon=True)
    return m


def bairro():
    m = again(RuaZonas.poste_bairro, "PosteBairroVidro", {"Fio": 10})
    # a pétala de rua: a bacia de vidro comprida e a lâmpada deitada nela
    m.globe([(0.0, 11.58), (0.32, 11.64), (0.5, 11.86), (0.55, 12.14), (0.5, 12.3)], z=-3.35, stretch=1.4)
    m.capsule("Lampada", WARM, 0.62, 0.2, pos=(0, 11.98, -3.35), rot=(90, 0, 0), segments=7, rings=2)
    return m


def praia():
    m = again(RuaZonas.poste_praia, "PostePraiaVidro", {"Palha": 9})
    m.globe([(0.0, 11.14), (0.34, 11.2), (0.58, 11.48), (0.62, 11.8), (0.5, 12.06)], z=-3.2)
    m.bulb(12.14, z=-3.2, down=True, size=1.14, socket=("Corda", lp.rgb(244, 232, 202)))
    return m


def deserto():
    m = again(RuaZonas.poste_deserto, "PosteDesertoVidro")
    z = -3.2
    m.globe([(0.36, 10.95), (0.5, 11.2), (0.5, 11.44), (0.38, 11.7)], z=z, segments=9)
    # no lampião mora uma chama
    m.lathe("Lampada", FIRE, [(0.0, 10.97), (0.2, 11.06), (0.26, 11.2), (0.15, 11.42), (0.0, 11.66)], pos=(0, 0, z), segments=7)
    return m


def nobre():
    gold = ("Iron", lp.rgb(236, 178, 62))
    m = again(RuaZonas.poste_nobre, "PosteNobreVidro", {"Marmore": 8, "Iron": 8})
    m.sphere("Vidro", GLASS, 0.62, pos=(0, 12.52, 0), segments=9, rings=6)
    m.bulb(12.0, socket=gold, size=1.2)
    m.sphere("Vidro", GLASS, 0.66, pos=(0, 11.84, -3.2), segments=9, rings=6)
    m.bulb(12.34, z=-3.2, down=True, socket=gold, size=1.2)
    return m


def financeiro():
    m = again(Cofrao.poste, "PosteFinanceiroVidro")
    m.sphere("Vidro", GLASS, 0.68, pos=(0, 11.86, -3.2), segments=10, rings=6)
    m.bulb(12.3, z=-3.2, down=True, socket=("Ouro", Cofrao.OURO), size=1.2)
    return m


def build():
    return [jardim(), rua(), bairro(), praia(), deserto(), nobre(), financeiro()]


if __name__ == "__main__":
    lp.run(build)
