--[[
	RaceWear (ModuleScript em StarterPlayer > StarterPlayerScripts): o que se ganha na CORRIDA DO CAMBURÃO e se veste, na tela de todo mundo: a medalha no
	peito dos três primeiros, até a próxima corrida (atributo Medal do jogador), e o tênis dourado de quem tem o recorde de hoje (RaceKing). Quem dá os dois
	é o servidor (Game/Race). As peças são do RaceKit, soldadas no corpo como as da fantasia (Shared/Costume), sem peso nem colisão.
	  RaceWear.Start()                - liga
	  RaceWear.Step()                 - confere todo mundo: quem ganhou, perdeu, renasceu ou trocou de corpo é vestido de novo
	  RaceWear.Fit(name, piece, limb) - o lugar e o tamanho de uma peça na parte do corpo `limb` (as cenas põem a medalha no boneco com a mesma conta)
	  RaceWear.Medals                 - o modelo da medalha de cada lugar
	  RaceWear.Bare(model)            - some com a medalha que uma cópia do corpo trouxe (no pódio, quem põe é a capivara)
]]

local Players = game:GetService("Players")

local RaceKit = require(script.Parent:WaitForChild("RaceKit"))

local RaceWear = {}

RaceWear.Medals = { "MedalhaOuro", "MedalhaPrata", "MedalhaBronze" }

local FOLDER = "CorridaWear"
local EVERY = 0.5 -- de quanto em quanto tempo confere (s)
local SHOES = "TenisOuro"

-- a origem do desenho na parte do corpo e o tamanho para o qual ele foi feito: no boneco de 15 partes e no antigo, de 6. O tênis cresce por igual
type Place = { Limb: string, At: Vector3, Ref: Vector3 }
local MEDAL: { Place } = { { Limb = "UpperTorso", At = Vector3.new(0, 0.8, 0), Ref = Vector3.new(2, 1.6, 1) }, { Limb = "Torso", At = Vector3.new(0, 1, 0), Ref = Vector3.new(2, 2, 1) } }
local FEET: { [string]: { Place } } = {
	PeE = { { Limb = "LeftFoot", At = Vector3.new(0.5, -0.15, 0), Ref = Vector3.one }, { Limb = "Left Leg", At = Vector3.new(0.5, -1, 0), Ref = Vector3.one } },
	PeD = { { Limb = "RightFoot", At = Vector3.new(-0.5, -0.15, 0), Ref = Vector3.one }, { Limb = "Right Leg", At = Vector3.new(-0.5, -1, 0), Ref = Vector3.one } },
}

type Worn = { Character: Model, Medal: number?, King: boolean, Limbs: { [string]: Vector3 }, Costume: Instance?, Box: Folder?, Hidden: { [BasePart]: number } }
local worn: { [Player]: Worn } = {}

local function limbOf(character: Instance, places: { Place }): BasePart?
	for _, place in places do
		local limb = character:FindFirstChild(place.Limb)
		if limb and limb:IsA("BasePart") then
			return limb
		end
	end
	return nil
end

-- a parte do corpo em que uma peça vai
function RaceWear.Limb(character: Instance, name: string, piece: RaceKit.Piece): BasePart?
	return limbOf(character, if name == SHOES then FEET[piece.Label] or FEET.PeD else MEDAL)
end

function RaceWear.Fit(name: string, piece: RaceKit.Piece, limb: BasePart): (CFrame, Vector3)
	local places = if name == SHOES then FEET[piece.Label] or FEET.PeD else MEDAL
	local place = places[1]
	for _, p in places do
		if p.Limb == limb.Name then
			place = p
		end
	end
	local k = if name == SHOES then Vector3.one * limb.Size.X else limb.Size / place.Ref
	local rel = piece.Rel
	local size = Vector3.new(piece.Size.X * (rel.RightVector * k).Magnitude, piece.Size.Y * (rel.UpVector * k).Magnitude, piece.Size.Z * (rel.LookVector * k).Magnitude)
	return CFrame.new((place.At + rel.Position) * k) * rel.Rotation, size
end

function RaceWear.Bare(model: Instance)
	local box = model:FindFirstChild(FOLDER)
	for _, name in RaceWear.Medals do
		local medal = box and box:FindFirstChild(name)
		for _, d in medal and medal:GetDescendants() or {} do
			if d:IsA("BasePart") then
				d.Transparency = 1
			end
		end
	end
end

local function wear(character: Model, name: string, box: Instance)
	local home = Instance.new("Folder")
	home.Name = name
	local set = RaceKit.Build(name, CFrame.identity, home)
	for _, piece in set.Pieces do
		local part, limb = piece.Part, RaceWear.Limb(character, name, piece)
		if not limb then
			part:Destroy()
			continue
		end
		local offset, size = RaceWear.Fit(name, piece, limb)
		part.CanCollide, part.CanTouch, part.CanQuery, part.Massless, part.CastShadow = false, false, false, true, false
		part.Size, part.CFrame = size, limb.CFrame * offset
		local weld = Instance.new("Weld")
		weld.Part0, weld.Part1, weld.C0 = limb, part, offset
		weld.Parent = part
		part.Anchored = false
	end
	home.Parent = box
end

local function strip(w: Worn)
	if w.Box then
		w.Box:Destroy()
	end
	for part, was in w.Hidden do
		part.Transparency = was
	end
end

-- a pantufa, o chinelo e a pata da fantasia saem debaixo do tênis (só nesta tela) e voltam quando ele sai
local function clearFeet(w: Worn, costume: Instance)
	for _, d in costume:GetDescendants() do
		local weld = if d:IsA("BasePart") then d:FindFirstChildOfClass("Weld") else nil
		local limb = weld and weld.Part0
		if limb and (limb.Name == "LeftFoot" or limb.Name == "RightFoot" or limb.Name == "Left Leg" or limb.Name == "Right Leg") then
			w.Hidden[d :: BasePart] = (d :: BasePart).Transparency;
			(d :: BasePart).Transparency = 1
		end
	end
end

local LIMBS = { "UpperTorso", "Torso", "LeftFoot", "RightFoot", "Left Leg", "Right Leg" }

local function check(player: Player)
	local character = player.Character
	local medal, king = tonumber(player:GetAttribute("Medal")), player:GetAttribute("RaceKing") == true
	local w = worn[player]
	if not character or not (medal and RaceWear.Medals[medal] or king) then
		if w then
			worn[player] = nil
			strip(w)
		end
		return
	end
	-- as partes de agora: o corpo da pessoa pode chegar ou mudar de tamanho depois
	local limbs: { [string]: Vector3 } = {}
	for _, name in LIMBS do
		local limb = character:FindFirstChild(name)
		if limb and limb:IsA("BasePart") then
			limbs[name] = limb.Size
		end
	end
	local costume = character:FindFirstChild("Fantasia")
	if w and w.Character == character and w.Medal == medal and w.King == king and w.Costume == costume and w.Box and w.Box.Parent == character then
		local same = true
		for _, name in LIMBS do
			same = same and w.Limbs[name] == limbs[name]
		end
		if same then
			return
		end
	end
	if w then
		strip(w)
	end
	local box = Instance.new("Folder")
	box.Name = FOLDER
	local new: Worn = { Character = character, Medal = medal, King = king, Limbs = limbs, Costume = costume, Box = box, Hidden = {} }
	worn[player] = new
	box.Parent = character
	if medal and RaceWear.Medals[medal] then
		wear(character, RaceWear.Medals[medal], box)
	end
	if king then
		wear(character, SHOES, box)
		if costume then
			clearFeet(new, costume)
		end
	end
end

function RaceWear.Step()
	for _, player in Players:GetPlayers() do
		check(player)
	end
	for player, w in worn do
		if player.Parent == nil then
			worn[player] = nil
			strip(w)
		end
	end
end

local started = false
function RaceWear.Start()
	if started then
		return
	end
	started = true
	task.spawn(function()
		local warned = false
		while true do
			local ok, err = pcall(RaceWear.Step)
			if not ok and not warned then
				warned = true
				warn("[RaceWear]", err)
			end
			task.wait(EVERY)
		end
	end)
end

return RaceWear
