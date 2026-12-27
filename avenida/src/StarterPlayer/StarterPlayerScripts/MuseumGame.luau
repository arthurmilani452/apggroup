--[[
	MuseumGame (ModuleScript em StarterPlayer > StarterPlayerScripts): o desafio dos símbolos do Museu do Sol na tela deste jogador.
	O servidor (Game/Museum) sorteia, conta o tempo e decide; aqui só se mostra o que ele manda e se devolve o que foi apertado:
	  Event "MuseumStep" { step, total, key, left, seconds }  abre a tela (ou troca o símbolo)
	  Event "MuseumEnd"  { reason }                           fecha: "won" na hora; "wrong", "late" e "away" depois de tremer
	  HeistKey (step, key)                                    a resposta; uma por símbolo, e nunca antes de Config.MuseumUI.Accept s
	Teclas 1 a 4, os botões da tela ou, no controle, X Y B A. Enquanto a tela está aberta a barra das armas some (as teclas 1 a 4 são dela;
	atributo HandsBusy do jogador) e os botões de E do mapa também; os dois voltam em qualquer fim, inclusive se o servidor sumir.
	Quem acabou de levar a máscara não a vê no pedestal até o museu reabrir para ele (só na tela dele; os outros veem).
	  • MuseumGame.Start()
]]

local ContextActionService = game:GetService("ContextActionService")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Players = game:GetService("Players")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local FX = require(script.Parent:WaitForChild("FX"))
local MuseumScreen = require(script.Parent:WaitForChild("MuseumScreen"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MuseumGame = {}

local ID = "MuseuSol"
local M = Config.MuseumUI
local ACTION = "AvenidaMuseumKeys"
local KEYS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3, [Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.KeypadOne] = 1, [Enum.KeyCode.KeypadTwo] = 2, [Enum.KeyCode.KeypadThree] = 3, [Enum.KeyCode.KeypadFour] = 4,
	[Enum.KeyCode.ButtonX] = 1, [Enum.KeyCode.ButtonY] = 2, [Enum.KeyCode.ButtonB] = 3, [Enum.KeyCode.ButtonA] = 4,
}

type Open = {
	screen: any,
	gui: ScreenGui,
	step: number,
	stop: number, -- os.clock() em que o tempo acaba
	seconds: number,
	shownAt: number, -- quando o símbolo da vez apareceu
	sentAt: number?, -- a resposta dele já foi
	ended: boolean,
	prompts: boolean, -- como os prompts estavam antes
	conns: { RBXScriptConnection },
}

local current: Open? = nil
local remote: RemoteEvent? = nil

---------------------------------------------------------------------
-- Abrir e fechar
---------------------------------------------------------------------

-- devolve a barra das armas, os prompts e as teclas: roda uma vez só, em qualquer fim
local function release(o: Open)
	if o.ended then
		return
	end
	o.ended = true
	for _, conn in o.conns do
		conn:Disconnect()
	end
	ContextActionService:UnbindAction(ACTION)
	ProximityPromptService.Enabled = o.prompts
	Players.LocalPlayer:SetAttribute("HandsBusy", nil)
end

local function close(o: Open, after: number)
	release(o)
	if current == o then
		current = nil
	end
	task.delay(after, function()
		o.gui:Destroy()
	end)
end

local function inputKind(): string
	local last = UserInputService:GetLastInputType()
	if string.sub(last.Name, 1, 7) == "Gamepad" then
		return "gamepad"
	end
	return if last == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then "touch" else "keyboard"
end

local function answer(key: number)
	local o = current
	if not o or o.ended or not remote then
		return
	end
	local now = os.clock()
	if now - o.shownAt < M.Accept then
		return
	end
	if o.sentAt and now - o.sentAt < M.Resend then
		return -- esta resposta já foi; o servidor ainda não falou
	end
	o.sentAt = now
	o.screen.Press(key)
	remote:FireServer(o.step, key)
end

local function open(): Open
	local gui = UI.create("ScreenGui", {
		Name = "AvenidaMuseum",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = M.DisplayOrder,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = Players.LocalPlayer:WaitForChild("PlayerGui"),
	})
	local o: Open = {
		screen = MuseumScreen.Build(gui, answer), gui = gui, step = 0, stop = os.clock(), seconds = 1, shownAt = 0, sentAt = nil, ended = false,
		prompts = ProximityPromptService.Enabled, conns = {},
	}
	current = o
	Players.LocalPlayer:SetAttribute("HandsBusy", true)
	ProximityPromptService.Enabled = false
	local codes = {}
	for code in KEYS do
		table.insert(codes, code)
	end
	ContextActionService:BindActionAtPriority(ACTION, function(_, state, input)
		local key = KEYS[input.KeyCode]
		if key and state == Enum.UserInputState.Begin then
			answer(key)
		end
		return Enum.ContextActionResult.Sink -- o A não pula e o 1 não puxa a arma enquanto a tela está aberta
	end, false, Enum.ContextActionPriority.High.Value + 10, table.unpack(codes))
	o.screen.SetKeys(inputKind())
	table.insert(o.conns, UserInputService.LastInputTypeChanged:Connect(function()
		o.screen.SetKeys(inputKind())
	end))
	table.insert(o.conns, RunService.Heartbeat:Connect(function()
		local left = o.stop - os.clock()
		o.screen.SetTime(left, o.seconds)
		if left < -M.Grace then
			close(o, 0) -- o servidor não avisou o fim: ninguém fica preso na tela
		end
	end))
	return o
end

---------------------------------------------------------------------
-- O que o servidor manda
---------------------------------------------------------------------

local function onStep(data: any)
	local step, total, key = tonumber(data.step), tonumber(data.total), tonumber(data.key)
	local left, seconds = tonumber(data.left), tonumber(data.seconds)
	if not (step and total and key and left and seconds) or not MuseumScreen.SymbolColors[key] then
		return
	end
	local o = current
	if o and step <= o.step then
		close(o, 0) -- começou outro golpe sem o fim do anterior ter chegado
		o = nil
	end
	local now: Open = o or open()
	if step > 1 then
		FX.Sound("Grab_Comum")
	end
	now.step, now.seconds, now.stop = step, seconds, os.clock() + left
	now.shownAt, now.sentAt = os.clock(), nil
	now.screen.SetStep(step, total, key)
	now.screen.SetTime(left, seconds)
end

local function onEnd(reason: any)
	local o = current
	if not o then
		return
	end
	if reason == "won" then
		o.screen.Win()
		close(o, 0.15)
	elseif reason == "wrong" or reason == "late" or reason == "away" then
		o.screen.Fail()
		close(o, M.Close)
	else
		close(o, 0)
	end
end

---------------------------------------------------------------------
-- A máscara no pedestal, só nesta tela
---------------------------------------------------------------------

local relicToken = 0
local relicHidden = false
local relicUntil = 0

local function paintRelic(anchor: Instance)
	local museum = anchor.Parent
	if museum and museum:GetAttribute("Folded") == true then
		return -- o Museu inteiro está apagado de longe (ModelCull): pinta quando ele voltar
	end
	for _, d in anchor:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = if relicHidden then 1 else 0
		end
	end
end

-- some até `untilTime` (segundos Unix do servidor, como o Cooldowns do State)
local function hideRelic(anchor: Instance, untilTime: number?)
	if (untilTime or 0) == relicUntil then
		return -- o State chega toda hora com a mesma espera
	end
	relicUntil = untilTime or 0
	local left = relicUntil - Workspace:GetServerTimeNow()
	relicToken += 1
	local token = relicToken
	local hidden = left > 0
	if hidden ~= relicHidden then
		relicHidden = hidden
		paintRelic(anchor)
	end
	if hidden then
		task.delay(left + 0.5, function()
			if relicToken == token then
				relicHidden = false
				paintRelic(anchor)
			end
		end)
	end
end

function MuseumGame.Start()
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "MuseumStep" and type(data) == "table" then
			onStep(data)
		elseif kind == "MuseumEnd" and type(data) == "table" then
			onEnd(data.reason)
		end
	end)
	remote = remotes:WaitForChild("HeistKey") :: RemoteEvent

	local heists = Workspace:WaitForChild("BigHeists", 30)
	local museum = heists and heists:WaitForChild(ID, 30)
	local anchor = museum and museum:WaitForChild("Relic", 30)
	if not anchor then
		return
	end
	local wins = Config.BigHeists[ID]
	-- o modelo 3D entra na âncora depois (Swaps), e o ModelCull o tira e devolve: a peça que chega já entra como está agora
	anchor.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = if relicHidden then 1 else 0
		end
	end)
	museum:GetAttributeChangedSignal("Folded"):Connect(function()
		paintRelic(anchor)
	end)
	remotes:WaitForChild("State").OnClientEvent:Connect(function(snapshot: any)
		local list = type(snapshot) == "table" and snapshot.Cooldowns
		local untilTime = if type(list) == "table" then tonumber(list[ID]) else nil
		-- a espera curta de quem falhou (Retry) não some com a máscara: ele não a levou
		if untilTime and untilTime - Workspace:GetServerTimeNow() <= wins.Retry + 1 and not relicHidden then
			untilTime = nil
		end
		hideRelic(anchor, untilTime)
	end)
end

return MuseumGame
