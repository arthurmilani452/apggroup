--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo, sem caixas (Toy). O meio é do jogo; o lugar de cada coisa vem do Shared/HudLayout:
	  Stats    o malote com o dinheiro e, em cima dele, o tênis com a velocidade: no canto de baixo à esquerda (no toque, em cima do direcional)
	  Left     os desenhos que abrem as telas, um embaixo do outro na lateral: Base, Golpes (o celular) e LOJA, com os pequenos do lado (Ajustes e
	           DANÇA; Opinião mora nos Ajustes) e, do lado da LOJA, o presente que voa, com o tempo do próximo embaixo (depois do tutorial). O "!" na
	           Base avisa que dá para melhorar alguma coisa; no celular, que uma missão pronta espera o prêmio
	  Stamina  o fôlego: só enquanto não está cheio, em cima das armas
	  Right    as fichas (decodificadores e peças): só um instante, quando uma muda, e perto de uma porta que pede uma
	O canto de cima à direita (AvenidaClock, na faixa dos botões do Roblox) tem um recado por vez: o evento que está chegando (Hud.Truck,
	Hud.Clima) ou, dentro de uma zona, o que ainda tem nas lojas dela, com o tempo até encherem só quando alguma não está cheia.
	  Hud.Mount(screenGui)  - cria tudo (chamar uma vez; o ScreenGui deve ter IgnoreGuiInset = true)
	  Hud.Update(snapshot)  - recebe o State do servidor
	  Hud.OnBase, OnPhone, OnStore, OnDance, OnSettings, OnGifts - as funções de cada botão (a LOJA só existe com alguma coisa à venda)
	  Hud.Gifts(view)       - o botão dos presentes: { Text = o tempo do próximo, Ready = quantos esperam (pula, com o número na bolinha) }; nil = sem botão
	  Hud.Truck, Hud.Clima  - devolvem quantos segundos faltam para o carro-forte e para o clima maluco, ou nil
	  Hud.Dock(nome, tamanho ou nil) - quem está no meio de baixo (as armas, a barra da esteira): o resto da pilha sobe para cima dele
	  Hud.Screen(dock?)     - a tela de agora, para o HudLayout.Of
	  Hud.Ledge()           - (px) onde acaba a pilha do meio de baixo
	  Hud.Place()           - põe tudo no lugar (a tela mudou de tamanho)
	  Hud.BaseRect()        - posição e tamanho do botão Base na tela (a seta do tutorial aponta para ele)
	  Hud.News(sim)         - o "!" da Base também acende com uma mala destrancada em casa (Malas)
	  Hud.Stacked()         - os botões grandes estão um embaixo do outro (tela deitada) ou lado a lado
	  Hud.CenterTop()       - onde começa o topo do meio (com o celular em pé, embaixo dos botões)
	  Hud.SetStockHidden(b) - com o malote na mão as lojas somem do canto
	  Hud.Slot()            - o quadro da velocidade e do dinheiro: a linha do próximo prêmio (NextPrize) mora nele, em cima dos dois
	  Hud.Beside(objeto)    - quem mora do lado direito dos dois (o lugar do amigo, FriendSeat): anda com o tamanho do dinheiro e só aparece quando cabe;
	                          nil = ninguém
	O estoque lê Workspace.Shops.RoundEndsAt e o atributo Stock da loja contra o relógio do servidor; o fôlego, os atributos do personagem.
	Textos pelo Locale; ícones por AssetIds[nome] (sem ID, mostra um rótulo curto de texto).
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local StockRules = require(Shared:WaitForChild("StockRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local player = Players.LocalPlayer
local Hud = {}
Hud.OnBase = nil :: (() -> ())?
Hud.OnPhone = nil :: (() -> ())?
Hud.OnSettings = nil :: (() -> ())?
Hud.OnStore = nil :: (() -> ())?
Hud.OnDance = nil :: (() -> ())?
Hud.OnGifts = nil :: (() -> ())?
Hud.Truck = nil :: (() -> number?)?
Hud.Clima = nil :: (() -> number?)?
Hud.Robo = nil :: (() -> number?)?

local C = UI.Colors
local L = Config.UI.Hud
local S = Config.UI.Stock
local BIG = if StoreRules.Open(Config.Store) then { "Base", "Phone", "Store" } else { "Base", "Phone" } -- a LOJA só existe com alguma coisa à venda
local SMALL = { "Settings", "Dance", "Gifts" } -- o terceiro, do lado da LOJA, é maior: o presente que voa
local UPGRADES = { "House", "Fence", "Farm", "Treadmill", "Stamina" }
local COUNTERS = { "Comum", "Raro", "Epico", "Parts" } -- a ordem das fichas
-- ícone de cada ficha: nome do arquivo em avenida/art/icons (chave de AssetIds)
local COUNTER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico", Parts = "pecas" }
local SPEED = Color3.fromHex("#5FE1FF")
local ROLL, FAR = 0.35, 5 -- (s) a virada do número da velocidade; mais que FAR km/h de uma vez, ele corre em vez de virar

local screen: ScreenGui? = nil
local stats: Frame? = nil
local beside: GuiObject? = nil -- quem mora do lado do dinheiro (Hud.Beside)
local besideFits = true
local walletFrame: Frame? = nil
local walletIcon: GuiObject? = nil
local walletLabel: TextLabel? = nil
local partyTag: TextLabel? = nil -- "2x 4:32", na malinha, enquanto dura a FESTA 2x
local speedFrame: Frame? = nil
local speedIcon: GuiObject? = nil
local speedLabel: TextLabel? = nil -- em km/h (TreadmillRules.Shown)
local speedUnit: TextLabel? = nil
local turboTag: TextLabel? = nil -- do lado do número: "TURBO", o do começo (até a primeira entrega), ou "2x 9:41", o comprado, com o tempo que resta
local lastSpeed: number? = nil -- o que está escrito, em km/h
local breath: Frame? = nil
local breathFill: ((number, Color3?, number?) -> ())? = nil
local breathText: TextLabel? = nil
local breathHeart: GuiObject? = nil
local breathLow = false
local breathFull = true
local docks: { [string]: Vector2 } = {}
local tokenRow: Frame? = nil
local tokens: { [string]: { Frame: Frame, Count: TextLabel, Until: number } } = {}
local leftColumn: Frame? = nil
local menus: { [string]: TextButton } = {}
local badge: Frame? = nil
local phoneBadge: Frame? = nil
local gifts = { On = false, Ready = 0, Hop = 0, Ball = nil :: Frame? } -- o botão dos presentes: à mostra?, quantos esperam, quando ele pula de novo, a bolinha do número
local upgrade, news = false, false -- por que o "!" da Base acende: dá para melhorar alguma coisa; tem mala destrancada em casa
local bells: { [string]: boolean } = {} -- quem tem novidade em casa: a mala destrancada, a parada pronta do túnel
local lastWallet: number? = nil
local lastCounts: { [string]: number } = {}
local characterConns: { RBXScriptConnection } = {}
local doorNear = false -- perto de uma porta que pede decodificador
type ShopRow = { Frame: Frame, Icon: ImageLabel, Dots: Frame, Shut: TextLabel }
type Chip = { Frame: Frame, Strip: ScreenGui, Caption: TextLabel, Timer: TextLabel, Image: ImageLabel, Rows: { ShopRow } }
local chip: Chip? = nil
local stockHidden = false
local SHOP_OF_ZONE: { [number]: string } = {} -- número da zona -> id da loja (Config.Shops[id].Zone)
do
	local ids = {}
	for id in Config.Shops do
		table.insert(ids, id)
	end
	table.sort(ids) -- ordem fixa: se duas lojas dividirem a zona, vale a primeira por id (e avisa)
	for _, id in ids do
		local shop = Config.Shops[id]
		if shop.Enabled ~= false and shop.Zone ~= nil then
			if SHOP_OF_ZONE[shop.Zone] then
				warn("[Hud] zona " .. tostring(shop.Zone) .. " com duas lojas; o canto mostra " .. SHOP_OF_ZONE[shop.Zone])
			else
				SHOP_OF_ZONE[shop.Zone] = id
			end
		end
	end
end

local function money(n: number): string
	local sep = if Locale.Language() == "pt" then "." else ","
	return "$" .. Format.Number(n, 0, sep)
end

-- a largura de um texto na letra dos títulos
local function wide(text: string, size: number): number
	return TextService:GetTextSize(text, size, UI.TitleFont, Vector2.new(4000, 200)).X
end

---------------------------------------------------------------------
-- O lugar de cada coisa
---------------------------------------------------------------------

function Hud.Screen(dock: Vector2?): HudLayout.Screen
	local area = UI.area(screen)
	local size = dock or Vector2.zero
	if not dock then
		for _, taken in docks do
			if taken.Y > size.Y then
				size = taken
			end
		end
	end
	return {
		W = area.X, H = area.Y, Touch = UserInputService.TouchEnabled, Scale = UI.currentScale(), Inset = UI.TOP_INSET,
		Menu = #BIG, Small = #SMALL, Dock = size.Y, DockW = size.X,
	}
end

local function put(object: GuiObject?, at: HudLayout.Rect)
	if object then
		local scale = UI.currentScale()
		object.Position, object.Size = UDim2.fromOffset(at.X, at.Y), UDim2.fromOffset(at.W / scale, at.H / scale)
	end
end

-- a velocidade em cima e o dinheiro embaixo, no canto (no toque, menores)
local function arrange()
	local host, wallet, speed = stats, walletFrame, speedFrame
	local bag, shoe, amount, value, unit, tag = walletIcon, speedIcon, walletLabel, speedLabel, speedUnit, turboTag
	if not (host and wallet and speed and bag and shoe and amount and value and unit and tag) then
		return
	end
	local function seat(icon: GuiObject, label: TextLabel, box: number, size: number, letters: number, w: number)
		icon.Position, icon.Size = UDim2.new(0, box / 2, 0.5, 0), UDim2.fromOffset(size, size)
		label.Position, label.Size = UDim2.new(0, box + 4, 0.5, 0), UDim2.fromOffset(w, letters)
	end
	local Z = if UserInputService.TouchEnabled then L.Touch else L
	wallet.Position, wallet.Size = UDim2.fromOffset(0, Z.StatsH - Z.MoneyH), UDim2.fromOffset(Z.W, Z.MoneyH)
	speed.Position, speed.Size = UDim2.fromOffset(0, 0), UDim2.fromOffset(Z.W, Z.SpeedH)
	local room = Z.W - Z.Bag - 4 - (if beside and besideFits then L.Friend.Room else 0)
	seat(bag, amount, Z.Bag, Z.Bag, Z.MoneyH, room)
	local number, word = wide(value.Text, Z.SpeedH) + 4, Z.SpeedH - 8
	seat(shoe, value, Z.Bag, Z.Shoe, Z.SpeedH, number)
	local after = wide(unit.Text, Z.UnitH) + 4
	unit.Position, unit.Size = UDim2.new(0, Z.Bag + 4 + number, 0.5, (Z.SpeedH - Z.UnitH) * 0.36), UDim2.fromOffset(after, Z.UnitH) -- na linha do pé do número
	local turbo = wide(tag.Text, word) + 4
	tag.Position, tag.Size = UDim2.new(0, Z.Bag + 4 + number + after + L.TurboGap, 0.5, 0), UDim2.fromOffset(turbo, word)
	if beside then -- depois do mais comprido dos dois. O dinheiro é medido com todos os números iguais: o lugar não dança a cada nota que entra
		local cash = wide((string.gsub(amount.Text, "%d", "0")), Z.MoneyH)
		local long = math.min(math.max(cash, number + after + (if tag.Visible then L.TurboGap + turbo else 0)), room)
		beside.Position = UDim2.new(0, Z.Bag + 4 + long + L.Friend.Gap, 0.5, 0)
		beside.Visible = besideFits
	end
end

-- o recado do canto cabe na faixa do topo: na altura dela e entre os botões do Roblox e a beirada (celular em pé)
local function fitChip()
	local c = chip
	if not c then
		return
	end
	local area, scale = c.Strip.AbsoluteSize, UI.currentScale()
	local high = if area.Y > 0 then math.min(area.Y, UI.TOP_INSET) else UI.TOP_INSET
	local room = if area.X > 0 then area.X else UI.viewport().X
	local fit = math.min(1, high / (S.LineH * scale), (room - S.Margin) / (S.W * scale))
	UI.autoScale(c.Frame, fit)
	c.Frame.Position = UDim2.new(1, -S.Margin, 0, math.max(0, math.floor((high - S.LineH * scale * fit) / 2)))
end

function Hud.Place()
	local at = HudLayout.Of(Hud.Screen())
	put(leftColumn, at.Menu)
	put(stats, at.Stats)
	put(breath, at.Breath)
	put(tokenRow, at.Tokens)
	for i, name in BIG do
		menus[name].Position = if at.Stacked then UDim2.fromOffset(0, (i - 1) * at.Step) else UDim2.fromOffset((i - 1) * L.Col, 0)
		menus[name].Size = UDim2.fromOffset(L.Col, (if at.Stacked then at.Step else L.Step) - 4)
	end
	for i, name in SMALL do
		local gift = name == "Gifts"
		local size, drop = if gift then L.Gift else L.Small, if gift then 0 else (L.Icon - L.Small) // 2
		-- deitados, o presente vem logo depois dos grandes e empurra os outros dois (só quando está à mostra)
		local seat = if gift then 0 else i - (if gifts.On then 0 else 1)
		menus[name].Position = if at.Stacked
			then UDim2.fromOffset(L.Col + (at.Cell - size) // 2, (i - 1) * at.Step + drop)
			else UDim2.fromOffset((#BIG + seat) * L.Col + (L.Col - size) // 2, drop)
		if gift then
			menus[name].Size = UDim2.fromOffset(size, (if at.Stacked then at.Step else L.Step) - 4)
		end
	end
	besideFits = at.Friend ~= nil
	arrange()
	fitChip()
end

function Hud.Dock(name: string, size: Vector2?)
	if docks[name] ~= size then
		docks[name] = size :: any
		Hud.Place()
	end
end

function Hud.Ledge(): number
	local at = HudLayout.Of(Hud.Screen())
	local prize = stats and stats:FindFirstChild("NextPrize") :: Frame? -- com o celular em pé, a linha do próximo prêmio também está na pilha
	if at.Ledge and at.Prize and prize and prize.Visible then
		return at.Prize.Y
	end
	return at.Ledge or (if breath and breath.Visible then at.Breath.Y else at.Breath.Y + at.Breath.H)
end

function Hud.Stacked(): boolean
	return HudLayout.Stacked(Hud.Screen())
end

function Hud.CenterTop(): number
	return HudLayout.Of(Hud.Screen()).CenterTop
end

---------------------------------------------------------------------
-- Ao vivo, pelos atributos do personagem
---------------------------------------------------------------------

-- o fôlego aparece quando gasta; cheio de novo, some um pouco depois
local function showBreath(full: boolean)
	local bar = breath
	if not bar or full == breathFull then
		return
	end
	breathFull = full
	if not full and not bar.Visible then
		bar.Visible = true
		UI.popIn(bar)
	elseif full then
		task.delay(L.BreathStay, function()
			if breathFull then
				bar.Visible = false
			end
		end)
	end
end

local function refreshStamina(character: Model)
	local fill, text = breathFill, breathText
	if not fill or not text then
		return
	end
	local max = tonumber(character:GetAttribute("MaxStamina")) or 0
	local value = tonumber(character:GetAttribute("Stamina")) or 0
	local ratio = if max > 0 then math.clamp(value / max, 0, 1) else 1
	local dizzy = character:GetAttribute("Knocked") == true
	if dizzy then
		fill(ratio, C.Off)
		text.Text = UI.upper(Locale.T("HUD_DIZZY"))
	else
		fill(ratio, if ratio < 0.25 then C.Red elseif ratio < 0.5 then C.Orange else C.Action)
		text.Text = tostring(math.floor(value))
	end
	showBreath(ratio >= 1 and not dizzy)
	-- acabando: o coração dá uma batida
	local low = ratio < 0.25
	if low and not breathLow and breathHeart then
		UI.pulse(breathHeart, 0.35)
	end
	breathLow = low
end

-- o turbo do começo (o atributo Turbo, do servidor) e o comprado (TurboLeft, os segundos que restam): o número fica dourado, com a palavra
-- do lado. Com o malote nas costas a velocidade é a normal e o relógio do turbo para: a palavra se apaga
local function refreshTurbo()
	local label, tag = speedLabel, turboTag
	if not (label and tag) then
		return
	end
	local left = tonumber(player:GetAttribute("TurboLeft"))
	local on = player:GetAttribute("Turbo") == true or left ~= nil
	local character = player.Character
	local paused = left ~= nil and character ~= nil and (tonumber(character:GetAttribute("Carrying")) or 0) > 0
	label.TextColor3 = if on and not paused then C.Gold else SPEED
	if speedUnit then
		speedUnit.TextColor3 = label.TextColor3
	end
	tag.Text = if left then "2x " .. Format.Time(left) else Locale.T("HUD_TURBO")
	tag.TextColor3 = if paused then C.Off else C.Orange
	local new = on and not tag.Visible
	tag.Visible = on
	arrange()
	if new then
		UI.popIn(tag)
	end
end

-- o número vira como o do painel de um carro: o velho sai por cima e o novo chega por baixo
local function roll(label: TextLabel, old: string)
	local home, way = label.Position, UDim2.fromOffset(0, label.Size.Y.Offset * 0.8)
	local ghost = label:Clone()
	ghost.Name, ghost.Text, ghost.Parent = "Old", old, label.Parent
	local info = TweenInfo.new(ROLL, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	for text, move in { [label] = { From = home + way, To = home, Fade = 0 }, [ghost] = { From = home, To = home - way, Fade = 1 } } do
		local stroke = text:FindFirstChildOfClass("UIStroke")
		text.Position, text.TextTransparency = move.From, 1 - move.Fade
		TweenService:Create(text, info, { Position = move.To, TextTransparency = move.Fade }):Play()
		if stroke then
			stroke.Transparency = 1 - move.Fade
			TweenService:Create(stroke, info, { Transparency = move.Fade }):Play()
		end
	end
	task.delay(ROLL, ghost.Destroy, ghost)
end

-- a velocidade de verdade do personagem (a da esteira e a do skate; o malote pesa à parte), em km/h; antes de ele nascer, a do save. De nível em
-- nível o número vira; de longe (o skate, o turbo do começo) ele corre até o novo
local function refreshSpeed(speed: number?)
	local label = speedLabel
	local now, last = if speed then TreadmillRules.Shown(speed) else nil, lastSpeed
	if not label or not now or now == last then
		return
	end
	lastSpeed = now
	local function paint(n: number)
		label.Text = tostring(math.floor(n + 0.5))
		arrange()
	end
	if last and math.abs(now - last) > FAR then
		UI.countTo(label, last, now, 0.6, paint)
	else
		UI.countTo(label, now, now, 0, paint) -- para a conta que estava correndo
		if last and not UI.lessMotion() then
			roll(label, tostring(last))
		end
	end
	if last and now > last then
		UI.pulse(label, 0.25)
	end
end

-- a FESTA 2x: quanto falta, pelo relógio do servidor
local function refreshParty()
	local tag = partyTag
	if not tag then
		return
	end
	local ends = tonumber(workspace:GetAttribute("PartyUntil"))
	local left = if ends then ends - workspace:GetServerTimeNow() else 0
	if left > 0 then
		tag.Text = "2x " .. Format.Time(left)
		if not tag.Visible then
			tag.Visible = true
			UI.popIn(tag)
		end
	else
		tag.Visible = false
	end
end

local function bindCharacter(character: Model)
	for _, c in characterConns do
		c:Disconnect()
	end
	table.clear(characterConns)
	local function refresh()
		refreshStamina(character)
	end
	local function speed()
		refreshSpeed(tonumber(character:GetAttribute("BaseWalkSpeed")))
	end
	table.insert(characterConns, character:GetAttributeChangedSignal("BaseWalkSpeed"):Connect(speed))
	speed()
	for _, name in { "Stamina", "MaxStamina", "Knocked" } do
		table.insert(characterConns, character:GetAttributeChangedSignal(name):Connect(refresh))
	end
	table.insert(characterConns, character:GetAttributeChangedSignal("Carrying"):Connect(refreshTurbo))
	refresh()
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

local function column(name: string, root: Instance): Frame
	local frame = UI.create("Frame", { Name = name, BackgroundTransparency = 1, Parent = root })
	UI.autoScale(frame)
	return frame
end

local function menu(host: Frame, name: string, color: Color3, image: string, key: string, press: () -> ())
	local small, gift = table.find(SMALL, name) ~= nil, name == "Gifts"
	local letters = Locale.T("HUD_ICON_" .. name)
	local button, text = UI.bare({
		Name = name, Size = UDim2.fromOffset(if small then L.Small else L.Col, if small then L.Small else L.Step - 4), Parent = host,
	}, if small then "" else UI.upper(Locale.T(key)), press)
	UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = if small then UDim2.fromScale(1, 1) else UDim2.fromOffset(L.Icon, L.Icon), TextColor3 = color, Parent = button,
	}, AssetIds[image] or AssetIds["kit_i_" .. image], letters)
	if gift then -- o desenho no alto e o tempo no pé, como nos grandes
		button.Visible = false;
		(button:FindFirstChild("Icon") :: GuiObject).Size = UDim2.fromOffset(L.Gift, L.Gift)
	end
	text.Position, text.Size, text.ZIndex, text.Visible = UDim2.new(0, -6, 1, -L.Name), UDim2.new(1, 12, 0, L.Name), 3, not small or gift;
	(text:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 3.5
	menus[name] = button
end

-- a bolinha vermelha com "!", na quina de um botão
local function alert(name: string): Frame
	local ball = UI.create("Frame", { Name = "Badge", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(L.Badge, L.Badge), BackgroundColor3 = C.Red, Skin = false, Visible = false, ZIndex = 4, Parent = menus[name] }, {
		UI.corner(L.Badge), UI.border(C.Ink, 3),
	})
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.8, 0.8), Font = UI.TitleFont, Text = "!", StrokeThickness = 0, ZIndex = 5, Parent = ball })
	return ball
end

local function buildMenu(root: Instance)
	local host = column("Left", root)
	leftColumn = host
	local function open(name: string): () -> ()
		return function()
			local act = (Hud :: any)["On" .. name]
			if act then
				act()
			end
		end
	end
	menu(host, "Base", C.Blue, "casa", "HUD_BASE", open("Base"))
	menu(host, "Phone", C.Orange, "celular", "HUD_PHONE", open("Phone"))
	if table.find(BIG, "Store") then
		menu(host, "Store", C.Green, "loja", "HUD_STORE", open("Store"))
	end
	menu(host, "Settings", C.Gray, "ajustes", "HUD_SETTINGS", open("Settings"))
	menu(host, "Dance", C.Pink, "danca", "HUD_DANCE", open("Dance"))
	menu(host, "Gifts", C.Blue, "presente_voador", "HUD_GIFTS", open("Gifts"))
	-- o "!" vermelho: dá para comprar alguma melhoria da Base agora; no celular, uma missão pronta espera o prêmio
	badge, phoneBadge = alert("Base"), alert("Phone")
	gifts.Ball = alert("Gifts")
end

local function buildStats(root: Instance)
	local host = column("Stats", root)
	stats = host
	local function line(name: string, image: string?, letters: string, tilt: number, color: Color3, stroke: number): (Frame, GuiObject, TextLabel)
		local frame = UI.create("Frame", { Name = name, BackgroundTransparency = 1, Parent = host })
		local icon = UI.icon({ Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Rotation = tilt, TextColor3 = C.Gold, ZIndex = 3, Parent = frame }, image, letters)
		return frame, icon, UI.label({
			Name = if name == "Wallet" then "Amount" else "Value", AnchorPoint = Vector2.new(0, 0.5), Font = UI.TitleFont, StrokeThickness = stroke, Text = "", TextColor3 = color, TextXAlignment = Enum.TextXAlignment.Left, Parent = frame,
		})
	end
	walletFrame, walletIcon, walletLabel = line("Wallet", AssetIds.malote or AssetIds.kit_i_malote, Locale.T("HUD_ICON_Wallet"), -4, C.Gain, 4)
	walletLabel.Text = money(0)
	partyTag = UI.label({
		Name = "Party", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.new(1, 14, 0, 25), Position = UDim2.new(0.5, 0, 1, 6), Font = UI.TitleFont, StrokeThickness = 3.5,
		Text = "", TextColor3 = C.Action, Visible = false, ZIndex = 4, Parent = walletIcon,
	})
	speedFrame, speedIcon, speedLabel = line("Speed", AssetIds.tenis or AssetIds.esteira, "", -6, SPEED, 3.5) -- treina na esteira
	speedUnit = UI.label({
		Name = "Unit", AnchorPoint = Vector2.new(0, 0.5), Font = UI.TitleFont, StrokeThickness = 3, Text = Locale.T("HUD_KMH"), TextColor3 = SPEED, TextXAlignment = Enum.TextXAlignment.Left, Parent = speedFrame,
	})
	turboTag = UI.label({
		Name = "Turbo", AnchorPoint = Vector2.new(0, 0.5), Rotation = -4, Font = UI.TitleFont, StrokeThickness = 3, Text = Locale.T("HUD_TURBO"), TextColor3 = C.Orange, TextXAlignment = Enum.TextXAlignment.Left, Visible = false,
		ZIndex = 2, Parent = speedFrame,
	})
	player:GetAttributeChangedSignal("Turbo"):Connect(refreshTurbo)
	player:GetAttributeChangedSignal("TurboLeft"):Connect(refreshTurbo)
	refreshTurbo()

	-- o fôlego: a barra de geleia com o coração na ponta
	local bar = column("Stamina", root)
	bar.Visible = false
	breath = bar
	local tube, fill = Toy.Bar(bar, { Name = "Tube", Position = UDim2.fromOffset(14, 0), Size = UDim2.fromOffset(L.BreathW - 14, L.TubeH) }, C.Action, Color3.fromHex("#FF4F7B"))
	breathFill = fill
	breathText = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.54, 0.5), Size = UDim2.new(1, -66, 0, 24), Font = UI.TitleFont, Text = "", StrokeThickness = 3.5, ZIndex = 6, Parent = tube })
	breathHeart = UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 8, 0.5, 0), Size = UDim2.fromOffset(L.Heart, L.Heart), Rotation = -8, ZIndex = 6, Parent = tube,
	}, AssetIds.folego, "")
end

-- as fichas: uma fileira de desenhos com o número no canto
local function buildTokens(root: Instance)
	local host = column("Right", root)
	tokenRow = host
	UI.create("UIListLayout", {
		Name = "Row", Padding = UDim.new(0, L.Gap), FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Left, SortOrder = Enum.SortOrder.LayoutOrder, Parent = host,
	})
	for i, name in COUNTERS do
		local token = UI.create("Frame", { Name = name, LayoutOrder = i, Size = UDim2.fromOffset(L.Token, L.CounterH), BackgroundTransparency = 1, Visible = false, Parent = host })
		UI.icon({
			Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(L.CounterH, L.CounterH), Position = UDim2.new(0.5, -6, 0.5, 0), Rotation = -5,
			TextColor3 = if name == "Parts" then C.Teal else C.Purple, ZIndex = 2, Parent = token,
		}, AssetIds[COUNTER_ICON[name]], Locale.T("HUD_ICON_" .. name))
		tokens[name] = { Frame = token, Until = 0, Count = UI.label({
			Name = "Count", AnchorPoint = Vector2.new(1, 1), Size = UDim2.new(1, -4, 0, 26), Position = UDim2.new(1, -2, 1, 3), Font = UI.TitleFont, Text = "0", StrokeThickness = 3.5,
			TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 3, Parent = token,
		}) }
	end
	-- a porta de aço pede um decodificador: enquanto o botão dela está na tela, os que a pessoa tem aparecem
	local function door(on: boolean): (ProximityPrompt) -> ()
		return function(prompt)
			if prompt:GetAttribute("ActionKey") == "PROMPT_DECODER" then
				doorNear = on
			end
		end
	end
	ProximityPromptService.PromptShown:Connect(door(true))
	ProximityPromptService.PromptHidden:Connect(door(false))
end

local function refreshTokens()
	local now = os.clock()
	for name, token in tokens do
		local count = lastCounts[name] or 0
		local on = now < token.Until or (doorNear and name ~= "Parts" and count > 0)
		if on and not token.Frame.Visible then
			token.Frame.Visible = true
			UI.popIn(token.Frame)
		elseif not on then
			token.Frame.Visible = false
		end
	end
end

---------------------------------------------------------------------
-- O recado do canto de cima à direita: um por vez
---------------------------------------------------------------------

-- uma loja: o desenho dela e uma moeda por roubo que ainda cabe nesta rodada (ou FECHADA)
local function shopRow(line: Frame, name: string, order: number): ShopRow
	local row = UI.create("Frame", { Name = name, LayoutOrder = order, Size = UDim2.fromOffset(S.LineH, S.LineH), BackgroundTransparency = 1, Visible = false, Parent = line })
	local icon = UI.create("ImageLabel", { Name = "Icon", Size = UDim2.fromOffset(S.LineH, S.LineH), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, Parent = row })
	local x = S.LineH + S.IconGap
	local dots = UI.create("Frame", { Name = "Dots", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, x, 0.5, 0), Size = UDim2.new(1, -x, 0, S.Dot), BackgroundTransparency = 1, Parent = row }, {
		UI.create("UIListLayout", { Padding = UDim.new(0, S.DotGap), FillDirection = Enum.FillDirection.Horizontal, SortOrder = Enum.SortOrder.LayoutOrder }),
	})
	local shut = UI.label({
		Name = "Shut", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, x, 0.5, 0), Size = UDim2.new(1, -x, 0, S.TextH), Text = UI.upper(Locale.T("SHOP_FECHADA")), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, Visible = false, Parent = row,
	})
	return { Frame = row, Icon = icon, Dots = dots, Shut = shut }
end

local function paintDots(host: Frame, left: number, per: number)
	for i = 1, per do
		local dot = host:FindFirstChild("Dot" .. i) or UI.create("Frame", { Name = "Dot" .. i, LayoutOrder = i, Size = UDim2.fromOffset(S.Dot, S.Dot), Skin = false, Parent = host }, { UI.corner(S.Dot), UI.border(C.Ink, 2.5) });
		(dot :: Frame).BackgroundColor3 = if i <= left then C.Action else C.Before
	end
	for _, dot in host:GetChildren() do
		if dot:IsA("Frame") then
			dot.Visible = dot.LayoutOrder <= per
		end
	end
	host:SetAttribute("Left", left)
end

local function buildChip(root: Instance)
	-- TopbarSafeInsets: a tela já vem do tamanho do pedaço livre daquela faixa (sem os botões do Roblox e sem o recorte da câmera)
	local strip = UI.create("ScreenGui", { Name = "AvenidaClock", ScreenInsets = Enum.ScreenInsets.TopbarSafeInsets, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = root.Parent })
	local frame = UI.create("Frame", { Name = "Stock", AnchorPoint = Vector2.new(1, 0), Size = UDim2.fromOffset(S.W, S.LineH), BackgroundTransparency = 1, Visible = false, Parent = strip }, {
		UI.create("UIListLayout", {
			Padding = UDim.new(0, S.Gap), FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Right, VerticalAlignment = Enum.VerticalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	})
	local function text(name: string, order: number, color: Color3): TextLabel
		return UI.label({ Name = name, LayoutOrder = order, Size = UDim2.fromOffset(S.TimeW, S.TextH), Text = "", Font = UI.TitleFont, TextColor3 = color, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Right, Visible = false, Parent = frame })
	end
	local image = UI.create("ImageLabel", { Name = "Event", LayoutOrder = 1, Size = UDim2.fromOffset(S.LineH + 4, S.LineH + 4), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, Visible = false, Parent = frame })
	chip = {
		Frame = frame, Strip = strip, Image = image, Caption = text("Caption", 2, C.White), Rows = { shopRow(frame, "Big", 3), shopRow(frame, "Small", 4) }, Timer = text("Timer", 5, C.Action),
	}
	fitChip()
	strip:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitChip)
end

type Shop = { Id: string, Left: number, Per: number, Shut: boolean }

-- uma loja da zona do jogador, a grande ou a lojinha, ou nil na praça
local function currentShop(id: string?): Shop?
	if not id then
		return nil
	end
	local shops = workspace:FindFirstChild(ShopBook.Folder(id))
	local model = shops and shops:FindFirstChild(id)
	local per = ShopBook.PerRound(id)
	local left = if model then tonumber(model:GetAttribute("Stock")) else nil
	-- o tutorial na Pastelaria nunca fica sem loja (o servidor não limita): a linha mostra aberta e cheia
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local exempt = id == Config.Tutorial.TargetShop and type(step) == "number" and step <= Config.Tutorial.Steps
	local closed = model ~= nil and model:GetAttribute("Closed") == true
	local _, shut = StockRules.Line(left, closed, per, exempt)
	return { Id = id, Left = if exempt then per elseif shut then 0 else math.min(left or per, per), Per = per, Shut = shut }
end

local EVENTS = { -- o que está chegando, em ordem: o primeiro que tiver tempo é o recado
	{ Source = "Robo", Text = "ROBO_CLOCK", Image = "robo" },
	{ Source = "Truck", Text = "ARMORED_CLOCK", Image = "carro_forte" },
	{ Source = "Clima", Text = "CLIMA_CLOCK", Image = "clima" },
}

local function refreshChip()
	local c = chip
	if not c then
		return
	end
	local function say(label: TextLabel, text: string)
		label.Visible = true
		if label.Text ~= text then
			label.Text = text
			label.Size = UDim2.fromOffset(wide(text, S.TextH) + 6, S.TextH)
		end
	end
	for _, event in EVENTS do
		local source = (Hud :: any)[event.Source]
		local left = source and source()
		if left then
			c.Image.Image = AssetIds[event.Image] or ""
			c.Image.Visible = c.Image.Image ~= ""
			say(c.Caption, UI.upper(Locale.T(event.Text)))
			say(c.Timer, Locale.Time(left))
			c.Rows[1].Frame.Visible, c.Rows[2].Frame.Visible = false, false
			c.Frame.Visible = true
			return
		end
	end
	c.Image.Visible, c.Caption.Visible = false, false
	local shops = workspace:FindFirstChild("Shops")
	local endsAt = if shops and not stockHidden then tonumber(shops:GetAttribute("RoundEndsAt")) else nil
	local zone = ZoneLight.Current()
	-- a loja grande e a lojinha da zona; no tutorial só a grande: o primeiro alvo é um só
	local step = Players.LocalPlayer:GetAttribute("Tutorial")
	local learning = type(step) == "number" and step <= Config.Tutorial.Steps
	local any, short = false, false
	for i, shop in { if endsAt then currentShop(SHOP_OF_ZONE[zone]) or false else false, if endsAt and not learning then currentShop(ShopBook.InZone(zone)) or false else false } :: { any } do
		local row = c.Rows[i]
		row.Frame.Visible = shop ~= false
		if shop then
			any, short = true, short or shop.Left < shop.Per
			local heist = HeistBook.Find(shop.Id)
			row.Icon.Image = heist and AssetIds[heist.Icon] or ""
			row.Dots.Visible, row.Shut.Visible = not shop.Shut, shop.Shut
			row.Frame.Size = UDim2.fromOffset(S.LineH + S.IconGap + (if shop.Shut then S.ShutW else shop.Per * (S.Dot + S.DotGap) - S.DotGap), S.LineH)
			paintDots(row.Dots, shop.Left, shop.Per)
		end
	end
	-- o tempo só interessa quando falta alguma coisa
	if any and short and endsAt then
		say(c.Timer, Locale.Time(math.max(0, endsAt - workspace:GetServerTimeNow())))
	else
		c.Timer.Visible = false
	end
	c.Frame.Visible = any
end

function Hud.SetStockHidden(hidden: boolean)
	if stockHidden ~= hidden then
		stockHidden = hidden
		refreshChip()
	end
end

function Hud.News(on: boolean, who: string?)
	bells[who or "Malas"] = if on then true else nil -- cada um acende e apaga só o seu
	news = next(bells) ~= nil
	if badge then
		badge.Visible = upgrade or news
	end
end

function Hud.Beside(object: GuiObject?)
	if beside and beside ~= object then
		beside.Visible = false
	end
	beside = object
	arrange()
end

function Hud.Slot(): Frame?
	return stats
end

-- (AbsolutePosition, AbsoluteSize) do botão Base, ou nil se o HUD ainda não existe / está escondido
function Hud.BaseRect(): (Vector2?, Vector2?)
	local button = menus.Base
	if button and button.Parent and button.Visible then
		return button.AbsolutePosition, button.AbsoluteSize
	end
	return nil, nil
end

-- com os botões um embaixo do outro, os pequenos ficam ao lado da BASE: enquanto a seta do tutorial aponta para ela, eles saem da frente
function Hud.Lead(on: boolean)
	for _, name in SMALL do
		local button, shown = menus[name], not on and (name ~= "Gifts" or gifts.On)
		if button and button.Visible ~= shown then
			button.Visible = shown
		end
	end
end

-- o presente pula sozinho de tempos em tempos enquanto um espera (quem chama é o StarterPlayerScripts/Gifts, algumas vezes por segundo)
function Hud.Gifts(view: { Text: string, Ready: number }?)
	local button = menus.Gifts
	if not button then
		return
	end
	if gifts.On ~= (view ~= nil) then
		gifts.On = view ~= nil
		button.Visible = gifts.On
		Hud.Place()
		if gifts.On then
			UI.popIn(button)
		end
	end
	if not view then
		return
	end
	local text = button:FindFirstChildOfClass("TextLabel") :: TextLabel
	local ball = gifts.Ball :: Frame
	if text.Text ~= view.Text then
		text.Text = view.Text
	end
	if view.Ready ~= gifts.Ready then
		ball.Visible = view.Ready > 0;
		(ball:FindFirstChild("Text") :: TextLabel).Text = tostring(view.Ready)
		if view.Ready > gifts.Ready then
			UI.pulse(ball, 0.4)
			gifts.Hop = 0 -- mais um: pula já
		end
		gifts.Ready = view.Ready
	end
	local now = os.clock()
	if view.Ready > 0 and now >= gifts.Hop and not UI.lessMotion() then
		gifts.Hop = now + L.GiftRest
		local icon = button:FindFirstChild("Icon") :: GuiObject
		icon.Position, icon.Rotation = UDim2.fromScale(0.5, 0), 0
		local up = TweenInfo.new(0.17, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 1, true) -- dois pulinhos
		TweenService:Create(icon, up, { Position = UDim2.new(0.5, 0, 0, -L.GiftHop) }):Play()
		TweenService:Create(icon, TweenInfo.new(0.1, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 3, true), { Rotation = 7 }):Play()
	end
end

function Hud.Mount(screenGui: ScreenGui)
	screen = screenGui
	buildMenu(screenGui)
	buildStats(screenGui)
	buildTokens(screenGui)
	buildChip(screenGui)
	Hud.Place()
	screenGui:GetPropertyChangedSignal("AbsoluteSize"):Connect(Hud.Place)
	local camera = workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(Hud.Place)
	end
	task.spawn(function()
		while true do
			for _, refresh in { refreshChip, refreshParty, refreshTokens } do
				local ok, err = pcall(refresh)
				if not ok then
					warn("[Hud]", err)
				end
			end
			task.wait(0.25) -- os textos só mudam de segundo em segundo, mas a zona e o estoque pedem resposta rápida
		end
	end)

	if player.Character then
		bindCharacter(player.Character)
	end
	player.CharacterAdded:Connect(bindCharacter)
end

---------------------------------------------------------------------
-- Atualização pelo State
---------------------------------------------------------------------

function Hud.Update(snapshot: { [string]: any })
	if type(snapshot) ~= "table" then
		return
	end
	local wallet = tonumber(snapshot.Wallet)
	if wallet and walletLabel and wallet ~= lastWallet then
		walletLabel.Text = money(wallet)
		arrange()
		if lastWallet and wallet > lastWallet then
			UI.pulse(walletLabel, 0.1)
		end
		lastWallet = wallet
	end
	local character = Players.LocalPlayer.Character
	if not (character and character:GetAttribute("BaseWalkSpeed")) and type(snapshot.Treadmill) == "table" then
		refreshSpeed(TreadmillRules.Speed(tonumber(snapshot.Treadmill.Level) or 0))
	end
	if badge then
		local can = false
		for _, kind in UPGRADES do
			local ok, valid = pcall(PurchaseRules.Validate, snapshot, kind, nil)
			can = can or (ok and valid == true)
		end
		upgrade = can
		badge.Visible = can or news
	end
	if phoneBadge then
		phoneBadge.Visible = MissionRules.Waiting(snapshot.Missions)
	end
	local decoders = snapshot.Decoders
	for _, name in COUNTERS do
		local token = tokens[name]
		if token then
			local count = if name == "Parts" then snapshot.Parts elseif type(decoders) == "table" then decoders[name] else nil
			local now, before = tonumber(count) or 0, lastCounts[name]
			lastCounts[name] = now
			token.Count.Text = Format.Short(now)
			if before and now ~= before then
				token.Until = os.clock() + L.TokenStay
				if now > before then
					UI.pulse(token.Frame, 0.25) -- ganhou mais um: a ficha pula
				end
			end
		end
	end
	refreshTokens()
end

return Hud
