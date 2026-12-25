--[[
	CardPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): MEU CARTÃO, a terceira aba do mural dos GOLPES (PhonePanel).
	  • o cartão grande, que vira quando troca de desenho; embaixo, o feito dele, "SUA MARCA: 4 DE 12 PORTAS", as 12 portas em bolinhas (uma coluna por
	    zona; a cor da pessoa onde a marca é dela; dourada a zona inteira dela) e a tira do próximo prêmio: tocar nela traça a rota até a porta que falta;
	  • os 12 desenhos: tocar num que é dela usa na hora (quem confere é o servidor, Remotes.Mark); tocar num que falta mostra o feito.
	Nada aqui se compra.
	  CardPanel.Mount(open, info, act)  a página, no miolo do mural. info = { Mark, Farm, Weapons }, do State; act = { Go = traça a rota até uma
	                                    porta e fecha o mural, Pick = pede o desenho ao servidor: devolve ok e a chave do aviso }. Devolve a função
	                                    update(info), para o State novo (nada é refeito debaixo do dedo)
	  CardPanel.Focus                   o desenho para mostrar ao abrir (o aviso de cartão novo), ou nil
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local CardRules = require(Shared:WaitForChild("CardRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local CardArt = require(script.Parent:WaitForChild("CardArt"))
local CardFX = require(script.Parent:WaitForChild("CardFX"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local CardPanel = {}
CardPanel.Focus = nil :: string?

local C = UI.Colors
local K = Config.Card
local P = K.Panel
local LEFT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center
local player = Players.LocalPlayer

-- um texto escuro no papel; a letra tem `size` de altura e encolhe se não couber na largura
local function words(parent: Instance, name: string, text: string, size: number, x: number, y: number, w: number, props: { [string]: any }?): TextLabel
	local p = props or {}
	p.Name, p.Text, p.Position, p.Size, p.Parent = name, text, UDim2.fromOffset(x, y), UDim2.fromOffset(w, size), parent
	p.TextColor3, p.StrokeThickness = p.TextColor3 or C.Ink, p.StrokeThickness or 0
	p.TextXAlignment, p.ZIndex = p.TextXAlignment or CENTER, p.ZIndex or 3
	return UI.label(p)
end

local function goalOf(id: string): number
	return CardRules.Style(id).Goal
end

---------------------------------------------------------------------
-- O cartão grande: a virada é a largura encolhendo e crescendo, com o verso no meio e um pulinho
---------------------------------------------------------------------
local function bigCard(parent: Instance, x: number, y: number, w: number, h: number)
	local spot = UI.create("Frame", { Name = "Big", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Rotation = -2, BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	Toy.Shadow(spot, 0.45, 8, 4)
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
-- As 12 portas em bolinhas: uma coluna por zona, na ordem da avenida
---------------------------------------------------------------------
local function doorMap(parent: Instance, x: number, y: number)
	local dots = {}
	for column, zone in CardRules.Zones() do
		local cx = x + (column - 0.5) * P.Step[1]
		local ids = CardRules.Zone(zone)
		-- a zona inteira na mesma pastilha: dá para ver que são elas que fecham juntas
		local pill = UI.create("Frame", {
			Name = "Zone" .. zone, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(cx, y), Size = UDim2.fromOffset(P.Dot + 8, #ids * P.Step[2] + 6), BackgroundColor3 = C.Off, Skin = false, ZIndex = 3, Parent = parent,
		}, { UI.corner(99) })
		for i, id in ids do
			local dot = UI.create("Frame", {
				Name = id, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, (i - 0.5) * P.Step[2] + 3), Size = UDim2.fromOffset(P.Dot, P.Dot), Skin = false, ZIndex = 2, Parent = pill,
			}, { UI.corner(99), UI.border(C.Ink, 2) })
			PanelKit.Sticker(dot, "Icon", RouteGuide.Icon(id), UDim2.fromScale(0.5, 0.5), P.Dot * 0.74, 2)
			dots[id] = dot
		end
		dots[zone] = pill
	end
	return function(owners: { [string]: any })
		for _, zone in CardRules.Zones() do
			local whole = CardRules.King(owners :: any, zone) == player.UserId
			dots[zone].BackgroundColor3 = if whole then C.Gold else C.Off
			for _, id in CardRules.Zone(zone) do
				local who = owners[id]
				local mine = who ~= nil and who.UserId == player.UserId
				dots[id].BackgroundColor3 = if mine then CardArt.Color(who.Style) else C.White
				dots[id].Icon.ImageTransparency = if mine then 0 else 0.5
			end
		end
	end
end

---------------------------------------------------------------------
-- A tira do próximo prêmio: o único botão grande da coluna
---------------------------------------------------------------------
local function strip(parent: Instance, x: number, y: number, w: number, h: number, act: any)
	local target: string? = nil
	local icon: ImageLabel
	local button = UI.bare({ Name = "Primary", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), ZIndex = 5, Parent = parent }, "", function()
		if target then
			act.Go(target, icon)
		end
	end)
	local color = Toy.Plate(button, C.Buy, 0.56)
	icon = PanelKit.Sticker(button, "Icon", "malote", UDim2.fromOffset(h * 0.45, h * 0.47), h * 0.66, 3, -5)
	local arrow = Toy.Image(button, "Go", "toy_seta", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(h * 0.72, h * 0.68), Size = UDim2.fromOffset(h * 0.38, h * 0.38), Rotation = 90, ImageColor3 = C.Buy, ZIndex = 4 })
	local tx = h * 0.95
	local top = words(button, "Text", "", 26, tx, 13, w - tx - 14, { TextXAlignment = LEFT })
	local low = words(button, "Where", "", 27, tx, 43, w - tx - 14, { Font = UI.TitleFont, TextXAlignment = LEFT, StrokeThickness = 2.5 })
	local money = words(button, "Money", "", 27, tx, 43, 10, { Font = UI.TitleFont, TextXAlignment = LEFT, StrokeThickness = 2.5, TextColor3 = C.Buy })
	return function(owners: { [string]: any }, info: any)
		local day = CardRules.Day(os.time())
		local next = CardRules.Next(owners :: any, player.UserId, { Day = day, Zones = info.Mark.Zones }, day, info.Weapons)
		if not next then
			target = nil
			top.Text, low.Text, low.TextColor3, money.Visible = Locale.T("MARK_ALL_YOURS"), Locale.T("MARK_OWN", { where = Locale.T("MARK_ZONE_0") }), C.Action, false
			local crown = AssetIds.DonoDaRua -- o ícone da frente dos desenhos; sem ID, o malote
			icon.Image, arrow.Visible = if crown and crown ~= "" then crown else AssetIds.malote or "", false
			color(C.Gold)
			return
		end
		target = CardFX.Target(next.Ids)
		local name = RouteGuide.Name(target :: string)
		icon.Image = AssetIds[RouteGuide.Icon(target :: string)] or ""
		local paid = CardRules.Paid({ Day = day, Zones = info.Mark.Zones }, day, next.Zone or "Avenue")
		top.Text = if next.Left == 1 then Locale.T("MARK_NEXT_ONE", { shop = name }) else name
		local where = Locale.T("MARK_ZONE_" .. tostring(next.Zone or 0))
		low.Text = if next.Left == 1 then Locale.T("MARK_OWN", { where = where }) else Locale.T("MARK_NEXT_MANY", { where = where, n = next.Left })
		low.TextColor3 = C.Action
		money.Visible = not paid
		money.Text = "+" .. PanelKit.Money(CardRules.Worth(next.Zone or "Avenue", Formulas.FarmIncome(info.Farm or 1)))
		arrow.Visible = true
		color(C.Buy)
		-- o dinheiro logo depois do nome; os dois encolhem juntos se não couberem
		local function wide(label: TextLabel): number
			return TextService:GetTextSize(label.Text, 27 * 0.8, UI.TitleFont, Vector2.new(4000, 400)).X + 8
		end
		local a, b, room = wide(low) + 6, if paid then 0 else wide(money), w - tx - 14
		local k = math.min(1, room / (a + b))
		low.Size, money.Position, money.Size = UDim2.fromOffset((a - 6) * k, 27), UDim2.fromOffset(tx + a * k, 43), UDim2.fromOffset(b * k, 27)
	end
end

---------------------------------------------------------------------
-- Um dos 12 desenhos: a cartinha num papel, o nome e a pastilha: USANDO, USAR ou o feito enchendo ("FALTAM 3")
---------------------------------------------------------------------
local function cell(parent: Instance, id: string, x: number, y: number, w: number, h: number, press: (string) -> ())
	local button = UI.bare({ Name = "Card_" .. id, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), ZIndex = 4, Parent = parent }, "", function()
		press(id)
	end)
	local paper = UI.create("Frame", { Name = "Paper", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = button }, { UI.corner(14) })
	local ring = UI.border(C.Ink, 3)
	ring.Parent = paper
	local pad = 7
	local artW = math.min(w - 2 * pad, (h - pad - P.Name - P.Bar - 8) * 512 / 352)
	local artH = artW * 352 / 512
	local spot = UI.create("Frame", { Name = "Art", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, pad), Size = UDim2.fromOffset(artW, artH), BackgroundTransparency = 1, ZIndex = 2, Parent = button })
	local rest = pad + artH
	local gap = (h - rest - P.Name - P.Bar) / 3
	words(button, "Title", Locale.T("MARK_STYLE_" .. id), P.Name, 6, rest + gap, w - 12, { Font = UI.TitleFont })
	local foot = rest + 2 * gap + P.Name - 1
	local pill = UI.create("Frame", { Name = "Tag", Position = UDim2.fromOffset(7, foot), Size = UDim2.fromOffset(w - 14, P.Bar), BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = button }, { UI.corner(99) })
	local fill = UI.create("Frame", { Name = "Fill", BackgroundColor3 = C.Blue, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = pill }, { UI.corner(99) })
	local said: TextLabel
	local drawn: boolean? = nil
	return function(mark: any)
		local own = CardRules.Owns(mark, id)
		if drawn ~= own then -- só quando ela ganha o cartão: o resto do tempo a cartinha é a mesma
			drawn = own
			spot:ClearAllChildren()
			CardArt.Card(spot, { Style = id, Locked = not own, Close = true })
			if said then
				said:Destroy()
			end
			-- no que falta a letra é escura e sem contorno: dá para ver a pastilha enchendo atrás dela
			said = UI.label({
				Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, if own then 0.5 else 0.54), Size = UDim2.new(1, -8, 0, P.Bar * 0.84), Text = "",
				Font = UI.TitleFont, TextColor3 = if own then C.White else C.Ink, StrokeThickness = if own then 3 else 0, ZIndex = 4, Parent = pill,
			})
		end
		local using = own and mark.Style == id
		ring.Color, ring.Thickness = if using then C.Buy else C.Ink, if using then 6 else 3
		pill.BackgroundColor3 = if using then C.Buy elseif own then C.Action else C.Off
		if own then
			fill.Visible = false
			said.Text = Locale.T(if using then "MARK_USING" else "MARK_USE")
		else
			local goal, have = goalOf(id), tonumber((mark.Have or {})[id]) or 0
			local missing, part = math.max(1, goal - have), math.clamp(have / goal, 0, 1)
			said.Text = if missing == 1 then Locale.T("MARK_LEFT_ONE") else Locale.T("MARK_LEFT_MANY", { n = missing })
			fill.Visible = part > 0
			fill.Size = UDim2.new(part, (1 - part) * P.Bar, 1, 0) -- pouco cheia, ela ainda é uma bola inteira
		end
	end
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
		local side = if flat then P.Left else w -- a largura do papel da pessoa
		local tall = if flat then h else P.TallTop
		local paper = UI.create("Frame", { Name = "Me", Size = UDim2.fromOffset(side, tall), BackgroundTransparency = 1, ZIndex = 4, Parent = page })
		Toy.Shadow(paper, 0.55, 7, 2)
		Toy.Slice(paper, "Paper", "cartela", { ZIndex = 1 }, 0.55, C.White)
		local air = if flat then 0 else 4 -- em pé sobra altura: tudo respira mais
		local flip = bigCard(paper, side / 2, big[2] / 2 + 10 + air, big[1], big[2])
		local x, wide = 10, side - 20
		local y = big[2] + 15 + 2 * air
		local deed = words(paper, "Deed", "", 23 + air / 2, x, y, wide)
		local count = words(paper, "Count", "", 29 + air / 2, x, y + 26 + air, wide, { Font = UI.TitleFont, TextColor3 = C.Blue, StrokeThickness = 2.5 })
		local paintDots = doorMap(paper, x + (wide - #CardRules.Zones() * P.Step[1]) / 2, y + 59 + 2 * air)
		local paintStrip = strip(paper, 8, tall - P.Strip - 8, side - 16, P.Strip, act)

		local function show(id: string, still: boolean)
			local own = CardRules.Owns(info.Mark, id)
			look = id
			flip(id, not own, still)
			deed.Text = Locale.T("MARK_DEED_" .. id, { n = goalOf(id) })
			deed.TextColor3 = if own then C.Ink else C.Red
		end

		local gx, gy = if flat then side + P.Gap + 3 else 0, if flat then 0 else tall + P.Gap + 3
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
				if page.Parent and paper.Parent then
					local update = cell(page, style.Id, gx + col * (cw + P.Gap), gy + row * (ch + P.Gap), cw, ch, press)
					cells[i] = update
					update(info.Mark)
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
