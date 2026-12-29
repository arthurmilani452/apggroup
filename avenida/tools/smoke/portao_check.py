#!/usr/bin/env python3
"""
Confere o portão das bases num servidor do Roblox de verdade: o dono chega, as folhas abrem antes de ele encostar, ele passa e elas fecham;
quem está dentro sai; o invasor fica de fora; o portão treme quando apanha, arromba com a vida zerada e fecha quando o servidor manda.

    python3 avenida/tools/smoke/portao_check.py                      # confere
    python3 avenida/tools/smoke/portao_check.py --dump portao.json   # também grava os números

Seis bases ao mesmo tempo, uma em cada terreno do lugar publicado: três minérios (Shared/LevelBook) com o modelo PortaoMinerio<n> e três com as folhas em
blocos. O PlotBuilder, o Invasion e os grupos de colisão do Plots são os de verdade (avenida/src), e a tela (GateFX, FX) também, com o que só
existe na tela de um jogador como dublê. As pessoas são de mentira (um corpo que anda em linha reta) e os modelos são dublês com os nomes e os
lugares das peças do Blender (models.json): a malha só existe depois do envio. O tempo de portão aberto é curto só neste teste. Não exercitado:
o desenho de verdade no Roblox, o som, a física de um personagem passando e como fica num celular.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import porta_check  # noqa: E402
import screens_check  # noqa: E402

NAMES = tuple(f"{kind}{n}" for kind in ("Muralha", "PortaoMinerio") for n in (1, 2, 8))
SERVER = ("Registry", "LateModels", "PlotBuilder", "Plots", "Invasion")
REAL_PLAYER = 'if typeof(attacker) ~= "Instance" or not attacker:IsA("Player") then'


def server_source(name, text):
    if name == "Invasion":  # o invasor daqui é de mentira; o laço de verdade chama o stepPlot a cada Tick
        text = screens_check.swap(text, REAL_PLAYER, 'if type(attacker) ~= "table" then', name)
        text = screens_check.swap(text, "\nreturn Invasion", "\nInvasion.Test = { Step = stepPlot }\nreturn Invasion", name)
    if name == "Plots":
        text = screens_check.swap(text, "\nreturn Plots", "\nPlots.Test = { Groups = registerGroups }\nreturn Plots", name)
    return text


def client_source(name):
    if name != "GateFX":
        return porta_check.client_source(name)
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in ("Players", "RunService"):
        text = screens_check.swap(text, f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)", name)
    text = screens_check.swap(text, "workspace.CurrentCamera", "_G.Tela.Camera", name)
    return screens_check.swap(text, 'require(script.Parent:WaitForChild("UIKit"))', "_G.Tela.UIKit", name)


def models():
    with open(porta_check.MODELS, encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    out = []
    for name in NAMES:
        parts = [f'{{ "{part}", {x}, {y}, {z} }}' for part, (x, y, z) in rows[name]["part_centers"].items()]
        out.append(f"{name} = {{ {', '.join(parts)} }}")
    return "local MODELS: any = { " + ", ".join(out) + " }"


BODY = r"""
local PhysicsService = game:GetService("PhysicsService")
local Config = require(Shared.Config)
local CASES = {
	{ name = "madeira", level = 1, model = true }, { name = "pedra", level = 2, model = true }, { name = "diamante", level = 8, model = true },
	{ name = "madeira em blocos", level = 1 }, { name = "pedra em blocos", level = 2 }, { name = "ferro em blocos", level = 3 },
}
local LevelRules = require(Shared.LevelRules)
for _, c in CASES do c.farm = require(Shared.LevelBook).Ores[c.level].From end -- o nível da base em que o minério chega
r.cases = {}
local ok, err = pcall(function()
	local S, Inv, Groups = Config.FX.Gate, Config.Invasion, Config.Plots.Groups
	Config.Gate.OpenFor = 4 -- só neste teste: o portão arrombado fecha logo
	local function double(name)
		local m = Instance.new("Model")
		m.Name = name
		for _, row in MODELS[name] do
			local p = Instance.new("Part")
			p.Name, p.Size, p.Anchored = row[1], Vector3.one * 0.4, true
			p.CFrame = CFrame.new(100, 50, 20) * CFrame.Angles(0, 1, 0) * CFrame.new(row[2], row[3], row[4]) -- onde o asset chega
			p.Parent = m
		end
		return m
	end
	local folder = Instance.new("Folder")
	folder.Name = "Models3D"
	folder.Parent = ReplicatedStorage
	local plots = {}
	for _, p in Workspace.Plots:GetChildren() do plots[p:GetAttribute("Index")] = p end

	local everyone, profiles, ownerOf = {}, {}, {}
	local function person(id, group)
		local body = Instance.new("Model")
		local root = Instance.new("Part")
		root.Name, root.Anchored, root.CFrame, root.CollisionGroup, root.Parent = "HumanoidRootPart", true, CFrame.new(0, 900, 0), group, body
		body.Parent = Workspace
		local one = { UserId = id, DisplayName = "P" .. id, Parent = true, Character = body }
		table.insert(everyone, one)
		return one, root
	end
	local notices = {}
	local Registry = require(GameFolder.Registry)
	Registry.Data = { Get = function(p) return profiles[p] end, PlayTimeNow = function() return 1e6 end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Remotes = {
		Effect = { FireAllClients = function() end }, Alarm = { FireClient = function() end },
		NotifyPlayer = function(_, key) table.insert(notices, key) end,
	}
	local Builder, Invasion, Plots = require(GameFolder.PlotBuilder), require(GameFolder.Invasion), require(GameFolder.Plots)
	Plots.Test.Groups()
	Registry.Plots = { Models = function() return plots end, OwnerOf = function(plot) return ownerOf[plot] end, HolderOf = function(plot) return ownerOf[plot] end, IsInside = function() return true end, SetSignAttributes = function() end }

	-- a tela
	local function signal()
		local s = { list = {} }
		function s:Connect(fn) s.list[fn] = true return { Disconnect = function() s.list[fn] = nil end } end
		function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
		return s
	end
	local less = false
	local middle = { CFrame = CFrame.new(0, 6, 0) } -- o meio da praça: as bases todas por perto
	_G.Tela = {
		Players = { LocalPlayer = { GetAttribute = function() return nil end }, GetPlayers = function() return everyone end }, RunService = { PreRender = signal() },
		Camera = middle, UIKit = { lessMotion = function() return less end },
	}
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local GateFX, Near = require(Client.GateFX), require(Client.BaseNear)
	local fxFolder = require(Client.FX).Folder()

	-- a base de cada caso
	local function build(c)
		if c.built then c.built:Destroy() end
		c.built = Builder.Build(c.plot, c.index, profiles[c.owner].Data)
		c.built.Parent = c.plot
		Invasion.ApplyVisuals(c.index)
		c.gate = c.built.Gate
		c.frame = c.gate.CFrame * CFrame.new(0, -c.gate.Size.Y / 2, 0)
		c.pieces = { FolhaE = {}, FolhaD = {}, Cadeado = {}, Argola = {} }
		c.clear = {}
		for _, d in c.gate:GetDescendants() do
			if d:IsA("BasePart") then
				local kind = d:GetAttribute("Leaf") or string.match(d.Name, "^(%a+)_") or ""
				kind = ({ PertoE = "FolhaE", PertoD = "FolhaD" })[kind] or (string.gsub(kind, "^Perto", ""))
				if c.pieces[kind] then table.insert(c.pieces[kind], { part = d, rel = c.frame:ToObjectSpace(d.CFrame) }) end
				c.clear[d] = d.Transparency
			end
		end
	end
	for i, c in CASES do
		c.index, c.plot = i, plots[i]
		c.owner, c.ownerRoot = person(i, Groups.Owner .. i)
		c.thief, c.thiefRoot = person(100 + i, "Default")
		c.guest, c.guestRoot = person(200 + i, Groups.Exit .. i)
		ownerOf[c.plot] = c.owner
		c.plot:SetAttribute("Owner", i)
		profiles[c.owner] = { Data = { House = 1, Fence = c.level, Farm = c.farm, Pistons = { Ferro = 1 }, Vault = 100, Stats = {} } }
		if not c.model then build(c) end
	end
	for name in MODELS do double(name).Parent = folder end -- as bases em blocos nasceram antes dos modelos
	for _, c in CASES do if c.model then build(c) end end

	-- onde estão as folhas agora, pelas peças de verdade: quantos graus cada uma girou, quanto a E tombou
	local function moved(c, kind)
		local piece = c.pieces[kind][1]
		return c.frame:Inverse() * piece.part.CFrame * piece.rel:Inverse()
	end
	local function leaves(c)
		local e, d = moved(c, "FolhaE"), moved(c, "FolhaD")
		local _, ye = e:ToEulerAnglesYXZ()
		local _, yd = d:ToEulerAnglesYXZ()
		return math.deg(ye), -math.deg(yd), math.deg(math.acos(math.clamp(e.YVector.Y, -1, 1)))
	end
	local function off(c) -- quanto a peça mais longe está fora do lugar do desenho
		local worst = 0
		for _, list in c.pieces do
			for _, piece in list do
				local now = c.frame:ToObjectSpace(piece.part.CFrame)
				worst = math.max(worst, (now.Position - piece.rel.Position).Magnitude, (now.XVector - piece.rel.XVector).Magnitude, (now.YVector - piece.rel.YVector).Magnitude)
			end
		end
		return worst
	end
	local function lock(c)
		local sum = Vector3.zero
		for _, piece in c.pieces.Cadeado do sum += c.frame:ToObjectSpace(piece.part.CFrame).Position end
		return sum / #c.pieces.Cadeado
	end
	-- a menor distância, no chão, de um ponto até as duas folhas
	local function gap(c, x, z)
		local e, d = leaves(c)
		local best = math.huge
		for s, a in { [-1] = e, [1] = d } do
			local t = math.rad(a)
			local hx, hz = s * S.Hinge, 0
			local dx, dz = -s * math.cos(t), -math.sin(t)
			local along = math.clamp((x - hx) * dx + (z - hz) * dz, 0, 3.75)
			best = math.min(best, math.sqrt((hx + dx * along - x) ^ 2 + (hz + dz * along - z) ^ 2))
		end
		return best
	end
	local function ray(c) -- um tiro da rua para o quintal, na altura do peito: para em quê?
		local hit = Workspace:Raycast((c.frame * CFrame.new(1.2, 2, 7)).Position, c.frame:VectorToWorldSpace(Vector3.new(0, 0, -12)))
		return if not hit then "nada" elseif hit.Instance == c.gate then "portao" elseif hit.Instance:IsDescendantOf(c.gate) then "folha" else hit.Instance.Name
	end

	-- os sons, na conta do portão mais perto
	fxFolder.ChildAdded:Connect(function(p)
		task.defer(function() -- o som entra na peça depois dela
			local s = p:FindFirstChildOfClass("Sound")
			if s then
				local best, bestAt = nil, 40
				for _, c in CASES do
					local far = (p.Position - c.frame.Position).Magnitude
					if far < bestAt then best, bestAt = c, far end
				end
				if best then table.insert(best.sounds, { s.SoundId, s.PlaybackSpeed }) end
			end
		end)
	end)
	for _, c in CASES do c.sounds = {} end

	-- o relógio do jogo: a tela a cada quadro, o Invasion a cada Tick
	task.spawn(GateFX.Start)
	local running, frames = true, 0
	task.spawn(function()
		local lastStep, last = 0, os.clock()
		while running do
			local now = Workspace:GetServerTimeNow()
			if now - lastStep >= Inv.Tick then
				lastStep = now
				for i in CASES do Invasion.Test.Step(i, now, Inv.Tick) end
			end
			local clock = os.clock()
			_G.Tela.RunService.PreRender:Fire(clock - last)
			last = clock
			frames += 1
			task.wait()
		end
	end)
	local function watch(seconds, fn)
		local from = os.clock()
		while os.clock() - from < seconds do
			task.wait()
			if fn(os.clock() - from) then return true end
		end
		return false
	end
	local AWAY = CFrame.new(0, 900, 0)
	-- alguém anda em linha reta (x fixo, de z a z) e a folga até as folhas é medida a cada quadro
	local function walk(c, root, x, from, to, speed)
		local way, seen = if to > from then 1 else -1, { clear = math.huge, open = 0, at = 0 }
		root.CFrame = c.frame * CFrame.new(x, 3, from)
		task.wait(0.1) -- (a tela vê a pessoa parada ali antes de ela sair correndo)
		root.AssemblyLinearVelocity = c.frame:VectorToWorldSpace(Vector3.new(0, 0, way * speed))
		seen.speed = root.AssemblyLinearVelocity.Magnitude
		watch(20, function(t)
			local z = from + way * math.min(t * speed, math.abs(to - from))
			root.CFrame = c.frame * CFrame.new(x, 3, z)
			local e, d = leaves(c)
			if math.max(math.abs(e), math.abs(d)) > 3 and seen.at == 0 then seen.at = math.abs(z) end -- a que distância começou a abrir
			seen.open = math.max(seen.open, math.min(math.abs(e), math.abs(d)))
			if math.abs(z) < 6 then seen.clear = math.min(seen.clear, gap(c, x, z)) end
			return z == to
		end)
		root.AssemblyLinearVelocity = Vector3.zero
		return seen
	end
	local function shut(c, limit) -- quanto demora até tudo voltar ao lugar do desenho e parar ali
		local from, since = os.clock(), nil
		local done = watch(limit, function()
			since = if off(c) < 0.004 then since or os.clock() else nil
			return since ~= nil and os.clock() - since > 0.4
		end)
		return if done and since then since - from else -1
	end

	local function scene(c)
		local n = { name = c.name, level = c.level, pieces = {} }
		r.cases[c.index] = n
		for kind, list in c.pieces do n.pieces[kind] = #list end
		n.model = c.gate:FindFirstChild("PortaoMinerio" .. c.level) ~= nil and c.built.Fence:FindFirstChild("Muralha" .. c.level) ~= nil
		n.old = 0 -- enfeite que o nível ainda não deu
		for _, root in { c.built.Fence, c.gate } do
			for _, d in root:GetDescendants() do if d:IsA("BasePart") and not LevelRules.Keeps(d.Name, 1, false) then n.old += 1 end end
		end
		task.wait(0.5)
		n.first = { off(c), c.gate.CanCollide, #c.sounds, ray(c) }

		-- 1) o invasor chega, encosta e espera: nada se mexe
		local seen = walk(c, c.thiefRoot, 0.5, 24, 1.6, 16)
		watch(0.8, function() local e, d = leaves(c) seen.open = math.max(seen.open, math.abs(e), math.abs(d)) end)
		n.invader = { seen.open, off(c), c.gate.CanCollide, #c.sounds, seen.speed }
		c.thiefRoot.CFrame = AWAY

		-- 2) o dono entra andando, e sai correndo
		seen = walk(c, c.ownerRoot, 0, 26, -17, 16)
		n.enter = { seen.at, seen.open, seen.clear, shut(c, 3), #c.sounds, c.gate.CanCollide }
		table.clear(c.sounds)
		seen = walk(c, c.ownerRoot, 1.6, -26, 26, 44)
		n.leave = { seen.at, seen.open, seen.clear, shut(c, 3), #c.sounds }
		c.ownerRoot.CFrame = AWAY

		-- 3) quem estava dentro (grupo de saída) vai embora
		seen = walk(c, c.guestRoot, -1, -22, 16, 16)
		n.guest = { seen.at, seen.open, seen.clear, shut(c, 3) }
		c.guestRoot.CFrame = AWAY

		-- 4) apanha: treme e segura
		table.clear(c.sounds)
		c.thiefRoot.CFrame = c.frame * CFrame.new(0, 3, 3)
		local max = c.gate:GetAttribute("MaxHP")
		Invasion.DamageGate(c.index, max * 0.15, c.thief)
		local shake = 0
		watch(0.7, function() local e, d = leaves(c) shake = math.max(shake, math.abs(e), math.abs(d)) end)
		local e, d = leaves(c)
		n.hit = { shake, e, d, c.gate:GetAttribute("HP") / max, c.gate.CanCollide, c.gate:GetAttribute("Open") }

		-- 5) a vida zera: escancara, uma folha torta, o cadeado no chão da rua; nada some
		Invasion.DamageGate(c.index, 1e9, c.thief)
		local since = os.clock()
		n.passage = { c.gate:GetAttribute("Open"), c.gate.CanCollide, c.gate.CanQuery, ray(c) }
		local top, low, fast = 0, math.huge, -1
		watch(2.4, function(t)
			local a, b = leaves(c)
			top = math.max(top, lock(c).Y)
			low = math.min(low, lock(c).Y)
			if fast < 0 and math.min(a, b) > 50 then fast = t end
		end)
		local a, b, tilt = leaves(c)
		local at = lock(c)
		local faded = 0
		for part, alpha in c.clear do if part.Transparency ~= alpha then faded += 1 end end
		n.burst = { a, b, tilt, at.X, at.Y, at.Z, top, low, faded, fast, #c.sounds }
		if c.index == 1 then -- a base melhorada com o portão arrombado: o novo já nasce arrombado, calado
			table.clear(c.sounds)
			build(c)
			task.wait(0.7)
			local x, y, z = leaves(c)
			n.rebuilt = { x, y, z, #c.sounds, c.gate.CanCollide }
		end
		c.thiefRoot.CFrame = AWAY

		-- 6) o servidor fecha: a vida volta cheia e tudo volta ao lugar
		watch(Config.Gate.OpenFor + 2, function() return c.gate:GetAttribute("Open") == false end)
		n.closed = { os.clock() - since, c.gate.CanCollide, c.gate:GetAttribute("HP") / max, shut(c, 4), c.gate.Transparency }
		n.done = true
	end
	local waiting = #CASES
	for _, c in CASES do
		task.spawn(function()
			local fine, why = xpcall(scene, debug.traceback, c)
			if not fine then table.insert(out.logs, { kind = "MessageError", text = "[portao_check] " .. c.name .. ": " .. string.sub(tostring(why), 1, 400) }) end
			waiting -= 1
		end)
	end
	local began = os.clock()
	while waiting > 0 and os.clock() - began < 70 do task.wait(0.1) end

	-- 7) "menos movimento" e longe: direto para o fim, sem som
	local c = CASES[3]
	local function steps(fn) -- quantos quadros pegaram a folha no meio do caminho
		local between = 0
		table.clear(c.sounds)
		fn()
		watch(1, function() local _, d = leaves(c) if math.abs(d) > 1 and math.abs(d) < Config.PlotLook.GateLeaf.Stop[3] - 1 then between += 1 end end)
		return between
	end
	less = true
	local between = steps(function()
		c.ownerRoot.CFrame = c.frame * CFrame.new(0, 3, 5)
		c.ownerRoot.AssemblyLinearVelocity = c.frame:VectorToWorldSpace(Vector3.new(0, 0, -16))
	end)
	r.less = { between, (leaves(c)), #c.sounds }
	c.ownerRoot.CFrame, c.ownerRoot.AssemblyLinearVelocity = AWAY, Vector3.zero
	task.wait(0.4)
	table.insert(r.less, off(c))
	less = false
	_G.Tela.Camera = { CFrame = CFrame.new(0, 6, 0) + Vector3.new(0, 2000, 0) }
	task.wait(0.3)
	between = steps(function() Invasion.DamageGate(c.index, 1e9, c.thief) end)
	local e, d = leaves(c)
	r.far = { between, e, d, #c.sounds }
	_G.Tela.Camera = middle

	-- de longe, o miúdo do modelo some da tela, e volta
	local function hidden(at)
		Near.Scan(c.frame * Vector3.new(0, 6, at))
		local small, rest = 0, 0
		for _, d in c.gate:GetDescendants() do
			if d:IsA("BasePart") and d.LocalTransparencyModifier > 0 then
				if string.sub(d.Name, 1, 5) == "Perto" then small += 1 else rest += 1 end
			end
		end
		return small, rest
	end
	local gone, wrong = hidden(Config.FX.Near.Far + 40)
	r.near = { gone, wrong, (hidden(20)) }
	r.stops, r.tilts = Config.PlotLook.GateLeaf.Stop, Config.FX.Gate.Tilt

	-- 8) a passagem é do servidor: o grupo do dono e o de quem sai atravessam a peça do portão, os outros não
	r.groups = {}
	for i in CASES do
		local gate = CASES[i].gate.CollisionGroup
		table.insert(r.groups, { PhysicsService:CollisionGroupsAreCollidable(Groups.Owner .. i, gate), PhysicsService:CollisionGroupsAreCollidable(Groups.Exit .. i, gate),
			PhysicsService:CollisionGroupsAreCollidable("Default", gate), PhysicsService:CollisionGroupsAreCollidable(Groups.Owner .. (i % #CASES + 1), gate) })
	end
	running = false
	r.fps = frames / (os.clock() - began)
	r.alarm = table.find(notices, "GATE_ALARM") ~= nil
end)
if not ok then r.err = tostring(err) end
local function round(v)
	if type(v) == "number" then return if v ~= v or math.abs(v) == math.huge then -999 else math.floor(v * 1000 + 0.5) / 1000 end
	if type(v) == "table" then local t = {} for k, x in v do t[k] = round(x) end return t end
	return v
end
out.r = round(r)
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, server_source(n, t)) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in ("FX", "GateFX", "BaseNear")]),
        models(), museum_check.HEAD, BODY,
    ])


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"o portão roda sem erro {get('err') or ''}")
    stops, tilts = get("stops") or [0] * 3, get("tilts") or [0] * 3  # os do Config: o batente e o tombo de cada cercado
    cases = get("cases") or []
    row(len(cases) == 6 and all(c.get("done") for c in cases), f"as seis bases chegaram ao fim ({[c.get('name') for c in cases if not c.get('done')]} ficaram no meio)")
    for c in cases:
        who, stop, tilt = c["name"], stops[min(c["level"], len(stops)) - 1], tilts[min(c["level"], len(tilts)) - 1]  # (o último vale do Ferro em diante)
        p = c.get("pieces") or {}
        row(c.get("model") == ("blocos" not in who) and c.get("old") == 0 and p.get("FolhaE", 0) >= 2 and p.get("FolhaD", 0) >= 2 and p.get("Cadeado", 0) > 0
            and p.get("Argola", 0) > 0, f"{who}: as duas folhas, o cadeado e a argola na peça Gate, sem enfeite de nível que ainda não chegou ({p})")
        f = c.get("first") or [9, False, 9, ""]
        row(f[0] < 0.001 and f[1] is True and f[2] == 0 and f[3] == "portao", f"{who}: nasce fechado, no lugar do desenho, e segura o tiro ({f})")
        i = c.get("invader") or [9, 9, False, 9, 0]
        row(i[0] < 0.01 and i[1] < 0.001 and i[2] is True and i[3] == 0 and abs(i[4] - 16) < 0.1, f"{who}: invasor chega e encosta, nada se mexe ({i})")
        e = c.get("enter") or [0] * 6
        row(e[0] > 6 and abs(e[1] - stop) < 0.5 and e[2] > 1.3 and 0 < e[3] < 2.5 and e[4] == 6 and e[5] is True,
            f"{who}: o dono entra andando: começa a abrir a {e[0]:.1f} studs, vai até {e[1]:.0f} graus, a folha passa a {e[2]:.1f} studs dele, fecha sozinho "
            f"({e[3]:.1f} s depois de ele chegar lá dentro), {e[4]:.0f} sons; a passagem continua do servidor")
        v = c.get("leave") or [0] * 5
        row(v[0] > 9 and v[1] > stop * 0.9 and v[2] > 1 and 0 < v[3] < 2.5 and v[4] == 6, f"{who}: sai correndo: abre a {v[0]:.1f} studs, a folha passa a {v[2]:.1f} studs, fecha ({v})")
        g = c.get("guest") or [0] * 4
        row(g[0] > 6 and abs(g[1] - stop) < 0.5 and g[2] > 1.2 and 0 < g[3] < 2.5, f"{who}: quem estava dentro sai, e o portão fecha atrás ({g})")
        h = c.get("hit") or [0, 9, 9, 0, False, True]
        row(1.5 < h[0] < 8 and 0.3 < h[1] < 1.5 and abs(h[1] - h[2]) < 0.01 and abs(h[3] - 0.85) < 0.02 and h[4] is True and not h[5],
            f"{who}: apanha: treme até {h[0]:.1f} graus, cede {h[1]:.1f} e segura (vida em {h[3]:.0%})")
        s = c.get("passage") or [False, True, True, "portao"]
        row(s[0] is True and s[1] is False and s[2] is False and s[3] not in ("portao", "folha"), f"{who}: vida zerada: o servidor abre a passagem na hora, e o tiro passa ({s})")
        b = c.get("burst") or [0] * 11
        row(abs(b[0] - 66) < 3 and abs(b[1] - stop) < 0.5 and abs(b[2] - tilt) < 0.6 and 0 < b[9] < 0.4,
            f"{who}: escancara em {b[9]:.2f} s; a folha esquerda para torta ({b[0]:.0f} graus, tombada {b[2]:.1f}), a direita em {b[1]:.0f}")
        row(b[5] > 3 and 0.05 < b[4] < 0.8 and b[6] > b[4] + 1.5 and b[7] > 0 and b[8] == 0 and b[10] >= 3,
            f"{who}: o cadeado voa a {b[6]:.1f} studs de altura e para na rua, a {b[5]:.1f} studs do portão; nada fica transparente ({b[8]:.0f}); {b[10]:.0f} sons")
        d = c.get("closed") or [0, False, 0, -1, 0]
        row(3.5 < d[0] < 6 and d[1] is True and d[2] == 1 and 0 < d[3] < 3 and d[4] == 1,
            f"{who}: o servidor fecha ({d[0]:.1f} s), vida cheia, e a folha torta e o cadeado voltam ao lugar em {d[3]:.1f} s")
        n = c.get("rebuilt")
        if n:
            row(abs(n[0] - 66) < 3 and abs(n[1] - stop) < 0.5 and n[2] > 3 and n[3] == 0 and n[4] is False, f"{who}: base refeita com o portão arrombado: já nasce arrombado, calado ({n})")
    x = get("less") or [9, 0, 9, 9]
    row(x[0] == 0 and abs(x[1] - 88) < 0.1 and x[2] == 0 and x[3] < 0.001, f"com menos movimento abre e fecha direto, sem som ({x})")
    f = get("far") or [9, 0, 0, 9]
    row(f[0] == 0 and abs(f[1] - 66) < 3 and abs(f[2] - 88) < 0.1 and f[3] == 0, f"longe também ({f})")
    n = get("near") or [0, 9, 9]
    row(n[0] >= 4 and n[1] == 0 and n[2] == 0, f"de longe o miúdo do portão (cadeado, parafusos, olhos) sai da tela e as folhas ficam ({n})")
    groups = get("groups") or []
    row(len(groups) == 6 and all(g == [False, False, True, True] for g in groups), "a passagem é do servidor: só o dono e quem está saindo atravessam a peça do portão fechado")
    row(get("alarm") is True, "o aviso de portão apanhando continua chegando ao dono")
    errors = [q["text"][:260] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[GateFX|\[Invasion|\[PlotBuilder|\[Plots|\[portao", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    lines.append(f"       ({get('fps')} quadros por segundo no servidor de teste)")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do portão", script, "150s")
    if result is None:
        return 1
    lines, bad = check(result)
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    print("\n".join(lines))
    total = sum(line.startswith(("ok", "FALHOU")) for line in lines)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
