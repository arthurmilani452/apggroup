--[[
	LiveBody (ModuleScript em StarterPlayer > StarterPlayerScripts): o boneco vivo. Parado, ele conta notas, joga uma moeda ou olha para os lados; dentro da
	loja, antes do alarme, anda na ponta dos pés; sem fôlego, põe as mãos no joelho; caindo de muito alto, dá uma cambalhota. Só nesta tela (cada tela
	anima todos os bonecos perto), sem mexer no controle, na velocidade nem no servidor. O que toca em cada momento é do Shared/LiveRules; os números,
	do Config.LiveBody; os movimentos, clipes do corpo (o ID do dono no Config.Animations entra no lugar).
	Nada disto disputa com o resto: qualquer coisa que mande mais (malote, golpe, skate, esteira, esconderijo, nocaute, cena, dança) para tudo na hora.
	  LiveBody.Start()   liga o laço (o Scenes chama)
	  LiveBody.Step(dt)  um passo (o laço chama a cada Config.LiveBody.Tick)
	  LiveBody.Of(player)  o clipe que está tocando nele agora, ou nil
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LiveRules = require(Shared:WaitForChild("LiveRules"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local ShopAlarmEdge = require(script.Parent:WaitForChild("ShopAlarmEdge"))

local LiveBody = {}

local L = Config.LiveBody
local localPlayer = Players.LocalPlayer
local random = Random.new()
local started = false

type Live = {
	character: Model,
	memory: LiveRules.One,
	name: string?, -- o clipe tocando
	speed: number,
	from: number, -- quando ele começou
	stop: (() -> ())?,
	at: Vector3?,
	fell: boolean, -- bateu no chão agora, depois de uma queda alta
	parts: { BasePart }, -- o maço, a nota e a moeda
}
local lives: { [Player]: Live } = {}

local function halt(live: Live)
	if live.stop then
		live.stop()
	end
	for _, part in live.parts do
		part:Destroy()
	end
	table.clear(live.parts)
	live.name, live.stop = nil, nil
end

local function prop(size: { number }, color: { number }, name: string, shape: Enum.PartType?): BasePart
	local part = FX.Block(FX.Folder(), Vector3.new(size[1], size[2], size[3]), color, shape)
	part.Name = name
	part.CFrame = CFrame.new(0, -500, 0)
	return part
end

local function play(live: Live, name: string, speed: number)
	halt(live)
	live.name, live.speed, live.from = name, speed, os.clock()
	live.stop = BodyAnim.Play(live.character, name, { speed = speed, seconds = if name == "CountCash" then L.Acts.CountCash else nil })
	if name == "CountCash" then
		live.parts = { prop(L.Wad.Size, L.Wad.Color, "LiveWad"), prop({ 0.3, L.Wad.Size[2] + 0.03, L.Wad.Size[3] + 0.03 }, L.Wad.Band, "LiveWad"), prop(L.Wad.Bill, L.Wad.Color, "LiveWad") }
	elseif name == "CoinFlip" then
		live.parts = { prop({ L.Coin.Thick, L.Coin.Size, L.Coin.Size }, L.Coin.Color, "LiveCoin", Enum.PartType.Cylinder) }
	end
end

-- a palma da mão, com o eixo Y saindo dos dedos
local function palm(character: Model, side: string): CFrame?
	local hand = character:FindFirstChild(side .. "Hand")
	if hand and hand:IsA("BasePart") then
		return hand.CFrame * CFrame.new(0, -hand.Size.Y * 0.55, 0)
	end
	local arm = character:FindFirstChild(side .. " Arm")
	return if arm and arm:IsA("BasePart") then arm.CFrame * CFrame.new(0, -arm.Size.Y / 2 - 0.1, 0) else nil
end

-- o maço, a nota e a moeda acompanham as mãos a cada quadro
local function draw()
	for _, live in lives do
		local parts = live.parts
		if #parts == 0 then
			continue
		end
		local t = os.clock() - live.from
		local right, left = palm(live.character, "Right"), palm(live.character, "Left")
		if not (right and left) then
			continue
		end
		if live.name == "CountCash" then
			local lay = CFrame.Angles(math.rad(90), 0, 0)
			parts[1].CFrame, parts[2].CFrame, parts[3].CFrame = left * lay, left * lay, right * lay
		elseif live.name == "CoinFlip" then
			local up = LiveRules.Coin(t, L.Coin)
			local root = live.character:FindFirstChild("HumanoidRootPart")
			local turn = if root and root:IsA("BasePart") then root.CFrame.Rotation else CFrame.identity
			parts[1].CFrame = CFrame.new(right.Position + Vector3.new(0, 0.3 + (up or 0), 0)) * turn * (if up then CFrame.Angles(t * L.Coin.Spin * 2 * math.pi, 0, 0) else CFrame.Angles(0, 0, math.pi / 2))
		end
	end
end

local function truthy(v: any): boolean
	return v ~= nil and v ~= false and v ~= 0 and v ~= ""
end

local function training(at: Vector3): boolean
	local plots = Workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		local anchors = plot:FindFirstChild("Anchors")
		local tread = anchors and anchors:FindFirstChild("Treadmill")
		if tread and tread:IsA("Attachment") and (tread.WorldPosition - at).Magnitude < L.Treadmill then
			return true
		end
	end
	return false
end

-- dentro de uma loja sem alarme?
local function quietShop(at: Vector3): boolean
	for _, home in { "Shops", "SmallShops" } do
		local folder = Workspace:FindFirstChild(home)
		for _, shop in if folder then folder:GetChildren() else {} do
			if shop:IsA("Model") and shop:FindFirstChild("Rooms") then
				local box = ShopAlarmEdge.Box(shop)
				if RobberyRules.Inside(box, at) then
					return not table.find(FX.AlarmedShops(), shop)
				end
			end
		end
	end
	return false
end

-- na casa dos outros também se pisa leve
local function burgling(player: Player): boolean
	local at = tonumber(player:GetAttribute("HomeIn"))
	return at ~= nil and at ~= tonumber(player:GetAttribute("Plot"))
end

local function stepOne(player: Player, dt: number, eye: Vector3)
	local character, root, humanoid = SceneKit.Body(player)
	local live = lives[player]
	if live and live.character ~= character then
		halt(live)
		lives[player], live = nil, nil
	end
	if not (character and root and humanoid) then
		return
	end
	if not live then
		live = { character = character, memory = LiveRules.New(os.clock()), name = nil, speed = 1, from = 0, stop = nil, at = nil, fell = false, parts = {} }
		lives[player] = live
	end
	local me = player == localPlayer
	local at = root.Position
	local moved = if live.at then (at - live.at) / math.max(dt, 1e-3) else Vector3.zero
	live.at = at
	local fell = live.fell
	live.fell = false
	local speed = Vector3.new(moved.X, 0, moved.Z).Magnitude
	local walking = speed > L.Move or (me and humanoid.MoveDirection.Magnitude > 0.05)
	local free = (me or (at - eye).Magnitude < L.Near)
		and not humanoid.Sit
		and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0
		and character:GetAttribute("Knocked") ~= true
		and not truthy(character:GetAttribute("Skate"))
		and not truthy(character:GetAttribute("Hidden"))
		and not truthy(character:GetAttribute("Zipline"))
		and player:GetAttribute("Chased") ~= true
		and not (me and (SceneKit.Busy() or root.Anchored)) -- preso no lugar: outra coisa está cuidando do corpo
		and not BodyAnim.Busy(character)
		and not training(at)
	local most = tonumber(character:GetAttribute("MaxStamina")) or 0
	local breath = if most > 0 then (tonumber(character:GetAttribute("Stamina")) or most) / most else 1
	local want = LiveRules.Decide(live.memory, {
		free = free, moving = walking, air = math.abs(moved.Y) > L.Roll.Falling, fell = fell, breath = breath, shop = free and (burgling(player) or quietShop(at)), armed = character:FindFirstChildOfClass("Tool") ~= nil,
	}, os.clock(), L, random:NextNumber())
	local pace = if want == "TipToe" then LiveRules.Speed(math.max(speed, L.Move), L.TipToe) else 1
	if want ~= live.name or (want == "TipToe" and math.abs(pace - live.speed) > 0.05) then
		if want then
			play(live, want, pace)
		else
			halt(live)
		end
	end
end

function LiveBody.Step(dt: number)
	local off, low = SceneKit.Still(), SceneKit.Low()
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local here: { [Player]: boolean } = {}
	if not off then
		for _, player in Players:GetPlayers() do
			if player == localPlayer or not low then
				here[player] = true
				stepOne(player, dt, eye)
			end
		end
	end
	for player, live in lives do
		if not here[player] then
			halt(live)
			lives[player] = nil
		end
	end
end

-- a queda é olhada a cada quadro (o passo de Tick chegaria tarde): true se alguém acabou de bater no chão
local function watch(dt: number): boolean
	local any = false
	for _, live in lives do
		local root = live.character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") and LiveRules.Fall(live.memory, root.Position.Y, dt, L) then
			live.fell, any = true, true
		end
	end
	return any
end

function LiveBody.Of(player: Player): string?
	local live = lives[player]
	return if live then live.name else nil
end

function LiveBody.Start()
	if started then
		return
	end
	started = true
	local since = 0
	RunService.Heartbeat:Connect(function(dt: number)
		since += dt
		if not watch(dt) and since < L.Tick then
			return
		end
		local step = since
		since = 0
		local ok, err = pcall(LiveBody.Step, step)
		if not ok then
			warn("[LiveBody]", err)
		end
	end)
	RunService.PreRender:Connect(draw)
end

return LiveBody
