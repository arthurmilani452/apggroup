--[[
	PhonePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os GOLPES: no alto, o mapa da avenida (a praça e as zonas, cada loja no lugar e no lado dela, a cara da pessoa andando na pista); tocar numa zona
	mostra embaixo os golpes dela em cartões grandes, com a foto, quanto paga e o que falta: a arma recomendada que a pessoa ainda não tem, a hora
	em que a loja fechada volta, ou que já tem gente lá. O perigo (as sirenes) é o da zona. Na praça ficam a base, o Ferro-Velho e quem roubou a pessoa.
	Tudo sai dos dados (Shared/HeistBook): loja nova aparece sozinha no mapa e na zona dela.
	Tocar num cartão traça a rota (RouteGuide) e fecha a janela; tocar no que já está marcado para a rota. Só mostra e guia: quem decide se um
	roubo vale é o servidor.
	  PhonePanel.Toggle(aba?)       - abre ou fecha. Com State.Missions a janela tem abas: GOLPES, MISSÕES (MissionBoard) e, com State.Mark, MEU
	                                  CARTÃO (CardPanel)
	  PhonePanel.Show(aba, desenho?) - abre nela, ou passa para ela se já estiver aberta; desenho = o que o MEU CARTÃO mostra primeiro
	  PhonePanel.Update(snapshot)   - recebe o State (Weapons, Missions); com a aba MISSÕES aberta, refaz os cartões quando algo neles muda
	  PhonePanel.OnTake             - função chamada ao tocar em PEGAR: recebe o número da missão ou "Kit" (só pede; quem paga é o servidor)
	  PhonePanel.BaseTag            - função que diz o que a etiqueta do cartão "Minha base" mostra (o tempo da mala: Malas.Tag), ou nil
	  PhonePanel.Wanted / Portrait  - a foto de quem roubou a pessoa, a primeira da praça (RevengeFX)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local RevengeRules = require(Shared:WaitForChild("RevengeRules"))
local RoboRules = require(Shared:WaitForChild("RoboRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local cardLoaded, CardPanel = pcall(function() -- o cartão do ladrão: se ele falhar, o mural continua com as outras abas
	return require(script.Parent:WaitForChild("CardPanel")) :: any
end)
if not cardLoaded then
	warn("[PhonePanel] CardPanel falhou ao carregar:", CardPanel)
end

local PhonePanel = {}
PhonePanel.OnTake = nil :: ((number | string) -> ())?
PhonePanel.BaseTag = nil :: (() -> string?)?
-- a vingança (o RevengeFX põe): quem está marcado e no servidor agora, e o retrato de verdade dele
PhonePanel.Wanted = nil :: (() -> RevengeRules.Live?)?
PhonePanel.Portrait = nil :: ((Instance, number, { [string]: any }) -> GuiObject)?
PhonePanel.Pages = {} :: { [string]: (open: any) -> () } -- as outras abas do mural: a QUADRILHA (GangPanel)

local C = UI.Colors
local S = Config.UI.Phone
local M = S.Map
local PLAZA = 0 -- a "zona" da praça: a base e o Ferro-Velho
local LEFT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center
local WHITE = Color3.new(1, 1, 1)

local weapons: any = nil
local kmh = 0 -- a velocidade que a tela dela mostra
local missions: any = nil -- State.Missions; sem ele (tutorial, servidor antigo) o celular é só os golpes, sem abas
local shell: PanelKit.PanelShell? = nil
local redraw: (() -> ())? = nil -- só com a aba MISSÕES aberta
local card: any = nil -- { Mark = State.Mark, Farm, Weapons }: o cartão do ladrão; sem ele, sem a aba
local recard: ((any) -> ())? = nil -- só com a aba MEU CARTÃO aberta
local turn: ((string) -> ())? = nil -- troca a aba da janela aberta

-- Zone = a da loja (a praça é a 0); Set muda o botão desenhado no pé do cartão
type Tile = {
	Goal: string, Zone: number, Heist: HeistBook.Heist?, Button: any, Set: (string, string) -> (), Shade: Frame, Tag: Frame, TagText: TextLabel, Shot: GuiObject, Weapon: Frame?, Wanted: boolean?, Press: () -> (),
}
type Spot = { Goal: string, Icon: ImageLabel, Ring: UIStroke }

---------------------------------------------------------------------
-- O mapa da avenida: um bloco por zona, na ordem de quem sai da praça; o bloco é o botão que escolhe a zona
---------------------------------------------------------------------

-- a zona de um X do mundo e em que ponto dela (0 a 1) ele fica
local function zoneAt(x: number): (number, number)
	local start, long = Config.Map.AvenueStartX, Config.Map.ZoneLength
	if x < start then
		return PLAZA, math.clamp((x - M.PlazaFrom) / (start - M.PlazaFrom), 0, 1)
	end
	local zone = math.min(Config.Map.ActiveZones, math.floor((x - start) / long) + 1)
	return zone, math.clamp((x - start) / long - (zone - 1), 0, 1)
end

-- as lojas do mesmo lado da rua não se encostam: a fila abre até caber, sem mudar a ordem. At = o meio de cada uma, em pixels. Devolve o tamanho dos
-- desenhos: onde o bloco é estreito eles encolhem, para um nunca tapar mais que um pedaço do outro
local function spread(list: { { At: number, Goal: string } }, wide: number): number
	table.sort(list, function(a, b)
		return a.At < b.At
	end)
	local size = math.min(M.Icon, wide / (1 + 0.6 * (#list - 1)))
	local low, high = size / 2, wide - size / 2
	local step = math.min(size, (high - low) / math.max(1, #list - 1))
	for i, one in list do
		one.At = math.max(one.At, if i == 1 then low else list[i - 1].At + step)
	end
	for i = #list, 1, -1 do
		list[i].At = math.min(list[i].At, if i == #list then high else list[i + 1].At - step)
	end
	return size
end

local function ramp(tint: { string }): UIGradient
	return UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex(tint[1]), Color3.fromHex(tint[2])), Rotation = 90 })
end

local function slab(parent: Instance, name: string, position: UDim2, size: UDim2, color: Color3, z: number, props: { [string]: any }?, children: { Instance }?): Frame
	local p = props or {}
	p.Name, p.Position, p.Size, p.BackgroundColor3, p.ZIndex, p.Parent, p.BorderSizePixel, p.Skin = name, position, size, color, z, parent, 0, false
	return UI.create("Frame", p, children)
end

-- devolve { Spots, Blocks, Pick(zona), Move() }: o que a página acende e mexe
local function avenue(parent: Instance, wide: number, high: number, tiles: { Tile }, onPick: (number) -> ()): any
	local count = Config.Map.ActiveZones + 1
	local w = wide / count
	local names = w >= M.NameFrom
	local road = (high - (if names then M.NameH else 0)) / 2 -- o meio da pista
	local side = road - M.Road / 2 -- quanto chão tem de cada lado dela
	local map = UI.create("Frame", { Name = "Map", Size = UDim2.fromOffset(wide, high), BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	local blocks: { [number]: any } = {}
	local spots: { Spot } = {}
	for zone = PLAZA, count - 1 do
		local tint = S.Zones[zone + 1]
		local first, last = zone == PLAZA, zone == count - 1
		local block = UI.bare({ Name = "Zone" .. zone, Position = UDim2.fromOffset(zone * w, 0), Size = UDim2.fromOffset(w, high), Radius = 14, ZIndex = 1, Parent = map }, "", function()
			onPick(zone)
		end)
		local floor = slab(block, "Floor", UDim2.new(), UDim2.new(1, 1, 1, 0), WHITE, 1, nil, { ramp(tint) })
		if first or last then -- as pontas do mapa são redondas só do lado de fora
			UI.corner(14).Parent = floor
			slab(block, "Join", UDim2.fromScale(if first then 0.5 else 0, 0), UDim2.new(0.5, 1, 1, 0), WHITE, 1, nil, { ramp(tint) })
		end
		-- manchas claras no chão, para o bloco não ficar chapado: as mesmas em todos, no tom de cada um
		local soil = UI.create("Frame", { Name = "Soil", Size = UDim2.fromOffset(w, 2 * road), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 1, Parent = block })
		for i, spot in { { 0.78, 0.02, 0.86 }, { 0.16, 0.98, 0.7 }, { 0.92, 0.94, 0.42 } } do
			slab(soil, "Spot" .. i, UDim2.fromScale(spot[1], spot[2]), UDim2.fromOffset(spot[3] * w, spot[3] * w), Color3.fromHex(tint[1]):Lerp(WHITE, 0.4), 1, { AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 0.72 }, { UI.corner(999) })
		end
		if first then -- a praça é redonda, e a avenida sai dela
			for i, ring in { { 78, "#F3EAD6" }, { 54, "#6E80AE" } } do
				slab(block, "Plaza" .. i, UDim2.new(0.62, 0, 0, road), UDim2.fromOffset(ring[1], ring[1]), Color3.fromHex(ring[2]), 1 + i, { AnchorPoint = Vector2.new(0.5, 0.5) }, { UI.corner(999) })
			end
		end
		-- a pista entre os dois calçadões, com a faixa amarela
		local from = if first then 0.82 else 0
		slab(block, "Walk", UDim2.new(from, 0, 0, side - 6), UDim2.new(1 - from, 1, 0, M.Road + 12), Color3.fromHex("#F3EAD6"), 2)
		local street = slab(block, "Road", UDim2.new(from, 0, 0, side), UDim2.new(1 - from, 1, 0, M.Road), Color3.fromHex("#3B4058"), 3)
		local dashes = if first then 1 else 5
		for i = 1, dashes do
			slab(street, "Dash", UDim2.new((i - 0.5) / dashes, -7, 0.5, -2), UDim2.fromOffset(14, 4), C.Action, 1)
		end
		if names then
			slab(block, "Shade", UDim2.new(0, 0, 1, -M.NameH), UDim2.new(1, 1, 0, M.NameH), C.Ink, 3, { BackgroundTransparency = 0.5 }, if first or last then { UI.corner(12) } else nil)
			Bits.Text(block, "Name", Locale.T(if first then "PHONE_PLAZA" else "PHONE_ZONE_" .. zone), Bits.Small + 1, { 4, high - M.NameH, w - 8, M.NameH }, { TextXAlignment = CENTER, ZIndex = 5 })
		end
		blocks[zone] = block
	end
	-- cada loja no lugar e no lado dela da rua; na praça, o Ferro-Velho em cima e a base embaixo
	for zone = PLAZA, count - 1 do
		for _, up in { true, false } do
			local list = {}
			for _, tile in tiles do
				local heist = tile.Heist
				local above = if heist then heist.At.Z < 0 else tile.Goal == "JunkShop"
				if tile.Zone == zone and above == up and not tile.Wanted then
					local _, at = zoneAt(if heist then heist.At.X else 0)
					table.insert(list, { Goal = tile.Goal, At = (if heist then at else 0.32) * w })
				end
			end
			local size = spread(list, w)
			for _, one in list do
				local icon = PanelKit.Sticker(blocks[zone], one.Goal, RouteGuide.Icon(one.Goal), UDim2.fromOffset(one.At, if up then side / 2 - 1 else high - (if names then M.NameH else 0) - side / 2 + 1), size, 5)
				local ring = UI.create("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 1, Parent = icon }, { UI.corner(99), UI.border(C.Action, 4) })
				table.insert(spots, { Goal = one.Goal, Icon = icon, Ring = ring:FindFirstChildOfClass("UIStroke") :: UIStroke })
			end
		end
	end
	UI.create("Frame", { Name = "Rim", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = map }, { UI.corner(14), UI.border(C.Ink, 4) })
	-- a zona escolhida: a moldura dourada, com a ponta virada para os cartões dela
	local frame = UI.create("Frame", { Name = "Picked", Size = UDim2.fromOffset(w, high), BackgroundTransparency = 1, ZIndex = 7, Parent = map }, { UI.corner(14), UI.border(C.Action, 5) })
	slab(frame, "Tip", UDim2.new(0.5, -10, 1, -4), UDim2.fromOffset(20, 20), C.Action, 1, { Rotation = 45 })
	local face = PanelKit.Face(map, Players.LocalPlayer.UserId, UDim2.new(), M.Face, 8, 99)
	face.AnchorPoint = Vector2.new(0.5, 0.5)

	local made = { Spots = spots, Blocks = blocks, W = wide, H = high }
	function made.Pick(zone: number)
		frame.Position = UDim2.fromOffset(zone * w, 0)
	end
	function made.Move() -- onde a pessoa está agora
		local root = PanelKit.RootPart()
		face.Visible = root ~= nil
		if root then
			local zone, at = zoneAt(root.Position.X)
			face.Position = UDim2.fromOffset(math.clamp((zone + (if zone == PLAZA then 0.3 + at * 0.6 else at)) * w, M.Face / 2 + 4, wide - M.Face / 2 - 4), road)
		end
	end
	return made
end

---------------------------------------------------------------------
-- O cartão de um golpe: a foto do lugar, o nome, quanto paga, o que falta e, no pé, o botão desenhado (o cartão inteiro é o botão)
---------------------------------------------------------------------
local function build(parent: Instance, goal: string, zone: number): Tile
	local heist = HeistBook.Find(goal)
	local tile: any = { Goal = goal, Heist = heist, Zone = zone }
	local button = Toy.Card(parent, { Name = goal, Visible = false, ZIndex = 4 }, Color3.fromHex(S.Zones[zone + 1][3]), function()
		tile.Press()
	end)
	tile.Button = button
	local shot = UI.create("Frame", { Name = "Shot", BackgroundColor3 = C.Ink, BackgroundTransparency = 0.72, BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = button }, { UI.corner(10), UI.border(C.Ink, 3) })
	local picture: any = Toy.Image(shot, "Picture", Toy.Photo(goal), { Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	UI.corner(10).Parent = picture
	if picture.Image == "" then -- o lugar que ainda não tem foto mostra o desenho dele
		picture:Destroy()
		picture = PanelKit.Sticker(shot, "Picture", RouteGuide.Icon(goal), UDim2.fromScale(0.5, 0.5), 10, 1)
		picture.Size = UDim2.fromScale(1, 0.92)
	end
	tile.Shot = picture
	-- fechada: a foto escurece, com o cadeado
	tile.Shade = slab(shot, "Shade", UDim2.new(), UDim2.fromScale(1, 1), C.Ink, 3, { BackgroundTransparency = 0.35, Visible = false }, { UI.corner(10) })
	PanelKit.Sticker(tile.Shade, "Lock", Bits.Icon("cadeado", "kit_i_cadeado"), UDim2.fromScale(0.5, 0.5), 78, 1)
	if heist then
		-- a arma recomendada (a da placa da loja): só aparece enquanto falta. O golpe continua possível sem ela
		local want = slab(shot, "Weapon", UDim2.new(0, 0, 1, -S.WantH), UDim2.new(1, 0, 0, S.WantH), C.Ink, 4, { BackgroundTransparency = 0.2 }, { UI.corner(10) })
		PanelKit.Sticker(want, "Icon", ShopView.WeaponIcons[heist.Weapon], UDim2.new(0, S.WantH * 0.58, 0.5, -2), S.WantH * 1.1, 2, -8)
		tile.Weapon = want
	end
	tile.Tag, tile.TagText = Bits.Tag(button, "Tag", Locale.T("PHONE_PICK"), "Lendario", UDim2.new(), 40, 8, -4)
	tile.Tag.Visible = false
	local act = Toy.Card(button, { Name = "Act", ZIndex = 4, Radius = 12 }, "Raro")
	local words = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.new(1, -14, 0, 31), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 2, Parent = act })
	tile.Set = function(tone: string, text: string)
		Skin.Tone(act, if tone == "Off" then C.Off else tone)
		words.Text = text
	end
	return tile
end

-- arruma o cartão no lugar dele. Largo (um ou dois na zona), a foto fica do lado das palavras; senão, em cima delas
local function place(tile: Tile, box: { number })
	local w, h, pad = box[3], box[4], 12
	local button, heist = tile.Button, tile.Heist
	button.Position, button.Size = UDim2.fromOffset(box[1], box[2]), UDim2.fromOffset(w, h)
	for _, name in { "Title", "Prize" } do
		local old = button:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	local beside = w >= S.WideFrom
	local bottom = h - pad - 6
	local shotW = if beside then math.floor(w * 0.52) else w - 2 * pad
	local name = UI.upper(RouteGuide.Name(tile.Goal))
	local most = if beside then 40 else S.NameH
	local room = (if beside then w - shotW - 3 * pad - 10 else shotW) - 6
	-- em duas linhas: do lado da foto, ou o nome comprido de quem roubou a pessoa
	local two = string.find(name, " ") ~= nil and (beside or tile.Wanted and Bits.Wide(name, most) > room)
	local nameH = if beside or two then 2 * most else most
	local shotH = if beside then bottom - pad else bottom - pad - S.ActH - nameH - (if tile.Wanted then 16 else S.PrizeH + 20)
	button.Shot.Position, button.Shot.Size = UDim2.fromOffset(pad, pad), UDim2.fromOffset(shotW, shotH)
	local x, wide = if beside then 2 * pad + shotW + 8 else pad, if beside then w - shotW - 3 * pad - 10 else w - 2 * pad
	local y = if beside then pad + 4 else pad + shotH + 6
	local actH = if beside then S.ActH + 8 else S.ActH
	button.Act.Position, button.Act.Size = UDim2.fromOffset(x, bottom - actH), UDim2.fromOffset(wide, actH)
	local align = if beside then LEFT else CENTER
	local letter = if two then most else math.min(most, math.floor(most * room / Bits.Wide(name, most)))
	Bits.Text(button, "Title", name, letter, { x, y, wide, nameH }, { Lines = if two then 2 else 1, TextXAlignment = align })
	local top = y + nameH + (if beside then 8 else 4)
	room = bottom - actH - top - 10
	if heist then
		-- o que o golpe paga a quem tem a base neste nível (LevelRules.Loot), como na entrega
		Bits.Text(button, "Prize", PrizeWords.Money(math.floor(heist.Money * LevelRules.Loot(Players.LocalPlayer:GetAttribute("BaseLevel") :: any) + 0.5)), if beside then 60 else S.PrizeH, { x, top, wide, if beside then room else S.PrizeH }, { TextColor3 = C.Gain, StrokeThickness = 4, TextXAlignment = align })
	elseif not tile.Wanted then -- a base e o Ferro-Velho: para que servem
		Bits.Text(button, "Prize", Locale.T("PHONE_ABOUT_" .. tile.Goal), if beside then 25 else Bits.Small, { x, top, wide, if beside then room else S.PrizeH + 4 }, { Font = UI.NumberFont, StrokeThickness = 2, Lines = if beside then 4 else 2, TextXAlignment = align })
	end
	local want = tile.Weapon
	if want and heist then
		local old = want:FindFirstChild("Need")
		if old then
			old:Destroy()
		end
		local from = S.WantH * 1.2
		Bits.Text(want, "Need", Locale.T("PHONE_NEED", { weapon = Locale.T("WEAPON_" .. heist.Weapon) }), Bits.Small + 1, { from, 0, shotW - from - 6, S.WantH }, { Font = UI.NumberFont, StrokeThickness = 2, Lines = 2, ZIndex = 3 })
	end
end

-- quem roubou a pessoa: o primeiro da praça, com o retrato de verdade, quanto levou e quanto a mais a vingança paga. Se foi com ela fora do jogo, dela não
-- saiu nada: em vez do número, o que ele fez
local function wantedCard(parent: Instance, wanted: any): Tile
	local tile = build(parent, "Plot" .. wanted.Plot, PLAZA)
	local shot = tile.Button.Shot
	tile.Wanted = true
	Skin.Tone(tile.Button, "Perigo")
	tile.Shot.Visible = false
	shot.BackgroundTransparency, shot.BackgroundColor3 = 0, Color3.fromHex("#D9B17E")
	if PhonePanel.Portrait then
		PhonePanel.Portrait(shot, wanted.Id, { Size = UDim2.new(1, 0, 1, -34), ZIndex = 1 }) -- inteiro, em cima da faixa do que ele levou
	end
	local lost = RevengeRules.Lost(wanted)
	local took = slab(shot, "Took", UDim2.new(0, 0, 1, -42), UDim2.new(1, 0, 0, 42), C.Ink, 4, { BackgroundTransparency = 0.2 }, { UI.corner(10) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -16, 0, 28), Text = if lost > 0 then Locale.T("REVENGE_TOOK", { amount = PanelKit.Full(lost) }) else Locale.T("REVENGE_RAIDED"), Font = UI.TitleFont, TextColor3 = Color3.fromHex("#FF97A3"), StrokeThickness = 3, ZIndex = 2, Parent = took })
	return tile
end

-- a sugestão de agora: o golpe aberto que mais paga para a arma que a pessoa tem
local function suggestion(): HeistBook.Heist?
	return if RouteGuide.Playing()
		then HeistBook.Pick(weapons, function(h)
			return RouteGuide.StateOf(h) == "open"
		end, kmh)
		else nil
end

local function refresh(tiles: { Tile }, map: any)
	local marked = RouteGuide.Marked()
	local pick = suggestion()
	local spots: { [string]: Spot } = {}
	for _, spot in map.Spots do
		spots[spot.Goal] = spot
	end
	for _, tile in tiles do
		local heist = tile.Heist
		local mine = marked == tile.Goal
		local state, left = "open", nil :: number?
		if heist then
			state, left = RouteGuide.StateOf(heist)
			if tile.Weapon then
				tile.Weapon.Visible = not HeistBook.Ready(heist, weapons)
			end
		end
		local slow = heist ~= nil and not SpeedGate.May(tile.Goal, kmh)
		local open = state == "open" and not slow
		local best = open and not mine and pick ~= nil and pick.Id == tile.Goal
		if mine then
			tile.Set("Perigo", Locale.T("PHONE_CANCEL"))
		elseif slow then
			tile.Set("Off", Locale.T("PHONE_SPEED", { need = SpeedGate.Need(tile.Goal) })) -- quanto correr para roubar ali
		elseif open then
			tile.Set(if best then "Dinheiro" else "Raro", Locale.T("PHONE_GO"))
		else
			local time = { time = Locale.Time(left or 0) }
			tile.Set("Off", if state == "closed" then Locale.T("PHONE_CLOSED", time) elseif state == "wait" then Locale.T("PHONE_WAIT", time) else Locale.T("PHONE_BUSY"))
		end
		tile.Shade.Visible = not open and not mine
		-- uma etiqueta por cartão: o marcado, a sugestão, o tempo da mala na base e quanto a mais paga quem me roubou
		local tag: string? = nil
		if mine then
			tag = Locale.T("PHONE_STOP")
		elseif tile.Wanted then
			tag = Locale.T("REVENGE_TAG", { n = math.floor(Config.Revenge.Share * 100 + 0.5) })
		elseif best then
			tag = Locale.T("PHONE_PICK")
		elseif tile.Goal == "Base" and PhonePanel.BaseTag then
			tag = PhonePanel.BaseTag()
		end
		tile.Tag.Visible = tag ~= nil
		if tag then
			local long = Bits.Wide(tag, 26) + 32
			tile.TagText.Text = tag
			tile.Tag.Size, tile.Tag.Position = UDim2.fromOffset(long, 40), UDim2.fromOffset(long / 2 - 5, 11)
		end
		(tile.Button:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = if mine then C.Action else C.Ink
		tile.Button:SetAttribute("State", if open or mine then nil else "gray")
		local spot = spots[tile.Goal]
		if spot then
			spot.Icon.ImageTransparency, spot.Icon.ImageColor3 = if open or mine then 0 else 0.3, if open or mine then WHITE else C.Gray
			spot.Ring.Enabled, spot.Ring.Color = mine or best, if mine then C.Action else C.Gain
		end
	end
	map.Move()
end

-- traça a rota até um alvo e fecha a janela; `picture` = o desenho que voa até o cartão da rota
local function go(goal: string, heist: HeistBook.Heist?, picture: GuiObject)
	if not RouteGuide.Playing() then
		PanelKit.Toast("PHONE_TUTORIAL", "info")
		return
	end
	if heist then
		local state, left = RouteGuide.StateOf(heist)
		if state == "busy" then
			PanelKit.Toast("PHONE_BUSY_TOAST")
			return
		elseif state ~= "open" then
			PanelKit.Toast("PHONE_CLOSED_TOAST", "bad", { shop = RouteGuide.Name(goal), time = Locale.Time(left or 0) })
			return
		elseif not SpeedGate.May(goal, kmh) then
			PanelKit.Toast("ROB_SLOW", "bad", { now = kmh, need = SpeedGate.Need(goal) })
			return
		end
	end
	RouteGuide.Fly(RouteGuide.Icon(goal), picture.AbsolutePosition, picture.AbsoluteSize)
	RouteGuide.Mark(goal)
	if shell then
		shell.Close()
	end
end

local function press(tile: Tile)
	if RouteGuide.Marked() == tile.Goal then
		RouteGuide.Mark(nil)
		return
	end
	go(tile.Goal, tile.Heist, tile.Shot)
end

-- o que se vê nos papéis. O State chega a toda hora (o dinheiro sobe): sem isto os botões seriam refeitos debaixo do dedo
local function mark(state: any): string
	local days, noel = state.Days or {}, state.Natal or {}
	local parts = { tostring(state.Kit), tostring(state.Farm), tostring(days.Stamp), tostring(days.Open), tostring(noel.Count), tostring(noel.Ready) }
	for _, m in state.List do
		table.insert(parts, table.concat({ m.Kind, m.Goal, m.Have, m.Money, tostring(m.Paid) }, " "))
	end
	return table.concat(parts, "|")
end

function PhonePanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		weapons, kmh = snapshot.Weapons, SpeedGate.Kmh(snapshot)
		local before = missions
		missions = if type(snapshot.Missions) == "table" then snapshot.Missions else nil
		if missions then
			missions.At = os.clock() -- o relógio das novas anda daqui
			missions.Natal, missions.Farm = snapshot.Natal, snapshot.Farm -- a fila dos dias: o presente do Noel e quanto vale o dinheiro dela
		end
		if redraw and missions and (before == nil or mark(before) ~= mark(missions)) then
			redraw()
		end
		card = if cardLoaded and type(snapshot.Mark) == "table" then { Mark = snapshot.Mark, Farm = snapshot.Farm, Weapons = snapshot.Weapons, Kmh = kmh } else nil
		if recard and card then
			recard(card)
		end
	end
end

-- o DELEGADO ROBÔ no mural: no sábado, quanto falta para ele cair; nos outros dias, o convite
local function roboLine(now: number): string
	if workspace:FindFirstChild("DelegadoRobo") then
		return Locale.T("ROBO_BOARD_NOW")
	elseif RoboRules.Board(now) == "today" then
		local left = RoboRules.Next(now) - now
		return Locale.T("ROBO_BOARD_TODAY", { time = if left < 3600 then Locale.Time(left) else string.format("%dh%02d", left // 3600, left % 3600 // 60) })
	end
	return Locale.T("ROBO_BOARD_WEEK")
end

-- a página dos golpes: o mapa, a linha da zona e os cartões dela
local function heists(open: PanelKit.PanelShell)
	local page = UI.create("Frame", { Name = "Tiles", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	local tiles: { Tile } = {}
	local wanted = PhonePanel.Wanted and PhonePanel.Wanted()
	if wanted then
		table.insert(tiles, wantedCard(page, wanted))
	end
	table.insert(tiles, build(page, "Base", PLAZA))
	table.insert(tiles, build(page, "JunkShop", PLAZA))
	for _, heist in HeistBook.All() do -- as grandes, o museu e as lojinhas, do que paga menos ao que paga mais
		table.insert(tiles, build(page, heist.Id, (zoneAt(heist.At.X))))
	end
	-- começa onde interessa: o marcado, quem roubou a pessoa, a sugestão ou, no tutorial, a primeira zona
	local zone = 1
	local marked, pick = RouteGuide.Marked(), suggestion()
	if wanted then
		zone = PLAZA
	elseif pick then
		zone = (zoneAt(pick.At.X))
	end
	for _, tile in tiles do
		if tile.Goal == marked then
			zone = tile.Zone
		end
	end
	local map: any = nil
	local race: TextLabel? = nil
	local robo: TextLabel? = nil

	local function update()
		local now = workspace:GetServerTimeNow()
		if race then
			race.Text = `{Locale.T("RACE_IN")} {RaceRules.Clock(RaceRules.Eta(now, RaceRules.Next(now)))}`
		end
		if robo then
			robo.Text = roboLine(now)
		end
		refresh(tiles, map)
	end

	-- a linha da zona: o nome, as sirenes do perigo e, na outra ponta, a corrida e o robô (a mesma conta da placa da praça). Em pé não cabe tudo de um
	-- lado ao outro: os recados descem para a linha de baixo. Devolve a altura que ocupou
	local function line(y: number, wide: number, tall: boolean): number
		local old = page:FindFirstChild("Zone")
		if old then
			old:Destroy()
		end
		race, robo = nil, nil
		local high = if tall then 2 * S.LineH else S.LineH
		local row = UI.create("Frame", { Name = "Zone", Position = UDim2.fromOffset(0, y), Size = UDim2.fromOffset(wide, high), BackgroundTransparency = 1, ZIndex = 4, Parent = page })
		local middle = S.LineH / 2
		local x = Bits.Line(row, "Name", nil, if zone == PLAZA then Locale.T("PHONE_PLAZA") else Locale.T("ZONE_" .. zone), 34, 2, middle, 3) + 14
		local danger = 0 -- o do golpe mais perigoso dela
		for _, tile in tiles do
			if tile.Zone == zone and tile.Heist then
				danger = math.max(danger, tile.Heist.Danger)
			end
		end
		local step = math.min(41, (wide - x - 40) / math.max(danger - 1, 1))
		for i = 1, danger do
			PanelKit.Sticker(row, "Danger" .. i, "sirene", UDim2.fromOffset(x + 18 + (i - 1) * step, middle - 3), 42, 3)
		end
		-- um recado só, para a linha não encher: no dia do robô, ele; nos outros, a corrida. Na praça, os dois
		local now = workspace:GetServerTimeNow()
		local robot = Config.Robo.Enabled and (RoboRules.Board(now) == "today" or workspace:FindFirstChild("DelegadoRobo") ~= nil)
		local size, at = Bits.Small + 2, if tall then 2 else wide
		local function put(name: string, image: string, sample: string, color: Color3): TextLabel
			local long = Bits.Wide(sample, size) + 8 + math.floor(size * 1.5) + 6
			local _, label = Bits.Line(row, name, image, sample, size, if tall then at else at - long, high - middle, 3, color)
			at += (if tall then 1 else -1) * (long + 24)
			return label
		end
		local both = zone == PLAZA
		if Config.Robo.Enabled and (robot or both) then
			robo = put("Robo", "robo", roboLine(now), C.White)
		end
		if not robot or both then
			race = put("Race", Bits.Icon("corrida", "tenis"), Locale.T("RACE_IN") .. " 00:00", C.Gold)
		end
		return high
	end

	local draw: (boolean) -> ()
	function draw(fresh: boolean)
		local wide, high = open.Room()
		local tall = high > wide
		local mapH = if tall then M.TallH else M.H
		if not map or map.W ~= wide or map.H ~= mapH then
			local old = page:FindFirstChild("Map")
			if old then
				old:Destroy()
			end
			map = avenue(page, wide, mapH, tiles, function(picked: number)
				if picked ~= zone then
					zone = picked
					draw(true)
				end
			end)
			if wanted then
				local _, show = Toy.Badge(map.Blocks[PLAZA], UDim2.new(1, -26, 0, 26), 40)
				show("!")
			end
		end
		map.Pick(zone)
		local under = mapH + 14 + line(mapH + 14, wide, tall)
		-- os cartões da zona numa fila que enche a largura; em pé, um embaixo do outro, ou dois por linha se assim ficariam baixos demais para o preço
		local top, gap = under + 10, S.Gap
		local mine: { Tile } = {}
		for _, tile in tiles do
			tile.Button.Visible = tile.Zone == zone
			if tile.Zone == zone then
				table.insert(mine, tile)
			end
		end
		local cols = if not tall then math.max(1, #mine) elseif (high - top - gap * (#mine - 1)) / #mine < S.CardLow then 2 else 1
		local w = math.min(if tall then wide else S.CardMax, (wide - gap * (cols - 1)) / cols)
		local rows = math.ceil(#mine / cols)
		local h = if tall then math.min(S.CardTallH, (high - top - gap * (rows - 1)) / rows) else high - top
		local from = (wide - cols * w - (cols - 1) * gap) / 2
		local cards = {}
		for i, tile in mine do
			local col, row = (i - 1) % cols, (i - 1) // cols
			place(tile, { from + col * (w + gap), top + row * (h + gap), w, h })
			cards[i] = tile.Button
		end
		update()
		if fresh then
			UI.queue(cards)
		end
	end
	for _, tile in tiles do
		tile.Press = function()
			press(tile)
			if shell == open then
				update()
			end
		end
	end
	draw(true)
	MissionBoard.Follow(open, page, function()
		draw(false)
	end)
	task.spawn(function()
		while shell == open and page.Parent do
			task.wait(S.Tick)
			if shell == open and page.Parent then
				update()
			end
		end
	end)
end

-- tab: "Heists", "Missions" ou "Card"; sem ela, abre nas missões quando tem prêmio esperando
function PhonePanel.Toggle(tab: string?)
	if shell then
		shell.Close()
		return
	end
	local open = PanelKit.Shell({
		Name = "Phone", Width = S.W, Height = S.H, TallHeight = S.TallH, Theme = "mural", Title = Locale.T("PHONE_TITLE"),
		OnClose = function()
			shell, redraw, turn, recard = nil, nil, nil, nil
		end,
	})
	shell = open
	local function show(name: string)
		open.Body:ClearAllChildren()
		recard = nil
		if name == "Card" and not card then
			name = "Heists"
		end
		redraw = if name == "Missions" then function()
			show(name)
		end else nil
		if missions then
			MissionBoard.Tabs(open, name, MissionRules.Waiting(missions), show, card ~= nil)
		end
		if name == "Missions" then
			MissionBoard.Mount(open, missions, function(which)
				if PhonePanel.OnTake then
					PhonePanel.OnTake(which) -- pede ao servidor; o State novo redesenha
				end
			end)
		elseif name == "Card" then
			recard = CardPanel.Mount(open, card, {
				Go = function(id: string, picture: GuiObject)
					go(id, HeistBook.Find(id), picture)
				end,
				Pick = function(style: string): (boolean, string?)
					local called, ok, key = pcall(function()
						return (ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Mark") :: RemoteFunction):InvokeServer("Style", style)
					end)
					return called and ok == true, if called then key else nil
				end,
			})
		elseif PhonePanel.Pages[name] then
			PhonePanel.Pages[name](open)
		else
			heists(open)
		end
	end
	turn = show
	show(if not missions then "Heists" elseif tab then tab elseif MissionRules.Waiting(missions) then "Missions" else "Heists")
end

function PhonePanel.Show(tab: string, style: string?)
	if cardLoaded then
		CardPanel.Focus = style
	end
	if not shell then
		PhonePanel.Toggle(tab)
	elseif turn and missions then
		turn(tab)
	end
end

return PhonePanel
