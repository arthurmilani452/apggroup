--[[
	RankingBoards (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os dois painéis do ranking na praça (Workspace.Map.Ranking: Board_Now e Board_Week). O mapa já traz a tela (peça Screen) com o
	título e 10 linhas vazias; aqui a tela de cada jogador só escreve o que o servidor publicou nos atributos Now e Week de
	ReplicatedStorage.Ranking: a posição, o nome público e o dinheiro. A linha do próprio jogador fica acesa.
	O da semana tem duas páginas, que se alternam a cada Config.Gang.Flip s como uma placa de aeroporto antiga (o título e as fileiras viram um a
	um): LADRÕES DA SEMANA e QUADRILHAS DA SEMANA (atributos Gangs e Crown, do Game/Gangs: a posição, o emblema, o nome e os pontos). Com "menos
	movimento", com gráficos baixos ou de longe a página só troca. Sem as quadrilhas ele fica como era.
	  • RankingBoards.Start()
	  • RankingBoards.Draw(screen, json, me)  -- escreve uma lista (o texto do atributo; nil = ainda carregando) na peça Screen
	  • RankingBoards.Pages(screen, data, me) -- o da semana, com as duas páginas; devolve turn(), que vira a página
]]

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local GangRules = require(Shared:WaitForChild("GangRules"))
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

type Item = { Name: string, Value: string, Mine: boolean, Look: any?, Crown: boolean? }

local GangBadge: any = nil -- o desenho do emblema (carregado no Start: sem ele, só a página dos ladrões)
local NAME = { X = 0.14, W = 0.56 } -- o nome numa linha, como o mapa traz; com o emblema na frente ele anda para o lado
local BADGE = 0.095

local function thieves(json: any, me: number?): { Item }?
	local rows = decode(json)
	if not rows then
		return nil
	end
	local list = {}
	for _, row in rows do
		table.insert(list, { Name = if type(row.Name) == "string" and row.Name ~= "" then row.Name else "...", Value = Rules.Short(tonumber(row.Value) or 0), Mine = row.Id == me })
	end
	return list
end

local function gangs(json: any, crown: any, mine: any): { Item }?
	local rows = decode(json)
	if not rows then
		return nil
	end
	local list = {}
	for _, row in rows do
		local look = GangRules.Decode(row.Look)
		table.insert(list, {
			Name = if look then GangBadge.Name(look) else "...", Value = Locale.T("GANG_BOARD_VALUE", { n = tonumber(row.Value) or 0 }), Mine = mine ~= nil and row.Id == mine, Look = look, Crown = crown ~= nil and row.Id == crown,
		})
	end
	return list
end

-- escreve uma linha; sem item ela some
local function write(line: Frame, place: number, item: Item?)
	line.Visible = item ~= nil
	local old = line:FindFirstChild("GangBadge")
	local key = if item and item.Look then GangRules.Encode(item.Look) .. tostring(item.Crown) else nil
	if old and old:GetAttribute("Look") ~= key then
		old:Destroy()
		old = nil
	end
	if not item then
		return
	end
	setText(line, "Place", tostring(place))
	setText(line, "PlayerName", item.Name)
	setText(line, "Value", item.Value)
	local name = line:FindFirstChild("PlayerName") :: TextLabel?
	if name then
		local shift = if key then BADGE else 0
		name.Position, name.Size = UDim2.fromScale(NAME.X + shift, name.Position.Y.Scale), UDim2.fromScale(NAME.W - shift, name.Size.Y.Scale)
	end
	if key and not old then
		GangBadge.Draw(line, item.Look, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(NAME.X + BADGE / 2 - 0.008, 0.5), Size = UDim2.fromScale(0.96, 0.96), SizeConstraint = Enum.SizeConstraint.RelativeYY, ZIndex = 2 }, item.Crown):SetAttribute("Look", key)
	end
	line.BackgroundColor3 = if item.Mine then MINE else ROW
end

local function say(gui: Instance, list: { Item }?, empty: string)
	local status = gui:FindFirstChild("Status")
	if status and status:IsA("TextLabel") then
		local key = if list then empty else "RANKING_LOADING"
		status:SetAttribute("TextKey", key) -- o WorldSigns pode traduzir as placas depois daqui
		status.Text = Locale.T(key)
		status.Visible = list == nil or #list == 0
	end
end

local function fill(gui: Instance, list: { Item }?, empty: string)
	for i = 1, Config.Ranking.Top do
		local line = gui:FindFirstChild("Row" .. i)
		if line and line:IsA("Frame") then
			write(line, i, list and list[i])
		end
	end
	say(gui, list, empty)
end

function RankingBoards.Draw(screen: Instance, json: any, me: number?)
	local gui = screen:FindFirstChildOfClass("SurfaceGui")
	if gui then
		fill(gui, thieves(json, me), "RANKING_EMPTY")
	end
end

---------------------------------------------------------------------
-- O painel da semana: duas páginas
---------------------------------------------------------------------
local FALL = TweenInfo.new(0.13, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
local RISE = TweenInfo.new(0.17, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
local STEP = 0.075 -- s entre uma fileira e a de baixo
local NEAR = 140 -- studs: de mais longe que isto ninguém vê as fileiras virando

function RankingBoards.Pages(screen: BasePart, data: Instance, me: number?): (() -> ())?
	local gui = screen:FindFirstChildOfClass("SurfaceGui")
	if not gui then
		return nil
	end
	local player = Players.LocalPlayer
	local second, turning = false, false -- a página das quadrilhas está na frente? as fileiras estão virando?
	local function list(): ({ Item }?, string, string)
		if second then
			return gangs(data:GetAttribute("Gangs"), data:GetAttribute("Crown"), player and player:GetAttribute("Gang")), "GANG_BOARD_EMPTY", "RANKING_TITLE_GANGS"
		end
		return thieves(data:GetAttribute("Week"), me), "RANKING_EMPTY", if data:GetAttribute("Gangs") ~= nil then "RANKING_TITLE_THIEVES" else "RANKING_TITLE_WEEK"
	end
	local function title(key: string)
		local label = gui:FindFirstChild("Title")
		if label then
			label:SetAttribute("TextKey", key)
			setText(gui, "Title", Locale.T(key))
		end
	end
	local function draw()
		if not turning then
			local items, empty, name = list()
			title(name)
			fill(gui, items, empty)
		end
	end
	-- uma fileira cai no meio dela, troca o que está escrito e sobe
	local function flap(line: GuiObject, change: () -> ())
		local place, size = line.Position, line.Size
		local shut = { Position = place + UDim2.fromScale(0, size.Y.Scale / 2), Size = UDim2.new(size.X, UDim.new(0, 0)) }
		local fall = TweenService:Create(line, FALL, shut)
		fall:Play()
		fall.Completed:Wait()
		change()
		line.Position, line.Size = shut.Position, shut.Size
		TweenService:Create(line, RISE, { Position = place, Size = size }):Play()
	end
	local function turn()
		if turning or (not second and data:GetAttribute("Gangs") == nil) then
			return
		end
		second = not second
		local camera = workspace.CurrentCamera
		local calm = player == nil or player:GetAttribute("LessMotion") == true or player:GetAttribute("LowGfx") == true
		if calm or not camera or (camera.CFrame.Position - screen.Position).Magnitude > NEAR then
			draw()
			return
		end
		turning = true
		local items, _, name = list()
		local status = gui:FindFirstChild("Status")
		if status and status:IsA("GuiObject") then
			status.Visible = false -- no fim da virada ele volta, se a página nova estiver vazia
		end
		for i = 0, Config.Ranking.Top do
			local line = gui:FindFirstChild(if i == 0 then "Title" else "Row" .. i)
			local item = items and items[i]
			if line and line:IsA("GuiObject") and (i == 0 or item or line.Visible) then
				line.Visible = true
				task.spawn(flap, line, function()
					if i == 0 then
						title(name)
					else
						write(line :: Frame, i, item)
					end
				end)
				task.wait(STEP)
			end
		end
		task.wait(FALL.Time + RISE.Time + 0.05)
		turning = false
		draw() -- o que chegou no meio da virada
	end
	for _, attribute in { "Week", "Gangs", "Crown" } do
		data:GetAttributeChangedSignal(attribute):Connect(draw)
	end
	if player then
		player:GetAttributeChangedSignal("Gang"):Connect(draw)
	end
	draw()
	return turn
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
	local maker = script.Parent:FindFirstChild("GangBadge")
	if maker then
		local ok, got = pcall(require, maker)
		if ok then
			GangBadge = got
		else
			warn("[RankingBoards] a página das quadrilhas não carregou:", got)
		end
	end
	for name, attribute in { Board_Now = "Now", Board_Week = "Week" } do
		local board = boards:WaitForChild(name, 10)
		local screen = board and board:WaitForChild("Screen", 10)
		if screen and attribute == "Week" and GangBadge then
			local turn = RankingBoards.Pages(screen, data, me)
			if turn then
				task.spawn(function()
					while screen.Parent do
						task.wait(Config.Gang.Flip)
						turn()
					end
				end)
			end
		elseif screen then
			local function draw()
				RankingBoards.Draw(screen, data:GetAttribute(attribute), me)
			end
			data:GetAttributeChangedSignal(attribute):Connect(draw)
			draw()
		end
	end
end

return RankingBoards
