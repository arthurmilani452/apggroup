--[[
	ScreenTurn (ModuleScript em StarterPlayer > StarterPlayerScripts): a vez das telas que aparecem sozinhas (o presente do Natal, o cartão de 7
	carimbos, o aviso de missão). Nenhuma entra por cima do título, do tutorial, de um roubo, de uma fuga, de um painel aberto, de uma cena ou de outra
	delas.
	  ScreenTurn.Start()        - passa a olhar quem está segurando o botão de um prompt. Pode chamar de novo: só a primeira vez vale
	  ScreenTurn.Busy()         - o que a pessoa está fazendo: { [motivo] = true ou false }, com os nomes do NatalScreenRules.Blocks
	  ScreenTurn.PanelOpen()    - tem um painel do PanelKit na tela?
	  ScreenTurn.Free(coluna?, tela?) - pode aparecer agora? Com a coluna dos avisos, também não enquanto houver um cartão grande nela, ou a caminho
	                              dela (o atributo Coming da coluna: o DeliveryCard liga assim que a entrega chega). tela = o nome da cena de quem
	                              pergunta: a dela não conta
	  ScreenTurn.Prize()        - tem uma festa ou um prêmio na tela? Um cartão grande na coluna (ou a caminho), uma cena ou uma das PRIZES. A oferta em
	                              Robux espera (StoreOffer)
	  ScreenTurn.Left(tela)     - um cartãozinho do canto saiu (a mala e o bilhete do amanhã, a nota rápida, a oferta da loja); tela = o nome da dele
	  ScreenTurn.Rested(tela?)  - já faz Config.Tomorrow.Note.Apart segundos que o último deles saiu? Com o nome da tela: sem contar os dela
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config")) :: any
local Rules = require(Shared:WaitForChild("NatalScreenRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))

local ScreenTurn = {}

local HOLD = 20 -- s: nenhum prompt e nenhuma cena seguram mais que isto (o que some sem avisar não prende a tela)
local CARDS = { "Delivery", "NatalCall", "MissionCall", "GangCall", "AlbumCall", "RideCall", "StoreGift" } -- os cartões grandes da coluna dos avisos
-- as festas e os prêmios que não moram na coluna nem são cena (a tela e, se ela fica depois, a peça que conta): a figurinha colando, o prêmio do robô, a
-- mala abrindo, o cartaz da festa do servidor, e a corrida, com o tempo de quem corre e a placa do dinheiro na chegada
local PRIZES = { { "AvenidaAlbum" }, { "AvenidaRoboCard" }, { "AvenidaMala" }, { "AvenidaParty", "PartyTitle" }, { "AvenidaRace", "Watch" } }

local player = Players.LocalPlayer
local started = false
local heldAt: number? = nil -- quando o jogador começou a segurar o botão de um prompt
local left: { [string]: number } = {} -- quando saiu o último cartãozinho do canto, de cada tela

function ScreenTurn.Start()
	if started then
		return
	end
	started = true
	ProximityPromptService.PromptButtonHoldBegan:Connect(function(_, who)
		heldAt = if who == player then os.clock() else heldAt
	end)
	local function release(_: ProximityPrompt, who: Player)
		heldAt = if who == player then nil else heldAt
	end
	ProximityPromptService.PromptButtonHoldEnded:Connect(release)
	ProximityPromptService.PromptTriggered:Connect(release)
end

function ScreenTurn.Busy(): { [string]: boolean }
	local gui = player:WaitForChild("PlayerGui")
	local character = player.Character
	local function flag(name: string): any
		return character and character:GetAttribute(name)
	end
	local step = tonumber(player:GetAttribute("Tutorial"))
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local bank = gui:FindFirstChild("AvenidaCofrao") -- furando ou com o cofre do Banco aberto: é um golpe, como o do Museu
	return {
		Title = gui:FindFirstChild("AvenidaTitle") ~= nil,
		Cinema = gui:FindFirstChild("AvenidaCinema") ~= nil,
		Comic = gui:FindFirstChild("AvenidaComic") ~= nil,
		Museum = gui:FindFirstChild("AvenidaMuseum") ~= nil or (bank ~= nil and bank:GetAttribute("Playing") == true),
		Tutorial = step ~= nil and step <= Config.Tutorial.Steps,
		Chased = player:GetAttribute("Chased") == true,
		Knocked = flag("Knocked") == true,
		Alarm = Alarm.IsActive(),
		Carrying = (tonumber(flag("Carrying")) or 0) > 0,
		Hidden = flag("Hidden") == true,
		Holding = heldAt ~= nil and os.clock() - heldAt < HOLD,
		Racing = player:GetAttribute("Racing") == true,
		Dead = character == nil or (humanoid ~= nil and humanoid.Health <= 0),
	}
end

-- (o fundo escuro de um painel é o único botão solto ali)
function ScreenTurn.PanelOpen(): boolean
	local gui = player:WaitForChild("PlayerGui"):FindFirstChild("AvenidaPanels")
	return gui ~= nil and gui:FindFirstChildWhichIsA("TextButton") ~= nil
end

-- um cartão grande na coluna dos avisos, ou a caminho dela
local function carded(column: Instance): boolean
	if column:GetAttribute("Coming") == true then
		return true
	end
	for _, name in CARDS do
		if column:FindFirstChild(name) then
			return true
		end
	end
	return false
end

-- uma cena por cima de tudo: as telas "Scene..." (o baú do bando, a fuga da cadeia, a foto da delegacia), sem contar a de quem pergunta
local function playing(mine: string?): boolean
	for _, screen in player:WaitForChild("PlayerGui"):GetChildren() do
		if screen.Name ~= mine and string.sub(screen.Name, 1, 5) == "Scene" and screen:IsA("ScreenGui") and screen.Enabled then
			local at = screen:GetAttribute("SeenAt") or os.clock()
			screen:SetAttribute("SeenAt", at)
			if os.clock() - at < HOLD then
				return true
			end
		end
	end
	return false
end

function ScreenTurn.Free(column: Instance?, mine: string?): boolean
	return not (column and carded(column)) and not playing(mine) and Rules.Free(ScreenTurn.Busy()) and not ScreenTurn.PanelOpen()
end

function ScreenTurn.Prize(): boolean
	local gui = player:WaitForChild("PlayerGui")
	local toasts = gui:FindFirstChild("AvenidaToasts")
	local column = toasts and toasts:FindFirstChild("Toasts")
	if column and carded(column) or playing() then
		return true
	end
	for _, row in PRIZES do
		local one = gui:FindFirstChild(row[1])
		if one and row[2] then
			one = one:FindFirstChild(row[2])
		end
		if one and not (one:IsA("GuiObject") and not one.Visible) then
			return true
		end
	end
	return false
end

function ScreenTurn.Left(screen: string)
	left[screen] = os.clock()
end

function ScreenTurn.Rested(screen: string?): boolean
	return Rules.Rested(left, os.clock(), Config.Tomorrow.Note.Apart, screen)
end

return ScreenTurn
