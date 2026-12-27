--[[
	GuardBody: o corpo de cada segurança (Task 23, GDD 7.3). Quem cuida da IA é o Guards.
	- Primeiro, o boneco feito no Blender (CraftedBody), para quem tem ficha no Config.PoliceLook, StaffLook, EliteLook ou KeeperLook (Shared/Crew diz quem é quem): o corpo do
	  povo da rua com o que é só da pessoa, e um Humanoid R15 que anda com ele. O atributo Body (o Id da pessoa) diz à tela (GuardLife) que é ela quem anima:
	  aqui não toca nada. Sem os modelos (ID 0, ou os que não chegaram em Config.GuardLook.ModelWait s), vale tudo o que está escrito abaixo; e também se, no
	  jogo de verdade, eles não andarem (GuardBody.Walked, a prova do Crew.Trial): quem manda neles refaz cada um no corpo de antes (GuardBody.OnFail).
	- Personagem R15 de verdade do Roblox: Players:CreateHumanoidModelFromDescription, com as cores do corpo do
	  HumanoidDescription por tipo (Config.GuardLook) e um tom de pele pelo número do segurança. Depois, peça por
	  peça: mãos na cor da pele (ou da luva) e antebraço/canela em manga curta/bermuda, quadril da cor da calça, sapato.
	- Uniforme: peças soldadas (Weld) em cada membro, então acompanham a animação. Nenhuma colide, pesa, aparece em
	  raycast ou dispara toque. Ficam na pasta "Uniform" do modelo.
	- Farda nova (parte C, Task 8): as peças do Blender da lista Kinds.*.Gear (Models3D.<peça>, que o Models carrega) são
	  soldadas pelo Config.GuardLook.Gear: a Pivot do modelo no ponto Offset do membro, girada Rot, e a peça inteira escalada
	  pelo membro de verdade / Config.GuardLook.R15 (o segurança gordo ou alto veste do tamanho dele). A Pivot (o cubinho
	  branco da origem) não entra. Cada peça vai numa pasta Uniform > <peça> e cobre pedaços do uniforme feito por código
	  (COVERS): sem o modelo, o pedaço feito por código fica, como era (Police e Riot usam o de "Security", FBI o de "Suit").
	  As letras do colete (Kinds.*.Letters) são um TextLabel com o atributo TextKey numa placa invisível na frente dele: o
	  WorldSigns da tela troca o texto pelo idioma do jogador.
	- O Animate que vem no boneco é LocalScript (não roda num NPC do servidor): sai, e o Guards toca Idle/Walk/Run
	  (Config.Animations.Guard) pelo Animator com o GuardPose.
	- A HipHeight é a que o Roblox calculou para o boneco (o pé fica no chão); o Guards não troca.
	- Reserva: se o Roblox der erro ou demorar mais de Config.GuardLook.BuildTimeout, monta o corpo de blocos antigo
	  (peças soldadas, sem animação). Depois de uma demora, os próximos vão direto para os blocos por
	  Config.GuardLook.SlowRetryAfter (sem esperar o prazo de novo) e depois o R15 é tentado outra vez.
	- ReplicatedStorage > Models3D > <Kind> (com HumanoidRootPart) troca o corpo inteiro, como antes.
	- Outfit "Robot" (os do Banco Cofrão): quem veste é o Game/CofraoRobo, com as peças soldadas daqui.
	- Outfit "House" (os cinco da casa: CasaZe, CasaNeide, CasaTonhao, CasaTrovao, CasaCavaleiro): só peças do Blender. A que não está em Models3D (ID 0, ou não chegou)
	  sai na versão simples dela (SIMPLE), de bolas e cilindros, no mesmo lugar; valem também no corpo de blocos. A peça com Both entra dos dois lados.
	Contrato com Combat, Highlights e FX: "Head" e "HumanoidRootPart" são filhos diretos do modelo.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Crew = require(ReplicatedStorage.Shared.Crew)
local Strings = require(ReplicatedStorage.Shared.Strings)
local CraftedBody = require(script.Parent.CraftedBody)
local BeastBody = require(script.Parent.BeastBody)
local PoliceBody = require(script.Parent.PoliceBody)

local GuardBody = {}

export type Anim = { tracks: { [string]: AnimationTrack }, pose: string?, rate: number }

local POSES = { "Idle", "Walk", "Run" }
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- cilindro do Roblox tem o eixo em X: assim fica em pé

-- os pedaços do uniforme feito por código que cada peça do Blender cobre: com a peça soldada, eles não são feitos
local COVERS: { [string]: { string } } = {
	Quepe = { "Cap" },
	Capacete = { "Cap" },
	Distintivo = { "Badge" },
	Radio = { "Radio" },
	ColetePolicia = { "Vest", "Badge", "Radio" },
	ChapeuChef = { "ChefHat" },
	Avental = { "Apron", "Buttons" },
	Apito = { "Whistle" },
	Boia = { "RescueTube" },
	Oculos = { "Glasses" },
	Ponto = { "Earpiece" },
}
local VESTS = { ColetePolicia = true, ColeteFBI = true } -- os coletes do Blender: as letras vão na frente deles

-- a versão simples das peças dos cinco da casa, para enquanto a do Blender não existe: poucas formas grandes, nas mesmas cores. Cada uma: a forma (Egg = ovo,
-- Tube = cilindro em pé, Box), o tamanho, o centro no membro do R15 padrão (frente = -Z, direita = +X; a que tem Both, no do lado direito), a cor, o giro em
-- graus (X, Y, Z) e o material
type Shape = { any }
local SIMPLE: { [string]: { Shape } } = {
	QuepeZe = {
		{ "Tube", { 1.42, 0.32, 1.42 }, { 0, 0.56, 0 }, { 34, 46, 92 } },
		{ "Egg", { 1.76, 0.66, 1.74 }, { 0.04, 0.82, 0.04 }, { 51, 68, 127 }, { -4, 0, -8 } },
		{ "Egg", { 1.14, 0.14, 0.8 }, { 0, 0.48, -0.74 }, { 35, 32, 46 }, { -12, 0, 0 } },
		{ "Egg", { 0.32, 0.34, 0.16 }, { 0, 0.76, -0.8 }, { 255, 197, 61 } },
	},
	BigodeZe = {
		{ "Egg", { 0.66, 0.32, 0.32 }, { -0.25, -0.2, -0.64 }, { 250, 250, 255 }, { 0, 0, 16 } },
		{ "Egg", { 0.66, 0.32, 0.32 }, { 0.25, -0.2, -0.64 }, { 250, 250, 255 }, { 0, 0, -16 } },
		{ "Egg", { 0.44, 0.17, 0.18 }, { -0.28, 0.32, -0.6 }, { 250, 250, 255 }, { 0, 0, 10 } },
		{ "Egg", { 0.44, 0.17, 0.18 }, { 0.28, 0.32, -0.6 }, { 250, 250, 255 }, { 0, 0, -10 } },
		{ "Egg", { 0.32, 0.3, 0.34 }, { 0, -0.02, -0.68 }, { 232, 143, 114 } },
	},
	BarrigaZe = {
		{ "Egg", { 2.16, 1.6, 1.6 }, { 0, -0.26, -0.22 }, { 140, 196, 242 } },
		{ "Egg", { 0.34, 1, 0.3 }, { 0, 0.2, -0.86 }, { 51, 68, 127 }, { 26, 0, 0 } },
	},
	ChavesZe = {
		{ "Box", { 2.08, 0.24, 1.1 }, { 0, -0.02, 0 }, { 122, 74, 44 } },
		{ "Egg", { 0.18, 0.42, 0.4 }, { 1.12, -0.3, -0.3 }, { 255, 197, 61 } },
		{ "Egg", { 0.14, 0.5, 0.2 }, { 1.16, -0.62, -0.18 }, { 201, 210, 224 }, { 14, 0, 0 } },
	},
	LanternaZe = {
		{ "Tube", { 0.38, 1.5, 0.38 }, { 0, -0.16, -0.12 }, { 255, 197, 46 }, { 90, 0, 0 } },
		{ "Tube", { 0.66, 0.36, 0.66 }, { 0, -0.18, -0.86 }, { 36, 32, 46 }, { 90, 0, 0 } },
		{ "Egg", { 0.54, 0.54, 0.16 }, { 0, -0.18, -1.04 }, { 255, 246, 194 }, nil, "Neon" },
	},
	CabeloNeide = {
		{ "Egg", { 1.52, 1.28, 1.42 }, { 0, 0.16, 0.18 }, { 238, 240, 248 } },
		{ "Egg", { 0.86, 0.76, 0.82 }, { 0, 0.98, 0.1 }, { 238, 240, 248 } },
		{ "Tube", { 0.54, 0.08, 0.54 }, { -0.29, 0.08, -0.6 }, { 22, 191, 174 }, { 90, 0, 0 } },
		{ "Tube", { 0.54, 0.08, 0.54 }, { 0.29, 0.08, -0.6 }, { 22, 191, 174 }, { 90, 0, 0 } },
		{ "Tube", { 0.4, 0.1, 0.4 }, { -0.29, 0.08, -0.62 }, { 228, 246, 255 }, { 90, 0, 0 } },
		{ "Tube", { 0.4, 0.1, 0.4 }, { 0.29, 0.08, -0.62 }, { 228, 246, 255 }, { 90, 0, 0 } },
	},
	VestidoNeide = {
		{ "Egg", { 2.1, 1.6, 1.4 }, { 0, -0.04, -0.06 }, { 240, 82, 126 } },
		{ "Egg", { 1.16, 1.06, 0.34 }, { 0, -0.18, -0.66 }, { 255, 247, 238 } },
		{ "Egg", { 1.2, 0.28, 0.96 }, { 0, 0.76, -0.06 }, { 255, 247, 238 } },
	},
	MangaNeide = { { "Egg", { 1.52, 1.1, 1.5 }, { 0, 0.24, 0 }, { 240, 82, 126 } } },
	SaiaNeide = {
		{ "Egg", { 3, 1.5, 2.5 }, { 0, -0.26, 0 }, { 240, 82, 126 } },
		{ "Egg", { 1.4, 1.06, 0.5 }, { 0, -0.28, -1.06 }, { 255, 247, 238 } },
	},
	PantufaNeide = {
		{ "Egg", { 1.3, 0.66, 1.6 }, { 0, 0.18, -0.12 }, { 182, 156, 255 } },
		{ "Egg", { 0.24, 0.52, 0.18 }, { -0.26, 0.52, -0.16 }, { 182, 156, 255 }, { 0, 0, 14 } },
		{ "Egg", { 0.24, 0.52, 0.18 }, { 0.26, 0.52, -0.16 }, { 182, 156, 255 }, { 0, 0, -14 } },
	},
	ChineloNeide = {
		{ "Egg", { 0.88, 0.2, 2.1 }, { 0, -0.36, -0.66 }, { 43, 107, 228 }, { -22, 0, 0 } },
		{ "Egg", { 0.78, 0.18, 1.94 }, { 0, -0.29, -0.68 }, { 255, 246, 230 }, { -22, 0, 0 } },
		{ "Egg", { 0.15, 0.15, 0.86 }, { -0.18, -0.2, -0.86 }, { 255, 210, 63 }, { -22, -24, 0 } },
		{ "Egg", { 0.15, 0.15, 0.86 }, { 0.18, -0.2, -0.86 }, { 255, 210, 63 }, { -22, 24, 0 } },
	},
	TernoTonhao = {
		{ "Egg", { 2.56, 1.6, 1.56 }, { 0, 0.1, -0.08 }, { 46, 45, 66 } },
		{ "Egg", { 0.8, 1.06, 0.6 }, { 0, 0.3, -0.62 }, { 255, 255, 255 } },
		{ "Egg", { 0.26, 0.96, 0.24 }, { 0, 0.16, -0.9 }, { 224, 40, 60 } },
	},
	MangaTonhao = { { "Egg", { 1.42, 1.44, 1.38 }, { 0, 0.1, 0 }, { 46, 45, 66 } } },
	BarbaTonhao = {
		{ "Egg", { 0.56, 0.36, 0.34 }, { 0, -0.5, -0.5 }, { 36, 32, 46 } },
		{ "Egg", { 0.18, 0.24, 0.12 }, { 0.62, -0.18, -0.04 }, { 255, 197, 61 } },
	},
	MascaraTrovao = {
		{ "Egg", { 1.56, 1.58, 1.56 }, { 0, 0.02, 0 }, { 37, 99, 255 } },
		{ "Egg", { 0.46, 0.34, 0.2 }, { -0.28, 0.08, -0.69 }, { 255, 255, 255 }, { 0, 0, -12 } },
		{ "Egg", { 0.46, 0.34, 0.2 }, { 0.28, 0.08, -0.69 }, { 255, 255, 255 }, { 0, 0, 12 } },
		{ "Egg", { 0.17, 0.22, 0.12 }, { -0.24, 0.07, -0.77 }, { 36, 32, 46 } },
		{ "Egg", { 0.17, 0.22, 0.12 }, { 0.24, 0.07, -0.77 }, { 36, 32, 46 } },
		{ "Egg", { 0.6, 0.32, 0.24 }, { 0, -0.34, -0.63 }, { 169, 104, 63 } },
		{ "Egg", { 0.3, 0.7, 0.22 }, { 0, 0.52, -0.54 }, { 255, 217, 31 }, { 36, 0, -18 } },
	},
	CapaTrovao = {
		{ "Egg", { 3.7, 3.7, 0.36 }, { 0, -1, 0.98 }, { 22, 48, 158 }, { -12, 0, 0 } },
		{ "Egg", { 2.3, 0.56, 0.9 }, { 0, 0.84, 0.26 }, { 255, 159, 28 }, { 14, 0, 0 } },
	},
	CinturaoTrovao = {
		{ "Box", { 2.1, 0.34, 1.12 }, { 0, 0.04, 0 }, { 36, 32, 46 } },
		{ "Tube", { 0.96, 0.16, 0.9 }, { 0, 0.05, -0.62 }, { 255, 197, 61 }, { 90, 0, 0 }, "Metal" },
		{ "Egg", { 0.46, 0.46, 0.2 }, { 0, 0.05, -0.7 }, { 37, 99, 255 } },
	},
	MunhequeiraTrovao = { { "Tube", { 1.24, 0.62, 1.24 }, { 0, -0.13, 0 }, { 37, 99, 255 } } },
	ElmoOuro = {
		{ "Egg", { 1.7, 1.68, 1.72 }, { 0, 0.04, 0 }, { 255, 197, 61 }, nil, "Metal" },
		{ "Egg", { 1.2, 0.4, 0.5 }, { 0, 0.1, -0.65 }, { 28, 20, 48 } },
		{ "Egg", { 0.26, 0.22, 0.12 }, { -0.26, 0.1, -0.87 }, { 125, 249, 255 }, nil, "Neon" },
		{ "Egg", { 0.26, 0.22, 0.12 }, { 0.26, 0.1, -0.87 }, { 125, 249, 255 }, nil, "Neon" },
		{ "Egg", { 0.5, 1.5, 0.86 }, { 0, 1.24, 0.42 }, { 138, 63, 252 }, { 30, 0, 0 } },
	},
	PeitoralOuro = {
		{ "Egg", { 2.34, 1.84, 1.9 }, { 0, 0.02, -0.1 }, { 255, 197, 61 }, nil, "Metal" },
		{ "Egg", { 0.86, 0.86, 0.3 }, { 0, 0.06, -0.98 }, { 138, 63, 252 } },
		{ "Egg", { 0.36, 0.36, 0.2 }, { 0, 0.06, -1.08 }, { 255, 226, 122 }, nil, "Metal" },
	},
	OmbreiraOuro = { { "Egg", { 1.64, 1.2, 1.62 }, { 0, 0.26, 0 }, { 255, 197, 61 }, nil, "Metal" } },
	SaioteOuro = {
		{ "Egg", { 2.8, 1.3, 2.14 }, { 0, -0.2, 0 }, { 255, 197, 61 }, nil, "Metal" },
		{ "Egg", { 2.5, 0.5, 1.9 }, { 0, 0.14, 0 }, { 214, 138, 28 }, nil, "Metal" },
	},
	MartelaoOuro = {
		{ "Tube", { 0.28, 2.5, 0.28 }, { 0, -0.36, -0.24 }, { 78, 31, 163 }, { 35, 0, 0 } },
		{ "Tube", { 0.96, 1.6, 0.96 }, { 0, -1.24, -0.86 }, { 255, 197, 61 }, { 35, 0, 90 }, "Metal" },
	},
	EscudoOuro = {
		{ "Egg", { 0.4, 2.1, 1.7 }, { -0.5, -0.12, -0.5 }, { 255, 197, 61 }, { 0, -45, 0 }, "Metal" },
		{ "Egg", { 0.3, 0.96, 0.96 }, { -0.6, 0, -0.6 }, { 138, 63, 252 }, { 0, -45, 0 } },
		{ "Egg", { 0.24, 0.4, 0.4 }, { -0.69, 0, -0.69 }, { 255, 226, 122 }, { 0, -45, 0 }, "Metal" },
	},
}
-- o corpo de blocos não tem os membros do R15: em que bloco cada um fica e quanto acima do meio dele (studs)
local BLOCKS: { [string]: { any } } = {
	UpperTorso = { "Torso", 0.2 }, LowerTorso = { "Torso", -0.8 },
	RightUpperArm = { "Right Arm", 0.38 }, RightLowerArm = { "Right Arm", -0.5 }, RightHand = { "Right Arm", -0.85 }, RightFoot = { "Right Leg", -0.85 },
	LeftUpperArm = { "Left Arm", 0.38 }, LeftLowerArm = { "Left Arm", -0.5 }, LeftHand = { "Left Arm", -0.85 }, LeftFoot = { "Left Leg", -0.85 },
}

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

-- os da casa são sempre a mesma pessoa: o tom de pele é o do tipo (look.Skin), não o do número
local function skinOf(look: any, index: number): Color3
	return if look.Skin then rgb(look.Skin) else GuardBody.Skin(index)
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

-- `p` vira enfeite soldado em `limb`, em `offset` (no espaço do membro: frente = -Z, direita = +X), dentro de `folder`:
-- nenhuma colide, pesa, entra em consulta ou dispara toque
local function attach(folder: Instance, limb: BasePart, p: BasePart, offset: CFrame)
	p.Anchored = false
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.CastShadow = math.max(p.Size.X, p.Size.Y, p.Size.Z) >= 1
	p.CFrame = limb.CFrame * offset
	local weld = Instance.new("Weld")
	weld.Name = "UniformWeld"
	weld.Part0 = limb
	weld.Part1 = p
	weld.C0 = offset
	weld.Parent = p
	p.Parent = folder
end

-- uma peça do uniforme feita por código presa em `limb`, em `offset`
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
	attach(folder, limb, p, offset)
	return p
end

-- uma peça redonda, do tamanho que quiser (um ovo): o detalhe de cada um da turma da patrulha e as versões simples dos da casa
local function egg(folder: Instance, limb: BasePart, name: string, size: Vector3, offset: CFrame, color: Color3, material: Enum.Material?): Part
	local p = piece(folder, limb, name, size, offset, color, nil, material)
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Sphere
	mesh.Parent = p
	return p
end

-- a peça `name` do Blender (o modelo `template` de Models3D) soldada no membro Config.GuardLook.Gear[name].Part: cada peça
-- do modelo, menos a Pivot, vira uma cópia na pasta `folder` > <name>, com a Pivot no ponto Offset do membro, girada Rot, e
-- escalada (o tamanho e o lugar no frame da Pivot, cada eixo) pelo membro de verdade / Config.GuardLook.R15. Devolve se
-- entrou alguma peça. own e size = a linha e o tamanho do membro no desenho, para quem tem a sua tabela (o robô do Banco)
local function weldGear(folder: Instance, model: Model, name: string, template: Instance, own: any?, size: { number }?): boolean
	local row = own or Config.GuardLook.Gear[name]
	local limb = row and model:FindFirstChild(row.Part)
	local ref = size or (row and Config.GuardLook.R15[row.Part])
	local pivot = template:FindFirstChild("Pivot", true)
	if not (limb and limb:IsA("BasePart") and ref and pivot and pivot:IsA("BasePart")) then
		return false
	end
	local k = limb.Size / Vector3.new(ref[1], ref[2], ref[3])
	local o, r = row.Offset, row.Rot
	local at = CFrame.new(Vector3.new(o[1], o[2], o[3]) * k) * CFrame.Angles(math.rad(r[1]), math.rad(r[2]), math.rad(r[3]))
	local origin = pivot.CFrame
	local group = Instance.new("Model")
	group.Name = name
	for _, d in template:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "Pivot" then
			local rel = origin:ToObjectSpace(d.CFrame)
			local p = d:Clone()
			for _, child in p:GetChildren() do
				-- as peças de dentro entram pela volta delas; juntas e scripts do asset não vêm
				if child:IsA("BasePart") or child:IsA("JointInstance") or child:IsA("Constraint") or child:IsA("LuaSourceContainer") then
					child:Destroy()
				end
			end
			p.Size = Vector3.new(
				d.Size.X * (rel.RightVector * k).Magnitude,
				d.Size.Y * (rel.UpVector * k).Magnitude,
				d.Size.Z * (rel.LookVector * k).Magnitude
			)
			attach(group, limb, p, at * CFrame.new(rel.Position * k) * rel.Rotation)
		end
	end
	if #group:GetChildren() == 0 then
		group:Destroy()
		return false
	end
	group.WorldPivot = limb.CFrame * at
	group.Parent = folder
	return true
end

-- as peças do Blender de look.Gear que estão em Models3D, soldadas: (as que entraram, os pedaços de código que elas cobrem).
-- A que não chegou (asset lento ou com erro) fica de fora, sem aviso: o pedaço feito por código fica no lugar dela
local function wearGear(model: Model, folder: Folder, look: any): ({ [string]: boolean }, { [string]: boolean })
	local worn, covered = {}, {}
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	if not (models and type(look.Gear) == "table") then
		return worn, covered
	end
	for _, name in look.Gear do
		local template = models:FindFirstChild(name)
		if template then
			local ok, result = pcall(weldGear, folder, model, name, template)
			if not ok then
				warn("[GuardBody] a peça " .. name .. " do Blender não entrou (fica a feita por código):", result)
			elseif result then
				worn[name] = true
				for _, slot in COVERS[name] or {} do
					covered[slot] = true
				end
			end
		end
	end
	return worn, covered
end

-- as letras do colete (look.Letters: a chave do Strings, a cor e o tamanho) numa placa invisível colada na frente dele, em
-- `front` (z no frame do tronco): um SurfaceGui com um TextLabel com o atributo TextKey (o WorldSigns da tela troca o texto
-- pelo idioma do jogador; o do servidor é o português)
local function letters(folder: Instance, torso: BasePart, look: any, front: number?)
	local spec = look.Letters
	if not (spec and front) then
		return
	end
	local spot, ref = Config.GuardLook.VestLetters, Config.GuardLook.R15.UpperTorso
	local kx, ky = torso.Size.X / ref[1], torso.Size.Y / ref[2]
	local plate = Instance.new("Part")
	plate.Name = "VestLetters"
	plate.Transparency = 1
	plate.Size = Vector3.new(spec.Size[1] * kx, spec.Size[2] * ky, 0.02)
	attach(folder, torso, plate, CFrame.new(0, spot.Y * ky, front - 0.011))
	plate.CastShadow = false
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Letters"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = spot.PixelsPerStud
	gui.MaxDistance = spot.Distance
	gui.LightInfluence = 1
	gui.AutoLocalize = false
	local label = Instance.new("TextLabel")
	label.Name = "Text"
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.TextScaled = true
	label.Font = Enum.Font.GothamBlack
	label.TextColor3 = rgb(spec.Color)
	label.Text = Strings.pt[spec.Key] or ""
	label.AutoLocalize = false
	label:SetAttribute("TextKey", spec.Key)
	label.Parent = gui
	gui.Parent = plate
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

-- colete (só quem tem a cor Vest) com a faixa refletiva, distintivo e rádio (no colete ou na camisa; não com as letras, que
-- ficam no peito), cinto e boné com distintivo: o "Security" de hoje, a reserva do Police e do Riot. Devolve a frente do
-- colete (z no tronco), se ele foi feito
local function security(folder: Instance, head: BasePart, torso: BasePart, waist: BasePart, look: any, covered: { [string]: boolean }): number?
	local T, W = torso.Size, waist.Size
	local gold, dark = rgb(Config.GuardLook.Gold), rgb(Config.GuardLook.Dark)
	local vestZ = T.Z + 0.14
	local vest = look.Vest ~= nil and not covered.Vest
	if vest then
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
	end
	local front = if vest then -vestZ / 2 else -T.Z / 2
	if not covered.Badge and not look.Letters then
		piece(folder, torso, "Badge", Vector3.new(0.3, 0.36, 0.06), CFrame.new(-T.X * 0.24, T.Y * 0.16, front - 0.03), gold)
	end
	if not covered.Radio and not look.Letters then
		piece(folder, torso, "Radio", Vector3.new(0.24, 0.36, 0.14), CFrame.new(T.X * 0.24, T.Y * 0.14, front - 0.07), dark)
		piece(folder, torso, "Antenna", Vector3.new(0.06, 0.3, 0.06), CFrame.new(T.X * 0.24 + 0.06, T.Y * 0.14 + 0.33, front - 0.07), dark)
	end
	piece(folder, waist, "Belt", Vector3.new(W.X + 0.06, 0.22, W.Z + 0.08), CFrame.new(0, 0, 0), dark)
	piece(folder, waist, "Buckle", Vector3.new(0.3, 0.16, 0.05), CFrame.new(0, 0, -(W.Z + 0.08) / 2 - 0.025), gold)
	if not covered.Cap then
		cap(folder, head, rgb(look.Hat), true)
	end
	return if vest then front else nil
end

-- os óculos escuros e o ponto eletrônico feitos por código (o agente do FBI e o Tonhão da casa), quando os do Blender não vieram
local function shades(folder: Instance, head: BasePart, covered: { [string]: boolean })
	local H, dark = head.Size, rgb(Config.GuardLook.Dark)
	if not covered.Glasses then
		local glasses = piece(folder, head, "Glasses", Vector3.new(H.X * 0.86, 0.2, 0.08), CFrame.new(0, H.Y * 0.1, -H.Z / 2 - 0.03), dark)
		glasses.Reflectance = 0.3
	end
	if not covered.Earpiece then
		piece(folder, head, "Earpiece", Vector3.new(0.1, 0.18, 0.14), CFrame.new(H.X / 2 + 0.04, -H.Y * 0.04, 0.05), dark)
		piece(folder, head, "EarCord", Vector3.new(0.05, 0.5, 0.05), CFrame.new(H.X / 2 - 0.02, -H.Y * 0.04 - 0.32, 0.14), dark)
	end
end

-- o que só um deles tem (look.Extra, as fardas da turma da patrulha em Config.GuardLook.Kinds); `limb(nome)` = o membro do corpo
local EXTRAS: { [string]: (folder: Instance, limb: (string) -> BasePart?) -> () } = {
	-- Tenente Bigode: o bigodão de pontas viradas para cima
	Bigode = function(folder, limb)
		local head = limb("Head")
		if head then
			local H = head.Size
			local color = Color3.fromRGB(58, 36, 26)
			for _, k in { -1, 1 } do
				local at = CFrame.new(0.2 * k, -H.Y * 0.12, -H.Z / 2 - 0.03)
				egg(folder, head, "Moustache", Vector3.new(0.5, 0.24, 0.22), at * CFrame.Angles(0, 0, math.rad(-12 * k)), color)
				egg(folder, head, "MoustacheTip", Vector3.new(0.26, 0.14, 0.14), at * CFrame.new(0.27 * k, 0.04, 0.03) * CFrame.Angles(0, 0, math.rad(38 * k)), color)
			end
		end
	end,
	-- Sargento Coxinha: a barriga por cima do cinto e a coxinha na mão esquerda
	Barriga = function(folder, limb)
		local torso, hand = limb("UpperTorso"), limb("LeftHand")
		if torso then
			local T = torso.Size
			egg(folder, torso, "Belly", Vector3.new(T.X * 0.94, T.Y * 0.86, T.Z * 1.25), CFrame.new(0, -T.Y * 0.2, -T.Z * 0.24), torso.Color)
			for i = 0, 1 do
				egg(folder, torso, "BellyButton", Vector3.new(0.13, 0.13, 0.08), CFrame.new(0, -T.Y * (0.08 + 0.2 * i), -T.Z * 0.86), rgb(Config.GuardLook.Gold))
			end
		end
		if hand then
			local gold = Color3.fromRGB(222, 142, 52)
			egg(folder, hand, "Coxinha", Vector3.new(0.62, 0.56, 0.62), CFrame.new(0, -0.34, -0.12), gold)
			egg(folder, hand, "CoxinhaTop", Vector3.new(0.34, 0.6, 0.34), CFrame.new(0, -0.02, -0.12), gold)
			egg(folder, hand, "CoxinhaBite", Vector3.new(0.3, 0.26, 0.2), CFrame.new(0, -0.4, -0.38), Color3.fromRGB(250, 226, 170))
		end
	end,
	-- Cabo Lurdinha: coque, óculos redondos e o chinelo na mão
	Vovo = function(folder, limb)
		local head, hand = limb("Head"), limb("RightHand")
		if head then
			local H = head.Size
			local hair = Color3.fromRGB(196, 190, 208)
			egg(folder, head, "Hair", Vector3.new(H.X * 1.1, H.Y * 0.86, H.Z * 0.96), CFrame.new(0, H.Y * 0.06, H.Z * 0.16), hair)
			egg(folder, head, "Bun", Vector3.new(0.6, 0.56, 0.56), CFrame.new(0, H.Y * 0.16, H.Z * 0.62), hair)
			for _, k in { -1, 1 } do
				local at = CFrame.new(0.26 * k, H.Y * 0.08, -H.Z / 2 - 0.05) * CFrame.Angles(0, math.rad(90), 0)
				piece(folder, head, "GlassesRim", Vector3.new(0.05, 0.46, 0.46), at, rgb(Config.GuardLook.Gold), Enum.PartType.Cylinder)
				local lens = piece(folder, head, "GlassesLens", Vector3.new(0.07, 0.36, 0.36), at, Color3.fromRGB(214, 240, 255), Enum.PartType.Cylinder)
				lens.Transparency = 0.25
			end
		end
		if hand then
			-- aponta para a frente quando o braço está abaixado, como o cassetete
			local at = CFrame.Angles(math.rad(-60), 0, 0) * CFrame.new(0, 0.02, -0.62)
			local sole = Color3.fromRGB(255, 104, 160)
			egg(folder, hand, "FlipFlop", Vector3.new(0.62, 0.2, 1.42), at, sole)
			egg(folder, hand, "FlipFlopHeel", Vector3.new(0.5, 0.2, 0.7), at * CFrame.new(0, 0, 0.36), sole)
			for _, k in { -1, 1 } do
				egg(folder, hand, "FlipFlopStrap", Vector3.new(0.12, 0.12, 0.62), at * CFrame.new(0.13 * k, 0.13, -0.16) * CFrame.Angles(0, math.rad(26 * k), 0), Color3.fromRGB(255, 226, 92))
			end
		end
	end,
	-- Soldado Novato: a plaquinha de aprendiz pendurada nas costas, meio torta
	Placa = function(folder, limb)
		local torso = limb("UpperTorso")
		if torso then
			local T = torso.Size
			local at = CFrame.new(0.04, 0.02, T.Z / 2 + 0.07) * CFrame.Angles(0, 0, math.rad(-7))
			local cord = Color3.fromRGB(150, 104, 62)
			for _, k in { -1, 1 } do
				piece(folder, torso, "SignCord", Vector3.new(0.05, 0.62, 0.05), at * CFrame.new(0.34 * k, 0.5, 0) * CFrame.Angles(0, 0, math.rad(24 * k)), cord)
			end
			local plate = piece(folder, torso, "Sign", Vector3.new(1.44, 0.62, 0.08), at, Color3.fromRGB(255, 208, 62))
			local gui = Instance.new("SurfaceGui")
			gui.Name = "Letters"
			gui.Face = Enum.NormalId.Back
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = Config.GuardLook.VestLetters.PixelsPerStud
			gui.MaxDistance = Config.GuardLook.VestLetters.Distance
			gui.LightInfluence = 1
			gui.AutoLocalize = false
			local label = Instance.new("TextLabel")
			label.Name = "Text"
			label.AnchorPoint = Vector2.new(0.5, 0.5)
			label.Position = UDim2.fromScale(0.5, 0.5)
			label.Size = UDim2.fromScale(0.88, 0.78)
			label.BackgroundTransparency = 1
			label.TextScaled = true
			label.Font = Enum.Font.LuckiestGuy
			label.TextColor3 = Color3.fromRGB(40, 32, 30)
			label.Text = Strings.pt.POLICE_ROOKIE
			label.AutoLocalize = false
			label:SetAttribute("TextKey", "POLICE_ROOKIE")
			label.Parent = gui
			gui.Parent = plate
		end
	end,
}

-- onde a peça `name` entra neste corpo: a linha (Part, Offset, Rot) e o tamanho do membro no desenho. A que tem Both no Gear entra também do lado esquerdo, com o
-- Offset espelhado e, se for "Turn", meia volta. No corpo de blocos, o bloco que faz as vezes do membro (BLOCKS), sem escala
local function placesOf(model: Model, name: string): { { Row: any, Size: { number } } }
	local row = Config.GuardLook.Gear[name]
	local places = {}
	for _, side in if row and row.Both then { "Right", "Left" } elseif row then { "" } else {} do
		local left = side == "Left"
		local part = if left then "Left" .. string.sub(row.Part, 6) else row.Part
		local o, r = row.Offset, row.Rot
		local own = { Part = part, Offset = { if left then -o[1] else o[1], o[2], o[3] }, Rot = { r[1], if left and row.Both == "Turn" then r[2] + 180 else r[2], r[3] } }
		local size = Config.GuardLook.R15[part]
		local block = BLOCKS[part]
		local found = model:FindFirstChild(part) or (block and model:FindFirstChild(block[1]))
		if found and found:IsA("BasePart") then
			if found.Name ~= part then
				own.Part, own.Offset[2] = found.Name, own.Offset[2] + block[2]
				size = { found.Size.X, found.Size.Y, found.Size.Z }
			end
			table.insert(places, { Row = own, Size = size })
		end
	end
	return places
end

-- a versão simples da peça `name` (SIMPLE) no lugar `place`: as formas ficam numa pasta com o nome da peça, como as do Blender
local function wearSimple(folder: Instance, model: Model, name: string, place: { Row: any, Size: { number } })
	local limb = model:FindFirstChild(place.Row.Part) :: BasePart
	local gear = Config.GuardLook.Gear[name]
	local size = place.Size
	local k = limb.Size / Vector3.new(size[1], size[2], size[3])
	local mirror = if gear.Both and string.sub(place.Row.Part, 1, 4) == "Left" then -1 else 1
	local lift = place.Row.Offset[2] - gear.Offset[2] -- no corpo de blocos, quanto o membro fica acima do meio do bloco
	local group = Instance.new("Model")
	group.Name = name
	for _, shape in SIMPLE[name] do
		local s, at, color, r = shape[2], shape[3], shape[4], shape[5] or { 0, 0, 0 }
		local turn = CFrame.Angles(math.rad(r[1]), math.rad(r[2] * mirror), math.rad(r[3] * mirror))
		local real = Vector3.new(s[1] * (turn.RightVector * k).Magnitude, s[2] * (turn.UpVector * k).Magnitude, s[3] * (turn.LookVector * k).Magnitude)
		local offset = CFrame.new(Vector3.new(at[1] * mirror, at[2] + lift, at[3]) * k) * turn
		local material = if shape[6] then (Enum.Material :: any)[shape[6]] else nil
		if shape[1] == "Egg" then
			egg(group, limb, name, real, offset, rgb(color), material)
		elseif shape[1] == "Tube" then
			piece(group, limb, name, Vector3.new(real.Y, real.X, real.Z), offset * UPRIGHT, rgb(color), Enum.PartType.Cylinder, material)
		else
			piece(group, limb, name, real, offset, rgb(color), nil, material)
		end
	end
	group.WorldPivot = limb.CFrame
	group.Parent = folder
end

-- a roupa dos cinco da casa (Outfit "House"), no R15 ou no corpo de blocos: cada peça de look.Gear do Blender, ou a versão simples dela
local function dressHouse(model: Model, folder: Folder, look: any)
	local covered = {}
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local head = model:FindFirstChild("Head")
	for _, name in look.Gear do
		local template = models and models:FindFirstChild(name)
		for _, place in placesOf(model, name) do
			local worn = false
			if template then
				local ok, result = pcall(weldGear, folder, model, name, template, place.Row, place.Size)
				if not ok then
					warn("[GuardBody] a peça " .. name .. " do Blender não entrou (fica a simples):", result)
				end
				worn = ok and result == true
			end
			if worn then
				for _, slot in COVERS[name] or {} do
					covered[slot] = true
				end
				if Config.GuardLook.Gear[name].Face and head then -- a cara é a da peça: a lisa do Roblox não aparece por baixo
					for _, d in head:GetDescendants() do
						if d:IsA("Decal") then
							d.Transparency = 1
						end
					end
				end
			elseif SIMPLE[name] then
				wearSimple(folder, model, name, place)
			end
		end
	end
	if table.find(look.Gear, "Oculos") and head and head:IsA("BasePart") then
		shades(folder, head, covered)
	end
end

-- o uniforme de cada tipo (look.Outfit): as peças do Blender que chegaram e, por baixo, o que é feito por código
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
	if look.Outfit == "Robot" then -- o caixa eletrônico do Banco Cofrão cobre o corpo inteiro
		require(script.Parent.CofraoRobo).Dress(model, folder, look, { Piece = piece, Egg = egg, Gear = weldGear })
		return
	elseif look.Outfit == "House" then
		dressHouse(model, folder, look)
		return
	end
	local worn, covered = wearGear(model, folder, look)
	local H, T, W = head.Size, torso.Size, waist.Size
	local dark = rgb(Config.GuardLook.Dark)
	local outfit = look.Outfit
	local front: number? = nil -- a frente do colete, onde vão as letras

	if outfit == "Security" or outfit == "Police" or outfit == "Riot" then
		front = security(folder, head, torso, waist, look, covered)
	elseif outfit == "Chef" then
		-- chapéu alto (faixa, tubo e o "pufe" em cima), botões do dólmã, lenço no pescoço e avental na cintura
		if not covered.ChefHat then
			local hat = rgb(look.Hat)
			local r = math.max(H.X, H.Z) / 2
			piece(folder, head, "HatBand", Vector3.new(0.36, r * 2 + 0.1, r * 2 + 0.1), CFrame.new(0, H.Y * 0.5 - 0.1, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
			piece(folder, head, "HatTube", Vector3.new(0.7, r * 2 + 0.02, r * 2 + 0.02), CFrame.new(0, H.Y * 0.5 + 0.36, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
			piece(folder, head, "HatPuff", Vector3.new(1.4, 1.4, 1.4), CFrame.new(0, H.Y * 0.5 + 0.86, 0), hat, Enum.PartType.Ball)
		end
		if not covered.Buttons then
			for _, x in { -0.16, 0.16 } do
				for _, y in { 0.12, -0.12 } do
					piece(folder, torso, "Button", Vector3.new(0.13, 0.13, 0.13), CFrame.new(T.X * x, T.Y * y, -T.Z / 2 - 0.03), dark, Enum.PartType.Ball)
				end
			end
		end
		local scarf = rgb(look.Scarf)
		piece(folder, torso, "Scarf", Vector3.new(T.X * 0.55, 0.2, T.Z + 0.06), CFrame.new(0, T.Y / 2 - 0.1, 0), scarf)
		piece(folder, torso, "ScarfKnot", Vector3.new(0.32, 0.28, 0.08), CFrame.new(0, T.Y / 2 - 0.3, -T.Z / 2 - 0.06), scarf)
		if not covered.Apron then
			piece(folder, waist, "Apron", Vector3.new(W.X * 0.84, 1.3, 0.08), CFrame.new(0, W.Y / 2 - 0.65, -W.Z / 2 - 0.08), rgb(look.Apron))
		end
	elseif outfit == "Lifeguard" then
		-- apito no cordão, boia (lata de resgate) atravessada nas costas e viseira
		local front0 = -T.Z / 2
		if not covered.Whistle then
			piece(folder, torso, "Cord", Vector3.new(T.X * 0.42, 0.06, T.Z + 0.04), CFrame.new(0, T.Y / 2 - 0.04, 0), dark)
			piece(folder, torso, "Lanyard", Vector3.new(0.06, T.Y * 0.42, 0.04), CFrame.new(0, T.Y * 0.27, front0 - 0.03), dark)
			piece(folder, torso, "Whistle", Vector3.new(0.34, 0.2, 0.2), CFrame.new(0.06, T.Y * 0.04, front0 - 0.12), rgb(look.Whistle), Enum.PartType.Cylinder)
			piece(folder, torso, "WhistleTip", Vector3.new(0.14, 0.1, 0.12), CFrame.new(-0.16, T.Y * 0.04 + 0.04, front0 - 0.12), rgb(look.Whistle))
		end
		if not covered.RescueTube then
			piece(
				folder,
				torso,
				"RescueTube",
				Vector3.new(T.X * 1.0, 0.36, 0.36),
				CFrame.new(0, 0, T.Z / 2 + 0.2) * CFrame.Angles(0, 0, math.rad(40)),
				rgb(look.Tube),
				Enum.PartType.Cylinder
			)
		end
		local radius = math.max(H.X, H.Z) / 2 + 0.05
		local hat = rgb(look.Hat)
		piece(folder, head, "VisorBand", Vector3.new(0.2, radius * 2, radius * 2), CFrame.new(0, H.Y * 0.5 - 0.16, 0) * UPRIGHT, hat, Enum.PartType.Cylinder)
		piece(folder, head, "VisorBrim", Vector3.new(H.X * 0.9, 0.07, 0.62), CFrame.new(0, H.Y * 0.5 - 0.22, -radius - 0.22), hat)
	elseif outfit == "Suit" or outfit == "FBI" then
		-- camisa branca na frente do paletó, gravata, óculos escuros e ponto eletrônico com fio (o "Suit" de hoje, a
		-- reserva do FBI; com o colete do Blender, a camisa e o nó da gravata aparecem acima dele)
		local front0 = -T.Z / 2
		piece(folder, torso, "ShirtFront", Vector3.new(T.X * 0.3, T.Y * 0.5, 0.04), CFrame.new(0, T.Y * 0.25, front0 - 0.02), rgb(look.Collar))
		local tie = rgb(look.Tie)
		piece(folder, torso, "Tie", Vector3.new(0.18, T.Y * 0.4, 0.05), CFrame.new(0, T.Y * 0.16, front0 - 0.045), tie)
		piece(folder, torso, "TieKnot", Vector3.new(0.24, 0.16, 0.06), CFrame.new(0, T.Y * 0.41, front0 - 0.05), tie)
		shades(folder, head, covered)
	end
	-- o colete do Blender: as letras na frente lisa dele (escalada pelo tronco, como o colete)
	for name in VESTS do
		if worn[name] then
			front = Config.GuardLook.VestLetters.Front * T.Z / Config.GuardLook.R15.UpperTorso[3]
		end
	end
	letters(folder, torso, look, front)
	local extra = if look.Extra then EXTRAS[look.Extra] else nil
	if extra then
		local ok, err = pcall(extra, folder, function(name: string): BasePart?
			local p = model:FindFirstChild(name)
			return if p and p:IsA("BasePart") then p else nil
		end)
		if not ok then
			warn("[GuardBody] o detalhe " .. look.Extra .. " não entrou:", err)
		end
	end
end

local function buildR15(name: string, kind: string, index: number): Model?
	local look = lookOf(kind)
	local skin = skinOf(look, index)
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
	if look.Head then
		desc.HeadScale = look.Head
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
	local feet = if look.Barefoot then skin else rgb(look.Shoes or Config.GuardLook.Shoes)
	local forearm = if look.ShortSleeves or look.BareArms then skin else shirt
	local sleeve = if look.BareArms then skin else shirt
	local shin = if look.Shorts then skin elseif look.Boots then rgb(look.Boots) else pants
	local hands = if look.Gloves then rgb(look.Gloves) else skin
	local paint = {
		LowerTorso = if look.Hips then rgb(look.Hips) else pants,
		LeftUpperArm = sleeve,
		RightUpperArm = sleeve,
		LeftLowerArm = forearm,
		RightLowerArm = forearm,
		LeftHand = hands,
		RightHand = hands,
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
	local skin = skinOf(look, index)
	local sleeve = if look.BareArms then skin else shirt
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
		part("Head", Vector3.new(1.2, 1.2, 1.2), Vector3.new(0, 4.6, 0), skin, if look.Outfit == "House" then Enum.PartType.Ball else nil), -- redonda por baixo da máscara e do elmo
		part("Left Arm", Vector3.new(1, 2, 1), Vector3.new(-1.5, 3, 0), sleeve),
		part("Right Arm", Vector3.new(1, 2, 1), Vector3.new(1.5, 3, 0), sleeve),
		part("Left Leg", Vector3.new(1, 2, 1), Vector3.new(-0.5, 1, 0), pants),
		part("Right Leg", Vector3.new(1, 2, 1), Vector3.new(0.5, 1, 0), pants),
	}
	if look.Outfit == "Chef" then
		table.insert(parts, part("HatBand", Vector3.new(1.4, 0.5, 1.4), Vector3.new(0, 5.35, 0), hat))
		table.insert(parts, part("HatPuff", Vector3.new(2, 1.6, 2), Vector3.new(0, 6.2, 0), hat, Enum.PartType.Ball))
	elseif look.Outfit ~= "Robot" and look.Outfit ~= "House" then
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
	if look.Outfit == "Robot" or look.Outfit == "House" then
		local folder = Instance.new("Folder")
		folder.Name = "Uniform"
		folder.Parent = model
		if look.Outfit == "House" then
			dressHouse(model, folder, look)
		else
			require(script.Parent.CofraoRobo).Dress(model, folder, look, { Piece = piece, Egg = egg, Gear = weldGear })
		end
	end
	return model
end

---------------------------------------------------------------------
-- O boneco feito no Blender
---------------------------------------------------------------------

local made: { [string]: number } = {} -- quantos já saíram de cada tipo: quem tem mais de um corpo vai revezando
local deadline: number? = nil -- até quando esperar um modelo que tem ID e ainda não chegou
local trial = Crew.Trial(Config.GuardLook.Trial) -- a prova de que eles andam, uma só para a polícia e os seguranças
local failed: { () -> () } = {}

-- o fim de um boneco do Blender (gente ou fera): o que colide e apanha, o Humanoid e o que a tela lê
local function finish(name: string, model: Model, root: BasePart, hip: number, id: string, k: number): Model
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = d == root
			d.CanTouch = d == root
			d.CanQuery = d.Parent == model -- o tiro acerta o corpo; a roupa não conta
			d.Massless = d ~= root
		end
	end
	root.Transparency = 1
	root.CastShadow = false
	local humanoid = Instance.new("Humanoid")
	humanoid.RigType = Enum.HumanoidRigType.R15
	humanoid.AutomaticScalingEnabled = false
	humanoid.HipHeight = hip
	Instance.new("Animator").Parent = humanoid -- para as animações do dono do jogo (Config.Animations), se um dia houver
	humanoid.Parent = model
	model.Name = name
	model.PrimaryPart = root
	model:SetAttribute("Body", id)
	model:SetAttribute("Outfit", k)
	CraftedBody.Count(model)
	return model
end

-- a fera da polícia (BeastBody), se o modelo dela já está no jogo; se der errado, no lugar dela fica o policial de sempre
local function beast(name: string): Model?
	local untilAt = deadline or os.clock() + Config.GuardLook.ModelWait
	deadline = untilAt
	local ok, model, root, hip, person, k = pcall(BeastBody.Build, untilAt)
	if not ok then
		warn("[GuardBody] a fera da polícia não montou:", model)
		return nil
	end
	if trial.Sure == false or not (model and root and hip and person and k) then
		return nil
	end
	return finish(name, model, root, hip, person.Id, k)
end

local function crafted(name: string, kind: string, rank: string?, fera: boolean?): Model?
	if not Config.GuardLook.Crafted or trial.Sure == false then
		return nil
	end
	local animal = if fera then beast(name) else nil
	if animal then
		return animal
	end
	local n = (made[kind] or 0) + 1
	local lookName, k = Crew.For(Config, kind, n)
	if not (lookName and k) then
		return nil
	end
	made[kind] = n -- já: a espera pelo modelo cede, e o próximo do mesmo tipo tem de sair com outra cara
	local look = (Config :: any)[lookName]
	local person = look.People[k]
	local untilAt = deadline or os.clock() + Config.GuardLook.ModelWait
	deadline = untilAt
	local troop = if rank then PoliceBody.Find(person.Id, rank, untilAt) else nil -- a tropa nova, se os modelos dela já chegaram
	if troop then
		look, person, k = troop.Look, troop.Person, troop.Index
	end
	local gear = if troop then troop.Gear else CraftedBody.Find(person.Model, untilAt)
	local kit = if troop then troop.Kit elseif gear then CraftedBody.Find(look.Body, untilAt) else nil
	if trial.Sure == false then
		return nil -- a prova falhou enquanto ele esperava o modelo: no corpo de antes, como os outros
	end
	local model, root, hip = nil, nil, nil
	if kit and gear then
		model, root, hip = CraftedBody.Assemble(look, person, kit, gear)
	end
	if not (model and root and hip) then
		return nil
	end
	if troop then
		PoliceBody.Finish(model, troop)
	end
	return finish(name, model, root, hip, person.Id, k)
end

-- um passo (dt segundos) de quem quer andar: o Guards e a Police chamam enquanto a prova não acaba
function GuardBody.Walked(model: Model, root: BasePart, dt: number)
	if trial.Sure ~= nil or model:GetAttribute("Body") == nil then
		return
	end
	local at = root.CFrame
	if trial.Step(model, dt, at.X, at.Z, at.UpVector.Y) == false then
		warn("[GuardBody] os bonecos novos não saíram do lugar: este servidor volta ao corpo de antes")
		for _, fn in failed do
			task.spawn(fn)
		end
	end
end

-- fn: os bonecos novos não andaram, e quem manda neles tem de refazer os seus
function GuardBody.OnFail(fn: () -> ())
	table.insert(failed, fn)
end

---------------------------------------------------------------------
-- Montar e pôr no chão
---------------------------------------------------------------------

-- O boneco do Blender, senão Models3D.<Kind> (com HumanoidRootPart), senão o R15 do Roblox, senão os blocos.
-- `index` é o número do segurança (1, 2, 3...): escolhe o tom de pele. crew = o Kind da ficha, quando não é o mesmo (o reforço da câmera).
-- rank = a patente do policial (PoliceDress.Rank): com ela, o corpo é o da tropa nova (PoliceBody), se os modelos já estão no jogo.
-- fera = este policial é a onça da tropa (BeastBody.Here), se o modelo dela já está no jogo.
function GuardBody.Build(name: string, kind: string, index: number, crew: string?, rank: string?, fera: boolean?): Model
	local ok, body = pcall(crafted, name, crew or kind, rank, fera)
	if ok and body then
		return body
	elseif not ok then
		warn("[GuardBody] o boneco de " .. (crew or kind) .. " não montou (fica o de sempre):", body)
	end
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
	if model:GetAttribute("Body") then
		return nil -- quem anima é a tela de cada um (GuardLife)
	end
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
