--[[
	GateFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o portão de cada base abrindo e fechando, na tela de cada um.
	Puro enfeite: a passagem é a peça Gate do servidor (colisão, HP, MaxHP, Open: Invasion; quem passa: Plots). Aqui, com as folhas do
	PlotBuilder (o modelo Portao<n> ou as em blocos; cada peça diz de quem é: FolhaE, FolhaD, Cadeado, Argola; as Perto são o miúdo do modelo):
	  • o dono chegando (ou quem está dentro, saindo): o cadeado destrava, as duas folhas giram na dobradiça, batem no batente, voltam um
	    tranquinho e param; quando ele se afasta, fecham, batem e o cadeado tranca. Invasor chegando: nada se mexe;
	  • apanhando (o HP cai): treme, o cadeado balança e o portão vai cedendo para dentro;
	  • arrombado (Open): as folhas escancaram, a da esquerda cai torta, o cadeado voa, quica e fica no chão da rua; quando o servidor fecha,
	    a folha endireita, as duas batem e o cadeado pula de volta.
	As contas estão no Shared/GateRules. "Menos movimento" e base longe: vai direto para o fim. Gráficos leves: menos partículas.
	  GateFX.Start()
	  GateFX.Scan()     procura as bases agora (o laço chama; as conferências também)
	  GateFX.Step(dt)   um quadro (o PreRender chama)
	  GateFX.Read(plot) como está o portão desse terreno agora (as conferências)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("GateRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GateFX = {}

local S = Config.FX.Gate
local STOP = Config.PlotLook.GateLeaf.Stop
local EXIT = Config.Plots.Groups.Exit
local LEAF = 3.6 -- da dobradiça à ponta da folha: quanto a torta precisa subir para apoiar no chão
local player = Players.LocalPlayer

type Piece = { part: BasePart, rel: CFrame }
type View = {
	plot: Instance, gate: BasePart, index: number, level: number, frame: CFrame, count: number, links: { RBXScriptConnection },
	left: { Piece }, right: { Piece }, lock: { Piece }, ring: { Piece },
	hang: Vector3, heart: Vector3, -- onde a argola pega na folha e o meio do cadeado, no frame do portão
	E: Rules.Leaf, D: Rules.Leaf, open: boolean, from: number, rang: { [number]: boolean },
	hp: number, max: number, hitAt: number, power: number,
	broken: boolean, since: number, fellAt: number?, fall: number, -- arrombado; fall = quanto a folha torta já tombou
	away: boolean, home: number?, -- o cadeado no chão, ou voltando desde home
	swing: number, swingV: number, dirty: boolean, near: boolean, ticked: number,
}

local views: { [Instance]: View } = {}
local started = false

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function sound(def: any, at: Vector3, pitch: number?)
	FX.Sound(def.Name, at, def.Volume, def.Speed * (pitch or 1))
end

---------------------------------------------------------------------
-- As peças no lugar
---------------------------------------------------------------------

local function place(list: { Piece }, frame: CFrame, parts: { BasePart }, frames: { CFrame })
	for _, piece in list do
		table.insert(parts, piece.part)
		table.insert(frames, frame * piece.rel)
	end
end

local function send(parts: { BasePart }, frames: { CFrame })
	if #parts > 0 then
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- a folha s (-1 a E, 1 a D) aberta em `a` graus, no frame do mundo; crooked = quanto (0 a 1) ela está tombada
local function leafFrame(view: View, s: number, a: number, crooked: number): CFrame
	local hinge = CFrame.new(s * S.Hinge, 0, 0)
	local pose = hinge * CFrame.Angles(0, Rules.Turn(s, a), 0)
	if crooked > 0 then
		local tilt = math.rad(S.Tilt[math.min(view.level, #S.Tilt)] or 0) * crooked
		pose *= CFrame.new(0, S.Foot + math.max(0, LEAF * math.sin(tilt) - 0.12), 0) * CFrame.Angles(0, 0, s * tilt) * CFrame.new(0, -S.Foot, 0)
	end
	return view.frame * pose * hinge:Inverse()
end

-- o cadeado deitado na rua, t segundos depois do estouro
local function lyingAt(view: View, t: number): (CFrame, number)
	local x, y, z, turned, hops = Rules.Flight(t, view.heart.Y, S)
	local spin = CFrame.Angles(0, math.rad(S.Lock.Yaw) * turned, 0) * CFrame.Angles(-math.rad(90 + 360 * S.Lock.Turns) * turned, 0, 0)
	return view.frame * CFrame.new(view.heart.X + x, y, view.heart.Z + z) * spin * CFrame.new(-view.heart), hops
end

local function pose(view: View, now: number, parts: { BasePart }, frames: { CFrame })
	-- fechado, treme e cede; abrindo, isso some aos poucos
	local still = math.clamp(1 - math.max(math.abs(view.E.a), math.abs(view.D.a)) / 20, 0, 1)
	local extra = if view.broken then 0 else still * (Rules.Sag(view.hp, view.max, S) + Rules.Rattle(now - view.hitAt, view.power, S))
	local left = leafFrame(view, -1, view.E.a + extra, view.fall)
	place(view.left, left, parts, frames)
	place(view.right, leafFrame(view, 1, view.D.a + extra, 0), parts, frames)

	-- pendurado na folha: a argola na trava, o corpo caído (destravado) quando o portão abre, balançando para fora
	local hang = CFrame.new(view.hang)
	local free = math.clamp((math.abs(view.E.a) - 1) / S.PopAt, 0, 1)
	local ring = left * hang * CFrame.Angles(-math.rad(view.swing), 0, 0) * hang:Inverse()
	local body = ring * CFrame.new(0, -S.Pop * free, 0)
	if view.away then
		local lying = lyingAt(view, now - view.since)
		if view.home then
			local u = math.clamp((now - view.home) / S.Lock.Home, 0, 1)
			local ease = u * u * (3 - 2 * u)
			local up = Vector3.new(0, 4 * S.Lock.Arc * u * (1 - u), 0)
			ring = lying:Lerp(ring, ease) + up
			body = lying:Lerp(body, ease) + up
		else
			ring, body = lying, lying
		end
	end
	place(view.ring, ring, parts, frames)
	place(view.lock, body, parts, frames)
end

---------------------------------------------------------------------
-- Barulho e poeira
---------------------------------------------------------------------

local function at(view: View, x: number, y: number, z: number, tx: number, ty: number, tz: number): CFrame
	local from = view.frame * Vector3.new(x, y, z)
	return CFrame.lookAt(from, from + view.frame:VectorToWorldSpace(Vector3.new(tx, ty, tz)))
end

local function ofLevel(list: { any }, level: number): any
	return list[math.clamp(level, 1, #list)]
end

-- a folha bateu num batente
local function bang(view: View, s: number, speed: number, opening: boolean)
	if speed < S.Loud or view.rang[s] then
		return
	end
	view.rang[s] = true
	local x, z = Rules.Point(s, if s < 0 then view.E.a else view.D.a, 2, S)
	sound(ofLevel(if opening then S.Sounds.Stop else S.Sounds.Shut, view.level), view.frame * Vector3.new(x, 2, z), if s < 0 then 1 else 1.08)
	if not opening or view.broken then
		FX.Puff(at(view, x, 0.3, z, 0, 0.6, if z < 0 then -1 else 1), S.Dust, if view.broken then 0.8 else 0.35)
	end
end

local function click(view: View, def: any)
	local spot = view.frame * view.heart
	sound(def, spot)
	FX.Puff(CFrame.lookAt(spot, spot + view.frame.ZVector), S.Click)
end

---------------------------------------------------------------------
-- Quem chega
---------------------------------------------------------------------

local function near(view: View): boolean
	local camera = workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - view.frame.Position).Magnitude <= (if lowGfx() then S.LowFar else S.Far)
end

local function people(view: View): { Rules.Person }
	local list = {}
	local owner = view.plot:GetAttribute("Owner")
	for _, one in Players:GetPlayers() do
		local character = one.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			local here = view.frame:PointToObjectSpace(root.Position)
			if here.Magnitude < 60 then
				local v = view.frame:VectorToObjectSpace(root.AssemblyLinearVelocity)
				table.insert(list, { x = here.X, z = here.Z, vx = v.X, vz = v.Z, key = Rules.Key(owner, one.UserId, root.CollisionGroup, EXIT, view.index) })
			end
		end
	end
	return list
end

local function stops(view: View): (number, number)
	local stop = ofLevel(STOP, view.level)
	return if view.broken then S.Crooked else stop, stop
end

local function swing(view: View, open: boolean, way: number, quick: number)
	local stopE, stopD = stops(view)
	view.open = open
	view.rang = {}
	Rules.Send(view.E, open, way, stopE, quick, 0, S)
	Rules.Send(view.D, open, way, stopD, quick, S.Second, S)
end

-- direto para o fim, sem movimento
local function snap(view: View, open: boolean, way: number)
	local stopE, stopD = stops(view)
	view.open = open
	view.E, view.D = Rules.Leaf(), Rules.Leaf()
	if open then
		view.E.a, view.D.a = way * stopE, way * stopD
	end
	view.fall = if view.broken then 1 else 0
	view.fellAt = if view.broken then -math.huge else nil
	view.away, view.home = view.broken, nil
	view.since = -math.huge
	view.swing, view.swingV, view.power = 0, 0, 0
	view.dirty = true
end

local function look(view: View)
	if view.broken then
		return
	end
	local want, who = Rules.Wants(view.open, view.from, people(view), S)
	if want == view.open then
		return
	end
	local way = 1
	if want and who then
		view.from = if who.z < 0 then -1 else 1
		way = Rules.Side(who, S)
	end
	if UI.lessMotion() then
		snap(view, want, way)
	elseif want and who then
		swing(view, true, way, Rules.Quick(math.sqrt(who.vx ^ 2 + who.vz ^ 2), S))
		if not view.away then
			click(view, S.Sounds.Unlock)
		end
	else
		swing(view, false, 1, S.Close)
	end
end

---------------------------------------------------------------------
-- O que o servidor escreveu
---------------------------------------------------------------------

local function hurt(view: View)
	local hp = tonumber(view.gate:GetAttribute("HP")) or 0
	local max = tonumber(view.gate:GetAttribute("MaxHP")) or 0
	local lost = if max == view.max then view.hp - hp else 0
	view.hp, view.max, view.dirty = hp, max, true
	if lost > 0 and hp > 0 and not view.broken and view.near and not UI.lessMotion() then
		view.hitAt, view.power = os.clock(), Rules.Power(lost, max, S)
		view.swingV += 90 * view.power
		if view.power > (S.Hit[1] + S.Hit[2]) / 2 then
			local spot = view.heart
			FX.Puff(at(view, spot.X, spot.Y, spot.Z + 0.3, 0, 0.4, 1), if view.level == 1 then S.Dust else S.Spark, 0.4)
		end
	end
end

local function broke(view: View)
	local open = view.gate:GetAttribute("Open") == true
	if open == view.broken then
		return
	end
	view.broken = open
	local now = os.clock()
	if UI.lessMotion() or not view.near then
		snap(view, open, 1)
	elseif open then
		view.from = 1
		swing(view, true, 1, S.BurstPull)
		view.E.wait, view.D.wait = 0, 0
		view.E.v, view.D.v = S.Burst, S.Burst * 0.9
		view.since, view.away, view.home, view.fellAt = now, true, nil, nil
		local spot = view.heart
		sound(S.Sounds.Burst, view.frame * spot)
		FX.Puff(at(view, spot.X, spot.Y, spot.Z, 0, 0.5, 1), S.Spark)
		FX.Puff(at(view, 0, 0.4, -0.5, 0, 0.4, -1), S.Dust, 1.4)
		FX.Template("Portao", at(view, spot.X, spot.Y, spot.Z, 0, 0, 1), 2)
	else -- o servidor fechou: a torta endireita e as duas batem; com gente de passe no vão, ficam abertas até ela sair dali
		swing(view, (Rules.Wants(true, view.from, people(view), S)), 1, S.Close)
		view.fellAt = now
	end
end

---------------------------------------------------------------------
-- A cada quadro
---------------------------------------------------------------------

-- a folha torta: tomba depois que bate no fim do curso; consertando, volta
local function fallStep(view: View, now: number)
	local fell = view.fellAt
	if view.broken then
		if fell then
			view.fall = Rules.Fall(now - fell, S)
		end
	elseif view.fall > 0 then
		view.fall = if fell then math.max(0, 1 - (now - fell) / S.Mend) else 0
	end
end

local function lockStep(view: View, now: number, dt: number)
	if view.away and not view.home and not view.broken and view.fall <= 0 and view.E.k == 0 and view.D.k == 0 then
		view.home = now
	end
	if view.home and now - view.home >= S.Lock.Home then
		view.away, view.home = false, nil
		view.swingV += 160
		click(view, S.Sounds.Lock)
	elseif view.away and not view.home then
		local _, hops = lyingAt(view, now - view.since)
		if hops > (view.rang[0] and 1 or 0) and hops <= 1 then
			view.rang[0] = true
			sound(S.Sounds.Drop, view.frame * Vector3.new(1, 0.3, 3))
		end
	end
	view.swing, view.swingV = Rules.Dangle(view.swing, view.swingV, math.clamp(math.abs(view.E.v) * S.Dangle.Push, 0, S.Dangle.Max), dt, S)
end

-- uma folha: um passo da mola; se bateu, faz barulho
local function stepLeaf(view: View, s: number, leaf: Rules.Leaf, now: number, dt: number): boolean
	local hit, moves = Rules.Step(leaf, dt, if view.broken then S.BurstBounce elseif view.open then S.Bounce else S.CloseBounce, S)
	if hit > 0 then
		bang(view, s, hit, view.open)
		if s < 0 and view.broken and not view.fellAt then
			view.fellAt = now -- bateu: a dobradiça de cima já era
		end
	end
	return moves
end

local function stepView(view: View, now: number, dt: number, parts: { BasePart }, frames: { CFrame })
	view.ticked += dt
	if view.ticked >= S.Check then
		view.ticked = 0
		local close = near(view)
		if view.near and not close then
			snap(view, view.broken, 1)
		end
		view.near = close
		if close then
			look(view)
		end
	end
	local moving = view.dirty
	view.dirty = false
	if view.near or moving then
		local left, right = stepLeaf(view, -1, view.E, now, dt), stepLeaf(view, 1, view.D, now, dt)
		moving = moving or left or right
		local shut = not view.open and view.E.k == 0 and view.D.k == 0
		if shut and moving and not view.away and not view.rang[2] and view.rang[-1] then
			view.rang[2] = true
			click(view, S.Sounds.Lock)
		end
		local fall = view.fall
		fallStep(view, now)
		lockStep(view, now, dt)
		moving = moving or view.fall ~= fall or view.home ~= nil or now - view.hitAt < S.RattleTime + 0.05 or view.swing > 0.05 or math.abs(view.swingV) > 1
			or (view.away and now - view.since < 3)
	end
	if moving then
		pose(view, now, parts, frames)
	end
end

function GateFX.Step(dt: number)
	local now = os.clock()
	local parts, frames = {}, {}
	for _, view in views do
		if view.gate.Parent then
			stepView(view, now, dt, parts, frames)
		end
	end
	send(parts, frames)
end

---------------------------------------------------------------------
-- As bases
---------------------------------------------------------------------

local function drop(plot: Instance)
	local view = views[plot]
	if view then
		views[plot] = nil
		for _, link in view.links do
			link:Disconnect()
		end
		-- as peças voltam ao lugar do desenho (fechado): da próxima vez as contas não saem do meio de um movimento
		view.broken, view.hp, view.max = false, 0, 0
		snap(view, false, 1)
		local parts, frames = {}, {}
		pose(view, os.clock(), parts, frames)
		send(parts, frames)
	end
end

local GROUP = {
	FolhaE = "left", PertoE = "left", FolhaD = "right", PertoD = "right", Cadeado = "lock", PertoCadeado = "lock", Argola = "ring", PertoArgola = "ring",
}

local function newView(plot: Instance, gate: BasePart): View?
	local index = tonumber(gate:GetAttribute("GatePlot")) or 0
	local frame = gate.CFrame * CFrame.new(0, -gate.Size.Y / 2, 0)
	local view: View = {
		plot = plot, gate = gate, index = index, level = tonumber(gate:GetAttribute("Level")) or 1, frame = frame, count = 0, links = {},
		left = {}, right = {}, lock = {}, ring = {}, hang = Vector3.zero, heart = Vector3.zero,
		E = Rules.Leaf(), D = Rules.Leaf(), open = false, from = 1, rang = {}, hp = tonumber(gate:GetAttribute("HP")) or 0, max = tonumber(gate:GetAttribute("MaxHP")) or 0,
		hitAt = -math.huge, power = 0, broken = gate:GetAttribute("Open") == true, since = -math.huge, fellAt = nil, fall = 0, away = false, home = nil,
		swing = 0, swingV = 0, dirty = true, near = false, ticked = math.huge,
	}
	for _, part in gate:GetDescendants() do
		if part:IsA("BasePart") then
			local group = GROUP[part:GetAttribute("Leaf") or string.match(part.Name, "^(%a+)_") or ""]
			if group then
				table.insert((view :: any)[group], { part = part, rel = frame:ToObjectSpace(part.CFrame) })
			end
		end
	end
	if #view.left == 0 or #view.right == 0 then
		return nil
	end
	-- a argola: o ponto mais alto dela é onde o cadeado pendura; o meio do corpo é o meio do voo
	local top, sum = -math.huge, Vector3.zero
	for _, piece in view.ring do
		local c, half = piece.rel, piece.part.Size / 2
		local up = c.Y + math.abs(c.XVector.Y) * half.X + math.abs(c.YVector.Y) * half.Y + math.abs(c.ZVector.Y) * half.Z
		if up > top then
			top, view.hang = up, Vector3.new(c.X, up, c.Z)
		end
	end
	for _, piece in view.lock do
		sum += piece.rel.Position
	end
	view.heart = if #view.lock > 0 then sum / #view.lock else view.hang
	return view
end

function GateFX.Scan()
	local plots = workspace:FindFirstChild("Plots")
	for plot, view in views do
		if not view.gate:IsDescendantOf(plot) or not plot:IsDescendantOf(workspace) then
			drop(plot)
		end
	end
	for _, plot in if plots then plots:GetChildren() else {} do
		local built = plot:FindFirstChild("Built")
		local gate = built and built:FindFirstChild("Gate")
		if not (gate and gate:IsA("BasePart")) then
			drop(plot)
			continue
		end
		-- a parede invisível em cima da frente (PlotBuilder) é para os outros não entrarem por cima. O toque do dono na placa da esteira, do lado de fora,
		-- batia nela: só na tela dele, a frente toda sai (a do portão e a dos dois lados); as laterais e o fundo ficam
		if plot:GetAttribute("Owner") == player.UserId then
			for _, name in { "Sky", "SkyFrontL", "SkyFrontR" } do
				local sky: any = built:FindFirstChild(name, true)
				if sky and sky.CanCollide then
					sky.CanCollide, sky.CanQuery = false, false
				end
			end
		end
		local count = 0
		for _, d in gate:GetDescendants() do
			count += if d:IsA("BasePart") then 1 else 0
		end
		local view = views[plot]
		if view and view.gate == gate and view.count == count then
			continue
		end
		drop(plot)
		local fresh = newView(plot, gate)
		if fresh then
			fresh.count = count
			views[plot] = fresh
			-- já nasce no estado de agora: quem entra no jogo, ou a base refeita, não vê o portão abrir do nada
			fresh.near = near(fresh)
			local want, who = Rules.Wants(true, 1, people(fresh), S)
			fresh.from = if who and who.z < 0 then -1 else 1
			snap(fresh, fresh.broken or (fresh.near and want), 1)
			table.insert(fresh.links, gate:GetAttributeChangedSignal("HP"):Connect(function()
				hurt(fresh)
			end))
			table.insert(fresh.links, gate:GetAttributeChangedSignal("Open"):Connect(function()
				broke(fresh)
			end))
		end
	end
end

function GateFX.Read(plot: Instance): any
	local view = views[plot]
	return view and {
		Open = view.open, Left = view.E.a, Right = view.D.a, Broken = view.broken, Fall = view.fall, Away = view.away, Near = view.near,
		Moving = view.E.k > 0 or view.D.k > 0, Swing = view.swing,
	}
end

function GateFX.Start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(GateFX.Step, dt)
		if not ok then
			warn("[GateFX]", err)
		end
	end)
	while true do
		local ok, err = pcall(GateFX.Scan)
		if not ok then
			warn("[GateFX]", err)
		end
		task.wait(S.Scan)
	end
end

return GateFX
