#!/usr/bin/env python3
"""
Confere a RODA DAS FRUTAS (Config.Wheel) num servidor do Roblox de verdade (Open Cloud), com o código de avenida/src.

    python3 avenida/tools/smoke/roda_check.py            # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/roda_check.py --script   # só escreve o script

O lugar publicado pode ainda ter a roda de antes: a sessão monta a do gerador de agora (builder/fruit_wheel.py) no mesmo x e z, UP studs acima do mapa,
com uma areia e um mar (água do terreno) só dela. O servidor é o de verdade (Wheel, Carry, Combat e Escape, ligados um no outro, no relógio de verdade), com
pessoas falsas (bonecos R15): quem é recusado e com que aviso, a fila, o banco, a subida, a parada no alto, a descida, o deck, o pulo, o voo conferido, a
areia, a água, quem trapaceia, quem cai, quem sai do jogo e o passo que quebra. A tela também é a de verdade (WheelRide e FX), na hora do servidor, com
dublês do que só existe no aparelho de um jogador: a câmera, o quadro, o direcional, a cena, o botão e a pose.
A FÍSICA NÃO RODA na Open Cloud: no voo, a conferência anda o corpo exatamente o que o LinearVelocity e o AlignOrientation da tela pedem. Não exercitado
aqui: o empurrão da física, o toque no celular, o som, o desenho dos modelos (a malha só existe depois do envio) e a rede entre dois aparelhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import game_check  # noqa: E402
import museum_check  # noqa: E402
import porta_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Analytics", "Economy", "Carry", "Combat", "Escape", "Wheel")
X, Z, TURN, UP = 345.0, 67.0, 60.0, 400.0  # o lugar e o giro da roda no mapa; a altura em que a sessão monta a dela
SHORE = 92.0  # daqui para lá é mar


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def client_source(name):
    if name != "WheelRide":
        return porta_check.client_source(name)
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in ("Players", "RunService", "UserInputService"):
        text = screens_check.swap(text, f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)", name)
    for other in ("BodyAnim", "Cutscenes", "Juice", "UIKit"):
        text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{other}"))', f"(_G.Tela.{other} :: any)", name)
    text = screens_check.swap(text, 'ReplicatedStorage.Remotes.Wheel:FireServer("Jump")', "_G.Tela.Jump()", name)
    text = screens_check.swap(text, "flight.humanoid.MoveDirection", "(_G.Tela.Stick :: Vector3)", name)  # só o Roblox escreve essa propriedade
    return text.replace("Workspace.CurrentCamera", "_G.Tela.Camera")


def shade():
    """O GuardaSolVoo como chega ao jogo: o nome e o meio de cada peça, com a Pivot na origem do desenho."""
    with open(porta_check.MODELS, encoding="utf-8") as f:
        row = next(r for r in json.load(f) if r["name"] == "GuardaSolVoo")
    return [[name, *center] for name, center in row["part_centers"].items()]


def wheel():
    import fruit_wheel
    from rbxlx import Inst
    return fruit_wheel.build(Inst("Model", "Map"), X, Z, TURN, UP)


def build_script():
    main = game_check.read(game_check.MAIN)
    assert 'table.insert(SYSTEMS, "Wheel")' in main, "o Main.server.luau não liga o Wheel"
    where = dict(x=X, z=Z, up=UP, shore=SHORE, shade=shade())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in ("BaseNear", "FX", "WheelRide")]),
        "local TREE = " + game_check.lua_inst(wheel()),
        'local WHERE = game:GetService("HttpService"):JSONDecode(' + game_check.long_string(json.dumps(where)) + ")",
        game_check.default_data(),
        museum_check.HEAD, museum_check.build_node_source(), BODY,
    ])


BODY = r"""
local RunService = game:GetService("RunService")
local UP = WHERE.up
local old = Workspace:FindFirstChild("FruitWheel", true)
if old then old:Destroy() end
buildNode(TREE, Workspace)
local model = Workspace.FruitWheel
local sand = Instance.new("Part")
sand.Name, sand.Anchored, sand.Material = "AreiaDoEnsaio", true, Enum.Material.Sand
sand.Size, sand.Position, sand.Parent = Vector3.new(560, 1, 360), Vector3.new(WHERE.x, UP - 0.5, WHERE.shore - 180), Workspace
Workspace.Terrain:FillBlock(CFrame.new(WHERE.x, UP - 6.8, WHERE.shore + 120), Vector3.new(560, 12, 240), Enum.Material.Water)

local function signal()
	local s = { list = {} }
	function s:Connect(fn) s.list[fn] = true return { Disconnect = function() s.list[fn] = nil end } end
	function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
	return s
end

local ok, err = xpcall(function()
	local Config, WR = require(Shared.Config), require(Shared.WheelRides)
	local C = Config.Wheel
	local Registry = require(GameFolder.Registry)
	local notes, jump, lots = {}, signal(), {}
	local rec = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec, Event = rec, Wheel = { OnServerEvent = jump },
		NotifyPlayer = function(who, key) table.insert(notes, { who = who, key = key }) end, NotifyAll = function() end }
	Registry.Data = { Get = function(p) return p.profile end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Plots = { Of = function() return nil end, Models = function() return lots end, OwnerOf = function(plot) return plot.owner end, HolderOf = function(plot) return plot.owner end,
		IsInside = function(p, plot) return plot.inside == p end, IndexOf = function() return nil end }
	Registry.Ranking = { Earned = function() end }
	Registry.Store = { SpeedTimes = function() return 1 end, Has = function() return false end }
	for _, name in { "Economy", "Carry", "Combat", "Escape", "Wheel" } do Registry[name] = require(GameFolder[name]) end
	Registry.Analytics = { Log = function() end }
	Registry.Economy.Push = function() end
	local Wheel, Carry, Combat, Escape = Registry.Wheel, Registry.Carry, Registry.Combat, Registry.Escape

	-----------------------------------------------------------------
	-- as pessoas, no lugar de esperar
	-----------------------------------------------------------------
	local hub, board, leave = model.Hub.CFrame, model.Board.Position, model.Leave.CFrame
	local seat, radius, pods = model:GetAttribute("Seat"), model:GetAttribute("Radius"), model:GetAttribute("Pods")
	local prompt = model.Board:FindFirstChildOfClass("ProximityPrompt")
	r.prompt = prompt ~= nil and prompt:GetAttribute("ActionKey") == "PROMPT_WHEEL" and prompt:GetAttribute("For") == nil and prompt.HoldDuration > 0
	local people = {}
	local bones = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	local noop = { Connect = function() return { Disconnect = function() end } end }
	local screenOf = Instance.new("Folder")
	local function stand(p) local h, root = p.Character.Humanoid, p.Character.HumanoidRootPart return h.HipHeight + root.Size.Y / 2 end
	local function toBoard(p, side)
		p.Character:PivotTo(CFrame.new(board.X, UP + 1.5 + stand(p), board.Z) * hub.Rotation * CFrame.new(side or 0, 0, 0))
	end
	local function person(name, id, side)
		local body = bones:Clone()
		body.Name, body.Parent = name, Workspace
		for k, v in { Stamina = 100, MaxStamina = 100, Knocked = false, Carrying = 0 } do body:SetAttribute(k, v) end
		local data = defaultData()
		data.Tutorial, data.Wallet = Config.Tutorial.Steps + 1, 1000
		local attrs = Instance.new("Folder")
		local p = { Name = name, DisplayName = name, UserId = id, Parent = Players, Character = body, CharacterRemoving = noop, profile = { Data = data },
			GetAttribute = function(_, k) return attrs:GetAttribute(k) end, SetAttribute = function(_, k, v) attrs:SetAttribute(k, v) end,
			WaitForChild = function() return screenOf end }
		toBoard(p, side)
		table.insert(people, p)
		return p
	end
	local function root(p) return p.Character.HumanoidRootPart end
	local function at(p) return root(p).Position end
	local function said(p, key) local n = 0 for _, note in notes do if note.who == p and (key == nil or note.key == key) then n += 1 end end return n end
	local function marks(p) local n = 0 for _, k in { "Wheel", "WheelIn", "WheelOut", "Parasol" } do if p.Character:GetAttribute(k) ~= nil then n += 1 end end return n end

	-----------------------------------------------------------------
	-- a tela da Ana: os dublês do aparelho dela
	-----------------------------------------------------------------
	local ana = person("Ana", 1, 0)
	local bia, caio, duda = person("Bia", 2, 2), person("Caio", 3, -2), person("Duda", 4, 4)
	local bound, filming, films, buttons, played, stopped, shakes, punches, pulses = nil, nil, {}, {}, {}, {}, 0, 0, 0
	local spacebar = signal()
	local front = hub.LookVector -- o lado aberto das cabines, que dá para a avenida
	local camera = { CameraType = Enum.CameraType.Custom, CFrame = CFrame.lookAt(hub.Position + Vector3.new(-50, 6, -30), hub.Position) }
	-- como ela fica quando alguém sobe: do lado da avenida, olhando para a pessoa e para o mar
	local function cameraIn() camera.CFrame = CFrame.lookAt(at(ana) + front * 12 + Vector3.new(1, 4, 0), at(ana)) end
	-- quantos graus a câmera está fora do rumo de quem voa
	local function cameraOff()
		local look, way = camera.CFrame.LookVector * Vector3.new(1, 0, 1), root(ana).CFrame.LookVector * Vector3.new(1, 0, 1)
		return math.deg(math.acos(math.clamp(look.Unit:Dot(way.Unit), -1, 1)))
	end
	local still = function() return ana:GetAttribute("LessMotion") == true end
	_G.Tela = {
		Players = { LocalPlayer = ana, GetPlayers = function() return people end, PlayerRemoving = signal(), PlayerAdded = signal() },
		RunService = { BindToRenderStep = function(_, _, _, fn) bound = fn end, Heartbeat = RunService.Heartbeat, RenderStepped = RunService.Heartbeat, PreRender = RunService.Heartbeat },
		UserInputService = { JumpRequest = spacebar }, Camera = camera, Stick = Vector3.zero,
		Jump = function() jump:Fire(ana, "Jump") end,
		BodyAnim = { Play = function(body, name) table.insert(played, { body, name }) return function() table.insert(stopped, { body, name }) end end },
		Cutscenes = {
			Calm = function() return filming == nil end, Busy = function() return filming ~= nil end,
			Film = function(where, extra) filming = { at = where, extra = extra, t0 = os.clock(), path = {} } table.insert(films, filming) return true end,
		},
		Juice = { Shake = function() shakes += 1 end, Punch = function() punches += 1 end },
		UIKit = {
			lessMotion = still, Colors = { Action = Color3.new(1, 0.5, 0) }, create = function() return Instance.new("Folder") end,
			button = function(_, text, click) local b = { text = text, click = click, on = true } table.insert(buttons, b) return b, b end,
			autoScale = function() end, popIn = function() end, pulse = function() pulses += 1 end, popOut = function(b) b.on = false end,
		},
	}
	local list = Instance.new("Folder")
	list.Name = "Models3D"
	local shade = Instance.new("Model")
	shade.Name, shade.Parent, list.Parent = "GuardaSolVoo", list, ReplicatedStorage
	for _, p in WHERE.shade do
		local part = Instance.new("Part")
		part.Name, part.Anchored, part.CFrame, part.Size, part.Parent = p[1], true, CFrame.new(p[2] + 7, p[3] + 3, p[4]), Vector3.one, shade
	end
	-- a alavanca do siri, como o Swaps a deixa: um Model com o pivô no eixo
	local handle = Instance.new("Model")
	handle.Name = "Alavanca"
	local bar = Instance.new("Part")
	bar.Name, bar.Anchored, bar.CanCollide, bar.CFrame, bar.Parent = "Alavanca_C0C0C0", true, false, model.Crab:GetPivot() * CFrame.new(0, 3, 0), handle
	handle.WorldPivot = model.Crab:GetPivot() * CFrame.new(0, 1, 0) * CFrame.Angles(0, 0, math.pi / 2)
	handle.Parent = model.Crab
	local barRest = bar.CFrame

	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local rims = {}
	for _, d in model.Wheel:GetChildren() do if d:IsA("BasePart") and d.Name == "Rim" then table.insert(rims, { d, hub:PointToObjectSpace(d.Position) }) end end
	Wheel.Init()
	require(Client.WheelRide).Start()
	r.bound = bound ~= nil
	local parasols = function()
		local n, last = 0, nil
		for _, d in require(Client.FX).Folder():GetChildren() do if d.Name == "WheelParasol" then n += 1 last = d end end
		return n, last
	end

	-----------------------------------------------------------------
	-- um quadro: a tela, a cena, a física do voo da Ana e as medidas de cada quadro
	-----------------------------------------------------------------
	local worst = { seat = 0, jerk = 0, cabin = 0, rim = 0, lever = 0, frames = 0 }
	local flying = { age = 0, speed = 0, fall = 0, grip = 0, scale = 0, seen = 0 }
	local lastAt, last = {}, os.clock()
	local measuring = true -- as peças da roda só andam em todo quadro com a câmera perto dela
	local function tick()
		local clock = os.clock()
		local dt = math.clamp(clock - last, 1e-3, 0.25)
		last = clock
		bound(dt)
		local now, plan = Workspace:GetServerTimeNow(), WR.Read(model:GetAttribute("Plan"))
		if not plan then
			task.wait() -- o primeiro passo do servidor ainda não veio
			return
		end
		local turn = WR.Turn(plan, now, C)
		worst.frames += 1
		for _, p in people do
			local pod, since, gone = p.Character:GetAttribute("Wheel"), p.Character:GetAttribute("WheelIn"), p.Character:GetAttribute("WheelOut")
			if pod and since and not gone and now - since > C.HopTime + 0.05 and root(p).Anchored then
				local x, y, z = WR.Seat(turn, pod, pods, radius, seat, root(p).Size.Y)
				worst.seat = math.max(worst.seat, (at(p) - hub * Vector3.new(x, y, z)).Magnitude) -- a folga é o balanço da cabine
				if lastAt[p] then worst.jerk = math.max(worst.jerk, (at(p) - lastAt[p]).Magnitude - 7 * dt) end
				lastAt[p] = at(p)
			else
				lastAt[p] = nil
			end
		end
		if measuring then
			for _, cabin in model:GetChildren() do
				local pod = cabin:GetAttribute("Pod")
				if pod then
					local x, y = WR.Pin(turn, pod, pods, radius)
					worst.cabin = math.max(worst.cabin, (cabin.Fruit.Position - hub * Vector3.new(x, y - 4.3, 0)).Magnitude)
				end
			end
			worst.rim = math.max(worst.rim, (rims[1][1].Position - hub * (CFrame.Angles(0, 0, math.rad(turn)) * rims[1][2])).Magnitude)
			worst.lever = math.max(worst.lever, math.deg(math.acos(math.clamp(bar.CFrame.UpVector:Dot(barRest.UpVector), -1, 1))))
		end
		if filming then
			local cf, lens = filming.at()
			if cf then
				table.insert(filming.path, { cf.Position.X, cf.Position.Y, cf.Position.Z, lens, (cf.Position - at(ana)).Magnitude, cf.LookVector:Dot((at(ana) - cf.Position).Unit) })
			else
				local extra = filming.extra
				filming.seconds = os.clock() - filming.t0
				filming = nil
				extra.done()
			end
		end
		local fly = root(ana):FindFirstChild("WheelFly")
		if fly and not root(ana).Anchored then
			local v = fly:FindFirstChildOfClass("LinearVelocity").VectorVelocity
			local n, umbrella = parasols()
			flying.age += dt
			flying.seen = math.max(flying.seen, n)
			if umbrella and flying.age > 1 then
				local hands = root(ana).CFrame * CFrame.new(C.Fly.Grip[1], C.Fly.Grip[2], C.Fly.Grip[3])
				flying.grip = math.max(flying.grip, (hands.Position - umbrella:GetPivot().Position).Magnitude)
				flying.scale, flying.speed, flying.fall = umbrella:GetScale(), Vector3.new(v.X, 0, v.Z).Magnitude, -v.Y
			end
			root(ana).CFrame = CFrame.new(at(ana) + v * dt) * fly:FindFirstChildOfClass("AlignOrientation").CFrame.Rotation
		end
		task.wait()
	end
	local function run(limit, fn)
		local t0 = os.clock()
		while os.clock() - t0 < limit and not fn() do tick() end
		return os.clock() - t0, fn() == true
	end
	local function rest(seconds) run(seconds, function() return false end) end
	local function button() local b = buttons[#buttons] return if b and b.on then b else nil end
	local function fromLeave(p) return (Vector3.new(at(p).X, 0, at(p).Z) - Vector3.new(leave.Position.X, 0, leave.Position.Z)).Magnitude end

	-----------------------------------------------------------------
	-- 1) quem não sobe, e com que aviso
	-----------------------------------------------------------------
	rest(1.5)
	r.idle = { WR.Turn(WR.Read(model:GetAttribute("Plan")), Workspace:GetServerTimeNow(), C) }
	local refused = {}
	local function try(why, notice, undo)
		notes = {}
		local good, got = Wheel.Ask(ana)
		refused[why] = if good == false and got == why and #notes == (if notice then 1 else 0) and (notice == nil or said(ana, notice) == 1) then true else { good, got, #notes }
		undo()
	end
	r.bag = Carry.Give(ana, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" }) == true
	try("carrying", "WHEEL_NOT_NOW", function() Carry.OnPlayerRemoving(ana) ana.Character:SetAttribute("Carrying", 0) end)
	ana:SetAttribute("Chased", true)
	try("chased", "WHEEL_NOT_NOW", function() ana:SetAttribute("Chased", nil) end)
	ana.Character:SetAttribute("Knocked", true)
	try("knocked", nil, function() ana.Character:SetAttribute("Knocked", false) end)
	lots = { { owner = bia, inside = ana } }
	try("invading", nil, function() lots = {} end)
	Registry.Zipline = { IsRiding = function(p) return p == ana end }
	try("character", nil, function() Registry.Zipline = nil end)
	ana.Character:PivotTo(CFrame.new(board + Vector3.new(-40, 0, 0)))
	try("far", nil, function() toBoard(ana, 0) end)
	r.refused = refused

	-----------------------------------------------------------------
	-- 2) a fila e o banco
	-----------------------------------------------------------------
	notes = {}
	r.asks = { (Wheel.Ask(ana)), (Wheel.Ask(bia)), (Wheel.Ask(caio)), (Wheel.Ask(duda)), said(ana, "WHEEL_COMING") }
	r.again = { Wheel.Ask(ana) }
	r.waited = run(15, function() return ana.Character:GetAttribute("Wheel") ~= nil end)
	rest(C.HopTime + 0.2)
	r.sat = { root(ana).Anchored, Wheel.IsRiding(ana), at(ana).Y - UP, played[1] ~= nil and played[1][1] == ana.Character and played[1][2] == "WheelSit", prompt.Enabled == false,
		(at(ana) - Vector3.new(hub.Position.X, at(ana).Y, hub.Position.Z)).Magnitude, root(ana).CFrame.LookVector:Dot(hub.LookVector) }
	r.others = { Give = Carry.Give(ana, { Kind = "shop", Amount = 50, ShopId = "Pastelaria" }) == true, Hit = Combat.DamagePlayer(ana, 30, nil, "police"),
		Stamina = ana.Character:GetAttribute("Stamina"), Unseen = (Escape.StateOf(ana)) == true, Seen = (Escape.StateOf(bia)) == false }
	Wheel.Jump(ana)
	r.early = Wheel.IsRiding(ana) and ana.Character:GetAttribute("Parasol") == nil -- embaixo ninguém pula
	r.boarding = run(30, function() return caio.Character:GetAttribute("Wheel") ~= nil and duda.Character:GetAttribute("Wheel") ~= nil end)
	rest(C.HopTime + 0.3)
	r.podsOf = { ana.Character:GetAttribute("Wheel"), bia.Character:GetAttribute("Wheel"), caio.Character:GetAttribute("Wheel"), duda.Character:GetAttribute("Wheel") }

	-- 3) no meio da subida: um cai e outra sai do jogo; as cabines ficam livres e nada sobra neles
	caio.Character.Humanoid.Health = 0
	Wheel.OnPlayerRemoving(duda)
	table.remove(people, table.find(people, duda))
	local fell = run(1, function() return not Wheel.IsRiding(caio) end)
	r.fell = { fell < 0.5, Wheel.IsRiding(duda) == false, marks(caio), marks(duda), root(caio).Anchored, root(duda).Anchored }
	table.remove(people, table.find(people, caio))

	-----------------------------------------------------------------
	-- 4) lá em cima: a cena, o botão e o PULA! para a avenida
	-----------------------------------------------------------------
	r.noButton = #buttons == 0
	local rideFrom = ana.Character:GetAttribute("WheelIn")
	run(30, function() return #films > 0 end)
	r.climb = Workspace:GetServerTimeNow() - rideFrom
	r.topY = at(ana).Y - UP
	run(9, function() return #films > 0 and filming == nil end)
	local film = films[1]
	r.film = { film.seconds, #film.path > 20, film.path[1], film.path[#film.path], film.extra.blend, film.extra.out, film.extra.keep ~= nil }
	r.quietFilm = #buttons == 0 -- nada de botão no meio da cena
	r.showed = run(2, function() return button() ~= nil end)
	r.word = button() ~= nil and button().text == require(Shared.Locale).T("WHEEL_JUMP")
	rest(1.1)
	r.waits = { button() ~= nil, pulses } -- ele espera, e dá um pulinho para chamar
	local top = at(ana)
	local aim = hub * Vector3.new(C.Look.Aim[1], 0, C.Look.Aim[2])
	local way = CFrame.lookAt(Vector3.new(top.X, 0, top.Z), Vector3.new(aim.X, 0, aim.Z)) -- o rumo de quem sai sem mexer no direcional
	cameraIn()
	_G.Tela.Stick = -front -- o direcional do jeito que estava, para dentro da cabine: não vale antes de a câmera dar a volta
	if button() then button().click() end
	r.took = run(1, function() return ana.Character:GetAttribute("Parasol") ~= nil end)
	r.flying = { Wheel.IsRiding(ana), root(ana).Anchored, ana.Character:GetAttribute("Wheel") == nil }
	r.swing = { cameraOff() }
	rest(C.Look.Behind * 0.6)
	table.insert(r.swing, cameraOff())
	rest(C.Look.Behind * 0.3)
	_G.Tela.Stick = Vector3.zero
	rest(C.Look.Behind * 0.2)
	table.insert(r.swing, cameraOff())
	local secs = run(12, function() return ana.Character:GetAttribute("Parasol") == nil end)
	rest(0.3)
	r.flight = { secs = secs + C.Look.Behind * 1.1, ahead = (at(ana) - top):Dot(way.LookVector), side = (at(ana) - top):Dot(way.RightVector), x = top.X - at(ana).X, foot = at(ana).Y - stand(ana) - UP, speed = flying.speed, fall = flying.fall, grip = flying.grip,
		scale = flying.scale, seen = flying.seen, free = not Wheel.IsRiding(ana) and not root(ana).Anchored and marks(ana) == 0, stands = ana.Character.Humanoid.PlatformStand == false,
		clean = root(ana):FindFirstChild("WheelFly") == nil, pose = stopped[#stopped] ~= nil and stopped[#stopped][2] == "ParasolFly", button = button() == nil, shook = shakes, punched = punches,
		prompt = prompt.Enabled }
	run(1.6, function() return (parasols()) == 0 end)
	r.dropped = (parasols()) == 0

	-----------------------------------------------------------------
	-- 5) a Bia não pula: desce sentada e sai no deck
	-----------------------------------------------------------------
	local _, done = run(45, function() return not Wheel.IsRiding(bia) end)
	rest(0.3)
	r.down = { done, not root(bia).Anchored, marks(bia), fromLeave(bia), at(bia).Y - stand(bia) - UP }
	local stops = 0
	for _, s in stopped do if s[1] == bia.Character and s[2] == "WheelSit" then stops += 1 end end
	r.biaPose = stops
	r.worst = table.clone(worst)

	-----------------------------------------------------------------
	-- 6) menos movimento: sem cena, o botão na hora; e desta vez para o mar. A Bia, logo atrás, trapaceia no voo
	-----------------------------------------------------------------
	ana:SetAttribute("LessMotion", true)
	rest(C.Cooldown)
	toBoard(ana, 0)
	toBoard(bia, 2)
	local filmsBefore, buttonsBefore, shakesBefore = #films, #buttons, shakes + punches
	r.second = { (Wheel.Ask(ana)), (Wheel.Ask(bia)) }
	run(40, function() return button() ~= nil end)
	r.calm = { #films == filmsBefore, #buttons == buttonsBefore + 1 }
	cameraIn()
	_G.Tela.Stick = Vector3.zAxis -- o direcional para o mar
	spacebar:Fire() -- o botão de pulo do aparelho também vale
	run(1, function() return ana.Character:GetAttribute("Parasol") ~= nil end)
	rest(0.1)
	r.cutTo = cameraOff()
	run(12, function() return ana.Character:GetAttribute("Parasol") == nil end)
	r.sea = { z = at(ana).Z - WHERE.shore, foot = at(ana).Y - stand(ana) - UP, quiet = shakes + punches == shakesBefore, free = marks(ana) == 0 and not Wheel.IsRiding(ana) }
	run(30, function() return Wheel.Jump(bia) end)
	rest(0.3)
	root(bia).CFrame += Vector3.new(-150, 0, 0) -- 0,3 s de voo não dão 150 studs
	run(1, function() return not Wheel.IsRiding(bia) end)
	r.cheat = { marks(bia), not root(bia).Anchored, fromLeave(bia) }

	-----------------------------------------------------------------
	-- 7) quem pula no meio da cena; e o passo do servidor quebra com uma no ar e outra na cabine: as duas ficam livres, e a roda recomeça
	-----------------------------------------------------------------
	ana:SetAttribute("LessMotion", nil)
	rest(C.Cooldown + 0.2)
	toBoard(ana, 0)
	toBoard(bia, 2)
	Wheel.Ask(ana)
	Wheel.Ask(bia)
	run(40, function() return #films > filmsBefore end)
	rest(0.5)
	local inScene = filming ~= nil
	r.midJump = Wheel.Jump(ana)
	rest(0.3)
	r.cut = { inScene, filming == nil }
	rest(0.8)
	r.beforeBreak = { Wheel.IsRiding(ana), Wheel.IsRiding(bia), at(ana).Y - UP > 25 }
	local realStep = WR.Step
	WR.Step = function() error("roda_check: erro de propósito") end
	run(1, function() return not Wheel.IsRiding(ana) and not Wheel.IsRiding(bia) end)
	WR.Step = realStep
	rest(0.4)
	r.broke = { not Wheel.IsRiding(ana), not Wheel.IsRiding(bia), marks(ana) + marks(bia), root(ana).Anchored or root(bia).Anchored, ana.Character.Humanoid.PlatformStand,
		root(ana):FindFirstChild("WheelFly") == nil, fromLeave(bia) }
	rest(C.Cooldown + 0.3)
	toBoard(bia, 2)
	local again = Wheel.Ask(bia)
	local _, sat = run(15, function() return bia.Character:GetAttribute("Wheel") ~= nil end)
	r.back = again and sat
	rest(C.HopTime + 0.2)
	bia.Character:SetAttribute("Knocked", true) -- derrubado na cabine: ela fica livre, e o corpo é do nocaute
	rest(0.3)
	r.knocked = { not Wheel.IsRiding(bia), marks(bia), root(bia).Anchored }
	bia.Character:SetAttribute("Knocked", false)
	root(bia).Anchored = false

	-----------------------------------------------------------------
	-- 8) de longe, a tela mexe na roda poucas vezes por segundo; de costas para ela, nenhuma
	-----------------------------------------------------------------
	measuring = false
	rest(3) -- a parada de embarque acaba, e a roda volta ao ritmo de vazia
	local function moves(seconds)
		local n, was, count = 0, rims[1][1].Position, 0
		run(seconds, function()
			count += 1
			if (rims[1][1].Position - was).Magnitude > 1e-5 then
				n += 1
				was = rims[1][1].Position
			end
			return false
		end)
		return n / seconds, count / seconds
	end
	camera.CFrame = CFrame.lookAt(hub.Position + Vector3.new(-50, 6, -30), hub.Position)
	r.near = { moves(1) }
	camera.CFrame = CFrame.lookAt(hub.Position + Vector3.new(-500, 6, -30), hub.Position)
	r.far = { moves(2) }
	camera.CFrame = CFrame.lookAt(hub.Position + Vector3.new(-200, 6, 0), hub.Position + Vector3.new(-900, 0, 0))
	r.behind = { moves(1) }
	r.end_ = { (parasols()), button() == nil, marks(ana) + marks(bia) }
end, function(e) return tostring(e) .. "\n" .. debug.traceback() end)
r.err = if ok then false else err
return HttpService:JSONEncode(out)
"""

OURS = ("[Wheel]", "[WheelRide]", "[FX]", "[Carry]", "[Combat]", "[Escape]")
ON_PURPOSE = "erro de propósito"


def check(result):
    lines, bad = [], 0
    r = result["r"]

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok or got is None else f" (veio {json.dumps(got, ensure_ascii=False)[:700]})"))

    def near(a, b, slack):
        return isinstance(a, (int, float)) and abs(a - b) <= slack

    if r.get("err"):
        row(False, "a cena não terminou: " + r["err"][:900])
    try:
        row(r["prompt"] and r["bound"], "o chamado SUBIR está no deck, e a tela liga", [r["prompt"], r["bound"]])
        row(near(r["idle"][1], 3, 0.01), "vazia, ela gira no ritmo de sempre (3 graus por segundo)", r["idle"])
        row(r["bag"] and len(r["refused"]) == 6 and all(v is True for v in r["refused"].values()),
            "não sobe: com malote ou com a polícia atrás (um aviso só); tonto, na base dos outros, na tirolesa ou de longe (sem aviso)", [r["bag"], r["refused"]])
        row(r["asks"] == [True, True, True, True, 1] and r["again"] == [False, "waiting"] and r["waited"] < 13, f"a fila: a primeira cabine chega em {r['waited']:.1f} s", [r["asks"], r["again"], r["waited"]])
        s = r["sat"]
        row(s[0] and s[1] and 1.5 < s[2] < 8 and s[3] and s[4] and s[5] < 0.6 and s[6] > 0.999, "sentou: o corpo na cabine de baixo, virado para a frente, na pose, e o chamado some para quem está nela", s)
        o = r["others"]
        row(not o["Give"] and o["Hit"] is False and o["Stamina"] == 100 and o["Unseen"] and o["Seen"] and r["early"],
            "sentado ele não pega malote, não leva golpe, a polícia não o vê, e embaixo o PULA! não faz nada", [o, r["early"]])
        row(len(r["podsOf"]) == 4 and [(a - b) % 12 for a, b in zip(r["podsOf"], r["podsOf"][1:])] == [1, 1, 1], f"cada um na sua cabine, uma atrás da outra ({r['boarding']:.0f} s para os quatro)", r["podsOf"])
        row(r["fell"] == [True, True, 0, 0, False, False], "quem cai ou sai do jogo no meio da subida fica solto na hora, e a cabine fica livre", r["fell"])
        w = r["worst"]
        row(w["frames"] > 500 and w["seat"] < 0.25 and w["cabin"] < 0.2 and w["rim"] < 0.05, f"a roda, as cabines e quem está nelas ficam no lugar da conta do servidor em {w['frames']} quadros", w)
        row(w["jerk"] < 0.25, "sem tranco: ninguém dá pulo entre dois quadros", w["jerk"])
        row(20 < w["lever"] < 40, "o siri empurra a alavanca quando ela corre", w["lever"])
        row(r["climb"] < 45 and r["topY"] > 36, f"lá em cima: {r['topY']:.0f} studs do chão", [r["climb"], r["topY"]])
        f = r["film"]
        row(near(f[0], 4.6, 0.3) and f[1] and near(f[2][4], 7.6, 0.6) and f[2][5] > 0.98 and f[3][4] > 40 and f[4] and f[5] and f[6] and r["quietFilm"] and r["noButton"],
            "a cena: 4,6 s, começa na cara de quem está sentado, acaba longe, sem nenhum botão por cima", [f, r["quietFilm"], r["noButton"]])
        row(r["showed"] < 1 and r["word"] and r["waits"] == [True, 1], "depois dela aparece o PULA!, e ele espera", [r["showed"], r["word"], r["waits"]])
        row(r["took"] < 0.5 and r["flying"] == [True, False, True], "apertou: solto da cabine, com o guarda-sol", [r["took"], r["flying"]])
        v = r["flight"]
        c = r["swing"]
        row(c[0] > 120 and 5 < c[1] < 90 and c[2] < 3, "a câmera dá a volta para trás dele em 0,8 s, sem corte", c)
        row(3.5 < v["secs"] < 6.5 and v["ahead"] > 120 and v["x"] > 110 and abs(v["side"]) < 3 and -0.2 < v["foot"] < 1.4 and near(v["speed"], 34, 0.1) and near(v["fall"], 9, 0.1),
            f"o voo: {v['secs']:.1f} s, {v['ahead']:.0f} studs pela frente da cabine, para a avenida e o lado da praça, a 34 por segundo e caindo 9, até o pé no chão", v)
        row(v["seen"] == 1 and v["grip"] < 0.01 and near(v["scale"], 1, 0.02), "o guarda-sol aberto, um só, nas mãos o voo todo", v)
        row(v["free"] and v["stands"] and v["clean"] and v["pose"] and v["button"] and v["prompt"] and v["shook"] == 1 and v["punched"] == 1 and r["dropped"],
            "pousou: de pé, sem nada preso no corpo, a pose acaba, o guarda-sol some e o chamado volta", [v, r["dropped"]])
        d = r["down"]
        row(d[0] and d[1] and d[2] == 0 and d[3] < 0.1 and near(d[4], 1.5, 0.1) and r["biaPose"] == 1, "quem não pula desce sentado e sai de pé no deck", [d, r["biaPose"]])
        row(r["second"] == [True, True] and r["calm"] == [True, True] and r["cutTo"] < 3,
            "com menos movimento não tem cena: o PULA! aparece direto, e a câmera muda de lado num corte só", [r["second"], r["calm"], r["cutTo"]])
        e = r["sea"]
        row(e["z"] > 20 and -2.5 < e["foot"] < 1.4 and e["quiet"] and e["free"], f"o botão de pulo do aparelho também vale; o direcional vira o voo para o mar, e {e['z']:.0f} studs mar adentro ele acaba na água, sem tremer a câmera", e)
        row(r["cheat"][0] == 0 and r["cheat"][1] and r["cheat"][2] < 0.1, "quem trapaceia no voo volta para o deck", r["cheat"])
        row(r["midJump"] and r["cut"] == [True, True], "quem pula no meio da cena não fica preso nela", [r["midJump"], r["cut"]])
        b = r["broke"]
        row(r["beforeBreak"] == [True, True, True] and b[:4] == [True, True, 0, False] and b[4] is False and b[5] and b[6] < 0.1 and r["back"],
            "se o servidor engasga com uma no ar e outra na cabine: as duas ficam livres (a da cabine, no deck), e a roda volta a levar gente", [r["beforeBreak"], b, r["back"]])
        row(r["knocked"] == [True, 0, True], "quem é derrubado na cabine sai dela, e o corpo fica com o nocaute", r["knocked"])
        row(r["near"][0] > 0.7 * r["near"][1] and 2 <= r["far"][0] <= 6 and r["behind"][0] == 0,
            f"de perto a roda anda em todo quadro ({r['near'][0]:.0f}/s), de longe {r['far'][0]:.0f} vezes por segundo, e fora da vista nenhuma", [r["near"], r["far"], r["behind"]])
        row(r["end_"] == [0, True, 0], "no fim não sobra nada no mapa nem na tela", r["end_"])
    except (KeyError, TypeError, IndexError) as e:
        row(False, f"faltou um resultado: {e!r}")
    errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)) and ON_PURPOSE not in x["text"]]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) " + "; ".join(f"{x['kind']}: {x['text'][:200]}" for x in errors[:5]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("da roda", script)])
    print("\n".join(lines))
    if over:
        return 1
    result = game_check.run_one("da roda", script, "240s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
