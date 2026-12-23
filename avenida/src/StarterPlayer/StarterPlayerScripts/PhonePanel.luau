--[[
	PhonePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O celular do jogo: a lista de golpes (Shared/HeistBook) com o desenho grande, o prêmio, o perigo em sirenes (o número da zona, como as ★ dos arcos), a distância a
	pé, a arma recomendada quando o jogador ainda não tem uma à altura, e se está aberto agora, mais dois atalhos (Minha base e Ferro-Velho). Tocar num quadro traça a rota (RouteGuide) e fecha o celular;
	tocar no que já está marcado para a rota. Só mostra e guia: quem decide se um roubo vale é o servidor.
	  PhonePanel.Toggle()           - abre ou fecha
	  PhonePanel.Update(snapshot)   - recebe o State (Weapons)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local PhonePanel = {}

local C = UI.Colors
local S = Config.UI.Phone
local PLATE = { Pastelaria = "#FF9A2E", Quiosque = "#19C7EA", MuseuSol = "#2C7F78", Posto = "#E0485A", Eletronicos = "#3A78FF", Joalheria = "#A06BE8", Base = "#35A862", JunkShop = "#8A6B4A" }

for id, color in { Padaria = "#C4622F", Sorveteria = "#FF84B0", Brinquedos = "#2F7EEC", Arcade = "#7A3FE0", Relojoaria = "#1F6B78" } do -- as lojinhas
	PLATE[id] = color
end

local weapons: any = nil
local plotIndex: number? = nil
local shell: PanelKit.PanelShell? = nil

type Tile = { Goal: string, Heist: HeistBook.Heist?, Button: TextButton, Act: TextLabel, Back: Frame, Meters: TextLabel, Tag: Frame, TagText: TextLabel, Rim: UIStroke, Picture: ImageLabel, Weapon: Frame? }

local function build(list: Instance, goal: string): Tile
	local heist = HeistBook.Find(goal)
	local tile: any = { Goal = goal, Heist = heist }
	local button, act = UI.button({ Name = goal, BackgroundColor3 = C.NightRow, Skin = "card", Radius = 18, ZIndex = 4, Parent = list }, "", function()
		tile.Press()
	end)
	button.Lid:Destroy()
	tile.Button, tile.Act, tile.Rim = button, act, button:FindFirstChildOfClass("UIStroke")
	local function label(name: string, x: number, y: number, wide: UDim, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.ZIndex, props.Parent = name, UDim2.fromOffset(x, y), UDim2.new(wide, UDim.new(0, h)), 5, button
		props.TextXAlignment = Enum.TextXAlignment.Left
		return UI.label(props)
	end
	PanelKit.Plate(button, "Plate", Color3.fromHex(PLATE[goal] or "#3B4785"), { Position = UDim2.fromOffset(8, 8), Size = UDim2.new(1, -16, 0, S.PlateH), Radius = 14, ZIndex = 4 })
	-- a loja passa da beirada de cima do quadro; do lado, o prêmio e a distância
	tile.Picture = PanelKit.Sticker(button, "Picture", RouteGuide.Icon(goal), if heist then UDim2.fromOffset(S.Icon / 2 + 6, S.PlateH / 2 + 4) else UDim2.new(0.5, 0, 0, S.PlateH / 2 + 4), S.Icon, 6)
	local x = S.Icon + 8
	local rest = UDim.new(1, -x - 16)
	if heist then
		label("Prize", x, 16, rest, 42, { Text = "$" .. PanelKit.Full(heist.Money), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3 }).TextXAlignment = Enum.TextXAlignment.Center
		-- a arma recomendada: só aparece enquanto falta
		local want = UI.create("Frame", { Name = "Weapon", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -4, 0, S.PlateH - 24), Size = UDim2.fromOffset(104, 36), BackgroundColor3 = C.Paper, Skin = { Button = true }, ZIndex = 7, Parent = button }, {
			UI.corner(10), UI.border(C.Ink, 2),
		})
		PanelKit.Sticker(want, "Icon", ShopView.WeaponIcons[heist.Weapon], UDim2.fromOffset(18, 16), 42, 8)
		UI.create("TextLabel", { Name = "Text", Position = UDim2.fromOffset(38, 5), Size = UDim2.new(1, -44, 1, -13), BackgroundTransparency = 1, Font = UI.NumberFont, TextScaled = true, TextColor3 = C.Ink, Text = Locale.T("PHONE_MISSING"), ZIndex = 8, Parent = want })
		tile.Weapon = want
		-- o perigo: cinco sirenes, acesas até o número da zona
		for i = 1, Config.Stars.Max do
			local lit = i <= heist.Danger
			local light = PanelKit.Sticker(button, "Danger" .. i, "sirene", UDim2.new(1, -20 - (Config.Stars.Max - i) * 24, 0, S.PlateH + 58), 28, 5)
			light:SetAttribute("Lit", lit)
			if AssetIds.sirene then
				light.ImageColor3, light.ImageTransparency = if lit then C.White else C.Ink, if lit then 0 else 0.35
			else -- sem a imagem, a bolinha de antes
				light.BackgroundTransparency, light.BackgroundColor3, light.Size = 0, if lit then C.Danger else C.Track, UDim2.fromOffset(16, 16)
				UI.corner(8).Parent = light
			end
		end
	end
	tile.Meters = label("Meters", if heist then x else 14, if heist then 60 else S.PlateH + 44, if heist then rest else UDim.new(1, -28), 26, { Text = "", TextColor3 = C.White, StrokeThickness = 2 })
	tile.Meters.TextXAlignment = Enum.TextXAlignment.Center
	label("Title", 12, S.PlateH + 12, UDim.new(1, -24), 32, { Text = RouteGuide.Name(goal) })
	if heist then
		label("Danger", 12, S.PlateH + 46, UDim.new(1, -152), 24, { Text = Locale.T("PHONE_DANGER"), Font = UI.NumberFont, TextColor3 = C.Mute, StrokeThickness = 0 })
	end
	tile.Tag = UI.create("Frame", {
		Name = "Tag", Position = UDim2.fromOffset(-2, S.PlateH - 24), Size = UDim2.fromOffset(112, 34), Rotation = -4, BackgroundColor3 = C.Action, Skin = { Button = true }, ZIndex = 7, Visible = false, Parent = button,
	}, { UI.corner(10), UI.border(C.Ink, 2) })
	tile.TagText = UI.label({ Name = "TagText", Position = UDim2.fromOffset(6, 4), Size = UDim2.new(1, -12, 1, -12), Text = Locale.T("PHONE_PICK"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tile.Tag })
	tile.Back = UI.create("Frame", {
		Name = "Act", Position = UDim2.new(0, 10, 1, -S.ActH - 10), Size = UDim2.new(1, -20, 0, S.ActH), Skin = { Button = true }, ZIndex = 4, Parent = button,
	}, { UI.corner(12), UI.border(C.Ink, 2), UI.lid() })
	act.Position, act.Size, act.ZIndex = UDim2.new(0, 18, 1, -S.ActH - 2), UDim2.new(1, -36, 0, S.ActH - 20), 6
	return tile
end

local function refresh(tiles: { Tile })
	local marked = RouteGuide.Marked()
	local pick = if RouteGuide.Playing()
		then HeistBook.Pick(weapons, function(h)
			return RouteGuide.StateOf(h) == "open"
		end)
		else nil
	for _, tile in tiles do
		local heist = tile.Heist
		local mine = marked == tile.Goal
		local state, left = "open", nil :: number?
		if heist then
			state, left = RouteGuide.StateOf(heist)
			-- a arma é só a recomendada (a da placa da loja): sem ela o golpe continua possível
			local want = tile.Weapon
			if want then
				want.Visible = not HeistBook.Ready(heist, weapons)
			end
		end
		local open = state == "open"
		local time = { time = Locale.Time(left or 0) }
		tile.Act.Text = if mine
			then Locale.T("PHONE_STOP")
			elseif open then Locale.T("PHONE_GO")
			elseif state == "closed" then Locale.T("PHONE_CLOSED", time)
			elseif state == "wait" then Locale.T("PHONE_WAIT", time)
			else Locale.T("PHONE_BUSY")
		tile.Back.BackgroundColor3 = if mine then C.Danger elseif open then C.Buy else C.Before
		tile.Button.BackgroundColor3 = if mine then C.Picked else C.NightRow
		tile.Rim.Color = if mine then C.Action else C.Ink
		-- a etiqueta: a sugestão, ou "rápido" nas lojinhas (menos dinheiro em menos tempo; nunca são a sugestão)
		local small = heist ~= nil and heist.Small
		tile.Tag.Visible = small or (pick ~= nil and pick.Id == tile.Goal)
		if small then
			tile.TagText.Text, tile.Tag.BackgroundColor3 = Locale.T("PHONE_QUICK"), C.Gain
		end
		tile.Button:SetAttribute("State", if open or mine then nil else "gray")
		local meters = Wayfinder.Meters(tile.Goal, plotIndex)
		tile.Meters.Text = if meters then Locale.T("ROUTE_METERS", { n = meters }) else ""
	end
end

local function press(tile: Tile)
	local goal = tile.Goal
	if RouteGuide.Marked() == goal then
		RouteGuide.Mark(nil)
		return
	end
	if not RouteGuide.Playing() then
		PanelKit.Toast("PHONE_TUTORIAL", "info")
		return
	end
	if tile.Heist then
		local state, left = RouteGuide.StateOf(tile.Heist)
		if state == "busy" then
			PanelKit.Toast("PHONE_BUSY_TOAST")
			return
		elseif state ~= "open" then
			PanelKit.Toast("PHONE_CLOSED_TOAST", "bad", { shop = RouteGuide.Name(goal), time = Locale.Time(left or 0) })
			return
		end
	end
	local picture = tile.Picture
	RouteGuide.Fly(RouteGuide.Icon(goal), picture.AbsolutePosition, picture.AbsoluteSize)
	RouteGuide.Mark(goal)
	if shell then
		shell.Close()
	end
end

function PhonePanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		weapons, plotIndex = snapshot.Weapons, tonumber(snapshot.PlotIndex)
	end
end

function PhonePanel.Toggle()
	if shell then
		shell.Close()
		return
	end
	local open = PanelKit.Shell({
		Name = "Phone", Width = S.W, Height = S.H, TallHeight = S.TallH, Phone = S, Title = Locale.T("PHONE_TITLE"), TitleWidth = 190, HeaderColor = C.Orange,
		OnClose = function()
			shell = nil
		end,
	})
	shell = open
	-- a hora do celular é a que importa: quanto falta para as lojas encherem de novo
	local clock = UI.label({
		Name = "Clock", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -72, 0.5, -2), Size = UDim2.new(1, -300, 0, 28), Text = "", Font = UI.NumberFont, TextColor3 = C.Mute, TextXAlignment = Enum.TextXAlignment.Right, StrokeThickness = 0, ZIndex = 4, Parent = open.Header,
	})
	local list = PanelKit.Scroller({ Name = "Tiles", Position = UDim2.fromOffset(-4, -4), Size = UDim2.new(1, 8, 1, 8), ZIndex = 3, Parent = open.Body }, { UI.create("UIPadding", { PaddingLeft = UDim.new(0, 4), PaddingTop = UDim.new(0, 4), PaddingRight = UDim.new(0, 4), PaddingBottom = UDim.new(0, 4) }) })
	local tiles: { Tile } = {}
	for _, heist in HeistBook.All() do -- as grandes, o museu e as lojinhas, do que paga menos ao que paga mais (a lista rola)
		table.insert(tiles, build(list, heist.Id))
	end
	table.insert(tiles, build(list, "Base"))
	table.insert(tiles, build(list, "JunkShop"))

	local function place()
		local wide = open.Panel.Size.X.Offset
		local cols = if wide < S.NarrowW then S.NarrowCols else S.Cols
		local bezel = if open.Panel.Size.Y.Offset > wide then S.Bezel else S.BezelLong
		local w = (wide - 2 * bezel - 2 * Config.UI.Panel.Pad - (cols - 1) * S.Gap) // cols
		for i, tile in tiles do
			tile.Button.Position = UDim2.fromOffset(((i - 1) % cols) * (w + S.Gap), (i - 1) // cols * (S.CardH + S.Gap))
			tile.Button.Size = UDim2.fromOffset(w, S.CardH)
		end
	end
	place()
	open.Panel:GetPropertyChangedSignal("Size"):Connect(place)

	local function update()
		refresh(tiles)
		local shops = Workspace:FindFirstChild("Shops")
		local ends = shops and tonumber(shops:GetAttribute("RoundEndsAt"))
		clock.Text = if ends then Locale.T("HUD_STOCK_TIMER", { time = Locale.Time(ends - Workspace:GetServerTimeNow()) }) else ""
	end
	for i, tile in tiles do
		(tile :: any).Press = function()
			press(tile)
			if shell == open then
				update()
			end
		end
		if not UI.lessMotion() then
			tile.Button.Visible = false
			task.delay((i - 1) * S.CardStep, function()
				tile.Button.Visible = true
				UI.popIn(tile.Button)
			end)
		end
	end
	update()
	task.spawn(function()
		while shell == open do
			task.wait(S.Tick)
			if shell == open then
				update()
			end
		end
	end)
end

return PhonePanel
