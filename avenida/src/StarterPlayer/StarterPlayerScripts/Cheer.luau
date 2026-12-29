--[[
	Cheer (ModuleScript em StarterPlayer > StarterPlayerScripts): a comemoração da entrega, maior conforme o valor: soco no ar, chuva de notas, escorregão de
	joelho e a dancinha do chinelo. Só nesta tela, por cima do ENTREGUE! de sempre: não tira a câmera nem o controle, e quem sai andando corta a festa.
	A escolha é do Shared/CheerRules e os números do Config.Cheer; os movimentos são clipes do corpo (o ID do dono no Config.Animations entra no lugar) e o
	efeito dele, ReplicatedStorage/VFX/Comemoracao, entra no lugar das notas e da poeira.
	  Cheer.On.Delivered(dados)      a entrega (Remotes.Event)
	  Cheer.Play(festa) -> boolean   a festa número 1 a 4, agora
	  Cheer.Other(onde) -> boolean   a dos outros jogadores: o soco no ar de quem está embaixo do dinheiro caindo
	  Cheer.Start()                  liga a dos outros (o efeito CashRain, que todo mundo recebe na entrega)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CheerRules = require(Shared:WaitForChild("CheerRules"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Config = require(Shared:WaitForChild("Config"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local Cheer = {}

local K = Config.Cheer
local localPlayer = Players.LocalPlayer
local serial = 0
local started = false

local function sandal(): PVInstance
	local model = FX.Prop("Chinelo")
	if model then
		return model
	end
	local S = K.Sandal
	local made = Instance.new("Model")
	local sole = FX.Block(made, Vector3.new(S.Size[1], S.Size[2], S.Size[3]), S.Color)
	local strap = FX.Block(made, Vector3.new(S.Size[1] * 0.9, S.Size[2] * 1.2, 0.14), S.Strap)
	strap.CFrame = sole.CFrame * CFrame.new(0, S.Size[2] * 0.7, -S.Size[3] * 0.18)
	made.PrimaryPart = sole
	return made
end

local function grip(character: Model): CFrame?
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	return if hand and hand:IsA("BasePart") then hand.CFrame * CFrame.new(0, -hand.Size.Y / 2 - 0.45, 0) * CFrame.Angles(math.rad(90), 0, 0) else nil
end

local function feet(root: BasePart, humanoid: Humanoid): Vector3
	local tall = if humanoid.HipHeight > 0 then humanoid.HipHeight + root.Size.Y / 2 else 3
	return root.Position - Vector3.new(0, tall, 0)
end

-- pode comemorar? (vivo, de pé, sem malote, sem skate, sem ninguém atrás e sem outra coisa mexendo o corpo)
local function able(character: Model): boolean
	return character:GetAttribute("Knocked") ~= true
		and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0
		and localPlayer:GetAttribute("Chased") ~= true
		and not character:GetAttribute("Skate")
		and not character:GetAttribute("Hidden")
end

function Cheer.Play(number: number): boolean
	local tier = K.Tiers[number]
	local character, root, humanoid = SceneKit.Body()
	if not (tier and character and root and humanoid) or SceneKit.Still() or not able(character) then
		return false
	end
	serial += 1
	local mine = serial
	local stop = BodyAnim.Play(character, tier.Clip)
	if not stop then
		return false
	end
	local clip = require(Shared:WaitForChild("BodyClips")).Get(tier.Clip)
	local thing: PVInstance? = nil
	if tier.Prop then
		thing = sandal()
		thing.Name = "CheerProp"
		thing.Parent = FX.Folder()
	end
	local t0, burst = os.clock(), false
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - t0
		local cut = mine ~= serial or not root.Parent or not able(character) or (tier.Stand and t > K.Leave and humanoid.MoveDirection.Magnitude > 0.1)
		if cut or t >= clip.Length then
			link:Disconnect()
			stop()
			if thing then
				local at = grip(character)
				if at and not cut then -- no fim o chinelo voa para trás, por cima do ombro
					local S = K.Sandal
					FX.Toss(thing :: any, at, root.CFrame:VectorToWorldSpace(Vector3.new(S.Speed[1], S.Speed[2], S.Speed[3])), Vector3.new(S.Spin[1], S.Spin[2], S.Spin[3]), S.Life, feet(root, humanoid).Y)
				else
					thing:Destroy()
				end
			end
			return
		end
		if thing then
			local at = grip(character)
			if at then
				thing:PivotTo(at)
			end
		end
		if not burst and t >= tier.At then
			burst = true
			local ground = feet(root, humanoid)
			if FX.Template("Comemoracao", CFrame.new(ground), 2) then
				return
			end
			SceneKit.Notes(root.Position + Vector3.new(0, 3.2, 0), ground.Y, tier.Notes, Config.BaseUp.Note)
			if tier.Clip == "KneeSlide" then
				for _, side in { -1, 1 } do
					FX.Puff(root.CFrame * CFrame.new(side * 0.6, ground.Y - root.Position.Y + 0.4, 0) * CFrame.Angles(math.rad(20), math.pi, 0), Config.BaseUp.Dust)
				end
				FX.Sound("Slip", ground, 0.35, 0.8)
			elseif number >= 2 then
				FX.Sound("Notas", ground, 0.4)
			else
				FX.Sound("Boing", ground, 0.3, 1.3)
			end
			SceneKit.Ring(ground + Vector3.new(0, 0.1, 0), 5 + number * 1.5, Config.BaseUp.Ring)
		end
	end)
	return true
end

Cheer.On = {}
function Cheer.On.Delivered(data: any)
	if type(data) ~= "table" then
		return
	end
	-- o dinheiro na escala da base dela: no nível 20 a coxinha não vira a maior festa
	local scale = LevelRules.Loot(LevelRules.Level({ Farm = Players.LocalPlayer:GetAttribute("BaseLevel") }))
	local number = CheerRules.Tier((tonumber(data.amount) or 0) / scale, data.rarity, K)
	local tier = K.Tiers[number]
	local t0 = os.clock()
	-- o malote sai da mão logo depois do aviso; e as festas paradas esperam a pessoa parar
	while os.clock() - t0 < K.Settle do
		local character, _, humanoid = SceneKit.Body()
		if character and humanoid and able(character) and (not tier.Stand or humanoid.MoveDirection.Magnitude < 0.1) then
			break
		end
		task.wait(0.05)
	end
	local _, _, humanoid = SceneKit.Body()
	if humanoid then
		Cheer.Play(if tier.Stand and humanoid.MoveDirection.Magnitude > 0.1 then tier.Else else number)
	end
end

function Cheer.Other(at: Vector3): boolean
	if SceneKit.Still() or SceneKit.Low() then
		return false
	end
	for _, player in Players:GetPlayers() do
		local character, root = SceneKit.Body(player)
		if player ~= localPlayer and character and root and (root.Position - at).Magnitude < K.Others and not BodyAnim.Busy(character) then
			return BodyAnim.Play(character, K.Tiers[1].Clip) ~= nil
		end
	end
	return false
end

function Cheer.Start()
	if started then
		return
	end
	started = true
	local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
	local effect: any = remotes and remotes:WaitForChild("Effect", 30)
	if not effect then
		return
	end
	effect.OnClientEvent:Connect(function(name: any, at: any)
		if name == "CashRain" and typeof(at) == "Vector3" then
			Cheer.Other(at)
		end
	end)
end

return Cheer
