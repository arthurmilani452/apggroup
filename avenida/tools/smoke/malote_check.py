#!/usr/bin/env python3
"""
Confere o malote nas costas (Shared/BagRules, o Carry do servidor, o BagLife e o BodyAnim da tela) num servidor do Roblox de verdade, em bonecos
criados pelo Roblox e com os modelos enviados (Malote, NotaChao e dois itens): o lugar no ombro, a mão na corda, correr, parar, virar, pular, a
ajeitada, o tamanho pelo valor, as notas que escapam, entregar limpa tudo, longe, escondido, gráficos baixos, "menos movimento" e quanto custa.

    python3 avenida/tools/smoke/malote_check.py             # confere
    python3 avenida/tools/smoke/malote_check.py --script    # só escreve o script
    python3 avenida/tools/smoke/malote_check.py --json      # também mostra os números medidos

Dublês: os jogadores, o terreno, a tela e o relógio (o teste empurra os bonecos, abre as pernas deles e bate os quadros, 60 por segundo).
Não exercitado: a física e a rede do Roblox levando o boneco, a animação de correr de verdade, como fica na tela e um celular.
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

MODULES = screens_check.with_needs(("BodyAnim", "FX", "BagLife"))


def client_source(name):
    text = screens_check.client_source(name)
    return text.replace("os.clock()", "_G.Tela.Clock()") if name == "BodyAnim" else text


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Registry", "Models", "Pace", "Indoors", "Carry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        museum_check.HEAD, BODY,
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
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local place = Instance.new("Folder")
place.Name, place.Parent = "MaloteStage", Workspace
local HOME = Vector3.new(0, 900, 0)
local function rig(kind, i)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType[kind])
	m.HumanoidRootPart.Anchored = true
	m.Parent = place
	m:PivotTo(CFrame.new(HOME + Vector3.new(i * 8, 0, 0)))
	return m
end
-- o outro tipo de boneco do Roblox: as mesmas juntas, trocadas de AnimationConstraint para Motor6D (ou ao contrário)
local function other(m)
	local n = 0
	for _, d in m:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and d.Part1 then
			local a, b, c = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("AnimationConstraint")
			a.CFrame, a.Parent = d.C0, d.Part0
			b.CFrame, b.Parent = d.C1, d.Part1
			c.Name, c.Attachment0, c.Attachment1, c.Parent = d.Name, a, b, d.Part1
			d:Destroy()
			n += 1
		elseif d:IsA("AnimationConstraint") and d.Attachment0 and d.Attachment1 then
			local j = Instance.new("Motor6D")
			j.Name, j.Part0, j.Part1, j.C0, j.C1 = d.Name, d.Attachment0.Parent, d.Attachment1.Parent, d.Attachment0.CFrame, d.Attachment1.CFrame
			local at = d.Parent
			d:Destroy()
			j.Parent = at
			n += 1
		end
	end
	return n
end
local attrs = {}
local function fakePlayer(id, body)
	local f = Instance.new("Folder")
	attrs[id] = f
	return { Character = body, UserId = id, Name = "P" .. id, Parent = true, CharacterAdded = signal(), CharacterRemoving = signal(),
		GetAttribute = function(_, k) return f:GetAttribute(k) end, SetAttribute = function(_, k, v) f:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return f:GetAttributeChangedSignal(k) end,
		WaitForChild = function() return place end, FindFirstChild = function() return place end, FindFirstChildOfClass = function() return nil end }
end
local people = {}
for i = 1, 8 do people[i] = fakePlayer(i, rig("R15", i)) end
people[9] = fakePlayer(9, rig("R6", 9))
r.kinds = {}
for _, d in people[1].Character:GetDescendants() do
	if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then r.kinds[d.ClassName] = (r.kinds[d.ClassName] or 0) + 1 end
end
r.swapped = other(people[4].Character)
local pre, clock = signal(), 100
_G.Tela = {
	Clock = function() return clock end,
	Players = { LocalPlayer = people[1], GetPlayers = function() return people end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) for _, p in people do if p.Character == m then return p end end return nil end,
		GetPlayerByUserId = function(_, id) return people[id] end },
	GuiService = { ReducedMotionEnabled = false, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { Heartbeat = signal(), RenderStepped = signal(), PreRender = signal(), PreSimulation = pre, IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindAction = function() end, UnbindAction = function() end, BindActionAtPriority = function() end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal() },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera
camera = Workspace.CurrentCamera
camera.CFrame = CFrame.new(HOME + Vector3.new(30, 6, 30))
local away = nil -- onde a câmera fica parada; sem isto ela acompanha a primeira pessoa

local ok, err = xpcall(function()
	local Config, B = require(Shared.Config), require(Shared.BagRules)
	for name in table.clone(Config.Models) do
		if not ({ Malote = true, NotaChao = true, ItemBoiaFlamingo = true, ItemNotebookGamer = true })[name] then Config.Models[name] = nil end
	end
	local Registry = require(GameFolder.Registry)
	Registry.Remotes = { NotifyAll = function() end, NotifyPlayer = function() end, Event = { FireClient = function() end }, Effect = { FireAllClients = function() end } }
	Registry.Plots = { Of = function() return place end, IsInside = function() return false end }
	Registry.Economy = { AddWallet = function() end, Push = function() end }
	Registry.Data = { Get = function() return { Data = { Stats = {}, Weapons = {} } } end }
	require(GameFolder.Models).Init()
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	r.models = {}
	for _, m in folder and folder:GetChildren() or {} do table.insert(r.models, m.Name) end
	table.sort(r.models)
	local Carry = require(GameFolder.Carry)
	Carry.Init() -- a vigia de teleporte dele só roda quando o teste espera, e aí todos já voltaram para o lugar

	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local BodyAnim, BagLife, FX = require(Client.BodyAnim), require(Client.BagLife), require(Client.FX)
	BodyAnim.Start()
	BagLife.Start()
	task.wait(0.3)
	r.idleConnections = pre:Count()

	-- onde cada peça está de verdade: pelas juntas, com o Transform que a tela escreveu (aqui não há física para levar o corpo)
	local function chain(m)
		local list = {}
		for _, d in m:GetDescendants() do
			if d:IsA("Motor6D") and d.Part0 and d.Part1 then
				table.insert(list, { a = d.Part0, b = d.Part1, C0 = d.C0, C1 = d.C1, j = d })
			elseif d:IsA("AnimationConstraint") then
				table.insert(list, { a = d.Attachment0.Parent, b = d.Attachment1.Parent, C0 = d.Attachment0.CFrame, C1 = d.Attachment1.CFrame, j = d })
			end
		end
		return list
	end
	local function solve(m)
		local at, list, grew = { [m.HumanoidRootPart] = m.HumanoidRootPart.CFrame }, chain(m), true
		while grew do
			grew = false
			for _, l in list do
				if at[l.a] and not at[l.b] then at[l.b] = at[l.a] * l.C0 * l.j.Transform * l.C1:Inverse() grew = true end
			end
		end
		return at
	end
	local function jointOf(m, name) for _, l in chain(m) do if l.j.Name == name then return l.j end end return nil end

	-- quem corre: o lugar, para onde olha, a velocidade e a passada
	local movers = {}
	for i, p in people do
		movers[i] = { m = p.Character, root = p.Character.HumanoidRootPart, at = p.Character.HumanoidRootPart.Position, yaw = 0, speed = 0, phase = i, lift = 0,
			right = jointOf(p.Character, "RightHip"), left = jointOf(p.Character, "LeftHip"), home = p.Character.HumanoidRootPart.CFrame }
	end
	local cost, frames, worst = 0, 0, 0
	local function frame(dt)
		clock += dt
		for _, v in movers do
			local look = CFrame.Angles(0, v.yaw, 0).LookVector
			v.at += look * v.speed * dt
			v.root.CFrame = CFrame.new(v.at + Vector3.new(0, v.lift, 0)) * CFrame.Angles(0, v.yaw, 0)
			if v.right and v.left then -- as pernas, como a animação de correr do Roblox faria antes deste passo
				v.phase += v.speed * dt * 0.62
				local a = if v.speed > 1 then 0.75 * math.sin(v.phase) else 0
				v.right.Transform, v.left.Transform = CFrame.Angles(0.25 + a, 0, 0), CFrame.Angles(0.25 - a, 0, 0)
			end
		end
		camera.CFrame = CFrame.new(away or movers[1].at + Vector3.new(30, 6, 30))
		local t0 = os.clock()
		pre:Fire(dt)
		local spent = os.clock() - t0
		cost += spent frames += 1 worst = math.max(worst, spent)
	end
	local function run(seconds, each)
		for k = 1, math.floor(seconds * 60 + 0.5) do
			frame(1 / 60)
			if each then each(k / 60) end
		end
	end
	local function back(m) return m:FindFirstChild("MaloteBack") end
	local function offset(m) local c = BagLife.Of(m) return if c and c.seat then B.Offset(c.seat, c.swing) else Vector3.zero end
	-- a mão e a corda, vistas do tronco
	local function hand(m, side)
		local at, c = solve(m), BagLife.Of(m)
		local torso = m:FindFirstChild("UpperTorso")
		local spot = at[torso]:PointToObjectSpace(at[m:FindFirstChild(if side == 1 then "RightHand" else "LeftHand")].Position)
		local cord = B.Cord(c.seat, side)
		local way = (cord[2] - cord[1]).Unit
		local off = spot - cord[1]
		return (off - way * off:Dot(way)).Magnitude, spot.Y
	end
	local function lean(m) local x = jointOf(m, "Waist").Transform:ToEulerAnglesXYZ() return math.deg(x) end
	local function restAll()
		for i, v in movers do
			v.at, v.yaw, v.speed, v.lift = v.home.Position, 0, 0, 0
			v.root.CFrame = v.home
		end
	end

	-- o servidor põe: cada um com um valor
	local VALUES = { 60, 1500, 40000, 1500, 8000, 300, 22000, 165 }
	local speedBefore = people[1].Character.Humanoid.WalkSpeed
	r.gave = {}
	for i, value in VALUES do table.insert(r.gave, (Carry.Give(people[i], { Kind = "shop", Amount = value, ShopId = "Pastelaria" }))) end
	table.insert(r.gave, (Carry.Give(people[9], { Kind = "shop", Amount = 1500, ShopId = "Pastelaria" })))
	r.speed = { people[1].Character.Humanoid.WalkSpeed / speedBefore, Config.Carry.SpeedMult, people[3].Character:GetAttribute("Carrying") }
	task.wait(0.3)
	-- o lugar que o servidor deu: parado, antes de qualquer tela mexer
	r.seats = {}
	for i = 1, 3 do
		local m = people[i].Character
		local bag, torso = back(m), m.UpperTorso
		local joint = bag:FindFirstChild("BagJoint", true)
		local size = bag:GetExtentsSize()
		local low, others, loose = math.huge, 0, 0
		for _, d in bag:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "Corda" then
				others += 1
				low = math.min(low, torso.CFrame:PointToObjectSpace(d.Position).Z)
				if not d.Massless or d.CanCollide or d.CanTouch or d.CanQuery or d.Anchored then loose += 1 end
			end
		end
		local notes = bag:FindFirstChild("BagNotes", true)
		local holds = 0
		for _, d in bag:GetDescendants() do
			if d:IsA("JointInstance") and (d.Part0 == torso or d.Part1 == torso) and d.Parent.Name ~= "Corda" then holds += 1 end
		end
		local belly = joint.C0 * Vector3.new(0, -bag:GetAttribute("Reach"), 0)
		r.seats[i] = { joint.Part0 == torso, joint.Part1 == joint.Parent and joint.Part1:IsDescendantOf(bag), notes ~= nil and string.sub(notes.Part1.Name, 1, 4) == "Bill", size.Y, bag:GetScale(), belly.X, belly.Y, belly.Z, others, loose, holds }
	end
	r.connections = pre:Count()

	-- parado: a mão na corda, o corpo inclinado, nada balança
	run(1)
	r.still = {}
	for i = 1, 5 do
		local m = people[i].Character
		local far, tall = hand(m, 1)
		r.still[i] = { far, tall, offset(m).Magnitude, lean(m), solve(m)[m.LeftHand].Position.X - solve(m)[m.LowerTorso].Position.X }
	end
	r.feet = {}
	for i = 1, 3 do -- os pés continuam no chão com o joelho dobrado
		local m = people[i].Character
		local at = solve(m)
		r.feet[i] = { at[m.RightFoot].Position.Y - m.HumanoidRootPart.Position.Y, at[m.LeftFoot].Position.Y - m.HumanoidRootPart.Position.Y }
	end

	-- um soco no meio: a mão larga a corda para bater e volta para ela; o saco segue pendurado
	local punched = { BodyAnim.Play(people[2].Character, "Punch") ~= nil, 0 }
	run(0.5, function() punched[2] = math.max(punched[2], (hand(people[2].Character, 1))) end)
	run(0.8)
	punched[3] = hand(people[2].Character, 1)
	r.punch = punched

	-- a corda na tela, presa no corpo e dentro do modelo
	local function cords(m) local n, glued = 0, 0 for _, d in back(m):GetChildren() do if d.Name == "Corda" then n += 1 if d:FindFirstChildOfClass("Weld") and not d.Anchored and d.Massless then glued += 1 end end end return { n, glued } end
	r.cords = cords(people[2].Character)

	-- a ajeitada no ombro
	local hop = 0
	run(12, function() hop = math.max(hop, offset(people[3].Character).Y) end)
	r.hitch = hop

	-- correr: fica para trás; a mão não solta; as notas escapam na corrida longa
	for _, v in movers do v.speed = 24 end
	local behind, slip, most, leans = {}, 0, 0, { 99, -99 }
	cost, frames, worst = 0, 0, 0
	run(1, function() for i = 1, 5 do behind[i] = math.max(behind[i] or 0, offset(people[i].Character).Z) end end)
	r.behind = behind
	local sway = { 9, -9 }
	run(6, function()
		slip = math.max(slip, (hand(people[3].Character, 1)))
		local _, flying = BagLife.Of(people[1].Character)
		most = math.max(most, #flying)
		local x = offset(people[2].Character).Y
		sway[1], sway[2] = math.min(sway[1], x), math.max(sway[2], x)
		leans[1], leans[2] = math.min(leans[1], lean(people[3].Character)), math.max(leans[2], lean(people[3].Character))
	end)
	r.slip, r.notes, r.sway, r.leans = slip, most, sway, leans
	local _, flying = BagLife.Of(people[1].Character)
	r.note = if flying[1] then { flying[1].model.Name, flying[1].model.Parent == FX.Folder(), flying[1].model:GetExtentsSize().Magnitude, (flying[1].model:GetPivot().Position - flying[1].by.root.Position).Magnitude } else nil

	-- o custo: oito pessoas (e um R6) correndo, só o que é nosso (o balanço e o corpo)
	cost, frames, worst = 0, 0, 0
	run(3)
	r.cost = { cost / frames * 1000, worst * 1000 }

	-- parar de repente: vem para a frente, bate e sossega
	for _, v in movers do v.speed = 0 end
	local front = {}
	r.before = {}
	for i = 1, 5 do r.before[i] = offset(people[i].Character).Z end
	run(0.8, function() for i = 1, 5 do front[i] = math.min(front[i] or 9, offset(people[i].Character).Z) end end)
	r.front = front
	run(2.2)
	local c3 = BagLife.Of(people[3].Character)
	c3.nextHitch = math.huge
	run(1.5)
	r.settled = offset(people[3].Character).Magnitude

	-- virar correndo: abre para fora
	for _, v in movers do v.speed = 22 end
	run(1.2)
	local out_ = 0
	run(0.7, function() for _, v in movers do v.yaw += 4.2 / 60 end out_ = math.max(out_, offset(people[2].Character).X) end)
	r.turn = out_
	for _, v in movers do v.speed = 0 end
	run(3)

	-- pular: sobe na queda e afunda na chegada, e o corpo dobra
	local up, down, dip = 0, 0, 0
	local function low(m) local at = solve(m) return at[m.LowerTorso].Position.Y - m.HumanoidRootPart.Position.Y end
	local tall = low(people[3].Character)
	run(1.6, function(t)
		local u = math.clamp(t - 0.1, 0, 0.7)
		for _, v in movers do v.lift = math.max(0, 50 * u - 71.4 * u * u) end
		local o = offset(people[3].Character)
		if t > 0.3 and t < 0.8 then up = math.max(up, o.Y) elseif t >= 0.8 then down = math.min(down, o.Y) dip = math.max(dip, tall - low(people[3].Character)) end
	end)
	r.jump = { up, down, dip }
	for _, v in movers do v.lift = 0 end
	run(2)

	-- os dois tipos de junta (AnimationConstraint e Motor6D), com o mesmo valor, e o boneco antigo (R6)
	r.newBody = { (hand(people[2].Character, 1)), (hand(people[4].Character, 1)), lean(people[2].Character), lean(people[4].Character) }
	local c9 = BagLife.Of(people[9].Character)
	r.oldBody = { c9 ~= nil and c9.joint ~= nil and c9.joint.Part0 == people[9].Character.Torso, c9 ~= nil and c9.links == nil, 0 }
	movers[9].speed = 24
	run(1, function() r.oldBody[3] = math.max(r.oldBody[3], offset(people[9].Character).Z) end)
	movers[9].speed = 0

	-- escondido: a corda some e ninguém solta nota; ao sair, volta
	local one = people[1].Character
	one:SetAttribute("Hidden", true)
	run(0.2)
	local function clear(m) local n = 0 for _, d in back(m):GetChildren() do if d.Name == "Corda" and d.Transparency == 1 then n += 1 end end return n end
	r.hidden = { clear(one), cords(one)[1], (BagLife.Of(one)).awake }
	one:SetAttribute("Hidden", nil)
	run(0.2)
	r.shown = { clear(one), (BagLife.Of(one)).awake }

	-- longe: volta ao descanso e não anda mais
	for _, v in movers do v.speed = 24 end
	run(1)
	away = movers[1].at + Vector3.new(0, 0, 900)
	run(0.2)
	local joint = back(people[2].Character):FindFirstChild("BagJoint", true)
	r.far = { joint.Transform == CFrame.identity, (BagLife.Of(people[2].Character)).awake }
	cost, frames, worst = 0, 0, 0
	run(1)
	r.farCost = cost / frames * 1000
	away = nil
	for _, v in movers do v.at = v.home.Position end
	run(1.5)

	-- "menos movimento": a pose fica, sem balanço nem nota
	people[1]:SetAttribute("LessMotion", true)
	run(2.5)
	local still = 0
	run(1, function() still = math.max(still, offset(people[3].Character).Magnitude) end)
	r.calm = { still, (hand(people[3].Character, 1)), #select(2, BagLife.Of(people[3].Character)) }
	people[1]:SetAttribute("LessMotion", nil)

	-- gráficos baixos: sem notas, e quem chega ganha a corda simples
	people[1]:SetAttribute("LowGfx", true)
	for _, v in movers do v.at = v.home.Position end
	run(5)
	r.low = { #select(2, BagLife.Of(people[3].Character)) }
	restAll()
	run(0.5)
	Carry.Drop(people[2], "police")
	Carry.Give(people[2], { Kind = "shop", Amount = 1500, ShopId = "Pastelaria" })
	task.wait(0.2)
	run(0.5)
	r.low[2] = cords(people[2].Character)[1]
	people[1]:SetAttribute("LowGfx", nil)

	-- largar: some tudo na hora, o corpo volta ao que era e o do chão tem o mesmo tamanho, apoiado
	restAll()
	run(1)
	local m3 = people[3].Character
	local big = back(m3):GetScale()
	Carry.Drop(people[3], "knocked")
	local floor = Workspace.Drops:FindFirstChild("MaloteDrop")
	if floor then
		local low = math.huge
		for _, d in floor:GetDescendants() do
			if d:IsA("BasePart") then
				local s, c = d.Size / 2, d.CFrame
				low = math.min(low, c.Y - math.abs(c.RightVector.Y) * s.X - math.abs(c.UpVector.Y) * s.Y - math.abs(c.LookVector.Y) * s.Z)
			end
		end
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { floor }
		local hit = Workspace:Raycast(floor:GetPivot().Position, Vector3.new(0, -20, 0), params)
		r.floor = { floor:GetScale(), hit and low - hit.Position.Y or 99, floor:FindFirstChild("Prompt", true) ~= nil }
		floor:Destroy()
	end
	r.gone = { back(m3) == nil, BagLife.Of(m3) ~= nil }
	run(0.6)
	r.gone[2] = BagLife.Of(m3) == nil
	r.gone[3] = jointOf(m3, "RightElbow").Transform:FuzzyEq(CFrame.identity, 1e-3) and jointOf(m3, "Waist").Transform:FuzzyEq(CFrame.identity, 1e-3) and jointOf(m3, "Root").Transform:FuzzyEq(CFrame.identity, 1e-3)
	r.gone[4] = m3:GetAttribute("Carrying")
	r.gone[5] = big

	-- os itens de vitrine: no meio das costas, uma corda e uma mão de cada lado
	r.items = {}
	for _, item in { { "Quiosque", "BoiaFlamingo" }, { "Eletronicos", "NotebookGamer" } } do
		local gave = Carry.Give(people[3], { Kind = "loot", Amount = 7200, ShopId = item[1], Item = item[2], Rarity = "Epico", Slot = 4, Round = 5 })
		task.wait(0.2)
		run(1)
		local bag = back(m3)
		local low, high = Vector3.one * math.huge, Vector3.one * -math.huge -- a caixa do item visto do tronco, sem as cordas
		for _, d in bag:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "Corda" and d.Transparency < 1 then
				local at, half = m3.UpperTorso.CFrame:ToObjectSpace(d.CFrame), d.Size / 2
				local x, y, z = at.RightVector * half.X, at.UpVector * half.Y, at.LookVector * half.Z
				local reach = Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
				low, high = low:Min(at.Position - reach), high:Max(at.Position + reach)
			end
		end
		local size, mid = high - low, (high + low) / 2
		local far1, tall1 = hand(m3, 1)
		local far2, tall2 = hand(m3, -1)
		local row = { gave, bag:GetAttribute("Load"), math.max(size.X, size.Y, size.Z), mid.X, mid.Y, mid.Z, far1, far2, cords(m3)[1], bag:FindFirstChild("BagNotes", true) == nil }
		movers[3].speed = 24
		local z, y = 0, { 9, -9 }
		run(1.5, function(t) local o = offset(m3) if t < 0.8 then z = math.max(z, o.Z) else y[1], y[2] = math.min(y[1], o.Y), math.max(y[2], o.Y) end end)
		row[11], row[12] = z, y[2] - y[1]
		local _, notes = BagLife.Of(m3)
		movers[3].speed = 0
		restAll()
		run(1)
		Carry.Drop(people[3], "police")
		run(0.5)
		table.insert(r.items, row)
	end

	-- o fogo da mão quente: o servidor diz o degrau no personagem (Game/Haul) e cada tela o acende na boca do saco (HotBag). Ainda sem o modelo do Blender vêm os ovinhos;
	-- depois, com um modelo de mentira no lugar dele
	for i = 1, 9 do Carry.Drop(people[i], "police") end
	restAll()
	run(0.5)
	local hot = 0
	Registry.Haul = { Begin = function() return { Step = hot, Double = hot == 5 } end, Lost = function() end }
	local function flames(m)
		local list, parts, wrong, low = {}, {}, 0, math.huge
		for _, d in back(m):GetChildren() do
			if d.Name == "MaoQuente" then
				table.insert(list, d)
				for _, p in d:GetDescendants() do
					if p:IsA("BasePart") then
						table.insert(parts, p)
						if not p.Massless or p.Anchored or p.CanCollide or p.CanTouch or p.CanQuery or p.CastShadow or p.Material == Enum.Material.Neon then wrong += 1 end
					end
				end
			end
		end
		return list, parts, wrong
	end
	local function grip(m) for _, d in back(m):GetDescendants() do if d:IsA("Weld") and d.Parent.Name == "Fogo" then return d end end return nil end
	r.fire = {}
	for _, step in { 0, 1, 3, 5 } do
		hot = step
		local gave = Carry.Give(people[3], { Kind = "shop", Amount = 8000, ShopId = "Pastelaria" })
		task.wait(0.2)
		run(0.3)
		local list, parts, wrong = flames(m3)
		local high, out_ = 0, 0
		for _, one_ in list do
			local size = one_:GetExtentsSize()
			high, out_ = math.max(high, size.Y), math.max(out_, (one_:GetPivot().Position - m3.UpperTorso.Position).Magnitude)
		end
		local w, moved = grip(m3), 0
		if w then
			local from = w.C0
			run(0.4, function() moved = math.max(moved, math.acos(math.clamp(from.UpVector:Dot(w.C0.UpVector), -1, 1))) end)
		end
		table.insert(r.fire, { step, gave, m3:GetAttribute("Hot") or 0, m3:GetAttribute("Twice") == true, #list, #parts, wrong, high, out_, moved })
		if step == 5 then
			m3:SetAttribute("Hidden", true)
			run(0.2)
			local shut = 0
			for _, p in parts do if p.Transparency == 1 then shut += 1 end end
			m3:SetAttribute("Hidden", nil)
			run(0.2)
			local open = 0
			for _, p in parts do if p.Transparency == 0 then open += 1 end end
			people[1]:SetAttribute("LessMotion", true)
			run(0.3)
			local from = w.C0
			run(0.5)
			r.fireRest = { shut, open, #parts, from == w.C0 }
			people[1]:SetAttribute("LessMotion", nil)
		end
		Carry.Drop(people[3], "police")
		run(0.4)
	end
	r.fireGone = { m3:GetAttribute("Hot") == nil, m3:GetAttribute("Twice") == nil }
	people[1]:SetAttribute("LowGfx", true)
	Carry.Give(people[3], { Kind = "shop", Amount = 8000, ShopId = "Pastelaria" })
	task.wait(0.2)
	run(0.3)
	r.fireLow = #(flames(m3))
	people[1]:SetAttribute("LowGfx", nil)
	Carry.Drop(people[3], "police")
	run(0.4)
	-- com o modelo (o pivô no meio, como o Game/Models entrega), no saco e no item; e oito pessoas com o fogo inteiro, correndo
	local made = Instance.new("Model")
	for k, box in { { 0.73, 1, 0.4 }, { 0.5, 0.68, 0.4 }, { 0.33, 0.42, 0.25 } } do
		local p = Instance.new("Part")
		p.Name, p.Size, p.Anchored, p.CFrame = "Cor" .. k, Vector3.new(box[1], box[2], box[3]), true, CFrame.new(0, box[2] / 2 - 0.5, 0.05 * k)
		p.Parent = made
	end
	made.Name, made.Parent = "FogoSaco", ReplicatedStorage:FindFirstChild("Models3D")
	Carry.Give(people[3], { Kind = "loot", Amount = 7200, ShopId = "Quiosque", Item = "BoiaFlamingo", Rarity = "Epico", Slot = 4, Round = 5 })
	for i, value in VALUES do if i ~= 3 then Carry.Give(people[i], { Kind = "shop", Amount = value, ShopId = "Pastelaria" }) end end
	task.wait(0.3)
	run(0.5)
	r.fireModel = {}
	for i = 1, 8 do
		local m = people[i].Character
		local list, parts, wrong = flames(m)
		local high, buried = 0, 0
		local torso = m.UpperTorso
		for _, one_ in list do
			high = math.max(high, one_:GetExtentsSize().Y)
			local foot = torso.CFrame:PointToObjectSpace(one_:GetPivot() * Vector3.new(0, -one_:GetExtentsSize().Y / 2, 0))
			if foot.Y < torso.Size.Y / 2 - 0.1 and foot.Z < torso.Size.Z / 2 then buried += 1 end -- (o meio do pé dela, nem em cima do ombro nem atrás das costas)
		end
		r.fireModel[i] = { #list, #parts, wrong, high, buried }
	end
	for _, v in movers do v.speed = 24 end
	run(1)
	cost, frames, worst = 0, 0, 0
	run(3)
	r.fireCost = { cost / frames * 1000, worst * 1000 }
	made:Destroy()
	Registry.Haul = nil
	restAll()

	-- nocauteado e entregue: a tela solta tudo e nenhum laço fica rodando
	for i = 1, 9 do Carry.Drop(people[i], "police") end
	run(3)
	r.after = { pre:Count(), #FX.Folder():GetChildren(), next(BodyAnim.Live) }
	r.errors = 0
end, debug.traceback)
if not ok then r.err = err end
Workspace.CurrentCamera = oldCamera
place:Destroy()
return HttpService:JSONEncode(out)
"""


def check(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHA ") + text)

    def get(key, default=None):
        return r.get(key, default)

    def nums(values, places=2):
        return ", ".join(("%." + str(places) + "f") % v for v in values)

    row(not get("err"), "a conferência chegou ao fim" + (": " + str(get("err"))[:900] if get("err") else ""))
    row({"Malote", "NotaChao"} <= set(get("models") or []), f"os modelos enviados carregam ({', '.join(get('models') or [])})")
    row(get("gave") == [True] * 9, f"o servidor põe o malote nas nove pessoas (oito R15 de {get('kinds')}, um deles com as {get('swapped')} juntas do outro tipo, e um R6)")
    speed = get("speed") or [0, 1, 0]
    row(abs(speed[0] - speed[1]) < 1e-3 and speed[2] == 40000, f"a velocidade com o malote e o valor são os de sempre ({speed})")
    seats = get("seats") or []
    row(len(seats) == 3 and all(s[0] and s[1] and s[10] == 1 for s in seats), "uma junta só prende o saco no tronco")
    row(len(seats) == 3 and all(s[2] for s in seats), "as notas da boca do saco têm a junta delas")
    row(len(seats) == 3 and seats[0][3] < seats[1][3] < seats[2][3] and seats[2][3] / seats[0][3] > 1.8, f"o tamanho segue o valor: {nums([s[3] for s in seats])} studs de altura")
    row(len(seats) == 3 and all(0.3 < s[7] < 1.6 and abs(s[5]) < 0.9 for s in seats), f"a barriga encosta nas costas ({nums([s[7] for s in seats])} studs atrás do meio do tronco)")
    row(len(seats) == 3 and all(s[9] == 0 for s in seats), "nenhuma peça dele pesa, bate ou atrapalha o clique")
    still = get("still") or []
    row(len(still) == 5 and all(s[0] < 0.3 for s in still), f"parado, a mão direita está na corda ({nums([s[0] for s in still])} studs)")
    row(len(still) == 5 and all(s[2] < 0.12 for s in still), f"e nada balança sozinho ({nums([s[2] for s in still])})")
    row(len(still) == 5 and still[0][3] > still[1][3] > still[2][3] and still[2][3] < -10, f"o tronco se inclina mais quanto mais pesado ({nums([s[3] for s in still], 0)} graus)")
    row(len(still) == 5 and still[2][4] < still[0][4] - 0.3, f"com o saco enorme o braço livre abre para equilibrar ({nums([s[4] for s in still])})")
    feet = get("feet") or []
    row(len(feet) == 3 and all(abs(f[0] - feet[0][0]) < 0.06 and abs(f[1] - feet[0][1]) < 0.06 for f in feet), f"com o joelho dobrado, o pé fica no chão ({nums([f[0] for f in feet])})")
    punch = get("punch") or [False, 0, 9]
    row(punch[0] and punch[1] > 0.4 and punch[2] < 0.3, f"no soco a mão larga a corda ({punch[1]:.2f}) e volta para ela ({punch[2]:.2f})")
    cords = get("cords") or [0, 1]
    row(cords[0] >= 5 and cords[0] == cords[1], f"a corda por cima do ombro, de peças presas no corpo ({cords[0]})")
    row((get("hitch") or 0) > 0.08, f"de tempos em tempos ele ajeita o saco no ombro (pula {get('hitch', 0):.2f} do alcance)")
    behind = get("behind") or []
    row(len(behind) == 5 and all(v > 0.3 for v in behind), f"arrancou: o saco fica para trás ({nums(behind)} do alcance)")
    row((get("slip") or 9) < 0.32, f"correndo, a mão não solta a corda (no pior, {get('slip', 0):.2f})")
    sway = get("sway") or [0, 0]
    row(sway[1] - sway[0] > 0.05, f"e ele sobe e desce com a passada ({nums(sway)})")
    leans = get("leans") or [0, 0]
    row(leans[1] - leans[0] > 2 and leans[0] < -8, f"o tronco trabalha com o peso ({nums(leans, 0)} graus)")
    notes = get("notes") or 0
    row(3 <= notes <= 12, f"nas corridas longas escapam notas, no máximo {notes} no ar")
    note = get("note") or ["", False, 0, 0]
    row(note[0] == "NotaChao" and note[1] and 0.5 < note[2] < 1.5 and note[3] > 1, f"cada uma é a nota do Blender, pequena, e fica para trás ({note})")
    front = get("front") or []
    before = get("before") or [0]
    row(len(front) == 5 and min(before) > 0.05 and all(v < 0.02 for v in front), f"parou de repente: ele estava {nums(before)} para trás, vem e bate nas costas ({nums(front)})")
    row((get("settled") if get("settled") is not None else 9) < 0.03, f"e sossega ({get('settled', 9):.3f})")
    row((get("turn") or 0) > 0.1, f"na curva abre para fora ({get('turn', 0):.2f})")
    jump = get("jump") or [0, 0, 0]
    row(jump[0] > 0.12 and jump[1] < -0.08 and jump[2] > 0.05, f"no pulo ele flutua, afunda na chegada e o joelho dobra ({nums(jump)})")
    new = get("newBody") or [9, 9, 0, 0]
    row(max(new[:2]) < 0.3 and max(new[2:]) < -5 and abs(new[2] - new[3]) < 1, f"com juntas Motor6D ou AnimationConstraint dá na mesma ({nums(new)})")
    old = get("oldBody") or [False, False, 0]
    row(old[0] and old[1] and old[2] > 0.3, f"no boneco antigo (R6) o saco balança e o corpo usa o clipe desenhado ({old[2]:.2f})")
    hid = get("hidden") or [0, 1, True]
    row(hid[0] == hid[1] > 0 and hid[2] is False and get("shown") == [0, True], f"escondido, a corda some e nada mexe; ao sair, volta ({hid}, {get('shown')})")
    row(get("far") == [True, False] and (get("farCost") or 9) < 0.25, f"longe da câmera ele para no lugar de descanso ({get('farCost', 9):.3f} ms por quadro)")
    calm = get("calm") or [9, 9, 9]
    row(calm[0] < 1e-3 and calm[1] < 0.3 and calm[2] == 0, f"menos movimento: a pose fica, sem balanço nem nota ({calm})")
    low = get("low") or [9, 9]
    row(low[0] == 0 and 0 < low[1] < cords[0], f"gráficos baixos: sem notas e com a corda simples ({low[1]} peças)")
    gone = get("gone") or []
    row(len(gone) == 5 and gone[0] and gone[1] and gone[2] and gone[3] == 0 and gone[4] > 1.4, f"largou: o saco, a corda e a pose somem ({gone})")
    floor = get("floor") or [0, 99, False]
    row(len(gone) == 5 and abs(floor[0] - gone[4]) < 0.01 and -0.2 < floor[1] < 0.4 and floor[2], f"caído no chão ele tem o mesmo tamanho, apoiado e com o botão de pegar ({floor})")
    items = get("items") or []
    row(len(items) == 2 and all(i[0] and i[1] == "Item" and 1.6 < i[2] < 1.95 and i[9] for i in items), f"o item vai nas costas do tamanho de sempre ({nums([i[2] for i in items])})")
    row(len(items) == 2 and all(abs(i[3]) < 0.1 and abs(i[4]) < 0.5 and i[5] > 0.7 for i in items), f"no meio das costas ({[[round(v, 2) for v in i[3:6]] for i in items]})")
    row(len(items) == 2 and all(i[6] < 0.3 and i[7] < 0.3 and i[8] >= 10 for i in items), f"com uma corda e uma mão de cada lado ({[[round(i[6], 2), round(i[7], 2), i[8]] for i in items]})")
    row(len(items) == 2 and all(i[10] > 0.05 and i[11] > 0.02 for i in items), f"e dá os pulinhos dele ({[[round(i[10], 2), round(i[11], 2)] for i in items]})")
    after = get("after") or [9, 9, ""]
    row(after[0] == 0 and after[1] == 0, f"no fim nada fica rodando nem no ar ({after})")
    cost = get("cost") or [99, 99]
    row(cost[0] < 1.5, f"oito pessoas correndo com o malote: {cost[0]:.2f} ms por quadro (o pior, {cost[1]:.1f} ms)")
    noise = [m["text"][:240] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Bag|Carry|Body|ClientCheck|\[FX\]", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    fire = get("fire") or []
    row(len(fire) == 4 and all(f[1] and f[2] == f[0] and f[4] == f[0] and f[5] == 3 * f[0] and f[6] == 0 for f in fire),
        f"mão quente: tantas chamas quanto o degrau, presas no saco, sem peso, sem brilho e sem tapar o clique ({[(f[0], f[4], f[5]) for f in fire]})")
    row(len(fire) == 4 and fire[1][7] < fire[2][7] < fire[3][7] and fire[3][7] < 2.2, f"e o fogo cresce ({nums([f[7] for f in fire[1:]])} studs)")
    row(len(fire) == 4 and all(0.02 < f[9] < 0.6 for f in fire[1:]) and all(f[8] < 3.2 for f in fire), f"tremulando de leve, sempre perto do ombro (giro {nums([f[9] for f in fire])}; distância {nums([f[8] for f in fire])})")
    row(len(fire) == 4 and [f[3] for f in fire] == [False, False, False, True] and get("fireGone") == [True, True], "o dobro do dia também vai no personagem, e os dois saem com o saco")
    rest = get("fireRest") or [0, 0, 1, False]
    row(rest[0] == rest[1] == rest[2] and rest[3], f"escondido, o fogo some junto; com menos movimento ele fica parado ({rest})")
    row(get("fireLow") == 1, f"gráficos baixos: uma chama só ({get('fireLow')})")
    model = get("fireModel") or []
    row(len(model) == 8 and all(m[0] == 5 and m[1] == 15 and m[2] == 0 and 0.6 < m[3] < 2.6 and m[4] == 0 for m in model), f"com o modelo no lugar, no saco e no item: altura {nums([m[3] for m in model])}, nenhuma nasce dentro do corpo ({[m[4] for m in model]})")
    price = get("fireCost") or [99, 99]
    row(price[0] < 1.6, f"oito pessoas correndo com o fogo inteiro: {price[0]:.2f} ms por quadro no servidor de teste (o pior {price[1]:.2f})")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do malote", script, "150s")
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
