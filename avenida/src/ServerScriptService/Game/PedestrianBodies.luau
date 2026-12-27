--[[
	PedestrianBodies: os corpos do povo da rua (Task 34, spec A.5). Quem anda com eles é a tela de cada jogador (StarterPlayerScripts/Pedestrians); o servidor
	só monta os modelos, uma vez, e põe em ReplicatedStorage.PedestrianBodies.
	- Os ladrões rivais (Config.RivalLook, no mesmo formato) são montados do mesmo jeito, depois do povo, em ReplicatedStorage.RivalBodies (a tela é o Rivals).
	  Quem tem Eyes na ficha traz os olhos no modelo dele: os do corpo de todo mundo nem são montados.
	- Os atendentes dos balcões (Config.ClerkLook e VendorLook; o pedreiro, WorksLook; e o Ladrão Noel, NoelLook, só enquanto o Natal está no ar) também, em
	  ReplicatedStorage.ClerkBodies, VendorBodies, WorksBodies e NoelBodies (a tela é o Clerks), com o estrado deles (Stand)
	  dentro do modelo. Eles não têm reserva: sem o modelo do Blender, o balcão fica como era.
	- Os policiais da cena de abertura (Config.Opening.Crew: três do Config.PoliceLook) também, em ReplicatedStorage.PoliceBodies (a tela é o Opening): a cena é a
	  primeira coisa que se vê, e num servidor que acabou de nascer ela passa antes de haver polícia na rua. Sem os modelos, a cena copia os da rua.
	- Um corpo por pessoa de Config.PedestrianLook.People (Config.Pedestrians.Outfits corpos). Com os modelos do Blender em ServerStorage.Models3D (as peças do Body, que
	  todos dividem, e o Model da pessoa), quem veste e pinta o boneco é o CraftedBody: um R15 de 15 peças com a cara (Olho, Pupila, BocaRiso, Susto...) e, na pasta
	  Wear, o que é só da pessoa.
	- Sem os modelos (ID 0, ou os que não chegaram em Config.PedestrianLook.ModelWait s), reserve() usa um R15 de verdade do Roblox, pelo mesmo caminho do
	  GuardBody (Players:CreateHumanoidModelFromDescription com o prazo Config.GuardLook.BuildTimeout), pintado com as cores da pessoa e com as peças do Extras
	  na mesma pasta Wear. O que não montar fica de fora (e sem nenhum, a pasta não aparece e a tela não mostra pedestre).
	- Puro enfeite: nenhuma peça colide, entra em consulta ou dispara toque; a HumanoidRootPart fica ancorada (a tela move o
	  boneco pelo CFrame dela) e as outras peças vêm junto pelas juntas (Motor6D), sem massa. Sem scripts (o Animate sai) e sem
	  Humanoid: um AnimationController com Animator toca as animações na tela, sem estado de física nem nome em cima da cabeça.
	  O atributo HipHeight guarda a altura do quadril (a tela põe o pé no chão com ela), Outfit, o número da pessoa e Person, o Id dela.
	- Não segura o servidor: monta numa thread, um de cada vez (os seguranças vêm primeiro na SYSTEMS do Main). A pasta vai para
	  o ReplicatedStorage assim que o primeiro corpo fica pronto (revisão final: o primeiro jogador num servidor novo não fica
	  sem pedestres), com o atributo Count = os corpos que ainda vão estar lá (Outfits enquanto monta; no fim, os que montaram)
	  e, no fim, Ready = true. A tela espera até ter Count corpos ou o Ready.
	  PedestrianBodies.Init()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local NatalRules = require(ReplicatedStorage.Shared.NatalRules)
local PedRig = require(ReplicatedStorage.Shared.PedRig)
local CraftedBody = require(script.Parent.CraftedBody)
local PoliceBody = require(script.Parent.PoliceBody)

local PedestrianBodies = {}

local LOOK = Config.PedestrianLook
local NAMES = { [LOOK] = "Pedestrian", [Config.RivalLook] = "Rival", [Config.PoliceLook] = "Cop", [Config.TroopLook] = "Cop" } :: { [any]: string }
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox tem o eixo em X: assim fica em pé

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- o fim dos dois caminhos: sem colisão, só a raiz ancorada e invisível, e o Animator que toca as animações na tela
local function finish(model: Model, root: BasePart, look: any, k: number, hip: number): Model
	model.Name = (NAMES[look] or "Clerk") .. k
	model:SetAttribute("Outfit", k)
	model:SetAttribute("Person", look.People[k].Id)
	model:SetAttribute("HipHeight", hip)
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
	root.CastShadow = false
	model.PrimaryPart = root
	return model
end

-- o boneco do Blender (CraftedBody)
local function own(look: any, k: number, person: any, kit: Instance, gear: Instance): Model?
	local model, root, hip = CraftedBody.Assemble(look, person, kit, gear)
	return if model and root and hip then finish(model, root, look, k, hip) else nil
end

---------------------------------------------------------------------
-- a reserva: o R15 do Roblox com a roupa pintada
---------------------------------------------------------------------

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

-- uma linha do Extras: peça simples soldada no membro do rótulo
local function extra(model: Model, wear: Folder, person: any, row: { any })
	local label, form, size, at, color, turn, material = row[1], row[2], row[3], row[4], row[5], row[6], row[7]
	local name = PedRig.Limb(label)
	local limb = name and model:FindFirstChild(name)
	if not (limb and limb:IsA("BasePart")) then
		return
	end
	local sx, sy, sz = PedRig.Scale(person, name :: string)
	local p = Instance.new("Part")
	p.Name = label
	local offset = CFrame.new(at[1] * sx, at[2] * sy, at[3] * sz)
	if turn then
		offset *= CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
	end
	if form == "Cylinder" then
		p.Shape = Enum.PartType.Cylinder
		p.Size = Vector3.new(size[1] * sy, size[2] * sx, size[3] * sz)
		offset *= UPRIGHT
	else
		p.Size = Vector3.new(size[1] * sx, size[2] * sy, size[3] * sz)
		if form == "Roll" then
			p.Shape = Enum.PartType.Cylinder
		elseif form == "Ball" then
			local round = Instance.new("SpecialMesh") -- a bola de tamanho diferente em cada lado
			round.MeshType = Enum.MeshType.Sphere
			round.Parent = p
		end
	end
	p.Color = rgb(color)
	p.Material = if material == "Neon" then Enum.Material.Neon else Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CFrame = limb.CFrame * offset
	CraftedBody.Weld(limb, p, offset)
	p.Parent = wear
end

local function reserve(look: any, k: number, person: any): Model?
	local paint: { [string]: Color3 } = {}
	for _, piece in PedRig.Pieces(look, person) do
		if piece.main and piece.color then
			paint[piece.limb] = rgb(piece.color)
		end
	end
	local desc = Instance.new("HumanoidDescription")
	desc.HeadColor = paint.Head
	desc.TorsoColor = paint.UpperTorso
	desc.LeftArmColor = paint.LeftUpperArm
	desc.RightArmColor = paint.RightUpperArm
	desc.LeftLegColor = paint.LeftUpperLeg
	desc.RightLegColor = paint.RightUpperLeg
	desc.HeightScale = person.Scale[1]
	desc.WidthScale = person.Scale[2]
	desc.DepthScale = person.Scale[2]
	desc.HeadScale = person.Head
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
	-- as cores peça por peça (o BodyColors pintaria o membro inteiro: a mão da cor da manga)
	for name, color in paint do
		local p = model:FindFirstChild(name)
		if p and p:IsA("BasePart") then
			p.Color = color
		end
	end
	local wear = CraftedBody.Wear(model)
	for _, row in person.Extras do
		extra(model, wear, person, row)
	end
	-- sem scripts e sem Humanoid: o Animator do AnimationController toca as animações na tela
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("BodyColors") then
			d:Destroy()
		end
	end
	local hip = humanoid.HipHeight
	humanoid:Destroy()
	return finish(model, root, look, k, hip)
end

---------------------------------------------------------------------

-- o corpo da pessoa número k desta ficha; nil se não montar
local function build(look: any, k: number, deadline: number): Model?
	local person = look.People[k]
	if not person then
		return nil
	end
	if not person.Extras and not CraftedBody.Find(person.Model, deadline) then
		return nil -- só existe feito no Blender: sem ID (ou não chegou), fica de fora
	end
	local troop = if look == Config.PoliceLook then PoliceBody.Find(person.Id, Config.TroopLook.Ranks.Opening, deadline) else nil
	if troop then -- os da cena de abertura, na tropa nova, se os modelos dela já chegaram (o Outfit é o número na ficha dela)
		local body = own(troop.Look, troop.Index, troop.Person, troop.Kit, troop.Gear)
		if body then
			PoliceBody.Finish(body, troop)
			return body
		end
	end
	local kit, gear = CraftedBody.Find(look.Body, deadline), CraftedBody.Find(person.Model, deadline)
	local model = if kit and gear then own(look, k, person, kit, gear) else nil
	local stand = if model and gear and (person.Spot or person.Place) then CraftedBody.Stand(gear) else nil
	if stand then
		stand.Parent = model
	end
	return model or (if person.Extras then reserve(look, k, person) else nil)
end

-- os primeiros `want` corpos de uma ficha (only = só os destes Ids), na pasta `name` do ReplicatedStorage
local function publish(name: string, look: any, want: number, deadline: number, only: { string }?)
	local folder = Instance.new("Folder")
	folder.Name = name
	folder:SetAttribute("Count", want) -- enquanto monta: todos; no fim, os que montaram
	local count = 0
	for k = 1, want do
		if only and not table.find(only, look.People[k].Id) then
			continue
		end
		local ok, body = pcall(build, look, k, deadline)
		if ok and body then
			CraftedBody.Count(body)
			body.Parent = folder
			count += 1
			if folder.Parent == nil then
				folder.Parent = ReplicatedStorage -- o primeiro corpo pronto já publica a pasta
			end
		elseif not ok then
			warn("[PedestrianBodies] o corpo " .. k .. " de " .. name .. " falhou:", body)
		end
	end
	if count == 0 then
		folder:Destroy() -- sem corpos, sem pedestres (a tela desiste em silêncio)
		return
	end
	folder:SetAttribute("Count", count)
	folder:SetAttribute("Ready", true)
end

function PedestrianBodies.Init()
	if Config.GuardLook.Crafted then -- numa thread só deles: um modelo atrasado não segura o povo da rua
		task.spawn(publish, "PoliceBodies", Config.PoliceLook, #Config.PoliceLook.People, os.clock() + LOOK.ModelWait, Config.Opening.Crew)
	end
	task.spawn(function()
		local deadline = os.clock() + LOOK.ModelWait
		publish("PedestrianBodies", LOOK, Config.Pedestrians.Outfits, deadline)
		if Config.Rivals.On then
			publish("RivalBodies", Config.RivalLook, #Config.RivalLook.People, deadline)
		end
		local crews: { [string]: any } = { ClerkBodies = (Config :: any).ClerkLook, VendorBodies = (Config :: any).VendorLook, WorksBodies = (Config :: any).WorksLook }
		if NatalRules.Active(Config.Natal, os.time()) then
			crews.NoelBodies = (Config :: any).NoelLook
		end
		for name, look in crews do
			if Config.Counter.On and look and #look.People > 0 then
				publish(name, look, #look.People, deadline)
			end
		end
	end)
end

return PedestrianBodies
