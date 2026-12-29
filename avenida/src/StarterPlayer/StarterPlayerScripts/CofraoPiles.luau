--[[
	CofraoPiles (ModuleScript em StarterPlayer > StarterPlayerScripts): as pilhas do cofre do Banco Cofrão e a montanha do fundo. Cada um vê as suas:
	o que eu pego some só da minha tela. Passou por cima, a pilha voa para o malote uma camada de cada vez, o som sobe um tom e o "+$" soma; a
	montanha do fundo vai baixando junto. A tela pega na hora em que a pessoa encosta e avisa o servidor (Game/Cofrao), que também olha por onde ela
	passou; se ele não confirmar em Config.CofraoLook.Pile.Wait segundos, a pilha volta. O dinheiro é sempre o dele. Para quem ele já disse que não
	pode levar nada (o atributo CofraoBarred: falta a arma ou o tutorial), elas nem saem do lugar.
	  CofraoPiles.Step(bank, phase, left, ask)  um quadro (o CofraoGame chama; bank é o CofraoWorld.Bank; ask(i) pede a pilha i ao servidor)
	  CofraoPiles.Mask(): number                as que já foram: as que o servidor pagou e as que acabaram de sair daqui
	Menos movimento: sem o pulinho. Gráficos leves: sem as estrelinhas.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CofraoRules = require(Shared:WaitForChild("CofraoRules"))
local Config = require(Shared:WaitForChild("Config"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local NoteRules = require(Shared:WaitForChild("NoteRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local NoteRain = require(script.Parent:WaitForChild("NoteRain"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CofraoPiles = {}

local C = Config.Cofrao
local P = Config.CofraoLook.Pile
local LAYERS = 3 -- as camadas de cada pilha (os rótulos Monte1 a Monte3 dos modelos); a de cima sai primeiro
local BUILD = 2 -- quantas a tela monta por quadro, enquanto a porta abre
local GRAB = { Nota = "Grab_Comum", Moeda = "Grab_Raro", Ouro = "Grab_Epico" }
local player = Players.LocalPlayer

type Piece = { Part: BasePart, Rel: CFrame, Size: Vector3, Layer: number }
type Pile = { At: CFrame, Pieces: { Piece }, Taken: number?, Gone: boolean, Up: boolean }
local piles: { Pile } = {}
local mask = 0
local last: Vector3? = nil -- onde a pessoa estava no quadro de antes, no quadro do prédio
local layers: number? = nil -- as camadas da montanha à mostra

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

---------------------------------------------------------------------
-- Montar
---------------------------------------------------------------------

local BILL, BAND, GOLD, DEEP = { 88, 176, 104 }, { 246, 240, 214 }, { 255, 196, 64 }, { 214, 146, 40 }
local LYING = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox nasce deitado de lado

-- sem os modelos do Blender: as mesmas pilhas em blocos. add(camada, tamanho, lugar, cor, forma)
local BLOCKS: { [string]: ((number, Vector3, CFrame, { number }, Enum.PartType?) -> ()) -> () } = {
	Nota = function(add)
		for i, row in { { 1, -0.68, 0.42, 7 }, { 1, 0.72, 0.36, -9 }, { 1, 0.02, -0.5, 3 }, { 2, -0.42, -0.04, 68 }, { 2, 0.5, 0, 104 }, { 3, 0.04, -0.06, 16 } } do
			local at = CFrame.new(row[2], 0.22 + 0.44 * (row[1] - 1), row[3]) * CFrame.Angles(0, math.rad(row[4]), 0)
			add(row[1], Vector3.new(1.34, 0.44, 0.74), at, BILL)
			add(row[1], Vector3.new(0.36, 0.45 + 0.004 * i, 0.76), at, BAND)
		end
		for k = -1, 1 do -- o leque de notas do alto
			add(3, Vector3.new(0.58, 1.02, 0.05), CFrame.new(0.04, 1.3, 0.06 * k) * CFrame.Angles(0, 0, math.rad(-26 * k)) * CFrame.new(0, 0.5, 0), if k == 0 then BAND else BILL)
		end
	end,
	Moeda = function(add)
		local function coin(layer: number, x: number, y: number, z: number, r: number, turn: CFrame)
			add(layer, Vector3.new(0.25, 2 * r, 2 * r), CFrame.new(x, y, z) * turn * LYING, GOLD, Enum.PartType.Cylinder)
		end
		add(1, Vector3.new(0.36, 1.9, 1.9), CFrame.new(0, 0.18, 0) * LYING, DEEP, Enum.PartType.Cylinder)
		coin(1, 0.62, 0.16, -0.66, 0.62, CFrame.Angles(0.1, 0, -0.1))
		coin(1, -0.74, 0.18, -0.5, 0.58, CFrame.Angles(-0.2, 0, 0.16))
		coin(1, -0.72, 0.24, 0.6, 0.62, CFrame.Angles(0.3, 0.5, 0.3))
		coin(1, 0.72, 0.3, 0.5, 0.6, CFrame.Angles(0.4, -0.5, -0.4))
		for k = 0, 2 do
			coin(2, 0.05 - 0.05 * k, 0.48 + 0.25 * k, 0.03 * k, 0.72 - 0.04 * k, CFrame.Angles(0.05 * (1 - k), 0, 0.05 * (k - 1)))
		end
		local up = CFrame.new(0.04, 2, 0.06) * CFrame.Angles(-0.15, math.rad(104), 0.1) -- a de pé
		add(3, Vector3.new(0.32, 1.84, 1.84), up, GOLD, Enum.PartType.Cylinder)
		add(3, Vector3.new(0.4, 1.3, 1.3), up, DEEP, Enum.PartType.Cylinder)
	end,
	Ouro = function(add)
		for _, row in { { 1, 0.05, -0.76, 3, 2.1 }, { 1, -0.06, 0, -2, 2.1 }, { 1, 0.02, 0.76, 4, 2.1 }, { 2, -0.42, 0, 86, 1.8 }, { 2, 0.42, 0, 95, 1.8 }, { 3, 0, 0, 24, 1.6 } } do
			add(row[1], Vector3.new(row[5], 0.48, 0.66), CFrame.new(row[2], 0.25 + 0.5 * (row[1] - 1), row[3]) * CFrame.Angles(0, math.rad(row[4]), 0), if row[1] == 2 then DEEP else GOLD)
		end
		local pig = CFrame.new(0, 1.96, 0) * CFrame.Angles(0, math.rad(24), 0) -- o porquinho de ouro do alto
		add(3, Vector3.one, pig, GOLD, Enum.PartType.Ball)
		add(3, Vector3.new(0.3, 0.44, 0.44), pig * CFrame.new(0, -0.02, -0.46) * CFrame.Angles(0, math.rad(90), 0), DEEP, Enum.PartType.Cylinder)
		for _, side in { -1, 1 } do
			add(3, Vector3.new(0.26, 0.34, 0.1), pig * CFrame.new(0.26 * side, 0.46, -0.16) * CFrame.Angles(0.3, 0, -0.4 * side), GOLD)
		end
	end,
}

local function build(b: any, i: number, gone: boolean): Pile
	local row = C.Piles[i]
	local at = b.Frame * CFrame.new(row[2], 0, row[3]) * CFrame.Angles(0, math.rad(37 * i % 90 - 45), 0)
	local pile: Pile = { At = at, Pieces = {}, Taken = nil, Gone = gone, Up = false }
	local folder = FX.Folder()
	local function add(part: BasePart, layer: number, rel: CFrame)
		part.CFrame, part.Parent = at * rel, if gone then nil else folder
		table.insert(pile.Pieces, { Part = part, Rel = rel, Size = part.Size, Layer = layer })
	end
	local made = FX.Made(C.Models[row[1]])
	if made then
		local pivot = made.WorldPivot
		local found = {}
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") then
				table.insert(found, part)
			end
		end
		for _, part in found do
			add(part, tonumber(string.match(part.Name, "^Monte(%d)")) or 1, pivot:ToObjectSpace(part.CFrame))
		end
		made:Destroy()
	else
		BLOCKS[row[1]](function(layer, size, rel, color, shape)
			add(FX.Block(folder, size, color, shape), layer, rel)
		end)
	end
	return pile
end

local function clear()
	for _, pile in piles do
		for _, piece in pile.Pieces do
			piece.Part:Destroy()
		end
	end
	table.clear(piles)
end

-- a montanha do fundo: as camadas que já foram somem só nesta tela
local function shrink(b: any, count: number)
	local model = layers ~= count and b.Model:FindFirstChild("Mountain")
	if not model or b.Model:GetAttribute("Folded") == true then -- (o Banco apagado de longe, ModelCull: pinta quando ele voltar)
		return
	end
	local fewer = layers ~= nil and count < (layers :: number)
	layers = count
	for _, part in model:GetDescendants() do
		local layer = part:IsA("BasePart") and tonumber(string.match((part.Parent :: Instance).Name, "^Monte(%d)$"))
		if layer then
			if fewer and layer == count + 1 and not low() then
				FX.Puff(CFrame.new(part.Position) * CFrame.Angles(math.rad(90), 0, 0), Config.Start.Spark)
			end
			part.LocalTransparencyModifier = if layer > count then 1 else 0
		end
	end
end

---------------------------------------------------------------------
-- Pegar
---------------------------------------------------------------------

local function grab(i: number, pile: Pile)
	pile.Taken = os.clock()
	mask = NoteRules.Add(mask, i)
	local count = CofraoRules.Taken(mask)
	FX.Sound(GRAB[C.Piles[i][1]], nil, Config.Start.Volume, NoteRules.Pitch(count, #C.Piles))
	if count == #C.Piles then
		FX.Sound("Legendary", nil, Config.Start.Volume)
	end
	NoteRain.Sum(CofraoRules.Values[i] * LevelRules.Loot(player:GetAttribute("BaseLevel") :: any)) -- vale mais num nível alto da base
	if not low() then
		FX.Puff(pile.At * CFrame.new(0, 1, 0) * CFrame.Angles(math.rad(90), 0, 0), Config.Start.Spark)
	end
end

local function put(piece: Piece, frame: CFrame, size: number)
	piece.Part.Size = piece.Size * size
	piece.Part.CFrame = frame * CFrame.new(piece.Rel.Position * size) * piece.Rel.Rotation
end

-- a pilha pega voa para as costas, camada por camada, encolhendo
local function draw(pile: Pile, root: BasePart?, clock: number)
	local taken = pile.Taken
	if not taken or pile.Gone then
		return
	end
	local goal = if root then root.CFrame * CFrame.new(P.Back[1], P.Back[2], P.Back[3]) else pile.At
	local flying = false
	for _, piece in pile.Pieces do
		local k = (clock - taken - (LAYERS - piece.Layer) * P.Out) / P.Fly
		if k >= 1 then
			piece.Part.Parent = nil
		else
			flying = true
			if k > 0 then
				put(piece, pile.At:Lerp(goal, k * k), 1 - 0.8 * k * k)
			end
		end
	end
	pile.Gone = not flying
end

-- a porta abriu: "aqui!", um pulinho de cada uma
local function hop(pile: Pile, i: number, age: number)
	local k = (age - (i - 1) * P.Wave) / P.Pop
	local up = k > 0 and k < 1 and not UI.lessMotion()
	if pile.Taken or not (up or pile.Up) then
		return
	end
	pile.Up = up
	local frame = pile.At * CFrame.new(0, if up then math.sin(k * math.pi) * P.Hop else 0, 0)
	for _, piece in pile.Pieces do
		piece.Part.CFrame = frame * piece.Rel
	end
end

function CofraoPiles.Mask(): number
	return mask
end

function CofraoPiles.Step(b: any, phase: string, left: number, ask: (number) -> ())
	local open = phase == "Open"
	-- a marca da vez passada só zera quando a porta acaba de abrir
	local server = if open or phase == "Closing" then tonumber(player:GetAttribute("CofraoMask")) or 0 else 0
	local character = player.Character
	local part = character and character:FindFirstChild("HumanoidRootPart")
	local root = if part and part:IsA("BasePart") then part else nil
	local at = if root then b.Frame:PointToObjectSpace(root.Position) else nil
	local before = last or at
	last = at
	local camera = Workspace.CurrentCamera
	local near = camera ~= nil and (camera.CFrame.Position - b.Frame.Position).Magnitude < P.Far
	mask = server
	if not near or not (open or phase == "Opening" or phase == "Closing") then
		if #piles > 0 then
			clear()
		end
		shrink(b, CofraoRules.Layers(CofraoRules.Taken(mask)))
		return
	end
	for _ = 1, math.min(BUILD, #C.Piles - #piles) do
		local i = #piles + 1
		piles[i] = build(b, i, NoteRules.Has(server, i))
	end

	-- as que a tela pegou contam até o servidor responder; sem resposta, voltam para o lugar
	local clock = os.clock()
	for i, pile in piles do
		if pile.Taken and not NoteRules.Has(server, i) then
			if clock - pile.Taken < P.Wait then
				mask = NoteRules.Add(mask, i)
			else
				pile.Taken, pile.Gone = nil, false
				for _, piece in pile.Pieces do
					put(piece, pile.At, 1)
					piece.Part.Parent = FX.Folder()
				end
			end
		end
	end
	if open and root and at and before and not root.Anchored then
		local owner = character :: Model
		if (at - before).Magnitude > Config.NoteRain.Jump then
			before = at
		end
		-- com o malote de outra loja nas costas o servidor não deixa: a pilha nem sai do lugar
		local other = mask == 0 and (tonumber(owner:GetAttribute("Carrying")) or 0) > 0
		local barred = player:GetAttribute("CofraoBarred") ~= nil
		if at.Y <= C.High and at.Y > -2 and not other and not barred and owner:GetAttribute("Knocked") ~= true then
			for _, i in CofraoRules.Touch(mask, { X = (before :: Vector3).X, Z = (before :: Vector3).Z }, { X = at.X, Z = at.Z }, C.Reach) do
				local pile = piles[i]
				if pile then
					grab(i, pile)
					ask(i)
				end
			end
		end
	end
	for i, pile in piles do
		if not pile.Taken and not pile.Gone and NoteRules.Has(server, i) then
			grab(i, pile) -- o servidor viu primeiro
		end
		if open then
			hop(pile, i, C.Open - left)
		end
		draw(pile, root, clock)
	end
	shrink(b, CofraoRules.Layers(CofraoRules.Taken(mask)))
end

return CofraoPiles
