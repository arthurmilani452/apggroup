#!/usr/bin/env python3
"""
Confere o Expresso Cochilo (o trem abandonado do Deserto) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/trem_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/trem_check.py --script   # só imprime o script Luau que seria enviado

O lugar publicado ainda não tem o trem: a sessão monta o do gerador de agora (builder/trem.py), no mesmo x e z (a zona e a polícia contam com
eles), mas UP studs acima do mapa e em cima de um chão só dele. Os módulos são os de verdade de avenida/src: a polícia, os seguranças, o Chase e o
Train, com um policial de verdade; o jogador é falso (tabela com um corpo R15 ancorado), entregue pela Police.Source e pela Train.Source.
A FÍSICA NÃO RODA na Open Cloud. Então:
  - "dá para correr" é medido: o chão por raios, a cada meio stud, e uma caixa do tamanho de uma pessoa que vai da areia à cabine, por dentro dos
    vagões e pela rampa de trás (Blockcast e OverlapParams, com a colisão de verdade);
  - "o policial acha a saída" é o caminho do PathfindingService, com os números que a polícia usa;
  - a portada é o estado: a Tranca liga, o policial posto ao lado dela cai (Police.Slip) e levanta.
A tela (TrainFX) roda aqui com dublês do que só existe no aparelho de um jogador (câmera, PreRender), nas peças em blocos: a malha só existe depois
do envio dos modelos. Não exercitado: o desenho dos modelos no Roblox, o som, um personagem andando de verdade e o toque no celular.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import game_check  # noqa: E402
import museum_check  # noqa: E402
import police_check  # noqa: E402
import porta_check  # noqa: E402
import screens_check  # noqa: E402

WANTED = police_check.WANTED + ("Guards", "Train")
CLIENT = ("BaseNear", "FX", "TrainFX")
UP = 400.0  # a altura em que a sessão monta o trem: longe de tudo que o mapa publicado tem no mesmo lugar


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(police_check.ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def systems():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga mais todos os sistemas do trem (atualize o trem_check.py)")
    return order


def client_source(name):
    if name != "TrainFX":
        return porta_check.client_source(name)
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in ("Players", "RunService"):
        text = screens_check.swap(text, f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)", name)
    for other in ("BodyAnim", "Juice"):
        text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{other}"))', f"_G.Tela.{other}", name)
    return text.replace("Workspace.CurrentCamera", "_G.Tela.Camera")


def train():
    """(a pasta Trem do gerador, UP studs acima do mapa e com um chão embaixo; os caminhos a pé, em pontos do mundo)."""
    import common
    import trem
    from rbxlx import CF, Inst
    folder = trem.build(Inst("Model", "Map"))
    for child in list(folder.children):
        if child.name in ("Trilho", "Duna"):  # sem colisão nenhuma: só pesariam no script
            folder.children.remove(child)

    def lift(inst):
        cf = inst.props.get("CFrame")
        if cf is not None and inst.cls != "Attachment":
            inst.props["CFrame"] = CF(cf.p[0], cf.p[1] + UP, cf.p[2], tuple(cf.r))
        for c in inst.children:
            lift(c)
    lift(folder)
    x, _, z = trem.at(0, 0, trem.LENGTH / 2)
    floor = common.box("Chao", x, UP - 0.5, z, 280.0, 1.0, 120.0, (238, 146, 66))
    floor.props["CanCollide"] = True

    def spot(a, y, b):
        p = trem.at(a, y, b)
        return p[0], p[1] + UP, p[2]
    gate = trem.NOSE + (trem.STEP0 + trem.STEP1) / 2
    side = trem.car_z(2)
    walks = {
        "rua": [(-14, 0, gate), (0, 0, gate), (0, 0, trem.END + trem.RAMP + 5)],  # da areia, pela cabine, até a rampa de trás
        "fundo": [(14, 0, gate), (0, 0, gate)],  # o degrau do outro lado
        "meio": [(-14, 0, side), (0, 0, side)],  # a porta do lado do restaurante
    }
    cars = [spot(0, trem.FLOOR, trem.NOSE + (trem.CAB0 + trem.CAB1) / 2 + 1.2)] + [spot(0, trem.FLOOR, trem.car_z(i)) for i in range(1, trem.COUNT + 1)]
    where = dict(walks={k: [spot(*p) for p in v] for k, v in walks.items()}, cars=cars, floor=UP + trem.FLOOR, closed=[trem.car_z(1) - trem.CAR / 2, trem.car_z(3) + trem.CAR / 2],
                 nose=spot(0, 0, 0), outside=spot(-22, 0, gate), up=UP)
    return folder, floor, where


def build_script():
    folder, floor, where = train()
    names = ", ".join(json.dumps(s) for s in systems())
    head, _ = police_check.BODY.split("-- 1) os policiais nascem em threads")
    head = head.replace('Workspace:FindFirstChild("Drops") }', 'Workspace:FindFirstChild("Drops"), Workspace:FindFirstChild("Guards"), Workspace:FindFirstChild("Trem") }')
    before = "\nlocal Shared = makeFolder("  # o trem entra no mapa antes de os sistemas ligarem: o Train.Init procura a pasta
    if head.count(before) != 1:
        raise SystemExit("o police_check mudou de forma (atualize o trem_check.py)")
    head = head.replace(before, "\nbuildNode(FLOOR, Workspace)\nbuildNode(TREE, Workspace)" + before)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in CLIENT]),
        f"local SYSTEMS = {{ {names} }}",
        "local TREE = " + game_check.lua_inst(folder),
        "local FLOOR = " + game_check.lua_inst(floor),
        'local WHERE = game:GetService("HttpService"):JSONDecode(' + game_check.long_string(json.dumps(where)) + ")",
        museum_check.build_node_source(), head + BODY,
    ])


BODY = r"""
local RunService = game:GetService("RunService")
local PathfindingService = game:GetService("PathfindingService")
local Train, Guards, Chase = Registry.Train, Registry.Guards, Registry.Chase
local T, AI = Config.Train, Config.GuardAI
local TR = require(Shared.TrainRules)
local events, notes = {}, {}
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function() end }
Registry.Remotes = { Effect = rec, Alarm = rec, Notify = rec, State = rec,
	Event = { FireClient = function() end, FireAllClients = function(_, kind, data) if kind == "TrainSlam" then table.insert(events, data) end end },
	NotifyPlayer = function(_, key) table.insert(notes, key) end, NotifyAll = function() end }
Registry.Analytics = { Log = function() end }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = function() end, Push = function() end, RefreshSpeed = function() end }

local top = Workspace.Trem
local function v3(t) return Vector3.new(t[1], t[2], t[3]) end
local cars = {}
for i, p in WHERE.cars do cars[i] = v3(p) end
local along = (cars[3] - cars[2]).Unit -- da frente para o fundo
local doors = { top.Porta1, top.Porta2, top.Porta3, top.Porta4 }
local plane = {}
for i, d in doors do plane[i] = d.Plano.Position end

---------------------------------------------------------------------
-- 1) dá para correr
---------------------------------------------------------------------
local cast = RaycastParams.new()
cast.FilterType, cast.RespectCanCollide = Enum.RaycastFilterType.Include, true
cast.FilterDescendantsInstances = { top, Workspace.Chao }
local touch = OverlapParams.new()
touch.FilterType, touch.RespectCanCollide = Enum.RaycastFilterType.Include, true
touch.FilterDescendantsInstances = { top }
local BODY_BOX = Vector3.new(3, 4.2, 2) -- uma pessoa com folga: o que passa por cima de 0,9 do chão
local function ground(at)
	local hit = Workspace:Raycast(Vector3.new(at.X, WHERE.up + 7.5, at.Z), Vector3.new(0, -12, 0), cast)
	return if hit then hit.Position.Y else nil
end
local function walk(points)
	local res = { steps = 0, holes = 0, worst = 0, bumps = {}, narrow = 99, low = 99, high = -99 }
	local last, lastAt = nil, nil
	for i = 2, #points do
		local a, b = v3(points[i - 1]), v3(points[i])
		local flat = Vector3.new(b.X - a.X, 0, b.Z - a.Z)
		local side = flat.Unit:Cross(Vector3.yAxis)
		for k = 0, math.floor(flat.Magnitude / 0.5) do
			local at = a + flat.Unit * (k * 0.5)
			local y = ground(at)
			res.steps += 1
			if not y then
				res.holes += 1
				continue
			end
			if last then res.worst = math.max(res.worst, math.abs(y - last)) end
			local center = CFrame.lookAlong(Vector3.new(at.X, y + 0.9 + BODY_BOX.Y / 2, at.Z), flat.Unit)
			for _, part in Workspace:GetPartBoundsInBox(center, BODY_BOX, touch) do
				if #res.bumps < 8 then table.insert(res.bumps, part:GetFullName() .. (" @%.1f"):format(k * 0.5)) end
			end
			if lastAt then
				local hit = Workspace:Blockcast(lastAt, BODY_BOX, center.Position - lastAt.Position, cast)
				if hit and hit.Distance > 0 and #res.bumps < 8 then table.insert(res.bumps, "cast " .. hit.Instance:GetFullName()) end
			end
			-- lá dentro: o corredor e o teto
			if y > WHERE.floor - 0.05 then
				for _, s in { -1, 1 } do
					for _, up in { 1.2, 3.2 } do
						local hit = Workspace:Raycast(Vector3.new(at.X, y + up, at.Z), side * s * 6, cast)
						if hit then res.narrow = math.min(res.narrow, hit.Distance) end
					end
				end
				local roof = Workspace:Raycast(Vector3.new(at.X, y + 1, at.Z), Vector3.new(0, 20, 0), cast)
				if roof then res.low = math.min(res.low, roof.Distance + 1) end
			end
			last, lastAt = y, center
			res.high = math.max(res.high, y - WHERE.up)
		end
	end
	return res
end
r.walks = {}
for name, points in WHERE.walks do r.walks[name] = walk(points) end

-- cada porta fechada segura o corredor inteiro, e aberta deixa passar
r.shutBlocks, r.openPasses = 0, 0
for i, d in doors do
	local from = CFrame.lookAlong(plane[i] - along * 4 - Vector3.new(0, 0.8, 0), along)
	local function free() return Workspace:Blockcast(from, BODY_BOX, along * 8, cast) == nil end
	if free() then r.openPasses += 1 end
	d.Tranca.CanCollide = true
	local all = true
	for _, x in { -1.6, 0, 1.6 } do -- de lado a lado, na altura do peito e na da cabeça
		for _, y in { -2.6, 0, 2.6 } do
			local hit = Workspace:Raycast(plane[i] - along * 4 + Vector3.new(0, y, 0) + along:Cross(Vector3.yAxis) * x, along * 8, cast)
			all = all and hit ~= nil and hit.Instance == d.Tranca
		end
	end
	if all then r.shutBlocks += 1 end
	d.Tranca.CanCollide = false
end

---------------------------------------------------------------------
-- 2) o caminho da polícia: de fora para cada carro, e de cada carro para fora
---------------------------------------------------------------------
local outside = v3(WHERE.outside)
local function path(from, to)
	local p = PathfindingService:CreatePath({ AgentRadius = AI.AgentRadius, AgentHeight = AI.AgentHeight, AgentCanJump = true, WaypointSpacing = 8 })
	for _ = 1, 6 do
		local ok = pcall(function() p:ComputeAsync(from, to) end)
		if ok and p.Status == Enum.PathStatus.Success then
			local points, long = p:GetWaypoints(), 0
			for i = 2, #points do long += (points[i].Position - points[i - 1].Position).Magnitude end
			return { ok = true, long = long, stop = (points[#points].Position - to).Magnitude }
		end
		task.wait(1)
	end
	return { ok = false, status = p.Status.Name }
end
r.paths = {}
for i, at in cars do
	r.paths[i] = { goes = path(outside + Vector3.new(0, 3, 0), at + Vector3.new(0, 3, 0)), back = path(at + Vector3.new(0, 3, 0), outside + Vector3.new(0, 3, 0)) }
end

---------------------------------------------------------------------
-- 3) a portada
---------------------------------------------------------------------
local folder = Workspace:FindFirstChild("Police")
local officer
waitFor(function()
	for _, m in folder:GetChildren() do
		if m:GetAttribute("IsPolice") == true and m:GetAttribute("Zone") == 3 then officer = m end
	end
	return officer ~= nil
end, 20)
r.hasOfficer = officer ~= nil
r.zone = PR.ZoneAt(cars[1].X, cars[1].Z) == 3 and PR.ZoneAt(cars[5].X, cars[5].Z) == 3 and not PR.Safe(cars[3].X, cars[3].Z)
local nextId = -26262600
local function fake(name)
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = name, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 1e6)
	rig:SetAttribute("MaxStamina", 1e6)
	local a = { Tutorial = 6 }
	nextId -= 1
	local p = { Name = name, UserId = nextId, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	Carry.Give(p, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	return p
end
local function drop(p)
	PO.OnPlayerRemoving(p)
	Carry.OnPlayerRemoving(p)
	Train.OnPlayerRemoving(p)
	p.Parent = nil
	p.Character:Destroy()
end
local crowd = {}
local ok, err = pcall(function()
	PO.Source = function() return crowd end
	Train.Source = function() return crowd end
	local root = officer.HumanoidRootPart
	local home = officer:GetPivot()
	for _, m in folder:GetChildren() do -- sempre o mesmo policial na cena
		if m:GetAttribute("IsPolice") == true and m ~= officer then Combat.DamageGuard(m, 1e6, nil) end
	end
	local function chasing() return officer:GetAttribute("Chasing") == true end
	local function put(p, i, d) p.Character:PivotTo(CFrame.new(plane[i] + along * d - Vector3.new(0, 1, 0))) end -- d studs depois da porta i
	local function cop(i, d) officer:PivotTo(CFrame.lookAlong(plane[i] + along * d - Vector3.new(0, 1, 0), along)) end
	local function slamAt(i) return doors[i]:GetAttribute("SlamAt") end

	-- quem não é perseguido atravessa e nada acontece
	local calm = fake("Trem_Calmo")
	calm.attrs.Tutorial = 1 -- no tutorial a polícia não o quer
	crowd = { calm }
	put(calm, 1, -3) task.wait(0.3) put(calm, 1, 1) task.wait(0.25) put(calm, 1, 5) task.wait(0.4)
	r.calm = slamAt(1) == nil and top:GetAttribute("WakeAt") == nil
	drop(calm)

	local who = fake("Trem_A")
	crowd = { who }
	cop(2, -20)
	put(who, 2, -5)
	r.pre = waitFor(function() return chasing() and who.attrs.Chased == true end, 6)
	r.woke = waitFor(function() return top:GetAttribute("WakeAt") ~= nil end, 1)
	put(who, 2, 0.8) task.wait(0.35)
	r.waits = slamAt(2) == nil -- ainda no vão: não fecha em cima dele
	cop(2, -12)
	put(who, 2, 5)
	r.slam = waitFor(function() return slamAt(2) ~= nil end, 1)
	local t0 = os.clock()
	r.shut = doors[2].Tranca.CanCollide
	r.fresh = math.abs(Workspace:GetServerTimeNow() - slamAt(2)) < 0.4
	r.standing = not root.Anchored
	cop(2, -2.2) -- chegou na porta fechada
	r.fell = waitFor(function() return root.Anchored and officer:GetAttribute("Knocked") ~= true end, 0.6)
	local tFall = os.clock()
	r.event = #events == 1 and events[1].Model == officer and events[1].Seconds == T.Slam.Fall
	task.wait(T.Slam.Shove + 0.1) -- o baque: caído a Back da porta, de frente para ela, e o pé não a atravessa
	r.back = math.abs((root.Position - plane[2]):Dot(along) + T.Slam.Back) < 0.06 and root.CFrame.LookVector:Dot(along) > 0.9
	r.opens = waitFor(function() return not doors[2].Tranca.CanCollide end, 4)
	r.openSecs = os.clock() - t0
	r.up = waitFor(function() return not root.Anchored end, 4)
	r.fallSecs = os.clock() - tFall
	r.once = #events == 1 -- um tombo por batida
	r.again = waitFor(chasing, 3)

	-- a mesma porta descansa; outra bate; a terceira da mesma perseguição, não
	local first = slamAt(2)
	cop(2, 14)
	put(who, 2, 3) task.wait(0.25) put(who, 2, -5) task.wait(0.6)
	r.rests = slamAt(2) == first
	cop(3, -14) put(who, 3, -4) task.wait(0.25) put(who, 3, 1) task.wait(0.15) put(who, 3, 5)
	r.second = waitFor(function() return slamAt(3) ~= nil end, 1)
	cop(4, -14) put(who, 4, -4) task.wait(0.25) put(who, 4, 1) task.wait(0.15) put(who, 4, 5)
	task.wait(0.8)
	r.third = slamAt(4) == nil and not doors[4].Tranca.CanCollide
	drop(who)

	-- com gente no vão ela espera, e fecha quando ele fica livre (dentro de Wait s)
	who = fake("Trem_B")
	local friend = fake("Trem_Amigo")
	friend.attrs.Tutorial = 1
	crowd = { who, friend }
	cop(1, -12)
	put(who, 1, -4)
	put(friend, 1, 0.3)
	waitFor(function() return who.attrs.Chased == true end, 6)
	put(who, 1, 1) task.wait(0.15) put(who, 1, 5) task.wait(0.6)
	r.busy = slamAt(1) == nil and not doors[1].Tranca.CanCollide
	put(friend, 1, 8)
	r.freed = waitFor(function() return slamAt(1) ~= nil end, 1)
	drop(friend)
	drop(who)
	crowd = {}
	officer:PivotTo(home)
end)
r.err = if ok then false else tostring(err)

---------------------------------------------------------------------
-- 4) a tela: o TrainFX de verdade, nas peças em blocos, com os dublês da câmera e do quadro
---------------------------------------------------------------------
local okFx, errFx = pcall(function()
	local function signal()
		local s = { list = {} }
		function s:Connect(fn) s.list[fn] = true return { Disconnect = function() s.list[fn] = nil end } end
		function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
		return s
	end
	local frame, played, shakes = signal(), {}, 0
	local head = Instance.new("Part")
	head.Name, head.Anchored, head.Size, head.CanCollide = "Head", true, Vector3.one, false
	local me = Instance.new("Model")
	head.Parent = me
	local rootPart = head:Clone()
	rootPart.Name, rootPart.Parent = "HumanoidRootPart", me
	me.Parent = Workspace
	local flags = {}
	local camera = { CFrame = CFrame.new() }
	_G.Tela = {
		Players = { LocalPlayer = { Character = me, GetAttribute = function(_, k) return flags[k] end }, GetPlayerFromCharacter = function() return nil end },
		RunService = { PreRender = frame, Heartbeat = RunService.Heartbeat }, Camera = camera,
		BodyAnim = { Play = function(model, name) table.insert(played, { model, name }) end },
		Juice = { Shake = function() shakes += 1 end },
	}
	top:SetAttribute("WakeAt", nil)
	for _, d in doors do d:SetAttribute("SlamAt", nil) end
	-- o modelo do Blender de mentira na âncora do miolo: o ModelCull o tira da tela no meio do balanço e o devolve depois
	local double = Instance.new("Model")
	double.Name = "Model3D"
	local shelf = Instance.new("Part")
	shelf.Name, shelf.Anchored, shelf.CanCollide, shelf.CFrame = "Estante_1", true, false, CFrame.new(cars[2] + Vector3.new(0, 4, 3))
	shelf.Parent = double
	local core = top.Miolo1:FindFirstChildWhichIsA("Model") or top.Miolo1
	double.Parent = core

	local rest = {}
	for _, d in top:GetDescendants() do
		if d:IsA("BasePart") then rest[d] = { d.CFrame, d.Color, d.Material } end
	end
	local function off()
		local worst, where, painted = 0, "", 0
		for part, was in rest do
			local now = part.CFrame
			local far = (now.Position - was[1].Position).Magnitude + (now.LookVector - was[1].LookVector).Magnitude
			if far > worst then worst, where = far, part:GetFullName() end
			if part.Color ~= was[2] or part.Material ~= was[3] then painted += 1 end
		end
		return worst, where, painted
	end
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local TrainFX = require(Client.TrainFX)
	local stars = {}
	require(Client.FX).Play = function(name, model) table.insert(stars, { name, model }) end -- as estrelinhas são do FX (o anim_check confere)
	local lamps = {}
	for _, d in top.Miolo1:GetDescendants() do if d:IsA("Light") then lamps[d] = d.Brightness end end
	TrainFX.Start()
	task.wait(0.5)
	local function run(seconds, each)
		local t0 = os.clock()
		repeat
			frame:Fire()
			if each then each(os.clock() - t0) end
			task.wait()
		until os.clock() - t0 >= seconds
	end
	local side = along:Cross(Vector3.yAxis)
	local function shell(i)
		local n, hidden = 0, 0
		for _, d in top["Vagao" .. i]:GetChildren() do
			if d:IsA("BasePart") and string.match(d.Name, "^Casca_") then
				n += 1
				if d.LocalTransparencyModifier == 1 then hidden += 1 end
			end
		end
		return if n == 0 then "nada" elseif hidden == n then "some" elseif hidden == 0 then "fica" else "metade"
	end

	-- a vista: a câmera do lado de fora, e depois dentro do mesmo vagão
	head.CFrame = CFrame.new(cars[3] + Vector3.new(0, 4.5, 0))
	rootPart.CFrame = CFrame.new(cars[3] + Vector3.new(0, 3, 0))
	camera.CFrame = CFrame.new(cars[3] + side * 12 + Vector3.new(0, 8, 0))
	run(0.2)
	r.viewOut = { shell(1), shell(2), shell(3) }
	camera.CFrame = CFrame.new(cars[3] - along * 10 + Vector3.new(0, 6, 0))
	run(0.2)
	r.viewIn = { shell(1), shell(2), shell(3) }
	camera.CFrame = CFrame.new(cars[2] + along * 4 + Vector3.new(0, 6, 0))
	run(0.2)
	r.viewNext = { shell(1), shell(2), shell(3) }

	-- a porta 2 bate, e abre
	local function leaf(i, name)
		local part = doors[i].Folhas:FindFirstChild(name)
		return doors[i].Plano.CFrame:PointToObjectSpace(part.Position).X, part.Size.X / 2
	end
	local x0 = leaf(2, "PortaE")
	doors[2]:SetAttribute("SlamAt", Workspace:GetServerTimeNow())
	run(T.Slam.Close + 0.25)
	local e, half = leaf(2, "PortaE")
	local d = leaf(2, "PortaD")
	r.leafRest = math.abs(x0)
	r.leafGap = math.abs(e - d) - 2 * half -- o vão que sobra entre as duas
	r.leafMid = (e + d) / 2
	TrainFX.On({ Model = officer, At = plane[2] - along * 2, Seconds = 2 })
	run(0.1)
	r.bonk = #played == 1 and played[1][1] == officer and played[1][2] == "Slip" and #stars == 1 and stars[1][1] == "Dizzy" and stars[1][2] == officer
	r.shook = shakes >= 1
	run(T.Slam.Hold + T.Slam.Open)
	r.leafBack = math.abs((leaf(2, "PortaE")) - x0)

	-- acorda: a pálpebra, a lente, as lâmpadas, o balanço, o pulo do condutor; no fim, tudo no lugar
	local lid = top.Farol:FindFirstChild("Palpebra")
	local lens = top.Farol:FindFirstChild("Lente")
	local boss = top.Tatu:FindFirstChild("Corpo")
	local wake = { lid = 0, rock = 0, hop = 0, dim = 1, neon = false }
	top:SetAttribute("WakeAt", Workspace:GetServerTimeNow())
	local gone = false
	run(T.Wake.Time - 0.6, function(age)
		wake.lid = math.max(wake.lid, (lid.Position - rest[lid][1].Position).Magnitude)
		wake.neon = wake.neon or lens.Material == Enum.Material.Neon
		wake.hop = math.max(wake.hop, boss.Position.Y - rest[boss][1].Position.Y)
		for lamp, bright in lamps do wake.dim = math.min(wake.dim, lamp.Brightness / bright) end
		for part, was in rest do
			if string.match(part.Name, "^Casca_") then wake.rock = math.max(wake.rock, (part.Position - was[1].Position).Magnitude) end
		end
		if age > 3 and not gone then
			gone = true
			wake.shelf = (shelf.Position - rest[shelf][1].Position).Magnitude
			double.Parent = nil -- como o ModelCull
		end
	end)
	run(1.2)
	double.Parent = core
	run(0.3)
	r.wake = wake
	local worst, where, painted = off()
	r.after = { worst = worst, where = where, painted = painted }
	r.lampsBack = true
	for lamp, bright in lamps do r.lampsBack = r.lampsBack and math.abs(lamp.Brightness - bright) < 0.001 end

	-- menos movimento e gráficos leves: acorda sem balanço, sem pulo e sem o farol
	flags.LessMotion, flags.LowGfx = true, true
	top:SetAttribute("WakeAt", Workspace:GetServerTimeNow())
	local quiet = { rock = 0, hop = 0, beam = false }
	run(1.6, function()
		quiet.hop = math.max(quiet.hop, boss.Position.Y - rest[boss][1].Position.Y)
		for part, was in rest do
			if string.match(part.Name, "^Casca_") then quiet.rock = math.max(quiet.rock, (part.Position - was[1].Position).Magnitude) end
		end
		local beam = top.Pontos.Olho:FindFirstChild("Farol")
		quiet.beam = quiet.beam or (beam ~= nil and beam.Enabled)
	end)
	top:SetAttribute("WakeAt", nil)
	run(0.2)
	r.quiet = quiet
	r.end_ = (off())
end)
r.errFx = if okFx then false else tostring(errFx)
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""

WALK = dict(rua="da areia, pela cabine, por dentro dos quatro vagões e pela rampa de trás", fundo="o degrau do outro lado da cabine", meio="a porta do lado do restaurante")


def walk_ok(w):
    return w and w["holes"] == 0 and w["worst"] <= 0.62 and not w["bumps"] and w["high"] > 1.9


ROWS = [  # (texto, {campo: valor esperado, ou uma função que diz se o valor serve})
    ("dá para correr de ponta a ponta sem pular nem bater: " + WALK["rua"], dict(walks=lambda v: walk_ok(v.get("rua")))),
    ("dá para subir pelo outro lado e pela porta do meio", dict(walks=lambda v: walk_ok(v.get("fundo")) and walk_ok(v.get("meio")))),
    ("o corredor tem 4,5 studs ou mais, e o teto 9 ou mais", dict(walks=lambda v: 2 * v["rua"]["narrow"] >= 4.45 and v["rua"]["low"] >= 9)),
    ("as 4 portas abertas deixam passar, e fechadas tapam o vão todo", dict(openPasses=4, shutBlocks=4)),
    ("o PathfindingService leva a polícia da rua a cada um dos 5 carros, e de cada um de volta à rua (ninguém fica preso)",
     dict(paths=lambda v: len(v) == 5 and all(p["goes"]["ok"] and p["back"]["ok"] and p["back"]["stop"] < 6 for p in v))),
    ("o trem inteiro está na zona 3 e fora de lugar seguro (a polícia da zona persegue lá)", dict(hasOfficer=True, zone=True)),
    ("quem não é perseguido atravessa e nada acontece", dict(calm=True)),
    ("[decisão] perseguido dentro: o trem acorda (WakeAt); com ele ainda no vão a porta espera; ele sai e ela fecha (SlamAt, Tranca)",
     dict(pre=True, woke=True, waits=True, slam=True, shut=True, fresh=True)),
    ("o policial de longe segue em pé; o que chega na porta fechada cai uma vez só, e a tela fica sabendo (TrainSlam)",
     dict(standing=True, fell=True, event=True, once=True)),
    ("o baque o joga para trás, até 3,2 studs da porta e ainda de frente para ela: no tombo o pé não a atravessa", dict(back=True)),
    ("ela abre sozinha em 2,4 s; ele levanta em uns 2 s e volta a perseguir",
     dict(opens=True, openSecs=lambda v: 2.1 <= v <= 3.0, up=True, fallSecs=lambda v: 1.5 <= v <= 3.0, again=True)),
    ("[decisão] a mesma porta descansa, outra bate, e a terceira da mesma perseguição não", dict(rests=True, second=True, third=True)),
    ("com outra pessoa no vão ela espera, e fecha quando ele fica livre", dict(busy=True, freed=True)),
    ("[tela] com a câmera do lado de fora some só a casca daquele vagão; com ela dentro, nenhuma; com ela no vagão da frente, a dele fica",
     dict(viewOut=["fica", "some", "fica"], viewIn=["fica", "fica", "fica"], viewNext=lambda v: v[0] == "fica" and v[2] == "fica")),
    ("[tela] as folhas saem da parede, encontram-se no meio e voltam", dict(leafRest=lambda v: v > 3, leafGap=lambda v: abs(v) < 0.2, leafMid=lambda v: abs(v) < 0.05,
                                                                                leafBack=lambda v: v < 0.001)),
    ("[tela] o policial leva o tombo e a câmera treme um nada", dict(bonk=True, shook=True)),
    ("[tela] acorda: a pálpebra sobe, a lente acende, as lâmpadas piscam, os vagões balançam e o condutor pula",
     dict(wake=lambda v: v["lid"] > 0.5 and v["neon"] and v["dim"] < 0.6 and 0.05 < v["rock"] < 0.6 and v["hop"] > 1.5)),
    ("[tela] no fim tudo volta ao lugar e à cor, até a peça que o ModelCull tirou no meio do balanço",
     dict(after=lambda v: v["worst"] < 0.002 and v["painted"] == 0, lampsBack=True, wake=lambda v: v.get("shelf", 0) > 0.002)),
    ("[tela] com menos movimento e gráficos leves: sem balanço, sem pulo e sem a luz do farol", dict(quiet=lambda v: v["rock"] < 0.001 and v["hop"] < 0.001 and not v["beam"],
                                                                                                    end_=lambda v: v < 0.002)),
]
OLD_MAP = "sem posto nem pista"  # a zona nova ainda não tem posto no mapa publicado
OURS = ("[Train]", "[TrainFX]", "[Police]", "[Guards]", "[Chase]", "[Combat]", "[Carry]")


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text)

    base = result["base"]
    row(base["ok"], f"Registry, Remotes, Data e RateLimit carregam ({base['err'] or 'sem erro'})")
    if not base["ok"]:
        return lines, bad
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken, f"os {len(result['inits'])} sistemas ligam (Init sem erro) {broken or ''}")
    r = result["r"]
    for key, what in (("err", "a cena da portada"), ("errFx", "a cena da tela")):
        if r.get(key):
            row(False, f"{what} não terminou: {r[key]}")
    for text, wants in ROWS:
        wrong = {k: r.get(k) for k, want in wants.items()
                 if not (want(r[k]) if callable(want) and r.get(k) is not None else r.get(k) == want)}
        row(not wrong, text + (f" (errado: {json.dumps(wrong, ensure_ascii=False)[:900]})" if wrong else ""))
    errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or any(t in x["text"] for t in OURS)) and OLD_MAP not in x["text"]]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) "
        + "; ".join(f"{x['kind']}: {x['text'][:160]}" for x in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("do trem", script)])
    print("\n".join(lines))
    if over:
        print("FALHOU acima do limite do Open Cloud")
        return 1
    result = game_check.run_one("do trem", script, "280s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    walks = result["r"].get("walks") or {}
    for name, w in walks.items():
        print(f"info  {WALK[name]}: {w['steps']} passos, o maior degrau {w['worst']:.2f}, meio corredor {w['narrow']:.2f}, teto {w['low']:.1f}")
    for i, p in enumerate(result["r"].get("paths") or [], 1):
        print(f"info  carro {i}: da rua {p['goes'].get('long', 0):.0f} studs, de volta {p['back'].get('long', 0):.0f}")
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
