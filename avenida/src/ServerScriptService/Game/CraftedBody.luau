--[[
	CraftedBody (ModuleScript em ServerScriptService > Game): monta um boneco feito no Blender. São 15 peças com os nomes e as juntas (Motor6D) do R15, então tudo o
	que mexe um R15 mexe nele também, mais as peças soldadas: a cara e, na pasta Wear, o que é só da pessoa (o rótulo começa pelo membro).
	Usam o PedestrianBodies (o povo da rua e os ladrões rivais, que a tela move) e o GuardBody (a polícia e os seguranças, que andam com Humanoid).
	  CraftedBody.Assemble(look, person, kit, gear) -> (Model, raiz, altura do quadril)?   look = a ficha da turma (Config.PedestrianLook, RivalLook...); kit = o
	                                                corpo de todo mundo (look.Body); gear = o modelo só da pessoa. nil = modelo antigo ou incompleto
	  CraftedBody.Find(name, deadline?) -> Instance?     o modelo no servidor (ModelNames.ServerOnly); o que tem ID e ainda está chegando, espera até deadline
	  CraftedBody.Stand(gear) -> Model?     o estrado de quem trabalha em cima de alguma coisa (os rótulos que começam por Stand): ancorado, com a origem no pé da pessoa
	  CraftedBody.Weld(limb, piece, offset), CraftedBody.Wear(model) -> Folder
	  CraftedBody.Stock(source) -> (a origem do modelo, as peças dele por rótulo)     (o BeastBody monta a fera da polícia com ele)
	  CraftedBody.Count(model)     o último passo, antes de pôr no mundo: diz à tela (atributo Whole) quantas peças esperar, porque um boneco chega nela em pedaços (BodyAnim.Arrived)
	Quem divide o modelo com outro diz em Skip os rótulos que não usa. O olho fechado (Wink), a sobrancelha de bravo (Angry) e as peças de um momento só (Props) nascem escondidos.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local PedRig = require(ReplicatedStorage.Shared.PedRig)

local CraftedBody = {}

local SHADOW = 1 -- a peça solta menor que isto não faz sombra

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function CraftedBody.Weld(limb: BasePart, p: BasePart, offset: CFrame)
	local w = Instance.new("Weld")
	w.Name = "LookWeld"
	w.Part0 = limb
	w.Part1 = p
	w.C0 = offset
	w.Parent = p
	p.CastShadow = math.max(p.Size.X, p.Size.Y, p.Size.Z) >= SHADOW
end

function CraftedBody.Wear(model: Model): Folder
	local folder = Instance.new("Folder")
	folder.Name = "Wear"
	folder.Parent = model
	return folder
end

function CraftedBody.Count(model: Model)
	model:SetAttribute("Whole", #model:GetDescendants())
end

function CraftedBody.Find(name: string, deadline: number?): Instance?
	while true do
		local store = ServerStorage:FindFirstChild("Models3D")
		local found = store and store:FindFirstChild(name)
		if found or (Config.Models[name] or 0) == 0 or os.clock() >= (deadline or 0) then
			return found
		end
		task.wait(0.25)
	end
end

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

CraftedBody.Stock = stock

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

function CraftedBody.Assemble(look: any, person: any, kit: Instance, gear: Instance): (Model?, BasePart?, number?)
	local origin, parts = stock(kit)
	local gearOrigin, gearParts = stock(gear)
	if not (origin and gearOrigin) then
		return nil, nil, nil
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
			return nil, nil, nil -- modelo antigo ou incompleto: a reserva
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
			CraftedBody.Weld(limbs[piece.limb], p, limbs[piece.limb].CFrame:ToObjectSpace(p.CFrame))
		end
		p.Parent = model
	end
	local skull = person.Skull
	if skull and limbs.Head then -- pescoço comprido: a cabeça de verdade vem no modelo, Up studs acima. O Head vai para o lugar e o tamanho dela, invisível
		limbs.Head.Size, limbs.Head.Transparency = Vector3.one * skull.Size, 1 -- (é por ele que se acham o "!", as estrelas de quem está tonto e o bafo de quem bufa)
		limbs.Head.CFrame += Vector3.new(0, skull.Up, 0)
	end
	for _, j in PedRig.Joints(look.Rig) do
		local a, b = limbs[j.parent], limbs[j.child]
		if not (a and b) then
			model:Destroy()
			return nil, nil, nil
		end
		local at = CFrame.new(PedRig.Place(look, person, j.child, j.at))
		local joint = Instance.new("Motor6D")
		joint.Name = j.name
		joint.Part0, joint.Part1 = a, b
		joint.C0, joint.C1 = a.CFrame:ToObjectSpace(at), b.CFrame:ToObjectSpace(at)
		joint.Parent = b
	end
	-- o que é só dela
	local wear = CraftedBody.Wear(model)
	for label, list in gearParts do
		local limb = PedRig.Limb(label)
		if not limb or (person.Skip and table.find(person.Skip, label)) then
			continue
		end
		local hidden = (person.Wink and table.find(person.Wink, label)) or (person.Angry and table.find(person.Angry, label))
		for _, row in person.Props or {} do
			hidden = hidden or row.Label == label
		end
		for _, source in list do
			local p = fitted(source, gearOrigin, look, person, limb, false, false)
			p.Name = label
			if hidden then
				p.Transparency = 1
			end
			CraftedBody.Weld(limbs[limb], p, limbs[limb].CFrame:ToObjectSpace(p.CFrame))
			p.Parent = wear
		end
	end
	return model, root, look.Rig.Root * tall - root.Size.Y / 2
end

function CraftedBody.Stand(gear: Instance): Model?
	local origin, parts = stock(gear)
	local stand: Model? = nil
	for label, list in if origin then parts else {} do
		if string.sub(label, 1, 5) ~= "Stand" then
			continue
		end
		local model = stand or Instance.new("Model")
		stand = model
		for _, source in list do
			local p = source:Clone()
			for _, child in p:GetChildren() do
				if not child:IsA("SurfaceAppearance") then
					child:Destroy()
				end
			end
			p.Name = label
			p.CFrame = (origin :: CFrame):ToObjectSpace(source.CFrame)
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
			p.CastShadow = math.max(p.Size.X, p.Size.Y, p.Size.Z) >= SHADOW
			p.Parent = model
		end
	end
	if stand then
		stand.Name = "Stand"
		stand.WorldPivot = CFrame.identity
	end
	return stand
end

return CraftedBody
