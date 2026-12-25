--[[
	WheelRide (ModuleScript em StarterPlayer > StarterPlayerScripts): a Roda das Frutas na tela de cada um. Quem sobe, onde a roda para e até onde se
	voa, decide o servidor (Game/Wheel); as contas são as mesmas dele (Shared/WheelRides) e os números, de Config.Wheel. Aqui:
	  • O GIRO: a roda, as doze cabines (em pé, com um balancinho) e a alavanca do siri saem da hora do servidor e do atributo Plan da roda: iguais
	    em todas as telas. De longe, menos vezes por segundo; fora da vista, parado;
	  • QUEM ESTÁ NELA: o corpo de cada um vai junto com a cabine (o servidor só diz o lugar de vez em quando), com o pulinho entre o deck e o banco e
	    a pose WheelSit;
	  • LÁ EM CIMA: a cena da avenida inteira (Config.Wheel.Scene, pelo Cutscenes.Film, com o Pular) e depois o botão PULA!, que é também o botão de
	    pulo do aparelho. Com "menos movimento", sem a cena e sem o balanço: só a vista e o botão;
	  • O VOO: quem pulou leva o próprio corpo (WheelRides.Fall para baixo, em frente para onde o direcional pede) até o chão, a água ou um telhado. Ele
	    sai pela frente da cabine, para o lado da avenida, e a câmera dá a volta para trás dele. O guarda-sol de cada um que voa é desenhado aqui, com
	    a pose ParasolFly. Quando o servidor encerra o voo, o corpo volta ao normal.
	Efeitos com nome no ReplicatedStorage/VFX (RodaPulo e RodaPouso) ganham dos daqui.
	  WheelRide.Start()
	  WheelRide.Step(dt)   um quadro (a conferência ao vivo chama daqui)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local WheelRides = require(Shared:WaitForChild("WheelRides"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local WheelRide = {}

local W = Config.Wheel
local F, L = W.Fly, W.Look
local player = Players.LocalPlayer

local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local SAND = { Texture = SMOKE, Count = 16, Life = 0.7, Speed = 13, Spread = 75, Size = { 0.7, 2.6 }, Alpha = 0.3, Color = { 246, 222, 178 }, Glow = 0.05, Rise = 1, Drag = 4 }
local SPRAY = { Texture = SMOKE, Count = 18, Life = 0.8, Speed = 17, Spread = 40, Size = { 0.4, 1.8 }, Alpha = 0.25, Color = { 214, 244, 255 }, Glow = 0.2, Rise = -30, Drag = 1 }
local PUFF = { Texture = SMOKE, Count = 8, Life = 0.45, Speed = 9, Spread = 180, Size = { 0.6, 1.8 }, Alpha = 0.35, Color = { 255, 250, 240 }, Glow = 0.1, Rise = 2, Drag = 3 }
local GRIP = CFrame.new(F.Grip[1], F.Grip[2], F.Grip[3]) * CFrame.Angles(math.rad(-6), 0, 0) -- o guarda-sol nas mãos de quem voa
local AGAIN = 0.6 -- apertou o PULA! e o servidor não respondeu: o botão volta
local EARLY = 4 -- graus: o PULA! some antes do fim do prazo (C.Past), para o último toque ainda chegar a tempo no servidor
local FAULTS = 10 -- tantos quadros com erro: desiste de desenhar

type Piece = { part: BasePart, offset: CFrame }
type Group = { model: Instance, rest: CFrame, pieces: { Piece }, known: { [BasePart]: Piece }, stale: boolean, swing: { Angle: number, Speed: number } }
type Rider = {
	character: Model, root: BasePart, pod: number, stand: number,
	from: CFrame, -- de onde saiu o pulinho
	stop: (() -> ())?, -- a pose
	filmed: boolean, ready: number, -- já teve a cena do alto; a partir de quando o PULA! aparece
}
type Drive = { at: Attachment, push: LinearVelocity, turn: AlignOrientation, heading: number, bank: number, height: number }
type Flight = {
	character: Model, root: BasePart, humanoid: Humanoid, stand: number, params: RaycastParams,
	since: number, age: number, over: boolean,
	shade: Model?, stop: (() -> ())?,
	drive: Drive?, -- só no voo de quem está nesta tela
}

local hub, deck = CFrame.identity, CFrame.identity -- o eixo; o chão de onde se sai
local seat = Vector3.zero
local radius, pods = 0, 0
local rim: Group
local cabins: { Group } = {} -- pelo número da cabine
local crab: Instance? = nil
local lever: { model: Model, rest: CFrame }? = nil
local prompt: ProximityPrompt? = nil
local plan: WheelRides.Plan = { From = 0, Speed = W.Idle, Start = 0 } -- enquanto o servidor não diz nada, o ritmo de vazia

local riders: { [Player]: Rider } = {}
local flights: { [Player]: Flight } = {}
local drawnAt, nextDraw = os.clock(), 0
local gui: ScreenGui? = nil
local button: TextButton? = nil
local askedAt, pulseAt = -math.huge, 0
local faults = 0

local function flag(name: string): boolean
	return player:GetAttribute(name) == true
end

---------------------------------------------------------------------
-- A roda, as cabines e a alavanca
---------------------------------------------------------------------

-- `rest` = onde o eixo do grupo está com a roda parada em 0, que é como o mapa vem
local function group(model: Instance, rest: CFrame): Group
	local g: Group = { model = model, rest = rest, pieces = {}, known = setmetatable({}, { __mode = "k" }) :: any, stale = true, swing = { Angle = 0, Speed = 0 } }
	for _, signal in { model.DescendantAdded, model.DescendantRemoving } do
		signal:Connect(function()
			g.stale = true -- o modelo do Blender chegou no lugar dos blocos
		end)
	end
	return g
end

-- o lugar de cada peça é o de quando ela apareceu: o servidor não mexe em nenhuma
local function fresh(g: Group)
	if not g.stale then
		return
	end
	g.stale = false
	table.clear(g.pieces)
	for _, d in g.model:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "Anchor" and d.Name ~= "Hitbox" then
			local piece = g.known[d] or { part = d, offset = g.rest:ToObjectSpace(d.CFrame) }
			g.known[d] = piece
			table.insert(g.pieces, piece)
		end
	end
end

local parts: { BasePart }, frames: { CFrame } = {}, {}

local function put(g: Group, at: CFrame)
	fresh(g)
	for _, piece in g.pieces do
		table.insert(parts, piece.part)
		table.insert(frames, at * piece.offset)
	end
end

local function podFrame(turn: number, pod: number): CFrame
	local x, y = WheelRides.Pin(turn, pod, pods, radius)
	return hub * CFrame.new(x, y, 0) * CFrame.Angles(0, 0, math.rad(cabins[pod].swing.Angle))
end

local function arm(): { model: Model, rest: CFrame }?
	local model = if lever or not crab then nil else crab:FindFirstChild("Alavanca", true)
	if model and model:IsA("Model") then
		lever = { model = model, rest = model:GetPivot() }
	end
	return lever
end

local function draw(now: number, turn: number, speed: number, dt: number, swinging: boolean)
	put(rim, hub * CFrame.Angles(0, 0, math.rad(turn % 360)))
	for pod, g in cabins do
		if swinging then
			WheelRides.Swing(g.swing, plan, now, dt, pod, pods, radius, W)
		else
			g.swing.Angle, g.swing.Speed = 0, 0
		end
		put(g, podFrame(turn, pod))
	end
	Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	table.clear(parts)
	table.clear(frames)
	local handle = arm()
	if handle then -- o siri empurra a alavanca quando a roda corre e puxa de volta quando ela para
		handle.model:PivotTo(handle.rest * CFrame.Angles(0, math.rad(L.Lever * math.clamp(speed / W.Cruise, 0, 1)), 0))
	end
end

---------------------------------------------------------------------
-- Lá em cima: a cena e o PULA!
---------------------------------------------------------------------

local function press()
	if button and os.clock() - askedAt > AGAIN then
		askedAt = os.clock()
		ReplicatedStorage.Remotes.Wheel:FireServer("Jump")
	end
end

local function showButton(on: boolean)
	local shown = button
	if on and shown then
		if os.clock() > pulseAt and not UI.lessMotion() then
			pulseAt = os.clock() + 0.9
			UI.pulse(shown, 0.09)
		end
	elseif shown then
		button = nil
		UI.popOut(shown, 0.14)
	elseif on then
		local screen = gui or UI.create("ScreenGui", {
			Name = "AvenidaWheel", ResetOnSpawn = false, IgnoreGuiInset = true, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
		})
		gui = screen
		local made = UI.button({
			Name = "Jump", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, L.Button.Y), Size = UDim2.fromOffset(L.Button.W, L.Button.H),
			BackgroundColor3 = UI.Colors.Action, Radius = 34, Parent = screen,
		}, Locale.T("WHEEL_JUMP"), press)
		UI.autoScale(made)
		UI.popIn(made)
		button, pulseAt = made, os.clock() + 0.9
	end
end

-- false = não dá para ter cena agora (ou a pessoa pediu menos movimento)
local function film(rider: Rider, turn: number): boolean
	if UI.lessMotion() or not Cutscenes.Calm() then
		return false
	end
	local x, y, z = WheelRides.Seat(turn, rider.pod, pods, radius, seat, rider.root.Size.Y)
	local t0, base = os.clock(), hub * Vector3.new(x, y, z)
	return Cutscenes.Film(function(): (CFrame?, number?)
		local at, look, lens = WheelRides.Scene(os.clock() - t0, W.Scene)
		if not (at and look) or riders[player] ~= rider then
			return nil, nil
		end
		return CFrame.lookAt(base + Vector3.new(at[1], at[2], at[3]), base + Vector3.new(look[1], look[2], look[3])), lens
	end, {
		blend = W.Scene.Blend,
		out = W.Scene.Out,
		keep = {},
		done = function()
			rider.ready = os.clock() + W.Scene.Out -- a câmera ainda está voltando
		end,
	})
end

local function topStep(rider: Rider?, now: number, turn: number)
	if not rider then
		showButton(false)
		return
	end
	local past = WheelRides.PodAngle(turn, rider.pod, pods) - 90
	local _, stop = WheelRides.Times(plan, W)
	if not rider.filmed and now >= stop and math.abs(past) < 0.5 then
		rider.filmed = true
		if not film(rider, turn) then
			rider.ready = 0
		end
	end
	local clock = os.clock()
	showButton(clock >= rider.ready and past > -0.5 and past < W.Past - EARLY and clock - askedAt > AGAIN and not Cutscenes.Busy())
end

---------------------------------------------------------------------
-- Quem está sentado
---------------------------------------------------------------------

-- a raiz, o Humanoid e a altura dela com a pessoa de pé
local function bodyOf(character: Model): (BasePart?, Humanoid?, number)
	local root = character:FindFirstChild("HumanoidRootPart")
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not (root and root:IsA("BasePart") and humanoid) then
		return nil, nil, 0
	end
	return root, humanoid, (if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight) + root.Size.Y / 2
end

local function release(who: Player)
	local rider = riders[who]
	riders[who] = nil
	if rider and rider.stop then
		rider.stop()
	end
end

local function sitDown(who: Player, character: Model, pod: number, came: number): Rider?
	local root, _, stand = bodyOf(character)
	if not root then
		return nil
	end
	local rider: Rider = {
		character = character, root = root, pod = pod, stand = stand, from = root.CFrame, stop = BodyAnim.Play(character, "WheelSit"), filmed = false, ready = math.huge,
	}
	riders[who] = rider
	if came < 1 then
		FX.Sound("Boing", root.Position, 0.35, 0.8)
	end
	return rider
end

local function seatStep(who: Player, character: Model?, now: number, turn: number)
	local pod = character and character:GetAttribute("Wheel")
	local rider: Rider? = riders[who]
	if rider and (rider.character ~= character or rider.pod ~= pod) then
		release(who)
		rider = nil
	end
	if not (character and type(pod) == "number" and cabins[pod]) then
		return
	end
	local came = (now - (tonumber(character:GetAttribute("WheelIn")) or 0)) / W.HopTime
	rider = rider or sitDown(who, character, pod, came)
	if not rider then
		return
	end
	local x, y, z = WheelRides.Seat(turn, pod, pods, radius, seat, rider.root.Size.Y)
	local px, py = WheelRides.Pin(turn, pod, pods, radius)
	local at = podFrame(turn, pod) * CFrame.new(x - px, y - py, z)
	if came < 1 then
		local k, lift = WheelRides.Hop(came)
		at = rider.from:Lerp(at, k) + Vector3.new(0, lift * L.Hop, 0)
	end
	local out = character:GetAttribute("WheelOut")
	if type(out) == "number" then
		local k, lift = WheelRides.Hop((now - out) / W.HopTime)
		at = at:Lerp(deck * CFrame.new(0, rider.stand, 0), k) + Vector3.new(0, lift * L.Hop, 0)
		if rider.stop then
			rider.stop()
			rider.stop = nil
		end
	end
	if rider.root.Anchored then -- solto, o corpo já é da física outra vez
		rider.root.CFrame = at
	end
end

---------------------------------------------------------------------
-- O voo de guarda-sol
---------------------------------------------------------------------

-- enquanto a malha do Blender não chega: um cabo e um pano redondo, com a origem no mesmo lugar do cabo
local function plainShade(): Model
	local model = Instance.new("Model")
	local pole = FX.Block(model, Vector3.new(4.6, 0.26, 0.26), { 206, 140, 80 }, Enum.PartType.Cylinder)
	pole.CFrame = CFrame.new(0, 1.4, 0) * CFrame.Angles(0, 0, math.pi / 2)
	local cloth = FX.Block(model, Vector3.new(6.6, 2.4, 6.6), { 246, 98, 66 })
	cloth.CFrame = CFrame.new(0, 3.5, 0)
	local round = Instance.new("SpecialMesh")
	round.MeshType = Enum.MeshType.Sphere
	round.Parent = cloth
	model.WorldPivot = CFrame.identity
	return model
end

-- o chão, a água ou o telhado a até `reach` studs do pé
local function below(flight: Flight, reach: number): RaycastResult?
	return Workspace:Raycast(flight.root.Position, Vector3.new(0, -flight.stand - reach, 0), flight.params)
end

local function takeOff(flight: Flight): Drive
	local root = flight.root
	local look, front = (Workspace.CurrentCamera :: Camera).CFrame.LookVector, root.CFrame.LookVector
	if look:Dot(front) < 0 then
		-- a câmera olha para dentro da fruta (é como ela fica quando alguém sobe): sai pela frente, para a avenida, e não para o mar
		look = hub * Vector3.new(L.Aim[1], 0, L.Aim[2]) - root.Position
	end
	local at = Instance.new("Attachment")
	at.Name = "WheelFly"
	at.Parent = root
	local push = Instance.new("LinearVelocity")
	push.Attachment0 = at
	push.RelativeTo = Enum.ActuatorRelativeTo.World
	push.MaxForce = math.min(root.AssemblyMass, 100) * L.Push -- com limite: uma parede ainda segura
	push.VectorVelocity = Vector3.new(0, F.Hop, 0)
	push.Parent = at
	local turn = Instance.new("AlignOrientation")
	turn.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turn.Attachment0 = at
	turn.RigidityEnabled = true
	turn.CFrame = root.CFrame.Rotation
	turn.Parent = at
	flight.humanoid.PlatformStand = true -- nem anda nem pula: o direcional vira o voo
	if not UI.lessMotion() then
		Juice.Punch(7, 0.3)
	end
	return {
		at = at, push = push, turn = turn, bank = 0,
		heading = math.deg(math.atan2(-look.X, -look.Z)),
		height = root.Position.Y - deck.Position.Y,
	}
end

local function dropShade(flight: Flight)
	local shade = flight.shade
	flight.shade = nil
	if not shade then
		return
	elseif UI.lessMotion() or flag("LowGfx") or not flight.root.Parent then
		shade:Destroy()
	else -- escapa da mão, rola na areia e some
		local root = flight.root
		FX.Toss(shade, shade:GetPivot(), root.CFrame.LookVector * 9 + Vector3.new(0, 13, 0), Vector3.new(-3, 1.5, 0), 0.9, root.Position.Y - flight.stand + 0.4)
	end
end

-- acabou o voo nesta tela: no chão, na água ou porque o servidor mandou
local function land(flight: Flight)
	if flight.over then
		return
	end
	flight.over = true
	if flight.stop then
		flight.stop()
	end
	local root, humanoid, drive = flight.root, flight.humanoid, flight.drive
	flight.drive = nil
	if drive then
		drive.at:Destroy() -- leva junto o empurrão e o giro
		humanoid.PlatformStand = false
		if root.Parent and not root.Anchored and humanoid.Health > 0 and flight.character:GetAttribute("Knocked") ~= true then
			humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
			root.AssemblyLinearVelocity = CFrame.Angles(0, math.rad(drive.heading), 0).LookVector * L.Run
		end
	end
	dropShade(flight)
	local hit = if root.Parent then below(flight, 4) else nil
	if not hit then
		return
	end
	local wet = hit.Material == Enum.Material.Water
	if not FX.Template("RodaPouso", CFrame.new(hit.Position), 2) then
		FX.Puff(CFrame.lookAt(hit.Position, hit.Position + Vector3.yAxis), if wet then SPRAY else SAND)
	end
	FX.Sound(if wet then "Slip" else "Smoke", hit.Position, 0.45, 1.5)
	if drive and not UI.lessMotion() then
		Juice.Shake(0.14, 0.2)
	end
end

-- nos primeiros instantes a câmera dá a volta para trás de quem pulou; a do Roblox, que vem logo depois, continua de onde esta a deixa
local function lookAhead(drive: Drive, age: number, dt: number)
	local span = if UI.lessMotion() then 1e-3 else L.Behind -- menos movimento: um corte só
	local before, after = WheelRides.Hop((age - dt) / span), WheelRides.Hop(age / span)
	local camera = Workspace.CurrentCamera
	if before >= 1 or not camera or camera.CameraType ~= Enum.CameraType.Custom then
		return
	end
	local cf = camera.CFrame
	local away = (drive.heading - math.deg(math.atan2(-cf.LookVector.X, -cf.LookVector.Z)) + 180) % 360 - 180
	camera.CFrame = CFrame.Angles(0, math.rad(away * (after - before) / (1 - before)), 0) * cf.Rotation + cf.Position
end

-- quem pulou nesta tela: o corpo é dela
local function steer(flight: Flight, drive: Drive, dt: number)
	flight.age += dt
	lookAhead(drive, flight.age, dt)
	local _, up = WheelRides.Fall(flight.age, W)
	local move = if flight.age < L.Behind then Vector3.zero else flight.humanoid.MoveDirection -- o direcional vale quando a câmera já está no lugar
	local before = drive.heading
	drive.heading = WheelRides.Steer(before, if move.Magnitude > 0.2 then math.deg(math.atan2(-move.X, -move.Z)) else nil, dt, W)
	local lean = if UI.lessMotion() then 0 else math.clamp((drive.heading - before) / math.max(dt, 1e-3) / F.Turn, -1, 1) * L.Bank
	drive.bank += (lean - drive.bank) * math.min(1, dt * 6)
	local way = CFrame.Angles(0, math.rad(drive.heading), 0)
	local wall = Workspace:Raycast(flight.root.Position, way.LookVector * L.Wall, flight.params)
	local ahead = if wall then 0 else F.Speed * math.min(1, 0.4 + flight.age / 0.6)
	drive.push.VectorVelocity = way.LookVector * ahead + Vector3.new(0, up, 0)
	drive.turn.CFrame = way * CFrame.Angles(0, 0, math.rad(drive.bank))
	if flight.age > WheelRides.AirTime(drive.height, W) + F.Late or (flight.age > W.HopTime and below(flight, 0.35 + math.max(-up, 0) * dt * 1.5)) then
		land(flight)
	end
end

local function openShade(who: Player, character: Model, since: number): Flight?
	local root, humanoid, stand = bodyOf(character)
	if not (root and humanoid) then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { character }
	params.RespectCanCollide = true
	params.IgnoreWater = false
	local shade = FX.Made("GuardaSolVoo") or plainShade()
	shade.Name = "WheelParasol"
	shade:ScaleTo(0.1)
	shade.Parent = FX.Folder()
	local flight: Flight = {
		character = character, root = root, humanoid = humanoid, stand = stand, params = params, since = since, age = 0, over = false, shade = shade,
		stop = BodyAnim.Play(character, "ParasolFly"), drive = nil,
	}
	flights[who] = flight
	FX.Sound("Boing", root.Position)
	if not FX.Template("RodaPulo", root.CFrame, 1.5) then
		FX.Puff(root.CFrame * CFrame.new(0, 3, -1), PUFF)
	end
	return flight
end

local function flightStep(who: Player, character: Model?, dt: number)
	local since = character and character:GetAttribute("Parasol")
	local flight: Flight? = flights[who]
	if flight and (flight.character ~= character or flight.since ~= since) then
		flights[who] = nil
		land(flight)
		flight = nil
	end
	if not (character and type(since) == "number") then
		return
	end
	flight = flight or openShade(who, character, since)
	if not flight or flight.over then
		return -- já pousou aqui: só espera o servidor dizer o mesmo
	end
	if who ~= player then
		flight.age += dt
	elseif not flight.root.Anchored then
		flight.drive = flight.drive or takeOff(flight)
		steer(flight, flight.drive :: Drive, dt)
	end
	local shade = flight.shade
	if shade then
		if flight.age < L.Open + 0.1 then -- abre passando um pouco do tamanho
			local u = math.clamp(flight.age / L.Open, 0, 1) - 1
			shade:ScaleTo(math.max(0.1, 1 + 2.7 * u * u * u + 1.7 * u * u))
		end
		shade:PivotTo(flight.root.CFrame * GRIP)
	end
end

---------------------------------------------------------------------
-- O laço
---------------------------------------------------------------------

function WheelRide.Step(dt: number)
	local camera, now, clock = Workspace.CurrentCamera, Workspace:GetServerTimeNow(), os.clock()
	if not camera then
		return
	end
	local turn, speed = WheelRides.Turn(plan, now, W)
	for _, who in Players:GetPlayers() do
		seatStep(who, who.Character, now, turn)
		flightStep(who, who.Character, dt)
	end
	local mine = riders[player]
	topStep(mine, now, turn)
	local free = not mine and not flights[player]
	if prompt and prompt.Enabled ~= free then
		prompt.Enabled = free
	end
	local to = hub.Position - camera.CFrame.Position
	local far = to.Magnitude
	if not mine and (clock < nextDraw or (far > 60 and camera.CFrame.LookVector:Dot(to.Unit) < 0.15)) then
		return -- cedo demais, ou atrás da câmera
	end
	nextDraw = clock + (if far > L.Far then L.Slow elseif far > L.Near then 1 / 20 elseif flag("LowGfx") then 1 / 30 else 0)
	draw(now, turn, speed, clock - drawnAt, far < L.Near and not UI.lessMotion())
	drawnAt = clock
end

-- um quadro quebrou: ninguém fica preso nesta tela (o servidor continua levando quem está na roda)
local function letGo()
	for who in table.clone(riders) do
		pcall(release, who)
	end
	for who, flight in table.clone(flights) do
		flights[who] = nil
		pcall(land, flight)
	end
	pcall(showButton, false)
	if prompt then
		prompt.Enabled = true
	end
end

-- os pontos e as peças da roda; false = o mapa não tem uma roda inteira
local function setup(model: Instance): boolean
	local axis, leave = model:WaitForChild("Hub", 20), model:WaitForChild("Leave", 20)
	local board, wheel = model:WaitForChild("Board", 20), model:WaitForChild("Wheel", 20)
	local size, spot, count = model:GetAttribute("Radius"), model:GetAttribute("Seat"), model:GetAttribute("Pods")
	if not (axis and axis:IsA("BasePart") and leave and leave:IsA("BasePart") and board and wheel) then
		return false
	elseif type(size) ~= "number" or typeof(spot) ~= "Vector3" or type(count) ~= "number" then
		return false
	end
	hub, deck = axis.CFrame, leave.CFrame * CFrame.new(0, -W.GhostUp, 0)
	radius, seat, pods = size, spot, count
	rim = group(wheel, hub)
	for _ = 1, 40 do -- o mapa ainda pode estar chegando
		for _, cabin in model:GetChildren() do
			local pod = cabin:GetAttribute("Pod")
			if type(pod) == "number" and not cabins[pod] then
				local x, y = WheelRides.Pin(0, pod, pods, radius)
				cabins[pod] = group(cabin, hub * CFrame.new(x, y, 0))
			end
		end
		if #cabins == pods then
			break
		end
		task.wait(0.5)
	end
	crab, prompt = model:FindFirstChild("Crab"), board:FindFirstChildOfClass("ProximityPrompt")
	local function read()
		plan = WheelRides.Read(model:GetAttribute("Plan")) or plan
	end
	model:GetAttributeChangedSignal("Plan"):Connect(read)
	read()
	return #cabins == pods
end

function WheelRide.Start()
	local model = Workspace:FindFirstChild("FruitWheel", true)
	for _ = 1, 60 do
		if model then
			break
		end
		task.wait(1)
		model = Workspace:FindFirstChild("FruitWheel", true)
	end
	if not model or not setup(model) then
		warn("[WheelRide] a roda-gigante não está inteira no mapa: ela fica parada")
		return
	end
	Players.PlayerRemoving:Connect(function(who)
		release(who)
		local flight = flights[who]
		flights[who] = nil
		if flight and flight.shade then
			flight.shade:Destroy()
		end
	end)
	UserInputService.JumpRequest:Connect(press)
	-- antes da câmera do Roblox: ela já segue o corpo no lugar certo
	RunService:BindToRenderStep("AvenidaWheel", Enum.RenderPriority.Camera.Value - 5, function(dt)
		if faults >= FAULTS then
			return
		end
		local ok, err = pcall(WheelRide.Step, dt)
		if not ok then
			faults += 1
			warn("[WheelRide]", err)
			letGo()
		end
	end)
end

return WheelRide
