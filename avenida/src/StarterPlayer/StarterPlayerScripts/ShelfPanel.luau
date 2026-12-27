--[[
	ShelfPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A coleção da estante de troféus: uma zona por vez (as abas em cima), uma prateleira para a loja grande e outra para as lojinhas, lado a lado (com o
	celular em pé, cada loja começa numa fileira dela), com o retrato de cada loja em pé na ponta. O que
	já foi entregue tem a etiqueta com o nome; o que falta aparece em sombra. Embaixo, o que se ganha quando a prateleira fecha. Só mostra: quem
	guarda e paga é o servidor (Game/Trophies); os troféus vêm no State (TrophyRules.Encode).
	  ShelfPanel.Open(snapshot, zona?)
	  ShelfPanel.Update(snapshot)
	  ShelfPanel.Picture(parent, troféu, props): ImageLabel   a figurinha de um troféu (uma parte da toy_trofeus, ou a dele)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ShelfPanel = {}

local C = UI.Colors
local L = Config.UI.Shelf
local PAPER, KRAFT, INK = Color3.fromHex("#FFF6DC"), Color3.fromHex("#D9A868"), Color3.fromHex("#2B2233")
local SHADOW = Color3.fromHex("#2A1B14") -- a sombra dos que faltam, no papelão do fundo
local GOLD = Color3.fromRGB(255, 214, 92)
local RAINBOW = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromHex("#FF9C9C")), ColorSequenceKeypoint.new(0.25, Color3.fromHex("#FFE58A")), ColorSequenceKeypoint.new(0.5, Color3.fromHex("#9DF5B0")),
	ColorSequenceKeypoint.new(0.75, Color3.fromHex("#9BC8FF")), ColorSequenceKeypoint.new(1, Color3.fromHex("#F0A6FF")),
})

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

function ShelfPanel.Picture(parent: Instance, trophy: TrophyRules.Trophy, props: { [string]: any }): ImageLabel
	local label = Toy.Image(parent, "Picture", trophy.Icon or "toy_trofeus", props)
	label.ScaleType = Enum.ScaleType.Fit
	if not trophy.Icon then
		label.ImageRectSize = Vector2.new(L.Cell, L.Cell)
		label.ImageRectOffset = Vector2.new((trophy.Index - 1) % L.Cols * L.Cell, (trophy.Index - 1) // L.Cols * L.Cell)
	end
	return label
end

local function itemsOf(snap: any): TrophyRules.Items
	return TrophyRules.Decode(snap.Trophies)
end

-- a prateleira já está fechada? (quem ganhou o prêmio dela fica com ela fechada, mesmo com as peças das lojas novas por achar)
local function closed(snap: any, zone: number?): boolean
	return TrophyRules.Closed(itemsOf(snap), TrophyRules.Paid(snap.Trophies), zone)
end

-- a etiqueta colada na beirada, escrita à mão; o nome que não cabe na largura vai em duas linhas
local function tag(parent: Instance, text: string, color: Color3, turn: number, width: number): Frame
	local long = #text * L.LetterW > width - 16 and string.find(text, " ") ~= nil
	local paper = UI.create("Frame", {
		Name = "Tag", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -3), Size = UDim2.new(1, -8, 0, if long then L.TagTall else L.Tag), Rotation = turn, BackgroundColor3 = color, Skin = false, ZIndex = 7, Parent = parent,
	}, { UI.corner(5), UI.border(INK, 2) })
	UI.create("TextLabel", {
		Name = "Text", Position = UDim2.fromOffset(4, 1), Size = UDim2.new(1, -8, 1, -2), BackgroundTransparency = 1, Font = Enum.Font.PermanentMarker, Text = text, TextColor3 = INK, TextScaled = true, TextWrapped = long, ZIndex = 8, Parent = paper,
	}, { UI.create("UITextSizeConstraint", { MaxTextSize = 25 }) })
	return paper
end

-- o retrato da loja, em pé na prateleira: a foto dela numa moldura, com o nome
local function portrait(parent: Instance, shopId: string, width: number): Frame
	local frame = UI.create("Frame", { Name = "Shop", BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	local wood = UI.create("Frame", {
		Name = "Frame", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.Tag + 2), Rotation = -3, BackgroundColor3 = Color3.fromHex("#F4C15A"), Skin = false, ZIndex = 5, Parent = frame,
	}, { UI.corner(8), UI.border(INK, 3), UI.create("UIAspectRatioConstraint", { AspectRatio = 1.3 }) })
	wood.Size = UDim2.new(1, -10, 1, -L.Tag - 12)
	Toy.Image(wood, "Photo", Toy.Photo(shopId), { Position = UDim2.fromOffset(7, 7), Size = UDim2.new(1, -14, 1, -14), ScaleType = Enum.ScaleType.Crop, ZIndex = 6 })
	tag(frame, Locale.T("SHOP_" .. shopId), Color3.fromHex("#FFD84A"), 1.5, width)
	return frame
end

function ShelfPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function ShelfPanel.Open(snapshot: any, zone: number?)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local first = 1 -- a primeira prateleira em que ainda falta coisa
	for z = 1, TrophyRules.Zones do
		if not closed(snapshot, z) then
			first = z
			break
		end
	end
	local picked = zone or first
	local panel = PanelKit.Shell({
		Name = "ShelfPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("SHELF_TITLE"), Theme = "estante",
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	local body = panel.Body
	local show: () -> ()

	-- as abas: o lugar e quantos já tem
	local tabs: { { Button: TextButton, Name: TextLabel, Count: TextLabel } } = {}
	for z = 1, TrophyRules.Zones do
		local button = UI.button({ Name = "Zone" .. z, BackgroundColor3 = C.Gray, Radius = 14, ZIndex = 5, Parent = body }, "", function()
			if picked ~= z then
				picked = z
				show()
			end
		end)
		button:SetAttribute("PressSound", "UiTab")
		local name = UI.label({ Name = "ZoneName", Position = UDim2.new(0, 4, 0, 4), Size = UDim2.new(1, -8, 0, 24), Text = Locale.T("SHELF_TAB_" .. z), Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 7, Parent = button })
		local count = UI.label({ Name = "Count", Position = UDim2.new(0, 4, 0, 28), Size = UDim2.new(1, -8, 0, 22), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 7, Parent = button })
		tabs[z] = { Button = button, Name = name, Count = count }
	end

	-- o rodapé: o que se ganha quando a prateleira fecha
	local foot = UI.create("Frame", { Name = "Goal", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = body })
	Toy.Plate(foot, Color3.fromHex("#2FA84F"), 0.42)
	local bag = PanelKit.Sticker(foot, "Icon", "malote", UDim2.new(0, 34, 0.5, 0), 48, 6)
	local goal = UI.create("TextLabel", { Name = "Text", Position = UDim2.fromOffset(64, 7), Size = UDim2.new(1, -164, 1, -14), BackgroundTransparency = 1, Font = UI.TitleFont, Text = "", TextColor3 = INK, TextScaled = true, TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6, Parent = foot }, {
		UI.create("UITextSizeConstraint", { MaxTextSize = 27 }),
	})
	UI.level(goal)
	local total = UI.create("TextLabel", { Name = "Total", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -18, 0, 7), Size = UDim2.new(0, 78, 1, -14), BackgroundTransparency = 1, Font = UI.TitleFont, Text = "", TextColor3 = Color3.fromHex("#2FA84F"), TextScaled = true, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 6, Parent = foot }, {
		UI.create("UITextSizeConstraint", { MaxTextSize = 30 }),
	})
	UI.level(total)

	local boards: { Frame } = {}
	local drawn = "" -- o que está desenhado: um State igual não refaz nada

	function show()
		local snap = latest
		local items = itemsOf(snap)
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		local key = table.concat({ picked, wide, high, tostring(snap.Trophies) }, "|")
		if key == drawn then
			return
		end
		local fresh = string.match(drawn, "^%d+") ~= tostring(picked)
		drawn = key

		local tabW = (wide - (TrophyRules.Zones - 1) * L.Gap) / TrophyRules.Zones
		for z, one in tabs do
			local have, all = TrophyRules.Count(items, z), #TrophyRules.Zone(z)
			local rgb = Config.Zones[z].Colors[if z == 4 then 2 else 1]
			one.Button.Position, one.Button.Size = UDim2.fromOffset((z - 1) * (tabW + L.Gap), L.Top), UDim2.fromOffset(tabW, L.TabH)
			one.Button.BackgroundColor3 = if z == picked then C.Action elseif have >= all then C.Buy else Color3.fromRGB(rgb[1], rgb[2], rgb[3])
			one.Count.Text = have .. "/" .. all
			one.Count.TextColor3 = if have >= all then C.Gain else C.White
		end

		local done = closed(snap, picked)
		local footH = if narrow then L.FootTall else L.FootH
		foot.Size = UDim2.new(1, 0, 0, footH)
		bag.Visible = not done
		goal.Position, goal.Size = UDim2.fromOffset(if done then 24 else 64, 7), UDim2.new(1, if done then -124 else -164, 1, -14)
		goal.Text = if closed(snap) and TrophyRules.Done(items, picked) then Locale.T("SHELF_ALL")
			elseif done then Locale.T("SHELF_GOT", { what = Locale.T("SHELF_DECO_" .. picked) })
			else Locale.T("SHELF_GOAL", { prize = PanelKit.Money(Config.Trophies.Prize[picked]), what = Locale.T("SHELF_DECO_" .. picked) })
		total.Text = TrophyRules.Count(items) .. "/" .. #TrophyRules.List

		-- as prateleiras: a da loja grande e a das lojinhas; com o celular em pé, cada loja na sua, em fileiras de três ou de quatro
		for _, board in boards do
			board:Destroy()
		end
		table.clear(boards)
		local shelves: { { string | TrophyRules.Trophy } } = {} -- em cada uma, na ordem: o retrato da loja (o id dela) e os troféus
		local shop = ""
		for _, trophy in TrophyRules.Zone(picked) do
			if trophy.ShopId ~= shop then
				shop = trophy.ShopId
				if narrow or #shelves < 2 then
					table.insert(shelves, {})
				end
				table.insert(shelves[#shelves], shop)
			end
			table.insert(shelves[#shelves], trophy)
		end
		local lines = if narrow then 4 else 2
		local top = L.Top + L.TabH + L.Gap
		local tall = (high - top - footH - L.Gap - (lines - 1) * L.Gap) / lines
		local line, step = 0, 0
		for _, shelf in shelves do
			local cells = #shelf
			local cols = if not narrow then cells elseif cells % 3 == 0 then 3 else 4
			for at = 0, cells - 1 do
				local what = shelf[at + 1]
				if at % cols == 0 then
					line += 1
					local board = UI.create("Frame", {
						Name = "Board" .. line, Position = UDim2.fromOffset(0, top + (line - 1) * (tall + L.Gap)), Size = UDim2.new(1, 0, 0, tall), BackgroundColor3 = if done then INK else Color3.fromHex("#7A4E2B"), Skin = false, ZIndex = 4, Parent = body,
					}, { UI.corner(10), UI.border(INK, 3) })
					-- a faixa da zona, cortada dos lados quando a prateleira é estreita; sem ela, a madeira lisa
					local view = math.min(L.Board[1] - 2 * L.BoardEdge, L.Board[2] * wide / tall)
					local art = Toy.Image(board, "Art", if done then "toy_prateleira_rica" else "toy_prateleira_pobre", { Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Stretch, ZIndex = 4 })
					local strip = math.min(picked, #Config.Trophies.Tops) -- a imagem tem cinco faixas: o Centro Financeiro usa a do Bairro Nobre
					art.ImageRectOffset, art.ImageRectSize = Vector2.new((L.Board[1] - view) / 2, (strip - 1) * L.Board[2]), Vector2.new(view, L.Board[2])
					UI.corner(10).Parent = art
					table.insert(boards, board)
				end
				local side = if narrow then 6 else 18
				local cellW = (wide - 2 * side) / cols
				local host = boards[#boards]
				local cell: Frame
				if type(what) == "string" then
					cell = portrait(host, what, cellW)
				else
					local trophy = what
					local finish = items[trophy.Item]
					cell = UI.create("Frame", { Name = trophy.Item, BackgroundTransparency = 1, ZIndex = 5, Parent = host })
					local size = math.min(cellW - 2, tall - 10)
					local picture = ShelfPanel.Picture(cell, trophy, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.Tag * 0.55), Size = UDim2.fromOffset(size, size), ZIndex = 6 })
					picture.ImageColor3 = if not finish then SHADOW elseif finish == TrophyRules.Finish.Ouro then GOLD else C.White
					picture.ImageTransparency = if finish then 0 else 0.12
					if finish == TrophyRules.Finish.ArcoIris then
						UI.create("UIGradient", { Color = RAINBOW, Rotation = 35, Parent = picture })
					end
					if finish and finish > 1 then
						Toy.Image(cell, "Star", "kit_i_estrela", { AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(0.5, size * 0.46, 0, 2), Size = UDim2.fromOffset(38, 38), Rotation = 12, ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
					end
					if (AssetIds[trophy.Icon or "toy_trofeus"] or "") == "" then -- sem a imagem, a bolinha da cor da raridade
						local glow = Config.Loot.Glow[trophy.Rarity] or { 255, 255, 255 }
						UI.create("Frame", { Name = "Dot", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.42), Size = UDim2.fromOffset(size * 0.5, size * 0.5), BackgroundColor3 = if finish then Color3.fromRGB(glow[1], glow[2], glow[3]) else SHADOW, Skin = false, ZIndex = 6, Parent = cell }, { UI.corner(99), UI.border(INK, 3) })
					end
					tag(cell, if finish then Locale.T("ITEM_" .. trophy.Item) else Locale.T("SHELF_MISSING"), if finish then PAPER else KRAFT, (trophy.Index * 31) % 5 - 2, cellW)
				end
				cell.Position, cell.Size = UDim2.fromOffset(side + at % cols * cellW, 0), UDim2.fromOffset(cellW, tall)
				if fresh and not UI.lessMotion() then
					step += 1
					cell.Visible = false
					task.delay(step * L.CardStep, function()
						if cell.Parent then
							cell.Visible = true
							UI.popIn(cell)
						end
					end)
				end
			end
		end
	end
	show()
	panel.Fitted.Event:Connect(show)
	repaint = show
end

return ShelfPanel
