#!/usr/bin/env python3
"""
Confere o clima maluco (Config.Clima) num servidor do Roblox de verdade, no mapa publicado: o Clima, o NoteRain e os lasers dos Guards (servidor) e o
ClimaFX, o ZoneLight, o NightLights, o WorldLife e o NoteRain (tela) de avenida/src ligados um no outro. A parte mais importante: a foto do mapa inteiro
(material, cor, luz e letreiro de tudo) antes e depois de cada clima tem de ser a mesma.

    python3 avenida/tools/smoke/clima_check.py             # confere
    python3 avenida/tools/smoke/clima_check.py --script    # só escreve o script

Dublês: os jogadores (bonecos R15), a carteira e os modelos (peças com os nomes, o meio e a caixa dos do Blender, prontas pelo Models de verdade). Os 10
minutos viram segundos: só o Config muda. Não exercitado: como fica na tela, o som, um celular de verdade e a perseguição (os números são do Lune).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "NightLights", "ZoneLight", "WorldLife", "NoteRain", "ClimaFX")
GAME = ("Registry", "Models", "NoteRain", "Clima", "Guards", "GuardBody", "CraftedBody", "BeastBody", "PoliceBody", "Chase", "Route")
NAMES = {"VelaGarrafa", "SacoRasgado", "Helicoptero", "ItemCelular", "ItemPastelGigante"}
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def models():
    rows = []
    with open(MODELS, encoding="utf-8") as f:
        for m in json.load(f):
            if m["name"] in NAMES:
                parts = ", ".join('{ "%s", %s }' % (n, ", ".join(map(str, c))) for n, c in m["part_centers"].items() if n != "Pivot")
                rows.append('{ "%s", { %s }, { %s }, { %s } }' % (m["name"], ", ".join(map(str, m["min"])), ", ".join(map(str, m["max"])), parts))
    assert len(rows) == len(NAMES)
    return "local MODELS: any = { " + ",\n".join(rows) + " }"


def arch_top():
    """A altura do arco de zona mais alto: o modelo do Blender do tamanho que o gerador o põe na rua (placas.GROW)."""
    sys.path.insert(0, os.path.join(os.path.dirname(game_check.SRC), "builder"))
    import placas
    names = {a["model"] for a in placas.ARCHES.values()}
    with open(MODELS, encoding="utf-8") as f:
        return max(m["max"][1] for m in json.load(f) if m["name"] in names) * placas.GROW


def server_source(name, text):
    return text.replace('game:GetService("Players")', "(_G.Tela.Players :: any)") if name in ("NoteRain", "Clima", "Guards") else text


def build_script():
    game = [(n, server_source(n, t)) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in MODULES]),
        models(), museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), BODY,
    ])


BODY = r"""
local Lighting = game:GetService("Lighting")
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	function s:Wait() local co = coroutine.running() local c c = s:Connect(function(...) c.Disconnect() task.spawn(co, ...) end) return coroutine.yield() end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local RealRun = game:GetService("RunService")
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local place = Instance.new("Folder")
place.Name, place.Parent = "ClimaStage", Workspace
local bones = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
local function person(id, name, at, step, weapons)
	local body = bones:Clone()
	body.HumanoidRootPart.Anchored = true
	body:PivotTo(CFrame.new(at))
	body.Parent = place
	local attributes = Instance.new("Folder")
	attributes:SetAttribute("Tutorial", step)
	return {
		Character = body, UserId = id, Name = name, Parent = true, CharacterRemoving = signal(), CharacterAdded = signal(), Weapons = weapons,
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
		SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end, FindFirstChildOfClass = function() return playerGui end,
	}
end
local me = person(1, "Eu", Vector3.new(175, 3.2, 12), 99, { Soco = 1, PeDeCabra = 1 })
local friend = person(2, "Amigo", Vector3.new(190, 3.2, 6), 99, { Soco = 1 })
local pupil = person(3, "Novato", Vector3.new(160, 3.2, 6), 2, { Soco = 1 })
local beat = signal()
_G.Tela = {
	Players = { LocalPlayer = me, GetPlayers = function() return { me, friend, pupil } end, PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayerFromCharacter = function() return nil end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = beat, PreRender = beat, PreSimulation = signal(), IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera
camera.CFrame = CFrame.lookAt(Vector3.new(170, 12, -6), Vector3.new(200, 4, 20))

local pump
local ok, err = xpcall(function()
	local Config, Locale, ClimaRules = require(Shared.Config), require(Shared.Locale), require(Shared.ClimaRules)
	Locale.Set("pt")
	local C = Config.Clima
	local A, P, M = C.Apagao, C.Pastel, C.Dinheiro

	-- os modelos, prontos pelo Models de verdade (que põe o pivô no meio da caixa)
	local models = Instance.new("Folder")
	models.Name = "Models3D"
	local Models = require(GameFolder.Models)
	for _, row in MODELS do
		local m = Instance.new("Model")
		m.Name = row[1]
		local low, high = Vector3.new(table.unpack(row[2])), Vector3.new(table.unpack(row[3]))
		for i, piece in row[4] do -- a primeira com a caixa inteira; as outras, um cubo no meio da peça de verdade
			local p = Instance.new("Part")
			p.Name, p.Anchored = piece[1], true
			p.Size = if i == 1 then high - low else Vector3.one * 0.2
			p.CFrame = CFrame.new(if i == 1 then (low + high) / 2 else Vector3.new(piece[2], piece[3], piece[4]))
			p.Parent = m
		end
		local pivot = Instance.new("Part")
		pivot.Name, pivot.Size, pivot.Anchored, pivot.CFrame, pivot.Parent = "Pivot", Vector3.one * 0.1, true, CFrame.new(), m
		Models.Prepare(m)
		m.Parent = models
	end
	models.Parent = ReplicatedStorage

	local Registry = require(GameFolder.Registry)
	local told, drops, wallet = { {}, {}, {} }, { {}, {}, {} }, { 0, 0, 0 }
	local NoteScreen
	Registry.Remotes = {
		NotifyAll = function() r.toAll = true end, NotifyPlayer = function(who, key) table.insert(told[who.UserId], key) end,
		Effect = { FireAllClients = function() end },
		Event = { FireClient = function(_, who, name, data)
			if name == "NotesDrop" then table.insert(drops[who.UserId], data) end
			if who == me and NoteScreen then NoteScreen[if name == "NotesDrop" then "Add" else "Got"](data) end
		end },
	}
	Registry.Economy = { AddWallet = function(who, v) wallet[who.UserId] += v end, Push = function() end }
	Registry.Data = { Get = function(who) return { Data = { Tutorial = who:GetAttribute("Tutorial"), Weapons = who.Weapons } } end }
	Registry.NoteRain, Registry.Clima = require(GameFolder.NoteRain), require(GameFolder.Clima)
	local Clima = Registry.Clima

	-- o mundo congelado numa hora: o dia (12 h) ou a noite
	local D = Config.DayCycle
	local function hour(night) D.Length, D.Day = 1e12, if night then 1e9 else 4e9 end
	hour(false)
	-- 10 minutos viram segundos: o próximo começa daqui a `wait`, e é sempre `kind`
	local function plan(kind, wait, long)
		C.Order = { kind }
		C.Long = long
		C.Offset = (Workspace:GetServerTimeNow() + wait) % C.Every
	end
	C.Warn, C.Fade, A.Wave, C.Counter = 2, 1, 0.7, 60
	plan("Apagao", 400, 5)

	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local FX, UIKit = require(Client.FX), require(Client.UIKit)
	UIKit.viewport = function() return Vector2.new(1280, 720) end
	local heard = {}
	local realSound = FX.Sound
	FX.Sound = function(name, pos, volume, speed) heard[name] = (heard[name] or 0) + 1 return realSound(name, pos, volume, speed) end
	local Night, Zone, Life, Screen = require(Client.NightLights), require(Client.ZoneLight), require(Client.WorldLife), require(Client.ClimaFX)
	NoteScreen = require(Client.NoteRain)
	local cost, frames, worst = 0, 0, 0
	pump = RealRun.Heartbeat:Connect(function(dt)
		local t0 = os.clock()
		beat:Fire(dt)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
	end)
	local function meter() cost, frames, worst = 0, 0, 0 end
	local function read() return { cost / math.max(frames, 1) * 1000, worst * 1000, frames } end
	local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
	local function has(list, key) return table.find(list, key) ~= nil end
	local function count(list, key) local n = 0 for _, k in list do if k == key then n += 1 end end return n end

	-- a foto do mapa: tudo que um clima poderia mexer (menos o que já vive mudando sozinho: a espuma do mar, o que pisca, o semáforo e o giroflex)
	local function alive(inst) return inst.Name == "Espuma" or inst:GetAttribute("Blink") ~= nil or inst:GetAttribute("Traffic") ~= nil or inst:GetAttribute("Siren") ~= nil end
	local function snap()
		local list = {}
		local function go(inst)
			if alive(inst) then return end
			if inst:IsA("BasePart") then list[inst] = inst.Material.Name .. inst.Color:ToHex() .. string.format("%.3f %.3f", inst.Transparency, inst.Reflectance)
			elseif inst:IsA("Light") then list[inst] = tostring(inst.Enabled) .. inst.Color:ToHex() .. string.format("%.3f %.3f", inst.Brightness, inst.Range)
			elseif inst:IsA("SurfaceGui") then list[inst] = string.format("%.3f", inst.LightInfluence) .. tostring(inst.Enabled) end
			for _, child in inst:GetChildren() do go(child) end
		end
		for _, name in { "Map", "Shops", "SmallShops", "BigHeists" } do go(Workspace[name]) end
		return list
	end
	local function differs(a, b)
		local n, names = 0, {}
		for inst, was in a do if b[inst] ~= was then n += 1 if #names < 4 then table.insert(names, inst:GetFullName() .. " " .. was .. " -> " .. tostring(b[inst])) end end end
		for inst in b do if a[inst] == nil then n += 1 end end
		return { n, names }
	end
	local function sky()
		local air, color = Lighting:FindFirstChildWhichIsA("Atmosphere"), Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect")
		local bloom, rays = Lighting:FindFirstChildWhichIsA("BloomEffect"), Lighting:FindFirstChildWhichIsA("SunRaysEffect")
		local box = Lighting:FindFirstChildWhichIsA("Sky")
		return { Ambient = Lighting.Ambient:ToHex(), Outdoor = Lighting.OutdoorAmbient:ToHex(), Bright = Lighting.Brightness, Clock = math.floor(Lighting.ClockTime * 1000 + 0.5) / 1000,
			Density = air.Density, Haze = air.Haze, Air = air.Color:ToHex(), Decay = air.Decay:ToHex(), Tint = color.TintColor:ToHex(), Sat = color.Saturation, Bloom = bloom.Intensity, Rays = rays.Intensity,
			Sky = box and box.SkyboxUp or "" }
	end
	local function skyDiffers(a, b)
		local list = {}
		for k, v in a do if b[k] ~= v then table.insert(list, k .. " " .. tostring(v) .. " -> " .. tostring(b[k])) end end
		return list
	end
	local function neon()
		local lit, lava, lamps = {}, 0, 0
		for _, name in A.Folders do
			for _, d in Workspace[name]:GetDescendants() do
				local kept = d:FindFirstAncestor("FechadoSign")
				for k in A.Keep do kept = kept or d:FindFirstAncestor(k) or d.Name == k end
				local up = d
				while up and up ~= Workspace do if up:GetAttribute("Siren") ~= nil then kept = true end up = up.Parent end
				if kept then continue end
				if d:IsA("BasePart") and d.Material == Enum.Material.Neon and d.Transparency < 1 then
					if string.find(d.Name, "Lava") or string.find(d.Name, "Poca") or string.find(d.Name, "Pedestal") or d.Name == "Ring" then lava += 1 else table.insert(lit, d:GetFullName()) end
				elseif d:IsA("Light") and d.Enabled then lamps += 1 end
			end
		end
		return lit, lava, lamps
	end
	local function named(root_, name) local list = {} for _, d in root_:GetDescendants() do if d.Name == name then table.insert(list, d) end end return list end
	local function stage() return Workspace:FindFirstChild("AvenidaClima") end
	local function left() local f = stage() return if f then #f:GetChildren() else 0 end

	-- 1) nada acontecendo: ligados, e a tela não roda nada por quadro por causa do clima
	Night.Start()
	Zone.Start()
	Life.Start()
	task.wait(0.8)
	local idle = beat:Count()
	Screen.Start()
	Registry.NoteRain.Init()
	Clima.Init()
	task.wait(0.4)
	r.idle = { beat:Count() - idle, Screen.Now().Kind == nil, Screen.Eta() == nil, Workspace:GetAttribute("Clima") == nil, type(Workspace:GetAttribute("ClimaNext")) }

	-- 2) APAGÃO de dia e 3) de noite
	local function blackout(night)
		local x = {}
		hour(night)
		task.wait(1.4)
		told[1], told[3] = {}, {}
		local before, skyBefore = snap(), sky()
		local lit0, _, lamps0 = neon()
		plan("Apagao", 3, 9)
		x.eta = until_(2, function() return Screen.Eta() ~= nil end) and Screen.Eta() <= 3
		x.warned = until_(3, function() return has(told[1], "CLIMA_SOON_Apagao") end) and Workspace:GetAttribute("Clima") == nil
		x.starts = until_(4, function() return Screen.Now().Kind == "Apagao" end)
		meter()
		x.dark = { Clima.Dark(), Clima.Sight(50), Clima.Lost(), has(told[1], "CLIMA_ON_Apagao"), Life.Out }
		x.waves = 0 -- quantos tamanhos diferentes a onda teve
		local last = -1
		until_(3, function()
			local now = Screen.Now()
			if now.Off ~= last then last = now.Off x.waves += 1 end
			return now.Plugs > 0 and now.Off == now.Plugs and not now.Wave
		end)
		local now = Screen.Now()
		x.plugs = { now.Plugs, now.Off, #lit0, lamps0 }
		local lit, lava, lamps = neon()
		x.off = { #lit, lava, lamps, lit[1] or "" }
		x.museum = 0
		for _, d in Workspace.BigHeists:GetDescendants() do if d:IsA("Light") and d.Enabled then x.museum += 1 end end
		task.wait(1.2)
		x.sky = sky()
		x.cost = read()
		-- as velas perto da câmera: de pé na calçada, com a chama mexendo
		local list = named(stage(), "VelaGarrafa")
		x.candles = { #list, now.Candles }
		x.candle = {}
		for _, c in list do
			local at = c:GetPivot().Position
			local best = math.huge
			for _, s in A.Candles do best = math.min(best, (Vector3.new(s[1], 0, s[2]) - Vector3.new(at.X, 0, at.Z)).Magnitude) end
			local low, high = math.huge, -math.huge
			local flame, light
			for _, d in c:GetDescendants() do
				if d:IsA("BasePart") then low, high = math.min(low, d.Position.Y - d.Size.Y / 2), math.max(high, d.Position.Y + d.Size.Y / 2) end
				if string.find(d.Name, "Chama") then flame = d end
				if d:IsA("PointLight") then light = d end
			end
			local seen = {}
			for _ = 1, 12 do task.wait() seen[string.format("%.3f", flame.Size.Y)] = true end
			local sizes = 0
			for _ in seen do sizes += 1 end
			table.insert(x.candle, { best, low, high, flame.Position.Y, sizes, light ~= nil and light.Brightness or 0, c:GetScale() })
		end
		-- as lanternas: a minha e a do amigo, viradas para a frente de cada um, com o celular na mão
		x.torches = Screen.Now().Torches
		x.torch = {}
		for _, who in { me, friend, pupil } do
			local root = who.Character.HumanoidRootPart
			local beam = root:FindFirstChild("LanternaCelular")
			if beam then
				local phone, far = nil, math.huge
				for _, m in named(stage(), "ItemCelular") do
					local d = (m:GetPivot().Position - who.Character.LeftHand.Position).Magnitude
					if d < far then phone, far = m, d end
				end
				local shaft = beam:FindFirstChildWhichIsA("Beam")
				table.insert(x.torch, { beam.WorldCFrame.LookVector:Dot(root.CFrame.LookVector), beam:FindFirstChildWhichIsA("SpotLight").Range, beam:FindFirstChildWhichIsA("PointLight") ~= nil, far, phone and phone:GetExtentsSize().Y or 0, phone and phone:GetPivot().ZVector:Dot(root.CFrame.LookVector) or 0,
					shaft ~= nil and shaft.Attachment0 == beam and (shaft.Attachment1.WorldPosition - beam.WorldPosition):Dot(root.CFrame.LookVector) or 0 })
			end
		end
		-- alguém mexeu numa luz no meio do escuro: fica como esse alguém deixou
		local moved
		for _, d in Workspace.Map.AvenueDecor:GetDescendants() do if d:IsA("BasePart") and d.Name == "Glow" and d.Material == Enum.Material.SmoothPlastic then moved = d break end end
		local wasColor = if moved then before[moved] else nil
		if moved then moved.Color = Color3.fromRGB(1, 200, 3) end
		x.ends = until_(12, function() return Screen.Now().Kind == nil end)
		x.back = until_(3, function() return not Screen.Now().Wave and Life.Out == false end)
		x.told = { count(told[1], "CLIMA_SOON_Apagao"), count(told[1], "CLIMA_ON_Apagao"), count(told[1], "CLIMA_OFF_Apagao"), #told[1], #told[3] }
		x.kept = moved ~= nil and moved.Color:ToHex() == Color3.fromRGB(1, 200, 3):ToHex() and moved.Material == Enum.Material.SmoothPlastic
		if moved then
			moved.Material = Enum.Material.Neon
			moved.Color = Color3.fromHex(string.sub(wasColor, 5, 10))
		end
		task.wait(1.6)
		x.same = differs(before, snap())
		x.sameSky = skyDiffers(skyBefore, sky())
		x.gone = { left(), #named(place, "LanternaCelular") + #named(place, "LanternaPonta"), Clima.Dark(), Workspace:GetAttribute("Clima") == nil }
		x.idle = beat:Count() - idle
		return x
	end
	r.day = blackout(false)
	r.night = blackout(true)
	hour(false)
	task.wait(2) -- as janelas voltam a ser as do dia
	r.clicks = heard.Pistons

	-- 4) quem está na lição não vê nada; terminou no meio, entra com tudo já apagado, e com gráficos leves e menos movimento só a própria lanterna
	me:SetAttribute("Tutorial", 2)
	me:SetAttribute("LowGfx", true)
	me:SetAttribute("LessMotion", true)
	local before = snap()
	plan("Apagao", 1, 8)
	until_(3, function() return Clima.Dark() end)
	task.wait(0.8)
	r.lesson = { Screen.Now().Kind == nil, Screen.Eta() == nil, left(), differs(before, snap())[1] }
	C.Fade = -1.5 -- "tarde" é passar de Fade + 2 s: aqui, meio segundo
	me:SetAttribute("Tutorial", 99)
	task.wait(0.5)
	local now = Screen.Now()
	C.Fade = 1
	local glow = 0
	for _, c in named(stage(), "VelaGarrafa") do if c:FindFirstChildWhichIsA("PointLight", true) then glow += 1 end end
	r.late = { now.Kind, now.Plugs > 100 and now.Off == now.Plugs, now.Torches, glow, #named(stage(), "VelaGarrafa") }
	until_(9, function() return Screen.Now().Kind == nil and not Screen.Now().Wave end)
	task.wait(1.6)
	r.lateSame = differs(before, snap())
	me:SetAttribute("LowGfx", nil)
	me:SetAttribute("LessMotion", nil)

	-- 5) NEBLINA DE PASTEL
	told[1] = {}
	before = snap()
	local skyBefore = sky()
	plan("Pastel", 2.5, 8)
	P.Burnt.Gap = 0.6
	r.fogStarts = until_(5, function() return Screen.Now().Kind == "Pastel" end) and has(told[1], "CLIMA_SOON_Pastel") and has(told[1], "CLIMA_ON_Pastel")
	r.fogRules = { Clima.Sight(50), Clima.Sight(nil), Clima.Sight(11), Clima.Lost(), Clima.Dark() }
	meter()
	task.wait(2.2)
	r.fogSky = sky()
	r.fogCost = read()
	local clouds = named(stage(), "Fumaca")
	r.fog = {}
	for _, c in clouds do
		local e = c:FindFirstChildWhichIsA("ParticleEmitter")
		table.insert(r.fog, { c.Size.X, e.Rate, e.Enabled, c.Position.X - camera.CFrame.Position.X, c.Position.Y, c.Position.Z - camera.CFrame.Position.Z, c.CanCollide or c.CanQuery })
	end
	local burnt, lowest, dark, onRoad = {}, 99, 0, 0
	local t0 = os.clock()
	while os.clock() - t0 < 3.4 do
		task.wait()
		for _, b in named(FX.Folder(), "ItemPastelGigante") do
			local at = b:GetPivot().Position
			if not burnt[b] then
				burnt[b] = true
				local smoke = b:FindFirstChildWhichIsA("ParticleEmitter", true)
				local fine = smoke ~= nil and smoke.Enabled
				for _, d in b:GetDescendants() do
					local hex = d:IsA("BasePart") and string.match(d.Name, "_(%x+)")
					if hex and d.Color:ToHex():upper() == hex then fine = false end
				end
				if fine then dark += 1 end
			end
			if at.Y < lowest then lowest = at.Y onRoad = math.abs(at.Z) end
		end
	end
	local n = 0
	for _ in burnt do n += 1 end
	r.burnt = { n, dark, lowest, onRoad, Config.Map.AvenueWidth / 2 }
	r.fogEnds = until_(8, function() return Screen.Now().Kind == nil end)
	r.fogRulesAfter = { Clima.Sight(50), Clima.Lost() }
	task.wait(1.6)
	r.fogSky2 = skyDiffers(skyBefore, sky())
	r.fogSame = differs(before, snap())
	r.fogGone = until_(P.Smoke.Life[2] + 1, function() return left() == 0 end)

	-- 6) CHUVA DE DINHEIRO: o eu com pé de cabra, o amigo no soco e o novato
	M.First, M.Gap, M.Stay = 0.8, 1.2, 4.5
	drops, wallet = { {}, {}, {} }, { 0, 0, 0 }
	told[1], told[3] = {}, {}
	skyBefore = sky()
	r.prize = {}
	for i, who in { me, friend } do local s = 0 for _, v in ClimaRules.Prize(who.Weapons) do s += v end r.prize[i] = s end
	plan("Dinheiro", 2.5, 13)
	r.rainStarts = until_(5, function() return Screen.Now().Kind == "Dinheiro" end) and has(told[1], "CLIMA_SOON_Dinheiro") and has(told[1], "CLIMA_ON_Dinheiro")
	meter()
	-- eu passo por cima das minhas, uma de cada vez; o amigo fica parado no beco dele
	local function zoneX(zone, d) return Config.Map.AvenueStartX + Config.Map.ZoneLength * (zone - 1) + d end -- d studs depois do começo da zona
	friend.Character:PivotTo(CFrame.new(zoneX(4, 55), 60, 0))
	local visited, high, flights, bags, close, spinning = {}, math.huge, 0, 0, 0, {}
	local billsUp, billLow, walked, overArch = 0, 99, false, 99
	while Screen.Now().Kind == "Dinheiro" do
		for _, d in drops[1] do
			for i, p in d.Points do
				local key = d.Id * 100 + i
				if not visited[key] and Workspace:GetServerTimeNow() - d.At > 2 then
					visited[key] = true
					me.Character:PivotTo(CFrame.new(p.X, 3.2, p.Z))
					task.wait(Config.NoteRain.Check * 1.5)
				end
			end
		end
		if not walked and #drops[1] >= 3 then -- no meio da chuva eu passo para a Praia: ele tem de pular o arco
			walked = true
			me.Character:PivotTo(CFrame.new(zoneX(2, 17), 3.2, 6))
		end
		local f = Screen.Now().Flight
		if f then
			flights += 1
			local low = math.huge
			for _, d in f.bag:GetDescendants() do if d:IsA("BasePart") then low = math.min(low, d.Position.Y - d.Size.Y / 2) end end
			high = math.min(high, low)
			if math.abs((f.at.X - Config.Map.AvenueStartX + 100) % Config.Map.ZoneLength - 100) < 9 then overArch = math.min(overArch, low) end
			close = math.abs(f.at.X - me.Character.HumanoidRootPart.Position.X)
			for _, d in f.model:GetDescendants() do if string.sub(d.Name, 1, 6) == "Rotor_" and flights % 7 == 0 then spinning[string.format("%.1f", d.CFrame.XVector.X)] = true end end
			local up = 0
			for _, b in f.bills do if b.part.Transparency < 1 and b.part.Size.X > 0.4 then up += 1 billLow = math.min(billLow, b.part.Position.Y) end end
			billsUp = math.max(billsUp, up)
		end
		task.wait()
	end
	r.rainCost = read()
	r.drops = { #drops[1], #drops[2], #drops[3], #drops[1][1].Points }
	local spots, sum = { 0, M.Street.Half, 0 }, { 0, 0 }
	for who = 1, 2 do for _, d in drops[who] do for _, v in d.Values do sum[who] += v end end end
	for _, d in drops[1] do for _, p in d.Points do spots[1] = math.max(spots[1], math.abs(p.Z)) end if d.From ~= nil then spots[3] += 1 end end
	r.values = { sum, spots, math.floor(#drops[1][1].Points) }
	r.paid = { wallet[1], wallet[2], wallet[3] }
	local turns = 0
	for _ in spinning do turns += 1 end
	r.heli = { flights > 0, high, close, turns, billsUp, billLow, overArch }
	r.rainTold = { #told[1], #told[3] }
	r.leaves = { until_(1, function() local f = Screen.Now().Flight return f ~= nil and f.leaving ~= nil end), until_(7, function() return Screen.Now().Flight == nil end), left() }
	task.wait(0.5)
	r.rainSky = skyDiffers(skyBefore, sky())

	-- 7) sem os modelos novos enviados: a vela e o saco de peças
	models.VelaGarrafa:Destroy()
	models.SacoRasgado:Destroy()
	me.Character:PivotTo(CFrame.new(175, 3.2, 12))
	plan("Apagao", 1, 4)
	until_(4, function() return #named(stage() or place, "VelaGarrafa") > 0 end)
	task.wait(0.8)
	local plain = named(stage(), "VelaGarrafa")[1]
	local flame = plain and plain:FindFirstChild("Chama")
	r.plain = { plain ~= nil and #plain:GetChildren() or 0, flame ~= nil and flame.Material == Enum.Material.Neon and flame.Position.Y or 0 }
	until_(6, function() return Screen.Now().Kind == nil and not Screen.Now().Wave end)
	plan("Dinheiro", 1, 3)
	until_(4, function() return Screen.Now().Flight ~= nil end)
	task.wait(0.4)
	local f = Screen.Now().Flight
	r.plainBag = f ~= nil and #f.bag:GetChildren() or 0
	until_(12, function() return Screen.Now().Kind == nil and Screen.Now().Flight == nil end)

	-- 8) o laser da Joalheria (Guards de verdade): no apagão não acende nenhuma vez, e depois volta a piscar
	local lasers = Workspace.Shops.Joalheria:FindFirstChild("Lasers")
	Registry.Shops = { AlarmOn = function() return true end, StartAlarm = function() end }
	Registry.Guards = require(GameFolder.Guards)
	Config.Lasers.Period = 0.5
	Registry.Guards.Init()
	local function lit(seconds)
		local n, t1 = 0, os.clock()
		while os.clock() - t1 < seconds do
			for _, s in lasers:GetChildren() do if s:IsA("BasePart") and s:GetAttribute("On") == true then n += 1 break end end
			task.wait()
		end
		return n
	end
	r.lasers = { lit(1.6) }
	plan("Apagao", 0.3, 5)
	until_(3, function() return Clima.Dark() end)
	task.wait(0.4)
	r.lasers[2] = lit(2)
	until_(8, function() return not Clima.Dark() end)
	r.lasers[3] = lit(1.6)
	until_(4, function() return Screen.Now().Kind == nil and not Screen.Now().Wave end)
end, debug.traceback)
if pump then pump:Disconnect() end
Workspace.CurrentCamera = oldCamera
if not ok then out.err = tostring(err) end
return HttpService:JSONEncode(out)
"""


def near(value, want, slack):
    return isinstance(value, (int, float)) and abs(value - want) <= slack


def check(result):
    lines, bad = [], 0
    data = result.get("r") or {}

    def row(good, text):
        nonlocal bad
        bad += 0 if good else 1
        lines.append(("ok    " if good else "FALHOU ") + text)

    def get(key):
        return data.get(key)

    if result.get("err"):
        row(False, "o script parou: " + result["err"][:900])
    row(get("idle") == [0, True, True, True, "number"], f"nada acontecendo: a tela não roda nada por quadro e o próximo já está marcado ({get('idle')})")
    for name, x in (("de dia", get("day") or {}), ("de noite", get("night") or {})):
        row(x.get("eta") and x.get("warned") and x.get("starts"), f"APAGÃO {name}: o contador, o aviso antes e o começo")
        row(x.get("dark") == [True, 50, 0, True, True], f"  o servidor sabe que está escuro e o resto da rua para de piscar ({x.get('dark')})")
        plugs = x.get("plugs") or [0, 1, 0, 0]
        off = x.get("off") or [9, 0, 9, ""]
        row(plugs[0] > 200 and plugs[0] == plugs[1] and x.get("waves", 0) >= 4, f"  a rua apaga em ondas: {plugs[0]} coisas ligadas, {x.get('waves')} passos ({plugs[2]} neons e {plugs[3]} luzes acesas antes)")
        row(off[0] == 0 and off[2] == 0 and off[1] > 0, f"  nenhum neon nem luz ficou aceso; a lava e os pedestais ({off[1]}) sim ({off})")
        row(x.get("museum", 0) > 0, f"  o Museu tem gerador: {x.get('museum')} luzes")
        sky = x.get("sky") or {}
        row(near(sky.get("Clock"), 23.5, 0.01) and sky.get("Ambient") == "343c62" and sky.get("Outdoor") == "465082" and near(sky.get("Bright"), 1.4, 0.01), f"  noite sem lua ({sky.get('Clock')} h, sombra {sky.get('Ambient')}/{sky.get('Outdoor')})")
        candles = x.get("candle") or []
        row(len(candles) >= 2 and all(c[0] < 0.6 and near(c[1], 0.2, 0.15) and 4.2 < c[2] < 5.6 and c[3] > 3.8 and c[4] >= 5 and c[5] > 1 and near(c[6], 1, 0.001) for c in candles),
            f"  {len(candles)} velas perto, de pé na calçada, com a chama mexendo e a luz ({[[round(v, 2) for v in c] for c in candles[:2]]})")
        torch = x.get("torch") or []
        row(x.get("torches") == 3 and len(torch) == 3 and all(t[0] > 0.97 and t[1] == 50 and t[3] < 1.2 and near(t[4], 1.28, 0.3) and t[5] > 0.9 and t[6] > 15 for t in torch) and [t[2] for t in torch] == [True, False, False],
            f"  a lanterna do celular na mão de cada um, virada para a frente e com o facho no ar; só a minha clareia em volta ({[[v if isinstance(v, bool) else round(v, 2) for v in t] for t in torch]})")
        row(x.get("ends") and x.get("back") and x.get("told") == [1, 1, 1, 3, 0], f"  acaba com um aviso só de cada; quem está na lição não recebe nenhum ({x.get('told')})")
        row(x.get("kept") is True, "  a luz em que alguém mexeu no meio fica como ficou")
        same = x.get("same") or [9, []]
        row(same[0] == 0, f"  o mapa inteiro volta ao que era: {same[0]} diferenças {same[1]}")
        row(x.get("sameSky") in ([], {}), f"  e a luz do céu também {x.get('sameSky')}")
        row(x.get("gone") == [0, 0, False, True] and x.get("idle") == 0, f"  não sobra vela, lanterna nem laço ({x.get('gone')}, {x.get('idle')})")
        cost = x.get("cost") or [99, 99, 0]
        row(cost[0] < 1.5, f"  custo: {cost[0]:.2f} ms por quadro em média, o pior {cost[1]:.1f} ms (servidor do Roblox, não um celular)")
    row((get("clicks") or 0) >= 14, f"a chave caindo faz barulho a cada passo ({get('clicks')})")
    row(get("lesson") == [True, True, 0, 0], f"na lição a rua não muda ({get('lesson')})")
    late = get("late") or [None]
    row(late[:4] == ["Apagao", True, 1, 0] and late[4] >= 2, f"entrou no meio, com gráficos leves: tudo já apagado, só a sua lanterna, vela sem luz em volta ({late})")
    same = get("lateSame") or [9, []]
    row(same[0] == 0, f"  e o mapa volta ao que era {same}")

    row(get("fogStarts"), "NEBLINA: o aviso antes e o começo")
    row(get("fogRules") == [20, 20, 11, 8, False] and get("fogRulesAfter") == [50, 0], f"  a polícia enxerga até 20 e desiste 8 s antes; depois volta ({get('fogRules')}, {get('fogRulesAfter')})")
    sky = get("fogSky") or {}
    row(near(sky.get("Density"), 0.56, 0.001) and near(sky.get("Haze"), 2.4, 0.001) and sky.get("Air") == "eed6a8", f"  o ar fica grosso e dourado ({sky.get('Density')}, {sky.get('Haze')}, {sky.get('Air')})")
    fog = sorted(get("fog") or [], key=lambda f: -f[0])
    row(len(fog) == 2 and fog[0][0] == 96 and abs(fog[0][3]) < 0.1 and abs(fog[0][5]) < 0.1 and 3 < fog[0][4] < 7 and all(f[2] and not f[6] for f in fog), f"  a fumaça anda com a câmera e sai do telhado da Pastelaria ({fog})")
    burnt = get("burnt") or [0, 0, 99, 99, 0]
    row(burnt[0] >= 3 and burnt[0] == burnt[1] and burnt[2] < 1.2 and burnt[3] < burnt[4], f"  o tacho cospe {burnt[0]} pastéis queimados na avenida, soltando fumaça ({burnt})")
    row(get("fogEnds") and get("fogGone") and get("fogSky2") in ([], {}) and (get("fogSame") or [9])[0] == 0, f"  no fim tudo volta ao que era ({get('fogSky2')}, {get('fogSame')})")
    cost = get("fogCost") or [99, 99, 0]
    row(cost[0] < 1.5, f"  custo: {cost[0]:.2f} ms por quadro em média, o pior {cost[1]:.1f} ms")

    row(get("rainStarts") and get("rainTold") == [2, 0], f"CHUVA DE DINHEIRO: o aviso antes e o começo ({get('rainTold')})")
    row(get("drops") == [6, 6, 0, 5], f"  seis vezes, cinco notas para cada um; quem está na lição, nenhuma ({get('drops')})")
    values = get("values") or [[0, 0], [99, 0, 9]]
    row(values[0] == get("prize") and values[0][0] > values[0][1] > 0 and values[1][0] <= values[1][1] + 0.5 and values[1][2] == 0, f"  juntas valem uma viagem da zona de cada um, e caem do céu na avenida ({values}, {get('prize')})")
    paid = get("paid") or [0, 0, 0]
    row(paid[0] == values[0][0] and paid[1] == 0 and paid[2] == 0, f"  quem pega todas recebe exatamente isso, uma vez; quem está longe não recebe ({paid})")
    heli = get("heli") or [False, 0, 999, 0, 0, 0, 0]
    row(heli[0] and heli[1] > 12 and heli[2] < 100 and heli[3] > 3, f"  o helicóptero acompanha a pessoa, com a hélice girando e o saco bem acima da cabeça ({[v if isinstance(v, bool) else round(v, 1) for v in heli]})")
    top = arch_top()
    row(top + 0.5 < heli[6] < 99, f"  ele pula o arco da zona: o saco passa a {heli[6]:.1f} do chão (o arco mais alto tem {top:.1f})")
    row(heli[4] >= 15 and heli[5] > 3, f"  as notas de enfeite somem antes do chão ({heli[4]} no ar, a mais baixa em {heli[5]:.1f})")
    row(get("leaves") == [True, True, 0], f"  acabou: ele vai embora e não sobra nada ({get('leaves')})")
    row(get("rainSky") in ([], {}), f"  e a luz volta ({get('rainSky')})")
    cost = get("rainCost") or [99, 99, 0]
    row(cost[0] < 2, f"  custo: {cost[0]:.2f} ms por quadro em média, o pior {cost[1]:.1f} ms")
    plain = get("plain") or [0, 0]
    row(plain[0] == 5 and plain[1] > 3.5 and get("plainBag") == 2, f"sem os modelos novos enviados, a vela e o saco de peças ({plain}, {get('plainBag')})")
    lasers = get("lasers") or [0, 9, 0]
    row(lasers[0] > 0 and lasers[1] == 0 and lasers[2] > 0, f"o laser da Joalheria pisca, fica apagado no apagão e volta ({lasers})")
    row(get("toAll") is None, "nenhum aviso vai para quem está na lição")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Clima|NoteRain|ZoneLight|NightLights|WorldLife|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do clima", script, "200s")
    if result is None:
        return 1
    if "--json" in sys.argv:
        print(json.dumps(result["r"], ensure_ascii=False, indent=1))
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
