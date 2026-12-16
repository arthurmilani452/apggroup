--[[
	GuardBody: o corpo de cada segurança (Task 23, GDD 7.3). Quem cuida da IA é o Guards.
	- Personagem R15 de verdade do Roblox: Players:CreateHumanoidModelFromDescription, com as cores do corpo do
	  HumanoidDescription por tipo (Config.GuardLook) e um tom de pele pelo número do segurança. Depois, peça por
	  peça: mãos na cor da pele (e antebraço/canela em manga curta/bermuda), quadril da cor da calça, sapato.
	- Uniforme: peças soldadas (Weld) em cada membro, então acompanham a animação. Nenhuma colide, pesa, aparece em
	  raycast ou dispara toque. Ficam na pasta "Uniform" do modelo.
	- O Animate que vem no boneco é LocalScript (não roda num NPC do servidor): sai, e o Guards toca Idle/Walk/Run
	  (Config.Animations.Guard) pelo Animator com o GuardPose.
	- A HipHeight é a que o Roblox calculou para o boneco (o pé fica no chão); o Guards não troca.
	- Reserva: se o Roblox der erro ou demorar mais de Config.GuardLook.BuildTimeout, monta o corpo de blocos antigo
	  (peças soldadas, sem animação). Depois de uma demora, os próximos vão direto para os blocos por
	  Config.GuardLook.SlowRetryAfter (sem esperar o prazo de novo) e depois o R15 é tentado outra vez.
	- ReplicatedStorage > Models3D > <Kind> (com HumanoidRootPart) troca o corpo inteiro, como antes.
	Contrato com Combat, Highlights e FX: "Head" e "HumanoidRootPart" são filhos diretos do modelo.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local GuardBody = {}

export type Anim = { tracks: { [string]: AnimationTrack }, pose: string?, rate: number }

local POSES = { "Idle", "Walk", "Run" }
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- cilindro do Roblox tem o eixo em X: assim fica em pé

local slowUntil = 0 -- o Roblox demorou para montar o R15: até este os.clock() os próximos vão direto para os blocos

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function lookOf(kind: string): any
	return Config.GuardLook.Kinds[kind] or Config.GuardLook.Kinds.Posto
end

-- tom de pele do segurança número `index` (1, 2, 3...): sempre o mesmo para o mesmo número
function GuardBody.Skin(index: number): Color3
	local skins = Config.GuardLook.Skins
	return rgb(skins[(math.max(1, math.floor(index)) - 1) % #skins + 1])
end

---------------------------------------------------------------------
-- R15 do Roblox
---------------------------------------------------------------------

-- CreateHumanoidModelFromDescription com prazo: nil se der erro ou passar de BuildTimeout
local function createRig(desc: HumanoidDescription): Model?
	if os.clock() < slowUntil then
		return nil
	end
	local done, gaveUp = false, false
	local result: Model? = nil
	task.spawn(function()
		local ok, model = pcall(Players.CreateHumanoidModelFromDescription, Players, desc, Enum.HumanoidRigType.R15)
		done = true
		if not ok then
			warn("[GuardBody] CreateHumanoidModelFromDescription falhou:", model)
		elseif typeof(model) == "Instance" and model:IsA("Model") then
			if gaveUp then
				model:Destroy() -- chegou tarde: o segurança já ganhou o corpo de blocos
			else
				result = model
			end
		end
	end)
	local deadline = os.clock() + Config.GuardLook.BuildTimeout
	while not done and os.clock() < deadline do
		task.wait(0.1)
	end
	if not done then
		gaveUp = true
		slowUntil = os.clock() + Config.GuardLook.SlowRetryAfter
		warn(
			"[GuardBody] o Roblox demorou mais de "
				.. Config.GuardLook.BuildTimeout
				.. " s para montar o R15: corpo de blocos (tenta o R15 de novo em "
				.. Config.GuardLook.SlowRetryAfter
				.. " s)"
		)
	end
	return result
end

-- uma peça do uniforme presa em `limb`, em `offset` (no espaço do membro: frente = -Z, direita = +X)
local function piece(
	folder: Instance,
	limb: BasePart,
	name: string,
	size: Vector3,
	offset: CFrame,
	color: Color3,
	shape: Enum.PartType?,
	material: Enum.Material?
): Part
	local p = Instance.new("Part")
	p.Name = name
	if shape then
		p.Shape = shape
	end
	p.Size = size
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Anchored = false
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.CastShadow = math.max(size.X, size.Y, size.Z) >= 1
	p.CFrame = limb.CFrame * offset
	local weld = Instance.new("Weld")
	weld.Name = "UniformWeld"
	weld.Part0 = limb
	weld.Part1 = p
	weld.C0 = offset
	weld.Parent = p
	p.Parent = folder
	return p
end

-- boné (copa redonda, aba para a frente) com ou sem distintivo
local function cap(folder: Instance, head: BasePart, color: Color3, badge: boolean)
	local H = head.Size
	local radius = math.max(H.X, H.Z) / 2 + 0.07
	piece(folder, head, "CapCrown", Vector3.new(0.44, radius * 2, radius * 2), CFrame.new(0, H.Y * 0.5 - 0.06, 0) * UPRIGHT, color, Enum.PartType.Cylinder)
	piece(folder, head, "CapBrim", Vector3.new(H.X * 0.9, 0.08, 0.6), CFrame.new(0, H.Y * 0.5 - 0.24, -radius - 0.2), color)
	if badge then
		piece(folder, head, "CapBadge", Vector3.new(0.28, 0.22, 0.05), CFrame.new(0, H.Y * 0.5 - 0.04, -radius - 0.01), rgb(Config.GuardLook.Gold))
	end
end

-- o uniforme de cada tipo (look.Outfit)
local function dress(model: Model, look: any)
	local head = model:FindFirstChild("Head")
	local torso = model:FindFirstChild("UpperTorso")
	local waist = model:FindFirstChild("LowerTorso")
	if not (head and head:IsA("BasePart") and torso and torso:IsA("BasePart") and waist and waist:IsA("BasePart")) then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Uniform"
	folder.Parent = model
	local H, T, W = head.Size, torso.Size, waist.Size
	local gold, dark = rgb(Config.GuardLook.Gold), rgb(Config.GuardLook.Dark)
	local outfit = look.Outfit

	if outfit == "Security" then
		-- colete por cima da camisa (a gola e os ombros aparecem), faixa refletiva, distintivo, rádio e cinto
		local vestZ = T.Z + 0.14
		local front = -vestZ / 2
		piece(folder, torso, "Vest", Vector3.new(T.X + 0.08, T.Y * 0.84, vestZ), CFrame.new(0, -T.Y * 0.08, 0), rgb(look.Vest))
		piece(
			folder,
			torso,
			"Band",
			Vector3.new(T.X + 0.1, 0.16, vestZ + 0.02),
			CFrame.new(0, -T.Y * 0.14, 0),
			rgb(look.Band),
			nil,
			if look.BandNeon then Enum.Material.Neon else nil
		)
		piece(folder, torso, "Badge", Vector3.new(0.3, 0.36, 0.06), CFrame.new(-T.X * 0.24, T.Y * 0.16, front - 0.03), gold)
		piece(folder, torso, "Radio", Vector3.new(0.24, 0.36, 0.14), CFrame.new(T.X * 0.24, T.Y * 0.14, front - 0.07), dark)
		piece(folder, torso, "Antenna", Vector3.new(0.06, 0.3, 0.06), CFrame.new(T.X * 0.24 + 0.06, T.Y * 0.14 + 0.33, front - 0.07), dark)
		piece(folder, waist, "Belt", Vector3.new(W.X + 0.06, 0.22, W.Z + 0.08), CFrame.new(0, 0, 0), dark)
		piece(folder, waist, "Buckle", Vector3.new(0.3, 0.16, 0.05), CFrame.new(0, 0, -(W.Z + 0.08) / 2 - 0.025), gold)
		cap(folder, head, rgb(look.Hat), true)
	elseif outfit == "Chef" then
		-- chapéu alto (faixa, tubo e o "pufe" em cima), botões do dólmã, lenço no pescoço e avental na cintura
		local hat = rgb(look.Hat)
		local r = math.max(H.X, H.Z) / 2
		piece(folder, head, "HatBand", Vector3.new(0.36, r * 2 + 0.1, r * 2 + 0.1), CFrame.new(0, H.Y * 0.5 - 0.1, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
		piece(folder, head, "HatTube", Vector3.new(0.7, r * 2 + 0.02, r * 2 + 0.02), CFrame.new(0, H.Y * 0.5 + 0.36, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
		piece(folder, head, "HatPuff", Vector3.new(1.4, 1.4, 1.4), CFrame.new(0, H.Y * 0.5 + 0.86, 0), hat, Enum.PartType.Ball)
		for _, x in { -0.16, 0.16 } do
			for _, y in { 0.12, -0.12 } do
				piece(folder, torso, "Button", Vector3.new(0.13, 0.13, 0.13), CFrame.new(T.X * x, T.Y * y, -T.Z / 2 - 0.03), dark, Enum.PartType.Ball)
			end
		end
		local scarf = rgb(look.Scarf)
		piece(folder, torso, "Scarf", Vector3.new(T.X * 0.55, 0.2, T.Z + 0.06), CFrame.new(0, T.Y / 2 - 0.1, 0), scarf)
		piece(folder, torso, "ScarfKnot", Vector3.new(0.32, 0.28, 0.08), CFrame.new(0, T.Y / 2 - 0.3, -T.Z / 2 - 0.06), scarf)
		piece(folder, waist, "Apron", Vector3.new(W.X * 0.84, 1.3, 0.08), CFrame.new(0, W.Y / 2 - 0.65, -W.Z / 2 - 0.08), rgb(look.Apron))
	elseif outfit == "Lifeguard" then
		-- apito no cordão, boia (lata de resgate) atravessada nas costas e viseira
		local front = -T.Z / 2
		piece(folder, torso, "Cord", Vector3.new(T.X * 0.42, 0.06, T.Z + 0.04), CFrame.new(0, T.Y / 2 - 0.04, 0), dark)
		piece(folder, torso, "Lanyard", Vector3.new(0.06, T.Y * 0.42, 0.04), CFrame.new(0, T.Y * 0.27, front - 0.03), dark)
		piece(folder, torso, "Whistle", Vector3.new(0.34, 0.2, 0.2), CFrame.new(0.06, T.Y * 0.04, front - 0.12), rgb(look.Whistle), Enum.PartType.Cylinder)
		piece(folder, torso, "WhistleTip", Vector3.new(0.14, 0.1, 0.12), CFrame.new(-0.16, T.Y * 0.04 + 0.04, front - 0.12), rgb(look.Whistle))
		piece(
			folder,
			torso,
			"RescueTube",
			Vector3.new(T.X * 1.0, 0.36, 0.36),
			CFrame.new(0, 0, T.Z / 2 + 0.2) * CFrame.Angles(0, 0, math.rad(40)),
			rgb(look.Tube),
			Enum.PartType.Cylinder
		)
		local radius = math.max(H.X, H.Z) / 2 + 0.05
		local hat = rgb(look.Hat)
		piece(folder, head, "VisorBand", Vector3.new(0.2, radius * 2, radius * 2), CFrame.new(0, H.Y * 0.5 - 0.16, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
		piece(folder, head, "VisorBrim", Vector3.new(H.X * 0.9, 0.07, 0.62), CFrame.new(0, H.Y * 0.5 - 0.22, -radius - 0.22), hat)
	elseif outfit == "Suit" then
		-- camisa branca na frente do paletó, gravata dourada, óculos escuros e ponto eletrônico com fio
		local front = -T.Z / 2
		piece(folder, torso, "ShirtFront", Vector3.new(T.X * 0.3, T.Y * 0.5, 0.04), CFrame.new(0, T.Y * 0.25, front - 0.02), rgb(look.Collar))
		local tie = rgb(look.Tie)
		piece(folder, torso, "Tie", Vector3.new(0.18, T.Y * 0.4, 0.05), CFrame.new(0, T.Y * 0.16, front - 0.045), tie)
		piece(folder, torso, "TieKnot", Vector3.new(0.24, 0.16, 0.06), CFrame.new(0, T.Y * 0.41, front - 0.05), tie)
		local glasses = piece(folder, head, "Glasses", Vector3.new(H.X * 0.86, 0.2, 0.08), CFrame.new(0, H.Y * 0.1, -H.Z / 2 - 0.03), dark)
		glasses.Reflectance = 0.3
		piece(folder, head, "Earpiece", Vector3.new(0.1, 0.18, 0.14), CFrame.new(H.X / 2 + 0.04, -H.Y * 0.04, 0.05), dark)
		piece(folder, head, "EarCord", Vector3.new(0.05, 0.5, 0.05), CFrame.new(H.X / 2 - 0.02, -H.Y * 0.04 - 0.32, 0.14), dark)
	end
end

local function buildR15(name: string, kind: string, index: number): Model?
	local look = lookOf(kind)
	local skin = GuardBody.Skin(index)
	local shirt, pants = rgb(look.Shirt), rgb(look.Pants)
	local desc = Instance.new("HumanoidDescription")
	desc.HeadColor = skin
	desc.TorsoColor = shirt
	desc.LeftArmColor = shirt
	desc.RightArmColor = shirt
	desc.LeftLegColor = pants
	desc.RightLegColor = pants
	local scale = look.Scale
	if scale then
		desc.HeightScale = scale[1]
		desc.WidthScale = scale[2]
		desc.DepthScale = scale[3]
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
		warn("[GuardBody] o R15 veio sem HumanoidRootPart/Head/Humanoid: usando o corpo de blocos")
		model:Destroy()
		return nil
	end
	model.Name = name
	local animate = model:FindFirstChild("Animate")
	if animate then
		animate:Destroy() -- LocalScript: não roda num NPC; o Guards anima pelo Animator
	end
	-- o BodyColors pinta o membro inteiro (mão da cor da manga): sai, e cada peça ganha a sua cor
	for _, child in model:GetChildren() do
		if child:IsA("BodyColors") then
			child:Destroy()
		end
	end
	local feet = if look.Barefoot then skin else rgb(Config.GuardLook.Shoes)
	local forearm = if look.ShortSleeves then skin else shirt
	local shin = if look.Shorts then skin else pants
	local paint = {
		LowerTorso = pants,
		LeftLowerArm = forearm,
		RightLowerArm = forearm,
		LeftHand = skin,
		RightHand = skin,
		LeftLowerLeg = shin,
		RightLowerLeg = shin,
		LeftFoot = feet,
		RightFoot = feet,
	}
	for partName, color in paint do
		local p = model:FindFirstChild(partName)
		if p and p:IsA("BasePart") then
			p.Color = color
		end
	end
	root.Transparency = 1
	model.PrimaryPart = root
	dress(model, look)
	return model
end

---------------------------------------------------------------------
-- Reserva: o corpo de blocos antigo (peças soldadas na raiz, sem juntas e sem animação)
---------------------------------------------------------------------

function GuardBody.BuildBlocks(name: string, kind: string, index: number): Model
	local look = lookOf(kind)
	local shirt, pants = rgb(look.Shirt), rgb(look.Pants)
	local hat = rgb(look.Hat or look.Shirt)
	local skin = GuardBody.Skin(index)
	local model = Instance.new("Model")
	model.Name = name
	local function part(partName: string, size: Vector3, offset: Vector3, color: Color3, shape: Enum.PartType?): Part
		local p = Instance.new("Part")
		p.Name = partName
		p.Size = size
		p.Color = color
		p.Material = Enum.Material.SmoothPlastic
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		if shape then
			p.Shape = shape
		end
		p.CFrame = CFrame.new(offset)
		p.CanCollide = false
		p.Massless = true
		p.Parent = model
		return p
	end
	local root = part("HumanoidRootPart", Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), shirt)
	root.Transparency = 1
	root.CanCollide = true
	root.Massless = false
	local parts = {
		part("Torso", Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), shirt),
		part("Head", Vector3.new(1.2, 1.2, 1.2), Vector3.new(0, 4.6, 0), skin),
		part("Left Arm", Vector3.new(1, 2, 1), Vector3.new(-1.5, 3, 0), shirt),
		part("Right Arm", Vector3.new(1, 2, 1), Vector3.new(1.5, 3, 0), shirt),
		part("Left Leg", Vector3.new(1, 2, 1), Vector3.new(-0.5, 1, 0), pants),
		part("Right Leg", Vector3.new(1, 2, 1), Vector3.new(0.5, 1, 0), pants),
	}
	if look.Outfit == "Chef" then
		table.insert(parts, part("HatBand", Vector3.new(1.4, 0.5, 1.4), Vector3.new(0, 5.35, 0), hat))
		table.insert(parts, part("HatPuff", Vector3.new(2, 1.6, 2), Vector3.new(0, 6.2, 0), hat, Enum.PartType.Ball))
	else
		table.insert(parts, part("Cap", Vector3.new(1.4, 0.4, 1.4), Vector3.new(0, 5.35, 0), hat))
		table.insert(parts, part("Badge", Vector3.new(0.5, 0.5, 0.1), Vector3.new(0.5, 3.4, -0.55), rgb(Config.GuardLook.Gold)))
	end
	for _, p in parts do
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = p
		weld.Parent = p
	end
	local humanoid = Instance.new("Humanoid")
	humanoid.RigType = Enum.HumanoidRigType.R15
	-- Corpo de peças soldadas (sem juntas): o Humanoid R15 paira com o centro da raiz a
	-- HipHeight + raiz.Size.Y/2 do chão. As pernas descem 3 studs do centro da raiz (centro em -2,
	-- altura 2), então HipHeight + 1 = 3 => HipHeight = 2 e os pés ficam no chão.
	humanoid.HipHeight = 3 - root.Size.Y / 2
	humanoid.Parent = model
	model.PrimaryPart = root
	return model
end

---------------------------------------------------------------------
-- Montar e pôr no chão
---------------------------------------------------------------------

-- Models3D.<Kind> (com HumanoidRootPart), senão o R15 do Roblox, senão os blocos.
-- `index` é o número do segurança (1, 2, 3...): escolhe o tom de pele.
function GuardBody.Build(name: string, kind: string, index: number): Model
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild(kind)
	if template and template:IsA("Model") and template:FindFirstChild("HumanoidRootPart") then
		local clone = template:Clone()
		clone.Name = name
		for _, d in clone:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = false
				if d.Name ~= "HumanoidRootPart" then
					d.CanCollide = false
					d.Massless = true
				end
			end
		end
		if not clone:FindFirstChildOfClass("Humanoid") then
			Instance.new("Humanoid").Parent = clone
		end
		clone.PrimaryPart = clone:FindFirstChild("HumanoidRootPart") :: BasePart
		return clone
	end
	return buildR15(name, kind, index) or GuardBody.BuildBlocks(name, kind, index)
end

-- põe o modelo em pé no ponto `floor` (no chão, já virado): raiz exatamente em chão + HipHeight + raiz.Size.Y/2,
-- que é onde o Humanoid segura a raiz com os pés no chão. Devolve o CFrame da raiz.
function GuardBody.Place(model: Model, floor: CFrame): CFrame
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model.PrimaryPart :: BasePart
	local cf = floor * CFrame.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)
	model:PivotTo(cf)
	return cf
end

---------------------------------------------------------------------
-- Animação (o Guards escolhe a pose com o GuardPose a cada passo da IA)
---------------------------------------------------------------------

-- carrega Idle/Walk/Run no Animator (o modelo já precisa estar no Workspace); nil sem Animator (blocos)
function GuardBody.LoadAnim(model: Model): Anim?
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		return nil
	end
	local ids = Config.Animations.Guard
	local tracks: { [string]: AnimationTrack } = {}
	for _, pose in POSES do
		local id = ids[pose]
		if type(id) == "string" and id ~= "" then
			local animation = Instance.new("Animation")
			animation.Name = pose
			animation.AnimationId = id
			local ok, track = pcall(animator.LoadAnimation, animator, animation)
			if ok and track then
				track.Looped = true
				tracks[pose] = track
			else
				warn("[GuardBody] animação " .. pose .. " não carregou:", track)
			end
		end
	end
	if next(tracks) == nil then
		return nil
	end
	return { tracks = tracks, pose = nil, rate = 1 }
end

-- troca a pose (nil para tudo) e acerta a velocidade da animação; só mexe quando muda
function GuardBody.SetPose(anim: Anim?, pose: string?, rate: number)
	if not anim then
		return
	end
	local fade = Config.Animations.Guard.Fade
	if pose ~= anim.pose then
		local old = if anim.pose then anim.tracks[anim.pose] else nil
		if old then
			old:Stop(fade)
		end
		anim.pose = pose
		anim.rate = rate
		local track = if pose then anim.tracks[pose] else nil
		if track then
			track:Play(fade, 1, rate)
		end
	elseif pose and math.abs(rate - anim.rate) > 0.05 then
		anim.rate = rate
		local track = anim.tracks[pose]
		if track then
			track:AdjustSpeed(rate)
		end
	end
end

return GuardBody
