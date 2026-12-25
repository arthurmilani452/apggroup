--[[
	Indoors (ModuleScript em ServerScriptService > Game): o teto de velocidade dentro das lojas, do Museu, do Banco e da casa (Config.Indoors; as
	contas são do Shared/IndoorRules). Na rua a esteira leva a 240 km/h; da porta ao balcão são menos de 30 studs, e naquela velocidade ninguém para
	na frente do caixa.
	- A cada Tick s vê quem está lá dentro, ou entrando pela porta, e manda refazer a velocidade só de quem mudou. Quem escreve continua sendo o
	  Economy.applyMovement e o Carry, que perguntam o Cap aqui.
	- A velocidade BASE (BaseWalkSpeed) não muda: o velocímetro, a conferência de teleporte do malote e o tempo mínimo da entrega seguem na de sempre.
	  Indoors.Cap(character, speed) -> number   a velocidade que vale para esse personagem agora
	  Indoors.See(player)                       uma olhada em uma pessoa; Indoors.Step() em todo mundo (o laço do Init)
	  Indoors.Boxes() -> { Box }                as lojas medidas (uma vez, no Init)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local IndoorRules = require(ReplicatedStorage.Shared.IndoorRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local Registry = require(script.Parent.Registry)

local Indoors = {}

local boxes: { IndoorRules.Box } = {}
local tops: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any -- personagem -> o teto de agora; quem está na rua não aparece

function Indoors.Cap(character: Model, speed: number): number
	return IndoorRules.Cap(speed, tops[character])
end

function Indoors.Boxes(): { IndoorRules.Box }
	return boxes
end

-- a loja medida: a união das peças da pasta Rooms (de parede a parede), a mesma conta da tela (ShopAlarmEdge), e o meio da porta da frente
local function boxOf(shop: Instance): IndoorRules.Box?
	local rooms = shop:FindFirstChild("Rooms")
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, p in if rooms then rooms:GetChildren() else {} do
		if p:IsA("BasePart") then
			local h = p.Size / 2
			for _, sx in { -1, 1 } do
				for _, sy in { -1, 1 } do
					for _, sz in { -1, 1 } do
						local c = p.CFrame:PointToWorldSpace(Vector3.new(sx * h.X, sy * h.Y, sz * h.Z))
						lo, hi = lo:Min(c), hi:Max(c)
					end
				end
			end
		end
	end
	if lo.X > hi.X then
		return nil
	end
	local door = shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	local at = if center and center:IsA("BasePart") then center.Position else nil
	return { X1 = lo.X, X2 = hi.X, Y1 = lo.Y, Y2 = hi.Y, Z1 = lo.Z, Z2 = hi.Z, DoorX = if at then at.X else nil, DoorZ = if at then at.Z else nil }
end

function Indoors.See(player: Player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not character or not root or not root:IsA("BasePart") then
		return
	end
	local at, v = root.Position, root.AssemblyLinearVelocity
	local loaded = (character:GetAttribute("Carrying") or 0) ~= 0 or player:GetAttribute("Chased") == true
	local top = IndoorRules.Top(boxes, player:GetAttribute("HomeIn") ~= nil, loaded, at.X, at.Y, at.Z, v.X, v.Z)
	if top ~= tops[character] then
		tops[character] = top :: any
		if Registry.Economy then
			Registry.Economy.RefreshSpeed(player)
		end
	end
end

function Indoors.Step()
	for _, player in Players:GetPlayers() do
		local ok, err = pcall(Indoors.See, player)
		if not ok then
			warn("[Indoors] falhou para um jogador:", err)
		end
	end
end

function Indoors.Init()
	table.clear(boxes)
	for _, name in ShopBook.FOLDERS do -- as lojas, as lojinhas, o Museu e o Banco
		local folder = Workspace:FindFirstChild(name)
		for _, shop in if folder then folder:GetChildren() else {} do
			local box = boxOf(shop)
			if box then
				table.insert(boxes, box)
			end
		end
	end
	task.spawn(function()
		while true do
			task.wait(Config.Indoors.Tick)
			Indoors.Step()
		end
	end)
end

return Indoors
