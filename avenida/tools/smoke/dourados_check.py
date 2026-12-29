#!/usr/bin/env python3
"""
Confere os itens dourados e arco-íris (Config.Loot.Shine) num servidor do Roblox de verdade, no mapa publicado: o Loot e o Carry (servidor), o ShineFX
e o ShineStreet (tela) de avenida/src ligados um no outro: a vitrine, a rua (o boneco no telhado e o cartaz), as costas, a entrega e a rodada.
As lojinhas são as do gerador de agora (builder/small_shops.py), no lugar das do mapa publicado: as que ainda não foram para o ar também entram.

    python3 avenida/tools/smoke/dourados_check.py             # confere
    python3 avenida/tools/smoke/dourados_check.py --script    # só escreve o script

Dublês: o jogador (um boneco R15), o terreno e a carteira; os modelos entram como peças com os nomes, o meio e a caixa dos do Blender (models.json),
prontos pelo Models e postos na vitrine pelo Swaps de verdade. Não exercitado: segurar E (só com jogador), como fica na tela, o som e um celular.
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
import smallshops_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "ShineFX", "ShineStreet")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def spots():
    """As lojas do mapa: as grandes e as lojinhas que o gerador monta."""
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import common
    import small_shops

    return {*common.SHOPS, *small_shops.SHOPS}


def models():
    """Os modelos dos itens das vitrines e os três da rua: a caixa e o meio de cada peça."""
    names = {"ArcoIris", "BaseInflavel", "CavaleteOferta"}
    for file, prefix in (("LootSpots", "Item"), ("SmallLootSpots", "")):
        with open(os.path.join(game_check.SHARED, file + ".luau"), encoding="utf-8") as f:
            names |= {prefix + n for n in re.findall(r'Item = "(\w+)"', f.read())}
    rows = []
    with open(MODELS, encoding="utf-8") as f:
        for m in json.load(f):
            if m["name"] in names:
                parts = ", ".join('{ "%s", %s }' % (n, ", ".join(map(str, c))) for n, c in m["part_centers"].items() if n != "Pivot")
                rows.append('{ "%s", { %s }, { %s }, { %s } }' % (m["name"], ", ".join(map(str, m["min"])), ", ".join(map(str, m["max"])), parts))
    assert len(rows) == len(names), names
    return "local MODELS: any = { " + ",\n".join(rows) + " }"


def build_script():
    # Pace: o tropeço da perseguição, que o Carry pergunta (só existe depois de juntar a polícia nova)
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Registry", "Models", "Swaps", "Pace", "Indoors", "Loot", "Carry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in MODULES]),
        models(), "local TREE = " + game_check.lua_inst(smallshops_check.small_tree()),
        museum_check.HEAD.replace('Workspace:FindFirstChild("BigHeists") }', 'Workspace:FindFirstChild("SmallShops") }'),
        museum_check.build_node_source(), BODY,
    ])


BODY = r"""
buildNode(TREE, Workspace)
local CollectionService = game:GetService("CollectionService")
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local RealRun = game:GetService("RunService")
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local place = Instance.new("Folder")
place.Name, place.Parent = "DouradosStage", Workspace
local body = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
body.HumanoidRootPart.Anchored = true
body.Parent = place
local attributes = Instance.new("Folder")
local player = {
	Character = body, UserId = 1, Name = "Eu", Parent = true, CharacterRemoving = signal(), CharacterAdded = signal(),
	GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
	GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
	WaitForChild = function() return playerGui end, FindFirstChild = function() return playerGui end, FindFirstChildOfClass = function() return playerGui end,
}
local beat = signal()
_G.Tela = {
	Players = { LocalPlayer = player, GetPlayers = function() return { player } end, PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayerFromCharacter = function() return nil end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = signal(), PreRender = signal(), PreSimulation = signal(), IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Config, LootRules, Locale, ShopBook = require(Shared.Config), require(Shared.LootRules), require(Shared.Locale), require(Shared.ShopBook)
	Locale.Set("pt")
	local S = Config.Loot.Shine
	local W, chances = S.Street, { S.Ouro.Chance, S.ArcoIris.Chance }
	local function odds(gold, rainbow) S.Ouro.Chance, S.ArcoIris.Chance = gold, rainbow end

	-- os modelos, prontos pelo Models de verdade (que põe o pivô no meio da caixa) e postos nas vitrines do mapa pelo Swaps
	local models = Instance.new("Folder")
	models.Name = "Models3D"
	local Models, Swaps = require(GameFolder.Models), require(GameFolder.Swaps)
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
	local shops = {}
	for _, home in { Workspace.Shops, Workspace.SmallShops } do
		for _, shop in home:GetChildren() do
			local list = shop:FindFirstChild("LootItems")
			for _, inst in if list then list:GetChildren() else {} do
				local id = inst:GetAttribute("ShopId")
				shops[id] = shops[id] or {}
				shops[id][inst:GetAttribute("Slot")] = inst
				Swaps.Apply(inst, models[inst:GetAttribute("Model3D")])
			end
		end
	end

	-- o servidor de verdade (Loot e Carry), com a rodada, a carteira e o terreno de mentira
	local Registry = require(GameFolder.Registry)
	local index, turn, all, told, events, wallet = 5, nil, {}, {}, {}, 0
	local home = false
	Registry.Remotes = {
		NotifyAll = function(key, args) table.insert(all, { key, args and args.shop }) end, NotifyPlayer = function(_, key) table.insert(told, key) end,
		Event = { FireClient = function(_, _, name, data) table.insert(events, { name, data }) end }, Effect = { FireAllClients = function() end },
	}
	Registry.ShopStock = { Round = function() return index end, OnRound = function(fn) turn = fn end }
	Registry.Economy = { AddWallet = function(_, v) wallet += v end, Push = function() end }
	Registry.Data = { Get = function() return { Data = { Stats = { Delivered = 3 }, Weapons = {}, Blueprints = {}, Decoders = {}, Pistons = {} } } end }
	Registry.Plots = { Of = function() return place end, IsInside = function() return home end }
	local Loot, Carry = require(GameFolder.Loot), require(GameFolder.Carry)
	Registry.Loot, Registry.Carry = Loot, Carry
	Carry.Init()
	odds(0, 0)
	Loot.Init()
	local function nextRound() index += 1 turn(index) end

	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local FX, UIKit = require(Client.FX), require(Client.UIKit)
	UIKit.viewport = function() return Vector2.new(1280, 720) end
	local heard = {}
	local realSound = FX.Sound
	FX.Sound = function(name, pos, volume, speed) table.insert(heard, name) return realSound(name, pos, volume, speed) end
	local ShineFX, Street = require(Client.ShineFX), require(Client.ShineStreet)
	local cost, frames, worst = 0, 0, 0
	pump = RealRun.Heartbeat:Connect(function(dt)
		local t0 = os.clock()
		beat:Fire(dt)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
	end)
	local function meter() cost, frames, worst = 0, 0, 0 end
	local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
	local function show(shop) for _, s in Street.Shows() do if s.Shop == shop then return s end end return nil end
	local function box(model)
		local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency < 1 then
				local h = p.CFrame.XVector:Abs() * p.Size.X / 2 + p.CFrame.YVector:Abs() * p.Size.Y / 2 + p.CFrame.ZVector:Abs() * p.Size.Z / 2
				low, high = low:Min(p.Position - h), high:Max(p.Position + h)
			end
		end
		return low, high
	end
	local function pieces(inst)
		local list = {}
		for _, d in inst.Model3D:GetDescendants() do if d:IsA("BasePart") then table.insert(list, d) end end
		return list
	end
	local function look(inst) -- a cor, o material e o reflexo de cada peça do item, numa linha só
		local out = {}
		for _, p in pieces(inst) do table.insert(out, p.Color:ToHex() .. p.Material.Name .. string.format("%.2f", p.Reflectance) .. string.format("%.1f", p.Transparency)) end
		return table.concat(out, " ")
	end
	local function lamp(inst) return inst:FindFirstChild("ItemLight", true):FindFirstChildWhichIsA("Light", true) end
	local function place_of(shop) return Workspace:FindFirstChild("Brilho_" .. shop, true) end
	local function named(root_, name) local list = {} for _, d in root_:GetDescendants() do if d.Name == name then table.insert(list, d) end end return list end
	local function spot(shop) return W.Spots[shop] end

	-- 1) nada brilha: a tela não cria nem roda nada
	local idle = beat:Count()
	ShineFX.Start()
	Street.Start()
	task.wait(0.3)
	r.idle = { #Street.Shows(), beat:Count() - idle, #CollectionService:GetTagged("Shine") }

	-- 2) uma coxinha de ouro na Pastelaria
	local slot
	for s, inst in shops.Pastelaria do if inst:GetAttribute("Item") == "Coxinha" then slot = s end end
	local item = shops.Pastelaria[slot]
	local before, lampBefore = look(item), { lamp(item).Color:ToHex(), lamp(item).Range, lamp(item).Brightness }
	local roof = Config.Loot.Shine.Street.Spots.Pastelaria.Roof -- o letreiro dela, visto da rua
	camera.CFrame = CFrame.lookAt(Vector3.new(roof[1] - 26, 8, 10), Vector3.new(roof[1], 20, Config.Map.AvenueWidth / 2 + 13))
	r.forced = Loot.Shine("Pastelaria", slot, "Ouro")
	r.opens = until_(1, function() return show("Pastelaria") ~= nil end)
	local seen = { 99, 0, 0 } -- enquanto enche: o menor, o maior e quantos quadros com tamanhos diferentes
	local t0, last = os.clock(), 0
	while os.clock() - t0 < W.Fill + 0.1 do
		task.wait()
		local low, high = box(show("Pastelaria").Giant)
		local tall = high.Y - low.Y
		seen = { math.min(seen[1], tall), math.max(seen[2], tall), seen[3] + (if math.abs(tall - last) > 0.01 then 1 else 0) }
		last = tall
	end
	r.fills = seen
	r.stands = until_(2, function() return show("Pastelaria").Phase == "fica" end)
	local s = show("Pastelaria")
	local low, high = box(s.Giant)
	r.giant = { high.Y - low.Y, low.Y - spot("Pastelaria").Roof[2], ((low + high) / 2 - Vector3.new(spot("Pastelaria").Roof[1], (low.Y + high.Y) / 2, spot("Pastelaria").Roof[3])).Magnitude, high.X - low.X }
	local set = place_of("Pastelaria")
	local ringLow = box(set.BaseInflavel)
	r.ring = { ringLow.Y - spot("Pastelaria").Roof[2], set.BaseInflavel:GetExtentsSize().X } -- a largura no giro dela
	r.ghosts, r.solid, r.count = true, 0, 0
	for _, d in set:GetDescendants() do
		if d:IsA("BasePart") then
			r.count += 1
			if d.CanCollide or d.CanQuery or d.CanTouch or not d.Anchored then r.solid += 1 end
		end
	end
	r.ropes, r.ropeLong = 0, {}
	for _, d in set:GetDescendants() do
		if d:IsA("Beam") and d.Enabled then
			r.ropes += 1
			table.insert(r.ropeLong, (d.Attachment0.WorldPosition - d.Attachment1.WorldPosition).Magnitude)
		end
	end
	r.lights = {}
	for _, p in named(set, "Refletor") do table.insert(r.lights, p.PointLight.Enabled and p.PointLight.Color:ToHex() or "apagada") end
	-- o cartaz, na calçada
	local bLow, bHigh = box(s.Board)
	r.board = { bLow.Y - W.Floor, bHigh.Y - bLow.Y, math.min(math.abs(bLow.Z), math.abs(bHigh.Z)) }
	r.sheets = {}
	for _, gui in named(s.Board, "Cartaz") do
		table.insert(r.sheets, { gui.Hoje.Text, gui.Item.Text, gui.Graca.Text, gui.Carimbo.Visible, gui.Hoje.Font.Name, gui.Parent.CFrame.LookVector.X, gui.Parent.CFrame.UpVector.Y })
	end
	-- o item na vitrine
	r.gold = { warm = 0, n = 0 }
	for _, p in pieces(item) do
		r.gold.n += 1
		if p.Color.R >= p.Color.G and p.Color.G > p.Color.B and p.Material == Enum.Material.SmoothPlastic and math.abs(p.Reflectance - S.Look.Mirror.Ouro) < 0.001 then r.gold.warm += 1 end
	end
	r.goldLight = { lamp(item).Color:ToHex(), lamp(item).Range, item:FindFirstChild("ShineGlints", true) ~= nil, item:FindFirstChild("ShineLight", true) ~= nil }
	-- o brilho que sobe: em algum momento as peças mudam e voltam
	local still, moved = look(item), false
	until_(3, function() moved = look(item) ~= still return moved end)
	r.sweeps = moved
	r.price = LootRules.Value(ShopBook.Find("Pastelaria").Money, item:GetAttribute("Rarity"), item:GetAttribute("Shine"))

	-- 3) um arco-íris na mesma loja passa na frente: um murcha, o outro enche
	local other = if slot == 1 then 2 else 1
	Loot.Shine("Pastelaria", other, "ArcoIris")
	r.swap = until_(6, function() local n = show("Pastelaria") return n ~= nil and n.Shine == "ArcoIris" and n.Phase == "fica" end)
	s, set = show("Pastelaria"), place_of("Pastelaria")
	r.arch = set:FindFirstChild("ArcoIris") ~= nil
	if r.arch then
		local aLow, aHigh = box(set.ArcoIris)
		local gLow, gHigh = box(s.Giant)
		r.archAt = { aLow.Y - spot("Pastelaria").Roof[2], aHigh.Y - aLow.Y, aHigh.Y - gLow.Y, ((aLow + aHigh) / 2).Z - ((gLow + gHigh) / 2).Z, gHigh.Y - gLow.Y }
	end
	local hues, a = {}, look(shops.Pastelaria[other])
	for _, p in named(set, "Refletor") do table.insert(hues, (p.PointLight.Color:ToHSV())) end
	r.hues = hues
	local first = s.Giant:FindFirstChildWhichIsA("BasePart", true)
	local c1 = first.Color:ToHex()
	task.wait(0.4)
	r.turns = { look(shops.Pastelaria[other]) ~= a, first.Color:ToHex() ~= c1 }
	r.boardName = named(s.Board, "Cartaz")[1].Item.Text

	-- 4) alguém levou o arco-íris: ele voa, o cartaz leva o carimbo, e o dourado que sobrou volta para o telhado
	local sounds = #heard
	r.took = Loot.Take("Pastelaria", other)
	r.flies = until_(1, function() local n = show("Pastelaria") return n and n.Phase == "voa" end)
	task.wait(0.3)
	s = show("Pastelaria")
	r.stamp = { named(s.Board, "Cartaz")[1].Carimbo.Visible, named(s.Board, "Cartaz")[1].Carimbo.Texto.Text, named(s.Board, "Cartaz")[1].Item.Text }
	r.dark = { lamp(shops.Pastelaria[other]).Enabled, pieces(shops.Pastelaria[other])[1].Transparency }
	local pLow, pHigh = box(s.Giant)
	r.loose = (pLow.Y + pHigh.Y) / 2 - spot("Pastelaria").Roof[2]
	r.sounds = {}
	for i = sounds + 1, #heard do table.insert(r.sounds, heard[i]) end
	r.again = until_(W.Gone + 6, function() local n = show("Pastelaria") return n ~= nil and n.Shine == "Ouro" and n.Phase == "fica" end)

	-- 5) a polícia devolveu: o arco-íris volta para a vitrine como era, e para a rua
	r.restored = { Loot.Restore("Pastelaria", other, index), shops.Pastelaria[other]:GetAttribute("Shine") }
	r.back = until_(6, function() local n = show("Pastelaria") return n ~= nil and n.Shine == "ArcoIris" end)

	-- 6) a rodada virou sem ninguém pegar: murcha, e as peças voltam às cores de antes
	until_(4, function() return show("Pastelaria").Phase == "fica" end)
	nextRound()
	r.wilts = until_(0.5, function() local n = show("Pastelaria") return n and n.Phase == "murcha" end)
	r.clean = until_(4, function() return #Street.Shows() == 0 end)
	task.wait(0.1)
	r.as_before = { look(item) == before, lamp(item).Color:ToHex() == lampBefore[1] and lamp(item).Range == lampBefore[2] and lamp(item).Brightness == lampBefore[3],
		item:FindFirstChild("ShineGlints", true) == nil, place_of("Pastelaria") == nil, beat:Count() - idle, #CollectionService:GetTagged("Shine") }

	-- 7) a rodada em que tudo nasce arco-íris (no jogo, nunca): o aviso de cada um, todas as lojas de pé e o que isso custa
	table.clear(all)
	odds(0, 1)
	nextRound()
	odds(chances[1], chances[2])
	r.live = #CollectionService:GetTagged("Shine")
	r.news = 0
	for _, n in all do if n[1] == "LOOT_RAINBOW" and ShopBook.Any(n[2]) then r.news += 1 end end
	r.shops, r.slots = 0, 0
	for shop in W.Spots do
		r.shops += 1
		for _ in shops[shop] or {} do r.slots += 1 end
	end
	r.stand = until_(8, function() local n = 0 for _, x in Street.Shows() do if x.Phase == "fica" then n += 1 end end return n == r.shops end)
	meter()
	task.wait(1.5)
	r.cost = { cost / math.max(frames, 1) * 1000, worst * 1000, frames }
	-- em cada loja: o pé no telhado (o raio só acha o que colide) e o cartaz na calçada. O raio das lojinhas só olha para a lojinha: no mapa publicado
	-- pode estar ainda o prédio que saiu para ela entrar (se algo do mapa novo atravessa o boneco, quem acha é o test_dourados.py)
	r.roofs, r.floors = {}, {}
	for shop, at in W.Spots do
		local params, small = RaycastParams.new(), Workspace.SmallShops:FindFirstChild(shop)
		params.RespectCanCollide = true
		if small then
			params.FilterType = Enum.RaycastFilterType.Include
			params.FilterDescendantsInstances = { small }
		end
		local hit = Workspace:Raycast(Vector3.new(at.Roof[1], 60, at.Roof[3]), Vector3.new(0, -58, 0), params)
		r.roofs[shop] = if hit then at.Roof[2] - hit.Position.Y else 99
		hit = Workspace:Raycast(Vector3.new(at.Board[1], 12, at.Board[2]), Vector3.new(0, -14, 0), params)
		r.floors[shop] = if hit then W.Floor - hit.Position.Y else 99
	end
	nextRound() -- o sorteio de verdade: poucos
	r.few = 0
	for _, t in CollectionService:GetTagged("Shine") do if t:GetAttribute("Slot") then r.few += 1 end end
	odds(0, 0)
	nextRound()
	r.empties = until_(8, function() return #Street.Shows() == 0 end)

	-- 8) nas costas: maior, vestido, e apagado quando a pessoa se esconde; no chão continua; a entrega leva o acabamento
	local value = LootRules.Value(ShopBook.Find("Quiosque").Money, "Epico", "ArcoIris")
	r.gave = Carry.Give(player, { Kind = "loot", Amount = value, ShopId = "Quiosque", Item = "BoiaFlamingo", Rarity = "Epico", Shine = "ArcoIris", Slot = 4, Round = index })
	local bag = body:FindFirstChild("MaloteBack")
	task.wait(0.2)
	local size = bag:GetExtentsSize()
	r.bag = { math.max(size.X, size.Y, size.Z) / Config.Carry.ItemBackSize, bag:GetAttribute("Shine"), bag:FindFirstChild("ShineLight", true) ~= nil and bag:FindFirstChild("ShineLight", true).Enabled }
	c1 = bag:FindFirstChildWhichIsA("BasePart"):FindFirstAncestorOfClass("Model") and bag:FindFirstChildWhichIsA("BasePart").Color:ToHex()
	task.wait(0.4)
	r.bagTurns = bag:FindFirstChildWhichIsA("BasePart").Color:ToHex() ~= c1
	body:SetAttribute("Hidden", true)
	task.wait(0.1)
	r.hidden = bag:FindFirstChild("ShineLight", true).Enabled or bag:FindFirstChild("ShineGlints", true).Enabled
	body:SetAttribute("Hidden", nil)
	task.wait(0.1)
	r.shown = bag:FindFirstChild("ShineLight", true).Enabled
	Carry.Drop(player, "knocked")
	task.wait(0.2)
	local fallen = Workspace.Drops:FindFirstChild("MaloteDrop")
	r.fallen = { fallen and fallen:GetAttribute("Shine"), fallen and fallen:FindFirstChild("ShineGlints", true) ~= nil }
	if fallen then fallen:Destroy() end
	Carry.Give(player, { Kind = "loot", Amount = value, ShopId = "Quiosque", Item = "BoiaFlamingo", Rarity = "Epico", Shine = "ArcoIris", Slot = 4, Round = index })
	task.wait(1.2)
	home = true
	r.arrives = until_(3, function() return not Carry.IsCarrying(player) end)
	r.delivered = {}
	for _, e in events do if e[1] == "Delivered" then r.delivered = { e[2].item, e[2].rarity, e[2].shine, e[2].amount, wallet, value } end end

	-- 9) gráficos leves e menos movimento: sem luz nem brilhinhos, parado; aparece e some sem pular
	attributes:SetAttribute("LowGfx", true)
	attributes:SetAttribute("LessMotion", true)
	Loot.Shine("Quiosque", 4, "ArcoIris")
	r.calmOpens = until_(3, function() local n = show("Quiosque") return n and n.Phase == "fica" end)
	set, s = place_of("Quiosque"), show("Quiosque")
	r.low = { #named(set, "Refletor"), #named(set, "ShineGlints"), #named(shops.Quiosque[4], "ShineGlints") }
	for _, d in set:GetDescendants() do if d:IsA("ParticleEmitter") or d:IsA("Light") then r.low[1] += 1 end end
	local was = s.Giant:FindFirstChildWhichIsA("BasePart", true).CFrame
	task.wait(0.4)
	r.calm = (s.Giant:FindFirstChildWhichIsA("BasePart", true).Position - was.Position).Magnitude
	Loot.Take("Quiosque", 4)
	r.calmGoes = until_(1, function() return show("Quiosque").Phase == "murcha" end)
	task.wait(0.2)
	r.calmStamp = named(show("Quiosque").Board, "Cartaz")[1].Carimbo.Visible
	r.calmClean = until_(W.Gone + 3, function() return #Street.Shows() == 0 end)
	attributes:SetAttribute("LowGfx", nil)
	attributes:SetAttribute("LessMotion", nil)

	-- 10) sem os modelos da rua enviados (como hoje): a boia, o cavalete e o boneco em peças simples; só o arco não aparece
	for _, name in { "ArcoIris", "BaseInflavel", "CavaleteOferta" } do models[name]:Destroy() end
	nextRound()
	Loot.Shine("Quiosque", 4, "ArcoIris")
	r.plain = until_(4, function() local n = show("Quiosque") return n and n.Phase == "fica" end)
	set, s = place_of("Quiosque"), show("Quiosque")
	bLow, bHigh = box(s.Board)
	r.plainSet = { #named(set, "Boia1"), set:FindFirstChild("ArcoIris") == nil, bLow.Y - W.Floor, bHigh.Y - bLow.Y, #named(s.Board, "Cartaz") }
	Client:Destroy()
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
playerGui:Destroy() place:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(value, want, slack):
        return isinstance(value, (int, float)) and abs(value - want) <= slack

    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("idle") == [0, 0, 0], f"sem item especial a tela não cria nem roda nada ({get('idle')})")
    row(get("forced") and get("opens") and get("stands"), "a coxinha de ouro acorda a rua")
    fills = get("fills") or [99, 0, 0]
    row(fills[0] < 6 and 15.5 < fills[1] < 18 and fills[2] > 20, f"o boneco enche subindo e passa um pouco do tamanho antes de assentar ({fills})")
    g = get("giant") or [0, 9, 9, 0]
    row(near(g[0], 15, 0.9) and 0.2 < g[1] < 1.2 and g[2] < 1.5, f"15 studs de altura, com o pé na boia, em cima da loja (altura {g[0]:.1f}, pé {g[1]:.2f} acima do telhado, {g[2]:.2f} do ponto)")
    ring = get("ring") or [9, 0]
    row(abs(ring[0]) < 0.35 and 10 < ring[1] < 18, f"a boia encosta no telhado ({ring[0]:.2f}) e tem {ring[1]:.1f} studs")
    row(get("solid") == 0 and (get("count") or 0) > 10, f"nenhuma das {get('count')} peças atrapalha quem passa ou atira")
    ropes = get("ropeLong") or [0]
    row(get("ropes") == 3 and min(ropes) > 4 and max(ropes) < 16, f"três cordas até os tijolos ({', '.join('%.1f' % v for v in ropes)} studs)")
    row(get("lights") == ["ffc430"] * 2, f"dois refletores dourados ({get('lights')})")
    board = get("board") or [9, 0, 0]
    row(abs(board[0]) < 0.2 and 4 < board[1] < 5 and board[2] > 19.4, f"o cavalete no chão da calçada ({board[0]:.2f}), com {board[1]:.1f} studs, a partir de |z| {board[2]:.1f}")
    sheets = get("sheets") or []
    row(len(sheets) == 2 and all(v[0] == "HOJE TEM!" and v[1] == "COXINHA DE OURO" and v[2] and v[3] is False and v[4] == "PermanentMarker" for v in sheets), f"o cartaz escrito dos dois lados, sem carimbo ({sheets[:1]})")
    row(len(sheets) == 2 and sheets[0][5] * sheets[1][5] < -0.5 and all(v[6] > 0.9 for v in sheets), "uma folha para quem vem e a outra para quem volta")
    gold = get("gold") or {}
    row(gold.get("n", 0) > 0 and gold.get("warm") == gold.get("n"), f"o próprio item vira ouro, peça por peça ({gold})")
    row(get("goldLight") == ["ffc430", 15, True, False], f"a luz da vitrine fica dourada e saem brilhinhos ({get('goldLight')})")
    row(get("sweeps") is True and get("price") == 75, f"de tempos em tempos um brilho sobe por ele; vale ${get('price')}")
    row(get("swap") is True, "um arco-íris na mesma loja toma o lugar do dourado")
    arch = get("archAt") or [9, 0, 0, 0, 0]
    row(get("arch") and abs(arch[0]) < 0.35 and 13 < arch[1] < 16 and arch[3] > 3, f"o arco de pé atrás do boneco ({', '.join('%.1f' % v for v in arch)})")
    hues = get("hues") or [0, 0]
    row(len(hues) == 2 and abs(hues[0] - hues[1]) > 0.1 and get("turns") == [True, True], f"as cores passam pelo item, pelo boneco e pelos refletores ({hues}, {get('turns')})")
    row("ARCO-ÍRIS" in (get("boardName") or ""), f"o cartaz muda junto ({get('boardName')})")
    row(get("took") and get("flies") and (get("loose") or 0) > 7, f"alguém levou: o boneco sai voando ({get('loose')} studs acima do telhado)")
    stamp = get("stamp") or [False, "", ""]
    row(stamp[0] is True and stamp[1] == "JÁ ERA!" and "ARCO-ÍRIS" in stamp[2], f"e o cartaz leva o carimbo ({stamp})")
    row(get("dark") == [False, 1], "na vitrine a luz e o item somem")
    row({"Slip", "Hit_Chinelo"} <= set(get("sounds") or []), f"com os sons da fuga e do carimbo ({get('sounds')})")
    row(get("again") is True, "depois a rua mostra o dourado que sobrou na loja")
    row(get("restored") == [True, "ArcoIris"] and get("back") is True, "a polícia devolveu: ele volta para a vitrine como era")
    row(get("wilts") and get("clean"), "a rodada virou sem ninguém pegar: ele murcha e some")
    row(get("as_before") == [True, True, True, True, 0, 0], f"o item e a luz voltam exatamente ao que eram, e nada fica rodando ({get('as_before')})")
    # o Lendário é o único que não nasce especial em toda rodada: ele só vem de vez em quando
    row(get("news") == get("live") and (get("slots") or 0) - 5 <= (get("live") or 0) <= (get("slots") or 0), f"cada arco-íris avisa o servidor inteiro em que loja está ({get('news')} de {get('live')}, em {get('slots')} lugares de item)")
    count = get("shops") or 0
    row(get("stand") is True and count == len(spots()), f"as {count} lojas aguentam um boneco ao mesmo tempo")
    cost = get("cost") or [99, 99, 0]
    row(cost[0] < 2, f"o que custa no pior caso, tudo arco-íris: {cost[0]:.2f} ms por quadro (o pior, {cost[1]:.1f} ms, em {cost[2]})")
    roofs, floors = get("roofs") or {}, get("floors") or {}
    off = {k: round(v, 2) for k, v in roofs.items() if not -0.05 <= v <= 1.8}
    row(len(roofs) == count and not off, f"nas {count} lojas, o pé do boneco no telhado {off or ''}")
    off = {k: round(v, 2) for k, v in floors.items() if abs(v) > 0.12}
    row(len(floors) == count and not off, f"e o cavalete na calçada {off or ''}")
    row((get("few") or 0) < 10 and get("empties"), f"com o sorteio do jogo, uma rodada traz poucos ({get('few')} no mapa inteiro)")
    bag = get("bag") or [0, "", False]
    row(get("gave") and near(bag[0], 1.4, 0.02) and bag[1:] == ["ArcoIris", True] and get("bagTurns"), f"nas costas ele vai 1,4 vez maior, com luz e as cores passando ({bag})")
    row(get("hidden") is False and get("shown") is True, "escondido, ele apaga e não entrega a pessoa; ao sair, acende")
    row(get("fallen") == ["ArcoIris", True], f"caído no chão continua arco-íris ({get('fallen')})")
    done = get("delivered") or []
    row(get("arrives") and done[:3] == ["BoiaFlamingo", "Epico", "ArcoIris"] and done[3] == done[4] == done[5] == 21600, f"a entrega paga uma vez e leva o acabamento ({done})")
    row(get("calmOpens") and get("low") == [0, 0, 0] and near(get("calm"), 0, 0.001), f"gráficos leves e menos movimento: sem luz nem brilhinhos, parado ({get('low')}, {get('calm')})")
    row(get("calmGoes") and get("calmStamp") and get("calmClean"), "e some no lugar, sem voar, com o carimbo no cartaz")
    plain = get("plainSet") or [0, False, 9, 0, 0]
    row(get("plain") and plain[:2] == [1, True] and abs(plain[2]) < 0.6 and plain[3] > 3.5 and plain[4] == 2, f"sem os modelos novos enviados, a boia e o cavalete de peças ({plain})")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Shine|Loot|Carry|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("dos dourados", script, "150s")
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
