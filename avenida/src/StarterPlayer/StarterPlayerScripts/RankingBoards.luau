--[[
	RankingBoards (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os dois painéis do ranking na praça (Workspace.Map.Ranking: Board_Now e Board_Week). O mapa já traz a tela (peça Screen) com o
	título e 10 linhas vazias; aqui a tela de cada jogador só escreve o que o servidor publicou nos atributos Now e Week de
	ReplicatedStorage.Ranking: a posição, o nome público e o dinheiro. A linha do próprio jogador fica acesa.
	  • RankingBoards.Start()
	  • RankingBoards.Draw(screen, json, me)  -- escreve uma lista (o texto do atributo; nil = ainda carregando) na peça Screen
]]

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("RankingRules"))

local RankingBoards = {}

local COLORS = Config.UI.Colors
local ROW, MINE = Color3.fromHex(COLORS.NoiteClara), Color3.fromHex(COLORS.Escolhido)

local function setText(parent: Instance, name: string, text: string)
	local label = parent:FindFirstChild(name)
	if label and label:IsA("TextLabel") and label.Text ~= text then
		label.Text = text
	end
end

local function decode(json: any): { any }?
	if type(json) ~= "string" then
		return nil
	end
	local ok, rows = pcall(HttpService.JSONDecode, HttpService, json)
	return if ok and type(rows) == "table" then rows else nil
end

function RankingBoards.Draw(screen: Instance, json: any, me: number?)
	local gui = screen:FindFirstChildOfClass("SurfaceGui")
	if not gui then
		return
	end
	local rows = decode(json)
	local count = 0
	for i = 1, Config.Ranking.Top do
		local line = gui:FindFirstChild("Row" .. i)
		if line and line:IsA("Frame") then
			local row = rows and rows[i]
			line.Visible = row ~= nil
			if row then
				count += 1
				setText(line, "Place", tostring(i))
				setText(line, "PlayerName", if type(row.Name) == "string" and row.Name ~= "" then row.Name else "...")
				setText(line, "Value", Rules.Short(tonumber(row.Value) or 0))
				line.BackgroundColor3 = if row.Id == me then MINE else ROW
			end
		end
	end
	local status = gui:FindFirstChild("Status")
	if status and status:IsA("TextLabel") then
		local key = if rows then "RANKING_EMPTY" else "RANKING_LOADING"
		status:SetAttribute("TextKey", key) -- o WorldSigns pode traduzir as placas depois daqui
		status.Text = Locale.T(key)
		status.Visible = count == 0
	end
end

function RankingBoards.Start()
	local map = workspace:WaitForChild("Map", 30)
	local boards = map and map:WaitForChild("Ranking", 30)
	local data = ReplicatedStorage:WaitForChild("Ranking", 60) -- a pasta que o servidor (Game/Ranking) cria
	if not (boards and data) then
		return
	end
	local player = Players.LocalPlayer -- nil só na conferência ao vivo
	local me = if player then player.UserId else nil
	for name, attribute in { Board_Now = "Now", Board_Week = "Week" } do
		local board = boards:WaitForChild(name, 10)
		local screen = board and board:WaitForChild("Screen", 10)
		if screen then
			local function draw()
				RankingBoards.Draw(screen, data:GetAttribute(attribute), me)
			end
			data:GetAttributeChangedSignal(attribute):Connect(draw)
			draw()
		end
	end
end

return RankingBoards
