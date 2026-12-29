--[[
	Hud (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A tela fixa do jogo, limpa: o meio é do jogo, e o que abre tela mora dentro do MENU. O lugar de cada coisa vem do Shared/HudLayout:
	  Stats    o dinheiro e, em cima dele, a velocidade: no canto de baixo à esquerda (no toque, em cima do direcional)
	  Left     os dois botões, um do lado do outro, em cima do dinheiro: o do MENU (a janela é o MenuPanel) e o da LOJA. A bolinha vermelha do MENU é a
	           soma do que espera a pessoa lá dentro (Shared/MenuRules); com teclado, a letra M na quina. A LOJA só existe com alguma coisa à venda.
	           No celular estreito, o cartãozinho que mora do lado do boneco fica no lugar da LOJA: ela sai enquanto ele está ali
	  Stamina  o fôlego: só enquanto não está cheio, em cima das armas
	  Right    a ficha das peças, do lado dos botões: só um instante, quando elas mudam. (Os decodificadores moram na bolsinha do cinto: WeaponBar)
	O canto de cima à direita (AvenidaClock, na faixa dos botões do Roblox) tem um recado por vez: o evento que está chegando (Hud.Truck,
	Hud.Clima) ou, dentro de uma zona, o que ainda tem nas lojas dela, com o tempo até encherem só quando alguma não está cheia.
	  Hud.Mount(screenGui)  - cria tudo (chamar uma vez; o ScreenGui deve ter IgnoreGuiInset = true)
	  Hud.Update(snapshot)  - recebe o State do servidor
	  Hud.OnMenu, OnStore   - o toque em cada botão
	  Hud.On.Base, On.Heists, On.Gifts... - o que cada ladrilho do MENU abre (os nomes são os do MenuRules.Tiles); sem função, o ladrilho não aparece
	  Hud.OnBase, OnPhone, OnDance, OnSettings, OnGifts - os mesmos, pelo nome de antes (valem quando não há o de cima)
	  Hud.News(sim, quem)   - alguém tem novidade em casa (a mala destrancada, a parada do túnel): conta 1 no ladrilho da BASE
	  Hud.Gifts(view)       - os presentes: { Text = o tempo do próximo, Ready = quantos esperam }; nil = ainda não há
	  Hud.Count(ladrilho, n) - quantas coisas de outra tela esperam a pessoa (0 = nenhuma): vai para a bolinha dela e para a soma ("Store" = a da LOJA)
	  Hud.Waiting()         - as contas de agora: { [ladrilho] = quantos } e a soma; Hud.GiftView(): a dos presentes; Hud.OnWaiting é chamada quando mudam
	  Hud.Truck, Hud.Clima  - devolvem quantos segundos faltam para o carro-forte e para o clima maluco, ou nil
	  Hud.Dock(nome, tamanho ou nil, bolsinha?) - quem está no meio de baixo (as armas, a barra da esteira): o resto da pilha sobe para cima dele
	  Hud.Screen(dock?, bolsinha?) - a tela de agora, para o HudLayout.Of
	  Hud.Ledge()           - (px) onde acaba a pilha do meio de baixo
	  Hud.Place()           - põe tudo no lugar (a tela mudou de tamanho)
	  Hud.MenuRect()        - posição e tamanho do botão do MENU na tela; Hud.Hop(): ele dá um pulinho (algo foi parar dentro dele)
	  Hud.BaseRect()        - para onde a seta do tutorial aponta: o MENU ou, com ele aberto, o ladrilho BASE (Hud.BaseSpot, o MenuPanel que diz; o
	                          terceiro valor é true)
	  Hud.Lead(sim)         - enquanto a seta aponta, a ficha das peças sai da frente dela
	  Hud.CenterTop()       - onde começa o topo do meio
	  Hud.SetStockHidden(b) - com o malote na mão as lojas somem do canto
	O estoque lê Workspace.Shops.RoundEndsAt e o atributo Stock da loja contra o relógio do servidor; o fôlego, os atributos do personagem.
	Textos pelo Locale; ícones por AssetIds[nome] (sem ID, mostra um rótulo curto de texto).
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local ShopBook = require(Shared:WaitForChild("ShopBook"))
local StockRules = require(Shared:WaitForChild("StockRules"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local player = Players.LocalPlayer
local Hud = {}
Hud.On = {} :: { [string]: () -> () }
Hud.OnMenu = nil :: (() -> ())?
Hud.OnBase = nil :: (() -> ())?
Hud.OnPhone = nil :: (() -> ())?
Hud.OnSettings = nil :: (() -> ())?
Hud.OnStore = nil :: (() -> ())?
Hud.OnDance = nil :: (() -> ())?
Hud.OnGifts = nil :: (() -> ())?
Hud.OnWaiting = nil :: (() -> ())?
Hud.BaseSpot = nil :: (() -> (Vector2?, Vector2?))?
Hud.Truck = nil :: (() -> number?)?
Hud.Clima = nil :: (() -> number?)?
Hud.Robo = nil :: (() -> number?)?

local C = UI.Colors
local L = Config.UI.Hud
local S = Config.UI.Stock
local B = Config.UI.Menu.Button
local MIDDLE = Vector2.new(0.5, 0.5)
local SPEED = Color3.fromHex("#5FE1FF")
local ROLL, FAR = 0.35, 5 -- (s) a virada do número da velocidade; mais que FAR km/h de uma vez, ele corre em vez de virar
-- as telas que podem entrar por cima dos dois botões: a nota, os cartões do amanhã e da comunidade e a oferta (no celular estreito, na LOJA) e a placa do Banco (só em pé)
local OVER = { "AvenidaRate", "AvenidaAmanha", "AvenidaClube", "AvenidaOffer", "AvenidaCofrao" }

local screen: ScreenGui? = nil
local tv = GuiService:IsTenFootInterface() -- console: a TV pode cortar as beiradas
local stats: Frame? = nil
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
local token: { Host: Frame, Count: TextLabel, Until: number }? = nil -- a ficha das peças
local doors: Frame? = nil -- os dois botões
local doorSize = Vector2.zero -- o lado e a letra com que eles foram desenhados: outra tela, outro tamanho, desenha de novo
local menuButton: TextButton? = nil
local marks: { [string]: (string) -> () } = {} -- escreve na bolinha de cada um: Menu e Store
local parked: { [Instance]: Vector2 } = {} -- onde estava, na última olhada, o que pode entrar por cima deles
local state: any = nil -- o último State
local bells: { [string]: boolean } = {} -- quem tem novidade em casa: a mala destrancada, a parada pronta do túnel
local counts: { [string]: number } = {} -- o que espera nas outras telas (Hud.Count)
local waiting: { [string]: number } = {}
local total = 0
local gifts: { Text: string, Ready: number }? = nil
local leading = false -- a seta do tutorial está apontando
local lastWallet: number? = nil
local lastParts: number? = nil
local characterConns: { RBXScriptConnection } = {}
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

-- o dinheiro por inteiro; de um bilhão em diante, curto: no celular a letra ficaria miúda
local function money(n: number): string
	return "$" .. (if n >= 1e9 then Format.Short(n) else Format.Number(n, 0, if Locale.Language() == "pt" then "." else ","))
end

local function digits(n: number): string -- a velocidade: até um milhão, inteira
	return Format.Digits(n, if Locale.Language() == "pt" then "." else ",")
end

-- a largura de um texto na letra dos títulos
local function wide(text: string, size: number): number
	return TextService:GetTextSize(text, size, UI.TitleFont, Vector2.new(4000, 200)).X
end

---------------------------------------------------------------------
-- O lugar de cada coisa
---------------------------------------------------------------------

local pouch: HudLayout.Pouch? = nil -- a bolsinha dos decodificadores, no fim do cinto (WeaponBar)
function Hud.Screen(dock: Vector2?, bag: HudLayout.Pouch?): HudLayout.Screen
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
		W = area.X, H = area.Y, Touch = UserInputService.TouchEnabled, Scale = UI.currentScale(), Inset = UI.TOP_INSET, Dock = size.Y, DockW = size.X, Pouch = bag or pouch,
		Edge = if tv then { area.X * HudLayout.Tv, area.Y * HudLayout.Tv } else nil,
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
	seat(bag, amount, Z.Bag, Z.Bag, Z.MoneyH, Z.W - Z.Bag - 4)
	local after = wide(unit.Text, Z.UnitH) + 4
	local number, word = math.min(wide(value.Text, Z.SpeedH) + 4, Z.W - Z.Bag - 4 - after), Z.UnitH + 3 -- (o número de um nível alto da base encolhe para a linha caber)
	seat(shoe, value, Z.Bag, Z.Shoe, Z.SpeedH, number)
	unit.Position, unit.Size = UDim2.new(0, Z.Bag + 4 + number, 0.5, (Z.SpeedH - Z.UnitH) * 0.36), UDim2.fromOffset(after, Z.UnitH) -- na linha do pé do número
	unit.Visible = not tag.Visible -- o turbo fica no lugar do "km/h": a linha não cresce
	tag.Position, tag.Size = UDim2.new(0, Z.Bag + 4 + number, 0.5, 0), UDim2.fromOffset(wide(tag.Text, word) + 4, word)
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
	c.Frame.Position = UDim2.new(1, -S.Margin - (if tv then UI.area(screen).X * HudLayout.Tv else 0), 0, math.max(0, math.floor((high - S.LineH * scale * fit) / 2)))
end

-- as bolinhas: na do MENU, a soma do que está lá dentro; na da LOJA, só o dela
local function showMarks()
	for name, show in marks do
		show(MenuRules.Mark(if name == "Menu" then total else waiting[name] or 0))
	end
end

local buildDoors: (number, number, number) -> ()
function Hud.Place()
	local at = HudLayout.Of(Hud.Screen())
	local k = UI.currentScale()
	local size = Vector2.new(math.ceil(at.Menu.W / k), math.ceil(at.Word / k)) -- inteiros: o Roblox corta a fração
	if screen and size ~= doorSize then
		doorSize = size
		buildDoors(size.X, size.Y, (at.Store.X - at.Menu.X) / k)
	end
	put(doors, at.Row)
	put(stats, at.Stats)
	put(breath, at.Breath)
	put(token and token.Host, at.Tokens)
	arrange()
	fitChip()
end

function Hud.Dock(name: string, size: Vector2?, bag: HudLayout.Pouch?)
	if name == "Weapons" then
		pouch = bag
	end
	docks[name] = size :: any
	Hud.Place()
end

function Hud.Ledge(): number
	local at = HudLayout.Of(Hud.Screen())
	return at.Ledge or (if breath and breath.Visible then at.Breath.Y else at.Breath.Y + at.Breath.H)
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
	local base = tonumber(player:GetAttribute("BaseLevel")) or 1
	-- (o que as pernas ganham com a base fica fora: o número é o mesmo da tela da esteira)
	local now, last = if speed then TreadmillRules.Shown(speed - LevelRules.Legs(base), base) else nil, lastSpeed
	if not label or not now or now == last then
		return
	end
	lastSpeed = now
	local function paint(n: number)
		label.Text = digits(math.floor(n + 0.5))
		arrange()
	end
	if last and math.abs(now - last) > FAR then
		UI.countTo(label, last, now, 0.6, paint)
	else
		UI.countTo(label, now, now, 0, paint) -- para a conta que estava correndo
		if last and not UI.lessMotion() then
			roll(label, digits(last))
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
	table.insert(characterConns, player:GetAttributeChangedSignal("BaseLevel"):Connect(speed))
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

-- sem a imagem: a mesma ideia em quadros, as três ondas (aqui, faixas) com a máscara no meio
local function mask(parent: Instance, side: number)
	local host = UI.create("Frame", { Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(side * 0.72, side * 0.6), Rotation = -4, BackgroundTransparency = 1, ZIndex = 3, Parent = parent })
	for i, color in { "#FFC928", "#2F3C86", "#FFF3D2" } do
		local stripe = UI.create("Frame", {
			Name = "Stripe" .. i, Position = UDim2.fromScale(0, (i - 1) * 0.36), Size = UDim2.fromScale(1, 0.28), BackgroundColor3 = Color3.fromHex(color), Skin = false, ZIndex = 3, Parent = host,
		}, { UI.corner(99), UI.border(C.Ink, 3) })
		for eye = 1, if i == 2 then 2 else 0 do
			UI.create("Frame", { Name = "Eye", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.2 + eye * 0.2, 0.5), Size = UDim2.fromOffset(side * 0.1, side * 0.1), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = stripe }, { UI.corner(99) })
		end
	end
end

-- os dois botões: o quadrado com o desenho, o nome embaixo, pisando na beirada, e a bolinha na quina
function buildDoors(side: number, word: number, step: number)
	if doors then
		doors:Destroy()
	end
	local host = column("Left", screen :: ScreenGui)
	doors = host
	local function door(name: string, at: number, tone: string, image: string, text: string, press: () -> ()): TextButton
		local button = Toy.Card(host, {
			Name = name, AnchorPoint = MIDDLE, Position = UDim2.fromOffset(at + side / 2, side / 2), Size = UDim2.fromOffset(side, side), Radius = math.floor(side * B.Round), Edge = B.Edge,
		}, tone, press)
		if image ~= "" then
			UI.create("ImageLabel", {
				Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.fromScale(B.Art, B.Art), BackgroundTransparency = 1, Image = image, ScaleType = Enum.ScaleType.Fit, ZIndex = 3, Parent = button,
			})
		else
			mask(button, side)
		end
		UI.label({
			Name = "Word", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, -B.Over / UI.currentScale()), Size = UDim2.fromOffset(side * 1.3, word), Text = text, Font = UI.TitleFont, TextColor3 = C.Paper, StrokeThickness = 3.5,
			ZIndex = 4, Parent = button,
		})
		local _, show = Toy.Badge(button, UDim2.new(1, -side * 0.06, 0, side * 0.06), math.floor(side * B.Badge))
		marks[name] = show
		return button
	end
	local menu = door("Menu", 0, B.Tone, AssetIds.mi_menu or "", Locale.T("MENU_TITLE"), function()
		if Hud.OnMenu then
			Hud.OnMenu()
		end
	end)
	menuButton = menu
	local pad = UserInputService.PreferredInput == Enum.PreferredInput.Gamepad
	local fine, picture = pcall(UserInputService.GetImageForKeyCode, UserInputService, (Enum.KeyCode :: any)[Config.UI.Menu.Keys[2]])
	if pad and fine and picture ~= "" then -- no controle, o desenho do botão que abre (o do aparelho: Xbox, PlayStation)
		UI.create("ImageLabel", {
			Name = "Key", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(6, 5), Size = UDim2.fromOffset(38, 38), BackgroundTransparency = 1, Image = picture, ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = menu,
		})
	elseif UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled then
		UI.label({ Name = "Key", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(4, 3), Size = UDim2.fromOffset(22, 19), Font = UI.TitleFont, StrokeThickness = 3, Text = Config.UI.Menu.Keys[1], ZIndex = 5, Parent = menu })
	end
	if StoreRules.Open(Config.Store) then
		door("Store", step, B.StoreTone, MenuRules.Picture({ "mi_loja", "loja" }), Locale.T("HUD_STORE"), function()
			if Hud.OnStore then
				Hud.OnStore()
			end
		end)
	end
	showMarks()
end

-- o botão que ficou embaixo de um cartão parado sai, e volta quando o cartão vai embora (o que só passa por cima, entrando ou saindo, não conta)
local function refreshDoors()
	local gui = player:FindFirstChild("PlayerGui")
	local before, covers = parked, {}
	parked = {}
	for _, name in OVER do
		local home = gui and gui:FindFirstChild(name)
		for _, card in if home then home:GetChildren() else {} do
			if card:IsA("GuiObject") and card.Visible and card.AbsoluteSize.Y < Hud.Screen().H / 2 then -- (o clarão da cena do Banco enche a tela)
				parked[card] = card.AbsolutePosition
				if before[card] == card.AbsolutePosition then
					table.insert(covers, { X = card.AbsolutePosition.X, Y = card.AbsolutePosition.Y, W = card.AbsoluteSize.X, H = card.AbsoluteSize.Y })
				end
			end
		end
	end
	for _, button in if doors then doors:GetChildren() else {} do
		local word = button:FindFirstChild("Word")
		if word and button:IsA("GuiButton") then
			local at, size = button.AbsolutePosition, button.AbsoluteSize
			local place, free = { X = at.X, Y = at.Y, W = size.X, H = word.AbsolutePosition.Y + word.AbsoluteSize.Y - at.Y }, true
			for _, cover in covers do
				free = free and not HudLayout.Hit(cover, place)
			end
			button.Visible = free
		end
	end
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
	walletFrame, walletIcon, walletLabel = line("Wallet", MenuRules.Picture({ "mi_dinheiro", "malote", "kit_i_malote" }), Locale.T("HUD_ICON_Wallet"), -4, C.Gain, 4)
	walletLabel.Text = money(0)
	partyTag = UI.label({
		Name = "Party", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.new(1, 14, 0, 25), Position = UDim2.new(0.5, 0, 1, 6), Font = UI.TitleFont, StrokeThickness = 3.5,
		Text = "", TextColor3 = C.Action, Visible = false, ZIndex = 4, Parent = walletIcon,
	})
	speedFrame, speedIcon, speedLabel = line("Speed", MenuRules.Picture({ "mi_velocidade", "tenis", "esteira" }), "", -6, SPEED, 3.5) -- treina na esteira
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

-- a ficha das peças: o desenho com o número do lado
local function buildToken(root: Instance)
	local host = column("Right", root)
	host.Visible = false
	UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.fromOffset(L.CounterH, L.CounterH), Position = UDim2.fromScale(0, 0.5), TextColor3 = C.Teal, ZIndex = 2, Parent = host,
	}, MenuRules.Picture({ "mi_pecas", "pecas" }), Locale.T("HUD_ICON_Parts"))
	token = { Host = host, Until = 0, Count = UI.label({
		Name = "Count", AnchorPoint = Vector2.new(0, 0.5), Size = UDim2.new(1, -L.CounterH - 4, 0, 30), Position = UDim2.new(0, L.CounterH + 4, 0.5, 0), Font = UI.TitleFont, Text = "0", StrokeThickness = 3.5,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = host,
	}) }
end

local function refreshToken()
	local t = token
	if not t then
		return
	end
	local on = os.clock() < t.Until and not leading
	if on and not t.Host.Visible then
		UI.popIn(t.Host)
	end
	t.Host.Visible = on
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

---------------------------------------------------------------------
-- O que espera a pessoa: as bolinhas do MENU
---------------------------------------------------------------------

local function recount()
	local more = table.clone(counts)
	for _ in bells do
		more.Base = (more.Base or 0) + 1
	end
	if gifts then
		more.Gifts = (more.Gifts or 0) + gifts.Ready
	end
	waiting, total = MenuRules.Waiting(state, more)
	showMarks()
	if Hud.OnWaiting then
		Hud.OnWaiting()
	end
end

function Hud.Waiting(): ({ [string]: number }, number)
	return waiting, total
end

function Hud.News(on: boolean, who: string?)
	local name = who or "Malas" -- cada um acende e apaga só o seu
	if (bells[name] == true) ~= (on == true) then
		bells[name] = if on then true else nil
		recount()
	end
end

function Hud.Count(name: string, count: number)
	if (counts[name] or 0) ~= count then
		counts[name] = if count > 0 then count else nil
		recount()
	end
end

-- os presentes por tempo de jogo (quem chama é o StarterPlayerScripts/Gifts, algumas vezes por segundo)
function Hud.Gifts(view: { Text: string, Ready: number }?)
	local before = gifts
	gifts = view
	if (before and before.Ready) ~= (view and view.Ready) or (before and before.Text) ~= (view and view.Text) then
		recount()
	end
end

function Hud.GiftView(): { Text: string, Ready: number }?
	return gifts
end

function Hud.Hop()
	if menuButton then
		UI.pulse(menuButton, 0.14)
	end
end

function Hud.MenuRect(): (Vector2?, Vector2?)
	local button = menuButton
	if button and button.Parent then
		return button.AbsolutePosition, button.AbsoluteSize
	end
	return nil, nil
end

function Hud.BaseRect(): (Vector2?, Vector2?, boolean)
	local at, size = nil, nil
	if Hud.BaseSpot then
		at, size = Hud.BaseSpot()
	end
	if at then
		return at, size, true
	end
	at, size = Hud.MenuRect()
	return at, size, false
end

function Hud.Lead(on: boolean)
	if leading ~= on then
		leading = on
		refreshToken()
	end
end

function Hud.Mount(screenGui: ScreenGui)
	screen = screenGui
	buildStats(screenGui)
	buildToken(screenGui)
	buildChip(screenGui)
	Hud.Place()
	screenGui:GetPropertyChangedSignal("AbsoluteSize"):Connect(Hud.Place)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(function() -- pegou (ou largou) o controle: a dica do MENU muda
		doorSize = Vector2.zero
		Hud.Place()
	end)
	local camera = workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(Hud.Place)
	end
	task.spawn(function()
		while true do
			for _, refresh in { refreshChip, refreshParty, refreshToken, refreshDoors } do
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
	state = snapshot
	recount()
	local parts, t = tonumber(snapshot.Parts) or 0, token
	if t and parts ~= lastParts then
		t.Count.Text = Format.Short(parts)
		if lastParts then
			t.Until = os.clock() + L.TokenStay
			if parts > lastParts then
				UI.pulse(t.Host, 0.25) -- ganhou mais: a ficha pula
			end
		end
		lastParts = parts
	end
	refreshToken()
end

return Hud
