#!/usr/bin/env python3
"""
Confere o DELEGADO ROBÔ (Config.Robo) do começo ao fim num servidor do Roblox de verdade, em cima do mapa publicado: o Robo, o Armored e o Combat
(servidor) ligados no RoboFight e no RoboScene (tela) de avenida/src, com três jogadores de mentira: dois batem e uma pessoa ainda está na lição.

    python3 avenida/tools/smoke/robo_check.py                  # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/robo_check.py --modelos        # com os modelos de verdade, carregados pelos IDs do Config (depois do envio)
    python3 avenida/tools/smoke/robo_check.py --arte [m.json]  # segue o caminho dos modelos do Blender com cubinhos no lugar das malhas (só os rótulos e as juntas)
    python3 avenida/tools/smoke/robo_check.py --tela=812x375   # o tamanho da tela de quem joga (o padrão é 844x390)
    python3 avenida/tools/smoke/robo_check.py --dump <a.json>  # também grava o que a tela desenhou em cada momento (as fotos saem daí)
    python3 avenida/tools/smoke/robo_check.py --script         # só escreve o script

O relógio é de mentira e anda depressa: um sábado de Brasília, a vez das 9h02. O servidor dá um passo a cada 0,1 s dele e a tela, 60 por segundo.
Dublês: os jogadores, o save e a carteira. Não exercitado: como fica na tela de um aparelho, o som, a física do tombo e a rede de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

SERVER = ("Registry", "Models", "Bonus", "NoteRain", "Armored", "Pace", "Combat", "Robo")
CLOCKED = ("RoboFight", "RoboScene", "RoboMini", "Cutscenes", "ArmoredTruck", "SceneKit", "FX", "Juice")
OURS = re.compile(r"Robo|ClientCheck|\[FX\]|Combat|Armored|Critters|Cutscenes")


def clocked(text):
    """O relógio e as esperas são os da conferência."""
    text = text.replace("os.clock()", "_G.Tela.Clock()").replace("task.wait(", "_G.Tela.Wait(").replace("task.delay(", "_G.Tela.Delay(")
    return re.sub(r"\b[Ww]orkspace:GetServerTimeNow\(\)", "_G.Tela.Clock()", text)


def client_source(name):
    text = cenas_check.client_source(name) if name != "Critters" else screens_check.client_source(name)
    text = text.replace('ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)")
    return clocked(text) if name in CLOCKED else text


def server_source(name, text):
    if name == "Models":  # carrega antes de o relógio da conferência andar: a espera dele é a de verdade (com --modelos ela não acabava nunca)
        return text
    return clocked(text.replace('game:GetService("Players")', "(_G.Tela.Players :: any)"))


ART = ("DelegadoRobo", "Rosquinha", "BuracoPe", "Rachadura", "MiniDelegado", "PecaSirene", "PecaDistintivo", "PecaBigode", "PecaBateria", "PecaPezinho")


def art_labels(path):
    """{ modelo = { rótulos } } do models.json, para o --arte: em cada rótulo o jogo põe um cubinho na origem do desenho, e o dump diz onde ele foi parar."""
    if not path:
        return "nil"
    with open(path, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    def one(r):  # o tamanho e o meio de verdade, para o jogo medir o modelo certo; as peças acesas (_Neon) vão com o nome inteiro
        glow = [p for p in r["parts"] if p.endswith("_Neon")]
        labels = sorted({p.split("_")[0] for p in r["parts"]} - {"Pivot"} - {p.split("_")[0] for p in glow}) + glow
        return "%s = { Size = Vector3.new(%s), Mid = Vector3.new(%s), %s }" % (r["name"], ", ".join(map(str, r["size"])), ", ".join(map(str, r["center"])), ", ".join('"%s"' % v for v in labels))
    return "{ " + ", ".join(one(rows[n]) for n in ART if n in rows) + " }"


def build_script(real=False, art=None, view=(844, 390)):
    names = screens_check.with_needs(("RoboFight", "RoboScene", "RoboMini"))
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list([(n, server_source(n, t)) for n, t in game_check.modules(game_check.GAME) if n in SERVER]),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        "local REAL_MODELS = " + ("true" if real else "false"), "local ART = " + art_labels(art), "local VIEW = { %d, %d }" % tuple(view),
        museum_check.HEAD, "local press = {}", 'local TextService = game:GetService("TextService")', "local AssetIds = require(Shared.AssetIds)", cenas_check._tree(),
        BODY, "return answer_(out)",
    ])


BODY = r"""
local Config, R, Pose = require(Shared.Config), require(Shared.RoboRules), require(Shared.RoboPose)
local C = Config.Robo
local L = C.Look
require(Shared.Locale).Set("pt")
local RealRun = game:GetService("RunService")
local clock = 1798254000 + 9 * 3600 + 150 - 75 -- sábado, 26/12/2026, 9h01min15 em Brasília: 75 s antes da primeira vez dele
local slots = {}
local function wait_(s) table.insert(slots, { At = clock + (s or 0), Thread = coroutine.running() }) coroutine.yield() return s or 0 end
local function delay_(s, fn, ...) table.insert(slots, { At = clock + s, Fn = fn, Args = { ... } }) end
local function wake()
	for i = #slots, 1, -1 do
		local one = slots[i]
		if clock >= one.At then
			table.remove(slots, i)
			if one.Thread then task.spawn(one.Thread) else task.spawn(one.Fn, table.unpack(one.Args)) end
		end
	end
end
local function signal()
	local s = { list = {}, waiting = {} }
	function s:Connect(fn) local key = {} s.list[key] = fn return { Disconnect = function() s.list[key] = nil end } end
	s.Once = s.Connect
	function s:Fire(...)
		local asleep = s.waiting
		s.waiting = {}
		for _, fn in table.clone(s.list) do fn(...) end
		for _, thread in asleep do task.spawn(thread, ...) end
	end
	function s:Wait() table.insert(s.waiting, coroutine.running()) return coroutine.yield() end
	return s
end

local place = Instance.new("Folder")
place.Name, place.Parent = "RoboStage", Workspace
local all, byCharacter = {}, {}
local function person(id, name, at)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.Name = name
	m.HumanoidRootPart.Anchored = true
	m:PivotTo(CFrame.new(at))
	m:SetAttribute("Stamina", 100)
	m:SetAttribute("MaxStamina", 100)
	m.Parent = place
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "Gui" .. name, game:GetService("StarterGui")
	local attributes = Instance.new("Folder")
	local p = {
		Character = m, UserId = id, Name = name, Parent = true, Gui = gui, CharacterAdded = signal(), ChildAdded = signal(),
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return gui end, FindFirstChild = function() return gui end, FindFirstChildOfClass = function() return gui end,
	}
	byCharacter[m] = p
	table.insert(all, p)
	return p
end
local GROUND = 3.1
local me, friend, newbie = person(11, "Eu", Vector3.new(100, GROUND, 9)), person(22, "Amigo", Vector3.new(97, GROUND, -8)), person(33, "Novato", Vector3.new(96, GROUND, 4))
local keys = Instance.new("ModuleScript") -- os controles do Roblox: um dublê que só conta se estão ligados
keys.Name = "PlayerModule"
keys.Source = "local keys = { On = true } function keys:Enable() keys.On = true end function keys:Disable() keys.On = false end return { GetControls = function() return keys end }"
keys.Parent = me.Gui
local controls = require(keys):GetControls()
local pre, beat, effect, event, attack, steps = signal(), signal(), signal(), signal(), signal(), {}
local Fake = {
	LocalPlayer = me, GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
	GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
	GetPlayerByUserId = function(_, id) for _, p in all do if p.UserId == id then return p end end return nil end,
}
local remotes = { Effect = { OnClientEvent = effect }, Event = { OnClientEvent = event } }
_G.Tela = {
	Clock = function() return clock end, Wait = wait_, Delay = delay_, Players = Fake,
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, TouchControlsEnabled = true, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = pre, PreRender = pre, PreSimulation = signal(), IsClient = function() return true end,
		BindToRenderStep = function(_, name, _, fn) steps[name] = fn end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
	StarterGui = { SetCoreGuiEnabled = function() end },
	Remotes = { WaitForChild = function(_, name) return remotes[name] or { FireServer = function() end, OnClientEvent = signal() } end }, Zone = 0,
	Pedestrians = { Each = function() end, Face = function() end },
	HomeInside = { Frame = function() return nil end, Prepare = function() end, Show = function() return false end, Hide = function() end, Shown = function() return false end, Now = function() return nil end, Changed = signal() }, HomeScene = { Busy = function() return false end },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.CameraType, camera.Parent = Enum.CameraType.Custom, place
Workspace.CurrentCamera = camera
out.shots, out.scenes = {}, {}

local pump
local ok, err = xpcall(function()
	-- 0) a arena no mapa publicado: por onde ele anda não tem nada sólido que passe da calçada
	do
		local params = OverlapParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, { place }, true
		local hits, reach = {}, C.Stomp.Roam + C.Stomp.Step
		for _, p in Workspace:GetPartBoundsInBox(CFrame.new(C.At[1], 13, C.At[2]), Vector3.new(reach * 2, 22, reach * 2), params) do
			table.insert(hits, p:GetFullName())
		end
		r.arena = hits
	end
	for name in table.clone(Config.Models) do
		local ours = name == L.Model or name == L.Donut or name == L.Hole or name == L.Crack or name == L.Mini or string.sub(name, 1, 4) == "Peca"
		if not (REAL_MODELS and ours) then Config.Models[name] = nil end
	end
	require(GameFolder.Models).Init()
	local store = game:GetService("ServerStorage"):FindFirstChild("Models3D") or Instance.new("Folder")
	store.Name, store.Parent = "Models3D", game:GetService("ServerStorage")
	local shelf = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	shelf.Name, shelf.Parent = "Models3D", ReplicatedStorage
	local function cubes(name, labels) -- um modelo de mentira: a Pivot e, por rótulo, um cubinho na origem do desenho
		local m = Instance.new("Model")
		m.Name = name
		for _, label in { "Pivot", table.unpack(labels) } do
			local cube = Instance.new("Part")
			local hex = string.match(label, "_(%x%x%x%x%x%x)_Neon$")
			cube.Name, cube.Size, cube.Anchored, cube.CFrame = if label == "Pivot" or hex then label else label .. "_FFFFFF", Vector3.one * 0.05, true, CFrame.identity
			if hex then cube.Material, cube.Color = Enum.Material.Neon, Color3.fromHex(hex) end
			cube:SetAttribute("Arte", name)
			cube.Parent = m
		end
		if labels.Size then
			local whole = Instance.new("Part")
			whole.Name, whole.Size, whole.CFrame, whole.Transparency, whole.Anchored, whole.Parent = string.match(labels[1], "^[^_]+") .. "_000000", labels.Size, CFrame.new(labels.Mid), 1, true, m
		end
		return m
	end
	for name, labels in ART or {} do cubes(name, labels).Parent = if table.find(C.Lend, name) then store else shelf end

	-- a tela
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local UIKit, FX = require(Client.UIKit), require(Client.FX)
	local view = Vector2.new(VIEW[1], VIEW[2])
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn)
		local b, t = realButton(props, text, fn)
		press[b] = fn
		return b, t
	end
	local heard, puffs, tossed = {}, 0, 0
	FX.Sound = function(name) heard[name] = (heard[name] or 0) + 1 return nil end
	local realPuff, realToss = FX.Puff, FX.Toss
	FX.Puff = function(...) puffs += 1 return realPuff(...) end
	FX.Toss = function(...) tossed += 1 return realToss(...) end
	require(Client.Skin).Enable()
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", me.Gui
	local Hud = require(Client.Hud)
	Hud.Mount(hudGui)
	local Fight, Scene, Truck, Cutscenes, Critters = require(Client.RoboFight), require(Client.RoboScene), require(Client.ArmoredTruck), require(Client.Cutscenes), require(Client.Critters)
	local bottom, scares = 0, 0
	local realScare = Critters.Scare
	Critters.Scare = function(...) scares += 1 return realScare(...) end
	Truck.Start()
	Fight.Start(function(px) bottom = px end)
	Scene.Start()
	-- sem as malhas do Roblox para carregar: FX.Folder já existe daqui em diante
	local fx = FX.Folder()
	local function litter() local n = 0 for _, d in fx:GetDescendants() do if d:IsA("BasePart") then n += 1 end end return n end
	local function names() local list = {} for _, d in fx:GetChildren() do list[d.Name] = (list[d.Name] or 0) + 1 end return list end

	-- o servidor
	local lesson = Config.Tutorial.Steps + 1
	local saves = {
		[me] = { Tutorial = lesson, Farm = 3, Weapons = { Soco = 1 }, Robo = { Parts = 0, Day = 0 } }, [friend] = { Tutorial = lesson, Farm = 5, Weapons = { Soco = 1, TacoAluminio = 1 } },
		[newbie] = { Tutorial = 1, Farm = 1, Weapons = { Soco = 1 } },
	}
	local wallet, told, sent = { [me] = 0, [friend] = 0, [newbie] = 0 }, {}, {}
	local plot = Instance.new("Model")
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function(p) return { Data = saves[p] } end }
	Registry.Economy = { AddWallet = function(p, v) wallet[p] += v end }
	Registry.Plots = { Of = function(p) return if p == me then plot else nil end, IndexOf = function() return nil end, Models = function() return {} end, IsInside = function() return false end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Remotes = {
		NotifyPlayer = function(p, key) table.insert(told, p.Name .. ":" .. key) end,
		Effect = { FireAllClients = function(_, name, at, extra) effect:Fire(name, at, extra) end },
		Event = { FireClient = function(_, p, kind, data)
			if kind == "Robo" then table.insert(sent, { p.Name, data.Kind, data, clock }) if p == me then event:Fire(kind, data) end end
		end },
		Attack = { OnServerEvent = attack },
	}
	Registry.Bonus, Registry.NoteRain, Registry.Armored = require(GameFolder.Bonus), require(GameFolder.NoteRain), require(GameFolder.Armored)
	Registry.Robo = require(GameFolder.Robo)
	local Robo, Armored, Combat = Registry.Robo, Registry.Armored, require(GameFolder.Combat)
	local everyone = Fake.GetPlayers
	Fake.GetPlayers = function() return {} end -- (o Init dá as armas a quem já entrou: aqui elas são postas à mão)
	Combat.Init()
	Armored.Step(0.1, clock)
	Robo.Step(clock)
	Fake.GetPlayers = everyone
	local bat = Instance.new("Tool")
	bat.Name = "TacoAluminio"
	bat:SetAttribute("WeaponId", "TacoAluminio")
	bat.Parent = friend.Character
	local function said(line) local n = 0 for _, t in told do if t == line then n += 1 end end return n end
	local function got(p, kind) local n, last = 0, nil for _, s in sent do if s[1] == p.Name and s[2] == kind then n += 1 last = s[3] end end return n, last end
	local function robo() return Workspace:FindFirstChild("DelegadoRobo") end
	local function phase() return robo() and robo():GetAttribute("Phase") end
	local function put(p, x, z, lookX, lookZ)
		local at = Vector3.new(x, GROUND, z)
		p.Character:PivotTo(if lookX then CFrame.lookAt(at, Vector3.new(lookX, GROUND, lookZ)) else CFrame.new(at))
	end
	local function spot(p) return p.Character.HumanoidRootPart.Position end
	local function hitFrom(p, weapon) attack:Fire(p, weapon) end

	-- o desenho de um instante, para as fotos: cada peça que a tela pôs na rua
	local function scene(name, extra, root)
		if out.scenes[name] then return end
		local list, art, groups = {}, {}, {}
		for _, d in (root or fx):GetDescendants() do
			if d:IsA("BasePart") and d:GetAttribute("Arte") then
				if d.Position.Y > -30 and d.Position.Y < 1400 then
					if not groups[d.Parent] then groups[d.Parent] = #art + 1 end
					local row = { d:GetAttribute("Arte"), groups[d.Parent], string.match(d.Name, "^[^_]+"), d.Size.X, tonumber(d.Color:ToHex(), 16) }
					for _, v in { d.CFrame:GetComponents() } do table.insert(row, math.round(v * 10000) / 10000) end
					table.insert(art, row)
				end
			elseif d:IsA("BasePart") and d.Transparency < 0.98 and d.LocalTransparencyModifier < 0.98 and d.Position.Y > -30 and d.Position.Y < 1400 then
				local x, y, z, a, b, c2, d2, e, f, g, h, i = d.CFrame:GetComponents()
				local mesh = d:FindFirstChildOfClass("SpecialMesh")
				local shape = if mesh and mesh.MeshType == Enum.MeshType.Sphere then 0 elseif d:IsA("WedgePart") then 3 elseif d:IsA("Part") and d.Shape == Enum.PartType.Cylinder then 2 elseif d:IsA("Part") and d.Shape == Enum.PartType.Ball then 0 else 1
				local row = { shape }
				for _, v in { x, y, z, a, b, c2, d2, e, f, g, h, i, d.Size.X, d.Size.Y, d.Size.Z } do table.insert(row, math.round(v * 1000) / 1000) end
				table.insert(row, tonumber(d.Color:ToHex(), 16))
				table.insert(row, if d.Material == Enum.Material.Neon then "Neon" elseif d.Material == Enum.Material.Metal then "Metal" else "SmoothPlastic")
				table.insert(row, math.round(d.Transparency * 100) / 100)
				table.insert(row, if d.CastShadow then 1 else 0)
				table.insert(list, row)
			end
		end
		local people = {}
		for _, p in all do local cf = p.Character.HumanoidRootPart.CFrame table.insert(people, { p.Name, cf.Position.X, cf.Position.Y, cf.Position.Z, math.atan2(-cf.LookVector.X, -cf.LookVector.Z) }) end
		local cam = camera.CFrame
		local shot = { parts = list, art = art, people = people, eye = { cam.Position.X, cam.Position.Y, cam.Position.Z }, look = { cam.LookVector.X, cam.LookVector.Y, cam.LookVector.Z }, lens = camera.FieldOfView, scene = Scene.On() }
		for k, v in extra or {} do shot[k] = v end
		out.scenes[name] = shot
	end
	local function keep(name, gui) if gui and not out.shots[name] then out.shots[name] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(gui)) } end end

	-- o quadro: 60 por segundo do relógio de mentira, uns tantos por quadro de verdade
	local cost, frames, worst, serverSince, trucks = 0, 0, 0, 0, 0
	local watch = nil
	local RATE = 7
	local function tick()
		clock += 1 / 60
		wake()
		serverSince += 1 / 60
		if serverSince >= 0.0999 then
			serverSince = 0
			Robo.Step(clock)
			Armored.Step(0.1, clock)
			if Workspace:FindFirstChild("CarroForte") then trucks += 1 end
		end
		if watch then watch() end
		if camera.CameraType == Enum.CameraType.Custom then -- a câmera do Roblox, por alto: atrás do boneco, olhando para o meio da arena
			local at = spot(me) + Vector3.new(0, 2, 0)
			local way = Vector3.new(C.At[1], at.Y, C.At[2]) - at
			way = if way.Magnitude > 1 then way.Unit else Vector3.new(1, 0, 0)
			camera.CFrame = CFrame.lookAt(at - way * 13 + Vector3.new(0, 5, 0), at + way * 10 + Vector3.new(0, 3, 0))
		end
		for _, fn in table.clone(steps) do fn(1 / 60) end
		beat:Fire(1 / 60)
		local t0 = os.clock()
		pre:Fire(1 / 60)
		local spent = os.clock() - t0
		cost += spent
		frames += 1
		worst = math.max(worst, spent)
	end
	local failed
	pump = RealRun.Heartbeat:Connect(function()
		for _ = 1, RATE do
			if failed then return end
			local fine, why = pcall(tick)
			if not fine then failed = why end
		end
	end)
	local function until_(limit, fn)
		local t0 = clock
		while not fn() do
			if failed then error("o quadro quebrou: " .. tostring(failed)) end
			if clock - t0 > limit then return false end
			task.wait()
		end
		return true
	end

	-- 1) o último minuto: o aviso, o relógio do canto, o chão tremendo; o carro-forte cede a vez
	r.early = { Fight.Eta() == nil, #told, Truck.Eta() == nil, Robo.Busy() }
	me:SetAttribute("Tutorial", lesson)
	until_(20, function() return clock > R.Next(clock) - C.Counter + 0.5 end)
	r.warned = { said("Eu:ROBO_SOON"), said("Amigo:ROBO_SOON"), said("Novato:ROBO_SOON"), Robo.Busy() }
	r.eta = { Fight.Eta() or -1, Truck.Eta() == nil }
	until_(70, function() return R.Next(clock) - clock < 3 end)
	r.rumble = { heard.Pistons or 0, scares }
	r.quiet = robo() == nil

	-- 2) a entrada
	local lampRest, bumps = {}, {}
	for _, d in Workspace.Map:GetDescendants() do
		if d:IsA("BasePart") and d.Parent and d.Parent.Name == "StreetLamp" and (Vector3.new(d.Position.X, 0, d.Position.Z) - Vector3.new(C.At[1], 0, C.At[2])).Magnitude < L.Lamps.Reach then lampRest[d] = d.CFrame end
		if d:IsA("BasePart") and math.abs(d.Position.X - L.Bump.X) < L.Bump.Reach and (d.Name == "SpeedBump" or d.Parent.Name == "SpeedBump") then table.insert(bumps, d) end
	end
	local before = litter()
	r.came = until_(5, function() return phase() == "enter" end)
	local start = robo():GetAttribute("Start")
	r.on = until_(0.3, function() return Scene.On() == "Enter" end)
	r.taken = { camera.CameraType == Enum.CameraType.Scriptable, controls.On == false, _G.Tela.ProximityPromptService.Enabled == false }
	local swing, up, title, shadowAt, landed = 0, -1, false, nil, false
	watch = function()
		local t = clock - start
		if t < 1.7 then up = math.max(up, camera.CFrame.LookVector.Y) end
		for part, rest in lampRest do swing = math.max(swing, (part.Position - rest.Position).Magnitude) end
		local gui = me.Gui:FindFirstChild("AvenidaCinema")
		local name = gui and gui:FindFirstChild("RoboTitle", true)
		if name and name.Visible then title = true end
		if t > 0.7 then scene("entrada_sombra") end
		if t > 0.32 then scene("entrada_chao") end
		if t > 1.42 then scene("entrada_caindo") end
		if t > 1.56 then scene("entrada_perto") end
		if t > 1.63 then scene("entrada_quase") end
		if t > 1.75 then scene("entrada_pouso") end
		if t > 2.7 then scene("entrada_bracos") end
		if t > 3.7 then scene("entrada_continencia") keep("entrada", gui) end
	end
	r.entered = until_(6, function() return phase() == "fight" end)
	until_(0.4, function() return Scene.On() == nil end)
	watch = nil
	local live = Fight.Live()
	r.enter = { up, swing, title, Scene.On() == nil, camera.CameraType == Enum.CameraType.Custom, controls.On == true, _G.Tela.ProximityPromptService.Enabled == true }
	r.fightAt = clock - start
	local hidden = 0
	for _, part in bumps do if part.LocalTransparencyModifier == 1 then hidden += 1 end end
	r.bump = { hidden, #bumps }
	until_(1.5, function() return false end)
	local crooked = 0
	for part, rest in lampRest do if (part.Position - rest.Position).Magnitude > 1e-3 then crooked += 1 end end
	r.lamps = { crooked }
	local count = 0
	for _ in lampRest do count += 1 end
	r.lamps[2] = count
	r.pieces = { #live.Body.Pieces, live.Body.Made }

	-- 3) a briga: o amigo bate de taco, sempre pelas costas quando a portinha abre; eu desvio de quase tudo (de cada golpe, um eu levo de propósito)
	local marks = { Stomp = {}, Donut = {}, Siren = {} } -- de cada golpe, quanto tempo o aviso ficou no chão antes de valer
	local seen, wrong, doors, goods, lastAct, tookOf, wantOf, open = nil, {}, 0, 0, nil, {}, { Stomp = true, Donut = true, Siren = true }, 0
	local lives, lost, jumped, bars, maxParts = {}, {}, 0, 0, 0
	local realHit = Robo.Hit
	local hitting, groups = {}, {} -- quem bateu há pouco (muda a conta da vida) e, com as mesmas pessoas, quanto valeu a pancada fora e na portinha
	Robo.Hit = function(p, weapon, damage)
		local was = robo() and robo():GetAttribute("Life")
		local counted, good = realHit(p, weapon, damage)
		if counted then hitting[p.UserId] = { clock, weapon } end
		if counted and p == friend then
			local share = was - ((robo() and robo():GetAttribute("Life")) or 0)
			table.insert(if good then lives else lost, share)
			if good then goods += 1 end
			local key = ""
			for _, one in all do local h = hitting[one.UserId] if h and clock - h[1] <= C.Fight.Active then key ..= one.UserId .. h[2] end end
			local group = groups[key] or { {}, {} }
			groups[key] = group
			if share < was then table.insert(group[if good then 2 else 1], share) end
		end
		return counted, good
	end
	local swings, closeUntil = 0, 0
	local lamp = { Full = {}, Low = 0 } -- a luz da sirene: as cores dela; e quantas vezes ela acendeu com os gráficos leves
	local function lit()
		local live = Fight.Live()
		local light = live and live.Body.Light
		if light and light.Brightness > 0 then
			if me:GetAttribute("LowGfx") then lamp.Low += 1 else lamp.Full[if light.Color.R > light.Color.B then "vermelha" else "azul"] = true end
		end
	end
	local function brain()
		if phase() ~= "fight" then return end
		lit()
		local t = Fight.Live()
		local act = t and t.Act
		local x, z, yaw = robo():GetAttribute("X"), robo():GetAttribute("Z"), robo():GetAttribute("Yaw")
		if act then x, z, yaw = R.At(act, clock) end
		-- o aviso no chão: existe desde o começo do golpe?
		if act and act ~= lastAct then
			lastAct = act
			seen = { act = act, from = nil }
		end
		local mark = t and t.Mark
		if act and seen and seen.act == act and not seen.from and mark and mark.Home.Parent and #mark.Home:GetChildren() > 0 then
			seen.from = clock
			table.insert(marks[act.Kind], act.At + act.Warn - clock)
		end
		if t then
			if #t.Body.Parts > 0 then maxParts = math.max(maxParts, litter()) end
			if t.Body.Lit == "" then table.insert(wrong, "sem luz") end
		end
		if me.Gui:FindFirstChild("AvenidaRobo") and me.Gui.AvenidaRobo.Enabled then bars += 1 end
		local since = if act then clock - act.At else 0
		local behind = act ~= nil and act.Kind == "Stomp" and since > act.Warn + C.Stomp.Open and since < act.Warn + C.Stomp.Stuck
		-- o amigo: atrás dele na hora boa, do lado no resto
		local bx, bz = R.Back(x, z, yaw, if behind then C.Box[2] / 2 + 2.2 else 11)
		local danger = act ~= nil and since < act.Warn and act.Kind == "Stomp"
		put(friend, bx + (if danger then 14 else 0), bz, x, z)
		if not danger then
			swings += 1
			hitFrom(friend, "TacoAluminio")
		end
		-- eu: no caminho do golpe que ainda não levei; dos outros, longe
		local mx, mz, my = x - 17, z + 11, GROUND
		if act then
			local take = wantOf[act.Kind] and not tookOf[act.Kind]
			if act.Kind == "Stomp" then
				if take then mx, mz = act.SX + 2, act.SZ + 1 else local ax, az = R.Back(x, z, yaw, 12) mx, mz = ax, az + 9 end
			elseif act.Kind == "Donut" then
				local s = act.Spots[1]
				if take then mx, mz = s.X + 1, s.Z else mx, mz = R.Back(x, z, yaw, 14) end
			else
				local beam = R.Beam(act, clock)
				if take then mx, mz = R.Back(x, z, act.Yaw, -16) else -- na frente dele, para onde quer que esteja virado
					mx, mz = x - 14, z + 3
					if beam then my = GROUND + 4 jumped += 1 end -- pulou: o facho passa por baixo
				end
			end
		elseif t and #t.Lying > 0 and me.Character:GetAttribute("Stamina") < 100 then
			mx, mz = t.Lying[1].X, t.Lying[1].Z
		end
		if clock < closeUntil then mx, mz = R.Back(x, z, yaw, 6) my = GROUND end
		me.Character:PivotTo(CFrame.lookAt(Vector3.new(mx, my, mz), Vector3.new(x, my, z)))
		if since < act_warn(act) or not act then hitFrom(me, "Soco") end
		-- fotos
		if act and act.Kind == "Stomp" and since > act.Warn * 0.72 and since < act.Warn then scene("pisada", { life = t.Life }) keep("briga_pisada", me.Gui:FindFirstChild("AvenidaRobo")) end
		if behind and since > act.Warn + 1.6 then scene("portinha", { life = t.Life }) keep("briga_costas", me.Gui:FindFirstChild("AvenidaRobo")) end
		if act and act.Kind == "Donut" and since > act.Warn + 0.9 then scene("rosquinha", { life = t.Life }) end
		if act and act.Kind == "Donut" and since > act.Warn - 0.35 and since < act.Warn then scene("rosquinha_ar") end
		if act and act.Kind == "Siren" and since > act.Warn + 1.6 then scene("facho", { life = t.Life }) end
		if act and act.Kind == "Siren" and since > act.Warn * 0.7 and since < act.Warn then scene("facho_aviso") end
	end
	function act_warn(act) return if act then act.Warn else 0 end
	local caughtAt = {}
	event:Connect(function(_, data)
		if data.Kind == "Caught" then tookOf[data.What] = data caughtAt[data.What] = { false, me.Character:GetAttribute("ProtectedUntil") - clock, Robo.Held(me) } me.Character:SetAttribute("Stamina", 40) end
	end)
	put(newbie, 97, 3) -- fica parado na frente dele, na lição: não leva nada
	local gone = {}
	local heldFor = 0
	watch = function()
		brain()
		if steps.RoboHold then heldFor += 1 / 60 end
		local t = Fight.Live()
		if t and t.Body.Gone.PortaSolta and not gone.At then gone.At = t.Life end
		if t and t.Phase == "fight" then
			local door = t.Body.At.Portinha
			local hinge = t.Body.Joints.Portinha.At
			local turn = door.Rotation:Inverse() * t.Body.At.Tronco.Rotation
			local angle = math.deg(select(2, turn:ToAxisAngle()))
			if angle > 90 then open += 1 end
		end
	end
	cost, frames, worst = 0, 0, 0
	local fightFrom, puffsFrom = clock, puffs
	closeUntil = clock + 7 -- eu bato o bastante para valer o prêmio; os golpes eu levo depois
	r.won = until_(C.Long + 5, function() return phase() == "down" end)
	r.seconds, r.puffs = clock - fightFrom, (puffs - puffsFrom) / (clock - fightFrom)
	watch = nil
	Robo.Hit = realHit
	r.cost = { cost / math.max(frames, 1) * 1000, worst * 1000, frames }
	local least = {}
	for kind, list in marks do local low = 99 for _, v in list do low = math.min(low, v) end least[kind] = { #list, low } end
	r.marks = least
	local function mean(list) local sum = 0 for _, v in list do sum += v end return if #list > 0 then sum / #list else 0 end
	r.times = { mean(lives), mean(lost), #lives, #lost, {} }
	for _, group in groups do if #group[1] > 0 and #group[2] > 0 then table.insert(r.times[5], mean(group[2]) / mean(group[1])) end end
	r.taken3 = { tookOf.Stomp ~= nil, tookOf.Donut ~= nil, tookOf.Siren ~= nil }
	r.caught, r.held = caughtAt, heldFor
	r.velocity = { tookOf.Stomp and tookOf.Stomp.Velocity ~= nil and tookOf.Stomp.Velocity.Magnitude or 0, tookOf.Siren ~= nil and tookOf.Siren.Velocity == nil }
	r.newbie = { got(newbie, "Caught") }
	r.ate = { (got(me, "Ate")), me.Character:GetAttribute("Stamina") }
	r.fight = { bars, bottom, open, swings, maxParts, wrong, gone.At, jumped }

	-- 4) a queda: a cena, a peça, a coroa, o cartão
	local fallAt = robo():GetAttribute("Since")
	r.down = { until_(0.3, function() return Scene.On() == "Down" end), robo():GetAttribute("Top") }
	local flew, balloon, low, card = false, false, 99, nil
	watch = function()
		local t = clock - fallAt
		for _, f in fx:GetChildren() do if f.Name == "Peca" then flew = true end end
		if me.Gui:FindFirstChild("AvenidaRoboBalao") then balloon = true keep("balao", me.Gui.AvenidaRoboBalao) end
		if t > 1.3 then scene("queda_giro") end
		if t > 2.35 then scene("queda_tombando") end
		if t > 3.1 then scene("queda_chao") end
		if t > 3.75 then scene("queda_corte") end
		if t > 4.6 then scene("queda_cabeca") end
		if t > 6.6 then scene("queda_peca") end
		local live2 = Fight.Live()
		if live2 and t > 5 then low = math.min(low, live2.Body.At.Cabeca.Position.Y) end
		card = card or me.Gui:FindFirstChild("AvenidaRoboCard")
		if card and card.Parent then r.cardFrom, r.cardTo = r.cardFrom or t, t end
		if card and card.Parent and not out.shots.cartao and t > 10.5 then keep("cartao", card) end
	end
	put(friend, 104, -14, 118, 0) put(me, 103, 6, 118, 0)
	r.fell = until_(9, function() return Scene.On() == nil end)
	r.back = { clock - fallAt, camera.CameraType == Enum.CameraType.Custom, controls.On == true }
	until_(C.Down + 2, function() return robo() == nil end)
	watch = nil
	r.show = { flew, balloon, low, card ~= nil }
	local _, prize = got(me, "Prize")
	local _, prize2 = got(friend, "Prize")
	r.prize = { me = prize, friend = prize2, newbie = (got(newbie, "Prize")), wallet = { wallet[me], wallet[friend], wallet[newbie] }, save = saves[me].Robo, save2 = saves[friend].Robo, plot = plot:GetAttribute("RoboParts") }
	r.crown = me.Gui:FindFirstChild("AvenidaCrown") ~= nil and me.Gui.AvenidaCrown.Adornee == friend.Character:FindFirstChild("Head")
	until_(9, function() return me.Gui:FindFirstChild("AvenidaRoboCard") == nil end)
	r.closed = me.Gui:FindFirstChild("AvenidaRoboCard") == nil
	task.wait(0.6)
	local shown = 0
	for _, part in bumps do if part.LocalTransparencyModifier == 0 then shown += 1 end end
	r.clean = { litter() - before, Fight.Live() == nil, shown == #bumps, bottom, me.Gui:FindFirstChild("AvenidaRobo") ~= nil and me.Gui.AvenidaRobo.Enabled, trucks }
	r.noise1, r.names = tossed, names()

	-- 5) a volta seguinte é do carro-forte, na hora dele
	local truckAt = nil
	clock = R.Truck(clock) - 1
	until_(3, function() if Workspace:FindFirstChild("CarroForte") then truckAt = clock return true end return false end)
	r.truck = { truckAt ~= nil and truckAt % C.Every or -1, robo() == nil }
	if Workspace:FindFirstChild("CarroForte") then -- ele vai embora daqui: a conferência dele é o forte_check
		Fake.GetPlayers = function() return {} end
		Armored.Step(0.1, clock)
		Fake.GetPlayers = everyone
	end

	-- 6) de novo no mesmo sábado, com PULAR: só o dinheiro, e menos; e a pessoa que pulou volta na hora
	local spentTrucks = trucks
	clock = R.Next(clock) - 1
	until_(3, function() return phase() == "enter" end)
	until_(0.3, function() return Scene.On() == "Enter" end)
	local skip = me.Gui:FindFirstChild("AvenidaCinema") and me.Gui.AvenidaCinema:FindFirstChild("Skip")
	r.skip = { skip ~= nil }
	if skip then
		press[skip]()
		until_(0.3, function() return Scene.On() == nil end)
		table.insert(r.skip, Scene.On() == nil and camera.CameraType == Enum.CameraType.Custom and controls.On)
	end
	until_(6, function() return phase() == "fight" end)
	local walletWas = wallet[me]
	closeUntil = clock + 12 -- eu bato o bastante para valer o prêmio
	watch = brain
	-- quem entra no meio da briga: a tela já desenha tudo de uma vez
	until_(3, function() return false end)
	Robo.Hit(me, "TacoAluminio", 0)
	r.again = { until_(C.Long + 5, function() return phase() == "down" end) }
	watch = nil
	local _, second = got(me, "Prize")
	r.second = { second.Money, second.Part == nil, wallet[me] - walletWas, saves[me].Robo.Parts }
	until_(C.Down + 2, function() return robo() == nil end)

	-- 7) menos movimento e gráficos leves; ninguém bate direito: ele vai embora rindo e paga metade
	me:SetAttribute("LowGfx", true)
	me:SetAttribute("LessMotion", true)
	clock = R.Next(clock) - 1
	until_(3, function() return phase() == "enter" end)
	local puffsWas, puffsAt = puffs, clock
	local filmed, named = false, false
	watch = function()
		if Scene.On() then filmed = true end
		if me.Gui:FindFirstChild("AvenidaRoboTitle") then named = true end
	end
	put(me, 97, 9, 118, 0)
	until_(6, function() return phase() == "fight" end)
	local still = Fight.Live()
	r.still = { filmed, named, #still.Body.Pieces }
	watch = function() -- só eu, e só um pouco
		if Scene.On() then filmed = true end
		local x, z = robo():GetAttribute("X"), robo():GetAttribute("Z")
		put(friend, 60, 20)
		lit()
		if clock - robo():GetAttribute("Start") < 24 then put(me, x - 5.5, z, x, z) hitFrom(me, "Soco") else put(me, 84, 30) end
	end
	r.left = until_(C.Long + 8, function() return phase() == "leave" end)
	local _, half = got(me, "Prize")
	local body, hot = still.Body, {}
	for color in lamp.Full do table.insert(hot, color) end
	table.sort(hot)
	r.lamp = { hot, lamp.Low, body.Light ~= nil and body.Light.Shadows == false }
	r.half = { half.Won, half.Money, half.Part == nil, half.Left, filmed, (puffs - puffsWas) / (clock - puffsAt) }
	watch = nil
	local gonePhase = until_(C.Leave + 3, function() return robo() == nil end)
	until_(10, function() return me.Gui:FindFirstChild("AvenidaRoboCard") == nil end)
	r.end_ = { gonePhase, Fight.Live() == nil, controls.On }
	task.wait(1.8) -- (a poeira some pelo relógio do Roblox)
	r.litter, r.names2 = litter() - before, names()
	r.heard = heard

	-- 8) o servidor esvaziou no meio: ele some, e o modelo emprestado também
	local fake = L.Crack
	if not store:FindFirstChild(fake) then cubes(fake, { "Buraco" }).Parent = store end
	r.lend = { shelf:FindFirstChild(fake) == nil }
	clock = R.Next(clock) - C.Counter - 1
	until_(0.5, function() return false end)
	table.insert(r.lend, shelf:FindFirstChild(fake) == nil)
	until_(1.5, function() return shelf:FindFirstChild(fake) ~= nil end)
	table.insert(r.lend, shelf:FindFirstChild(fake) ~= nil)
	clock = R.Next(clock) - 1
	until_(3, function() return phase() == "enter" end)
	Fake.GetPlayers = function() return {} end
	until_(1, function() return robo() == nil end)
	r.empty = robo() == nil
	Fake.GetPlayers = everyone
	until_(0.3, function() return false end)
	table.insert(r.lend, shelf:FindFirstChild(fake) == nil and store:FindFirstChild(fake) ~= nil)
	r.free = { Fight.Live() == nil, controls.On, camera.CameraType == Enum.CameraType.Custom }

	-- 9) o canto do MINI DELEGADO no salão da casa (o salão é um lugar vazio no céu): sem peça, com três, com quatro e com as cinco
	me:SetAttribute("LowGfx", false)
	me:SetAttribute("LessMotion", false)
	local Mini, inside, hall, open_ = require(Client.RoboMini), _G.Tela.HomeInside, CFrame.new(400, 900, 0) * CFrame.Angles(0, 0.7, 0), false
	inside.Frame = function() return hall end
	inside.Shown = function() return open_ end
	local plots = Workspace:FindFirstChild("Plots")
	local made = plots == nil or plots:FindFirstChild("Plot1") == nil
	if not plots then plots = Instance.new("Folder") plots.Name, plots.Parent = "Plots", Workspace end
	if made then local one = Instance.new("Model") one.Name, one.Parent = "Plot1", plots end
	local home = plots.Plot1
	Mini.Start()
	local function stand_(x, z) me.Character:PivotTo(hall * CFrame.new(x, 3, z)) end
	local function visit(parts)
		if open_ then open_ = false inside.Changed:Fire(1, false) end
		home:SetAttribute("RoboParts", parts)
		stand_(0, -30)
		open_ = true
		inside.Changed:Fire(1, true)
		until_(0.2, function() return false end)
		local folder = Workspace:FindFirstChild("AvenidaRoboMini")
		local found = { Text = nil, Parts = 0, Lost = 0, Dark = 0 }
		if folder then
			local spot_ = Mini.Now().Frame.Position
			for _, d in folder:GetDescendants() do
				if d:IsA("BasePart") then
					found.Parts += 1
					if (d.Position - spot_).Magnitude > 5 or d.Position.Y < spot_.Y - 0.1 then found.Lost += 1 end
					if d.Color == Color3.fromRGB(34, 38, 62) then found.Dark += 1 end
				elseif d:IsA("TextLabel") then found.Text = d.Text end
			end
		end
		return found
	end
	local function salutes() return heard[L.Sounds.Salute[1]] or heard[L.Sounds.Salute[2]] or 0 end
	r.mini = { visit(0), visit(3), visit(4), visit(5) }
	local body = Mini.Now().Body
	local function arm() return math.deg((Mini.Now().Body.At.OmbroD.Rotation * Vector3.new(0, -1, 0)):Angle(Vector3.new(0, -1, 0))) end -- quanto o braço subiu
	local rest, was = arm(), salutes()
	stand_(0, -5) -- entrou
	until_(L.Home.Salute * 0.6, function() return false end)
	local up = arm()
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.lookAt((hall * CFrame.new(-1.5, 6.4, 4.5)).Position, (hall * CFrame.new(3.6, 1.6, -6)).Position)
	scene("mini", { hall = { hall:GetComponents() } }, Workspace.AvenidaRoboMini)
	until_(L.Home.Salute, function() return false end)
	local down_ = arm()
	stand_(0, -30) -- foi até o cofre e voltou logo: outra continência não
	until_(1, function() return false end)
	stand_(0, -5)
	until_(1, function() return false end)
	r.salute = { rest, up, down_, salutes() - was, #body.Pieces }
	cost, frames, worst = 0, 0, 0
	until_(2, function() return false end)
	r.miniCost = { cost / math.max(frames, 1) * 1000, worst * 1000 }
	visit(3)
	stand_(0, -5)
	until_(0.15, function() return false end)
	scene("espantalho", { hall = { hall:GetComponents() } }, Workspace.AvenidaRoboMini)
	home:SetAttribute("RoboParts", 4) -- a peça de hoje chegou com o salão na tela
	until_(0.2, function() return false end)
	r.grew = Mini.Now().Sign.Text
	open_ = false
	inside.Changed:Fire(1, false)
	r.gone = { Workspace:FindFirstChild("AvenidaRoboMini") == nil, Mini.Now() == nil }
	home:SetAttribute("RoboParts", nil)
	if made then home:Destroy() end
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
for _, p in all do p.Gui:Destroy() end
place:Destroy()
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"o Delegado Robô roda inteiro, três vezes, sem erro {get('err') or ''}")
    row(get("arena") == [], f"no mapa publicado, nada sólido no caminho dele {(get('arena') or ['?'])[:4]}")
    row(get("early") == [True, 0, True, False], f"75 s antes, nada ainda ({get('early')})")
    row(get("warned") == [1, 1, 0, True], f"um minuto antes o aviso sai uma vez, só para quem já passou da lição ({get('warned')})")
    eta = get("eta") or [0, False]
    row(58 < eta[0] <= 60 and eta[1], f"o relógio do canto conta para ele, e o carro-forte não promete nada ({eta})")
    rumble = get("rumble") or [0, 0]
    row(3 <= rumble[0] <= 6 and rumble[1] >= 4 and get("quiet"), f"o chão treme de 10 em 10 s e os pombos voam ({rumble})")
    row(get("came") and get("on") and get("taken") == [True, True, True], f"a cena da entrada começa e prende a câmera e os controles ({get('on')}, {get('taken')})")
    enter = get("enter") or [0, 0, False]
    row(enter[0] > 0.5 and 0.2 < enter[1] < 4 and enter[2], f"a câmera olha para o céu ({enter[0]:.2f}), os postes balançam ({enter[1]:.2f} studs) e o nome aparece")
    row(get("entered") and enter[3:] == [True] * 4 and 4.3 < (get("fightAt") or 0) < 5.2, f"acaba na hora e devolve câmera, controles e botões ({enter[3:]}, {get('fightAt')})")
    bump, lamps = get("bump") or [0, 0], get("lamps") or [9, 0]
    row(bump[1] > 0 and bump[0] == bump[1], f"a lombada some debaixo dele ({bump})")
    row(lamps[0] == 0 and lamps[1] > 4, f"os postes voltam exatamente para o lugar ({lamps})")
    pieces = get("pieces") or [0, None]
    row(pieces[0] > (15 if pieces[1] else 200), f"o robô tem {pieces[0]} peças ({'o modelo' if pieces[1] else 'as peças redondas'})")
    row(get("won") and 35 < (get("seconds") or 0) < 130, f"dois batendo (um de taco, um no soco): {get('seconds')} s")
    marks = get("marks") or {}
    row(all(marks.get(k, [0, 0])[0] > 0 and marks[k][1] >= 1.1 for k in ("Stomp", "Donut", "Siren")), f"cada golpe fica avisado no chão por pelo menos 1,1 s ({marks})")
    times = get("times") or [0, 1, 0, 0, []]
    row(times[2] >= 4 and times[4] and all(2.95 < v < 3.05 for v in times[4]), f"na portinha a pancada vale por 3 ({times})")
    row(get("taken3") == [True] * 3 and get("velocity", [0, False])[0] > 30 and get("velocity")[1], f"os três golpes pegam quem fica ({get('taken3')}, {get('velocity')})")
    caught = get("caught") or {}
    row(len(caught) == 3 and all(v[1] > 1.5 and v[2] for v in caught.values()) and 3 < (get("held") or 0) < 12, f"quem leva fica parado ({get('held')} s ao todo), protegido e sem atacar por um instante ({caught})")
    row(get("newbie") == [0], f"quem está na lição não leva nada ({get('newbie')})")
    row((get("ate") or [0])[0] >= 1, f"a rosquinha parada devolve o fôlego ({get('ate')})")
    fight = get("fight") or [0] * 8
    row(fight[0] > 300 and fight[2] > 60 and fight[5] == [], f"a vida aparece no alto e a portinha abre ({fight})")
    row(fight[6] is not None and 0.3 < fight[6] <= 0.6, f"com 60% da vida ele perde a porta ({fight[6]})")
    row(fight[4] < 520, f"no pior momento a tela tem {fight[4]} peças da briga")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 2.5, f"o que custa na tela: {cost[0]:.2f} ms por quadro (o pior, {cost[1]:.1f} ms, em {cost[2]})")
    row((get("down") or [False])[0] and get("fell") and get("back", [0, False, False])[1:] == [True, True], f"a queda passa e devolve a câmera ({get('down')}, {get('back')})")
    show = get("show") or [False] * 4
    row(show[0] and show[1] and show[3], f"a peça voa para a mão, a cabeça promete voltar e o cartão aparece ({show})")
    row(7 < (get("cardFrom") or 0) < 8.5 and 13.5 < (get("cardTo") or 0) < 16, f"o cartão espera a cena acabar e fica uns 7 s ({get('cardFrom')} a {get('cardTo')} s)")
    row(show[2] < -5, f"a cabeça some no bueiro ({show[2]})")
    prize = get("prize") or {}
    mine, his = prize.get("me") or {}, prize.get("friend") or {}
    row(mine.get("Won") and mine.get("Part") == 1 and mine.get("Left") == 4 and mine.get("Money") == prize["wallet"][0] and prize["save"]["Parts"] == 1 and prize.get("plot") == 1, f"o prêmio: dinheiro uma vez, a primeira peça e o salão avisado ({mine}, {prize.get('wallet')})")
    row(his.get("Part") == 1 and his.get("Top") is True and prize.get("save2", {}).get("Parts") == 1 and prize.get("newbie") == 0 and prize["wallet"][2] == 0, f"o amigo também, e quem não bateu não ganha ({his})")
    row(get("crown") is True and get("down", [0, 0])[1] == 22, "a coroa vai para quem mais bateu")
    clean = get("clean") or [9]
    row(get("closed") and clean[0] <= 0 and clean[1:4] == [True, True, 0] and clean[4] is not True, f"depois não sobra nada dele na rua ({clean}, {get('names')})")
    row(clean[-1] == 0, f"o carro-forte não veio junto ({clean[-1]})")
    truck = get("truck") or [0, False]
    row(149 < truck[0] < 152 and truck[1], f"e na volta seguinte veio, na hora de sempre ({truck})")
    row(get("skip") == [True, True], f"o PULAR funciona e devolve tudo ({get('skip')})")
    second = get("second") or [0, False, 0, 0]
    row(second[1] and second[3] == 1 and second[0] == second[2] and abs(second[0] - (mine.get("Money") or 0) / 2) <= 1, f"de novo no mesmo sábado: metade do dinheiro e nenhuma peça ({second})")
    row(get("lamp") == [["azul", "vermelha"], 0, True], f"a sirene ilumina em volta, trocando de cor, com uma luz só e sem sombra; com os gráficos leves ela não acende ({get('lamp')})")
    still = get("still") or [True, False, 0]
    row(still[0] is False and still[1] is True, f"menos movimento: nenhuma câmera presa, só o nome ({still})")
    half = get("half") or [True, 0, False, 0, True, 9]
    row(get("left") and half[0] is False and half[1] > 0 and half[2] and half[3] == 4 and half[4] is False and half[5] < 0.5 < (get("puffs") or 0), f"não deu tempo: ele vai embora, paga metade, sem peça e sem cena; com gráficos leves, só a poeira das pancadas ({half}, antes {get('puffs')} por segundo)")
    row(get("end_") == [True, True, True] and (get("litter") if get("litter") is not None else 9) <= 0, f"e não sobra nada ({get('end_')}, {get('litter')}, {get('names2')})")
    row(get("empty") and get("free") == [True, True, True], f"o servidor esvaziou no meio da entrada: ele some e solta quem ficou ({get('free')})")
    row(get("lend") == [True, True, True, True], f"os modelos dele só ficam com as telas do aviso até ele ir embora ({get('lend')})")
    mini = get("mini") or [{}, {}, {}, {}]
    row(mini[0].get("Parts") == 0 and all(m.get("Parts", 0) > 10 and m.get("Lost") == 0 for m in mini[1:]), f"no salão da casa: sem peça não há nada; depois o espantalho com as peças, tudo no lugar ({mini})")
    row([m.get("Text") for m in mini[1:]] == ["FALTAM 2 PEÇAS", "FALTA 1 PEÇA!", "MINI DELEGADO"] and mini[1].get("Dark", 0) > mini[2].get("Dark", 0) > 0 == mini[3].get("Dark"), f"a plaquinha diz quantas faltam, e as que faltam são sombras ({[m.get('Text') for m in mini]})")
    salute = get("salute") or [0, 0, 0, 0, 0]
    row(salute[1] - salute[0] > 45 and abs(salute[2] - salute[0]) < 12 and salute[3] == 1, f"o MINI DELEGADO bate continência para quem entra, uma vez só ({salute})")
    cost = get("miniCost") or [9, 9]
    row(cost[0] < 1.2, f"o mini custa {cost[0]:.2f} ms por quadro (o pior {cost[1]:.2f})")
    row(get("grew") == "FALTA 1 PEÇA!" and get("gone") == [True, True], f"a peça que chega com o salão na tela aparece na hora; saiu, some tudo ({get('grew')}, {get('gone')})")
    noise = [m["text"][:300] for m in result.get("logs", []) if m["kind"] == "MessageError" or OURS.search(m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    art = os.path.join(HERE, "..", "..", "art", "blender", "out", "models.json") if "--arte" in sys.argv else None
    if art and sys.argv[-1].endswith("models.json"):
        art = sys.argv[-1]
    view = next((a.split("=")[1].split("x") for a in sys.argv if a.startswith("--tela=")), ("844", "390"))
    script = build_script("--modelos" in sys.argv, art, [int(v) for v in view])
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("do robô", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("do robô", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
