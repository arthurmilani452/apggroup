--[[
	PedestrianBodies: os corpos dos pedestres das calçadas (Task 34, spec A.5). Quem anda com eles é a tela de cada jogador
	(StarterPlayerScripts/Pedestrians); o servidor só monta os modelos, uma vez, e põe em ReplicatedStorage.PedestrianBodies.
	- Um R15 de verdade do Roblox por roupa de Config.PedestrianLook.Clothes (Config.Pedestrians.Outfits corpos), pelo mesmo
	  caminho do GuardBody: Players:CreateHumanoidModelFromDescription com as cores do HumanoidDescription e o prazo
	  Config.GuardLook.BuildTimeout. Depois, peça por peça: mãos (e antebraço/canela na manga curta/bermuda) da cor da pele,
	  quadril da cor da calça, sapato; cabelo (ou boné) soldado na cabeça. Sem corpo de blocos reserva: o que não montar fica de
	  fora (e sem nenhum, a pasta não aparece e a tela não mostra pedestre).
	- Puro enfeite: nenhuma peça colide, entra em consulta ou dispara toque; a HumanoidRootPart fica ancorada (a tela move o
	  boneco pelo CFrame dela) e as outras peças vêm junto pelas juntas (Motor6D), sem massa. Sem scripts (o Animate sai) e sem
	  Humanoid: um AnimationController com Animator toca as animações na tela, sem estado de física nem nome em cima da cabeça.
	  O atributo HipHeight guarda a altura do quadril que o Roblox calculou (a tela põe o pé no chão com ela) e Outfit, a roupa.
	- Não segura o servidor: monta numa thread, um de cada vez (os seguranças vêm primeiro na SYSTEMS do Main). A pasta vai para
	  o ReplicatedStorage assim que o primeiro corpo fica pronto (revisão final: o primeiro jogador num servidor novo não fica
	  sem pedestres), com o atributo Count = os corpos que ainda vão estar lá (Outfits enquanto monta; no fim, os que montaram)
	  e, no fim, Ready = true. A tela espera até ter Count corpos ou o Ready.
	  PedestrianBodies.Init()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local PedestrianBodies = {}

local FOLDER = "PedestrianBodies"
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox tem o eixo em X: assim fica em pé

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- CreateHumanoidModelFromDescription com prazo (o do GuardBody, sem cair para os blocos): nil se der erro ou passar do prazo
local function createRig(desc: HumanoidDescription): Model?
	local done, gaveUp = false, false
	local result: Model? = nil
	task.spawn(function()
		local ok, model = pcall(Players.CreateHumanoidModelFromDescription, Players, desc, Enum.HumanoidRigType.R15)
		done = true
		if ok and typeof(model) == "Instance" and model:IsA("Model") then
			if gaveUp then
				model:Destroy() -- chegou tarde: esse pedestre fica de fora
			else
				result = model
			end
		end
	end)
	local deadline = os.clock() + Config.GuardLook.BuildTimeout
	while not done and os.clock() < deadline do
		task.wait(0.1)
	end
	gaveUp = not done
	return result
end

-- peça enfeite soldada em `limb` (no espaço do membro: frente = -Z), sem colisão, consulta, toque nem massa
local function piece(model: Model, limb: BasePart, name: string, size: Vector3, offset: CFrame, color: Color3, shape: Enum.PartType?)
	local p = Instance.new("Part")
	p.Name = name
	if shape then
		p.Shape = shape
	end
	p.Size = size
	p.Color = color
	p.Material = Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CFrame = limb.CFrame * offset
	local weld = Instance.new("Weld")
	weld.Name = "LookWeld"
	weld.Part0 = limb
	weld.Part1 = p
	weld.C0 = offset
	weld.Parent = p
	p.Parent = model
end

-- o corpo da roupa número k (1 a Outfits); nil se o Roblox não montar
local function build(k: number): Model?
	local look = Config.PedestrianLook
	local clothes = look.Clothes[k]
	local skin = rgb(look.Skins[(k - 1) % #look.Skins + 1])
	local shirt, pants = rgb(clothes.Shirt), rgb(clothes.Pants)
	local desc = Instance.new("HumanoidDescription")
	desc.HeadColor = skin
	desc.TorsoColor = shirt
	desc.LeftArmColor = shirt
	desc.RightArmColor = shirt
	desc.LeftLegColor = pants
	desc.RightLegColor = pants
	if clothes.Scale then
		desc.HeightScale = clothes.Scale[1]
		desc.WidthScale = clothes.Scale[2]
		desc.DepthScale = clothes.Scale[3]
	end
	local model = createRig(desc)
	desc:Destroy()
	if not model then
		return nil
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	local head = model:FindFirstChild("Head")
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not (root and root:IsA("BasePart") and head and head:IsA("BasePart") and humanoid) then
		model:Destroy()
		return nil
	end
	model.Name = "Pedestrian" .. k
	model:SetAttribute("Outfit", k)
	model:SetAttribute("HipHeight", humanoid.HipHeight)
	-- as cores peça por peça (o BodyColors pintaria o membro inteiro: a mão da cor da manga)
	local forearm = if clothes.ShortSleeves then skin else shirt
	local shin = if clothes.Shorts then skin else pants
	local paint = {
		LowerTorso = pants,
		LeftLowerArm = forearm,
		RightLowerArm = forearm,
		LeftHand = skin,
		RightHand = skin,
		LeftLowerLeg = shin,
		RightLowerLeg = shin,
		LeftFoot = rgb(look.Shoes),
		RightFoot = rgb(look.Shoes),
	}
	for name, color in paint do
		local p = model:FindFirstChild(name)
		if p and p:IsA("BasePart") then
			p.Color = color
		end
	end
	-- o cabelo (a copa redonda em cima da cabeça) ou o boné (a copa e a aba para a frente)
	local H = head.Size
	local radius = math.max(H.X, H.Z) / 2 + 0.06
	local cap = clothes.Cap
	piece(model, head, "Hair", Vector3.new(0.5, radius * 2, radius * 2), CFrame.new(0, H.Y * 0.5 - 0.12, 0.04) * UPRIGHT,
		rgb(cap or clothes.Hair), Enum.PartType.Cylinder)
	if cap then
		piece(model, head, "CapBrim", Vector3.new(H.X * 0.9, 0.08, 0.6), CFrame.new(0, H.Y * 0.5 - 0.3, -radius - 0.2), rgb(cap))
	end
	-- sem scripts e sem Humanoid: o Animator do AnimationController toca as animações na tela
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("BodyColors") then
			d:Destroy()
		end
	end
	humanoid:Destroy()
	local controller = Instance.new("AnimationController")
	controller.Name = "AnimationController"
	Instance.new("Animator").Parent = controller
	controller.Parent = model
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Massless = true
			d.Anchored = d == root
		end
	end
	root.Transparency = 1
	model.PrimaryPart = root
	return model
end

function PedestrianBodies.Init()
	task.spawn(function()
		local folder = Instance.new("Folder")
		folder.Name = FOLDER
		folder:SetAttribute("Count", Config.Pedestrians.Outfits) -- enquanto monta: todos; no fim, os que montaram
		local count = 0
		for k = 1, Config.Pedestrians.Outfits do
			local ok, body = pcall(build, k)
			if ok and body then
				body.Parent = folder
				count += 1
				if folder.Parent == nil then
					folder.Parent = ReplicatedStorage -- o primeiro corpo pronto já publica a pasta
				end
			elseif not ok then
				warn("[PedestrianBodies] o corpo " .. k .. " falhou:", body)
			end
		end
		if count == 0 then
			folder:Destroy() -- sem corpos, sem pedestres (a tela desiste em silêncio)
			return
		end
		folder:SetAttribute("Count", count)
		folder:SetAttribute("Ready", true)
	end)
end

return PedestrianBodies
