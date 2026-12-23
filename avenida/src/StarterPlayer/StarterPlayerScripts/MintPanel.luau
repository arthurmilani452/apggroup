--[[
	MintPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O álbum da máquina de dinheiro: as 15 (Config.PlotLook.Mint), a escolhida grande de um lado, com o nome e o botão USAR, e as figurinhas do
	outro. A que ainda não abriu aparece em sombra, com o que falta (o nível da máquina ou as entregas). Só muda a cara: a renda é a do nível.
	Quem confere é o servidor (Buy "MintLook", as regras no PurchaseRules).
	  MintPanel.Open(snapshot)
	  MintPanel.Update(snapshot)
	  MintPanel.Picture(parent, stage, props): ImageLabel   a foto de uma máquina (uma parte da imagem toy_maquinas, 4 por 4)
	  MintPanel.Offset(stage): Vector2                      onde ela está na imagem
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MintPanel = {}

local C = UI.Colors
local L = Config.UI.Mint
local STAGES = Config.PlotLook.Mint.Stages
local SHADE = Color3.fromHex("#2A2350") -- a sombra das que ainda não abriram, no fundo lilás delas
local SHUT, SHUT_STAGE = Color3.fromHex("#8E86C9"), Color3.fromHex("#7167B4")

type Tile = { Stage: number, Button: TextButton, Picture: ImageLabel, Need: TextLabel, Bag: ImageLabel, Tag: Frame }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

local function color(stage: number): Color3
	local rgb = STAGES[stage].Color
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function current(snap: any): number
	return MintLook.Stage(tonumber(snap.Farm) or 1, tonumber(snap.MintLook), tonumber(snap.Delivered))
end

local function open(snap: any, stage: number): boolean
	return MintLook.Unlocked(stage, tonumber(snap.Farm) or 1, tonumber(snap.Delivered))
end

function MintPanel.Offset(stage: number): Vector2
	return Vector2.new((stage - 1) % 4 * L.Cell, (stage - 1) // 4 * L.Cell)
end

function MintPanel.Picture(parent: Instance, stage: number, props: { [string]: any }): ImageLabel
	local label = Toy.Image(parent, "Picture", "toy_maquinas", props)
	label.ScaleType = Enum.ScaleType.Fit
	label.ImageRectSize = Vector2.new(L.Cell, L.Cell)
	label.ImageRectOffset = MintPanel.Offset(stage)
	return label
end

function MintPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function MintPanel.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local panel = PanelKit.Shell({
		Name = "MintPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("MINT_TITLE"), Theme = "caixa", HeaderColor = C.Purple,
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	local picked = current(snapshot)

	-- a escolhida, grande
	local stage = UI.create("Frame", { Name = "Stage", BackgroundColor3 = color(picked), ZIndex = 4, Parent = panel.Body }, { UI.corner(18), UI.border(C.Ink, 3) })
	Toy.Image(stage, "Glow", "kit_raios", { Size = UDim2.fromScale(1, 1), ImageTransparency = 0.7, ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local title = UI.label({ Name = "Title", Position = UDim2.fromOffset(10, 8), Size = UDim2.new(1, -20, 0, 34), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = stage })
	local big = MintPanel.Picture(stage, picked, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, -8), Size = UDim2.new(1, -16, 1, -L.ButtonH - 70), ZIndex = 6 })
	local need = UI.label({ Name = "Need", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.ButtonH - 14), Size = UDim2.new(1, -20, 0, 26), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 8, Parent = stage })
	local action: TextButton, actionText: TextLabel
	local paint: () -> ()
	action, actionText = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -8), Size = UDim2.new(1, -24, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 8, Parent = stage,
	}, "", function()
		local farm = tonumber(latest.Farm) or 1
		if picked == current(latest) then
			return
		elseif PanelKit.Buy(action, "MintLook", tostring(if picked == farm then 0 else picked), latest) and stage.Parent then
			latest.MintLook = if picked == farm then 0 else picked -- o State confirma logo depois
			UI.pulse(big, 0.06)
			paint()
		end
	end)

	-- as figurinhas
	local list = PanelKit.Scroller({ Name = "Tiles", ZIndex = 4, Parent = panel.Body })
	local tiles: { Tile } = {}
	for n in STAGES do
		local button = UI.button({ Name = "Look" .. n, BackgroundColor3 = color(n), Radius = 14, ZIndex = 5, Parent = list }, "", function()
			picked = n
			paint()
		end)
		local tile: any = { Stage = n, Button = button }
		tile.Picture = MintPanel.Picture(button, n, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.new(1, 2, 1, 2), ZIndex = 7 })
		tile.Need = UI.label({ Name = "Need", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -4), Size = UDim2.new(1, -8, 0, 24), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 9, Parent = button })
		-- as que abrem com entregas: o malote e quantas
		tile.Bag = Toy.Image(button, "Bag", "kit_i_malote", { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(0.5, 0, 1, -1), Size = UDim2.fromOffset(30, 30), ZIndex = 9 })
		if MintLook.Need(n) == "Delivered" then
			tile.Need.Position, tile.Need.AnchorPoint, tile.Need.Size = UDim2.new(0.5, 2, 1, -4), Vector2.new(0, 1), UDim2.new(0.5, -6, 0, 24)
			tile.Need.TextXAlignment = Enum.TextXAlignment.Left
		end
		tile.Tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 4, 0, -7), Size = UDim2.fromOffset(74, 26), BackgroundColor3 = C.Gain, Rotation = 4, ZIndex = 9, Parent = button }, { UI.corner(10), UI.border(C.Ink, 2.5) })
		UI.label({ Name = "Text", Position = UDim2.fromOffset(5, 2), Size = UDim2.new(1, -10, 1, -4), Text = Locale.T("MINT_USING"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 10, Parent = tile.Tag })
		table.insert(tiles, tile)
	end

	function paint()
		local snap = latest
		local using = current(snap)
		local mine = open(snap, picked)
		local kind, n = MintLook.Need(picked)
		title.Text = Locale.T("MINT_NAME_" .. picked)
		stage.BackgroundColor3 = if mine then color(picked) else SHUT_STAGE
		big.ImageRectOffset = MintPanel.Offset(picked)
		big.ImageColor3 = if mine then C.White else SHADE
		need.Text = UI.upper(if mine then Locale.T("MINT_NOTE") else Locale.T("MINT_OPEN_" .. kind, { n = n, have = tonumber(snap.Delivered) or 0 }))
		if picked == using then
			PanelKit.Style(action, actionText, "gray", Locale.T("MINT_USING"))
		else
			PanelKit.Style(action, actionText, if mine then "green" else "gray", if mine then Locale.T("MINT_USE") else Locale.T("MINT_SHUT"))
		end
		for _, tile in tiles do
			local have = open(snap, tile.Stage)
			local what, count = MintLook.Need(tile.Stage)
			tile.Button.BackgroundColor3 = if tile.Stage == picked then C.Action elseif have then color(tile.Stage) else SHUT
			tile.Picture.ImageColor3 = if have then C.White else SHADE
			tile.Need.Text = if have then "" else Locale.T("MINT_NEED_" .. what, { n = count })
			tile.Bag.Visible = not have and what == "Delivered"
			tile.Tag.Visible = tile.Stage == using
		end
	end

	local function place()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		local cols = if narrow then L.NarrowCols else L.Cols
		local x, y = 0, 0
		if narrow then
			stage.Position, stage.Size = UDim2.new(), UDim2.new(1, 0, 0, L.StageTall)
			y = L.StageTall + L.Gap
		else
			stage.Position, stage.Size = UDim2.new(), UDim2.new(0, L.StageW, 1, 0)
			x = L.StageW + L.Gap
		end
		-- a folga em volta é das etiquetas, que passam da borda
		list.Position, list.Size = UDim2.fromOffset(x - 4, y - 8), UDim2.fromOffset(wide - x + 14, high - y + 14)
		local w = (wide - x - (cols - 1) * L.Gap) // cols
		local lines = math.ceil(#tiles / cols)
		local h = math.max(L.TileMin, (high - y - (lines - 1) * L.Gap) // lines)
		for i, tile in tiles do
			tile.Button.Position = UDim2.fromOffset(4 + (i - 1) % cols * (w + L.Gap), 8 + (i - 1) // cols * (h + L.Gap))
			tile.Button.Size = UDim2.fromOffset(w, h)
		end
	end
	place()
	panel.Fitted.Event:Connect(place)
	repaint = paint
	paint()
end

return MintPanel
