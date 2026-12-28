--[[
	JunkShop (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O Ferro-Velho: a janela é o ônibus da praça, com as rodas e o para-choque no pé e o bagageiro nas quatro abas (Armas, Pistões, Decodificadores,
	Fuga). As peças ficam em cartões da cor de cada uma, penduradas num gancho (balançam quando a pessoa toca) e com a etiqueta do preço; os
	pistões, os decodificadores e a fuga dizem também quantos a pessoa tem. À direita, o ímã do guindaste traz a escolhida em 3D (arrastar gira);
	embaixo dela, as barras, com um risco onde está a arma em uso, o que falta e o botão com o preço. A carteira e as Peças ficam na faixa.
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
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local C = UI.Colors
local P = Config.UI.Panel
local S = P.Shop
local T = Locale.T
local LEFT, RIGHT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Right, Enum.TextXAlignment.Center
local MIDDLE = Vector2.new(0.5, 0.5)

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

-- Icons: nomes dos arquivos de avenida/art/icons (chaves de AssetIds). Short: o começo da chave do nome no cartão (as armas só têm o desenho)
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
		Short = "HUD_PIS_",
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
		Short = "HUD_DEC_",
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
		Short = "ESCAPE_",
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

local function place(object: GuiObject, x: number, y: number, w: number, h: number)
	object.Position, object.Size = UDim2.fromOffset(math.floor(x), math.floor(y)), UDim2.fromOffset(math.floor(w), math.floor(h))
end

-- um pedaço liso, sem a roupa do kit: as peças do ônibus e do guindaste
local function block(parent: Instance, name: string, center: UDim2, w: number, h: number, color: string, radius: number, z: number, edge: number?): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(w, h), BackgroundColor3 = Color3.fromHex(color), BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.corner(radius), if edge then UI.border(C.Ink, edge) else nil } :: { Instance })
end

local function shade(parent: Instance, name: string, z: number): Frame
	return UI.create("Frame", { Name = name, BackgroundColor3 = C.Ink, BackgroundTransparency = 0.55, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent }, { UI.corner(12) })
end

local function hue(id: string): Color3
	return Color3.fromHex(S.CardColors[id])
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
	s.Card.BackgroundColor3 = if look then tint(look.Rarity) else hue(id)
	if tab.Kind == "Weapon" and id ~= "Soco" then
		item = PanelKit.Stage(s.Hang, WeaponBuilder.Weapon(id, if look then look.Model else nil), S.Spin)
	else
		-- o desenho cola no ímã pelo ponto em que se pendura; o deitado (pistão, skate) cresce até encher o lugar
		local room, fit = s.Hang.Size, S.Fit[id] or S.Fit.Other
		local grab = fit[4] or fit[1]
		local size = math.floor(math.min((room.X.Offset - 12) / 0.94, (room.Y.Offset - 10) / (fit[2] - grab)))
		item = UI.icon({
			Name = "ItemIcon", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, math.floor(8 - grab * size)), Size = UDim2.fromOffset(size, size), ZIndex = 6, Parent = s.Hang,
		}, AssetIds[tab.Icons[id]], tab.Name(id))
	end
	s.Item = item
	-- o ímã sobe com o cabo vazio e desce com a peça
	s.Crane.Position = UDim2.new()
	if not UI.lessMotion() and not s.Intro then
		s.Crane.Position = UDim2.fromScale(0, -1)
		TweenService:Create(s.Crane, TweenInfo.new(S.Drop, Enum.EasingStyle.Back), { Position = UDim2.new() }):Play()
	end
end

-- a peça da parede balança no gancho
local function sway(swing: GuiObject)
	if not UI.lessMotion() then
		swing.Rotation = S.Sway
		TweenService:Create(swing, TweenInfo.new(0.9, Enum.EasingStyle.Elastic), { Rotation = 0 }):Play()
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
		row.Frame.Visible = true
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
	row.Frame.Visible = not bag or tab.Defs[id].Max ~= nil -- (o skate é um só, para sempre)
	s.Rows[2].Frame.Visible, s.Rows[3].Frame.Visible = false, false
	s.Say.Text = if tab.Say then T(tab.Say) else T("SHOP_SAY_" .. id)
end

-- o nome, a barra e o número dividem a linha: a barra fica com o que os textos deixam. A frase desce até o botão quando não falta nada
local function fitCard(s: any)
	local under, says = s.Left.Position.Y.Offset - 6, s.Rows[if s.Rows[1].Frame.Visible then 2 else 1].Frame.Position.Y.Offset + 2
	if s.Left.Text == "" then
		under = s.Buy.Position.Y.Offset - 10
	end
	s.Under.Size = UDim2.fromOffset(s.Under.Size.X.Offset, under - s.Under.Position.Y.Offset)
	s.Say.Position = UDim2.fromOffset(s.Say.Position.X.Offset, says + math.floor((under - says - s.Say.Size.Y.Offset) / 2))
	local names, values = 0, 0
	for _, row in s.Rows do
		if row.Frame.Visible then
			names, values = math.max(names, Bits.Wide(row.Name.Text, 23)), math.max(values, Bits.Wide(row.Value.Text, 25))
		end
	end
	for _, row in s.Rows do
		row.Name.Size, row.Value.Size = UDim2.fromOffset(names + 6, 23), UDim2.fromOffset(values + 6, 25)
		row.Track.Position, row.Track.Size = UDim2.new(0, names + 13, 0.5, 0), UDim2.fromOffset(row.Frame.Size.X.Offset - names - values - 28, S.TubeH)
	end
end

-- quantos a pessoa tem, no cartão do que se tem mais de um; nil = não conta (arma, skate)
local function count(tab: any, id: string): string?
	if tab.Kind == "Weapon" or (tab.Kind == "Escape" and not tab.Defs[id].Max) then
		return nil
	end
	local n = owned(tab, id)
	return T("SHOP_HAVE", { n = if tab.Kind == "Escape" then T("ESCAPE_COUNT", { n = n, max = tab.Defs[id].Max }) else n })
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
		note, color = UI.upper(T(if tab.Defs[id].Max then "SHOP_FULL" else "SHOP_OWNED")), MINE
	else
		local price = tab.Defs[id].Price
		note = if price then PanelKit.Money(price) else UI.upper(T("SHOP_HEIST_TAG"))
	end
	cell.Note.Text, cell.Note.TextColor3 = note, color
	cell.Tag.Size = UDim2.fromOffset(math.min(cell.Button.Size.X.Offset - 10, math.max(S.TagW, (Bits.Wide(note, S.TagText) + 8) / 0.66)), S.TagH)
	cell.Icon.ImageColor3 = if missing then C.Ink else C.White
	cell.Button.BackgroundColor3 = if missing then Color3.fromHex(Config.UI.Kit.Line) else hue(id)
	cell.Plan.Visible = missing
	local have = count(tab, id)
	if cell.Have and have then
		cell.Have.Text = UI.upper(have)
		cell.Have.TextColor3 = if owned(tab, id) > 0 then C.White else C.Mute
	end
	if tab.Kind == "Weapon" then
		local worn = ArmRules.Worn(latest.Arms, id)
		cell.Icon.Image = ArmRules.Picture(AssetIds, if worn then worn.Id else nil, tab.Icons[id])
	end
	for i, one in cell.Stars do
		one.Visible = i <= star
	end
	cell.Halo.Visible = id == s.Id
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

-- a carteira e as Peças, na faixa, do tamanho do que dizem; o título fica com o que sobra. Dinheiro comprido demais aparece encurtado ($1.2B)
local function cash(s: any, n: number): string
	return if s.Short then PanelKit.Money(n) else money(n)
end

local function placeWallet(s: any)
	local w, high = s.Shell.Panel.Size.X.Offset, S.ChipH
	local y, wallet = Toy.BandY() + Config.UI.Kit.Up - high / 2, latest.Wallet or 0
	s.Short = Bits.Wide(money(wallet), 31) > w * 0.26
	local long, short = Bits.Wide(cash(s, wallet), 31) + 6, Bits.Wide(s.Parts.Text, 28) + 6
	local x = w - P.CloseSize - 30 - long - 24
	place(s.Purse, x, y, long + 24, high)
	place(s.Wallet, 12, (high - 31) / 2, long, 31)
	x -= high + short + 22
	place(s.Gears, x, y, high + short + 12, high)
	place(s.Parts, high + 2, (high - 28) / 2, short, 28)
	local title = s.Shell.Panel.TitlePlate.Title
	title.Size = UDim2.new(0, x - title.Position.X.Offset - 14, title.Size.Y.Scale, title.Size.Y.Offset)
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
		s.Parts.Text = PanelKit.Full(snap.Parts or 0)
		placeWallet(s)
		UI.countTo(s.Wallet, s.Shown or wallet, wallet, Config.UI.Delivery.Count, function(n)
			s.Wallet.Text = cash(s, n)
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
		s.Left.Text, s.Left.TextColor3 = UI.upper(T("ARM_LOOK_" .. s.Peek.Rarity)), C.White
		s.CostParts.Visible, s.BuyText.Size = false, s.BuySize
		fitCard(s)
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
	-- (com o preço no botão verde, "COMPRAR" só aparece nas armas, que não têm a frase que explica a peça)
	s.Left.Text = if not priced or (view.Ok and tab.Kind ~= "Weapon") then "" elseif view.Note then reason .. " + " .. UI.upper(T("SHOP_BLUEPRINT")) else reason
	s.Left.TextColor3 = if view.Ok then C.White else C.Orange
	local parts = priced and view.Parts > 0
	s.CostParts.Visible, s.CostPartsText.Text = parts, tostring(view.Parts)
	s.BuyText.Size = s.BuySize - UDim2.fromOffset(if parts then 90 else 0, 0) -- o preço chega para o lado e as Peças entram no botão
	fitCard(s)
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
			Name = "Look" .. i, AnchorPoint = Vector2.new(side, 0), Position = UDim2.new(side, 10 - 20 * side, 0, S.LookTop + math.max(0, i - 1) * (S.LookSize + S.LookGap)), Size = UDim2.fromOffset(S.LookSize, S.LookSize),
			Radius = S.LookSize // 2, ZIndex = 8, Parent = s.Stage,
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
	sway(s.Entries[id].Swing)
	buildLooks(s, id)
	showItem(s)
	refresh(true)
	tell("Pick", s, id)
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------
local HOOK = 24 -- onde a corda se prende, do alto do cartão

-- uma peça pendurada na parede: o cartão da cor dela, o gancho, o desenho e a etiqueta do preço. Os lugares são do placeCells
local function buildCell(s: any, order: number, id: string)
	local tab = TABS[s.Tab]
	local button = Toy.Card(s.List, { Name = id, ZIndex = 4 }, hue(id), function()
		if s.Id == id then
			sway(s.Entries[id].Swing)
		end
		choose(s, id)
	end)
	button:SetAttribute("PressSound", "UiEquip")
	Toy.Rays(button, 0.22)
	local swing = clear(button, "Swing", UDim2.new(), UDim2.new(), 3) -- o meio dele é o gancho: gira em volta dali
	swing.AnchorPoint = MIDDLE
	local rope = block(swing, "Rope", UDim2.fromScale(0.5, 0.5), 5, 10, "#F0DCA6", 2, 1, 2.5)
	rope.AnchorPoint = Vector2.new(0.5, 0)
	local icon = UI.icon({ Name = "Icon", AnchorPoint = Vector2.new(0.5, 0), ZIndex = 2, Parent = swing }, AssetIds[tab.Icons[id]], string.sub(tab.Name(id), 1, 2)) :: any
	block(button, "Hook", UDim2.new(0.5, 0, 0, HOOK - 8), 12, 28, "#DCE4F2", 6, 4, 3)
	local entry: any = { Button = button, Swing = swing, Rope = rope, Icon = icon, Stars = {} }
	if tab.Short then
		entry.Name = Bits.Text(button, "Name", UI.upper(T(tab.Short .. id)), 32, { 0, 0, 10, 10 }, { TextXAlignment = CENTER, StrokeThickness = 4, ZIndex = 5 })
	end
	if tab.Points and tab.Defs[id].Points then -- a força dela em degraus: um aceso por ponto, dos que a melhor tem
		local best = tab.Defs[tab.Ids[#tab.Ids]].Points
		entry.Power = shade(button, "Power", 4)
		entry.Power.Size = UDim2.fromOffset(best * 30 + 10, 30)
		for i = 1, best do
			local on = i <= tab.Defs[id].Points
			block(entry.Power, "Step" .. i, UDim2.new(0, 20 + (i - 1) * 30, 0.5, 0), 22, 16, if on then "#FFCE22" else "#0A0D1E", 5, 5, 2.5).BackgroundTransparency = if on then 0 else 0.4
		end
	end
	if count(tab, id) then
		entry.Under = shade(button, "Under", 4)
		entry.Have = Bits.Text(button, "Have", "", Bits.Small + 2, { 0, 0, 10, 10 }, { TextXAlignment = CENTER, ZIndex = 5 })
	end
	local tag = UI.create("Frame", { Name = "Tag", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 1, -14), Size = UDim2.fromOffset(S.TagW, S.TagH), Rotation = ({ -4, 3, -3, 4 })[(order - 1) % 4 + 1], BackgroundTransparency = 1, ZIndex = 7, Parent = button })
	Toy.Slice(tag, "Art", "etiqueta", { ZIndex = 7 }, S.TagH / 48)
	entry.Tag = tag
	entry.Note = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0.26, 0.5), Size = UDim2.new(0.68, 0, 0, S.TagText), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tag })
	for i = 1, Config.Stars.MaxTest do
		entry.Stars[i] = PanelKit.Sticker(button, "Star" .. i, "kit_i_estrela", UDim2.new(0, 22, 0, 24 + (i - 1) * 28), 34, 6, -8)
		entry.Stars[i].Visible = false
	end
	entry.Plan = PanelKit.Sticker(button, "Plan", "planta", UDim2.new(1, -26, 0, 30), 56, 6, 10) -- falta achar a Planta dela
	entry.Halo = UI.create("Frame", { Name = "Halo", Position = UDim2.fromOffset(-7, -7), Size = UDim2.new(1, 14, 1, 14), BackgroundTransparency = 1, Skin = false, Visible = false, ZIndex = 2, Parent = button }, { UI.corner(21), UI.border(C.Action, 6) })
	s.Entries[id] = entry
	return button
end

-- sete armas: quatro em cima e as três mais fortes, maiores, embaixo; três peças: uma fileira só, de cartões altos
local function placeCells(s: any)
	local ids = TABS[s.Tab].Ids
	local top = if #ids > 4 then 4 else #ids
	local lines = if #ids > 4 then 2 else 1
	local gapX, gapY = S.CellGap, S.CellGap + 12 -- (a etiqueta passa do pé do cartão)
	local h = (s.List.Size.Y.Offset - gapY * (lines - 1)) / lines
	for i, id in ids do
		local line = if i > top then 2 else 1
		local n = if line == 1 then top else #ids - top
		local w = (s.List.Size.X.Offset - gapX * (n - 1)) / n
		local col = (i - 1) % top
		local cell = s.Entries[id]
		place(cell.Button, col * (w + gapX), (line - 1) * (h + gapY), w, h)
		-- de baixo para cima: a etiqueta, quantos ele tem, o nome; a peça fica com o resto
		local foot = h - 14 - S.TagH / 2 - 8
		if cell.Under then
			place(cell.Under, 12, foot - 38, w - 24, 38)
			place(cell.Have, 16, foot - 38 + (38 - 24) / 2, w - 32, 24)
			foot -= 46
		elseif cell.Name then
			foot -= 4
		end
		if cell.Name then
			local tall = if Bits.Wide(cell.Name.Text, 32) > w - 20 then 56 else 32 -- o nome comprido em duas linhas
			place(cell.Name, 10, foot - tall, w - 20, tall)
			foot -= tall + 4
		end
		if cell.Power then
			foot -= 34
			cell.Power.Position = UDim2.fromOffset(math.floor((w - cell.Power.Size.X.Offset) / 2), math.floor(foot))
			foot -= 6
		end
		-- a figura desce do gancho pela corda; quanto mais lugar, mais corda
		local fit = S.Fit[id] or S.Fit.Other
		local size = math.floor(math.min(w * 0.92, (foot - HOOK) / (fit[2] - fit[1])))
		local drop = math.floor(math.max(0, foot - HOOK - size * (fit[2] - fit[1])) * 0.6 - fit[1] * size)
		cell.Swing.Position = UDim2.fromOffset(math.floor(w / 2), HOOK)
		cell.Swing.Size = UDim2.fromOffset(size, 2 * (drop + size))
		cell.Icon.Position, cell.Icon.Size = UDim2.new(0.5, 0, 0.5, drop), UDim2.fromOffset(size, size)
		cell.Rope.Size = UDim2.fromOffset(5, math.max(4, math.floor(drop + fit[3] * size) + 8))
	end
end

local function selectTab(s: any, index: number)
	if s.Tab == index then
		return
	end
	s.Tab, s.Id = index, nil
	for i, b in s.Tabs do
		b.BackgroundColor3 = if i == index then C.Action else Color3.fromHex(Config.UI.Kit.Line)
	end
	for _, entry in s.Entries do
		entry.Button:Destroy()
	end
	s.Entries = {}
	local tab = TABS[index]
	local first = if index == 1 then ShopView.First(latest) else tab.Ids[1]
	-- o controle anda pelas peças; da última da fileira vai para o botão de comprar, e de baixo para as abas
	local cards = {}
	for i, id in tab.Ids do
		local button = buildCell(s, i, id)
		button.NextSelectionDown = if i + 4 > #tab.Ids then s.Tabs[index] else nil
		if i % 4 == 0 or i == #tab.Ids then
			button.NextSelectionRight = s.Buy
		end
		cards[i] = button
	end
	placeCells(s)
	choose(s, first)
	UI.queue(cards)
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

-- o balcão: o ímã com a peça grande, o nome, as barras, o que falta e o botão. Os lugares são do placeCard
local function buildCard(s: any, host: Instance)
	local card = Toy.Card(host, { Name = "Card", ZIndex = 4 }, C.Blue)
	s.Card = card
	Toy.Rays(card, 0.26)
	local function label(name: string, props: { [string]: any }): TextLabel
		props.Name, props.Font, props.Text, props.ZIndex, props.Parent = name, UI.TitleFont, "", props.ZIndex or 7, props.Parent or card
		return UI.label(props)
	end
	-- botão transparente: o fim do arrasto para aqui e não chega ao fundo, que fecharia a loja
	s.Stage = UI.create("TextButton", { Name = "Stage", Text = "", Selectable = false, AutoButtonColor = false, BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 5, Parent = card })
	s.Crane = clear(s.Stage, "Crane", UDim2.new(), UDim2.fromScale(1, 1), 5)
	s.Hang = clear(s.Crane, "Hang", UDim2.new(), UDim2.new(), 5)
	-- o cabo, a chapa e o ímã: a peça vem grudada nele
	local M = S.Magnet
	block(s.Crane, "Cable", UDim2.new(0.5, 0, 0, 0), 9, 2 * M.Y, "#3A3F55", 3, 6, 3)
	block(s.Crane, "Cap", UDim2.new(0.5, 0, 0, M.Y - 15), M.W * 0.42, 18, "#8C97B5", 7, 6, 3)
	local magnet = block(s.Crane, "Magnet", UDim2.new(0.5, 0, 0, M.Y), M.W, M.H, "#E8323C", 10, 7, 4)
	block(magnet, "Shine", UDim2.new(0.5, 0, 0, 7), M.W - 16, 5, "#FF8A8F", 3, 7)
	block(magnet, "Pole", UDim2.new(0.5, 0, 1, -4), M.W - 10, 8, "#E9EEF8", 4, 7)
	s.Stamp = label("Stamp", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.55), Size = UDim2.fromScale(0.94, 0.4), Rotation = -12, TextColor3 = C.Gain, StrokeThickness = 5, Visible = false, ZIndex = 9, Parent = s.Stage })
	s.Under = shade(card, "Under", 5)
	s.Title = label("Title", { TextColor3 = C.Action, StrokeThickness = 4 })
	s.Rows = {}
	for i = 1, 3 do
		local frame = clear(card, "Row" .. i, UDim2.new(), UDim2.new(), 6)
		local name = label("Name", { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0, 0.5), StrokeThickness = 3, TextXAlignment = LEFT, Parent = frame })
		local value = label("Value", { AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(1, 0.5), StrokeThickness = 3, TextXAlignment = RIGHT, Parent = frame })
		local tube, fill = Toy.Tube(frame, { Name = "Track", AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.fromOffset(200, S.TubeH), ZIndex = 6 }, BAR_COLORS[i])
		-- onde está a arma em uso
		local mark = UI.create("Frame", { Name = "Before", AnchorPoint = MIDDLE, Size = UDim2.new(0, 5, 1, 8), BackgroundColor3 = C.White, Skin = false, Visible = false, ZIndex = 9, Parent = (tube :: any).Room }, { UI.corner(3), UI.border(C.Ink, 2) })
		s.Rows[i] = { Frame = frame, Name = name, Value = value, Track = tube, Fill = fill, Mark = mark }
	end
	s.Say = label("Say", { StrokeThickness = 2.5, TextWrapped = true, Visible = false })
	s.Say.Font = UI.NumberFont
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(24 * math.max(1, UI.currentScale())), Parent = s.Say })
	s.Left = label("Left", { StrokeThickness = 3 })
	local buy: TextButton, buyText: TextLabel
	buy, buyText = UI.button({ Name = "Primary", BackgroundColor3 = C.Off, ZIndex = 6, Parent = card }, "", function()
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
	s.Buy, s.BuyText, s.BuySize = buy, buyText, buyText.Size
	-- as Peças que a estrela gasta, dentro do botão, do lado do preço
	s.CostParts = UI.create("Frame", { Name = "CostParts", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -10, 0.45, 0), Size = UDim2.fromOffset(86, 42), BackgroundColor3 = C.Paper, Skin = false, Visible = false, ZIndex = 9, Parent = buy }, { UI.corner(21), UI.border(C.Ink, 3) })
	UI.icon({ Name = "Icon", Position = UDim2.fromOffset(4, 2), Size = UDim2.fromOffset(38, 38), ZIndex = 9, Parent = s.CostParts }, AssetIds.pecas, T("SHOP_ICON_Parts"))
	s.CostPartsText = label("Text", { Position = UDim2.fromOffset(44, 7), Size = UDim2.new(1, -52, 1, -14), TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = s.CostParts })
end

-- deitado, o ímã fica em cima e os números embaixo; com o celular em pé, um do lado do outro
local function placeCard(s: any, w: number, h: number, beside: boolean)
	local pad = 14
	local x = if beside then math.floor(w * 0.47) else pad
	local wide = w - x - pad
	local buy = h - S.BuyH - 16
	local left = buy - 8 - 24
	local rows = left - 3 * S.BarStep - 6
	local title = rows - 40
	place(s.Buy, x, buy, wide, S.BuyH)
	place(s.Left, x, left, wide, 24)
	for i, row in s.Rows do
		place(row.Frame, x + 8, rows + (i - 1) * S.BarStep, wide - 16, S.BarStep)
	end
	place(s.Say, x + 8, rows, wide - 16, 47)
	place(s.Title, x + 4, title, wide - 8, 34)
	place(s.Under, x, title - 6, wide, left - title + 4)
	place(s.Stage, 0, 0, if beside then x else w, if beside then h - 8 else title - 6)
	local size = s.Stage.Size
	local top = S.Magnet.Y + S.Magnet.H / 2 - 12 -- a peça encosta no ímã
	place(s.Hang, 6, top, size.X.Offset - 12, size.Y.Offset - top - 4)
end

-- a janela é o ônibus: as rodas, atrás das abas, e o para-choque no pé dela, com o farol na frente e a lanterna atrás
local function bus(panel: GuiObject)
	for i, x in { UDim.new(0, S.WheelX), UDim.new(1, -S.WheelX) } do
		local wheel = block(panel, "Wheel" .. i, UDim2.new(x, UDim.new(1, -S.WheelUp)), S.Wheel, S.Wheel, "#3A3F55", 99, 5, 4)
		local rim = block(wheel, "Rim", UDim2.fromScale(0.5, 0.5), S.Wheel * 0.56, S.Wheel * 0.56, "#DCE4F2", 99, 5, 4)
		block(rim, "Hub", UDim2.fromScale(0.5, 0.5), S.Wheel * 0.22, S.Wheel * 0.22, "#FFC531", 99, 5, 3)
	end
	local bar = block(panel, "Bumper", UDim2.new(0.5, 0, 1, -6), 100, 20, "#C6D0E6", 10, 4, 5)
	bar.Size = UDim2.new(1, 18, 0, 20)
	block(bar, "Shine", UDim2.new(0.5, 0, 0, 5), 10, 5, "#F4F7FF", 3, 4).Size = UDim2.new(1, -24, 0, 5)
	block(bar, "Front", UDim2.new(1, -22, 0.5, 0), 30, 14, "#FFD84A", 7, 5, 3)
	block(bar, "Back", UDim2.new(0, 22, 0.5, 0), 30, 14, "#FF4351", 7, 5, 3)
end

local function buildWallet(s: any)
	s.Gears = shade(s.Shell.Panel, "PartsChip", 7)
	UI.icon({ Name = "Icon", Size = UDim2.fromOffset(S.ChipH + 6, S.ChipH + 6), Position = UDim2.fromOffset(-6, -3), ZIndex = 7, Parent = s.Gears }, AssetIds.pecas, T("SHOP_ICON_Parts"))
	s.Parts = Bits.Text(s.Gears, "Parts", "", 28, { 0, 0, 10, 28 }, { ZIndex = 7 })
	s.Purse = shade(s.Shell.Panel, "WalletChip", 7)
	s.Wallet = Bits.Text(s.Purse, "Value", "", 31, { 0, 0, 10, 31 }, { TextColor3 = C.Gain, StrokeThickness = 4, TextXAlignment = CENTER, ZIndex = 7 })
end

-- deitado: a parede de peças à esquerda e o balcão à direita; em pé: o balcão em cima e a parede embaixo. As abas são o bagageiro, no pé
local function layout(s: any)
	local wide, high = s.Shell.Room()
	local narrow = s.Shell.Panel.Size.X.Offset < S.NarrowW
	local tabH = if narrow then S.TabTall else S.TabH
	local top = high + S.Sink - tabH
	for i, b in s.Tabs do
		local w = (wide - 3 * S.TabGap) / 4
		place(b, (i - 1) * (w + S.TabGap), top, w, tabH)
		-- com largura, o desenho fica do lado do nome; sem ela, em cima
		local icon, caption = b:FindFirstChild("Icon") :: GuiObject, s.TabNames[i]
		local long = math.min(Bits.Wide(caption.Text, 28) + 6, w - (if narrow then 8 else S.TabIcon + 12))
		local x = if narrow then (w - long) / 2 else (w - S.TabIcon - 4 - long) / 2 + S.TabIcon + 4
		icon.Position = if narrow then UDim2.new(0.5, 0, 0, 14) else UDim2.new(0, x - 4 - S.TabIcon / 2, 0.5, -5)
		caption.AnchorPoint = Vector2.new(0, 0.5)
		caption.Position = UDim2.new(0, x, if narrow then 0.72 else 0.46, 0)
		caption.Size = UDim2.fromOffset(long, 28)
	end
	local shelf = top - (if narrow then 34 else S.TabAir) -- (a etiqueta da última fileira, ou o desenho da aba)
	if narrow then
		place(s.Card, 0, 0, wide, S.CardTall)
		place(s.List, 0, S.CardTall + S.Gap, wide, shelf - S.CardTall - S.Gap)
		placeCard(s, wide, S.CardTall, true)
	else
		place(s.Card, wide - S.CardW, 0, S.CardW, shelf + 12)
		place(s.List, 0, 0, wide - S.CardW - S.Gap, shelf)
		placeCard(s, S.CardW, shelf + 12, false)
	end
	placeWallet(s)
	if s.Id then -- a tela mudou de tamanho com a loja aberta
		placeCells(s)
		showItem(s)
		fitCard(s)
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
	-- do pé da faixa ao para-choque, para dentro da borda redonda do painel: a porta é reta e o canto dela apareceria
	local frame = clear(panel, "Door", UDim2.fromOffset(16, 58), UDim2.new(1, -32, 1, -76), 20)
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
	Toy.Title(door, UI.upper(T("SHOP_TITLE")), { Name = "Sign", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(0.7, 0.3), Rotation = -4, ZIndex = 22 })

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

	local s: any = { Entries = {}, Tabs = {}, TabNames = {}, Chips = {}, Intro = true }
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
	bus(shell.Panel)
	s.List = clear(shell.Body, "Items", UDim2.new(), UDim2.new(), 4)
	buildCard(s, shell.Body)
	buildWallet(s)
	for i, tab in TABS do
		local b, caption = UI.button({ Name = "Tab" .. i, BackgroundColor3 = C.Blue, ZIndex = 5, Parent = shell.Body }, UI.upper(T(tab.Tab)), function()
			selectTab(s, i)
		end)
		PanelKit.Sticker(b, "Icon", TAB_ICONS[i], UDim2.new(), S.TabIcon, 6)
		caption.ZIndex = 7
		b:SetAttribute("PressSound", "UiTab")
		s.Tabs[i], s.TabNames[i] = b, caption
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
