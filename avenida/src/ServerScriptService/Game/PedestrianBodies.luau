--[[
	PedestrianBodies: os corpos do povo da rua (Task 34, spec A.5). Quem anda com eles é a tela de cada jogador (StarterPlayerScripts/Pedestrians); o servidor
	só monta os modelos, uma vez, e põe em ReplicatedStorage.PedestrianBodies.
	- Os ladrões rivais (Config.RivalLook, no mesmo formato) são montados do mesmo jeito, depois do povo, em ReplicatedStorage.RivalBodies (a tela é o Rivals).
	  Quem tem Eyes na ficha traz os olhos no modelo dele: os do corpo de todo mundo nem são montados.
	- Um corpo por pessoa de Config.PedestrianLook.People (Config.Pedestrians.Outfits corpos). Com os modelos do Blender em ServerStorage.Models3D (as peças do Body, que
	  todos dividem, e o Model da pessoa), own() veste e pinta o boneco: 15 peças com os nomes e as juntas (Motor6D) do R15, então tudo o que mexe um R15 mexe
	  nele também, mais as peças soldadas: a cara (Olho, Pupila, BocaRiso, Susto...) e, na pasta Wear, o que é só da pessoa (o rótulo começa pelo membro).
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
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local PedRig = require(ReplicatedStorage.Shared.PedRig)

local PedestrianBodies = {}

local LOOK = Config.PedestrianLook
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox tem o eixo em X: assim fica em pé
local SHADOW = 1 -- a peça solta menor que isto não faz sombra

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function weld(limb: BasePart, p: BasePart, offset: CFrame)
	local w = Instance.new("Weld")
	w.Name = "LookWeld"
	w.Part0 = limb
	w.Part1 = p
	w.C0 = offset
	w.Parent = p
	p.CastShadow = math.max(p.Size.X, p.Size.Y, p.Size.Z) >= SHADOW
end

local function wearOf(model: Model): Folder
	local folder = Instance.new("Folder")
	folder.Name = "Wear"
	folder.Parent = model
	return folder
end

-- o fim dos dois caminhos: sem colisão, só a raiz ancorada e invisível, e o Animator que toca as animações na tela
local function finish(model: Model, root: BasePart, look: any, k: number, hip: number): Model
	model.Name = (if look == LOOK then "Pedestrian" else "Rival") .. k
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

---------------------------------------------------------------------
-- o boneco do Blender
---------------------------------------------------------------------

-- a origem do modelo (a peça Pivot, no chão, no meio do boneco) e as peças dele por rótulo
local function stock(source: Instance): (CFrame?, { [string]: { BasePart } })
	local pivot = source:FindFirstChild("Pivot", true)
	local out: { [string]: { BasePart } } = {}
	for _, d in source:GetDescendants() do
		if d:IsA("BasePart") and d ~= pivot then
			local label = string.match(d.Name, "^(.-)_%x%x%x%x%x%x") or d.Name
			out[label] = out[label] or {}
			table.insert(out[label], d)
		end
	end
	return if pivot and pivot:IsA("BasePart") then pivot.CFrame else nil, out
end

-- a cópia limpa de uma peça no lugar dela no corpo desta pessoa, em pé na origem (left = no espelho; turn = de meia-volta)
local function fitted(part: BasePart, origin: CFrame, look: any, person: any, limb: string, left: boolean, turn: boolean): BasePart
	local rel = origin:ToObjectSpace(part.CFrame)
	local x, y, z = PedRig.Place(look, person, limb, { if left then -rel.X else rel.X, rel.Y, rel.Z })
	local sx, sy, sz = PedRig.Scale(person, limb)
	local s = Vector3.new(sx, sy, sz)
	local p = part:Clone()
	for _, child in p:GetChildren() do
		if child:IsA("BasePart") or child:IsA("JointInstance") or child:IsA("Constraint") or child:IsA("LuaSourceContainer") then
			child:Destroy()
		end
	end
	p.Anchored = false
	p.Size = Vector3.new(part.Size.X * (rel.RightVector * s).Magnitude, part.Size.Y * (rel.UpVector * s).Magnitude, part.Size.Z * (rel.LookVector * s).Magnitude)
	p.CFrame = CFrame.new(x, y, z) * (if turn then CFrame.Angles(0, math.pi, 0) else CFrame.identity) * rel.Rotation
	return p
end

local function own(look: any, k: number, person: any, kit: Instance, gear: Instance): Model?
	local origin, parts = stock(kit)
	local gearOrigin, gearParts = stock(gear)
	if not (origin and gearOrigin) then
		return nil
	end
	local model = Instance.new("Model")
	local tall, wide = person.Scale[1], person.Scale[2]
	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2 * wide, 2 * tall, wide)
	root.CFrame = CFrame.new(0, look.Rig.Root * tall, 0)
	root.Parent = model
	local limbs: { [string]: BasePart } = { HumanoidRootPart = root }
	-- o corpo: a primeira peça de cada membro é o membro; as outras (a cara, a sola, o chinelo) vão soldadas nele
	for _, piece in PedRig.Pieces(look, person) do
		if (piece.piece == "Susto" and person.Scream) or (person.Eyes and (piece.piece == "Olho" or piece.piece == "Pupila")) then
			continue -- grita com a boca do modelo dela; olha com os olhos dele
		end
		local source = parts[piece.piece] and parts[piece.piece][1]
		if not source or not (piece.main or limbs[piece.limb]) then
			model:Destroy()
			return nil -- modelo antigo ou incompleto: a reserva
		end
		local p = fitted(source, origin, look, person, piece.limb, piece.left, piece.turn)
		if piece.color then
			p.Color = rgb(piece.color)
		end
		if piece.main then
			p.Name = piece.limb
			limbs[piece.limb] = p
		else
			p.Name = piece.piece
			p.Transparency = if piece.piece == "Susto" then 1 else 0 -- só aparece no susto (Pedestrians.Face)
			weld(limbs[piece.limb], p, limbs[piece.limb].CFrame:ToObjectSpace(p.CFrame))
		end
		p.Parent = model
	end
	for _, j in PedRig.Joints(look.Rig) do
		local a, b = limbs[j.parent], limbs[j.child]
		if not (a and b) then
			model:Destroy()
			return nil
		end
		local at = CFrame.new(PedRig.Place(look, person, j.child, j.at))
		local joint = Instance.new("Motor6D")
		joint.Name = j.name
		joint.Part0, joint.Part1 = a, b
		joint.C0, joint.C1 = a.CFrame:ToObjectSpace(at), b.CFrame:ToObjectSpace(at)
		joint.Parent = b
	end
	-- o que é só dela
	local wear = wearOf(model)
	for label, list in gearParts do
		local limb = PedRig.Limb(label)
		for _, source in if limb then list else {} do
			local p = fitted(source, gearOrigin, look, person, limb :: string, false, false)
			p.Name = label
			weld(limbs[limb :: string], p, limbs[limb :: string].CFrame:ToObjectSpace(p.CFrame))
			p.Parent = wear
		end
	end
	return finish(model, root, look, k, look.Rig.Root * tall - root.Size.Y / 2)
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
	weld(limb, p, offset)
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
	local wear = wearOf(model)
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

-- o modelo do Blender, que fica só no servidor (ModelNames.ServerOnly): o que tem ID ainda pode estar chegando (o Models carrega todos juntos), então
-- espera por ele até `deadline`
local function modelOf(name: string, deadline: number): Instance?
	while true do
		local store = ServerStorage:FindFirstChild("Models3D")
		local found = store and store:FindFirstChild(name)
		if found or (Config.Models[name] or 0) == 0 or os.clock() >= deadline then
			return found
		end
		task.wait(0.25)
	end
end

-- o corpo da pessoa número k desta ficha; nil se não montar
local function build(look: any, k: number, deadline: number): Model?
	local person = look.People[k]
	if not person then
		return nil
	end
	local kit, gear = modelOf(look.Body, deadline), modelOf(person.Model, deadline)
	return (if kit and gear then own(look, k, person, kit, gear) else nil) or reserve(look, k, person)
end

-- os primeiros `want` corpos de uma ficha, na pasta `name` do ReplicatedStorage
local function publish(name: string, look: any, want: number, deadline: number)
	local folder = Instance.new("Folder")
	folder.Name = name
	folder:SetAttribute("Count", want) -- enquanto monta: todos; no fim, os que montaram
	local count = 0
	for k = 1, want do
		local ok, body = pcall(build, look, k, deadline)
		if ok and body then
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
	task.spawn(function()
		local deadline = os.clock() + LOOK.ModelWait
		publish("PedestrianBodies", LOOK, Config.Pedestrians.Outfits, deadline)
		if Config.Rivals.On then
			publish("RivalBodies", Config.RivalLook, #Config.RivalLook.People, deadline)
		end
	end)
end

return PedestrianBodies
