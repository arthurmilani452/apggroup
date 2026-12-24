--[[
	SkateFX (ModuleScript em StarterPlayer > StarterPlayerScripts): quem anda de skate rema, dobra o joelho, tomba na curva, bate o rabo no pulo e freia
	(Task 112), e a prancha vai junto. Só na tela de cada um: a velocidade, a altura do pulo e o encaixe do servidor não mudam.
	  • SkateFX.Ride(model) -> Ride?   quem chama é o EscapeFX, quando o atributo Skate liga; nil = boneco antigo (R6), fica a pose de sempre
	      ride.Pose(now)               a pose deste quadro (a opção `pose` do BodyAnim) e, junto, a prancha embaixo dos pés
	      ride.Mount()                 acabou de subir: joga a prancha no chão e pula em cima
	      ride.Stop()                  devolve a prancha ao encaixe do servidor
	As contas e os movimentos são do Shared/SkateRules (animado no Blender); aqui só se lê o corpo de verdade: a velocidade, a curva e o chão embaixo.
	Quanto mais longe, menos vezes por segundo (Config.FX.Escape.Skate: Near, Mid; depois do Config.BodyAnim.Far, nada). "Gráficos baixos": metade das
	vezes, sem poeira nem faísca. "Menos movimento": a pose de andar, parada, e a prancha quieta.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local EscapeFxRules = require(Shared:WaitForChild("EscapeFxRules"))
local SkateRules = require(Shared:WaitForChild("SkateRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))

local SkateFX = {}

export type Ride = { Pose: (now: number) -> { [string]: CFrame }?, Mount: () -> (), Stop: () -> () }
type Piece = { weld: Weld, base: CFrame, deck: boolean }

local X = Config.FX.Escape.Skate
local DECK = { Prancha = true, Lixa = true, Raio = true } -- o que tomba com o pé; o resto (eixo e roda) fica no chão
local DOWN = 60 -- até onde se procura o chão no pulo (studs)
local localPlayer = Players.LocalPlayer

local function has(attribute: string): boolean
	return localPlayer ~= nil and localPlayer:GetAttribute(attribute) == true
end

-- as peças do skate soldadas na raiz e as medidas da prancha; nil = ainda não chegou
local function piecesOf(model: Model, root: BasePart): ({ Piece }?, any)
	local skate = model:FindFirstChild("Skate")
	local pieces: { Piece } = {}
	local plank, size, floor = nil :: Vector3?, Vector3.zero, math.huge
	for _, d in if skate then skate:GetDescendants() else {} do
		local on = if d:IsA("Weld") and d.Part0 == root then d.Part1 else nil
		if on then
			local label = string.match(on.Name, "^(.-)_%x%x%x%x%x%x") or on.Name
			local r, s = d.C0.Rotation, on.Size
			local box = r.RightVector:Abs() * s.X + r.UpVector:Abs() * s.Y + r.LookVector:Abs() * s.Z
			table.insert(pieces, { weld = d, base = d.C0, deck = DECK[label] == true })
			if label == "Prancha" then
				plank, size = d.C0.Position, box
			elseif label == "Roda" then
				floor = math.min(floor, d.C0.Position.Y - box.Y / 2)
			end
		end
	end
	if not plank or floor == math.huge then
		return nil, nil
	end
	return pieces, SkateRules.Board(Vector3.new(plank.X, floor, plank.Z), size, plank.Y + size.Y / 2 - floor)
end

function SkateFX.Ride(model: Model): Ride?
	local root = model:FindFirstChild("HumanoidRootPart")
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not (root and root:IsA("BasePart") and humanoid) or humanoid.RigType ~= Enum.HumanoidRigType.R15 then
		return nil
	end
	local rider = SkateRules.New(root.Position.X + root.Position.Z) -- cada um num ponto diferente do balanço
	local input = { Speed = 0, Turn = 0, Rise = 0, Ground = true, Height = 0, Gravity = 196.2, Carry = false, Still = false }
	local pieces: { Piece }? = nil
	local rig: any = nil
	local joints: { [string]: CFrame }? = nil
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { model, FX.Folder() }
	params.RespectCanCollide = true
	local last, looked, frame, sparked, mounted, stopped = os.clock(), 0, 0, 0, 0, false
	local rolling = true -- as rodas no chão: é aí que o risco nasce

	local function facing(): number
		local look = root.CFrame.LookVector
		return math.atan2(-look.X, -look.Z)
	end
	local yaw = facing()

	-- o skate pode chegar um instante depois do atributo, e chega de novo quando a pessoa sai de vista e volta
	local function ready(now: number): boolean
		if rig and pieces and pieces[1].weld.Parent then
			return true
		elseif now - looked < 0.2 then
			return false
		end
		looked = now
		local links = BodyAnim.Links(model, SkateRules.Joints)
		local found, board = piecesOf(model, root)
		if not links or not found then
			return false
		end
		local foot = model:FindFirstChild("RightFoot")
		local half = if foot and foot:IsA("BasePart") then foot.Size.Y / 2 else 0.156 * root.Size.Y / 2
		pieces, rig = found, SkateRules.Rig(links, board, links.RightAnkle.C1.Position.Y + half)
		return true
	end

	local function dust(events: any, pose: any, now: number, ground: number)
		local at = root.CFrame
		if events.Push then -- atrás do pé que empurrou, para trás e para cima
			local foot = (at * pose.Feet.Right).Position
			FX.Puff(CFrame.lookAlong(Vector3.new(foot.X, ground + 0.15, foot.Z), Vector3.new(-at.LookVector.X, 0.45, -at.LookVector.Z)), X.Dust)
		end
		if events.Land then
			FX.Puff(CFrame.lookAlong(Vector3.new(at.X, ground + 0.15, at.Z), Vector3.yAxis), X.Slam, events.Land)
		end
		if events.Brake and now - sparked > 0.1 then -- o rabo riscando o chão
			sparked = now
			local tail = (at * pose.Deck * CFrame.new(rig.Board.At + Vector3.new(0, 0.5, rig.Board.Half))).Position
			FX.Puff(CFrame.lookAlong(Vector3.new(tail.X, ground + 0.1, tail.Z), Vector3.new(-at.LookVector.X, 0.5, -at.LookVector.Z)), X.Scrape)
		end
	end

	local ride = {}
	function ride.Pose(now: number): { [string]: CFrame }?
		if stopped or not ready(now) then
			return nil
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
		local feet = humanoid.HipHeight + root.Size.Y / 2
		local hit = workspace:Raycast(root.Position, Vector3.new(0, -DOWN, 0), params)
		local gap = (if hit then hit.Distance else DOWN) - feet
		input.Speed = math.sqrt(v.X * v.X + v.Z * v.Z)
		input.Turn = if dt > 1e-3 then EscapeFxRules.YawTurn(yaw, new) / dt else 0
		input.Rise, input.Height = v.Y, gap
		input.Ground = gap < 0.12 or (gap < 0.6 and v.Y < X.Jump)
		if input.Ground ~= rolling then
			rolling = input.Ground
			FX.SkateTrail(model, rolling)
		end
		input.Gravity = workspace.Gravity
		input.Carry = (tonumber(model:GetAttribute("Carrying")) or 0) > 0
		input.Still = has("LessMotion") or BodyAnim.Taken(model)
		yaw = new
		SkateRules.Step(rider, input, dt, model:GetAttribute("SkateStyle"), X)
		local pose = SkateRules.Solve(rig, rider)
		for _, p in pieces or {} do
			p.weld.C0 = (if p.deck then pose.Deck else pose.Wheels) * p.base
		end
		if not low and not input.Still and away < X.Near then
			dust(rider.Events, pose, now, root.Position.Y - feet)
		end
		joints = pose.Joints
		if input.Carry then -- esse braço é de quem segura o malote (o clipe Carry, que toca por baixo)
			pose.Joints.RightShoulder, pose.Joints.RightElbow, pose.Joints.RightWrist = nil, nil, nil
		end
		return joints
	end

	function ride.Mount()
		local now = os.clock()
		if now - mounted > 0.8 and not has("LessMotion") then
			mounted = now
			SkateRules.Mount(rider)
		end
	end

	function ride.Stop()
		stopped = true
		for _, p in pieces or {} do
			p.weld.C0 = p.base
		end
	end
	return ride
end

return SkateFX
