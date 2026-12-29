"""Toda chave de texto que o código usa existe em Strings.pt e Strings.en.

Junta as chaves de:
  - Locale.T("CHAVE" ...) e Locale.T(if x then "A" else "B" ...)
  - atributos ActionKey / ObjectKey / TextKey (Luau) e key="..." das placas do builder (Python),
    mais os TextKey de verdade do lugar gerado
  - avisos: notify / notifyLimited / NotifyPlayer / NotifyAll / Toast / raiseAlarm
  - motivos devolvidos pelo PurchaseRules e pelo Economy (return false, "CHAVE") e o REASON_KEY do Invasion
  - campos Key = "CHAVE" e qualquer outro texto em MAIÚSCULAS_COM_TRAÇO no código (rede de segurança:
    um texto assim ou é chave, ou entra na lista NOT_KEYS abaixo)
  - prefixos dinâmicos ("WEAPON_" .. id, f"SIGN_{shop_id}" ...) abertos com os ids do Config
Um prefixo novo sem regra em PREFIX_RULES faz o teste falhar (para alguém dizer quais ids ele usa).
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "src")
BUILDER = os.path.join(ROOT, "builder")
SHARED = os.path.join(SRC, "ReplicatedStorage", "Shared")
STRINGS = os.path.join(SHARED, "Strings.luau")
CONFIG = os.path.join(SHARED, "Config.luau")

sys.path.insert(0, HERE)
sys.path.insert(0, BUILDER)

import build  # noqa: E402
from test_builder import _attrs, _walk  # noqa: E402

# textos em MAIÚSCULAS que NÃO são chaves de texto (códigos internos, nomes de pasta...)
NOT_KEYS = {
    "E28A14", "FFC42E",  # Config.PoliceLook: a cor do ferro da farda que a patente troca (a chave da tabela Gear)
    "FF2828",  # WorldLifeRules.SirenSide: o sufixo de cor do nome do giroflex do Blender (Giroflex_FF2828)
    "AVENIDA",  # Cutscenes: primeira linha do logo do título (desenhado, não traduzido)
    "FBI",  # Config.GuardLook: a roupa (Outfit) do agente da Joalheria; as letras do colete são a chave GUARD_VEST_FBI
    "GR4N4",  # Config.Armored.Look.Plate: a placa do carro-forte (igual nas duas línguas)
    "Level",  # BaseUp: o tipo da compra (a base inteira sobe um nível); o aviso que ele escolhe é a chave do lado
    "LATE",  # Gifts: o motivo interno de um pedido feito na virada do dia (a tela não mostra: o presente já entrou, e o pombo avisa)
    "NEON",  # world.py: nome de material
    "P2_Vidro",  # PlotBuilder: o começo do nome da peça do modelo (o vidro dos lampiões do portão, do segundo nível do minério)
    "OPEN", "OWNER", "PROTECTED", "SHIELD",  # InvasionRules: motivos internos (Invasion troca pelo REASON_KEY)
    "VFX",  # pasta ReplicatedStorage/VFX
    "VIP", "Vip",  # a etiqueta no nome (igual nas duas línguas) e o id do passe na loja
    "XYZ",  # common.py
}

# rede de segurança: textos de 3+ letras em MAIÚSCULAS (com ou sem _); "K", "HP", "FX" etc. ficam de fora
KEY_LITERAL = re.compile(r"""["']([A-Z][A-Z0-9]{2,}(?:_[A-Za-z0-9]+)*_?|[A-Z][A-Z0-9]*(?:_[A-Za-z0-9]+)+_?)["']""")


def _strip_luau_comments(text):
    """Tira comentários (-- e --[[ ]]) sem mexer no que está dentro de strings."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("[[", i):
            j = text.find("]]", i + 2)
            j = n if j < 0 else j + 2
            out.append(text[i:j])
            i = j
        elif text.startswith("--", i):
            m = re.match(r"--\[(=*)\[", text[i:])
            if m:
                end = text.find("]" + m.group(1) + "]", i)
                i = n if end < 0 else end + len(m.group(1)) + 2
            else:
                j = text.find("\n", i)
                i = n if j < 0 else j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _strip_py_comments(text):
    return re.sub(r"(?m)^\s*#.*$|\s+#\s.*$", "", text)


def strings_keys():
    text = open(STRINGS, encoding="utf-8").read()
    pt = text[text.index("pt = {"):text.index("en = {")]
    en = text[text.index("en = {"):]
    pattern = re.compile(r"^\t\t([A-Za-z_][A-Za-z0-9_]*)\s*=", re.M)
    return set(pattern.findall(pt)), set(pattern.findall(en))


def luau_sources():
    files = sorted(glob.glob(os.path.join(SRC, "**", "*.luau"), recursive=True))
    return {f: _strip_luau_comments(open(f, encoding="utf-8").read()) for f in files if os.path.basename(f) != "Strings.luau"}


def py_sources():
    files = sorted(glob.glob(os.path.join(BUILDER, "*.py")))
    return {f: _strip_py_comments(open(f, encoding="utf-8").read()) for f in files}


# ------------------------------------------------------------------ Config (ids para abrir os prefixos)

def _config_block(name):
    text = open(CONFIG, encoding="utf-8").read()
    m = re.search(r"^Config\." + name + r" = \{(.*?)^\}", text, re.S | re.M)
    assert m, "Config." + name + " não achado"
    return m.group(1)


def config_ids(name, enabled_only):
    """ids de uma tabela do Config (Weapons, Shops, House...), na ordem do arquivo."""
    block = _config_block(name)
    ids = []
    for m in re.finditer(r"^\t(\[?\w+\]?) = \{(.*?)(?=^\t\[?\w+\]? = \{|\Z)", block, re.S | re.M):
        key = m.group(1).strip("[]")
        if enabled_only and "Enabled = true" not in m.group(2):
            continue
        ids.append(key)
    assert ids, "Config." + name + " sem ids"
    return ids


def gang_words(field):
    """as palavras do nome da quadrilha: Config.Gang.First ou .Second"""
    m = re.search(r"^\t" + field + r" = \{([^}]*)\}", _config_block("Gang"), re.M)
    assert m, "Config.Gang." + field + " não achado"
    return re.findall(r'"(\w+)"', m.group(1))


def config_number(name, field):
    m = re.search(r"\b" + field + r" = (\d+)", _config_block(name))
    assert m, f"Config.{name}.{field} não achado"
    return int(m.group(1))


def base_ores():
    """Os minérios dos 30 níveis da base (LevelBook.Ores), na ordem."""
    with open(os.path.join(SHARED, "LevelBook.luau"), encoding="utf-8") as f:
        ores = re.findall(r'\{ Id = "(\w+)", From = ', f.read())
    assert len(ores) == 8, "os minérios do LevelBook não achados"
    return ores


def base_news():
    """O que um nível da base traz de novo: cada novidade do LevelNews tem o desenho dela no BasePanel (ICONS)."""
    with open(os.path.join(SRC, "StarterPlayer", "StarterPlayerScripts", "BasePanel.luau"), encoding="utf-8") as f:
        icons = re.search(r"^local ICONS: .*? = \{\n(.*?)^\}", f.read(), re.S | re.M)
    assert icons, "os desenhos das novidades (ICONS) do BasePanel não achados"
    return re.findall(r'(\w+) = "', icons.group(1))


def treadmill_stages():
    text = open(os.path.join(SRC, "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
    stages = re.findall(r"^\t\t\{ Level = \d+", text[text.index("Config.Treadmill = {"):].split("\n}\n")[0], re.M)
    assert stages, "as esteiras do Config.Treadmill.Stages não achadas"
    return len(stages)


def menu_tiles():
    """Os ladrilhos do MENU (cada um tem o nome dele escrito embaixo do desenho)."""
    text = open(os.path.join(SHARED, "MenuRules.luau"), encoding="utf-8").read()
    m = re.search(r"MenuRules\.Tiles = \{([^}]*)\}", text)
    assert m, "MenuRules.Tiles não achado"
    return re.findall(r'"(\w+)"', m.group(1))


def admin_list(name):
    """Os tempos (Spans) ou os motivos (Reasons) do banimento no painel do dono."""
    text = open(os.path.join(SHARED, "AdminRules.luau"), encoding="utf-8").read()
    m = re.search(r"^AdminRules\." + name + r" = \{([^}]*)\}", text, re.M)
    assert m, "AdminRules." + name + " não achado"
    return re.findall(r'"(\w+)"', m.group(1))


def museum_symbols():
    text = open(os.path.join(SHARED, "MuseumRules.luau"), encoding="utf-8").read()
    m = re.search(r"\.SYMBOLS = (\d+)", text)
    assert m, "MuseumRules.SYMBOLS não achado"
    return int(m.group(1))


def store_block(name):
    """As chaves de uma tabela do Config.Store (Items, Groups)."""
    m = re.search(r"^\t" + name + r" = \{\n(.*?)^\t\}", _config_block("Store"), re.S | re.M)
    assert m, f"Config.Store.{name} não achado"
    return re.findall(r"^\t\t(\w+) = \{", m.group(1), re.M)


def store_keys():
    """O nome e a descrição de tudo que a LOJA vende ou dá, e das cartelas que abrem uma escolha."""
    keys = store_block("Items") + store_block("Groups")
    assert len(keys) > 20, "Config.Store mudou de forma"
    return keys + [k + "_WHAT" for k in keys]


def store_offers():
    """O que o cartão da hora certa oferece (Config.Store.Offer.Moments)."""
    m = re.search(r"\t\tMoments = \{(.*?)^\t\t\}", _config_block("Store"), re.S | re.M)
    assert m, "Config.Store.Offer.Moments não achado"
    return sorted(set(re.findall(r'"(\w+)"', m.group(1))))


def skate_styles():
    m = re.search(r"\n\tSkates = \{.*?Order = \{([^}]*)\}", open(CONFIG, encoding="utf-8").read(), re.S)
    assert m, "Config.Store.Skates.Order não achado"
    return re.findall(r'"(\w+)"', m.group(1))


def rebirth_lists():
    text = open(os.path.join(SRC, "StarterPlayer", "StarterPlayerScripts", "RebirthPanel.luau"), encoding="utf-8").read()
    rows = re.findall(r"^local (?:LOSE|KEEP) = \{(.*)\}$", text, re.M)
    assert len(rows) == 2, "as listas LOSE e KEEP do RebirthPanel não achadas"
    return [name for row in rows for name in re.findall(r'\{ "(\w+)"', row)]


def loot_items():
    """Os itens das vitrines (o Item de cada lugar do LootSpots, gerado pelo build.py)."""
    with open(os.path.join(SHARED, "LootSpots.luau"), encoding="utf-8") as f:
        big = re.findall(r'Item = "(\w+)"', f.read())
    with open(os.path.join(SHARED, "SmallLootSpots.luau"), encoding="utf-8") as f:  # e os das lojinhas
        return sorted(set(big + re.findall(r'Item = "(\w+)"', f.read())))


def mission_kinds():
    """Os tipos de missão do dia (Config.Missions.Order)."""
    text = open(CONFIG, encoding="utf-8").read()
    order = re.search(r"^Config\.Missions = \{.*?\bOrder = \{([^}]*)\}", text, re.S | re.M).group(1)
    return re.findall(r'"(\w+)"', order)


def climates():
    """Os climas malucos da fila (Config.Clima.Order)."""
    m = re.search(r"Config\.Clima = \{.*?Order = \{([^}]*)\}", open(CONFIG, encoding="utf-8").read(), re.S)
    assert m, "Config.Clima.Order não achado"
    return sorted(set(re.findall(r'"(\w+)"', m.group(1))))


def malas_finds():
    """Os oito achados das malas (Config.Malas.Finds)."""
    text = open(CONFIG, encoding="utf-8").read()
    ids = re.findall(r'\{ Id = "(\w+)", Kind = ', text[text.index("Config.Malas = {"):])
    assert len(ids) == 8, "os achados do Config.Malas não achados"
    return ids


def mark_ids(name):
    """O cartão do ladrão (Config.Card): as portas (Doors, uma por linha: loja nova ganha a dela) ou os 12 desenhos (Styles)."""
    block = re.search(r"^\t" + name + r" = \{\n(.*?)^\t\}", _config_block("Card"), re.S | re.M)
    assert block, f"Config.Card.{name} não achado"
    ids = re.findall(r'^\t\t(?:\{ Id = "(\w+)"|(\w+) = \{)', block.group(1), re.M)
    want = 12 if name == "Styles" else len(re.findall(r"^\t\t[^\s}-]", block.group(1), re.M))
    assert len(ids) == want >= 12, f"Config.Card.{name} mudou de forma"
    return [a or b for a, b in ids]


def shelves():
    """As prateleiras da estante: um prêmio por zona com vitrines em Config.Trophies (o TrophyRules conta o mesmo pelos itens)."""
    text = open(CONFIG, encoding="utf-8").read()
    prize = re.search(r"\bPrize = \{([^}]*)\}", text[text.index("Config.Trophies = {"):]).group(1)
    return [str(n) for n in range(1, len(prize.split(",")) + 1)]


def rides():
    """Os veículos da corrida (Config.Rides.Order)."""
    ids = re.findall(r'"(\w+)"', re.search(r"\bOrder = \{([^}]*)\}", _config_block("Rides")).group(1))
    assert len(ids) == 6, "Config.Rides.Order mudou de forma"
    return ids


def prefix_rules():
    weapons = config_ids("Weapons", True)
    shops = config_ids("Shops", True) + config_ids("SmallShops", True)
    clima = climates()
    return {
        "WEAPON_": weapons,
        "SHOP_SAY_": weapons + ["Smoke", "Banana", "Skate"],
        "ESCAPE_": ["Smoke", "Banana", "Skate"],
        "HIDE_": ["Lixeira", "Arbusto"],
        "HACK_TIP_": ["Dial", "Lights", "Wires"],  # os três desafios do HackRules
        "SHOP_": shops,
        "SIGN_": shops,
        "ITEM_": loot_items(),
        "SHINE_NAME_": ["Ouro", "Macico", "ArcoIris"],  # o nome do item dourado, do que já era de ouro e do arco-íris (ShineRules.Name)
        "SHINE_JOKE_": ["1", "2", "3"],  # a gracinha de baixo do cartaz (ShineStreet)
        "CLIMA_SOON_": clima,  # o aviso antes de cada clima maluco
        "CLIMA_ON_": clima,
        "HUD_DEC_": config_ids("Decoders", True),
        "HUD_PIS_": config_ids("Pistons", True),
        "MENU_": menu_tiles(),
        "TUT_": [str(n) for n in range(1, config_number("Tutorial", "Steps") + 1)],
        # as duas metades do nome da quadrilha (GangBadge.Name)
        "GANG_A_": gang_words("First"),
        "GANG_B_": gang_words("Second"),
        "BASE_NEWS_": base_news(),
        "ORE_": base_ores(),
        "TREAD_NAME_": [str(n) for n in range(1, treadmill_stages() + 1)],
        "TREAD_OLD_": [str(n) for n in range(1, treadmill_stages() + 1)],
        "HOME_NAME_": [str(n) for n in range(1, 5)],  # o nome do lugar, um por nível da casa (HomeScene)
        "HOME_JOKE_": [str(n) for n in range(1, 5)] + ["RAID"],  # a gracinha de baixo: a de cada nível e a de quem invade
        "MINT_NAME_": [str(n) for n in range(1, len(re.findall(r'MINT_NAME_\d+ = ', open(STRINGS, encoding="utf-8").read())) // 2 + 1)],
        # como cada máquina de dinheiro abre (MintLook.Need): pelo nível dela ou pelas entregas
        "MINT_NEED_": ["Level", "Delivered"],
        "MINT_OPEN_": ["Level", "Delivered"],
        # a estante de relíquias: uma prateleira (e um enfeite) por zona com vitrines (a do Banco Cofrão não tem)
        "SHELF_TAB_": shelves(),
        "SHELF_DECO_": shelves(),
        "NEXT_SHELF_": shelves(),  # a linha do próximo prêmio (NextRules)
        # o prêmio de cada entrega marcada (HaulRules.Word, as linhas do HaulBook.Marks)
        "MARK_": ["PARTS", "COOKIE", "ARM"],
        "MARK_DECODER_": ["RARO", "EPICO"],
        "MARK_DECODERS_": ["EPICO"],
        # a ficha limpa: o que vai e o que fica (as listas LOSE e KEEP da tela) e uma peça de ouro por vez
        "REBIRTH_ITEM_": rebirth_lists(),
        "REBIRTH_PIECE_": [str(n) for n in range(1, config_number("Rebirth", "Max") + 1)],
        "REBIRTH_CRIME_": [str(n) for n in range(1, config_number("Rebirth", "Max") + 2)],
        # as cenas curtas: o nome e a piada de cada zona (ZoneTitle), o crime da foto da delegacia (MugRules: um por item e por loja, o do museu, o
        # do cofre alheio e o de quem caiu sem nada)
        "ZONE_": [str(n) for n in range(1, config_number("Map", "ActiveZones") + 1)],
        "ZONE_JOKE_": [str(n) for n in range(1, config_number("Map", "ActiveZones") + 1)],
        "ROBO_PART_": ["Sirene", "Distintivo", "Bigode", "Bateria", "Pezinho"],  # Config.Robo.Parts: as peças do MINI DELEGADO
        "CRIME_": loot_items() + shops + ["MuseuSol", "COFRE", "NADA"],
        "FEEDBACK_SAY_": [str(n) for n in range(1, 6)],
        "STORE_": store_keys(),
        "STORE_PAGE_": re.findall(r'\{ Id = "(\w+)", Items = ', _config_block("Store")),
        "OFFER_": store_offers(),
        "STYLE_": skate_styles(),
        "MUSEUM_SYMBOL_": [str(n) for n in range(1, museum_symbols() + 1)],
        "MISSION_": mission_kinds(),
        "MISSION_NAME_": mission_kinds(),
        "TUNNEL_STOP_": [str(n) for n in range(1, len(re.findall(r"\{ Zone = \d+, Price = ", _config_block("Tunnel"))) + 1)],  # as paradas do túnel da casa
        # as malas trancadas: as quatro malas, e o nome e a piada de cada achado
        "MALA_NAME_": ["Comum", "Rara", "Epica", "Lendaria", "Amanha"],
        "TOMORROW_GIFT_": ["Natal", "Carimbo"],  # o presente de amanhã (TomorrowRules.Gift)
        # a janela dos golpes: a placa de cada quarteirão do mapa (a praça tem a PHONE_PLAZA) e o que a base e o ferro-velho fazem
        "PHONE_ZONE_": [str(n) for n in range(1, config_number("Map", "ActiveZones") + 1)],
        "PHONE_ABOUT_": ["Base", "JunkShop"],
        "LOOK_": re.findall(r'Kind = "(\w+)", Cookies = ', _config_block("HomeGuards")),  # os visuais raros do cachorro (LookRules)
        "CODE_PIG_": re.findall(r'Pig = "(\w+)"', _config_block("DailyCode")),  # o porquinho de cada marco da senha do dia
        "CODE_PRIZE_": re.findall(r'Pig = "(\w+)"', _config_block("DailyCode")),
        "CODE_SAY_": [str(n) for n in range(config_number("DailyCode", "Tries") + 1)],  # a gracinha do cartão: 0 = não abriu
        "ACHADO_": malas_finds(),
        "ACHADO_SAY_": malas_finds(),
        # a vingança: o nome de cada carimbo do portão
        "REVENGE_STAMP_": re.findall(r'\{ Id = "(\w+)", At = ', _config_block("Revenge")),
        # os guardas da casa: o nome (a casinha vazia é a DOG_0) e a gracinha de cada nível
        "DOG_": [str(n) for n in range(0, 6)],
        "DOG_SAY_": [str(n) for n in range(1, 6)],
        "GUARD_": [str(n) for n in range(1, 6)],
        "GUARD_SAY_": [str(n) for n in range(1, 6)],
        # os ladrões rivais: o nome de cada um
        "ARM_": re.findall(r'\{ Id = "(\w+)", Model = "Rara', _config_block("RareArms")),  # os visuais raros das armas (ArmRules)
        "ARM_LOOK_": ["Raro", "Epico", "Lendario"],
        "RIVAL_": re.findall(r'\{ Id = "(\w+)", User = ', _config_block("Rivals")),
        # o cartão do ladrão: a zona (0 = a avenida inteira), "na loja tal" de cada uma das portas, e o nome e o feito de cada desenho
        "MARK_ZONE_": [str(n) for n in range(0, config_number("Map", "ActiveZones") + 1)],
        "MARK_AT_": mark_ids("Doors"),
        "MARK_STYLE_": mark_ids("Styles"),
        "MARK_DEED_": mark_ids("Styles"),
        # o painel do dono: as abas, os alcances do recado, o que se faz com uma pessoa, os tempos e os motivos do banimento e as linhas do registro
        "ADM_TAB_": ["Say", "People", "Log"],
        "ADM_VIP_": ["Paid", "Given"],
        "ADM_DO_": ["Vip", "NoVip", "Kick", "Ban", "Unban"],
        "ADM_SAY_DO_": ["Vip", "NoVip", "Kick", "Ban", "Unban"],
        "ADM_SPAN_": admin_list("Spans"),
        "ADM_WHY_": admin_list("Reasons"),
        "ADM_BAN_": admin_list("Reasons"),
        "ADM_LOG_": ["Here", "All", "Vip", "NoVip", "Kick", "Ban", "Unban"],
        # os veículos da corrida: o nome (o skate é mais um da garagem), "para o quê" faltam as taças e a dica da primeira vez
        "RIDE_": rides() + ["Skate"],
        "RIDE_TO_": rides(),
        "RIDE_ON_": rides(),
    }


# ------------------------------------------------------------------ coleta

def _literals(expr):
    """(chaves inteiras, prefixos) de uma expressão: "A" é chave, "B_" .. x é prefixo."""
    keys, prefixes = set(), set()
    for m in re.finditer(r'"([^"\n]*)"(\s*\.\.)?', expr):
        value = m.group(1)
        if not re.fullmatch(r"[A-Z][A-Za-z0-9_]*", value):
            continue
        (prefixes if m.group(2) else keys).add(value)
    return keys, prefixes


def _arg(text, start):
    """Texto do argumento que começa em start, até a vírgula ou o parêntese que o fecha (no mesmo nível)."""
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                break
            depth -= 1
        elif c == "," and depth == 0:
            break
        elif c == '"':
            j = text.find('"', i + 1)
            i = j if j > 0 else i
        i += 1
    return text[start:i]


# (regex até o começo do argumento que é a chave, nome)
LUAU_KEY_ARGS = [
    (r"Locale\.T\(", "Locale.T"),
    (r"SetAttribute\(\s*\"(?:ActionKey|ObjectKey|TextKey)\"\s*,", "atributo *Key"),
    (r"\b(?:notify|notifyLimited|NotifyPlayer)\([^,()]+,", "notify"),
    (r"\b(?:NotifyAll|Toast)\(", "NotifyAll/Toast"),
    (r"\braiseAlarm\([^,()]+,[^,()]+,[^,()]+,", "raiseAlarm"),
    (r"\bmakePrompt\([^,()]+,[^,()]+,[^,()]+,", "makePrompt (ActionKey)"),
]


def collect():
    """{chave: {onde}} e {prefixo: {onde}} de todo o código (Luau e builder)."""
    keys, prefixes = {}, {}

    def add(found, where, target):
        for k in found:
            if k not in NOT_KEYS:
                target.setdefault(k, set()).add(where)

    for path, text in luau_sources().items():
        name = os.path.basename(path)
        if name == "LoadingRules.luau":
            continue  # roda antes do Strings chegar: tem a tabela dela, e o carregando_spec confere que os textos em comum são iguais
        for pattern, label in LUAU_KEY_ARGS:
            for m in re.finditer(pattern, text):
                expr = _arg(text, m.end())
                k, p = _literals(expr)
                add(k, f"{name} ({label})", keys)
                add(p, f"{name} ({label})", prefixes)
                if label.startswith("makePrompt"):  # o argumento seguinte é o ObjectKey
                    rest = m.end() + len(expr) + 1
                    k, p = _literals(_arg(text, rest))
                    add(k, f"{name} (makePrompt ObjectKey)", keys)
                    add(p, f"{name} (makePrompt ObjectKey)", prefixes)
        if name in ("PurchaseRules.luau", "Economy.luau"):
            for m in re.finditer(r'return\s+(?:false|true|nil)\s*,\s*(?:nil\s*,\s*)?"([A-Z][A-Z0-9_]*)"', text):
                add([m.group(1)], f"{name} (motivo)", keys)
        for m in re.finditer(r"\bREASON_KEY\s*=\s*\{([^}]*)\}", text):
            add(re.findall(r'=\s*"([A-Z][A-Z0-9_]*)"', m.group(1)), f"{name} (REASON_KEY)", keys)
        for m in re.finditer(r'\bKey\s*=\s*"([A-Z][A-Za-z0-9_]*)"', text):
            add([m.group(1)], f"{name} (Key =)", keys)
        # rede de segurança: todo texto em MAIÚSCULAS_COM_TRAÇO
        for m in KEY_LITERAL.finditer(text):
            value = m.group(1)
            after = text[m.end():m.end() + 4]
            if value.endswith("_") or re.match(r"\s*\.\.", after):  # nenhuma chave termina em _: é sempre um começo
                add([value], f"{name} (concatenação)", prefixes)
            else:
                add([value], f"{name} (texto)", keys)

    for path, text in py_sources().items():
        name = os.path.basename(path)
        for m in re.finditer(r'\bkey=(f?)"([^"{]*)(\{?)', text):
            value = m.group(2)
            if m.group(1) and m.group(3):
                add([value], f"{name} (key=f)", prefixes)
            else:
                add([value], f"{name} (key=)", keys)
        for m in re.finditer(r'\(\s*"[^"]*"\s*,\s*"([A-Z][A-Z0-9]*(?:_[A-Za-z0-9]+)*)"\s*\)', text):
            add([m.group(1)], f"{name} (tupla texto/chave)", keys)
    return keys, prefixes


def built_text_keys(tmp_path):
    root = ET.parse(build.build(str(tmp_path / "keys.rbxlx"))).getroot()
    found = set()
    for top in root.findall("Item"):
        for item in _walk(top):
            key = _attrs(item).get("TextKey")
            if key is not None:
                found.add(key)
    return found


# ------------------------------------------------------------------ testes

def test_collector_finds_the_usual_places():
    """O coletor acha chaves de cada tipo de uso (se um padrão quebrar, este teste avisa)."""
    keys, prefixes = collect()
    for key in ("PROMPT_ROB", "PROMPT_COLLECT", "PROMPT_VAULT", "SHOP_CLOSED", "VAULT_ROBBED", "GATE_ALARM",
                "NO_MONEY", "GO_HOME", "BASE_SHIELD", "TAB_WEAPONS", "SHOP_POINTS", "HUD_PARTS", "SOON", "SIGN_JUNKSHOP",
                "GAME_NAME", "ZONE_1"):
        assert key in keys, "o coletor não achou " + key
    for prefix in ("WEAPON_", "SHOP_", "HUD_DEC_", "BASE_NEWS_", "ORE_", "TREAD_NAME_", "TUT_", "SIGN_"):
        assert prefix in prefixes, "o coletor não achou o prefixo " + prefix


def test_every_prefix_has_a_rule():
    _, prefixes = collect()
    rules = prefix_rules()
    unknown = {p: sorted(w) for p, w in prefixes.items() if p not in rules}
    assert not unknown, f"prefixo dinâmico sem regra em PREFIX_RULES (diga quais ids ele usa): {unknown}"


def test_used_keys_exist_in_pt_and_en(tmp_path):
    pt, en = strings_keys()
    keys, prefixes = collect()
    used = dict(keys)
    rules = prefix_rules()
    for prefix, where in prefixes.items():
        for suffix in rules.get(prefix, []):
            used.setdefault(prefix + suffix, set()).update(f"{w} [{prefix}..]" for w in where)
    for key in built_text_keys(tmp_path):
        used.setdefault(key, set()).add("lugar gerado (TextKey)")
    missing = sorted(f"{k} ({'pt' if k not in pt else ''}{' en' if k not in en else ''}) <- {sorted(w)}"
                     for k, w in used.items() if k not in pt or k not in en)
    assert not missing, "chaves usadas que faltam em Strings:\n  " + "\n  ".join(missing)
