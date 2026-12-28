--[[
	RideFX (ModuleScript em StarterPlayer > StarterPlayerScripts): os VEÍCULOS DA CORRIDA andando (Config.Rides), na tela de cada um. O servidor (Game/Rides)
	solda o veículo na raiz do boneco e escreve o atributo Ride; daqui sai tudo o que se vê, de quem é o dono da tela e dos outros:
	  • quem anda pedala, rema, deita na curva, faz a manobra do pulo e freia, com o pé e a mão no lugar de verdade (as contas: Shared/RideMoves);
	  • as peças dele giram e balançam junto (o encaixe do servidor não muda: só o que esta tela desenha), com poeira, fumaça do jato, luz embaixo e som;
	  • subiu (RideOn): o veículo vem de trás e a pessoa pula em cima; desceu (RideOff): ela salta batendo os calcanhares e ele se dobra até sumir numa
	    fumacinha; levou um golpe (RideFall): os dois voam.
	  RideFX.Start()   ouve o Event do servidor e acompanha o atributo Ride de todo mundo (vale para quem entrou no meio)
	Quanto mais longe, menos vezes por segundo (Config.FX.Rides: Near, Mid; depois do Config.BodyAnim.Far, nada). "Gráficos leves": metade das vezes, sem poeira,
	sem luz e sem a cópia que voa. "Menos movimento": sentado quieto; ele aparece e some sem voo nem salto.
	O boneco antigo (R6) não tem as juntas: fica a pose do skate.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local EscapeFxRules = require(Shared:WaitForChild("EscapeFxRules"))
local RideModel = require(Shared:WaitForChild("RideModel"))
local RideMoves = require(Shared:WaitForChild("RideMoves"))
local RideMovesKit = require(Shared:WaitForChild("RideMovesKit"))
local RideRules = require(Shared:WaitForChild("RideRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local SoundFX = require(script.Parent:WaitForChild("SoundFX"))

local RideFX = {}

type Piece = { weld: Weld, base: CFrame, label: string }
type Ride = { Id: string, Pose: (now: number) -> { [string]: CFrame }?, Mount: () -> (), Stop: () -> () }
type Notice = { Ride: string, Why: string?, At: Vector3, Model: Model?, Mine: boolean }

local X = Config.FX.Rides
local DOWN = 60 -- até onde se procura o chão no pulo (studs)
local AGAIN = 0.8 -- o aviso e o atributo chegam juntos: a pessoa só pula em cima uma vez (s)
local UP = Vector3.yAxis
local FEET = { Go = true, Push = true, Step = true } -- os avisos do jeito de andar que levantam poeira
local STIRRUP = 1.2 -- o pé de baixo da pessoa mais alto que isto está no estribo: quem pisa é o bicho (studs do chão)
local localPlayer = Players.LocalPlayer
local riding: { [Model]: { Id: string, Ride: Ride?, Stop: () -> () } } = {}
local warned = false

-- o lugar do veículo na fila do BodyAnim é o do skate; a pose vem inteira do RideMoves
local SKATE = (BodyClips.Clips :: any).SkateRide
local STAND = { Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 } }
BodyClips.Add({
	VeicAnda = { Length = SKATE.Length, Looped = true, Priority = SKATE.Priority, In = 0.12, Out = 0.16, Keys = SKATE.Keys } :: any,
	VeicDesce = { Length = X.Leave, Priority = SKATE.Priority, In = 0.04, Out = 0.12, Keys = { { T = 0, Pose = STAND }, { T = X.Leave, Pose = STAND } } } :: any,
})

local function has(attribute: string): boolean
	return localPlayer ~= nil and localPlayer:GetAttribute(attribute) == true
end

local function bodyOf(model: Model?): (BasePart?, Humanoid?)
	local root = model and model:FindFirstChild("HumanoidRootPart")
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if root and root:IsA("BasePart") and humanoid then
		return root, humanoid
	end
	return nil, nil
end

local function feetOf(root: BasePart, humanoid: Humanoid): number
	return humanoid.HipHeight + root.Size.Y / 2
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

-- as medidas do boneco para o RideMoves; nil = ainda não chegou inteiro, ou é o antigo
local function rigOf(model: Model, root: BasePart, humanoid: Humanoid): any
	local links = BodyAnim.Links(model, RideMoves.Joints)
	if not links then
		return nil
	end
	local foot = model:FindFirstChild("RightFoot")
	local half = if foot and foot:IsA("BasePart") then foot.Size.Y / 2 else 0.156 * root.Size.Y / 2
	return RideMoves.Rig(links, feetOf(root, humanoid), links.RightAnkle.C1.Position.Y + half)
end

---------------------------------------------------------------------
-- Andando
---------------------------------------------------------------------

-- as peças soldadas na raiz; nil = ainda não chegaram todas
local function piecesOf(model: Model, root: BasePart): { Piece }?
	local ride = model:FindFirstChild(RideModel.NAME)
	if not ride or not BodyAnim.Whole(ride) then
		return nil
	end
	local pieces: { Piece } = {}
	for _, d in ride:GetDescendants() do
		local on = if d:IsA("Weld") and d.Part0 == root then d.Part1 else nil
		if on then
			table.insert(pieces, { weld = d :: Weld, base = (d :: Weld).C0, label = RideModel.Label(on) })
		end
	end
	return if #pieces > 0 then pieces else nil
end

local function rideOf(model: Model, id: string): Ride?
	local root, humanoid = bodyOf(model)
	if not root or not humanoid or humanoid.RigType ~= Enum.HumanoidRigType.R15 or not RideMoves.Has(id) then
		return nil
	end
	local rider = RideMoves.New(id, math.abs(root.Position.X + root.Position.Z)) -- cada um num ponto diferente do balanço
	local input = { Speed = 0, Turn = 0, Rise = 0, Ground = true, Height = 0, Gravity = 196.2, Still = false }
	local pieces: { Piece }?, rig: any, joints: { [string]: CFrame }? = nil, nil, nil
	local light: PointLight?, loop: Sound?, steps: Instance? = nil, nil, nil
	local jet: ParticleEmitter? = nil
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { model, FX.Folder() }
	params.RespectCanCollide = true
	local last, looked, frame, skidded, mounted, stopped = os.clock(), 0, 0, 0, -AGAIN, false

	local function facing(): number
		local look = root.CFrame.LookVector
		return math.atan2(-look.X, -look.Z)
	end
	local yaw = facing()

	-- o veículo pode chegar um instante depois do atributo, e chega de novo quando a pessoa sai de vista e volta
	local function ready(now: number): boolean
		if rig and pieces and pieces[1].weld.Parent then
			return true
		elseif now - looked < 0.1 then
			return false
		end
		looked = now
		pieces, rig = piecesOf(model, root), rigOf(model, root, humanoid)
		return pieces ~= nil and rig ~= nil
	end

	-- a luz embaixo dele, o som de andar, e os passos do Roblox calados: quem está sobre rodas não pisa
	local function dress(near: boolean, low: boolean)
		local glow = X.Glow[id]
		if light and not light.Parent then
			light = nil
		end
		if glow and near and not low and not light then
			for _, p in pieces or {} do
				if p.label == glow.Part and p.weld.Part1 then
					local new = Instance.new("PointLight")
					new.Color = Color3.fromRGB(glow.Color[1], glow.Color[2], glow.Color[3])
					new.Range, new.Brightness, new.Shadows = glow.Range, glow.Brightness, false
					new.Parent = p.weld.Part1
					light = new
					break
				end
			end
		elseif light and (low or not near) then
			light:Destroy()
			light = nil
		end
		if near and not loop and X.Loops[id] then
			loop = FX.Loop(X.Loops[id], root)
		elseif loop and not near then
			loop:Destroy()
			loop = nil
		end
		if loop then
			loop.Volume = Config.Sounds.LoopVolume * (rider.own.jet or rider.Go) -- o chiado do jato começa no estouro, e não na corrida
			loop.PlaybackSpeed = 0.8 + 0.5 * rider.Fast
		end
		if not steps then
			local sound = root:FindFirstChild("Running")
			if sound and (sound:IsA("Sound") or sound:IsA("AudioPlayer")) then
				steps = sound
				SoundFX.Hush(sound, "veiculo", true)
			end
		end
	end

	-- a fumaça do jato: sai sem parar do ponto Jato do desenho, que anda com a peça, na força que o jeito de andar pede (own.jet)
	local function exhaust(on: boolean)
		local kind, shape = X.Jet, RideMovesKit.Shape(id)
		local mouth = shape and shape.Points.Jato
		if jet and not jet:IsDescendantOf(model) then
			jet = nil
		end
		if on and mouth and not jet then
			for _, p in pieces or {} do
				local part = p.weld.Part1
				if part and p.label == mouth.On then
					local at = Vector3.new(mouth.At[1], mouth.At[2], mouth.At[3]) * rig.Scale - Vector3.new(0, rig.Feet, 0)
					local spot = Instance.new("Attachment")
					spot.CFrame = (p.base * p.weld.C1:Inverse()):ToObjectSpace(CFrame.new(at) * CFrame.Angles(0, math.pi, 0)) -- olha para trás do veículo
					local new = Instance.new("ParticleEmitter")
					new.Texture, new.Color = kind.Texture, ColorSequence.new(Color3.fromRGB(kind.Color[1], kind.Color[2], kind.Color[3]))
					new.Rate, new.EmissionDirection = 0, Enum.NormalId.Front
					new.Lifetime, new.Speed = NumberRange.new(kind.Life * 0.6, kind.Life), NumberRange.new(kind.Speed * 0.65, kind.Speed)
					new.SpreadAngle, new.Rotation = Vector2.new(kind.Spread, kind.Spread), NumberRange.new(0, 360)
					new.Size, new.Transparency = NumberSequence.new(kind.Size[1], kind.Size[2]), NumberSequence.new(kind.Alpha, 1)
					new.LightEmission, new.Acceleration, new.Drag = kind.Glow, UP * kind.Rise, kind.Drag
					new.Parent = spot
					spot.Parent = part
					jet = new
					break
				end
			end
		elseif jet and not on then
			(jet.Parent :: Instance):Destroy()
			jet = nil
		end
		if jet then
			jet.Rate = kind.Rate * (rider.own.jet or 0)
			if rider.Events.Jet then
				jet:Emit(kind.Burst)
			end
		end
	end

	local function dust(pose: any, now: number, ground: number)
		local at, events = root.CFrame, rider.Events
		local back = Vector3.new(-at.LookVector.X, 0.4, -at.LookVector.Z)
		for name in events do
			if FEET[name] then -- atrás do pé que empurrou; na arrancada, atrás da roda; no galope, nas patas de trás
				local right, left = (at * pose.Feet.Right).Position, (at * pose.Feet.Left).Position
				local foot = if right.Y < left.Y then right else left
				local from = if name == "Go" or foot.Y - ground > STIRRUP then at.Position - at.LookVector * 1.6 else foot
				FX.Puff(CFrame.lookAlong(Vector3.new(from.X, ground + 0.15, from.Z), back), X.Dust)
			end
		end
		if events.Land then
			FX.Puff(CFrame.lookAlong(Vector3.new(at.X, ground + 0.15, at.Z), UP), X.Slam, events.Land)
		end
		if rider.Skid > 0.3 and now - skidded > X.SkidEvery then
			skidded = now
			local from = at.Position - at.LookVector * 1.3
			FX.Puff(CFrame.lookAlong(Vector3.new(from.X, ground + 0.1, from.Z), Vector3.new(at.LookVector.X, 0.7, at.LookVector.Z)), X.Skid)
		end
	end

	local ride = { Id = id } :: any
	function ride.Pose(now: number): { [string]: CFrame }?
		if stopped then
			return joints
		elseif not ready(now) then
			return {} -- sem o veículo inteiro na tela ele ainda corre a pé
		end
		local dt = now - last
		local camera = workspace.CurrentCamera
		local away = if camera then (camera.CFrame.Position - root.Position).Magnitude else 0
		local low = has("LowGfx")
		frame += 1
		local every = (if away > X.Near then X.MidEvery else 1) * (if low then 2 else 1)
		if joints and (dt <= 0 or (if away > X.Mid then dt < X.FarTime else frame % every ~= 0)) then
			return joints
		end
		last = now
		local v, new = root.AssemblyLinearVelocity, facing()
		local feet = feetOf(root, humanoid)
		local hit = workspace:Raycast(root.Position, Vector3.new(0, -DOWN, 0), params)
		local gap = (if hit then hit.Distance else DOWN) - feet
		input.Speed = math.sqrt(v.X * v.X + v.Z * v.Z)
		input.Turn = if dt > 1e-3 then EscapeFxRules.YawTurn(yaw, new) / dt else 0
		input.Rise, input.Height = v.Y, gap
		input.Ground = gap < 0.12 or (gap < 0.6 and v.Y < X.Jump)
		input.Gravity = workspace.Gravity
		input.Still = has("LessMotion") or BodyAnim.Taken(model)
		yaw = new
		RideMoves.Step(rider, input, dt, X)
		local pose = RideMoves.Solve(rig, rider)
		for _, p in pieces :: { Piece } do
			p.weld.C0 = (pose.Moves[p.label] or pose.Base) * p.base
		end
		local near = away < X.Near
		dress(near, low)
		exhaust(near and not low and not input.Still)
		if near and not input.Still then
			for name in rider.Events do
				if X.Sounds[name] and X.Hush[id] ~= name then
					FX.Sound(X.Sounds[name], root.Position, if name == "Land" then math.min(1, rider.Events.Land) else 1)
				end
			end
			if not low then
				dust(pose, now, root.Position.Y - feet)
			end
		end
		joints = pose.Joints
		return joints
	end

	function ride.Mount()
		local now = os.clock()
		if now - mounted > AGAIN and not has("LessMotion") then
			mounted = now
			RideMoves.Mount(rider)
		end
	end

	function ride.Stop()
		stopped = true
		for _, p in pieces or {} do
			p.weld.C0 = p.base
		end
		if light then
			light:Destroy()
		end
		if jet and jet.Parent then
			jet.Parent:Destroy()
		end
		if loop then
			loop:Destroy()
		end
		if steps then
			SoundFX.Hush(steps, "veiculo", false)
		end
	end
	return ride
end

---------------------------------------------------------------------
-- A dobra: ele pula, encolhe e some
---------------------------------------------------------------------

local function puff(at: Vector3)
	FX.Puff(CFrame.lookAlong(at, UP), X.Smoke)
end

-- a sola da pessoa: o chão onde o veículo está, olhando para onde ela olha
local function floorOf(root: BasePart, humanoid: Humanoid): CFrame
	local look = flat(root.CFrame.LookVector)
	return CFrame.lookAlong(root.Position - Vector3.new(0, feetOf(root, humanoid), 0), if look.Magnitude > 0.01 then look.Unit else -Vector3.zAxis)
end

-- uma vez por quadro até `step(t)` devolver false
local function eachFrame(step: (number) -> boolean)
	local from = os.clock()
	local conn: RBXScriptConnection? = nil
	conn = RunService.Heartbeat:Connect(function()
		local ok, on = pcall(step, os.clock() - from)
		if (not ok or not on) and conn then
			conn:Disconnect()
			conn = nil
		end
	end)
end

-- o veículo pula, gira e encolhe até caber no bolso, ainda levado pelo embalo
local function fold(id: string, floor: CFrame, speed: Vector3, scale: number)
	local puppet = RideModel.Puppet(id, FX.Folder(), scale)
	eachFrame(function(t: number): boolean
		local u = math.min(1, t / X.Fold)
		local cf, k = RideMoves.Fold(u)
		local at = floor + speed * X.Drift * t * (1 - u / 2)
		puppet.Place(at * cf, k)
		if u < 1 and puppet.Model.Parent then
			return true
		end
		puff((at * cf).Position + UP * 0.6)
		puppet.Model:Destroy()
		return false
	end)
end

-- some: dobrado (na tela leve ou quieta, só a fumacinha)
local function vanish(id: string, root: BasePart, humanoid: Humanoid)
	local floor = floorOf(root, humanoid)
	if has("LessMotion") or has("LowGfx") then
		puff(floor.Position + UP)
	else
		fold(id, floor, flat(root.AssemblyLinearVelocity), RideRules.Scale(feetOf(root, humanoid)))
	end
end

---------------------------------------------------------------------
-- Quem está em cima de qual
---------------------------------------------------------------------

local function stop(model: Model)
	local now = riding[model]
	if now then
		riding[model] = nil
		now.Stop()
	end
end

local function start(model: Model, id: string)
	local now = riding[model]
	if now and now.Id == id then
		return
	end
	stop(model)
	local root, humanoid = bodyOf(model)
	if not root or not humanoid then
		return
	end
	if now then
		vanish(now.Id, root, humanoid) -- trocou de veículo: o de antes se dobra enquanto o outro chega
	end
	local ride = rideOf(model, id)
	local quit = BodyAnim.Play(model, "VeicAnda", if ride then { pose = ride.Pose } else nil)
	riding[model] = {
		Id = id,
		Ride = ride,
		Stop = function()
			if quit then
				quit()
			end
			if ride then
				ride.Stop()
			end
		end,
	}
end

---------------------------------------------------------------------
-- Subir, descer e cair
---------------------------------------------------------------------

-- a pessoa salta fora dele, batendo os calcanhares no ar
local function leave(model: Model, root: BasePart, humanoid: Humanoid)
	local rig = if humanoid.RigType == Enum.HumanoidRigType.R15 then rigOf(model, root, humanoid) else nil
	if not rig then
		return
	end
	local from = os.clock()
	BodyAnim.Play(model, "VeicDesce", {
		pose = function(now: number): { [string]: CFrame }?
			local joints = RideMoves.Leave(rig, math.clamp((now - from) / X.Leave, 0, 1))
			if (tonumber(model:GetAttribute("Carrying")) or 0) > 0 then -- esse braço é de quem segura o malote (o clipe Carry, que toca por baixo)
				joints.RightShoulder, joints.RightElbow, joints.RightWrist = nil :: any, nil :: any, nil :: any
			end
			return joints
		end,
	})
end

local kinds: { [string]: (Notice) -> () } = {}

function kinds.RideOn(data)
	FX.Sound("VeicSobe", data.At)
	local root, humanoid = bodyOf(data.Model)
	if not data.Model or not root or not humanoid then
		return
	end
	start(data.Model, data.Ride)
	local ride = riding[data.Model] and riding[data.Model].Ride
	if ride then
		ride.Mount()
	end
	if not has("LowGfx") then
		puff((floorOf(root, humanoid) * CFrame.new(0, 0.8, if has("LessMotion") then 0 else 5)).Position) -- é daqui que ele vem
	end
end

function kinds.RideOff(data)
	FX.Sound("VeicDobra", data.At)
	local root, humanoid = bodyOf(data.Model)
	if not data.Model or not root or not humanoid then
		return
	end
	stop(data.Model)
	vanish(data.Ride, root, humanoid)
	if not has("LessMotion") and data.Why ~= "swap" and data.Why ~= "down" and not BodyAnim.Taken(data.Model) then
		leave(data.Model, root, humanoid)
	end
end

function kinds.RideFall(data)
	local root, humanoid = bodyOf(data.Model)
	local ground = data.At - UP * 3
	if data.Model and root and humanoid then
		stop(data.Model)
		BodyAnim.Play(data.Model, "SkateFall") -- cai e já levanta: continua podendo correr
		local floor = floorOf(root, humanoid)
		ground = floor.Position
		if has("LessMotion") or has("LowGfx") then
			puff(ground + UP)
		else
			local throw = X.Throw
			local puppet = RideModel.Puppet(data.Ride, FX.Folder(), RideRules.Scale(feetOf(root, humanoid)))
			puppet.Center()
			local speed = floor.LookVector * throw[1] + UP * throw[2]
			FX.Toss(puppet.Model, floor * CFrame.new(puppet.Middle), speed, Vector3.new(throw[3][1], throw[3][2], throw[3][3]), throw[4], ground.Y + puppet.Size.Y * 0.35)
			task.delay(throw[4] - 0.05, function()
				if puppet.Model.Parent then
					puff(puppet.Model:GetPivot().Position)
				end
			end)
		end
	end
	FX.Play("Slip", ground, { peel = false })
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------

local function on(kind: string, data: any)
	local run = kinds[kind]
	if not run or type(data) ~= "table" or not Config.Rides.List[data.Ride] then
		return
	end
	local model = if typeof(data.Model) == "Instance" and data.Model:IsA("Model") and data.Model.Parent then data.Model else nil
	local at = if typeof(data.At) == "Vector3" then data.At else (model and model:GetPivot().Position)
	if not at then
		return
	end
	local mine = data.UserId == localPlayer.UserId
	local camera = workspace.CurrentCamera
	if not mine and camera and (camera.CFrame.Position - at).Magnitude > X.Far then
		return
	end
	local ok, err = pcall(run, { Ride = data.Ride, Why = data.Why, At = at, Model = model, Mine = mine })
	if not ok and not warned then
		warned = true
		warn("[RideFX]", kind, err)
	end
end

function RideFX.Start()
	local conns: { [Player]: RBXScriptConnection } = {}
	local function watch(player: Player, character: Model)
		if conns[player] then
			conns[player]:Disconnect()
		end
		local born = false -- quem entrou no meio já está andando: não sobe de novo
		local function refresh()
			local id = character:GetAttribute("Ride")
			if type(id) == "string" and Config.Rides.List[id] then
				start(character, id)
				local ride = riding[character] and riding[character].Ride
				if ride and born then
					ride.Mount()
				end
			else
				stop(character)
			end
		end
		conns[player] = character:GetAttributeChangedSignal("Ride"):Connect(refresh)
		task.spawn(function()
			character:WaitForChild("HumanoidRootPart", 10)
			refresh()
			born = true
		end)
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			watch(player, character)
		end)
		player.CharacterRemoving:Connect(stop)
		if player.Character then
			watch(player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	Players.PlayerRemoving:Connect(function(player: Player)
		if conns[player] then
			conns[player]:Disconnect()
			conns[player] = nil
		end
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local event = remotes:WaitForChild("Event") :: RemoteEvent
	event.OnClientEvent:Connect(on)
end

RideFX.On = on -- (a conferência ao vivo chama daqui)

return RideFX
