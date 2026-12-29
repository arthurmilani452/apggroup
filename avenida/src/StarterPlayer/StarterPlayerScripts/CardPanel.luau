--[[
	CardPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): MEU CARTÃO, a terceira aba do mural dos GOLPES (PhonePanel).
	  • a mesa: o cartão grande em cima do baralho, que vira quando troca de desenho; embaixo, o feito dele, "SUA MARCA: 4 DE 18 PORTAS", as 18 portas em
	    bolinhas (cada zona junta; a cor da pessoa onde a marca é dela; dourada a zona inteira dela) e o botão do próximo prêmio: tocar nele traça a rota
	    até a porta que falta;
	  • os 12 desenhos, um cartãozinho cada: tocar num que é dela usa na hora (quem confere é o servidor, Remotes.Mark); tocar num que falta mostra o feito.
	Nada aqui se compra.
	  CardPanel.Mount(open, info, act)  a página, no miolo do mural. info = { Mark, Farm, Weapons, Kmh }, do State; act = { Go = traça a rota até uma
	                                    porta e fecha o mural, Pick = pede o desenho ao servidor: devolve ok e a chave do aviso }. Devolve a função
	                                    update(info), para o State novo (nada é refeito debaixo do dedo)
	  CardPanel.Focus                   o desenho para mostrar ao abrir (o aviso de cartão novo), ou nil
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local CardRules = require(Shared:WaitForChild("CardRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local CardArt = require(script.Parent:WaitForChild("CardArt"))
local CardFX = require(script.Parent:WaitForChild("CardFX"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local CardPanel = {}
CardPanel.Focus = nil :: string?

local C = UI.Colors
local K = Config.Card
local P = K.Panel
local CENTER = Enum.TextXAlignment.Center
local WOOD = { "#CE9152", "#C4853F", "#D49A5C", "#BF7F3E" } -- as tábuas da mesa, de cima para baixo
local SEAM = "#7C4A20" -- a fresta entre duas
local MATE = Color3.fromHex("#2B3566") -- a porta que ainda não tem a marca da pessoa
local player = Players.LocalPlayer

local function goalOf(id: string): number
	return CardRules.Style(id).Goal
end

---------------------------------------------------------------------
-- A mesa: as tábuas, umas moedas e o baralho. O cartão grande fica em cima dele; a virada é a largura encolhendo e crescendo, com o verso no meio e um
-- pulinho
---------------------------------------------------------------------
local function tabletop(parent: Instance, w: number, h: number): Frame
	local keys = {}
	for i, color in WOOD do
		local from, to = (i - 1) / #WOOD, i / #WOOD
		table.insert(keys, ColorSequenceKeypoint.new(if i == 1 then 0 else from + 0.0085, Color3.fromHex(color)))
		table.insert(keys, ColorSequenceKeypoint.new(if i == #WOOD then 1 else to - 0.001, Color3.fromHex(color):Lerp(Color3.new(), 0.06)))
		if i < #WOOD then
			table.insert(keys, ColorSequenceKeypoint.new(to, Color3.fromHex(SEAM)))
			table.insert(keys, ColorSequenceKeypoint.new(to + 0.0075, Color3.fromHex(SEAM)))
		end
	end
	return UI.create("Frame", { Name = "Me", Size = UDim2.fromOffset(w, h), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = parent }, { UI.corner(16), UI.border(C.Ink, 4), UI.create("UIGradient", { Color = ColorSequence.new(keys), Rotation = 90 }) })
end

local function coin(parent: Instance, x: number, y: number, size: number)
	local gold = UI.create("Frame", { Name = "Coin", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = C.Action, Skin = false, ZIndex = 2, Parent = parent }, { UI.corner(99), UI.border(C.Ink, 2.5) })
	UI.create("Frame", { Name = "Face", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -10, 1, -10), BackgroundColor3 = Color3.fromHex("#FFE08A"), Skin = false, ZIndex = 1, Parent = gold }, { UI.corner(99) })
	UI.label({ Name = "Mark", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.9, 0.72), Text = "$", Font = UI.TitleFont, TextColor3 = Color3.fromHex("#B36A12"), StrokeThickness = 0, ZIndex = 2, Parent = gold })
end

local function bigCard(parent: Instance, x: number, y: number, w: number, h: number)
	for i, turn in { 11, -10 } do -- o baralho, de costas
		local under = UI.create("Frame", { Name = "Under", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x + (if i == 1 then 8 else -8), y + 2), Size = UDim2.fromOffset(w * 0.95, h * 0.95), Rotation = turn, BackgroundTransparency = 1, ZIndex = 2, Parent = parent })
		CardArt.Back(under, K.Styles[if i == 1 then 4 else 3].Id)
	end
	local spot = UI.create("Frame", { Name = "Big", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Rotation = -2, BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	Toy.Shadow(spot, 0.35, 8, 4)
	local turn = UI.create("Frame", { Name = "Turn", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 2, Parent = spot })
	local serial = 0
	local function face(style: string, locked: boolean, back: boolean)
		turn:ClearAllChildren()
		if back then
			CardArt.Back(turn, style)
		else
			CardArt.Card(turn, { Style = style, Name = player.DisplayName, Gold = not locked and CardFX.King() == player.UserId, Locked = locked })
		end
	end
	return function(style: string, locked: boolean, still: boolean)
		serial += 1
		local mine = serial
		if still or UI.lessMotion() then
			turn.Size, turn.Position = UDim2.fromScale(1, 1), UDim2.fromScale(0.5, 0.5)
			face(style, locked, false)
			return
		end
		UISound.Play("UiTab")
		task.spawn(function()
			local t0, side = os.clock(), 0
			while spot.Parent and serial == mine do
				local q = math.min(1, (os.clock() - t0) / P.Flip)
				local e = 1 - (1 - q) ^ 2
				local angle = e * 2 * math.pi
				local now = if angle < math.pi / 2 then 0 elseif angle < 1.5 * math.pi then 1 else 2 -- o de antes, o verso, o novo
				if now ~= side then
					side = now
					face(style, locked, now == 1)
				end
				turn.Size = UDim2.fromScale(math.max(0.03, math.abs(math.cos(angle))), 1 + 0.07 * math.sin(math.pi * e))
				turn.Position = UDim2.fromScale(0.5, 0.5 - 0.08 * math.sin(math.pi * e))
				if q >= 1 then
					return
				end
				RunService.Heartbeat:Wait()
			end
		end)
	end
end

---------------------------------------------------------------------
-- As portas em bolinhas, em duas fileiras: as da mesma zona na mesma pastilha, para ver que são elas que fecham juntas
---------------------------------------------------------------------
local LOOSE = 6 -- o vão de sempre entre duas bolinhas; as menores ficam mais juntas
-- as pastilhas em fileiras de `w`, com a bolinha deste tamanho, e o vão entre elas (entre duas pastilhas, o dobro)
local function lineUp(w: number, dot: number): ({ { Wide: number, Zones: { number } } }, number)
	local air = math.clamp(dot - 34, 3, LOOSE)
	local step, gap = dot + air, 2 * air
	local lines: { { Wide: number, Zones: { number } } } = { { Wide = -gap, Zones = {} } }
	for _, zone in CardRules.Zones() do
		local wide = CardRules.Total(zone) * step + 8 + gap
		local line = lines[#lines]
		if line.Wide + wide > w then
			line = { Wide = -gap, Zones = {} }
			table.insert(lines, line)
		end
		line.Wide += wide
		table.insert(line.Zones, zone)
	end
	return lines, air
end

-- a bolinha e a altura do tapete. Com mais lojas na rua, elas diminuem até caber em Rows fileiras; se nem a menor couber, abre outra fileira e quem
-- cede é o cartão grande
local function fitDoors(w: number, dot: number): (number, number)
	while dot > P.DotMin and #lineUp(w, dot) > P.Rows do
		dot -= 1
	end
	return dot, 41 + #lineUp(w, dot) * (dot + 16)
end

local function doorMap(parent: Instance, y: number, w: number, dot: number)
	local dots = {}
	local lines, air = lineUp(w, dot)
	local step, gap = dot + air, 2 * air
	local tight = air < LOOSE -- apertadas: o contorno mais fino, para um não morder o outro, e a figura enchendo a bolinha
	for row, line in lines do
		local x = 6 + (w - line.Wide) / 2 -- (o tapete tem 6 a mais de cada lado)
		for _, zone in line.Zones do
			local ids = CardRules.Zone(zone)
			local wide = #ids * step + 8
			local pill = UI.create("Frame", {
				Name = "Zone" .. zone, Position = UDim2.fromOffset(x, y + (row - 1) * (dot + 16)), Size = UDim2.fromOffset(wide, dot + 10), BackgroundColor3 = C.Ink, Skin = false, ZIndex = 3, Parent = parent,
			}, { UI.corner(99) })
			for i, id in ids do
				local one = UI.create("Frame", {
					Name = id, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 4 + (i - 0.5) * step, 0.5, 0), Size = UDim2.fromOffset(dot, dot), Skin = false, ZIndex = 2, Parent = pill,
				}, { UI.corner(99), UI.border(C.Ink, if tight then 1.5 else 2.5) })
				PanelKit.Sticker(one, "Icon", RouteGuide.Icon(id), UDim2.fromScale(0.5, 0.5), dot * (if tight then 0.94 else 0.8), 2)
				dots[id] = one
			end
			dots[zone] = pill
			x += wide + gap
		end
	end
	return function(owners: { [string]: any })
		for _, zone in CardRules.Zones() do
			local whole = CardRules.King(owners :: any, zone) == player.UserId
			dots[zone].BackgroundColor3 = if whole then C.Action else C.Ink
			for _, id in CardRules.Zone(zone) do
				local who = owners[id]
				local mine = who ~= nil and who.UserId == player.UserId
				dots[id].BackgroundColor3 = if mine then CardArt.Color(who.Style) else MATE
				dots[id].Icon.ImageColor3 = if mine then C.White else Color3.fromHex("#B9C2EE")
				dots[id].Icon.ImageTransparency = if mine then 0 else 0.35
			end
		end
	end
end

---------------------------------------------------------------------
-- O próximo prêmio: o único botão grande da mesa. A loja que falta e o dinheiro de um lado, o que se ganha do outro e a seta de quem leva até lá
---------------------------------------------------------------------
-- a frase com dois pontos que não cabe numa linha quebra depois deles, e não no meio do nome da loja
local function fold(text: string, size: number, room: number): (string, boolean)
	local two = Bits.Wide(text, size) > room
	return if two then (string.gsub(text, ": ", ":\n", 1)) else text, two
end

local function strip(parent: Instance, x: number, y: number, w: number, h: number, act: any)
	local target: string? = nil
	local icon: ImageLabel
	local button = Toy.Card(parent, { Name = "Primary", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Radius = 16, ZIndex = 5 }, C.Buy, function()
		if target then
			act.Go(target, icon)
		end
	end)
	local side = 98 -- o lado da loja
	icon = PanelKit.Sticker(button, "Icon", "malote", UDim2.fromOffset(side / 2 + 2, h * 0.37), h * 0.72, 3, -5)
	local arrow = Toy.Image(button, "Go", "toy_seta", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -26, 0.47, 0), Size = UDim2.fromOffset(38, 38), Rotation = 90, ZIndex = 4 })
	local from = side + 2
	local room = w - from - 47
	local top = Bits.Text(button, "Text", "", 29, { from, 8, room, 30 }, { StrokeThickness = 3.5 })
	local low = Bits.Text(button, "Where", "", Bits.Small + 1, { from, 38, room, 46 }, { Lines = 2, TextColor3 = C.Paper })
	local money = Bits.Text(button, "Money", "", 25, { 2, h - 36, side - 6, 25 }, { TextXAlignment = CENTER, TextColor3 = C.Action, StrokeThickness = 3.5, ZIndex = 5 })
	return function(owners: { [string]: any }, info: any)
		local day = CardRules.Day(os.time())
		local next = CardRules.Next(owners :: any, player.UserId, { Day = day, Zones = info.Mark.Zones }, day, info.Weapons, info.Kmh)
		if not next then
			target = nil
			top.Text, low.Text, money.Visible = Locale.T("MARK_ALL_YOURS"), Locale.T("MARK_OWN", { where = Locale.T("MARK_ZONE_0") }), false
			local crown = AssetIds.DonoDaRua -- o ícone da frente dos desenhos; sem ID, o malote
			icon.Image, arrow.Visible = if crown and crown ~= "" then crown else AssetIds.malote or "", false
			-- sem a seta, cabe mais; a de cima pode quebrar em duas linhas (em inglês é comprida)
			top.Position, top.Size = UDim2.fromOffset(from, 5), UDim2.fromOffset(room + 32, 48)
			low.Position, low.Size = UDim2.fromOffset(from, 56), UDim2.fromOffset(room + 32, 28)
			Skin.Tone(button, "Lendario")
			return
		end
		target = CardFX.Target(next.Ids)
		local name = RouteGuide.Name(target :: string)
		icon.Image = AssetIds[RouteGuide.Icon(target :: string)] or ""
		local paid = CardRules.Paid({ Day = day, Zones = info.Mark.Zones }, day, next.Zone or "Avenue")
		-- "SÓ MAIS UMA: LOJA DE SURFE" não cabe numa linha no celular: em vez de encolher a letra, a de cima quebra em duas e a de baixo cede um pouco
		local said, two = fold(UI.upper(if next.Left == 1 then Locale.T("MARK_NEXT_ONE", { shop = name }) else name), Bits.Small, room)
		top.Text = said
		local where = Locale.T("MARK_ZONE_" .. tostring(next.Zone or 0))
		low.Text = fold(UI.upper(if next.Left == 1 then Locale.T("MARK_OWN", { where = where }) else Locale.T("MARK_NEXT_MANY", { where = where, n = next.Left })), Bits.Small + 1, room)
		money.Visible = not paid
		money.Text = "+" .. PanelKit.Money(CardRules.Worth(next.Zone or "Avenue", Formulas.FarmIncome(info.Farm or 1)))
		arrow.Visible = true
		top.Position, top.Size = UDim2.fromOffset(from, if two then 5 else 8), UDim2.fromOffset(room, if two then 46 else 30)
		low.Position, low.Size = UDim2.fromOffset(from, if two then 52 else 38), UDim2.fromOffset(room, if two then 34 else 46)
		Skin.Tone(button, C.Buy)
	end
end

---------------------------------------------------------------------
-- Um dos 12 desenhos: o cartãozinho com a figura, o nome e a etiqueta: USANDO, USAR ou o feito enchendo ("FALTAM 3")
---------------------------------------------------------------------
local function cell(parent: Instance, id: string, x: number, y: number, w: number, h: number, press: (string) -> ()): ((any) -> (), GuiObject)
	local button = Toy.Card(parent, { Name = "Card_" .. id, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Radius = 14, ZIndex = 4 }, "Noite", function()
		press(id)
	end)
	local ring = button:FindFirstChildOfClass("UIStroke") :: UIStroke
	local foot = 13 -- a beirada de baixo do cartão, com a folga
	local artW = math.min(w - 16, (h - 8 - P.Name - P.Bar - foot - 6) * 512 / 352)
	local artH = artW * 352 / 512
	local spot = UI.create("Frame", { Name = "Art", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 8), Size = UDim2.fromOffset(artW, artH), BackgroundTransparency = 1, ZIndex = 2, Parent = button })
	local under = h - foot - P.Bar
	Bits.Text(button, "Title", Locale.T("MARK_STYLE_" .. id), P.Name, { 5, 8 + artH, w - 10, under - 8 - artH }, { TextXAlignment = CENTER, StrokeThickness = 3.5 })
	local tag: Frame, said: TextLabel, fill: any = nil :: any, nil :: any, nil
	local check: Frame? = nil
	local drawn: boolean? = nil
	return function(mark: any)
		local own = CardRules.Owns(mark, id)
		local using = own and mark.Style == id
		if drawn ~= own then -- só quando ela ganha o cartão: o resto do tempo a cartinha é a mesma
			drawn = own
			spot:ClearAllChildren()
			CardArt.Card(spot, { Style = id, Locked = not own, Close = true })
			if tag then
				tag:Destroy()
			end
			local at, size = UDim2.fromOffset(9, under), UDim2.fromOffset(w - 18, P.Bar)
			if own then
				tag = Toy.Card(button, { Name = "Tag", Position = at, Size = size, Radius = 10, Edge = 3, ZIndex = 3 }, "Dinheiro")
				said = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.new(1, -8, 0, P.Bar * 0.78), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 4, Parent = tag })
				check = Bits.Check(button, UDim2.new(1, -18, 0, 18), 36, 5)
			else
				tag, fill, said = Toy.Tube(button, { Name = "Tag", Position = at, Size = size, ZIndex = 3 }, C.Blue, "")
				said.Size = UDim2.new(1, -14, 0, Bits.Small); -- a letra menor e de contorno fino, para o azul que enche aparecer atrás dela
				(said:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 2
			end
		end
		ring.Color, ring.Thickness = if using then C.Action else C.Ink, if using then 5 else 4
		button.ZIndex = if using then 5 else 4 -- a beirada dele passa por cima dos vizinhos
		Skin.Tone(button, if using then "Lendario" elseif own then CardArt.Color(id) else "Noite")
		if own then
			Skin.Tone(tag, if using then "Noite" else "Dinheiro");
			(check :: Frame).Visible = using
			said.Text = Locale.T(if using then "MARK_USING" else "MARK_USE")
		else
			local goal, have = goalOf(id), tonumber((mark.Have or {})[id]) or 0
			local missing = math.max(1, goal - have)
			said.Text = if missing == 1 then Locale.T("MARK_LEFT_ONE") else Locale.T("MARK_LEFT_MANY", { n = missing })
			fill(have / goal)
		end
	end, button
end

---------------------------------------------------------------------
-- A página
---------------------------------------------------------------------
function CardPanel.Mount(open: any, first: any, act: any): (any) -> ()
	local info = first
	local page = UI.create("Frame", { Name = "MyCard", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	local look = CardPanel.Focus or info.Mark.Style -- o desenho que o cartão grande mostra
	CardPanel.Focus = nil
	local busy = false
	local refresh: () -> () = function() end

	local function draw()
		page:ClearAllChildren()
		local w, h = open.Room()
		local flat = w > h
		local big = if flat then P.Big else P.BigTall
		local side = if flat then P.Left else w -- a largura da mesa
		local tall = if flat then h else P.TallTop
		local desk = tabletop(page, side, tall)
		local dot, map = fitDoors(side - 32, if flat then P.Dot else P.DotTall)
		-- no celular deitado a janela é mais baixa: quem cede é o cartão grande, porque as portas e o botão têm que caber inteiros
		local k = math.min(1, (tall - P.Strip - map - 91) / big[2])
		local bigW, bigH = big[1] * k, big[2] * k
		local mid = bigH / 2 + 20
		for _, spot in P.Coins do
			local free = (side - bigW) / 2 * spot[2]
			coin(desk, if spot[1] < 0 then free else side - free, mid + spot[3] * bigH, spot[4])
		end
		local flip = bigCard(desk, side / 2, mid, bigW, bigH)
		local y = mid + bigH / 2 + 13
		local deed = Bits.Text(desk, "Deed", "", 26, { 44, y, side - 88, 27 }, { Font = UI.NumberFont, TextXAlignment = CENTER, StrokeThickness = 3.5, ZIndex = 5 })
		local did = Bits.Check(desk, UDim2.new(), 28, 6) -- o feito já foi: o certo na frente dele
		local deedAt = y + 13
		y += 38
		-- a conta das portas, num tapete escuro
		local matH = tall - y - P.Strip - 20
		local mat = UI.create("Frame", { Name = "Mat", Position = UDim2.fromOffset(10, y), Size = UDim2.fromOffset(side - 20, matH), BackgroundColor3 = Color3.fromHex("#1B2250"), Skin = false, ZIndex = 3, Parent = desk }, { UI.corner(14), UI.border(C.Ink, 3) })
		local count = Toy.Title(mat, "", { Name = "Count", Position = UDim2.fromOffset(8, 8), Size = UDim2.new(1, -16, 0, 29), StrokeThickness = 4, ZIndex = 3 })
		local paintDots = doorMap(mat, 41 + math.max(0, matH - map) / 2, side - 32, dot)
		local paintStrip = strip(desk, 10, tall - P.Strip - 10, side - 20, P.Strip, act)

		local function show(id: string, still: boolean)
			local own = CardRules.Owns(info.Mark, id)
			look = id
			flip(id, not own, still)
			deed.Text = Locale.T("MARK_DEED_" .. id, { n = goalOf(id) })
			deed.TextColor3 = if own then C.White else C.Action
			did.Visible = own
			did.Position = UDim2.fromOffset(side / 2 - math.min(side - 88, Bits.Wide(deed.Text, 26, UI.NumberFont)) / 2 - 22, deedAt)
		end

		local gx, gy = if flat then side + P.Gap + 4 else 0, if flat then 0 else tall + P.Gap + 4
		local rows = math.ceil(#K.Styles / P.Cols)
		local cw = (w - gx - P.Gap * (P.Cols - 1)) / P.Cols
		local ch = (h - gy - P.Gap * (rows - 1)) / rows
		local cells: { (any) -> () } = {}
		local function press(id: string)
			if busy then
				return
			end
			local own = CardRules.Owns(info.Mark, id)
			show(id, false)
			if not own or id == info.Mark.Style then
				return
			end
			busy = true -- na tela já virou; se o servidor disser não, volta
			local ok, key = act.Pick(id)
			busy = false
			if ok then
				info.Mark.Style = id
			elseif page.Parent then
				PanelKit.Toast(key or "TOO_FAST")
				show(info.Mark.Style, true)
			end
			refresh()
		end
		for i, style in K.Styles do
			local col, row = (i - 1) % P.Cols, (i - 1) // P.Cols
			local function make()
				if page.Parent and desk.Parent then
					local update, card = cell(page, style.Id, gx + col * (cw + P.Gap), gy + row * (ch + P.Gap), cw, ch, press)
					cells[i] = update
					update(info.Mark)
					UI.popIn(card)
				end
			end
			if UI.lessMotion() then
				make()
			else
				task.delay((i - 1) * P.CardStep, make) -- um por vez: montar os 12 juntos engasgaria o celular
			end
		end

		refresh = function()
			local owners = CardFX.Owners()
			count.Text = Locale.T("MARK_COUNT", { n = CardRules.Count(owners, player.UserId), total = CardRules.Total() })
			paintDots(owners)
			paintStrip(owners, info)
			for _, update in cells do
				update(info.Mark)
			end
		end
		show(look, true)
		refresh()
	end
	draw()
	local fitted = open.Fitted.Event:Connect(draw)
	page.Destroying:Once(function()
		fitted:Disconnect()
	end)
	task.spawn(function() -- as portas mudam de dono enquanto a pessoa olha
		while page:IsDescendantOf(open.Panel) do
			task.wait(P.Tick)
			if page:IsDescendantOf(open.Panel) then
				refresh()
			end
		end
	end)
	return function(new: any)
		info = new
		if page.Parent then
			refresh()
		end
	end
end

return CardPanel
