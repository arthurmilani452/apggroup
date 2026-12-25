--!strict
--[[
	PedRig (ModuleScript em ReplicatedStorage > Shared): as contas do povo da rua (Config.PedestrianLook). Lógica pura, testada no Lune; usam o servidor
	(PedestrianBodies, que monta os corpos), a tela (Pedestrians) e as fotos (tools/preview/pedestres.luau).
	  PedRig.Limb(label)                   o membro do R15 em que a peça vai soldada e o resto do nome: "HandRSacola" -> "RightHand", "Sacola"
	  PedRig.Joints(rig)                   as juntas do boneco em pé, de cima para baixo: { name, parent, child, at }; as do lado esquerdo são o espelho
	  PedRig.Pieces(look, person)          as peças do PedCorpo que a pessoa usa: { limb, piece, color, main, left, turn }. main = vira a peça do R15 com o nome do
	                                       membro; as outras vão soldadas nela; left = no espelho; turn = dá meia-volta no espelho (o braço caído para dentro)
	  PedRig.Place(look, person, limb, p)  onde fica o ponto p do boneco padrão no corpo desta pessoa (altura, largura e cabeça dela)
	  PedRig.Scale(person, limb)           quanto a peça cresce em x, y e z
	  PedRig.Pool(look, zone)              os números das pessoas que andam na zona
	  PedRig.Often(look, zone, i)          quantas vezes mais a pessoa i aparece ali que as outras (1 = igual)
	  PedRig.Pick(look, zone, start, used) qual delas entra agora: a menos repetida (para o quanto ela aparece ali), contando a partir de start
]]

local PedRig = {}

export type V3 = { number }
export type Joint = { name: string, parent: string, child: string, at: V3 }
export type Piece = { limb: string, piece: string, color: V3?, main: boolean, left: boolean, turn: boolean }

local LIMBS = {
	Root = "HumanoidRootPart", Head = "Head", Torso = "UpperTorso", Hip = "LowerTorso", ArmR = "RightUpperArm", ArmL = "LeftUpperArm", ForeR = "RightLowerArm", ForeL = "LeftLowerArm",
	HandR = "RightHand", HandL = "LeftHand", LegR = "RightUpperLeg", LegL = "LeftUpperLeg", ShinR = "RightLowerLeg", ShinL = "LeftLowerLeg", FootR = "RightFoot", FootL = "LeftFoot",
}
PedRig.Limbs = LIMBS

-- o que cada parte da roupa veste: a parte -> os membros (o direito; o esquerdo é o espelho)
local SPOTS = {
	{ "Torso", "UpperTorso" }, { "Hip", "LowerTorso" }, { "Arm", "RightUpperArm" }, { "Fore", "RightLowerArm" }, { "Hand", "RightHand" }, { "Leg", "RightUpperLeg" },
	{ "Shin", "RightLowerLeg" }, { "Foot", "RightFoot" },
}

local function mirror(name: string): string
	return (string.gsub(name, "^Right", "Left"))
end

function PedRig.Limb(label: string): (string?, string)
	for n = 5, 3, -1 do
		local limb = LIMBS[string.sub(label, 1, n)]
		if limb then
			return limb, string.sub(label, n + 1)
		end
	end
	return nil, label
end

function PedRig.Joints(rig: any): { Joint }
	local out: { Joint } = {}
	for _, row in rig.Joints do
		local name, parent, child, at = row[1], row[2], row[3], row[4]
		table.insert(out, { name = name, parent = parent, child = child, at = at })
		if string.sub(name, 1, 5) == "Right" then
			table.insert(out, { name = mirror(name), parent = mirror(parent), child = mirror(child), at = { -at[1], at[2], at[3] } })
		end
	end
	return out
end

-- o que a pessoa veste em cada parte: o dela ou o de todo mundo
local function wear(look: any, person: any, key: string): any
	return if person.Wear and person.Wear[key] then person.Wear[key] else look.Wear[key]
end

function PedRig.Pieces(look: any, person: any): { Piece }
	local out: { Piece } = {}
	local colors = person.Colors
	table.insert(out, { limb = "Head", piece = "Cabeca", color = colors.Skin, main = true, left = false, turn = false })
	local face = { "Olho", "Pupila", "Susto" }
	table.move(wear(look, person, "Mouth"), 1, 9, 4, face) -- vazio = a boca vem no modelo da pessoa
	for _, piece in face do
		table.insert(out, { limb = "Head", piece = piece, main = false, left = false, turn = false } :: Piece)
	end
	for _, spot in SPOTS do
		local list, limb = wear(look, person, spot[1]), spot[2]
		for side = 0, if string.sub(limb, 1, 5) == "Right" then 1 else 0 do
			for i = 1, #list, 2 do
				table.insert(out, {
					limb = if side == 1 then mirror(limb) else limb,
					piece = list[i],
					color = colors[list[i + 1]],
					main = i == 1,
					left = side == 1,
					turn = side == 1 and table.find(look.Turn, list[i]) ~= nil,
				})
			end
		end
	end
	return out
end

function PedRig.Scale(person: any, limb: string): (number, number, number)
	local s = person.Scale or { 1, 1 }
	if limb == "Head" then
		local k = person.Head or 1
		return k, k, k
	end
	return s[2], s[1], s[2]
end

local function neckOf(look: any): V3
	for _, row in look.Rig.Joints do
		if row[1] == "Neck" then
			return row[4]
		end
	end
	return { 0, 0, 0 }
end

function PedRig.Place(look: any, person: any, limb: string, p: V3): (number, number, number)
	local s = person.Scale or { 1, 1 }
	if limb == "Head" then
		local neck, k = neckOf(look), person.Head or 1
		return neck[1] * s[2] + (p[1] - neck[1]) * k, neck[2] * s[1] + (p[2] - neck[2]) * k, neck[3] * s[2] + (p[3] - neck[3]) * k
	end
	return p[1] * s[2], p[2] * s[1], p[3] * s[2]
end

function PedRig.Pool(look: any, zone: number): { number }
	local out = {}
	for i, person in look.People do
		if not person.Zones or table.find(person.Zones, zone) then
			table.insert(out, i)
		end
	end
	return out
end

function PedRig.Often(look: any, zone: number, i: number): number
	local often = look.Often and look.Often[zone]
	return often and often[look.People[i].Id] or 1
end

function PedRig.Pick(look: any, zone: number, start: number, used: { [number]: number }): number
	local pool = PedRig.Pool(look, zone)
	local best, count = pool[1], math.huge
	for k = 0, #pool - 1 do
		local i = pool[(start - 1 + k) % #pool + 1]
		local n = ((used[i] or 0) + 1) / PedRig.Often(look, zone, i)
		if n < count then
			best, count = i, n
		end
	end
	return best
end

return PedRig
