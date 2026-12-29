#!/usr/bin/env python3
"""
Confere o carro-forte do começo ao fim (Config.Armored) num servidor do Roblox de verdade, no mapa publicado: o Armored, o NoteRain, o Bonus e o
Combat (servidor) ligados no ArmoredTruck e no NoteRain (tela) de avenida/src, com três jogadores de mentira: dois batem, um só olha.

    python3 avenida/tools/smoke/forte_check.py             # confere
    python3 avenida/tools/smoke/forte_check.py --script    # só escreve o script
    python3 avenida/tools/smoke/forte_check.py --dump <a.json>   # também grava as placas dele (vida, fala, buzina, coroa), para desenhar o estudo

Dublês: os jogadores (atributos e PlayerGui), o save e a carteira. Na estrada o relógio do servidor anda mais depressa; no portão, na freada e na
praça, na hora de verdade. O modelo do Blender entra como caixas com os nomes e os lugares do models.json; sem ele, o caminhão de peças.
Não exercitado: como fica na tela, o som, um celular, e a rede entre a tela e o servidor.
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

CLIENT = ("UISound", "Skin", "UIKit", "Toy", "Juice", "BodyAnim", "FX", "NoteRain", "ModelCull", "ArmoredTruck")
SERVER = ("Registry", "Models", "Bonus", "NoteRain", "Armored", "Pace", "Combat")
MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")


def modelo():
    """O caminhão do Blender: o nome e o meio de cada peça."""
    with open(MODELS, encoding="utf-8") as f:
        row = next(m for m in json.load(f) if m["name"] == "CarroForte")
    parts = ", ".join('{ "%s", %s, %s, %s }' % (n, *c) for n, c in sorted(row["part_centers"].items()))
    return "local FORTE: any = { %s }" % parts


def arvore():
    """O gravador da árvore das telas é o do screens_check."""
    text = screens_check.PRELUDE
    return "\n".join(['local TextService = game:GetService("TextService")', "local press: any = {}", "local AssetIds = require(Shared.AssetIds)",
                      text[text.index("local images = {}"):text.index("local panels = playerGui.AvenidaPanels")]])


def build_script():
    players = 'game:GetService("Players")'
    server = [(n, t.replace(players, "(_G.Tela.Players :: any)")) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    remotes = 'ReplicatedStorage:WaitForChild("Remotes")'
    mood = 'require(script.Parent:WaitForChild("Mood"))'  # a cara do cachorro (o Mood de verdade é o do cenas_check): aqui só se anota
    client = [(n, screens_check.client_source(n).replace(remotes, "(_G.Tela.Remotes :: any)").replace(mood, "(_G.Tela.Mood :: any)")) for n in CLIENT]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(server), "local CLIENT_SOURCES = " + game_check.lua_list(client),
        modelo(), museum_check.HEAD, arvore(), BODY,
    ])


BODY = r"""
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	return s
end
local faces = {}
local RealRun = game:GetService("RunService")
local place = Instance.new("Folder")
place.Name, place.Parent = "ForteStage", Workspace
local all, byCharacter = {}, {}
local function person(id, name, at)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.Name = name
	for _, p in m:GetDescendants() do if p:IsA("BasePart") then p.Anchored = false end end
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
local me, friend, idle = person(11, "Eu", Vector3.new(60, 3, 14)), person(22, "Amigo", Vector3.new(62, 3, 14)), person(33, "Olha", Vector3.new(64, 3, 16))
local beat, effect, attack = signal(), signal(), signal()
local Fake = {
	LocalPlayer = me, GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
	GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
	GetPlayerByUserId = function(_, id) for _, p in all do if p.UserId == id then return p end end return nil end,
}
_G.Tela = {
	Players = Fake,
	Mood = { Pop = function(kind) table.insert(faces, kind) return true end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = beat, RenderStepped = signal(), PreRender = signal(), PreSimulation = signal(), IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
	Remotes = { WaitForChild = function(_, name) return { OnClientEvent = if name == "Effect" then effect else signal() } end },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Config, Rules = require(Shared.Config), require(Shared.ArmoredRules)
	require(Shared.Locale).Set("pt")
	-- a hora de verdade fica longe: durante a conferência só sai o que ela manda sair
	Config.Armored.Offset = Workspace:GetServerTimeNow() % Config.Armored.Every - 5
	Config.Robo.Offset = Config.Armored.Offset -- o relógio dos dois é um só: quem escolhe a próxima saída é o RoboRules.Truck
	local C = Config.Armored
	local L = C.Look

	-- 0) o caminho inteiro contra o mapa publicado: nada sólido dentro da caixa dele, fora o tapume do portão
	do
		local params = OverlapParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, { place }, true
		local hits, seen, tall = {}, {}, 0
		for s = 0, Rules.End(), 3 do
			local x, z, ux, uz = Rules.At(s)
			local at = Vector3.new(x, C.Size.High / 2 + 0.6, z)
			for _, p in Workspace:GetPartBoundsInBox(CFrame.lookAt(at, at + Vector3.new(ux, 0, uz)), Vector3.new(C.Size.Wide + 1, C.Size.High - 0.4, C.Size.Long + 1), params) do
				if p.Name ~= "Barrier" and not p:FindFirstAncestorOfClass("Tool") and not seen[p] then
					seen[p] = true
					table.insert(hits, p:GetFullName())
				end
			end
			tall += 1
		end
		r.road = { tall, hits }
	end

	-- o modelo do Blender, em caixas com os nomes e os lugares dele
	local models = Instance.new("Folder")
	models.Name = "Models3D"
	local made = Instance.new("Model")
	made.Name = "CarroForte"
	for _, row in FORTE do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size = row[1], true, Vector3.one * (if row[1] == "Pivot" then 0.1 else 1)
		p.CFrame = CFrame.new(500 + row[2], 40 + row[3], 300 + row[4]) -- longe da origem: o que vale é o Pivot
		p.Parent = made
	end
	made.Parent = models
	require(GameFolder.Models).Prepare(made)
	models.Parent = ReplicatedStorage

	-- a tela
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local UIKit, FX = require(Client.UIKit), require(Client.FX)
	UIKit.viewport = function() return Vector2.new(844, 390) end
	local tossed, heard, puffs = {}, {}, 0
	local realToss, realSound, realPuff = FX.Toss, FX.Sound, FX.Puff
	FX.Toss = function(thing, ...) tossed[thing.Name] = (tossed[thing.Name] or 0) + 1 return realToss(thing, ...) end
	FX.Sound = function(name, ...) heard[name] = (heard[name] or 0) + 1 return realSound(name, ...) end
	FX.Puff = function(...) puffs += 1 return realPuff(...) end
	local Rain, Truck = require(Client.NoteRain), require(Client.ArmoredTruck)
	Rain.Start()
	Truck.Start()

	-- o servidor
	local saves = {
		[me] = { Tutorial = Config.Tutorial.Steps + 1, Weapons = { Soco = 1 } }, [friend] = { Tutorial = Config.Tutorial.Steps + 1, Weapons = { Soco = 1, TacoAluminio = 1 } },
		[idle] = { Tutorial = 1, Weapons = { Soco = 1 } },
	}
	local wallet, told, drops = { [me] = 0, [friend] = 0, [idle] = 0 }, {}, {}
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function(p) return { Data = saves[p] } end }
	Registry.Economy = { AddWallet = function(p, v) wallet[p] += v end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Remotes = {
		NotifyPlayer = function(p, key) table.insert(told, p.Name .. ":" .. key) end,
		Effect = { FireAllClients = function(_, name, at, extra) effect:Fire(name, at, extra) end },
		Event = { FireClient = function(_, p, kind, data)
			if kind == "NotesDrop" then drops[p] = data end
			if p == me then if kind == "NotesDrop" then Rain.Add(data) elseif kind == "NotesGot" then Rain.Got(data) end end
		end },
		Attack = { OnServerEvent = attack },
	}
	Registry.Bonus = require(GameFolder.Bonus)
	Registry.NoteRain = require(GameFolder.NoteRain)
	Registry.Armored = require(GameFolder.Armored)
	local Armored, NoteRain, Combat = Registry.Armored, Registry.NoteRain, require(GameFolder.Combat)
	local everyone = Fake.GetPlayers
	Fake.GetPlayers = function() return {} end -- (o Init dá as armas a quem já entrou: aqui elas são postas à mão)
	Combat.Init()
	Fake.GetPlayers = everyone
	local function said(line) local n = 0 for _, t in told do if t == line then n += 1 end end return n end

	-- 1) servidor vazio: não sai. Com gente: o aviso, só para quem já passou da lição
	local real = Fake.GetPlayers
	Fake.GetPlayers = function() return {} end
	Armored.Step(0.1, 1000)
	Fake.GetPlayers = real
	local due = Rules.Next(1000)
	Armored.Step(0.1, due - C.Warn - 1)
	r.quiet = #told
	r.held = { Armored.Busy() }
	Armored.Step(0.1, due - C.Warn + 0.5)
	Armored.Step(0.1, due - C.Warn + 1)
	r.held[2] = Armored.Busy()
	r.warned = { said("Eu:ARMORED_SOON"), said("Amigo:ARMORED_SOON"), said("Olha:ARMORED_SOON"), Workspace:FindFirstChild("CarroForte") == nil }

	-- o quadro: o servidor a cada 0,1 s, a tela a cada quadro, a câmera perto dele
	local since, server, rush = 0, true, 0
	local cost, frames, worst = 0, 0, 0
	local watch, follow = nil, true
	pump = RealRun.Heartbeat:Connect(function(dt)
		since += dt
		if server and since >= 0.1 then
			for _ = 0, rush do Armored.Step(since, Workspace:GetServerTimeNow()) end
			since = 0
			for _, p in all do NoteRain.Step(p, Workspace:GetServerTimeNow()) end
		end
		local truck = Workspace:FindFirstChild("CarroForte")
		if truck and follow then
			local at = truck.PrimaryPart.Position
			camera.CFrame = CFrame.lookAt(at + Vector3.new(-26, 16, 26), at)
		end
		local t0 = os.clock()
		beat:Fire(dt)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
		if watch then watch(dt) end
	end)
	local function until_(limit, fn) local t0 = os.clock() while not fn() do if os.clock() - t0 > limit then return false end task.wait() end return true end
	local function truck() return Workspace:FindFirstChild("CarroForte") end
	local function drawn() local f = Workspace:FindFirstChild("AvenidaFX") return f and f:FindFirstChild("CarroForteTela") end
	local function part(name) local f = drawn() return f and f:FindFirstChild(name) end
	local function labels(prefix) local n = 0 for _, c in drawn():GetChildren() do if c.Name:sub(1, #prefix) == prefix then n += 1 end end return n end
	local function s() return truck() and truck():GetAttribute("Motion").X or -1 end
	local function put(p, at) p.Character:PivotTo(CFrame.new(at)) end
	local function rootOf(p) return p.Character.HumanoidRootPart end
	local function board() return me.Gui:FindFirstChild("AvenidaArmored") end
	out.shots = {}
	local function keep(name, gui) if gui and not out.shots[name] then out.shots[name] = { w = gui.Size.X.Offset, h = gui.Size.Y.Offset, lang = "pt", tree = round(dump(gui)) } end end
	local function parkAt(ds) local x, z, ux, uz = Rules.At(Rules.ParkAt()) return Vector3.new(x, 3, z), Vector3.new(ux, 0, uz) end

	-- 2) a saída: o portão enrola, os cones saem da frente e o caminhão da tela anda junto com o do servidor
	local cones, home = Workspace:FindFirstChild("BarrierCones", true), {}
	for _, p in cones and cones:GetDescendants() or {} do if p:IsA("BasePart") and math.abs(p.Position.Z) < L.Gate.Cones then home[p] = p.CFrame end end
	me:SetAttribute("Tutorial", 1)
	Armored.Now()
	r.out = until_(2, function() return truck() ~= nil and drawn() ~= nil end)
	r.pieces = { #drawn():GetChildren(), labels("Lata0"), labels("Lata1"), labels("Roxo"), labels("Dente"), labels("Bandeira"), labels("PortaE") }
	r.eta = { Truck.Eta() == nil }
	me:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
	table.insert(r.eta, Truck.Eta() or -1)
	r.expect = Rules.Eta(0)
	r.gate = until_(2.5, function()
		local g = Workspace.AvenidaFX:FindFirstChild("Gate")
		for _, c in g and g:GetChildren() or {} do if c.Size.Y > L.Gate.H - 0.2 then return true end end
		return false
	end)
	local moved, clear = 0, true
	for p, was in home do
		moved += 1
		if math.abs(p.Position.Z) < 4.6 and p.Position.X > L.Gate.X - 5.1 then clear = false end
	end
	r.cones = { moved, clear }
	local gap = 0
	local t0 = os.clock()
	while os.clock() - t0 < 1.2 do
		task.wait()
		local a, b = part("Anchor").Position, truck().PrimaryPart.Position
		gap = math.max(gap, (Vector3.new(a.X, 0, a.Z) - Vector3.new(b.X, 0, b.Z)).Magnitude)
	end
	r.gap = gap
	local wheel = part("RodaF_FFECC8")
	local w0 = wheel.CFrame.Rotation
	task.wait(0.15)
	r.spin = math.deg(select(2, (w0:Inverse() * wheel.CFrame.Rotation):ToAxisAngle()))
	rush = 5
	until_(6, function() return s() > 60 end)
	rush = 0
	r.shut = until_(3, function() return Workspace.AvenidaFX:FindFirstChild("Gate") == nil end)
	local back = 0
	for p, was in home do if (p.Position - was.Position).Magnitude < 0.01 then back += 1 end end
	r.conesBack = back
	r.caption = board().Root.Caption.Text
	keep("placa_rua", board())

	-- 3) gente na frente: ele freia e buzina, espera, e segue devagar pondo o boneco de lado; ninguém é derrubado
	rush = 6
	until_(8, function() return s() > 300 end)
	rush = 0
	task.wait(0.3)
	-- onde ele está de verdade: com o relógio apressado, o Motion fica para trás
	local function exact()
		local at, best, far = truck().PrimaryPart.Position, 0, 1e9
		for q = math.max(s() - 20, 0), s() + 120, 0.25 do
			local x, z = Rules.At(q)
			local d = (x - at.X) ^ 2 + (z - at.Z) ^ 2
			if d < far then best, far = q, d end
		end
		return best
	end
	local function ahead(d) local x, z, ux, uz = Rules.At(exact() + d) return Vector3.new(x, 3, z), Vector3.new(ux, 0, uz) end
	local stop = ahead(C.Size.Long / 2 + 34)
	put(me, stop + Vector3.new(0, 0, 0.5))
	local slow, honked = 99, false
	table.clear(faces)
	watch = function()
		if truck() then slow = math.min(slow, truck():GetAttribute("Motion").Y) end
		if table.find(faces, "Bravo") then honked = true end -- (buzinou: a corneta treme e o cachorro fica bravo)
	end
	r.braked = until_(6, function() return slow <= C.Speed.Crawl + 0.01 end)
	task.wait(0.15)
	local reach = (stop - truck().PrimaryPart.Position) * Vector3.new(1, 0, 1)
	r.stopped = reach.Magnitude - C.Size.Long / 2
	r.pushed = until_(12, function() return math.abs(rootOf(me).Position.Z - stop.Z) > C.Size.Wide / 2 end)
	watch = nil
	r.horn, r.side, r.knocked = honked, { rootOf(me).Position.Z - stop.Z, rootOf(me).Position.Y - 3 }, me.Character:GetAttribute("Knocked") == true
	until_(3, function() return truck():GetAttribute("Motion").Y > 6 end)

	-- 4) a pancada andando conta, e na rua a vida não passa da metade
	local function hitFrom(p, weapon) attack:Fire(p, weapon) end
	local function beside(p, ds, side) local x, z, ux, uz = Rules.At(exact() + ds) put(p, Vector3.new(x, 3, z) + Vector3.new(-uz, 0, ux) * side) end
	beside(me, 3, C.Size.Wide / 2 + 2)
	hitFrom(me, "Soco")
	r.road1 = truck():GetAttribute("Life")
	rush = 6
	until_(14, function() return Rules.ParkAt() - s() < 45 end)
	rush = 0
	put(me, Vector3.new(60, 3, 14))

	-- 5) a praça: para na vaga, fica sólido, come o pastel, e a legenda conta a pausa
	r.parked = until_(9, function() return truck():GetAttribute("Phase") == "parked" end)
	task.wait(0.4)
	local center, forward = parkAt()
	local box = truck().PrimaryPart
	r.bay = { box.Position.X, box.Position.Z, part("Solid").CanCollide, labels("Pastel") > 0 or part("Item_E8A03C") ~= nil or #drawn():GetChildren() }
	r.pause = board().Root.Caption.Text
	r.etaParked = Truck.Eta() == nil
	r.look = { (part("Anchor").Position - Vector3.new(box.Position.X, part("Anchor").Position.Y, box.Position.Z)).Magnitude, math.abs(part("Lata0_1CA082").Position.Y - 3.83 - L.Ground) }

	-- 6) a pancadaria: o soco e o taco, com o amigo no meio, e os três amassados
	local left = Vector3.new(0, 0, 1) -- o lado do meio da praça
	put(me, center + left * (C.Size.Wide / 2 + 2) - forward * 2)
	put(friend, center + left * (C.Size.Wide / 2 + 3.4) - forward * 2)
	for _, p in { me, friend } do rootOf(p).CFrame = CFrame.lookAt(rootOf(p).Position, Vector3.new(center.X, rootOf(p).Position.Y, center.Z)) end
	local bat = Instance.new("Tool")
	bat.Name = "TacoAluminio"
	bat:SetAttribute("WeaponId", "TacoAluminio")
	bat.Parent = friend.Character
	local stamina = me.Character:GetAttribute("Stamina")
	local stages, tilt, hits = {}, 0, 0
	table.clear(faces)
	watch = function()
		if not drawn() then return end
		for i = 0, 3 do if labels("Lata" .. i) > 0 and stages[#stages] ~= i then table.insert(stages, i) end end
		if labels("Lata") > 0 then tilt = math.max(tilt, math.abs(drawn():FindFirstChild("Chassi_1A1C28").CFrame.UpVector.Z)) end
	end
	local before = truck():GetAttribute("Life")
	hitFrom(me, "Soco")
	r.punch = { before, truck():GetAttribute("Life") }
	cost, frames, worst = 0, 0, 0
	t0 = os.clock()
	local cameraWas = camera.CameraType
	while truck():GetAttribute("Phase") == "parked" and os.clock() - t0 < 60 do
		hitFrom(friend, "TacoAluminio")
		if os.clock() - t0 < 6 then hitFrom(me, "Soco") end
		task.wait(0.1)
	end
	r.fight = os.clock() - t0
	r.fightCost = { cost / math.max(frames, 1) * 1000, worst * 1000, frames }
	task.wait(0.5)
	watch = nil
	r.stages, r.faces, r.tilt = stages, table.clone(faces), math.deg(math.asin(math.min(tilt, 1)))
	r.safe = { stamina, me.Character:GetAttribute("Stamina") }

	-- 7) estourou: as portas voam, a bandeira aparece, a coroa vai para quem mais bateu, e cada um tem as suas notas
	r.broken = { truck():GetAttribute("Phase"), truck():GetAttribute("Top"), labels("PortaE"), labels("Bandeira"), labels("Dente"), Armored.Hitbox() == nil, camera.CameraType == cameraWas }
	r.tossed, r.heard = tossed, heard
	r.crown = me.Gui:FindFirstChild("AvenidaCrown") ~= nil and me.Gui.AvenidaCrown.Adornee == friend.Character.Head
	keep("coroa", me.Gui:FindFirstChild("AvenidaCrown"))
	local function sumOf(d) local n = 0 for _, v in d and d.Values or {} do n += v end return n end
	r.drops = { drops[me] and #drops[me].Values or 0, sumOf(drops[me]), drops[friend] and #drops[friend].Values or 0, sumOf(drops[friend]), drops[friend] and drops[friend].Gold or 0, drops[idle] == nil }
	r.want = { Rules.Zone(saves[me].Weapons), Rules.Zone(saves[friend].Weapons) }
	r.toldBroke = { said("Eu:ARMORED_BROKE"), said("Amigo:ARMORED_TOP"), said("Olha:ARMORED_BROKE") + said("Olha:ARMORED_TOP") }
	local inside = 0
	for _, p in drops[me].Points do local f, side = Rules.Local(Rules.ParkAt(), p.X or p[1], p.Z or p[2]) if math.abs(f) < C.Size.Long / 2 and math.abs(side) < C.Size.Wide / 2 then inside += 1 end end
	r.inside = inside
	local rainFolder = Workspace:FindFirstChild("AvenidaNoteRain")
	local shown = 0
	for _, c in rainFolder and rainFolder:GetChildren() or {} do if c:IsA("Model") then shown += 1 end end
	r.shown = shown
	-- quem só olha passa por cima das notas dos outros e não ganha nada
	for _, p in drops[me].Points do put(idle, Vector3.new(p.X or p[1], 3, p.Z or p[2])) task.wait(0.12) end
	r.other = wallet[idle]
	put(idle, Vector3.new(80, 3, 14))
	task.wait(1.2)
	for i, p in drops[me].Points do
		local at = Vector3.new(p.X or p[1], 3, p.Z or p[2])
		local from = rootOf(me).Position
		for k = 1, 4 do put(me, from:Lerp(at, k / 4)) task.wait(0.06) end
		task.wait(0.12)
		if i == 3 then keep("soma", me.Gui:FindFirstChild("AvenidaNoteSum")) end -- (no fim ela já está sumindo)
	end
	task.wait(0.8)
	r.got = wallet[me]
	local sum = me.Gui:FindFirstChild("AvenidaNoteSum")
	r.sum = sum and sum:FindFirstChildWhichIsA("TextLabel", true) and sum:FindFirstChildWhichIsA("TextLabel", true).Text or ""

	-- 8) vai embora mancando, o portão abre de novo e não sobra nada dele
	put(me, Vector3.new(60, 3, 30))
	put(friend, Vector3.new(62, 3, 30))
	r.leaves = until_(C.Cash + 1, function() return truck() and truck():GetAttribute("Phase") == "leave" end)
	task.wait(0.5)
	r.solidOff = part("Solid").CanCollide == false
	rush = 8
	r.gateAgain = until_(20, function() return Workspace.AvenidaFX:FindFirstChild("Gate") ~= nil end)
	rush = 0
	r.gone = until_(14, function() return truck() == nil end)
	r.gateEnds = until_(3, function() return Workspace.AvenidaFX:FindFirstChild("Gate") == nil end)
	task.wait(0.1)
	r.clean = { drawn() == nil, board() == nil, Armored.Busy() == false }

	-- 9) sem o modelo, menos movimento e gráficos leves: o caminhão de peças, parado de verdade, sem nada voando; ninguém quebrou, ele vai embora
	models.Parent = nil
	me:SetAttribute("LowGfx", true)
	me:SetAttribute("LessMotion", true)
	server = false
	local clock = Workspace:GetServerTimeNow()
	local tossedBefore, puffsBefore = tossed.FxBill or 0, puffs
	Armored.Now()
	for _ = 1, 1400 do Armored.Step(0.1, clock) if truck() and truck():GetAttribute("Phase") == "parked" then break end end
	r.secondParked = truck():GetAttribute("Phase") == "parked"
	task.wait(0.4)
	r.blocks = { #drawn():GetChildren(), labels("Lata0") }
	put(me, center + left * (C.Size.Wide / 2 + 2))
	rootOf(me).CFrame = CFrame.lookAt(rootOf(me).Position, Vector3.new(center.X, rootOf(me).Position.Y, center.Z))
	task.wait(0.6)
	local chassis = nil
	local names = {}
	for _, c in drawn():GetChildren() do
		names[c.Name .. ":" .. c.ClassName] = true
		if c:IsA("BasePart") and c.Name:sub(1, 6) == "Chassi" then chassis = c end
	end
	if not chassis then
		r.names = names
		error("o caminhão de peças veio sem chassi")
	end
	local was = chassis.CFrame
	hitFrom(me, "Soco")
	task.wait(0.3)
	r.calm = { (chassis.Position - was.Position).Magnitude, (tossed.FxBill or 0) - tossedBefore, puffs - puffsBefore, truck():GetAttribute("Life") < 1 }
	Armored.Step(0.1, clock + C.Stay + 1)
	r.fled = { truck():GetAttribute("Phase"), said("Eu:ARMORED_GONE"), said("Amigo:ARMORED_GONE") }
	Fake.GetPlayers = function() return {} end
	Armored.Step(0.1, clock)
	Fake.GetPlayers = real
	r.emptied = truck() == nil
	-- o dinheiro a mais (Game/Bonus) entra uma vez na nota
	Registry.Bonus.Add("Teste", function(_, kind) return if kind == "Rob" then 2 else 1 end)
	drops[me] = nil
	NoteRain.Drop(me, { Points = { { X = 0, Z = 0 }, { X = 9, Z = 0 } }, Values = { 10, 20 }, Kind = "Rob" })
	r.double = drops[me] and drops[me].Values
	NoteRain.Clear(me)
	Client:Destroy()
	models:Destroy()
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
for _, p in all do p.Gui:Destroy() end
place:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"o carro-forte roda inteiro sem erro {get('err') or ''}")
    road = get("road") or [0, ["?"]]
    row(road[0] > 600 and not road[1], f"no mapa publicado, nada sólido no caminho dele, da ida à volta ({road[0]} pontos) {road[1][:4] or ''}")
    row(get("quiet") == 0 and get("warned") == [1, 1, 0, True], f"o aviso sai uma vez, 30 s antes, só para quem já passou da lição ({get('warned')})")
    row(get("held") == [False, True], f"desde o aviso a avenida é dele: a viatura que fecha a rua espera ({get('held')})")
    pieces = get("pieces") or [0] * 7
    row(get("out") and pieces[0] > 55 and pieces[1:] == [3, 0, 0, 1, 0, 2], f"ele aparece inteiro, com a lata nova e sem os machucados ({pieces})")
    eta = get("eta") or [False, 0]
    row(eta[0] is True and abs(eta[1] - (get("expect") or 0)) < 2 and eta[1] <= 60, f"o relógio do canto conta até ele parar ({eta[1]:.0f} s), e na lição não aparece")
    row(get("gate") and get("cones", [0, False])[0] >= 3 and get("cones")[1], f"o portão enrola para cima e os cones saem da frente ({get('cones')})")
    row((get("gap") or 9) < 1.2, f"o da tela anda junto com o do servidor (no pior quadro, {get('gap')} studs)")
    row(5 < (get("spin") or 0) < 179, f"as rodas giram ({get('spin')} graus em 0,15 s)")
    row(get("shut") and get("conesBack") == get("cones", [0])[0], f"passou, o portão fecha e cada cone volta para o lugar ({get('conesBack')})")
    row(get("caption") in ("RUMO AO PASTEL", "ON A SNACK RUN"), f"a legenda na rua: {get('caption')}")
    row(get("braked") and 4 < (get("stopped") or 0) < 10 and get("horn"), f"gente na frente: ele freia a {get('stopped')} studs do para-choque e buzina ({get('horn')})")
    side = get("side") or [0, 9]
    row(get("pushed") and abs(side[1]) < 0.6 and get("knocked") is False, f"depois segue devagar e põe o boneco de lado, em pé ({side})")
    row(0.5 <= (get("road1") or 0) < 1, f"dá para bater nele andando (vida {get('road1')})")
    bay = get("bay") or [0, 0, False, False]
    row(get("parked") and abs(bay[0] - 35.5) < 0.4 and abs(bay[1] + 8) < 0.4 and bay[2] is True and bay[3], f"para na vaga da praça, sólido, com o pastel na boca ({bay})")
    row(re.fullmatch(r"(PAUSA PRO PASTEL|SNACK BREAK) 1:\d\d", get("pause") or "") and get("etaParked"), f"a legenda na praça: {get('pause')}; o relógio do canto volta a ser o das lojas")
    look = get("look") or [9, 9]
    row(look[0] < 0.3 and look[1] < 0.3, f"o desenho em cima da caixa em que se bate, com as rodas no chão ({look})")
    punch = get("punch") or [0, 0]
    row(punch[1] < punch[0], f"o soco conta com o amigo do lado ({punch})")
    row(get("stages") == [0, 1, 2, 3] or get("stages") == [1, 2, 3], f"amassa em três partes ({get('stages')})")
    row(len(get("faces") or []) >= 3, f"o cachorro faz cara a cada amassado, sem texto: {get('faces')}")
    row(1 < (get("tilt") or 0) < 14, f"a lata balança com as pancadas (até {get('tilt')} graus)")
    row(8 < (get("fight") or 0) < 45, f"dois batendo, um deles só no começo: {get('fight')} s")
    cost = get("fightCost") or [99, 99, 0]
    row(cost[0] < 1.5, f"o que custa na tela: {cost[0]:.2f} ms por quadro na pancadaria (o pior, {cost[1]:.1f} ms, em {cost[2]})")
    row((get("safe") or [1, 2])[0] == (get("safe") or [1, 2])[1], f"ninguém da turma perde fôlego ({get('safe')})")
    row(get("broken") == ["cash", 22, 0, 2, 0, True, True], f"estourou: portas fora, bandeira branca, dente no chão, sem prender a câmera ({get('broken')})")
    tossed = get("tossed") or {}
    row(tossed.get("Model", 0) >= 3 and tossed.get("FxBill", 0) >= 10, f"voam as duas portas, o dente e as notas ({tossed})")
    row(get("crown") is True, "a coroa vai para quem mais bateu")
    drops, want = get("drops") or [0] * 6, get("want") or [0, 0]
    trips = {1: 120, 2: 300, 3: 1500, 4: 8000, 5: 40000}
    a, b = trips.get(want[0], -1), trips.get(want[1], -1)
    row(drops[0] == 14 and drops[1] == a, f"quem bateu: 14 notas, ${drops[1]}, uma viagem da zona {want[0]}")
    row(drops[2] == 17 and drops[3] == round(b * 1.2) and drops[4] == 3, f"quem mais bateu: 17 notas, 3 douradas, ${drops[3]} (zona {want[1]} e 20% a mais)")
    row(drops[5] is True and get("toldBroke") == [1, 1, 0], f"quem só olhou não ganha nota nem aviso ({get('toldBroke')})")
    row(get("inside") == 0 and get("shown") == 14, f"nenhuma nota embaixo dele, e na tela só as minhas ({get('shown')})")
    row(get("other") == 0, f"outra pessoa em cima das minhas notas não leva nada ({get('other')})")
    row(get("got") == drops[1], f"peguei todas: ${get('got')} na carteira, uma vez cada ({get('sum')})")
    row(get("leaves") and get("solidOff") and get("gateAgain") and get("gone") and get("gateEnds"), "ele vai embora, o portão abre e fecha de novo")
    row(get("clean") == [True] * 3, f"não sobra nada dele ({get('clean')})")
    blocks, calm = get("blocks") or [0, 0], get("calm") or [9, 9, 9, False]
    row(get("secondParked") and blocks[0] > 30 and blocks[1] == 4, f"sem o modelo enviado, o caminhão de peças ({blocks})")
    row(calm[0] < 0.02 and calm[1] == 0 and calm[2] == 0 and calm[3], f"menos movimento e gráficos leves: a lata parada, nada voando, e a pancada conta ({calm})")
    row(get("fled") == ["leave", 1, 0], f"ninguém quebrou: vai embora e avisa só quem bateu ({get('fled')})")
    row(get("emptied") is True, "o servidor esvaziou: ele some")
    row(get("double") == [20, 40], f"dinheiro em dobro entra uma vez na nota ({get('double')})")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Armored|NoteRain|ClientCheck|\[FX\]|Combat", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do carro-forte", script, "240s")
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
