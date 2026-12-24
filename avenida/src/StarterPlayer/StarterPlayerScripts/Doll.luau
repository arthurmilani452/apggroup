--[[
	Doll (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O boneco da própria pessoa dentro de um quadro da tela (um ViewportFrame): parado, dançando ou correndo, já com a fantasia, o objeto da dança e
	o rastro. É uma cópia só para olhar: sem física, sem scripts e sem o malote; cada membro vai para o lugar pela conta das juntas, quadro a quadro.
	  Doll.New(area, look) -> doll?   nil: a pessoa ainda não tem corpo, ou está escondida (quem chama põe uma imagem)
	      look: { Costume?, Clip?, Trail?, At?, Yaw?, Fill?, ZIndex? }
	      Clip: o nome no BodyClips (sem ele, parado); Trail: corre com esse rastro, visto por trás; At: fica parado nesse segundo;
	      Yaw: para que lado olha (graus); Fill: quanto do quadro ele enche (1)
	  doll.Show(look)   troca o que ele está fazendo
	  doll.View         o ViewportFrame: sumiu o quadro, some tudo
	Dá para girar com o dedo. "Menos movimento" e gráficos baixos: uma pose parada.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Costume = require(Shared:WaitForChild("Costume"))
local StoreFX = require(script.Parent:WaitForChild("StoreFX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Doll = {}

export type Look = { Costume: string?, Clip: string?, Trail: string?, At: number?, Yaw: number?, Fill: number?, ZIndex: number? }
export type Doll = { View: ViewportFrame, Show: (Look) -> () }
type Link = { Name: string, From: BasePart, To: BasePart, C0: CFrame, C1: CFrame, Rest: CFrame? }
type Hook = { Part: BasePart, Limb: BasePart, Offset: CFrame }

local player = Players.LocalPlayer
local FOV = 28
local FPS = 1 / 30
local PACE = 15 -- studs/s de quem corre no quadro
local R6_PIVOT = CFrame.new(0, -1, 0) -- igual ao BodyAnim: no boneco antigo a junta da raiz fica no meio do tronco

-- de pé, com os braços um pouco soltos (radianos, como o BodyClips.Sample devolve)
local STAND = {
	Root = { 0, 0, 0, 0, 0, 0 }, RightShoulder = { 0.05, 0, 0.13 }, LeftShoulder = { 0.05, 0, -0.13 }, RightElbow = { 0.22, 0, 0 }, LeftElbow = { 0.22, 0, 0 },
	RightHip = { 0, 0, 0.05 }, LeftHip = { 0, 0, -0.05 },
}

-- a corrida
local function run(t: number): { [string]: { number } }
	local s, c = math.sin(t * 9.6), math.cos(t * 9.6)
	return {
		Root = { -0.2, 0, 0, 0, 0.12 * math.abs(c) - 0.1, 0 }, Waist = { -0.06, s * 0.16, 0 }, Neck = { 0.2, -s * 0.12, 0 },
		RightHip = { 0.25 + s * 0.85, 0, 0.03 }, LeftHip = { 0.25 - s * 0.85, 0, -0.03 }, RightKnee = { -0.35 - 1.1 * math.max(0, c), 0, 0 }, LeftKnee = { -0.35 - 1.1 * math.max(0, -c), 0, 0 },
		RightShoulder = { -s * 0.95, 0, 0.12 }, LeftShoulder = { s * 0.95, 0, -0.12 }, RightElbow = { 1.45, 0, 0 }, LeftElbow = { 1.45, 0, 0 },
	}
end

-- a cópia: só o corpo, a roupa e os acessórios
local function copy(character: Model): Model?
	local before = character.Archivable
	character.Archivable = true
	local clone = character:Clone()
	character.Archivable = before
	if not clone then
		return nil
	end
	for _, child in clone:GetChildren() do
		local body = child:IsA("BasePart") or child:IsA("Accessory") or child:IsA("Clothing") or child:IsA("ShirtGraphic") or child:IsA("BodyColors") or child:IsA("CharacterMesh") or child:IsA("Humanoid")
		if not body then
			child:Destroy()
		end
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide = true, false
		elseif d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Beam") or d:IsA("LayerCollector") then
			d:Destroy()
		end
	end
	local humanoid = clone:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.EvaluateStateMachine = false
	end
	Costume.Wear(clone, nil) -- a fantasia de verdade não veio: devolve o cabelo que ela escondia
	return clone
end

-- as juntas, da raiz para as pontas
local function links(model: Model, root: BasePart): { Link }
	local all: { Link } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and d.Part1 then
			table.insert(all, { Name = d.Name, From = d.Part0, To = d.Part1, C0 = d.C0, C1 = d.C1 } :: any)
		elseif d:IsA("AnimationConstraint") then
			local a, b = d.Attachment0, d.Attachment1
			local from, to = a and a.Parent, b and b.Parent
			if a and b and from and from:IsA("BasePart") and to and to:IsA("BasePart") then
				table.insert(all, { Name = d.Name, From = from, To = to, C0 = a.CFrame, C1 = b.CFrame } :: any)
			end
		end
	end
	local old = false
	for _, link in all do
		old = old or link.Name == "Right Shoulder"
	end
	local order: { Link }, reached = {}, { [root] = true } :: { [BasePart]: boolean }
	local grew = true
	while grew do
		grew = false
		for i = #all, 1, -1 do
			local link = all[i]
			if reached[link.From] and not reached[link.To] then
				reached[link.To] = true
				link.Rest = if old then link.C0.Rotation else nil
				table.insert(order, table.remove(all, i) :: Link)
				grew = true
			end
		end
	end
	return order
end

-- junta a `found` o que está preso num membro (acessório, fantasia) e quanto fica longe dele; quem não está preso em nada sai
local function hooks(model: Model, limbs: { [BasePart]: boolean }, found: { Hook }): { Hook }
	local near: { [BasePart]: { BasePart } } = {}
	local function join(a: any, b: any)
		if a and b and a:IsA("BasePart") and b:IsA("BasePart") then
			near[a], near[b] = near[a] or {}, near[b] or {}
			table.insert(near[a], b)
			table.insert(near[b], a)
		end
	end
	local glue = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
			table.insert(glue, d)
		elseif d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			join(d.Part0, d.Part1)
			table.insert(glue, d)
		elseif d:IsA("RigidConstraint") then
			join(d.Attachment0 and d.Attachment0.Parent, d.Attachment1 and d.Attachment1.Parent)
			table.insert(glue, d)
		end
	end
	local done = table.clone(limbs)
	for _, hook in found do
		done[hook.Part] = true
	end
	for limb in limbs do
		local todo = { limb }
		while #todo > 0 do
			for _, part in near[table.remove(todo) :: BasePart] or {} do
				if not done[part] then
					done[part] = true
					table.insert(found, { Part = part, Limb = limb, Offset = limb.CFrame:ToObjectSpace(part.CFrame) })
					table.insert(todo, part)
				end
			end
		end
	end
	for _, d in glue do
		d:Destroy() -- daqui em diante quem põe cada peça no lugar é a conta
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			if not done[d] then
				d:Destroy()
			else
				d.Anchored = true
			end
		end
	end
	return found
end

function Doll.New(area: GuiObject, first: Look): Doll?
	local character = player.Character
	if not character or character:GetAttribute("Hidden") == true or not character:FindFirstChild("HumanoidRootPart") then
		return nil
	end
	local model = copy(character)
	local root = model and model:FindFirstChild("HumanoidRootPart")
	if not model or not root or not root:IsA("BasePart") then
		return nil
	end
	local body = links(model, root)
	if #body < 5 then
		model:Destroy()
		return nil
	end
	local limbs: { [BasePart]: boolean } = { [root] = true }
	for _, link in body do
		limbs[link.To] = true
	end
	root.Transparency = 1
	local held = hooks(model, limbs, {})
	local scale = root.Size.Y / 2
	local view: ViewportFrame = UI.create("ViewportFrame", {
		Name = "Doll", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Ambient = Color3.fromRGB(186, 186, 200), LightColor = Color3.fromRGB(255, 250, 238), LightDirection = Vector3.new(-0.6, -0.9, 0.9),
		ZIndex = first.ZIndex or 6, Parent = area,
	})
	local camera = UI.create("Camera", { FieldOfView = FOV, Parent = view })
	view.CurrentCamera = camera
	model.Parent = view

	local look: Look = first
	local clip: any, clothes: string?, drop: (() -> ())?, trail: any = nil, nil, nil, nil
	local started, turned, dragged = os.clock(), 0, false
	local sampled: { [string]: { number } } = {}

	local function place(at: CFrame, pose: { [string]: { number } })
		(root :: BasePart).CFrame = at
		for _, link in body do
			local v = pose[link.Name]
			local turn = CFrame.identity
			if v then
				turn = CFrame.Angles(v[1], v[2], v[3])
				if link.Name == "Root" or link.Name == "RootJoint" then
					turn = CFrame.new((v[4] or 0) * scale, (v[5] or 0) * scale, (v[6] or 0) * scale) * turn
					turn = if link.Rest then R6_PIVOT * turn * R6_PIVOT:Inverse() else turn
				end
				turn = if link.Rest then link.Rest:Inverse() * turn * link.Rest else turn
			end
			link.To.CFrame = link.From.CFrame * link.C0 * turn * link.C1:Inverse()
		end
		for _, hook in held do
			hook.Part.CFrame = hook.Limb.CFrame * hook.Offset
		end
	end

	-- a câmera: de frente (ou de trás, com o rastro), na distância em que o corpo todo cabe
	local function frame(at: CFrame, yaw: number)
		local px = view.AbsoluteSize
		local aspect = if px.Y > 0 then math.clamp(px.X / px.Y, 0.4, 2.5) else 1
		local tall, wide, aim = 6.9 * scale, 5 * scale, at.Position + Vector3.new(0, 0.05 * scale, 0)
		if look.Trail then
			tall, wide, aim = 7.4 * scale, 6.4 * scale, (at * CFrame.new(0, -0.6 * scale, 3.4 * scale)).Position
		end
		local half = math.tan(math.rad(FOV / 2))
		local far = math.max(tall / 2 / half, wide / 2 / (half * aspect)) / (look.Fill or 1)
		local dir = (CFrame.Angles(0, yaw, 0) * CFrame.Angles(math.rad(7), 0, 0)).LookVector -- ele olha para -Z: 0 é de frente, um pouco de cima
		camera.CFrame = CFrame.lookAt(aim + dir * far, aim)
	end

	local function still(): boolean
		return look.At ~= nil or UI.lessMotion() or player:GetAttribute("LowGfx") == true
	end

	local function draw(dt: number)
		local t = if still() then look.At or clip and clip.Still or 0 else os.clock() - started
		if trail then
			-- corre de verdade, para a frente, com a câmera atrás: o rastro faz a curva dele sozinho
			local at = CFrame.new(0, 0, -PACE * scale * (os.clock() - started))
			place(at, run(os.clock() - started))
			trail.Step(at, Vector3.new(0, 0, -PACE * scale), at.Y - 3.1 * scale, true, dt)
			frame(at, math.rad(look.Yaw or 152) + turned)
			return
		end
		local pose: any = if clip then BodyClips.Sample(clip, (BodyClips.Cursor(clip, t, nil, 1, true)), sampled) else STAND
		if (body[1] :: Link).Rest then
			pose = BodyClips.ToR6(pose)
		end
		place(CFrame.identity, pose)
		-- sem dança, ele vai virando para mostrar a roupa por todos os lados
		local sway = if clip or dragged or still() then 0 else math.sin(t * 0.9) * 0.9
		frame(CFrame.identity, math.rad(look.Yaw or -22) + turned + sway)
	end

	local function show(new: Look)
		look = new
		if clothes ~= new.Costume then
			clothes = new.Costume
			local kept: { Hook } = {}
			for _, hook in held do -- as peças da fantasia de antes saem com ela
				if not (hook.Part.Parent and hook.Part.Parent:IsA("Folder")) then
					table.insert(kept, hook)
				end
			end
			place(CFrame.identity, STAND)
			Costume.Wear(model :: Model, clothes)
			held = hooks(model :: Model, limbs, kept)
		end
		if drop then
			drop()
			drop = nil
		end
		if trail then
			trail.Destroy()
			trail = nil
		end
		clip = if new.Clip then BodyClips.Get(new.Clip) else nil
		table.clear(sampled) -- a pose de um clipe não fica sobrando no outro
		started = os.clock()
		if new.Clip and clip then
			drop = StoreFX.Hold(model :: Model, (string.gsub(new.Clip, "^Dance_", "")), view)
		elseif new.Trail then
			trail = StoreFX.Trail(new.Trail, view)
			if trail and still() then -- parado, mas com o rastro já aberto
				for _ = 1, 40 do
					started -= 1 / 30
					draw(1 / 30)
				end
			end
		end
		draw(0)
	end

	local due = 0
	local step = RunService.PreRender:Connect(function(dt)
		due += dt
		if due >= FPS and not (trail and still()) then
			draw(due)
			due = 0
		end
	end)
	view:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		draw(0)
	end)
	view.Destroying:Once(function()
		step:Disconnect()
		if drop then
			drop()
		end
	end)
	-- o dedo gira o boneco
	local finger: InputObject?, startX, startTurn = nil, 0, 0
	view.Active = true
	view.InputBegan:Connect(function(event: InputObject)
		if event.UserInputType == Enum.UserInputType.MouseButton1 or event.UserInputType == Enum.UserInputType.Touch then
			finger, startX, startTurn = event, event.Position.X, turned
		end
	end)
	view.InputChanged:Connect(function(event: InputObject)
		if finger and (event == finger or event.UserInputType == Enum.UserInputType.MouseMovement) then
			dragged, turned = true, startTurn - (event.Position.X - startX) * 0.02
		end
	end)
	view.InputEnded:Connect(function(event: InputObject)
		if event == finger or event.UserInputType == Enum.UserInputType.MouseButton1 then
			finger = nil
		end
	end)
	show(first)
	return { View = view, Show = show }
end

return Doll
