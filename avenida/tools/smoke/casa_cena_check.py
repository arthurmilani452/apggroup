#!/usr/bin/env python3
"""
Confere a cena de entrar em casa e o salão na tela (HomeScene e HomeInside) num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/casa_cena_check.py                  # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/casa_cena_check.py --dump <a.json>  # também grava a passagem e o letreiro em seis telas, para desenhar

Os módulos são os de avenida/src (a luz, o clima, o som, as travas e a porta rodam de verdade), com o kit da tela ligado, as casas do PlotBuilder
e os modelos que já têm ID. O que só existe na tela de um jogador (o jogador, o quadro, a câmera de sempre, o controle) entra como dublê, e o
"servidor" é o teste: manda o aviso do Effect "Home", espera e põe a pessoa do outro lado, como o Game/Home. Não exercitado: como fica na tela,
o som, a física do corpo andando e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import anim_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

CLIENTS = ("UISound", "Skin", "UIKit", "Juice", "BodyAnim", "ClipCook", "FX", "Alarm", "ZoneLight", "NightLights", "Opening", "CopLights", "Cutscenes", "DoorFX", "Ambience", "Weather", "Wayfinder",
           "HomeInside", "HomeScene", "SceneKit", "ShopAlarmEdge", "LiveBody")
SERVER = ("Registry", "PlotBuilder", "Models")
MODELS = ("Casa1", "Casa2", "Casa3", "Casa4", "Maquina1", "Porta", "TravaVazia", "TravaFerro", "TravaAco", "TravaBlindado", "Cofre", "ItemCoroa", "ItemCetro", "ItemDiamanteGigante", "ItemRelogio")
OUT = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out")
SIZES = ((568, 320), (844, 390), (390, 844), (1024, 768), (1280, 720), (1920, 1080))


def slim(text):
    """Sem os comentários de linha inteira e o recuo: os módulos da tela e os do Shared juntos passam do tamanho que o Open Cloud aceita."""
    text = re.sub(r"\A--\[\[.*?\]\]\n", "", text, flags=re.S)
    rows = (line.strip() for line in text.split("\n"))
    return "\n".join(row for row in rows if row and (not row.startswith("--") or row.startswith(("--[[", "--!"))))


def client_source(name):
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in screens_check.FAKES:
        text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
    if name == "HomeScene":
        swap = screens_check.swap
        text = swap(text, "camera.ViewportSize.X, camera.ViewportSize.Y", "UI.viewport().X, UI.viewport().Y", name)
        text = swap(text, "camera:WorldToViewportPoint(", "_G.Tela.Project(camera, ", name)
        text = swap(text, "s.humanoid:Move(", "_G.Tela.Walk(", name)
        text = swap(text, "s.humanoid.MoveDirection.Magnitude", "_G.Tela.Push", name)
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect") :: UnreliableRemoteEvent', "_G.Tela.Effect", name)
        text = swap(text, "\nreturn HomeScene", "\nHomeScene.Gate, HomeScene.Title = Gate, title\nreturn HomeScene", name)
    return text


def needs(text):
    """Os módulos que um texto pede com require (o último nome dentro dos parênteses)."""
    out = set()
    for m in re.finditer(r"\brequire\(", text):
        depth, k = 1, m.end()
        while depth and k < len(text):
            depth += {"(": 1, ")": -1}.get(text[k], 0)
            k += 1
        names = re.findall(r"\w+", text[m.end():k - 1])
        if names:
            out.add(names[-1])
    return out


def sources():
    clients = [(n, client_source(n)) for n in CLIENTS]
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    shared = dict(screens_check.shared_sources())
    seen, pending = set(), set().union(*(needs(t) for _, t in clients + game)) | {"Config", "HomeLayout", "HomeRules", "HomeSceneRules", "BodyClips", "Locale", "AssetIds", "TrophyRules"}
    while pending:
        name = pending.pop()
        if name in shared and name not in seen:
            seen.add(name)
            pending |= needs(shared[name])
    if "TrophyRules" not in shared:  # a frente da base ainda não chegou: o dublê devolve o que o texto diz (item:acabamento, do mais caro ao mais barato)
        seen.add("TrophyRules")
        shared["TrophyRules"] = TROPHIES
    return [(n, slim(shared[n])) for n in sorted(seen)], [(n, slim(t)) for n, t in game], [(n, slim(t)) for n, t in clients]


TROPHIES = """local T = { Finish = { Ouro = 2, ArcoIris = 3 } }
function T.Top(text, n)
local list = {}
for item, finish in string.gmatch(text, "(%w+):(%d)") do if #list < n then table.insert(list, { Trophy = { Item = item, Rarity = "Lendario", Model = "Item" .. item }, Finish = tonumber(finish), Worth = 1 }) end end
return list
end
return T
"""


def stand_ins():
    """Os salões do Blender de mentira: as peças de cada CasaDentro pelo nome e pelo lugar, do models.json (a malha só existe depois do envio)."""
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        facts = {m["name"]: m for m in json.load(f)}
    homes = {}
    for n in range(1, 5):
        name = "CasaDentro%d" % n
        alone = os.path.join(OUT, name + ".json")  # a frente do cenário ainda não chegou no models.json: a ficha avulsa
        if name not in facts and os.path.exists(alone):
            with open(alone, encoding="utf-8") as f:
                facts[name] = json.load(f)
        if facts.get(name, {}).get("part_centers"):
            homes[n] = [f'{{ "{k}", {x}, {y}, {z} }}' for k, (x, y, z) in facts[name]["part_centers"].items()]
    pairs = ['{ "Pisca_PistaA_FF2020_Neon", 3, 1, -20 }', '{ "Pisca_PistaB_2060FF_Neon", -3, 1, -20 }']  # as luzes em par do sobrado
    return "local HALL: any = { " + ", ".join(homes[4] + pairs if 4 in homes else []) + " }\nlocal HALLS: any = { " + ", ".join(f"[{n}] = {{ {', '.join(rows)} }}" for n, rows in homes.items()) + " }"


STAGE = anim_check.BODY.split("local Client = makeFolder(", 1)[0]

PALCO = r"""
pump:Disconnect()
local Lighting, SoundService, TextService = game:GetService("Lighting"), game:GetService("SoundService"), game:GetService("TextService")
local view = Vector2.new(844, 390)
local bound, RS = {}, _G.Tela.RunService
RS.PreRender = frame
RS.BindToRenderStep = function(_, name, prio, fn) table.insert(bound, { name = name, prio = prio, fn = fn }) table.sort(bound, function(a, b) return a.prio < b.prio end) end
RS.UnbindFromRenderStep = function(_, name) for i = #bound, 1, -1 do if bound[i].name == name then table.remove(bound, i) end end end
local function person(id, name, body)
	local a = Instance.new("Folder")
	return { Character = body, UserId = id, Name = name, DisplayName = name, Parent = true, CameraMaxZoomDistance = 128, CameraMinZoomDistance = 0.5, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return a:GetAttribute(k) end, SetAttribute = function(_, k, v) a:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return a:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end, FindFirstChildOfClass = function() return playerGui end }
end
player, friend = person(1, "Ana", me), person(2, "Mr Binho", other)
_G.Tela.Players.LocalPlayer = player
_G.Tela.Effect = { OnClientEvent = signal() }
_G.Tela.Push = 0
_G.Tela.Project = function(cam, at)
	local rel, tall = cam.CFrame:PointToObjectSpace(at), math.tan(math.rad(cam.FieldOfView / 2))
	if rel.Z >= 0 then return Vector3.new(0, 0, -rel.Z) end
	return Vector3.new(view.X / 2 - rel.X / (rel.Z * tall) * view.Y / 2, view.Y / 2 + rel.Y / (rel.Z * tall) * view.Y / 2, -rel.Z)
end
local walking = Vector3.zero
_G.Tela.Walk = function(way) walking = way end
camera.CameraType, camera.FieldOfView = Enum.CameraType.Custom, 70

local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
require(Shared.Locale).Set("pt")
local Config = require(Shared.Config)
for name in table.clone(Config.Models) do if not table.find(WANTED, name) then Config.Models[name] = nil end end
require(GameFolder.Models).Init()
do local waited = 0 while waited < 25 and not (ReplicatedStorage:FindFirstChild("Models3D") and ReplicatedStorage.Models3D:FindFirstChild("Porta") and ReplicatedStorage.Models3D:FindFirstChild("ItemCoroa") and ReplicatedStorage.Models3D:FindFirstChild("Casa4") and ReplicatedStorage.Models3D:FindFirstChild("Maquina1")) do waited += task.wait(0.2) end end
local UIKit = require(Client.UIKit)
UIKit.viewport = function() return view end
local press = setmetatable({}, { __mode = "k" })
local realButton = UIKit.button
UIKit.button = function(props, text, fn) local b, t = realButton(props, text, fn) press[b] = fn return b, t end
require(Client.Skin).Enable()
local L, HS, W = require(Shared.HomeLayout), Config.Home.Scene, Config.Home.Worlds
local Inside, Scene, Cutscenes, DoorFX, FX = require(Client.HomeInside), require(Client.HomeScene), require(Client.Cutscenes), require(Client.DoorFX), require(Client.FX)
local ZoneLight, Weather, NightLights, Ambience, Wayfinder = require(Client.ZoneLight), require(Client.Weather), require(Client.NightLights), require(Client.Ambience), require(Client.Wayfinder)
local Gate = Scene.Gate
L.Machine = L.Machine or { X = 18.2, Z = -23.5, Yaw = 180, Scale = 0.76 } -- o canto da máquina de dinheiro lá dentro

-- as casas de verdade: a da pessoa é a do nível 4, a do outro é a do nível 1
local Builder = require(GameFolder.PlotBuilder)
local homes = Instance.new("Folder")
homes.Name, homes.Parent = "Homes", Workspace
local HOUSES = { { Owner = 1, House = 4, Pistons = { Ferro = 1, Aco = 1, Blindado = 1 } }, { Owner = 2, House = 1, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } } }
local plots = {}
for i, def in HOUSES do
	local plot = Workspace.Plots["Plot" .. i]
	plots[i] = plot
	if plot:FindFirstChild("Built") then plot.Built:Destroy() end
	local built = Builder.Build(plot, i, { House = def.House, Fence = 0, Farm = 1, Pistons = def.Pistons, Vault = 1000, Treadmill = 0 })
	built.Parent = plot
	built:SetAttribute("LocksOut", 0)
	plot:SetAttribute("Owner", def.Owner)
	plot:SetAttribute("Vault", 0)
	local home = Instance.new("Model")
	home.Name = "Home" .. i
	home:SetAttribute("PlotIndex", i)
	home:SetAttribute("Level", def.House)
	home.Parent = homes
end
player:SetAttribute("Plot", 1)
friend:SetAttribute("Plot", 2)
for _, name in { "AvenidaHud", "AvenidaRoute" } do -- as telas do jogo que a cena esconde e devolve
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.Parent = name, playerGui
end

-- o quadro: o corpo, a câmera de sempre (atrás da pessoa, para onde já olhava), o que está preso no quadro e o resto
local root = me.HumanoidRootPart
local standing = me.Humanoid.HipHeight + root.Size.Y / 2
local FLOOR = Config.PlotLook.FloorTop
local zoom = 12.5
local watch, jumps, lastAt = nil, {}, root.Position
local function base(i) return plots[i].Anchors.CFrame end
local function hall(i) return Inside.Frame(i) end
local function inRound(x, y, x0, y0, x1, y1, corner)
	if x < x0 or x > x1 or y < y0 or y > y1 then return false end
	if y < y0 + corner and (x < x0 + corner or x > x1 - corner) then
		return (Vector2.new(x, y) - Vector2.new(if x < x0 + corner then x0 + corner else x1 - corner, y0 + corner)).Magnitude <= corner
	end
	return true
end
local function covered()
	local gui = playerGui:FindFirstChild("HomeDoor")
	if not gui or not gui.Enabled then return false end
	if gui.Flash.Visible and gui.Flash.BackgroundTransparency < 0.02 then return true end
	local p = gui.Plate3
	if not p.Visible or p.Fill.BackgroundTransparency > 0.02 then return false end
	local x0, y0 = p.Position.X.Offset, p.Position.Y.Offset
	for _, c in { { 0, 0 }, { view.X, 0 }, { 0, view.Y }, { view.X, view.Y } } do
		if not inRound(c[1], c[2], x0, y0, x0 + p.Size.X.Offset, y0 + p.Size.Y.Offset, p.Fill.UICorner.CornerRadius.Offset) then return false end
	end
	return true
end
local beat = RealRun.Heartbeat:Connect(function(dt)
	pre:Fire(dt)
	walking = Vector3.zero
	for _, one in table.clone(bound) do if one.prio <= 200 then one.fn(dt) end end
	if camera.CameraType == Enum.CameraType.Custom then
		local head = root.Position + Vector3.new(0, 1.5, 0)
		camera.CFrame = CFrame.lookAt(head - camera.CFrame.LookVector * math.clamp(zoom, player.CameraMinZoomDistance, player.CameraMaxZoomDistance), head)
	end
	for _, one in table.clone(bound) do if one.prio > 200 then one.fn(dt) end end
	if walking.Magnitude > 0 then me:PivotTo(me:GetPivot() + walking * me.Humanoid.WalkSpeed * dt) end
	frame:Fire(dt)
	if (root.Position - lastAt).Magnitude > 40 then table.insert(jumps, covered()) end
	lastAt = root.Position
	if watch then watch(dt) end
end)
local function untilTrue(fn, limit) local t0 = os.clock() while not fn() and os.clock() - t0 < limit do task.wait() end return fn() end
local function put(cf) me:PivotTo(cf) end
local function stuck() local n = 0 for _, one in bound do if one.name ~= "AvenidaHomeEye" then n += 1 end end return n end -- a câmera da rua fica presa o jogo todo
local function atStreet(i, x, z) -- na varanda, de frente para a porta
	put(base(i) * CFrame.new(x or 0.8, FLOOR + standing, z or 3.4))
	camera.CFrame = CFrame.lookAt(root.Position + base(i):VectorToWorldSpace(Vector3.new(3, 5, 11)), root.Position)
	task.wait(0.1)
end
local function send(who, step, i, raid, time) _G.Tela.Effect.OnClientEvent:Fire("Home", who.Character, { step = step, plot = i, raid = raid, level = homes["Home" .. i]:GetAttribute("Level"), by = who.UserId, time = time }) end
local function arrive(i) put(hall(i) * CFrame.new(0, standing, L.Enter[2])) player:SetAttribute("HomeIn", i) end
local function enter(i, raid, time) send(player, "enter", i, raid, time) task.wait(time + 0.04) arrive(i) end
local function street(i) player:SetAttribute("HomeIn", nil) put(base(i) * CFrame.new(0, FLOOR + standing, 3) * CFrame.Angles(0, math.pi, 0)) end
local function leave(i, time) send(player, "leave", i, false, time) task.wait(time + 0.04) street(i) end
local function quiet() return untilTrue(function() return not Scene.Busy() and not Cutscenes.Busy() end, 6) end
local function door(i) return plots[i].Built.Door end
local function stageOf() return Workspace:FindFirstChild("AvenidaHome") end
local LIGHTS = { Lighting = { "Ambient", "OutdoorAmbient", "Brightness", "ColorShift_Top" }, Atmosphere = { "Density", "Haze", "Glare", "Offset", "Color", "Decay" }, ColorCorrectionEffect = { "TintColor", "Saturation", "Contrast", "Brightness" }, BloomEffect = { "Intensity" } }
local function lightNow()
	local out = {}
	for class, keys in LIGHTS do
		local one = if class == "Lighting" then Lighting else Lighting:FindFirstChildWhichIsA(class)
		for _, key in if one then keys else {} do
			local v = (one :: any)[key]
			out[class .. "." .. key] = if typeof(v) == "Color3" then { v.R, v.G, v.B } else { v }
		end
	end
	return out
end
local function apart(a, b) -- o maior desvio entre duas luzes, e em qual número
	local worst, where = 0, "nada"
	for key, list in a do for k, v in list do local d = math.abs(v - (b[key] or list)[k]) if d > worst then worst, where = d, key end end end
	return { math.floor(worst * 1000) / 1000, where }
end
local function leaf(i) -- quanto a porta da rua está aberta na tela (graus)
	local skin = plots[i].Built:FindFirstChild("Porta")
	if not skin then return -1 end
	for _, p in skin:GetDescendants() do if p:IsA("BasePart") and string.sub(p.Name, 1, 4) == "Ouro" then local _, y = skin.WorldPivot:ToObjectSpace(p.CFrame):ToEulerAnglesYXZ() return math.deg(y) end end
	return -2
end
local function counter() -- o que nasce enquanto ele está ligado
	local names, links = {}, {}
	for _, place in { Workspace, playerGui, SoundService, Lighting } do
		table.insert(links, place.DescendantAdded:Connect(function(d) if not d:IsDescendantOf(me) then names[d.ClassName .. " " .. d.Name] = (names[d.ClassName .. " " .. d.Name] or 0) + 1 end end))
	end
	return function() for _, link in links do link:Disconnect() end return names end
end
local function size(t) local n = 0 for _ in t do n += 1 end return n end

local function run(name, fn) local ok, err = pcall(fn) if not ok then r["erro_" .. name] = tostring(err) end end
ZoneLight.Start()
task.spawn(Weather.Start)
task.spawn(NightLights.Start)
task.spawn(Ambience.Start)
task.spawn(DoorFX.Start)
task.spawn(Inside.Start)
task.spawn(Scene.Start)
put(base(1) * CFrame.new(0, FLOOR + standing, 30))
task.wait(3)
"""

CENA = r"""
local before, soundBefore
-- 1) o dono, na primeira vez da sessão: a cena de 1,1 s, a passagem, o voo, o nome
run("primeira", function()
	atStreet(1)
	before = lightNow()
	r.casa = { leaf(1), door(1).CanCollide, untilTrue(function() return Inside.Frame(1) ~= nil end, 1) }
	local rows, t0 = {}, os.clock()
	local fov, keySeen, moved, swung, near, flew, title = 70, false, 0, 0, 99, 0, nil
	local far, wall = 0, {}
	local titleEnd, turn, lastLook, skip, hud, mine = 0, 0, nil, false, false, false
	local start = camera.CFrame
	watch = function(dt)
		local t = os.clock() - t0
		if Scene.Busy() and not player:GetAttribute("HomeIn") then
			fov = math.min(fov, camera.FieldOfView)
			keySeen = keySeen or FX.Folder():FindFirstChild("HomeKey") ~= nil
			moved = math.max(moved, (camera.CFrame.Position - start.Position).Magnitude)
			swung = math.max(swung, math.abs(leaf(1)))
			local at = (base(1) * CFrame.new(0, 0, -2)):PointToObjectSpace(root.Position)
			near = math.min(near, at.Z)
			far = math.max(far, math.abs(at.X))
			table.insert(wall, door(1).CanCollide)
		end
		if camera.CameraType == Enum.CameraType.Scriptable then flew += dt end
		local gui = playerGui:FindFirstChild("HomeName")
		if gui and not title then title = { gui.Group.Box.Place.Text, gui.Group.Box.Paper.Joke.Text, t } end
		if gui then titleEnd = t end
		if camera.CameraType == Enum.CameraType.Scriptable then
			local look = camera.CFrame.LookVector
			if lastLook then turn = math.max(turn, math.deg(math.acos(math.clamp(look:Dot(lastLook), -1, 1))) / math.max(dt, 1 / 240)) end
			lastLook = look
			local press = playerGui:FindFirstChild("AvenidaCinema") -- o PULAR
			if press then skip = skip or press:FindFirstChildWhichIsA("TextButton", true) ~= nil or press:FindFirstChildWhichIsA("ImageButton", true) ~= nil end
			hud = hud or playerGui.AvenidaHud.Enabled
			mine = mine or playerGui.HomeDoor.Enabled
		else
			lastLook = nil
		end
	end
	jumps = {}
	enter(1, false, 1.1)
	task.wait(0.35)
	r.junto = { stageOf() ~= nil, Inside.Now(), player.CameraMaxZoomDistance }
	r.quieto = quiet()
	local took = os.clock() - t0
	local at = hall(1):ToObjectSpace(camera.CFrame)
	r.primeira = { fov = fov, chave = keySeen, camera = moved, porta = swung, perto = near, lado = far, parede = table.find(wall, true) == nil, voo = flew, nome = title, tempo = took, saltos = table.clone(jumps), giro = turn, pular = skip, hud = hud, passagem = mine,
		olha = { at.LookVector.X, at.LookVector.Y, at.LookVector.Z }, longe = (camera.CFrame.Position - root.Position).Magnitude, lente = camera.FieldOfView, fechada = door(1).CanCollide,
		chaveFica = FX.Folder():FindFirstChild("HomeKey") ~= nil, tela = playerGui.HomeDoor.Enabled, tipo = camera.CameraType.Name, presos = stuck() }
	task.wait(1.6)
	r.primeira.zoom, r.primeira.folha, r.primeira.brilho, r.primeira.nomeFica = player.CameraMaxZoomDistance, leaf(1), FX.Folder():FindFirstChild("HomeShine") ~= nil, playerGui:FindFirstChild("HomeName") ~= nil
	r.primeira.nomeFim, r.primeira.telas = titleEnd, { playerGui.AvenidaHud.Enabled, playerGui.AvenidaRoute.Enabled }
	watch = nil
end)
-- 2) lá dentro: o cenário, a luz do nível, o cofre, as pilhas, os troféus, o que se mexe, e nada nascendo por quadro
run("salao", function()
	local home = stageOf()
	local parts, solid, free = 0, 0, 0
	for _, d in home:GetDescendants() do if d:IsA("BasePart") then parts += 1 if d.CanCollide or d.CanTouch or d.CanQuery then solid += 1 end if not d.Anchored then free += 1 end end end
	local safe = home:FindFirstChild("Cofre")
	local box = safe and safe:GetExtentsSize()
	r.salao = { pecas = parts, solidas = solid, soltas = free, luz = apart({ ["Lighting.Brightness"] = { W[4].Brightness }, ["Lighting.Ambient"] = { W[4].Ambient[1] / 255, W[4].Ambient[2] / 255, W[4].Ambient[3] / 255 }, ["Atmosphere.Density"] = { W[4].Air.Density },
		["ColorCorrectionEffect.Saturation"] = { W[4].Grade.Saturation } }, lightNow()), hora = Lighting.ClockTime, cofre = safe and hall(1):PointToObjectSpace(safe:GetPivot().Position).Z, altura = box and box.Y, noite = NightLights.IsNight() }
	local lamps, on = 0, 0
	for _, d in home:GetDescendants() do if d:IsA("PointLight") then lamps += 1 if d.Enabled then on += 1 end end end
	r.salao.luzes = { lamps, on }
	local corner = hall(1) * Vector3.new(L.Machine.X, 4, L.Machine.Z)
	for _, d in home:GetDescendants() do
		if d:IsA("PointLight") and d.Enabled and d.Brightness > 0.5 and d.Parent:IsA("Attachment") and (d.Parent.WorldPosition - corner).Magnitude < 10 then r.salao.maquina = math.round((d.Parent.WorldPosition - corner).Magnitude * 10) / 10 end
	end
	local sounds = {}
	for _, d in SoundService:GetDescendants() do if d:IsA("Sound") and d.Playing then table.insert(sounds, { d.Name, d.SoundId, d.Volume }) end end
	r.salao.sons = sounds
	local function piles() local n, tall = 0, 0 for _, m in home:GetChildren() do if m:IsA("Model") and (m:FindFirstChild("Maco", true) or string.sub(m.Name, 1, 10) == "PilhaGrana") then n += 1 tall += #m:GetDescendants() end end return { n, tall } end
	r.pilhas = { piles() }
	plots[1].Built.Mint:SetAttribute("Level", 7) -- quanto cabe vem do nível da casa e do da máquina de dinheiro
	local cap = require(Shared.Formulas).VaultCap(4, 7)
	for _, part in { 0.004, 0.3, 0.6, 0.93 } do
		plots[1]:SetAttribute("Vault", math.floor(part * cap))
		task.wait(0.2)
		table.insert(r.pilhas, piles())
	end
	r.placas = {}
	local function plates() local list = {} for _, d in home:GetDescendants() do if d:IsA("TextLabel") then table.insert(list, d.Text) end end return list end
	table.insert(r.placas, plates())
	-- com o TrophyRules da frente da base, o texto é o dele (um algarismo por troféu); sem ele, o do dublê
	local Real = require(Shared.TrophyRules) :: any
	r.regras = Real.Encode ~= nil
	plots[1]:SetAttribute("Trophies", if Real.Encode then Real.Encode({ Coroa = 3, DiamanteGigante = 2 }) else "Coroa:3,DiamanteGigante:2")
	task.wait(0.3)
	table.insert(r.placas, plates())
	local trophy = home:FindFirstChild("Trophy2")
	local spun = trophy and trophy:FindFirstChildWhichIsA("BasePart", true)
	local spinA = spun and spun.CFrame
	task.wait(0.4)
	r.gira = spun and (spun.CFrame.Position - spinA.Position).Magnitude + (spun.CFrame.LookVector - spinA.LookVector).Magnitude or -1
	local stop = counter()
	local frames, t0 = 0, os.clock()
	watch = function() frames += 1 end
	task.wait(1.5)
	watch = nil
	r.nasce = { stop(), frames }
	plots[1]:SetAttribute("Vault", math.floor(0.98 * cap)) -- entrou dinheiro: as pilhas pulam
	local pile, up = nil, 0
	for _, m in home:GetChildren() do if m:IsA("Model") and m:FindFirstChild("Maco", true) then pile = m:FindFirstChild("Maco", true) end end
	local rest = pile and pile.Position.Y or 0
	t0 = os.clock()
	while os.clock() - t0 < 0.7 do up = math.max(up, (pile and pile.Position.Y or 0) - rest) task.wait() end
	r.pulo = { up, pile and math.abs(pile.Position.Y - rest) or -1 }
	-- a câmera passa para trás de uma parede: ela some, e volta
	local function gone(side) local n, hid = 0, 0 for _, d in home.Cenario:GetDescendants() do if d:IsA("BasePart") and hall(1):PointToObjectSpace(d.Position)[side[1]] * side[2] > side[3] then n += 1 if d.LocalTransparencyModifier == 1 then hid += 1 end end end return { n, hid } end
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = hall(1) * CFrame.new(-34, 8, -20) * CFrame.Angles(0, -math.pi / 2, 0)
	task.wait(0.4)
	r.parede = { gone({ "X", -1, L.Room.X1 - 0.9 }) }
	camera.CameraType = Enum.CameraType.Custom
	camera.CFrame = CFrame.lookAt(hall(1) * Vector3.new(0, 7, 4), hall(1) * Vector3.new(0, 3, -10))
	task.wait(0.4)
	table.insert(r.parede, gone({ "X", -1, L.Room.X1 - 0.9 }))
end)
-- 3) sair: tudo volta como estava
run("sair", function()
	jumps = {}
	put(hall(1) * CFrame.new(0, standing, -2) * CFrame.Angles(0, math.pi, 0))
	task.wait(0.1)
	jumps = {}
	local t0 = os.clock()
	leave(1, 0.55)
	local done = quiet()
	local took = os.clock() - t0
	local look = base(1):VectorToObjectSpace(camera.CFrame.LookVector)
	task.wait(3.2)
	r.sair = { rota = playerGui.AvenidaRoute.Enabled, done = done, tempo = took, saltos = table.clone(jumps), olha = { look.X, look.Y, look.Z }, salao = stageOf() ~= nil, dentro = Inside.Now(), luz = apart(before, lightNow()), zoom = player.CameraMaxZoomDistance, tela = playerGui.HomeDoor.Enabled,
		presos = stuck(), folha = leaf(1), lente = camera.FieldOfView, hora = math.abs(Lighting.ClockTime - ZoneLight.CycleClock()), porta = door(1).CanCollide }
end)
-- 4) de novo: curtinha, sem voo nem nome, com o mesmo salão
run("denovo", function()
	atStreet(1)
	jumps = {}
	local flew, named, opened, t0 = 0, false, 0, os.clock()
	watch = function(dt)
		if camera.CameraType == Enum.CameraType.Scriptable then flew += dt end
		named = named or playerGui:FindFirstChild("HomeName") ~= nil
	end
	enter(1, false, 0.55)
	local built = stageOf()
	r.denovo = { quiet(), os.clock() - t0, table.clone(jumps), 0, false, false }
	task.wait(0.3)
	watch = nil
	r.denovo[4], r.denovo[5] = flew, named
	r.denovo[6] = stageOf() ~= nil
	leave(1, 0.55)
	quiet()
end)
-- 5) quem invade: agachado, a lanterna, o alarme, a madrugada, CASA DE <nome>
run("invade", function()
	atStreet(2)
	jumps = {}
	local text, flew, t0, hole = nil, 0, os.clock(), false
	local knee, bent = me:FindFirstChild("LeftKnee", true), 0
	local function fold() local _, a = knee.Transform:ToAxisAngle() return math.deg(math.abs(a)) end
	watch = function(dt)
		if knee and Inside.Now() == 2 and playerGui.HomeDoor.Enabled then bent = math.max(bent, fold()) end
		if camera.CameraType == Enum.CameraType.Scriptable then flew += dt end
		local gui = playerGui:FindFirstChild("HomeName")
		if gui then text = text or { gui.Group.Box.Place.Text, gui.Group.Box.Paper.Joke.Text } end
		hole = hole or (playerGui.HomeDoor.Enabled and playerGui.HomeDoor.Hole1.Visible and playerGui.HomeDoor.Hole1.Corner3.Visible) -- os quatro cantos redondos: a lanterna
	end
	enter(2, true, 1.1)
	local done = quiet()
	local took = os.clock() - t0
	task.wait(0.8)
	watch = nil
	local red = {}
	for _, d in stageOf():GetDescendants() do if d:IsA("PointLight") and d.Parent.Name == "Alarm" then table.insert(red, { d.Enabled, d.Brightness }) end end
	r.invade = { quieto = done, tempo = took, saltos = table.clone(jumps), voo = flew, nome = text, lanterna = hole, mao = root:FindFirstChild("HomeTorch") ~= nil, vermelho = red, hora = Lighting.ClockTime, nivel = stageOf():FindFirstChild("Cenario"):GetAttribute("Simple"),
		pecas = #stageOf():GetDescendants(), dentro = Inside.Now() }
	local edge, lantern = stageOf().Cenario:FindFirstChild("PalcoBorda"), stageOf():FindFirstChild("HomeLantern")
	local grip = lantern and lantern:FindFirstChild("Cabo")
	r.invade.neon = edge and math.max(edge.Color.R, edge.Color.G, edge.Color.B)
	r.invade.peca = grip and { (grip.Position - me.RightHand.Position).Magnitude, grip.CFrame.RightVector:Dot(root.CFrame.LookVector), lantern:FindFirstChildWhichIsA("Beam", true) ~= nil }
	r.invade.agachado = { bent, knee and fold() }
	-- andando na casa dos outros, na ponta dos pés; na própria, não (o LiveBody, que é das cenas curtas)
	local Live = require(Client.LiveBody)
	local function stroll(house)
		local held = root.Anchored
		root.Anchored = false -- preso no lugar, ele acha que outra coisa cuida do corpo
		for i = 1, 4 do
			put(hall(house) * CFrame.new(0, standing, L.Enter[2] - i * 1.2))
			task.wait(0.1)
			Live.Step(0.1)
		end
		root.Anchored = held
		return Live.Of(player) or "nada"
	end
	player:SetAttribute("Plot", 1)
	r.invade.passo = { stroll(2) }
	player:SetAttribute("Plot", 2)
	r.invade.passo[2] = stroll(2)
	player:SetAttribute("Plot", 1)
	leave(2, 0.55)
	quiet()
	r.invade.pecaFica = lantern ~= nil and lantern.Parent ~= nil
	r.invade.maoFica = me:FindFirstChild("HomeTorch", true) ~= nil
end)
-- 6) o pedido não valeu ("out" no meio), o aviso que se perdeu, e o corpo que chega antes do atributo
run("falhas", function()
	atStreet(1)
	send(player, "enter", 1, false, 0.55)
	task.wait(0.3)
	send(player, "out", 1, false, 0)
	local done = quiet()
	r.out = { done, door(1).CanCollide, camera.FieldOfView, stageOf() ~= nil, playerGui.HomeDoor.Enabled, (root.Position - base(1).Position).Magnitude < 12 }
	atStreet(1)
	send(player, "enter", 1, false, 0.55) -- nada mais chega: a cena desiste sozinha
	local t0 = os.clock()
	done = quiet()
	r.sumiu = { done, os.clock() - t0, door(1).CanCollide, playerGui.HomeDoor.Enabled }
	atStreet(1)
	jumps = {}
	arrive(1) -- sem aviso nenhum
	task.wait(0.05)
	local flash = playerGui.HomeDoor.Enabled and playerGui.HomeDoor.Flash.Visible
	task.wait(0.6)
	r.semAviso = { flash, playerGui.HomeDoor.Enabled, Inside.Now(), stageOf() ~= nil }
	street(1)
	task.wait(0.6)
	atStreet(1)
	jumps = {}
	send(player, "enter", 1, false, 0.55)
	task.wait(0.5)
	put(hall(1) * CFrame.new(0, standing, L.Enter[2]))
	task.wait(0.2)
	player:SetAttribute("HomeIn", 1)
	done = quiet()
	r.antes = { done, table.clone(jumps), Inside.Now() }
	leave(1, 0.55)
	quiet()
end)
-- 7) "menos movimento": só um clarão, a câmera e a porta paradas, nada girando
run("parado", function()
	player:SetAttribute("LessMotion", true)
	atStreet(1)
	jumps = {}
	local turned, flew, plate, start = 0, 0, false, camera.CFrame.LookVector
	watch = function(dt)
		if not player:GetAttribute("HomeIn") then turned = math.max(turned, (camera.CFrame.LookVector - start).Magnitude) end
		if camera.CameraType == Enum.CameraType.Scriptable then flew += dt end
		plate = plate or playerGui.HomeDoor.Plate3.Visible
	end
	enter(1, false, 0.55)
	local done = quiet()
	watch = nil
	local moving = 0
	local list = {}
	for _, d in stageOf():GetDescendants() do if d:IsA("BasePart") then list[d] = d.CFrame end end
	task.wait(0.5)
	for d, cf in list do if d.CFrame ~= cf then moving += 1 end end
	r.parado = { done, table.clone(jumps), turned, flew, plate, moving, math.abs(leaf(1)) }
	leave(1, 0.55)
	quiet()
	player:SetAttribute("LessMotion", nil)
end)
-- 8) caiu no meio da cena, e gráficos leves
run("caiu", function()
	atStreet(1)
	send(player, "enter", 1, false, 0.55)
	task.wait(0.25)
	player.CharacterRemoving:Fire(me)
	task.wait(0.1)
	r.caiu = { Scene.Busy(), door(1).CanCollide, camera.FieldOfView, playerGui.HomeDoor.Enabled, stuck(), FX.Folder():FindFirstChild("HomeKey") ~= nil }
	player:SetAttribute("LowGfx", true)
	atStreet(1)
	enter(1, false, 0.55)
	quiet()
	task.wait(0.3)
	local on = 0
	for _, d in stageOf():GetDescendants() do if d:IsA("PointLight") and d.Enabled then on += 1 end end
	r.leve = { on, Config.Home.Inside.LowLamps }
	player:SetAttribute("LowGfx", nil)
	leave(1, 0.55)
	quiet()
end)
-- 9) os outros: a porta deles abre e fecha na tela de quem está perto, e quem está lá dentro some
run("outros", function()
	atStreet(2, 6, 12)
	task.wait(0.4)
	send(friend, "enter", 2, false, 0.55)
	local most, shine = 0, false
	local t0 = os.clock()
	while os.clock() - t0 < 0.7 do most = math.max(most, math.abs(leaf(2))) shine = shine or FX.Folder():FindFirstChild("HomeShine") ~= nil task.wait() end
	local solid = door(2).CanCollide
	friend:SetAttribute("HomeIn", 2)
	task.wait(1.6)
	local hidden = other.Head.LocalTransparencyModifier
	local closed = math.abs(leaf(2))
	friend:SetAttribute("HomeIn", nil)
	task.wait(1.2)
	r.outros = { most, shine, solid, closed, FX.Folder():FindFirstChild("HomeShine") ~= nil, hidden, other.Head.LocalTransparencyModifier, Scene.Busy() }
end)
-- 10) com o modelo do Blender (as peças de mentira, pelos nomes de verdade): o que gira, balança e pisca se mexe; a frente some com a câmera atrás
local function fake(name, rows)
	local m = Instance.new("Model")
	m.Name = name
	for _, row in rows do
		local p = Instance.new("Part")
		p.Name, p.Size, p.Anchored = row[1], Vector3.one, true
		p.CFrame = CFrame.new(40, 9, -7) * CFrame.new(row[2], row[3], row[4])
		if string.find(row[1], "_Neon") then p.Material = Enum.Material.Neon end
		p.Parent = m
	end
	m.Parent = ReplicatedStorage.Models3D
	return m
end
run("modelo", function()
	if #HALL == 0 then return end
	fake("CasaDentro4", HALL)
	fake("PedestalTrofeu", { { "Pivot", 0, 0, 0 }, { "Base_FAF8F2", 0, 1.5, 0 }, { "Vidro_Redoma_Glass", 0, 4.8, 0 } })
	for i = 1, 3 do fake("PilhaGrana" .. i, { { "Pivot", 0, 0, 0 }, { "Notas_4AC860", 0, 0.5 * i, 0 } }) end
	-- as luzes e o ponto de giro que as frentes do cenário põem no HomeLayout: aqui o chafariz gira em volta de um ponto a 4 de distância do meio dele
	local spin, lit, layout = { 4, 0, -62.5, 0, 1, 0 }, {}, L :: any
	for i = 1, 8 do lit[i] = { i, 10, -4 * i, 30, 1, 255, 200, 100 } end
	local before = { layout.Moves, layout.Lights }
	layout.Moves, layout.Lights = { [4] = { Gira_Agua = spin } }, { [4] = lit }
	homes.Home1:SetAttribute("Level", 3) -- o salão guardado era o de peças: troca de nível e volta
	atStreet(1)
	enter(1, false, 0.55)
	quiet()
	homes.Home1:SetAttribute("Level", 4)
	task.wait(1)
	local home = stageOf()
	local list, moved, blink = {}, {}, {}
	for _, d in home.Cenario:GetDescendants() do if d:IsA("BasePart") then list[d] = { d.CFrame, d.Color } end end
	local one, two, same, states = home.Cenario:FindFirstChild("Pisca_PistaA_FF2020_Neon", true), home.Cenario:FindFirstChild("Pisca_PistaB_2060FF_Neon", true), 0, {}
	local water, ring, seen = nil, { math.huge, 0 }, { math.huge, -math.huge }
	for d in list do if string.sub(d.Name, 1, 9) == "Gira_Agua" then water = water or d end end
	local lampsOn = 0
	for _, d in home:GetDescendants() do if d:IsA("PointLight") and d.Parent.Name == "Lamp" and d.Enabled then lampsOn += 1 end end
	local t0 = os.clock()
	while os.clock() - t0 < 4 do
		if water then
			local at = hall(1):PointToObjectSpace(water.Position)
			local far = Vector2.new(at.X - spin[1], at.Z - spin[3]).Magnitude
			ring[1], ring[2], seen[1], seen[2] = math.min(ring[1], far), math.max(ring[2], far), math.min(seen[1], at.X), math.max(seen[2], at.X)
		end
		if one.Material == two.Material then same += 1 end
		states[one.Material.Name] = true
		for d, row in list do
			if d.CFrame ~= row[1] then moved[d.Name] = true end
			if d.Color ~= row[2] then blink[d.Name] = true end
		end
		task.wait(0.05)
	end
	local names, lights = {}, {}
	for n in moved do table.insert(names, n) end
	for n in blink do table.insert(lights, n) end
	table.sort(names) table.sort(lights)
	local floor = home.Cenario:FindFirstChild("Piso_FFFAF2", true)
	local front, hid = 0, 0
	for d in list do if string.sub(d.Name, 1, 6) == "Frente" then front += 1 if d.LocalTransparencyModifier == 1 then hid += 1 end end end
	layout.Moves, layout.Lights = before[1], before[2]
	r.modelo = { orbita = { ring[1], ring[2], seen[2] - seen[1] }, luzes = lampsOn, reveza = { same, states.Neon == true and states.SmoothPlastic == true }, simples = home.Cenario:GetAttribute("Simple"), mexe = names, pisca = lights, lugar = floor and { hall(1):PointToObjectSpace(floor.Position).X, hall(1):PointToObjectSpace(floor.Position).Y, hall(1):PointToObjectSpace(floor.Position).Z }, frente = { front, hid },
		redoma = home.Pedestal1:FindFirstChild("Vidro_Redoma_Glass", true).Transparency, pilhas = home:FindFirstChild("PilhaGrana3") ~= nil or home:FindFirstChild("Notas_4AC860", true) ~= nil, camera = hall(1):PointToObjectSpace(camera.CFrame.Position).Z }
	leave(1, 0.55)
	quiet()
end)
-- 11) outro módulo mostra o salão com a pessoa na rua (HomeInside.Show, para a cena da máquina nova)
run("mostra", function()
	atStreet(1)
	task.wait(2.5) -- a luz da rua assenta
	local street, zoomNow, fired = lightNow(), player.CameraMaxZoomDistance, {}
	local link = Inside.Changed:Connect(function(base, on) table.insert(fired, base .. (if on then "+" else "-")) end)
	local ok = Inside.Show(1)
	task.wait(0.4)
	local shown = { ok, Inside.Shown(1), Inside.Shown(2), stageOf() ~= nil, apart(street, lightNow())[1] > 0.05, player.CameraMaxZoomDistance == zoomNow, me:FindFirstChild("HomeTorch", true) == nil }
	task.wait(1) -- o laço dele não fecha sozinho
	shown[8] = Inside.Shown(1)
	Inside.Hide()
	task.wait(2.5)
	shown[9], shown[10] = stageOf() == nil, apart(street, lightNow())
	Config.Home.Inside.Borrow = 0.5 -- ninguém devolveu
	Inside.Show(1)
	task.wait(1)
	shown[11] = stageOf() == nil
	Config.Home.Inside.Borrow = 15
	-- o céu pintado: de tarde na casa da própria pessoa, de madrugada na dos outros
	local mine, sky = plots[1]:GetAttribute("Owner"), {}
	for k, owner in { mine, 999, mine } do
		plots[1]:SetAttribute("Owner", owner)
		Inside.Show(1, 1)
		task.wait(0.2)
		local sun = stageOf().Cenario:FindFirstChild("Ceu_Sol")
		sky[k] = sun and { sun.Color.R, sun.Color.G, sun.Color.B }
		Inside.Hide()
	end
	r.ceu = sky
	Inside.Show(1)
	enter(1, false, 0.55) -- entrou com ele emprestado: vira o de quem está dentro
	quiet()
	shown[12] = Inside.Shown(1) and player.CameraMaxZoomDistance <= Config.Home.Inside.Zoom
	Inside.Hide()
	shown[13] = Inside.Shown(1)
	shown[14] = Inside.Show(2) == false and Inside.Show(1) == true
	leave(1, 0.55)
	quiet()
	link:Disconnect()
	r.mostra = { shown, fired }
end)
-- 12) nas quatro casas: tudo o que gira ou balança no cenário tem o ponto dele no HomeLayout.Moves, mexe de verdade e não sai do eixo
run("giros", function()
	r.giros = {}
	atStreet(1)
	for n = 1, 4 do
		local moves = (L :: any).Moves and (L :: any).Moves[n]
		if HALLS[n] and moves then
			local old = ReplicatedStorage.Models3D:FindFirstChild("CasaDentro" .. n)
			if old then old:Destroy() end
			local model = fake("CasaDentro" .. n, HALLS[n])
			Inside.Show(1, n)
			task.wait(0.3)
			local scene = stageOf().Cenario
			local rows, lost, used = {}, {}, {}
			for _, d in scene:GetDescendants() do
				local kind = d:IsA("BasePart") and string.match(d.Name, "^(%a+)_")
				if kind == "Gira" or kind == "Girax" or kind == "Giraz" or kind == "Balanca" then
					local key = string.match(d.Name, "^(%a+_[%w]+)_")
					local at = moves[key]
					if at then
						used[key] = true
						table.insert(rows, { d, key, Vector3.new(at[1], at[2], at[3]), Vector3.new(at[4], at[5], at[6]).Unit, math.huge, 0, d.CFrame, 0 })
					elseif not table.find(lost, key) then
						table.insert(lost, key)
					end
				end
			end
			local t0 = os.clock()
			while os.clock() - t0 < 1.6 do
				for _, row in rows do
					local away = hall(1):PointToObjectSpace(row[1].Position) - row[3]
					local far = (away - row[4] * away:Dot(row[4])).Magnitude -- a distância até o eixo não muda
					row[5], row[6] = math.min(row[5], far), math.max(row[6], far)
					row[8] = math.max(row[8], (row[1].CFrame.RightVector - row[7].RightVector).Magnitude, (row[1].CFrame.UpVector - row[7].UpVector).Magnitude)
				end
				task.wait()
			end
			local drift, still = 0, {}
			for _, row in rows do
				drift = math.max(drift, row[6] - row[5])
				if row[8] < 0.004 and not table.find(still, row[2]) then table.insert(still, row[2]) end
			end
			local spare = {}
			for key in moves do if not used[key] then table.insert(spare, key) end end
			local lampsOn = 0
			for _, d in stageOf():GetDescendants() do if d:IsA("PointLight") and d.Parent.Name == "Lamp" and d.Enabled then lampsOn += 1 end end
			r.giros[tostring(n)] = { pecas = #rows, desvio = drift, paradas = still, semPonto = lost, sobra = spare, luzes = lampsOn, simples = scene:GetAttribute("Simple") == true }
			Inside.Hide()
			task.wait(0.3)
			model:Destroy()
		end
	end
end)
-- { a casa por dentro, o nível da base }: as quatro casas (a madeira, e quem já tinha uma maior) e, da Pedra em diante, o prédio com a portaria
local OUTSIDE = { { 1, 1 }, { 2, 2 }, { 3, 3 }, { 4, 3 }, { 2, 4 }, { 3, 10 }, { 4, 30 } }
-- 13) o caminho da câmera do lado de fora, nas casas de verdade e no prédio: nem dentro de peça, nem com algo na frente da pessoa
run("caminho", function()
	r.caminho = {}
	for _, case in OUTSIDE do
		local house, level = case[1], case[2]
		plots[1]:SetAttribute("BaseLevel", level)
		plots[1].Built:Destroy()
		local built = Builder.Build(plots[1], 1, { House = house, Fence = 0, Farm = level, Pistons = { Ferro = 1, Aco = 1, Blindado = 1 }, Vault = 1000, Treadmill = 0 })
		built.Parent = plots[1]
		built:SetAttribute("LocksOut", 0)
		homes.Home1:SetAttribute("Level", house)
		for _, d in built:GetDescendants() do if d:IsA("BasePart") then d.CanQuery = d.Transparency < 0.95 and not d:FindFirstAncestor("Porta") and not string.find(d.Parent.Name, "Trava") and not string.find(d.Name, "Trava") end end
		task.wait(0.6)
		for _, raid in { false, true } do
			plots[1]:SetAttribute("Owner", if raid then 9 else 1)
			atStreet(1)
			local around, sight = OverlapParams.new(), RaycastParams.new()
			around.FilterDescendantsInstances, around.FilterType = { built }, Enum.RaycastFilterType.Include
			sight.FilterDescendantsInstances, sight.FilterType = { built }, Enum.RaycastFilterType.Include
			local ball = Instance.new("Part")
			ball.Name, ball.Shape, ball.Size, ball.Anchored, ball.CanCollide, ball.Transparency = "Olho", Enum.PartType.Ball, Vector3.one * 0.5, true, false, 1
			ball.Parent = Workspace
			local hits, blocks, frames, t0 = {}, {}, 0, os.clock()
			watch = function()
				if not Scene.Busy() then return end
				local u = (os.clock() - t0) / 1.1
				if u < 0.35 or u > 1 then return end -- antes disso ainda é a câmera da pessoa virando a da cena
				frames += 1
				ball.CFrame = CFrame.new(camera.CFrame.Position)
				-- (pela forma, e não pela caixa: as flores do jardim inteiro são uma malha só)
				for _, d in Workspace:GetPartsInPart(ball, around) do hits[d.Name] = { math.round(u * 100) / 100, if d:IsA("MeshPart") then d.CollisionFidelity.Name else d.ClassName, math.round(d.Size.X), math.round(d.Size.Y), math.round(d.Size.Z) } end
				local to = root.Position + Vector3.new(0, 1, 0) - camera.CFrame.Position
				local hit = Workspace:Raycast(camera.CFrame.Position, to, sight)
				if hit then blocks[hit.Instance.Name] = (blocks[hit.Instance.Name] or 0) + 1 end
			end
			send(player, "enter", 1, raid, 1.1)
			task.wait(1.1)
			watch = nil
			send(player, "out", 1, raid, 0)
			quiet()
			ball:Destroy()
			table.insert(r.caminho, { if level > 3 then "prédio " .. level else house, raid, frames, hits, blocks })
		end
	end
	plots[1]:SetAttribute("Owner", 1)
	plots[1]:SetAttribute("BaseLevel", nil)
end)
-- 13b) na rua, com a câmera de sempre (a do palco) atrás da pessoa, olhando para a rua: saindo pela porta ela não entra na casa
run("olho", function()
	r.olho = {}
	local House = require(Shared.HouseLayout)
	camera.CameraType = Enum.CameraType.Custom
	for _, case in OUTSIDE do
		local house, level = case[1], case[2]
		plots[1]:SetAttribute("BaseLevel", level)
		plots[1].Built:Destroy()
		local built = Builder.Build(plots[1], 1, { House = house, Fence = 0, Farm = level, Pistons = { Ferro = 1, Aco = 1, Blindado = 1 }, Vault = 1000, Treadmill = 0 })
		built.Parent = plots[1]
		homes.Home1:SetAttribute("Level", house)
		local shell, rise = House.Shell(house), Config.PlotLook.House[house].Rise
		local Levels = require(Shared.LevelRules)
		local one = { casa = if level > 3 then "prédio " .. level else house, dentro = 0, quadros = 0, perto = 99, longe = 0, pulo = 0 }
		put(base(1) * CFrame.new(0, FLOOR + standing, 4))
		camera.CFrame = CFrame.lookAt(root.Position, root.Position + base(1):VectorToWorldSpace(Vector3.new(0, -math.sin(math.rad(13)), math.cos(math.rad(13)))))
		task.wait(0.15)
		one.zoom = math.clamp(zoom, player.CameraMinZoomDistance, player.CameraMaxZoomDistance)
		local last
		watch = function()
			local at = base(1):PointToObjectSpace(camera.CFrame.Position) - plots[1].Anchors.Door.Position * Vector3.new(1, 0, 1) -- no quadro da porta
			local far = (camera.CFrame.Position - root.Position - Vector3.new(0, 1.5, 0)).Magnitude
			one.quadros += 1
			if Levels.IsTower(level) then
				for _, m in Levels.Masses(level, plots[1].Anchors.Door.Position.Z) do
					if at.X > m[1] and at.X < m[2] and at.Y > 0 and at.Y < m[3] and at.Z > m[4] and at.Z < m[5] then one.dentro += 1 end
				end
			elseif math.abs(at.X) < shell.W / 2 and at.Z < shell.Front and at.Z > shell.Back and at.Y > 0 and at.Y < shell.H + rise then one.dentro += 1 end
			one.perto, one.longe = math.min(one.perto, far), math.max(one.longe, far)
			if last then one.pulo = math.max(one.pulo, math.abs(far - last)) end
			last = far
		end
		for z = 4, 22, 0.3 do put(base(1) * CFrame.new(0, FLOOR + standing, z)) task.wait() end
		task.wait(0.5)
		watch = nil
		local look = base(1):VectorToObjectSpace(camera.CFrame.LookVector)
		one.olha, one.fim = look.Z, last
		table.insert(r.olho, one)
	end
	plots[1]:SetAttribute("BaseLevel", nil)
end)
-- 14) a passagem e o letreiro nas seis telas
run("telas", function()
	local function hex(c) return c:ToHex() end
	local function gate()
		local g, out = playerGui.HomeDoor, { doors = {}, bands = {}, dust = {} }
		for _, one in g:GetChildren() do
			if one:FindFirstChild("Fill") and one.Visible then
				table.insert(out.doors, { z = one.ZIndex, at = { one.Position.X.Offset, one.Position.Y.Offset, one.Size.X.Offset, one.Size.Y.Offset }, r = one.Fill.UICorner.CornerRadius.Offset, c = hex(one.Fill.BackgroundColor3), a = 1 - one.Fill.BackgroundTransparency })
			elseif string.sub(one.Name, 1, 4) == "Hole" and one.Visible then
				local band = { z = one.ZIndex, sides = {}, tiles = {} }
				for i = 1, 4 do
					local side, tile = one["Side" .. i], one["Corner" .. i]
					if side.Visible then table.insert(band.sides, { side.Position.X.Offset, side.Position.Y.Offset, side.Size.X.Offset, side.Size.Y.Offset, hex(side.BackgroundColor3), 1 - side.BackgroundTransparency }) end
					if tile.Visible then
						local s = tile.Ring.UIStroke
						table.insert(band.tiles, { tile.Position.X.Offset, tile.Position.Y.Offset, tile.Size.X.Offset, tile.Ring.Position.X.Offset, tile.Ring.Position.Y.Offset, s.Thickness, hex(s.Color), 1 - s.Transparency })
					end
				end
				table.insert(out.bands, band)
			elseif string.sub(one.Name, 1, 4) == "Dust" and one.Visible then
				table.insert(out.dust, { one.Position.X.Offset, one.Position.Y.Offset, one.Size.X.Offset, hex(one.BackgroundColor3), 1 - one.BackgroundTransparency })
			end
		end
		return out
	end
	local function color(c) return Color3.fromRGB(c[1], c[2], c[3]) end
	local own = { color = color(HS.Own.Color), core = color(HS.Own.Core), rim = color(HS.Own.Rim), dust = color(HS.Own.Dust) }
	local raid = { color = color(HS.Raid.Color), core = color(HS.Raid.Core), rim = color(HS.Raid.Rim) }
	out.gate, r.telas = {}, {}
	for _, s in SIZES do
		view = Vector2.new(s[1], s[2])
		local w, h = s[1], s[2]
		local row = { w = w, h = h, cheia = {} }
		for _, at in { { w * 0.5, h * 0.5, w * 0.16, h * 0.5 }, { w * 0.12, h * 0.7, h * 0.2, h * 0.4 }, { w * 0.95, h * 0.2, h * 0.5, h * 1.2 } } do -- a porta em qualquer canto da tela
			Gate.close(1, at, w, h, 0.8, own)
			table.insert(row.cheia, covered())
		end
		local shots = {}
		Gate.close(0.45, { w * 0.5, h * 0.5, h * 0.3, h * 0.55 }, w, h, 0.9, own) shots.vem = gate()
		Gate.close(1, { w * 0.5, h * 0.5, h * 0.3, h * 0.55 }, w, h, 1.1, own) shots.cheia = gate()
		Gate.open(0.3, false, w, h, 1.2, own) shots.abre = gate()
		Gate.open(0.25, true, w, h, 0.8, raid) shots.lanterna = gate()
		Gate.open(1, false, w, h, 1.6, own)
		local left = 0 -- com a porta toda aberta não sobra nada da passagem na tela
		for _, band in gate().bands do for _, side in band.sides do if side[1] < w and side[2] < h and side[1] + side[3] > 0 and side[2] + side[4] > 0 then left += 1 end end end
		row.sobra = left
		Gate.hide()
		out.gate[w .. "x" .. h] = shots
		-- o letreiro: o tamanho de cada texto (o que cabe na largura dele) e se fica dentro da tela
		row.nomes = {}
		for i = 1, 5 do
			local key, joke = if i == 5 then "HOME_OF" else "HOME_NAME_" .. i, if i == 5 then "HOME_JOKE_RAID" else "HOME_JOKE_" .. i
			Scene.Title(key, { name = "Mr Binho da Silva 12" }, joke, Color3.new(1, 1, 1), i < 5)
			local box = playerGui.HomeName.Group.Box
			local scale = box:FindFirstChildOfClass("UIScale").Scale
			local function fits(label, most) -- o maior corpo em que o texto cabe numa linha
				local wide = TextService:GetTextSize(label.Text, 100, label.Font, Vector2.new(1e5, 1e5)).X / 100
				return math.min(most, (label:GetAttribute("W") or 0) / wide)
			end
			box.Place:SetAttribute("W", box.Size.X.Offset)
			box.Paper.Joke:SetAttribute("W", box.Paper.Size.X.Offset - 32)
			table.insert(row.nomes, { box.Place.Text, fits(box.Place, HS.Name.Size), fits(box.Paper.Joke, HS.Name.Joke), box.Size.X.Offset * scale, scale, box.Paper.Joke.Text })
		end
		table.insert(r.telas, row)
	end
	playerGui.HomeName:Destroy()
end)
r.erros = {}
for _, line in out.logs do if string.find(line.text, "HomeInside") or string.find(line.text, "HomeScene") or string.find(line.text, "DoorFX") or string.find(line.text, "Ambience") then table.insert(r.erros, line.text) end end
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def build_script():
    shared, game, clients = sources()
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in MODELS) + " }",
        "local SIZES = { " + ", ".join(f"{{ {w}, {h} }}" for w, h in SIZES) + " }",
        stand_ins(), museum_check.HEAD, STAGE, PALCO, CENA,
    ])


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script: {size} bytes de {game_check.SIZE_LIMIT}")
    result = game_check.run_one("da casa", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    return judge(result)


def near(a, b, tol):
    return isinstance(a, (int, float)) and abs(a - b) <= tol


def judge(result):
    r = result.get("r") or {}
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    for key in sorted(k for k in r if k.startswith("erro_")):
        row(False, f"a parte {key[5:]} parou no meio: {r[key][:200]}")
    a = r.get("primeira") or {}
    row((r.get("casa") or [9, 0, 0])[1:] == [True, True] and near(r["casa"][0], 0, 0.1), f"antes: a porta da rua fechada e segurando, e o salão tem lugar ({r.get('casa')})")
    row(a.get("chave") is True and a.get("chaveFica") is False, "o dono entrando: a chave aparece na mão e some no fim")
    row(a.get("parede") is True and a.get("perto", 9) < -1.9 and a.get("lado", 9) < 1.2, f"o corpo anda até dentro do vão, sem bater na porta (chegou a {a.get('perto', 9):.2f} da linha dela, {a.get('lado', 9):.2f} para o lado)")
    row(60 < a.get("porta", 0) < 95 and near(a.get("folha"), 0, 0.5) and a.get("fechada") is True, f"a porta abre para dentro ({a.get('porta', 0):.0f} graus) e depois fecha, segurando de novo")
    row(a.get("camera", 0) > 5 and 48 < a.get("fov", 0) < 60 and near(a.get("lente"), 70, 0.1), f"a câmera desce e acompanha ({a.get('camera', 0):.1f} studs, lente até {a.get('fov', 0):.0f}) e a lente volta")
    row(a.get("saltos") == [True], f"na hora do teleporte a tela está toda coberta pela passagem ({a.get('saltos')})")
    row(2.6 < a.get("voo", 0) <= 3.05 and a.get("pular") is True and a.get("giro", 999) < 200, f"a primeira vez: o voo pelo salão leva {a.get('voo', 0):.2f} s, com PULAR, sem virar rápido demais (até {a.get('giro', 0):.0f} graus por segundo)")
    row(a.get("hud") is False and a.get("passagem") is True, "no voo as telas do jogo saem da frente e a passagem fica")
    row((a.get("telas") or [0, 1]) == [True, False], f"depois do voo as telas voltam, menos a da rota, que não serve lá dentro ({a.get('telas')})")
    name = a.get("nome") or ["", "", 0]
    row(name[0] == "MANSÃO DO PATRÃO" and 1.5 < a.get("nomeFim", 0) - name[2] < 2.4 and a.get("nomeFica") is False, f"o nome do lugar entra e sai em dois segundos ({name[0]}, {name[1]}, {a.get('nomeFim', 0) - name[2]:.2f} s)")
    look = a.get("olha") or [9, 9, 9]
    row(near(look[0], 0, 0.02) and look[2] < -0.9 and 9 < a.get("longe", 0) < 15.5 and a.get("tipo") == "Custom" and a.get("presos") == 0, f"termina na câmera do jogo, atrás da pessoa, olhando para o salão ({[round(v, 2) for v in look]}, a {a.get('longe', 0):.1f} studs)")
    row(a.get("tela") is False and a.get("brilho") is False, "nada da cena fica na tela nem no mundo")
    s = r.get("salao") or {}
    row(s.get("solidas") == 0 and s.get("soltas") == 0 and s.get("pecas", 0) > 100, f"o salão é só desenho: {s.get('pecas')} peças, nenhuma segura nem cai")
    row((s.get("luz") or [9])[0] < 0.01 and near(s.get("hora"), 22.8, 0.01) and s.get("noite") is False, f"o mundo do nível 4: a luz, o ar, a cor e a hora dele ({s.get('luz')}, {s.get('hora')} h), com a luz de rua quieta")
    row(near(s.get("cofre"), -39.5, 0.1) and 5 < s.get("altura", 0) < 8, f"o cofre grande no palco ({s.get('altura', 0):.1f} studs de altura)")
    row(any(x[2] > 0.05 for x in s.get("sons") or []), f"o som de fundo da casa toca ({[(x[0], round(x[2], 2)) for x in s.get('sons') or []]})")
    row(0 < s.get("maquina", 99) < 10, f"o canto da máquina de dinheiro tem a luz dele (a {s.get('maquina')} studs)")
    p = r.get("pilhas") or [[0, 0]] * 5
    row(len(p) == 5 and p[0][1] < p[1][1] < p[2][1] < p[3][1] < p[4][1], f"as pilhas crescem em quatro tamanhos com o cofre, pelo que cabe na casa 4 com a máquina 7 ({p})")
    p = r.get("placas") or [[], []]
    row((sorted(p[1]) == ["?", "COROA", "DIAMANTE GIGANTE"] if r.get("regras") else p[1:] == [["DIAMANTE GIGANTE", "COROA", "?"]]) and p[0] == ["?", "?", "?"], f"os pedestais: a sombra com ?, e depois o nome dos que mais valem ({p}; as contas {'da frente da base' if r.get('regras') else 'do dublê'})")
    row(r.get("gira", 0) > 0.05, f"os troféus giram ({r.get('gira', 0):.2f})")
    n = r.get("nasce") or [{"x": 1}, 0]
    row(not n[0] and n[1] > 20, f"em {n[1]} quadros nada novo nasce ({n[0]})")
    h = r.get("pulo") or [0, 9]
    row(0.2 < h[0] < 1.2 and h[1] < 0.01, f"entrou dinheiro: as pilhas pulam {h[0]:.2f} studs e assentam")
    w = r.get("parede") or [[0, 0], [0, 9]]
    row(w[0][1] > 0 and w[1][1] == 0, f"a câmera atrás da parede: ela some, e volta ({w})")
    x = r.get("sair") or {}
    row(x.get("done") is True and x.get("tempo", 9) <= 1.0 and x.get("saltos") == [True], f"sair é curto ({x.get('tempo', 9):.2f} s) e coberto")
    row(x.get("salao") is False and "dentro" not in x and (x.get("luz") or [9])[0] < 0.01 and x.get("hora", 9) < 0.05 and x.get("zoom") == 128 and x.get("rota") is True, f"e devolve tudo: a luz, a hora, a distância da câmera e a rota ({x.get('luz')})")
    row((x.get("olha") or [0, 0, 0])[2] > 0.9 and near(x.get("lente"), 70, 0.1) and x.get("presos") == 0 and x.get("porta") is True and near(x.get("folha"), 0, 0.5), "na rua: de costas para a porta fechada, com a câmera do jogo")
    d = r.get("denovo") or [False, 9, [], 9, True, False]
    row(d[0] is True and d[1] <= 0.95 and d[2] == [True] and d[3] == 0 and d[4] is False and d[5] is True, f"de novo: curtinha ({d[1]:.2f} s), sem voo nem nome")
    v = r.get("invade") or {}
    row(v.get("quieto") is True and v.get("saltos") == [True] and v.get("voo") == 0 and v.get("lanterna") is True and v.get("tempo", 9) < 2, f"invadindo: outra passagem, a da lanterna, sem voo ({v.get('tempo', 9):.2f} s)")
    row((v.get("nome") or [""])[0] == "CASA DE MR BINHO", f"o nome do dono da casa ({v.get('nome')})")
    row(v.get("mao") is True and v.get("maoFica") is False and near(v.get("hora"), 1.2, 0.05) and len(v.get("vermelho") or []) == 2 and all(q[0] for q in v["vermelho"]), f"madrugada, com a lanterna no corpo e o alarme aceso, e a lanterna sai com ele ({v.get('vermelho')})")
    row(near(v.get("neon"), 0.4, 0.05) and (v.get("peca") or [9])[0] < 1.2 and v["peca"][1] > 0.98 and v["peca"][2] is True and v.get("pecaFica") is False, f"o neon da casa cai, a lanterna está na mão e aponta para a frente, com o facho, e some na saída ({v.get('neon')}, {v.get('peca')})")
    row((v.get("agachado") or [0])[0] > 60 and v["agachado"][1] < 8, f"agachado até a passagem acabar de abrir, e depois em pé (joelho {v.get('agachado')} graus)")
    row(v.get("passo") == ["TipToe", "nada"], f"na casa dos outros anda na ponta dos pés; na dele, não ({v.get('passo')})")
    k = r.get("ceu") or [[0, 0, 0]] * 3
    row(k[0] == k[2] and k[0][0] > 0.6 and k[0][2] < 0.6 * k[0][0] and k[1][2] > k[1][0] and k[1][0] < 0.6, f"o sol pintado do barraco vira lua para quem invade, e volta ({k})")
    o = r.get("out") or []
    row(o == [True, True, 70, False, False, True], f"o pedido não valeu: a cena para e tudo volta ({o})")
    g = r.get("sumiu") or [False, 9, False, True]
    row(g[0] is True and g[1] < 3 and g[2:] == [True, False], f"o servidor não respondeu: a cena desiste sozinha em {g[1]:.1f} s")
    row(r.get("semAviso") == [True, False, 1, True], f"o aviso se perdeu: um clarão, e o salão aparece ({r.get('semAviso')})")
    row(r.get("antes") == [True, [True], 1], f"o corpo chegou antes do aviso: continua coberto ({r.get('antes')})")
    q = r.get("parado") or [False, [], 9, 9, True, 9, 9]
    row(q[0] is True and q[1] == [True] and q[2] < 0.01 and q[3] == 0 and q[4] is False and q[5] == 0 and q[6] < 0.5, f"menos movimento: só um clarão, câmera e porta paradas, nada girando ({q})")
    row(r.get("caiu") == [False, True, 70, False, 0, False], f"caiu no meio: tudo limpo ({r.get('caiu')})")
    row((r.get("leve") or [9, 0])[0] == (r.get("leve") or [9, 0])[1], f"gráficos leves: poucas luzes ({r.get('leve')})")
    t = r.get("outros") or [0] * 8
    row(t[0] > 60 and t[1] is True and t[2] is True and t[3] < 0.5 and t[4] is False and t[7] is False, f"a porta do vizinho abre na minha tela ({t[0]:.0f} graus, com luz), continua segurando para mim e fecha")
    row(t[5] == 1 and t[6] == 0, "quem está dentro de outra casa some da minha tela, e volta")
    m = r.get("modelo") or {}
    if m:
        moving = {re.match(r"[A-Za-z]+_[A-Za-z]+", z)[0] for z in m.get("mexe") or {}}
        row({"Balanca_Lustre", "Gira_Agua", "Giraz_Roda"} <= moving and len(m.get("pisca") or []) >= 1, f"com o modelo do Blender, o que gira, balança e pisca se mexe ({sorted(moving)}, {m.get('pisca')})")
        row("simples" not in m and m.get("lugar") == [0, 10, -22] and m.get("frente", [0, 1])[0] == m["frente"][1] > 0 and m.get("camera", 0) > 0 and near(m.get("redoma"), 0.82, 0.01), f"no lugar certo, com a parede da porta sumindo para a câmera ({m.get('lugar')}, {m.get('frente')})")
        o = m.get("orbita") or [0, 9, 0]
        row(o[1] - o[0] < 0.05 and o[0] > 1 and o[2] > 0.3 and m.get("luzes") == 13, f"gira em volta do ponto dado no HomeLayout, e as oito luzes dele acendem, com a da entrada, a da máquina e a dos três troféus ({o}, {m.get('luzes')} luzes)")
        row(m.get("reveza") == [0, True], f"as luzes em par se revezam ({m.get('reveza')})")
    for n, g in sorted((r.get("giros") or {}).items()):
        row(g["pecas"] > 0 and g["desvio"] < 0.02 and not g["paradas"] and not g["semPonto"] and not g["sobra"] and not g["simples"], f"casa {n}: as {g['pecas']} peças que giram ou balançam têm ponto no HomeLayout, mexem e não saem do eixo ({g})")
    z = (r.get("mostra") or [[], []])
    u = z[0]
    row(len(u) == 14 and all(u[k] is True for k in (0, 1, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13)) and u[2] is False and u[9][0] < 0.01, f"outro módulo mostra o salão com a pessoa na rua, e tira ({u})")
    row(z[1][:4] == ["1+", "1-", "1+", "1-"], f"e quem ouve sabe quando ele entra e sai ({z[1]})")
    paths = r.get("caminho") or []
    row(len(paths) == 14 and all(c[2] > 10 for c in paths), f"o caminho da câmera foi visto nas quatro casas e no prédio dos níveis 4, 10 e 30 ({[c[2] for c in paths]} quadros)")
    for c in paths:
        blocked = sum((c[4] or {}).values()) if isinstance(c[4], dict) else 0
        row(not c[3] and blocked <= c[2] * 0.15, f"casa {c[0]}, {'invadindo' if c[1] else 'o dono'}: a câmera não entra em nada e vê a pessoa (dentro de {c[3] or 'nada'}; na frente {c[4] or 'nada'}, de {c[2]} quadros)")
    row(len(r.get("olho") or []) == 7, "a câmera da rua foi vista nas quatro casas e no prédio dos níveis 4, 10 e 30")
    for o in r.get("olho") or []:
        row(o["quadros"] > 40 and o["dentro"] == 0 and o["perto"] >= 1.9 and o["zoom"] > 8 and near(o["longe"], o["zoom"], 0.05) and near(o["fim"], o["zoom"], 0.05) and o["olha"] > 0.95 and o["pulo"] < 1.5,
            f"casa {o['casa']}, saindo pela porta: a câmera nunca entra na casa ({o['dentro']} de {o['quadros']} quadros), chega a {o['perto']:.1f} da pessoa e volta aos {o['fim']:.1f} sem pular ({o['pulo']:.2f}) nem virar")
    for k in r.get("telas") or []:
        row(all(k["cheia"]) and k["sobra"] == 0, f"{k['w']}x{k['h']}: a passagem cobre a tela com a porta em qualquer canto, e aberta não sobra nada")
        ref = max(0.55, min(1.25, min(k["w"] / 1280, k["h"] / 720))) if k["w"] >= 0 else 1
        row(all(b[1] * b[4] >= 22 and b[2] * b[4] >= 12 and b[2] >= 22 and b[3] <= k["w"] for b in k["nomes"]), f"{k['w']}x{k['h']}: o letreiro cabe e dá para ler (o menor nome com {min(b[1] * b[4] for b in k['nomes']):.0f} px, a piada com {min(b[2] * b[4] for b in k['nomes']):.0f}; escala {ref:.2f})")
    errors = [q["text"][:220] for q in result.get("logs") or [] if q["kind"] == "MessageError" or re.search(r"\[Home|\[DoorFX|\[Ambience|\[Weather|\[ZoneLight|\[NightLights|\[Cutscenes", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
