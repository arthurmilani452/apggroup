--[[
	Malas (ModuleScript em StarterPlayer > StarterPlayerScripts): as malas trancadas na tela (Config.Malas). Liga as partes (a bancada do Zé Gazua, a mala
	na mão, o painel e a cena de abrir) e dá os avisos. Quem sorteia, guarda, abre e paga é o servidor (Game/Malas): aqui só se mostra.
	  Malas.Start(news)               news(sim): tem mala destrancada em casa (o "!" do botão Base)
	  Malas.SetSnapshot(snapshot)     cada State (Malas.Worth: quanto cada mala pagaria agora)
	  Malas.Delivered(data)           o Event "Delivered": a mala chegou em casa, ou não coube na bancada
	  Malas.Tag() -> string?          o tempo da que abre primeiro, na foto "Minha base" do mural do celular (nil = sem mala)
	  Malas.NightNote() -> ((parent, y, altura) -> ())?   quem desenha a linha das destrancadas no cartão do cofre da noite (nil = nenhuma)
	  Malas.Mine() / Malas.Ready()    as malas da pessoa (MalaRules.State) / a lista das que já dá para abrir (o Tomorrow usa)
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local NightRules = require(Shared:WaitForChild("NightRules"))
local MalaBench = require(script.Parent:WaitForChild("MalaBench"))
local MalaHand = require(script.Parent:WaitForChild("MalaHand"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local MalaPanel = require(script.Parent:WaitForChild("MalaPanel"))
local MalaScene = require(script.Parent:WaitForChild("MalaScene"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Malas = {}

Malas.Gate = nil :: any -- a vez do aviso quando a pessoa volta num dia novo (Tomorrow)

local M = Config.Malas
local LEAVE = M.Prompt + 5 -- a esta distância da bancada o painel se fecha
local LATE = 1 -- a tela só chama de destrancada um segundo depois: o relógio dela pode estar um tico adiantado
local player = Players.LocalPlayer
local latest: any = nil
local told: { [string]: boolean } = {} -- as destrancadas de que a pessoa já sabe
local started = false

-- as malas do terreno de quem está jogando
local function mine(): MalaRules.State
	local plots = Workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			return MalaRules.Decode(plot:GetAttribute("Malas"))
		end
	end
	return MalaRules.Decode(nil)
end

local function open(): { MalaRules.Mala }
	local now, list = Workspace:GetServerTimeNow(), {}
	for _, one in mine().List do
		if one.Slot > 0 and one.Ready + LATE <= now then -- (a que está na cabeça do Zé só abre depois de descer para a bancada)
			table.insert(list, one)
		end
	end
	return list
end

Malas.Mine, Malas.Ready = mine, open

local function key(one: MalaRules.Mala): string
	return one.Slot .. one.Kind .. one.Ready
end

local function words(list: { MalaRules.Mala }): string
	return if #list == 1 then Locale.T("MALA_READY", { name = Locale.T("MALA_NAME_" .. list[1].Kind) }) else Locale.T("MALA_READY_MANY", { n = #list })
end

function Malas.SetSnapshot(snapshot: any)
	latest = snapshot
	MalaPanel.Update(snapshot)
end

function Malas.Delivered(data: any)
	local got = data.mala
	if type(got) ~= "table" or not M.Kinds[got.Kind] then
		return
	elseif got.Full then
		PanelKit.Toast("MALA_FULL", "bad")
	else
		MalaHand.Home(got.Kind)
		PanelKit.Toast("MALA_AT_HOME", "good", { time = MalaRules.Clock(got.Time) })
	end
end

function Malas.Tag(): string?
	local first = MalaRules.Next(mine())
	if not first then
		return nil
	end
	local left = first.Ready + LATE - Workspace:GetServerTimeNow()
	return if left <= 0 then Locale.T("MALA_TAG_DONE") else Locale.T("MALA_TAG", { time = MalaRules.Clock(left) })
end

function Malas.NightNote(): ((Instance, number, number) -> ())?
	local list = open()
	if #list == 0 then
		return nil
	end
	for _, one in list do
		told[key(one)] = true
	end
	local best = list[1]
	for _, one in list do
		best = if MalaRules.Rank[one.Kind] > MalaRules.Rank[best.Kind] then one else best
	end
	return function(parent: Instance, y: number, tall: number)
		local plate = PanelKit.Plate(parent, "MalaNote", MalaPanel.Tint[best.Kind], { Position = UDim2.fromOffset(0, y), Size = UDim2.new(1, 0, 0, tall), Radius = 16, ZIndex = 4 })
		MalaModel.Picture(plate, "Mala" .. best.Kind, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, tall * 0.8, 0.5, -2), Size = UDim2.fromOffset(tall * 1.3, tall * 1.3), Rotation = -6, ZIndex = 6 })
		UI.label({
			Name = "MalaText", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, tall * 1.55, 0.5, 0), Size = UDim2.new(1, -tall * 1.55 - 16, 0, tall * 0.58), Text = words(list), Font = UI.TitleFont, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6, Parent = plate,
		})
	end
end

-- o painel se fecha sozinho quando a pessoa sai de perto da bancada
local function show(point: BasePart)
	if MalaScene.Busy() then
		return
	end
	MalaPanel.Open(latest, MalaScene.Open)
	task.spawn(function()
		while MalaPanel.Shown() do
			local root = PanelKit.RootPart()
			if not root or not point:IsDescendantOf(Workspace) or (root.Position - point.Position).Magnitude > LEAVE then
				MalaPanel.Close()
				return
			end
			task.wait(0.3)
		end
	end)
end

function Malas.Start(news: (boolean) -> ())
	if started or not Config.Home.On then
		return
	end
	started = true
	ScreenTurn.Start()
	MalaBench.Start()
	MalaHand.Start(function(kind: string)
		PanelKit.Toast("MALA_NAME_" .. kind, "good")
	end)
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		local point = prompt.Parent
		if who == player and prompt:GetAttribute("ObjectKey") == "MALA_BENCH" and point and point:IsA("BasePart") then
			show(point)
		end
	end)
	local lit = false
	while true do -- as que o Zé destranca, com a pessoa no jogo ou na volta dela
		local list = open()
		if lit ~= (#list > 0) then
			lit = #list > 0
			news(lit)
		end
		local fresh = {}
		for _, one in list do
			if not told[key(one)] then
				table.insert(fresh, one)
			end
		end
		local night = latest and latest.Night -- com o cartão do cofre da noite na fila, é ele que conta (NightNote)
		if #fresh > 0 and latest and not (type(night) == "table" and NightRules.Take(night) > 0) and not MalaScene.Busy() and ScreenTurn.Free() and (Malas.Gate == nil or Malas.Gate.May()) then
			for _, one in fresh do
				told[key(one)] = true
			end
			if Malas.Gate then
				Malas.Gate.Open(nil)
			end
			if player:GetAttribute("HomeIn") == nil then -- dentro de casa ela vê a mala pulando na bancada
				PanelKit.Toast(if #fresh == 1 then "MALA_READY_HOME" else "MALA_READY_HOME_MANY", "good", { name = Locale.T("MALA_NAME_" .. fresh[1].Kind), n = #fresh })
			end
		end
		task.wait(1)
	end
end

return Malas
