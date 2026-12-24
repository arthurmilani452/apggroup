#!/usr/bin/env python3
"""
Confere as cenas curtas (StarterPlayerScripts/Scenes) num servidor do Roblox de verdade: melhorou a base, a foto da delegacia, a câmera de
segurança, o povo reagindo, o boneco vivo, a comemoração da entrega e o nome da zona.

    python3 avenida/tools/smoke/cenas_check.py                  # confere
    python3 avenida/tools/smoke/cenas_check.py --dump ui.json   # também grava a árvore das telas (o estudo de composição usa)
    python3 avenida/tools/smoke/cenas_check.py --so foto,cofre  # só essas partes

Os módulos são os de avenida/src, com bonecos R15 e R6 criados pelo Roblox e a base montada pelo PlotBuilder de verdade (em blocos: os modelos só
existem depois do envio). O que só existe na tela de um jogador (o jogador, o quadro de desenho, a câmera) entra como dublê. Não exercitado: como
fica na tela, a animação padrão de andar por baixo, o som e um celular de verdade.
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

# as cenas (na ordem do módulo Scenes): as que ainda não existem ficam de fora
SCENES = ("BaseUp", "MugShot", "VaultCam", "Crowd", "LiveBody", "Cheer", "ZoneTitle")
MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "Alarm", "ZoneLight", "NightLights", "Opening", "Cutscenes", "PanelKit",
           "JunkShop", "MintPanel", "BaseSign", "MintFX", "SceneKit", *SCENES, "Scenes")
GAME = ("Models", "Registry", "PlotBuilder")


def client_source(name):
    text = screens_check.client_source(name)
    if name == "ZoneLight":  # a zona é a que o teste disser
        text = "return { Start = function() end, Current = function() return _G.Tela.Zone end }"
    if name in ("Pedestrians", "Critters"):
        text = f"return _G.Tela.{name}"
    return text


def wanted(name):
    return "--so" not in sys.argv or name in sys.argv[sys.argv.index("--so") + 1].split(",")


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    names = [n for n in MODULES if os.path.exists(os.path.join(screens_check.CLIENT, n + ".luau"))]
    names += [n for n in ("Pedestrians", "Critters") if n not in names]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        museum_check.HEAD, WORLD, PLOT, DUMP, *(text for name, text in PARTS if wanted(name)), "return HttpService:JSONEncode(out)",
    ])


WORLD = r"""
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	function s:Wait() local thread = coroutine.running() local c c = s:Connect(function() c.Disconnect() task.spawn(thread) end) return coroutine.yield() end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local RealRun = game:GetService("RunService")
for _, name in { "Map", "Plots", "Guards", "Pedestrians" } do -- o lugar publicado sai da frente (só nesta sessão de teste)
	local old = Workspace:FindFirstChild(name)
	if old then old.Parent = nil end
end
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local attributes = Instance.new("Folder")
local stage = Instance.new("Folder")
stage.Name, stage.Parent = "CenasStage", Workspace
local floor = Instance.new("Part")
floor.Name, floor.Size, floor.Anchored, floor.CFrame, floor.Parent = "Floor", Vector3.new(600, 1, 600), true, CFrame.new(0, 899.5, 0), stage
local HOME = Vector3.new(0, 900, 0)
local function rig(kind, at)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType[kind])
	m.Parent = stage
	m.HumanoidRootPart.Anchored = true
	m:PivotTo(CFrame.new(at + Vector3.new(0, if kind == "R6" then 3 else m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight, 0)))
	return m
end
local me, thief = rig("R15", HOME + Vector3.new(0, 0, 60)), rig("R6", HOME + Vector3.new(12, 0, 60))
local function fakePlayer(id, body, name)
	return { Character = body, UserId = id, Name = name, DisplayName = name, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return if id == 1 then attributes:GetAttribute(k) else nil end,
		SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end }
end
local player, friend = fakePlayer(1, me, "Bia_Relampago"), fakePlayer(2, thief, "Zeca_Pipoca")
local frame, pre, draw = signal(), signal(), signal()
local steps = {}
local bought = function() return true end
_G.Tela = {
	Players = { LocalPlayer = player, GetPlayers = function() return { player, friend } end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) return if m == me then player elseif m == thief then friend else nil end,
		GetPlayerByUserId = function(_, id) return if id == 1 then player elseif id == 2 then friend else nil end },
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end,
		GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { RenderStepped = frame, PreSimulation = pre, PreRender = draw, Heartbeat = RealRun.Heartbeat, IsClient = function() return true end,
		BindToRenderStep = function(_, name, _, fn) steps[name] = fn end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end },
	ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
	Buy = { InvokeServer = function(_, kind, id) return bought(kind, id) end },
	Zone = 0,
	Pedestrians = { Each = function() end },
	Critters = { Pets = function() end },
}
local slowest = 0
RealRun.Heartbeat:Connect(function(dt)
	local t = os.clock()
	pre:Fire(dt) draw:Fire(dt)
	for _, fn in table.clone(steps) do fn(dt) end
	frame:Fire(dt)
	slowest = math.max(slowest, os.clock() - t)
end)
local camera = Instance.new("Camera")
camera.Parent = stage
Workspace.CurrentCamera = camera
camera = Workspace.CurrentCamera

local Config = require(Shared.Config)
for name in table.clone(Config.Models) do Config.Models[name] = nil end
require(GameFolder.Models).Init()
local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
local Locale = require(Shared.Locale)
Locale.Set("pt")
local UIKit = require(Client.UIKit)
local view = Vector2.new(1280, 720)
UIKit.viewport = function() return view end
local press = setmetatable({}, { __mode = "k" })
local realButton = UIKit.button
UIKit.button = function(props, text, fn)
	local b, t = realButton(props, text, fn)
	press[b] = fn
	return b, t
end
require(Client.Skin).Enable()
local PanelKit = require(Client.PanelKit)
local toasts = {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
local FX = require(Client.FX)
local sounds = {}
local realSound = FX.Sound
FX.Sound = function(name, ...) table.insert(sounds, name) return realSound(name, ...) end
local Cutscenes = require(Client.Cutscenes)
local BodyAnim = require(Client.BodyAnim)
local Scenes = require(Client.Scenes)
local function fxCount(name)
	local f = Workspace:FindFirstChild(Config.FX.Folder)
	local n = 0
	for _, d in if f then f:GetChildren() else {} do if name == nil or d.Name == name then n += 1 end end
	return n
end
local function look(cf) camera.CameraType = Enum.CameraType.Custom camera.CFrame = cf end
local function part(name, fn)
	r[name] = {}
	local ok, err = xpcall(function() fn(r[name]) end, function(e) return tostring(e) .. " " .. debug.traceback() end)
	if not ok then r[name].err = string.sub(err, 1, 600) end
	r[name].slowest = slowest
	slowest = 0
end
local function during(seconds, fn)
	local t0 = os.clock()
	while os.clock() - t0 < seconds do
		if fn then fn(os.clock() - t0) end
		task.wait()
	end
end
"""

# a árvore da tela em JSON: a do screens_check, com as cenas 3D inteiras (o boneco e o cenário)
_TREE = screens_check.PRELUDE
def _tree():
    text = _TREE[_TREE.index("local images = {}"):_TREE.index("local panels = playerGui.AvenidaPanels")]
    text = screens_check.swap(text, 'local model = o:FindFirstChildOfClass("Model")', 'local model = o:FindFirstChildOfClass("WorldModel") or o:FindFirstChildOfClass("Model")', "dump")
    text = screens_check.swap(text, "ambient = hex(o.Ambient) }", "ambient = hex(o.Ambient), light = { o.LightDirection.X, o.LightDirection.Y, o.LightDirection.Z }, who = o:GetAttribute(\"Who\") }", "dump")
    return screens_check.swap(text, "color = hex(d.Color) })", "color = hex(d.Color), neon = d.Material == Enum.Material.Neon or nil })", "dump")


# um dublê de cada modelo do Blender que as cenas pedem: uma caixa do tamanho certo (a malha só existe depois do envio; o estudo põe o desenho nela)
def props(*names):
    with open(os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        sizes = {m["name"]: m["size"] for m in json.load(f)}
    return "local PROPS = {" + ", ".join("%s = { %g, %g, %g }" % (n, *sizes[n]) for n in names) + "}\n"


DUMP = props("ItemCoxinha", "Cofre", "Cachorro", "NotaChao") + "local TextService = game:GetService(\"TextService\")\nlocal AssetIds = require(Shared.AssetIds)\n" + _tree() + r"""
out.shots = {}
local models3D = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
models3D.Name, models3D.Parent = "Models3D", ReplicatedStorage
for name, size in PROPS do
	local model, p = Instance.new("Model"), Instance.new("Part")
	p.Name, p.Size, p.Anchored, p.Parent = "Modelo_" .. name, Vector3.new(size[1], size[2], size[3]), true, model
	model.Name, model.PrimaryPart, model.Parent = name, p, models3D
end
do -- o cofre com a porta separada, com os nomes das peças do modelo do Blender (ela abre nas cenas)
	local safe = models3D.Cofre
	safe:ClearAllChildren()
	for name, at in { Body_3C3E48_Metal = { 3.2, 2.7, 2.3, 0, 0.15, -0.1 }, Feet_24262C = { 3, 2.5, 2.2, 0, -0.245, 0.065 }, Door_545866_Metal = { 2.3, 2.1, 0.16, 0, 0.15, 1.04 }, Bolt_FFC83D = { 2, 1.8, 0.08, 0, 0.15, 1.115 }, Wheel_CDD4DE_Metal = { 0.8, 0.8, 0.2, 0.65, 0.05, 1.228 } } do
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Anchored, p.Parent = name, Vector3.new(at[1], at[2], at[3]), CFrame.new(at[4], at[5], at[6]), true, safe
	end
	safe.PrimaryPart = safe.Body_3C3E48_Metal
end
local function shot(name, gui) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(gui)) } end
local SIZES = { { "pc", 1920, 1080 }, { "janela", 1280, 720 }, { "tablet", 1024, 768 }, { "celular", 844, 390 }, { "celular_pequeno", 667, 375 }, { "celular_em_pe", 390, 844 } }
-- cada texto visível: o tamanho da letra que cabe na caixa, em pixels de referência (o TextScaled do Roblox não dá para ler no servidor)
local function letters(gui)
	local list = {}
	for _, d in gui:GetDescendants() do
		if d:IsA("TextLabel") and d.Text ~= "" and d.TextTransparency < 1 then
			local at, node = 1, d
			while node and node ~= gui do local s = node:FindFirstChildOfClass("UIScale") if s and s.Name ~= "Hit" then at *= s.Scale end node = node.Parent end
			table.insert(list, { d.Name, d.Text, at })
		end
	end
	return list
end
"""

PLOT = r"""
-- um terreno de verdade (PlotBuilder), com a base dos dados
local function newPlot(data)
	local Builder = require(GameFolder.PlotBuilder)
	local before = Workspace:FindFirstChild("Plots")
	if before then before:Destroy() end
	local plots = Instance.new("Folder")
	plots.Name, plots.Parent = "Plots", Workspace
	local plot = Instance.new("Model")
	plot.Name = "Plot1"
	plot:SetAttribute("Owner", 1)
	local anchors = Instance.new("Part")
	anchors.Name, anchors.Anchored, anchors.CanCollide, anchors.CanQuery, anchors.Transparency, anchors.Size, anchors.CFrame, anchors.Parent = "Anchors", true, false, false, 1, Vector3.new(1, 0.2, 1), CFrame.new(HOME) * CFrame.Angles(0, 0.4, 0), plot
	for name, at in { House = { 0, 0, -14 }, Door = { 0, 0, -2 }, Vault = { 0, 1, -14 }, Farm = { -21, 0, 14 }, Gate = { 0, 0, 34 }, Sign = { 0, 24, 2 }, Spawn = { 0, 0, 24 }, Treadmill = { 21, 0, 14 } } do
		local a = Instance.new("Attachment")
		a.Name, a.CFrame, a.Parent = name, CFrame.new(at[1], at[2], at[3]), anchors
	end
	plot.Parent = plots
	local function rebuild()
		local built = Builder.Build(plot, 1, data)
		local old = plot:FindFirstChild("Built")
		if old then old:Destroy() end
		built.Parent = plot
	end
	rebuild()
	return plot, anchors, rebuild
end
"""

BASEUP = r"""
part("base", function(o)
	local BaseUp = require(Client.BaseUp)
	local B = Config.BaseUp
	local data = { House = 1, Fence = 0, Farm = 1, Pistons = { Madeira = 1 }, Treadmill = { Tier = 1, Level = 0, Bar = 0 } }
	local plot, anchors, rebuild = newPlot(data)
	Scenes.Start()
	task.wait(0.2)
	o.hooked = PanelKit.OnBuy ~= nil
	me:PivotTo(anchors.CFrame * CFrame.new(0, 3, 26))
	look(CFrame.lookAt(anchors.CFrame * Vector3.new(0, 14, 50), anchors.CFrame * Vector3.new(0, 4, 0)))
	local button = UIKit.button({ Size = UDim2.fromOffset(100, 40), Parent = playerGui.AvenidaPanels }, "Comprar", function() end)
	local answer = true
	bought = function(kind)
		task.wait(0.05)
		if not answer then return false, "NO_MONEY" end
		if kind == "Treadmill" then data.Treadmill.Tier += 1 else data[kind] += 1 rebuild() end
		Scenes.On("Bought", { kind = kind })
		return true
	end
	local function state()
		return { Wallet = 1e9, Vault = 0, VaultCap = 20000, Income = 32, House = data.House, Fence = data.Fence, Farm = data.Farm, Treadmill = data.Treadmill, Stamina = 2, Pistons = data.Pistons,
			Decoders = {}, Parts = 14, Blueprints = {}, Weapons = { Soco = 1 }, Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 3, Tutorial = 6, PlotIndex = 1 }
	end
	local function real(kind) -- (peças visíveis de verdade, quantas estão escondidas)
		local n, hidden = 0, 0
		for _, child in plot.Built:GetChildren() do
			if require(Shared.BaseUpRules).Mine(kind, child.Name) then
				for _, d in { child, table.unpack(child:GetDescendants()) } do
					if d:IsA("BasePart") and d.Transparency < 0.9 then
						n += 1
						if d.LocalTransparencyModifier == 1 then hidden += 1 end
					end
				end
			end
		end
		return n, hidden
	end
	local function buy(kind, watch)
		local row = { high = 0, notes = 0, low = 1, rigs = 0, scriptable = 0, hiddenAll = true }
		task.wait(Config.UI.Motion.BuyQuiet)
		table.clear(sounds)
		local before = camera.CFrame
		task.spawn(function() row.ok = PanelKit.Buy(button, kind, nil, state()) end)
		local t0, seen = os.clock(), false
		while os.clock() - t0 < 5 do
			local rigs = 0
			for _, folder in FX.Folder():GetChildren() do
				if folder.Name == "BaseUpRig" then
					rigs += 1
					for _, p in folder:GetChildren() do
						local y = p.Position.Y - HOME.Y
						if y > -400 then row.high = math.max(row.high, y) end
					end
				end
			end
			row.rigs = math.max(row.rigs, rigs)
			row.notes = math.max(row.notes, fxCount("SceneNote"))
			if camera.CameraType == Enum.CameraType.Scriptable then row.scriptable += 1 row.moved = math.max(row.moved or 0, (camera.CFrame.Position - before.Position).Magnitude) end
			if BaseUp.Stage() then
				if not seen then row.first = os.clock() - t0 end
				seen = true
				if BaseUp.Stage() == "playing" then
					local n, hidden = real(kind)
					row.hiddenAll = row.hiddenAll and n == hidden
				end
				if watch then watch(os.clock() - t0) end
			elseif seen then
				row.time = os.clock() - t0
				break
			end
			task.wait()
		end
		row.sounds = table.concat(sounds, " ")
		local n, hidden = real(kind)
		row.real, row.left = n, hidden
		task.wait(0.6)
		row.custom = camera.CameraType == Enum.CameraType.Custom
		row.rigsLeft = fxCount("BaseUpRig")
		return row
	end
	o.house, o.fence, o.farm, o.tread = buy("House"), buy("Fence"), buy("Farm"), buy("Treadmill")
	o.farm3 = buy("Farm") -- nível 3: sem câmera
	o.fence2 = buy("Fence")
	during(2)
	o.notesLeft = fxCount("SceneNote")
	answer = false
	o.refused = buy("House")
	answer = true
	-- com um painel aberto, a festa sem câmera espera ele fechar
	local shell = PanelKit.Shell({ Name = "Teste", Width = 400, Height = 300, Title = "Base" })
	local closedAt
	local t0 = os.clock()
	task.delay(1.6, function() closedAt = os.clock() - t0 shell.Close() end)
	local landed
	o.panel = buy("Farm", function() if BaseUp.Stage() == "playing" and not landed then landed = os.clock() - t0 end end)
	o.waited = { closedAt, landed }
	-- perseguido: nem a filmada tira a câmera (nível 5)
	attributes:SetAttribute("Chased", true)
	o.chased = buy("Farm")
	attributes:SetAttribute("Chased", nil)
	-- menos movimento: troca na hora, sem nada voando
	during(2)
	attributes:SetAttribute("LessMotion", true)
	o.still = buy("House")
	attributes:SetAttribute("LessMotion", nil)
	-- a base refeita no meio da festa: a de verdade aparece
	task.wait(0.3)
	BaseUp.Play("Farm", 6, false)
	task.wait(0.4)
	rebuild()
	task.wait(0.2)
	local n, hidden = real("Farm")
	o.cut = { hidden, fxCount("BaseUpRig"), n }
end)
"""

MUG = r"""
part("foto", function(o)
	local MugShot = require(Client.MugShot)
	local M = Config.MugShot
	local cap = Instance.new("Accessory") -- um chapéu colado na cabeça: tem de ir junto na pose
	cap.Name = "Bone"
	local handle = Instance.new("Part")
	handle.Name, handle.Size, handle.CanCollide = "Handle", Vector3.new(1.3, 0.4, 1.5), false
	handle.CFrame, handle.Parent = me.Head.CFrame * CFrame.new(0, 0.7, 0), cap
	local weld = Instance.new("Weld")
	weld.Part0, weld.Part1, weld.C0, weld.Parent = me.Head, handle, CFrame.new(0, 0.7, 0), handle
	cap.Parent = me
	local function photo() return playerGui:FindFirstChild("SceneMugShot") end
	local function knock(by, bag, watch)
		local row = { seen = 0 }
		me:SetAttribute("Knocked", true)
		table.clear(sounds)
		Scenes.On("Knocked", { seconds = 3, by = by, bag = bag })
		local t0 = os.clock()
		while os.clock() - t0 < 3 do
			local gui = photo()
			if gui then
				row.first = row.first or os.clock() - t0
				row.last = os.clock() - t0
				row.seen += 1
				if watch then watch(gui, os.clock() - t0, row) end
			end
			task.wait()
		end
		me:SetAttribute("Knocked", nil)
		row.sounds = table.concat(sounds, " ")
		row.left = photo() ~= nil
		return row
	end
	local bag = { Kind = "loot", ShopId = "Pastelaria", Item = "Coxinha", Amount = 1250 }
	o.guard = knock("guard", bag, function(gui, t, row)
		if t > 1.5 and not row.crime then
			row.crime, row.loss, row.stamp, row.tall = gui:FindFirstChild("Crime", true).Text, gui:FindFirstChild("Loss", true).Text, gui:FindFirstChild("Stamp", true).Visible, gui:FindFirstChild("Tall", true).Text
			row.flash = gui.Flash.BackgroundTransparency
			-- cada peça da cópia ficou onde a pose mandou? (as juntas dela não podem puxar nada)
			local statue = gui:FindFirstChild("Statue", true)
			local head, hat, hand = statue.Head, statue.Bone.Handle, statue.RightHand
			row.hat = (head.CFrame:ToObjectSpace(hat.CFrame).Position - me.Head.CFrame:ToObjectSpace(handle.CFrame).Position).Magnitude
			row.hand = { hand.Position.X, hand.Position.Y, hand.Position.Z }
			row.chest = { statue.UpperTorso.Position.X, statue.UpperTorso.Position.Y, statue.UpperTorso.Position.Z }
			local plate = gui:FindFirstChild("Plate", true)
			row.plate = { plate.Position.X.Scale, plate.Position.Y.Scale, plate.Size.X.Scale, plate.Size.Y.Scale }
		end
	end)
	o.again = knock("guard", bag) -- cedo demais: sem foto
	o.friend = knock(nil, bag) -- derrubado por outro jogador: sem foto
	-- um toque tira
	local real = os.clock
	MugShot.Show({ Kind = "invasion", Amount = 90 })
	task.wait(0.5)
	o.crime2 = photo():FindFirstChild("Crime", true).Text
	_G.Tela.UserInputService.InputBegan:Fire({ UserInputType = Enum.UserInputType.Touch, KeyCode = Enum.KeyCode.Unknown }, true)
	task.wait(0.35)
	o.tapped = photo() == nil
	-- menos movimento: sem clarão, e some
	attributes:SetAttribute("LessMotion", true)
	MugShot.Show(bag)
	task.wait(0.1)
	o.still = { photo():FindFirstChild("Flash") == nil, photo():FindFirstChild("Stamp", true).Visible, photo().Photo.Rotation }
	task.wait(M.Life)
	o.stillGone = photo() == nil
	attributes:SetAttribute("LessMotion", nil)
	-- sem boneco nenhum a foto não quebra; no R6 também monta
	player.Character = thief
	MugShot.Show(bag)
	task.wait(0.2)
	o.r6 = photo():FindFirstChild("Statue", true) ~= nil and photo():FindFirstChild("Plate", true).BackgroundTransparency == 1
	shot("foto_r6", photo())
	MugShot.Close()
	player.Character = me
	task.wait(0.4)
	-- as frases, nas duas línguas e nas seis telas
	o.fit = {}
	for _, lang in { "pt", "en" } do
		Locale.Set(lang)
		for _, size in SIZES do
			view = Vector2.new(size[2], size[3])
			local gui = Instance.new("ScreenGui")
			gui.Name, gui.Parent = "SceneMugShot", playerGui
			local item = if size[1] == "celular" then { Kind = "loot", Item = "BoiaFlamingo", Amount = 1850 } elseif size[1] == "pc" then { Kind = "shop", ShopId = "Eletronicos", Amount = 24300 } else bag
			local frame, stamp = MugShot.Build(gui, item)
			shot("foto_" .. lang .. "_" .. size[1], gui)
			local k = frame.Fit.Scale
			table.insert(o.fit, { size[1], lang, M.W * k / size[2], M.H * k / size[3], k })
			gui:Destroy()
		end
	end
	Locale.Set("pt")
	view = Vector2.new(1280, 720)
end)
"""

VAULT = r"""
part("cofre", function(o)
	local VaultCam = require(Client.VaultCam)
	local V = Config.VaultCam
	local plot, anchors = newPlot({ House = 2, Fence = 1, Farm = 2, Pistons = { Madeira = 1 }, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })
	local plotIndex = 1
	local function tv() return playerGui:FindFirstChild("SceneVaultCam") end
	-- longe do cofre: a TV aparece com o boneco do ladrão, some sozinha
	local home = me.HumanoidRootPart.CFrame
	me:PivotTo(CFrame.new(anchors.Position + Vector3.new(160, 4, 90)))
	local function robbed(seconds, watch)
		local row, t0 = { seen = 0 }, os.clock()
		Scenes.On("VaultRobbed", { thief = 2, plot = plotIndex })
		while os.clock() - t0 < seconds do
			local gui = tv()
			if gui then
				row.first, row.last, row.seen = row.first or os.clock() - t0, os.clock() - t0, row.seen + 1
				if watch then watch(gui, os.clock() - t0, row) end
			end
			task.wait()
		end
		row.left = tv() ~= nil
		return row
	end
	o.far = robbed(3.7, function(gui, t, row)
		local statue = gui:FindFirstChild("Statue", true)
		local head = statue and statue:FindFirstChild("Head")
		if t > 0.9 and not row.grab then row.grab, row.rec, row.tape = true, gui:FindFirstChild("Rec", true).Text, gui:FindFirstChild("Tape", true):FindFirstChild("Text").Text end
		if t > 2.2 and t < 2.9 and head then
			local camera = gui:FindFirstChild("Scene", true)
			row.eye = math.max(row.eye or -1, head.CFrame.LookVector:Dot((camera.CurrentCamera.CFrame.Position - head.Position).Unit))
			local arm = statue:FindFirstChild("RightHand") or statue:FindFirstChild("Right Arm")
			row.hand = math.max(row.hand or -99, (arm.CFrame * Vector3.new(0, -arm.Size.Y / 2, 0)).Y - head.Position.Y)
		end
	end)
	o.soon = robbed(0.5) -- em seguida: não repete
	task.wait(V.Every)
	player:SetAttribute("Chased", true)
	o.chased = robbed(0.5)
	player:SetAttribute("Chased", nil)
	me:PivotTo(plot.Built.Vault.CFrame * CFrame.new(0, 1, 6))
	o.near = robbed(0.5)
	-- as telas, com o ladrão R15 (o próprio boneco do teste)
	o.fit = {}
	for _, size in SIZES do
		view = Vector2.new(size[2], size[3])
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.Parent = "SceneVaultCam", playerGui
		local box, _, frame = VaultCam.Build(gui, me)
		frame(0.75)
		if size[1] == "janela" then shot("tv_1", gui) frame(1.8) shot("tv_2", gui) end
		frame(2.32)
		shot("tv_" .. size[1], gui)
		local k = box.Fit.Scale
		table.insert(o.fit, { size[1], 1 - (V.Margin + V.W * k) / size[2], (box.Position.Y.Offset - 40 * k) / size[3], (box.Position.Y.Offset + V.H * k) / size[3], 26 * k })
		gui:Destroy()
	end
	view = Vector2.new(1280, 720)
	attributes:SetAttribute("LessMotion", true)
	local gui = Instance.new("ScreenGui")
	gui.Parent = playerGui
	local _, _, frame = VaultCam.Build(gui, thief)
	frame(0.1)
	o.still = gui:FindFirstChild("Speck", true) == nil and gui:FindFirstChild("Scene", true) ~= nil
	gui:Destroy()
	attributes:SetAttribute("LessMotion", nil)
	-- quem rouba: a porta abre no mapa, a luz acende e tudo volta ao lugar
	local built = plot.Built
	local safe = built:FindFirstChild("Cofre") or built.Safe
	local door
	for _, d in safe:GetDescendants() do
		if d:IsA("BasePart") and string.find(d.Name, "Door") then door = d end
	end
	local rest, most, lit = door.CFrame, 0, 0
	o.model = safe.Name
	table.clear(sounds)
	Scenes.On("VaultOpened", { plot = plotIndex })
	local t0 = os.clock()
	while os.clock() - t0 < V.Open.Life + 0.4 do
		most = math.max(most, math.deg(math.acos(math.clamp(rest.LookVector:Dot(door.CFrame.LookVector), -1, 1))), math.deg(math.acos(math.clamp(rest.RightVector:Dot(door.CFrame.RightVector), -1, 1))))
		for _, d in FX.Folder():GetDescendants() do
			if d:IsA("SpotLight") then lit = math.max(lit, d.Brightness) end
		end
		task.wait()
	end
	o.open = { most, lit, (door.CFrame.Position - rest.Position).Magnitude, fxCount("SceneVault"), table.concat(sounds, " ") }
	o.again = safe:GetAttribute("SceneOpen") == nil
	me:PivotTo(home)
end)
"""

CROWD = r"""
part("povo", function(o)
	local Crowd = require(Client.Crowd)
	local W = Config.Crowd
	-- os corpos dos pedestres, como o servidor monta: R15 sem Humanoid
	local bodies = Instance.new("Folder")
	bodies.Name = "PedestrianBodies"
	for i = 1, 3 do
		local m = rig("R15", HOME)
		m:SetAttribute("HipHeight", m.Humanoid.HipHeight)
		m:SetAttribute("Outfit", i)
		m.Humanoid:Destroy()
		Instance.new("Animator", Instance.new("AnimationController", m))
		m.Parent = bodies
	end
	local old = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	if old then old:Destroy() end
	bodies.Parent = ReplicatedStorage
	local function count(name) local n = 0 for _, d in FX.Folder():GetChildren() do if d.Name == name then n += 1 end end return n end
	local function clerks() local out = {} for _, d in FX.Folder():GetChildren() do if d.Name == "CrowdClerk" then table.insert(out, d) end end return out end
	local function bubble() return FX.Folder():FindFirstChild("CrowdSay", true) end
	-- em toda loja do mapa publicado cabe um atendente atrás do balcão
	o.shops = {}
	local all = {}
	for _, home in { "Shops", "SmallShops" } do
		for _, shop in Workspace[home]:GetChildren() do
			if shop:FindFirstChild("Register") then table.insert(all, shop) end
		end
	end
	local before = {}
	for _, shop in all do
		local ok = Crowd.Clerk(shop)
		local model
		for _, m in clerks() do if not before[m] then model = m before[m] = true end end
		table.insert(o.shops, { name = shop.Name, ok = ok, model = model, shop = shop })
	end
	during(1.1)
	for _, s in o.shops do
		local m, shop = s.model, s.shop
		if m then
			local root, head, hand = m.HumanoidRootPart, m.Head, m.RightHand
			local door, counter = shop.FrontDoor.Center.Position, shop.Counter
			local toDoor = (door - root.Position) * Vector3.new(1, 0, 1)
			s.over = head.Position.Y - (counter.Position.Y + counter.Size.Y / 2)
			s.hands = hand.Position.Y - head.Position.Y
			s.faces = root.CFrame.LookVector:Dot(toDoor.Unit)
			s.behind = (root.Position - counter.Position):Dot(-toDoor.Unit)
			local params = OverlapParams.new()
			params.FilterType = Enum.RaycastFilterType.Include
			params.FilterDescendantsInstances = { shop }
			s.inside = 0
			for _, name in { "UpperTorso", "Head", "LowerTorso" } do s.inside += #Workspace:GetPartsInPart(m[name], params) end
			local low = m.LeftFoot.Position.Y - m.LeftFoot.Size.Y / 2
			local floorY = counter.Position.Y - counter.Size.Y / 2
			s.lift = low - floorY
		end
		s.model, s.shop = nil, nil
	end
	o.crates = count("Crate")
	during(W.Clerk.Time - 0.6)
	o.left = { count("CrowdClerk"), count("Crate"), count("CrowdSpot") }

	-- o alarme de verdade: espera a cena de quem rouba (o corpo preso) acabar
	local posto = Workspace.Shops:FindFirstChild("Posto")
	local center = posto.FrontDoor.Center.Position
	look(CFrame.lookAt(center + Vector3.new(0, 12, -40), center))
	local dog = { kind = "Cachorro", x = center.X + 6, y = 0, z = center.Z - 6 }
	local cat = { kind = "Gato", x = center.X - 6, y = 0, z = center.Z - 6 }
	local walker = { FleeLeft = 30 }
	_G.Tela.Pedestrians.Each = function(fn) fn(1, walker, {}, true, thief) end
	_G.Tela.Critters.Pets = function(fn) fn(dog) fn(cat) end
	me.HumanoidRootPart.Anchored = true
	local t0, texts = os.clock(), {}
	local alarm = posto:FindFirstChild("Alarm")
	task.spawn(Crowd.Alarm, alarm)
	o.jump, o.catJump, o.arms, o.talks = 0, 0, -99, 0
	local two = 0
	while os.clock() - t0 < 10.5 do
		local t = os.clock() - t0
		if t > 1.6 and me.HumanoidRootPart.Anchored then
			o.early = count("CrowdClerk")
			me.HumanoidRootPart.Anchored = false
			o.freed = t
		end
		if not o.clerkAt and count("CrowdClerk") > 0 then o.clerkAt = t end
		o.jump, o.catJump = math.max(o.jump, dog.jump or 0), math.max(o.catJump, cat.jump or 0)
		if t < 4 then o.arms = math.max(o.arms, thief["Right Arm"].Position.Y - thief.Torso.Position.Y) elseif walker.FleeLeft > 0 then walker.FleeLeft = 0 end
		if t > 5.5 then o.armsAfter = math.max(o.armsAfter or -99, thief["Right Arm"].Position.Y - thief.Torso.Position.Y) end
		two = math.max(two, count("CrowdSpot"))
		local gui = bubble()
		if gui then
			local text = gui:FindFirstChild("Text", true).Text
			if not texts[text] then
				texts[text] = true
				o.talks += 1
				if not o.shot and t > 0.4 then
					o.shot = true
					local flat = Instance.new("ScreenGui")
					flat.Name = "CrowdStudy"
					local copy = gui.Bubble:Clone()
					copy.Position, copy.UIScale.Scale, copy.Parent = UDim2.fromScale(0.5, 0.5), 1, flat
					flat.Parent = playerGui
					view = Vector2.new(480, 270)
					shot("balao", flat)
					view = Vector2.new(1280, 720)
					flat:Destroy()
				end
			end
		end
		task.wait()
	end
	o.two, o.texts = two, {}
	for text in texts do table.insert(o.texts, text) end
	o.after = { dog.jump or 0, count("CrowdClerk"), count("Crate"), count("CrowdSpot") }
	-- de novo em seguida: a loja não repete; longe, nada; fugindo, sem balão; gráficos baixos, sem atendente
	table.clear(sounds)
	local function quiet(seconds, fn) fn() local n, spots = 0, 0 during(seconds, function() n, spots = math.max(n, count("CrowdClerk")), math.max(spots, count("CrowdSpot")) end) return { n, spots } end
	local joalheria = Workspace.Shops.Joalheria
	o.farAway = quiet(1, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	look(CFrame.lookAt(joalheria.FrontDoor.Center.Position + Vector3.new(0, 12, -40), joalheria.FrontDoor.Center.Position))
	me:SetAttribute("Chased", true)
	o.running = quiet(1.4, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	me:SetAttribute("Chased", nil)
	o.repeated = quiet(1, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	during(5)
	attributes:SetAttribute("LowGfx", true)
	o.low = Crowd.Clerk(joalheria)
	attributes:SetAttribute("LowGfx", nil)
	attributes:SetAttribute("LessMotion", true)
	Crowd.Clerk(joalheria)
	during(0.1)
	local calm = clerks()[1]
	o.still = calm and calm.Head.Position.Y - (joalheria.Counter.Position.Y + joalheria.Counter.Size.Y / 2)
	attributes:SetAttribute("LessMotion", nil)
	-- a Pastelaria: ninguém novo atrás do balcão; o pasteleiro de sempre levanta os braços
	local guards = Instance.new("Folder")
	guards.Name, guards.Parent = "Guards", Workspace
	local pastelaria = Workspace.Shops.Pastelaria
	local cook = rig("R15", pastelaria.FrontDoor.Center.Position + Vector3.new(0, 0, 14))
	cook:SetAttribute("Kind", "Pasteleiro")
	cook.Parent = guards
	during(5.5)
	look(CFrame.lookAt(pastelaria.FrontDoor.Center.Position + Vector3.new(0, 12, -40), pastelaria.FrontDoor.Center.Position))
	local hip = cook.LeftUpperLeg.CFrame
	task.spawn(Crowd.Alarm, pastelaria.Alarm)
	during(1.4)
	o.cook = { count("CrowdClerk"), cook.RightHand.Position.Y - cook.Head.Position.Y, (cook.LeftUpperLeg.CFrame.Position - hip.Position).Magnitude }
	guards:Destroy()
	during(6)
	o.end_ = { count("CrowdClerk"), count("Crate"), count("CrowdSpot") }
	me.HumanoidRootPart.Anchored = true
	me:PivotTo(CFrame.new(HOME + Vector3.new(0, me.HumanoidRootPart.Size.Y / 2 + me.Humanoid.HipHeight, 60)))
	_G.Tela.Pedestrians.Each = function() end
	_G.Tela.Critters.Pets = function() end
end)
"""

PARTS = [("base", BASEUP), ("foto", MUG), ("cofre", VAULT), ("povo", CROWD)]


def check_base(b, row):
    row(not b.get("err") and b.get("hooked"), f"base: a festa roda sem erro {b.get('err') or ''}")
    for key, name, film in (("house", "casa 2", True), ("fence", "cerca 1", True), ("farm", "máquina 2", True), ("tread", "esteira 2", True), ("farm3", "máquina 3", False), ("fence2", "cerca 2", False)):
        x = b.get(key) or {}
        row(x.get("ok") and x.get("high", 0) > 20 and x.get("hiddenAll") and x.get("left") == 0 and x.get("rigsLeft") == 0 and x.get("notes", 0) > 10 and 1.2 < (x.get("time") or 0) < 3.4,
            f"base: {name} cai do alto e a de verdade aparece no fim ({x})")
        row((x.get("scriptable", 0) > 20 and x.get("moved", 0) > 5) == film and x.get("custom"), f"base: {name} {'com' if film else 'sem'} câmera, e a câmera volta")
    row(b.get("notesLeft") == 0, f"base: as notas somem ({b.get('notesLeft')})")
    x = b.get("refused") or {}
    row(x.get("ok") is False and x.get("left") == 0 and x.get("rigsLeft") == 0 and x.get("notes") == 0, f"base: compra recusada não faz festa nem deixa nada ({x})")
    w = b.get("waited") or [0, 0]
    row(len(w) == 2 and w[1] > w[0] >= 1.5 and (b.get("panel") or {}).get("scriptable") == 0, f"base: com o painel aberto a festa espera ele fechar ({w})")
    x = b.get("chased") or {}
    row(x.get("scriptable") == 0 and x.get("high", 0) > 20, f"base: perseguido, a festa não tira a câmera ({x.get('scriptable')})")
    x = b.get("still") or {}
    row(x.get("high") == 0 and x.get("notes") == 0 and x.get("left") == 0 and x.get("scriptable") == 0, f"base: com menos movimento nada voa ({x})")
    row((b.get("cut") or [1])[:2] == [0, 0], f"base: refeita no meio da festa, a de verdade aparece ({b.get('cut')})")
    row((b.get("slowest") or 1) < 0.02, f"base: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_foto(b, row):
    row(not b.get("err"), f"foto: monta sem erro {b.get('err') or ''}")
    x = b.get("guard") or {}
    row(x.get("seen", 0) > 20 and 0.3 < x.get("first", 9) < 0.7 and x.get("last", 9) < 2.95 and not x.get("left"), f"foto: aparece depois da queda e some antes de a pessoa levantar ({x.get('first')} a {x.get('last')} s)")
    row(x.get("crime") == "furto de 1 coxinha ainda quente" and x.get("loss") == "PREJUÍZO: $1.250" and x.get("stamp") is True and "coxinhas" in (x.get("tall") or ""), f"foto: o crime, o prejuízo, o carimbo e a altura ({x.get('crime')} / {x.get('loss')} / {x.get('tall')})")
    row((x.get("hat") or 9) < 0.01, f"foto: o chapéu vai junto com a cabeça ({x.get('hat')})")
    hand, chest = x.get("hand") or [0, 0, 0], x.get("chest") or [0, 0, 0]
    row(hand[2] < chest[2] - 0.6 and abs(hand[1] - chest[1]) < 1.2 and hand[0] > 0.5, f"foto: as mãos seguram o papelão na frente do peito ({hand} {chest})")
    p = x.get("plate") or [0, 0, 0, 0]
    row(0.4 < p[0] < 0.6 and p[1] + p[3] / 2 < 1 and p[2] > 0.5, f"foto: o papelão cabe na foto ({p})")
    row((b.get("again") or {}).get("seen") == 0 and (b.get("friend") or {}).get("seen") == 0, "foto: não repete cedo demais, nem aparece quando foi outro jogador")
    row(b.get("tapped") is True and b.get("crime2") == "foi pedir açúcar e levou o cofre", "foto: um toque tira na hora")
    still = b.get("still") or [None, None, None]
    row(still[0] is True and still[1] is True and b.get("stillGone") is True, f"foto: com menos movimento não tem clarão nem queda ({still})")
    row(b.get("r6") is True, "foto: o boneco antigo (R6) também posa")
    big = [f for f in b.get("fit") or [] if f[2] > 0.95 or f[3] > 0.8]
    row(len(b.get("fit") or []) == 12 and not big, f"foto: cabe nas seis telas, nas duas línguas {big}")
    row((b.get("slowest") or 1) < 0.02, f"foto: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_cofre(b, row):
    row(not b.get("err"), f"cofre: monta sem erro {b.get('err') or ''}")
    x = b.get("far") or {}
    row(x.get("seen", 0) > 30 and x.get("first", 9) < 0.3 and 2.9 < x.get("last", 0) < 3.5 and not x.get("left"), f"cofre: a TV do dono aparece e some sozinha ({x.get('first')} a {x.get('last')} s)")
    row(x.get("rec") == "REC" and x.get("tape") == "SUA BASE", f"cofre: REC e a fita ({x.get('rec')} / {x.get('tape')})")
    row(x.get("eye", 0) > 0.93 and x.get("hand", -9) > 0, f"cofre: ele olha para a câmera e dá tchau (olhar {x.get('eye')}, mão {x.get('hand')})")
    row(all((b.get(k) or {}).get("seen") == 0 for k in ("soon", "chased", "near")), "cofre: não repete em seguida, nem em perseguição, nem do lado do próprio cofre")
    bad = [f for f in b.get("fit") or [] if (f[1] < 0.6 and f[0] != "celular_em_pe") or f[1] < 0.5 or f[2] < 0 or f[3] > 0.62]
    row(len(b.get("fit") or []) == 6 and not bad, f"cofre: no canto direito, longe do meio e do botão de pular {bad or b.get('fit')}")
    row(b.get("still") is True, "cofre: com menos movimento a imagem fica parada")
    o = b.get("open") or [0, 0, 9, 9, ""]
    row(o[0] > 100 and o[1] > 5 and o[2] < 1e-3 and o[3] == 0 and b.get("again") is True, f"cofre: a porta abre {o[0]:.0f} graus, a luz acende ({o[1]:.1f}) e tudo volta ao lugar ({b.get('model')})")
    row("Gaveta" in (o[4] or ""), f"cofre: som da porta ({o[4]})")
    row((b.get("slowest") or 1) < 0.02, f"cofre: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_povo(b, row):
    row(not b.get("err"), f"povo: monta sem erro {b.get('err') or ''}")
    shops = b.get("shops") or []
    bad = [s for s in shops if not s.get("ok") or not 1.4 < s.get("over", -9) < 4 or s.get("hands", -9) < 0.3 or s.get("faces", -1) < 0.9 or s.get("behind", -9) < 1.4 or s.get("inside")]
    row(len(shops) == 10 and not bad, f"povo: em cada uma das {len(shops)} lojas o atendente aparece atrás do balcão, de mãos para o alto, olhando para a porta {bad}")
    row(b.get("crates") == 10 and b.get("left") == [0, 0, 0], f"povo: engradados só nas lojas grandes, e tudo some ({b.get('crates')}, {b.get('left')})")
    row(b.get("early") == 0 and (b.get("clerkAt") or 0) > (b.get("freed") or 9), f"povo: espera a cena do roubo acabar ({b.get('freed')} -> {b.get('clerkAt')})")
    row(b.get("arms", -9) > 0.8 and (b.get("armsAfter") or 9) < 0.5, f"povo: quem foge corre de braço para cima, e abaixa quando para ({b.get('arms')} / {b.get('armsAfter')})")
    row(0.6 < b.get("jump", 0) < 1.4 and b.get("catJump") == 0, f"povo: o cachorro pula latindo, o gato não ({b.get('jump')} / {b.get('catJump')})")
    row(b.get("two") == 1 and b.get("talks", 0) >= 2, f"povo: um balão de cada vez ({b.get('texts')})")
    row(b.get("after") == [0, 0, 0, 0], f"povo: tudo some ({b.get('after')})")
    row(b.get("farAway") == [0, 0] and b.get("running", [0, 1])[1] == 0 and b.get("repeated", [9])[0] <= 1, f"povo: longe nada acontece, e quem está fugindo não vê balão ({b.get('farAway')} {b.get('running')} {b.get('repeated')})")
    row(b.get("low") is False and (b.get("still") or 0) > 1.4, f"povo: gráficos baixos sem atendente; menos movimento, ele já aparece de pé ({b.get('still')})")
    c = b.get("cook") or [9, -9, 9]
    row(c[0] == 0 and c[1] > 0 and c[2] < 0.3, f"povo: na Pastelaria ninguém novo; o pasteleiro levanta os braços e as pernas seguem livres ({c})")
    row(b.get("end_") == [0, 0, 0], f"povo: nada sobra no fim ({b.get('end_')})")
    row((b.get("slowest") or 1) < 0.02, f"povo: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


CHECKS = {"base": check_base, "foto": check_foto, "cofre": check_cofre, "povo": check_povo}


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    for name, _ in PARTS:
        if wanted(name):
            CHECKS[name](result["r"].get(name) or {}, row)
    count, tight = screens_check.skin_fit(result.get("shots") or {})
    row(not tight, f"nenhuma moldura do kit ficou espremida ({count} peças; {tight[:3]})")
    errors = [q["text"][:260] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Scenes|Cutscenes|BaseUp|MugShot|VaultCam|Crowd|LiveBody|Cheer|ZoneTitle|BodyAnim|MintFX)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das cenas curtas", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots", {})}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
