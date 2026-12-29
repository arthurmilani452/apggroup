#!/usr/bin/env python3
"""
Confere a casa por dentro (Game/Home) num servidor do Roblox de verdade (Open Cloud): a porta fechada, o ENTRAR, o salão, recolher lá dentro, a
máquina de dinheiro no lugar dela, a invasão inteira com o cofre no salão, e ninguém preso nem perdido.

    python3 avenida/tools/smoke/casa_check.py            # confere com a casa por dentro ligada
    python3 avenida/tools/smoke/casa_check.py --antes    # confere que Config.Home.On = false volta à casa de antes
    python3 avenida/tools/smoke/casa_check.py --script   # só imprime o script Luau que seria enviado

Os módulos são os de verdade (o Shared inteiro; Plots, PlotBuilder, Economy, Carry, Combat, Invasion e Home), ligados na ordem do Main, nos terrenos
do lugar publicado. Os jogadores são falsos (tabela com um corpo R15 ancorado), e o "apertar o botão" roda as mesmas funções que os prompts chamam,
depois de conferir o que a tela confere: quem vê o botão (For, PlotIndex) e a distância. O "andar" desce um raio até o chão e testa a caixa do corpo
a cada passo, com a colisão de verdade. A FÍSICA NÃO RODA na Luau Execution, e não há tela: a animação da porta, a câmera, o cenário, o atraso da
rede e o celular ficam para a conferência no jogo.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import police_check  # noqa: E402

WANTED = ("Analytics", "Plots", "Economy", "Carry", "Combat", "Invasion", "Home")


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(police_check.ALWAYS)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        pending.extend(game_check.game_requires(texts[name]))
    out = []
    for name in sorted(seen):
        # o jogo não dispara prompt sem um jogador de verdade: guarda as funções ligadas neles, para o check chamar
        text, n = re.subn(r"\bprompt\.(Triggered|PromptButtonHoldBegan|PromptButtonHoldEnded):Connect\(", r'_G.Hook(prompt, "\1", ', texts[name])
        if name in ("Economy", "Invasion", "Home", "Carry") and n == 0:
            raise SystemExit(f"{name}.luau não liga mais nenhum prompt (atualize o casa_check.py)")
        if name == "Carry":  # o malote que volta sozinho procura a vítima entre os jogadores de verdade
            text = text.replace("Players:GetPlayerByUserId(d.m.VictimId)", "Carry.PlayerOf(d.m.VictimId)")
        out.append((name, text))
    return out


def systems():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga mais todos os sistemas da casa (atualize o casa_check.py)")
    return order


def shared_sources(on):
    out = []
    for name, text in game_check.modules(game_check.SHARED):
        if name == "Config" and not on:
            head, tail = text.split("Config.Home = {", 1)
            if "\tOn = true," not in tail:
                raise SystemExit("Config.Home.On não achado (atualize o casa_check.py)")
            text = head + "Config.Home = {" + tail.replace("\tOn = true,", "\tOn = false,", 1)
        out.append((name, text))
    return out


HEAD, _ = police_check.BODY.split("-- 1) os policiais nascem em threads")
HEAD = HEAD.replace('Workspace:FindFirstChild("Drops") }', 'Workspace:FindFirstChild("Drops"), Workspace:FindFirstChild("Homes") }')

BODY = r"""
local PhysicsService = game:GetService("PhysicsService")
local L, R, C, Inv = require(Shared.HomeLayout), require(Shared.HomeRules), Config.Home, Config.Invasion
local Plots, Economy, Home, Invasion = Registry.Plots, Registry.Economy, Registry.Home, Registry.Invasion
Inv.OpenFor = 16 -- só neste teste: a porta fecha logo
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function() end }
local signals, notes, alarms, events = {}, {}, {}, {}
Registry.Remotes = { Notify = rec, State = rec,
	Alarm = { FireClient = function(_, _, on) table.insert(alarms, on) end },
	Event = { FireClient = function(_, who, kind, data) table.insert(events, { who = who.Name, kind = kind, amount = data and data.amount, plot = data and data.plot }) end },
	Effect = { FireClient = function() end, FireAllClients = function(_, name, at, extra)
		if name == "Home" then table.insert(signals, { at = os.clock(), who = at, e = extra }) end
	end },
	NotifyPlayer = function(player, key) table.insert(notes, player.Name .. " " .. key) end, NotifyAll = function() end }
Registry.Data = { Get = function(p) return p.profile end, PlayTimeNow = function() return 1e6 end }
local people = {}
Home.PlayerList = function() return people end
Carry.PlayerOf = function(id) for _, p in people do if p.UserId == id then return p end end return nil end
Plots.PlayersInside = function(plot, strict)
	local list = {}
	for _, p in people do if Plots.IsInside(p, plot, strict) then table.insert(list, p) end end
	return list
end

local nextId = -26262600
local function body(name)
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("BaseWalkSpeed", 20)
	-- o jogo ignora os corpos dos jogadores de verdade ao achar o chão do malote: estes também não contam
	for _, d in rig:GetDescendants() do if d:IsA("BasePart") then d.CanCollide, d.CanQuery = false, false end end
	return rig
end
local function fake(name, over)
	local a = { Tutorial = 6 }
	nextId -= 1
	local p = { Name = name, DisplayName = name, UserId = nextId, Parent = Players, Character = body(name), CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end, profile = { Data = defaultData() } }
	for k, v in over do p.profile.Data[k] = v end
	table.insert(people, p)
	Economy.OnLoaded(p)
	return p
end
local function rootOf(p) return p.Character.HumanoidRootPart end
local function standing(p) return p.Character:FindFirstChildOfClass("Humanoid").HipHeight + rootOf(p).Size.Y / 2 end
local function pivot(p, cf) p.Character:PivotTo(cf * rootOf(p).CFrame:ToObjectSpace(p.Character:GetPivot())) end
local function baseOf(i) return Plots.Models()[i].Anchors.CFrame end
local function hallOf(i) return baseOf(i) * CFrame.new(0, L.Up, L.DoorZ) end
local function builtOf(i) return Plots.Models()[i]:FindFirstChild("Built") end
local function at(p, frame) local v = frame:PointToObjectSpace(rootOf(p).Position) return { v.X, v.Y, v.Z } end
local function count(who, step) local n = 0 for _, s in signals do if s.who == who.Character and s.e.step == step then n += 1 end end return n end
local function noted(key) return table.find(notes, key) ~= nil end

-- o que segura um corpo: as peças sólidas, sem os bonecos
local solidParams = OverlapParams.new()
solidParams.RespectCanCollide, solidParams.FilterType = true, Enum.RaycastFilterType.Exclude
local rayParams = RaycastParams.new()
rayParams.RespectCanCollide, rayParams.FilterType = true, Enum.RaycastFilterType.Exclude
local function filters()
	local list = {}
	for _, p in people do table.insert(list, p.Character) end
	solidParams.FilterDescendantsInstances, rayParams.FilterDescendantsInstances = list, list
end
-- (altura do chão embaixo dele, o que está dentro da caixa do corpo acima do degrau)
local function footing(p, cf)
	filters()
	local pos = cf.Position
	local hit = Workspace:Raycast(pos + Vector3.new(0, 1, 0), Vector3.new(0, -14, 0), rayParams)
	local box = Workspace:GetPartBoundsInBox(CFrame.new(pos + Vector3.new(0, 0.6, 0)), Vector3.new(2, 4, 2), solidParams)
	return if hit then pos.Y - standing(p) - hit.Position.Y else 99, box[1] and box[1]:GetFullName()
end
-- anda em linha reta no frame dado, de (x, z) até (x, z), pisando no chão; devolve nil ou o que o segurou
local function walk(p, frame, to)
	local from = frame:PointToObjectSpace(rootOf(p).Position)
	local feet = from.Y - standing(p)
	local delta = Vector3.new(to[1] - from.X, 0, to[2] - from.Z)
	local steps = math.max(1, math.ceil(delta.Magnitude / 0.5))
	filters()
	for k = 1, steps do
		local x, z = from.X + delta.X * k / steps, from.Z + delta.Z * k / steps
		local top = frame * Vector3.new(x, feet + 2.2, z)
		local hit = Workspace:Raycast(top, Vector3.new(0, -8, 0), rayParams)
		if not hit then return ("sem chão em %.1f, %.1f"):format(x, z) end
		local ground = frame:PointToObjectSpace(hit.Position).Y
		if ground - feet > 1.2 then return ("degrau de %.1f em %.1f, %.1f (%s)"):format(ground - feet, x, z, hit.Instance.Name) end
		feet = ground
		local cf = frame * CFrame.new(x, feet + standing(p), z) * CFrame.lookAt(Vector3.zero, if delta.Magnitude > 0.1 then delta else -Vector3.zAxis)
		local box = Workspace:GetPartBoundsInBox(cf * CFrame.new(0, 0.7, 0), Vector3.new(1.8, 3.6, 1.2), solidParams)
		if box[1] then return ("%s em %.1f, %.1f"):format(box[1].Name, x, z) end
		pivot(p, cf)
	end
	return nil
end

-- o botão, como na tela: aparece para quem é (PromptFilter) e de perto
local function sees(p, prompt)
	if not (prompt and prompt.Parent and prompt.Enabled) then return false end
	local who, index = prompt:GetAttribute("For"), prompt:GetAttribute("PlotIndex")
	local mine = Plots.IndexOf(p) == index
	if (who == "Owner" and not mine) or (who == "Invader" and mine) then return false end
	return (rootOf(p).Position - prompt.Parent.Position).Magnitude <= prompt.MaxActivationDistance
end
local function press(p, prompt, part) -- part: segura só essa parte do tempo e solta
	if not sees(p, prompt) then return false end
	local h = _G.Handlers[prompt] or {}
	if h.PromptButtonHoldBegan then h.PromptButtonHoldBegan(p) end
	task.wait(prompt.HoldDuration * (part or 1) + (if part then 0 else 0.03))
	if not part and h.Triggered then h.Triggered(p) end
	if h.PromptButtonHoldEnded then h.PromptButtonHoldEnded(p) end
	return true
end
local function doorPrompt(i, name) local d = builtOf(i) and builtOf(i):FindFirstChild("Door") return d and d:FindFirstChild(name) end
local function vaultPrompt(i, name) local v = builtOf(i) and builtOf(i):FindFirstChild("Vault") return v and v:FindFirstChild(name) end
local function force(p, prompt) local h = _G.Handlers[prompt] if h and h.Triggered then h.Triggered(p) end end -- cliente modificado: dispara de onde estiver
local function atDoor(p, i, x) pivot(p, baseOf(i) * CFrame.new(x or 0, Config.PlotLook.FloorTop + standing(p), 3)) end
local function inside(p, i) return p.attrs.HomeIn == i and Home.InsideOf(p) == i and Plots.IsInside(p, Plots.Models()[i], true) end
local function goIn(p, i, name)
	atDoor(p, i)
	waitFor(function() return Home.InsideOf(p) == nil end, 2) -- estava em outra casa
	task.wait(C.EnterEvery + 0.1)
	atDoor(p, i)
	press(p, doorPrompt(i, name))
	local got = waitFor(function() return inside(p, i) end, 3)
	task.wait(C.EnterEvery + 0.1)
	return got
end
local function bagOnFloor(kind) for _, d in Workspace.Drops:GetChildren() do if d:GetAttribute("Kind") == kind then return d end end return nil end
-- a máquina de dinheiro: aqui só o corpo e o lugar, com um modelo de mentira por visual (o de verdade e a tela são do maquina_casa_check)
local ServerStorage = game:GetService("ServerStorage")
local STAGES = Config.PlotLook.Mint.Stages
local function machines()
	local shelf = ServerStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	shelf.Name, shelf.Parent = "Models3D", ServerStorage
	for n in STAGES do
		if not shelf:FindFirstChild("Maquina" .. n) then
			local m, p = Instance.new("Model"), Instance.new("Part")
			m.Name, p.Name = "Maquina" .. n, "Body"
			p.Anchored, p.CanCollide, p.Size, p.CFrame = true, false, Vector3.new(2, 2, 2), CFrame.new(0, 1, 0)
			m.WorldPivot = CFrame.identity
			p.Parent, m.Parent = m, shelf
		end
	end
end
-- o cenário de cada nível: aqui só o nome (o desenho é da tela). Sem ele em Models3D o servidor não põe o corpo dos móveis
local function scenes()
	local shelf = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	shelf.Name, shelf.Parent = "Models3D", ReplicatedStorage
	for n = 1, L.Levels do
		if not shelf:FindFirstChild("CasaDentro" .. n) then
			local m = Instance.new("Model")
			m.Name, m.Parent = "CasaDentro" .. n, shelf
		end
	end
end
local function furniture(i) local n = 0 for _, d in Workspace.Homes["Home" .. i]:GetChildren() do if d.Name == "Solid" then n += 1 end end return n end
local function mintOf(i) return builtOf(i) and builtOf(i):FindFirstChild("Mint") end
local function mintBodies(i) local list = {} for _, d in mintOf(i):GetChildren() do if d.Name == "Body" and d:IsA("BasePart") then table.insert(list, d) end end return list end
local function mintStage(i) for _, d in mintOf(i):GetChildren() do if d:GetAttribute("Stage") then return d:GetAttribute("Stage"), d end end return nil end
local function isFront(v) return math.abs(v[1]) <= C.Side + 0.1 and math.abs(v[3] - (Inv.EjectOut - 2)) < 0.2 end -- a porta fica em z = -2

local ok, err = pcall(function()
"""

ON = r"""
	-- 1) os salões
	r.halls = { #Workspace.Homes:GetChildren(), Config.Map.PlotCount }
	local wrong, strangers, unsafe, most = {}, {}, {}, 0
	local PRules = require(Shared.PoliceRules)
	for i in Plots.Models() do
		local model = Workspace.Homes:FindFirstChild("Home" .. i)
		local n = 0
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				n += 1
				local solid = d.Name ~= "Exit"
				if not d.Anchored or d.Transparency < 1 or d.CanTouch or d.CastShadow or d.CanCollide ~= solid or d.CanQuery ~= solid then table.insert(wrong, d:GetFullName()) end
			end
		end
		most = math.max(most, n)
		local prompt = model.Exit:FindFirstChild("LeavePrompt")
		if not (prompt and prompt:GetAttribute("For") == "All" and model:GetAttribute("Level") == 1) then table.insert(wrong, "Exit " .. i) end
		-- nada do mapa (nem do salão vizinho) entra neste salão, nem por perto
		local room, frame = L.Room, hallOf(i)
		local params = OverlapParams.new()
		params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { model }
		local size = Vector3.new(room.X1 - room.X0, room.H, room.Z1 - room.Z0)
		for _, d in Workspace:GetPartBoundsInBox(frame * CFrame.new(0, room.H / 2, (room.Z0 + room.Z1) / 2), size + Vector3.new(3, 10, 3), params) do
			if d ~= Workspace.Terrain then table.insert(strangers, d:GetFullName()) end
		end
		for _, x in { room.X0, room.X1 } do for _, z in { room.Z0, room.Z1 } do
			local p = frame * Vector3.new(x, 0, z)
			if not PRules.Safe(p.X, p.Z) then table.insert(unsafe, i) end
		end end
	end
	r.wrong, r.strangers, r.unsafe, r.most = wrong, strangers, unsafe, most

	-- 2) o dono: a porta fechada e sólida, para ele também
	local ana = fake("Ana", { House = 1, Vault = 500, Wallet = 100, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } })
	local a = Plots.Assign(ana)
	local beto = fake("Beto", { House = 1, Decoders = { Comum = 9, Raro = 9, Epico = 9 } })
	local b = Plots.Assign(beto)
	local caio = fake("Caio", { House = 1, Decoders = { Comum = 9, Raro = 0, Epico = 0 } })
	Plots.Assign(caio)
	local function door() return builtOf(a).Door end
	local shut = door().CFrame
	r.door = { door().CanCollide, door().Transparency, PhysicsService:CollisionGroupsAreCollidable(Config.Plots.Groups.Owner .. a, door().CollisionGroup),
		doorPrompt(a, "EnterPrompt") ~= nil, doorPrompt(a, "DecoderPrompt") ~= nil, doorPrompt(a, "RaidPrompt") == nil }
	local vault = builtOf(a).Vault
	r.vault = { vault.Transparency, vault.CanCollide, builtOf(a):FindFirstChild("Cofre") == nil and builtOf(a):FindFirstChild("Safe") == nil,
		vaultPrompt(a, "Prompt") ~= nil, vaultPrompt(a, "StealPrompt") ~= nil, vault.Position.Y - vault.Size.Y / 2 - hallOf(a).Y - L.Stage.Top }

	-- 3) entra: o sinal na hora, o teleporte depois que a porta abre na tela; o segundo toque não conta
	atDoor(ana, a)
	r.others = { sees(beto, doorPrompt(a, "EnterPrompt")), sees(ana, doorPrompt(a, "DecoderPrompt")) }
	local t0 = os.clock()
	r.pressed = press(ana, doorPrompt(a, "EnterPrompt"))
	press(ana, doorPrompt(a, "EnterPrompt"))
	local s = signals[#signals]
	r.enterSignal = s and { s.who == ana.Character, s.e.step, s.e.plot == a, s.e.raid, s.e.level, s.e.by == ana.UserId, s.e.time, #signals }
	r.stillOut = ana.attrs.HomeIn == nil
	waitFor(function() return ana.attrs.HomeIn ~= nil end, 4)
	r.walk = os.clock() - t0
	r.inside = { inside(ana, a), at(ana, hallOf(a)), standing(ana), rootOf(ana).CFrame.LookVector:Dot(-hallOf(a).ZVector) }
	-- quem chega junto: os três lugares da entrada, com o chão embaixo e nada em cima
	r.arrive = {}
	for n = 1, 3 do
		local cf = hallOf(a) * CFrame.new(L.Enter[1] + R.Side(n), standing(ana) + 0.05, L.Enter[2])
		table.insert(r.arrive, { footing(ana, cf) })
	end

	-- 4) recolhe no cofre de dentro: da entrada não alcança; anda até ele, de frente e dos lados
	local d = ana.profile.Data
	r.farVault = sees(ana, vaultPrompt(a, "Prompt"))
	r.toVault = walk(ana, hallOf(a), { 0, -35.4 }) or "livre"
	r.atVault = { at(ana, hallOf(a))[2] - standing(ana), L.Stage.Top }
	local had, wallet = math.floor(d.Vault), d.Wallet
	local before = #events
	r.collectPress = press(ana, vaultPrompt(a, "Prompt"))
	r.collect = { had, d.Wallet - wallet, d.Vault }
	local shown = events[before + 1]
	r.opened = shown ~= nil and #events == before + 1 and shown.who == "Ana" and shown.kind == "VaultOpened" and shown.plot == a
	r.around = { walk(ana, hallOf(a), { -6.4, -35.4 }) or "livre", walk(ana, hallOf(a), { -6.4, -39.5 }) or "livre", walk(ana, hallOf(a), { -6.4, -35.4 }) or "livre",
		walk(ana, hallOf(a), { 6.4, -35.4 }) or "livre", walk(ana, hallOf(a), { 6.4, -39.5 }) or "livre" }
	r.sideReach = sees(ana, vaultPrompt(a, "Prompt"))

	-- 5) compra a casa nova lá dentro: ninguém sai do lugar, o cenário troca de nível, os botões voltam nas peças novas
	-- (com um sofá de mentira no nível 2, em cima de quem está no canto de morar: a pessoa vai para a entrada)
	r.furniture = {}
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	if not (models and models:FindFirstChild("CasaDentro1")) then -- sem o cenário (o salão simples na tela): nenhum corpo invisível
		table.insert(r.furniture, { furniture(a), 0 })
	end
	scenes()
	for house = 1, 4 do
		d.House = house
		Plots.Rebuild(ana)
		table.insert(r.furniture, { furniture(a), #(L :: any).Solids[house] })
	end
	local kept = (L :: any).Solids
	L.Solids = { [2] = { { 12, 18, 0, 3.5, -22, -15 } } }
	d.House = 1
	Plots.Rebuild(ana)
	pivot(ana, hallOf(a) * CFrame.new(14, standing(ana), -18))
	d.House = 2
	Plots.Rebuild(ana)
	local sofa = Workspace.Homes["Home" .. a]:FindFirstChild("Solid")
	r.sofa = { sofa ~= nil and sofa.CanCollide, at(ana, hallOf(a))[3], inside(ana, a) }
	L.Solids = kept
	r.levels = {}
	-- (o nível da base: o barraco e, da Pedra em diante, o prédio; a casa por dentro vai do 1 ao 4)
	local Levels = require(Shared.LevelRules)
	local BASES = { 1, 4, 10, 30 }
	local function grow(level)
		d.House, d.Farm = 1, level
		Levels.Raise(d)
	end
	for _, level in BASES do
		grow(level)
		local before = rootOf(ana).Position
		Plots.Rebuild(ana)
		local model = Workspace.Homes["Home" .. a]
		-- a sala inteira do mesmo jeito em cada nível: da porta ao cofre, à estante e aos pedestais
		pivot(ana, hallOf(a) * CFrame.new(0, standing(ana), -5))
		-- (do palco até os troféus se passa entre os dois primeiros pedestais: na casa 4, a estátua do caramelo fica na linha reta; e dos troféus
		-- para o meio, entre os dois últimos: mais para a porta fica a bancada das malas)
		local way = {}
		for _, to in { { 0, -31 }, { -8, -24 }, { -20, -24 }, { -20, -30 }, { -20, -9 }, { -20, -16.2 }, { 0, -16.2 }, { 0, -9 }, { 0, -36 } } do
			table.insert(way, walk(ana, hallOf(a), to) or "livre")
		end
		task.wait(0.3)
		table.insert(r.levels, { model:GetAttribute("Level"), (rootOf(ana).Position - before).Magnitude < 60 and inside(ana, a), way,
			vaultPrompt(a, "Prompt") ~= nil and vaultPrompt(a, "StealPrompt") ~= nil and doorPrompt(a, "EnterPrompt") ~= nil and doorPrompt(a, "DecoderPrompt") ~= nil })
	end

	-- 5b) a máquina de dinheiro: uma só, no salão, do tamanho de lá, com o corpo sólido. Quem está no lugar quando ela troca sai para a frente dela, e
	-- quem está atrás consegue sair andando
	machines()
	d.Stats = d.Stats or {}
	d.Stats.Delivered = 1e6
	d.House, d.Farm, d.MintLook = 1, 1, 0
	Plots.Rebuild(ana)
	r.mint, r.mintAt = {}, {}
	for n, look in STAGES do
		local boxes = R.Machine(look.Bodies)
		pivot(ana, hallOf(a) * CFrame.new((boxes[1][1] + boxes[1][2]) / 2, standing(ana), (boxes[1][5] + boxes[1][6]) / 2))
		if require(Shared.MintLook).Stage(n) == n then -- a máquina do nível; as outras são só visuais
			d.Farm = n
			Plots.Rebuild(ana)
		else
			d.MintLook = n -- só a cara: não refaz o terreno
			Plots.SkinMint(ana)
		end
		local v = at(ana, hallOf(a))
		local out = v[1] < boxes[1][1] - 1 and math.abs(v[2] - standing(ana)) < 0.2 and inside(ana, a)
		-- o corpo: as caixas do Config no lugar do contrato, sólidas, e nada mais dela segura ninguém
		local good, bodies = 0, mintBodies(a)
		for _, part in bodies do
			local rel = hallOf(a):ToObjectSpace(part.CFrame)
			local size = (rel - rel.Position):VectorToWorldSpace(part.Size)
			for _, b in boxes do
				if math.abs(rel.X - (b[1] + b[2]) / 2) + math.abs(rel.Z - (b[5] + b[6]) / 2) < 0.02 and math.abs(math.abs(size.X) - (b[2] - b[1])) < 0.02
					and math.abs(math.abs(size.Z) - (b[6] - b[5])) < 0.02 and math.abs(rel.Y - b[4] / 2) < 0.02 and part.CanCollide and part.Anchored then good += 1 end
			end
		end
		local stage, clone = mintStage(a)
		local rel = hallOf(a):ToObjectSpace(clone:GetPivot())
		table.insert(r.mintAt, (rel.Position - Vector3.new(L.Machine.X, 0, L.Machine.Z)).Magnitude < 0.02 and math.abs(clone:GetScale() - L.Machine.Scale) < 0.001)
		local way = walk(ana, hallOf(a), { 8, -17 }) or walk(ana, hallOf(a), { 8, -29 }) or "livre"
		pivot(ana, hallOf(a) * CFrame.new(24.9, standing(ana), L.Machine.Z)) -- entre ela e a parede: sai pelo fundo
		local back = walk(ana, hallOf(a), { 24.9, -31.2 }) or walk(ana, hallOf(a), { 8, -31.2 }) or "livre"
		table.insert(r.mint, { stage == n, out, #bodies == #boxes and good == #boxes, way, back })
		pivot(ana, hallOf(a) * CFrame.new(0, standing(ana), -5))
	end
	local mints = 0
	for _, x in builtOf(a):GetDescendants() do if x.Name == "Mint" then mints += 1 end end
	r.mintOne = { mints, mintOf(a):GetAttribute("Scale"), mintOf(a):GetAttribute("Level"), builtOf(a):FindFirstChild("FarmMachine1") == nil }
	d.Farm, d.MintLook = 1, 0
	Plots.Rebuild(ana)

	-- 6) sai andando para o vão da porta: na frente da casa, olhando a rua, com o chão embaixo, no barraco e no prédio
	r.out = {}
	for _, level in BASES do
		grow(level)
		Plots.Rebuild(ana)
		if not inside(ana, a) then goIn(ana, a, "EnterPrompt") end
		local leaves = count(ana, "leave")
		local way = walk(ana, hallOf(a), { 1, -1.3 }) or "livre"
		local t1 = os.clock()
		waitFor(function() return ana.attrs.HomeIn == nil end, 3)
		local took, spot, spots = os.clock() - t1, at(ana, baseOf(a)), {}
		for n = 1, 3 do table.insert(spots, { footing(ana, baseOf(a) * CFrame.new(R.Side(n), spot[2], spot[3])) }) end
		table.insert(r.out, { way, count(ana, "leave") - leaves, took, isFront(spot), rootOf(ana).CFrame.LookVector:Dot(baseOf(a).ZVector), spots, Plots.IsInside(ana, Plots.Models()[a]) })
		task.wait(C.EnterEvery + 0.1)
	end
	-- e pelo SAIR; e quem entra de novo espera menos
	atDoor(ana, a)
	local t2 = os.clock()
	press(ana, doorPrompt(a, "EnterPrompt"))
	waitFor(function() return inside(ana, a) end, 3)
	r.again = os.clock() - t2
	task.wait(C.EnterEvery + 0.1)
	r.leavePrompt = { press(ana, Workspace.Homes["Home" .. a].Exit.LeavePrompt), waitFor(function() return ana.attrs.HomeIn == nil end, 2) }

	-- 7) pedido de longe, ou de quem não pode: nada acontece
	grow(1)
	d.Vault = 1000
	Plots.Rebuild(ana)
	task.wait(C.EnterEvery + 0.1)
	local quiet = #signals
	pivot(ana, baseOf(a) * CFrame.new(0, 4, 30))
	force(ana, doorPrompt(a, "EnterPrompt"))
	local walletNow = d.Wallet
	force(ana, vaultPrompt(a, "Prompt"))
	force(ana, Workspace.Homes["Home" .. a].Exit.LeavePrompt)
	atDoor(beto, a, 1)
	force(beto, doorPrompt(a, "EnterPrompt"))
	task.wait(1.4)
	r.cheat = { #signals - quiet, d.Wallet - walletNow, ana.attrs.HomeIn == nil and beto.attrs.HomeIn == nil, noted("Beto DOOR_LOCKED") }

	-- 8) a invasão: o decodificador solta o pistão e o INVADIR aparece no lugar dele, com a porta ainda fechada e sólida
	r.plug = press(beto, doorPrompt(a, "DecoderPrompt"))
	r.alarm = alarms[#alarms]
	r.vaultLocked = Invasion.VaultLocked(ana)
	r.opened = waitFor(function() return builtOf(a):GetAttribute("DoorFree") == true end, 12)
	task.wait(0.6)
	r.free = { door().CanCollide, (door().CFrame.Position - shut.Position).Magnitude, builtOf(a):GetAttribute("DoorOpen") == nil, doorPrompt(a, "DecoderPrompt") == nil,
		sees(beto, doorPrompt(a, "RaidPrompt")), sees(ana, doorPrompt(a, "RaidPrompt")), builtOf(a):GetAttribute("LocksOut") }
	atDoor(caio, a, -1)
	press(beto, doorPrompt(a, "RaidPrompt"))
	press(caio, doorPrompt(a, "RaidPrompt"))
	s = signals[#signals]
	r.raidSignal = { s.who == caio.Character, s.e.step, s.e.raid, s.e.plot == a }
	waitFor(function() return inside(beto, a) and inside(caio, a) end, 3)
	r.raiders = { inside(beto, a), inside(caio, a), (rootOf(beto).Position - rootOf(caio).Position).Magnitude }
	r.raidWay = walk(beto, hallOf(a), { 0, -35.4 }) or "livre"
	r.letGo = { press(beto, vaultPrompt(a, "StealPrompt"), 0.3), Carry.IsCarrying(beto) } -- soltou antes: nada
	task.wait(0.3)
	r.steal = { press(beto, vaultPrompt(a, "StealPrompt")), Carry.IsCarrying(beto), beto.Character:GetAttribute("Carrying"), d.Vault }
	-- sai com o malote: não conta como teleporte, e a entrega é no terreno dele, sem entrar em casa
	r.wayOut = walk(beto, hallOf(a), { 0, -1.3 }) or "livre"
	waitFor(function() return beto.attrs.HomeIn == nil end, 3)
	task.wait(0.6)
	r.carryOut = { Carry.IsCarrying(beto), isFront(at(beto, baseOf(a))) }
	Carry.Get(beto).PickedAt -= 120 -- a caminhada até em casa
	local before = beto.profile.Data.Wallet
	pivot(beto, baseOf(b) * CFrame.new(0, 0.6 + standing(beto), 24))
	r.delivered = { waitFor(function() return not Carry.IsCarrying(beto) end, 2), beto.profile.Data.Wallet - before }
	-- o tempo acaba com o Caio desmaiado lá dentro e um malote de loja no chão do salão: os dois vão para a rua, o INVADIR some, o decodificador volta
	r.caioStays = inside(caio, a)
	Carry.Give(caio, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" })
	caio.Character:SetAttribute("Knocked", true)
	waitFor(function() return bagOnFloor("shop") ~= nil end, 2)
	local bag = bagOnFloor("shop")
	local function bagAt(frame) local v = frame:PointToObjectSpace(bag:GetPivot().Position) return { v.X, v.Y, v.Z } end
	r.bagIn = bag and bagAt(hallOf(a))
	local Bags = require(Shared.BagRules)
	r.bagWant = Config.Carry.DropLift * Bags.Scale(Bags.Weight(50)) -- o malote pequeno é menor, e o centro dele fica mais baixo
	r.closed = waitFor(function() return builtOf(a):GetAttribute("DoorFree") == false end, Inv.OpenFor + 3)
	task.wait(0.3)
	r.after = { caio.attrs.HomeIn == nil, isFront(at(caio, baseOf(a))), doorPrompt(a, "RaidPrompt") == nil, doorPrompt(a, "DecoderPrompt") ~= nil, count(caio, "out"),
		d.ProtectedUntil > Workspace:GetServerTimeNow(), Invasion.VaultLocked(ana) }
	r.bagOut = bag.Parent and bagAt(baseOf(a))
	caio.Character:SetAttribute("Knocked", false)

	-- 8b) o prédio: do portão à portaria a pé, a porta fechada segura, o dono entra e sai, o invasor solta o pistão, entra, rouba e sai; e quem ficou
	-- preso dentro da parede do prédio ou da portaria vai para a frente da porta
	-- (cada nível com um dono novo: a base da Ana está protegida, acabou de ser roubada)
	r.towers = {}
	for _, level in { 4, 7, 11, 15, 19, 23, 27, 30 } do -- o primeiro nível de cada minério, e o último
		local own = { House = 1, Farm = level, Vault = 1000, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } }
		local gil = fake("Gil" .. level, Levels.Raise(own))
		local g = Plots.Assign(gil)
		local row = { level, builtOf(g):FindFirstChild("Tower") ~= nil and builtOf(g):FindFirstChild("Casa1") == nil }
		table.insert(r.towers, row)
		pivot(gil, baseOf(g) * CFrame.new(0, 0.2 + standing(gil), 31))
		row[3] = walk(gil, baseOf(g), { 0, 3 }) or "livre"
		row[4] = walk(gil, baseOf(g), { 0, -4 }) or "livre" -- a porta fechada, para o dono também
		row[5] = goIn(gil, g, "EnterPrompt")
		row[6] = walk(gil, hallOf(g), { 1, -1.3 }) or "livre"
		waitFor(function() return gil.attrs.HomeIn == nil end, 3)
		local v = at(gil, baseOf(g))
		row[7] = { isFront(v), footing(gil, baseOf(g) * CFrame.new(v[1], v[2], v[3])) }
		task.wait(C.Settle + 0.1)
		row[8] = {}
		for _, z in { -5, -12 } do -- na portaria e no corpo do prédio
			pivot(gil, baseOf(g) * CFrame.new(if z == -5 then 5 else 0, Config.PlotLook.FloorTop + standing(gil), z))
			table.insert(row[8], waitFor(function() return isFront(at(gil, baseOf(g))) end, 1.5))
			task.wait(C.Settle + 0.1)
		end
		pivot(beto, baseOf(g) * CFrame.new(1.2, 0.2 + standing(beto), 26))
		row[9] = walk(beto, baseOf(g), { 1.2, 3 }) or "livre"
		atDoor(beto, g, 1)
		row[10] = press(beto, doorPrompt(g, "DecoderPrompt")) and waitFor(function() return builtOf(g):GetAttribute("DoorFree") == true end, 12)
		task.wait(0.3)
		row[11] = goIn(beto, g, "RaidPrompt")
		row[12] = walk(beto, hallOf(g), { 0, -35.4 }) or "livre"
		row[13] = press(beto, vaultPrompt(g, "StealPrompt")) and Carry.IsCarrying(beto)
		row[14] = walk(beto, hallOf(g), { 0, -1.3 }) or "livre"
		waitFor(function() return beto.attrs.HomeIn == nil end, 3)
		v = at(beto, baseOf(g))
		row[15] = { isFront(v), footing(beto, baseOf(g) * CFrame.new(v[1], v[2], v[3])) }
		row[16] = walk(beto, baseOf(g), { 0, 26 }) or "livre"
		if Carry.Get(beto) then Carry.Get(beto).PickedAt -= 120 end -- a caminhada até em casa
		local purse = beto.profile.Data.Wallet
		pivot(beto, baseOf(b) * CFrame.new(0, 0.6 + standing(beto), 24))
		row[17] = waitFor(function() return not Carry.IsCarrying(beto) end, 2) and beto.profile.Data.Wallet > purse
		for _, name in { "Carry", "Combat", "Invasion", "Home" } do
			if Registry[name].OnPlayerRemoving then Registry[name].OnPlayerRemoving(gil) end
		end
		table.remove(people, table.find(people, gil))
		gil.Parent = nil
		Plots.Release(gil)
		gil.Character:Destroy()
		task.wait(0.4)
	end

	-- 9) casa sem pistão (a do Beto): vale para todos, com a porta fechada. Segurar tranca o cofre; soltar destranca
	local bd = beto.profile.Data
	bd.Vault = 500 -- dentro do tamanho do cofre: tudo o que sai cabe de volta
	r.noLocks = { builtOf(b).Door.CanCollide, builtOf(b):GetAttribute("DoorFree"), doorPrompt(b, "DecoderPrompt") == nil }
	r.caioIn = goIn(caio, b, "RaidPrompt")
	r.anaIn = goIn(ana, b, "RaidPrompt")
	r.caioWay = walk(caio, hallOf(b), { 0, -35.4 }) or "livre"
	local holdPrompt, lockedWhile = vaultPrompt(b, "StealPrompt"), nil
	task.delay(0.5, function() lockedWhile = Invasion.VaultLocked(beto) end)
	press(caio, holdPrompt, 0.4)
	r.pending = { lockedWhile, Invasion.VaultLocked(beto) }
	task.wait(0.4)
	-- rouba e desmaia lá dentro: o malote cai no piso do salão; o dono entra, pega e o dinheiro volta para o cofre
	press(caio, holdPrompt)
	local full = bd.Vault
	r.fell = { Carry.IsCarrying(caio) }
	caio.Character:SetAttribute("Knocked", true)
	waitFor(function() return bagOnFloor("invasion") ~= nil end, 2)
	bag = bagOnFloor("invasion")
	r.fell[2] = bag and bagAt(hallOf(b))
	r.ownerIn = goIn(beto, b, "EnterPrompt")
	walk(beto, hallOf(b), { 0, -33 })
	r.recovered = { press(beto, bag and bag:FindFirstChildWhichIsA("ProximityPrompt", true)), bd.Vault - full, bagOnFloor("invasion") == nil }
	caio.Character:SetAttribute("Knocked", false)
	-- ninguém pega: no fim do tempo ele volta sozinho para o cofre
	Config.Carry.DropTime = 2
	walk(ana, hallOf(b), { 0, -35.4 })
	press(ana, holdPrompt)
	full = bd.Vault
	r.lostBag = { Carry.IsCarrying(ana) }
	ana.Character:SetAttribute("Knocked", true)
	waitFor(function() return bagOnFloor("invasion") ~= nil end, 2)
	r.lostBag[2] = waitFor(function() return bagOnFloor("invasion") == nil end, 4)
	r.lostBag[3] = bd.Vault - full
	ana.Character:SetAttribute("Knocked", false)

	-- 10) o dono sai do jogo no meio: quem está no salão recebe a parte dele e vai para a rua; o terreno muda de dono, trancado
	local duda = fake("Duda", { House = 3, Vault = 1000 })
	local e = Plots.Assign(duda)
	r.dudaLevel = Workspace.Homes["Home" .. e]:GetAttribute("Level")
	goIn(caio, e, "RaidPrompt")
	goIn(beto, e, "RaidPrompt")
	walk(caio, hallOf(e), { 0, -35.4 })
	press(caio, vaultPrompt(e, "StealPrompt"))
	local paid = #events
	for _, name in { "Carry", "Combat", "Invasion", "Home" } do
		if Registry[name].OnPlayerRemoving then Registry[name].OnPlayerRemoving(duda) end
	end
	r.fled = {}
	for k = paid + 1, #events do table.insert(r.fled, events[k].who .. " " .. events[k].kind .. " " .. events[k].amount) end
	r.stillIn = { inside(caio, e), inside(beto, e) } -- o save ainda está sendo gravado
	table.remove(people, table.find(people, duda))
	duda.Parent = nil
	Plots.Release(duda)
	duda.Character:Destroy()
	r.released = { caio.attrs.HomeIn == nil, beto.attrs.HomeIn == nil, isFront(at(caio, baseOf(e))), isFront(at(beto, baseOf(e))), Carry.IsCarrying(caio), builtOf(e) == nil }
	task.wait(0.5)
	r.carryAfter = Carry.IsCarrying(caio)
	Carry.Drop(caio, "left")
	local eva = fake("Eva", { House = 1, Pistons = { Ferro = 2, Aco = 0, Blindado = 0 } })
	local e2 = Plots.Assign(eva)
	task.wait(C.EnterEvery + 0.1)
	atDoor(beto, e2)
	r.newOwner = { e2 == e, Home.Enter(beto, e2), goIn(eva, e2, "EnterPrompt"), Workspace.Homes["Home" .. e2]:GetAttribute("Level") }

	-- 11) ninguém preso nem perdido
	local function goHome() if not inside(ana, a) then goIn(ana, a, "EnterPrompt") end return inside(ana, a) end
	task.wait(C.EnterEvery)
	r.home = { goHome() } -- teleporte para casa
	Plots.TeleportHome(ana)
	task.wait(0.4)
	r.home[2], r.home[3] = ana.attrs.HomeIn == nil, math.abs(at(ana, baseOf(a))[3] - 24) < 1
	r.reborn = { goHome() } -- resetou: o corpo novo nasce no terreno
	local old = ana.Character
	ana.Character = nil
	old:Destroy()
	task.wait(0.3)
	r.reborn[2] = ana.attrs.HomeIn == nil
	ana.Character = body("Ana")
	Plots.TeleportHome(ana)
	task.wait(0.4)
	r.reborn[3] = math.abs(at(ana, baseOf(a))[3] - 24) < 1
	r.fall = { goHome() } -- atravessou o piso
	pivot(ana, hallOf(a) * CFrame.new(0, -9, -20))
	r.fall[2] = waitFor(function() return ana.attrs.HomeIn == nil end, 1.5)
	r.fall[3] = isFront(at(ana, baseOf(a)))
	task.wait(C.Settle + 0.1)
	pivot(caio, hallOf(a) * CFrame.new(0, standing(caio), -20)) -- apareceu lá dentro sem passar pela porta
	r.intruder = waitFor(function() return isFront(at(caio, baseOf(a))) end, 1)
	task.wait(C.Settle + 0.1)
	pivot(ana, baseOf(a) * CFrame.new(0, Config.PlotLook.FloorTop + standing(ana), -8)) -- preso na casinha da rua
	r.stuck = waitFor(function() return isFront(at(ana, baseOf(a))) end, 1)
	-- saiu do jogo lá dentro: não sobra nada dele
	goHome()
	Home.OnPlayerRemoving(ana)
	r.forgot = Home.InsideOf(ana) == nil
"""

# com Config.Home.On = false: a casa de antes
OFF = r"""
	r.halls = { Workspace:FindFirstChild("Homes") == nil }
	local ana = fake("Ana", { House = 2, Vault = 500, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 } })
	local a = Plots.Assign(ana)
	local beto = fake("Beto", { Decoders = { Comum = 9, Raro = 9, Epico = 9 } })
	Plots.Assign(beto)
	local built = builtOf(a)
	local door, vault = built.Door, built.Vault
	local v = baseOf(a):PointToObjectSpace(vault.Position)
	r.old = { v.Y < 5, math.abs(v.Z + 14) < 0.1, vault.Transparency < 1 or built:FindFirstChild("Cofre") ~= nil, doorPrompt(a, "EnterPrompt") == nil, doorPrompt(a, "RaidPrompt") == nil,
		doorPrompt(a, "DecoderPrompt") ~= nil, vaultPrompt(a, "Prompt") ~= nil, PhysicsService:CollisionGroupsAreCollidable(Config.Plots.Groups.Owner .. a, door.CollisionGroup) }
	machines()
	Plots.Rebuild(ana)
	local m = baseOf(a):PointToObjectSpace(select(2, mintStage(a)):GetPivot().Position)
	r.mint = { m.Y < 5 and m.Z > 0, mintOf(a):GetAttribute("Scale"), #mintBodies(a) == #STAGES[1].Bodies, builtOf(a):FindFirstChild("Corner") == nil }
	built = builtOf(a)
	door, vault = built.Door, built.Vault
	atDoor(ana, a)
	r.enter = { Home.Enter(ana, a), Home.InsideOf(ana) == nil, #signals }
	pivot(ana, baseOf(a) * CFrame.new(0, standing(ana) + 0.35, -10))
	local wallet = ana.profile.Data.Wallet
	r.collect = { press(ana, vaultPrompt(a, "Prompt")), ana.profile.Data.Wallet - wallet }
	local shut = door.CFrame
	atDoor(beto, a)
	press(beto, doorPrompt(a, "DecoderPrompt"))
	r.opened = waitFor(function() return built:GetAttribute("DoorOpen") == true end, 12)
	task.wait(0.8)
	r.swung = { door.CanCollide, (door.CFrame.Position - shut.Position).Magnitude, built:GetAttribute("DoorFree") == nil, doorPrompt(a, "DecoderPrompt") ~= nil }
	pivot(beto, baseOf(a) * CFrame.new(0, standing(beto) + 0.35, -10))
	r.steal = { press(beto, vaultPrompt(a, "StealPrompt")), Carry.IsCarrying(beto) }
	r.closed = waitFor(function() return built:GetAttribute("DoorOpen") == false end, Inv.OpenFor + 3)
	task.wait(0.8)
	r.shut = { door.CanCollide, (door.CFrame.Position - shut.Position).Magnitude }
	local high = hallOf(a) * CFrame.new(0, 3, -20)
	pivot(ana, high)
	task.wait(0.4)
	r.sky = { Plots.IsInside(ana, Plots.Models()[a]), (rootOf(ana).Position - high.Position).Magnitude < 0.1 }
"""

TAIL = r"""
end)
if not ok then r.err = tostring(err) end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


HOOK = r"""
_G.Handlers = {}
_G.Hook = function(prompt, name, fn)
	local h = _G.Handlers[prompt] or {}
	_G.Handlers[prompt] = h
	h[name] = fn
	return prompt[name]:Connect(fn)
end
"""


def build_script(on=True):
    names = ", ".join(json.dumps(s) for s in systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared_sources(on)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        HOOK, game_check.default_data(), HEAD, BODY, ON if on else OFF, TAIL,
    ])


def check(result, on):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(a, b, eps=0.05):
        return isinstance(a, (int, float)) and abs(a - b) <= eps

    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i['name'] for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    if not on:
        row(get("halls") == [True], "desligada: nenhum salão no mapa")
        row(get("old") == [True] * 7 + [False], f"o cofre na casinha, os botões de antes e o dono atravessando a porta ({get('old')})")
        row(get("mint") == [True, 1, True, True], f"a máquina de dinheiro no quintal, do tamanho de sempre, sem o cantinho novo no lugar dela ({get('mint')})")
        row(get("enter") == [False, True, 0], f"ninguém é levado para lugar nenhum ({get('enter')})")
        c = get("collect") or [False, 0]
        row(c[0] and c[1] >= 500, f"recolhe como antes ({c})")
        w = get("swung") or [True, 0, False, False]
        row(get("opened") and w[0] is False and w[1] > 1 and w[2] and w[3], f"a invasão escancara a porta ({w})")
        row(get("steal") == [True, True] and get("closed"), f"rouba o cofre de antes ({get('steal')})")
        h = get("shut") or [False, 9]
        row(h[0] is True and h[1] < 0.05, f"e a porta fecha no lugar ({h})")
        row(get("sky") == [False, True], f"lá em cima não é base nem casa de ninguém ({get('sky')})")
    else:
        h = get("halls") or [0, 1]
        row(h[0] == h[1] == 7, f"um salão por base ({h})")
        row(get("wrong") == [] and 0 < (get("most") or 99) <= 45, f"só colisão invisível, parada e sem toque, até {get('most')} peças por salão {get('wrong')}")
        row(get("strangers") == [], f"nada do mapa nem do salão vizinho entra neles {(get('strangers') or [])[:5]}")
        row(get("unsafe") == [], "a polícia não procura ninguém ali (mesma regra da base)")
        d = get("door") or []
        row(d == [True, 0, True, True, True, True], f"a porta fechada e sólida, para o dono também, com o ENTRAR dele e o decodificador dos outros ({d})")
        v = get("vault") or [0] * 6
        row(v[:5] == [1, True, True, True, True] and 0 <= v[5] < 0.8, f"o cofre no palco do salão, invisível (o desenho é da tela), com os dois botões ({v})")
        row(get("others") == [False, False], f"cada um só vê o botão que é dele ({get('others')})")
        e = get("enterSignal") or []
        row(get("pressed") and e == [True, "enter", True, False, 1, True, 1.1, 1], f"ENTRAR: um sinal só, com tudo que a tela precisa ({e})")
        row(get("stillOut") and 1.05 <= (get("walk") or 0) <= 1.6, f"a primeira vez espera a porta abrir ({get('walk'):.2f} s)")
        i = get("inside") or [False, [9, 9, 9], 0, 0]
        row(i[0] and near(i[1][0], 0) and near(i[1][1], i[2], 0.1) and near(i[1][2], -5) and i[3] > 0.999, f"dentro, no tapete, com os pés no piso, olhando a sala ({i})")
        row(all(near(x[0], 0.05, 0.1) and len(x) == 1 for x in get("arrive") or [[9]]), f"quem chega junto cabe ({get('arrive')})")
        t = get("atVault") or [9, 0]
        row(get("farVault") is False and get("toVault") == "livre" and near(t[0], t[1], 0.05), f"da entrada não alcança o cofre; o caminho até ele é livre e sobe no palco ({get('toVault')}, {t})")
        c = get("collect") or [0, 0, 9]
        row(get("collectPress") and c[0] >= 500 and c[1] >= c[0] and c[2] < 2, f"recolhe lá dentro ({c})")
        row(get("opened"), "e a porta do cofre abre na tela de quem recolheu, só na dele")
        row(get("around") == ["livre"] * 5 and get("sideReach"), f"dá a volta no cofre e alcança do lado ({get('around')})")
        z = get("furniture") or []
        row(len(z) >= 4 and all(n == want for n, want in z) and z[-1][1] > 0, f"os corpos são os dos móveis de cada nível, e sem o cenário não há nenhum ({z})")
        z = get("sofa") or [False, 0, False]
        row(z[0] and near(z[1], -5) and z[2], f"o móvel novo que aparece em cima da pessoa a manda para a entrada ({z})")
        lv = get("levels") or []
        row([x[0] for x in lv] == [1, 2, 3, 4] and all(x[1] for x in lv), f"comprar a casa nova lá dentro não tira ninguém do lugar e troca o nível ({[x[:2] for x in lv]})")
        row(all(x[2] == ["livre"] * 9 for x in lv), f"nos quatro níveis se anda da porta ao cofre e à parede dos troféus ({[x[2] for x in lv]})")
        row(all(x[3] for x in lv), "e os botões voltam nas peças novas")
        m = get("mint") or []
        row(len(m) == 15 and all(x[0] and x[2] for x in m) and all(get("mintAt") or [False]), f"a máquina de dinheiro no lugar dela do salão, no tamanho de lá, com o corpo sólido, nos 15 visuais ({[i + 1 for i, x in enumerate(m) if not (x[0] and x[2])] or 'todos'})")
        row(all(x[1] for x in m), f"quem está no lugar dela quando ela troca vai para a frente dela ({[i + 1 for i, x in enumerate(m) if not x[1]] or 'todos'})")
        row(all(x[3] == x[4] == "livre" for x in m), f"dá para andar na frente e sair de trás dela ({[(i + 1, x[3], x[4]) for i, x in enumerate(m) if x[3] != 'livre' or x[4] != 'livre'] or 'livre'})")
        row(get("mintOne") == [1, 0.76, 10, True], f"uma por base, e nenhuma no quintal ({get('mintOne')})")
        o = get("out") or []
        row(len(o) == 4 and all(x[0] == "livre" and x[1] == 1 and 0.5 <= x[2] <= 1.0 for x in o), f"andar para o vão da porta sai, uma vez só ({[x[:3] for x in o]})")
        row(all(x[3] and x[4] > 0.999 and x[6] for x in o), f"na frente da porta, olhando a rua ({[x[3:5] for x in o]})")
        row(all(len(s) == 1 and -0.1 <= s[0] <= 0.5 for x in o for s in x[5]), f"com o chão embaixo e nada no corpo, no barraco e no prédio ({[x[5] for x in o]})")
        row(0.5 <= (get("again") or 0) <= 1.0, f"a segunda entrada é rápida ({get('again'):.2f} s)")
        row(get("leavePrompt") == [True, True], f"o SAIR também sai ({get('leavePrompt')})")
        c = get("cheat") or [9, 9, False, False]
        row(c == [0, 0, True, True], f"pedido de longe ou de quem não pode não faz nada ({c})")
        row(get("plug") and get("alarm") is True and get("vaultLocked") is True, f"o decodificador toca o alarme e tranca o cofre ({get('alarm')}, {get('vaultLocked')})")
        f = get("free") or [False, 9, False, False, False, True, 0]
        row(get("opened") and f[0] is True and f[1] < 0.01 and f[2] and f[3] and f[4] and f[5] is False and f[6] == 1, f"destrancada: a porta segue fechada e sólida, e o INVADIR entra no lugar do decodificador ({f})")
        s = get("raidSignal") or []
        row(s == [True, "enter", True, True], f"o sinal diz que é invasor ({s})")
        q = get("raiders") or [False, False, 0]
        row(q[0] and q[1] and q[2] > 2, f"dois entram juntos, um do lado do outro ({q})")
        row(get("raidWay") == "livre" and get("letGo") == [True, False], f"soltar antes não rouba ({get('letGo')})")
        s = get("steal") or [False, False, 0, 0]
        row(s[0] and s[1] and 395 <= (s[2] or 0) <= 460 and 550 <= s[3] <= 700, f"segurar rouba 40% do cofre ({s})")
        row(get("wayOut") == "livre" and get("carryOut") == [True, True], f"sai pela porta com o malote nas costas ({get('carryOut')})")
        x = get("delivered") or [False, 0]
        row(x[0] and s[2] is not None and near(x[1], int(s[2] or 0), 1), f"e entrega no terreno dele, sem precisar entrar em casa ({x})")
        g = get("bagIn") or [99] * 3
        row(get("caioStays") and near(g[1], get("bagWant") or 0, 0.02), f"desmaiou lá dentro: o malote cai no piso do salão ({g}, centro esperado {get('bagWant')})")
        z = get("after") or []
        row(get("closed") and z == [True, True, True, True, 1, True, False], f"a porta fechou: quem ficou vai para a frente dela, e a base fica protegida ({z})")
        g = get("bagOut") or [99] * 3
        row(abs(g[0]) < 3 and 0.3 < g[1] < 2 and 0 < g[2] < 6, f"o malote de loja que ficou no salão vai junto ({g})")
        for x in get("towers") or [[0]]:
            x = x + [None] * (17 - len(x))
            where = f"prédio, nível {x[0]}"
            feet = lambda v: bool(v) and v[0] is True and len(v) == 2 and -0.1 <= v[1] <= 0.5  # noqa: E731
            row(x[1] and x[2] == "livre" and str(x[3]).startswith("Door"), f"{where}: do portão à portaria se anda livre, e a porta fechada segura ({x[1:4]})")
            row(x[4] and x[5] == "livre" and feet(x[6]), f"{where}: o dono entra e sai para a frente da porta ({x[4:7]})")
            row(x[7] == [True, True], f"{where}: preso dentro da portaria ou do prédio, vai para a frente ({x[7]})")
            row(x[8] == "livre" and x[9] and x[10] and x[11] == "livre" and x[12], f"{where}: o invasor chega, solta o pistão, entra e rouba o cofre ({x[8:13]})")
            row(x[13] == "livre" and feet(x[14]) and x[15] == "livre" and x[16] is True, f"{where}: sai com o malote até o portão e entrega em casa ({x[13:17]})")
        row([t[0] for t in get("towers") or []] == [4, 7, 11, 15, 19, 23, 27, 30], "o prédio foi conferido em cada minério, e no 30")
        row(get("noLocks") == [True, True, True], f"casa sem pistão: fechada, mas entra quem quiser ({get('noLocks')})")
        row(get("caioIn") and get("anaIn") and get("caioWay") == "livre" and get("pending") == [True, False], f"segurar tranca o cofre, soltar destranca ({get('caioIn')}, {get('anaIn')}, {get('caioWay')}, {get('pending')})")
        y = get("fell") or [False, None]
        row(y[0] and y[1] and 0.7 < y[1][1] < 1.8 and get("ownerIn"), f"o ladrão desmaia com o malote no palco e o dono entra ({y})")
        k = get("recovered") or [False, 0, False]
        row(k[0] and 199 <= k[1] <= 260 and k[2], f"o dono pega e o dinheiro volta para o cofre ({k})")
        k = get("lostBag") or [False, False, 0]
        row(k[0] and k[1] and 199 <= k[2] <= 260, f"se ninguém pega, volta sozinho ({k})")
        row(get("dudaLevel") == 3 and get("stillIn") == [True, True], f"outra base, nível 3 ({get('dudaLevel')})")
        row(any(x.startswith("Beto OwnerFled") for x in get("fled") or []), f"o dono foge do jogo: quem está no salão recebe a parte ({get('fled')})")
        row(get("released") == [True, True, True, True, True, True] and get("carryAfter"), f"e todos vão para a rua, com o malote de quem já tinha ({get('released')})")
        row(get("newOwner") == [True, False, True, 1], f"dono novo no mesmo terreno: trancada para os outros, do nível dele ({get('newOwner')})")
        row(get("home") == [True, True, True], f"teleporte para casa ({get('home')})")
        row(get("reborn") == [True, True, True], f"renasceu ({get('reborn')})")
        row(get("fall") == [True, True, True], f"atravessou o piso: frente da porta ({get('fall')})")
        row(get("intruder") and get("stuck") and get("forgot"), f"quem aparece lá sem entrar, ou preso na casinha, vai para a rua ({get('intruder')}, {get('stuck')}, {get('forgot')})")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Home|Plots|Invasion|Carry|Economy|Combat|PlotBuilder)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad


def main():
    on = "--antes" not in sys.argv
    script = build_script(on)
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da casa por dentro" if on else "da casa de antes", script, "290s")
    if result is None:
        return 1
    lines, bad = check(result, on)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
