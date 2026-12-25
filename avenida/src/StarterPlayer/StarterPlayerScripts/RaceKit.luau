--[[
	RaceKit (ModuleScript em StarterPlayer > StarterPlayerScripts): as peças da CORRIDA DO CAMBURÃO que a rua (RaceFX) e as cenas (RaceScene) dividem.
	Cada uma é o modelo do Blender (Models3D) ou, sem ele, blocos arredondados com os mesmos rótulos. A origem do desenho é o chão, e a frente, o -Z.
	  RaceKit.Build(name, at, parent, blocks?)  - as peças, cada uma com o lugar dela no quadro do desenho (blocks: as de quem não está na lista daqui)
	  RaceKit.Move(set)                         - leva todas para onde set.Frames manda, de uma vez
	  RaceKit.Rest(set)                         - e com todas no lugar do desenho, em cima do set.At
	  RaceKit.Blow(set, air, lean?, stiff?)     - o inflável com `air` de ar (1 = cheio), pendendo `lean` (rad); stiff = os rótulos que não são de ar
	  RaceKit.Figure(name, parent)              - um bicho com juntas: a CapivaraJuiza ou o PomboFotografo
	  RaceKit.Act(figure, at, pose, mix, rise?) - põe o bicho em `at`, indo para a pose; mix = quanto do caminho até ela anda agora (1 = de uma vez)
]]

local Workspace = game:GetService("Workspace")

local FX = require(script.Parent:WaitForChild("FX"))

local RaceKit = {}

-- as cores dos blocos (as mesmas do desenho no Blender)
local GREEN, YELLOW, GOLD, NIGHT = { 34, 178, 88 }, { 255, 214, 40 }, { 255, 198, 46 }, { 24, 24, 46 }
local WHITE, INK, BLUE, RED = { 255, 252, 244 }, { 30, 30, 42 }, { 36, 104, 232 }, { 236, 58, 62 }
local FUR, FUR_D, CREAM = { 200, 130, 74 }, { 126, 78, 50 }, { 252, 206, 146 }
local FEATHER, FEATHER_D, FEATHER_L, KHAKI, STEEL = { 158, 166, 200 }, { 118, 126, 176 }, { 208, 214, 238 }, { 222, 180, 104 }, { 212, 222, 240 }
local BRONZE, ORANGE, CREAM_W, SKY = { 214, 128, 62 }, { 255, 124, 48 }, { 255, 240, 208 }, { 150, 214, 245 }
RaceKit.Green, RaceKit.Yellow, RaceKit.Gold, RaceKit.Night = GREEN, YELLOW, GOLD, NIGHT
RaceKit.White, RaceKit.Ink, RaceKit.Blue, RaceKit.Red = WHITE, INK, BLUE, RED

-- { rótulo, tamanho, lugar no quadro do desenho (a frente é -Z), cor, forma?, giro em graus? }
export type Block = { any }
export type Piece = { Part: BasePart, Rel: CFrame, Size: Vector3, Up: Vector3, Label: string }
export type Set = { At: CFrame, Pieces: { Piece }, Parts: { BasePart }, Frames: { CFrame } }
export type Figure = { Set: Set, Name: string, Pose: string, Now: { [string]: Vector3 }, Rise: number }

local UPRIGHT = { 0, 0, 90 } -- o cilindro nasce deitado no X

-- uma medalha: a fita em V, da nuca ao peito, e o disco na ponta
local function medal(color: { number }): { Block }
	return {
		{ "Fita", { 0.24, 1.15, 0.08 }, { -0.36, -0.42, -0.54 }, GREEN, nil, { 0, 0, 30 } }, { "Fita", { 0.24, 1.15, 0.08 }, { 0.36, -0.42, -0.54 }, GREEN, nil, { 0, 0, -30 } },
		{ "Medalha", { 0.16, 0.86, 0.86 }, { 0, -1.12, -0.62 }, color, "Cylinder", { 0, 90, 0 } }, { "Medalha", { 0.2, 0.5, 0.5 }, { 0, -1.12, -0.64 }, WHITE, "Cylinder", { 0, 90, 0 } },
	}
end

-- um par de tênis: o cano, o bico redondo e a sola branca; a origem é o chão, no meio dos dois pés
local function sneakers(color: { number }): { Block }
	local list: { Block } = {}
	for _, side in { -1, 1 } do
		local label = if side < 0 then "PeE" else "PeD"
		table.insert(list, { label, { 1.2, 0.24, 1.8 }, { 0.5 * side, 0.12, -0.2 }, WHITE })
		table.insert(list, { label, { 1.12, 0.6, 1.1 }, { 0.5 * side, 0.52, 0.1 }, color })
		table.insert(list, { label, { 1.1, 0.7, 1.1 }, { 0.5 * side, 0.4, -0.6 }, color, "Ball" })
	end
	return list
end

-- os três degraus do pódio, com a beirada de cima da cor de cada lugar
local function stand(): { Block }
	local list: { Block } = {}
	for _, step in { { 0, 3.84, GOLD }, { 4.68, 2.56, STEEL }, { -4.68, 1.28, BRONZE } } do
		local x, high = step[1] :: number, step[2] :: number
		table.insert(list, { "Boia", { 4.6, high - 0.3, 4.6 }, { x, (high - 0.3) / 2, 0 }, BLUE })
		table.insert(list, { "Tampo", { 4.7, 0.5, 4.7 }, { x, high - 0.25, 0 }, step[3] })
	end
	return list
end

local BLOCKS: { [string]: { Block } } = {
	-- a perua velha: a frente é o -Z e a porta de correr fica do lado +X
	PeruaCorrida = {
		{ "Corpo", { 7.4, 3, 14.6 }, { 0, 2.7, 0 }, ORANGE }, { "Corpo", { 7.2, 3.3, 13.8 }, { 0, 5.4, 0.2 }, CREAM_W }, { "Corpo", { 6.6, 0.5, 12.6 }, { 0, 7.1, 0.2 }, ORANGE },
		{ "Vidro", { 7.3, 1.5, 11.4 }, { 0, 5.3, 0.9 }, SKY }, { "Escuro", { 6.9, 1.9, 0.3 }, { 0, 5.2, -6.8 }, INK },
		{ "Farol", { 1.2, 1.2, 1.2 }, { -2.3, 2.9, -7 }, WHITE, "Ball" }, { "Farol", { 1.2, 1.2, 1.2 }, { 2.3, 2.9, -7 }, WHITE, "Ball" }, { "Cromo", { 7.5, 0.6, 0.6 }, { 0, 1.3, -7.2 }, STEEL },
		{ "Dentro", { 0.2, 4.6, 3 }, { 3.66, 3.7, -1.1 }, NIGHT }, { "PortaLado", { 0.24, 4.8, 3.2 }, { 3.72, 3.7, -1.1 }, ORANGE }, { "PortaLado", { 0.26, 1.4, 2.4 }, { 3.74, 5.2, -1.1 }, SKY },
		{ "Couro", { 2.4, 1, 2.6 }, { -1, 7.8, -2.4 }, FUR_D }, { "Couro", { 2.8, 0.9, 2.2 }, { 1, 7.8, 1.8 }, RED },
		{ "RodaF", { 1, 2.56, 2.56 }, { -3.2, 1.28, -4.5 }, INK, "Cylinder" }, { "RodaF", { 1, 2.56, 2.56 }, { 3.2, 1.28, -4.5 }, INK, "Cylinder" },
		{ "RodaT", { 1, 2.56, 2.56 }, { -3.2, 1.28, 4.5 }, INK, "Cylinder" }, { "RodaT", { 1, 2.56, 2.56 }, { 3.2, 1.28, 4.5 }, INK, "Cylinder" },
	},
	Podio = stand(), MedalhaOuro = medal(GOLD), MedalhaPrata = medal(STEEL), MedalhaBronze = medal(BRONZE), TenisOuro = sneakers(GOLD),
	CapivaraJuiza = {
		{ "Corpo", { 2.9, 2.9, 2.9 }, { 0, 1.75, 0.1 }, FUR, "Ball" }, { "Corpo", { 2.1, 2.1, 2.1 }, { 0, 1.7, -0.55 }, WHITE, "Ball" },
		{ "Cabeca", { 2.3, 2.3, 2.3 }, { 0, 3.9, 0 }, FUR, "Ball" }, { "Cabeca", { 1.5, 1.5, 1.5 }, { 0, 3.5, -1 }, FUR_D, "Ball" }, { "Cabeca", { 2.36, 0.6, 0.9 }, { 0, 4.25, -0.75 }, INK },
		{ "Cabeca", { 2.5, 2.5, 0.6 }, { 0, 4.95, 0 }, GREEN, "Cylinder", UPRIGHT }, { "OrelhaE", { 0.6, 0.6, 0.6 }, { -1.05, 4.8, 0.5 }, FUR_D, "Ball" }, { "OrelhaD", { 0.6, 0.6, 0.6 }, { 1.05, 4.8, 0.5 }, FUR_D, "Ball" },
		{ "BracoE", { 1.6, 0.8, 0.8 }, { -1.6, 1.9, -0.1 }, FUR, "Cylinder", { 0, 0, 60 } }, { "BracoD", { 1.5, 0.8, 0.8 }, { 1.65, 2.95, -0.35 }, FUR, "Cylinder", { 0, 0, 35 } },
		{ "Bandeira", { 3.2, 0.2, 0.2 }, { 2.5, 4.3, -0.8 }, CREAM, "Cylinder", { 0, 0, 76 } }, { "Bandeira", { 2, 1.35, 0.12 }, { 3.7, 5, -0.95 }, WHITE },
		{ "Bandeira", { 1, 0.68, 0.14 }, { 3.2, 5.34, -0.95 }, INK }, { "Bandeira", { 1, 0.68, 0.14 }, { 4.2, 4.66, -0.95 }, INK }, { "Apito", { 0.5, 0.5, 0.5 }, { 0, 1.84, -1.66 }, RED, "Ball" },
		{ "PeE", { 1.1, 1.1, 1.1 }, { -0.7, 0.55, -0.2 }, FUR_D, "Ball" }, { "PeD", { 1.1, 1.1, 1.1 }, { 0.7, 0.55, -0.2 }, FUR_D, "Ball" },
	},
	PomboFotografo = {
		{ "Corpo", { 1.6, 1.6, 1.6 }, { 0, 0.9, 0.05 }, KHAKI, "Ball" }, { "Corpo", { 1.2, 1.2, 1.2 }, { 0, 0.84, -0.32 }, FEATHER_L, "Ball" }, { "Corpo", { 0.8, 0.14, 1 }, { 0, 0.6, 0.9 }, FEATHER_D, nil, { -20, 0, 0 } },
		{ "Cabeca", { 0.9, 0.9, 0.9 }, { 0, 1.86, -0.1 }, FEATHER_D, "Ball" }, { "Cabeca", { 0.92, 0.26, 0.4 }, { 0, 1.98, -0.34 }, INK }, { "Cabeca", { 0.2, 0.2, 0.34 }, { 0, 1.75, -0.7 }, YELLOW },
		{ "Cabeca", { 0.22, 1.2, 1.2 }, { 0, 2.24, -0.08 }, KHAKI, "Cylinder", UPRIGHT }, { "Cabeca", { 0.46, 0.8, 0.8 }, { 0, 2.44, -0.08 }, KHAKI, "Cylinder", UPRIGHT },
		{ "AsaE", { 0.3, 0.8, 0.8 }, { -0.76, 1.05, -0.38 }, FEATHER, "Ball" }, { "AsaD", { 0.3, 0.8, 0.8 }, { 0.76, 1.05, -0.38 }, FEATHER, "Ball" },
		{ "Camera", { 0.9, 0.62, 0.5 }, { 0, 1.24, -1.05 }, INK }, { "Camera", { 0.34, 0.42, 0.42 }, { 0, 1.22, -1.42 }, STEEL, "Cylinder", { 0, 90, 0 } }, { "Flash", { 0.5, 0.5, 0.5 }, { 0.46, 1.76, -1.16 }, WHITE, "Ball" },
		{ "Pe", { 0.34, 0.2, 0.5 }, { -0.3, 0.1, -0.12 }, YELLOW }, { "Pe", { 0.34, 0.2, 0.5 }, { 0.3, 0.1, -0.12 }, YELLOW },
	},
	FitaChegada = {
		{ "FitaE", { 25.25, 1, 0.05 }, { -12.62, 2.8, 0.04 }, WHITE }, { "FitaE", { 25.25, 0.64, 0.08 }, { -12.62, 2.8, 0.04 }, RED },
		{ "FitaD", { 25.25, 1, 0.05 }, { 12.62, 2.8, 0.04 }, WHITE }, { "FitaD", { 25.25, 0.64, 0.08 }, { 12.62, 2.8, 0.04 }, RED },
	},
}

-- as juntas de cada bicho (art/blender/Corrida.py, JUNTAS e JUNTAS_POMBO), quem segura antes de quem é segurado, e as poses de lá em graus, em cima da
-- do modelo. Rise = quanto ele sai do chão
type Pose = { [string]: any }
local FIGURES: { [string]: { Joints: { any }, Poses: { [string]: Pose } } } = {
	CapivaraJuiza = {
		Joints = {
			{ "Corpo", nil, Vector3.new(0, 0.5, 0) }, { "Cabeca", "Corpo", Vector3.new(0, 2.92, 0.05) }, { "OrelhaE", "Cabeca", Vector3.new(-0.98, 4.66, 0.5) }, { "OrelhaD", "Cabeca", Vector3.new(0.98, 4.66, 0.5) },
			{ "BracoE", "Corpo", Vector3.new(-1.14, 2.58, 0.02) }, { "BracoD", "Corpo", Vector3.new(1.14, 2.58, 0.02) }, { "Bandeira", "BracoD", Vector3.new(2.16, 3.3, -0.62) },
			{ "Apito", "Corpo", Vector3.new(0, 2, -1.4) }, { "PeE", nil, Vector3.new(-0.62, 1, 0) }, { "PeD", nil, Vector3.new(0.62, 1, 0) },
		},
		Poses = {
			Wait = { Cabeca = { 3, 14, 5 }, BracoE = { 28, 0, -10 }, BracoD = { -10, 0, -34 }, Bandeira = { 0, 0, 40 }, OrelhaE = { 0, 0, 10 }, PeE = { 14, 0, 0 } },
			["3"] = { Cabeca = { -3, 0, 0 }, BracoD = { -22, 0, -52 }, Bandeira = { 0, 0, -44 }, BracoE = { -6, 0, 0 } },
			["2"] = { Cabeca = { 3, 0, 2 }, BracoD = { -6, 0, -8 }, Bandeira = { 0, 0, -26 }, BracoE = { -10, 0, -8 } },
			["1"] = {
				Rise = 0.12, Corpo = { 3, 0, 0 }, Cabeca = { 8, 0, 4 }, BracoD = { 16, 0, 28 }, Bandeira = { 0, 0, -20 }, BracoE = { -14, 0, -18 }, OrelhaE = { 0, 0, -12 }, OrelhaD = { 0, 0, 12 },
			},
			["0"] = { Corpo = { -12, 0, 6 }, Cabeca = { -4, 0, -4 }, BracoD = { -62, 0, 16 }, Bandeira = { -44, 0, 24 }, BracoE = { 52, 0, -22 }, OrelhaE = { 0, 0, 26 }, OrelhaD = { 0, 0, -26 } },
			Cheer = {
				Rise = 0.9, Corpo = { 3, 0, -5 }, Cabeca = { 10, 0, 6 }, BracoD = { 0, 0, 50 }, Bandeira = { 0, 0, -64 }, BracoE = { 0, 0, -132 }, OrelhaE = { 0, 0, -16 }, OrelhaD = { 0, 0, 16 },
				PeE = { 24, 0, -8 }, PeD = { -20, 0, 8 },
			},
		},
	},
	PomboFotografo = {
		Joints = {
			{ "Corpo", nil, Vector3.new(0, 0.34, 0) }, { "Cabeca", "Corpo", Vector3.new(0, 1.42, -0.08) }, { "AsaE", "Corpo", Vector3.new(-0.56, 1.24, -0.02) }, { "AsaD", "Corpo", Vector3.new(0.56, 1.24, -0.02) },
			{ "Camera", "Corpo", Vector3.new(0, 1.24, -0.02) }, { "Flash", "Camera", Vector3.new(0.46, 1.76, -1.16) },
		},
		Poses = {
			Wait = { Cabeca = { 0, 22, 4 }, Corpo = { 0, 6, 0 } },
			Aim = { Corpo = { 4, 0, 0 }, Cabeca = { 10, 0, 7 }, Camera = { 34, 0, 0 }, AsaE = { 34, 0, 0 }, AsaD = { 34, 0, 0 } },
			Click = { Rise = 0.1, Corpo = { 9, 0, 0 }, Cabeca = { 12, 0, 9 }, Camera = { 36, 0, 0 }, AsaE = { 36, 0, 0 }, AsaD = { 36, 0, 0 } },
			Cheer = { Rise = 0.35, Corpo = { 6, 0, 5 }, Cabeca = { 14, 0, -8 }, AsaE = { 0, 0, -96 }, AsaD = { 30, 0, 8 }, Camera = { 30, 0, 0 } },
		},
	},
}

function RaceKit.Build(name: string, at: CFrame, parent: Instance, blocks: { Block }?): Set
	local set: Set = { At = at, Pieces = {}, Parts = {}, Frames = {} }
	local function add(part: BasePart, rel: CFrame, label: string)
		local up = rel:VectorToObjectSpace(Vector3.yAxis) -- qual lado da peça é o alto: é por ele que ela enche
		table.insert(set.Pieces, { Part = part, Rel = rel, Size = part.Size, Up = Vector3.new(math.abs(up.X), math.abs(up.Y), math.abs(up.Z)), Label = label })
		table.insert(set.Parts, part)
	end
	local made = FX.Made(name)
	if made then
		local home = made:GetPivot()
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") then
				add(part, home:ToObjectSpace(part.CFrame), string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or part.Name)
			end
		end
		made.Parent = parent
	else
		for _, b in blocks or BLOCKS[name] or {} do
			local size, from, turn = b[2], b[3], b[6] or { 0, 0, 0 }
			local part = FX.Block(parent, Vector3.new(size[1], size[2], size[3]), b[4], if b[5] then (Enum.PartType :: any)[b[5]] else nil)
			part.Name = b[1]
			add(part, CFrame.new(from[1], from[2], from[3]) * CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3])), b[1])
		end
	end
	return set
end

function RaceKit.Move(set: Set)
	Workspace:BulkMoveTo(set.Parts, set.Frames, Enum.BulkMoveMode.FireCFrameChanged)
end

function RaceKit.Rest(set: Set)
	for i, piece in set.Pieces do
		set.Frames[i] = set.At * piece.Rel
	end
	RaceKit.Move(set)
end

function RaceKit.Blow(set: Set, air: number, lean: number?, stiff: { [string]: boolean }?)
	local tilt = set.At * CFrame.Angles(lean or 0, 0, 0)
	for i, piece in set.Pieces do
		local rel = piece.Rel
		if stiff and stiff[piece.Label] then
			set.Frames[i] = set.At * rel
		else
			set.Frames[i] = tilt * (CFrame.new(rel.X, rel.Y * air, rel.Z) * rel.Rotation)
			piece.Part.Size = piece.Size * (Vector3.one + piece.Up * (air - 1)) -- (quem não tem lado de cima, como o painel, não muda)
		end
	end
	RaceKit.Move(set)
end

function RaceKit.Figure(name: string, parent: Instance): Figure
	return { Set = RaceKit.Build(name, CFrame.identity, parent), Name = name, Pose = "", Now = {}, Rise = 0 }
end

function RaceKit.Act(figure: Figure, at: CFrame, name: string, mix: number, rise: number?)
	local def = FIGURES[figure.Name]
	local want: Pose = def.Poses[name]
	figure.Set.At, figure.Pose = at, name
	figure.Rise += ((rise or want.Rise or 0) - figure.Rise) * mix
	local world: { [string]: CFrame } = {}
	for _, joint in def.Joints do
		local label, from, pivot = joint[1] :: string, joint[2] :: string?, joint[3] :: Vector3
		local to = want[label]
		local turn = (figure.Now[label] or Vector3.zero):Lerp(if to then Vector3.new(to[1], to[2], to[3]) else Vector3.zero, mix)
		figure.Now[label] = turn
		world[label] = (if from then world[from] else CFrame.identity) * CFrame.new(pivot) * CFrame.Angles(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z)) * CFrame.new(-pivot)
	end
	local base = at * CFrame.new(0, figure.Rise, 0)
	for i, piece in figure.Set.Pieces do
		figure.Set.Frames[i] = base * (world[piece.Label] or CFrame.identity) * piece.Rel
	end
	RaceKit.Move(figure.Set)
end

return RaceKit
