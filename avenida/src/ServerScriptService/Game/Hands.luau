--[[
	Hands: quem está com o dedo em qual botão, para a tela dos OUTROS desenhar o gesto dessa pessoa (StarterPlayerScripts/RobHands). Só desenho: quem confere e
	paga cada roubo continua sendo o sistema de cada lugar (Shops, Loot, Invasion, Museum, Cofrao...), e nenhum deles pergunta nada daqui.
	Vale para todo ProximityPrompt que se segura (HoldDuration > 0), os de agora e os que vierem: o aviso é o do ProximityPromptService, não o de cada botão.
	O servidor escreve, em cada jogador que já segurou algum: o ObjectValue "Hands", Value = o ProximityPrompt (nil = nenhum) e o atributo At = a hora
	(workspace:GetServerTimeNow()) em que o dedo desceu. Sai ao soltar, no estouro, quando o boneco vai embora ou, se o soltar se perder, HoldDuration +
	Config.RobHands.Margin s depois. O atributo Fired recebe o mesmo At quando ele segurou até o fim (sem ele, ninguém comemora na tela dos outros).
	A pessoa não vê o próprio: na tela dela o gesto começa na hora, sem esperar por isto.
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Registry = require(script.Parent.Registry)

local Hands = {}

local R = Config.RobHands
local tokens: { [Player]: number } = {} -- muda a cada segurar: a guarda velha não solta o novo
local last: { [Player]: ProximityPrompt } = {} -- o botão em que o dedo dele desceu por último
local nextToken = 0

local function clear(player: Player, prompt: ProximityPrompt?)
	local slot = player:FindFirstChild("Hands")
	if slot and slot:IsA("ObjectValue") and slot.Value ~= nil and (prompt == nil or slot.Value == prompt) then
		slot.Value = nil
	end
end

local function pointOf(prompt: ProximityPrompt): Vector3?
	local host = prompt.Parent
	if host and host:IsA("Attachment") then
		return host.WorldPosition
	elseif host and host:IsA("BasePart") then
		return host.Position
	end
	return if host and host:IsA("PVInstance") then host:GetPivot().Position else nil
end

local function onBegan(prompt: ProximityPrompt, player: Player)
	if prompt.HoldDuration <= 0 or not player.Parent then
		return
	elseif Registry.RateLimit and not Registry.RateLimit.Allow(player, "Hands", R.RateLimit) then
		return
	end
	-- o aviso pode vir de um cliente modificado: um botão do outro lado do mapa não vira gesto
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local at = pointOf(prompt)
	if not (root and root:IsA("BasePart") and at) or (root.Position - at).Magnitude > prompt.MaxActivationDistance + R.Slack then
		return
	end
	local slot = player:FindFirstChild("Hands")
	if not (slot and slot:IsA("ObjectValue")) then
		slot = Instance.new("ObjectValue")
		slot.Name = "Hands"
		slot.Parent = player
	end
	nextToken += 1
	local token = nextToken
	tokens[player], last[player] = token, prompt
	slot:SetAttribute("At", Workspace:GetServerTimeNow())
	slot.Value = prompt
	task.delay(prompt.HoldDuration + R.Margin, function()
		if tokens[player] == token then
			clear(player, prompt)
		end
	end)
end

local function onOver(prompt: ProximityPrompt, player: Player)
	clear(player, prompt)
end

-- segurou até o fim (este aviso pode chegar antes ou depois do soltar)
local function onFired(prompt: ProximityPrompt, player: Player)
	local slot = player:FindFirstChild("Hands")
	if slot and last[player] == prompt then
		slot:SetAttribute("Fired", slot:GetAttribute("At"))
	end
	clear(player, prompt)
end

local function watch(player: Player)
	player.CharacterRemoving:Connect(function()
		clear(player)
	end)
end

function Hands.OnPlayerRemoving(player: Player)
	tokens[player], last[player] = nil, nil
end

function Hands.Init()
	ProximityPromptService.PromptButtonHoldBegan:Connect(onBegan)
	ProximityPromptService.PromptButtonHoldEnded:Connect(onOver)
	ProximityPromptService.PromptTriggered:Connect(onFired)
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
end

return Hands
