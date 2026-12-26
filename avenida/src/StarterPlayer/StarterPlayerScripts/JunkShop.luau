--[[
	JunkShop (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O Ferro-Velho: um galpão (Toy, "galpao") com as peças penduradas na parede furada, cada uma com a etiqueta do preço, e quatro abas embaixo
	(Armas, Pistões, Decodificadores, Fuga). À direita, a peça escolhida em 3D (arrastar gira), as barras dela, com um risco onde está a arma
	em uso, o que falta e o botão com o preço.
	Na primeira vez da sessão a porta de aço bate e sobe; tocar em qualquer lugar pula.
	  JunkShop.Start()           - liga o ProximityPrompt do balcão (o servidor não faz nada no Triggered: a tela abre o painel)
	  JunkShop.Open(snapshot)    - abre; fecha sozinho se o jogador passar de Config.Economy.ShopRadius do balcão
	  JunkShop.Update(snapshot)  - chamado a cada State: recalcula preços e botões
	  JunkShop.Close()
	Os textos e a comparação vêm do Shared/ShopView (testado no Lune); a compra só passa pelo PanelKit.Buy.
	ARMAS RARAS (Shared/ArmRules): do lado da arma escolhida ficam os visuais dela em bolinhas. O que já é da pessoa, tocou, vestiu (de graça, Remotes.Arms); o que
	falta aparece grande, com o lugar de onde sai e quantas entregas faltam para a certeza.
	A lógica da porta, do arrasto e do fechamento veio do lote do Codex, testada por ele no Studio.
	A cena de entrar e o gambá (JunkScene) se ligam por dois ganchos, e sem eles a loja é a de sempre:
	  JunkShop.Entrance(abrir)   - apertaram E no balcão: passa a cena e chama abrir()
	  JunkShop.Watch(o quê, s, id?) - "Open" (devolve true quando a cena já fez a vez da porta de aço), "Pick", "Bought", "Short" e "Closed"
]]
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmRules = require(Shared:WaitForChild("ArmRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local WeaponBuilder = require(Shared:WaitForChild("WeaponBuilder"))

local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local C = UI.Colors
local P = Config.UI.Panel
local S = P.Shop
local T = Locale.T
local LEFT, RIGHT = Enum.TextXAlignment.Left, Enum.TextXAlignment.Right

local JunkShop = {}
JunkShop.Entrance = nil :: ((open: () -> ()) -> ())?
JunkShop.Watch = nil :: ((what: string, s: any, id: string?) -> boolean?)?

local function tell(what: string, s: any, id: string?): boolean
	local watch = JunkShop.Watch
	if not watch then
		return false
	end
	local ok, done = pcall(watch, what, s, id)
	if not ok then
		warn("[JunkShop] a cena falhou:", done)
	end
	return ok and done == true
end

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
local TAB_ICONS = { "taco_madeira", "pistao_aco", "decod_raro", "fumaca" }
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

-- o visual raro que a peça grande mostra: o que ele foi olhar (Peek) ou o que a arma está usando; nil = a cara de sempre
local function shownLook(s: any): any?
	return if TABS[s.Tab].Kind == "Weapon" then s.Peek or ArmRules.Worn(latest.Arms, s.Id) else nil
end

local function tint(rarity: string): Color3
	return Color3.fromRGB(table.unpack(Config.Loot.Glow[rarity]))
end

---------------------------------------------------------------------
-- A peça grande, à direita
---------------------------------------------------------------------
local function showItem(s: any)
	if s.Item then
		s.Item:Destroy()
	end
	local tab, id = TABS[s.Tab], s.Id
	local item: GuiObject
	local look = shownLook(s)
	s.Title.Text = UI.upper(if look then T("ARM_" .. look.Id) else tab.Name(id))
	s.Title.TextColor3 = if look then tint(look.Rarity) else C.Action
	if tab.Kind == "Weapon" and id ~= "Soco" then
		item = PanelKit.Stage(s.Stage, WeaponBuilder.Weapon(id, if look then look.Model else nil), S.Spin)
	else
		item = UI.icon({ Name = "ItemIcon", Size = UDim2.fromScale(1, 1), ZIndex = 6, Parent = s.Stage }, AssetIds[tab.Icons[id]], tab.Name(id))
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
-- Números: as barras, a etiqueta de cada peça, o preço e o botão
---------------------------------------------------------------------
local MINE = Color3.fromHex("#1FA544") -- o "SEU" na etiqueta
local BAR_COLORS = { Color3.fromHex("#FF8A1F"), Color3.fromHex("#4FE266"), Color3.fromHex("#FFC927") }

local function owned(tab: any, id: string): number
	if tab.Kind == "Escape" then
		return PurchaseRules.EscapeCount(latest, id)
	end
	return (latest[tab.Own] or {})[id] or 0
end

-- arma: dano, alcance e espera, com um risco onde está a arma em uso. O resto: uma barra (os pontos, ou quantos ele tem) e o que a peça faz
local function refreshBars(s: any, animate: boolean)
	local tab, id = TABS[s.Tab], s.Id
	local seconds = if animate then S.Bars else nil
	local peek = s.Peek
	local weapon = tab.Kind == "Weapon" and not peek
	s.Say.Visible = not weapon
	if peek then -- o visual que falta: de onde sai e quanto já andou
		local have, need = ArmRules.Clean(latest.Arms).Miss[peek.Id] or 0, Config.RareArms.Odds[peek.Rarity].Sure
		local row = s.Rows[1]
		row.Name.Text = UI.upper(T("ARM_TRIES"))
		row.Value.Text, row.Value.TextColor3 = have .. "/" .. need, C.White
		row.Mark.Visible = false
		row.Fill(have / need, tint(peek.Rarity), seconds)
		s.Rows[2].Frame.Visible, s.Rows[3].Frame.Visible = false, false
		s.Say.Text = T("ARM_FROM", { shop = T("SHOP_" .. peek.Shop), n = need })
		return
	end
	if weapon then
		for i, r in ShopView.Compare(latest, inUse(), id) do
			local row = s.Rows[i]
			row.Frame.Visible = true
			row.Name.Text = UI.upper(T(r.Key))
			row.Value.Text = decimal(r.New) .. (if r.Key == "SHOP_ROW_WAIT" then "s" else "")
			row.Value.TextColor3 = if r.Better > 0 then C.Gain elseif r.Better < 0 then C.Orange else C.White
			row.Fill(r.FillNew, BAR_COLORS[i], seconds)
			row.Mark.Visible = r.Better ~= 0
			row.Mark.Position = UDim2.fromScale(math.clamp(r.FillNow, 0.02, 0.98), 0.5)
		end
		return
	end
	local bag = tab.Kind == "Escape"
	local best = if bag then tab.Defs[id].Max or 1 else 0
	for _, other in if bag then {} else tab.Ids do
		best = math.max(best, tab.Defs[other].Points)
	end
	local points = if bag then owned(tab, id) else tab.Defs[id].Points
	local row = s.Rows[1]
	row.Name.Text = UI.upper(T(tab.Points))
	row.Value.Text = if bag then T("ESCAPE_COUNT", { n = points, max = best }) else tostring(points)
	row.Value.TextColor3 = C.White
	row.Mark.Visible = false
	row.Fill(points / best, BAR_COLORS[2], seconds)
	s.Rows[2].Frame.Visible, s.Rows[3].Frame.Visible = false, false
	s.Say.Text = if tab.Say then T(tab.Say) else T("SHOP_SAY_" .. id)
end

local function refreshCell(s: any, id: string)
	local tab, cell = TABS[s.Tab], s.Entries[id]
	local note, color, missing, star = "", C.Ink, false, 0
	if tab.Kind == "Weapon" then
		star = latest.Weapons[id] or 0
		if star > 0 then
			note, color = UI.upper(T("SHOP_OWNED")), MINE
		else
			note = PanelKit.Money(Config.Weapons[id].Price)
			missing = Config.Weapons[id].Blueprint == true and not latest.Blueprints[id] -- falta a Planta: só a sombra da arma
		end
	elseif tab.Kind == "Escape" and owned(tab, id) >= (tab.Defs[id].Max or 1) then
		note, color = if tab.Defs[id].Max then T("ESCAPE_COUNT", { n = owned(tab, id), max = tab.Defs[id].Max }) else UI.upper(T("SHOP_OWNED")), MINE
	else
		local price = tab.Defs[id].Price
		note = if price then PanelKit.Money(price) else UI.upper(T("SHOP_HEIST_TAG"))
	end
	cell.Note.Text, cell.Note.TextColor3 = note, color
	cell.Icon.ImageColor3, cell.Icon.ImageTransparency = if missing then C.Ink else C.White, if missing then 0.5 else 0
	if tab.Kind == "Weapon" then
		local worn = ArmRules.Worn(latest.Arms, id)
		cell.Icon.Image = ArmRules.Picture(AssetIds, if worn then worn.Id else nil, tab.Icons[id])
	end
	for i, one in cell.Stars do
		one.Visible = i <= star
	end
	cell.Glow.Visible = id == s.Id
end

-- as bolinhas dos visuais da arma escolhida: a de sempre e as raras. A que ele usa tem o anel de ouro; a que falta fica na sombra
local function refreshLooks(s: any)
	local arms = ArmRules.Clean(latest.Arms)
	for _, chip in s.Chips do
		local def = chip.Def
		local own = def == nil or arms.Own[def.Id] == true
		local on = if def then arms.On[def.Weapon] == def.Id else arms.On[s.Id] == nil
		chip.Ring.Color = if on then C.Action elseif s.Peek and s.Peek == def then C.White else C.Ink
		chip.Icon.ImageColor3, chip.Icon.ImageTransparency = if own then C.White else C.Ink, if own then 0 else 0.35
		chip.Lock.Visible = not own
	end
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
		refreshCell(s, key)
	end
	refreshBars(s, animate)

	refreshLooks(s)
	if s.Peek then
		PanelKit.Style(s.Buy, s.BuyText, "gray", UI.upper(T("SHOP_ONLY_HEIST")))
		s.Left.Text, s.Left.TextColor3 = UI.upper(T("ARM_LOOK_" .. s.Peek.Rarity)), tint(s.Peek.Rarity)
		s.CostParts.Visible = false
		return
	end
	-- o botão é o preço; a linha de cima diz o que ele compra ou o que ainda falta
	local view = ShopView.Button(snap, tab.Kind, id)
	local args = table.clone(view.Args)
	if args.amount then
		args.amount = PanelKit.Full(args.amount)
	end
	local reason = UI.upper(T(view.Key, args))
	local priced = view.Money > 0
	PanelKit.Style(s.Buy, s.BuyText, if view.Ok then "green" else "gray", if priced then money(view.Money) else reason)
	s.Left.Text = if not priced then "" elseif view.Note then reason .. " + " .. UI.upper(T("SHOP_BLUEPRINT")) else reason
	s.Left.TextColor3 = if view.Ok then C.White else C.Orange
	s.CostParts.Visible = priced and view.Parts > 0
	s.CostPartsText.Text = tostring(view.Parts)
end

-- tocou numa bolinha: o que é dele veste na hora; o que falta só aparece. Um pedido por vez
local asking = false
local function pickLook(s: any, def: any?, chip: any)
	local weapon = s.Id
	local arms = ArmRules.Clean(latest.Arms)
	if def and not arms.Own[def.Id] then
		s.Peek = def
	elseif arms.On[weapon] == (if def then def.Id else nil) then
		if not s.Peek then
			return -- já está com ela, e olhando para ela
		end
		s.Peek = nil
	elseif asking then
		return
	else
		asking = true
		local id = if def then def.Id else ""
		local called, ok = pcall(function()
			return (ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Arms", 10) :: any):InvokeServer(weapon, id)
		end)
		asking = false
		if not called or ok ~= true then
			PanelKit.Toast("BUY_ERROR", "bad")
			UI.shake(chip.Button)
			return
		end
		ArmRules.Wear(arms, weapon, id)
		latest.Arms = arms -- o State confirma logo depois
		if state ~= s or s.Id ~= weapon then
			return -- fechou ou foi olhar outra com o pedido no ar
		end
		s.Peek = nil
	end
	showItem(s)
	refresh(true)
	UI.popIn(chip.Icon)
end

local function buildLooks(s: any, id: string)
	for _, chip in s.Chips do
		chip.Button:Destroy()
	end
	s.Chips = {}
	local list = if TABS[s.Tab].Kind == "Weapon" and Config.RareArms.On then ArmRules.Of(id) else {}
	for i = 0, if #list > 0 then #list else -1 do
		local def = list[i]
		local chip: any = { Def = def }
		local side = if def then 1 else 0 -- a de sempre à esquerda da arma; as raras à direita, uma embaixo da outra
		local button, caption = UI.bare({
			Name = "Look" .. i, AnchorPoint = Vector2.new(side, 0), Position = UDim2.new(side, 0, 0, S.LookTop + math.max(0, i - 1) * (S.LookSize + S.LookGap)), Size = UDim2.fromOffset(S.LookSize, S.LookSize),
			Radius = S.LookSize // 2, ZIndex = 8, Parent = s.Card,
		}, "", function()
			pickLook(s, def, chip)
		end)
		button:SetAttribute("PressSound", "UiEquip")
		caption:Destroy()
		local ring = UI.border(C.Ink, 4)
		UI.create("Frame", { Name = "Plate", Position = UDim2.fromOffset(3, 3), Size = UDim2.new(1, -6, 1, -6), BackgroundColor3 = if def then tint(def.Rarity) else C.Paper, Skin = false, ZIndex = 8, Parent = button }, { UI.corner(S.LookSize), ring })
		chip.Button, chip.Ring = button, ring
		chip.Icon = PanelKit.Sticker(button, "Icon", TABS[s.Tab].Icons[id], UDim2.fromScale(0.5, 0.5), S.LookSize - 8, 9, -6)
		chip.Icon.Image = ArmRules.Picture(AssetIds, if def then def.Id else nil, TABS[s.Tab].Icons[id])
		chip.Lock = PanelKit.Sticker(button, "Lock", "kit_i_cadeado", UDim2.new(1, -9, 1, -9), 26, 10)
		s.Chips[i + 1] = chip
	end
end

local function choose(s: any, id: string)
	if s.Id == id then
		return
	end
	s.Id, s.Peek = id, nil
	s.Stamp.Visible = false
	s.Buy.NextSelectionLeft = s.Entries[id].Button
	buildLooks(s, id)
	showItem(s)
	refresh(true)
	tell("Pick", s, id)
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------
-- uma peça pendurada na parede furada: o gancho, o desenho e a etiqueta do preço
local function buildCell(s: any, order: number, id: string)
	local tab = TABS[s.Tab]
	local button, caption = UI.bare({ Name = id, Radius = 22, ZIndex = 4, Parent = s.List }, "", function()
		choose(s, id)
	end)
	button:SetAttribute("PressSound", "UiEquip")
	caption:Destroy()
	local glow = UI.create("Frame", { Name = "Glow", Position = UDim2.fromOffset(4, 6), Size = UDim2.new(1, -8, 1, -12), BackgroundColor3 = C.White, BackgroundTransparency = 0.62, Skin = false, Visible = false, ZIndex = 4, Parent = button }, {
		UI.corner(22), UI.border(C.Ink, 8),
	})
	UI.create("Frame", { Name = "Gold", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Skin = false, ZIndex = 4, Parent = glow }, { UI.corner(22), UI.border(C.Action, 4.5) })
	UI.create("Frame", { Name = "Hook", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 6), Size = UDim2.fromOffset(11, 24), BackgroundColor3 = Color3.fromHex("#DCE4F2"), Skin = false, ZIndex = 5, Parent = button }, { UI.corner(6), UI.border(C.Ink, 2.5) })
	local icon = UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.fromScale(0.86, 0.74), ZIndex = 6, Parent = button,
	}, AssetIds[tab.Icons[id]], string.sub(tab.Name(id), 1, 2)) :: any
	local tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -8), Size = UDim2.fromOffset(S.TagW, S.TagH), Rotation = ({ -5, 4, -3, 5 })[(order - 1) % 4 + 1], BackgroundTransparency = 1, ZIndex = 7, Parent = button })
	Toy.Slice(tag, "Art", "etiqueta", { ZIndex = 7 }, S.TagH / 48)
	local note = UI.label({ Name = "Text", Position = UDim2.new(0.26, 0, 0, 7), Size = UDim2.new(0.68, 0, 1, -14), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tag })
	local stars = {}
	for i = 1, Config.Stars.MaxTest do
		stars[i] = Toy.Image(button, "Star" .. i, "kit_i_estrela", { Image = AssetIds.kit_i_estrela or "", Position = UDim2.new(1, -34 - (i - 1) * 21, 0, 10), Size = UDim2.fromOffset(26, 26), Rotation = 8, ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 8 })
	end
	s.Entries[id] = { Button = button, Icon = icon, Note = note, Stars = stars, Glow = glow }
	return button
end

-- sete armas: duas fileiras de quatro; três peças: uma fileira só, maiores
local function placeCells(s: any)
	local ids = TABS[s.Tab].Ids
	local many = #ids > 4
	local cols, lines = if many then 4 else #ids, if many then 2 else 1
	local w, h = s.List.Size.X.Offset / cols, s.List.Size.Y.Offset / lines
	local tall = math.min(h, w * 1.25)
	for i, id in ids do
		local button = s.Entries[id].Button
		button.Size = UDim2.fromOffset(math.floor(w), math.floor(tall))
		button.Position = UDim2.fromOffset(math.floor((i - 1) % cols * w), math.floor((i - 1) // cols * h + (h - tall) / 2))
	end
end

local function selectTab(s: any, index: number)
	if s.Tab == index then
		return
	end
	s.Tab, s.Id = index, nil
	for i, b in s.Tabs do
		b.BackgroundColor3 = if i == index then C.Action else C.Blue
	end
	for _, entry in s.Entries do
		entry.Button:Destroy()
	end
	s.Entries = {}
	local tab = TABS[index]
	local first = if index == 1 then ShopView.First(latest) else tab.Ids[1]
	-- o controle anda pelas peças; da última da fileira vai para o botão de comprar, e de baixo para as abas
	for i, id in tab.Ids do
		local button = buildCell(s, i, id)
		button.NextSelectionDown = if i + 4 > #tab.Ids then s.Tabs[index] else nil
		if i % 4 == 0 or i == #tab.Ids then
			button.NextSelectionRight = s.Buy
		end
	end
	placeCells(s)
	choose(s, first)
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

-- a coluna da direita: a carteira, a peça grande, o nome, as barras, o que falta e o botão
local function buildCard(s: any, host: Instance)
	local card = UI.create("Frame", { Name = "Card", BackgroundTransparency = 1, ZIndex = 4, Parent = host })
	s.Card = card
	local function label(name: string, position: UDim2, size: UDim2, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.Font, props.Text, props.ZIndex, props.Parent = name, position, size, UI.TitleFont, props.Text or "", props.ZIndex or 7, props.Parent or card
		return UI.label(props)
	end
	-- a carteira e as Peças, sem caixa
	local wallet = clear(card, "WalletChip", UDim2.fromScale(0.34, 0), UDim2.new(0.66, 0, 0, S.ChipH), 7)
	s.Wallet = label("Value", UDim2.new(), UDim2.fromScale(1, 1), { TextColor3 = C.Gain, StrokeThickness = 3.5, TextXAlignment = RIGHT, Parent = wallet })
	local parts = clear(card, "PartsChip", UDim2.new(), UDim2.new(0.34, 0, 0, S.ChipH), 7)
	UI.icon({ Name = "Icon", Size = UDim2.fromOffset(S.ChipH + 6, S.ChipH + 6), Position = UDim2.fromOffset(0, -3), ZIndex = 7, Parent = parts }, AssetIds.pecas, T("SHOP_ICON_Parts"))
	s.Parts = label("Value", UDim2.fromOffset(S.ChipH + 10, 2), UDim2.new(1, -S.ChipH - 10, 1, -4), { StrokeThickness = 3, TextXAlignment = LEFT, Parent = parts })

	-- botão transparente: o fim do arrasto para aqui e não chega ao fundo, que fecharia a loja
	s.Stage = UI.create("TextButton", { Name = "Stage", Text = "", Selectable = false, AutoButtonColor = false, BackgroundTransparency = 1, ZIndex = 5, Parent = card })
	s.Stamp = label("Stamp", UDim2.fromScale(0.5, 0.45), UDim2.fromScale(0.94, 0.4), { AnchorPoint = Vector2.new(0.5, 0.5), Rotation = -12, TextColor3 = C.Gain, StrokeThickness = 5, Visible = false, ZIndex = 9, Parent = s.Stage })
	local foot = S.BuyH + 4 -- tudo daqui para baixo se conta do pé da coluna
	s.Title = label("Title", UDim2.new(0, 0, 1, -foot - 24 - 3 * S.BarStep - 38), UDim2.new(1, 0, 0, 34), { TextColor3 = C.Action, StrokeThickness = 4 })
	s.Rows = {}
	for i = 1, 3 do
		local frame = clear(card, "Row" .. i, UDim2.new(0, 0, 1, -foot - 24 - (4 - i) * S.BarStep), UDim2.new(1, 0, 0, S.BarStep), 6)
		local name = label("Name", UDim2.fromOffset(0, 2), UDim2.new(0.3, 0, 1, -4), { StrokeThickness = 3, TextXAlignment = LEFT, Parent = frame })
		local value = label("Value", UDim2.new(0.83, 0, 0, 1), UDim2.new(0.17, 0, 1, -2), { StrokeThickness = 3, TextXAlignment = RIGHT, Parent = frame })
		local tube, fill = Toy.Tube(frame, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0.32, 0.5), Size = UDim2.new(0.5, 0, 0, S.TubeH), ZIndex = 6 }, BAR_COLORS[i])
		-- onde está a arma em uso
		local mark = UI.create("Frame", { Name = "Before", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.new(0, 5, 1, 8), BackgroundColor3 = C.White, Skin = false, Visible = false, ZIndex = 9, Parent = (tube :: any).Room }, { UI.corner(3), UI.border(C.Ink, 2) })
		s.Rows[i] = { Frame = frame, Name = name, Value = value, Fill = fill, Mark = mark }
	end
	s.Say = label("Say", UDim2.new(0, 0, 1, -foot - 22 - 2 * S.BarStep), UDim2.new(1, 0, 0, 2 * S.BarStep - 2), { StrokeThickness = 2.5, TextWrapped = true, Visible = false })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(25 * math.max(1, UI.currentScale())), Parent = s.Say })
	s.Left = label("Left", UDim2.new(0, 0, 1, -foot - 23), UDim2.new(1, 0, 0, 23), { StrokeThickness = 3 })
	local buy: TextButton, buyText: TextLabel
	buy, buyText = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, -8, 0, S.BuyH), BackgroundColor3 = C.Off, ZIndex = 6, Parent = card,
	}, "", function()
		local id, tab = s.Id, TABS[s.Tab]
		if s.Peek then
			UI.shake(buy) -- não se vende: só roubando naquele lugar
			return
		end
		local view = ShopView.Button(latest, tab.Kind, id)
		local star = if tab.Kind == "Weapon" then (latest.Weapons[id] or 0) + 1 else 1
		local bought = PanelKit.Buy(buy, view.Kind, id, latest)
		if bought and state == s and s.Id == id then
			stamp(s, star)
		end
		if bought or not view.Ok then
			tell(if bought then "Bought" else "Short", s, id)
		end
	end)
	s.Buy, s.BuyText = buy, buyText
	-- as Peças que a estrela gasta, numa bolinha na quina do botão
	s.CostParts = UI.create("Frame", { Name = "CostParts", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 2, 0, 2), Size = UDim2.fromOffset(74, 36), BackgroundColor3 = C.Paper, Skin = false, Visible = false, ZIndex = 9, Parent = buy }, { UI.corner(18), UI.border(C.Ink, 3) })
	UI.icon({ Name = "Icon", Position = UDim2.fromOffset(4, 2), Size = UDim2.fromOffset(32, 32), ZIndex = 9, Parent = s.CostParts }, AssetIds.pecas, T("SHOP_ICON_Parts"))
	s.CostPartsText = label("Text", UDim2.fromOffset(38, 5), UDim2.new(1, -44, 1, -10), { TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = s.CostParts })
end

-- deitado: a parede de peças à esquerda e a escolhida à direita; em pé: a escolhida em cima e a parede embaixo. As abas ficam no pé da parede
local function layout(s: any)
	local wide, high = s.Shell.Room()
	local narrow = s.Shell.Panel.Size.X.Offset < S.NarrowW
	local wallW = if narrow then wide else wide - S.CardW - S.Gap
	local wallY = if narrow then S.CardTall + S.Gap else 0
	local wallH = high - wallY - S.TabH - 12 -- o desenho da aba passa por cima dela
	s.List.Position, s.List.Size = UDim2.fromOffset(0, wallY), UDim2.fromOffset(wallW, wallH)
	s.Card.Position = if narrow then UDim2.fromOffset(wide * 0.08, 0) else UDim2.fromOffset(wide - S.CardW, 2)
	s.Card.Size = if narrow then UDim2.fromOffset(wide * 0.84, S.CardTall) else UDim2.fromOffset(S.CardW, high + S.Sink - 2)
	-- a peça começa atrás da carteira: os números ficam nos cantos e ela no meio
	s.Stage.Position = UDim2.fromOffset(0, 8)
	s.Stage.Size = UDim2.new(1, 0, 1, -8 - (S.BuyH + 4 + 24 + 3 * S.BarStep + 14)) -- o pé dela fica atrás do nome
	local tabW = math.min(S.TabW, (wallW - 3 * S.TabGap) / 4)
	local left = (wallW - 4 * tabW - 3 * S.TabGap) / 2
	for i, b in s.Tabs do
		b.Position, b.Size = UDim2.fromOffset(math.floor(left + (i - 1) * (tabW + S.TabGap)), high - S.TabH + S.Sink), UDim2.fromOffset(math.floor(tabW), S.TabH)
	end
	if s.Tab then
		placeCells(s)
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
	local frame = clear(panel, "Door", UDim2.fromScale(0.035, 0.2), UDim2.fromScale(0.93, 0.74), 20)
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
		if state.Peek and ArmRules.Clean(latest.Arms).Own[state.Peek.Id] then
			state.Peek = nil
			showItem(state)
		end
		refresh(false)
	end
end

function JunkShop.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot

	local s: any = { Entries = {}, Tabs = {}, Chips = {}, Intro = true }
	local shell = PanelKit.Shell({
		Name = "JunkShop",
		Width = S.W,
		Height = S.H,
		TallHeight = S.TallH,
		Title = T("SHOP_TITLE"),
		Theme = "galpao",
		OnClose = function()
			if state == s then
				state = nil
			end
			tell("Closed", s)
		end,
	})
	s.Shell = shell
	state = s
	s.Intro = not tell("Open", s)

	-- a parede de peças: tudo cabe, sem rolagem
	s.List = clear(shell.Body, "Items", UDim2.new(), UDim2.new(), 4)
	buildCard(s, shell.Body)
	for i, tab in TABS do
		local b, caption = UI.button({ Name = "Tab" .. i, BackgroundColor3 = C.Blue, ZIndex = 5, Parent = shell.Body }, UI.upper(T(tab.Tab)), function()
			selectTab(s, i)
		end)
		-- o desenho sai por cima da aba e o nome fica embaixo dele
		if AssetIds[TAB_ICONS[i]] then
			PanelKit.Sticker(b, "Icon", TAB_ICONS[i], UDim2.new(0.5, 0, 0, 10), S.TabIcon, 6)
			caption.Position, caption.Size, caption.ZIndex = UDim2.new(0, 4, 1, -34), UDim2.new(1, -8, 0, 24), 7
		end
		b:SetAttribute("PressSound", "UiTab")
		s.Tabs[i] = b
	end
	layout(s)
	selectTab(s, 1)
	shell.Fitted.Event:Connect(function()
		layout(s)
	end)
	if s.Intro then
		shutter(s)
	else
		firstTime = false -- a cena já entrou na loja
	end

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
		local open = onTriggered or function()
			JunkShop.Open(latest)
		end
		if JunkShop.Entrance then
			JunkShop.Entrance(open)
		else
			open()
		end
	end)
end

return JunkShop
