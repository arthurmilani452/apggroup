#!/usr/bin/env python3
"""
Teste de fumaça do jogo inteiro num servidor do Roblox de verdade (Open Cloud, Luau Execution), Task 24.

    python3 avenida/tools/smoke/game_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/game_check.py --script   # só imprime os scripts Luau (separados por uma linha de comentário)
    python3 avenida/tools/smoke/game_check.py --script --checks   # só o da corrida das conferências (ou --specs: o dos specs)

São execuções separadas, uma depois da outra (o script tem limite de 1 MiB no Open Cloud): a corrida das conferências (tudo
abaixo, menos os specs; do Shared vai só o que o servidor usa) e a dos specs (os módulos do Shared e do Game que os specs usam, os próprios specs e os arquivos de
t.readFile; todo *_spec.luau novo sem "@lune/" entra sozinho), que se divide em mais de uma quando não cabe. Os scripts vão sem
comentários nem recuo (slim). Cada um é medido antes de enviar: acima de SIZE_LIMIT, ou de SENT_LIMIT já compactado, falha na hora, dizendo qual
corrida; o tamanho de cada um sai em uma linha. O total final soma todas e a saída é 1 se qualquer uma falhar ou não completar.

A sessão roda a versão PUBLICADA do lugar (uma versão antiga, que já tem o mapa: Map, Plots, Zones, Shops) e NÃO roda
os scripts dele; não há jogadores nem física. Então o script enviado:
  1. troca ReplicatedStorage.Shared e ServerScriptService.Game do lugar pelos ModuleScripts de verdade do repositório
     (avenida/src: o ModuleScript.Source pode ser escrito na sessão, então os require são os do Roblox, sem calço);
  2. faz o que o Main.server.luau faz ao ligar: Registry, Remotes, Data, RateLimit e cada sistema da lista SYSTEMS do
     Main (lida do arquivo, na mesma ordem), cada Init num pcall;
  3. espera o trabalho que os sistemas soltam em outras threads (corpos dos seguranças, laços);
  4. confere: todo Init sem erro e nenhum erro/aviso no LogService; a pasta Remotes com os remotes do contrato e as
     classes certas; um segurança por posto em Workspace.Guards, com a farda nova (parte C, Task 8: cada peça do Blender da
     lista Gear do tipo em Uniform > <peça> e as letras do colete com o TextKey); o chão de terreno pronto; o mapa com os nomes que o
     código procura; o PlotBuilder monta o Built de cada terreno em dois níveis (perfil falso, direto no builder), e com
     a Casa<n> do Blender carregada: o modelo sem colisão no frame da porta, a estrutura em blocos quase invisível e
     colidindo, uma Hitbox por móvel grande da planta (HouseLayout), as luzes, o vidro e a porta girando sem bater em móvel;
     a entrada e a saída de um "jogador" falso (tabela com UserId/Name, sem Player de verdade): Economy.OnLoaded,
     Tutorial.OnLoaded, Plots.Assign (monta o terreno, põe os prompts do cofre e da invasão), Economy.Snapshot,
     Shops.Cooldowns, Invasion.VaultLocked/ShieldLeft, um Rebuild depois de "comprar" a casa e o OnPlayerRemoving de
     cada sistema + Plots.Release; o laço do Invasion, da farm e da placa rodando com esse dono falso; o cofre cheio
     (Economy.AddVault devolve só o que coube, o resto vira carteira no Carry); a esteira (parte D, Task 6, linha
     "esteira"): um boneco R15 do dono falso na lona do Built refeito, correndo 2 s pelo Treadmill.Step (o MoveDirection
     pelo Treadmill.MoveOf trocado) ganha 2 × FillPerSecond × a taxa da esteira 3 (± 1 passo), o modelo avisa que rola
     (Running), o aviso da tela dele (Treadmill.OnRun) vale e vence, a esteira do nível troca sozinha,
     parado nada enche, na lona de um 2º dono falso nada enche, e o nível novo vai para o save, o personagem e o Event
     "TreadmillLevel" (gravador no lugar do Registry.Remotes), só quem corre na própria está treinando (Treadmill.Training: não
     leva nem dá golpe) e quem sobe na de outra pessoa lê um aviso só (TREAD_OTHER); os módulos do Shared e do Game que os specs leem com
     t.readFile não são embutidos duas vezes (o script tem limite de 1 MiB);
  5. jogo sem jogadores: um segurança nocauteado pelo Combat.DamageGuard (Guards.OnHit: Knocked, ancorado) e de pé
     de novo depois do tempo caído (DownTime encurtado na sessão); o alarme de uma loja (Shops.StartAlarm: AlarmOn e
     a luz); o estoque das lojas (parte D, Task 1: a rodada do ShopStock no relógio do servidor e o RoundEndsAt, toda loja
     ligada cheia e aberta; numa loja que não é a do tutorial, PerRound ShopStock.Take do jogador falso deixam o Stock 0, o
     Closed na loja e no caixa, a placa FechadoSign e a luz vermelha acesas, recusam o seguinte e o CanRob; o Refund reabre
     e apaga a placa; a loja do lugar publicado sem a placa ganha a do gerador de agora, como a porta);
     os lasers da Joalheria ligando e desligando (atributo On, que a tela confere); um boneco R15 de verdade
     como personagem de outro jogador falso, nocauteado no ar (Combat.Knock desce até o chão antes de ancorar; sem
     física na sessão, ele ficaria parado onde está) e no chão (não mexe), e de pé de novo depois do KnockTime;
  6. (corrida dos specs, à parte) roda os specs puros de avenida/tests (os que não usam o Lune) dentro do Roblox: as funções puras valem lá também;
  6b. pedestres (Task 34): depois da espera dos seguranças, ReplicatedStorage.PedestrianBodies com Config.Pedestrians.Outfits
     bonecos R15 (Pedestrian1..N, Outfit e HipHeight), sem scripts nem Humanoid, nenhuma peça colidindo, entrando em consulta ou
     disparando toque, a HumanoidRootPart ancorada (e só ela) e um AnimationController com Animator; uma cópia no Workspace
     carrega e toca o Walk do Config.Animations.Guard pelo Animator dela (o que a tela faz);
  7. portas das lojas (Task 19): o lugar publicado pode não ter a porta da frente (Model FrontDoor); antes de ligar os
     sistemas, a sessão monta em cada loja sem ela a porta que o gerador monta agora (shops.build_shop), peça por peça,
     então o Swaps, o ShopDoors e o Guards a encontram como no jogo. Confere: o prompt de cada porta; fechada, raios no vão
     batem no Panel (colide); o ShopDoors.Toggle de fora abre para dentro (Config.ShopDoors.Angle, em Swing), de dentro
     para fora, e de novo fecha; aberta, o vão fica livre e o Panel não colide; a folha gira inteira (Panel, Hinge, Anchor
     e o modelo 3D do Swaps juntos); fecha sozinha (AutoClose encurtado na sessão); um jogador a até AutoCloseRadius
     segura aberta (ShopDoors.Step com gente falsa); quem está no tutorial abre a da Pastelaria chegando perto; o
     PushFor abre e devolve PushDelay; e um segurança perseguindo um boneco R15 do outro lado da porta fechada empurra
     a porta e fica parado o tempo do PushFor.
  8. tirolesa (Task 28): o lugar publicado pode não ter a Tirolesa (o Model com o atributo Zipline); antes de ligar os
     sistemas, a sessão monta a do gerador de agora (world.build_zipline), peça por peça, no Map. Confere: o prompt
     "Descer"; as duas torres trocadas pelo modelo (Swaps); o morro (o TerrainBuilder de agora) no topo da torre e a areia
     seca onde se cai, por raio só no terreno; Zipline.Ride num boneco R15 de um jogador falso: começa, recusa uma segunda
     descida no meio desta, o Carry.Give recusa o malote de quem está descendo (ZIPLINE_RIDING), o AlignPosition rígido
     leva a raiz pela linha do cabo, o PlatformStand, a roldana e o atributo Zipline; no fim, de pé na areia (o pé no
     Landing) e tudo limpo; logo depois, o intervalo; na areia, longe do prompt; com malote e tonto, recusa; morrendo,
     saindo do jogo e nocauteado (o Combat desce até o chão) no meio do caminho, solta e limpa.
  9. trocas (Task 36): toda âncora do Workspace (atributo Model3D) com modelo enviado trocada (Swapped) depois do Models.Init e
     do Swaps.Init, e dentro das âncoras só a Hitbox colidindo. FALHA quando: a sessão não devolve o resultado das trocas (o
     bloco 5z do script não rodou); o Workspace publicado não tem nenhuma âncora; um modelo com ID em Config.Models
     usado por uma âncora não chegou em Models3D (Models.Init quebrado); alguma âncora com modelo enviado não trocou; uma peça do
     clone do modelo colide, entra em consulta ou dispara toque; numa âncora trocada, uma peça em blocos colide fora da Hitbox (a
     casca em blocos das lojas, na transparência Config.Combat.WallModelAlpha, colide de propósito e não conta); uma âncora
     trocada de uma família que colide (todas as âncoras do nome têm Hitbox no .rbxlx gerado agora; cones e cavaletes não
     colidiam) perdeu a Hitbox; ou uma das conferências ficou sem nada para olhar: nenhuma âncora com ID em Config.Models,
     nenhuma com modelo enviado, nenhuma família que colide lida do .rbxlx ou nenhuma âncora trocada dessas famílias. Só
     INFORMA (info) quantas âncoras com nome sem ID em Config.Models (ID 0 conta como sem ID) e sem modelo em Models3D ficaram em
     blocos, de propósito.
Os nomes do mapa que faltam no lugar publicado são procurados também no .rbxlx gerado agora (avenida/place): faltar
só no publicado (mapa antigo) é aviso; faltar nos dois é falha.

A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(AVENIDA)
sys.path.insert(0, HERE)

import luau_exec  # noqa: E402

SRC = os.path.join(AVENIDA, "src")
SHARED = os.path.join(SRC, "ReplicatedStorage", "Shared")
GAME = os.path.join(SRC, "ServerScriptService", "Game")
MAIN = os.path.join(SRC, "ServerScriptService", "Main.server.luau")
TESTS = os.path.join(AVENIDA, "tests")
PLACE = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")

# contrato servidor <-> tela (plano, "Contratos entre servidor e tela")
REMOTES = {
    "State": "RemoteEvent", "Buy": "RemoteFunction", "Attack": "RemoteEvent", "Effect": "UnreliableRemoteEvent",
    "Event": "RemoteEvent", "Notify": "RemoteEvent", "Alarm": "RemoteEvent", "TitleDone": "RemoteEvent",
    "SendFeedback": "RemoteFunction", "HeistKey": "RemoteEvent", "Gfx": "RemoteEvent",
}
# chaves do StateSnapshot (plano) que o Economy.Snapshot tem de mandar
SNAPSHOT_KEYS = (
    "Wallet", "Vault", "VaultCap", "Income", "House", "Fence", "Farm", "Treadmill", "Stamina", "Pistons", "Decoders",
    "Parts", "Blueprints", "Weapons", "Security", "ProtectedUntil", "ShieldLeft", "Cooldowns", "Tutorial", "PlotIndex",
)
GUARD_WAIT = 12  # segundos até todos os seguranças nascerem
PED_WAIT = 20  # segundos (depois dos seguranças) até a pasta dos corpos dos pedestres aparecer
SETTLE = 3  # segundos de laço (farm, placa, invasão, seguranças) com o dono falso no terreno


def long_string(text):
    """Texto Luau entre colchetes longos ([==[ ... ]==]) com um nível que não aparece no texto."""
    level = 1
    while f"]{'=' * level}]" in text:
        level += 1
    eq = "=" * level
    # o Luau come a primeira quebra de linha logo depois do [==[: põe uma a mais
    return f"[{eq}[\n{text}]{eq}]"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# as tabelas só de dados que saem do Config nas conferências: num servidor de teste ele é escrito por script, e um Source não passa de 200 mil letras (SOURCE_LIMIT)
APART = ("Models", "PedestrianLook", "PlotLook", "UI", "Opening", "CritterLook", "GuardLook", "HomeGuards", "Sounds")


def modules(folder):
    """[(nome, texto)] de uma pasta. O Config vai em partes: cada tabela do APART vira o módulo Config<nome>, que ele pede (as linhas continuam as mesmas)."""
    out = []
    for entry in sorted(os.listdir(folder)):
        if entry.endswith(".luau"):
            name, text = entry[:-5], read(os.path.join(folder, entry))
            for part in APART if name == "Config" else ():
                block = re.search(rf"^Config\.{part} = (\{{\n.*?^\}})$", text, re.M | re.S)
                if not block:
                    raise SystemExit(f"Config.luau: tabela Config.{part} não achada (atualize o game_check.py)")
                out.append((name + part, "return " + block[1] + "\n"))
                text = text[:block.start(1)] + f'require(script.Parent:WaitForChild("{name + part}"))' + "\n" * block[1].count("\n") + text[block.end(1):]
            out.append((name, text))
    return out


def systems():
    """A lista SYSTEMS do Main.server.luau, na ordem em que o Main liga (com os que entram depois, um por linha: table.insert)."""
    text = read(MAIN)
    m = re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", text)
    if not m:
        raise SystemExit("Main.server.luau: lista SYSTEMS não achada (atualize o game_check.py)")
    return re.findall(r'"(\w+)"', m.group(1)) + re.findall(r'^table\.insert\(SYSTEMS, "(\w+)"\)', text, re.M)


def default_data():
    """A função defaultData do Data.luau (o save de um jogador novo), para o perfil falso."""
    m = re.search(r"^local function defaultData\(\)\n.*?^end\n", read(os.path.join(GAME, "Data.luau")), re.M | re.S)
    if not m:
        raise SystemExit("Data.luau: defaultData não achada (atualize o game_check.py)")
    return m.group(0)


# os módulos do Shared (todos vão nas duas corridas) e do Game (só os que os specs usam vão na corrida dos specs): o t.readFile
# da sessão os lê do texto embutido, sem embutir duas vezes (o script tem limite de 1 MiB na Luau Execution)
SHARED_PREFIX = "avenida/src/ReplicatedStorage/Shared/"
GAME_PREFIX = "avenida/src/ServerScriptService/Game/"
SIZE_LIMIT = 4_000_000  # bytes de um script como ele é; ele vai compactado, e sem o que ninguém pede quando passa da conta (luau_exec.pack, perto de um terço)
SENT_LIMIT = 1_000_000  # bytes do que vai pela rede; o limite do Open Cloud é 1_048_576, a margem é de propósito
SPECS_LIMIT = 1_700_000  # bytes de uma corrida de specs: acima disto eles se dividem, para cada corrida acabar logo
SOURCE_LIMIT = 200_000  # letras que o Roblox aceita quando um script escreve o Source de outro (no lugar publicado esse limite não existe)
SOURCE_BIG = 150_000  # daqui para cima o fonte vai apertado (tight)


def spec_texts():
    """Os specs puros (sem Lune): [(nome, texto)]. Todo *_spec.luau novo sem "@lune/" entra aqui sozinho."""
    out = []
    for entry in sorted(os.listdir(TESTS)):
        if not entry.endswith("_spec.luau"):
            continue
        text = read(os.path.join(TESTS, entry))
        if '"@lune/' in text:
            continue  # usa o Lune (fs, roblox): só roda no Lune
        out.append((entry[:-5], text))
    return out


def game_requires(text):
    """Os módulos do Game que um módulo do Game requer, em toda forma usada: require(script.Parent.X), por um apelido de
    script.Parent (local G = script.Parent; require(G.X)) e por game.ServerScriptService.Game.X (ou GetService). Ignora o que
    está em comentário (-- e --[[ ]])."""
    text = re.sub(r"--\[(=*)\[.*?\]\1\]", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    roots = {"script.Parent", r"game\.ServerScriptService\.Game", r'game:GetService\("ServerScriptService"\)\.Game'}
    roots |= {re.escape(a) for a in re.findall(r"\blocal\s+(\w+)\s*=\s*script\.Parent\s*$", text, re.M)}
    roots = {r.replace("script.Parent", r"script\.Parent") if r == "script.Parent" else r for r in roots}
    found = set()
    for root in roots:
        found.update(re.findall(r"\brequire\(\s*" + root + r"\.(\w+)\s*\)", text))
    return found


def read_paths(text):
    """Os arquivos que um spec lê com t.readFile: o caminho inteiro e, quando ele lê por um atalho (readFile("avenida/src/" .. path)), os
    caminhos que ele escreve a partir de src."""
    found = re.findall(r'readFile\("([^"]+)"\)', text)
    if 'readFile("avenida/src/" ..' in text:
        found += ["avenida/src/" + p for p in re.findall(r'"((?:ReplicatedFirst|ReplicatedStorage|ServerScriptService|StarterPlayer)/[^"\n]+\.luau)"', text)]
    # readFile("avenida/src/<pasta>/" .. nome) ou .. nome .. ".luau": todo nome escrito no spec (entre aspas ou como campo de tabela) que é um arquivo de lá
    for folder in set(re.findall(r'readFile\("(avenida/src/[\w/]+/)" \.\.', text)):
        names = set(re.findall(r'"([\w./]+?)(?:\.luau)?"', text)) | set(re.findall(r"^\s*(\w+) = \{", text, re.M))
        found += [f"{folder}{n}.luau" for n in sorted(names) if os.path.isfile(os.path.join(TESTS, "..", "..", folder, n + ".luau"))]
    return found


def specs(group=None):
    """Os specs puros (ou só os do grupo), os arquivos que eles leem com t.readFile (menos os módulos do Shared e do Game, que vão como
    ModuleScripts) e os nomes dos módulos do Game que eles pedem (require e readFile, mais o que esses requerem)."""
    out = spec_texts() if group is None else group
    files, game = {}, set()
    for _, text in out:
        game.update(re.findall(r'require\("ServerScriptService/Game/(\w+)"\)', text))
        for path in read_paths(text):
            name = path.rsplit("/", 1)[-1]
            if path == GAME_PREFIX + name and os.path.isfile(os.path.join(GAME, name)):
                game.add(name[:-5])
            elif not (path == SHARED_PREFIX + name and os.path.isfile(os.path.join(SHARED, name))):
                files[path] = read(os.path.join(REPO, path))
    pending = list(game)
    while pending:  # os módulos do Game que esses requerem (require(script.Parent.X))
        name = pending.pop()
        for dep in game_requires(read(os.path.join(GAME, name + ".luau"))):
            if dep not in game and os.path.isfile(os.path.join(GAME, dep + ".luau")):
                game.add(dep)
                pending.append(dep)
    return out, files, game


def front_doors():
    """A porta da frente (o Model FrontDoor) de cada loja, montada agora pelo gerador (shops.build_shop, na semente da loja):
    {ShopId: Inst}."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import common
    import shops

    out = {}
    state = common.RNG.getstate()
    try:
        for k, sid in enumerate(common.SHOPS):
            common.reseed(300 + k)
            door = shops.build_shop(sid).find("FrontDoor")
            if door is not None:
                out[sid] = door
    finally:
        common.RNG.setstate(state)
    return out


def closed_signs():
    """A placa FECHADA (a peça FechadoSign, parte D Task 1) de cada loja, montada agora pelo gerador (shops.build_shop, na
    semente da loja): {ShopId: Inst}."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import common
    import shops

    out = {}
    state = common.RNG.getstate()
    try:
        for k, sid in enumerate(common.SHOPS):
            common.reseed(300 + k)
            sign = shops.build_shop(sid).find("FechadoSign")
            if sign is not None:
                out[sid] = sign
    finally:
        common.RNG.setstate(state)
    return out


def zipline_model():
    """A Tirolesa (Task 28) montada agora pelo gerador (world.build_zipline: nada sorteia): Inst."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import world
    from rbxlx import Inst

    return world.build_zipline(Inst("Model", "Map"), world.Placer())


def museum_tree():
    """A pasta BigHeists com o Museu do Sol, montada agora pelo gerador (museum.build): Inst."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import museum

    return museum.build()


def lua_number(x):
    """O número mais curto que dá o mesmo float de 32 bits (é o que o Roblox guarda numa peça): 0.0 vai como 0 e -0.7071067811865475 como
    -0.707106781. As árvores do mapa vão fora dos textos compactados, então cada letra conta no limite do Open Cloud."""
    return format(float(x), ".9g")


def lua_key(k):
    """A chave de uma tabela: solta quando é um nome simples, entre colchetes quando não é."""
    word = re.fullmatch(r"[A-Za-z_]\w*", k) and k not in LUA_WORDS
    return k if word else f"[{json.dumps(k)}]"


LUA_WORDS = set("and break do else elseif end false for function if in local nil not or repeat return then true until while".split())


def lua_value(v):
    """Uma propriedade ou um atributo do gerador (tools/rbxlx.py) como valor Luau; o Token (enum) vira { token = n }."""
    from rbxlx import CF, Color, Color8, Int, Token, UDim2, V3

    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return lua_number(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, Int):
        return str(int(v.value))
    if isinstance(v, V3):
        return "Vector3.new(" + ",".join(map(lua_number, (v.x, v.y, v.z))) + ")"
    if isinstance(v, CF):
        return "CFrame.new(" + ",".join(map(lua_number, (*v.p, *v.r))) + ")"
    if isinstance(v, Color8):
        return f"Color3.fromRGB({v.r}, {v.g}, {v.b})"
    if isinstance(v, Color):
        return f"Color3.new({v.r}, {v.g}, {v.b})"
    if isinstance(v, Token):
        return f"{{ token = {v.value} }}"
    if isinstance(v, UDim2):  # o pedaço da face de um TextLabel (a placa FECHADA)
        xs, xo, ys, yo = v.v
        return f"UDim2.new({float(xs)!r}, {int(xo)}, {float(ys)!r}, {int(yo)})"
    if isinstance(v, (tuple, list)) and len(v) == 3:  # atributo de cor (r, g, b de 0 a 255)
        return f"Color3.fromRGB({int(v[0])}, {int(v[1])}, {int(v[2])})"
    raise TypeError(f"valor sem Luau: {v!r}")


def lua_inst(inst):
    """Uma árvore do gerador (Inst) como tabela Luau { class, name, props, attributes, children }."""
    props = ",".join(f"{lua_key(k)}={lua_value(v)}" for k, v in sorted(inst.props.items()))
    attrs = ",".join(f"{lua_key(k)}={lua_value(v)}" for k, v in sorted(inst.attributes.items()))
    kids = ",".join(lua_inst(c) for c in inst.children)
    return (f"{{class={json.dumps(inst.cls)},name={json.dumps(inst.name)},props={{{props}}},"
            f"attributes={{{attrs}}},children={{{kids}}}}}")


# comentário em bloco, comentário de linha, texto em colchetes longos e texto entre aspas ou crases (nessa ordem: ganha o que começa antes)
TOKENS = re.compile(r"--\[(=*)\[.*?\]\1\]|--[^\n]*|\[(=*)\[.*?\]\2\]|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`", re.S)


def slim(text, indent=False):
    """O fonte sem comentários nem recuo (o jogo cresce e o script tem limite de tamanho). Os textos ficam como estão e as linhas também,
    vazias: o número da linha num erro da sessão é o do arquivo. O código compilado sai igual (tests/test_game_check_split.py).
    indent = o recuo fica (para quem procura um trecho no texto do fonte)."""
    out, code, at = [], [], 0

    def flush():
        piece = "".join(code)
        code.clear()
        piece = re.sub(r"[ \t]+(?=\n)", "", piece)
        out.append(piece if indent else re.sub(r"(?<=\n)[ \t]+", "", piece))

    for m in TOKENS.finditer(text):
        code.append(text[at:m.start()])
        token, at = m.group(0), m.end()
        if token.startswith("--"):
            code.append("\n" * token.count("\n") or " ")
        else:
            flush()
            out.append(token)
    code.append(text[at:])
    flush()
    return "".join(out)


def tight(text):
    """O slim sem os espaços em volta de = , { e }: para o fonte que está chegando no limite do Source (o Config). Os textos entre aspas e o
    número das linhas ficam iguais, e o código compilado também (tests/test_game_check_split.py)."""
    out, at = [], 0
    text = slim(text)

    def squeeze(piece):
        piece = re.sub(r"[ \t]*([,{}])[ \t]*", r"\1", piece)
        # antes do = só quando não vira outro sinal (Array<number> = {} não pode virar >=)
        return re.sub(r"(?<==)[ \t]+", "", re.sub(r"(?<=[\w)\]}])[ \t]+(?==)", "", piece))

    for m in TOKENS.finditer(text):
        out += [squeeze(text[at:m.start()]), m.group(0)]
        at = m.end()
    return "".join(out + [squeeze(text[at:])])


# Neste servidor o Models não carrega as peças de gente (a polícia, os seguranças, os atendentes...): com o número delas no Config, quem monta um boneco ficaria
# esperando por elas. Os que não estão no Models3D contam como não enviados, e nascem com o corpo de antes. Os novos: turmas_check.py (e --com=<conferência>).
ONLY_LOADED = r"""do
	local shelf = game:GetService("ServerStorage"):FindFirstChild("Models3D")
	for name in Config.Models do
		local kind = string.match(name, "^(%u%l%l)[%u%d]")
		if kind and string.find("Lad Pol Seg Eli Cas Atd Ven Obr Noe", kind, 1, true) and not (shelf and shelf:FindFirstChild(name)) then
			Config.Models[name] = 0
		end
	end
end
"""


def lua_list(items, indented=()):
    """{ { "nome", [=[fonte]=] }, ... }, com os fontes emagrecidos; os de indented ficam com o recuo (menos os enormes, que vão apertados)."""
    out = []
    for name, src in items:
        text = slim(src, name in indented)
        if len(text) >= SOURCE_BIG:
            text = tight(src)
        if len(text) >= SOURCE_LIMIT:
            raise SystemExit(f"{name}: {len(text)} letras mesmo apertado; o Source aceita até {SOURCE_LIMIT}. Divida o módulo.")
        out.append(f"\t{{ {json.dumps(name)}, {long_string(text)} }},\n")
    return "{\n" + "".join(out) + "}"


def hitbox_families():
    """Nomes de modelo (atributo Model3D) cujas âncoras, TODAS no .rbxlx gerado agora, têm uma peça Hitbox: a versão em blocos
    delas colidia, então uma âncora trocada desse nome sem Hitbox deixa o jogador atravessar o que vê. Famílias sem Hitbox
    (cones, cavaletes, as árvores do horizonte) ou mistas (a mesma árvore com e sem Hitbox) não entram: não colidiam."""
    import base64
    import struct
    if not os.path.exists(PLACE):
        return []
    names = {}

    def model3d(item):
        props = item.find("Properties")
        el = None if props is None else next((p for p in props if p.get("name") == "AttributesSerialize"), None)
        if el is None or not el.text:
            return None
        data = base64.b64decode(el.text)
        key = b"\x07\x00\x00\x00Model3D\x02"
        at = data.find(key)
        if at < 0:
            return None
        pos = at + len(key)
        n = struct.unpack_from("<I", data, pos)[0]
        return data[pos + 4:pos + 4 + n].decode()

    def walk(item):
        for child in item.findall("Item"):
            if child.get("class") == "Model":
                name = model3d(child)
                if name:
                    has = any(c.get("class") in ("Part", "MeshPart") and next(
                        (p.text for p in c.find("Properties") if p.get("name") == "Name"), "") == "Hitbox" for c in child.findall("Item"))
                    names[name] = names.get(name, True) and has
            walk(child)

    for item in ET.parse(PLACE).getroot().findall("Item"):
        if item.get("class") == "Workspace":
            walk(item)
    return sorted(n for n, all_have in names.items() if all_have)


def server_shared():
    """Os módulos do Shared que o servidor usa: aqueles cujo nome aparece no código dos sistemas do Game, deste arquivo ou dos que já
    entraram. Os que são só das telas e das cenas (do aparelho de quem joga) ficam fora: o script tem limite de tamanho."""
    every, inside = dict(modules(SHARED)), set()
    pending = [slim(text) for _, text in modules(GAME)] + [read(__file__)]
    while pending:
        new = (set(re.findall(r"\w+", pending.pop())) & set(every)) - inside
        inside |= new
        pending += [slim(every[name]) for name in new]
    return [(name, text) for name, text in every.items() if name in inside]


def build_checks_script():
    """A corrida das conferências: tudo menos os specs (o limite de 1 MiB da Luau Execution)."""
    names = ", ".join(json.dumps(s) for s in systems())
    remotes = ", ".join(f"{{ {json.dumps(k)}, {json.dumps(v)} }}" for k, v in REMOTES.items())
    keys = ", ".join(json.dumps(k) for k in SNAPSHOT_KEYS)
    return slim("\n".join([
        "local SHARED_SOURCES = " + lua_list(server_shared()),
        "local GAME_SOURCES = " + lua_list(modules(GAME)),
        "local FRONT_DOORS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {lua_inst(door)},\n" for sid, door in front_doors().items()) + "}",
        "local CLOSED_SIGNS = {\n" + "".join(f"\t[{json.dumps(sid)}] = {lua_inst(sign)},\n" for sid, sign in closed_signs().items()) + "}",
        "local ZIPLINE = " + lua_inst(zipline_model()),
        "local BIG_HEISTS = " + lua_inst(museum_tree()),
        "local HITBOX_FAMILIES = {" + ", ".join(f"[{json.dumps(n)}] = true" for n in hitbox_families()) + "}",
        default_data(),
        f"""
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local SYSTEMS = {{ {names} }}
local REMOTES = {{ {remotes} }}
local SNAPSHOT_KEYS = {{ {keys} }}
local out = {{ inits = {{}}, logs = {{}}, names = {{}}, plots = {{}}, fake = {{}}, play = {{}} }}

-- tudo que o servidor escrever no Output a partir daqui (erros de threads soltas também caem aqui)
local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, {{ kind = kind.Name, text = string.sub(message, 1, 400) }})
	end
end)

-- servidor reaproveitado de uma rodada anterior? (a sessão costuma ser nova; se não for, limpa o que o jogo cria)
out.reused = Workspace:GetAttribute("GameCheckRan") == true
Workspace:SetAttribute("GameCheckRan", true)
for _, inst in {{ ReplicatedStorage:FindFirstChild("Remotes"), Workspace:FindFirstChild("Guards"), Workspace:FindFirstChild("Drops"), ReplicatedStorage:FindFirstChild("PedestrianBodies"), ReplicatedStorage:FindFirstChild("Ranking") }} do
	inst:Destroy()
end

-- 1) os ModuleScripts de verdade no lugar dos do lugar publicado
for _, old in {{ ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game") }} do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)

-- 1b) a porta da frente de cada loja (Task 19): a loja do lugar publicado que não tem ganha a do gerador de agora
local function enumItem(current, value)
	for _, item in current.EnumType:GetEnumItems() do
		if item.Value == value then
			return item
		end
	end
	return current
end
local function buildNode(node, parent)
	local inst = Instance.new(node.class)
	inst.Name = node.name
	for key, value in node.props do
		if type(value) == "table" and value.token then
			inst[key] = enumItem(inst[key], value.token)
		else
			inst[key] = value
		end
	end
	for key, value in node.attributes do
		inst:SetAttribute(key, value)
	end
	for _, child in node.children do
		buildNode(child, inst)
	end
	inst.Parent = parent
	return inst
end
out.doorsBuilt = {{}}
do
	local folder = Workspace:FindFirstChild("Shops")
	for _, shop in if folder then folder:GetChildren() else {{}} do
		local id = shop:GetAttribute("ShopId")
		if shop:IsA("Model") and type(id) == "string" and FRONT_DOORS[id] and not shop:FindFirstChild("FrontDoor") then
			buildNode(FRONT_DOORS[id], shop)
			table.insert(out.doorsBuilt, id)
		end
		-- a placa FECHADA (parte D, Task 1), apagada como o gerador põe
		if shop:IsA("Model") and type(id) == "string" and CLOSED_SIGNS[id] and not shop:FindFirstChild("FechadoSign") then
			buildNode(CLOSED_SIGNS[id], shop)
		end
	end
end

-- 1c) a tirolesa (Task 28): o lugar publicado que não tem ganha a do gerador de agora (no Map, como no jogo)
out.ziplineBuilt = false
do
	local has = false
	for _, d in Workspace:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Zipline") == true then
			has = true
			break
		end
	end
	if not has then
		buildNode(ZIPLINE, Workspace:FindFirstChild("Map") or Workspace)
		out.ziplineBuilt = true
	end
end

-- 1d) os golpes grandes (o Museu do Sol): o lugar publicado que não tem a pasta ganha a do gerador de agora
if not Workspace:FindFirstChild("BigHeists") then
	buildNode(BIG_HEISTS, Workspace)
end

-- as peças do mapa antes da troca (limpeza de peso: depois dela, os blocos que sobraram saem)
out.partsBefore = 0
for _, root in {{ Workspace:FindFirstChild("Map"), Workspace:FindFirstChild("Shops"), Workspace:FindFirstChild("BigHeists") }} do
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then out.partsBefore += 1 end
	end
end

-- 2) o que o Main faz ao ligar
local Config = require(Shared.Config)
Config.GuardLook.Trial.For = 1e9 -- (sem física ninguém anda: a prova dos bonecos novos desistiria deles no meio)
Config.Loot.Shine.Ouro.Chance, Config.Loot.Shine.ArcoIris.Chance = 0, 0 -- sem sorte aqui: o preço esperado é o normal (o sorteio é do dourados_check)
Config.Natal.Until = 0 -- o jogo de todo dia, em qualquer data: quem confere o Natal ligado é o natal_check.py
Config.Clima.Long = 0 -- nem apagão nem neblina no meio da conferência, em qualquer hora: quem confere o clima maluco é o clima_check.py
local Registry
local okBase, errBase = pcall(function()
	require(Shared.Locale)
	require(Shared.Formulas)
	Registry = require(GameFolder.Registry)
	Registry.Remotes = require(GameFolder.Remotes)
	Registry.Data = require(GameFolder.Data)
	Registry.RateLimit = require(GameFolder.RateLimit)
end)
pcall(function()
	Players.CharacterAutoLoads = false
end)
out.base = {{ ok = okBase, err = if okBase then false else tostring(errBase) }}
if not okBase then
	logConn:Disconnect()
	return HttpService:JSONEncode(out)
end
for _, name in SYSTEMS do
	local t0 = os.clock()
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		if Registry[name].StoreSuffix then
			Registry[name].StoreSuffix = "_check" -- uma conferência nunca toca nos DataStores de verdade: o ranking, as quadrilhas, a senha do dia (o DiscordInfo segue a DailyCode) e os vizinhos
		end
		Registry[name].Init()
	end)
	table.insert(out.inits, {{ name = name, ok = ok, err = if ok then false else tostring(err), ms = (os.clock() - t0) * 1000 }})
end

-- 3) os seguranças nascem em outras threads
local posts = 0
local shopsFolder = Workspace:FindFirstChild("Shops")
for _, home in {{ shopsFolder, Workspace:FindFirstChild("BigHeists") }} do -- as lojas e o Banco da zona 6
	for _, shop in home:GetChildren() do
		local folder = shop:FindFirstChild("GuardPosts")
		for _, post in if folder then folder:GetChildren() else {{}} do
			if post:IsA("BasePart") and type(post:GetAttribute("Kind")) == "string" then
				posts += 1
			end
		end
	end
end
local function countGuards()
	local n = 0
	local folder = Workspace:FindFirstChild("Guards")
	for _, m in if folder then folder:GetChildren() else {{}} do
		if m:IsA("Model") and m:GetAttribute("IsGuard") == true then
			n += 1
		end
	end
	return n
end
local t0 = os.clock()
while countGuards() < posts and os.clock() - t0 < {GUARD_WAIT} do
	task.wait(0.2)
end
out.guards = {{ posts = posts, spawned = countGuards(), seconds = os.clock() - t0, folder = Workspace:FindFirstChild("Guards") ~= nil }}
-- farda nova (parte C, Task 8): as peças do Blender (Models.Init -> Models3D) em Uniform > <peça> e as letras do colete
do
	local g = {{ want = 0, worn = 0, letters = 0, wantLetters = 0, new = 0, old = 0 }}
	for _, m in (Workspace:FindFirstChild("Guards") or Instance.new("Folder")):GetChildren() do
		if m:GetAttribute("Body") then -- os refeitos: a roupa é do próprio boneco
			g.new += 1
			continue
		elseif (Config.GuardLook.Kinds[m:GetAttribute("Kind")] or {{}}).Outfit == "Robot" then -- os caixas eletrônicos que guardam o Banco são outra coisa
			g.robots = (g.robots or 0) + 1
			continue
		end
		g.old += 1
		local look, uniform = Config.GuardLook.Kinds[m:GetAttribute("Kind")], m:FindFirstChild("Uniform")
		if look and uniform then
			for _, name in look.Gear or {{}} do
				g.want += 1
				g.worn += if uniform:FindFirstChild(name) then 1 else 0
			end
			local label = look.Letters and uniform:FindFirstChild("VestLetters") and uniform.VestLetters:FindFirstChildWhichIsA("TextLabel", true)
			g.wantLetters += if look.Letters then 1 else 0
			g.letters += if label and label:GetAttribute("TextKey") == look.Letters.Key then 1 else 0
		end
	end
	out.guards.gear = g
end

-- 3b) os corpos dos pedestres (Task 34): o PedestrianBodies monta numa thread, um de cada vez; a pasta aparece com o primeiro
-- corpo pronto (revisão final) e ganha Ready = true quando acaba
do
	local t1 = os.clock()
	while not ReplicatedStorage:FindFirstChild("PedestrianBodies") and os.clock() - t1 < {PED_WAIT} do
		task.wait(0.2)
	end
	local early = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	local firstSeen = if early then #early:GetChildren() else 0
	local t2 = os.clock()
	while early and early.Parent and early:GetAttribute("Ready") ~= true and os.clock() - t2 < {PED_WAIT} do
		task.wait(0.2)
	end
	local folder = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	local bodies = {{}}
	for _, m in if folder then folder:GetChildren() else {{}} do
		local r = {{ name = m.Name, model = m:IsA("Model"), parts = 0, solid = 0, anchored = 0, scripts = 0,
			humanoid = m:FindFirstChildOfClass("Humanoid") ~= nil, outfit = m:GetAttribute("Outfit"), hip = m:GetAttribute("HipHeight") }}
		local root = m:FindFirstChild("HumanoidRootPart")
		r.root = root ~= nil and root:IsA("BasePart") and root.Anchored
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				r.parts += 1
				if d.CanCollide or d.CanQuery or d.CanTouch then
					r.solid += 1
				end
				if d.Anchored and d ~= root then
					r.anchored += 1
				end
			elseif d:IsA("LuaSourceContainer") then
				r.scripts += 1
			end
		end
		local controller = m:FindFirstChildOfClass("AnimationController")
		r.animator = controller ~= nil and controller:FindFirstChildOfClass("Animator") ~= nil
		table.insert(bodies, r)
	end
	local play = {{}}
	local first = folder and folder:FindFirstChildWhichIsA("Model")
	if first then
		local clone = first:Clone()
		clone.Parent = Workspace
		local okPlay, errPlay = pcall(function()
			local animator = clone:FindFirstChildOfClass("AnimationController"):FindFirstChildOfClass("Animator")
			local animation = Instance.new("Animation")
			animation.AnimationId = Config.Animations.Guard.Walk
			local track = animator:LoadAnimation(animation)
			local t2 = os.clock()
			while track.Length == 0 and os.clock() - t2 < 10 do
				task.wait(0.1)
			end
			track.Looped = true
			track:Play(0.1, 1, 0.8)
			play.length, play.playing = track.Length, track.IsPlaying
			track:Stop(0)
		end)
		play.ok, play.err = okPlay, if okPlay then false else tostring(errPlay)
		clone:Destroy()
	end
	out.pedestrians = {{ folder = folder ~= nil, count = if folder then folder:GetAttribute("Count") else nil, want = Config.Pedestrians.Outfits,
		seconds = os.clock() - t0, bodies = bodies, play = play, ready = folder ~= nil and folder:GetAttribute("Ready") == true,
		firstSeen = firstSeen }}
end

-- 4a) remotes do contrato
local remotesFolder = ReplicatedStorage:FindFirstChild("Remotes")
out.remotes = {{ folder = remotesFolder ~= nil, missing = {{}} }}
for _, item in REMOTES do
	local r = remotesFolder and remotesFolder:FindFirstChild(item[1])
	if not (r and r.ClassName == item[2]) then
		table.insert(out.remotes.missing, item[1] .. " (" .. item[2] .. ", veio " .. (if r then r.ClassName else "nada") .. ")")
	end
end

-- 4b) chão de terreno: o centro de cada bloco do plano tem material (não é ar)
do
	local TerrainPlan = require(Shared.TerrainPlan)
	local plan = TerrainPlan.Build(Config)
	local terrain = Workspace.Terrain
	local probed, solid, bad = 0, 0, {{}}
	local step = math.max(1, math.floor(#plan / 60))
	for i = 1, #plan, step do
		local item = plan[i]
		if item.Kind == "Block" and item.Material ~= "Air" and item.Material ~= "Water" then
			local c = Vector3.new(item.Center[1], item.Center[2], item.Center[3])
			local region = Region3.new(c - Vector3.new(2, 2, 2), c + Vector3.new(2, 2, 2)):ExpandToGrid(4)
			local materials = terrain:ReadVoxels(region, 4)
			local mat = materials[1][1][1]
			probed += 1
			if mat ~= Enum.Material.Air then
				solid += 1
			elseif #bad < 5 then
				table.insert(bad, item.Material .. " em " .. tostring(c))
			end
		end
	end
	out.terrain = {{ blocks = #plan, probed = probed, solid = solid, bad = bad, fallback = Workspace:FindFirstChild("Map") ~= nil and Workspace.Map:FindFirstChild(Config.Terrain.Fallback) ~= nil }}
end

-- 4c) nomes do mapa que o código procura (servidor e tela)
local function need(path, ok, detail)
	if not ok then
		table.insert(out.names, {{ path = path, detail = detail or "não achado" }})
	end
end
local function isA(inst, class)
	return inst ~= nil and inst:IsA(class)
end
local map = Workspace:FindFirstChild("Map")
need("Map", isA(map, "Model"))
if map then
	local junk = map:FindFirstChild("JunkShop")
	need("Map/JunkShop", junk ~= nil)
	need("Map/JunkShop/**/PromptPoint", junk ~= nil and isA(junk:FindFirstChild("PromptPoint", true), "Attachment"))
	need("Map/Plaza", isA(map:FindFirstChild("Plaza"), "BasePart"))
	for z = 1, Config.Map.ActiveZones do
		local arch = map:FindFirstChild("ZoneArch" .. z)
		need("Map/ZoneArch" .. z, isA(arch, "Model"))
	end
end
local plotsFolder = Workspace:FindFirstChild("Plots")
need("Plots", plotsFolder ~= nil)
for i = 1, Config.Map.PlotCount do
	local plot = plotsFolder and plotsFolder:FindFirstChild("Plot" .. i)
	need("Plots/Plot" .. i, isA(plot, "Model"))
	if plot then
		need("Plots/Plot" .. i .. "@Index", plot:GetAttribute("Index") == i, "atributo Index = " .. tostring(plot:GetAttribute("Index")))
		need("Plots/Plot" .. i .. "/Bounds", isA(plot:FindFirstChild("Bounds"), "BasePart"))
		local anchors = plot:FindFirstChild("Anchors")
		need("Plots/Plot" .. i .. "/Anchors", isA(anchors, "BasePart"))
		for _, a in {{ "Spawn", "Door", "House", "Vault", "Farm", "Gate", "Sign" }} do
			need("Plots/Plot" .. i .. "/Anchors/" .. a, anchors ~= nil and isA(anchors:FindFirstChild(a), "Attachment"))
		end
	end
end
local zones = Workspace:FindFirstChild("Zones")
need("Zones", zones ~= nil)
need("Zones/" .. Config.Tutorial.Zone1, zones ~= nil and isA(zones:FindFirstChild(Config.Tutorial.Zone1), "BasePart"))
local zoneBoxes = 0
for _, box in if zones then zones:GetChildren() else {{}} do
	if box:IsA("BasePart") and type(box:GetAttribute("Zone")) == "number" then
		zoneBoxes += 1
	end
end
need("Zones/*@Zone", zoneBoxes >= Config.Map.ActiveZones, zoneBoxes .. " caixas com o atributo Zone")
need("Shops", shopsFolder ~= nil)
local byId = {{}}
for _, shop in if shopsFolder then shopsFolder:GetChildren() else {{}} do
	local id = shop:GetAttribute("ShopId")
	if shop:IsA("Model") and type(id) == "string" then
		byId[id] = shop
	end
end
for id, def in Config.Shops do
	if def.Enabled then
		local shop = byId[id]
		need("Shops/" .. id .. "@ShopId", shop ~= nil)
		if shop then
			local register = shop:FindFirstChild("Register")
			need("Shops/" .. id .. "/Register", isA(register, "BasePart"))
			local prompt = register and register:FindFirstChild("Prompt")
			need("Shops/" .. id .. "/Register/Prompt (Shops.Init)", isA(prompt, "ProximityPrompt") and prompt:GetAttribute("ActionKey") == "PROMPT_ROB")
			need("Shops/" .. id .. "/Register@HeldBy=0", register ~= nil and register:GetAttribute("HeldBy") == 0)
			local alarm = shop:FindFirstChild("Alarm")
			need("Shops/" .. id .. "/Alarm (com luz)", isA(alarm, "BasePart") and alarm:FindFirstChildWhichIsA("Light") ~= nil)
			need("Shops/" .. id .. "/GuardPosts", shop:FindFirstChild("GuardPosts") ~= nil)
			-- a caixa registradora do Blender olha para a pista (Z = 0): a cena do roubo e a gaveta saem para esse lado
			local caixa = shop:FindFirstChild("Caixa3D")
			if ReplicatedStorage.Models3D:FindFirstChild("Caixa") then
				need("Shops/" .. id .. "/Caixa3D de frente para a pista", caixa ~= nil and register ~= nil
					and caixa:GetPivot().LookVector.Z * (if register.Position.Z > 0 then -1 else 1) > 0.99)
			end
		end
	end
end
local Lighting = game:GetService("Lighting")
for _, class in {{ "ColorCorrectionEffect", "BloomEffect", "SunRaysEffect", "Atmosphere" }} do
	need("Lighting/" .. class, Lighting:FindFirstChildWhichIsA(class) ~= nil)
end
need("Map/JunkShop/**/PromptPoint/Prompt (Economy.Init)", map ~= nil and map:FindFirstChild("JunkShop") ~= nil
	and map.JunkShop:FindFirstChild("PromptPoint", true) ~= nil and isA(map.JunkShop:FindFirstChild("PromptPoint", true):FindFirstChild("Prompt"), "ProximityPrompt"))
need("Drops (Carry.Init)", Workspace:FindFirstChild("Drops") ~= nil)
need("ReplicatedStorage/Models3D (Models.Init)", ReplicatedStorage:FindFirstChild("Models3D") ~= nil)

-- 4d) o PlotBuilder monta o Built de cada terreno em dois níveis (perfil falso, direto no builder)
local PlotBuilder = require(GameFolder.PlotBuilder)
local function levelData(house, fence, farm, pistons)
	local data = defaultData()
	data.House, data.Fence, data.Farm = house, fence, farm
	data.Pistons = pistons
	return data
end
local maxHouse, maxFence = 1, 1 -- (toda base tem muro: o do minério do nível dela, Shared/LevelRules)
for lv, def in Config.House do
	if def.Enabled and lv > maxHouse then maxHouse = lv end
end
for lv, def in Config.Fence do
	if def.Enabled and lv > maxFence then maxFence = lv end
end
local LEVELS = {{
	{{ name = "nível 1", data = levelData(1, 1, 1, {{ Ferro = 0, Aco = 0, Blindado = 0 }}) }},
	{{ name = "máximo do teste", data = levelData(maxHouse, maxFence, Config.Farm.MaxLevel, {{ Ferro = 2, Aco = 1, Blindado = 1 }}) }},
}}
local plotModels = Registry.Plots and Registry.Plots.Models() or {{}}
local plotCount = 0
for _ in plotModels do plotCount += 1 end
out.plotCount = plotCount
-- a esteira do lado de fora do muro: o lugar publicado pode ainda ter a âncora Treadmill dentro dele, sem giro; nesta sessão (que não é
-- salva) ela vai para o lugar do mapa novo, o do Config.PlotLook.Treadmill (o gerador usa o mesmo: tests/test_bases.py)
for _, plot in plotModels do
	local anchors, T = plot:FindFirstChild("Anchors"), Config.PlotLook.Treadmill
	local spot = anchors and anchors:FindFirstChild("Treadmill")
	if spot and spot:IsA("Attachment") then
		spot.CFrame = CFrame.new(T.At[1], T.Up, T.At[2]) * CFrame.Angles(0, math.rad(T.Yaw), 0)
	end
end
for index, plot in plotModels do
	for _, level in LEVELS do
		local r = {{ index = index, level = level.name }}
		local ok, built = pcall(PlotBuilder.Build, plot, index, level.data)
		if not ok then
			r.err = tostring(built)
		elseif not built then
			r.err = "Build devolveu nil"
		else
			built.Parent = plot
			local parts = 0
			for _, d in built:GetDescendants() do
				if d:IsA("BasePart") then parts += 1 end
			end
			r.parts = parts
			r.vault = isA(built:FindFirstChild("Vault"), "BasePart")
			r.door = built:FindFirstChild("Door") ~= nil
			local gate = built:FindFirstChild("Gate")
			r.gate = isA(gate, "BasePart") and gate:GetAttribute("GatePlot") == index and gate:GetAttribute("Level") == level.data.Fence
			-- Task 16: com a Casa<n> do Blender (Models.Init carregou do Config.Models), o modelo entra sem colisão no frame
			-- da âncora Door, a estrutura em blocos fica quase invisível e colidindo, cada móvel grande da planta tem a
			-- Hitbox dele e a porta gira (as contas do Invasion) sem entrar em Hitbox nenhuma
			local lv = level.data.House
			local houseModel = built:FindFirstChild("Casa" .. lv)
			local house = built:FindFirstChild("House")
			r.houseLevel = lv
			local models3D = ReplicatedStorage:FindFirstChild("Models3D")
			r.houseModel = houseModel ~= nil and models3D ~= nil and models3D:FindFirstChild("Casa" .. lv) ~= nil
			if houseModel and house then
				local HouseLayout = require(Shared.HouseLayout)
				local anchors = plot:FindFirstChild("Anchors")
				local doorAt = anchors.Door.Position
				local frame = anchors.CFrame * CFrame.new(doorAt.X, 0, doorAt.Z)
				r.pivotOff = (houseModel:GetPivot().Position - frame.Position).Magnitude
				r.pivotLeft = houseModel:FindFirstChild("Pivot", true) ~= nil
				local modelParts, solidModel, glass, glassOk = 0, 0, 0, 0
				for _, d in houseModel:GetDescendants() do
					if d:IsA("BasePart") then
						modelParts += 1
						if d.CanCollide or d.CanQuery or d.CanTouch then solidModel += 1 end
						if string.sub(d.Name, 1, 6) == "Vidro_" then
							glass += 1
							if math.abs(d.Transparency - HouseLayout.GlassAlpha) < 1e-3 then glassOk += 1 end
						end
					end
				end
				r.modelParts, r.solidModel, r.glass, r.glassOk = modelParts, solidModel, glass, glassOk
				local structure, hiddenOk, decor, hitboxes, lights = 0, 0, 0, {{}}, 0
				for _, d in house:GetDescendants() do
					if d:IsA("BasePart") then
						if d.Name == "Hitbox" then
							table.insert(hitboxes, d)
						elseif d.Name == "Light" then
							if d:FindFirstChildOfClass("PointLight") then lights += 1 end
						elseif d.Name == "LampGlass" then -- o globo de vidro da lâmpada da porta: é do jogo mesmo com o modelo no lugar
							decor += if d.Transparency > 0 and not d.CanTouch then 0 else 1
						elseif d.CanCollide then
							structure += 1
							if math.abs(d.Transparency - Config.Combat.WallModelAlpha) < 1e-3 and d.CanQuery then hiddenOk += 1 end
						else
							decor += 1
						end
					end
				end
				local want = 0
				for _, it in HouseLayout.Items[lv] do
					if it.Solid then want += 1 end
				end
				r.structure, r.hiddenOk, r.decor, r.hitboxes, r.hitboxWant = structure, hiddenOk, decor, #hitboxes, want
				r.lights, r.lightWant = lights, #HouseLayout.Lights[lv]
				-- a porta aberta (Invasion: DoorSwing graus pela dobradiça da esquerda) num molde do tamanho dela
				local door = built:FindFirstChild("Door")
				if door and #hitboxes > 0 then
					local half = door.Size.X / 2
					local probe = Instance.new("Part")
					probe.Anchored, probe.CanCollide, probe.CanTouch, probe.CanQuery = true, false, false, false
					probe.Size = door.Size
					probe.CFrame = door.CFrame * CFrame.new(-half, 0, 0) * CFrame.Angles(0, math.rad(Config.Invasion.DoorSwing), 0) * CFrame.new(half, 0, 0)
					probe.Parent = built
					local params = OverlapParams.new()
					params.FilterType = Enum.RaycastFilterType.Include
					params.FilterDescendantsInstances = hitboxes
					local hits = Workspace:GetPartsInPart(probe, params)
					r.swingHits = #hits
					probe:Destroy()
				end
			end
			-- Task 27: as bases em 3D. Com a Muralha<minério>, a Farm e a Esteira do Blender (Models.Init carregou do
			-- Config.Models): o modelo entra sem colisão, o que colide em blocos fica quase invisível, as folhas do portão do
			-- modelo (PortaoMinerio<minério>) viram filhas da peça Gate, a máquina fica como uma âncora do mapa (Anchor, Model3D, Rolo e Nota com o
			-- pivô no ponto do Config, Spin e Print) e a esteira tem a lona, o painel e o SignPoint, no palco do lado de fora do
			-- muro, com o painel para a praça (a âncora Treadmill posta acima no lugar do Config.PlotLook.Treadmill)
			local t27 = {{}}
			local hidden = Config.Combat.WallModelAlpha
			local function modelParts(root)
				local n, bad = 0, 0
				for _, d in root:GetDescendants() do
					if d:IsA("BasePart") then
						n += 1
						if d.CanCollide or d.CanQuery or d.CanTouch then bad += 1 end
					end
				end
				return n, bad
			end
			local function structure(root, names)
				local ok, decor = 0, 0
				for _, d in root:GetChildren() do
					-- a placa invisível da tela da esteira (ScreenBoard, parte D) fica de propósito: a linha "esteira" confere
					if d:IsA("BasePart") and d.Name ~= "Anchor" and d.Name ~= "ScreenBoard" then
						if names[d.Name] and d.CanCollide and d.CanQuery and math.abs(d.Transparency - hidden) < 1e-3 then
							ok += 1
						else
							decor += 1
						end
					end
				end
				return ok, decor
			end
			local fenceLv = level.data.Fence
			do -- o muro do minério: com o modelo ou, enquanto ele não chega, em blocos
				local LevelRules = require(Shared.LevelRules)
				local _, _, step = LevelRules.Ore(level.data.Farm)
				local ready = false
				for _, place in {{ ReplicatedStorage, game:GetService("ServerStorage") }} do
					local shelf = place:FindFirstChild("Models3D")
					ready = ready or shelf ~= nil and shelf:FindFirstChild("Muralha" .. fenceLv) ~= nil
				end
				local fenceModel = built:FindFirstChild("Fence")
				local cerca = fenceModel and fenceModel:FindFirstChild("Muralha" .. fenceLv)
				local gate = built:FindFirstChild("Gate")
				local c = {{ level = fenceLv, step = step, ready = ready, present = cerca ~= nil, leaves = 0, old = 0, lights = 0, sky = 0 }}
				if cerca then c.parts, c.solid = modelParts(cerca) end
				-- as folhas que a tela gira (o PortaoMinerio<n>, ou as em blocos): cada peça diz de que folha é; o enfeite que o nível ainda não deu saiu
				for _, d in gate and gate:GetDescendants() or {{}} do
					if d:IsA("BasePart") and string.match(d:GetAttribute("Leaf") or d.Name, "^Folha[ED]") and not d.CanCollide and not d.CanQuery then
						c.leaves += 1
					end
				end
				for _, d in cerca and cerca:GetDescendants() or {{}} do
					if d:IsA("BasePart") and not LevelRules.Keeps(d.Name, step, false) then c.old += 1 end
				end
				c.model = gate ~= nil and gate:FindFirstChild("PortaoMinerio" .. fenceLv) ~= nil
				-- a parede invisível até o alto, em cima dos cinco lados e do portão: ninguém entra por cima
				local people = Config.Plots.Groups.People
				for _, name in {{ "SkyL", "SkyR", "SkyBack", "SkyFrontL", "SkyFrontR", "Sky" }} do
					local piece = if name == "Sky" then gate and gate:FindFirstChild(name) else fenceModel and fenceModel:FindFirstChild(name)
					if piece and piece.CanCollide and piece.Transparency >= 1 and piece.Position.Y + piece.Size.Y / 2 > Config.Plots.Sky - 2
						and game:GetService("PhysicsService"):CollisionGroupsAreCollidable(people, piece.CollisionGroup) then c.sky += 1 end
				end
				c.gateOk = gate ~= nil and gate.Transparency >= 1 and gate.CanCollide and gate.CanQuery
				-- o cercado segura o dono e quem está dentro também; só o vão do portão dá passagem para eles
				local PhysicsService = game:GetService("PhysicsService")
				local owner, leaving = Config.Plots.Groups.Owner .. index, Config.Plots.Groups.Exit .. index
				c.holds, c.opaque = 0, 0
				for _, name in {{ "FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR" }} do
					local piece = fenceModel and fenceModel:FindFirstChild(name)
					if piece and piece.CanCollide and PhysicsService:CollisionGroupsAreCollidable(owner, piece.CollisionGroup) and PhysicsService:CollisionGroupsAreCollidable(leaving, piece.CollisionGroup) then
						c.holds += 1
					end
					if piece and piece.Transparency == 0 then c.opaque += 1 end
				end
				c.passes = gate ~= nil and not PhysicsService:CollisionGroupsAreCollidable(owner, gate.CollisionGroup) and not PhysicsService:CollisionGroupsAreCollidable(leaving, gate.CollisionGroup)
				for _, d in fenceModel and fenceModel:GetDescendants() or {{}} do
					if d:IsA("PointLight") then c.lights += 1 end
				end
				t27.cerca = c
			end
			if models3D and models3D:FindFirstChild("Farm") then
				local list = {{}}
				for k = 1, 3 do
					local machine = built:FindFirstChild("FarmMachine" .. k)
					if machine then
						local m = {{}}
						local clone = machine:FindFirstChild("Model3D")
						local ghost = machine:FindFirstChild("Anchor")
						m.present = clone ~= nil and ghost ~= nil and clone:FindFirstChild("Pivot", true) == nil
						if clone then m.parts, m.solid = modelParts(clone) end
						m.structure, m.decor = structure(machine, {{ Base = true, Body = true }})
						m.spin = machine:GetAttribute("Spin") == Config.PlotLook.Machine.Spin
						m.print = machine:GetAttribute("Print") == Config.PlotLook.Machine.Print
						m.movers = 0
						for label in Config.PlotLook.Machine.Moving do
							local group = clone and clone:FindFirstChild(label)
							local point = machine:GetAttribute("Pivot_" .. label)
							if group and group:IsA("Model") and #group:GetChildren() > 0 and ghost and typeof(point) == "Vector3"
								and (group.WorldPivot.Position - ghost.CFrame:PointToWorldSpace(point)).Magnitude < 1e-3 then
								m.movers += 1
							end
						end
						table.insert(list, m)
					end
				end
				t27.farm = list
			end
			if models3D and (models3D:FindFirstChild("Esteira")
				or game:GetService("ServerStorage"):FindFirstChild("Models3D") and game:GetService("ServerStorage").Models3D:FindFirstChild("Esteira1")) then
				local tread = built:FindFirstChild("Treadmill")
				local esteira = nil -- a do nível (o Stage fica no modelo)
				for _, child in tread and tread:GetChildren() or {{}} do
					if child:GetAttribute("Stage") ~= nil then esteira = child end
				end
				local c = {{ present = esteira ~= nil, name = esteira and esteira.Name }}
				if esteira then c.parts, c.solid = modelParts(esteira) end
				if tread then
					c.structure, c.decor = structure(tread, {{ Belt = true, Console = true, Body = true }})
					c.bodies = 0
					for _, child in tread:GetChildren() do
						if child.Name == "Body" then c.bodies += 1 end
					end
					c.bodiesWant = #Config.PlotLook.Treadmill.Bodies[1]
					c.signPoint = tread:FindFirstChild("Console") ~= nil and tread.Console:FindFirstChild("SignPoint") ~= nil
					-- do lado de fora do muro, de frente para a praça, e o que colide inteiro em cima do palco (o último dos Under.Pads)
					local base = plot.Anchors.CFrame
					local pad = Config.Terrain.Under.Pads[#Config.Terrain.Under.Pads]
					local belt = tread:FindFirstChild("Belt")
					local rel = belt and base:ToObjectSpace(belt.CFrame)
					c.front, c.wall = rel and rel.Position.Z, Config.Map.PlotDepth / 2
					c.faces = belt and (-belt.CFrame.RightVector):Dot((Vector3.new(0, belt.Position.Y, 0) - belt.Position).Unit) -- para o meio da praça
					c.edge = 0
					for _, d in tread:GetChildren() do
						if d:IsA("BasePart") and d.CanCollide then
							local half = d.Size / 2
							for _, x in {{ -half.X, half.X }} do
								for _, z in {{ -half.Z, half.Z }} do
									local corner = base:PointToObjectSpace((d.CFrame * CFrame.new(x, -half.Y, z)).Position)
									c.edge = math.max(c.edge, (Vector3.new(corner.X, 0, corner.Z) - Vector3.new(pad.U, 0, pad.W)).Magnitude)
									c.low = math.min(c.low or corner.Y, corner.Y)
								end
							end
						end
					end
					c.radius, c.up = pad.SizeU / 2, Config.PlotLook.Treadmill.Up
				end
				t27.tread = c
			end
			local machines = game:GetService("ServerStorage"):FindFirstChild("Models3D")
			if machines and machines:FindFirstChild("Maquina1") then
				local mint = built:FindFirstChild("Mint")
				local machine = nil -- a do nível, ou a do visual escolhido (o Stage fica no modelo)
				for _, child in mint and mint:GetChildren() or {{}} do
					if child:GetAttribute("Stage") ~= nil then machine = child end
				end
				local c = {{ present = machine ~= nil, name = machine and machine.Name, old = built:FindFirstChild("FarmMachine1") ~= nil }}
				if machine then
					c.parts, c.solid = modelParts(machine)
					c.structure, c.decor = structure(mint, {{ Body = true }})
					c.bodiesWant = #Config.PlotLook.Mint.Stages[machine:GetAttribute("Stage")].Bodies
					c.anchor = mint:FindFirstChild("Anchor") ~= nil and mint.Anchor.Transparency >= 1
					c.level = mint:GetAttribute("Level") == math.clamp(math.floor(tonumber(level.data.Farm) or 1), 1, Config.Farm.MaxLevel)
				end
				t27.mint = c
			end
			r.t27 = t27
			built:Destroy()
		end
		table.insert(out.plots, r)
	end
end

-- 4e) um "jogador" falso entra, compra a casa e sai (tabela no lugar do Player: o código não pode exigir um Player
-- de verdade para o caminho de dados; o que precisa de Player de verdade, como FireClient, fica de fora por Parent = nil)
local attrs = {{}}
local FAKE = {{ Name = "GameCheck", DisplayName = "GameCheck", UserId = -24242424, Parent = nil, Character = nil }}
function FAKE:GetAttribute(name) return attrs[name] end
function FAKE:SetAttribute(name, value) attrs[name] = value end
function FAKE:FindFirstChild() return nil end
function FAKE:FindFirstChildOfClass() return nil end
function FAKE:IsA() return false end
local profile = {{ Data = defaultData(), CanSave = false, Saving = false, Final = false, SessionMark = os.time() }}
profile.Data.Vault = 37.5
profile.Data.LastSeen = os.time() - 120
local realGet = Registry.Data.Get
Registry.Data.Get = function(player)
	if player == FAKE then
		return profile
	end
	return realGet(player)
end
local f = out.fake
-- função de um sistema (nil se o sistema não ligou: o pcall do try registra o erro)
local function fn(system, name)
	local s = Registry[system]
	return if type(s) == "table" then s[name] else nil
end
local function try(label, fn, ...)
	local ok, result = pcall(fn, ...)
	if not ok then
		f[label] = "ERRO: " .. tostring(result)
		return nil
	end
	return result
end
try("Economy.OnLoaded", fn("Economy", "OnLoaded"), FAKE)
f.offlineVault = profile.Data.Vault
f.weekEarned = profile.Data.Week.Earned -- ranking: o cofre parado conta como ganho da semana (o resto está no ranking_check.py)
f.rankingFolder = ReplicatedStorage:FindFirstChild("Ranking") ~= nil and Registry.Ranking.StoreSuffix == "_check"
try("Tutorial.OnLoaded", fn("Tutorial", "OnLoaded"), FAKE)
f.tutorialAttr = attrs.Tutorial
local index = try("Plots.Assign", fn("Plots", "Assign"), FAKE)
f.index = index or false
local plot = if index then plotModels[index] else nil
if plot then
	local built = plot:FindFirstChild("Built")
	f.built = built ~= nil
	f.owner = plot:GetAttribute("Owner") == FAKE.UserId
	local vault = built and built:FindFirstChild("Vault")
	local prompt = vault and vault:FindFirstChild("Prompt")
	f.collectPrompt = isA(prompt, "ProximityPrompt") and prompt:GetAttribute("For") == "Owner"
	local invasionPrompts = 0
	for _, d in if built then built:GetDescendants() else {{}} do
		if d:IsA("ProximityPrompt") and d:GetAttribute("For") == "Invader" then
			invasionPrompts += 1
		end
	end
	f.invasionPrompts = invasionPrompts
end
local snap = try("Economy.Snapshot", fn("Economy", "Snapshot"), FAKE)
if type(snap) == "table" then
	local missing = {{}}
	for _, key in SNAPSHOT_KEYS do
		if snap[key] == nil then table.insert(missing, key) end
	end
	f.snapshotMissing = missing
	f.snapshotPlot = snap.PlotIndex
end
local cooldowns = try("Shops.Cooldowns", fn("Shops", "Cooldowns"), FAKE)
f.cooldowns = type(cooldowns) == "table" and next(cooldowns) == nil
f.vaultLocked = try("Invasion.VaultLocked", fn("Invasion", "VaultLocked"), FAKE)
f.shieldLeft = try("Invasion.ShieldLeft", fn("Invasion", "ShieldLeft"), FAKE)
f.carrying = try("Carry.IsCarrying", fn("Carry", "IsCarrying"), FAKE)
-- cofre quase cheio: AddVault devolve só o que coube e o cofre para no tamanho (o resto é do Carry, para a carteira)
do
	local Formulas = require(Shared.Formulas)
	local cap = Formulas.VaultCap(profile.Data.House, profile.Data.Farm)
	local saved = profile.Data.Vault
	profile.Data.Vault = cap - 10
	local added = try("Economy.AddVault", fn("Economy", "AddVault"), FAKE, 100)
	f.vaultAdded = added
	f.vaultCapped = profile.Data.Vault == cap
	f.vaultFull = try("Economy.AddVault cheio", fn("Economy", "AddVault"), FAKE, 5)
	profile.Data.Vault = saved
end
task.wait({SETTLE}) -- laços (farm, placa, invasão) rodando com o dono falso
f.signVault = plot and plot:GetAttribute("Vault")
-- "comprou" casa, cercado e pistões: o Rebuild refaz o Built e o laço do Invasion põe a vida no portão novo
profile.Data.House = math.min(2, maxHouse)
profile.Data.Fence = maxFence
profile.Data.Pistons = {{ Ferro = 1, Aco = 1, Blindado = 0 }}
try("Plots.Rebuild", fn("Plots", "Rebuild"), FAKE)
f.rebuilt = plot ~= nil and plot:FindFirstChild("Built") ~= nil
task.wait(Config.Invasion.Tick * 3)
local gate = plot and plot:FindFirstChild("Built") and plot.Built:FindFirstChild("Gate")
f.gateHP = gate and gate:GetAttribute("HP") or false
f.gateMax = gate and gate:GetAttribute("MaxHP") or false
f.gateWant = Config.Fence[maxFence].Gate
f.gateOpen = gate and gate:GetAttribute("Open")
f.security = plot and plot:GetAttribute("Security")
-- 4f) a esteira (parte D, Task 6), no Built refeito pelo Rebuild acima (o Treadmill.OnPlot religou a lona nova): um boneco R15
-- como personagem do dono falso, em pé no meio da lona. Sem física nem controle na sessão: o MoveDirection vem do
-- Treadmill.MoveOf trocado (correndo para o painel, -X da lona) e o passo é o Treadmill.Step do próprio módulo, chamado a cada
-- CheckEvery, com o dt do task.wait, como o laço do Init faz (o dono falso não está em Players: o laço não o vê). Confere a
-- barra de 2 s correndo na esteira 3, o Running do modelo, o aviso da tela dele (OnRun), parado (nada), na lona de outro dono (um segundo dono
-- falso: nada, e nenhuma das lonas rola), o nível novo (o save, a velocidade no personagem pelo Economy.applyMovement, o
-- Event "TreadmillLevel" só para ele, por um gravador no lugar do Registry.Remotes) e os atributos da tela no modelo.
do
	local TM = Registry.Treadmill
	local TC = Config.Treadmill
	local r = {{ exists = type(TM) == "table" and type(TM.Step) == "function" and type(TM.MoveOf) == "function",
		every = TC.CheckEvery, fill = TC.FillPerSecond, tier = 3, rate = TC.Tiers[3].Rate }}
	f.tread = r
	profile.Data.Stats.Delivered = 1 -- já fez a primeira entrega: a velocidade é a da esteira, e não a do começo (o bloco 4g)
	local built = plot and plot:FindFirstChild("Built")
	local tread = built and built:FindFirstChild("Treadmill")
	local belt = tread and tread:FindFirstChild("Belt")
	local console = tread and tread:FindFirstChild("Console")
	local screen = console and console:FindFirstChild("TreadmillScreen")
	local board = tread and tread:FindFirstChild("ScreenBoard")
	r.belt = belt ~= nil and belt:IsA("BasePart") and belt.Anchored
	r.screen = screen ~= nil and screen:IsA("SurfaceGui") and screen.Face == Enum.NormalId.Right and board ~= nil
		and screen.Adornee == board and not board.CanCollide and not board.CanQuery and not board.CanTouch
	local okRig, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not okRig then
		r.err = "boneco: " .. tostring(rig)
	elseif r.exists and r.belt then
		rig.Name = "GameCheck_tread"
		rig.Parent = Workspace
		local root = rig:FindFirstChild("HumanoidRootPart")
		local humanoid = rig:FindFirstChildOfClass("Humanoid")
		root.Anchored = true -- sem física na sessão: fica onde for posto
		local function standOn(part)
			rig:PivotTo(part.CFrame * CFrame.new(0, part.Size.Y / 2 + 3, 0) * CFrame.Angles(0, math.pi / 2, 0))
			local lowest = math.huge
			for _, p in rig:GetChildren() do
				if p:IsA("BasePart") then
					local cf, size = p.CFrame, p.Size
					local half = (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z) / 2
					lowest = math.min(lowest, p.Position.Y - half)
				end
			end
			rig:PivotTo(rig:GetPivot() + Vector3.new(0, part.Position.Y + part.Size.Y / 2 - lowest, 0))
		end
		standOn(belt)
		FAKE.Character = rig
		local axis = belt.CFrame.RightVector
		local move = -axis -- correndo para o painel (o -X da lona)
		local realMove = TM.MoveOf
		TM.MoveOf = function()
			return move
		end
		local realRemotes = Registry.Remotes
		local sent = {{}}
		local okRun, errRun = pcall(function()
			profile.Data.Treadmill = {{ Tier = r.tier, Level = 0, Bar = 0 }}
			-- 2 s correndo: os passos do laço (CheckEvery), cada um com o tempo de verdade
			local steps, seconds = math.round(2 / TC.CheckEvery), 0
			for k = 1, steps do
				local dt = task.wait(TC.CheckEvery)
				seconds += dt
				TM.Step(FAKE, dt)
				if k == 1 then
					r.walk = humanoid.WalkSpeed
				end
			end
			r.steps, r.seconds = steps, seconds
			r.gain = profile.Data.Treadmill.Bar
			r.level = profile.Data.Treadmill.Level
			-- a lona não anda no servidor (quem segura o corredor é a tela dele): o modelo avisa que rola (Running)
			r.runAttr = tread:GetAttribute("Running")
			r.training = TM.Training(FAKE)
			r.beltSpeed = belt.AssemblyLinearVelocity.Magnitude
			r.attrLevel, r.attrTier, r.attrBar = tread:GetAttribute("Level"), tread:GetAttribute("Tier"), tread:GetAttribute("Bar")
			-- parado em cima da lona: nada enche e a lona para
			move = Vector3.zero
			local before = profile.Data.Treadmill.Bar
			TM.Step(FAKE, 1)
			r.stillGain = profile.Data.Treadmill.Bar - before
			r.stillAttr = tread:GetAttribute("Running")
			r.stillTraining = TM.Training(FAKE)
			-- o aviso da tela (Treadmill.OnRun): o MoveDirection parado no servidor e a tela dizendo que corre: enche; avisou que
			-- parou, ou o aviso venceu (RunFresh): não enche mais
			if type(TM.OnRun) == "function" then
				before = profile.Data.Treadmill.Bar
				TM.OnRun(FAKE, true)
				TM.Step(FAKE, 1)
				r.toldGain, r.toldAttr = profile.Data.Treadmill.Bar - before, tread:GetAttribute("Running")
				task.wait(TC.RunFresh + 0.3)
				before = profile.Data.Treadmill.Bar
				TM.Step(FAKE, 1)
				r.staleGain = profile.Data.Treadmill.Bar - before
				TM.OnRun(FAKE, "sim")
				TM.Step(FAKE, 1)
				r.junkGain = profile.Data.Treadmill.Bar - before
				TM.OnPlayerRemoving(FAKE) -- esquece o aviso: daqui em diante vale o MoveOf de mentira
				TM.OnPlot(FAKE)
			end
			-- na lona de outro dono (um segundo dono falso, noutro terreno): correndo, nada enche e nenhuma lona rola
			local attrs2 = {{}}
			local OTHER = {{ Name = "GameCheckTread", DisplayName = "GameCheckTread", UserId = -24242428, Parent = nil, Character = nil }}
			function OTHER:GetAttribute(name) return attrs2[name] end
			function OTHER:SetAttribute(name, value) attrs2[name] = value end
			function OTHER:FindFirstChild() return nil end
			function OTHER:FindFirstChildOfClass() return nil end
			function OTHER:IsA() return false end
			local profile2 = {{ Data = defaultData(), CanSave = false, Saving = false, Final = false, SessionMark = os.time() }}
			local getNow = Registry.Data.Get
			Registry.Data.Get = function(player)
				if player == OTHER then
					return profile2
				end
				return getNow(player)
			end
			local okOther, errOther = pcall(function()
				local index2 = Registry.Plots.Assign(OTHER)
				local plot2 = index2 and plotModels[index2]
				local belt2 = plot2 and plot2:FindFirstChild("Built") and plot2.Built:FindFirstChild("Treadmill")
					and plot2.Built.Treadmill:FindFirstChild("Belt")
				r.otherBelt = belt2 ~= nil
				if belt2 then
					standOn(belt2)
					move = -belt2.CFrame.RightVector
					before = profile.Data.Treadmill.Bar
					-- o aviso de quem é a esteira (TREAD_OTHER): um só, para quem subiu, com o nome do dono
					local told = {{}}
					Registry.Remotes = setmetatable({{ NotifyPlayer = function(to, key, args, kind)
						table.insert(told, {{ to = to, key = key, args = args, kind = kind }})
					end }}, {{ __index = realRemotes }})
					TM.Step(FAKE, 1)
					TM.Step(FAKE, 1)
					TM.Step(OTHER, 1)
					Registry.Remotes = realRemotes
					r.guest = #told == 1 and told[1].to == FAKE and told[1].key == "TREAD_OTHER" and told[1].args.name == OTHER.DisplayName
					r.guests, r.otherTraining = #told, TM.Training(FAKE) or TM.Training(OTHER)
					r.otherGain = profile.Data.Treadmill.Bar - before
					r.otherSave = profile2.Data.Treadmill.Bar
					r.otherBelts = tread:GetAttribute("Running") == true or belt2.Parent:GetAttribute("Running") == true
				end
			end)
			r.otherErr = if okOther then false else tostring(errOther)
			for _, name in SYSTEMS do
				local system = Registry[name]
				if system and type(system.OnPlayerRemoving) == "function" then
					pcall(system.OnPlayerRemoving, OTHER)
				end
			end
			pcall(Registry.Plots.Release, OTHER)
			Registry.Data.Get = getNow
			-- nível novo: de volta na própria lona, correndo, com a barra a 0,1 do nível 1
			standOn(belt)
			move = -axis
			Registry.Remotes = setmetatable({{ Event = {{
				FireClient = function(_, to, kind, data)
					table.insert(sent, {{ to = to, kind = kind, data = data }})
				end,
			}} }}, {{ __index = realRemotes }})
			profile.Data.Treadmill = {{ Tier = 1, Level = 0, Bar = require(Shared.TreadmillRules).Need(0) - 0.1 }}
			TM.Step(FAKE, TC.CheckEvery)
			r.upStage = (function()
				-- a esteira nova: do último nível da 1 para o primeiro da 2, o modelo troca sozinho
				local from = TC.Stages[2].Level - 1
				profile.Data.Treadmill = {{ Tier = 1, Level = from, Bar = require(Shared.TreadmillRules).Need(from) - 0.1 }}
				local keep = sent
				sent = {{}}
				TM.Step(FAKE, TC.CheckEvery)
				local told, stage = sent[#sent], nil
				for _, child in tread:GetChildren() do
					if child:GetAttribute("Stage") ~= nil then stage = child:GetAttribute("Stage") end
				end
				local out = {{ level = profile.Data.Treadmill.Level, want = from + 1, model = stage, told = told and told.data and told.data.stage }}
				sent = keep
				return out
			end)()
			sent = {{}}
			profile.Data.Treadmill = {{ Tier = 1, Level = 0, Bar = require(Shared.TreadmillRules).Need(0) - 0.1 }}
			TM.Step(FAKE, TC.CheckEvery)
			Registry.Remotes = realRemotes
			r.upLevel = profile.Data.Treadmill.Level
			r.upBar = profile.Data.Treadmill.Bar
			r.upBase = rig:GetAttribute("BaseWalkSpeed")
			r.upWalk = humanoid.WalkSpeed
			r.upAttr = tread:GetAttribute("Level")
			r.events = 0
			for _, m in sent do
				if m.kind == "TreadmillLevel" then
					r.events += 1
					r.eventTo = m.to == FAKE
					r.eventLevel = type(m.data) == "table" and m.data.level
					r.eventSpeed = type(m.data) == "table" and m.data.speed
				end
			end
		end)
		Registry.Remotes = realRemotes
		TM.MoveOf = realMove
		r.err = if okRun then false else tostring(errRun)
		FAKE.Character = nil
		rig:Destroy()
		profile.Data.Treadmill = {{ Tier = 1, Level = 0, Bar = 0 }}
	end
end
-- 4g) o começo de quem é novo (Newcomer, Config.Start): o mesmo dono falso, com o save de quem nunca entregou nada e um boneco R15 posto à mão
-- em cada lugar (sem física na sessão). Os passos são os do laço: Newcomer.Step a cada Check. Confere o turbo, as notas pagas uma vez só, o
-- pulo de um lugar a outro, o tonto, para que lado ele nasce e a volta à velocidade de sempre na primeira entrega.
do
	local NC, S = Registry.Newcomer, require(Shared.StartRules)
	local RouteRules = require(Shared.RouteRules)
	local C = Config.Start
	local r = {{ exists = type(NC) == "table" and type(NC.Step) == "function", speed = C.Speed, total = C.Notes * C.Value }}
	f.start = r
	local anchors = plot and plot:FindFirstChild("Anchors")
	local spawn = anchors and anchors:FindFirstChild("Spawn")
	local shop = require(Shared.HeistBook).Find(Config.Tutorial.TargetShop)
	local okRig, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not okRig then
		r.err = "boneco: " .. tostring(rig)
	elseif r.exists and spawn and shop then
		rig.Name, rig.Parent = "GameCheck_start", Workspace
		local root, humanoid = rig:FindFirstChild("HumanoidRootPart"), rig:FindFirstChildOfClass("Humanoid")
		root.Anchored = true
		FAKE.Character = rig
		local D = profile.Data
		local kept = {{ D.Tutorial, D.Stats.Delivered, D.Wallet, D.Trail, D.Farm, D.MintLook, D.House, D.Fence, D.Treadmill }}
		D.Treadmill = if type(D.Treadmill) == "table" then table.clone(D.Treadmill) else D.Treadmill
		local realRemotes = Registry.Remotes
		local notes = {{}}
		Registry.Remotes = setmetatable({{ NotifyPlayer = function(_, key) table.insert(notes, key) end }}, {{ __index = realRemotes }})
		local realDelay = C.EndDelay
		local okRun, errRun = pcall(function()
			D.Tutorial, D.Stats.Delivered, D.Wallet, D.Trail = 1, 0, 0, 0
			local home = spawn.WorldPosition
			local from, goal = (S.Born()), {{ X = home.X, Z = home.Z }}
			local path = RouteRules.Path(from, goal, RouteRules.AllDoors())
			local trail = S.Trail(from, goal)
			local function at(x, z)
				rig:PivotTo(CFrame.new(x, home.Y + 3, z))
				NC.Step(FAKE)
			end
			-- o primeiro boneco da visita nasce na loja, na frente do caixa; em casa (o segundo), virado para a rua. O turbo só liga no roubo, e a tela fica sabendo
			r.born = NC.Birth(FAKE)
			local seat = Vector3.new(root.Position.X, 0, root.Position.Z)
			r.bornAt = {{ (seat - Vector3.new(from.X, 0, from.Z)).Magnitude, root.CFrame.LookVector:Dot((Vector3.new(shop.At.X, 0, shop.At.Z) - seat).Unit) }}
			r.bornAgain = NC.Birth(FAKE)
			local out = (spawn.WorldCFrame * CFrame.Angles(0, math.pi, 0)).LookVector
			r.homed = Registry.Plots.TeleportHome(FAKE)
			r.faces = root.CFrame.LookVector:Dot(out)
			r.away = root.CFrame.LookVector:Dot((Vector3.new(0, root.Position.Y, 0) - root.Position).Unit) -- para o meio da praça
			NC.Step(FAKE)
			r.trail = attrs.Trail
			Registry.Economy.RefreshSpeed(FAKE)
			r.calm = attrs.Turbo == nil and humanoid.WalkSpeed
			-- antes do roubo não há nota nenhuma; depois dele (passo 3), levado da loja direto para casa, só vale o que está ali
			at(trail[2].X, trail[2].Z)
			r.early = D.Wallet
			D.Tutorial = 3
			local last = trail[#trail]
			at(last.X, last.Z)
			r.turbo, r.walk, r.base = attrs.Turbo, humanoid.WalkSpeed, rig:GetAttribute("BaseWalkSpeed")
			r.jumped, r.jumpPaid = C.Notes - S.Left(D.Trail), D.Wallet
			r.shown = attrs.Trail == D.Trail
			-- tonto: não pega nada
			D.Trail, D.Wallet = 0, 0
			rig:SetAttribute("Knocked", true)
			at(trail[3].X, trail[3].Z)
			r.knocked = D.Wallet
			rig:SetAttribute("Knocked", false)
			-- corre o caminho inteiro, com a conferência a cada Check: pega todas e recebe por cada uma, uma vez só
			at(from.X, from.Z)
			local length = RouteRules.Length(path)
			for d = 0, length, C.Speed * C.Check do
				at(RouteRules.At(path, d))
			end
			r.left, r.paid, r.told = S.Left(D.Trail), D.Wallet, attrs.Trail == S.Full()
			for d = length, 0, -C.Speed * C.Check do
				at(RouteRules.At(path, d))
			end
			r.again = D.Wallet
			-- com o malote o turbo continua até a entrega
			NC.Step(FAKE)
			r.carryTurbo = attrs.Turbo
			rig:SetAttribute("Carrying", 60)
			Registry.Economy.RefreshSpeed(FAKE)
			r.carryWalk = humanoid.WalkSpeed
			rig:SetAttribute("Carrying", 0)
			-- a primeira entrega: a velocidade volta na hora à da esteira, o aviso vem depois, e ele nasce virado para a casa
			-- (e a base sobe um nível de presente, uma vez só, sem mexer na carteira)
			D.Farm = 1
			local purse = D.Wallet
			r.gift = {{ NC.Gift(FAKE) or 0, D.Farm, NC.Gift(FAKE) or 0, D.Wallet - purse }}
			D.Tutorial, D.Stats.Delivered, D.Trail = 4, 1, 0
			C.EndDelay = 0.2
			NC.Step(FAKE)
			r.endTurbo, r.endWalk, r.endBase = attrs.Turbo == nil, humanoid.WalkSpeed, rig:GetAttribute("BaseWalkSpeed")
			at(trail[5].X, trail[5].Z)
			r.endPaid = D.Wallet
			Registry.Plots.TeleportHome(FAKE)
			r.endFaces = root.CFrame.LookVector:Dot(out)
			task.wait(0.5)
			r.quiet = #notes -- o dono falso não está em jogo (sem Parent): o aviso não sai para quem já foi embora
		end)
		C.EndDelay = realDelay
		Registry.Remotes = realRemotes
		D.Tutorial, D.Stats.Delivered, D.Wallet, D.Trail, D.Farm, D.MintLook, D.House, D.Fence, D.Treadmill = table.unpack(kept, 1, 9)
		r.err = if okRun then false else tostring(errRun)
		FAKE.Character = nil
		rig:Destroy()
	end
end
-- saída (o Main chama o OnPlayerRemoving de cada sistema, salva e solta o terreno)
for _, name in SYSTEMS do
	local system = Registry[name]
	if system and type(system.OnPlayerRemoving) == "function" then
		try(name .. ".OnPlayerRemoving", system.OnPlayerRemoving, FAKE)
	end
end
try("Plots.Release", fn("Plots", "Release"), FAKE)
f.released = plot ~= nil and plot:FindFirstChild("Built") == nil and plot:GetAttribute("Owner") == nil
Registry.Data.Get = realGet
task.wait(0.5)

-- 5) jogo sem jogadores: segurança nocauteado e de pé de novo, alarme da loja, lasers
local play = out.play
do
	local guardsFolder = Workspace:FindFirstChild("Guards")
	local target
	for _, m in if guardsFolder then guardsFolder:GetChildren() else {{}} do
		if m:IsA("Model") and m:GetAttribute("IsGuard") == true and m:GetAttribute("Knocked") == false then
			target = m
			break
		end
	end
	play.guard = target ~= nil
	if target then
		local root = target:FindFirstChild("HumanoidRootPart")
		local maxHealth = target:GetAttribute("MaxHealth") or target:GetAttribute("Health")
		local downTime = Config.GuardAI.DownTime
		Config.GuardAI.DownTime = 1.5 -- só nesta sessão: não espera os 20 s
		local hit = try("Combat.DamageGuard", fn("Combat", "DamageGuard"), target, 1e6, nil)
		play.hit = hit
		play.knocked = target:GetAttribute("Knocked") == true and target:GetAttribute("Health") == 0
		play.anchored = root ~= nil and root.Anchored
		local t1 = os.clock()
		while target:GetAttribute("Knocked") == true and os.clock() - t1 < 6 do
			task.wait(0.1)
		end
		play.upAfter = os.clock() - t1
		play.recovered = target:GetAttribute("Knocked") == false and target:GetAttribute("Health") == maxHealth
		play.unanchored = root ~= nil and not root.Anchored
		Config.GuardAI.DownTime = downTime
	end
	local shopsReg = Registry.Shops
	local shopId = Config.Tutorial.TargetShop
	if shopsReg then
		try("Shops.StartAlarm", shopsReg.StartAlarm, shopId)
		play.alarmOn = shopsReg.AlarmOn(shopId) == true
		local shop = byId[shopId]
		local alarmPart = shop and shop:FindFirstChild("Alarm")
		local light = alarmPart and alarmPart:FindFirstChildWhichIsA("Light")
		play.alarmLight = light ~= nil and light.Enabled
	end
	local jewel
	for id, shop in byId do
		if shop:FindFirstChild("Lasers") then
			jewel = shop
		end
	end
	play.lasers = jewel ~= nil
	-- câmeras apontadas para o caixa (Guards.Init) com a lente na frente delas
	local lenses, lensOk = 0, 0
	for _, shop in byId do
		local cams = shop:FindFirstChild("Cameras")
		for _, cam in if cams then cams:GetChildren() else {{}} do
			local n = cam:IsA("BasePart") and cam:GetAttribute("Camera")
			local lens = n and shop:FindFirstChild("Lens" .. tostring(n))
			if lens and lens:IsA("BasePart") then
				lenses += 1
				local want = (cam.CFrame * CFrame.new(0, 0, -(cam.Size.Z + lens.Size.Y) / 2)).Position
				if (lens.Position - want).Magnitude < 0.05 and not lens.CanQuery then
					lensOk += 1
				end
			end
		end
	end
	play.lenses, play.lensOk = lenses, lensOk
	-- estoque das lojas (parte D, Task 1)
	local stockReg = Registry.ShopStock
	local st = {{}}
	play.stock = st
	if stockReg then
		local per = Config.ShopStock.PerRound
		local index, endsAt = stockReg.Round()
		local t0 = Workspace:GetServerTimeNow()
		st.round = index == math.floor(t0 / Config.ShopStock.Round) and endsAt == (index + 1) * Config.ShopStock.Round
		st.endsAttr = shopsFolder ~= nil and shopsFolder:GetAttribute("RoundEndsAt") == endsAt
		st.enabled, st.full, st.open = 0, 0, 0
		local target
		for id, def in Config.Shops do
			local shop = byId[id]
			if def.Enabled and shop then
				st.enabled += 1
				local register = shop:FindFirstChild("Register")
				if shop:GetAttribute("Stock") == per then
					st.full += 1
				end
				if shop:GetAttribute("Closed") == false and register and register:GetAttribute("Closed") == false then
					st.open += 1
				end
				if id ~= Config.Tutorial.TargetShop and not target then
					target = id
				end
			end
		end
		local shop = target and byId[target]
		local sign = shop and shop:FindFirstChild("FechadoSign")
		local gui = sign and sign:FindFirstChildWhichIsA("SurfaceGui")
		local light = sign and sign:FindFirstChildWhichIsA("Light")
		st.shop, st.sign = target or false, sign ~= nil and gui ~= nil and light ~= nil
		if shop and st.sign then
			if endsAt - Workspace:GetServerTimeNow() < 2 then
				task.wait(endsAt - Workspace:GetServerTimeNow() + 0.3) -- a rodada não vira no meio das conferências
			end
			local before = stockReg.Round()
			st.signOff = sign.Transparency == 1 and not gui.Enabled and not light.Enabled
			st.taken = 0
			for _ = 1, per do
				if try("ShopStock.Take", stockReg.Take, FAKE, target) == true then
					st.taken += 1
				end
			end
			st.extra = try("ShopStock.Take a mais", stockReg.Take, FAKE, target)
			st.canRob = try("ShopStock.CanRob", stockReg.CanRob, FAKE, target)
			local register = shop:FindFirstChild("Register")
			st.closed = shop:GetAttribute("Stock") == 0 and shop:GetAttribute("Closed") == true and register ~= nil
				and register:GetAttribute("Closed") == true
			st.signOn = sign.Transparency == 0 and gui.Enabled and light.Enabled
			try("ShopStock.Refund", stockReg.Refund, FAKE, target)
			st.reopened = shop:GetAttribute("Stock") == 1 and shop:GetAttribute("Closed") == false and register ~= nil
				and register:GetAttribute("Closed") == false and sign.Transparency == 1 and not gui.Enabled and not light.Enabled
			st.sameRound = stockReg.Round() == before
		end
	end
	-- nocaute no ar e no chão: boneco R15 num chão bem alto (longe do mapa)
	local Players = game:GetService("Players")
	local floorTop = 820
	local floor = Instance.new("Part")
	floor.Name = "GameCheckFloor"
	floor.Anchored = true
	floor.Size = Vector3.new(60, 2, 60)
	floor.CFrame = CFrame.new(0, floorTop - 1, 0)
	floor.Parent = Workspace
	local function feetOf(model)
		local lowest = math.huge
		for _, p in model:GetChildren() do
			if p:IsA("BasePart") then
				local cf, size = p.CFrame, p.Size
				local half = (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z) / 2
				lowest = math.min(lowest, p.Position.Y - half)
			end
		end
		return lowest
	end
	local function knockCase(label, lift)
		local okRig, rig = pcall(function()
			return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
		end)
		if not okRig then
			play[label] = {{ err = "boneco: " .. tostring(rig) }}
			return
		end
		rig.Name = "GameCheck_" .. label
		rig.Parent = Workspace
		local root = rig:FindFirstChild("HumanoidRootPart")
		root.Anchored = true -- sem física na sessão: fica onde for posto
		rig:PivotTo(rig:GetPivot() + Vector3.new(0, floorTop - feetOf(rig) + lift, 0))
		root.Anchored = false
		rig:SetAttribute("MaxStamina", 100)
		rig:SetAttribute("Stamina", 100)
		rig:SetAttribute("Knocked", false)
		local who = {{ Name = "GameCheckKnock", DisplayName = "GameCheckKnock", UserId = -24242425, Parent = nil, Character = rig }}
		local before = feetOf(rig) - floorTop
		local okKnock, errKnock = pcall(Registry.Combat.Knock, who)
		local r = {{ before = before, after = feetOf(rig) - floorTop, knocked = rig:GetAttribute("Knocked") == true, anchored = root.Anchored }}
		if not okKnock then
			r.err = tostring(errKnock)
		end
		play[label] = r
		return rig, root, r
	end
	local rigAir, rootAir, rAir = knockCase("knockAir", 9)
	local rigGround = knockCase("knockGround", 0)
	if rigAir then
		task.wait(Config.Combat.KnockTime + 0.4)
		rAir.upLater = rigAir:GetAttribute("Knocked") == false and not rootAir.Anchored
		rigAir:Destroy()
	end
	if rigGround then
		rigGround:Destroy()
	end
	-- trampolim: Trampolines.Launch num boneco R15 em cima de uma peça Bounce (falsa, no chão alto): a velocidade para cima
	-- é raiz(2 g h), o segundo pulo no mesmo instante é recusado (intervalo), com malote só o pulinho, e longe da peça não
	-- lança. O que sai para as telas (revisão final, I2): no primeiro pulo e no recusado, o Registry.Remotes é trocado por um
	-- gravador: o Event "Launch" (confiável) só para quem pulou, com a velocidade que a tela lê (Formulas.LaunchSpeed), o
	-- Effect "Bounce" para todos e o "Flip" só para quem pulou; o recusado não manda nada.
	do
		local okRig, rig = pcall(function()
			return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
		end)
		local T = Registry.Trampolines
		if not okRig or not T then
			play.launch = {{ err = if okRig then "Registry.Trampolines não existe" else "boneco: " .. tostring(rig) }}
		else
			local pad = Instance.new("Part")
			pad.Name = "GameCheckPad"
			pad.Shape = Enum.PartType.Cylinder
			pad.Size = Vector3.new(0.8, 8.4, 8.4)
			pad.CFrame = CFrame.new(0, floorTop + 2.7, 0) * CFrame.Angles(0, 0, math.rad(90))
			pad.Anchored = true
			pad.CanCollide = false
			pad.CanQuery = false
			pad:SetAttribute("Trampoline", true)
			pad.Parent = Workspace
			rig.Name = "GameCheck_launch"
			rig.Parent = Workspace
			local root = rig:FindFirstChild("HumanoidRootPart")
			root.Anchored = true
			rig:PivotTo(CFrame.new(0, floorTop + 5.7, 0))
			root.Anchored = false
			local who = {{ Name = "GameCheckLaunch", DisplayName = "GameCheckLaunch", UserId = -24242426, Parent = nil, Character = rig }}
			local r = {{ gravity = Workspace.Gravity, height = Config.Trampoline.Height, carryHeight = Config.Trampoline.CarryHeight,
				cooldown = Config.Trampoline.Cooldown }}
			local function launch()
				root.AssemblyLinearVelocity = Vector3.zero
				local speed, why = T.Launch(who, pad)
				return speed, why, root.AssemblyLinearVelocity.Y
			end
			local realRemotes = Registry.Remotes
			local sent = {{}}
			local function recorder(name)
				return {{
					FireClient = function(_, to, kind, a, b)
						table.insert(sent, {{ remote = name, to = to, kind = kind, a = a, b = b }})
					end,
					FireAllClients = function(_, kind, a, b)
						table.insert(sent, {{ remote = name, to = "all", kind = kind, a = a, b = b }})
					end,
				}}
			end
			Registry.Remotes = {{ Event = recorder("Event"), Effect = recorder("Effect") }}
			local okSend, errSend = pcall(function()
				r.speed1, r.why1, r.vy1 = launch()
				r.sentFirst = #sent
				r.speed2, r.why2 = T.Launch(who, pad)
			end)
			Registry.Remotes = realRemotes
			r.sendErr = if okSend then false else tostring(errSend)
			r.sentRefused = #sent - (r.sentFirst or 0)
			r.launches, r.bounceAll, r.flipTo = 0, false, false
			for _, m in sent do
				if m.remote == "Event" and m.kind == "Launch" then
					r.launches += 1
					r.launchTo = m.to == who
					r.launchSpeed = if type(m.a) == "table" then m.a.speed else nil
					r.launchRead = require(Shared.Formulas).LaunchSpeed(m.a, Workspace.Gravity)
				elseif m.remote == "Effect" and m.kind == "Bounce" then
					r.bounceAll = m.to == "all" and m.a == pad
				elseif m.remote == "Effect" and m.kind == "Flip" then
					r.flipTo = m.to == who
				end
			end
			task.wait(Config.Trampoline.Cooldown + 0.1)
			r.speed3, r.why3, r.vy3 = launch()
			task.wait(Config.Trampoline.Cooldown + 0.1)
			local realCarry = Registry.Carry.IsCarrying
			Registry.Carry.IsCarrying = function()
				return true
			end
			r.speedCarry, r.whyCarry, r.vyCarry = launch()
			Registry.Carry.IsCarrying = realCarry
			task.wait(Config.Trampoline.Cooldown + 0.1)
			root.Anchored = true
			rig:PivotTo(CFrame.new(40, floorTop + 5.7, 0))
			root.Anchored = false
			r.speedFar, r.whyFar = T.Launch(who, pad)
			root.Anchored = true
			rig:PivotTo(CFrame.new(0, floorTop - 3, 0))
			root.Anchored = false
			r.speedBelow, r.whyBelow = T.Launch(who, pad)
			r.speedNoPad, r.whyNoPad = T.Launch(who, floor)
			play.launch = r
			rig:Destroy()
			pad:Destroy()
		end
	end
	floor:Destroy()
	if jewel then
		local strip = jewel.Lasers:FindFirstChildWhichIsA("BasePart")
		local seen = {{}}
		local t2 = os.clock()
		while os.clock() - t2 < Config.Lasers.Period * 2 + 0.6 do
			if strip then
				seen[tostring(strip:GetAttribute("On"))] = true
			end
			task.wait(0.1)
		end
		play.laserToggles = seen["true"] == true and seen["false"] == true
	end
end

-- 5b) botão de opinião: o sistema ligou e recusa o que é inválido (antes de tocar no DataStore: nada é gravado)
do
	local fb = Registry.Feedback
	local who = {{ UserId = -24242427, Name = "GameCheckFeedback" }}
	local r = {{ exists = fb ~= nil and type(fb.Submit) == "function" }}
	if r.exists then
		local ok0, a0, why0 = pcall(fb.Submit, who, 0, "x")
		local ok6, a6, why6 = pcall(fb.Submit, who, 6, "x")
		local okT, aT, whyT = pcall(fb.Submit, who, 3, string.rep("a", 301))
		r.stars0, r.why0 = ok0 and a0 == false, why0
		r.stars6, r.why6 = ok6 and a6 == false, why6
		r.text301, r.whyT = okT and aT == false, whyT
	end
	play.feedback = r
end

-- 5b2) Chased com um dono só (parte C, Task 2): o Chase liga o atributo pela união das fontes e desliga quando nenhuma persegue
-- (sem esperar entre os passos: o aiStep do Guards não se mete). Jogador falso: tabela com SetAttribute.
do
	local ch = Registry.Chase
	local r = {{ exists = ch ~= nil and type(ch.Report) == "function" }}
	if r.exists then
		local attrs = {{}}
		local who = {{ Name = "GameCheckChase", SetAttribute = function(_, k, v) attrs[k] = v end }}
		ch.Report("guards", {{ [who] = true }})
		r.on = attrs.Chased
		ch.Report("police", {{ [who] = true }})
		ch.Report("guards", {{}})
		r.stays = attrs.Chased
		ch.Report("police", {{}})
		r.off = attrs.Chased
		ch.OnPlayerRemoving(who)
	end
	play.chase = r
end

{POLICE_BLOCK}
{RECOVER_BLOCK}
-- 5c) portas das lojas (Task 19): ShopDoors (abre, fecha, colide, gira inteira, fecha sozinha, tutorial, PushFor) e o
-- segurança que empurra a porta fechada
do
	local D = Registry.ShopDoors
	local r = {{ exists = type(D) == "table" and type(D.Toggle) == "function" }}
	play.doors = r
	local function doorOf(id)
		local shop = byId[id]
		return shop and shop:FindFirstChild("FrontDoor")
	end
	local shopCount, found, prompts = 0, 0, 0
	for id in byId do
		shopCount += 1
		local door = doorOf(id)
		local center = door and door:FindFirstChild("Center")
		local prompt = center and center:FindFirstChild("DoorPrompt")
		if door then found += 1 end
		if prompt and prompt:IsA("ProximityPrompt") and prompt.MaxActivationDistance == 8 and prompt.HoldDuration == 0
			and prompt:GetAttribute("ActionKey") == "PROMPT_DOOR_OPEN" then
			prompts += 1
		end
	end
	r.shops, r.found, r.prompts = shopCount, found, prompts
	if r.exists and found > 0 then
		local function panels(door)
			local list = {{}}
			for _, leaf in {{ door.Leaf1, door.Leaf2 }} do
				table.insert(list, leaf.Panel)
			end
			return list
		end
		-- raios de fora para dentro no vão (4 pontos ao longo da porta, na altura do peito): quantos batem num Panel
		local function rays(door, respect)
			local center = door.Center
			local look = center.CFrame.LookVector
			local right = center.CFrame.RightVector
			local params = RaycastParams.new()
			params.FilterType = Enum.RaycastFilterType.Include
			params.FilterDescendantsInstances = {{ door }}
			params.RespectCanCollide = respect
			local hits = 0
			for _, du in {{ -5, -1.5, 1.5, 5 }} do
				local from = center.Position + right * du + look * 3
				local hit = Workspace:Raycast(from, -look * 6, params)
				if hit and hit.Instance.Name == "Panel" then
					hits += 1
				end
			end
			return hits
		end
		local function solid(door)
			local n = 0
			for _, p in panels(door) do
				if p.CanCollide then n += 1 end
			end
			return n
		end
		-- cada peça da folha (com o modelo 3D do Swaps) no frame da Hinge: tem de ficar igual depois de girar
		local function rel(leaf)
			local out2 = {{}}
			for _, d in leaf:GetDescendants() do
				if d:IsA("BasePart") then
					out2[d] = leaf.Hinge.CFrame:ToObjectSpace(d.CFrame)
				end
			end
			return out2
		end
		local function drift(before, leaf)
			local worst = 0
			for part, cf in before do
				local now = leaf.Hinge.CFrame:ToObjectSpace(part.CFrame)
				worst = math.max(worst, (now.Position - cf.Position).Magnitude, (now.LookVector - cf.LookVector).Magnitude)
			end
			return worst
		end
		-- a ponta da folha (a ponta do Panel mais longe da dobradiça), a partir da dobradiça
		local function tipOf(leaf)
			local p, h = leaf.Panel, leaf.Hinge.Position
			local a, b = p.CFrame * Vector3.new(p.Size.X / 2, 0, 0), p.CFrame * Vector3.new(-p.Size.X / 2, 0, 0)
			return if (a - h).Magnitude > (b - h).Magnitude then a - h else b - h
		end
		-- quanto a ponta da folha andou para dentro (+) ou para fora (-) da loja, e o giro em graus
		local function swingOf(door, leaf, closedTip)
			local look = door.Center.CFrame.LookVector
			local tip = tipOf(leaf)
			local a, b = Vector3.new(closedTip.X, 0, closedTip.Z).Unit, Vector3.new(tip.X, 0, tip.Z).Unit
			return -tip:Dot(look), math.deg(math.acos(math.clamp(a:Dot(b), -1, 1)))
		end
		local swing = Config.ShopDoors.Swing + 0.25
		local id = if doorOf("Posto") then "Posto" else nil
		for k in byId do
			if not id and doorOf(k) then
				id = k
			end
		end
		local door = doorOf(id)
		r.id = id
		local center = door.Center
		local look = center.CFrame.LookVector
		local outside, inside = center.Position + look * 5, center.Position - look * 5
		local tips = {{ tipOf(door.Leaf1), tipOf(door.Leaf2) }}
		local closedCF = {{ door.Leaf1.Panel.CFrame, door.Leaf2.Panel.CFrame }}
		r.swapped = (door.Leaf1:FindFirstChild("Model3D") ~= nil and 1 or 0) + (door.Leaf2:FindFirstChild("Model3D") ~= nil and 1 or 0)
		r.closed = {{ open = D.IsOpen(id), hits = rays(door, true), solid = solid(door), key = center.DoorPrompt:GetAttribute("ActionKey") }}
		local before = {{ rel(door.Leaf1), rel(door.Leaf2) }}
		local t1 = os.clock()
		try("ShopDoors.Toggle de fora", D.Toggle, id, outside)
		r.openNow = D.IsOpen(id)
		task.wait(swing)
		local in1, deg1 = swingOf(door, door.Leaf1, tips[1])
		local in2, deg2 = swingOf(door, door.Leaf2, tips[2])
		r.inward = {{ open = D.IsOpen(id), hits = rays(door, true), hitsAny = rays(door, false), solid = solid(door),
			key = center.DoorPrompt:GetAttribute("ActionKey"), tip = {{ in1, in2 }}, deg = {{ deg1, deg2 }}, seconds = os.clock() - t1 }}
		r.rigid = math.max(drift(before[1], door.Leaf1), drift(before[2], door.Leaf2))
		r.parts = 0
		for _ in before[1] do r.parts += 1 end
		try("ShopDoors.Toggle fecha", D.Toggle, id, outside)
		task.wait(swing)
		r.closedAgain = {{ open = D.IsOpen(id), hits = rays(door, true), solid = solid(door), key = center.DoorPrompt:GetAttribute("ActionKey"),
			back = math.max((door.Leaf1.Panel.Position - closedCF[1].Position).Magnitude, (door.Leaf2.Panel.Position - closedCF[2].Position).Magnitude) }}
		try("ShopDoors.Toggle de dentro", D.Toggle, id, inside)
		task.wait(swing)
		local out1 = swingOf(door, door.Leaf1, tips[1])
		local out2 = swingOf(door, door.Leaf2, tips[2])
		r.outward = {{ open = D.IsOpen(id), tip = {{ out1, out2 }}, hitsAny = rays(door, false) }}
		D.Toggle(id)
		task.wait(swing)
		-- fecha sozinha: AutoClose encurtado só nesta sessão (não há jogadores perto)
		local autoClose = Config.ShopDoors.AutoClose
		Config.ShopDoors.AutoClose = 1
		D.Toggle(id, outside)
		local t2 = os.clock()
		while D.IsOpen(id) and os.clock() - t2 < 5 do
			task.wait(0.1)
		end
		local closedAfter = os.clock() - t2
		Config.ShopDoors.AutoClose = autoClose
		task.wait(swing)
		r.auto = {{ closed = not D.IsOpen(id), seconds = closedAfter, solid = solid(door) }}
		-- Step com gente falsa: um jogador a até AutoCloseRadius segura aberta; sem ninguém, fecha depois de AutoClose
		D.Toggle(id, outside)
		local t3 = os.clock()
		local near = {{ {{ position = center.Position + look * (Config.ShopDoors.AutoCloseRadius - 1), tutorial = 6 }} }}
		try("ShopDoors.Step perto", D.Step, t3 + autoClose + 5, near)
		r.heldOpen = D.IsOpen(id)
		try("ShopDoors.Step longe", D.Step, t3 + 2 * autoClose + 10, {{ {{ position = center.Position + look * 40, tutorial = 6 }} }})
		r.closedLater = not D.IsOpen(id)
		task.wait(swing)
		-- tutorial: quem ainda está nos passos 1 a 3 abre a porta da Pastelaria chegando perto; quem terminou, não
		local tid = Config.Tutorial.TargetShop
		local tdoor = doorOf(tid)
		if tdoor then
			local tlook = tdoor.Center.CFrame.LookVector
			local spot = tdoor.Center.Position + tlook * (Config.ShopDoors.TutorialReach - 1) -- de longe: quem está começando chega correndo
			try("ShopDoors.Step tutorial pronto", D.Step, os.clock(), {{ {{ position = spot, tutorial = 6 }} }})
			r.tutorialDone = D.IsOpen(tid)
			try("ShopDoors.Step tutorial", D.Step, os.clock(), {{ {{ position = spot, tutorial = 1 }} }})
			r.tutorialOpen = D.IsOpen(tid)
			task.wait(swing)
			r.tutorialInward = -tipOf(tdoor.Leaf1):Dot(tlook)
			if D.IsOpen(tid) then
				D.Toggle(tid)
				task.wait(swing)
			end
		end
		-- PushFor: fechada abre e devolve PushDelay; aberta devolve 0
		local p1 = try("ShopDoors.PushFor", D.PushFor, id)
		local p2 = try("ShopDoors.PushFor aberta", D.PushFor, id)
		r.push = {{ first = p1, second = p2, open = D.IsOpen(id), want = Config.ShopDoors.PushDelay }}
		D.Toggle(id)
		task.wait(swing)
		-- um segurança perseguindo empurra a porta fechada: o do Quiosque (bate), por dentro perto da porta, e o alvo (boneco
		-- R15 de um jogador falso, que bateu nele) do lado de fora
		local gid = "Quiosque"
		local gdoor = doorOf(gid)
		local guard
		for _, m in (Workspace:FindFirstChild("Guards") or Instance.new("Folder")):GetChildren() do
			if m:GetAttribute("ShopId") == gid and m:GetAttribute("Extra") == false and m:GetAttribute("Knocked") == false then
				guard = m
			end
		end
		r.guard = {{ found = guard ~= nil and gdoor ~= nil }}
		if guard and gdoor and Registry.Guards then
			local g = r.guard
			local okRig, rig = pcall(function()
				return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
			end)
			if not okRig then
				g.err = "boneco: " .. tostring(rig)
			else
				local root = guard:FindFirstChild("HumanoidRootPart")
				local hum = guard:FindFirstChildOfClass("Humanoid")
				local saved = guard:GetPivot()
				local gc, glook = gdoor.Center.Position, gdoor.Center.CFrame.LookVector
				local y = root.Position.Y
				guard:PivotTo(CFrame.lookAt(Vector3.new(gc.X, y, gc.Z) - glook * 4, Vector3.new(gc.X, y, gc.Z)))
				rig.Name = "GameCheck_alvo"
				rig.Parent = Workspace
				local rigRoot = rig:FindFirstChild("HumanoidRootPart")
				rigRoot.Anchored = true
				rig:PivotTo(CFrame.new(Vector3.new(gc.X, y, gc.Z) + glook * 5))
				local who = {{ Name = "GameCheckAlvo", DisplayName = "GameCheckAlvo", UserId = -24242428, Parent = Workspace, Character = rig }}
				g.closedBefore = not D.IsOpen(gid)
				local okHit, errHit = pcall(Registry.Guards.OnHit, guard, who)
				g.hitErr = if okHit then false else tostring(errHit)
				local t4 = os.clock()
				while not D.IsOpen(gid) and os.clock() - t4 < 2 do
					task.wait(0.05)
				end
				g.opened = D.IsOpen(gid)
				g.after = os.clock() - t4
				task.wait(0.1)
				local here = root.Position
				g.waiting = (hum.WalkToPoint - here).Magnitude < 1
				g.awayFromTarget = (here - gc):Dot(glook) < 0
				task.wait(Config.ShopDoors.PushDelay + 0.4)
				g.walksAgain = (hum.WalkToPoint - root.Position).Magnitude > 1
				pcall(Registry.Guards.OnPlayerRemoving, who)
				rig:Destroy()
				guard:PivotTo(saved)
				if D.IsOpen(gid) then
					D.Toggle(gid)
				end
			end
		end
	end
end

-- 5d) tirolesa (Task 28): Zipline.Ride num boneco R15 de um jogador falso, as recusas e a limpeza
do
	local Z = Registry.Zipline
	local model = nil
	for _, d in Workspace:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Zipline") == true then
			model = d
			break
		end
	end
	local r = {{ exists = type(Z) == "table" and type(Z.Ride) == "function" and model ~= nil }}
	play.zipline = r
	if r.exists then
		local C = Config.Zipline
		local start, stop, landing = model.Start.Position, model.Stop.Position, model.Landing.Position
		local prompt = model.Launch:FindFirstChildWhichIsA("ProximityPrompt")
		r.prompt = prompt ~= nil and prompt:GetAttribute("ActionKey") == "PROMPT_ZIPLINE" and prompt.HoldDuration == 0
		r.swapped = model.TorreAlta:GetAttribute("Swapped") == true and model.TorreBaixa:GetAttribute("Swapped") == true
		-- o morro e a areia no terreno que o TerrainBuilder montou: raio de cima só no terreno
		local onlyTerrain = RaycastParams.new()
		onlyTerrain.FilterType = Enum.RaycastFilterType.Include
		onlyTerrain.FilterDescendantsInstances = {{ Workspace.Terrain }}
		local look = Vector3.new(stop.X - start.X, 0, stop.Z - start.Z).Unit
		local top = model.TorreAlta.Anchor.Position
		local function down(p)
			local hit = Workspace:Raycast(Vector3.new(p.X, 80, p.Z), Vector3.new(0, -120, 0), onlyTerrain)
			return if hit then hit.Position.Y else nil, if hit then hit.Material.Name else nil
		end
		-- embaixo das 4 pernas da torre alta (a 2,6 do meio, nos dois eixos dela) o morro fica no topo; o mais baixo deles
		local side = Vector3.new(-look.Z, 0, look.X)
		r.hillY, r.hillMat = math.huge, nil
		for _, k in {{ {{ 1, 1 }}, {{ 1, -1 }}, {{ -1, 1 }}, {{ -1, -1 }} }} do
			local y, mat = down(top + (side * k[1] + look * k[2]) * 2.6)
			if y and y < r.hillY then
				r.hillY, r.hillMat = y, mat
			end
		end
		r.towerFoot = top.Y
		r.sandY, r.sandMat = down(landing)
		r.landingY = landing.Y
		local function feetOf(m)
			local lowest = math.huge
			for _, q in m:GetChildren() do
				if q:IsA("BasePart") then
					local cf, size = q.CFrame, q.Size
					local half = (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z) / 2
					lowest = math.min(lowest, q.Position.Y - half)
				end
			end
			return lowest
		end
		local function leftovers(m)
			local n = 0
			for _, q in m:GetDescendants() do
				if q.Name == "ZiplineAlign" or q.Name == "ZiplineTurn" or q.Name == "ZiplineAttach" or q.Name == "ZiplineHandle" then
					n += 1
				end
			end
			return n
		end
		local function newRig(label, userId, parent)
			local okRig, rig = pcall(function()
				return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
			end)
			if not okRig then
				r.err = "boneco: " .. tostring(rig)
				return nil
			end
			rig.Name = "GameCheck_" .. label
			rig.Parent = Workspace
			-- Parent: o Carry.Give só olha um jogador que está no jogo (o do malote); os outros sem Parent (nada manda remoto a eles)
			local who = {{ Name = "GameCheck" .. label, DisplayName = "GameCheck" .. label, UserId = userId, Parent = parent, Character = rig }}
			return rig, who
		end
		-- no deck, embaixo da roldana (sem física na sessão: fica onde for posto)
		local function onDeck(rig)
			local root = rig.HumanoidRootPart
			root.Anchored = true
			rig:PivotTo(CFrame.lookAt(start - Vector3.new(0, C.Hang, 0), start - Vector3.new(0, C.Hang, 0) + look))
			root.Anchored = false
		end
		local rig, who = newRig("Zip", -24242428, Players)
		if rig then
			local root, humanoid = rig.HumanoidRootPart, rig:FindFirstChildOfClass("Humanoid")
			onDeck(rig)
			r.ok1, r.why1 = Z.Ride(who, model)
			r.ok2, r.why2 = Z.Ride(who, model)
			r.riding = Z.IsRiding(who)
			local okGive, given, giveWhy = pcall(Registry.Carry.Give, who, {{ Kind = "shop", Amount = 10, ShopId = "Pastelaria" }})
			r.give, r.giveWhy, r.carrying = okGive and given, if okGive then giveWhy else tostring(given), Registry.Carry.IsCarrying(who)
			if r.carrying then
				Registry.Carry.Drop(who, "left")
			end
			local align = root:FindFirstChild("ZiplineAlign")
			local a, b = start - Vector3.new(0, C.Hang, 0), stop - Vector3.new(0, C.Hang, 0)
			r.startOff = if align then (align.Position - a).Magnitude else -1
			task.wait(C.Time / 2)
			align = root:FindFirstChild("ZiplineAlign")
			r.align = align ~= nil and align:IsA("AlignPosition") and align.RigidityEnabled and align.Mode == Enum.PositionAlignmentMode.OneAttachment
			r.turn = root:FindFirstChild("ZiplineTurn") ~= nil
			r.handle = rig:FindFirstChild("ZiplineHandle") ~= nil
			r.platform = humanoid.PlatformStand
			r.attr = rig:GetAttribute("Zipline") == true
			if align then
				local ab = b - a
				local k = (align.Position - a):Dot(ab) / ab:Dot(ab)
				r.midK = k
				r.midOff = (align.Position - (a + ab * k)).Magnitude
			end
			task.wait(C.Time / 2 + 0.4)
			r.landDist = Vector2.new(root.Position.X - landing.X, root.Position.Z - landing.Z).Magnitude
			r.feetY = feetOf(rig) - landing.Y
			r.ridingAfter = Z.IsRiding(who)
			r.left = leftovers(rig)
			r.platformAfter = humanoid.PlatformStand
			r.attrAfter = rig:GetAttribute("Zipline")
			r.okCool, r.whyCool = Z.Ride(who, model)
			task.wait(C.Cooldown + 0.1)
			r.okFar, r.whyFar = Z.Ride(who, model) -- na areia: longe do prompt
			onDeck(rig)
			local realCarry = Registry.Carry.IsCarrying
			Registry.Carry.IsCarrying = function()
				return true
			end
			r.okCarry, r.whyCarry = Z.Ride(who, model)
			Registry.Carry.IsCarrying = realCarry
			rig:SetAttribute("Knocked", true)
			r.okKnocked, r.whyKnocked = Z.Ride(who, model)
			rig:SetAttribute("Knocked", false)
			-- morre no meio do caminho: solta e limpa
			r.okDie = Z.Ride(who, model)
			task.wait(0.3)
			humanoid.Health = 0
			task.wait(0.2)
			r.dieRiding = Z.IsRiding(who)
			r.dieLeft = leftovers(rig)
			Z.OnPlayerRemoving(who)
			rig:Destroy()
		end
		-- sai do jogo no meio do caminho
		local rig2, who2 = newRig("Zip2", -24242429, nil)
		if rig2 then
			onDeck(rig2)
			r.okLeave = Z.Ride(who2, model)
			task.wait(0.3)
			Z.OnPlayerRemoving(who2)
			r.leaveRiding = Z.IsRiding(who2)
			r.leaveLeft = leftovers(rig2)
			r.leavePlatform = rig2:FindFirstChildOfClass("Humanoid").PlatformStand
			rig2:Destroy()
		end
		-- nocauteado no meio do caminho: o Combat desce até o chão embaixo do cabo e ancora; a tirolesa solta
		local rig3, who3 = newRig("Zip3", -24242430, nil)
		if rig3 then
			rig3:SetAttribute("MaxStamina", 100)
			rig3:SetAttribute("Stamina", 100)
			rig3:SetAttribute("Knocked", false)
			onDeck(rig3)
			r.okKnock = Z.Ride(who3, model)
			task.wait(0.3)
			-- (sem física o boneco não andou: põe no meio do cabo, onde o AlignPosition estaria)
			local root3 = rig3.HumanoidRootPart
			root3.Anchored = true
			local mid = start + (stop - start) * 0.5 - Vector3.new(0, C.Hang, 0)
			rig3:PivotTo(CFrame.lookAt(mid, mid + look))
			root3.Anchored = false
			local before = feetOf(rig3)
			pcall(Registry.Combat.Knock, who3)
			task.wait(0.2)
			r.knockRiding = Z.IsRiding(who3)
			r.knockLeft = leftovers(rig3)
			r.knockDrop = before - feetOf(rig3)
			r.knockAnchored = root3.Anchored
			Z.OnPlayerRemoving(who3)
			rig3:Destroy()
		end
	end
end

-- 5d2) item roubado (Task 3): Give -> costas -> Drop -> Give -> entrega num R15 falso (Plots/Data/Economy/Remotes trocados por
-- stubs durante o teste; o Triggered do prompt não se dispara de script, então o "pegar" é o Give do mesmo registro)
do
	local C, L = Registry.Carry, {{}}
	play.loot = L
	local tpl = ReplicatedStorage:FindFirstChild("Models3D") and ReplicatedStorage.Models3D:FindFirstChild("ItemCoxinha")
	local partName = tpl and tpl:FindFirstChildWhichIsA("BasePart", true)
	local okRig, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if type(C) == "table" and okRig then
		rig.Name = "GameCheck_Loot"
		rig.Parent = Workspace
		local who = {{ Name = "GameCheckLoot", DisplayName = "GameCheckLoot", UserId = -24242440, Parent = Players, Character = rig,
			CharacterRemoving = {{ Connect = function() return {{ Disconnect = function() end }} end }} }}
		local prof = {{ Data = {{ Stats = {{ Loot = 0, Delivered = 1 }} }} }}
		local sent, wallet = {{}}, 0
		local rec = {{ FireClient = function(_, _, kind, a) table.insert(sent, {{ kind = kind, a = a }}) end, FireAllClients = function() end }}
		local saved = {{ Registry.Plots, Registry.Data.Get, Registry.Economy, Registry.Remotes, Registry.Tutorial, Registry.Analytics, Registry.RateLimit }}
		Registry.Plots = {{ Of = function() return {{}} end, IsInside = function() return true end, Models = function() return {{}} end }}
		local realGet = Registry.Data.Get
		Registry.Data.Get = function(p) if p == who then return prof end return realGet(p) end -- só o jogador falso: os outros (Economy.loaded) ficam com o Data de verdade
		Registry.Economy = {{ AddWallet = function(_, n) wallet += n end, Push = function() end }}
		Registry.Remotes = {{ Event = rec, Effect = rec, NotifyPlayer = function() end }}
		Registry.Tutorial, Registry.Analytics = nil, nil
		local m = {{ Kind = "loot", Amount = 750, ShopId = "Pastelaria", Item = "Coxinha", Rarity = "Raro" }}
		local ok, err = pcall(function()
			L.given = C.Give(who, m)
			local back = rig:FindFirstChild("MaloteBack")
			L.backItem = back ~= nil and (partName == nil or (back:FindFirstChild(partName.Name, true) ~= nil and back:FindFirstChild("Strap", true) == nil))
			L.backSize = back and math.max(back:GetExtentsSize().X, back:GetExtentsSize().Y, back:GetExtentsSize().Z) or -1
			L.carrying = rig:GetAttribute("Carrying")
			C.Drop(who, "left")
			local drop
			for _, d in Workspace.Drops:GetChildren() do
				if d:GetAttribute("Item") == "Coxinha" then drop = d end
			end
			L.dropAttrs = drop ~= nil and drop:GetAttribute("Kind") == "loot" and drop:GetAttribute("Rarity") == "Raro" and drop:GetAttribute("Amount") == 750
			L.dropItem = drop ~= nil and (partName == nil or drop:FindFirstChild(partName.Name, true) ~= nil)
			if drop then drop:Destroy() end
			m.PickedAt, m.PickPos = os.clock() - 100, rig.HumanoidRootPart.Position
			L.given2 = C.Give(who, m)
			local t0 = os.clock()
			while C.IsCarrying(who) and os.clock() - t0 < 3 do
				task.wait(0.1)
			end
		end)
		L.err = if ok then false else tostring(err)
		L.delivered = not C.IsCarrying(who)
		L.loot, L.wallet = prof.Data.Stats.Loot, wallet
		for _, e in sent do
			if e.kind == "Delivered" then L.payload = e.a end
		end
		L.item, L.rarity = L.payload and L.payload.item, L.payload and L.payload.rarity
		L.payload = nil
		Registry.Plots, Registry.Data.Get, Registry.Economy, Registry.Remotes, Registry.Tutorial, Registry.Analytics, Registry.RateLimit = table.unpack(saved, 1, 7)
		C.Drop(who, "left")
		rig:Destroy()
	end
	L.hasModel, L.maxSize = partName ~= nil, Config.Carry.ItemBackSize
end

-- 5d3) itens das vitrines (parte D, Task 4): um prompt por LootItem com o Hold da raridade, a luz na cor dela e o Lendário que
-- não saiu da rodada escondido (Absent, prompt desligado)
do
	local LR = require(ReplicatedStorage.Shared.LootRules)
	local lp = {{ n = 0, bad = 0, hacked = 0, absent = 0, wrongAbsent = 0 }}
	play.lootset = lp
	local idx = Registry.ShopStock and Registry.ShopStock.Round()
	local shops = Workspace:FindFirstChild("Shops")
	for _, m in if shops then shops:GetDescendants() else {{}} do
		if m:IsA("Model") and m.Name == "LootItem" then
			local pr = m:FindFirstChildWhichIsA("ProximityPrompt", true)
			local glow, light = Config.Loot.Glow[m:GetAttribute("Rarity")], m:FindFirstChildWhichIsA("PointLight", true)
			lp.n += 1
			-- o Lendário das lojas grandes abre no hacker: um toque, sem segurar
			local hacked = m:GetAttribute("Rarity") == "Lendario" and Config.Hacker.Shops[m:GetAttribute("ShopId")] ~= nil
			if hacked then lp.hacked += 1 end
			if not (pr and pr.HoldDuration == (if hacked then 0 else LR.Hold(m:GetAttribute("Rarity"))) and pr:GetAttribute("ObjectKey") == "ITEM_" .. m:GetAttribute("Item")
				and pr:GetAttribute("ActionKey") == (if hacked then "PROMPT_HACK" else "PROMPT_GRAB")
				and glow and light and light.Color == Color3.fromRGB(glow[1], glow[2], glow[3])) then
				lp.bad += 1
			end
			local gone = m:GetAttribute("Rarity") == "Lendario" and idx ~= nil and not LR.Roll(idx, m:GetAttribute("ShopId"))
			if m:GetAttribute("Absent") == true then lp.absent += 1 end
			if gone ~= (m:GetAttribute("Absent") == true) or (pr and pr.Enabled == gone) or m:GetAttribute("Taken") ~= false then lp.wrongAbsent += 1 end
		end
	end
end

-- 5z) as trocas (Task 36): toda âncora do Workspace (Model com o atributo Model3D) cujo modelo foi enviado (está em
-- Models3D depois do Models.Init) tem de estar trocada (Swapped) depois do Swaps.Init, e dentro da âncora só a Hitbox
-- colide (a estrutura em blocos da casca das lojas colide quase invisível; o clone do modelo nunca colide nem entra em consulta)
do
	local models3D = ReplicatedStorage:FindFirstChild("Models3D")
	local function anchorList()
		local list = {{}}
		for _, d in Workspace:GetDescendants() do
			if d:IsA("Model") and type(d:GetAttribute("Model3D")) == "string" then
				table.insert(list, d)
			end
		end
		return list
	end
	local function pendingCount()
		local n = 0
		for _, a in anchorList() do
			if a:GetAttribute("Swapped") ~= true and models3D and models3D:FindFirstChild(a:GetAttribute("Model3D")) then
				n += 1
			end
		end
		return n
	end
	-- o que chega depois do Init troca quando chegar: dá o prazo do Models e mais um pouco
	local deadline = os.clock() + Config.ModelsLoad.Wait + 4
	while pendingCount() > 0 and os.clock() < deadline do
		task.wait(0.25)
	end
	local anchors = anchorList()
	local CullRules = require(Shared.CullRules)
	local t = {{ blocks = 0, leftover = 0, meshes = 0, anchors = #anchors, expected = 0, sent = 0, swapped = 0, unswapped = {{}}, missing = {{}}, missingCount = 0, noId = 0, badClone = {{}}, badSolid = {{}}, hitboxes = 0, models = 0, noHitbox = {{}}, families = 0 }}
	local seenNames = {{}}
	local ModelNames, onServer = require(Shared.ModelNames), game:GetService("ServerStorage"):FindFirstChild("Models3D")
	t.kept = 0
	for _, a in anchors do
		local name = a:GetAttribute("Model3D")
		if ModelNames.ServerOnly(name) and onServer and onServer:FindFirstChild(name) and not (models3D and models3D:FindFirstChild(name)) then
			t.kept += 1 -- o miolo do Banco Cofrão: fica guardado no servidor e só é trocado durante o golpe (Game/Cofrao)
			continue
		end
		local sent = models3D ~= nil and models3D:FindFirstChild(name) ~= nil
		local id = Config.Models[name]
		-- tem ID no Config.Models (0 = não enviado): o Models.Init tinha de ter carregado. O mapa daqui é o publicado: a âncora de um modelo que o jogo de
		-- agora refez com outro nome (ModelNames.Redone, como o PisoPraca) fica em blocos só nesta conferência
		local wanted = type(id) == "number" and id > 0 and not ModelNames.Redone(Config.Models, name)
		if wanted then
			t.expected += 1
		end
		if sent then
			t.sent += 1
			seenNames[name] = true
			if a:GetAttribute("Swapped") == true and a:FindFirstChild("Model3D") then
				t.swapped += 1
			elseif #t.unswapped < 6 then
				table.insert(t.unswapped, a:GetFullName() .. " (" .. name .. ")")
			end
		elseif wanted then
			t.missingCount += 1
			if #t.missing < 6 then
				table.insert(t.missing, name)
			end
		else
			t.noId += 1 -- sem ID no Config.Models e sem modelo em Models3D: fica em blocos de propósito
		end
		if a:GetAttribute("Swapped") == true and HITBOX_FAMILIES[name] then
			t.families += 1
			if a:FindFirstChild("Hitbox") == nil and #t.noHitbox < 6 then
				table.insert(t.noHitbox, a:GetFullName() .. " (" .. name .. ")")
			end
		end
		for _, d in a:GetDescendants() do
			if d:IsA("BasePart") then
				local inClone = d:FindFirstAncestor("Model3D") ~= nil and d:FindFirstAncestor("Model3D") ~= a and d:FindFirstAncestor("Model3D"):IsDescendantOf(a)
				if inClone then
					t.meshes += 1
					if (d.CanCollide or d.CanQuery or d.CanTouch) and #t.badClone < 6 then
						table.insert(t.badClone, d:GetFullName())
					end
				elseif a:GetAttribute("Swapped") == true then
					t.blocks += 1
					local kids = {{}}
					for _, k in d:GetChildren() do table.insert(kids, k.ClassName) end
					if CullRules.Leftover({{ Name = d.Name, CanCollide = d.CanCollide, CanTouch = d.CanTouch, Attributes = d:GetAttributes(), Children = kids }}) then
						t.leftover += 1
					end
					if d.Name == "Hitbox" then
						t.hitboxes += 1
					elseif d.CanCollide and math.abs(d.Transparency - Config.Combat.WallModelAlpha) > 1e-3 and #t.badSolid < 6 then
						table.insert(t.badSolid, d:GetFullName())
					end
				end
			end
		end
	end
	for _ in seenNames do
		t.models += 1
	end
	t.partsBefore, t.partsAfter = out.partsBefore, 0
	for _, root in {{ Workspace:FindFirstChild("Map"), Workspace:FindFirstChild("Shops"), Workspace:FindFirstChild("BigHeists") }} do
		for _, d in root:GetDescendants() do
			if d:IsA("BasePart") then t.partsAfter += 1 end
		end
	end
	out.swaps = t
end


logConn:Disconnect()
return HttpService:JSONEncode(out)
"""]))


POLICE_BLOCK = """
-- 5b3) polícia (parte C, Task 4): 7 policiais (1 na zona 2, 2 nas 3, 4 e 5, nenhum na 1 nem em lugar seguro); com um carregador
-- falso (personagem R15 ancorado, Carrying 1, jogador falso como tabela e a Police.Source) a 30 studs, o da zona 3 persegue
-- (Chasing) e o Chased liga; quem bate vira o alvo; na praça ele desiste; o alvo que some (sem aviso e com o OnPlayerRemoving) solta
do
	local PO, PR = Registry.Police, require(Shared.PoliceRules)
	local r = { exists = PO ~= nil and type(PO.OnHit) == "function" and type(PO.OnPlayerRemoving) == "function" }
	play.police = r
	if r.exists then
		local folder = Workspace:FindFirstChild("Police")
		local function list()
			local out = {}
			for _, m in if folder then folder:GetChildren() else {} do
				if m:IsA("Model") and m:GetAttribute("IsPolice") == true then table.insert(out, m) end
			end
			return out
		end
		local t0 = os.clock()
		while #list() < 7 and os.clock() - t0 < 12 do task.wait(0.2) end
		local zones, unsafe, bad = {}, 0, 0
		for _, m in list() do
			local z, root = m:GetAttribute("Zone"), m:FindFirstChild("HumanoidRootPart")
			local k = tostring(z); zones[k] = (zones[k] or 0) + 1
			if root and PR.Safe(root.Position.X, root.Position.Z) then unsafe += 1 end
			if m:GetAttribute("IsGuard") ~= true or m:GetAttribute("Kind") ~= "Policial" then bad += 1 end
		end
		r.total, r.zones, r.unsafe, r.bad = #list(), zones, unsafe, bad
		local officer
		for _, m in list() do
			if m:GetAttribute("Zone") == 3 then officer = m break end
		end
		local function fake(name, id, carrying, at)
			local ok, rig = pcall(function()
				return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
			end)
			if not ok then return nil end
			rig.Name, rig.Parent = name, Workspace
			rig.HumanoidRootPart.Anchored = true
			rig:SetAttribute("Carrying", carrying)
			rig:PivotTo(CFrame.new(at))
			local a = { Tutorial = 6 }
			return { Name = name, UserId = id, Parent = Workspace, Character = rig, attrs = a,
				GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
		end
		local function waitFor(fn, secs)
			local t = os.clock()
			while not fn() and os.clock() - t < secs do task.wait(0.1) end
			return fn()
		end
		local rootPos = officer and officer.HumanoidRootPart.Position
		local spot
		for _, d in { Vector3.new(30, 0, 0), Vector3.new(-30, 0, 0), Vector3.new(0, 0, 30), Vector3.new(0, 0, -30) } do
			local c = if rootPos then rootPos + d else nil
			if c and PR.ZoneAt(c.X, c.Z) == 3 and not PR.Safe(c.X, c.Z) and not spot then spot = c end
		end
		r.spot = spot ~= nil
		local who = if spot then fake("GameCheckPolicia", -24242429, 1, spot) else nil
		local other = if spot then fake("GameCheckBateu", -24242430, 0, spot + Vector3.new(0, 0, 3)) else nil
		if who and other then
			local errs0 = #out.logs
			PO.Source = function() return { who, other } end
			local function chasing() return officer:GetAttribute("Chasing") == true end
			r.chasing = waitFor(chasing, 5)
			task.wait(0.4)
			r.chased = who.attrs.Chased == true
			pcall(PO.OnHit, officer, other) -- bateu no policial no meio da perseguição: ele vira o alvo
			r.attacker = waitFor(function() return other.attrs.Chased == true end, 2)
			other.Parent = nil
			PO.OnPlayerRemoving(other)
			other.Character:Destroy()
			PO.Source = function() return { who } end
			-- a praça é lugar seguro: antes, ele volta a perseguir o carregador (precondição) e é posto 8 studs fora da pista
			r.rechased0 = waitFor(chasing, 5)
			local home = officer.HumanoidRootPart.CFrame
			officer:PivotTo(home + Vector3.new(0, 0, if home.Z > 0 then -8 else 8))
			who.Character:PivotTo(CFrame.new(0, spot.Y, 0))
			r.gaveUp = waitFor(function() return not chasing() end, 3)
			task.wait(0.6)
			r.chasedOff = who.attrs.Chased ~= true
			r.knocked = officer:GetAttribute("Knocked") == true
			-- volta para a pista (o MoveTo aponta para a linha da calçada, em z = o do posto)
			r.backLane = math.abs(officer.Humanoid.WalkToPoint.Z - home.Z) < 2.5
			officer:PivotTo(home)
			-- o alvo some sem aviso (Parent nil) e depois com o OnPlayerRemoving; cada um só vale se antes ele perseguia
			who.Character:PivotTo(CFrame.new(spot))
			r.rechased1 = waitFor(chasing, 5)
			who.Parent = nil
			r.vanished = waitFor(function() return not chasing() end, 2) and who.attrs.Chased ~= true
			who.Parent = Workspace
			r.rechased2 = waitFor(chasing, 5)
			PO.OnPlayerRemoving(who)
			r.removed = not chasing() and who.attrs.Chased ~= true
			PO.Source = nil
			who.Character:Destroy()
			task.wait(0.6)
			r.errors = 0
			for i = errs0 + 1, #out.logs do
				if string.find(out.logs[i].text, "[Police]", 1, true) then r.errors += 1 end
			end
		end
	end
end
"""

RECOVER_BLOCK = """
-- 5b4) a polícia recupera (parte C, Task 5): carregador falso (R15 ancorado pelo nocaute) nocauteado pelo Combat com by = "police":
-- assalto some, invasão volta para o cofre da vítima falsa, item volta para a vitrine; nada no chão; by nil continua caindo
do
	local C, CB, L, SS = Registry.Carry, Registry.Combat, Registry.Loot, Registry.ShopStock
	local r = { exists = C ~= nil and CB ~= nil and L ~= nil and type(L.Restore) == "function" and type(C.PlayerOf) == "function" }
	play.recover = r
	local okRig, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if r.exists and okRig then
		rig.Name, rig.Parent = "GameCheck_Police", Workspace
		local noop = { Connect = function() return { Disconnect = function() end } end }
		local who = { Name = "GameCheckRecupera", UserId = -24242441, Parent = Players, Character = rig, CharacterRemoving = noop }
		local victim = { Name = "GameCheckVitima", UserId = -24242442, Parent = Players }
		local notes, vault, logs, vnotes = {}, 0, {}, {}
		local rec = { FireClient = function() end, FireAllClients = function() end }
		local saved = { Registry.Economy, Registry.Remotes, Registry.Analytics, C.PlayerOf }
		Registry.Economy = { AddVault = function(_, n) vault += n return n end, AddWallet = function() end, Push = function() end }
		Registry.Remotes = { Event = rec, Effect = rec, NotifyPlayer = function(p, key) table.insert(if p == victim then vnotes else notes, key) end }
		Registry.Analytics = { Log = function(_, ev, v, f) table.insert(logs, { ev = ev, v = v, kind = f and f.kind }) end }
		C.PlayerOf = function(id) return if id == victim.UserId then victim else nil end
		local drops = Workspace:FindFirstChild("Drops")
		local function floor() return if drops then #drops:GetChildren() else -1 end
		local function ko(m, by)
			rig:SetAttribute("Knocked", false)
			rig.HumanoidRootPart.Anchored = false
			notes, logs = {}, {}
			local f0 = floor()
			local given = C.Give(who, m)
			local hit = CB.DamagePlayer(who, 1000, nil, by)
			local f1 = floor()
			local out = { given = given, hit = hit, carrying = C.IsCarrying(who), floor = f1 - f0, note = notes[#notes], log = logs[1] }
			for _, d in if drops then drops:GetChildren() else {} do
				if d:GetAttribute("Kind") ~= nil and out.floor > 0 and d.Name == "MaloteDrop" then d:Destroy() end
			end
			return out
		end
		local item
		for _, m in if Workspace:FindFirstChild("Shops") then Workspace.Shops:GetDescendants() else {} do
			if not item and m:IsA("Model") and m.Name == "LootItem" and m:GetAttribute("Rarity") == "Comum" and m:GetAttribute("Taken") == false then item = m end
		end
		local ok, err = pcall(function()
			r.shop = ko({ Kind = "shop", Amount = 300, ShopId = "Pastelaria" }, "police")
			r.plain = ko({ Kind = "shop", Amount = 300, ShopId = "Pastelaria" }, nil)
			r.guard = ko({ Kind = "shop", Amount = 300, ShopId = "Pastelaria" }, "guard")
			r.inv = ko({ Kind = "invasion", Amount = 900, VictimId = victim.UserId }, "police")
			r.vault, r.vnote = vault, vnotes[1]
			if item then
				local shopId, slot = item:GetAttribute("ShopId"), item:GetAttribute("Slot")
				local base = { Kind = "loot", Amount = 500, ShopId = shopId, Item = item:GetAttribute("Item"), Rarity = "Comum", Slot = slot }
				local round = L.Take(shopId, slot)
				r.round, r.taken = round, item:GetAttribute("Taken") == true
				base.Round = (round or 0) - 1
				r.late = ko(table.clone(base), "police") -- a rodada do registro já passou: o item só some
				r.lateTaken = item:GetAttribute("Taken") == true
				base.Round = round
				r.item = ko(table.clone(base), "police")
				r.itemTaken = item:GetAttribute("Taken")
				local pr = item:FindFirstChildWhichIsA("ProximityPrompt", true)
				r.itemPrompt = pr ~= nil and pr.Enabled
				r.again = L.Restore(shopId, slot, round) -- já voltou: devolver de novo não vale
			end
		end)
		r.err = if ok then false else tostring(err)
		Registry.Economy, Registry.Remotes, Registry.Analytics, C.PlayerOf = table.unpack(saved, 1, 4)
		rig:Destroy()
	end
end
"""

SPECS_HEAD = """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local out = {{ logs = {{}}, specs = {{}} }}
local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, {{ kind = kind.Name, text = string.sub(message, 1, 400) }})
	end
end)

for _, old in {{ ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game") }} do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
makeFolder(ServerScriptService, "Game", GAME_SOURCES)

-- as contas da tela de carregamento moram no ReplicatedFirst
for _, item in FIRST_SOURCES do
	local first = game:GetService("ReplicatedFirst")
	local old = first:FindFirstChild(item[1])
	if old then old:Destroy() end
	local m = Instance.new("ModuleScript")
	m.Name, m.Source, m.Parent = item[1], item[2], first
end

"""

SPECS_BLOCK = """
-- os specs puros dentro do Roblox
local function walk(path)
	local node = game
	for part in string.gmatch(path, "[^/]+") do
		node = if node == game then game:GetService(part) else node:FindFirstChild(part)
		if not node then
			error("caminho não encontrado: " .. path)
		end
	end
	return node
end
local specFolder = makeFolder(ServerScriptService, "GameCheckSpecs", SPEC_SOURCES)
-- os módulos do Shared e do Game já estão no script (o texto do arquivo): o t.readFile lê de lá
local moduleFiles = {{}}
for _, item in SHARED_SOURCES do
	moduleFiles["avenida/src/ReplicatedStorage/Shared/" .. item[1] .. ".luau"] = item[2]
end
for _, item in GAME_SOURCES do
	moduleFiles["avenida/src/ServerScriptService/Game/" .. item[1] .. ".luau"] = item[2]
end
for _, item in SPEC_SOURCES do
	local errors = {{}}
	local ctx = {{}}
	ctx.require = function(path) return require(walk(path)) end
	ctx.readFile = function(path)
		local text = SPEC_FILES[path] or moduleFiles[path]
		if not text then error("arquivo não embutido: " .. path) end
		return text
	end
	-- o Roblox derruba o script que passa muitos segundos sem parar: um spec de conta longa para um quadro entre uma conferência e outra
	local rested = os.clock()
	local function rest()
		if os.clock() - rested > 3 and coroutine.isyieldable() then
			task.wait()
			rested = os.clock()
		end
	end
	function ctx.check(cond, msg)
		rest()
		if not cond then table.insert(errors, msg or "falhou") end
	end
	function ctx.eq(a, b, msg)
		rest()
		if a ~= b then
			table.insert(errors, ("%s: esperado %s, veio %s"):format(msg or "eq", tostring(b), tostring(a)))
		end
	end
	local t1 = os.clock()
	local ok, err = pcall(function()
		require(specFolder[item[1]])(ctx)
	end)
	if not ok then
		table.insert(errors, "erro: " .. tostring(err))
	end
	table.insert(out.specs, {{ name = item[1], errors = {{ table.unpack(errors, 1, math.min(#errors, 5)) }}, count = #errors, ms = (os.clock() - t1) * 1000 }})
	task.wait()
end
specFolder:Destroy()

logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def shared_for(spec_texts_, other_texts):
    """Os módulos do Shared de que estes specs precisam: os que eles nomeiam, os que o resto da corrida (o Game, os arquivos lidos) pede, e os que esses pedem."""
    items = modules(SHARED)
    texts, used, pending = dict(items), set(), []

    def want(text, before):
        for name in texts:
            if name not in used and re.search(rf'{before}{name}\b', text):
                used.add(name)
                pending.append(name)

    for text in spec_texts_:
        want(text, r'["/.]')
    for text in other_texts:
        want(text, r'require\([^\n]*?["./]')
    while pending:
        want(texts[pending.pop()], r'require\([^\n]*?["./]')
    return [(n, t) for n, t in items if n in used]


def specs_script(group):
    """Uma corrida de specs: só o que esses leem (os módulos do Shared e do Game que eles pedem, os arquivos de t.readFile)."""
    spec_list, spec_files, game_names = specs(group)
    # os módulos que os specs leem como texto (t.readFile): eles procuram trechos com o recuo
    texts = {path.rsplit("/", 1)[-1][:-5] for _, spec in group for path in read_paths(spec)}
    files = "{\n" + "".join(f"\t[{json.dumps(p)}] = {long_string(t)},\n" for p, t in spec_files.items()) + "}"
    game = [(n, t) for n, t in modules(GAME) if n in game_names]
    shared = shared_for([t for _, t in group], list(spec_files.values()) + [t for _, t in game])
    return slim("\n".join([
        "local SHARED_SOURCES = " + lua_list(shared, texts),
        "local FIRST_SOURCES = " + lua_list([(n, read(os.path.join(SRC, "ReplicatedFirst", n + ".luau"))) for n in ("LoadingRules", "LoadingLetters")]),
        "local GAME_SOURCES = " + lua_list(game, texts),
        "local SPEC_SOURCES = " + lua_list(spec_list),
        "local SPEC_FILES = " + files,
        SPECS_HEAD.format(),
        SPECS_BLOCK.format(),
    ]))


def build_specs_scripts():
    """As corridas dos specs, com todo spec sem Lune (um novo entra sozinho): uma só ou, se não couber em SPECS_LIMIT, quantas forem
    precisas, com os specs maiores espalhados entre elas."""
    everyone = sorted(spec_texts(), key=lambda item: -len(item[1]))
    for parts in range(1, 7):
        scripts = [specs_script(sorted(everyone[k::parts])) for k in range(parts)]
        if max(len(text.encode("utf-8")) for text in scripts) < SPECS_LIMIT:
            break
    return scripts


def place_paths():
    """Caminhos (por nome) do Workspace e do Lighting do .rbxlx gerado agora, para separar mapa antigo de bug."""
    if not os.path.exists(PLACE):
        return None
    root = ET.parse(PLACE).getroot()
    paths = set()

    def name_of(item):
        props = item.find("Properties")
        for p in props if props is not None else []:
            if p.get("name") == "Name":
                return p.text or ""
        return ""

    def walk(item, prefix):
        for child in item.findall("Item"):
            path = f"{prefix}/{name_of(child)}" if prefix else name_of(child)
            paths.add((path, child.get("class")))
            walk(child, path)

    for item in root.findall("Item"):
        if item.get("class") in ("Workspace", "Lighting"):
            walk(item, "Lighting" if item.get("class") == "Lighting" else "")
    return paths


def in_current_build(path, paths):
    """O nome existe no .rbxlx atual? (só a parte do caminho com nomes; ** = em qualquer nível)"""
    if paths is None:
        return None
    plain = re.sub(r"\s*\(.*\)$", "", path).split("@")[0]
    if "(" in path:
        return None  # criado pelo jogo (Init), não pelo gerador
    if plain.startswith("Lighting/"):
        cls = plain.split("/", 1)[1]
        return any(p.startswith("Lighting/") and c == cls for p, c in paths)
    if "**" in plain:
        head, tail = plain.split("/**/")
        return any(p.startswith(head + "/") and p.endswith("/" + tail) for p, _ in paths)
    if "*" in plain:
        return None
    return any(p == plain for p, _ in paths)


HITBOX_FAMILY_COUNT = len(hitbox_families())  # 0 = o .rbxlx não foi lido: a linha das Hitbox falha em vez de passar vazia


def swap_rows(sw, family_count, row, info):
    """As linhas "trocas" (bloco 5z do script) a partir do out.swaps da sessão e do número de famílias que colidem lidas do
    .rbxlx (HITBOX_FAMILY_COUNT); row(ok, texto) e info(texto) são os do check. Fora do check para o teste offline."""
    if not isinstance(sw, dict) or "anchors" not in sw:
        row(False, "trocas: a sessão não devolveu o resultado das trocas (o bloco 5z do script não rodou): nada conferido")
        return
    if not sw["anchors"]:
        row(False, "trocas: nenhuma âncora (Model com o atributo Model3D) no Workspace do lugar publicado: nada conferido "
                   "(só acontece com um lugar publicado anterior ao mapa em 3D)")
        return
    row(sw["missingCount"] == 0 and sw["expected"] > 0,
        f"trocas: todo modelo com ID em Config.Models usado por uma âncora chegou em Models3D (Models.Init: "
        f"{sw['expected'] - sw['missingCount']} de {sw['expected']} âncoras)"
        + (f"; faltam: {sw['missing']}" if sw["missingCount"] else "")
        + ("; nenhuma âncora com ID em Config.Models: nada conferido" if not sw["expected"] else ""))
    if sw.get("kept"):
        info(f"trocas: {sw['kept']} âncoras do miolo do Banco esperam o golpe começar (o modelo fica guardado no servidor)")
    row(sw["sent"] > 0 and sw["swapped"] == sw["sent"],
        f"trocas: {sw['swapped']} de {sw['sent']} âncoras com modelo enviado trocadas (Swapped) depois do Models.Init e do "
        f"Swaps.Init, {sw['models']} modelos diferentes" + (f"; sem troca: {sw['unswapped']}" if sw["unswapped"] else "")
        + ("; nenhuma âncora com modelo enviado: nada conferido" if not sw["sent"] else ""))
    row(not sw["badClone"] and not sw["badSolid"],
        "trocas: dentro das âncoras trocadas só a Hitbox colide (os clones dos modelos sem colisão, consulta nem toque; "
        f"{sw['hitboxes']} Hitbox)" + (f"; clone com colisão, consulta ou toque: {sw['badClone']}" if sw["badClone"] else "")
        + (f"; peça em blocos colidindo fora da Hitbox: {sw['badSolid']}" if sw["badSolid"] else ""))
    row(family_count > 0 and sw["families"] > 0 and not sw["noHitbox"],
        f"trocas: {sw['families']} âncoras trocadas de famílias que colidem (todas as do nome têm Hitbox no .rbxlx gerado agora) "
        "ainda têm a Hitbox" + (f"; sem Hitbox: {sw['noHitbox']}" if sw["noHitbox"] else "")
        + ("; ZERO famílias que colidem lidas do .rbxlx (arquivo ausente ou sem âncoras): nada conferido"
           if not family_count else "") + ("; nenhuma âncora trocada dessas famílias: nada conferido"
                                           if family_count and not sw["families"] else ""))
    if sw["noId"]:
        info(f"trocas: {sw['noId']} âncoras com nome sem ID em Config.Models (nem modelo em Models3D) ficam em blocos, de propósito")
    row(sw["leftover"] == 0,
        f"mapa: nenhum bloco escondido sem função ficou ({sw['leftover']}); nas âncoras trocadas, {sw['blocks']} peças em blocos e "
        f"{sw['meshes']} dos modelos; Map, Shops e BigHeists: {sw['partsBefore']} peças antes da troca, {sw['partsAfter']} depois")


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHA ") + text)

    def info(text):
        lines.append("info  " + text)

    if result.get("reused"):
        info("servidor reaproveitado de outra rodada (limpou Remotes/Guards/Drops/PedestrianBodies antes)")
    base = result["base"]
    row(base["ok"], f"Registry, Remotes, Data e RateLimit carregam ({base['err'] or 'sem erro'})")
    if not base["ok"]:
        return lines, bad
    for r in result["inits"]:
        row(r["ok"], f"{r['name']}.Init em {r['ms']:.0f} ms" + (f": {r['err']}" if r["err"] else ""))
    rem = result["remotes"]
    row(rem["folder"] and not rem["missing"], f"ReplicatedStorage.Remotes com os {len(REMOTES)} remotes do contrato e as classes certas"
        + (f" (faltam: {rem['missing']})" if rem["missing"] else ""))
    g = result["guards"]
    row(g["folder"] and g["posts"] > 0 and g["spawned"] == g["posts"],
        f"Workspace.Guards: {g['spawned']} seguranças para {g['posts']} postos (em {g['seconds']:.1f} s)")
    gg = g.get("gear") or {}
    # todo tipo de segurança tem o boneco refeito no Config.Models: a farda de antes (o Uniform) só aparece se um deles não carregar
    row(gg.get("new", 0) > 0 and gg["new"] + gg.get("robots", 0) == g["posts"] and gg.get("old") == 0 and gg["worn"] == gg["want"] and gg["letters"] == gg["wantLetters"],
        f"os refeitos: {gg.get('new')} seguranças com o boneco novo e {gg.get('robots', 0)} robôs do Banco, nos {g['posts']} postos; {gg.get('old')} com a farda de antes ({gg.get('worn')} de "
        f"{gg.get('want')} peças, letras do colete em {gg.get('letters')} de {gg.get('wantLetters')})")
    pd = result.get("pedestrians") or {}
    bodies = pd.get("bodies") or []
    row(pd.get("folder") and pd.get("count") == pd.get("want") == len(bodies) == 12 and pd.get("ready") is True,
        f"ReplicatedStorage.PedestrianBodies: {len(bodies)} bonecos (Count {pd.get('count')}, Outfits {pd.get('want')}, "
        f"Ready {pd.get('ready')}) em {pd.get('seconds', 0):.1f} s; a pasta apareceu com {pd.get('firstSeen')} corpo(s) pronto(s)")
    outfits = sorted(b.get("outfit") or 0 for b in bodies)
    for b in bodies:
        row(b["model"] and b["parts"] >= 15 and b["solid"] == 0 and b["root"] and b["anchored"] == 0 and b["scripts"] == 0
            and not b["humanoid"] and b["animator"] and isinstance(b.get("hip"), (int, float)) and b["hip"] > 0,
            f"{b['name']}: {b['parts']} peças sem colisão, consulta nem toque ({b['solid']} com), raiz ancorada {b['root']} "
            f"({b['anchored']} outras ancoradas), {b['scripts']} scripts, Humanoid {b['humanoid']}, Animator {b['animator']}, "
            f"HipHeight {b.get('hip')}, Outfit {b.get('outfit')}")
    row(outfits == list(range(1, len(bodies) + 1)), f"pedestres: uma roupa por boneco ({outfits})")
    pp = pd.get("play") or {}
    row(pp.get("ok") and (pp.get("length") or 0) > 0 and pp.get("playing"),
        f"pedestres: uma cópia no Workspace toca o Walk pelo Animator do AnimationController (duração {pp.get('length')}, "
        f"tocando {pp.get('playing')}{', ' + pp['err'] if pp.get('err') else ''})")
    t = result["terrain"]
    row(t["probed"] >= 20 and t["solid"] == t["probed"],
        f"terreno pronto: {t['solid']} de {t['probed']} blocos do plano conferidos têm chão ({t['blocks']} blocos)"
        + (f"; sem chão: {t['bad']}" if t["bad"] else ""))
    if t["fallback"]:
        info("o chão reserva (Map.FallbackGround) ainda existe depois do TerrainBuilder")
    paths = place_paths()
    old_only = []
    for n in result["names"]:
        found = in_current_build(n["path"], paths)
        if found:
            old_only.append(n["path"])
        else:
            row(False, f"mapa: {n['path']} ({n['detail']})" + ("" if found is None else "; também falta no .rbxlx atual"))
    row(not [n for n in result["names"] if n["path"] not in old_only],
        "mapa: os nomes que o código procura (Map, Plots, Zones, Shops, Lighting e o que os Init criam)")
    for p in old_only:
        info(f"mapa antigo: {p} falta no lugar publicado, mas existe no .rbxlx gerado agora")
    row(result["plotCount"] == 7, f"Plots.Models(): {result['plotCount']} terrenos")
    for r in result["plots"]:
        if "err" in r:
            row(False, f"PlotBuilder terreno {r['index']} ({r['level']}): {r['err']}")
    houses = [r for r in result["plots"] if r.get("houseModel")]
    for r in houses:
        where = f"terreno {r['index']}, Casa{r['houseLevel']}"
        row(r.get("pivotOff", 99) < 1e-3 and not r.get("pivotLeft") and r.get("solidModel") == 0 and r.get("modelParts", 0) > 20,
            f"{where}: modelo no frame da porta pela Pivot (a {r.get('pivotOff', 99):.4f}), {r.get('modelParts')} peças sem colisão"
            + (f" ({r.get('solidModel')} colidem ou entram em consulta)" if r.get("solidModel") else ""))
        row(r.get("structure", 0) >= 10 and r.get("hiddenOk") == r.get("structure") and r.get("decor") == 0,
            f"{where}: estrutura em blocos quase invisível e colidindo ({r.get('hiddenOk')} de {r.get('structure')}), "
            f"{r.get('decor')} enfeites em blocos")
        row(r.get("hitboxes") == r.get("hitboxWant") and r.get("lights") == r.get("lightWant")
            and r.get("glass", 0) > 0 and r.get("glassOk") == r.get("glass"),
            f"{where}: {r.get('hitboxes')} Hitbox de móvel (planta: {r.get('hitboxWant')}), {r.get('lights')} luzes, "
            f"vidro transparente ({r.get('glassOk')} de {r.get('glass')})")
        row(r.get("swingHits") == 0, f"{where}: a porta gira na invasão sem bater em móvel ({r.get('swingHits')} Hitbox no caminho)")
    if not houses:
        info("Models3D sem Casa<n> no servidor: as casas do Blender não foram conferidas")
    # Task 27: as bases em 3D (cercas, máquinas de dinheiro, placa do dono e esteira do Blender)
    seen27 = set()
    for r in result["plots"]:
        t = r.get("t27") or {}
        where = f"terreno {r['index']} ({r['level']})"
        c = t.get("cerca")
        if c:
            wall = c.get("level", 0) > 1  # a Madeira é cerca de estacas; da Pedra em diante é muro, com a frente de grade
            if c.get("ready"):
                seen27.add("Muralha")
            row(c.get("present") == c.get("ready") and (not c.get("present") or c.get("parts", 0) >= 3 and c.get("solid") == 0) and c.get("leaves", 0) >= 2
                and c.get("old") == 0 and c.get("gateOk") and c.get("lights") == (2 if wall and c.get("step", 1) >= 2 else 0),
                f"{where}: Muralha{c.get('level')} {'sem colisão' if c.get('present') else 'em blocos'} ({c.get('parts')} peças, {c.get('solid')} colidem), {c.get('leaves')} "
                f"peças de folha do portão na peça Gate ({'o modelo' if c.get('model') else 'em blocos'}; invisível e sólida: {c.get('gateOk')}), {c.get('lights')} luzes")
            row(c.get("sky") == 6, f"{where}: a parede invisível em cima dos cinco lados e do portão, até o alto ({c.get('sky')}/6)")
            row(c.get("holds") == 5 and c.get("passes") and c.get("opaque") == (3 if wall else 0),  # (a frente é grade: a caixa dela é invisível)
                f"{where}: o cercado segura o dono também ({c.get('holds')}/5 lados) e só o portão dá passagem ({c.get('passes')}); "
                f"{c.get('opaque')} lados opacos por dentro do modelo")
        for k, m in enumerate(t.get("farm") or [], 1):
            seen27.add("Farm")
            row(m.get("present") and m.get("parts", 0) > 5 and m.get("solid") == 0 and m.get("structure") == 2 and m.get("decor") == 0
                and m.get("spin") and m.get("print") and m.get("movers") == 2,
                f"{where}: Farm {k} como âncora (Model3D, Anchor), {m.get('parts')} peças sem colisão ({m.get('solid')} colidem), "
                f"base e corpo quase invisíveis {m.get('structure')}/2 ({m.get('decor')} enfeites), Rolo e Nota no pivô "
                f"{m.get('movers')}/2, Spin {m.get('spin')}, Print {m.get('print')}")
        m = t.get("mint")
        if m:
            seen27.add("Farm")
            row(m.get("present") and not m.get("old") and m.get("parts", 0) > 5 and m.get("solid") == 0 and m.get("decor") == 0
                and m.get("structure") == m.get("bodiesWant") and m.get("bodiesWant", 0) > 0 and m.get("anchor") and m.get("level"),
                f"{where}: {m.get('name')} sem colisão ({m.get('parts')} peças, {m.get('solid')} colidem), o corpo que não se atravessa "
                f"{m.get('structure')}/{m.get('bodiesWant')} ({m.get('decor')} enfeites), âncora invisível {m.get('anchor')}, o nível certo "
                f"para a tela {m.get('level')}, máquina antiga {m.get('old')}")
        e = t.get("tread")
        if e:
            seen27.add("Esteira")
            row(e.get("present") and e.get("solid") == 0 and e.get("structure") == 2 + (e.get("bodiesWant") or 0) and e.get("decor") == 0
                and e.get("signPoint")
                and e.get("bodies") == e.get("bodiesWant"),
                f"{where}: {e.get('name')} sem colisão ({e.get('solid')} colidem), lona, painel e corpo quase invisíveis {e.get('structure')} "
                f"({e.get('decor')} enfeites), o corpo que não se atravessa {e.get('bodies')}/{e.get('bodiesWant')}, SignPoint {e.get('signPoint')}")
            front, wall, faces = e.get("front") or 0, e.get("wall") or 0, e.get("faces") or 0
            off, low, up = math.degrees(math.acos(min(1, faces))), e.get("low") or 0, e.get("up") or 0
            row(front > wall > 0 and off < 1 and up > 0 and low > -0.01 and 0 < (e.get("edge") or 0) <= (e.get("radius") or 0),
                f"{where}: a esteira do lado de fora do muro (a lona a {front:.1f} do meio do terreno, o muro a {wall:.1f}), quem corre olha reto "
                f"para o centro da praça ({off:.2f} grau de erro) e o que colide cabe no palco de {up:.1f} de altura ({e.get('edge') or 0:.1f} de "
                f"{e.get('radius') or 0:.1f}; a parte mais baixa em {low:.2f})")
    for name in ("Muralha", "Farm", "Esteira"):
        if name not in seen27:
            info(f"Models3D sem {name} no servidor: a troca da Task 27 não foi conferida")
    good = [r for r in result["plots"] if "err" not in r and r["vault"] and r["door"] and r["gate"]]
    sizes = [r["parts"] for r in result["plots"] if "parts" in r]
    row(len(good) == len(result["plots"]) and len(good) > 0,
        f"PlotBuilder: {len(good)} de {len(result['plots'])} montagens com cofre, porta e portão certos"
        + (f" ({min(sizes)} a {max(sizes)} peças)" if sizes else ""))
    f = result["fake"]
    errors = {k: v for k, v in f.items() if isinstance(v, str) and v.startswith("ERRO")}
    row(not errors, "jogador falso: nenhuma função do caminho de dados deu erro" + (f": {errors}" if errors else ""))
    row(isinstance(f.get("offlineVault"), (int, float)) and f["offlineVault"] >= 37.5,
        f"Economy.OnLoaded: farm offline aplicada (cofre {f.get('offlineVault')})")
    row(f.get("rankingFolder") is True and f.get("weekEarned") == int(f["offlineVault"] - 37.5 + 1e-6),
        f"ranking: ligado com o store de conferência, e o cofre parado contou no ganho da semana ({f.get('weekEarned')})")
    row(isinstance(f.get("tutorialAttr"), (int, float)), f"Tutorial.OnLoaded: atributo Tutorial = {f.get('tutorialAttr')}")
    row(f.get("index") and f.get("built") and f.get("owner") and f.get("collectPrompt") and f.get("invasionPrompts", 0) >= 2,
        f"Plots.Assign: terreno {f.get('index')}, Built, Owner, prompt de recolher e {f.get('invasionPrompts')} prompts de invasão")
    row(f.get("snapshotMissing") == [] and f.get("snapshotPlot") == f.get("index"),
        "Economy.Snapshot com todas as chaves do StateSnapshot" + (f" (faltam {f.get('snapshotMissing')})" if f.get("snapshotMissing") else ""))
    row(f.get("cooldowns") is True and f.get("vaultLocked") is False and isinstance(f.get("shieldLeft"), (int, float))
        and f.get("carrying") is False,
        f"Shops.Cooldowns vazio, Invasion.VaultLocked false, ShieldLeft {f.get('shieldLeft')}, Carry.IsCarrying false")
    row(isinstance(f.get("signVault"), (int, float)), f"placa do terreno acompanha o cofre (atributo Vault = {f.get('signVault')})")
    row(f.get("rebuilt") is True and f.get("released") is True, "Plots.Rebuild depois da compra e Plots.Release na saída")
    row(f.get("gateMax") == f.get("gateWant") and f.get("gateHP") == f.get("gateWant") and f.get("gateOpen") is not True,
        f"portão do cercado novo com vida cheia pelo laço do Invasion (HP {f.get('gateHP')}/{f.get('gateMax')}, "
        f"esperado {f.get('gateWant')}); segurança na placa {f.get('security')}")
    row(f.get("vaultAdded") == 10 and f.get("vaultCapped") is True and f.get("vaultFull") == 0,
        f"cofre cheio: AddVault devolve o que coube ({f.get('vaultAdded')} de 100; cheio: {f.get('vaultFull')})")
    tr = f.get("tread") or {}
    row(tr.get("exists") is True and tr.get("belt") is True and tr.get("screen") is True and not tr.get("err"),
        "esteira: o Treadmill ligou e a esteira do terreno do dono falso (o Built refeito) tem a lona ancorada e a tela "
        f"TreadmillScreen da Console na face +X da placa ScreenBoard, sem colisão (lona {tr.get('belt')}, tela {tr.get('screen')})"
        + (f": {tr.get('err')}" if tr.get("err") else ""))
    fill, rate, every = tr.get("fill") or 0, tr.get("rate") or 0, tr.get("every") or 0
    want, slack = 2 * fill * rate, every * fill * rate
    gain = tr.get("gain")
    row(isinstance(gain, (int, float)) and fill > 0 and rate > 0 and abs(gain - want) <= slack + 1e-6 and tr.get("level") == 0,
        f"esteira: o dono falso correndo 2 s na lona (Treadmill.Step a cada {every} s, {tr.get('steps')} passos, "
        f"{tr.get('seconds') or 0:.2f} s) ganha {gain if gain is None else round(gain, 3)} de barra (esperado {want:g} ± {slack:g}: "
        f"2 × FillPerSecond {fill:g} × taxa {rate:g} da esteira {tr.get('tier')}, ± 1 passo)")
    row(tr.get("runAttr") is True and tr.get("beltSpeed") == 0,
        f"esteira rolante: correndo, o modelo avisa que rola (Running {tr.get('runAttr')}: as telas rolam a lona) e o servidor não "
        f"empurra ninguém ({tr.get('beltSpeed')})")
    row(tr.get("stillGain") == 0 and tr.get("stillAttr") is False,
        f"esteira: parado em cima da lona, nada enche ({tr.get('stillGain')}) e ela para (Running {tr.get('stillAttr')})")
    told = fill  # 1 s na esteira 3 do dono falso
    row(isinstance(tr.get("toldGain"), (int, float)) and abs(tr["toldGain"] - told * rate) < 1e-6 and tr.get("toldAttr") is True
        and tr.get("staleGain") == 0 and tr.get("junkGain") == 0,
        f"esteira: a tela dele avisa que corre (o MoveDirection não chega ao servidor): 1 s enche {tr.get('toldGain')}; aviso vencido "
        f"({tr.get('staleGain')}) ou estragado ({tr.get('junkGain')}) não enche")
    row(tr.get("otherBelt") is True and tr.get("otherGain") == 0 and tr.get("otherSave") == 0 and tr.get("otherBelts") is False
        and not tr.get("otherErr"),
        f"esteira: correndo na lona de outro dono (2º dono falso) não enche ({tr.get('otherGain')}; a dele {tr.get('otherSave')}) "
        f"e nenhuma lona rola ({tr.get('otherBelts')})" + (f": {tr.get('otherErr')}" if tr.get("otherErr") else ""))
    row(tr.get("training") is True and tr.get("stillTraining") is False and tr.get("otherTraining") is False,
        f"esteira: treinando (não leva nem dá golpe) só quem corre na própria ({tr.get('training')}); parado em cima dela "
        f"({tr.get('stillTraining')}) ou na de outra pessoa ({tr.get('otherTraining')}), não")
    row(tr.get("guest") is True,
        f"esteira: quem sobe na de outra pessoa lê de quem ela é, um aviso só (TREAD_OTHER, {tr.get('guests')} em 2 passos)")
    up_bar = tr.get("upBar")
    row(tr.get("upLevel") == 1 and isinstance(up_bar, (int, float)) and 0 < up_bar < 1 and tr.get("upBase") == 24.6
        and abs((tr.get("upWalk") or 0) - 24.6) < 1e-3 and tr.get("upAttr") == 1 and tr.get("events") == 1 and tr.get("eventTo") is True
        and tr.get("eventLevel") == 1 and tr.get("eventSpeed") == 24.6,
        f"esteira: nível novo no save (nível {tr.get('upLevel')}, sobra {up_bar}), velocidade no personagem pelo "
        f"Economy.applyMovement (BaseWalkSpeed {tr.get('upBase')}, WalkSpeed {tr.get('upWalk')}), atributo Level da tela "
        f"{tr.get('upAttr')} e o Event \"TreadmillLevel\" só para ele ({tr.get('events')} vez: nível {tr.get('eventLevel')}, "
        f"velocidade {tr.get('eventSpeed')})")
    up = tr.get("upStage") or {}
    row(up.get("level") == up.get("want") and up.get("model") == 2 and up.get("told") == 2,
        f"esteira: no nível {up.get('want')} o modelo troca sozinho para a esteira 2 ({up.get('model')}) e a tela dele fica sabendo ({up.get('told')})")
    row(tr.get("attrTier") == tr.get("tier") and tr.get("attrLevel") == 0 and isinstance(tr.get("attrBar"), (int, float))
        and isinstance(gain, (int, float)) and abs(tr["attrBar"] - gain) < 0.01,
        f"esteira: a tela lê o modelo (atributos Tier {tr.get('attrTier')}, Level {tr.get('attrLevel')}, Bar {tr.get('attrBar')})")
    st = f.get("start") or {}
    fast, total = st.get("speed") or 0, st.get("total") or 0
    row(st.get("exists") is True and st.get("err") is False, "começo: o Newcomer ligou e a corrida inteira foi conferida" + (f": {st.get('err')}" if st.get("err") else ""))
    row(st.get("homed") is True and (st.get("faces") or 0) > 0.99 and (st.get("away") or 0) > 0.99,
        f"começo: em casa, quem é novo nasce virado para a rua ({st.get('faces')}, para a praça {st.get('away')})")
    born = st.get("bornAt") or [9, 0]
    row(st.get("born") is True and st.get("bornAgain") is False and born[0] < 0.1 and born[1] > 0.99,
        f"começo: o primeiro boneco nasce na loja, de frente para o caixa, e o segundo não ({st.get('born')}, {st.get('bornAgain')}, {born})")
    row(st.get("gift") == [2, 2, 0, 0], f"começo: a primeira entrega dá um nível da base, uma vez só e sem mexer na carteira ({st.get('gift')})")
    row(24 <= (st.get("calm") or 0) < 25, f"começo: antes do primeiro roubo, o passo de sempre ({st.get('calm')})")
    row(st.get("turbo") is True and st.get("walk") == fast and st.get("base") == fast,
        f"começo: roubou, o turbo liga na hora (WalkSpeed {st.get('walk')}, BaseWalkSpeed {st.get('base')}) e a tela sabe (Turbo {st.get('turbo')})")
    row(st.get("trail") is None and st.get("shown") is True, f"começo: a tela só mostra as notas depois do roubo, na volta para casa (antes {st.get('trail')}, depois {st.get('shown')})")
    row(st.get("early") == 0 and 1 <= (st.get("jumped") or 0) <= 2 and st.get("jumpPaid") == 2 * st["jumped"],
        f"começo: levado da loja até em casa de uma vez, só vale a nota de onde ele está ({st.get('jumped')} nota, ${st.get('jumpPaid')})")
    row(st.get("knocked") == 0, f"começo: tonto não pega nota (${st.get('knocked')})")
    row(st.get("left") == 0 and st.get("paid") == total and st.get("told") is True and st.get("again") == total,
        f"começo: correndo o caminho ele pega todas (faltaram {st.get('left')}) e recebe ${st.get('paid')} de ${total}; voltando por cima, nada de novo (${st.get('again')})")
    row(st.get("carryTurbo") is True and abs((st.get("carryWalk") or 0) - fast * 0.75) < 1e-3,
        f"começo: com o malote o turbo continua (WalkSpeed {st.get('carryWalk')})")
    row(st.get("endTurbo") is True and st.get("endWalk") == st.get("endBase") and 24 <= (st.get("endWalk") or 0) < 25 and st.get("endPaid") == total
        and (st.get("endFaces") or 0) < -0.99,
        f"começo: na primeira entrega o turbo acaba na hora (WalkSpeed {st.get('endWalk')}), nota nenhuma paga mais (${st.get('endPaid')}) e ele nasce virado para a casa ({st.get('endFaces')})")
    row(st.get("quiet") == 0, f"começo: o aviso do fim do turbo não vai para quem já saiu ({st.get('quiet')})")
    p = result["play"]
    row(p.get("guard") and p.get("hit") is True and p.get("knocked") and p.get("anchored"),
        "segurança nocauteado pelo Combat.DamageGuard (Knocked, vida 0, parado)")
    row(p.get("recovered") is True and p.get("unanchored") is True,
        f"segurança de pé de novo depois do tempo caído ({p.get('upAfter', 0):.1f} s, vida cheia, solto)")
    row(p.get("alarmOn") is True and p.get("alarmLight") is True, "Shops.StartAlarm: AlarmOn e a luz do alarme acesa")
    st = p.get("stock") or {}
    row(st.get("round") is True and st.get("endsAttr") is True and st.get("enabled", 0) > 0
        and st.get("full") == st.get("enabled") and st.get("open") == st.get("enabled"),
        f"ShopStock: a rodada do relógio do servidor no RoundEndsAt; {st.get('full')} de {st.get('enabled')} lojas cheias e "
        f"{st.get('open')} abertas (Stock, Closed na loja e no caixa)")
    row(st.get("sign") is True and st.get("signOff") is True and st.get("sameRound") is True and st.get("taken") == 3
        and st.get("extra") is False and st.get("canRob") is False and st.get("closed") is True and st.get("signOn") is True,
        f"estoque na {st.get('shop')}: placa apagada; {st.get('taken')} roubos fecham (Stock 0, Closed, placa e luz vermelha "
        f"acesas), o seguinte e o CanRob recusam")
    row(st.get("reopened") is True, "ShopStock.Refund devolve 1: a loja reabre e a placa apaga")
    air, ground = p.get("knockAir") or {}, p.get("knockGround") or {}
    row(not air.get("err") and air.get("knocked") and air.get("anchored") and abs(air.get("after", 99)) <= 0.3
        and air.get("before", 0) > 5,
        f"nocaute no ar: desceu até o chão antes de ancorar (pé de {air.get('before', 0):+.2f} para {air.get('after', 0):+.2f})"
        + (f": {air.get('err')}" if air.get("err") else ""))
    row(not ground.get("err") and ground.get("knocked") and abs(ground.get("after", 99) - ground.get("before", 0)) < 0.05,
        f"nocaute no chão: não mexe (pé {ground.get('before', 0):+.2f} -> {ground.get('after', 0):+.2f})"
        + (f": {ground.get('err')}" if ground.get("err") else ""))
    row(air.get("upLater") is True, "de pé de novo depois do KnockTime (solto)")
    launch = p.get("launch") or {}
    g, h, ch = launch.get("gravity", 196.2), launch.get("height", 30), launch.get("carryHeight", 8)
    want, want_carry = math.sqrt(2 * g * 30), math.sqrt(2 * g * 8)
    row(not launch.get("err") and h == 30 and ch == 8 and launch.get("cooldown") == 0.5,
        f"Config.Trampoline: altura {h}, com malote {ch}, intervalo {launch.get('cooldown')}" + (f": {launch.get('err')}" if launch.get("err") else ""))
    row(abs((launch.get("speed1") or 0) - want) < 0.01 and abs((launch.get("vy1") or 0) - want) < 0.5,
        f"Trampolines.Launch num R15 falso: velocidade para cima {launch.get('vy1')} (esperado {want:.2f} = raiz(2 g 30), g = {g})")
    row(launch.get("speed2") is None and launch.get("why2") == "cooldown",
        f"Launch no mesmo instante é recusado pelo intervalo (motivo {launch.get('why2')})")
    row(not launch.get("sendErr") and launch.get("launches") == 1 and launch.get("launchTo") is True
        and abs((launch.get("launchSpeed") or 0) - want) < 0.01 and abs((launch.get("launchRead") or 0) - want) < 0.01
        and launch.get("sentRefused") == 0,
        f"o pulo vai à tela de quem pulou: Event \"Launch\" só para ele ({launch.get('launches')} vez), velocidade "
        f"{launch.get('launchSpeed')} lida pela tela como {launch.get('launchRead')}; o recusado não manda nada "
        f"({launch.get('sentRefused')})" + (f": {launch.get('sendErr')}" if launch.get("sendErr") else ""))
    row(launch.get("bounceAll") is True and launch.get("flipTo") is True,
        f"Bounce (o boing) para todos ({launch.get('bounceAll')}) e Flip só para quem pulou ({launch.get('flipTo')})")
    row(abs((launch.get("speed3") or 0) - want) < 0.01, f"Launch de novo depois do intervalo ({launch.get('why3') or 'ok'})")
    row(abs((launch.get("speedCarry") or 0) - want_carry) < 0.01 and abs((launch.get("vyCarry") or 0) - want_carry) < 0.5,
        f"com malote só o pulinho: {launch.get('vyCarry')} (esperado {want_carry:.2f} = raiz(2 g 8))")
    row(launch.get("speedFar") is None and launch.get("whyFar") == "position"
        and launch.get("speedBelow") is None and launch.get("whyBelow") == "position"
        and launch.get("speedNoPad") is None and launch.get("whyNoPad") == "pad",
        f"longe, por baixo e numa peça sem o atributo Trampoline não lança ({launch.get('whyFar')}, {launch.get('whyBelow')}, {launch.get('whyNoPad')})")
    if p.get("lenses"):
        row(p.get("lensOk") == p.get("lenses"), f"lentes das câmeras na frente da câmera apontada ({p.get('lensOk')} de {p.get('lenses')})")
    else:
        info("o lugar publicado não tem lentes (Lens<n>) nas câmeras: não conferidas")
    if p.get("lasers"):
        row(p.get("laserToggles") is True, "lasers da Joalheria ligam e desligam (atributo On)")
    else:
        info("o lugar publicado não tem Lasers na Joalheria: lasers não conferidos")
    fb = p.get("feedback") or {}
    row(fb.get("exists") is True and fb.get("stars0") and fb.get("why0") == "FEEDBACK_STARS" and fb.get("stars6")
        and fb.get("why6") == "FEEDBACK_STARS" and fb.get("text301") and fb.get("whyT") == "FEEDBACK_TEXT",
        f"Feedback: remoto SendFeedback existe e recusa 0 e 6 estrelas e texto de 301 letras "
        f"(motivos {fb.get('why0')}, {fb.get('why6')}, {fb.get('whyT')})")
    ch = p.get("chase") or {}
    row(ch.get("exists") is True and ch.get("on") is True and ch.get("stays") is True and ch.get("off") is False,
        f"Chase: um segurança persegue (Chased {ch.get('on')}), a polícia ainda persegue depois dele parar ({ch.get('stays')}), "
        f"ninguém persegue (desliga: {ch.get('off')})")
    po = p.get("police") or {}
    z = po.get("zones") or {}
    row(po.get("exists") is True and po.get("total") == 9 and z.get("2") == 1 and all(z.get(k) == 2 for k in ("3", "4", "5", "6"))
        and z.get("1") is None and po.get("unsafe") == 0 and po.get("bad") == 0,
        f"Polícia: {po.get('total')} policiais (zona 2: {z.get('2')}, 3: {z.get('3')}, 4: {z.get('4')}, 5: {z.get('5')}, "
        f"6: {z.get('6')}, zona 1: {z.get('1')}), {po.get('unsafe')} em lugar seguro, {po.get('bad')} sem IsGuard/Kind Policial")
    row(po.get("spot") is True and po.get("chasing") is True and po.get("chased") is True and po.get("attacker") is True,
        f"Polícia persegue o carregador a 30 studs na zona 3 (Chasing {po.get('chasing')}, Chased {po.get('chased')}); "
        f"quem bate nele vira o alvo ({po.get('attacker')})")
    row(po.get("rechased0") is True and po.get("gaveUp") is True and po.get("chasedOff") is True and po.get("knocked") is False
        and po.get("backLane") is True,
        f"Polícia: perseguindo (antes {po.get('rechased0')}), o carregador vai para a praça: o policial desiste (Chasing desligou "
        f"{po.get('gaveUp')}, Chased desligou {po.get('chasedOff')}) e volta para a pista ({po.get('backLane')})")
    row(po.get("rechased1") is True and po.get("vanished") is True and po.get("rechased2") is True and po.get("removed") is True
        and po.get("errors") == 0,
        f"Polícia: alvo some (perseguia antes: {po.get('rechased1')}; sem aviso {po.get('vanished')}; de novo: {po.get('rechased2')}, "
        f"OnPlayerRemoving {po.get('removed')}) e o Output fica sem erro da Police ({po.get('errors')})")
    rc = p.get("recover") or {}
    sh, pl, gd, iv = rc.get("shop") or {}, rc.get("plain") or {}, rc.get("guard") or {}, rc.get("inv") or {}
    row(rc.get("exists") is True and not rc.get("err") and sh.get("given") and sh.get("hit") and not sh.get("carrying") and sh.get("floor") == 0
        and sh.get("note") == "POLICE_RECOVERED" and (sh.get("log") or {}).get("ev") == "policia_recuperou" and (sh.get("log") or {}).get("v") == 300,
        f"Polícia recupera o malote do assalto: nocaute com by police, nada no chão ({sh.get('floor')}), aviso {sh.get('note')}, evento {sh.get('log')} ({rc.get('err')})")
    row(iv.get("hit") and iv.get("floor") == 0 and rc.get("vault") == 900 and rc.get("vnote") == "MALOTE_RETURNED" and iv.get("note") == "POLICE_RECOVERED",
        f"Polícia recupera o malote da invasão: o cofre da vítima subiu {rc.get('vault')}, ela ganhou o aviso {rc.get('vnote')}, nada no chão ({iv.get('floor')})")
    late, it = rc.get("late") or {}, rc.get("item") or {}
    row(rc.get("taken") is True and it.get("hit") and it.get("floor") == 0 and it.get("note") == "POLICE_RECOVERED_ITEM"
        and rc.get("itemTaken") is False and rc.get("itemPrompt") is True and rc.get("again") is False and (it.get("log") or {}).get("ev") == "policia_recuperou",
        f"Polícia recupera o item: ele volta para a vitrine (Taken {rc.get('itemTaken')}, prompt {rc.get('itemPrompt')}), nada no chão ({it.get('floor')}), "
        f"aviso {it.get('note')}, devolver de novo recusado ({rc.get('again')})")
    row(late.get("hit") and late.get("floor") == 0 and late.get("note") == "POLICE_RECOVERED_ITEM" and rc.get("lateTaken") is True,
        f"Polícia recupera o item na rodada errada: ele só some, a vitrine continua sem ele (Taken {rc.get('lateTaken')}), nada no chão ({late.get('floor')})")
    row(pl.get("hit") and pl.get("floor") == 1 and pl.get("note") == "MALOTE_LOST" and pl.get("log") is None
        and gd.get("floor") == 1 and gd.get("note") == "MALOTE_LOST",
        f"Nocaute sem a polícia continua igual: o malote cai no chão ({pl.get('floor')}, {gd.get('floor')}) com o aviso {pl.get('note')}, sem evento da polícia")
    doors = p.get("doors") or {}
    built = result.get("doorsBuilt") or []
    if built:
        info(f"o lugar publicado não tem a porta da frente em {', '.join(sorted(built))}: montada na sessão pelo gerador de agora")
    row(doors.get("exists") is True and doors.get("found") == doors.get("shops") and doors.get("prompts") == doors.get("shops"),
        f"ShopDoors: porta da frente em {doors.get('found')} de {doors.get('shops')} lojas, {doors.get('prompts')} com o "
        "DoorPrompt (8 studs, sem segurar, PROMPT_DOOR_OPEN)")
    if doors.get("exists") and doors.get("found"):
        where = f"porta do {doors.get('id')}"
        c, i, again, o = doors.get("closed") or {}, doors.get("inward") or {}, doors.get("closedAgain") or {}, doors.get("outward") or {}
        row(c.get("open") is False and c.get("hits") == 4 and c.get("solid") == 2 and c.get("key") == "PROMPT_DOOR_OPEN",
            f"{where} fechada: os 4 raios no vão batem no Panel e as 2 folhas colidem ({c})")
        if doors.get("swapped") == 2:
            info(f"{where}: as 2 folhas trocadas pelo modelo PortaLojaFolha (Swaps)")
        else:
            info(f"{where}: {doors.get('swapped')} folhas trocadas pelo modelo (o Models3D da sessão não tem o PortaLojaFolha?)")
        tips, degs = i.get("tip") or [0, 0], i.get("deg") or [0, 0]
        row(doors.get("openNow") is True and i.get("open") is True and i.get("hits") == 0 and i.get("hitsAny") == 0
            and i.get("solid") == 0 and i.get("key") == "PROMPT_DOOR_CLOSE" and min(tips) > 5 and all(abs(d - 95) < 2 for d in degs),
            f"{where}: Toggle de fora abre para dentro ({degs[0]:.1f} e {degs[1]:.1f} graus, a ponta {tips[0]:.1f} e "
            f"{tips[1]:.1f} para dentro), o vão livre e as folhas sem colisão, prompt PROMPT_DOOR_CLOSE ({i})")
        row(isinstance(doors.get("rigid"), (int, float)) and doors["rigid"] < 1e-3 and doors.get("parts", 0) >= 3,
            f"{where}: a folha gira inteira, {doors.get('parts')} peças (Panel, Hinge, Anchor"
            + (", o modelo 3D" if doors.get("swapped") else "") + f") no frame da dobradiça (desvio {doors.get('rigid')})")
        row(again.get("open") is False and again.get("hits") == 4 and again.get("solid") == 2 and again.get("key") == "PROMPT_DOOR_OPEN"
            and again.get("back", 99) < 1e-3,
            f"{where}: Toggle de novo fecha: no lugar de antes, colide e prompt PROMPT_DOOR_OPEN ({again})")
        otips = o.get("tip") or [0, 0]
        row(o.get("open") is True and max(otips) < -5 and o.get("hitsAny") == 0,
            f"{where}: Toggle de dentro abre para fora (a ponta {otips[0]:.1f} e {otips[1]:.1f})")
        a = doors.get("auto") or {}
        row(a.get("closed") is True and a.get("solid") == 2 and a.get("seconds", 99) < 3,
            f"{where}: aberta sem ninguém perto fecha sozinha (AutoClose 1 s na sessão: fechou em {a.get('seconds', 0):.1f} s)")
        row(doors.get("heldOpen") is True and doors.get("closedLater") is True,
            "ShopDoors.Step: um jogador a até AutoCloseRadius segura a porta aberta; longe, fecha depois de AutoClose")
        row(doors.get("tutorialDone") is False and doors.get("tutorialOpen") is True and doors.get("tutorialInward", 0) > 5,
            f"tutorial: quem está nos passos 1 a 3 abre a porta da Pastelaria chegando perto (a TutorialReach; para dentro: "
            f"{doors.get('tutorialInward', 0):.1f}); quem terminou, não")
        push = doors.get("push") or {}
        row(push.get("first") == push.get("want") and push.get("second") == 0 and push.get("open") is True,
            f"ShopDoors.PushFor: fechada abre e devolve {push.get('first')} (PushDelay {push.get('want')}); aberta, {push.get('second')}")
        g = doors.get("guard") or {}
        if g.get("found"):
            row(not g.get("err") and not g.get("hitErr") and g.get("closedBefore") and g.get("opened") and g.get("waiting")
                and g.get("walksAgain"),
                f"segurança do Quiosque perseguindo empurra a porta fechada (abriu em {g.get('after', 0):.2f} s), fica parado e "
                f"depois volta a andar ({g})")
        else:
            info("sem segurança do Quiosque na sessão: o empurrão da porta não foi conferido")
    ls = p.get("lootset") or {}
    row(ls.get("n") == 26 and ls.get("hacked") == 5 and ls.get("bad") == 0 and ls.get("wrongAbsent") == 0,
        f"itens das vitrines: {ls.get('n')} de 26 com prompt, Hold (ou o hacker, em {ls.get('hacked')}) e luz da raridade ({ls.get('bad')} errados); "
        f"{ls.get('absent')} Lendário(s) fora desta rodada escondidos, {ls.get('wrongAbsent')} fora do lugar")
    lt = p.get("loot") or {}
    row(lt.get("given") and lt.get("given2") and lt.get("carrying") == 750 and lt.get("dropAttrs") and not lt.get("err")
        and (not lt.get("hasModel") or (lt.get("backItem") and lt.get("dropItem") and 0 < lt.get("backSize", 0) <= lt.get("maxSize", 0) + 0.05)),
        f"item roubado: Give, costas com o item (modelo {lt.get('hasModel')}, lado {lt.get('backSize')}), Drop com Kind/Item/Rarity/Amount ({lt})")
    row(lt.get("delivered") and lt.get("loot") == 1 and lt.get("wallet") == 750 and lt.get("item") == "Coxinha" and lt.get("rarity") == "Raro",
        f"item roubado entregue: Stats.Loot {lt.get('loot')}, carteira +{lt.get('wallet')}, Delivered com item {lt.get('item')} e raridade {lt.get('rarity')}")
    z = p.get("zipline") or {}
    if result.get("ziplineBuilt"):
        info("o lugar publicado não tem a Tirolesa: montada na sessão pelo gerador de agora (world.build_zipline)")
    row(z.get("exists") is True and z.get("prompt") is True and not z.get("err"),
        "Zipline ligou e a Tirolesa tem o ZiplinePrompt (PROMPT_ZIPLINE, sem segurar)" + (f": {z.get('err')}" if z.get("err") else ""))
    if z.get("exists"):
        row(z.get("swapped") is True, "as duas torres da tirolesa trocadas pelos modelos TorreTirolesa e TorreTirolesaBaixa (Swaps)")
        hy, foot = z.get("hillY"), z.get("towerFoot", 0)
        row(hy is not None and abs(hy - (foot + 0.1)) <= 0.15 and z.get("hillMat") == "Grass",
            f"o morro no terreno: grama embaixo das 4 pernas da torre alta, a mais baixa em {hy} (o pé da torre em {foot:.2f}, "
            "0,1 enterrado)")
        sy, ly = z.get("sandY"), z.get("landingY", 0)
        row(sy is not None and abs(sy - ly) <= 0.15 and z.get("sandMat") == "Sand",
            f"onde se cai: areia seca em {sy} (o Landing em {ly:.2f}, material {z.get('sandMat')})")
        row(z.get("ok1") is True and z.get("ok2") is False and z.get("why2") == "riding" and z.get("riding") is True,
            f"Zipline.Ride num R15 falso começa, e outra descida no meio desta é recusada ({z.get('why1')}, {z.get('why2')})")
        row(not z.get("give") and z.get("giveWhy") == "ZIPLINE_RIDING" and not z.get("carrying"),
            f"descendo, o Carry.Give recusa o malote ({z.get('giveWhy')}): nenhum malote anda no cabo")
        row(abs(z.get("startOff", 99)) < 0.05 and z.get("align") is True and z.get("turn") is True and z.get("handle") is True
            and z.get("platform") is True and z.get("attr") is True and 0.2 < z.get("midK", 0) < 0.8 and z.get("midOff", 99) < 0.05,
            f"no meio: AlignPosition rígido na linha do cabo (fração {z.get('midK', 0):.2f}, fora da linha {z.get('midOff', 99):.3f}), "
            "AlignOrientation, roldana, PlatformStand e o atributo Zipline")
        row(z.get("landDist", 99) < 0.2 and abs(z.get("feetY", 99)) < 0.3 and z.get("ridingAfter") is False and z.get("left") == 0
            and z.get("platformAfter") is False and z.get("attrAfter") is None,
            f"no fim (Config.Zipline.Time): de pé na areia (a {z.get('landDist', 99):.2f} do Landing, o pé a "
            f"{z.get('feetY', 99):+.2f}), solto e tudo limpo ({z.get('left')} restos)")
        row(z.get("okCool") is False and z.get("whyCool") == "cooldown" and z.get("okFar") is False and z.get("whyFar") == "far",
            f"logo depois recusa pelo intervalo ({z.get('whyCool')}); na areia, longe do prompt ({z.get('whyFar')})")
        row(z.get("okCarry") is False and z.get("whyCarry") == "carrying" and z.get("okKnocked") is False and z.get("whyKnocked") == "knocked",
            f"com malote e tonto não desce ({z.get('whyCarry')}, {z.get('whyKnocked')})")
        row(z.get("okDie") is True and z.get("dieRiding") is False and z.get("dieLeft") == 0,
            f"morreu no meio do caminho: solto e limpo ({z.get('dieLeft')} restos)")
        row(z.get("okLeave") is True and z.get("leaveRiding") is False and z.get("leaveLeft") == 0 and z.get("leavePlatform") is False,
            f"saiu do jogo no meio do caminho (OnPlayerRemoving): solto e limpo ({z.get('leaveLeft')} restos)")
        row(z.get("okKnock") is True and z.get("knockRiding") is False and z.get("knockLeft") == 0 and z.get("knockAnchored") is True
            and z.get("knockDrop", 0) > 3,
            f"nocauteado no meio do caminho: a tirolesa solta e limpa, e o Combat desce {z.get('knockDrop', 0):.1f} studs até o chão "
            "embaixo do cabo e ancora")
    swap_rows(result.get("swaps"), HITBOX_FAMILY_COUNT, row, info)
    logs = result["logs"]
    for entry in logs:
        lines.append(f"log   {entry['kind']}: {entry['text']}")
    row(not logs, f"Output sem erro nem aviso ({len(logs)} mensagens)")
    return lines, bad


def check_specs(result):
    """As linhas da corrida dos specs: um `ok`/`FALHOU` por spec que falhou, o total e o Output do Roblox."""
    lines = []
    bad = 0

    def row(ok, text):
        nonlocal bad
        lines.append(("ok    " if ok else "FALHOU ") + text)
        if not ok:
            bad += 1

    failed_specs = [s for s in result["specs"] if s["count"] > 0]
    for s in failed_specs:
        row(False, f"spec {s['name']} no Roblox: {s['count']} falhas {s['errors']}")
    row(len(result["specs"]) >= 10 and not failed_specs,
        f"specs puros dentro do Roblox: {len(result['specs']) - len(failed_specs)} de {len(result['specs'])} ok ("
        + ", ".join(s["name"] for s in result["specs"]) + ")")
    # (o jail_spec faz um passo da cadeia falhar para ver se a pessoa sai mesmo assim: o aviso dele diz "de propósito")
    logs = [entry for entry in result["logs"] if "de propósito" not in entry["text"]]
    for entry in logs:
        lines.append(f"log   {entry['kind']}: {entry['text']}")
    row(not logs, f"Output sem erro nem aviso na corrida dos specs ({len(logs)} mensagens)")
    return lines, bad


def sized(scripts):
    """[(nome, script)] -> (linhas com o tamanho de cada um, nomes dos que passam de SIZE_LIMIT, ou de SENT_LIMIT já compactados)."""
    lines, over = [], []
    for name, script in scripts:
        size, sent = len(script.encode("utf-8")), len(luau_exec.pack(script).encode("utf-8"))
        lines.append(f"info  script da corrida {name}: {size} bytes, vão {sent} de {SENT_LIMIT} (limite do Open Cloud: 1048576)")
        if size > SIZE_LIMIT or sent > SENT_LIMIT:
            over.append((name, size))
    return lines, over


def run_one(name, script, timeout):
    """Manda um script; devolve o resultado em JSON, ou None (e imprime o motivo) se a tarefa não completou."""
    state, results, error, logs = luau_exec.run(script, timeout=timeout, wait=300)
    if state != "COMPLETE" or not results:
        print(f"corrida {name}: tarefa:", state, json.dumps(error, ensure_ascii=False) if error else "")
        if logs:
            print(json.dumps(logs, ensure_ascii=False)[:4000])
        return None
    text = results[0]
    if text.startswith("zstd:"):  # resposta grande: veio compactada (screens_check)
        import base64
        import zstandard
        text = zstandard.ZstdDecompressor().decompress(base64.b64decode(text[5:]), max_output_size=64 << 20).decode("utf-8")
    return json.loads(text)


def main():
    parts = build_specs_scripts()
    names = ["dos specs" + (f" ({k + 1} de {len(parts)})" if len(parts) > 1 else "") for k in range(len(parts))]
    scripts = [("das conferências", build_checks_script())] + list(zip(names, parts))
    if "--script" in sys.argv:
        which = slice(0, 1) if "--checks" in sys.argv else slice(1, None) if "--specs" in sys.argv else slice(None)
        for name, script in scripts[which]:
            print(f"-- === corrida {name} ===")
            print(script)
        return 0
    size_lines, over = sized(scripts)
    print("\n".join(size_lines))
    if over:
        for name, size in over:
            print(f"FALHOU o script da corrida {name} tem {size} bytes, acima de {SIZE_LIMIT}: o Open Cloud o recusaria "
                  "(limite 1 MiB); tire peso dessa corrida")
        return 1
    # uma depois da outra (o limite de taxa do Open Cloud)
    result = run_one(scripts[0][0], scripts[0][1], "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    ok = sum(1 for x in lines if x.startswith("ok"))
    print("\n".join(lines))
    whole = {"specs": [], "logs": []}
    for name, script in scripts[1:]:
        one = run_one(name, script, "120s")
        if one is None:
            print(f"\n{ok} ok, {bad + 1} falharam (a corrida {name} não completou)")
            return 1
        whole = {key: whole[key] + one[key] for key in whole}
    lines, spec_bad = check_specs(whole)
    print("\n".join(lines))
    ok += sum(1 for x in lines if x.startswith("ok"))
    bad += spec_bad
    print(f"\n{ok} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
