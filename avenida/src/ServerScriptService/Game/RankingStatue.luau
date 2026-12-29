--[[
	RankingStatue (servidor): o boneco do primeiro lugar em cima do painel grande dos mais ricos (o ponto Statue do Board_Now), de coroa.
	  RankingStatue.Set(id)  - o UserId do primeiro (nil: ninguém, o boneco some). Volta na hora: tudo que espera roda em outra thread
	- A roupa é a da conta (Players:GetHumanoidDescriptionFromUserId), montada pelo mesmo caminho dos seguranças, com o prazo
	  Config.Ranking.Statue.Timeout. Deu erro ou demorou: entra um boneco simples, dourado, com a coroa, e a próxima leitura do
	  ranking tenta a roupa de novo. O boneco de antes só sai quando o novo está pronto.
	- Puro enfeite: ancorado, sem script, nada colide, sente toque ou entra em consulta.
	- A coroa é o modelo Coroa do Blender (Models3D); sem ele, uma de peças.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)

local RankingStatue = {}

local S = Config.Ranking.Statue
local GOLD, DARK, RED = Color3.fromRGB(255, 200, 61), Color3.fromRGB(240, 160, 40), Color3.fromRGB(240, 56, 80)
local PEDESTAL = 0.4 -- a altura do disco em que ele pisa
local HEAD = 1.2 -- a largura da cabeça para a qual a coroa foi desenhada

local wanted: number? = nil -- o primeiro de agora
local dressed = false -- o boneco no mapa já está com a roupa dele
local turn = 0 -- cada pedido novo cancela o que ainda está montando
local current: Model? = nil

-- o corpo com a roupa da conta (espera o Roblox; pode dar erro). A conferência ao vivo troca esta função
function RankingStatue.Outfit(id: number): Model?
	local desc = Players:GetHumanoidDescriptionFromUserId(id)
	desc.HatAccessory = "" -- a coroa fica no lugar do chapéu
	local model = Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
	desc:Destroy()
	return model
end

-- Outfit com prazo: nil se der erro ou demorar (o que chegar tarde é jogado fora)
local function outfit(id: number): Model?
	if id < 1 then -- os jogadores do teste do Studio (-1, -2) não têm conta: vai o simples
		return nil
	end
	local done, gaveUp = false, false
	local result: Model? = nil
	task.spawn(function()
		local ok, model = pcall(RankingStatue.Outfit, id)
		done = true
		if not ok then
			warn("[RankingStatue] a roupa do primeiro lugar não veio:", model)
		elseif typeof(model) == "Instance" and model:IsA("Model") then
			if gaveUp then
				model:Destroy()
			else
				result = model
			end
		end
	end)
	local deadline = os.clock() + S.Timeout
	while not done and os.clock() < deadline do
		task.wait(0.1)
	end
	gaveUp = not done
	return result
end

local function piece(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape or Enum.PartType.Block
	p.Size = size
	p.CFrame = at
	p.Color = color
	p.Material = Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Anchored = true
	p.Parent = parent
	return p
end

local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox nasce deitado no X

-- o troféu: um boneco dourado, redondo, com os pés em y = 0, de frente para -Z
local function simple(): Model
	local model = Instance.new("Model")
	local cylinder, ball = Enum.PartType.Cylinder, Enum.PartType.Ball
	for _, side in { -1, 1 } do
		piece(model, "Leg", Vector3.new(1.9, 0.95, 0.95), CFrame.new(side * 0.5, 0.95, 0) * UPRIGHT, DARK, cylinder)
		piece(model, "Arm", Vector3.new(1.8, 0.7, 0.7), CFrame.new(side * 1.3, 2.75, 0) * CFrame.Angles(0, 0, math.rad(side * 14)) * UPRIGHT, DARK, cylinder)
		piece(model, "Hand", Vector3.one * 0.75, CFrame.new(side * 1.52, 1.85, 0), GOLD, ball)
	end
	piece(model, "Torso", Vector3.new(2, 1.9, 1.9), CFrame.new(0, 2.8, 0) * UPRIGHT, GOLD, cylinder)
	piece(model, "Head", Vector3.new(1.3, 1.3, 1.3), CFrame.new(0, 4.35, 0), GOLD, ball)
	return model
end

local function crown(parent: Instance, at: CFrame, scale: number)
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild("Coroa")
	if template and template:IsA("Model") then
		local clone = template:Clone()
		local pivot = clone:FindFirstChild("Pivot", true)
		if pivot and pivot:IsA("BasePart") then
			clone.WorldPivot = pivot.CFrame
		end
		clone:ScaleTo(scale)
		clone:PivotTo(at)
		clone.Name = "Crown"
		clone.Parent = parent
		return
	end
	local model = Instance.new("Model")
	model.Name = "Crown"
	piece(model, "Ring", Vector3.new(0.42, 1.3, 1.3) * scale, at * CFrame.new(0, 0.21 * scale, 0) * UPRIGHT, GOLD, Enum.PartType.Cylinder)
	for k = 0, 4 do
		local turnTo = CFrame.Angles(0, math.rad(72 * k), 0)
		piece(model, "Tip", Vector3.one * 0.36 * scale, at * turnTo * CFrame.new(0, 0.5 * scale, -0.5 * scale), GOLD, Enum.PartType.Ball)
	end
	piece(model, "Jewel", Vector3.one * 0.3 * scale, at * CFrame.new(0, 0.22 * scale, -0.62 * scale), RED, Enum.PartType.Ball)
	model.Parent = parent
end

-- parado e sem encostar em nada
local function quiet(model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
		end
	end
end

-- a altura (mundo) do ponto mais baixo e do mais alto de uma peça
local function reach(p: BasePart): (number, number)
	local cf, half = p.CFrame, p.Size / 2
	local h = math.abs(cf.RightVector.Y) * half.X + math.abs(cf.UpVector.Y) * half.Y + math.abs(cf.LookVector.Y) * half.Z
	return cf.Y - h, cf.Y + h
end

-- põe o corpo em pé em `at` (o ponto dos pés, a frente em -Z), na altura S.Height, com o disco embaixo e a coroa na cabeça
local function stand(body: Model, at: CFrame): Model
	for _, d in body:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
		elseif d:IsA("Humanoid") then -- fica: sem ele o Roblox não desenha a camisa e a calça
			d.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
			d.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
			d.EvaluateStateMachine = false
		end
	end
	local head = body:FindFirstChild("Head") :: BasePart
	local root = body:FindFirstChild("HumanoidRootPart") :: BasePart?
	local low = math.huge
	for _, d in body:GetChildren() do -- os membros (o cabelo e os outros acessórios ficam dentro dos Accessory)
		if d:IsA("BasePart") and d ~= root then
			low = math.min(low, (reach(d)))
		end
	end
	local _, top = reach(head)
	local from = if root then root.CFrame else CFrame.new(0, 0, 0)
	body.PrimaryPart = nil -- com ela, o pivô seria o meio do corpo
	body.WorldPivot = CFrame.new(from.X, low, from.Z) * from.Rotation
	body:ScaleTo(S.Height / math.max(1, top - low))
	body:PivotTo(at * CFrame.new(0, PEDESTAL, 0))

	-- a coroa: em cima da cabeça; com cabelo alto, em cima dele (até meia cabeça)
	local bottom, crest = reach(head)
	local limit = crest + (crest - bottom) * 0.5
	for _, d in body:GetChildren() do
		if d:IsA("Accessory") and d.AccessoryType == Enum.AccessoryType.Hair then
			local handle = d:FindFirstChild("Handle")
			if handle and handle:IsA("BasePart") then
				local _, hair = reach(handle)
				crest = math.max(crest, math.min(hair, limit))
			end
		end
	end
	local size = math.clamp(math.max(head.Size.X, head.Size.Z) / HEAD, 0.6, 1.6) * S.CrownScale
	crown(body, CFrame.new(head.Position.X, crest - 0.12 * size, head.Position.Z) * at.Rotation, size)
	piece(body, "Pedestal", Vector3.new(PEDESTAL, 3.2, 3.2), at * CFrame.new(0, PEDESTAL / 2, 0) * UPRIGHT, GOLD, Enum.PartType.Cylinder)
	quiet(body)
	body.Name = "Statue"
	return body
end

local function point(): Attachment?
	local map = Workspace:FindFirstChild("Map")
	local boards = map and map:FindFirstChild("Ranking")
	local board = boards and boards:FindFirstChild("Board_Now")
	local anchor = board and board:FindFirstChild("Anchor")
	local found = anchor and anchor:FindFirstChild("Statue")
	return if found and found:IsA("Attachment") then found else nil
end

local function put(model: Model?)
	if current then
		current:Destroy()
	end
	current = model
	local spot = point()
	if model and spot then
		model.Parent = spot:FindFirstAncestor("Ranking")
		task.delay(0.3, quiet, model) -- o Humanoid liga a colisão do tronco quando entra no mundo (medido)
	end
end

function RankingStatue.Set(id: number?)
	if id == wanted and (dressed or id == nil) then
		return
	end
	local changed = id ~= wanted
	wanted = id
	turn += 1
	if id == nil then
		put(nil)
		return
	end
	local mine = turn
	task.spawn(function()
		local ok, err = pcall(function()
			local spot = point()
			if not spot then
				return
			end
			local body = outfit(id)
			if mine ~= turn then
				if body then
					body:Destroy()
				end
				return
			end
			if body then
				local fine, model = pcall(stand, body, spot.WorldCFrame)
				if fine then
					dressed = true
					put(model)
					return
				end
				warn("[RankingStatue] a roupa veio, mas não deu para montar:", model)
				body:Destroy()
			end
			dressed = false
			if changed or not current then -- sem roupa: o simples (se já é o simples deste mesmo primeiro, fica como está)
				put(stand(simple(), spot.WorldCFrame))
			end
		end)
		if not ok then
			warn("[RankingStatue] o boneco do primeiro lugar falhou:", err)
		end
	end)
end

return RankingStatue
