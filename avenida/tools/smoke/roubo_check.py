#!/usr/bin/env python3
"""
Confere as cenas do roubo num servidor do Roblox de verdade, num boneco R15 criado pelo Roblox: o caixa das dez lojas e, nas vitrines do mapa
publicado, um item de cada jeito de roubar (Shared/RobItems), com a câmera medida nos 41 lugares. E o gesto de cada botão que se segura (RobHands):
começa na hora, as mãos do boneco de verdade caem onde a conta manda, encosta na coisa, e para quando o dedo sobe.

    python3 avenida/tools/smoke/roubo_check.py                # confere
    python3 avenida/tools/smoke/roubo_check.py --itens        # só as vitrines
    python3 avenida/tools/smoke/roubo_check.py --gestos       # só os gestos
    python3 avenida/tools/smoke/roubo_check.py --dump r.json  # também grava os números medidos

Os módulos são os de avenida/src (RobberyFX, RobHands, RobGestures, RobStage, RobCase, RobberyScene, RobPose, RobMoney, RobActs, BodyAnim, FX, Cutscenes, PromptFilter, PromptUI).
O caixa é um dublê com os nomes e os lugares das peças do modelo do Blender (models.json), e o modelo de cada item uma caixa do tamanho dele; o
que só existe na tela de um jogador (ele, o quadro
de física e o de desenho, o dedo) também. Não exercitado: como fica na tela, o som, um celular, e o que o Roblox faz com o prompt quando a
câmera se mexe.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "ClipCook", "FX", "Alarm", "ZoneLight", "NightLights", "Opening", "CopLights", "Cutscenes", "PromptFilter", "PromptUI", "Wayfinder",
           "RobCase", "ShineFX", "RobStage", "RobberyScene", "RobHands", "RobberyFX", "VaultLock")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def client_source(name):
    text = screens_check.client_source(name)
    if name == "PromptUI":
        text = screens_check.swap(text, "root.InputBegan:Connect(", "_G.Tela.Down(root, ", name)
        text = screens_check.swap(text, "ContentProvider:GetAssetFetchStatus(id)", "Enum.AssetFetchStatus.None", name)
    if name == "RobberyFX":  # sem a física, o chão de um boneco é sempre Air
        text = screens_check.swap(text, "humanoid.FloorMaterial == Enum.Material.Air", "_G.Tela.Air", name)
    if name == "RobHands":
        text = screens_check.swap(text, "humanoid.FloorMaterial ~= Enum.Material.Air", "not _G.Tela.Air", name)
    return text


def caixa():
    """O caixa: o nome, o lugar e o tamanho aproximado de cada peça do modelo do Blender."""
    with open(MODELS, encoding="utf-8") as f:
        row = next(m for m in json.load(f) if m["name"] == "Caixa")
    return "local CAIXA: any = { " + ", ".join(f'{{ "{n}", {x}, {y}, {z} }}' for n, (x, y, z) in row["part_centers"].items()) + " }"


def itens():
    """Os itens das vitrines: o meio e o tamanho do desenho de cada um (sem a peça Pivot, na origem)."""
    with open(os.path.join(game_check.SRC, "ReplicatedStorage", "Shared", "LootSpots.luau"), encoding="utf-8") as f:
        big = set(re.findall(r'Item = "(\w+)"', f.read()))
    with open(os.path.join(game_check.SRC, "ReplicatedStorage", "Shared", "SmallLootSpots.luau"), encoding="utf-8") as f:
        small = set(re.findall(r'Item = "(\w+)"', f.read()))
    rows = []
    with open(MODELS, encoding="utf-8") as f:
        for m in json.load(f):
            if m["name"] in small or m["name"][4:] in big and m["name"].startswith("Item"):
                low = [m["min"][0], 0.0 if m["name"] in small else 0.3, m["min"][2]]
                rows.append('{ "%s", %s, %s }' % (m["name"], ", ".join("%.3f" % ((a + b) / 2) for a, b in zip(low, m["max"])), ", ".join("%.3f" % (b - a) for a, b in zip(low, m["max"]))))
    return "local ITENS: any = { " + ", ".join(rows) + " }"


def build_script(part, real=False):
    return "\n".join([
        "local REAL = " + ("true" if real else "false") + " -- as lojas do mapa publicado, em vez dos dublês",
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = {}",
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        caixa(), itens(), museum_check.HEAD, HEAD, OPEN_REAL if real else OPEN, part, TAIL,
    ])


HEAD = r"""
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
	return s
end
local RealRun = game:GetService("RunService")
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local place = Instance.new("Folder")
place.Name, place.Parent = "RouboStage", Workspace
local HOME = Vector3.new(0, 900, 0)
local ORDER = { "Pastelaria", "Quiosque", "Posto", "Eletronicos", "Joalheria", "Padaria", "Sorveteria", "Brinquedos", "Arcade", "Relojoaria" }
local BIG = { Pastelaria = 2, Quiosque = 1.5, Posto = 2, Eletronicos = 2, Joalheria = 2 }
local function rig(kind, at, look)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType[kind])
	m.Parent = place
	m.HumanoidRootPart.Anchored = true
	local feet = if kind == "R6" then 3 else m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight
	m:PivotTo(CFrame.lookAt(at + Vector3.new(0, feet, 0), at + Vector3.new(0, feet, 0) + look))
	return m
end
-- as lojas: uma ao lado da outra; o caixa em cima do balcão, a frente dele para -Z
local shops = Instance.new("Folder")
shops.Name = "Shops"
local oldShops, oldSmall = Workspace:FindFirstChild("Shops"), Workspace:FindFirstChild("SmallShops")
local small = Instance.new("Folder")
if not REAL then
	if oldShops then oldShops.Parent = nil end
	if oldSmall then oldSmall.Parent = nil end
	small.Name, small.Parent = "SmallShops", Workspace
end
local built = {}
local function build(id, at)
	local k = BIG[id] or 0.7
	local model = Instance.new("Model")
	model.Name = id
	model:SetAttribute("ShopId", id)
	local reg = Instance.new("Part")
	reg.Name, reg.Anchored, reg.Transparency, reg.Size = "Register", true, 1, Vector3.new(4, 2.28, 2.5) * k
	local base = at + Vector3.new(0, if BIG[id] then 3.15 * k else 3.2, 0)
	reg.CFrame = CFrame.new(base + Vector3.new(0, reg.Size.Y / 2, 0))
	reg:SetAttribute("ShopId", id) reg:SetAttribute("HeldBy", 0)
	local prompt = Instance.new("ProximityPrompt")
	prompt.HoldDuration = (require(ReplicatedStorage.Shared.ShopBook) :: any).Find(id).Hold
	prompt:SetAttribute("For", "All")
	prompt.Parent = reg
	reg.Parent = model
	local caixa = Instance.new("Model")
	caixa.Name = "Caixa3D"
	for _, row in CAIXA do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.Size = row[1], true, false, Vector3.one * 0.3 * k
		p.CFrame = CFrame.new(base) * CFrame.new(Vector3.new(row[2], row[3] + 1.1, row[4]) * k) * CFrame.Angles(0.3, 0.2, 0.1)
		p.Parent = caixa
	end
	caixa.WorldPivot = CFrame.new(base + Vector3.new(0, 1.6 * k, 0))
	caixa:SetAttribute("Scale", k)
	caixa.Parent = model
	model.Parent = if BIG[id] then shops else small
	built[id] = { model = model, reg = reg, prompt = prompt, caixa = caixa, k = k, frame = CFrame.new(base), floor = at, hold = prompt.HoldDuration }
	return built[id]
end
for i, id in ORDER do build(id, HOME + Vector3.new((i - 1) * 40, 0, 0)) end
if not REAL then shops.Parent = Workspace end

-- quem joga: eu e dez amigos
local attrs = {}
local function fakePlayer(id, body)
	local f = Instance.new("Folder")
	attrs[id] = f
	return { Character = body, UserId = id, Name = "P" .. id, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return f:GetAttribute(k) end, SetAttribute = function(_, k, v) f:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return f:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return playerGui end, FindFirstChild = function(_, k) if k == "Hands" then return f:FindFirstChild(k) end return playerGui end, Parent = place }
end
local function before(id) local b = built[id] return b.floor + Vector3.new(4.5 * b.k / 2, 0, -3.2 * b.k - 0.6), Vector3.new(-0.5, 0, 0.87) end
local at, look = before("Pastelaria")
local me = rig("R15", at, look)
me.HumanoidRootPart.Anchored = false
local people = { fakePlayer(1, me) }
for i = 2, 10 do
	local a, l = before(ORDER[i])
	people[i] = fakePlayer(i, rig("R15", a, l))
end
people[11] = fakePlayer(11, rig("R6", before("Pastelaria")))
local steps = {}
local frame, pre = signal(), signal()
_G.Tela = {
	Players = { LocalPlayer = people[1], GetPlayers = function() return people end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) for _, p in people do if p.Character == m then return p end end return nil end,
		GetPlayerByUserId = function(_, id) return people[id] end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end,
		GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		WindowFocusReleased = signal(), Down = false, IsKeyDown = function() return _G.Tela.UserInputService.Down end, IsGamepadButtonDown = function() return false end,
		GetStringForKeyCode = function() return "E" end, GetImageForKeyCode = function() return "" end,
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	ProximityPromptService = { PromptShown = signal(), PromptHidden = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptTriggered = signal() },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	RunService = { RenderStepped = frame, PreSimulation = pre, PreRender = signal(), Heartbeat = RealRun.Heartbeat, IsClient = function() return true end,
		BindToRenderStep = function(_, name, order, fn) steps[name] = { order = order, fn = fn } end, UnbindFromRenderStep = function(_, name) steps[name] = nil end },
	Down = function() end,
}
local PPS = _G.Tela.ProximityPromptService
local cost, frames, worst = 0, 0, 0
local pump = RealRun.Heartbeat:Connect(function(dt)
	local t0 = os.clock()
	pre:Fire(dt)
	local spent = os.clock() - t0
	cost += spent frames += 1 worst = math.max(worst, spent)
	local list = {}
	for _, s in steps do table.insert(list, s) end
	table.sort(list, function(a, b) return a.order < b.order end)
	for _, s in list do s.fn(dt) end
	frame:Fire(dt)
end)
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera
camera = Workspace.CurrentCamera

local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
require(Shared.Locale).Set("pt")
local Config = require(Shared.Config)
Config.Loot.Shine.Ouro.Chance, Config.Loot.Shine.ArcoIris.Chance = 0, 0 -- sem sorte aqui: o preço esperado é o normal (o sorteio é do dourados_check)
local S = Config.RobberyFX.Scene
local UIKit = require(Client.UIKit)
local press = setmetatable({}, { __mode = "k" })
local realButton = UIKit.button
UIKit.button = function(props, text, fn)
	local b, t = realButton(props, text, fn)
	press[b] = fn
	return b, t
end
local FX = require(Client.FX)
local heard = {}
local realSound = FX.Sound
FX.Sound = function(name, ...) heard[name] = (heard[name] or 0) + 1 return realSound(name, ...) end
local RobStage = require(Client.RobStage)
local stages, gestures, planTime = {}, {}, {} -- gestures: o gesto no lugar, sem cena (RobHands)
local realPlay = RobStage.Play
RobStage.Play = function(spec)
	local t0 = os.clock()
	local s = realPlay(spec)
	if spec.stay then
		table.insert(gestures, s)
		return s
	end
	planTime[spec.act] = (os.clock() - t0) * 1000
	table.insert(stages, s)
	return s
end
local RobActs = require(Shared.RobActs)
local RobberyFX = require(Client.RobberyFX)
local Filter, PromptUI = require(Client.PromptFilter), require(Client.PromptUI)

local function restOf(b) local list = {} for _, p in b.caixa:GetChildren() do list[p] = p.CFrame end return list end
local function moved(b, rest) local far = 0 for p, cf in rest do far = math.max(far, (p.CFrame.Position - cf.Position).Magnitude, select(2, (cf:Inverse() * p.CFrame):ToAxisAngle())) end return far end
local function bent(m)
	local sum = 0
	for _, j in m:GetDescendants() do
		if j:IsA("Motor6D") or j:IsA("AnimationConstraint") then local _, a = j.Transform:ToAxisAngle() sum += math.deg(math.abs(a)) + j.Transform.Position.Magnitude * 10 end
	end
	return sum
end
-- onde as juntas põem cada peça do boneco (sem a física, o servidor não leva as peças; a conta é a da junta, a antiga e a nova)
local function bodyNow(m)
	local at, joints = { [m.HumanoidRootPart] = m.HumanoidRootPart.CFrame }, {}
	for _, j in m:GetDescendants() do
		if j:IsA("Motor6D") then
			table.insert(joints, { j.Part0, j.Part1, j.C0, j.Transform, j.C1 })
		elseif j:IsA("AnimationConstraint") then
			table.insert(joints, { j.Attachment0.Parent, j.Attachment1.Parent, j.Attachment0.CFrame, j.Transform, j.Attachment1.CFrame })
			r.newJoints = true
		end
	end
	for _ = 1, 6 do
		for _, j in joints do
			if at[j[1]] and not at[j[2]] then at[j[2]] = at[j[1]] * j[3] * j[4] * j[5]:Inverse() end
		end
	end
	return at
end
-- o quanto o boneco de verdade erra o que a conta pediu: as duas mãos e o tronco
local drawn = 0
local function gap(stage)
	local s = stage and stage.last
	if not s or stage.leaving or stage.over or os.clock() - stage.from < S.In + 0.05 then return 0 end
	local m, worstGap = stage.character, 0
	local at = bodyNow(m)
	if stage.mine then drawn = math.max(drawn, (at[m.UpperTorso].Position - m.HumanoidRootPart.Position).Magnitude) end
	for part, want in { RightHand = s.Palms.R, LeftHand = s.Palms.L, UpperTorso = s.Torso } do
		local far = (stage.frame:ToObjectSpace(at[m[part]]).Position - want.Position).Magnitude
		if far > 0.06 and #(r.off or {}) < 12 then -- o primeiro erro de cada vez: onde e quando
			r.off = r.off or {}
			local phase, t = RobStage.Clock(stage, os.clock())
			table.insert(r.off, { m.Name, part, far, phase, t, os.clock() - stage.from, stage.hold })
		end
		worstGap = math.max(worstGap, far)
	end
	return worstGap
end
local function folderCount(prefix)
	local f, n = Workspace:FindFirstChild(Config.FX.Folder), 0
	for _, d in if f then f:GetChildren() else {} do if string.sub(d.Name, 1, #prefix) == prefix and (not d:IsA("BasePart") or d.Position.Y < 3500) then n += 1 end end
	return n
end
local function view(cf) camera.CameraType, camera.CFrame, camera.FieldOfView = Enum.CameraType.Custom, cf, 70 end
local titles = {}
local function title(filmed) table.insert(titles, { os.clock(), filmed == true }) end
-- o dedo desce no botão e sobe; fired = segurou até o fim: o Roblox avisa que estourou
local function down(prompt) PPS.PromptButtonHoldBegan:Fire(prompt, people[1]) end
local function up(prompt, fired)
	if fired then PPS.PromptTriggered:Fire(prompt, people[1]) end
	PPS.PromptButtonHoldEnded:Fire(prompt, people[1])
end
-- o caixa de uma loja ocupado por alguém: o meu dedo desce e sobe antes de o servidor saber
local function held(id, who)
	if who == 1 then down(built[id].prompt) elseif who == 0 then up(built[id].prompt) end
	built[id].reg:SetAttribute("HeldBy", who)
end
local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
local function idle(m) return until_(5, function() return bent(m) < 0.5 end) end

"""

OPEN = r"""
local ok, err = xpcall(function()
	r.gestures = {}
	local P = built.Pastelaria
	local behind = CFrame.lookAt(me.HumanoidRootPart.Position + Vector3.new(4, 6, -14), me.HumanoidRootPart.Position)
	view(behind)
	local hud = Instance.new("ScreenGui") hud.Name = "AvenidaHud" hud.Parent = playerGui
	-- um item de vitrine ao lado: outro prompt que a câmera podia escolher
	local other = Instance.new("ProximityPrompt") other:SetAttribute("For", "All")
	local shelf = Instance.new("Part") shelf.Anchored = true shelf.CFrame = CFrame.new(P.floor + Vector3.new(6, 3, 2)) shelf.Parent = place other.Parent = shelf
	Filter.Start()
	PromptUI.Start(Filter.SetStyle)
	require(Client.BodyAnim).Start()
	RobberyFX.Start()
	task.wait(0.3)
	r.ready = PromptUI.Ready()
	local home, t0 = me.HumanoidRootPart.CFrame, 0

"""

OPEN_REAL = r"""
local ok, err = xpcall(function()
	-- os modelos dos itens: uma caixa do tamanho do desenho de cada um, com a peça Pivot na origem
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	for _, row in ITENS do
		local m = Instance.new("Model")
		local box, pivot = Instance.new("Part"), Instance.new("Part")
		box.Name, box.Size, box.CFrame, box.Parent = "Corpo", Vector3.new(row[5], row[6], row[7]), CFrame.new(row[2], row[3], row[4]), m
		pivot.Name, pivot.Size, pivot.Parent = "Pivot", Vector3.one * 0.1, m
		m.Name, m.Parent = row[1], models
	end
	-- cada item do mapa: o prompt (no jogo é o servidor que põe) e quem fica na frente dele
	local spots = {}
	for _, home in { Workspace.Shops, Workspace.SmallShops } do
		for _, shop in home:GetChildren() do
			local list = shop:FindFirstChild("LootItems")
			for _, inst in if list then list:GetChildren() else {} do
				local anchor = inst:FindFirstChild("Anchor")
				local prompt = Instance.new("ProximityPrompt")
				prompt.HoldDuration = (require(Shared.Config) :: any).Loot.Hold[inst:GetAttribute("Rarity")] or 0
				prompt:SetAttribute("For", "All")
				prompt.Parent = anchor
				inst:SetAttribute("HeldBy", 0)
				table.insert(spots, { inst = inst, anchor = anchor, prompt = prompt, shop = inst:GetAttribute("ShopId"), slot = inst:GetAttribute("Slot"), rarity = inst:GetAttribute("Rarity"), big = home.Name == "Shops" })
			end
		end
	end
	-- o vidro das vitrines: no jogo é uma malha só por loja, do modelo do interior que o servidor põe (Game/Swaps); aqui, uma peça do tamanho dela
	for _, shop in Workspace.Shops:GetChildren() do
		local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
		for _, spot in spots do
			if spot.inst:IsDescendantOf(shop) then low, high = low:Min(spot.anchor.Position), high:Max(spot.anchor.Position) end
		end
		if high.X > -math.huge then
			local glass = Instance.new("Part")
			glass.Name, glass.Anchored, glass.CanCollide, glass.CanQuery = Config.RobberyFX.Scene.Glass .. "_Glass", true, false, false
			glass.Size, glass.CFrame = high - low + Vector3.new(3.8, 5.2, 3.8), CFrame.new((low + high) / 2 + Vector3.new(0, 1.5, 0))
			glass.Parent = shop
		end
	end
	view(CFrame.new(0, 50, 0))
	local hud = Instance.new("ScreenGui") hud.Name = "AvenidaHud" hud.Parent = playerGui
	Filter.Start()
	PromptUI.Start(Filter.SetStyle)
	require(Client.BodyAnim).Start()
	RobberyFX.Start()
	task.wait(0.3)
"""

ITEMS = r"""
	local RobItems, RobberyScene = require(Shared.RobItems), require(Client.RobberyScene)
	r.styles = {}
	for name, act in RobItems.Acts do if not act.Live then table.insert(r.styles, name) end end -- (o do hacker é ao vivo: hacker_check.py)
	-- 1) a câmera em cada lugar, com a pessoa de cada lado do pedestal em que dá para ficar em pé
	r.places, r.fits, r.tight, r.mirrored, r.turned, r.fitTime = 0, 0, {}, 0, 0, 0
	r.used = 0 -- quantos jeitos algum lugar do mapa usa
	local fit, flipped, used = {}, {}, {}
	for _, spot in spots do
		local act = RobItems.For(spot.shop, spot.rarity)
		if not act then continue end
		if not (act.Live or used[act.Style]) then used[act.Style] = true r.used += 1 end
		for turn = 0, 270, 90 do
			local side = CFrame.Angles(0, math.rad(turn), 0) * Vector3.new(0, 0, if spot.anchor.Position.Z > 0 then -1 else 1)
			local far = if spot.rarity == "Lendario" then 5 else 4
			local stand = spot.anchor.Position + side * far
			local free = true
			for _, part in Workspace:GetPartBoundsInBox(CFrame.new(stand + Vector3.new(0, 0.6, 0)), Vector3.new(1.6, 3.4, 1.6)) do
				if part.CanCollide then free = false end
			end
			if not free or Workspace:Raycast(stand, Vector3.new(0, -7, 0)) == nil then continue end
			r.places += 1
			local frame = RobberyFX.Stand(spot.inst, spot.anchor, stand, act.Far)
			local t1 = os.clock()
			local flip, sides = RobberyScene.Fits(act, frame)
			r.fitTime = math.max(r.fitTime, (os.clock() - t1) * 1000)
			if flip ~= nil then
				r.fits += 1
				if flip then r.mirrored += 1 end
				if next(sides[if flip then 2 else 1].turns) then r.turned += 1 end
				fit[spot] = fit[spot] or { turn, stand }
				if flip then flipped[spot] = flipped[spot] or { turn, stand } end
			else
				table.insert(r.tight, { spot.shop, spot.slot, act.Style, turn, sides[1].worst, sides[1].where, sides[2].worst, sides[2].where })
			end
		end
	end
	r.spots = #spots
	r.covered = 0
	for _ in fit do r.covered += 1 end

	-- 2) um item de cada jeito, o meu primeiro (a cotovelada, com a câmera)
	local function pickOf(style)
		for _, spot in spots do
			local act = RobItems.For(spot.shop, spot.rarity)
			if act and act.Style == style and not act.Live and fit[spot] and not spot.used then
				spot.used = true
				return spot
			end
		end
		return nil
	end
	local function stand(m, spot)
		local at = fit[spot][2]
		local floor = Workspace:Raycast(at, Vector3.new(0, -9, 0), (function() local p = RaycastParams.new() p.FilterDescendantsInstances = { place } return p end)())
		local y = (if floor then floor.Position.Y else at.Y - 4) + m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight
		local look = (spot.anchor.Position - at) * Vector3.new(1, 0, 1)
		m:PivotTo(CFrame.lookAt(Vector3.new(at.X, y, at.Z), Vector3.new(at.X, y, at.Z) + look))
	end
	local function shown(spot)
		local worstHidden = 1
		for _, d in spot.inst:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "Anchor" then worstHidden = math.min(worstHidden, d.LocalTransparencyModifier) end
		end
		return worstHidden
	end
	local function copies() -- os modelos em cena (o item, a outra peça, o vidro)
		local n = 0
		for _, d in FX.Folder():GetChildren() do if d:IsA("Model") then n += 1 end end
		return n
	end
	local function veil(list) -- o vidro da loja em volta do item: quantas peças, e a que menos sumiu
		local least = 1
		for _, part in list do least = math.min(least, part.LocalTransparencyModifier) end
		return { #list, least }
	end
	local function tone() return { Workspace.CurrentCamera:FindFirstChild("RobGrade") ~= nil, playerGui:FindFirstChild("RobShade") ~= nil } end
	local spot = pickOf("Smash")
	stand(me, spot)
	local home = me.HumanoidRootPart.CFrame
	local behind = CFrame.lookAt(home * Vector3.new(2, 4, 9), home.Position)
	view(behind)
	local parts = {}
	local mostFar, most = 0, { Shard = 0, Crack = 0, Seam = 0, Star = 0, Ray = 0 }
	local eyes = {}
	local function watch(stage)
		mostFar = math.max(mostFar, gap(stage))
		for kind, n in most do most[kind] = math.max(n, folderCount("Rob" .. kind)) end
		if stage.filmed then table.insert(eyes, camera.CFrame.Position) end
	end
	down(spot.prompt)
	spot.inst:SetAttribute("HeldBy", 1)
	local t0 = os.clock()
	r.itemStarted = until_(1, function() return #stages > 0 end)
	local mine = stages[1]
	until_(0.3, function() watch(mine) return false end)
	local glass = table.clone(mine.case.veil)
	r.itemMid = { veil = veil(glass), tone = tone(), panes = folderCount("RobCase") + folderCount("RobPane"), filmed = mine.filmed, hidden = shown(spot), copy = mine.item ~= nil and mine.item:IsDescendantOf(Workspace), size = { mine.itemSize.X, mine.itemSize.Y, mine.itemSize.Z }, still = (me.HumanoidRootPart.Position - home.Position).Magnitude, camera = camera.CameraType.Name }
	local moved = mine.last and mine.last.Item and ((mine.frame * mine.last.Item).Position - (spot.anchor.Position))
	r.itemPlace = moved and { Vector2.new(moved.X, moved.Z).Magnitude, moved.Y }
	until_(3, function() watch(mine) return os.clock() - t0 >= spot.prompt.HoldDuration end)
	up(spot.prompt, true)
	me:SetAttribute("Carrying", 100)
	r.itemHandled = RobberyFX.Robbed(spot.shop, title)
	spot.inst:SetAttribute("HeldBy", 0)
	until_(0.45, function() watch(mine) return false end)
	r.itemCarry = mine.last and mine.last.Item and (mine.last.Item.Position - mine.last.Torso.Position).Magnitude
	r.itemScale = mine.last and mine.last.ItemScale
	until_(5, function() watch(mine) return mine.over end)
	r.itemScene = { gap = mostFar, most = most, eyes = #eyes, drawn = drawn }
	task.wait(S.Out + 0.2)
	r.itemAfter = { veil = veil(glass), tone = tone(), hidden = shown(spot), left = folderCount("Rob") + copies(), camera = camera.CameraType.Name, eye = (camera.CFrame.Position - behind.Position).Magnitude, anchored = me.HumanoidRootPart.Anchored, titles = #titles }
	me:SetAttribute("Carrying", 0)
	r.itemAfter.straight = idle(me)
	-- soltou no meio: o item volta a aparecer na hora
	table.clear(stages)
	spot.inst:SetAttribute("HeldBy", 1)
	until_(1, function() return #stages > 0 end)
	task.wait(0.5)
	spot.inst:SetAttribute("HeldBy", 0)
	t0 = os.clock()
	until_(1, function() return stages[1].over end)
	r.itemCut = { os.clock() - t0, shown(spot), folderCount("Rob") + copies(), veil(glass)[2] }
	task.wait(0.3)
	-- onde a parede fica do outro lado, a cena inteira vira de lado (o corpo também)
	for _, twin in spots do
		local act = RobItems.For(twin.shop, twin.rarity)
		if act and act.Style ~= "Smash" and not act.Live and flipped[twin] and not twin.used then -- (o mesmo jeito só ganha a câmera de novo dali a uns roubos)
			twin.used = true
			fit[twin] = flipped[twin]
			stand(me, twin)
			view(CFrame.lookAt(me.HumanoidRootPart.CFrame * Vector3.new(2, 4, 9), me.HumanoidRootPart.Position))
			table.clear(stages)
			twin.inst:SetAttribute("HeldBy", 1)
			until_(1, function() return #stages > 0 end)
			local s, far, t1 = stages[1], 0, os.clock()
			until_(twin.prompt.HoldDuration + 1.1, function() far = math.max(far, gap(s)) if os.clock() - t1 > twin.prompt.HoldDuration then me:SetAttribute("Carrying", 100) end return false end)
			r.itemTwin = { style = act.Style, shop = twin.shop, slot = twin.slot, filmed = s.filmed, turned = s.act ~= act, gap = far }
			twin.inst:SetAttribute("HeldBy", 0)
			until_(4, function() return s.over end)
			task.wait(S.Out + 0.2)
			me:SetAttribute("Carrying", 0)
			idle(me)
			break
		end
	end

	-- 3) os outros jeitos ao mesmo tempo, cada um com o seu ladrão
	table.clear(stages)
	view(CFrame.new(500, 40, 0))
	Config.Sounds.MaxDistance = 5000
	local cast, i = {}, 1
	for _, name in r.styles do
		local mark = pickOf(name)
		i += 1
		if mark then
			local m = people[i].Character
			stand(m, mark)
			cast[m] = { style = name, spot = mark, id = i, gap = 0, copy = 0, prop = 0, on = false, hidden = 1 }
		end
	end
	cost, frames, worst = 0, 0, 0
	for _, c in cast do c.spot.inst:SetAttribute("HeldBy", c.id) end
	local start = os.clock()
	local most = 0
	until_(14, function()
		local live, waiting = 0, false
		for _, stage in stages do
			local c = cast[stage.character]
			if not stage.over then live += 1 end
			if c then
				c.on = true
				c.gap = math.max(c.gap, gap(stage))
				if stage.item and stage.item.Parent then c.copy += 1 end
				if stage.prop and stage.prop.Parent then c.prop += 1 end
				if not stage.over and not stage.finished and os.clock() - stage.from > 0.1 then c.hidden = math.min(c.hidden, shown(c.spot)) end
			end
		end
		most = math.max(most, live)
		r.itemsRays = math.max(r.itemsRays or 0, folderCount("RobRay"))
		for m, c in cast do
			if not c.done then
				waiting = true
				if os.clock() - start >= c.spot.prompt.HoldDuration then
					c.done = true
					m:SetAttribute("Carrying", 10)
					c.spot.inst:SetAttribute("HeldBy", 0)
				end
			end
		end
		return not waiting and live == 0
	end)
	r.items = {}
	for m in cast do m:SetAttribute("Carrying", 0) end
	for m, c in cast do
		table.insert(r.items, { style = c.style, shop = c.spot.shop, slot = c.spot.slot, on = c.on, gap = c.gap, copy = c.copy, prop = c.prop, hidden = c.hidden, back = shown(c.spot), bent = (idle(m) and bent(m)) or -1 })
	end
	r.itemsTogether = most
	r.itemsCost = { cost / math.max(1, frames) * 1000, worst * 1000, frames }
	task.wait(0.4)
	r.itemsLeft = folderCount("Rob") + copies()
	-- gráficos baixos e R6 não quebram; o Lendário que ninguém fez não tem cena
"""

MINE = r"""
	-- 1) o meu roubo na Pastelaria, inteiro, com a câmera
	local rest = restOf(P)
	local limbs = {} for _, d in me:GetChildren() do if d:IsA("BasePart") then d.CanCollide = true limbs[d] = d.CanCollide end end
	held("Pastelaria", 1)
	t0 = os.clock()
	r.started = until_(1, function() return #stages > 0 end)
	local mine = stages[1]
	local top, worstGap, eye, lens, bag, notes = 0, 0, {}, {}, 0, 0
	local function watch()
		worstGap = math.max(worstGap, gap(mine))
		top = math.max(top, moved(P, rest))
		notes = math.max(notes, folderCount("RobNote"))
		if mine.bag and mine.bag.Parent then bag = math.max(bag, mine.bagSize) end
		if mine.filmed then table.insert(eye, camera.CFrame.Position) table.insert(lens, camera.FieldOfView) end
	end
	until_(0.6, function() watch() return false end)
	r.mid = { anchored = me.HumanoidRootPart.Anchored, script = camera.CameraType.Name, hud = hud.Enabled, other = other.Enabled, prompt = P.prompt.Enabled, still = (me.HumanoidRootPart.Position - home.Position).Magnitude,
		cinema = playerGui:FindFirstChild("AvenidaCinema") ~= nil and playerGui.AvenidaCinema:FindFirstChild("Skip") ~= nil, limb = me.RightUpperArm.CanCollide }
	until_(4, function() watch() return os.clock() - t0 >= P.hold - 0.1 end)
	r.hitsBefore = top
	until_(1, function() watch() return os.clock() - t0 >= P.hold end)
	up(P.prompt, true)
	me:SetAttribute("Carrying", 500)
	local back = Instance.new("Model") back.Name = "MaloteBack"
	local sack = Instance.new("Part") sack.Name = "Bag" sack.CanCollide = false sack.CFrame = me.UpperTorso.CFrame * CFrame.new(0, 0, 1) sack.Parent = back back.PrimaryPart = sack
	local weld = Instance.new("WeldConstraint") weld.Part0, weld.Part1, weld.Parent = me.UpperTorso, sack, sack
	back.Parent = me
	r.handled = RobberyFX.Robbed("Pastelaria", title)
	held("Pastelaria", 0)
	until_(0.5, function() watch() return false end)
	r.finale = { title = #titles, open = moved(P, rest), backHidden = sack.LocalTransparencyModifier, filmed = mine.filmed }
	local doneAt = os.clock()
	until_(5, function() watch() return mine.over end)
	r.length = { os.clock() - doneAt + 0.5, mine.length }
	r.scene = { gap = worstGap, drawn = drawn, notes = notes, bag = bag, eyes = #eye, spread = 0, lens = 0 }
	for _, p in eye do r.scene.spread = math.max(r.scene.spread, (p - eye[1]).Magnitude) end
	for _, f in lens do r.scene.lens = math.max(r.scene.lens, math.abs(f - 70)) end
	r.title = { #titles, titles[1] and titles[1][2] }
	task.wait(S.Out + 0.15)
	r.after = { moved = moved(P, rest), anchored = me.HumanoidRootPart.Anchored, bent = bent(me), hud = hud.Enabled, other = other.Enabled, camera = camera.CameraType.Name, fov = camera.FieldOfView,
		eye = (camera.CFrame.Position - behind.Position).Magnitude, limb = me.RightUpperArm.CanCollide, back = sack.LocalTransparencyModifier, sack = (me.UpperTorso.CFrame:ToObjectSpace(sack.CFrame).Position - Vector3.new(0, 0, 1)).Magnitude,
		still = (me.HumanoidRootPart.Position - home.Position).Magnitude, notes = folderCount("RobNote"), steps = (function() local n = 0 for k in steps do if string.find(k, "Cinema") then n += 1 end end return n end)() }
	r.sounds = 0 for _ in heard do r.sounds += 1 end
	back:Destroy() me:SetAttribute("Carrying", 0)
	r.straight = idle(me)

	-- 2) solta no meio: volta logo, sem ASSALTO!; a câmera volta junto
	local function again(seconds)
		table.clear(stages) table.clear(titles)
		held("Pastelaria", 1)
		until_(1, function() return #stages > 0 end)
		task.wait(seconds)
		return stages[1]
	end
	local s = again(1.2)
	r.second = { filmed = s and s.filmed, script = camera.CameraType.Name } -- o segundo roubo da mesma loja: a câmera também passa
	held("Pastelaria", 0)
	t0 = os.clock()
	r.quick = until_(1, function() return s.over end) and os.clock() - t0
	r.cut = { moved = moved(P, rest), anchored = me.HumanoidRootPart.Anchored, titles = #titles, calm = idle(me) }

	-- 3) soltou um fio antes do fim: começa a festa, o malote não vem, acaba
	s = again(P.hold - 0.2)
	held("Pastelaria", 0)
	t0 = os.clock()
	until_(3, function() return s.over end)
	r.cheat = { os.clock() - t0, moved(P, rest), #titles }

	-- 4) andou no meio: a pessoa sai e o resto é do jeito simples (o anel); um toque no direcional não corta; correndo quando aperta, a cena
	-- espera ela parar (com o jeito simples no lugar)
	s = again(0.8)
	me.Humanoid:Move(Vector3.zAxis)
	r.moves = me.Humanoid.MoveDirection.Magnitude > 0.1
	task.wait(0.1)
	me.Humanoid:Move(Vector3.zero)
	task.wait(0.3)
	r.nudge = { s.leaving == nil, me.HumanoidRootPart.Anchored }
	me.Humanoid:Move(Vector3.zAxis)
	task.wait(0.45)
	r.walked = { s.leaving ~= nil, not me.HumanoidRootPart.Anchored }
	me.Humanoid:Move(Vector3.zero)
	held("Pastelaria", 0)
	task.wait(0.4)
	local rings = Workspace:FindFirstChild("RobberyFX")
	me.Humanoid:Move(Vector3.zAxis)
	table.clear(stages) table.clear(titles)
	held("Pastelaria", 1)
	task.wait(0.9)
	r.late = { #stages, rings and #rings:GetChildren() }
	me.Humanoid:Move(Vector3.zero)
	until_(0.5, function() return #stages > 0 end)
	task.wait(0.1)
	r.late[3], r.late[4], r.late[5] = #stages, rings and #rings:GetChildren(), stages[1] ~= nil and stages[1].hold
	held("Pastelaria", 0)
	task.wait(0.5)
	s = again(0.8)
	me.Humanoid.Jump = true
	task.wait(0.1)
	r.jump = { leaving = s.leaving ~= nil, free = not me.HumanoidRootPart.Anchored }
	me.Humanoid.Jump = false
	task.wait(0.5)
	r.simple = { rings and #rings:GetChildren(), #stages }
	held("Pastelaria", 0)
	task.wait(0.2)
	r.simpleOff = { rings and #rings:GetChildren(), moved(P, rest) }
	-- com alguém vindo atrás (o alarme chama gente em toda loja das zonas 2 a 5) a cena passa do mesmo jeito; perto, a câmera volta e o corpo segue
	local guards = Instance.new("Folder") guards.Name = "Guards" guards.Parent = Workspace
	local guard = Instance.new("Model") guard.Name = "SalvaVidas"
	local chest = Instance.new("Part") chest.Name, chest.Anchored, chest.CanCollide, chest.CanQuery, chest.Parent = "HumanoidRootPart", true, false, false, guard
	guard.PrimaryPart = chest guard:SetAttribute("Chasing", true) guard.Parent = guards
	local function away(studs) guard:PivotTo(CFrame.new(me.HumanoidRootPart.Position + Vector3.new(0, 0, studs))) end
	away(Config.RobberyFX.Scene.Danger + 6)
	attrs[1]:SetAttribute("Chased", true)
	s = again(0.7)
	r.chased = { #stages, rings and #rings:GetChildren(), s ~= nil and s.filmed, camera.CameraType.Name }
	away(Config.RobberyFX.Scene.Danger - 4)
	task.wait(S.Out + 0.2)
	r.chaseNear = { s ~= nil and s.leaving == nil and not s.over, s ~= nil and s.filmed, camera.CameraType.Name, hud.Enabled }
	held("Pastelaria", 0)
	task.wait(0.4)
	s = again(0.7) -- ele já está perto quando a pessoa começa: a cena no corpo, sem a câmera
	r.chaseHere = { s ~= nil, s ~= nil and s.filmed, camera.CameraType.Name }
	me:SetAttribute("Knocked", true) -- o nocaute do servidor (Combat.Knock): a marca e a âncora, no mesmo quadro
	me.HumanoidRootPart.Anchored = true
	task.wait(0.1)
	r.knocked = { s ~= nil and s.leaving ~= nil, me.HumanoidRootPart.Anchored }
	me.HumanoidRootPart.Anchored = false -- e ele solta (Combat.Rise)
	me:SetAttribute("Knocked", nil)
	held("Pastelaria", 0)
	attrs[1]:SetAttribute("Chased", nil)
	guards:Destroy()
	task.wait(0.4)
	-- o R6 (outra pessoa): do jeito simples
	table.clear(stages)
	held("Pastelaria", 11)
	task.wait(0.4)
	r.r6 = { #stages, rings and #rings:GetChildren() }
	held("Pastelaria", 0)
	task.wait(0.3)

	-- 5) numa loja nova: a câmera entra de novo; PULAR devolve a câmera e a cena segue; e naquela loja não volta mais
	local Q = built.Quiosque
	me:PivotTo(CFrame.new(before("Quiosque")) * CFrame.new(0, home.Position.Y - HOME.Y, 0) * home.Rotation)
	view(CFrame.lookAt(me.HumanoidRootPart.Position + Vector3.new(4, 6, -14), me.HumanoidRootPart.Position))
	table.clear(stages)
	held("Quiosque", 1)
	until_(1, function() return #stages > 0 and stages[1].filmed end)
	r.newShop = stages[1] ~= nil and stages[1].filmed
	task.wait(0.4)
	press[playerGui.AvenidaCinema.Skip]()
	task.wait(0.1)
	r.skip = { camera.CameraType.Name, stages[1].filmed, stages[1].leaving == nil, hud.Enabled }
	held("Quiosque", 0)
	task.wait(0.6)
	table.clear(stages)
	held("Quiosque", 1)
	until_(1, function() return #stages > 0 end)
	task.wait(0.2)
	r.refused = stages[1] ~= nil and not stages[1].filmed
	held("Quiosque", 0)
	task.wait(0.5)
	-- o segurar caiu com o dedo ainda no botão: a câmera passa a esperar o fim
	local A = built.Arcade
	me:PivotTo(CFrame.new(before("Arcade")) * CFrame.new(0, home.Position.Y - HOME.Y, 0) * home.Rotation)
	view(CFrame.lookAt(me.HumanoidRootPart.Position + Vector3.new(4, 6, -10), me.HumanoidRootPart.Position))
	table.clear(stages)
	held("Arcade", 1)
	until_(1, function() return #stages > 0 and stages[1].filmed end)
	_G.Tela.UserInputService.Down = true
	held("Arcade", 0)
	_G.Tela.UserInputService.Down = false
	task.wait(0.8)
	table.clear(stages)
	held("Arcade", 1)
	until_(1, function() return #stages > 0 end)
	task.wait(0.5)
	r.shaky = { stages[1] ~= nil and stages[1].filmed }
	task.wait(A.hold - 0.5)
	me:SetAttribute("Carrying", 9)
	RobberyFX.Robbed("Arcade", title)
	held("Arcade", 0)
	task.wait(0.3)
	r.shaky[2] = stages[1].filmed
	until_(6, function() return stages[1].over end)
	me:SetAttribute("Carrying", 0)
	task.wait(0.6)

"""

OTHERS = r"""
	-- 6) as dez lojas de uma vez, cada uma com o seu ladrão (as cenas dos outros): as mãos, o caixa e o que custa
	view(CFrame.lookAt(HOME + Vector3.new(180, 60, -60), HOME + Vector3.new(180, 0, 0)))
	Config.Sounds.MaxDistance = 1000
	table.clear(stages)
	local rests, gaps, tops = {}, {}, {}
	for i, id in ORDER do rests[id] = restOf(built[id]) gaps[id], tops[id] = 0, 0 end
	cost, frames, worst = 0, 0, 0
	for i, id in ORDER do if i > 1 then held(id, i) end end
	local start = os.clock()
	local open, seen = {}, {}
	for i, id in ORDER do if i > 1 then open[id] = i end end
	local most = 0
	until_(16, function()
		local n = 0
		for _, stage in stages do
			if not stage.over then n += 1 end
			local id = nil
			for i, name in ORDER do if people[i].Character == stage.character then id = name end end
			if id then gaps[id] = math.max(gaps[id], gap(stage)) tops[id] = math.max(tops[id], moved(built[id], rests[id])) seen[id] = true end
		end
		most = math.max(most, n)
		for id, i in open do
			if os.clock() - start >= built[id].hold then
				people[i].Character:SetAttribute("Carrying", 10)
				held(id, 0)
				open[id] = nil
			end
		end
		return next(open) == nil and n == 0
	end)
	r.together = most
	r.all = {}
	for i = 2, 10 do people[i].Character:SetAttribute("Carrying", 0) end
	for i, id in ORDER do
		if i > 1 then
			table.insert(r.all, { id = id, seen = seen[id] == true, gap = gaps[id], top = tops[id], back = moved(built[id], rests[id]), bent = (idle(people[i].Character) and bent(people[i].Character)) or -1, plan = planTime[RobActs.For(id)] })
		end
	end
	r.cost = { cost / math.max(1, frames) * 1000, worst * 1000, frames }
	task.wait(0.5)
	r.left = { folderCount("Rob"), folderCount("Malote") }

	-- 7) outra pessoa no mesmo caixa enquanto a festa de antes ainda passa: o caixa não fica torto
	table.clear(stages)
	held("Padaria", 6)
	until_(1, function() return #stages > 0 end)
	task.wait(built.Padaria.hold)
	people[6].Character:SetAttribute("Carrying", 10)
	held("Padaria", 0)
	task.wait(0.5)
	held("Padaria", 7)
	task.wait(0.3)
	r.takeover = { stages[1] and stages[1].over, #stages }
	held("Padaria", 0)
	task.wait(0.6)
	r.takeoverBack = moved(built.Padaria, rests.Padaria)
	-- 8) o boneco some no meio
	table.clear(stages)
	held("Posto", 3)
	until_(1, function() return #stages > 0 end)
	task.wait(0.4)
	people[3].Character:Destroy()
	people[3].Character = nil
	task.wait(0.3)
	held("Posto", 0)
	task.wait(0.1)
	r.vanished = { stages[1] and stages[1].over, moved(built.Posto, rests.Posto) }
	-- 9) menos movimento: a cena sim, a câmera não
	attrs[1]:SetAttribute("LessMotion", true)
	local D = built.Padaria
	me:PivotTo(CFrame.new(before("Padaria")) * CFrame.new(0, home.Position.Y - HOME.Y, 0) * home.Rotation)
	table.clear(stages)
	held("Padaria", 1)
	until_(1, function() return #stages > 0 end)
	task.wait(0.5)
	r.calm = { #stages, stages[1] and stages[1].filmed }
	held("Padaria", 0)
	task.wait(0.6)
	attrs[1]:SetAttribute("LessMotion", nil)
"""

# cada botão que se segura: o texto dele, quanto dura, o tamanho da peça e onde ela fica (a pessoa do lado do +Z, no chão), se ele mora num Attachment e a que
# distância a pessoa está (os mesmos lugares do tests/roubo_gesto_spec.luau)
GESTOS = r"""
	local Gestures = require(Shared.RobGestures)
	local BodyAnim = require(Client.BodyAnim)
	local v = Vector3.new
	local HALL = { v(6.72, 6.3, 5.04), CFrame.new(0, 3.885, -2.52) }
	local LUGARES = {
		{ "PROMPT_ROB", 3, v(4, 3, 2), CFrame.new(0, 1.5, -1) },
		{ "PROMPT_STEAL", Config.Invasion.StealHold, HALL[1], HALL[2] },
		{ "PROMPT_DECODER", Config.Invasion.HoldDoor, v(4, 6, 0.4), CFrame.new(0, 3.4, -0.2) },
		{ "PROMPT_COLLECT", Config.Economy.CollectHold, HALL[1], HALL[2] },
		{ "PROMPT_PICKUP", Config.Carry.PickHold, v(1.4, 1.7, 0.9), CFrame.new(0, 0.95, 0) },
		{ "PROMPT_MUSEUM", Config.BigHeists.MuseuSol.Hold, v(3.6, 5.3, 3.6), CFrame.new(0, 2.65, -1.8) },
		{ "PROMPT_COFRAO", Config.BigHeists[Config.Cofrao.Id].Hold, Vector3.one, CFrame.new(0, 3.6, 2.4) * CFrame.Angles(0, math.pi, 0), stand = 4.6, free = true },
		{ "NATAL_PROMPT", Config.Natal.Hold, Vector3.one, CFrame.new(0, 3, -0.5), loose = true },
		{ "PLAZA_PROMPT", Config.PlazaMonth.Hold, Vector3.one, CFrame.new(0, 1.6, -0.5), loose = true },
		{ "PROMPT_CODE", Config.DailyCode.Hold, Vector3.one, CFrame.new(0, 3.4, -0.5), loose = true },
		{ "PROMPT_WHEEL", 0.35, Vector3.one, CFrame.new(0, 2.5, -0.5), free = true },
		{ "PROMPT_LUGAR_NOVO", 2, v(3, 3, 3), CFrame.new(0, 1.5, -1.5) }, -- um botão que ninguém previu
	}
	local function put(i, row)
		local at = HOME + v(0, 0, 300 + i * 40)
		local part = Instance.new("Part")
		part.Anchored, part.CanCollide, part.Size, part.CFrame, part.Parent = true, true, row[3], CFrame.new(at) * row[4], place
		local host = part
		if row.loose then
			part.CanCollide = false
			host = Instance.new("Attachment")
			host.Parent = part
		end
		local prompt = Instance.new("ProximityPrompt")
		prompt.HoldDuration = row[2]
		prompt:SetAttribute("ActionKey", row[1])
		prompt:SetAttribute("For", "All")
		prompt.Parent = host
		return at, part, prompt
	end
	local floor = Instance.new("Part") -- um chão embaixo de tudo (o gesto confere onde pisa)
	floor.Anchored, floor.Size, floor.CFrame, floor.Parent = true, v(60, 1, 700), CFrame.new(HOME + v(0, -0.5, 500)), place
	local function goTo(m, at, far)
		local y = m.HumanoidRootPart.Size.Y / 2 + m.Humanoid.HipHeight
		m:PivotTo(CFrame.lookAt(at + v(0.2, y, far), at + v(0, y, 0)))
	end
	local function handsOf(m) local at = bodyNow(m) return at[m.RightHand].Position, at[m.LeftHand].Position end
	-- a distância da palma até a pele da coisa
	local function touch(part, hand, k)
		local at = part.CFrame:PointToObjectSpace(hand)
		local half = part.Size / 2
		return (at - v(math.clamp(at.X, -half.X, half.X), math.clamp(at.Y, -half.Y, half.Y), math.clamp(at.Z, -half.Z, half.Z))).Magnitude / k
	end
	local slot = Instance.new("ObjectValue") -- o que o servidor escreve em cada jogador (Game/Hands)
	slot.Name, slot.Parent = "Hands", attrs[2]
	local pal = people[2].Character
	local function drive(who, prompt, on, fired)
		if who == 1 then
			if on then down(prompt) else up(prompt, fired) end
		else
			if on then slot:SetAttribute("At", Workspace:GetServerTimeNow()) elseif fired then slot:SetAttribute("Fired", slot:GetAttribute("At")) end
			slot.Value = if on then prompt else nil
		end
	end
	for i, row in LUGARES do
		local at, part, prompt = put(i, row)
		for who, m in { me, pal } do
			table.clear(gestures)
			goTo(m, at, row.stand or 2.6)
			view(CFrame.lookAt(m.HumanoidRootPart.Position + v(3, 4, 9), m.HumanoidRootPart.Position))
			task.wait(0.1)
			local r0, l0 = handsOf(m)
			local size = m.HumanoidRootPart.Size.Y / 2
			local one = { key = row[1], who = who, gap = 0, touching = 0, seen = 0, free = row.free == true }
			drive(who, prompt, true)
			local t1 = os.clock()
			until_(if who == 1 then row[2] - 0.08 else row[2] * 0.6, function()
				local r1, l1 = handsOf(m)
				local far = math.max((r1 - r0).Magnitude, (l1 - l0).Magnitude)
				if far > 0.45 and not one.start then one.start = os.clock() - t1 end
				one.gap = math.max(one.gap, gap(gestures[#gestures]))
				if os.clock() - t1 > 0.25 or row[2] < 0.5 then
					one.seen += 1
					if math.min(touch(part, r1, size), touch(part, l1, size)) < 0.75 then one.touching += 1 end
				end
				return false
			end)
			one.anchored = m.HumanoidRootPart.Anchored
			one.act = gestures[1] ~= nil and gestures[1].act == Gestures.For(row[1])
			local function stops() -- soltou antes do fim: para (em quanto tempo)
				drive(who, prompt, false)
				t1 = os.clock()
				return until_(1, function() local r1, l1 = handsOf(m) return math.max((r1 - r0).Magnitude, (l1 - l0).Magnitude) < 0.05 end) and os.clock() - t1
			end
			one.stop = stops()
			if who == 2 then -- e um tiquinho antes: a minha tela espera um instante pelo servidor dizer se foi até o fim
				drive(who, prompt, true)
				task.wait(row[2] - 0.08)
				one.late = stops()
			end
			one.free2 = who == 2 or not m.HumanoidRootPart.Anchored
			-- de novo, até o fim: comemora só quem levou
			table.clear(gestures)
			drive(who, prompt, true)
			task.wait(row[2])
			drive(who, prompt, false, true)
			one.calm = until_(3, function() return bent(m) < 0.5 end)
			one.left = folderCount("Rob")
			one.count = #gestures
			table.insert(r.gestures, one)
		end
		part:Destroy()
	end
	-- o boneco antigo (R6): o clipe no corpo
	slot.Parent = attrs[11]
	local old = people[11].Character
	local at, part, prompt = put(13, LUGARES[2])
	old:PivotTo(CFrame.lookAt(at + v(0, 3, 2.6), at + v(0, 3, 0)))
	view(CFrame.lookAt(at + v(3, 6, 12), at + v(0, 3, 0)))
	task.wait(0.1)
	drive(2, prompt, true)
	task.wait(0.35)
	r.oldBody = { bent(old) }
	drive(2, prompt, false)
	task.wait(0.5)
	r.oldBody[2] = bent(old)
	slot.Parent = attrs[2]
	-- a trava do lugar: um golpe solta no mesmo quadro e nada prende no voo (aqui a física não roda: é a velocidade posta que se lê); derrubada, a âncora do
	-- servidor fica; e em cima de um veículo (o atributo Skate) nem o lugar nem o quadril mudam
	do
		local at, part, prompt = put(0, LUGARES[2]) -- (depois do 13 o chão acaba)
		goTo(me, at, 3.4)
		view(CFrame.lookAt(me.HumanoidRootPart.Position + v(3, 4, 9), me.HumanoidRootPart.Position))
		task.wait(0.1)
		local root = me.HumanoidRootPart
		local function hip() return root.CFrame:PointToObjectSpace(bodyNow(me)[me.LowerTorso].Position) end
		local function count(seconds) local n = 0 until_(seconds, function() n += if root.Anchored then 1 else 0 return false end) return n end
		down(prompt)
		task.wait(0.5)
		r.shove = { root.Anchored }
		RobberyFX.Shove()
		root.AssemblyLinearVelocity = v(0, 18, 60)
		r.shove[2], r.shove[3] = root.Anchored, (root.AssemblyLinearVelocity - v(0, 18, 60)).Magnitude
		root.AssemblyLinearVelocity = Vector3.zero
		r.shove[4] = count(Config.RobHands.Shove - 0.05)
		task.wait(0.4)
		r.shove[5] = root.Anchored
		me:SetAttribute("Knocked", true)
		root.Anchored = true
		task.wait(0.2)
		r.fell = { root.Anchored }
		up(prompt)
		task.wait(0.3)
		r.fell[2] = root.Anchored
		root.Anchored = false
		me:SetAttribute("Knocked", nil)
		task.wait(0.2)
		r.fell[3] = root.Anchored
		task.wait(0.8) -- o tonto acaba de sair do corpo
		me:SetAttribute("Skate", true)
		local hip0, r0 = hip(), handsOf(me)
		local slid, reached = 0, 0
		down(prompt)
		local stuck = 0
		until_(0.8, function()
			slid, reached = math.max(slid, (hip() - hip0).Magnitude), math.max(reached, (handsOf(me) - r0).Magnitude)
			stuck += if root.Anchored then 1 else 0
			return false
		end)
		up(prompt)
		me:SetAttribute("Skate", nil)
		r.board = { slid, stuck, reached }
		task.wait(0.4)
		part:Destroy()
	end
	-- o que custa: dez pessoas segurando ao mesmo tempo
	local list = {}
	cost, frames, worst = 0, 0, 0
	for i = 2, 10 do
		local s = if i == 2 then slot else slot:Clone()
		s.Parent = attrs[i]
		goTo(people[i].Character, at + v((i - 6) * 1.5, 0, 0), 2.6)
		s:SetAttribute("At", Workspace:GetServerTimeNow())
		s.Value = prompt
		table.insert(list, s)
	end
	goTo(me, at, 2.6)
	view(CFrame.lookAt(me.HumanoidRootPart.Position + v(3, 4, 9), me.HumanoidRootPart.Position))
	table.clear(gestures)
	down(prompt)
	task.wait(1.5)
	r.crowd = { #gestures, cost / math.max(1, frames) * 1000, worst * 1000, frames }
	up(prompt)
	for _, s in list do s.Value = nil end
	task.wait(0.5)
	r.crowdLeft = folderCount("Rob")
"""

TAIL = r"""
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
pump:Disconnect()
if oldCamera then Workspace.CurrentCamera = oldCamera end
playerGui:Destroy() place:Destroy() Client:Destroy() shops:Destroy() small:Destroy()
return HttpService:JSONEncode(out)
"""


def check_items(r, row):
    get = lambda key, default=None: r.get(key, default)  # noqa: E731
    row(len(get("styles") or []) == 7, f"sete jeitos de roubar as vitrines ({', '.join(sorted(get('styles') or []))})")
    row(get("spots") in (41, 59), f"{get('spots')} itens no mapa publicado")
    row(get("covered", 0) >= 38 and get("fits", 0) >= 0.8 * get("places", 1), f"a câmera da cena cabe em {get('covered')} dos {get('spots')} itens ({get('fits')} de {get('places')} lados em que dá para ficar; {get('mirrored')} espelhada, {get('turned')} com alguma câmera girada; a medida custa até {get('fitTime', 0):.1f} ms, uma vez)")
    mid, scene, after = get("itemMid") or {}, get("itemScene") or {}, get("itemAfter") or {}
    row(get("itemStarted") is True and mid.get("hidden") == 1 and mid.get("copy") is True and mid.get("still", 9) < 0.01, f"o meu roubo da vitrine: o item do mapa some, a cópia entra no lugar e eu não saio do meu ({mid})")
    row(mid.get("filmed") is True and mid.get("camera") == "Scriptable" and scene.get("eyes", 0) > 40, f"com a câmera da cena ({scene.get('eyes')} quadros)")
    row((mid.get("veil") or [0])[0] >= 1 and mid["veil"][1] == 1 and mid.get("panes", 0) >= 2 and mid.get("tone") == [True, True], f"o vidro da loja some, a cena põe o dela, e a tela ganha a cor de cinema ({mid.get('veil')}, {mid.get('panes')} folhas, {mid.get('tone')})")
    side, up = get("itemPlace") or (9, 9)
    row(side < 0.3 and -0.1 < up < 1.9, f"a cópia sobe do lugar do item até a altura dos olhos ({side:.2f} para o lado, {up:.2f} para cima)")
    row(get("itemHandled") is True and isinstance(get("itemCarry"), (int, float)) and get("itemCarry") < 5 and 0 < (get("itemScale") or 0) <= 1, f"o item sai da vitrine na mão dele ({get('itemCarry')} studs do peito, tamanho {get('itemScale')})")
    most = scene.get("most") or {}
    row(scene.get("gap", 9) < 0.06 and most.get("Shard", 0) > 25 and most.get("Crack", 0) > 20 and most.get("Star", 0) > 5 and most.get("Ray", 9) == 0 and get("itemsRays", 0) > 6, f"mãos no lugar (erro de {scene.get('gap', 9):.3f}); a teia, o estouro e os cacos aparecem ({most}); os raios do troféu são só do raro para cima ({get('itemsRays')})")
    row((after.get("veil") or [0, 1])[1] == 0 and after.get("tone") == [False, False], f"o vidro da loja volta e a cor de cinema sai ({after.get('veil')}, {after.get('tone')})")
    row(after.get("hidden") == 0 and after.get("left") == 0 and after.get("camera") == "Custom" and after.get("eye", 9) < 0.1 and after.get("anchored") is False and after.get("titles") == 1 and after.get("straight") is True,
        f"no fim o item do mapa volta a ser do servidor, a câmera e a pessoa também, sem sobrar peça ({after})")
    cut = get("itemCut") or [9, 1, 9, 1]
    row(cut[0] < 0.6 and cut[1:] == [0, 0, 0], f"soltou no meio: o item e o vidro reaparecem em {cut[0]:.2f} s ({cut[1:]})")
    twin = get("itemTwin") or {}
    row(twin.get("turned") is True and twin.get("filmed") is True and twin.get("gap", 9) < 0.06, f"com a parede do outro lado a cena vira de lado e as mãos continuam no lugar ({twin})")
    for s in sorted(get("items") or [], key=lambda s: s["style"]):
        row(s["on"] and s["gap"] < 0.06 and s["copy"] > 20 and s["hidden"] == 1 and s["back"] == 0 and 0 <= s["bent"] < 0.5, f"{s['style']} ({s['shop']}:{s['slot']}): mãos no lugar (erro de {s['gap']:.3f}), item e peça em cena ({s['copy']}, {s['prop']} quadros), tudo de volta")
    row(len(get("items") or []) == get("used") and get("used") >= 6, f"os {get('used')} jeitos que algum lugar usa, ao mesmo tempo ({get('itemsTogether')})")
    cost = get("itemsCost") or [99, 99, 0]
    row(cost[0] < 8, f"o que custa: {cost[0]:.2f} ms por quadro com todas juntas (o pior quadro, {cost[1]:.1f} ms)")
    row(get("itemsLeft") == 0, f"não sobra peça nenhuma das vitrines ({get('itemsLeft')})")
    for t in get("tight") or []:
        print("   sem câmera: %s:%s %s, lado %s: sobra %.2f na câmera %s (espelhada: %.2f na %s)" % tuple(t))


def check_gestures(r, row):
    for g in r.get("gestures") or []:
        who = "eu" if g["who"] == 1 else "um amigo"
        part = g["touching"] / max(1, g["seen"])
        row(g.get("start") is not None and g["start"] <= 0.13 and g["act"] is True, f"{g['key']}, {who}: começa em {g.get('start') or 9:.3f} s, com o gesto dele")
        row(g["gap"] < 0.06, f"{g['key']}, {who}: as mãos e o tronco do boneco caem onde a conta manda (erro de {g['gap']:.3f} stud)")
        row(g["free"] or part > 0.3, f"{g['key']}, {who}: encosta na coisa ({part:.0%} do tempo)")
        late = g.get("late", 0)
        row(isinstance(g["stop"], (int, float)) and g["stop"] is not True and g["stop"] <= 0.17 and g["free2"] is True and late is not False and late <= 0.17,
            f"{g['key']}, {who}: soltou, para em {g['stop']:.3f} s e o boneco fica solto" + (f" (a um tiquinho do fim, {late:.3f} s)" if late else ""))
        row(g["calm"] is True and g["left"] == 0, f"{g['key']}, {who}: no fim o corpo volta e não sobra peça ({g['left']})")
    shove, fell, board = r.get("shove") or [], r.get("fell"), r.get("board") or [9, 9, 0]
    row(len(shove) == 5 and shove[:2] == [True, False] and shove[2] < 0.1 and shove[3:] == [0, True], f"levou um golpe segurando: solta no mesmo quadro com a velocidade dele, nada a prende no voo, e depois o corpo volta para a coisa ({shove})")
    row(fell == [True, True, False], f"derrubada segurando: fica presa até o servidor soltar ({fell})")
    row(board[0] < 0.05 and board[1] == 0 and board[2] > 0.45, f"em cima de um veículo: o quadril não sai do lugar ({board[0]:.3f}), nada a prende ({board[1]}) e as mãos trabalham ({board[2]:.2f})")
    old, crowd = r.get("oldBody") or [0, 9], r.get("crowd") or [0, 99, 99, 0]
    row(old[0] > 20 and old[1] < 0.5, f"o boneco antigo (R6) também trabalha e também para ({old})")
    row(crowd[0] >= 10 and crowd[1] < 8 and r.get("crowdLeft") == 0, f"dez pessoas segurando ao mesmo tempo: {crowd[1]:.2f} ms por quadro (o pior, {crowd[2]:.1f} ms; {crowd[0]} gestos), sem sobrar peça ({r.get('crowdLeft')})")


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    get = lambda key, default=None: r.get(key, default)  # noqa: E731
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    if "styles" in r:
        check_items(r, row)
    if "crowd" in r:
        check_gestures(r, row)
    if "started" not in r and "all" not in r:
        noise = [m["text"] for m in result.get("logs", []) if re.search(r"RobStage|RobberyFX|RobHands|Cutscenes|PromptUI|\[FX\]|ClientCheck", m["text"])]
        row(not noise, f"nenhum aviso dos nossos módulos {noise[:4]}")
        return lines, bad
    mid, scene, after, finale = get("mid") or {}, get("scene") or {}, get("after") or {}, get("finale") or {}
    row(get("started") is True and mid.get("anchored") is True and mid.get("still", 9) < 0.01, f"o meu roubo: a cena começa e a pessoa continua no lugar de verdade ({mid.get('still')})")
    row(mid.get("script") == "Scriptable" and mid.get("cinema") is True and mid.get("hud") is False and mid.get("limb") is False, f"a câmera da cena, com as faixas e o PULAR, e a tela limpa ({mid})")
    row(get("ready") is True and mid.get("other") is False and mid.get("prompt") is True, "o prompt do caixa fica sozinho enquanto a câmera é da cena")
    row(scene.get("gap", 9) < 0.06 and scene.get("drawn", 0) > 4, f"as mãos e o tronco do boneco caem onde a conta manda (erro de {scene.get('gap', 9):.3f} stud), e o corpo sobe no balcão ({scene.get('drawn', 0):.1f} studs)")
    row(get("hitsBefore", 0) > 0.02 and finale.get("open", 0) > 1 and scene.get("notes", 0) > 15 and scene.get("bag", 0) > 0.8, f"o caixa treme, a gaveta estoura, voam {scene.get('notes')} notas e o saco enche ({scene.get('bag')})")
    row(scene.get("eyes", 0) > 60 and scene.get("spread", 0) > 8 and scene.get("lens", 0) > 5, f"a câmera anda ({scene.get('spread', 0):.0f} studs) e troca de lente ({scene.get('lens', 0):.0f} graus)")
    row(get("handled") is True and finale.get("title") == 0 and get("title") == [1, True] and finale.get("backHidden") == 1, f"o ASSALTO! espera ele pular de volta; o malote das costas só aparece no fim ({get('title')})")
    length = get("length") or [0, 9]
    row(abs(length[0] - length[1]) < 0.35, f"depois do segurar a cena dura o que diz ({length[0]:.2f} de {length[1]:.2f} s)")
    row(after.get("moved", 9) == 0 and after.get("anchored") is False and get("straight") is True and after.get("limb") is True and after.get("still", 9) < 0.01, f"no fim o caixa volta exato, a pessoa solta e o corpo volta ({after.get('moved')}, {get('straight')})")
    row(after.get("camera") == "Custom" and abs(after.get("fov", 0) - 70) < 0.1 and after.get("eye", 9) < 0.1 and after.get("hud") is True and after.get("other") is True and after.get("steps") == 0,
        f"a câmera volta para onde estava, com a lente de antes, e a tela também ({after.get('eye')}, {after.get('fov')})")
    row(after.get("back") == 0 and after.get("sack", 9) < 0.3 and after.get("notes") == 0, f"o malote fica reto nas costas e não sobra nota no ar ({after.get('sack')}, {after.get('notes')})")
    row(get("sounds", 0) >= 5, f"{get('sounds')} sons diferentes na cena")
    second, cut = get("second") or {}, get("cut") or {}
    row(second.get("filmed") is True and second.get("script") == "Scriptable", f"no segundo roubo da mesma loja a câmera da cena passa de novo ({second})")
    quick = get("quick")
    row(isinstance(quick, (int, float)) and quick is not True and quick < 0.6 and cut.get("moved") == 0 and cut.get("anchored") is False and cut.get("titles") == 0 and cut.get("calm") is True, f"soltou no meio: em {quick} s está tudo no lugar, sem ASSALTO!")
    cheat = get("cheat") or [9, 9, 9]
    row(cheat[0] < 1.4 and cheat[1] == 0 and cheat[2] == 0, f"soltou um fio antes do fim: a festa para sozinha ({cheat[0]:.2f} s)")
    row(get("jump") == {"leaving": True, "free": True} and get("simple") == [1, 1] and get("simpleOff") == [0, 0], f"andou ou pulou: o controle volta na hora e o resto do segurar é do jeito simples ({get('jump')}, {get('simple')}, {get('simpleOff')})")
    row(get("moves") is True and get("nudge") == [True, True] and get("walked") == [True, True], f"um toque de 0,1 s no direcional não corta a cena; andar corta ({get('moves')}, {get('nudge')}, {get('walked')})")
    late = get("late") or []
    row(late[:4] == [0, 1, 1, 0] and 1 <= late[4] <= 2.2, f"apertou correndo: o jeito simples até a pessoa parar, e aí a cena com o tempo que falta ({late})")
    row(get("chased") == [1, 0, True, "Scriptable"], f"com segurança vindo atrás, longe: a cena passa inteira, com a câmera ({get('chased')})")
    row(get("chaseNear") == [True, False, "Custom", True] and get("chaseHere") == [True, False, "Custom"], f"com ele perto: a câmera volta para a pessoa e a cena no corpo continua ({get('chaseNear')}, {get('chaseHere')})")
    row(get("knocked") == [True, True], f"caiu tonta: a cena acaba, e a pessoa fica presa onde o servidor a prendeu ({get('knocked')})")
    row(get("r6") == [0, 1], f"boneco R6: do jeito simples ({get('r6')})")
    row(get("newShop") is True and get("skip") == ["Custom", False, True, True] and get("refused") is True, f"loja nova, câmera de novo; PULAR devolve a câmera, a cena segue, e ali ela não volta ({get('newShop')}, {get('skip')}, {get('refused')})")
    row(get("shaky") == [False, True], f"o segurar caiu com o dedo no botão: dali em diante a câmera espera o fim ({get('shaky')})")
    for s in get("all") or []:
        row(s["seen"] and s["gap"] < 0.06 and s["top"] > 0.05 and s["back"] == 0 and 0 <= s["bent"] < 0.5, f"{s['id']}: mãos no lugar (erro de {s['gap']:.3f}), o caixa mexe ({s['top']:.1f}) e volta exato ({s['back']})")
    row(len(get("all") or []) == 9 and get("together", 0) >= 8, f"as outras nove lojas ao mesmo tempo ({get('together')})")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 8, f"o que custa: {cost[0]:.2f} ms por quadro com nove cenas juntas (o pior quadro, {cost[1]:.1f} ms)")
    row(get("left") == [0, 0], f"não sobra peça nenhuma ({get('left')})")
    row(get("takeover") == [True, 2] and get("takeoverBack") == 0, f"outra pessoa no mesmo caixa: a cena de antes sai da frente ({get('takeover')}, {get('takeoverBack')})")
    row(get("vanished") == [True, 0], f"o boneco some no meio: o caixa volta ({get('vanished')})")
    row(get("calm") == [1, False], f"menos movimento: a cena passa, a câmera não ({get('calm')})")
    noise = [m["text"] for m in result.get("logs", []) if re.search(r"RobStage|RobberyFX|RobHands|Cutscenes|PromptUI|\[FX\]|ClientCheck", m["text"])]
    row(not noise, f"nenhum aviso dos nossos módulos {noise[:4]}")
    return lines, bad


def main():
    scripts = [("do meu roubo", build_script(MINE)), ("dos outros", build_script(OTHERS)), ("das vitrines", build_script(ITEMS, real=True)), ("dos gestos", build_script(GESTOS))]
    if "--itens" in sys.argv:
        scripts = scripts[2:3]
    elif "--gestos" in sys.argv:
        scripts = scripts[3:]
    elif "--caixas" in sys.argv:
        scripts = scripts[:2]
    if "--script" in sys.argv:
        print(scripts[0][1])
        return 0
    with ThreadPoolExecutor(3) as pool:  # todas juntas: cada segurar leva o tempo de verdade
        results = list(pool.map(lambda x: game_check.run_one(x[0], x[1], "120s"), scripts))
    if None in results:
        return 1
    result = {"r": {}, "logs": []}
    for one in results:
        result["r"].update({k: v for k, v in one["r"].items() if k != "gestures" or v})
        result["logs"] += one["logs"]
    result["r"]["err"] = " / ".join(one["r"]["err"] for one in results if one["r"].get("err")) or False
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
