#!/usr/bin/env python3
"""
Confere a porta da casa e as travas (os pistões) num servidor do Roblox de verdade: um ladrão encaixa os decodificadores, as travas soltam uma
por uma na tela, a porta escancara, e no fim tudo fecha e volta para o lugar do desenho. É a porta com Config.Home.On = false; com a casa por
dentro ela fica fechada, e quem confere é o casa_check.py.

    python3 avenida/tools/smoke/porta_check.py                    # confere
    python3 avenida/tools/smoke/porta_check.py --dump porta.json  # também grava os quadros da animação (as fotos de estudo usam)

O Invasion e o PlotBuilder são os de verdade (avenida/src), num terreno do lugar publicado, com o dono e o ladrão de mentira; o DoorFX e o
BaseNear também, com o que só existe na tela de um jogador como dublê. Os modelos são dublês com os nomes e os lugares das peças dos modelos do
Blender (models.json): a malha só existe depois do envio. Não exercitado: o desenho de verdade no Roblox, o som, e como fica num celular.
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

MODELS = os.path.join(os.path.dirname(game_check.SRC), "art", "blender", "out", "models.json")
NAMES = ("Porta", "TravaFerro", "TravaAco", "TravaBlindado", "TravaVazia")
SERVER = ("Registry", "PlotBuilder", "Invasion")


def server_source(name, text):
    if name == "Invasion":  # o prompt só dispara com um jogador de verdade: as mesmas funções, chamadas pelo teste
        text = screens_check.swap(text, "\nreturn Invasion", "\nInvasion.Test = { Began = holdBegan, Trigger = onDoorTriggered, Step = stepPlot }\nreturn Invasion", name)
    return text


def client_source(name):
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in ("Players", "RunService"):
        text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
    if name != "FX":
        text = screens_check.swap(text, "workspace.CurrentCamera", "_G.Tela.Camera", name)
    if name == "DoorFX":
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("UIKit"))', "_G.Tela.UIKit", name)
    if name == "FX":  # aqui só entram o vapor e os sons, que não usam estes três
        for other in ("BodyAnim", "UIKit", "Juice"):
            text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{other}"))', "({} :: any)", name)
    return text


def models():
    """Os cinco modelos, só com o que o jogo procura: o nome de cada peça e o lugar dela no frame do modelo."""
    with open(MODELS, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for name in NAMES:
        parts = [f'{{ "{part}", {x}, {y}, {z} }}' for part, (x, y, z) in rows[name]["part_centers"].items()]
        out.append(f"{name} = {{ {', '.join(parts)} }}")
    return "local MODELS: any = { " + ", ".join(out) + " }"


BODY = r"""
local Config = require(Shared.Config)
local ok, err = pcall(function()
	local Inv, S, P = Config.Invasion, Config.FX.Door, Config.PlotLook.Piston
	Inv.OpenFor = 3 -- só neste teste: a porta fecha logo
	Config.Home.On = false -- a porta que gira é a de quem não tem a casa por dentro (com ela a porta não abre: casa_check.py)
	-- os modelos (dublês) e o terreno 1 do lugar publicado, vazio
	local folder = Instance.new("Folder")
	folder.Name = "Models3D"
	for name, rows in MODELS do
		local m = Instance.new("Model")
		m.Name = name
		for _, row in rows do
			local p = Instance.new("Part")
			p.Name, p.Size, p.Anchored = row[1], Vector3.one * 0.4, true
			p.CFrame = CFrame.new(100, 50, 20) * CFrame.Angles(0, 1, 0) * CFrame.new(row[2], row[3], row[4]) -- onde o asset chega
			p.Parent = m
		end
		m.Parent = folder
	end
	folder.Parent = ReplicatedStorage
	local plot = nil
	for _, p in Workspace.Plots:GetChildren() do if p:GetAttribute("Index") == 1 then plot = p end end
	local function person(id, at)
		local body = Instance.new("Model")
		local root = Instance.new("Part")
		root.Name, root.Anchored, root.CFrame, root.Parent = "HumanoidRootPart", true, at, body
		body.Parent = Workspace
		return { UserId = id, DisplayName = "P" .. id, Parent = true, Character = body }, root
	end
	local owner = person(1, CFrame.new(0, 500, 0))
	local thief, thiefRoot = person(2, CFrame.new(0, 500, 0))
	local profiles = {
		[owner] = { Data = { House = 3, Fence = 0, Farm = 1, Pistons = { Ferro = 1, Aco = 1, Blindado = 1 }, Vault = 1000 } },
		[thief] = { Data = { House = 1, Fence = 0, Farm = 1, Pistons = {}, Decoders = { Comum = 0, Raro = 9, Epico = 9 }, Stats = {} } },
	}
	local effects, notices = {}, {}
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function(p) return profiles[p] end, PlayTimeNow = function() return 1e6 end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Remotes = {
		Effect = { FireAllClients = function(_, name, _, extra) table.insert(effects, name .. (if extra and extra.stop then " para" else "")) end },
		Alarm = { FireClient = function() end }, NotifyPlayer = function(_, key) table.insert(notices, key) end,
	}
	Registry.Plots = { Models = function() return { plot } end, OwnerOf = function() return owner end, HolderOf = function() return owner end, IsInside = function() return true end, SetSignAttributes = function() end }
	local Builder, Invasion = require(GameFolder.PlotBuilder), require(GameFolder.Invasion)

	-- a tela
	local function signal()
		local s = { list = {} }
		function s:Connect(fn) s.list[fn] = true return { Disconnect = function() s.list[fn] = nil end } end
		function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
		return s
	end
	local flags, less = {}, false
	_G.Tela = {
		Players = { LocalPlayer = { GetAttribute = function(_, k) return flags[k] end } }, RunService = { PreRender = signal() }, Camera = nil,
		UIKit = { lessMotion = function() return less end },
	}
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local DoorFX, Near = require(Client.DoorFX), require(Client.BaseNear)
	local fxFolder = require(Client.FX).Folder()

	local built, frame
	local locks -- por vaga: { frame, haste, volante, luz e o lugar de cada um no desenho }
	local function part(skin, start) for _, p in skin:GetDescendants() do if p:IsA("BasePart") and string.sub(p.Name, 1, #start) == start then return p end end return nil end
	local function build()
		if built then built:Destroy() end
		built = Builder.Build(plot, 1, profiles[owner].Data)
		built.Parent = plot
		Invasion.ApplyVisuals(1)
		locks = {}
		for _, skin in built:GetChildren() do
			local k = skin:GetAttribute("Slot")
			if k then
				local l = { id = skin:GetAttribute("PistonId"), frame = skin.WorldPivot, rod = part(skin, "Haste_"), wheel = part(skin, "Valvula_"), light = part(skin, "Luz_") }
				for _, row in MODELS[skin.Name] do
					if row[1] == l.rod.Name then l.rodHome = Vector3.new(row[2], row[3], row[4]) end
					if row[1] == l.wheel.Name then l.wheelHome = Vector3.new(row[2], row[3], row[4]) end
				end
				locks[k] = l
			end
		end
		frame = built.Porta.WorldPivot
	end
	build()
	local door = built.Door
	local atDoor = door.CFrame * CFrame.new(0, 0, 4)
	thiefRoot.CFrame = atDoor
	_G.Tela.Camera = { CFrame = frame * CFrame.new(0, 2, 14) }

	-- o que a tela mostra agora: quanto cada haste recolheu (0 a 1), o giro do volante, o tremido, a luz e o ângulo da porta
	local knob = part(built.Porta, "Ouro_FFC83D")
	local knobHome = frame:ToObjectSpace(knob.CFrame)
	local function look()
		local now = { t = 0, locks = {}, puffs = {} }
		for k, l in locks do
			local p = l.frame:PointToObjectSpace(l.rod.Position) - l.rodHome
			local turn = l.frame:ToObjectSpace(l.wheel.CFrame)
			local _, _, z = turn:ToEulerAnglesXYZ()
			now.locks[k] = { id = l.id, out = -p.X / P.Pull, jolt = math.abs(p.Y), turn = z, light = l.light.Color:ToHex(), on = l.light.Material == Enum.Material.Neon }
		end
		local rel = frame:ToObjectSpace(knob.CFrame)
		local _, y, _ = rel:ToEulerAnglesYXZ()
		now.swing = math.deg(y)
		for _, p in fxFolder:GetChildren() do
			if p.Name == "FxPuff" then
				local e = p:FindFirstChildOfClass("ParticleEmitter")
				local at, to = frame:PointToObjectSpace(p.Position), frame:VectorToObjectSpace(p.CFrame.LookVector)
				table.insert(now.puffs, { at = { at.X, at.Y, at.Z }, to = { to.X, to.Y, to.Z }, age = os.clock() - (p:GetAttribute("Born") or os.clock()), life = e.Lifetime.Max, rise = e.Acceleration.Y > 0, glow = e.LightEmission })
			end
		end
		return now
	end
	fxFolder.ChildAdded:Connect(function(p) p:SetAttribute("Born", os.clock()) end)
	local sounds = {}
	fxFolder.ChildAdded:Connect(function(p)
		local born = os.clock()
		task.defer(function() -- o som entra na peça depois dela
			local s = p:FindFirstChildOfClass("Sound")
			if s then table.insert(sounds, { at = born, id = s.SoundId, pitch = s.PlaybackSpeed }) end
		end)
	end)
	-- o relógio do jogo: a tela a cada quadro, o Invasion a cada Tick
	task.spawn(DoorFX.Start)
	local lastStep = 0
	local function tick()
		local now = Workspace:GetServerTimeNow()
		if now - lastStep >= Inv.Tick then lastStep = now Invasion.Test.Step(1, now, Inv.Tick) end
		_G.Tela.RunService.PreRender:Fire(1 / 60)
		task.wait()
	end
	local function during(seconds, fn) local from = os.clock() while os.clock() - from < seconds do tick() if fn and fn() then return true end end return false end
	local function plug() Invasion.Test.Began(thief, "Door1") task.wait(Inv.HoldDoor * 0.9) Invasion.Test.Trigger(1, thief) end
	during(0.4)

	-- 1) trancada: como no desenho, com as luzes verdes
	local function drawn() -- o quanto alguma peça está fora do lugar do desenho
		local worst = 0
		for _, l in locks do
			-- (o volante para em qualquer ângulo: o meio do desenho dele não cai bem em cima do eixo, e anda essa diferença)
			local wheel = (l.frame:PointToObjectSpace(l.wheel.Position) - l.wheelHome).Magnitude
			worst = math.max(worst, (l.frame:PointToObjectSpace(l.rod.Position) - l.rodHome).Magnitude, if wheel < 0.08 then 0 else wheel)
		end
		return math.max(worst, (frame:ToObjectSpace(knob.CFrame).Position - knobHome.Position).Magnitude)
	end
	local first = look()
	r.slots = #locks
	r.ids = {} for k = 1, #locks do r.ids[k] = locks[k].id end
	r.closed = { drawn(), first.locks[1].light, first.locks[3].light, first.locks[2].on, built:GetAttribute("DoorOpen"), built:GetAttribute("LocksOut"), #sounds }

	-- 2) o ladrão encaixa o decodificador e as travas vão soltando; a cada quadro, o que a tela mostra
	local film = {}
	local zero = os.clock()
	local function record()
		local now = look()
		now.t = os.clock() - zero
		now.sent, now.busy, now.open = built:GetAttribute("LocksOut"), built:GetAttribute("LocksBusy"), built:GetAttribute("DoorOpen")
		table.insert(film, now)
		return now
	end
	plug()
	zero = os.clock()
	local again = false
	local opened = during(16, function()
		local now = record()
		if not again and not now.busy and not now.open and now.t > 1 then again = true zero -= 0 plug() end -- o segundo decodificador
		return now.open and now.swing > 84.9 and math.abs(now.swing - Inv.DoorSwing) < 0.05 and #film > 10 and film[#film - 5].swing == now.swing
	end)
	r.opened = opened
	-- a primeira vez que cada haste passou de 5% e de 95%, e o maior tremido e giro antes de soltar
	r.rods = {}
	for k = 1, #locks do
		local a, b, jolt, spun, blink, still = nil, nil, 0, false, {}, 0
		for i, now in film do
			local l = now.locks[k]
			if l.out > 0.05 and not a then a = now.t end
			if l.out > 0.95 and not b then b = now.t end
			if not a then
				if now.busy and now.sent == #locks - k then jolt = math.max(jolt, l.jolt) blink[l.light .. (if l.on then " acesa" else " apagada")] = true spun = spun or math.abs(l.turn) > 0.3 else still = math.max(still, l.jolt) end
			end
		end
		local list = {} for name in blink do table.insert(list, name) end table.sort(list)
		local last = film[#film].locks[k]
		r.rods[k] = { a or -1, b or -1, jolt, spun, list, still, last.out, last.light }
	end
	local doorAt, most = nil, 0
	for _, now in film do
		if now.swing > 2 and not doorAt then doorAt = now.t end
		most = math.max(most, now.swing)
	end
	r.door = { doorAt or -1, most, film[#film].swing }
	-- a peça que segura as pessoas (do servidor) termina no mesmo lugar que o desenho
	local target = frame * CFrame.new(-2, 0, 0) * CFrame.Angles(0, math.rad(Inv.DoorSwing), 0) * CFrame.new(2, 0, 0)
	r.hitbox = { (door.CFrame.Position - target.Position).Magnitude, door.CanCollide, door.Transparency }
	r.sounds = {} for _, s in sounds do table.insert(r.sounds, { s.at - zero, s.id, s.pitch }) end
	r.effects, r.notices = effects, notices

	-- 3) fechou: a porta bate e as travas entram de baixo para cima; tudo no lugar do desenho, as luzes verdes de novo
	table.clear(sounds)
	local back = {}
	local since = nil
	during(Inv.OpenFor + 3, function()
		local now = look()
		if not built:GetAttribute("DoorOpen") then
			since = since or os.clock()
			for k, l in now.locks do if l.out < 0.02 and not back[k] then back[k] = os.clock() - since end end
			if now.swing < 0.05 and not back.door then back.door = os.clock() - since end
			return os.clock() - since > 1.6
		end
		return false
	end)
	r.back = { back.door or -1, back[1] or -1, back[2] or -1, back[3] or -1 }
	r.shut = { drawn(), look().locks[1].light, door.CanCollide, #sounds }

	-- 4) o ladrão desiste no meio: as que já tinham soltado batem de volta
	plug()
	during(3.4)
	local mid = look()
	r.midway = { mid.locks[3].out, mid.locks[2].out, mid.locks[1].out, built:GetAttribute("LocksOut") }
	thiefRoot.CFrame = CFrame.new(0, 500, 0)
	during(1.2)
	r.gaveUp = { drawn(), built:GetAttribute("LocksOut"), built:GetAttribute("LocksBusy"), look().locks[3].light }
	thiefRoot.CFrame = atDoor

	-- 5) ir e voltar, "menos movimento" e longe: vai direto para o fim, sem vapor e sem som; nada anda aos poucos
	table.clear(sounds)
	less = true
	plug()
	local between = 0
	during(4.4, function() for _, l in look().locks do if l.out > 0.02 and l.out < 0.98 then between += 1 end end return false end)
	r.less = { between, look().locks[3].out, #sounds }
	thiefRoot.CFrame = CFrame.new(0, 500, 0)
	during(0.5)
	less = false
	_G.Tela.Camera = { CFrame = frame * CFrame.new(0, 2, S.Far + 60) }
	thiefRoot.CFrame = atDoor
	plug()
	during(2)
	r.far = { look().locks[3].out, #sounds }
	Near.Scan(frame * Vector3.new(0, 2, Config.FX.Near.Far + 60))
	local gone = { locks[1].rod.LocalTransparencyModifier, part(built.Porta, "Cor_").LocalTransparencyModifier }
	Near.Scan(frame * Vector3.new(0, 2, 10))
	r.near = { gone[1], gone[2], locks[1].rod.LocalTransparencyModifier }
	_G.Tela.Camera = { CFrame = frame * CFrame.new(0, 2, 14) }

	-- 6) a base é refeita com a porta aberta: a nova já nasce aberta, sem repetir a festa
	during(8, function() if not built:GetAttribute("LocksBusy") and not built:GetAttribute("DoorOpen") then plug() end return built:GetAttribute("DoorOpen") == true end)
	during(0.9)
	table.clear(sounds)
	build()
	knob, door = part(built.Porta, "Ouro_FFC83D"), built.Door
	during(0.5)
	local reborn = look()
	r.rebuilt = { reborn.swing, reborn.locks[1].out, reborn.locks[3].out, #sounds, door.CanCollide }
	during(Inv.OpenFor + 2.2)
	r.after = { drawn(), look().locks[2].light }

	-- 7) sem trava nenhuma: a casa fica aberta, com os encaixes vazios
	profiles[owner].Data.Pistons = {}
	build()
	knob = part(built.Porta, "Ouro_FFC83D")
	during(0.5)
	local empty = 0
	for _, c in built:GetChildren() do if c.Name == "TravaVazia" then empty += 1 end end
	r.none = { look().swing, empty, #locks, built:FindFirstChild("Locks") == nil }
	-- a cor da porta é a da casa
	local c3 = part(built.Porta, "Cor_").Color
	local want = Config.PlotLook.House[3].Door
	r.paint = { math.round(c3.R * 255), math.round(c3.G * 255), math.round(c3.B * 255), want[1], want[2], want[3] }
	out.film = film
end)
if not ok then r.err = tostring(err) end
-- a volta tem limite de tamanho: um quadro a cada 0,05 s, com três casas
local short, last = {}, -1
for _, now in out.film or {} do
	if now.t - last >= 0.05 then last = now.t table.insert(short, now) end
end
local function round(v)
	if type(v) == "number" then return math.floor(v * 1000 + 0.5) / 1000 end
	if type(v) == "table" then local t = {} for k, x in v do t[k] = round(x) end return t end
	return v
end
out.film = round(short)
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, server_source(n, t)) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in ("FX", "DoorFX", "BaseNear")]),
        models(), museum_check.HEAD, BODY,
    ])


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(a, b, eps=0.02):
        return a is not None and abs(a - b) <= eps

    row(not get("err"), f"a porta roda sem erro {get('err') or ''}")
    row(get("slots") == 3 and get("ids") == ["Blindado", "Aco", "Ferro"], f"uma trava por vaga, a mais forte embaixo ({get('ids')})")
    c = get("closed") or [9] * 7
    row(c[0] < 0.001 and c[1] == c[2] == "3cff6e" and c[3] is True and c[4] is False and c[5] == 0 and c[6] == 0, f"trancada: tudo no lugar do desenho, luz verde, sem som ({c})")
    rods = get("rods") or []
    if len(rods) == 3:
        starts = [r[0] for r in rods]
        row(0 < starts[2] < starts[1] < starts[0], f"soltam uma por uma, de cima para baixo ({starts[2]:.2f} s, {starts[1]:.2f} s, {starts[0]:.2f} s)")
        row(all(0.2 < r[1] - r[0] < 0.8 for r in rods), f"cada haste recolhe de uma vez, sem pular ({[round(r[1] - r[0], 2) for r in rods]} s)")
        row(all(0.005 < r[2] < 0.06 and r[3] for r in rods), f"enquanto o decodificador força, a trava treme e o volante gira ({[round(r[2], 3) for r in rods]})")
        row(all(len(r[4]) >= 2 and any("apagada" in x for x in r[4]) for r in rods), f"e a luz dela pisca ({rods[2][4]})")
        row(all(r[5] < 0.001 for r in rods), f"as outras esperam paradas ({[r[5] for r in rods]})")
        row(all(near(r[6], 1, 0.001) and r[7] == "ff463c" for r in rods), f"no fim, todas recolhidas inteiras e com a luz vermelha ({[r[6] for r in rods]})")
        door = get("door") or [0, 0, 0]
        row(rods[0][0] < door[0] < rods[0][1] + 0.5 and door[0] > rods[0][0] + 0.1, f"a porta só começa a abrir com a última haste quase toda para dentro (haste {rods[0][0]:.2f} a {rods[0][1]:.2f} s, porta {door[0]:.2f} s)")
        row(get("opened") and door[1] > 88 and near(door[2], 85, 0.1), f"ela escancara, passa do ponto e assenta em 85 graus (máximo {door[1]:.1f}, no fim {door[2]:.1f})")
    else:
        row(False, f"as três travas ({rods})")
    h = get("hitbox") or [9, True, 0]
    row(h[0] < 0.05 and h[1] is False and h[2] == 1, f"a peça que segura as pessoas termina no mesmo lugar, sem colisão, invisível ({h})")
    s = get("sounds") or []
    row(len(s) == 4 and len({x[1] for x in s}) == 2 and len({round(x[2], 3) for x in s[:3]}) == 3, f"um som de pistão por trava, cada um num tom, e o da porta ({[(round(x[0], 2), round(x[2], 2)) for x in s]})")
    row("Pistons" not in (get("effects") or []) and (get("effects") or []).count("Decoder") >= 1, f"o servidor não repete o vapor antigo ({get('effects')})")
    row("DOOR_OPENED" in (get("notices") or []) and "DOOR_BROKEN" in (get("notices") or []), "os avisos de porta aberta continuam")
    b = get("back") or [-1] * 4
    row(0 < b[0] < 0.6 and b[0] < b[1] < b[2] < b[3] < 1.5, f"fechou: a porta bate e as travas entram uma a uma ({[round(x, 2) for x in b]})")
    d = get("shut") or [9, "", False, 0]
    row(d[0] < 0.002 and d[1] == "3cff6e" and d[2] is True and d[3] == 4, f"e tudo volta ao lugar do desenho, com a porta segurando de novo ({d})")
    m = get("midway") or [0] * 4
    row(near(m[0], 1) and m[2] < 0.01 and m[3] >= 1, f"no meio do trabalho, só as de cima soltas ({m})")
    g = get("gaveUp") or [9, 9, True, ""]
    row(g[0] < 0.002 and g[1] == 0 and g[2] is False and g[3] == "3cff6e", f"o ladrão foi embora: as que soltaram batem de volta ({g})")
    x = get("less") or [9, 0, 9]
    row(x[0] == 0 and near(x[1], 1) and x[2] == 0, f"com menos movimento vai direto, sem vapor nem som ({x})")
    f = get("far") or [0, 9]
    row(near(f[0], 1) and f[1] == 0, f"longe também ({f})")
    row(get("near") == [1, 0, 0], f"de longe as travas somem da tela e a porta fica ({get('near')})")
    e = get("rebuilt") or [0, 0, 0, 9, True]
    row(near(e[0], 85, 0.1) and near(e[1], 1) and near(e[2], 1) and e[3] == 0 and e[4] is False, f"base refeita com a porta aberta: já nasce aberta ({e})")
    a = get("after") or [9, ""]
    row(a[0] < 0.002 and a[1] == "3cff6e", f"e fecha no lugar certo ({a})")
    n = get("none") or [0, 0, 9, False]
    row(near(n[0], 85, 0.1) and n[1] == 3 and n[2] == 0 and n[3] is True, f"sem trava: a porta fica aberta e os três encaixes vazios ({n})")
    p = get("paint") or [0, 0, 0, 1, 1, 1]
    row(all(abs(p[i] - p[i + 3]) <= 1 for i in range(3)), f"a porta tem a cor da casa ({p})")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[DoorFX|\[BaseNear|\[Invasion|\[PlotBuilder", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("da porta", script, "120s")
    if result is None:
        return 1
    lines, bad = check(result)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"film": result.get("film", []), "r": result["r"]}, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
