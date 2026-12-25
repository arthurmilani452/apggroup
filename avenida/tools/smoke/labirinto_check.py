#!/usr/bin/env python3
"""
Confere o Jardim da Madame (o labirinto do Bairro Nobre) e o policial que se perde lá dentro num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/labirinto_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/labirinto_check.py --cru      # e mostra os números
    python3 avenida/tools/smoke/labirinto_check.py --script   # só imprime o script

O lugar publicado pode ainda não ter o labirinto: o check monta nele o Model Labirinto do lugar MONTADO (place/), com os atributos, o Centro e as peças
que seguram, no lugar e no tamanho de verdade, num terreno livre. Os módulos do jogo são os desta cópia, com os sistemas do police_check e o Maze. A
física não roda na Luau Execution: o MOTOR do check leva cada policial pela reta do Humanoid.WalkToPoint na WalkSpeed dele, e a cada passo um raio
confere se ele não atravessou uma cerca. As pessoas são falsas e andam por conta do check. Não exercitado: o corpo de um jogador de verdade raspando na
cerca, o celular e o desenho do "?" na tela.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "preview"))

import export  # noqa: E402  (o leitor de atributos do .rbxlx)
import game_check  # noqa: E402
import pocas_check  # noqa: E402
import police_check  # noqa: E402
import police_moves_check as moves  # noqa: E402
import screens_check  # noqa: E402

TURN = ("X", "Y", "Z", *(f"R{i}{j}" for i in range(3) for j in range(3)))
RUNS = 6  # fugas inteiras, com os dois policiais


def maze():
    """O Labirinto do lugar montado, em Luau: os atributos, o Centro e as peças que colidem ({ cframe, tamanho, redonda })."""
    def props(item):
        return {p.get("name"): p for p in item.find("Properties")}

    def kid(item, name):
        return next(k for k in item.findall("Item") if props(k)["Name"].text == name)

    def cframe(item):
        return "CFrame.new(" + ", ".join(props(item)["CFrame"].find(k).text for k in TURN) + ")"

    model = kid(kid(kid(ET.parse(moves.PLACE).getroot(), "Workspace"), "Map"), "Labirinto")
    solids = []
    for part in model.iter("Item"):
        p = props(part)
        if part.get("class") == "Part" and ("CanCollide" not in p or p["CanCollide"].text == "true"):
            size = ", ".join(next(v for k, v in p.items() if k.lower() == "size").find(k).text for k in "XYZ")
            round_ = "true" if "shape" in p and p["shape"].text == "2" else "false"
            solids.append(f"{{ {cframe(part)}, Vector3.new({size}), {round_} }}")
    attrs = ", ".join(f"{k} = {json.dumps(v)}" for k, v in export.attributes(props(model)).items())
    talls = []  # as âncoras e as passagens, que a tela (MazeFX) lê: { nome, modelo, cframe da Anchor, a Passagem }
    for holder in model.findall("Item"):
        name = export.attributes(props(holder)).get("Model3D")
        if name:
            gate = next((k for k in holder.findall("Item") if props(k)["Name"].text == "Passagem"), None)
            box = "nil" if gate is None else f"{{ {cframe(gate)}, Vector3.new({', '.join(next(v for k, v in props(gate).items() if k.lower() == 'size').find(k).text for k in 'XYZ')}) }}"
            talls.append(f"{{ {json.dumps(props(holder)['Name'].text)}, {json.dumps(name)}, {cframe(kid(holder, 'Anchor'))}, {box} }}")
    return (f"local MAZE = {{ center = {cframe(kid(model, 'Centro'))}, attrs = {{ {attrs} }}, solids = {{ {', '.join(solids)} }}, "
            f"talls = {{ {', '.join(talls)} }} }}")


def mazefx():
    """O MazeFX com o que só existe na tela de um jogador trocado por dublê (_G.Tela)."""
    text = game_check.read(os.path.join(screens_check.CLIENT, "MazeFX.luau"))
    for real, fake in (('game:GetService("Players")', "(_G.Tela.Players :: any)"), ('game:GetService("RunService")', "(_G.Tela.RunService :: any)"),
                       ("game:IsLoaded()", "true"), ("Workspace.CurrentCamera", "_G.Tela.Camera"), ('Workspace:WaitForChild("Map", 30)', "_G.Tela.Map")):
        text = screens_check.swap(text, real, fake, "MazeFX")
    return text


def build_script():
    wanted = police_check.systems() + ["Maze"]
    sources = police_check.game_sources() + [(n, t) for n, t in game_check.modules(game_check.GAME) if n == "Maze"]
    head = police_check.BODY[:police_check.BODY.index("-- 1) os policiais nascem em threads")]
    people = moves.BODY[moves.BODY.index("local people = {}"):moves.BODY.index("-- o motor:")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        f"local SYSTEMS = {{ {', '.join(json.dumps(s) for s in wanted)} }}",
        f"local RUNS = {RUNS}",
        "local CLIENT_SOURCES = " + game_check.lua_list([("FX", pocas_check.client_source("FX")), ("MazeFX", mazefx())]),
        maze(), PLACE_IT, head, BODY.replace("--[[PESSOAS]]", people),
    ])


# o labirinto no mapa publicado: o terreno (e a frente dele) livre do que segura e, nele, as peças de verdade
PLACE_IT = r"""
do
	local map = workspace:FindFirstChild("Map")
	local old = map:FindFirstChild("Labirinto")
	if old then old:Destroy() end
	for _, part in workspace:GetPartBoundsInBox(MAZE.center * CFrame.new(0, 9.7, 20), Vector3.new(69, 18, 109)) do
		part.CanCollide, part.CanQuery = false, false
	end
	local model = Instance.new("Model")
	model.Name = "Labirinto"
	for key, value in MAZE.attrs do model:SetAttribute(key, value) end
	local center = Instance.new("Part")
	center.Name, center.Anchored, center.CanCollide, center.CanQuery, center.Transparency = "Centro", true, false, false, 1
	center.CFrame, center.Size, center.Parent = MAZE.center, Vector3.one, model
	for _, s in MAZE.solids do
		local part = Instance.new("Part")
		part.Name, part.Anchored, part.Size, part.CFrame = "Solido", true, s[2], s[1]
		if s[3] then part.Shape = Enum.PartType.Cylinder end
		part.Parent = model
	end
	model.Parent = map
end
"""

BODY = r"""
local began = os.clock()
local Rules = require(Shared.MazeRules)
local M = Config.Maze
local model = Workspace.Map.Labirinto
local frame = model.Centro.CFrame
local maze = Rules.Read(model:GetAttribute("Grade"), model:GetAttribute("Passo"), model:GetAttribute("Grossa"), model:GetAttribute("Estatua"))
r.maze = { solids = #MAZE.solids, cells = maze.N, exits = #maze.Exits, loaded = Registry.Maze.Inside(frame.Position), out = Registry.Maze.Inside(frame.Position + Vector3.new(0, 0, 90)) }
local folder = Workspace:FindFirstChild("Police")
local function list(zone)
	local res = {}
	for _, m in if folder then folder:GetChildren() else {} do
		if m:IsA("Model") and m:GetAttribute("IsPolice") == true and m:GetAttribute("Zone") == zone then table.insert(res, m) end
	end
	table.sort(res, function(a, b) return a.Name < b.Name end)
	return res
end
waitFor(function() return #list(5) >= P.PerZone[5] end, 25)
local cops = list(5)
r.cops = #cops

local noop = { Connect = function() return { Disconnect = function() end } end }
local asks = {}
local rec = { FireClient = function() end, FireAllClients = function(_, kind, data)
	if kind == "PoliceMove" and data.Move == "Mood" and data.Kind == P.Moods.Lost then
		table.insert(asks, { at = os.clock(), model = data.Model, sure = data.Sure == true, text = data.Text })
	end
end }
Registry.Remotes = { Event = rec, Effect = rec, Alarm = rec, Notify = rec, State = rec, NotifyPlayer = function() end, NotifyAll = function() end }
Registry.Analytics = { Log = function() end }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = function() end, Push = function() end, RefreshSpeed = function() end }

--[[PESSOAS]]
local HIGH = cops[1].HumanoidRootPart.Position.Y
local function world(u, w) local p = frame:PointToWorldSpace(Vector3.new(u, 0, w)) return Vector3.new(p.X, HIGH, p.Z) end
local function flat(pos) local p = frame:PointToObjectSpace(pos) return p.X, p.Z end
local function cell(row, col) return (row + 1) * maze.Side + col + 2 end
local function mid(row, col) return world(Rules.Center(maze, cell(row, col))) end
local only = RaycastParams.new()
only.FilterType = Enum.RaycastFilterType.Include
only.FilterDescendantsInstances = { model }
local function hedge(a, b) return Workspace:Raycast(a, b - a, only) ~= nil end

---------------------------------------------------------------------
-- 1) o desenho e as peças que seguram dizem a mesma coisa, e cabe gente correndo
---------------------------------------------------------------------
do
	local z = { pairs = 0, open = 0, shut = 0, tight = {}, steps = 0, leaf = 0 }
	r.fit = z
	local rng = Random.new(25)
	while z.pairs < 1500 do
		local u1, w1 = rng:NextNumber(-maze.Half - 6, maze.Half + 6), rng:NextNumber(-maze.Half - 6, maze.Half + 6)
		local u2, w2 = u1 + rng:NextNumber(-25, 25), w1 + rng:NextNumber(-25, 25)
		if not Rules.Blocked(maze, u1, w1, u1, w1, 0.5) and not Rules.Blocked(maze, u2, w2, u2, w2, 0.5) then
			z.pairs += 1
			local a, b = world(u1, w1), world(u2, w2)
			local sees, hit = Registry.Maze.Clear(a, b), hedge(a, b)
			local leaf = false -- passa por uma cerca falsa? (nela nada segura)
			for _, wall in maze.Walls do
				if wall.False and Rules.Blocked({ Walls = { wall }, Half = maze.Half, Thick = maze.Thick }, u1, w1, u2, w2) then leaf = true end
			end
			if leaf then
				z.leaf += 1
				if sees then z.open += 1 end
			elseif sees and hit then z.open += 1 elseif not sees and not hit then z.shut += 1 end
		end
	end
	-- uma pessoa (2 de largura) com 1 stud de folga de cada lado, de cela em cela e pelos arcos; e pela cerca falsa, que não segura ninguém
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { model }
	local function walk(a, b, tag)
		for k = 0, 10 do
			z.steps += 1
			for _, part in Workspace:GetPartBoundsInBox(CFrame.new(a:Lerp(b, k / 10)) * frame.Rotation * CFrame.new(0, 3 - HIGH, 0), Vector3.new(4, 4.6, 4), params) do
				if part.CanCollide and #z.tight < 6 then table.insert(z.tight, tag .. " " .. tostring(part.Size)) end
			end
		end
	end
	for a, others in maze.Open do
		for _, b in others do
			local u1, w1 = Rules.Center(maze, a)
			local u2, w2 = Rules.Center(maze, b)
			if a < b and (Rules.Inside(maze, u1, w1) or Rules.Inside(maze, u2, w2)) then walk(world(u1, w1), world(u2, w2), a .. "-" .. b) end
		end
	end
	for _, wall in maze.Walls do
		if wall.False then
			local u, w, wide = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2, wall.U1 - wall.U0 > wall.W1 - wall.W0
			walk(world(if wide then u else u - 5, if wide then w - 5 else w), world(if wide then u else u + 5, if wide then w + 5 else w), "falsa")
		end
	end
	local size = cops[1]:GetExtentsSize()
	z.cop = { size.X, size.Y, size.Z }
end

---------------------------------------------------------------------
-- O motor: cada policial solto anda para o WalkToPoint na velocidade dele; a cada passo, um raio e a conta conferem se cruzou uma cerca
---------------------------------------------------------------------
local dt, running = 0, true
local cross = { ray = 0, rule = 0, steps = 0, where = {} }
r.cross = cross
task.spawn(function()
	while running do
		dt = task.wait()
		for _, m in cops do
			local root, hum = m:FindFirstChild("HumanoidRootPart"), m:FindFirstChildOfClass("Humanoid")
			if root and hum and not root.Anchored then
				local d = hum.WalkToPoint - root.Position
				d = Vector3.new(d.X, 0, d.Z)
				if hum.WalkToPoint.Magnitude > 1 and d.Magnitude > 0.3 then
					local from = root.Position
					local at = from + d.Unit * math.min(d.Magnitude, hum.WalkSpeed * dt)
					local u1, w1 = flat(from)
					local u2, w2 = flat(at)
					cross.steps += 1
					if hedge(from, at) then cross.ray += 1 end
					if Rules.Blocked(maze, u1, w1, u2, w2, 0.5) then
						cross.rule += 1
						if #cross.where < 5 then table.insert(cross.where, { math.round(u1 * 10) / 10, math.round(w1 * 10) / 10, math.round(u2 * 10) / 10, math.round(w2 * 10) / 10, tostring(m:GetAttribute("Act")) }) end
					end
					root.CFrame = CFrame.lookAt(at, at + d.Unit)
				end
			end
		end
	end
end)
local function place(m, pos)
	m.HumanoidRootPart.Anchored = false
	m:PivotTo(CFrame.new(pos))
	m.Humanoid:MoveTo(pos)
end
local FAR = world(0, 60) + Vector3.new(0, 0, 130) -- o outro policial, longe desta cena
local function park(m) m:PivotTo(CFrame.new(FAR)) m.HumanoidRootPart.Anchored = true end
local function chasing(m) return m:GetAttribute("Chasing") == true end
local function breath(p) return p.Character:GetAttribute("Stamina") end
local BAG = { Kind = "shop", Amount = 300, ShopId = "Pastelaria" }

---------------------------------------------------------------------
-- 2) vê: corre atrás e bate. Perde de vista: vai até onde viu, "?", anda em voltas, desiste e sai do labirinto
---------------------------------------------------------------------
local function lost()
	local z = {}
	r.lost = z
	local m = cops[1]
	park(cops[2])
	place(m, mid(0, 3))
	local who = fake("Labirinto_Some", mid(0, 5), BAG)
	z.sees = waitFor(function() return chasing(m) end, 4)
	z.hits = waitFor(function() return breath(who) < 1e6 end, 6)
	z.chased = who.attrs.Chased == true
	local last = posOf(who)
	local before, n0, t0 = breath(who), #asks, os.clock()
	put(who, mid(5, 0)) -- sumiu, longe
	local slow, moved = 0, 0
	local reached = nil
	while (chasing(m) or who.attrs.Chased) and os.clock() - t0 < 14 do
		task.wait()
		if not reached and #asks > n0 then
			reached = (m.HumanoidRootPart.Position - last).Magnitude
			z.askAt = os.clock() - t0
		end
		if reached and m.Humanoid.WalkSpeed < PR.Speed(5) * 0.8 then slow += dt end
	end
	z.reached, z.slow, z.quitAt = reached, slow, os.clock() - t0
	z.asks, z.sure, z.text = #asks - n0, true, false
	for i = n0 + 1, #asks do
		z.sure = z.sure and asks[i].sure
		z.text = z.text or asks[i].text ~= nil
	end
	z.unhurt = breath(who) == before
	z.pant = waitFor(function() return m:GetAttribute("Act") == "Pant" end, 1)
	-- volta para a rua sem ninguém: sai pelos arcos
	local t1 = os.clock()
	z.home = waitFor(function() return not Registry.Maze.Inside(m.HumanoidRootPart.Position) end, 22)
	z.homeIn = os.clock() - t1
	z.again = who.attrs.Chased == true
	leave(who)
end

---------------------------------------------------------------------
-- 3) a cerca falsa: do outro lado dela ele não vê, não vai e não bate; no meio das folhas, sim
---------------------------------------------------------------------
local function leaves()
	local z = {}
	r.leaves = z
	local m = cops[1]
	park(cops[2])
	local wall
	for _, one in maze.Walls do
		if one.False and (wall == nil or one.U0 > wall.U0) then wall = one end
	end
	local u, w = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2
	place(m, world(u, w + 2.6))
	local who = fake("Labirinto_Folhas", world(u, w - 2.6), BAG)
	local until_ = os.clock() + 3
	z.blind = true
	while os.clock() < until_ do
		place(m, world(u, w + 2.6)) -- sem ninguém à vista ele voltaria para a ronda: fica ali, colado nas folhas
		task.wait()
		if chasing(m) or who.attrs.Chased then z.blind = false end
	end
	z.safe = breath(who) == 1e6
	z.gap = 5.2
	place(m, world(u, w + 5))
	put(who, world(u, w))
	z.seen = waitFor(function() return chasing(m) end, 4)
	z.hit = waitFor(function() return breath(who) < 1e6 end, 5)
	-- e de novo do outro lado: ele procura a volta, não atravessa
	local before, c0 = breath(who), cross.rule
	put(who, world(u, w - 2.6))
	task.wait(2)
	z.after = breath(who) == before and cross.rule == c0
	leave(who)
end

---------------------------------------------------------------------
-- 4) fugas inteiras, com os dois policiais, o bote e o cassetete de verdade: quem foge entra pelo arco da frente sem saber o caminho
---------------------------------------------------------------------
local function run(seed, pace, trick)
	local rng = Random.new(seed)
	local z = { pace = pace, trick = trick, hits = 0, dives = 0, asks = #asks }
	table.insert(r.runs, z)
	local u0 = Rules.Center(maze, cell(0, 3))
	place(cops[1], world(u0 + rng:NextNumber(-3, 3), maze.Half + 15))
	place(cops[2], world(u0 + rng:NextNumber(-3, 3), maze.Half + 23))
	local who = fake("Labirinto_Fuga" .. seed, world(u0, maze.Half + 1), BAG)
	who.Character:SetAttribute("Stamina", 100)
	local here, came, goal = cell(-1, 3), nil, cell(0, 3)
	local t0, wasIn, air, seenLost = os.clock(), false, {}, 0
	while os.clock() - t0 < 32 do
		task.wait()
		local now = os.clock() - t0
		local p = posOf(who)
		local u, w = flat(p)
		local gu, gw = Rules.Center(maze, goal)
		if (Vector3.new(gu, 0, gw) - Vector3.new(u, 0, w)).Magnitude < 3.5 then
			came, here = here, goal
			local options = table.clone(maze.Open[here])
			local magic = nil
			if trick then
				for _, wall in maze.Walls do
					local cu, cw = (wall.U0 + wall.U1) / 2, (wall.W0 + wall.W1) / 2
					if wall.False and math.abs(cu - gu) + math.abs(cw - gw) < maze.Pitch / 2 + 0.1 then
						magic = Rules.Cell(maze, gu + (cu - gu) * 2, gw + (cw - gw) * 2)
						table.insert(options, magic)
					end
				end
			end
			local best, score = came, -1e9
			for _, other in options do
				local ou, ow = Rules.Center(maze, other)
				if Rules.Inside(maze, ou, ow) and other ~= came then
					local s = rng:NextNumber()
					local seen, closer = false, false
					for _, m in cops do
						local cu, cw = flat(m.HumanoidRootPart.Position)
						seen = seen or Rules.Sees(maze, cu, cw, ou, ow)
						closer = closer or (Rules.Sees(maze, cu, cw, ou, ow) and (Vector2.new(ou, ow) - Vector2.new(cu, cw)).Magnitude < (Vector2.new(gu, gw) - Vector2.new(cu, cw)).Magnitude)
					end
					s += if other == magic then 2 elseif not seen then 0.5 elseif closer then -2 else 0
					if s > score then best, score = other, s end
				end
			end
			goal = best
			gu, gw = Rules.Center(maze, goal)
		end
		local tu, tw
		if trick and Rules.Blocked(maze, u, w, gu, gw) then
			local mu, mw = Rules.Center(maze, here)
			tu, tw = (mu + gu) / 2 + (gu - mu) * 0.3, (mw + gw) / 2 + (gw - mw) * 0.3
		else
			tu, tw = Rules.Way(maze, u, w, gu, gw, 1)
		end
		local d = Vector2.new(tu - u, tw - w)
		local slow = who.Character:GetAttribute("Pace") or 1 -- tropeçou no bote (ou escapou dele por pouco)
		if d.Magnitude > 1e-3 then
			d = d.Unit * math.min(d.Magnitude, pace * slow * dt)
			put(who, world(u + d.X, w + d.Y))
		end
		for _, m in cops do
			local act = m:GetAttribute("Act")
			if act == "Fly" and air[m] ~= m:GetAttribute("ActAt") then
				air[m] = m:GetAttribute("ActAt")
				z.dives += 1
			end
		end
		if who.Character:GetAttribute("Knocked") == true then
			z.caught = now
			break
		end
		wasIn = wasIn or who.attrs.Chased == true
		if wasIn and not who.attrs.Chased then
			seenLost += dt
			if seenLost > 0.5 then z.gone = now break end
		else
			seenLost = 0
		end
	end
	z.breath = breath(who)
	z.asks = #asks - z.asks
	leave(who)
	task.wait(0.3)
end

---------------------------------------------------------------------
-- 5) a tela (o MazeFX e o FX do jogo, com um jogador e um relógio de mentira): o que fica entre a câmera e a pessoa clareia e volta; a cerca falsa balança
---------------------------------------------------------------------
local function screen()
	local z = { faded = {}, passes = {} }
	r.screen = z
	local mine, hooks = {}, {}
	local beat = { Connect = function(_, fn) hooks[fn] = true return { Disconnect = function() hooks[fn] = nil end } end, Wait = function() return task.wait() end }
	local camera = { CFrame = CFrame.new() }
	_G.Tela = {
		Players = { LocalPlayer = { UserId = 1, GetAttribute = function(_, k) return mine[k] end }, GetPlayers = function() return {} end, GetPlayerFromCharacter = function() return nil end },
		RunService = { Heartbeat = beat, RenderStepped = beat, PreRender = beat }, UIKit = { Colors = { Dark = Color3.new() } }, Camera = camera,
	}
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local copy = Instance.new("Model")
	_G.Tela.Map = { FindFirstChild = function(_, name) return if name == "Labirinto" then copy else nil end }
	model.Centro:Clone().Parent = copy
	for key, value in MAZE.attrs do copy:SetAttribute(key, value) end
	local function piece(name, at, size, alpha, parent)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.CanQuery, p.Transparency, p.CFrame, p.Size, p.Parent = name, true, false, false, alpha, at, size, parent
		return p
	end
	for _, t in MAZE.talls do
		local holder, look = Instance.new("Model"), Instance.new("Model")
		holder.Name, look.Name = t[1], "Model3D"
		holder:SetAttribute("Model3D", t[2])
		piece("Anchor", t[3], Vector3.one, 1, holder)
		piece("Folha", t[3] * CFrame.new(0, 3.1, 0), Vector3.new(4, 6.2, 2.4), 0, look)
		look.Parent = holder
		if t[4] then piece("Passagem", t[4][1], t[4][2], 1, holder) end
		holder.Parent = copy
	end
	copy.Parent = workspace
	local FX, MazeFX = require(Client.FX), require(Client.MazeFX)
	z.load = MazeFX.Load(copy)
	local who = fake("Labirinto_Tela", mid(5, 1), nil)
	local here
	local function eye(du, dy, dw) return frame:PointToWorldSpace(frame:PointToObjectSpace(here) + Vector3.new(du, dy, dw)) end
	local function faded()
		local list = {}
		for _, holder in copy:GetChildren() do
			local leaf = holder:FindFirstChild("Folha", true)
			if leaf and leaf.LocalTransparencyModifier > 0 then table.insert(list, holder:GetAttribute("Model3D") .. " " .. math.round(leaf.LocalTransparencyModifier * 100) / 100) end
		end
		table.sort(list)
		return list
	end
	-- a câmera do Roblox fica 12,5 studs atrás e, de fábrica, uns 20 graus acima
	local function look(name, at, du, dy, dw)
		here = at
		put(who, at)
		for _ = 1, 30 do MazeFX.Step(1 / 30, who.Character, eye(du, dy, dw), { who.Character }) end
		z.faded[name] = faded()
	end
	look("front", mid(5, 1), 0, 5.8, 11.7)
	look("along", mid(5, 1), -11.7, 5.8, 0)
	look("back", mid(5, 1), 0, 5.8, -11.7)
	look("arch", mid(0, 3), 0, 9.5, 10)
	look("high", mid(5, 1), 0, 11.5, 6)
	-- passa pela cerca falsa: normal, com menos movimento e com gráficos leves
	for _, mode in { "Normal", "LessMotion", "LowGfx" } do
		mine = { [mode] = true }
		for _, t in MAZE.talls do
			if t[4] then
				local holder
				for _, h in copy:GetChildren() do
					if h:GetAttribute("Model3D") == t[2] and (h.Anchor.Position - t[3].Position).Magnitude < 0.1 then holder = h end
				end
				local leaf, thin, long = holder:FindFirstChild("Folha", true), Vector3.zAxis, Vector3.xAxis
				if t[4][2].Z > t[4][2].X then thin, long = long, thin end
				local rest = leaf.CFrame
				local one = { mode = mode, side = 0, long = 0, leaves = 0 }
				FX.Folder():ClearAllChildren()
				local t0 = os.clock()
				while os.clock() - t0 < 1 do
					local k = math.min(1, (os.clock() - t0) / 0.5) * 2 - 1 -- 12 studs em meio segundo, como quem corre
					local p = t[4][1] * (thin * k * 6)
					put(who, Vector3.new(p.X, HIGH, p.Z))
					MazeFX.Step(dt, nil, here, { who.Character })
					for fn in hooks do fn(dt) end
					local top = t[4][1]:VectorToObjectSpace((leaf.CFrame * CFrame.new(0, 3.1, 0)).Position - (rest * CFrame.new(0, 3.1, 0)).Position)
					one.side, one.long = math.max(one.side, math.abs(top:Dot(thin))), math.max(one.long, math.abs(top:Dot(long)))
					local flying = 0
					for _, p2 in FX.Folder():GetChildren() do
						if p2:IsA("Part") and p2.Shape == Enum.PartType.Ball then flying += 1 end
					end
					one.leaves = math.max(one.leaves, flying)
					task.wait()
				end
				one.still = (leaf.CFrame.Position - rest.Position).Magnitude < 0.01
				table.insert(z.passes, one)
			end
		end
	end
	-- e o laço do jogo (Start), com a câmera andando: atrás da cerca; numa cena (ela olha outra coisa); de volta; e longe dali
	mine, here = {}, mid(5, 1)
	put(who, here)
	local hum = who.Character:FindFirstChildOfClass("Humanoid")
	_G.Tela.Players.LocalPlayer.Character = who.Character
	camera.CFrame, camera.CameraSubject = CFrame.new(eye(0, 5.8, 11.7)), hum
	local loop = task.spawn(MazeFX.Start)
	z.loop = { waitFor(function() return #faded() > 0 end, 2) }
	camera.CameraSubject = nil
	z.loop[2] = waitFor(function() return #faded() == 0 end, 2)
	camera.CameraSubject = hum
	z.loop[3] = waitFor(function() return #faded() > 0 end, 2)
	camera.CFrame = CFrame.new(eye(0, 5.8, 400))
	z.loop[4] = waitFor(function() return #faded() == 0 end, 2)
	z.alive = coroutine.status(loop) == "suspended"
	task.cancel(loop)
	leave(who)
	copy:Destroy()
end

r.runs, r.errs = {}, {}
local function safe(name, fn, ...)
	local ok, err = xpcall(fn, function(e) return tostring(e) .. " " .. debug.traceback() end, ...)
	if not ok then table.insert(r.errs, name .. ": " .. string.sub(err, 1, 500)) end
end
safe("screen", screen)
safe("lost", lost)
safe("leaves", leaves)
for i = 1, RUNS do
	if os.clock() - began < 165 then safe("run" .. i, run, i, 24, i % 2 == 0) end
end
running = false
r.took = os.clock() - began
PO.Source = nil
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok    " if ok else "FALHOU ") + text)

    def n(v, digits=1):
        return round(v, digits) if isinstance(v, (int, float)) and not isinstance(v, bool) else v

    r = result["r"]
    broken = [i for i in result["inits"] if not i["ok"]]
    row(result["base"]["ok"] and not broken, f"os módulos ligam ({len(result['inits'])} sistemas, com problema: {broken or 'nenhum'})")
    z = r.get("maze") or {}
    row(z.get("loaded") is True and z.get("out") is False and z.get("exits") == 3 and r.get("cops") == 2,
        f"o Maze acha o labirinto no mapa sozinho ({z.get('cells')} celas por lado, {z.get('exits')} saídas, {z.get('solids')} peças que seguram) e a zona tem {r.get('cops')} policiais")
    row(not r.get("errs"), f"as cenas chegaram ao fim ({n(r.get('took'))} s, erros: {r.get('errs') or 'nenhum'})")

    z = r.get("fit") or {}
    pairs = max(1, z.get("pairs") or 0)
    row(pairs >= 1500 and z.get("open", 99) / pairs <= 0.015 and z.get("shut", 99) / pairs <= 0.02,
        f"a conta da vista bate com as peças do mapa em {pairs} pares de pontos (vê com cerca no meio: {z.get('open')}; não vê sem nada no meio: {z.get('shut')}; pela falsa: {z.get('leaf')})")
    row(not z.get("tight") and (z.get("steps") or 0) > 300,
        f"uma pessoa com 1 stud de folga de cada lado passa por todos os corredores, arcos e cercas falsas ({z.get('steps')} pontos, apertados: {z.get('tight') or 'nenhum'})")
    cop = z.get("cop") or [9, 9, 9]
    row(max(cop[0], cop[2]) <= 6, f"o policial cabe no corredor de 8 ({n(cop[0])} de largura, {n(cop[1])} de altura)")

    z = r.get("lost") or {}
    row(z.get("sees") is True and z.get("hits") is True and z.get("chased") is True, f"na linha reta ele vê ({z.get('sees')}), corre atrás ({z.get('chased')}) e bate ({z.get('hits')})")
    row((z.get("reached") or 99) <= 4 and (z.get("askAt") or 99) <= 3 and z.get("sure") is True and z.get("text") is False,
        f"perdeu de vista: vai até onde a viu (parou a {n(z.get('reached'))} studs dali) e em {n(z.get('askAt'))} s sai o desenho do '?' (com preferência: {z.get('sure')}, com texto: {z.get('text')})")
    row((z.get("asks") or 0) >= 2 and (z.get("slow") or 0) >= 2, f"anda em voltas, mais devagar ({n(z.get('slow'))} s), com {z.get('asks')} '?'")
    row(6.5 <= (z.get("quitAt") or 0) <= 9 and z.get("unhurt") is True and z.get("pant") is True,
        f"desiste {n(z.get('quitAt'))} s depois de perder a pessoa, sem bater através da cerca ({z.get('unhurt')}), e para para respirar ({z.get('pant')})")
    row(z.get("home") is True and z.get("again") is False, f"e acha a saída sozinho: fora do labirinto em {n(z.get('homeIn'))} s")

    z = r.get("leaves") or {}
    row(z.get("blind") is True and z.get("safe") is True and (z.get("gap") or 99) < 6,
        f"a cerca falsa vale para ele: com a pessoa do outro lado, a {n(z.get('gap'))} studs, ele não vê ({z.get('blind')}) e não bate ({z.get('safe')})")
    row(z.get("seen") is True and z.get("hit") is True, f"parada no meio das folhas ninguém se esconde: ele vê ({z.get('seen')}) e bate ({z.get('hit')})")
    row(z.get("after") is True, f"passou para o outro lado: ele não atravessa nem bate ({z.get('after')})")

    runs = r.get("runs") or []
    over = [x for x in runs if x.get("gone") or x.get("caught")]
    row(len(runs) >= 4 and len(over) == len(runs), f"{len(runs)} fugas inteiras com os dois policiais, todas acabam: " + "; ".join(
        f"{'falsa' if x.get('trick') else 'só andando'}: " + (f"escapou em {n(x['gone'])} s" if x.get("gone") else f"pega em {n(x.get('caught'))} s" if x.get("caught") else "não acabou")
        + f" ({x.get('dives')} botes, {x.get('asks')} '?', fôlego {n(x.get('breath'), 0)})" for x in runs))
    z = r.get("cross") or {}
    row(z.get("ray") == 0 and z.get("rule") == 0 and (z.get("steps") or 0) > 1000,
        f"em {z.get('steps')} passos, nenhum policial atravessou uma cerca (raio: {z.get('ray')}, conta, com a falsa: {z.get('rule')} {z.get('where') or ''})")
    z = r.get("screen") or {}
    faded = z.get("faded") or {}
    front, back = faded.get("front") or [], faded.get("back") or []
    row(z.get("load") is True and all(1 <= len(some) <= 4 and all(x.endswith("0.85") for x in some) for some in (front, back)) and faded.get("along") == [] and faded.get("high") == [],
        f"a tela: a cerca entre a câmera e a pessoa clareia, e só ela ({front}; do outro lado, {back}), e volta quando a câmera está no corredor ou no alto ({faded.get('along')}, {faded.get('high')})")
    row(any(x.startswith("SebeArco") for x in faded.get("arch") or []), f"e o arco também, para quem acabou de entrar ({faded.get('arch')})")
    row(z.get("loop") == [True] * 4 and z.get("alive") is True, f"o laço da tela liga sozinho: clareia, volta numa cena, clareia de novo e volta com a câmera longe ({z.get('loop')}, vivo: {z.get('alive')})")
    passes = z.get("passes") or []
    by = {mode: [x for x in passes if x["mode"] == mode] for mode in ("Normal", "LessMotion", "LowGfx")}
    row(len(by["Normal"]) == 2 and all(0.3 <= x["side"] <= 1.2 and x["long"] < x["side"] and x["still"] and x["leaves"] >= 10 for x in by["Normal"])
        and all(x["side"] < 0.01 and x["leaves"] >= 10 for x in by["LessMotion"]) and all(x["side"] < 0.01 and x["leaves"] == 0 for x in by["LowGfx"]),
        "atravessar a cerca falsa: ela balança para os lados, volta ao lugar e solta folhas; com menos movimento, só as folhas; com gráficos leves, nada disso ("
        + "; ".join(f"{x['mode']}: {n(x['side'], 2)} studs no alto, {x.get('leaves')} folhas, parou no lugar: {x['still']}" for x in passes) + ")")
    # o lugar publicado pode ser de antes de a zona 6 abrir: o aviso de que ela não tem posto não é deste assunto
    errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or any(t in x["text"] for t in ("[Maze]", "[Police]", "[Chase]", "[Combat]", "[Carry]", "[MazeFX]", "[FX]")))
              and "sem posto nem pista" not in x["text"]]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) " + "; ".join(x["text"][:200] for x in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script do labirinto: {size} bytes de {game_check.SIZE_LIMIT} (limite do Open Cloud: 1048576)")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one("do labirinto", script, "240s")
    if result is None:
        return 1
    if "--cru" in sys.argv:
        print(json.dumps(result.get("r"), ensure_ascii=False, indent=1))
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
