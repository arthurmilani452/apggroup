--[[
	CardTurn (ModuleScript em StarterPlayer > StarterPlayerScripts): a vez dos cartões que se abrem sozinhos (o presente do Natal, o cofre
	da noite, o cartão dos carimbos). Nunca dois de uma vez, e nunca por cima do título, da cena de abertura, do tutorial, de um roubo, de
	uma fuga ou de outro painel.
	  CardTurn.Wait(ordem, folga?, vivo?)  espera a vez e devolve true: quem chamou abre o PanelKit.Shell dele ali mesmo, sem esperar nada no
	                    meio. Com dois na fila, abre o de menor ordem (0 = o que a pessoa pediu, 1 = a noite, 2 = os carimbos). folga = por
	                    quantos segundos a tela tem de estar livre antes; vivo() = false desiste, e a função devolve false
	  CardTurn.Free()   nada na frente agora (os motivos de esperar são os do NatalScreenRules.Blocks, mais um painel aberto)
	O dinheiro e os prêmios são do servidor: aqui só se decide a hora de mostrar.
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config")) :: any
local Rules = require(Shared:WaitForChild("NatalScreenRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))

local CardTurn = {}

local WAIT = 0.25 -- s entre as espiadas de quem espera a vez
local HOLD = 20 -- s: nenhum prompt segura mais que isto (o que some da mão sem avisar não prende o cartão)

local player = Players.LocalPlayer
local heldAt: number? = nil -- quando o jogador começou a segurar o botão de um prompt (o assalto a um caixa, por exemplo)
local line: { { Order: number } } = {} -- quem espera, na ordem de abrir

ProximityPromptService.PromptButtonHoldBegan:Connect(function(_, who)
	heldAt = if who == player then os.clock() else heldAt
end)
local function release(_: ProximityPrompt, who: Player)
	heldAt = if who == player then nil else heldAt
end
ProximityPromptService.PromptButtonHoldEnded:Connect(release)
ProximityPromptService.PromptTriggered:Connect(release)

local function screens(): Instance
	return player:WaitForChild("PlayerGui")
end

local function busy(): { [string]: boolean }
	local gui = screens()
	local character = player.Character
	local function flag(name: string): any
		return character and character:GetAttribute(name)
	end
	local step = tonumber(player:GetAttribute("Tutorial"))
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return {
		Title = gui:FindFirstChild("AvenidaTitle") ~= nil,
		Cinema = gui:FindFirstChild("AvenidaCinema") ~= nil,
		Comic = gui:FindFirstChild("AvenidaComic") ~= nil,
		Museum = gui:FindFirstChild("AvenidaMuseum") ~= nil,
		Tutorial = step ~= nil and step <= Config.Tutorial.Steps,
		Chased = player:GetAttribute("Chased") == true,
		Knocked = flag("Knocked") == true,
		Alarm = Alarm.IsActive(),
		Carrying = (tonumber(flag("Carrying")) or 0) > 0,
		Hidden = flag("Hidden") == true,
		Holding = heldAt ~= nil and os.clock() - heldAt < HOLD,
		Dead = character == nil or (humanoid ~= nil and humanoid.Health <= 0),
	}
end

-- um painel do PanelKit na tela (o fundo escuro dele é o único botão solto ali)
local function panelOpen(): boolean
	local gui = screens():FindFirstChild("AvenidaPanels")
	return gui ~= nil and gui:FindFirstChildWhichIsA("TextButton") ~= nil
end

function CardTurn.Free(): boolean
	return Rules.Free(busy()) and not panelOpen()
end

function CardTurn.Wait(order: number, breath: number?, alive: (() -> boolean)?): boolean
	local mine = { Order = order }
	local place = 1
	while line[place] and line[place].Order <= order do
		place += 1
	end
	table.insert(line, place, mine)
	-- um erro no meio nunca deixa a fila presa
	local ok, turn = pcall(function(): boolean
		local pause = breath or 0
		local calm = os.clock() + pause
		while not alive or alive() do
			if not CardTurn.Free() then
				calm = os.clock() + pause
			elseif line[1] == mine and os.clock() >= calm then
				return true
			end
			task.wait(WAIT)
		end
		return false
	end)
	table.remove(line, table.find(line, mine))
	if not ok then
		warn("[CardTurn]", turn)
	end
	return ok and turn
end

return CardTurn
