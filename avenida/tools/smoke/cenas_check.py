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
MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "Alarm", "ZoneLight", "NightLights", "Opening", "CopLights", "Cutscenes", "PanelKit",
           "ArmPhoto", "JunkShop", "MintPanel", "BaseSign", "BaseNear", "MintFX", "ShopAlarmEdge", "SceneKit", "Mood", "ClipCook", "Clerks", *SCENES, "Scenes")
GAME = ("Models", "Registry", "PlotBuilder")


def client_source(name):
    text = screens_check.client_source(name)
    if name == "ZoneLight":  # a zona é a que o teste disser
        text = "return { Start = function() end, Current = function() return _G.Tela.Zone end }"
    if name in ("Pedestrians", "Critters", "HomeInside", "HomeScene"):  # o salão da casa e a cena da porta são do maquina_casa_check
        text = f"return _G.Tela.{name}"
    return text


# todas juntas passam do tempo de uma sessão do Roblox: vão em três, uma depois da outra
TURNS = ("base,foto", "cofre,povo", "vivo,entrega,zona")
only = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None


def wanted(name):
    return only is None or name in only.split(",")


def base_models():
    """BASE_MODELS = {modelo = {{nome, x, y, z}, ...}}: o prédio, os pavimentos, a portaria, o muro e o portão de cada minério, com os nomes e os lugares das peças dos
    modelos do Blender (o que cada nível põe a mais só existe neles: P2_, P3_, Topo2_...)."""
    with open(os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = [r for r in json.load(f) if re.fullmatch(r"(Predio|Andar|Portaria|Muralha|PortaoMinerio)[1-8]", r["name"])]
    lua = [f'["{r["name"]}"] = {{ ' + ", ".join(f'{{ "{n}", {x}, {y}, {z} }}' for n, (x, y, z) in r["part_centers"].items()) + " }" for r in rows]
    return "local BASE_MODELS: any = {\n" + ",\n".join(lua) + "\n}"


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in GAME]
    names = [n for n in ("PanelBits", *MODULES) if os.path.exists(os.path.join(screens_check.CLIENT, n + ".luau"))]
    names += [n for n in ("Pedestrians", "Critters", "HomeInside", "HomeScene") if n not in names]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        museum_check.HEAD, WORLD, base_models(), PLOT, DUMP, *(text for name, text in PARTS if wanted(name)), "return HttpService:JSONEncode(out)",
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
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), TouchTapInWorld = signal(), InputEnded = signal(), InputChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { RenderStepped = frame, PreSimulation = pre, PreRender = draw, Heartbeat = RealRun.Heartbeat, IsClient = function() return true end,
		BindToRenderStep = function(_, name, _, fn) steps[name] = fn end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end },
	ProximityPromptService = { Enabled = true, PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
	Buy = { InvokeServer = function(_, kind, id) return bought(kind, id) end },
	Zone = 0,
	Pedestrians = { Each = function() end, Face = function() end },
	Critters = { Pets = function() end },
	HomeInside = { Frame = function() return nil end, Prepare = function() end, Show = function() return false end, Hide = function() end, Shown = function() return false end, Changed = signal() },
	HomeScene = { Busy = function() return false end },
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
-- onde as juntas põem cada peça do corpo agora, pelo nome (sem a física, o servidor não leva as peças: a conta é a da junta, a antiga e a nova)
local function bodyNow(m)
	local at, joints = { [m.HumanoidRootPart] = m.HumanoidRootPart.CFrame }, {}
	for _, j in m:GetDescendants() do
		if j:IsA("Motor6D") and j.Part0 and j.Part1 then
			table.insert(joints, { j.Part0, j.Part1, j.C0, j.Transform, j.C1 })
		elseif j:IsA("AnimationConstraint") and j.Attachment0 and j.Attachment1 then
			table.insert(joints, { j.Attachment0.Parent, j.Attachment1.Parent, j.Attachment0.CFrame, j.Transform, j.Attachment1.CFrame })
		end
	end
	for _ = 1, 6 do
		for _, j in joints do
			if at[j[1]] and not at[j[2]] then at[j[2]] = at[j[1]] * j[3] * j[4] * j[5]:Inverse() end
		end
	end
	return setmetatable({}, { __index = function(_, name) return at[m:FindFirstChild(name)] end })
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
	local fakes = {} -- o que cada nível traz só existe nos modelos: caixinhas com os nomes e os lugares das peças deles
	for name, rows in BASE_MODELS do
		if not models3D:FindFirstChild(name) then
			local m = Instance.new("Model")
			m.Name = name
			for _, row in rows do
				local p = Instance.new("Part")
				p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = row[1], Vector3.new(3, 2, 1), true, CFrame.new(row[2], row[3], row[4]), m
			end
			m.Parent = models3D
			table.insert(fakes, m)
		end
	end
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
		data.Farm += 1 -- um nível da base: a casa, o prédio, o muro e a esteira vêm com ele
		require(Shared.LevelRules).Raise(data)
		rebuild()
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
					local floor = d:FindFirstAncestorWhichIsA("Model")
					local extra = tonumber(floor and floor:GetAttribute("Extra")) -- um pavimento simples (Andar<n>)
					while floor and floor.Parent and floor.Parent ~= child do floor = floor:FindFirstAncestorWhichIsA("Model") end
					-- só as peças que chegam neste nível (as de antes ficam onde estão)
					if d:IsA("BasePart") and d.Transparency < 0.9 and require(Shared.BaseUpRules).Pick(child.Name, if floor and floor ~= child then tonumber(floor:GetAttribute("Floor")) else nil, d.Name, data.Farm, false, extra) then
						n += 1
						if d.LocalTransparencyModifier == 1 then hidden += 1 end
					end
				end
			end
		end
		return n, hidden
	end
	local function buy(kind, watch, given) -- given = o presente da primeira entrega: ninguém pede a compra, o servidor avisa e a base cresce logo depois
		local row = { high = 0, notes = 0, low = 1, rigs = 0, scriptable = 0, hiddenAll = true }
		task.wait(Config.UI.Motion.BuyQuiet)
		table.clear(sounds)
		local before = camera.CFrame
		task.spawn(function()
			if given then
				Scenes.On("FirstDelivery", { gift = data.Farm + 1 })
				task.wait(Config.Start.Gift.Wait)
				row.ok = bought(kind)
			else
				row.ok = PanelKit.Buy(button, kind, nil, state())
			end
		end)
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
			if camera.CameraType == Enum.CameraType.Scriptable then row.scriptable += 1 row.moved = math.max(row.moved or 0, (camera.CFrame.Position - before.Position).Magnitude)
				if BaseUp.Stage() == "playing" then -- de onde ela filma, em graus a partir da frente da base
					local at = anchors.CFrame:PointToObjectSpace(camera.CFrame.Position)
					row.side = math.deg(math.atan2(at.X, at.Z + 14))
				end
			end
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
	o.n2 = buy("Level", nil, true)
	o.n3, o.n4, o.n5 = buy("Level"), buy("Level"), buy("Level")
	o.n6 = buy("Level")
	o.n7 = buy("Level")
	during(2)
	o.notesLeft = fxCount("SceneNote")
	answer = false
	o.refused = buy("Level")
	answer = true
	-- com um painel aberto, a festa filmada (hoje, todas as da base) fecha o painel e só então começa
	PanelKit.Shell({ Name = "Teste", Width = 400, Height = 300, Title = "Base" })
	local covered
	o.panel = buy("Level", function() if BaseUp.Stage() == "playing" and covered == nil then covered = PanelKit.IsOpen() end end)
	o.covered = covered
	-- perseguido: nem a filmada tira a câmera, e sem câmera ela espera o painel fechar
	during(1)
	local shell = PanelKit.Shell({ Name = "Teste", Width = 400, Height = 300, Title = "Base" })
	attributes:SetAttribute("Chased", true)
	local closedAt, landed
	local t0 = os.clock()
	task.delay(1.6, function() closedAt = os.clock() - t0 shell.Close() end)
	o.chased = buy("Level", function() if BaseUp.Stage() == "playing" and not landed then landed = os.clock() - t0 end end)
	o.waited = { closedAt, landed }
	attributes:SetAttribute("Chased", nil)
	-- menos movimento: troca na hora, sem nada voando
	during(2)
	attributes:SetAttribute("LessMotion", true)
	o.still = buy("Level")
	attributes:SetAttribute("LessMotion", nil)
	-- a base refeita no meio da festa: a de verdade aparece
	task.wait(0.3)
	BaseUp.Play("Level", data.Farm, false)
	task.wait(0.4)
	rebuild()
	task.wait(0.2)
	local n, hidden = real("Level")
	o.cut = { hidden, fxCount("BaseUpRig"), n }
	for _, m in fakes do m:Destroy() end
	during(2) -- a câmera acaba de voltar antes da próxima cena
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
		if t > 0.07 and not row.early then -- o clarão ainda na tela e o cartão chegando (a foto do meio da tirinha do dono)
			row.early = true
			shot("foto_clarao", gui)
		end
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
	local indoors = Config.Home.On
	Config.Home.On = false -- primeiro o cofre do terreno; o do salão vem no fim
	local plot, anchors = newPlot({ House = 2, Fence = 1, Farm = 2, Pistons = { Madeira = 1 }, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })
	Config.Home.On = indoors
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
		gui:FindFirstChild("Scene", true):SetAttribute("Who", "ladrao") -- a foto de estudo veste o boneco do teste de ladrão
		if size[1] == "janela" then frame(0.12) shot("tv_0", gui) end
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
	o.model = safe.Name
	local function opened(part)
		local rest, most, lit, far = part.CFrame, 0, 0, 0
		table.clear(sounds)
		Scenes.On("VaultOpened", { plot = plotIndex })
		local t0 = os.clock()
		while os.clock() - t0 < V.Open.Life + 0.4 do
			most = math.max(most, math.deg(math.acos(math.clamp(rest.LookVector:Dot(part.CFrame.LookVector), -1, 1))), math.deg(math.acos(math.clamp(rest.RightVector:Dot(part.CFrame.RightVector), -1, 1))))
			for _, d in FX.Folder():GetDescendants() do
				if d:IsA("SpotLight") then lit = math.max(lit, d.Brightness) end
				if d.Name == "SceneVault" and d:IsA("BasePart") then far = math.max(far, (d.Position - built.Vault.Position).Magnitude) end
			end
			task.wait()
		end
		return { most, lit, (part.CFrame.Position - rest.Position).Magnitude, fxCount("SceneVault"), table.concat(sounds, " "), far }
	end
	o.open = opened(door)
	o.again = safe:GetAttribute("SceneOpen") == nil
	-- com a casa por dentro: no terreno fica só a peça invisível, maior e lá no alto, e quem desenha o cofre é a tela
	local hall = Instance.new("Folder")
	hall.Name, hall.Parent = "AvenidaHome", Workspace
	local vault = built.Vault
	local was, size = vault.CFrame, vault.Size
	vault.Size, vault.CFrame = size * 2.1, was + Vector3.new(0, 260, 0)
	local big = Instance.new("Model")
	big.Name = "Cofre"
	local pivot = FX.Block(big, Vector3.new(3.2, 3, 2.2) * 2.1, { 60, 62, 72 })
	pivot.Name, pivot.CFrame, big.PrimaryPart = "Body", vault.CFrame, pivot
	local leaf = FX.Block(big, Vector3.new(2.5, 2.4, 0.2) * 2.1, { 84, 88, 102 })
	leaf.Name, leaf.CFrame = "Door", vault.CFrame * CFrame.new(0, 0, 1.2 * 2.1)
	safe.Parent = nil
	o.nothing = VaultCam.Open(plotIndex) == false -- a tela ainda não montou o salão: nada, sem erro
	big.Parent = hall
	o.hall = opened(leaf)
	-- o dono dentro da própria casa vê o ladrão de verdade: sem TV, e nenhuma cena leva a câmera para o quintal
	me:PivotTo(home)
	task.wait(V.Every)
	local SceneKit = require(Client.SceneKit)
	local calm = SceneKit.Calm()
	player:SetAttribute("HomeIn", plotIndex)
	o.home = { calm, SceneKit.Calm(), robbed(0.5).seen }
	player:SetAttribute("HomeIn", nil)
	hall:Destroy()
	vault.Size, vault.CFrame, safe.Parent = size, was, built
	me:PivotTo(home)
end)
"""

CROWD = r"""
part("povo", function(o)
	-- o desenhinho em cima da cabeça (módulo Mood): uma imagem de mentira para cada um, e cada vez que um aparece fica anotada
	local art, pops, t00 = {}, {}, os.clock()
	for i, key in { "mood_susto", "mood_grito", "mood_celular", "mood_bravo" } do
		AssetIds[key] = "rbxassetid://99000" .. i
		art[AssetIds[key]] = true
	end
	local Mood = require(Client.Mood)
	local Crowd = require(Client.Crowd)
	local W = Config.Crowd
	local pop = Mood.Pop
	Mood.Pop = function(kind, ...)
		local ok = pop(kind, ...)
		if ok then table.insert(pops, { kind, os.clock() - t00 }) end
		return ok
	end
	-- (os desenhinhos que se vê agora, os textos em cima de alguém)
	local function above()
		local n, words = 0, 0
		for _, home in { Workspace.Terrain, FX.Folder(), playerGui, stage, Workspace:FindFirstChild("Guards") } do
			for _, board in home:GetDescendants() do
				if board:IsA("BillboardGui") then
					for _, d in board:GetDescendants() do
						if d:IsA("ImageLabel") and art[d.Image] then n += 1 end
						if (d:IsA("TextLabel") or d:IsA("TextButton")) and d.Text ~= "" then words += 1 end
					end
				end
			end
		end
		return n, words
	end
	o.two, o.words = 0, 0
	local function watch() -- a cada quadro: quantos desenhinhos e quantos textos
		local n, words = above()
		o.two, o.words = math.max(o.two, n), math.max(o.words, words)
		return n
	end
	local function rest() during(Config.Mood.Time + Config.Mood.Gap + 0.3 - (if #pops > 0 then os.clock() - t00 - pops[#pops][2] else 0), watch) end -- espera a vez do próximo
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
	-- em toda loja do mapa publicado cabe um atendente atrás do balcão
	o.shops = {}
	local all = {}
	for _, home in { "Shops", "SmallShops" } do
		for _, shop in Workspace[home]:GetChildren() do
			if shop:FindFirstChild("Register") then table.insert(all, shop) end
		end
	end
	local before, boxes = {}, {} -- (os engradados contam na hora: no fim da volta os das primeiras lojas já sumiram)
	o.crates = 0
	for _, shop in all do
		local door = shop.FrontDoor.Center.Position
		look(CFrame.lookAt(door + (door - shop.Counter.Position).Unit * 30 + Vector3.new(0, 8, 0), door)) -- de longe da câmera o corpo não se mexe
		local s = { name = shop.Name, ok = Crowd.Clerk(shop) }
		local m
		for _, c in clerks() do if not before[c] then m = c before[c] = true end end
		for _, d in FX.Folder():GetChildren() do if d.Name == "Crate" and not boxes[d] then boxes[d] = true o.crates += 1 end end
		during(0.46)
		table.insert(o.shops, s)
		if m then
			local at = bodyNow(m)
			local root, head, hand = m.HumanoidRootPart, at.Head, at.RightHand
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
	end
	during(W.Clerk.Time + 0.2, watch)
	o.left = { count("CrowdClerk"), count("Crate"), watch() }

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
	thief:PivotTo(CFrame.new(center + Vector3.new(14, 0, -8)))
	-- sem a imagem no AssetIds não aparece nada (nem texto no lugar)
	rest()
	local id = AssetIds.mood_susto
	AssetIds.mood_susto = ""
	o.blank = { Mood.Pop("Susto", thief.Head, 1.5), watch() }
	AssetIds.mood_susto = id
	table.clear(pops)
	local t0 = os.clock()
	local alarm = posto:FindFirstChild("Alarm")
	task.spawn(Crowd.Alarm, alarm)
	o.jump, o.catJump, o.arms = 0, 0, -99
	while os.clock() - t0 < 10.5 do
		local t = os.clock() - t0
		if t > 1.6 and me.HumanoidRootPart.Anchored then
			o.early = count("CrowdClerk")
			me.HumanoidRootPart.Anchored = false
			o.freed = t
		end
		if not o.clerkAt and count("CrowdClerk") > 0 then o.clerkAt = t end
		o.jump, o.catJump = math.max(o.jump, dog.jump or 0), math.max(o.catJump, cat.jump or 0)
		local flee = bodyNow(thief)
		local arm = flee["Right Arm"].Position.Y - flee.Torso.Position.Y
		if t < 4 then o.arms = math.max(o.arms, arm) elseif walker.FleeLeft > 0 then walker.FleeLeft = 0 end
		if t > 5.5 then o.armsAfter = math.max(o.armsAfter or -99, arm) end
		watch()
		task.wait()
	end
	o.after = { dog.jump or 0, count("CrowdClerk"), count("Crate"), watch() }
	-- estão levando o Lendário: quem passa filma
	local eletro = Workspace.Shops.Eletronicos
	local front = eletro.FrontDoor.Center.Position
	for _, item in eletro.LootItems:GetChildren() do
		if item:GetAttribute("Rarity") == "Lendario" then
			o.rare = item.Name
			item:SetAttribute("HeldBy", 2)
		end
	end
	look(CFrame.lookAt(front + Vector3.new(0, 12, 40), front))
	thief:PivotTo(CFrame.new(front + Vector3.new(10, 0, 8)))
	task.spawn(Crowd.Alarm, eletro.Alarm)
	during(W.Walker.Time + 0.3, watch)
	-- o atendente, com a pessoa dentro da loja
	rest()
	look(CFrame.lookAt(center + Vector3.new(0, 6, 0), posto.Counter.Position))
	Crowd.Clerk(posto)
	during(W.Clerk.Time + 0.2, watch)
	-- de novo em seguida: a loja não repete; longe, nada; fugindo, nenhum desenhinho; gráficos baixos, sem atendente
	table.clear(sounds)
	rest()
	local function quiet(seconds, fn) local before, n, seen = #pops, 0, 0 fn() during(seconds, function() n, seen = math.max(n, count("CrowdClerk")), math.max(seen, watch()) end) return { n, seen + #pops - before } end
	local joalheria = Workspace.Shops.Joalheria
	o.farAway = quiet(1, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	look(CFrame.lookAt(joalheria.FrontDoor.Center.Position + Vector3.new(0, 12, -40), joalheria.FrontDoor.Center.Position))
	thief:PivotTo(CFrame.new(joalheria.FrontDoor.Center.Position + Vector3.new(10, 0, -8)))
	walker.FleeLeft = 30
	attributes:SetAttribute("Chased", true)
	o.running = quiet(1.4, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	attributes:SetAttribute("Chased", nil)
	o.repeated = quiet(1, function() task.spawn(Crowd.Alarm, joalheria.Alarm) end)
	walker.FleeLeft = 0
	during(5, watch)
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
	local hip = bodyNow(cook).LeftUpperLeg
	task.spawn(Crowd.Alarm, pastelaria.Alarm)
	during(1.4, watch)
	local baker = bodyNow(cook)
	o.cook = { count("CrowdClerk"), baker.RightHand.Position.Y - baker.Head.Position.Y, (baker.LeftUpperLeg.Position - hip.Position).Magnitude }
	guards:Destroy()
	during(6, watch)
	o.end_, o.pops = { count("CrowdClerk"), count("Crate"), watch() }, pops
	Mood.Pop = pop
	me.HumanoidRootPart.Anchored = true
	thief:PivotTo(CFrame.new(HOME + Vector3.new(12, 3, 60)))
	me:PivotTo(CFrame.new(HOME + Vector3.new(0, me.HumanoidRootPart.Size.Y / 2 + me.Humanoid.HipHeight, 60)))
	_G.Tela.Pedestrians.Each = function() end
	_G.Tela.Critters.Pets = function() end
end)
"""

LIVE = r"""
part("vivo", function(o)
	local LiveBody = require(Client.LiveBody)
	local L = Config.LiveBody
	local old = Workspace:FindFirstChild("Plots")
	if old then old:Destroy() end
	local after, gap = L.After, L.Gap
	L.After, L.Gap = 0.8, { 0.3, 0.4 } -- o teste não espera o tempo de verdade
	local root = me.HumanoidRootPart
	local tall = root.Size.Y / 2 + me.Humanoid.HipHeight
	local SPOT = HOME + Vector3.new(0, tall, 60)
	root.Anchored = false
	me:SetAttribute("MaxStamina", 100)
	me:SetAttribute("Stamina", 100)
	attributes:SetAttribute("LessMotion", nil)
	look(CFrame.lookAt(SPOT + Vector3.new(0, 4, -14), SPOT))
	local held = CFrame.new(SPOT)
	local hold = RealRun.Heartbeat:Connect(function() me:PivotTo(held) root.AssemblyLinearVelocity = Vector3.zero end)
	thief:PivotTo(CFrame.new(HOME + Vector3.new(0, 3, -400))) -- o outro jogador, longe: as coisas na mão são só desta pessoa
	LiveBody.Start()
	local function now() return LiveBody.Of(player) end
	local function props() local n = {} for _, d in FX.Folder():GetChildren() do if d.Name == "LiveWad" or d.Name == "LiveCoin" then n[d.Name] = (n[d.Name] or 0) + 1 end end return n end
	local function waitFor(seconds, test) local t0 = os.clock() while os.clock() - t0 < seconds do if test() then return os.clock() - t0 end task.wait() end return nil end
	-- parado: as três manias, cada uma com o que tem na mão
	o.acts, o.mixed, o.coin, o.wad = {}, 0, { 0, 99 }, 0
	during(20, function()
		local act, here = now(), props()
		if act then o.acts[act] = (o.acts[act] or 0) + 1 end
		if (act ~= "CountCash" and here.LiveWad) or (act ~= "CoinFlip" and here.LiveCoin) or (act == "CountCash" and here.LiveWad ~= 3) or (act == "CoinFlip" and here.LiveCoin ~= 1) then o.mixed += 1 end
		local coin = FX.Folder():FindFirstChild("LiveCoin")
		if coin and coin.Position.Y > 0 then
			local high = coin.Position.Y - me.RightHand.Position.Y
			o.coin = { math.max(o.coin[1], high), math.min(o.coin[2], high) }
		end
		if act == "CountCash" then
			local wad = FX.Folder():FindFirstChild("LiveWad")
			if wad and wad.Position.Y > 0 then o.wad = math.max(o.wad, (wad.Position - me.LeftHand.Position).Magnitude) end
		end
	end)
	-- qualquer coisa que mande mais para a mania na hora
	local function idle() held = CFrame.new(SPOT) return waitFor(6, function() return now() ~= nil and L.Acts[now()] ~= nil end) end
	o.stops = {}
	local function stops(name, on, off)
		local began = idle()
		on()
		local took = waitFor(1, function() return now() == nil end)
		local back = 0
		during(1.6, function() if now() ~= nil then back += 1 end end)
		off()
		table.insert(o.stops, { name, began ~= nil, took or 9, back, next(props()) == nil })
	end
	stops("malote", function() me:SetAttribute("Carrying", 100) end, function() me:SetAttribute("Carrying", 0) end)
	stops("nocaute", function() me:SetAttribute("Knocked", true) end, function() me:SetAttribute("Knocked", nil) end)
	during(0.6)
	stops("skate", function() me:SetAttribute("Skate", "Comum") end, function() me:SetAttribute("Skate", nil) end)
	stops("escondido", function() me:SetAttribute("Hidden", true) end, function() me:SetAttribute("Hidden", nil) end)
	stops("fugindo", function() attributes:SetAttribute("Chased", true) end, function() attributes:SetAttribute("Chased", nil) end)
	stops("preso", function() root.Anchored = true end, function() root.Anchored = false end)
	stops("menos movimento", function() attributes:SetAttribute("LessMotion", true) end, function() attributes:SetAttribute("LessMotion", nil) end)
	idle()
	BodyAnim.Play(me, "Punch")
	o.punch = waitFor(1, function() return now() == nil end) or 9
	idle()
	local x = 0
	local walk = RealRun.Heartbeat:Connect(function(dt) x += 14 * dt held = CFrame.new(SPOT + Vector3.new(x, 0, 0)) end)
	o.walk = waitFor(1, function() return now() == nil end) or 9
	during(1)
	o.walking = now() or "nada"
	walk:Disconnect()
	-- com o taco na mão: só olha para os lados
	local tool = Instance.new("Tool")
	tool.RequiresHandle, tool.Parent = false, me
	held = CFrame.new(SPOT)
	o.armed = {}
	during(8, function() if now() then o.armed[now()] = true end end)
	tool:Destroy()
	-- sem fôlego: mãos no joelho até voltar
	me:SetAttribute("Stamina", 20)
	o.winded = { waitFor(1, function() return now() == "Winded" end) or 9 }
	during(0.7)
	local bent = bodyNow(me)
	o.winded[2] = (bent.RightHand.Position - bent.RightLowerLeg * Vector3.new(0, me.RightLowerLeg.Size.Y / 2, 0)).Magnitude
	me:SetAttribute("Stamina", 45)
	during(0.4)
	o.winded[3] = now() or "nada"
	me:SetAttribute("Stamina", 100)
	during(0.4)
	o.winded[4] = now() == "Winded"
	-- a ponta dos pés dentro da loja, e o alarme acabando com ela
	local shop = Workspace.Shops.Posto
	local box = require(Client.ShopAlarmEdge).Box(shop)
	local inside = Vector3.new(box.CFrame.X, box.CFrame.Y, box.CFrame.Z)
	local t0 = os.clock()
	local pace = RealRun.Heartbeat:Connect(function() local a = (os.clock() - t0) * 1.6 held = CFrame.new(inside + Vector3.new(6 * math.cos(a), 0, 6 * math.sin(a))) end)
	o.tiptoe = { waitFor(1.5, function() return now() == "TipToe" end) or 9, 0, 0 }
	during(3, function() if now() == "TipToe" then o.tiptoe[2] += 1 else o.tiptoe[3] += 1 end end)
	local alarm = shop.Alarm
	FX.Play("Siren", alarm, { duration = 2.5 })
	o.alarmed = { #FX.AlarmedShops(), waitFor(1, function() return now() ~= "TipToe" end) or 9 }
	pace:Disconnect()
	held = CFrame.new(SPOT)
	during(3.5)
	-- a queda alta: rola uma vez, com a cabeça passando por baixo, sem entrar no chão
	local function fall(high)
		local y, v, landed, rolled, low, upside = high, 0, nil, 0, 9, 9
		held = CFrame.new(SPOT + Vector3.new(0, high, 0))
		during(0.4)
		local seen, last = 0, nil
		during(2.6, function()
			local dt = 1 / 60
			if y > 0 then v -= 196.2 * dt y = math.max(0, y + v * dt) held = CFrame.new(SPOT + Vector3.new(0, y, 0)) if y == 0 then landed = os.clock() end end
			local act = now()
			if act == "RollLand" then
				if last ~= act then seen += 1 end
				rolled = os.clock() - (landed or os.clock())
				if rolled > 0.08 then
					local at = bodyNow(me)
					upside = math.min(upside, at.Head.Position.Y - at.LowerTorso.Position.Y)
					for _, p in me:GetChildren() do
						if p:IsA("BasePart") and p ~= root then
							local s, r = p.Size / 2, at[p.Name]
							low = math.min(low, r.Y - math.abs(r.RightVector.Y) * s.X - math.abs(r.UpVector.Y) * s.Y - math.abs(r.LookVector.Y) * s.Z - (SPOT.Y - tall))
						end
					end
				end
			end
			last = act
		end)
		return { seen, rolled, low, upside }
	end
	o.high, o.low = fall(40), fall(9)
	-- os outros jogadores perto também; longe, ou com gráficos baixos, não
	thief.HumanoidRootPart.Anchored = true
	thief:PivotTo(CFrame.new(HOME + Vector3.new(8, 3, 60)))
	look(CFrame.lookAt(SPOT + Vector3.new(0, 4, -14), SPOT))
	o.friend = waitFor(5, function() return LiveBody.Of(friend) ~= nil end) or 9
	attributes:SetAttribute("LowGfx", true)
	during(0.3)
	o.friendLow = LiveBody.Of(friend) == nil
	attributes:SetAttribute("LowGfx", nil)
	look(CFrame.lookAt(SPOT + Vector3.new(0, 4, -200), SPOT))
	during(0.3)
	o.friendFar = 0
	during(2, function() if LiveBody.Of(friend) then o.friendFar += 1 end end)
	thief:PivotTo(CFrame.new(HOME + Vector3.new(0, 3, -400))) -- ele vai embora: o maço dele não conta no "nada sobra" desta pessoa
	look(CFrame.lookAt(SPOT + Vector3.new(0, 4, -14), SPOT))
	-- treinando na esteira: nada
	local plot, anchors = newPlot({ House = 1, Fence = 0, Farm = 1, Pistons = { Madeira = 1 }, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })
	held = CFrame.new(anchors.Treadmill.WorldPosition + Vector3.new(0, tall + 1, 0))
	o.training = 0
	during(0.4)
	during(2.4, function() if now() then o.training += 1 end end)
	hold:Disconnect()
	root.Anchored = true
	me:PivotTo(CFrame.new(SPOT))
	L.After, L.Gap = after, gap
	during(0.5)
	o.left = { now() == nil, next(props()) == nil }
end)
"""

CHEER = r"""
part("entrega", function(o)
	local Cheer = require(Client.Cheer)
	local K = Config.Cheer
	local root = me.HumanoidRootPart
	local tall = root.Size.Y / 2 + me.Humanoid.HipHeight
	local SPOT = HOME + Vector3.new(0, tall, 60)
	for _, name in { "Carrying", "Knocked", "Skate", "Hidden" } do me:SetAttribute(name, nil) end
	attributes:SetAttribute("Chased", nil)
	root.Anchored = true
	me:PivotTo(CFrame.new(SPOT))
	look(CFrame.lookAt(SPOT + Vector3.new(0, 4, -14), SPOT))
	local soil = SPOT.Y - tall
	local restHead = bodyNow(me).Head.Position.Y
	local function party(data, seconds, fn)
		table.clear(sounds)
		local row = { head = { 99, -99 }, hand = -99, notes = 0, prop = 0, gap = 0, busy = 0, toss = 0 }
		task.spawn(Cheer.On.Delivered, data)
		local t0 = os.clock()
		during(seconds, function(t)
			if fn then fn(t) end
			if BodyAnim.Busy(me) then row.busy = t end
			local at = bodyNow(me)
			row.head = { math.min(row.head[1], at.Head.Position.Y - restHead), math.max(row.head[2], at.Head.Position.Y - restHead) }
			row.hand = math.max(row.hand, at.RightHand.Position.Y - at.Head.Position.Y)
			row.notes = math.max(row.notes, fxCount("SceneNote"))
			local thing = FX.Folder():FindFirstChild("CheerProp")
			if thing then
				row.prop += 1
				local gap = (thing:GetPivot().Position - me.RightHand.Position).Magnitude
				if t < 2.3 and t > 0.15 then row.gap = math.max(row.gap, gap) else row.toss = math.max(row.toss, gap) end
			end
		end)
		row.sounds, row.left = table.clone(sounds), { fxCount("SceneNote"), fxCount("CheerProp"), fxCount("SceneRing") }
		return row
	end
	o.tiers = { party({ amount = 35 }, 3.4), party({ amount = 300 }, 3.6), party({ amount = 5000 }, 3.4), party({ amount = 40000 }, 5) }
	o.rare = party({ amount = 60, rarity = "Lendario" }, 5).prop
	-- o malote ainda na mão quando o aviso chega: espera sair
	me:SetAttribute("Carrying", 500)
	local began
	local row = party({ amount = 35 }, 2.6, function(t) if t > 0.5 and me:GetAttribute("Carrying") then me:SetAttribute("Carrying", nil) end if not began and BodyAnim.Busy(me) and not me:GetAttribute("Carrying") and fxCount("SceneNote") > 0 then began = t end end)
	o.waited = began
	during(1.6)
	-- fugindo, derrubado, de skate ou com menos movimento: nada
	o.never = {}
	for name, set in { fugindo = function(v) attributes:SetAttribute("Chased", v) end, nocaute = function(v) me:SetAttribute("Knocked", v) end, skate = function(v) me:SetAttribute("Skate", v and "Comum") end, calmo = function(v) attributes:SetAttribute("LessMotion", v) end } do
		set(true)
		local r2 = party({ amount = 40000 }, 2.4)
		set(nil)
		table.insert(o.never, { name, r2.notes, r2.prop })
		during(0.8)
	end
	-- apanhou no meio da dancinha: acaba na hora
	local cutAt
	party({ amount = 40000 }, 3, function(t) if t > 1 and not cutAt then cutAt = t me:SetAttribute("Knocked", true) end if cutAt and t > cutAt + 0.1 and FX.Folder():FindFirstChild("CheerProp") then o.lateProp = t - cutAt end end)
	me:SetAttribute("Knocked", nil)
	during(0.6)
	-- os outros: quem está embaixo do dinheiro dá o soco no ar
	thief.HumanoidRootPart.Anchored = true
	thief:PivotTo(CFrame.new(HOME + Vector3.new(20, 3, 60)))
	o.other = { Cheer.Other(HOME + Vector3.new(60, 3, 60)), Cheer.Other(HOME + Vector3.new(20, 3, 60)) }
	local up = -99
	during(1.2, function() local at = bodyNow(thief) up = math.max(up, at["Right Arm"].Position.Y - at.Torso.Position.Y) end)
	o.other[3] = up
	attributes:SetAttribute("LowGfx", true)
	o.other[4] = Cheer.Other(HOME + Vector3.new(20, 3, 60))
	attributes:SetAttribute("LowGfx", nil)
	during(0.5)
	o.left = { fxCount("SceneNote"), fxCount("CheerProp") }
end)
"""

ZONE = r"""
part("zona", function(o)
	local ZoneTitle = require(Client.ZoneTitle)
	local Z = Config.ZoneTitle
	local root = me.HumanoidRootPart
	root.Anchored = true
	me:PivotTo(CFrame.new(HOME + Vector3.new(0, root.Size.Y / 2 + me.Humanoid.HipHeight, 60)))
	for _, name in { "Carrying", "Knocked", "Skate", "Hidden" } do me:SetAttribute(name, nil) end
	attributes:SetAttribute("Chased", nil)
	_G.Tela.Zone = 0
	camera.CameraType = Enum.CameraType.Custom -- a do jogo: sozinha, esta parte começava com a do servidor (Fixed)
	task.spawn(ZoneTitle.Start)
	local function watch(zone, seconds)
		_G.Tela.Zone = zone
		local row = { from = nil, to = nil, texts = {}, cam = camera.CameraType.Name }
		during(seconds, function(t)
			local gui = playerGui:FindFirstChild("AvenidaZoneTitle")
			if gui then
				row.from = row.from or t
				row.to = t
				if camera.CameraType ~= Enum.CameraType.Custom then row.cam = camera.CameraType.Name end
				if #row.texts == 0 then for _, d in gui:GetDescendants() do if d:IsA("TextLabel") then table.insert(row.texts, d.Text) end if d:IsA("GuiObject") and d.Active then row.active = true end end end
			end
		end)
		return row
	end
	o.first = watch(1, 3.4)
	watch(0, 0.8)
	o.again = watch(1, 2)
	attributes:SetAttribute("Chased", true)
	o.chased = watch(2, 1.6)
	attributes:SetAttribute("Chased", nil)
	o.after = watch(2, 3.2)
	o.unknown = watch(7, 1)
	_G.Tela.Zone = 0
	-- as abertas, nas duas línguas e nos seis tamanhos: cabe na tela, letra no tamanho mínimo
	o.fit, o.small = {}, {}
	for _, lang in { "pt", "en" } do
		Locale.Set(lang)
		for _, size in SIZES do
			view = Vector2.new(size[2], size[3])
			for zone = 1, Config.Map.ActiveZones do
				local gui = Instance.new("ScreenGui")
				gui.Name, gui.Parent = "ZoneStudy", playerGui
				local box = ZoneTitle.Build(gui, zone)
				local k = box.Fit.Scale
				local wide, high = box.Size.X.Offset * k, 210 * k
				local y = box.Position.Y.Scale * size[3]
				if wide > size[2] + 1 or y - high / 2 < 0 or y + high / 2 > size[3] * 0.72 then table.insert(o.fit, { lang, size[1], zone, wide, y, high }) end
				for _, d in gui:GetDescendants() do
					if d:IsA("TextLabel") then
						local s = TextService:GetTextSize(d.Text, 22, d.Font, Vector2.new(4000, 100))
						local room = if d.Name == "Joke" then box.Paper.Size.X.Offset - 32 else box.Size.X.Offset
						if s.X > room then table.insert(o.small, { lang, zone, d.Name, s.X }) end
					end
				end
				if lang == "pt" and (size[1] == "janela" or size[1] == "celular") then shot("zona_" .. size[1] .. "_" .. zone, gui) end
				if lang == "en" and size[1] == "janela" then shot("zona_en_" .. zone, gui) end
				gui:Destroy()
			end
		end
	end
	Locale.Set("pt")
	view = Vector2.new(1280, 720)
end)
"""

PARTS = [("base", BASEUP), ("foto", MUG), ("cofre", VAULT), ("povo", CROWD), ("vivo", LIVE), ("entrega", CHEER), ("zona", ZONE)]


def check_base(b, row):
    row(not b.get("err") and b.get("hooked"), f"base: a festa roda sem erro {b.get('err') or ''}")
    for key, name, film in (("n2", "nível 2 (o presente da primeira entrega)", True), ("n3", "nível 3", True), ("n4", "nível 4 (Pedra)", True), ("n5", "nível 5", True), ("n6", "nível 6", True), ("n7", "nível 7 (Ferro)", True)):
        x = b.get(key) or {}
        row(x.get("ok") and x.get("high", 0) > 20 and x.get("hiddenAll") and x.get("left") == 0 and x.get("rigsLeft") == 0 and x.get("notes", 0) > 10 and 1.2 < (x.get("time") or 0) < (4.6 if key == "n2" else 3.4),
            f"base: {name} cai do alto e a de verdade aparece no fim ({x})")
        row((x.get("scriptable", 0) > 20 and x.get("moved", 0) > 5) == film and x.get("custom"), f"base: {name} {'com' if film else 'sem'} câmera, e a câmera volta")
        row(abs(x.get("side", 180)) < 60, f"base: {name} é filmado de frente, com o portão e a porta à vista ({x.get('side')} graus)")
    row(b.get("notesLeft") == 0, f"base: as notas somem ({b.get('notesLeft')})")
    x = b.get("refused") or {}
    row(x.get("ok") is False and x.get("left") == 0 and x.get("rigsLeft") == 0 and x.get("notes") == 0, f"base: compra recusada não faz festa nem deixa nada ({x})")
    w = b.get("waited") or [0, 0]
    x = b.get("panel") or {}
    row(b.get("covered") is False and x.get("scriptable", 0) > 20 and x.get("custom") and x.get("left") == 0, f"base: com o painel aberto, a festa filmada o fecha antes de começar ({b.get('covered')}, {x.get('scriptable')})")
    row(len(w) == 2 and w[1] > w[0] >= 1.5, f"base: e sem câmera (perseguido) ela espera a pessoa fechar ({w})")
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
    h, w = b.get("hall") or [0, 0, 9, 9, "", 99], b.get("home") or [None, None, 9]
    row(b.get("nothing") is True and h[0] > 100 and h[1] > 5 and h[2] < 1e-3 and h[3] == 0 and 1 < h[5] < 8, f"cofre: com a casa por dentro, o do salão abre igual ({h[0]:.0f} graus, luz {h[1]:.1f}, a {h[5]:.1f} studs do meio dele)")
    row(w[1] is False and w[2] == 0, f"cofre: o dono dentro da própria casa não vê TV, e a câmera não sai de lá ({w})")
    row((b.get("slowest") or 1) < 0.02, f"cofre: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_povo(b, row):
    row(not b.get("err"), f"povo: monta sem erro {b.get('err') or ''}")
    shops = b.get("shops") or []
    bad = [s for s in shops if not s.get("ok") or not 1.4 < s.get("over", -9) < 4 or s.get("hands", -9) < 0.3 or s.get("faces", -1) < 0.9 or s.get("behind", -9) < 1.4 or s.get("inside")]
    row(len(shops) in (10, 16) and not bad, f"povo: em cada uma das {len(shops)} lojas o atendente aparece atrás do balcão, de mãos para o alto, olhando para a porta {bad}")
    row(b.get("crates") == 9 and b.get("left") == [0, 0, 0], f"povo: engradados só nas lojas grandes (um no Quiosque, dois nas outras), e tudo some ({b.get('crates')}, {b.get('left')})")
    row(b.get("early") == 0 and (b.get("clerkAt") or 0) > (b.get("freed") or 9), f"povo: espera a cena do roubo acabar ({b.get('freed')} -> {b.get('clerkAt')})")
    row(b.get("arms", -9) > 0.8 and b.get("armsAfter", 9) < 0.5, f"povo: quem foge corre de braço para cima, e abaixa quando para ({b.get('arms')} / {b.get('armsAfter')})")
    row(0.6 < b.get("jump", 0) < 1.4 and b.get("catJump") == 0, f"povo: o cachorro pula latindo, o gato não ({b.get('jump')} / {b.get('catJump')})")
    pops = [(k, round(t, 1)) for k, t in b.get("pops") or []]
    row([k for k, _ in pops[:5]] == ["Susto", "Bravo", "Celular", "Grito", "Grito"],
        f"povo: o susto de quem passa, o cachorro bravo, o celular quando levam o Lendário ({b.get('rare')}), o grito do atendente e o de quem corre ({pops})")
    row(b.get("two") == 1 and pops and all(y[1] - x[1] >= 6 for x, y in zip(pops, pops[1:])), f"povo: um desenhinho de cada vez na tela, com 6 s ou mais entre dois ({b.get('two')})")
    row(b.get("words") == 0, f"povo: nenhum texto em cima de quem passa, do atendente, do pasteleiro nem do cachorro ({b.get('words')})")
    row(b.get("blank") == [False, 0], f"povo: sem o ID da imagem não aparece nada ({b.get('blank')})")
    row(b.get("after") == [0, 0, 0, 0], f"povo: tudo some ({b.get('after')})")
    row(b.get("farAway") == [0, 0] and b.get("running", [0, 1])[1] == 0 and b.get("repeated", [9])[0] <= 1, f"povo: longe nada acontece, e quem está fugindo não vê desenhinho ({b.get('farAway')} {b.get('running')} {b.get('repeated')})")
    row(b.get("low") is False and (b.get("still") or 0) > 1.4, f"povo: gráficos baixos sem atendente; menos movimento, ele já aparece de pé ({b.get('still')})")
    c = b.get("cook") or [9, -9, 9]
    row(c[0] == 0 and c[1] > 0 and c[2] < 0.3, f"povo: na Pastelaria ninguém novo; o pasteleiro levanta os braços e as pernas seguem livres ({c})")
    row(b.get("end_") == [0, 0, 0], f"povo: nada sobra no fim ({b.get('end_')})")
    row((b.get("slowest") or 1) < 0.02, f"povo: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_vivo(b, row):
    row(not b.get("err"), f"vivo: monta sem erro {b.get('err') or ''}")
    acts = b.get("acts") or {}
    row(set(acts) == {"CountCash", "CoinFlip", "LookAround"}, f"vivo: parado, conta notas, joga moeda e olha para os lados ({acts})")
    coin = b.get("coin") or [0, 99]
    row(b.get("mixed", 99) <= 2 and coin[0] > 2.4 and coin[1] < 0.9 and 0 < b.get("wad", 9) < 0.8, f"vivo: a moeda sai e volta na mão, o maço fica na esquerda, nada sobra ({b.get('mixed')}, {coin}, {b.get('wad')})")
    bad = [s for s in b.get("stops") or [[None]] if len(s) < 5 or not s[1] or s[2] > 0.3 or s[3] or not s[4]]
    row(len(b.get("stops") or []) == 7 and not bad, f"vivo: malote, nocaute, skate, esconderijo, perseguição, corpo preso e menos movimento param na hora {bad}")
    row(b.get("punch", 9) < 0.3 and b.get("walk", 9) < 0.4 and b.get("walking") == "nada", f"vivo: golpe e passo param na hora ({b.get('punch')}, {b.get('walk')}, {b.get('walking')})")
    row(set(b.get("armed") or {}) == {"LookAround"}, f"vivo: com o taco na mão só olha para os lados ({b.get('armed')})")
    w = b.get("winded") or [9, 9, "", True]
    row(w[0] < 0.4 and w[1] < 1.1 and w[2] == "Winded" and w[3] is False, f"vivo: sem fôlego, mãos no joelho até ele voltar ({w})")
    tip = b.get("tiptoe") or [9, 0, 9]
    row(tip[0] < 1 and tip[1] > 20 * max(1, tip[2]) and (b.get("alarmed") or [0, 9])[0] == 1 and b["alarmed"][1] < 0.4, f"vivo: ponta dos pés dentro da loja, e o alarme acaba com ela ({tip}, {b.get('alarmed')})")
    high, low = b.get("high") or [0, 0, -9, 9], b.get("low") or [9]
    row(high[0] == 1 and 0.6 < high[1] < 1 and high[2] > -0.45 and high[3] < -0.4 and low[0] == 0, f"vivo: queda alta rola uma vez, de cabeça para baixo e sem entrar no chão; a baixa não ({high}, {low})")
    row(b.get("friend", 9) < 5 and b.get("friendLow") is True and b.get("friendFar") == 0, f"vivo: os outros perto também; longe ou com gráficos baixos, não ({b.get('friend')}, {b.get('friendLow')}, {b.get('friendFar')})")
    row(b.get("training") == 0 and b.get("left") == [True, True], f"vivo: treinando, nada; e nada sobra ({b.get('training')}, {b.get('left')})")
    row((b.get("slowest") or 1) < 0.02, f"vivo: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_entrega(b, row):
    row(not b.get("err"), f"entrega: monta sem erro {b.get('err') or ''}")
    t = b.get("tiers") or [{}] * 4
    row(all(x.get("notes", 0) > 0 and 0.7 < x.get("busy", 0) < 4.4 and x.get("sounds") for x in t), f"entrega: cada valor tem a sua festa, com notas e som ({[(x.get('notes'), x.get('busy'), x.get('sounds')) for x in t]})")
    row(t[0].get("head", [0, 0])[1] > 0.6 and t[0].get("hand", 0) > 0.5, f"entrega: pequena, o pulo com o soco no ar ({t[0].get('head')}, {t[0].get('hand')})")
    row(t[1].get("hand", -9) > 0 and t[1].get("notes", 0) > t[0].get("notes", 0), f"entrega: boa, a chuva de notas de braços abertos ({t[1].get('hand')}, {t[1].get('notes')})")
    row(t[2].get("head", [0, 0])[0] < -1.2, f"entrega: grande, o escorregão de joelho ({t[2].get('head')})")
    row(t[3].get("prop", 0) > 20 and 0 < t[3].get("gap", 9) < 1.4 and t[3].get("toss", 0) > 3, f"entrega: de cinema, a dancinha com o chinelo na mão, e ele voa no fim ({t[3].get('prop')}, {t[3].get('gap')}, {t[3].get('toss')})")
    row(all(x.get("left") == [0, 0, 0] for x in t) and b.get("left") == [0, 0], f"entrega: nada sobra ({[x.get('left') for x in t]}, {b.get('left')})")
    row(b.get("rare", 0) > 20, f"entrega: item lendário barato também ganha a dancinha ({b.get('rare')})")
    row(0.5 < (b.get("waited") or 0) < 1.2, f"entrega: espera o malote sair da mão ({b.get('waited')})")
    row(len(b.get("never") or []) == 4 and all(n[1] == 0 and n[2] == 0 for n in b["never"]), f"entrega: fugindo, derrubado, de skate ou com menos movimento, nada ({b.get('never')})")
    row(not b.get("lateProp"), f"entrega: apanhou no meio, acaba na hora ({b.get('lateProp')})")
    other = b.get("other") or [True, False, -9, True]
    row(other[0] is False and other[1] is True and other[2] > 0.85 and other[3] is False, f"entrega: a dos outros é o soco no ar, só de quem está embaixo do dinheiro ({other})")
    row((b.get("slowest") or 1) < 0.02, f"entrega: o quadro mais pesado levou {1000 * (b.get('slowest') or 0):.1f} ms")


def check_zona(b, row):
    row(not b.get("err"), f"zona: monta sem erro {b.get('err') or ''}")
    f = b.get("first") or {}
    row((f.get("from") or 9) < 0.8 and 1.7 < (f.get("to") or 0) - (f.get("from") or 0) < 2.3, f"zona: aparece ao entrar e fica cerca de 2 s ({f.get('from')} a {f.get('to')})")
    row((f.get("texts") or [""])[0] == "BAIRRO" and len(f.get("texts") or []) == 2 and not f.get("active") and f.get("cam") == "Custom", f"zona: nome e frase, sem pegar toque nem câmera ({f.get('texts')}, {f.get('cam')})")
    row(not (b.get("again") or {"from": 1}).get("from") and not (b.get("unknown") or {"from": 1}).get("from"), "zona: uma vez por visita, e zona fechada não tem nome")
    a = b.get("after") or {}
    row(not (b.get("chased") or {"from": 1}).get("from") and (a.get("from") or 9) < 0.8 and len(a.get("texts", [])) == 3, f"zona: fugindo não aparece, e espera a pessoa ficar em paz ({a.get('texts')})")
    row(b.get("fit") == [] or b.get("fit") == {}, f"zona: cabe nos seis tamanhos de tela ({b.get('fit')})")
    row(b.get("small") == [] or b.get("small") == {}, f"zona: nenhuma letra fica menor que 22 ({b.get('small')})")


CHECKS = {"base": check_base, "foto": check_foto, "cofre": check_cofre, "povo": check_povo, "vivo": check_vivo, "entrega": check_entrega, "zona": check_zona}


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
    global only
    if "--script" in sys.argv:
        print(build())
        return 0
    shots, lines, bad = {}, [], 0
    for turn in ([only] if only else TURNS):
        only = turn
        result = game_check.run_one(f"das cenas curtas ({turn})", build(), "240s")
        if result is None:
            return 1
        shots.update(result.get("shots") or {})
        rows, wrong = check(result)
        lines, bad = lines + rows, bad + wrong
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": shots}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
