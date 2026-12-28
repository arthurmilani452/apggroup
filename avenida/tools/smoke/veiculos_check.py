#!/usr/bin/env python3
"""
Confere os VEÍCULOS DA CORRIDA (Config.Rides) num servidor do Roblox de verdade (Open Cloud), com o código de avenida/src.

    python3 avenida/tools/smoke/veiculos_check.py                 # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/veiculos_check.py --dump ui.json  # também grava a árvore das telas (a foto de estudo é desenhada dela)
    python3 avenida/tools/smoke/veiculos_check.py --script        # só escreve o script
    python3 avenida/tools/smoke/veiculos_check.py --juntas Motor6D  # quem anda tem as juntas antigas (sem isto: AnimationConstraint, as que o Roblox usa hoje)

O servidor é o Game/Rides de verdade, ligado no Race, no Escape, no Carry e no Economy, com os corredores e o relógio de mentira do corrida_check; as telas são
as do corrida_tela_check (um celular e um computador), com o RideFX, o RideScene, o RidePanel e o EscapeBar de verdade. De ponta a ponta: a corrida dá as taças,
o pódio acaba, a caixa cai do céu, a pessoa sobe, anda, pula, vira, desce, sobe de novo, pega o malote, leva um golpe, troca na garagem e entra na corrida seguinte.
O corpo anda por uma conta daqui (a física não roda nesta sessão). Os modelos do Blender ainda não têm ID: aqui aparecem as versões em blocos, com as mesmas juntas.
Não exercitado: o dedo num botão, o som e o desenho na tela de um aparelho de verdade.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import corrida_check  # noqa: E402
import corrida_tela_check as tela  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

KIND = sys.argv[sys.argv.index("--juntas") + 1] if "--juntas" in sys.argv else "AnimationConstraint"
MINE = ("RideFX", "RideScene", "RidePanel")  # (o SoundFX, dono do silêncio dos passos, vem junto com o RideFX)
OURS = ("[Rides]", "[RideFX]", "[RideScene]", "[EscapeBar]", "[Race]", "[Escape]", "RidePic", "RidePanel", "RideMoves", "RideModel")


def client_source(name):
    text = tela.client_source(name)
    if name in MINE:
        for ask in ("WaitForChild", "FindFirstChild"):
            text = text.replace(f'ReplicatedStorage:{ask}("Remotes")', "(_G.Tela.Remotes :: any)")
        assert "(_G.Tela.Remotes :: any)" in text, name
    return text


def build_script():
    sources = dict(corrida_check.game_sources())
    wanted = dict(game_check.modules(game_check.GAME))
    for name in ("Models", "Swaps", "Rides"):
        sources[name] = wanted[name]
    names = screens_check.with_needs(("RaceScreen", "RaceFX", "RaceScene", "WeaponBar", "AttackInput", "EscapeBar", "RidePic", *MINE))
    server = corrida_check.SERVER
    assert server.count(tela.MARK) == 1, "o corrida_check.py mudou de lugar o começo da parte 1"
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(sorted(sources.items())),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        "local TREE = " + game_check.lua_inst(tela.sign_tree()),
        "local TEMPLATES = " + tela.templates(),
        game_check.default_data(),
        museum_check.HEAD.replace(', Workspace:FindFirstChild("BigHeists")', ""), museum_check.build_node_source(), tela.DUMP,
        "local SCENES, REAL_MODELS, REAL = true, false, {}", f'local KIND = "{KIND}"',
        server[:server.index(tela.MARK)] + tela.RIG + RIDES, "return answer_(out)",
    ])


RIDES = r"""
	---------------------------------------------------------------------
	-- os veículos: o servidor de verdade e as quatro telas deles, por cima das da corrida
	---------------------------------------------------------------------
	local X, S, L = Config.FX.Rides, Config.FX.Rides.Scene, Config.Rides
	local RideModel, RideRules = require(Shared.RideModel), require(Shared.RideRules)
	local RideShapes = table.clone(require(Shared.RideShapes))
	for id, shape in require(Shared.RideShapesB) do RideShapes[id] = shape end
	local Rides = require(GameFolder.Rides)
	Registry.Rides, Registry.Remotes.Rides = Rides, {}
	Rides.Init()
	local told = {} -- os avisos dos veículos, na ordem
	local Event, before = Registry.Remotes.Event, Registry.Remotes.Event.FireClient
	local function deliver(c, kind, data) eyes(c, function() c.heard:Fire(kind, table.clone(data)) end) end
	Event.FireClient = function(self, who, kind, data)
		if string.sub(kind, 1, 4) ~= "Ride" then return before(self, who, kind, data) end
		table.insert(told, { who = who, kind = kind, data = data })
		if who.screen then deliver(who.screen, kind, data) end
	end
	Event.FireAllClients = function(_, kind, data)
		table.insert(told, { kind = kind, data = data })
		for _, c in screens do deliver(c, kind, data) end
	end
	local function toldOf(p, kind) local list = {} for _, e in told do if e.kind == kind and e.data.UserId == p.UserId then table.insert(list, e.data) end end return list end
	local function snap(p) return { Rides = Rides.State(p), Escape = { Smoke = 0, Banana = 0, Skate = Escape.Owned(p).Skate == true } } end
	Economy.Push = function(p)
		local c = p.screen
		if c and c.EscapeBar then eyes(c, function() c.state:Fire(snap(p)) c.EscapeBar.Update(snap(p)) end) end
	end

	-- os dois tipos de junta que o Roblox entrega (a antiga, Motor6D, e a nova, AnimationConstraint): um em cada pessoa, seja qual for o deste servidor
	local function joints(body, kind)
		for _, d in body:GetDescendants() do
			local at = d.Parent
			if kind == "AnimationConstraint" and d:IsA("Motor6D") then
				local a, b, c = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("AnimationConstraint")
				a.CFrame, a.Parent = d.C0, d.Part0
				b.CFrame, b.Parent = d.C1, d.Part1
				c.Name, c.Attachment0, c.Attachment1, c.Parent = d.Name, a, b, at
				d:Destroy()
			elseif kind == "Motor6D" and d:IsA("AnimationConstraint") then
				local j = Instance.new("Motor6D")
				j.Name, j.Part0, j.Part1, j.C0, j.C1 = d.Name, d.Attachment0.Parent, d.Attachment1.Parent, d.Attachment0.CFrame, d.Attachment1.CFrame
				d:Destroy()
				j.Parent = at
			end
		end
	end
	local function kindOf(body) local n = {} for _, d in body:GetDescendants() do if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then n[d.ClassName] = (n[d.ClassName] or 0) + 1 end end return n end

	local function dress(c)
		local p, M = c.p, c.M
		local remotes = c.tela.Remotes
		c.state = signal()
		remotes.FindFirstChild = remotes.WaitForChild
		remotes.State = { OnClientEvent = c.state }
		remotes.Rides = { IsA = function() return true end, InvokeServer = function(_, action, id) table.insert(c.asked, action .. (id or "")) return Rides.Request(p, action, id) end }
		c.tela.Escape = { InvokeServer = function(_, action) return Escape.Use(p, action) end }
		_G.Tela = c.tela
		local lane = Instance.new("Frame")
		lane.Name, lane.Size, lane.BackgroundTransparency, lane.Parent = "Avisos", UDim2.fromOffset(520, 10), 1, c.hud
		c.RideFX, c.RideScene, c.RidePanel, c.EscapeBar, c.Anim = require(M.RideFX), require(M.RideScene), require(M.RidePanel), require(M.EscapeBar), require(M.BodyAnim)
		c.RideFX.Start()
		c.RideScene.Start({ Host = lane, Order = function() return 1 end })
		c.RidePanel.Start(snap(p))
		c.EscapeBar.Start(c.hud)
		c.EscapeBar.Update(snap(p))
		local racing = c.Scene.On -- a vigia da tela da corrida: a cena da caixa também pega a câmera emprestada
		c.Scene.On = function() return racing() or c.RideScene.Playing() > 0 end
	end
	local function feetOf(body) return body.Humanoid.HipHeight + body.HumanoidRootPart.Size.Y / 2 end
	local function stand(p, x, z, yaw) -- de pé no chão do ensaio
		local body = p.Character
		body.HumanoidRootPart.CFrame = CFrame.new(x, TOP + feetOf(body), z) * CFrame.Angles(0, yaw or math.pi / 2, 0)
	end

	-- onde está uma peça do corpo com a pose deste quadro (pela corrente de juntas), e um ponto do veículo com o giro dele
	local function limb(body, name)
		local part, cf, root = body[name], CFrame.identity, body.HumanoidRootPart
		while part ~= root do
			for _, d in body:GetDescendants() do
				if d:IsA("Motor6D") and d.Part1 == part then
					cf, part = d.C0 * d.Transform * d.C1:Inverse() * cf, d.Part0
					break
				elseif d:IsA("AnimationConstraint") and d.Attachment1 and d.Attachment1.Parent == part then -- os bonecos novos: o encaixe são os dois Attachment
					cf, part = d.Attachment0.CFrame * d.Transform * d.Attachment1.CFrame:Inverse() * cf, d.Attachment0.Parent
					break
				end
			end
		end
		return root.CFrame * cf
	end
	local function welds(body)
		local list = {}
		local ride = body:FindFirstChild(RideModel.NAME)
		for _, d in if ride then ride:GetDescendants() else {} do if d:IsA("Weld") then list[RideModel.Label(d.Part1)] = d end end
		return list
	end
	local function spot(body, id, name, bases) -- o ponto do desenho, levado pela junta dele
		local point = RideShapes[id].Points[name]
		local k = RideRules.Scale(feetOf(body))
		local rest = CFrame.new(0, -feetOf(body), 0) * CFrame.new(point.At[1] * k, point.At[2] * k, point.At[3] * k)
		local list = welds(body)
		local on = if point.On and list[point.On] then point.On else nil
		if not on then -- sem junta (ou uma junta que a versão em blocos não tem): vai com o corpo dele
			local joint = {}
			for _, j in RideShapes[id].Joints do joint[j.Label] = true end
			for label in list do if not joint[label] then on = label break end end
		end
		return (body.HumanoidRootPart.CFrame * (list[on].C0 * bases[on]:Inverse()) * rest).Position
	end
	local function basesOf(body) local list = {} for label, w in welds(body) do list[label] = w.C0 end return list end
	local function reach(body, id, bases) -- quanto falta para cada pé (a sola) e cada mão chegarem ao ponto do desenho (um pé no chão está longe de propósito)
		local out_ = {}
		for name, part in { PeD = "RightFoot", PeE = "LeftFoot", MaoD = "RightHand", MaoE = "LeftHand" } do
			if RideShapes[id].Points[name] then
				local cf, want = limb(body, part), spot(body, id, name, bases)
				local at_ = if string.sub(name, 1, 2) == "Pe" then cf * Vector3.new(0, -body[part].Size.Y / 2, 0) else cf.Position
				out_[name] = (at_ - want).Magnitude
			end
		end
		return out_
	end

	-- quanto o corpo de verdade (junta por junta, a antiga ou a nova) está longe de onde a conta do jogo mandou pôr a sola e a palma, e quanto faltou na conta
	local RideMoves = require(Shared.RideMoves)
	local solve, solved = RideMoves.Solve, nil
	RideMoves.Solve = function(rig, rider) solved = solve(rig, rider) return solved end
	local function truth(body)
		local root, far = body.HumanoidRootPart.CFrame, 0
		for _, side in { "Right", "Left" } do
			local foot = body[side .. "Foot"]
			far = math.max(far, (limb(body, foot.Name) * Vector3.new(0, -foot.Size.Y / 2, 0) - (root * solved.Feet[side]).Position).Magnitude)
			if solved.Hands[side] then far = math.max(far, (limb(body, side .. "Hand").Position - root * solved.Hands[side]).Magnitude) end
		end
		return far, math.max(solved.Miss, solved.HandMiss)
	end

	-- o tempo de verdade: cada pessoa anda o que `drive` manda, e cada tela tem os quadros dela
	local spent, beats, worstBeat = 0, 0, 0
	local function go(seconds, watch)
		local from = os.clock()
		local last = from
		while true do
			local now = os.clock()
			local dt = now - last
			last = now
			for _, p in people do
				local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart")
				if root and (p.drive or p.height) then
					local cf = root.CFrame * CFrame.Angles(0, (p.steer or 0) * dt, 0)
					local flat = cf.LookVector * (p.drive or 0)
					root.CFrame = CFrame.new(cf.Position.X + flat.X * dt, TOP + feetOf(p.Character) + (p.height or 0), cf.Position.Z + flat.Z * dt) * cf.Rotation
					root.AssemblyLinearVelocity = flat + Vector3.new(0, p.rise or 0, 0)
				end
			end
			for _, c in screens do
				tick(c)
				local t0 = os.clock()
				eyes(c, function()
					c.tela.RunService.PreRender:Fire(dt)
					c.tela.RunService.PreSimulation:Fire(dt)
				end)
				local cost = os.clock() - t0
				spent, beats, worstBeat = spent + cost, beats + 1, math.max(worstBeat, cost)
			end
			if watch then watch(now - from) end
			if now - from >= seconds then break end
			task.wait()
		end
	end
	local function crates(c) local n = 0 for _, d in c.fx:GetDescendants() do if d.Name == "CaixaVeiculo" then n += 1 end end return n end
	local function look_(c) -- o que a cena prende e devolve
		local cinema = c.gui:FindFirstChild("AvenidaCinema")
		return { Type = c.cam[1].Name, Lens = c.cam[2], Keys = c.keys.On, Touch = c.tela.GuiService.TouchControlsEnabled, Prompts = c.tela.ProximityPromptService.Enabled, Cinema = cinema ~= nil, Crates = crates(c), Playing = c.RideScene.Playing() }
	end
	local function free(c) local v = look_(c) return v.Type == "Custom" and v.Keys and v.Touch and v.Prompts and v.Crates == 0 and v.Playing == 0, v end
	local function fits(c, inside) -- os textos que não couberam
		local bad = {}
		for _, d in inside:GetDescendants() do
			if d:IsA("TextLabel") and d.Visible and d.Text ~= "" and not d.TextFits then table.insert(bad, d.Name .. ": " .. d.Text) end
		end
		return bad
	end
	local function toasts(c) local list = {} for _, d in c.hud.Avisos:GetChildren() do if d.Name == "RideCall" then table.insert(list, { d.Title.Text, d.Left.Text }) end end return list end

	local function run_()
		Race.Step(clock)
		local start = nextStart()
		local bia, zeca = person("Bia_Relampago", 10), person("Zeca_Pipoca", 10)
		for _, p in { bia, zeca } do p.profile.CanSave, p.CharacterRemoving = true, signal() end
		joints(bia.Character, KIND) joints(zeca.Character, if KIND == "Motor6D" then "AnimationConstraint" else "Motor6D")
		r.kinds = { kindOf(bia.Character), kindOf(zeca.Character) }
		local phone, pc = screen(bia, { w = 812, h = 375, touch = true }), screen(zeca, { w = 1280, h = 720 })
		dress(phone) dress(pc)
		r.start = { bia.profile.Data.Rides.Cups, phone.hud.EscapeBar.Skate.Visible, Rides.Takes(bia), Escape.Use(bia, "Skate") }

		-- 1) a corrida: a Bia chega primeiro (3 taças: abre a bicicleta e o patinete de uma vez), o Zeca em segundo (2: a bicicleta)
		run(start - 30)
		for _, p in { bia, zeca } do Race.Join(p) end
		run(start + 4)
		for _, p in { bia, zeca } do p.legs, p.stop = 1, C.To - 9 end
		zeca.legs = 0.9
		local to = clock + 90
		while clock < to and #toldOf(zeca, "RideOpen") == 0 do run(clock + 0.1) end
		local pay = got(bia, "RaceFinish")[1]
		r.cups = { bia.profile.Data.Rides.Cups, zeca.profile.Data.Rides.Cups, pay and pay.Cups and pay.Cups.Got, pay and pay.Cups and pay.Cups.Id, #toldOf(bia, "RideOpen"), #toldOf(zeca, "RideOpen"), #got(bia, "RaceFinish") }
		local data = toldOf(bia, "RideOpen")[1]
		r.open = data and { data.Id, data.Also and data.Also[1], data.Watch, data.Next, data.Left } or "nada"
		if not data then return end

		-- 2) a caixa cai do céu, nas duas telas; na metade o servidor a põe em cima; e tudo volta
		local seen = { both = 0 }
		r.first = look_(phone)
		go(L.Scene.Time + 0.6, function(t)
			local v = look_(phone)
			if v.Type == "Scriptable" then
				seen.from, seen.till = seen.from or t, t
			end
			seen.both = math.max(seen.both, crates(phone) + crates(pc))
			local cinema = phone.gui:FindFirstChild("AvenidaCinema")
			local plate = cinema and cinema:FindFirstChild("Veiculo")
			if plate and plate.Visible and not seen.sign then
				seen.sign = { plate.Who.Text, fits(phone, plate), t }
			end
			local also = cinema and cinema:FindFirstChild("Also") -- o que abriu junto
			if also and also.Visible and not seen.also then
				seen.also = { also.Title.Text, fits(phone, also), t, also.Pic.AbsoluteSize.Y }
			end
			if bia.Character:GetAttribute("Ride") and not seen.mount then seen.mount = t end
			if v.Crates == 0 and seen.both > 0 and not seen.gone then seen.gone = t end
		end)
		r.scene = seen
		r.after = { free(phone) }
		r.afterPc = { free(pc) }
		r.mount = { bia.Character:GetAttribute("Ride"), bia.Character:GetAttribute("Skate"), zeca.Character:GetAttribute("Ride"), walk(bia), Economy.BaseSpeed and Economy.BaseSpeed(bia) or false, #toldOf(bia, "RideOn"), #toldOf(zeca, "RideOn") }

		-- 3) andando: o corpo e o veículo se mexem juntos, os pés e as mãos no lugar, sem erro, dos dois lados da tela
		local ride = bia.Character:FindFirstChild(RideModel.NAME)
		local parts, heavy = 0, 0
		for _, d in ride:GetDescendants() do if d:IsA("BasePart") then parts += 1 heavy += if d.Massless and not d.CanCollide and not d.CanQuery and not d.CanTouch and not d.Anchored then 0 else 1 end end
		r.body = { parts, heavy, ride:GetAttribute("Whole") == #ride:GetDescendants() }
		r.rides = {}
		Escape.Use(zeca, "Skate") -- o outro desce: a conta guardada tem de ser a dela
		Escape.Use(bia, "Skate") -- e ela também: cada um dos seis é montado agora, e as soldas dele são guardadas antes de se mexerem
		go(0.6)
		for _, id in L.Order do -- os seis, um depois do outro, como quem abriu tudo
			bia.profile.Data.Rides.Cups = 40
			local ok, why = Rides.Use(bia, id)
			local base = {}
			for label, w in welds(bia.Character) do base[label] = w.C0 end
			stand(bia, 900, 0)
			bia.drive = 0
			go(1.1)
			local worst, spun, jet = { 0, 0 }, {}, 0
			local function judge_()
				local far, miss = truth(bia.Character)
				worst = { math.max(worst[1], far), math.max(worst[2], miss) }
				for _, d in bia.Character:GetDescendants() do if d:IsA("ParticleEmitter") then jet = math.max(jet, d.Rate) end end
				for label, w in welds(bia.Character) do if (w.C0.Position - base[label].Position).Magnitude > 0.02 or math.abs(w.C0.LookVector:Dot(base[label].LookVector)) < 0.999 then spun[label] = true end end
			end
			bia.drive, bia.steer = walk(bia), 0
			go(1.1, judge_)
			bia.steer = 1.3
			go(0.7, judge_)
			bia.steer = 0
			local air = 0
			local function hop(t) -- o pulo do Roblox: 50 studs/s para cima
				bia.height, bia.rise = math.max(0, 50 * t - 98.1 * t * t), if 50 * t - 98.1 * t * t > 0 then 50 - 196.2 * t else 0
				air = math.max(air, bia.height)
			end
			go(0.6, function(t) hop(t) judge_() end)
			bia.height, bia.rise = 0, 0
			go(0.4, judge_)
			bia.drive = 0
			go(0.9, judge_)
			local joints = 0
			for _ in spun do joints += 1 end
			local idle = math.huge -- parado, com uma conta que não é a do jogo: o ponto do desenho, levado pela solda dele
			for _, d in reach(bia.Character, id, base) do idle = math.min(idle, d) end
			r.rides[id] = { ok, why or "", bia.Character:GetAttribute("Ride"), walk(bia), worst, joints, air, idle, jet }
		end

		-- os passos do Roblox (aqui, um som com o nome do dele): mudos em cima do veículo. Ela desce dele já correndo na própria esteira: continuam mudos, e
		-- só voltam quando a esteira também solta. As duas telas olham o mesmo som, e no jogo cada uma tem o seu: só a dela mexe
		local steps, Steps = Instance.new("Sound"), require(phone.M.SoundFX)
		require(pc.M.SoundFX).Hush = function() end
		steps.Name, steps.Volume, steps.Parent = "Running", 0.65, bia.Character.HumanoidRootPart
		go(0.2)
		r.steps = { steps.Volume }
		Steps.Hush(steps, "esteira", true)

		-- 4) a tecla: desce (ele dobra e some) e sobe de novo
		told = {}
		local barOn = phone.hud.EscapeBar.Skate
		r.bar = { barOn.Visible, barOn.On.Visible, barOn.Icon.Visible, barOn:FindFirstChild("Pic") ~= nil and barOn.Pic.Visible }
		local fast = walk(bia)
		r.off = { Escape.Use(bia, "Skate") }
		local folding = 0
		for _, d in phone.fx:GetDescendants() do if d:IsA("Model") and d.Parent == phone.fx then folding += 1 end end
		go(0.9)
		local left = 0
		for _, d in phone.fx:GetChildren() do if d:IsA("Model") then left += 1 end end
		r.off[3], r.off[4], r.off[5], r.off[6], r.off[7], r.off[8] = bia.Character:FindFirstChild(RideModel.NAME) == nil, bia.Character:GetAttribute("Ride") == nil, bia.Character:GetAttribute("Skate") == nil, fast - walk(bia), folding, left
		r.off[9] = toldOf(bia, "RideOff")[1] and toldOf(bia, "RideOff")[1].Why
		r.steps[2] = steps.Volume
		Steps.Hush(steps, "esteira", false)
		r.steps[3] = steps.Volume
		r.on = { Escape.Use(bia, "Skate") }
		go(0.3)
		r.on[3], r.on[4] = bia.Character:GetAttribute("Ride"), #toldOf(bia, "RideOn")
		r.steps[4] = steps.Volume

		-- 5) pegou o malote: ele some sozinho, o botão apaga e a tecla explica
		Carry.Give(bia, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" })
		go(0.5)
		r.steps[5] = steps.Volume
		r.bag = { bia.Character:GetAttribute("Ride") == nil, toldOf(bia, "RideOff")[2] and toldOf(bia, "RideOff")[2].Why, { Escape.Use(bia, "Skate") } }
		Carry.OnPlayerRemoving(bia)
		bia.Character:SetAttribute("Carrying", 0)
		go(0.2)
		r.bag[4] = { Escape.Use(bia, "Skate") }

		-- 6) levou um golpe: os dois voam, e por um instante não dá para subir
		go(0.3)
		Escape.OnHit(bia)
		r.hit = { bia.Character:GetAttribute("Ride") == nil, #toldOf(bia, "RideFall"), { Escape.Use(bia, "Skate") }, said(bia, "RIDE_FELL") }
		go(L.FallTime + 0.2)
		r.hit[5] = { Escape.Use(bia, "Skate") }
		go(0.3)

		-- 7) a garagem, no celular e no computador: abre, os textos cabem, o toque troca e a janela sai da frente
		r.garage = {}
		zeca.profile.Data.Rides.Cups = 5
		for name, c in { cel = phone, pc = pc } do
			_G.Tela = c.tela
			Economy.Push(c.p)
			eyes(c, function() c.RidePanel.Open() end)
			go(0.7)
			local win = nil
			for _, d in c.gui:GetDescendants() do if d.Name == "RidePanel" then win = d break end end
			local v = { win ~= nil, win and fits(c, win) or {}, 0, {} }
			if win then
				for _, d in win:GetDescendants() do
					if d:IsA("TextButton") and press[d] then
						v[3] += 1
						if d.Name ~= "CloseButton" and d.AbsoluteSize.Y > 0 and math.min(d.AbsoluteSize.X, d.AbsoluteSize.Y) < 40 then table.insert(v[4], d.Name) end
					end
				end
				shot(name .. "_garagem", c)
				local card = win:FindFirstChild("Bicicleta", true)
				v[5] = card ~= nil and press[card] ~= nil
				if v[5] then task.spawn(function() _G.Tela = c.tela press[card]() end) end
				go(1.1)
				v[6], v[7], v[8] = c.RidePanel.IsOpen(), c.p.Character:GetAttribute("Ride"), c.p.profile.Data.Rides.Using
			end
			r.garage[name] = v
		end

		-- 8) a corrida seguinte: a linha tira do veículo, e ele não some do save
		start = nextStart()
		bia.drive, zeca.drive, bia.height, zeca.height = nil, nil, nil, nil
		run(start - 20)
		r.next = { bia.Character:GetAttribute("Ride") }
		Race.Join(bia)
		run(start + 0.3)
		r.next[2], r.next[3], r.next[4], r.next[5] = bia.Character:GetAttribute("Ride") == nil, bia:GetAttribute("Racing"), { Escape.Use(bia, "Skate") }, bia.profile.Data.Rides.Using
		bia.profile.Data.Rides = { Cups = 3, Using = "Patinete", Seen = { Bicicleta = true, Patinete = true } }

		-- 9) e ela chega: 3 + 3 taças ainda não abrem o rolimã, então é só o recado, sem caixa nem câmera; com "menos movimento", quem abre também não tem cena
		for _, d in phone.hud.Avisos:GetChildren() do if d.Name == "RideCall" then d:Destroy() end end
		bia.legs, bia.stop = 1, C.To - 9
		local calls = #toldOf(bia, "RideOpen")
		to = clock + 120
		while clock < to and #toldOf(bia, "RideOpen") == calls do run(clock + 0.1) end
		go(0.5)
		r.near = { toasts(phone), crates(phone), look_(phone).Type, bia.Character:GetAttribute("Ride") == nil }
		shot("cel_recado", phone)
		phone.tela.GuiService.ReducedMotionEnabled = true
		bia:SetAttribute("LessMotion", true)
		Rides.Won(bia, 2)
		Rides.Show(bia)
		go(L.Scene.Mount + 0.6)
		r.calm = { toasts(phone)[2], crates(phone), look_(phone).Type, bia.Character:GetAttribute("Ride"), bia.profile.Data.Rides.Cups }
		go(0.3)

		-- 10) saiu do jogo em cima dele: nada fica para trás
		Rides.OnPlayerRemoving(bia)
		r.gone = { bia.Character:FindFirstChild(RideModel.NAME) == nil, Rides.On(bia) == nil }
		r.cost = { spent / math.max(1, beats) * 1000, worstBeat * 1000, beats }
	end
	run_()
	r.wrong, r.frames = wrong, frames
end, debug.traceback)
if not ok then r.serverErr = tostring(err) end
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok or got is None else f" (veio {json.dumps(got, ensure_ascii=False)[:900]})"))

    r = result["r"]
    if r.get("serverErr"):
        row(False, "a conferência não terminou: " + r["serverErr"])
        lines.append(json.dumps({k: v for k, v in r.items() if k != "serverErr"}, ensure_ascii=False)[:3000])
        return lines, bad
    row(r["start"][:3] == [0, False, False], "sem taça nenhuma: sem veículo, sem botão, e a tecla continua do skate", r["start"])
    row(r["cups"] == [3, 2, 3, "Bicicleta", 1, 1, 1], "a corrida paga: 3 taças para o primeiro, 2 para o segundo, no aviso da chegada e no save", r["cups"])
    row(r["open"] == ["Bicicleta", "Patinete", True, "Rolima", 4], "acabou o pódio: na primeira corrida da vida o veículo da cena é a bicicleta, com o que abriu junto, o próximo e quantas faltam", r["open"])
    s = r["scene"]
    row(s["both"] == 4 and s.get("from") is not None and s["till"] <= 3.05 and s.get("gone") and s["gone"] < 3.1, f"a caixa de cada um cai nas duas telas; a câmera fica fora {s.get('till', 0):.2f} s e a rua fica limpa em {s.get('gone', 0) or 0:.2f} s", s)
    row(bool(s.get("sign")) and s["sign"][0] == "BICICLETA DO PÃO" and not s["sign"][1], "o nome do veículo entra na tela quando a caixa abre, e cabe", s.get("sign"))
    a = s.get("also")
    row(bool(a) and a[0] == "E também: o patinete" and not a[1] and s["sign"][2] < a[2] < 2.2 and a[3] > 20, "e logo depois a plaquinha do que abriu junto, com o retrato, na faixa preta", a)
    row(s.get("mount") is not None and 1.4 < s["mount"] < 2.4, f"o servidor a põe em cima no meio da cena ({s.get('mount') or 0:.2f} s)", s.get("mount"))
    row(r["after"][0] and r["afterPc"][0], "a câmera, os controles e os botões voltam nas duas telas", [r["after"], r["afterPc"]])
    m = r["mount"]
    row(m[0] == "Bicicleta" and m[1] is True and m[2] == "Bicicleta" and m[5] == 1 and m[6] == 1, "cada um em cima da sua bicicleta", m)
    row(r["body"][0] >= 4 and r["body"][1] == 0 and r["body"][2], f"o veículo é soldado no boneco ({r['body'][0]} peças), sem peso, sem batida e sem toque", r["body"])
    for id_, v in r["rides"].items():
        w = v[4]
        row(v[0] is True and v[2] == id_ and v[5] >= 2 and w[0] < 0.05 and w[1] < 0.12 and v[7] < 0.35 and v[6] > 5,
            f"{id_}: anda a {v[3]:.1f}, vira, pula {v[6]:.1f} e freia; {v[5]} juntas dele se mexem; o corpo fica a {w[0]:.3f} de onde a conta manda, e o pé e a mão a {w[1]:.3f} do lugar", v)
    jets = {id_: round(v[8], 1) for id_, v in r["rides"].items()}
    row(jets["Carrinho"] > 40 and not any(v for id_, v in jets.items() if id_ != "Carrinho"), f"a fumaça sai do jato do carrinho ({jets['Carrinho']} por segundo) e de mais nenhum", jets)
    b = r["bar"]
    row(b == [True, True, False, True], "o botão do skate mostra o retrato do veículo, com a roda verde de quem está em cima", b)
    o = r["off"]
    row(o[0] is True and o[2] and o[3] and o[4] and 4 <= o[5] <= 8 and o[6] >= 1 and o[7] == 0 and o[8] == "key", f"a tecla desce: ele se dobra na rua e some, e a velocidade volta ({o[5]:.1f} a menos)", o)
    row(r["on"][0] is True and r["on"][2] == "Capivara" and r["on"][3] == 1, "e sobe de novo", r["on"])
    p = [round(v, 3) for v in r["steps"]]
    row(p == [0, 0, 0.65, 0, 0.65], "os passos: mudos em cima dele e na esteira em que ela desceu dele; saiu dela, voltam; subiu de novo, mudos; desceu, voltam", p)
    g = r["bag"]
    row(g[0] and g[1] == "bag" and g[2][0] is False and g[2][1] == "RIDE_BAG" and g[3][0] is True, "pegou o malote: ele some sozinho e a tecla explica; largou, volta", g)
    h = r["hit"]
    row(h[0] and h[1] == 1 and h[2] == [False, "RIDE_WAIT"] and h[3] == 1 and h[4][0] is True, "um golpe derruba, e só depois de um instante dá para subir", h)
    for name, v in r["garage"].items():
        row(v[0] and not v[1] and v[2] >= 8 and not v[3] and v[4] and v[5] is False and v[6] == "Bicicleta" and v[7] == "Bicicleta", f"a garagem ({name}): os textos cabem, {v[2]} botões do tamanho do dedo, o toque troca e a janela sai da frente", v)
    n = r["next"]
    row(n[0] == "Bicicleta" and n[1] and n[2] is True and n[3][0] is False and n[4] == "Bicicleta", "na linha de largada ele sai do veículo, a tecla não responde, e a escolha continua no save", n)
    c = r["near"]
    row(c[0] == [["+3 TAÇAS", "Falta 1 taça para o rolimã"]] and c[1] == 0 and c[2] == "Custom" and c[3], "ela ganha de novo e só chega mais perto: vê o recado, sem caixa nem câmera", c)
    c = r["calm"]
    row(c[0] == ["CARRINHO DE ROLIMÃ", "Faltam 4 taças para o hoverboard"] and c[1] == 0 and c[2] == "Custom" and c[3] == "Rolima" and c[4] == 8, "com menos movimento, o veículo novo chega sem caixa nem câmera, e ela já está em cima", c)
    row(all(r["gone"]), "saiu do jogo: nada fica para trás", r["gone"])
    row(r["cost"][0] < 1.5, f"o peso: {r['cost'][0]:.2f} ms por quadro e por tela (o pior, {r['cost'][1]:.1f})", r["cost"])
    row(not r["wrong"], f"a tela da corrida continua certa em {r['frames']} quadros", r["wrong"])
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("dos veículos", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("dos veículos", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    errors = [x for x in result["logs"] if x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)]
    lines.append(("ok    " if not errors else "FALHOU ") + f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas) " + "; ".join(x["text"][:300] for x in errors[:5]))
    bad += 1 if errors else 0
    print("\n".join(lines))
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result["shots"]}, f, ensure_ascii=False)
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
