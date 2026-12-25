#!/usr/bin/env python3
"""
Confere a rua de cada zona e a noite mais viva (builder/ruas.py) e as lixeiras e os carros parados no tamanho do boneco (builder/carros.py,
props.BIN_HIDE) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/rua_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/rua_check.py --script   # só imprime o script Luau que seria enviado

O NightLights, o ZoneLight e o Weather são os DE VERDADE num ModuleScript (o jogador local vira uma tabela com um corpo de mentira, a câmera
uma tabela e o laço de quadros o Heartbeat da sessão); as peças novas vêm do gerador de agora (o lugar publicado ainda não tem). Confere:
  1. as poças de luz: apagadas de dia, acesas de noite, também com "gráficos baixos" (os PointLights dos postes apagam); as duas imagens de
     cada peça caem embaixo dos dois postes (a conta usa o tamanho da face que o Roblox dá: o X da imagem no X do mapa);
  2. o letreiro das lojinhas: as letras acendem num tom mais fundo (NightTone) e voltam à cor de dia;
  3. os vagalumes: só no Bairro e só de noite, numa caixa baixa perto do chão; de dia as folhas; no Natal a neve; com "gráficos baixos", menos;
  4. o céu: o Roblox aceita a lua do jogo, o tamanho dela e as estrelas;
  5. a lixeira do esconderijo e os 4 carros comuns, com os modelos enviados e o Swaps de verdade: crescem com o Model3DScale, chegam na altura
     certa perto do boneco e ficam dentro da colisão; a tampa da lixeira tem o gonzo onde o EscapeFX gira;
  6. as plaquinhas novas em português e em inglês;
  7. nenhum erro nem aviso no LogService.
Não exercitado: como a luz, a lua e os vagalumes aparecem na tela (a sessão não desenha), nem um celular de verdade.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import build  # noqa: E402  (o build põe a pasta avenida/tools no caminho: o rbxlx vem de lá)
import carros  # noqa: E402
import common  # noqa: E402
import game_check  # noqa: E402
import luau_exec  # noqa: E402
import props  # noqa: E402
import ruas  # noqa: E402
import world  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
PLAYER = ("local player = Players.LocalPlayer", "local player = _G.RuaTestPlayer")
SWAP = {
    "NightLights": [PLAYER],
    "ZoneLight": [PLAYER],
    "Weather": [PLAYER, ("local camera = Workspace.CurrentCamera", "local camera = _G.RuaTestCamera"),
                ("RunService.RenderStepped:Connect(", "RunService.Heartbeat:Connect(")],
}
MODELS = ("LixeiraEsconde", "CarroHatch", "CarroPicape", "CarroSeda", "CarroVelho")
TEXTS = ("STREET_LOST_FLIP", "STREET_SHADE", "STREET_CARAMELO")
BODY_HEIGHT = 5.3  # o boneco R15 de sempre


def client_source(name):
    src = game_check.read(os.path.join(CLIENT, name + ".luau"))
    for old, new in SWAP[name]:
        if src.count(old) != 1:
            raise SystemExit(f"{name}.luau: '{old}' não achado uma vez só (atualize o rua_check.py)")
        src = src.replace(old, new)
    return src


def walk(inst):
    yield inst
    for c in inst.children:
        yield from walk(c)


def pieces():
    """As peças que vão para a sessão, tiradas do mapa montado agora: uma poça de cada zona, a fachada de uma lojinha (só os atributos) e uma
    âncora de cada modelo que cresceu. As imagens que ainda não foram enviadas usam o ID de uma que já foi (o Roblox não reclama)."""
    ids = build.read_asset_ids()
    ready = next(iter(ids.values()))
    ids = {ruas.POOL["image"]: ready, ruas.SKY["image"]: ready, **ids}
    common.reset()
    tree = [i for root in world.build_world(ids) for i in walk(root)]
    pools = {}
    for i in tree:
        if i.name == "PocaLuz":
            pools.setdefault(int((i.props["CFrame"].p[0] - world.X0) // world.ZL) + 1, i)
    named = {}
    for i in tree:
        name = i.attributes.get("Model3D")
        if name in MODELS:
            named.setdefault(name, i)
    # a fachada de uma lojinha: os arcos, os letreiros, a roda-gigante e o Banco também têm NightTone, cada um no seu tom
    front = next(i for i in tree if "NightTone" in i.attributes and i.attributes.get("Model3D", "").startswith("Fachada"))
    sky = build.sky_inst(ids)
    # os postes de todas as zonas: na divisa, a poça junta o último poste de uma com o primeiro da outra
    every = [(x, side) for n in pools for side in (1, -1) for x in ruas.lamp_x(side, n, world.X0 + world.ZL * (n - 1))]
    lamps = {n: every for n in pools}
    return pools, named, front, sky, lamps


def build_script():
    pools, named, front, sky, lamps = pieces()
    sky_props = {k: v for k, v in sky.props.items() if k in ("MoonAngularSize", "StarCount", "CelestialBodiesShown")}
    moon = sky.props["MoonTextureId"].url
    tone = {k: v for k, v in front.attributes.items() if k.startswith("Night") or k == "Model3D"}
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in SWAP]),
        "local POOLS = { " + ", ".join(f"[{n}] = " + lua_tree(p) for n, p in sorted(pools.items())) + " }",
        "local ANCHORS = { " + ", ".join(f"{n} = " + lua_tree(a) for n, a in sorted(named.items())) + " }",
        "local LAMPS = { " + ", ".join(f"[{n}] = {{ " + ", ".join(f"{{ {x!r}, {s} }}" for x, s in rows) + " }" for n, rows in sorted(lamps.items())) + " }",
        "local TONE = { " + ", ".join(f"[{json.dumps(k)}] = {game_check.lua_value(v)}" for k, v in sorted(tone.items())) + " }",
        "local SKY = { " + ", ".join(f"{k} = {game_check.lua_value(v)}" for k, v in sorted(sky_props.items())) + f", MoonTextureId = {json.dumps(moon)} }}",
        "local TEXTS = { " + ", ".join(json.dumps(k) for k in TEXTS) + " }",
        BODY,
    ])


def lua_tree(inst):
    """game_check.lua_inst, com a imagem (Content) como texto."""
    from rbxlx import Content

    def plain(i):
        for k, v in list(i.props.items()):
            if isinstance(v, Content):
                i.props[k] = v.url
        for c in i.children:
            plain(c)
        return i

    return game_check.lua_inst(plain(inst))


BODY = r"""
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)
for _, name in { "Shared", "RuaCheck", "Models3D" } do
	local old = ReplicatedStorage:FindFirstChild(name)
	if old then old:Destroy() end
end
for _, old in { ServerScriptService:FindFirstChild("Game"), Workspace:FindFirstChild("RuaTest"), Workspace:FindFirstChild("WeatherClient") } do
	if old then old:Destroy() end
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name, m.Source, m.Parent = item[1], item[2], folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
local Config = require(Shared.Config)
local Strings = require(Shared.Strings)

local function enumItem(current, value)
	for _, item in current.EnumType:GetEnumItems() do
		if item.Value == value then return item end
	end
	return current
end
local function buildNode(node, parent)
	local inst = Instance.new(node.class)
	inst.Name = node.name
	for key, value in node.props do
		inst[key] = if type(value) == "table" and value.token then enumItem(inst[key], value.token) else value
	end
	for key, value in node.attributes do inst:SetAttribute(key, value) end
	for _, child in node.children do buildNode(child, inst) end
	inst.Parent = parent
	return inst
end

local stage = Instance.new("Folder")
stage.Name, stage.Parent = "RuaTest", Workspace

-- o jogador de mentira: os atributos numa pasta, o corpo com a peça que o ZoneLight procura
local attributes = Instance.new("Folder")
local body = Instance.new("Model")
local root = Instance.new("Part")
root.Name, root.Anchored, root.Size, root.Parent = "HumanoidRootPart", true, Vector3.new(2, 2, 1), body
body.Parent = stage
_G.RuaTestPlayer = { Character = body, GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end }
_G.RuaTestCamera = { CFrame = CFrame.new(145, 12, 0) }
local function goTo(x)
	root.CFrame = CFrame.new(x, 3, 0)
	_G.RuaTestCamera.CFrame = CFrame.new(x, 12, 0)
end
local function middle(zone) return Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 0.5) end -- o X do meio de uma zona
goTo(middle(1))

-- 1. as poças do gerador e uma luz de poste (NightLights pega qualquer PointLight com NightLight)
local pools = {}
for n, node in POOLS do pools[n] = buildNode(node, stage) end
-- 2. a fachada de uma lojinha: os atributos do gerador e uma letra do modelo
local shop = Instance.new("Model")
for k, v in TONE do shop:SetAttribute(k, v) end
local clone = Instance.new("Model")
clone.Name = "Model3D"
local letter = Instance.new("Part")
letter.Name, letter.Anchored, letter.Color, letter.Material, letter.Parent = TONE.NightGlow .. "_F5EDE0", true, Color3.fromRGB(245, 237, 224), Enum.Material.SmoothPlastic, clone
clone.Parent = shop
shop.Parent = stage

local Client = makeFolder(ReplicatedStorage, "RuaCheck", CLIENT_SOURCES)
local NightLights, ZoneLight, Weather = require(Client.NightLights), require(Client.ZoneLight), require(Client.Weather)
NightLights.Hold(false)
ZoneLight.Hold(14.5)
NightLights.Start() ZoneLight.Start() Weather.Start()

local lamps = {}
for _, d in Workspace:GetDescendants() do
	if d:IsA("Light") and d:GetAttribute("NightLight") == true then table.insert(lamps, d) end
end
local function lit(list, key)
	local n = 0
	for _, i in list do if i[key] then n += 1 end end
	return n
end
local function look()
	local guis = {}
	for _, p in pools do table.insert(guis, p:FindFirstChildOfClass("SurfaceGui")) end
	local follower = Workspace:FindFirstChild("WeatherClient") and Workspace.WeatherClient:FindFirstChild("WeatherFollower")
	local on, rate = {}, 0
	for _, e in if follower then follower:GetChildren() else {} do
		if e:IsA("ParticleEmitter") and e.Enabled then table.insert(on, e.Name) rate += e.Rate end
	end
	table.sort(on)
	return { pools = lit(guis, "Enabled"), lamps = lit(lamps, "Enabled"), letter = letter.Material.Name, color = letter.Color:ToHex(), weather = table.concat(on, "+"),
		rate = rate, box = follower and { follower.Size.X, follower.Size.Y, follower.Size.Z, follower.CFrame.Y } }
end
out.poolCount, out.lampCount = 0, #lamps
for _ in pools do out.poolCount += 1 end
task.wait(1.2) out.day = look()
NightLights.Hold(true) ZoneLight.Hold(22)
task.wait(0.8) out.night = look()
attributes:SetAttribute("LowGfx", true)
task.wait(0.4) out.low = look()
attributes:SetAttribute("LowGfx", false)
goTo(middle(2)) task.wait(0.9) out.praia = look()
goTo(middle(4)) task.wait(0.9) out.neon = look()
goTo(middle(5)) task.wait(0.9) out.nobre = look()
goTo(middle(1)) task.wait(0.9) out.back = look()
Workspace:SetAttribute("Natal", true)
task.wait(0.4) out.natal = look()
Workspace:SetAttribute("Natal", nil)
NightLights.Hold(false)
task.wait(0.8) out.dawn = look()

-- onde cada imagem cai: a face de cima tem o X da tela no Z da peça (AbsoluteSize diz qual lado é qual) e o Y da tela no -X dela (sem espelhar)
out.spots = {}
for n, p in pools do
	local gui = p:FindFirstChildOfClass("SurfaceGui")
	local rows = {}
	for _, img in gui:GetChildren() do
		local cx, cy = img.Position.X.Scale + img.Size.X.Scale / 2, img.Position.Y.Scale + img.Size.Y.Scale / 2
		local at = p.CFrame:PointToWorldSpace(Vector3.new((0.5 - cy) * p.Size.X, p.Size.Y / 2, (cx - 0.5) * p.Size.Z))
		local best = math.huge
		for _, lamp in LAMPS[n] do best = math.min(best, math.abs(at.X - lamp[1]) + (if math.sign(at.Z) == lamp[2] then 0 else 99)) end
		table.insert(rows, best)
	end
	out.spots[tostring(n)] = { best = rows, face = gui.Face.Name, canvas = { gui.AbsoluteSize.X, gui.AbsoluteSize.Y }, size = { p.Size.X, p.Size.Z } }
end

-- 4. o céu
local sky = Instance.new("Sky")
for k, v in SKY do sky[k] = v end
out.sky = { moon = sky.MoonAngularSize, stars = sky.StarCount, image = sky.MoonTextureId == SKY.MoonTextureId, bodies = sky.CelestialBodiesShown }
sky:Destroy()

-- 5. os modelos enviados, na escala nova, com o Swaps de verdade
local keep = {}
for name in ANCHORS do keep[name] = Config.Models[name] end
Config.Models = keep
local okModels, errModels = pcall(require(GameFolder.Models).Init)
out.modelsInit = okModels and true or tostring(errModels)
local M3 = ReplicatedStorage:FindFirstChild("Models3D")
local Swaps = require(GameFolder.Swaps)
out.models = {}
for name, node in ANCHORS do
	local anchor = buildNode(node, stage)
	local template = M3 and M3:FindFirstChild(name)
	local shown = template and Swaps.Apply(anchor, template)
	local row = { scale = anchor:GetAttribute("Model3DScale"), swapped = shown ~= nil and shown ~= false }
	if shown then
		local ghost, hit = anchor.Anchor, anchor.Hitbox
		local function corners(part, frame, into)
			local s = part.Size / 2
			if part:IsA("Part") and part.Shape == Enum.PartType.Cylinder then -- em pé: o eixo é o X da peça; no chão, a caixa em volta do círculo
				local c = frame:PointToObjectSpace(part.Position)
				table.insert(into, c + Vector3.new(s.Y, s.X, s.Y)) table.insert(into, c - Vector3.new(s.Y, s.X, s.Y))
				return
			end
			for x = -1, 1, 2 do for y = -1, 1, 2 do for z = -1, 1, 2 do
				table.insert(into, frame:PointToObjectSpace(part.CFrame:PointToWorldSpace(Vector3.new(s.X * x, s.Y * y, s.Z * z))))
			end end end
		end
		local function box(list)
			local lo, hi = Vector3.one * 1e9, Vector3.one * -1e9
			for _, v in list do lo, hi = lo:Min(v), hi:Max(v) end
			return { lo.X, lo.Y, lo.Z, hi.X, hi.Y, hi.Z }
		end
		local all, lid, solid = {}, {}, {}
		for _, d in shown:GetDescendants() do
			if d:IsA("BasePart") then
				corners(d, ghost.CFrame, all)
				if string.sub(d.Name, 1, 4) == "Lid_" then corners(d, ghost.CFrame, lid) end
			end
		end
		corners(hit, ghost.CFrame, solid)
		row.shown, row.hit, row.lid = box(all), box(solid), if #lid > 0 then box(lid) else nil
		row.blocks = 0
		for _, d in anchor:GetChildren() do if d:IsA("BasePart") and d.Transparency < 1 then row.blocks += 1 end end
	end
	out.models[name] = row
end
local hinge = Config.FX.Escape.HideShake.Lid.Hinge
out.hinge = { hinge[1], hinge[2], hinge[3] }

-- 6. os textos
out.texts = {}
for _, key in TEXTS do out.texts[key] = { Strings.pt[key] or "", Strings.en[key] or "" } end

task.wait(0.2)
logConn:Disconnect()
stage:Destroy()
return HttpService:JSONEncode(out)
"""


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    day, night, low, dawn = out["day"], out["night"], out["low"], out["dawn"]
    n, lamps = out["poolCount"], out["lampCount"]
    row(n == 5 and lamps >= 20 and day["pools"] == 0 and night["pools"] == n and dawn["pools"] == 0,
        f"as poças de luz acendem de noite e apagam de dia ({day['pools']}, {night['pools']}, {dawn['pools']} de {n})")
    row(day["lamps"] == 0 and night["lamps"] == lamps and low["lamps"] == 0 and low["pools"] == n,
        f"gráficos baixos: as {lamps} luzes dos postes apagam e as poças ficam ({low['lamps']} luzes, {low['pools']} poças)")
    flat = [s for s in out["spots"].values()]
    row(all(len(s["best"]) == 2 and max(s["best"]) < 0.01 and s["face"] == "Top" for s in flat), "cada poça tem duas imagens, uma embaixo de cada poste do par")
    sized = [s for s in flat if s["canvas"][0] > 0]
    if sized:
        row(all(abs(s["canvas"][0] / s["canvas"][1] - s["size"][1] / s["size"][0]) < 0.02 for s in sized),
            f"o X da tela corre pelo Z da peça, como o gerador conta ({[round(v) for v in sized[0]['canvas']]} para {[round(v, 1) for v in sized[0]['size']]})")
    else:
        print("---- a sessão não calcula o tamanho da face (AbsoluteSize 0): o lado da imagem fica para ver no jogo")
    row(day["letter"] == dawn["letter"] == "SmoothPlastic" and night["letter"] == "Neon" and day["color"] == dawn["color"] == "f5ede0"
        and int(night["color"][:2], 16) < 0.75 * 0xF5, f"as letras das lojinhas acendem num tom mais fundo e voltam (#{day['color']} para #{night['color']})")
    box = night["box"]
    row(day["weather"] == dawn["weather"] == "Folhas" and night["weather"] == "Vagalumes" and out["back"]["weather"] == "Vagalumes"
        and [round(v, 2) for v in box] == [80, 6, 80, 4], f"no Bairro, folhas de dia e vagalumes de noite, perto do chão ({day['weather']}, {night['weather']}, caixa {box})")
    row(out["praia"]["weather"] == "" and out["neon"]["weather"] == "" and out["nobre"]["weather"] == "Folhas" and out["natal"]["weather"] == "Neve",
        f"fora do Bairro nada muda, e no Natal neva (Praia '{out['praia']['weather']}', Neon '{out['neon']['weather']}', Nobre '{out['nobre']['weather']}', Natal '{out['natal']['weather']}')")
    row(0 < low["rate"] < night["rate"] <= 6, f"são poucos ({night['rate']:g} por segundo; {low['rate']:g} com gráficos baixos)")
    sky = out["sky"]
    row(sky["image"] and sky["bodies"] and abs(sky["moon"] - ruas.SKY["moon"]) < 0.01 and sky["stars"] == ruas.SKY["stars"], f"o céu aceita a lua do jogo e as estrelas ({sky})")
    row(out["modelsInit"] is True and all(m["swapped"] and m["blocks"] == 0 for m in out["models"].values()) and len(out["models"]) == len(MODELS),
        f"os {len(MODELS)} modelos enviados entram no lugar dos blocos ({out['modelsInit']})")
    for name, m in sorted(out["models"].items()):
        if not m["swapped"]:
            continue
        want = props.BIN_HIDE if name == "LixeiraEsconde" else carros.SCALE
        s, h = m["shown"], m["hit"]
        high = s[4]
        inside = min(s[0] - h[0], s[2] - h[2], h[3] - s[3], h[5] - s[5])
        good = 0.65 * BODY_HEIGHT <= high <= 0.85 * BODY_HEIGHT if name == "LixeiraEsconde" else 0.8 * BODY_HEIGHT <= high <= 1.15 * BODY_HEIGHT
        row(abs(m["scale"] - want) < 1e-6 and good and inside > -0.5 and abs(s[1]) < 0.12,
            f"{name}: escala {m['scale']:g}, {high:.2f} de altura (o boneco tem {BODY_HEIGHT}), {s[3] - s[0]:.2f} por {s[5] - s[2]:.2f} no chão, dentro da colisão (folga {inside:.2f})")
    lid = out["models"]["LixeiraEsconde"].get("lid")
    back, low_edge = (out["hinge"][2] * props.BIN_HIDE, out["hinge"][1] * props.BIN_HIDE)
    row(lid is not None and abs(lid[5] - back) < 0.35 and abs(lid[1] - low_edge) < 0.35,
        f"o gonzo da tampa fica na beira de trás dela (tampa até {lid and round(lid[5], 2)}, gonzo {back:.2f}; altura {lid and round(lid[1], 2)}, gonzo {low_edge:.2f})")
    row(all(pt and en and pt != en for pt, en in out["texts"].values()), f"as plaquinhas nas duas línguas ({' | '.join(v[0] for v in out['texts'].values())!r})")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="120s", wait=180)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
