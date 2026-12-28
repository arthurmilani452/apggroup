--!strict
--[[
	BeastBody (ModuleScript em ServerScriptService > Game): monta a fera da polícia (Config.BeastLook, a onça-pintada da tropa) com o modelo do Blender: um bicho de quatro
	patas com os nomes de peça do R15 e as juntas do BeastRig, preso num HumanoidRootPart do tamanho do de gente. Para o servidor é um policial como os outros: anda, apanha,
	escorrega e some na fumaça do mesmo jeito; quem o anima é a tela (GuardLife e BeastClips).
	A peça <osso>Pele de cada osso é o osso; as outras vão soldadas nela, na pasta Wear. Usa o GuardBody, que termina o boneco (Humanoid e colisão).
	  • BeastBody.Here(zone, n) -> boolean     o n-ésimo policial desta zona é a fera? (Config.BeastLook.Zones)
	  • BeastBody.Build(deadline?) -> (Model, raiz, altura do quadril, a ficha, o número dela)?     nil = desligada, com ID 0 ou ainda não chegou: fica o policial de sempre
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BeastRig = require(ReplicatedStorage.Shared.BeastRig)
local Config = require(ReplicatedStorage.Shared.Config)
local CraftedBody = require(script.Parent.CraftedBody)

local BeastBody = {}

local MAIN = "Pele"

function BeastBody.Here(zone: number, n: number): boolean
	local look = Config.BeastLook
	return look.On == true and look.Zones[zone] == n
end

-- a cópia limpa de uma peça, no lugar dela no bicho em pé na origem
local function copy(part: BasePart, origin: CFrame): BasePart
	local p = part:Clone()
	for _, child in p:GetChildren() do
		if not child:IsA("SurfaceAppearance") then
			child:Destroy()
		end
	end
	p.Anchored = false
	p.CFrame = origin:ToObjectSpace(part.CFrame)
	return p
end

function BeastBody.Assemble(look: any, gear: Instance): (Model?, BasePart?, number?)
	local origin, parts = CraftedBody.Stock(gear)
	if not origin then
		return nil, nil, nil
	end
	local rig = look.Rig
	local model = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2, 2, 1)
	root.CFrame = CFrame.new(rig.Root[1], rig.Root[2], rig.Root[3])
	root.Parent = model
	local bones: { [string]: BasePart } = { HumanoidRootPart = root }
	for label, list in parts do
		local bone, rest = BeastRig.Bone(label)
		if bone and rest == MAIN then
			local p = copy(list[1], origin)
			p.Name = bone
			p.CastShadow = true
			p.Parent = model
			bones[bone] = p
		end
	end
	for _, j in BeastRig.Joints(rig) do
		local a, b = bones[j.parent], bones[j.child]
		if not (a and b) then
			model:Destroy()
			return nil, nil, nil -- modelo antigo ou incompleto: a reserva
		end
		local at = CFrame.new(j.at[1], j.at[2], j.at[3])
		local joint = Instance.new("Motor6D")
		joint.Name = j.name
		joint.Part0, joint.Part1 = a, b
		joint.C0, joint.C1 = a.CFrame:ToObjectSpace(at), b.CFrame:ToObjectSpace(at)
		joint.Parent = b
	end
	local wear = CraftedBody.Wear(model)
	for label, list in parts do
		local bone, rest = BeastRig.Bone(label)
		if not bone or rest == MAIN then
			continue
		end
		for _, source in list do
			local p = copy(source, origin)
			p.Name = label
			CraftedBody.Weld(bones[bone], p, bones[bone].CFrame:ToObjectSpace(p.CFrame))
			p.Parent = wear
		end
	end
	return model, root, rig.Root[2] - root.Size.Y / 2
end

function BeastBody.Build(deadline: number?): (Model?, BasePart?, number?, any?, number?)
	local look = Config.BeastLook
	local person = look.People[1]
	local gear = if look.On then CraftedBody.Find(person.Model, deadline) else nil
	if not gear then
		return nil, nil, nil, nil, nil
	end
	local model, root, hip = BeastBody.Assemble(look, gear)
	if model then
		model:SetAttribute("Dress", person.Id) -- é por ele que a tela sabe o que acende (CopLights)
	end
	return model, root, hip, person, 1
end

return BeastBody
