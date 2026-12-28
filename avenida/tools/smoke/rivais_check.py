#!/usr/bin/env python3
"""
Confere os LADRÕES RIVAIS (Config.Rivals) num servidor do Roblox de verdade (Open Cloud, Luau Execution). Eles estão DESLIGADOS (Config.Rivals.On = false): a conferência
de sempre é que NADA nasce, com o servidor vazio e a pessoa pronta: nem corpo, nem casa, nem aviso, e os sete terrenos são das pessoas.

    python3 avenida/tools/smoke/rivais_check.py                  # desligados: nada nasce
    python3 avenida/tools/smoke/rivais_check.py --ligados        # liga só no teste e roda as três partes de antes ao mesmo tempo (para o dia em que voltarem)
    python3 avenida/tools/smoke/rivais_check.py --parte=roubo    # só uma: desligados, roubo (as trilhas, a chegada e a loja), casa (a tentativa na casa de alguém) ou gente (a mudança e os corpos)
    python3 avenida/tools/smoke/rivais_check.py --parte=roubo --script   # só escreve o script

Com eles ligados: as trilhas no mapa com a colisão de verdade, as casas vagas, a chegada pelo bueiro e a casa que cai do céu, o roubo da loja, a queda e o saco no
chão, a tentativa numa casa (o cachorro, o segurança, o roubo e a volta com o bônus) e a volta para o bueiro quando chega gente.
Os sistemas são os do jogo (Shops, ShopDoors, Economy, Plots, Home, Invasion, Carry, Combat, Guards, HomeGuards, PedestrianBodies e Rivals), no mapa publicado com as
trilhas do gerador de agora (as do lugar montado). Os jogadores são tabelas e o Data é um gravador: nenhum DataStore é tocado. Só para o teste, eles descansam pouco. Nas
partes roubo e casa a tela de uma pessoa anda junto: o módulo de verdade (StarterPlayerScripts/Rivals) desenha os corpos, e a conferência olha quadro a quadro se cada um está
onde o servidor diz, com o pé no chão, no jeito certo e com o saco na mão. Os modelos que ainda não têm número no Roblox entram como dublês (uma caixa no lugar de cada
peça). Não exercitado aqui: como fica na tela, o som, e a rede entre a tela e o servidor.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import cenas_check  # noqa: E402
import game_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA_SYSTEMS = ("ShopStock", "Shops", "ShopDoors", "Guards", "HomeGuards", "Rivals")
CLEAN = 'Workspace:FindFirstChild("Homes") }'
PLACE = os.path.join(game_check.AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
MODELS = os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json")
CLIENT_FAKES = ("Critters", "HomeInside", "HomeScene", "ZoneLight")


def trails():
    """O texto do Map.Trilhas do lugar montado (builder/trilhas.py)."""
    with open(PLACE, encoding="utf-8") as f:
        text = f.read()
    k = text.index('<string name="Name">Trilhas</string>')
    m = re.search(r'<string name="Value">([^<]*)</string>', text[text.rindex("<Item", 0, k):k + 200000])
    return m.group(1)


def stand_ins():
    """Os modelos dos ladrões (o corpo, o saco, o canto, o monte e o que têm na mão): o nome e o meio de cada peça (models.json)."""
    with open(MODELS, encoding="utf-8") as f:
        rows = [m for m in json.load(f) if m["script"] in ("Ladroes.py", "CantosRivais.py") or m["name"] == "PedCorpo"]
    return "{\n" + "".join("\t%s = { %s },\n" % (m["name"], ", ".join('{ "%s", %g, %g, %g }' % (part, *at) for part, at in sorted(m["part_centers"].items())))
                           for m in rows) + "}"


def client_sources():
    names, pending = [], ["PanelKit", "Rivals", *CLIENT_FAKES]
    while pending:  # o que um dublê chamaria não entra
        name = pending.pop(0)
        if name not in names and os.path.exists(os.path.join(screens_check.CLIENT, name + ".luau")):
            names.append(name)
            if name not in CLIENT_FAKES:
                pending += re.findall(r'require\(script\.Parent:WaitForChild\("(\w+)"\)\)', screens_check.client_source(name))
    return [(n, (cenas_check if n in CLIENT_FAKES else screens_check).client_source(n)) for n in names]


def world():
    """Os dublês da tela (cenas_check): o jogador, a câmera e os quadros. O mapa, os modelos e os sistemas são os que já estão ligados."""
    text = cenas_check.WORLD
    for old, new in (('{ "Map", "Plots", "Guards", "Pedestrians" }', "{}"), ("local Scenes = require(Client.Scenes)\n", ""), ("require(GameFolder.Models).Init()\n", ""),
                     ("for name in table.clone(Config.Models) do Config.Models[name] = nil end\n", "")):
        text = screens_check.swap(text, old, new, "WORLD")
    return text


def server_script(part):
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    if casa_check.HEAD.count(CLEAN) != 1:
        raise SystemExit("a limpeza do casa_check mudou (atualize o rivais_check.py)")
    old = ", ".join(f'Workspace:FindFirstChild("{n}")' for n in ("HomeGuards", "Guards", "Rivals"))
    head = casa_check.HEAD.replace(CLEAN, CLEAN[:-2] + f', {old}, ReplicatedStorage:FindFirstChild("RivalBodies"), ReplicatedStorage:FindFirstChild("PedestrianBodies") }}')
    own = {n: t for n, t in game_check.modules(game_check.GAME) if n in ("PedestrianBodies", "ShopDoors")}  # o ShopDoors não precisa do gancho dos botões
    sources = [(n, own.pop(n, t)) for n, t in casa_check.game_sources()] + list(own.items())
    show = part in ("roubo", "casa")
    shared = screens_check.shared_sources() if show else game_check.modules(game_check.SHARED)
    if part != "desligados":
        shared = [(n, screens_check.swap(t, "On = false, -- DESLIGADOS", "On = true, -- DESLIGADOS", n) if n == "Config" else t) for n, t in shared]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        f"local SYSTEMS = {{ {names} }}",
        "local TRAILS = [==[" + trails() + "]==]",
        "local CLIENT_SOURCES = " + (game_check.lua_list(client_sources()) if show else "{}"),
        "local STAND_INS = " + (stand_ins() if show else "{}"),
        MAP, casa_check.HOOK, game_check.default_data(), head, casa_check.BODY, COMMON if part != "desligados" else "", SCREEN.replace("--WORLD--", world()) if show else "", PARTS[part],
        SCREEN_END if show else "", casa_check.TAIL,
    ])


# o mapa publicado ainda não tem as trilhas: entram as do gerador de agora, antes de os sistemas ligarem
MAP = r"""
do
	local map = workspace:WaitForChild("Map")
	local value = map:FindFirstChild("Trilhas") or Instance.new("StringValue")
	value.Name, value.Value, value.Parent = "Trilhas", TRAILS, map
end
"""

COMMON = r"""
	machines() scenes()
	local C, Rules, RV, HG, Shops = Config.Rivals, require(Shared.RivalRules), Registry.Rivals, Registry.HomeGuards, Registry.Shops
	local ShopBook = require(Shared.ShopBook)
	RV.PlayerList = function() return people end
	HG.PlayerList = function() return people end
	Registry.Tutorial = { Step = function(p) return p.attrs.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(events, { kind = "log " .. name, amount = value }) end }
	-- só neste teste: quase não descansam, e ninguém bate por sorte
	C.Settle, C.Rest, C.Won = { 0.3, 0.4 }, { 0.6, 0.7 }, { 0.6, 0.7 }
	C.Arrive.First, C.Arrive.Gap = 0.5, 0.2 -- e vêm um logo atrás do outro
	C.Tell = 0.5
	local system = RV.System()
	r.system = system ~= nil and Workspace:FindFirstChild("Rivals") ~= nil
	local function box(k) return Workspace.Rivals:FindFirstChild("Rival_" .. C.People[k].Id) end
	local function kind(k) local actor = system.Actor(k) return actor and actor.Kind end
	local function till(k, what, most, each) return waitFor(function() if each then each() end return kind(k) == what end, most) end
	local function join(name, over)
		local p = fake(name, over)
		p.profile.CanSave, p.profile.Final = true, false
		return p, Plots.Assign(p)
	end
	-- bate até ele cair (uma pancada leve por vez, no ritmo de quem bate)
	local function fell(k, who)
		local blows = 0
		while kind(k) ~= "down" and blows < 9 do
			blows += 1
			Combat.DamageGuard(box(k), 8, who)
			if kind(k) == "smoke" then till(k, "haul", 3) end
			task.wait(C.Stagger.Time + 0.1)
		end
		return blows
	end
"""

# a tela de uma pessoa, ligada na mesma sessão
SCREEN = r"""
	local RunService = game:GetService("RunService")
	local screen = (function()
		local GameFolder = ServerScriptService.Game
		local function makeFolder(parent, name, list)
			local folder = Instance.new("Folder")
			folder.Name = name
			for _, item in list do
				local m = Instance.new("ModuleScript")
				m.Name, m.Source, m.Parent = item[1], item[2], folder
			end
			folder.Parent = parent
			return folder
		end
		local r = {}
--WORLD--
		return { Client = Client, camera = camera, player = player, sounds = sounds, joints = bodyNow }
	end)()
	-- os modelos sem número: uma caixa no lugar de cada peça, com o pivô na origem do desenho (os corpos no ServerStorage, o resto no ReplicatedStorage)
	r.standIns = 0
	for name, list in STAND_INS do
		local home = if string.sub(name, 1, 3) == "Lad" or name == "PedCorpo" then ServerStorage else ReplicatedStorage
		local shelf = home:FindFirstChild("Models3D") or Instance.new("Folder")
		shelf.Name, shelf.Parent = "Models3D", home
		if not shelf:FindFirstChild(name) then
			r.standIns += 1
			local m = Instance.new("Model")
			m.Name = name
			table.insert(list, { "Pivot", 0, 0, 0 })
			for _, row in list do
				local p = Instance.new("Part")
				p.Name, p.Size, p.CFrame, p.Anchored = row[1], Vector3.new(0.3, 0.3, 0.3), CFrame.new(20 + row[2], 900 + row[3], -30 + row[4]), true
				p.CanCollide, p.CanQuery, p.CanTouch, p.Parent = false, false, false, m
			end
			m.Parent = shelf
		end
	end
	local Street = Config.PedestrianLook.People
	for i = #Street, 2, -1 do table.remove(Street, i) end -- (só os ladrões interessam: um pedestre basta)
	Config.Pedestrians.Outfits = 1
	require(ServerScriptService.Game.PedestrianBodies).Init()
	r.bodiesReady = waitFor(function() local f = ReplicatedStorage:FindFirstChild("RivalBodies") return f ~= nil and f:GetAttribute("Ready") == true end, 40)
	local Drawn = require(screen.Client.Rivals)
	local cost = { 0, 0, 0 } -- quadros, soma e pior (ms)
	local realStep = Drawn.Step
	Drawn.Step = function(dt)
		local t0 = os.clock()
		realStep(dt)
		local ms = (os.clock() - t0) * 1000
		cost[1] += 1 cost[2] += ms cost[3] = math.max(cost[3], ms)
	end
	require(ReplicatedStorage.Shared.AssetIds).rival_saco = "rbxassetid://0" -- (o número da figurinha só existe depois de enviada)
	Drawn.Start()
	local kinds, lastAt = {}, {}
	local frameNo = 0
	-- a tampa do mapa, a que se mexe no lugar dela, o buraco, e a casa que cai
	local Effects = require(screen.Client.FX).Folder()
	local iron = {}
	for _, model in Workspace.Map.AvenueDecor:GetChildren() do
		local rim = if model.Name == "RoadManhole" then model:FindFirstChild("Manhole") else nil
		if rim and (rim.Position - Vector3.new(144.3, rim.Position.Y, -9)).Magnitude < 1.5 then
			for _, p in model:GetDescendants() do if p:IsA("BasePart") and p.Transparency < 1 then table.insert(iron, p) end end
		end
	end
	local sewer = { iron = #iron, open = 0, both = 0, pit = 0, high = 0, parts = 0 }
	local fall = { rigs = 0, parts = 0, seen = 0, real = 0, high = 0, low = 99 }
	local lastRig = nil
	RunService.Heartbeat:Connect(function(dt)
		frameNo += 1
		local eye = nil
		local lid, rig = Effects:FindFirstChild("RivalLid"), Effects:FindFirstChild("BaseUpRig")
		if lid then
			sewer.open += 1
			sewer.pit += if Effects:FindFirstChild("RivalPit") then 1 else 0
			for _, p in iron do sewer.both = math.max(sewer.both, 1 - p.LocalTransparencyModifier) end
			local first, n = lid:FindFirstChildWhichIsA("BasePart", true), 0
			for _, p in lid:GetDescendants() do if p:IsA("BasePart") then n += 1 end end
			sewer.parts = n
			if first then sewer.high = math.max(sewer.high, first.Position.Y) end
		end
		if rig then
			if rig ~= lastRig then
				lastRig = rig
				fall.rigs += 1
				local n = 0
				for _, p in rig:GetChildren() do n += 1 end
				fall.parts = math.max(fall.parts, n)
			end
			fall.seen += 1
			local p = rig:FindFirstChildWhichIsA("BasePart")
			if p and p.Position.Y > -100 then
				fall.high, fall.low = math.max(fall.high, p.Position.Y), math.min(fall.low, p.Position.Y)
			end
			for _, plot in Workspace.Plots:GetChildren() do -- enquanto a cópia cai, a casa de verdade não aparece
				local built = if plot:GetAttribute("Rival") and frameNo % 5 == 0 then plot:FindFirstChild("Built") else nil
				local anchors = built and plot:FindFirstChild("Anchors")
				if built and p and anchors and ((p.Position - anchors.Position) * Vector3.new(1, 0, 1)).Magnitude < 45 then
					for _, q in built:GetDescendants() do
						if q:IsA("BasePart") and q.Transparency < 0.9 and q.LocalTransparencyModifier < 1 then fall.real += 1 end
					end
				end
			end
		end
		for box, view in Drawn.Views do
			local leg = view.Leg
			if leg then
				local k = kinds[leg.Kind]
				if not k then
					k = { n = 0, shown = 0, gap = 0, jump = 0, low = 99, high = -99, clips = {}, grips = {}, mark = 0, solid = 0, anchored = 0, toy = 0, tool = 0, who = {} }
					kinds[leg.Kind] = k
				end
				k.n += 1
				k.who[view.Who.Id] = true
				if view.Base then k.clips[view.Base] = true end
				if view.Grip then k.grips[view.Grip] = true end
				k.toy += if view.Toy and view.Toy.Parent then 1 else 0
				k.tool += if view.Tool and view.Tool.Parent then 1 else 0
				k.mark += if view.Mark and view.Mark.Gui.Enabled then 1 else 0
				if view.Shown and not view.Hall then
					k.shown += 1
					if box.PrimaryPart then
						k.gap = math.max(k.gap, ((view.At - box.PrimaryPart.Position) * Vector3.new(1, 0, 1)).Magnitude)
					end
					local was = lastAt[view]
					if was and leg.Kind ~= "thrown" then
						k.jump = math.max(k.jump, (view.At - was).Magnitude - math.abs(leg.V) * dt)
					end
					lastAt[view] = view.At
					if (frameNo + view.Who.User) % 8 == 0 then
						local now, foot = screen.joints(view.Body), math.huge
						for _, name in { "LeftFoot", "RightFoot" } do
							local cf, p = now[name], view.Body:FindFirstChild(name)
							if cf and p then foot = math.min(foot, cf.Position.Y - p.Size.Y / 2) end
						end
						if foot < math.huge then -- (o chão da rota é o das trilhas, já conferido; pulando a grade, a rota sobe junto)
							k.low, k.high = math.min(k.low, foot - view.At.Y), math.max(k.high, foot - view.At.Y)
						end
						local solid, anchored = 0, 0
						for _, p in view.Body:GetDescendants() do
							if p:IsA("BasePart") then
								solid += if p.CanCollide or p.CanQuery or p.CanTouch then 1 else 0
								anchored += if p.Anchored and p ~= view.Root then 1 else 0
							end
						end
						k.solid, k.anchored = math.max(k.solid, solid), math.max(k.anchored, anchored)
					end
				else
					lastAt[view] = nil
				end
				if leg.Kind ~= "rest" or not eye then eye = view.At end
			end
		end
		if eye then
			screen.camera.CameraType = Enum.CameraType.Custom
			screen.camera.CFrame = CFrame.lookAt(eye + Vector3.new(9, 8, 14), eye + Vector3.new(0, 2, 0))
		end
	end)
	-- a pessoa desta tela é a Ana
	local function mine(p)
		screen.player.UserId, screen.player.Character, screen.player.Name = p.UserId, p.Character, p.Name
	end
"""

SCREEN_END = r"""
	for _, k in kinds do
		for _, key in { "clips", "grips", "who" } do
			local list = {}
			for name in k[key] do table.insert(list, name) end
			table.sort(list)
			k[key] = list
		end
	end
	local count = {}
	for _, name in screen.sounds do count[name] = (count[name] or 0) + 1 end
	local ghost = 0 -- no fim, tudo de volta: a tampa e as casas aparecem
	for _, plot in Workspace.Plots:GetChildren() do
		local built = if plot:GetAttribute("Rival") then plot:FindFirstChild("Built") else nil
		for _, q in if built then built:GetDescendants() else {} do
			if q:IsA("BasePart") and q.Transparency < 0.9 and q.LocalTransparencyModifier >= 1 then ghost += 1 end
		end
	end
	for _, p in iron do if Effects:FindFirstChild("RivalLid") == nil and p.LocalTransparencyModifier ~= 0 then ghost += 1 end end
	r.screen = { kinds = kinds, cost = cost, sounds = count, sewer = sewer, fall = fall, ghost = ghost }
"""

ROUBO = r"""
	-- 1) as trilhas: chão embaixo, e nada sólido no caminho além das portas das lojas (que ele empurra)
	do
		local lines, ground, wall, points, worst = Rules.Read(TRAILS), {}, {}, 0, 0
		local solid, ray = OverlapParams.new(), RaycastParams.new()
		solid.RespectCanCollide, ray.RespectCanCollide = true, true
		local doors = {}
		for name, line in lines do
			for i = 2, #line do
				local a, b = Vector3.new(line[i - 1][1], line[i - 1][2], line[i - 1][3]), Vector3.new(line[i][1], line[i][2], line[i][3])
				local n = math.max(1, math.ceil((b - a).Magnitude / 1.5))
				for k = 1, n do
					local p = a:Lerp(b, k / n)
					points += 1
					local hit = Workspace:Raycast(p + Vector3.new(0, 2.4, 0), Vector3.new(0, -5, 0), ray)
					local gap = if hit then p.Y - hit.Position.Y else 99
					worst = math.max(worst, math.abs(gap))
					if math.abs(gap) > 0.75 and #ground < 12 then
						table.insert(ground, ("%s %.1f, %.1f, %.1f: %.2f %s"):format(name, p.X, p.Y, p.Z, gap, hit and hit.Instance:GetFullName() or ""))
					end
					for _, part in Workspace:GetPartBoundsInBox(CFrame.new(p + Vector3.new(0, 3.2, 0)), Vector3.new(1.5, 2.6, 1.5), solid) do
						local full = part:GetFullName()
						if string.find(full, "Porta") or string.find(full, "Door") or string.find(full, "Folha") then
							doors[full] = true
						elseif #wall < 12 then
							table.insert(wall, ("%s %.1f, %.1f, %.1f: %s"):format(name, p.X, p.Y, p.Z, full))
						end
					end
				end
			end
			if points % 40 == 0 then task.wait() end
		end
		local n, d = 0, 0
		for _ in lines do n += 1 end
		for _ in doors do d += 1 end
		r.trails = { n, points, worst, d }
		r.ground, r.wall = ground, wall
	end

	-- 2) na lição a praça é só da pessoa; depois os três saem do bueiro, um de cada vez, e se mudam para as últimas casas
	local ana, a = join("Ana", { House = 2, Fence = 1, Farm = 5, Vault = 0, Wallet = 1000 })
	mine(ana)
	ana.attrs.Tutorial = 3
	pivot(ana, CFrame.new(150, 0.2 + standing(ana), 4))
	task.wait(1.2)
	r.lesson = #Workspace.Rivals:GetChildren()
	ana.attrs.Tutorial = 6
	r.rise = { till(1, "rise", 4) }
	if system.Actor(1) then
		local from, home = box(1).PrimaryPart.Position, system.Actor(1).Home
		r.rise = { true, ((from - Vector3.new(142, 0, -9)) * Vector3.new(1, 0, 1)).Magnitude, #Workspace.Rivals:GetChildren(), Plots.Models()[home]:GetAttribute("Rival") == nil, builtOf(home) == nil, noted("Ana RIVAL_COMES") }
	end
	local t0 = os.clock()
	r.homes, r.took = {}, {}
	for k, who in C.People do
		waitFor(function() local actor = system.Actor(k) return actor ~= nil and actor.Built == true end, 45)
		r.took[k] = os.clock() - t0
		local actor, model = system.Actor(k), Workspace.Rivals:FindFirstChild("Rival_" .. who.Id)
		local plot = actor and Plots.Models()[actor.Home]
		local root = model and model.PrimaryPart
		local built = plot and builtOf(actor.Home)
		table.insert(r.homes, { actor and actor.Home or 0, plot and plot:GetAttribute("Owner") or 0, plot and plot:GetAttribute("Rival") or "", built ~= nil and built:FindFirstChild("Den") ~= nil,
			built ~= nil and built:FindFirstChild("Treadmill") == nil, model ~= nil and model:GetAttribute("IsGuard") == true,
			root ~= nil and not root.CanCollide and root.CanQuery and root.Anchored and root.Transparency == 1 })
	end

	-- 3) a volta de um deles: o chão embaixo da caixa, a porta que abre, o alarme, e o saco
	r.three = #Workspace.Rivals:GetChildren() == 3
	local first = nil
	r.jog = waitFor(function() for k = 1, 3 do if kind(k) == "jog" then first = k return true end end return false end, 6)
	first = first or 1
	r.robber = first
	r.grab = till(first, "grab", 30)
	assert(system.Actor(first), "nenhum rival apareceu")
	local shop = system.Actor(first).Shop
	local def = ShopBook.Find(shop)
	r.shop = { shop, def.Zone, (box(first).PrimaryPart.Position - Vector3.new(Config.Map.AvenueStartX + def.Start, 3, box(first).PrimaryPart.Position.Z)).Magnitude < 60 }
	r.haul = till(first, "haul", 9)
	r.alarm = { Shops.AlarmOn(shop), false } -- a luz e a sirene, sem o alarme que chama os seguranças e a polícia: quem está jogando não paga por ele
	for _, d in workspace:GetDescendants() do
		if d.Name == "Light" and d:IsA("Light") and d.Enabled and d.Parent.Name == "Alarm" then r.alarm[2] = true end
	end
	local worth = math.floor(def.Money * C.People[first].Bag)
	r.leg = box(first):GetAttribute("Leg")
	r.running = { system.Actor(first).V, Rules.Flee(C.People[first], nil), system.Actor(first).Bag.Amount == worth }

	-- 4) apanha até cair: uma pancada não basta; o saco cai no chão, e quem pega entrega em casa
	task.wait(0.4)
	r.fell = { fell(first, ana), C.People[first].Health, kind(first), box(first):GetAttribute("Knocked"), noted("Ana RIVAL_FELL") }
	local bag = bagOnFloor("shop")
	r.bag = bag ~= nil
	if bag then
		local at = bag:GetPivot().Position
		local hit = Workspace:Raycast(at + Vector3.new(0, 1, 0), Vector3.new(0, -8, 0), rayParams)
		r.bagAt = { (at - box(first).PrimaryPart.Position).Magnitude, hit and at.Y - hit.Position.Y }
		pivot(ana, CFrame.new(at + Vector3.new(0, standing(ana), 2)))
		ana.Character:SetAttribute("BaseWalkSpeed", 900) -- a entrega aceita quem corre muito: o teste não anda, pula
		local prompt = bag:FindFirstChildWhichIsA("ProximityPrompt", true)
		force(ana, prompt)
		task.wait(0.2)
		local m = Carry.Get(ana)
		r.picked = m and { m.Kind, m.Amount, m.Rival == C.People[first].Id, m.VictimId == nil }
		local before = ana.profile.Data.Vault + ana.profile.Data.Wallet
		pivot(ana, baseOf(a) * CFrame.new(0, 0.2 + standing(ana), 20))
		r.paid = { waitFor(function() return not Carry.IsCarrying(ana) end, 5), math.floor(ana.profile.Data.Vault + ana.profile.Data.Wallet - before), worth }
	end
	r.worth = worth
	r.goesHome = till(first, "rest", 40)
"""

CASA = r"""
	local ana, a = join("Ana", { House = 2, Fence = 1, Farm = 5, Vault = 0, Wallet = 1000 })
	mine(ana)
	-- 5) a casa dela: o cachorro, o segurança, e o roubo que volta com o bônus
	local data = ana.profile.Data
	data.Vault, data.Guards = 1e6, { Dog = 3, Guard = 1, Name = 1, Out = 0 }
	Plots.Rebuild(ana)
	HG.OnPlot(ana)
	pivot(ana, CFrame.new(0, 0.2 + standing(ana), 0))
	ana.Character:SetAttribute("BaseWalkSpeed", 24)
	C.Raid.Every, C.Raid.After, C.Rest = { 600, 600 }, 600, { 3, 3.2 }
	local function due(dog, guard)
		C.Raid.Dog, C.Raid.Guard = dog, guard
		system.Due(ana.UserId)
		local who = nil
		waitFor(function()
			for k = 1, 3 do local actor = system.Actor(k) if actor and string.find(actor.Key, "casa:") == 1 and actor.Kind ~= "rest" then who = k return true end end
			return false
		end, 40)
		return who
	end
	local one = due({ 1, 0 }, { 0, 0 })
	r.dogWho = one
	if one then
		local seen = {}
		r.bitten = till(one, "bitten", 40, function()
			local dog = Workspace.HomeGuards:FindFirstChild("Cao" .. a)
			local prey = dog and dog:GetAttribute("Prey")
			if prey then seen[prey] = true end
		end)
		r.prey = seen[C.People[one].User] == true
		r.dogGap = (function()
			local dog = Workspace.HomeGuards:FindFirstChild("Cao" .. a)
			return dog and ((dog.PrimaryPart.Position - box(one).PrimaryPart.Position) * Vector3.new(1, 0, 1)).Magnitude
		end)()
		r.dogTold = { noted("Ana RIVAL_DOG"), Rules.Pry(0) }
		till(one, "rest", 40)
	end
	local two = due({ 0, 0 }, { 1, 0 })
	r.guardWho = two
	if two then
		local top, dogs = 0, 0
		r.thrown = till(two, "thrown", 50, function() dogs += if kind(two) == "bitten" then 1 else 0 end)
		r.down = { till(two, "down", 3), noted("Ana RIVAL_GUARD"), dogs, #alarms }
		local spot = baseOf(a):PointToObjectSpace(box(two).PrimaryPart.Position)
		r.outside = { spot.X, spot.Y, spot.Z }
		till(two, "rest", 40)
	end
	local three = due({ 0, 0 }, { 0, 0 })
	r.thiefWho = three
	if three then
		local had = data.Vault
		r.stole = { till(three, "haul", 50), had - data.Vault, Rules.Loot(had, require(Shared.Formulas).FarmIncome(5)), noted("Ana RIVAL_STOLE") }
		r.legHouse = box(three):GetAttribute("Leg")
		task.wait(0.4)
		fell(three, ana)
		local floor = bagOnFloor("invasion")
		if floor then
			pivot(ana, CFrame.new(floor:GetPivot().Position + Vector3.new(0, standing(ana), 2)))
			task.wait(0.6)
			local before = data.Vault + data.Wallet
			force(ana, floor:FindFirstChildWhichIsA("ProximityPrompt", true))
			task.wait(0.3)
			r.back = { math.floor(data.Vault + data.Wallet - before), Carry.IsCarrying(ana), noted("Ana RIVAL_BACK") }
		end
	end

"""

GENTE = r"""
	-- 6) o servidor encheu: cada um que chega ganha a casa na hora, e no fim a praça é das pessoas
	C.Settle = { 900, 900 } -- ficam em casa até a turma chegar: quem está na rua, trabalhando, some numa nuvem na hora
	join("Ana", { House = 2 })
	r.three = waitFor(function()
		for k = 1, 3 do local actor = system.Actor(k) if not (actor and actor.Built) then return false end end
		return true
	end, 90)
	r.crowd = {}
	for _, name in { "Beto", "Caio", "Davi", "Edu", "Fabi", "Gil" } do
		local _, index = join(name, { House = 1 })
		table.insert(r.crowd, index ~= nil)
	end
	r.owners = {}
	for i, plot in Plots.Models() do r.owners[i] = plot:GetAttribute("Owner") ~= nil and plot:GetAttribute("Rival") == nil end
	local seen = {}
	r.empty = waitFor(function()
		for k = 1, 3 do local q = kind(k) if q then seen[q .. k] = true end end
		return #Workspace.Rivals:GetChildren() == 0
	end, 75)
	r.left = {}
	for k = 1, 3 do r.left[k] = { seen["gone" .. k] == true, seen["dive" .. k] == true } end

	-- 7) os corpos: o servidor monta os três (aqui a reserva, enquanto os modelos não foram enviados)
	local People = Config.PedestrianLook.People
	for i = #People, 2, -1 do table.remove(People, i) end
	Config.Pedestrians.Outfits = 1
	Config.PedestrianLook.ModelWait = 0.5
	require(ServerScriptService.Game.PedestrianBodies).Init()
	local folder
	r.published = waitFor(function()
		folder = ReplicatedStorage:FindFirstChild("RivalBodies")
		return folder ~= nil and folder:GetAttribute("Ready") == true
	end, 30)
	r.bodies = {}
	for _, body in if folder then folder:GetChildren() else {} do
		local hand, wear, loose = body:FindFirstChild("RightHand"), body:FindFirstChild("Wear"), 0
		for _, p in body:GetDescendants() do if p:IsA("BasePart") and (p.CanCollide or p.CanQuery or p.CanTouch) then loose += 1 end end
		table.insert(r.bodies, { body:GetAttribute("Outfit"), body:GetAttribute("Person"), body:GetAttribute("HipHeight"), hand ~= nil, wear and #wear:GetChildren(), loose })
	end
"""


OFF = r"""
	-- desligados: espera bem mais do que os três levariam para chegar, com uma pessoa sozinha, pronta e com dinheiro em casa
	machines() scenes()
	local RC, RV = Config.Rivals, Registry.Rivals
	RV.PlayerList = function() return people end
	Registry.Tutorial = { Step = function(p) return p.attrs.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	local ana = fake("Ana", { House = 2, Vault = 50000, Wallet = 5000 })
	r.on, r.plot = RC.On, Plots.Assign(ana)
	local People = Config.PedestrianLook.People
	for i = #People, 2, -1 do table.remove(People, i) end
	Config.Pedestrians.Outfits, Config.PedestrianLook.ModelWait = 1, 0.5
	require(ServerScriptService.Game.PedestrianBodies).Init()
	r.street = waitFor(function() local f = ReplicatedStorage:FindFirstChild("PedestrianBodies") return f ~= nil and f:GetAttribute("Ready") == true end, 40)
	task.wait(RC.Arrive.First + 2 * RC.Arrive.Gap + RC.Arrive.Rise + 2)
	local function lodged() local n = 0 for _, plot in Plots.Models() do n += if plot:GetAttribute("Rival") ~= nil then 1 else 0 end return n end
	r.nothing = { Workspace:FindFirstChild("Rivals") == nil, RV.System() == nil, ReplicatedStorage:FindFirstChild("RivalBodies") == nil, lodged() }
	r.asks = { #RV.Bodies(), #RV.Yard(1), RV.Yield() == nil, RV.Bitten(-101) == false }
	r.told = {}
	for _, note in notes do if string.find(note, "RIVAL_", 1, true) then table.insert(r.told, note) end end
	r.crowd = {}
	for _, name in { "Beto", "Caio", "Davi", "Edu", "Fabi", "Gil" } do table.insert(r.crowd, Plots.Assign(fake(name, { House = 1 })) ~= nil) end
"""


PARTS = {"desligados": OFF, "roubo": ROUBO, "casa": CASA, "gente": GENTE}


# em cada jeito: o clipe do corpo e como vai o saco (None = tanto faz)
LOOKS = {
    "rest": ({"Rest"}, None), "jog": ({"Jog"}, "Empty"), "sneak": ({"Sneak"}, "Empty"), "grab": ({"Grab"}, "Floor"), "haul": ({"Haul"}, "Hand"), "hit": (None, None),
    "down": ({"Fall", "Dizzy"}, None), "up": ({"Up"}, None), "angry": ({"Angry"}, None), "won": ({"Laugh"}, "Floor"), "pry": ({"Pry"}, None), "run": ({"Run"}, None),
    "scare": ({"Scare"}, None), "bitten": ({"Bitten"}, None), "thrown": ({"Thrown"}, None), "smoke": (None, None), "inside": (None, None),
    "rise": ({"Rise"}, "Empty"), "come": ({"Jog"}, "Empty"), "gone": ({"Jog"}, "Empty"), "dive": ({"Dive"}, "Empty"),
}
WALK = ("jog", "sneak", "haul", "run", "angry", "come", "gone")  # anda, ou pula de raiva: a sola não afunda nem flutua
STAND = ("grab", "pry", "won")


def show(result, which, row):
    """O que a tela desenhou, jeito por jeito."""
    screen = result["r"].get("screen") or {}
    kinds = screen.get("kinds") or {}
    row(result["r"].get("bodiesReady") is True and kinds, f"a tela liga e desenha ({len(kinds)} jeitos vistos: {', '.join(sorted(kinds))}; {result['r'].get('standIns')} modelos de dublê)")
    want = {"roubo": ("rise", "come", "rest", "jog", "grab", "haul", "down"), "casa": ("rise", "come", "rest", "pry", "inside", "bitten", "thrown", "down", "haul")}[which]
    row(all(kinds.get(k, {}).get("n", 0) > 0 for k in want), f"passou por todos os jeitos desta parte ({[k for k in want if not kinds.get(k)] or 'todos'})")
    wrong = []
    for kind, k in kinds.items():
        clips, grip = LOOKS.get(kind, (None, None))
        if clips and k["shown"] > 3 and not set(k["clips"] or []) <= clips | {"Hit"}:
            wrong.append(f"{kind}: {k['clips']}")
        if grip and k["shown"] > 3 and grip not in (k["grips"] or []):
            wrong.append(f"{kind}: o saco {k['grips']}")
    row(not wrong, f"cada jeito com o clipe e o saco dele {wrong or ''}")
    far = {k: round(v["gap"], 1) for k, v in kinds.items() if v["shown"] and v["gap"] > 7}
    row(not far, f"o corpo está onde o servidor bate {far or {k: round(v['gap'], 1) for k, v in kinds.items() if v['shown']}}")
    jumps = {k: round(v["jump"], 2) for k, v in kinds.items() if v["shown"] and v["jump"] > 1.6}
    row(not jumps, f"e nunca pula de um quadro para o outro {jumps or {k: round(v['jump'], 2) for k, v in kinds.items() if v['shown']}}")
    feet = {k: (round(v["low"], 2), round(v["high"], 2)) for k, v in kinds.items() if k in WALK + STAND and v["high"] > -99}
    row(feet and all(-0.6 < a and b < (1.6 if k in WALK else 0.8) for k, (a, b) in feet.items()), f"o pé não afunda nem voa ({feet})")
    row(all(v["solid"] == 0 and v["anchored"] == 0 for v in kinds.values()), "nada no corpo dele esbarra, recebe clique nem fica preso no ar")
    lid, fall = screen.get("sewer") or {}, screen.get("fall") or {}
    row(lid.get("iron", 0) > 0 and lid.get("parts") == lid.get("iron") and lid.get("open", 0) > 60 and lid.get("pit", 0) > 20 and lid.get("both", 1) < 0.01 and lid.get("high", 0) > 3,
        f"a tampa do mapa dá lugar a uma igual, que voa, e aparece o buraco ({lid})")
    row(fall.get("rigs") == 3 and fall.get("high", 0) > 40 and fall.get("low", 99) < 30 and fall.get("real", 1) == 0, f"as três casas caem do céu, uma vez cada, sem a de verdade aparecer antes ({fall})")
    row(screen.get("ghost") == 0, f"no fim, a tampa e as casas estão no lugar, à vista ({screen.get('ghost')} peças sumidas)")
    haul = kinds.get("haul") or {}
    row(haul.get("mark", 0) > 0.5 * max(1, haul.get("shown", 0)) and not any(v["mark"] > 2 for k, v in kinds.items() if k in ("rest", "jog", "angry")), f"a figurinha do saco só em quem carrega ({ {k: v['mark'] for k, v in kinds.items()} })")
    row((kinds.get("rest") or {}).get("toy", 0) > 0 and all(v["toy"] <= 2 for k, v in kinds.items() if k != "rest"), "no canto dele, com a coisa dele na mão; na rua, sem ela")
    n, total, worst = screen.get("cost") or [0, 0, 99]
    row(n > 100 and total / max(1, n) < 1.2, f"desenhar os três custa {total / max(1, n):.2f} ms por quadro (o pior: {worst:.1f} ms)")


def check(result, which):
    lines, bad = [], [0]
    get = result["r"].get

    def row(ok, text):
        bad[0] += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def part(name, n, default=None):
        value = get(name)
        return value[n] if isinstance(value, list) and len(value) > n and value[n] is not None else default

    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    if which == "desligados":
        row(get("on") is False and get("plot") is not None and get("street") is True, f"desligados, com uma pessoa em casa e o povo da rua montado ({get('on')}, {get('plot')}, {get('street')})")
        row(get("nothing") == [True, True, True, 0], f"nenhuma pasta, nenhum laço, nenhum corpo e nenhuma casa deles ({get('nothing')})")
        row(get("asks") == [0, 0, True, True], f"quem pergunta por eles ouve 'ninguém' ({get('asks')})")
        row(not get("told"), f"nenhum aviso fala deles ({get('told')})")
        row(get("crowd") == [True] * 6, f"os sete terrenos são das pessoas ({get('crowd')})")
    else:
        row(get("system") is True, "o Rivals liga e cria a pasta dele")
    if which == "roubo":
        row(part("trails", 0, 0) >= 38 and part("trails", 1, 0) > 3000 and not get("ground"), f"as {part('trails', 0)} trilhas têm chão embaixo ({get('trails')}) {get('ground') or ''}")
        row(not get("wall"), f"nada sólido no caminho, fora as portas {get('wall') or ''}")
        row(get("lesson") == 0 and part("rise", 0) is True and part("rise", 1, 9) < 0.1 and part("rise", 2) == 1 and part("rise", 3) is True and part("rise", 4) is True and part("rise", 5) is True,
            f"na lição ninguém; depois o primeiro sai do bueiro, sozinho, com o terreno dele ainda vago ({get('lesson')}, {get('rise')})")
        row(get("three") is True and all(b > a for a, b in zip([0, *(get("took") or [])], get("took") or [])), f"os três chegam, um de cada vez (em {[round(t) for t in get('took') or []]} s)")
        homes = get("homes") or []
        row(len(homes) == 3 and [h[:3] for h in homes] == [[7, 0, "MaoLeve"], [6, 0, "Fumaca"], [5, 0, "Pantufa"]] and all(h[3] is True and h[4] is True for h in homes),
            f"moram nas três últimas casas vagas, com o canto deles e sem esteira ({homes})")
        row(len(homes) == 3 and all(h[5] is True and h[6] is True for h in homes), "a caixa de cada um dá para acertar e não segura ninguém")
        row(get("jog") is True and get("grab") is True and part("shop", 2) is True, f"o rival {get('robber')} sai e chega numa loja ({get('shop')})")
        row(get("haul") is True and get("alarm") == [False, True], f"foge, e a luz e a sirene da loja tocam, sem chamar a polícia ({get('leg')}, {get('alarm')})")
        row(part("running", 0, 0) < 0 and part("running", 2) is True, f"corre para casa com o saco que vale {get('worth')} ({get('running')})")
        row(part("fell", 2) == "down" and part("fell", 3) is True and part("fell", 4) is True and part("fell", 0, 0) >= part("fell", 1, 9), f"cai com as pancadas dele ({get('fell')})")
        row(get("bag") is True and part("bagAt", 0, 99) < 14 and abs(part("bagAt", 1, 99)) < 2, f"o saco cai perto dele, no chão ({get('bagAt')})")
        row(get("picked") == ["shop", get("worth"), True, True], f"a pessoa pega o saco dele ({get('picked')})")
        row(part("paid", 0) is True and part("paid", 1, 0) >= (get("worth") or 1), f"e entrega em casa ({get('paid')})")
        row(get("goesHome") is True, "ele volta para casa")
    elif which == "casa":
        row(get("dogWho") is not None and get("bitten") is True and get("prey") is True and part("dogTold", 0) is True and (get("dogGap") or 99) < 8,
            f"o cachorro da casa corre atrás dele e morde ({get('dogWho')}, {get('bitten')}, {get('prey')}, {get('dogGap')})")
        spot = get("outside") or [9, 9, 99]
        row(get("thrown") is True and part("down", 0) is True and part("down", 1) is True and part("down", 2) == 0 and spot[2] > 2,
            f"o segurança joga pela porta ({get('thrown')}, {get('down')}, {spot})")
        row(part("stole", 0) is True and part("stole", 1, 0) > 0 and abs(part("stole", 1, 0) - part("stole", 2, -9)) < 1 and part("stole", 3) is True,
            f"sem os dois, leva a parte dele do cofre ({get('stole')})")
        row("|casa" in (get("legHouse") or ""), f"o saco diz de quem é ({get('legHouse')})")
        row(part("back", 0, 0) >= part("stole", 1, 1e9) * 1.19 and part("back", 1) is False and part("back", 2) is True, f"tomou de volta: tudo, e mais 20% ({get('back')})")
    elif which == "gente":
        row(get("three") is True and get("crowd") == [True] * 6 and get("empty") is True and all((get("owners") or [False])),
            f"chegou gente: a casa é da pessoa na hora, e eles vão embora ({get('three')}, {get('crowd')}, {get('empty')}, {get('owners')})")
        row(get("left") == [[True, True]] * 3, f"correndo até o bueiro, e mergulhando nele ({get('left')})")
        bodies = get("bodies") or []
        row(get("published") is True and sorted(b[1] for b in bodies) == ["Fumaca", "MaoLeve", "Pantufa"] and all(b[2] and b[3] is True and b[4] and b[5] == 0 for b in bodies),
            f"os três corpos no ReplicatedStorage ({bodies})")
    if which in ("roubo", "casa"):
        show(result, which, row)
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Rivals|Home|HomeGuards|Guards|Plots|Carry|Combat|Economy|Invasion|PlotBuilder|Shops|ShopDoors|PedestrianBodies)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines, bad[0]


def main():
    chosen = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--parte=")), None)
    if "--script" in sys.argv:
        print(server_script(chosen or "desligados"))
        return 0
    parts = [chosen] if chosen else [p for p in PARTS if p != "desligados"] if "--ligados" in sys.argv else ["desligados"]
    scripts = [server_script(p) for p in parts]
    with ThreadPoolExecutor(len(parts)) as pool:
        results = list(pool.map(lambda a: game_check.run_one("dos rivais: " + a[0], a[1], "280s"), zip(parts, scripts)))
    good = bad = 0
    for part, result in zip(parts, results):
        print(f"-- {part}")
        if result is None:
            bad += 1
            continue
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1] + f".{part}.json", "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
        lines, wrong = check(result, part)
        print("\n".join(lines))
        good, bad = good + len(lines) - wrong, bad + wrong
    print(f"\n{good} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
