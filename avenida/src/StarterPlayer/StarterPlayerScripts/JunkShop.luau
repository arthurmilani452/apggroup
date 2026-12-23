--[[
	JunkShop (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O Ferro-Velho: uma peça grande por vez, com quatro abas (Armas, Pistões, Decodificadores, Fuga). Lista à esquerda; no meio a peça em 3D
	(arrastar gira), a fala do mecânico e a comparação com a arma em uso; embaixo o preço, o que sobra e o botão de comprar.
	Na primeira vez da sessão a porta de aço bate e sobe; tocar em qualquer lugar pula.
	  JunkShop.Start()           - liga o ProximityPrompt do balcão (o servidor não faz nada no Triggered: a tela abre o painel)
	  JunkShop.Open(snapshot)    - abre; fecha sozinho se o jogador passar de Config.Economy.ShopRadius do balcão
	  JunkShop.Update(snapshot)  - chamado a cada State: recalcula preços e botões
	  JunkShop.Close()
	Os textos e a comparação vêm do Shared/ShopView (testado no Lune); a compra só passa pelo PanelKit.Buy.
	A lógica da porta, do arrasto e do fechamento veio do lote do Codex, testada por ele no Studio.
]]
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local WeaponBuilder = require(Shared:WaitForChild("WeaponBuilder"))

local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local C = UI.Colors
local P = Config.UI.Panel
local S = P.Shop
local T = Locale.T
local LEFT, RIGHT = Enum.TextXAlignment.Left, Enum.TextXAlignment.Right

local JunkShop = {}

local function sortedIds(defs: { [string]: any }): { string }
	local ids = {}
	for id, def in defs do
		if def.Enabled then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		return defs[a].Points < defs[b].Points
	end)
	return ids
end

-- Icons: nomes dos arquivos de avenida/art/icons (chaves de AssetIds)
local TABS = {
	{
		Kind = "Weapon",
		Tab = "TAB_WEAPONS",
		Ids = ShopView.Weapons(),
		Icons = ShopView.WeaponIcons,
		Name = function(id: string): string
			return T("WEAPON_" .. id)
		end,
	},
	{
		Kind = "Piston",
		Tab = "TAB_PISTONS",
		Ids = sortedIds(Config.Pistons),
		Defs = Config.Pistons,
		Own = "Pistons",
		Say = "SHOP_SAY_PISTONS",
		Points = "SHOP_POINTS",
		Icons = { Ferro = "pistao_ferro", Aco = "pistao_aco", Blindado = "pistao_blindado" },
		Name = function(id: string): string
			return T("SHOP_PISTON", { name = T("HUD_PIS_" .. id) })
		end,
	},
	{
		Kind = "Decoder",
		Tab = "TAB_DECODERS",
		Ids = sortedIds(Config.Decoders),
		Defs = Config.Decoders,
		Own = "Decoders",
		Say = "SHOP_SAY_DECODERS",
		Points = "SHOP_DEC_POINTS",
		Icons = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" },
		Name = function(id: string): string
			return T("SHOP_DECODER", { name = T("HUD_DEC_" .. id) })
		end,
	},
	-- Fuga: de usar e acabar (até Max) ou de uma vez só (o skate); as barras mostram quantos ele tem de cada um
	{
		Kind = "Escape",
		Tab = "TAB_ESCAPE",
		Ids = Config.Escape.Order,
		Defs = Config.Escape,
		Own = "Escape",
		Points = "SHOP_ESCAPE_BAG",
		Icons = { Smoke = "fumaca", Banana = "casca_banana", Skate = "skate" },
		Name = function(id: string): string
			return T("ESCAPE_" .. id)
		end,
	},
}

local latest: any = nil
local state: any = nil
local firstTime = true -- a porta de aço bate só na primeira abertura da sessão

-- ponto do balcão: guardado do prompt que abriu o painel; senão busca recursiva (o Attachment fica dentro do balcão)
local cachedPoint: Attachment? = nil
local warned = false

local function shopPoint(): Attachment?
	if cachedPoint and cachedPoint.Parent then
		return cachedPoint
	end
	local map = workspace:FindFirstChild("Map")
	local shop = map and map:FindFirstChild("JunkShop")
	local point = shop and shop:FindFirstChild("PromptPoint", true)
	if point and point:IsA("Attachment") then
		cachedPoint = point
		return point
	end
	return nil
end

-- sem o ponto do balcão não dá para medir a distância: não fecha sozinho (avisa uma vez)
local function nearShop(): boolean
	local point = shopPoint()
	local root = PanelKit.RootPart()
	if not point then
		if not warned then
			warned = true
			warn("[JunkShop] PromptPoint não encontrado: o painel não fecha por distância")
		end
		return true
	end
	if not root then
		return false
	end
	return (root.Position - point.WorldPosition).Magnitude <= Config.Economy.ShopRadius
end

-- 0,7 em português, 0.7 em inglês; no máximo duas casas e sem zero sobrando
local function decimal(n: number): string
	local text = string.format("%g", math.floor(n * 100 + 0.5) / 100)
	return if Locale.Language() == "pt" then (string.gsub(text, "%.", ",")) else text
end

local function money(n: number): string
	return "$" .. PanelKit.Full(n)
end

local function clear(parent: Instance, name: string, position: UDim2, size: UDim2, z: number?): Frame
	return UI.create("Frame", { Name = name, Position = position, Size = size, BackgroundTransparency = 1, ZIndex = z or 3, Parent = parent })
end

-- texto das telas novas: sem contorno; `props` completa ou troca
local function text(parent: Instance, name: string, position: UDim2, size: UDim2, props: { [string]: any }): TextLabel
	local all: { [string]: any } = {
		Name = name,
		Position = position,
		Size = size,
		Font = UI.NumberFont,
		TextColor3 = C.White,
		TextScaled = true,
		BackgroundTransparency = 1,
		Text = "",
		ZIndex = 6,
		Parent = parent,
	}
	for key, value in props do
		all[key] = value
	end
	return UI.create("TextLabel", all)
end

-- título: letra de gibi com contorno
local function headline(parent: Instance, name: string, position: UDim2, size: UDim2, props: { [string]: any }): TextLabel
	local label = text(parent, name, position, size, props)
	label.Font = UI.TitleFont
	UI.create("UIStroke", { Color = C.Ink, Thickness = 4, LineJoinMode = Enum.LineJoinMode.Round, Parent = label })
	return label
end

-- a arma na mão; de mãos vazias, a melhor que ele tem
local function inUse(): string
	local character = Players.LocalPlayer.Character
	local tool = character and character:FindFirstChildOfClass("Tool")
	local id = tool and tool:GetAttribute("WeaponId")
	return if type(id) == "string" and Config.Weapons[id] then id else ShopView.Best(latest)
end

---------------------------------------------------------------------
-- A peça no cartão
---------------------------------------------------------------------
local function show3D(area: GuiObject, id: string): ViewportFrame
	local view = UI.create("ViewportFrame", {
		Name = "Weapon",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(176, 176, 196),
		LightColor = C.Paper,
		LightDirection = Vector3.new(-0.5, -0.9, -1),
		Active = true,
		ZIndex = 6,
		Parent = area,
	})
	local fov = 30
	local camera = UI.create("Camera", { FieldOfView = fov, Parent = view })
	view.CurrentCamera = camera
	local model = WeaponBuilder.Weapon(id)
	model.Parent = view
	-- a caixa sai nos eixos em que a arma foi desenhada (Y em pé, -Z para a frente), não nos da pega (um cilindro deitado)
	model.PrimaryPart = nil
	model.WorldPivot = CFrame.new(model.WorldPivot.Position)
	local center, size = model:GetBoundingBox()
	local fromCenter = center:ToObjectSpace(model:GetPivot())
	-- tacos, pé de cabra e estilingue ficam em pé, tombados; o que é comprido para a frente (chinelo, pistola) é visto de cima
	local tall = size.Y >= size.X and size.Y >= size.Z
	local lean = if tall then 0.62 else 0.42
	local pose = if tall then CFrame.Angles(0, 0, -lean) else CFrame.Angles(lean, 0, 0.12)
	local wide = math.sqrt(size.X ^ 2 + size.Z ^ 2) -- a largura no pior ponto do giro
	local h = size.Y * math.cos(lean) + wide * math.sin(lean)
	local w = if tall then size.Y * math.sin(lean) + wide * math.cos(lean) else wide
	local function frame()
		local px = view.AbsoluteSize
		local aspect = if px.Y > 0 then math.clamp(px.X / px.Y, 0.5, 2) else 1
		local distance = math.max(h, w / aspect) / 2 / math.tan(math.rad(fov / 2)) * 1.05 + wide / 2
		camera.CFrame = CFrame.new(0, 0, distance)
	end
	local yaw = 0.7
	local function turn()
		model:PivotTo(pose * CFrame.Angles(0, yaw, 0) * fromCenter)
	end
	frame()
	turn()
	view:GetPropertyChangedSignal("AbsoluteSize"):Connect(frame)
	local drag: InputObject?, startX, startYaw = nil, 0, 0
	view.InputBegan:Connect(function(event: InputObject)
		if event.UserInputType == Enum.UserInputType.MouseButton1 or event.UserInputType == Enum.UserInputType.Touch then
			drag, startX, startYaw = event, event.Position.X, yaw
		end
	end)
	view.InputChanged:Connect(function(event: InputObject)
		if drag and (event == drag or event.UserInputType == Enum.UserInputType.MouseMovement) then
			yaw = startYaw + (event.Position.X - startX) * 0.025
			turn()
		end
	end)
	view.InputEnded:Connect(function(event: InputObject)
		if event == drag or event.UserInputType == Enum.UserInputType.MouseButton1 then
			drag = nil
		end
	end)
	-- gira devagar sozinha enquanto ninguém arrasta; para quando o cartão troca de peça ou a loja fecha
	if not UI.lessMotion() then
		local spin = RunService.RenderStepped:Connect(function(dt: number)
			if not drag then
				yaw += S.Spin * dt
				turn()
			end
		end)
		view.Destroying:Once(function()
			spin:Disconnect()
		end)
	end
	return view
end

local function showItem(s: any)
	if s.Item then
		s.Item:Destroy()
	end
	local tab, id = TABS[s.Tab], s.Id
	local item: GuiObject
	if tab.Kind == "Weapon" and id ~= "Soco" then
		item = show3D(s.Stage, id)
	else
		item = UI.icon({ Name = "ItemIcon", Size = UDim2.fromScale(0.86, 0.86), ZIndex = 6, Parent = s.Stage }, AssetIds[tab.Icons[id]], tab.Name(id))
	end
	s.Item = item
	item.AnchorPoint = Vector2.new(0.5, 0.5)
	local home = UDim2.fromScale(0.5, 0.5)
	item.Position = home
	if not UI.lessMotion() and not s.Intro then
		item.Position = UDim2.fromScale(0.5, -0.6)
		TweenService:Create(item, TweenInfo.new(S.Drop, Enum.EasingStyle.Back), { Position = home }):Play()
	end
end

---------------------------------------------------------------------
-- Números: comparação, preço e botão
---------------------------------------------------------------------
local function setBar(row: any, now: number, new: number, color: Color3, animate: boolean)
	row.Value.TextColor3 = color
	row.Fill.BackgroundColor3 = color
	row.Before.Size = UDim2.fromScale(now, 0.45)
	local goal = UDim2.fromScale(new, 1)
	if animate and not UI.lessMotion() then
		row.Fill.Size = UDim2.fromScale(now, 1)
		TweenService:Create(row.Fill, TweenInfo.new(S.Bars, Enum.EasingStyle.Quad), { Size = goal }):Play()
	else
		row.Fill.Size = goal
	end
end

local function owned(tab: any, id: string): number
	if tab.Kind == "Escape" then
		return PurchaseRules.EscapeCount(latest, id)
	end
	return (latest[tab.Own] or {})[id] or 0
end

local function refreshCompare(s: any, animate: boolean)
	local tab, id = TABS[s.Tab], s.Id
	if tab.Kind == "Weapon" then
		local using = inUse()
		local rows, star = ShopView.Compare(latest, using, id)
		s.Against.Text = T("SHOP_NOW", { name = T("WEAPON_" .. using) })
		s.With.Text = if (latest.Weapons[id] or 0) > 0 then T("SHOP_WITH_STAR", { n = star }) else T("SHOP_WITH")
		for i, r in rows do
			local unit = if r.Key == "SHOP_ROW_WAIT" then " s" else ""
			local row = s.Rows[i]
			row.Frame.Visible = true
			row.Name.Text = T(r.Key)
			row.Name.TextColor3 = C.White
			row.Name.Size = UDim2.new(0.5, 0, 0, 28)
			row.Value.Text = (if r.Better == 0 then "" else decimal(r.Now) .. " → ") .. decimal(r.New) .. unit
			setBar(row, r.FillNow, r.FillNew, if r.Better > 0 then C.Gain elseif r.Better < 0 then C.Orange else C.White, animate)
		end
		return
	end
	-- pistão e decodificador: os pontos de cada um da aba, com o escolhido aceso; fuga: quantos ele tem de cada um
	local bag = tab.Kind == "Escape"
	local best = 0
	for _, other in if bag then {} else tab.Ids do
		best = math.max(best, tab.Defs[other].Points)
	end
	s.Against.Text = T(tab.Points)
	s.With.Text = T("SHOP_HAVE", { n = owned(tab, id) })
	for i, row in s.Rows do
		local other = tab.Ids[i]
		row.Frame.Visible = other ~= nil
		if other then
			local points = if bag then owned(tab, other) else tab.Defs[other].Points
			local full = if bag then tab.Defs[other].Max or 1 else best
			row.Name.Text = tab.Name(other)
			row.Name.Size = UDim2.new(if bag then 0.62 else 0.8, 0, 0, 28)
			row.Value.Text = if bag then T("ESCAPE_COUNT", { n = points, max = full }) else tostring(points)
			setBar(row, 0, points / full, if other == id then C.Gain else C.Before, animate)
			row.Name.TextColor3 = if other == id then C.White else C.Mute
			row.Value.TextColor3 = row.Name.TextColor3
		end
	end
end

local function refreshRow(s: any, id: string)
	local tab, row = TABS[s.Tab], s.Entries[id]
	local note, color = "", C.Mute
	if tab.Kind == "Weapon" then
		local star = latest.Weapons[id] or 0
		if star > 0 then
			note, color = T("SHOP_OWNED") .. " " .. string.rep("★", star), C.Gain
		else
			note = money(Config.Weapons[id].Price)
			if Config.Weapons[id].Blueprint and not latest.Blueprints[id] then
				note = T("SHOP_PLUS_BLUEPRINT", { price = note })
			end
		end
	elseif tab.Kind == "Escape" and owned(tab, id) >= (tab.Defs[id].Max or 1) then
		note, color = if tab.Defs[id].Max then T("ESCAPE_COUNT", { n = owned(tab, id), max = tab.Defs[id].Max }) else T("SHOP_OWNED"), C.Gain
	else
		local price = tab.Defs[id].Price
		note = if price then money(price) else T("SHOP_ONLY_HEIST")
	end
	row.Note.Text, row.Note.TextColor3 = note, color
	local picked = id == s.Id
	row.Button.BackgroundColor3 = if picked then C.Picked else C.NightRow
	row.Stroke.Color = if picked then C.Action else C.Ink
end

local function refresh(animate: boolean)
	local s = state
	local snap = latest
	if not s or not s.Id or type(snap) ~= "table" then
		return
	end
	local tab, id = TABS[s.Tab], s.Id
	local wallet = snap.Wallet or 0
	if s.Shown ~= wallet then
		UI.countTo(s.Wallet, s.Shown or wallet, wallet, Config.UI.Delivery.Count, function(n)
			s.Wallet.Text = money(n)
		end)
		s.Shown = wallet
	end
	s.Parts.Text = PanelKit.Full(snap.Parts or 0)
	for key in s.Entries do
		refreshRow(s, key)
	end
	refreshCompare(s, animate)

	local view = ShopView.Button(snap, tab.Kind, id)
	local args = table.clone(view.Args)
	if args.amount then
		args.amount = PanelKit.Full(args.amount)
	end
	PanelKit.Style(s.Buy, s.BuyText, if view.Ok then "green" else "gray", T(view.Key, args))
	-- o recibo: quanto custa; quanto ele tem e quanto sobra (ou o que ainda falta)
	local priced = view.Money > 0
	s.CostTitle.Text = if priced then T("SHOP_COST") else ""
	s.Cost.Text = if priced then money(view.Money) elseif tab.Own then T("SHOP_HAVE", { n = owned(tab, id) }) else T("SHOP_YOURS")
	s.CostParts.Visible = view.Parts > 0
	s.CostPartsText.Text = tostring(view.Parts)
	s.Have.Text = if priced then T("SHOP_YOU_HAVE", { amount = PanelKit.Full(wallet) }) else ""
	if view.Note then
		s.Left.Text, s.Left.TextColor3 = T(view.Note), C.Orange
	elseif priced and wallet >= view.Money then
		s.Left.Text, s.Left.TextColor3 = T("SHOP_LEFT", { amount = PanelKit.Full(wallet - view.Money) }), C.Mute
	else
		s.Left.Text = ""
	end
end

-- Rola a lista só o necessário para a escolhida aparecer inteira: em pé cabem duas na faixa; deitado, cinco. O CanvasPosition é em
-- pixels da tela, e os tamanhos daqui são do desenho: vezes a escala.
local function scrollTo(s: any)
	local place = table.find(TABS[s.Tab].Ids, s.Id)
	if not place then
		return
	end
	local step = ((if s.Narrow then S.NarrowRowW else S.RowH) + S.RowGap) * UI.currentScale()
	local now = if s.Narrow then s.List.CanvasPosition.X else s.List.CanvasPosition.Y
	local last = (place - 1) * step
	local offset = math.clamp(now, math.max(0, last - (if s.Narrow then 1 else 4) * step), last)
	s.List.CanvasPosition = if s.Narrow then Vector2.new(offset, 0) else Vector2.new(0, offset)
end

local function choose(s: any, id: string)
	if s.Id == id then
		return
	end
	s.Id = id
	s.Stamp.Visible = false
	local tab = TABS[s.Tab]
	s.Title.Text = tab.Name(id)
	s.Card.BackgroundColor3 = Color3.fromHex(S.CardColors[id])
	local def = Config.Weapons[id] or {}
	s.Say.Text = if tab.Say then T(tab.Say) else T("SHOP_SAY_" .. id, { mult = def.GateMult, mag = def.Magazine, max = (Config.Escape[id] or {}).Max })
	UI.popIn(s.Balloon)
	s.Buy.NextSelectionLeft = s.Entries[id].Button
	scrollTo(s)
	showItem(s)
	refresh(true)
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------
local function rowSize(s: any): UDim2
	return if s.Narrow then UDim2.fromOffset(S.NarrowRowW, S.RowH) else UDim2.new(1, -12, 0, S.RowH)
end

local function buildRow(s: any, order: number, id: string)
	local tab = TABS[s.Tab]
	local button, name = UI.button({
		Name = id,
		LayoutOrder = order,
		Size = rowSize(s),
		BackgroundColor3 = C.NightRow,
		Skin = "card",
		ZIndex = 4,
		Parent = s.List,
	}, tab.Name(id), function()
		choose(s, id)
	end)
	button:SetAttribute("PressSound", "UiEquip")
	local box = UI.create("Frame", {
		Name = "IconBox",
		Position = UDim2.fromOffset(7, 5),
		Size = UDim2.fromOffset(S.RowIcon, S.RowIcon),
		BackgroundColor3 = Color3.fromHex(S.CardColors[id]),
		ZIndex = 5,
		Parent = button,
	}, { UI.corner(10), UI.border(C.Ink, 2) })
	UI.icon({
		Name = "Icon",
		Position = UDim2.fromOffset(3, 3),
		Size = UDim2.new(1, -6, 1, -6),
		ZIndex = 6,
		Parent = box,
	}, AssetIds[tab.Icons[id]], string.sub(tab.Name(id), 1, 2))
	local left = S.RowIcon + 18
	name.Font = UI.NumberFont
	name.Position = UDim2.fromOffset(left, 7)
	name.Size = UDim2.new(1, -left - 8, 0, 27)
	name.TextXAlignment = LEFT
	local stroke = name:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke:Destroy()
	end
	local note = text(button, "Note", UDim2.fromOffset(left, 35), UDim2.new(1, -left - 8, 0, 24), { TextXAlignment = LEFT })
	s.Entries[id] = { Button = button, Note = note, Stroke = button:FindFirstChildOfClass("UIStroke") }
	return button
end

local function selectTab(s: any, index: number)
	if s.Tab == index then
		return
	end
	s.Tab, s.Id = index, nil
	for i, b in s.Tabs do
		b.BackgroundColor3 = if i == index then C.Paper else C.Picked
		s.TabTexts[i].TextColor3 = if i == index then C.Ink else C.Mute
	end
	for _, entry in s.Entries do
		entry.Button:Destroy()
	end
	s.Entries = {}
	local tab = TABS[index]
	local first = if index == 1 then ShopView.First(latest) else tab.Ids[1]
	-- o controle anda em linha: aba, lista de cima para baixo, comprar à direita
	local above: GuiButton = s.Tabs[index]
	for i, id in tab.Ids do
		local button = buildRow(s, i, id)
		button.NextSelectionRight = s.Buy
		button.NextSelectionUp = above
		above.NextSelectionDown = button
		above = button
	end
	s.Buy.NextSelectionUp = s.Tabs[index]
	s.List.CanvasPosition = Vector2.zero
	choose(s, first)
end

local function buildCard(s: any, host: Instance)
	local card = UI.create("Frame", {
		Name = "Card",
		BackgroundColor3 = C.Orange,
		ZIndex = 4,
		Parent = host,
	}, { UI.corner(16), UI.border(C.Ink, 5) })
	s.Card = card
	-- os raios e a retícula do kit; os cantos deles ficam embaixo do contorno
	UI.create("ImageLabel", {
		Name = "Rays", Position = UDim2.fromOffset(1, 1), Size = UDim2.new(1, -2, 1, -2), BackgroundTransparency = 1, Image = AssetIds.kit_raios or "",
		ImageTransparency = 0.68, ScaleType = Enum.ScaleType.Crop, ZIndex = 0, Parent = card,
	}, { UI.corner(16) })
	local dots = UI.create("ImageLabel", {
		Name = "Halftone", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 1, 1, -1), Size = UDim2.new(1, -2, 0, 130), BackgroundTransparency = 1, Image = AssetIds.kit_pontos or "",
		ImageColor3 = C.Orange, ImageTransparency = 0.45, ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(33, 130), ZIndex = 0, Parent = card,
	}, { UI.corner(16) })
	card:GetPropertyChangedSignal("BackgroundColor3"):Connect(function()
		dots.ImageColor3 = UI.deep(card.BackgroundColor3)
	end)
	-- botão transparente: o fim do arrasto para aqui e não chega ao fundo, que fecharia a loja
	s.Stage = UI.create("TextButton", {
		Name = "Stage",
		Text = "",
		Selectable = false,
		AutoButtonColor = false,
		Position = UDim2.fromOffset(8, 8),
		Size = UDim2.new(1, -16, 1, -62),
		BackgroundTransparency = 1,
		ZIndex = 5,
		Parent = card,
	})
	s.Title = headline(card, "Title", UDim2.new(0, 10, 1, -58), UDim2.new(1, -20, 0, 50), { ZIndex = 8 })
	s.Stamp = headline(card, "Stamp", UDim2.fromScale(0.5, 0.45), UDim2.fromScale(0.94, 0.34), {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Rotation = -12,
		TextColor3 = C.Gain,
		Visible = false,
		ZIndex = 9,
	})
end

local function buildCompare(s: any, host: Instance)
	local balloon = UI.create("Frame", { Name = "Balloon", BackgroundColor3 = C.White, Skin = { Kind = "balao" }, ZIndex = 4, Parent = host }, { UI.corner(16), UI.border(C.Ink, 4) })
	s.Balloon = balloon
	s.Say = text(balloon, "Say", UDim2.fromOffset(16, 9), UDim2.new(1, -32, 1, -18), { TextColor3 = C.Ink, TextWrapped = true, TextXAlignment = LEFT })
	UI.create("UITextSizeConstraint", { MaxTextSize = 30, Parent = s.Say })

	local box = UI.create("Frame", { Name = "Compare", BackgroundColor3 = C.Ink, ZIndex = 4, Parent = host }, { UI.corner(16) })
	s.Compare = box
	local soft = { TextColor3 = C.Mute, TextXAlignment = LEFT }
	s.Against = text(box, "Against", UDim2.fromOffset(16, 10), UDim2.new(0.62, -16, 0, 25), soft)
	s.With = text(box, "With", UDim2.new(0.62, 0, 0, 10), UDim2.new(0.38, -16, 0, 25), { TextColor3 = C.Mute, TextXAlignment = RIGHT })
	s.Rows = {}
	for i = 1, 3 do
		local row = clear(box, "Row" .. i, UDim2.new(0, 16, (i - 1) / 3, 44 - (i - 1) * 15), UDim2.new(1, -32, 1 / 3, -16), 5)
		local name = text(row, "Name", UDim2.fromOffset(0, 0), UDim2.new(0.5, 0, 0, 28), { TextXAlignment = LEFT })
		local value = text(row, "Value", UDim2.fromScale(0.4, 0), UDim2.new(0.6, 0, 0, 28), { TextXAlignment = RIGHT })
		local track = UI.create("Frame", {
			Name = "Track",
			Position = UDim2.fromOffset(0, 32),
			Size = UDim2.new(1, 0, 0, 12),
			BackgroundColor3 = C.Track,
			ZIndex = 5,
			Parent = row,
		}, { UI.corner(6) })
		local fill = UI.create("Frame", { Name = "Fill", ZIndex = 6, Parent = track }, { UI.corner(6) })
		local before = UI.create("Frame", { Name = "Before", BackgroundColor3 = C.Before, ZIndex = 7, Parent = track }, { UI.corner(6) })
		s.Rows[i] = { Frame = row, Name = name, Value = value, Fill = fill, Before = before }
	end
end

local function stamp(s: any, star: number)
	s.Stamp.Text = if star > 1 then T("SHOP_STAMP_STAR", { n = star }) else T("SHOP_STAMP")
	s.Stamp.Visible = true
	UI.popIn(s.Stamp)
	Juice.Confetti(s.Shell.Panel, 26)
	local mine = {}
	s.StampToken = mine
	task.delay(S.Stamp, function()
		if state == s and s.StampToken == mine then
			s.Stamp.Visible = false
		end
	end)
end

local function buildBar(s: any, host: Instance)
	local bar = UI.create("Frame", { Name = "Bar", BackgroundColor3 = C.Ink, ZIndex = 4, Parent = host }, { UI.corner(16) })
	s.Bar = bar
	s.CostTitle = text(bar, "CostTitle", UDim2.fromOffset(18, 12), UDim2.fromOffset(110, 25), { TextColor3 = C.Mute, TextXAlignment = LEFT })
	s.Cost = text(bar, "Cost", UDim2.fromOffset(18, 40), UDim2.new(0.5, -178, 0, 46), { TextColor3 = C.Action, TextXAlignment = LEFT })
	s.CostParts = clear(bar, "CostParts", UDim2.fromOffset(112, 8), UDim2.fromOffset(84, 32), 5)
	UI.icon({ Name = "Icon", Size = UDim2.fromOffset(32, 32), ZIndex = 6, Parent = s.CostParts }, AssetIds.pecas, T("SHOP_ICON_Parts"))
	s.CostPartsText = text(s.CostParts, "Text", UDim2.fromOffset(36, 3), UDim2.new(1, -36, 0, 26), { TextXAlignment = LEFT })
	s.Have = text(bar, "Have", UDim2.new(0.5, -152, 0, 22), UDim2.fromOffset(212, 26), { TextXAlignment = LEFT })
	s.Left = text(bar, "Left", UDim2.new(0.5, -152, 0, 54), UDim2.fromOffset(212, 26), { TextXAlignment = LEFT })
	local buy: TextButton, buyText: TextLabel
	buy, buyText = UI.button({
		Name = "Primary",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -14, 0.5, 0),
		Size = UDim2.new(0, S.BuyW, 1, -28),
		BackgroundColor3 = C.Gray,
		ZIndex = 5,
		Parent = bar,
	}, "", function()
		local id, tab = s.Id, TABS[s.Tab]
		local view = ShopView.Button(latest, tab.Kind, id)
		local star = if tab.Kind == "Weapon" then (latest.Weapons[id] or 0) + 1 else 1
		if PanelKit.Buy(buy, view.Kind, id, latest) and state == s and s.Id == id then
			stamp(s, star)
		end
	end)
	buyText.Position += UDim2.fromOffset(10, 3)
	buyText.Size -= UDim2.fromOffset(20, 6)
	s.Buy, s.BuyText = buy, buyText
end

-- deitado: lista à esquerda e tudo ao lado; em pé: a lista vira uma faixa no topo e o resto empilha
local function layout(s: any, page: Frame)
	local narrow = s.Shell.Panel.Size.X.Offset < S.NarrowW
	s.Narrow = narrow
	s.List.ScrollingDirection = if narrow then Enum.ScrollingDirection.X else Enum.ScrollingDirection.Y
	s.List.AutomaticCanvasSize = if narrow then Enum.AutomaticSize.X else Enum.AutomaticSize.Y
	s.ListLayout.FillDirection = if narrow then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
	s.List.Size = if narrow then UDim2.new(1, 0, 0, S.RowH + 18) else UDim2.new(0, S.ListW, 1, 0)
	for _, entry in s.Entries do
		entry.Button.Size = rowSize(s)
	end
	local stage = s.Show
	stage.Position = if narrow then UDim2.fromOffset(0, S.RowH + 26) else UDim2.fromOffset(S.ListW + 12, 0)
	stage.Size = if narrow then UDim2.new(1, 0, 1, -(S.RowH + 26)) else UDim2.new(1, -(S.ListW + 12), 1, 0)
	local barH = if narrow then S.BarH + 24 else S.BarH
	local bar = barH + 12
	local card = S.CardSize
	s.Bar.Position = UDim2.new(0, 0, 1, -barH)
	s.Bar.Size = UDim2.new(1, 0, 0, barH)
	-- em pé: o que sobra (ou a Planta que falta) vai para baixo do preço, e o "Você tem" já está no cabeçalho
	s.Have.Visible = not narrow
	s.Left.Position = if narrow then UDim2.fromOffset(18, 92) else UDim2.new(0.5, -152, 0, 54)
	s.Left.Size = if narrow then UDim2.new(0.5, -24, 0, 26) else UDim2.fromOffset(212, 26)
	s.Buy.Size = if narrow then UDim2.new(0.5, -20, 1, -32) else UDim2.new(0, S.BuyW, 1, -28)
	if narrow then
		s.Card.Position = UDim2.fromOffset(6, 6)
		s.Card.Size = UDim2.new(1, -12, 1, -(bar + 336))
		s.Balloon.Position = UDim2.new(0, 4, 1, -(bar + 318))
		s.Balloon.Size = UDim2.new(1, -8, 0, 76)
		s.Compare.Position = UDim2.new(0, 0, 1, -(bar + 230))
		s.Compare.Size = UDim2.new(1, 0, 0, 230)
	else
		s.Card.Position = UDim2.fromOffset(6, 6)
		s.Card.Size = UDim2.new(0, card, 1, -(bar + 12))
		s.Balloon.Position = UDim2.fromOffset(card + 28, 6)
		s.Balloon.Size = UDim2.new(1, -(card + 34), 0, 88)
		s.Compare.Position = UDim2.fromOffset(card + 24, 108)
		s.Compare.Size = UDim2.new(1, -(card + 24), 1, -(108 + bar))
	end
	page.Visible = true
	if s.Tab then
		scrollTo(s)
	end
end

-- A porta de aço cobre a loja (só o painel, do cabeçalho para baixo), bate e sobe. Tocar em qualquer lugar pula.
local function shutter(s: any)
	local panel = s.Shell.Panel
	local duration = if firstTime then S.DoorFirst else S.DoorNext
	local slam = if firstTime then 0.14 else 0
	firstTime = false
	if UI.lessMotion() then
		s.Intro = false
		return
	end
	local cover = UI.create("TextButton", {
		Name = "Skip",
		Text = "",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Selectable = false,
		ZIndex = 20,
		Parent = panel.Parent,
	})
	-- para dentro da borda redonda do painel: a porta é reta e o canto dela apareceria
	local frame = clear(panel, "Door", UDim2.fromOffset(6, P.HeaderH), UDim2.new(1, -12, 1, -(P.HeaderH + 6)), 20)
	frame.ClipsDescendants = true
	local door = UI.create("Frame", { Name = "Steel", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.Ink, BorderSizePixel = 0, ZIndex = 20, Parent = frame })
	local slats = 11
	for i = 1, slats do
		UI.create("Frame", {
			Name = "Slat",
			Position = UDim2.fromScale(0, (i - 1) / slats),
			Size = UDim2.new(1, 0, 1 / slats, -3),
			BackgroundColor3 = if i == slats then C.Action else C.Before,
			BorderSizePixel = 0,
			ZIndex = 21,
			Parent = door,
		}, { UI.shine() })
	end
	headline(door, "Sign", UDim2.fromScale(0.15, 0.3), UDim2.fromScale(0.7, 0.34), { Text = T("SHOP_TITLE"), TextColor3 = C.Action, Rotation = -4, ZIndex = 22 })

	local function reveal()
		if s.Intro then
			s.Intro = false
			cover:Destroy()
			frame:Destroy()
			UI.popIn(s.Card)
		end
	end
	cover.Activated:Connect(reveal)
	door.Position = UDim2.fromScale(0, if slam > 0 then -0.06 else 0)
	TweenService:Create(door, TweenInfo.new(slam, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new() }):Play()
	task.delay(slam, function()
		if state ~= s or not s.Intro then
			return
		end
		UISound.Play("ShutterUp")
		local up = TweenService:Create(door, TweenInfo.new(duration - slam, Enum.EasingStyle.Quart, Enum.EasingDirection.InOut), {
			Position = UDim2.fromScale(0, -1.02),
		})
		up.Completed:Once(reveal)
		up:Play()
	end)
end

function JunkShop.Close()
	if state then
		state.Shell.Close()
	end
end

function JunkShop.Update(snapshot: any)
	latest = snapshot
	if state then
		refresh(false)
	end
end

function JunkShop.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot

	local s: any = { Entries = {}, Tabs = {}, TabTexts = {}, Intro = true }
	local shell = PanelKit.Shell({
		Name = "JunkShop",
		Width = S.W,
		Height = S.H,
		TallHeight = S.TallH,
		Title = T("SHOP_TITLE"),
		TitleWidth = 250,
		HeaderColor = C.Action,
		OnClose = function()
			if state == s then
				state = nil
			end
		end,
	})
	s.Shell = shell
	state = s

	-- carteira e Peças no cabeçalho, ao lado do X
	local chipY = (P.HeaderH - S.ChipH) / 2 - 2
	local right = P.CloseSize + 24
	s.Wallet = PanelKit.Chip(shell.Header, {
		Name = "WalletChip",
		Position = UDim2.new(1, -(right + S.WalletW), 0, chipY),
		Size = UDim2.fromOffset(S.WalletW, S.ChipH),
		BackgroundColor3 = C.Track,
		ZIndex = 5,
	})
	s.Wallet.TextColor3 = C.Gain
	s.Wallet.TextXAlignment = Enum.TextXAlignment.Center
	s.Parts = PanelKit.Chip(shell.Header, {
		Name = "PartsChip",
		Position = UDim2.new(1, -(right + S.WalletW + 10 + S.ChipW), 0, chipY),
		Size = UDim2.fromOffset(S.ChipW, S.ChipH),
		BackgroundColor3 = C.Track,
		ZIndex = 5,
	}, nil, AssetIds.pecas, T("SHOP_ICON_Parts"))
	for _, label in { s.Wallet, s.Parts } do
		label.Font = UI.NumberFont
	end

	for i, tab in TABS do
		local b, caption = UI.button({
			Name = "Tab" .. i,
			Position = UDim2.new((i - 1) / #TABS, (i - 1) * S.TabGap / #TABS, 0, 0),
			Size = UDim2.new(1 / #TABS, -S.TabGap * (#TABS - 1) / #TABS, 0, S.TabH),
			BackgroundColor3 = C.Picked,
			Skin = "aba",
			ZIndex = 4,
			Parent = shell.Body,
		}, T(tab.Tab), function()
			selectTab(s, i)
		end);
		(caption:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
		s.TabTexts[i] = caption
		b:SetAttribute("PressSound", "UiTab")
		s.Tabs[i] = b
	end
	local page = clear(shell.Body, "Page", UDim2.fromOffset(0, S.TabH + S.TabGap), UDim2.new(1, 0, 1, -(S.TabH + S.TabGap)))
	s.ListLayout = UI.create("UIListLayout", { Padding = UDim.new(0, S.RowGap), SortOrder = Enum.SortOrder.LayoutOrder })
	s.List = PanelKit.Scroller({ Name = "Items", ZIndex = 3, Parent = page }, {
		s.ListLayout,
		UI.create("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingLeft = UDim.new(0, 6), PaddingBottom = UDim.new(0, 8) }),
	})
	-- o palco: fundo de oficina (a imagem, quando existir; senão engrenagens apagadas), cartão, fala, comparação e recibo
	local show = UI.create("Frame", { Name = "Show", BackgroundColor3 = C.NightRow, ClipsDescendants = true, ZIndex = 3, Parent = page }, { UI.corner(18) })
	s.Show = show
	if (AssetIds.oficina or "") ~= "" then
		UI.create("ImageLabel", {
			Name = "Workshop",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Image = AssetIds.oficina,
			ScaleType = Enum.ScaleType.Crop,
			ZIndex = 3,
			Parent = show,
		}, { UI.corner(18) })
	else
		for i, gear in { { 0.98, 0.1, 300 }, { 0.52, 0.62, 220 }, { 0.8, 0.66, 170 } } do
			UI.icon({
				Name = "Gear" .. i,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(gear[1], gear[2]),
				Size = UDim2.fromOffset(gear[3], gear[3]),
				ImageColor3 = C.Ink,
				ImageTransparency = 0.55,
				ZIndex = 3,
				Parent = show,
			}, AssetIds.pecas, "")
		end
	end
	buildCard(s, show)
	buildCompare(s, show)
	buildBar(s, show)
	selectTab(s, 1)
	layout(s, page)
	shell.Panel:GetPropertyChangedSignal("Size"):Connect(function()
		layout(s, page)
	end)
	shutter(s)

	-- longe do balcão o painel fecha sozinho
	task.spawn(function()
		while state == s do
			task.wait(P.CheckEvery)
			if state == s and not nearShop() then
				shell.Close()
			end
		end
	end)
end

-- O servidor não faz nada no Triggered do balcão: a tela abre o painel
-- onTriggered (opcional): quem decide abrir (o ClientMain cuida do State que ainda não chegou)
function JunkShop.Start(onTriggered: (() -> ())?)
	local me = Players.LocalPlayer
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		if who ~= me or prompt:GetAttribute("ObjectKey") ~= "PROMPT_JUNKSHOP" then
			return
		end
		local parent = prompt.Parent
		if parent and parent:IsA("Attachment") then
			cachedPoint = parent
		end
		if onTriggered then
			onTriggered()
		else
			JunkShop.Open(latest)
		end
	end)
end

return JunkShop
