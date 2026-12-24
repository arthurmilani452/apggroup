"""O hacker da vitrine do Lendário: o mapa, os modelos e o Config contam a mesma história."""
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(AQUI)
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import interiors  # noqa: E402
import shops  # noqa: E402


def _ler(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read()


def _travas():
    bloco = re.search(r"^Config\.Hacker = \{\n(.*?)^\}", _ler(SHARED, "Config.luau"), re.S | re.M).group(1)
    return {loja: int(n) for loja, n in re.findall(r"(\w+) = \{ Locks = (\d+)", bloco)}


def _pecas(inst):
    return {c.name: c for c in inst.children if c.name != "Swap"}


def test_o_mapa_tem_uma_trava_por_acerto():
    travas = _travas()
    assert travas == {"Pastelaria": 2, "Quiosque": 2, "Posto": 3, "Eletronicos": 3, "Joalheria": 4}
    assert {loja: v for loja, v in interiors.VAULT_LOCKS.items()} == travas
    estado = common.RNG.getstate()
    try:
        for k, loja in enumerate(common.SHOPS):
            common.reseed(300 + k)
            tranca = shops.build_shop(loja).find("VaultLock")
            if loja not in travas:  # as lojinhas não têm Lendário
                assert tranca is None, loja
                continue
            pecas = _pecas(tranca)
            assert pecas.pop("Anchor") is not None
            assert sorted(n for n in pecas if n.startswith("Pin")) == [f"Pin{i + 1}" for i in range(travas[loja])], loja
            assert sorted(n for n in pecas if n.startswith("Luz")) == [f"Luz{i + 1}" for i in range(travas[loja])], loja
            assert {"Tomada", "Painel"} <= set(pecas) and len(pecas) <= 10, (loja, sorted(pecas))
    finally:
        common.RNG.setstate(estado)


def test_o_modelo_da_tranca_tem_as_pecas_que_a_tela_procura():
    linhas = {m["name"]: m for m in json.loads(_ler(AVENIDA, "art", "blender", "out", "models.json"))}
    nomes = {re.match(r"[A-Za-z]+\d*", n).group(0) for n in linhas["TravaLendario"]["part_centers"]}
    assert {f"Pin{i}" for i in range(1, 5)} | {f"Luz{i}" for i in range(1, 5)} | {"Painel", "Tomada"} <= nomes, nomes
    assert linhas["TravaLendario"]["triangles"] <= 1100 and linhas["Geringonca"]["triangles"] <= 400  # uma malha só, leve, nas cinco lojas


def test_a_cena_toca_so_no_lendario_das_lojas_grandes():
    texto = _ler(SHARED, "RobItems.luau")
    assert re.search(r'Lendario = "Vault"', texto)
    assert "Live = true" in _ler(SHARED, "RobItemsHack.luau")
    assert all("Live = true" not in _ler(SHARED, n + ".luau") for n in ("RobItemsBig", "RobItemsSmall"))
