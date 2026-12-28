--[[
	RidePanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a GARAGEM, com os veículos que as taças da corrida abrem (Config.Rides) e o skate.
	Em cima, a taça e a barra até o próximo; embaixo, um cartão por veículo, que é o próprio botão: aberto = colorido, com USAR ou USANDO; o próximo aparece
	inteiro, com quanto já tem; os outros são só a sombra, com quantas taças pedem. Na última vaga, quanto vale cada lugar da corrida.
	Quem decide é o servidor (Game/Rides, pelo remoto "Rides"): escolheu na rua, o veículo já aparece embaixo da pessoa e a janela sai da frente.
	  RidePanel.Start(snapshot?)  guarda o State e escuta os próximos (uma vez só)
	  RidePanel.Open()            abre (o ladrilho GARAGEM do MENU); RidePanel.Close(), RidePanel.IsOpen()
	  RidePanel.Update(snapshot)  um State novo
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RidePic = require(script.Parent:WaitForChild("RidePic"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RidePanel = {}

local C = UI.Colors
local R = Config.Rides
local MIDDLE = Vector2.new(0.5, 0.5)
-- as medidas, em pixels de referência: a janela (TallH = com o celular em pé), a faixa das taças no alto e o cartão (Foot = a plaquinha do pé, Name = o nome)
local W, H, TALL_H, TOP, GAP = 1120, 620, 1040, 90, 14
local FOOT, NAME, RADIUS = 38, 27, 16
local TALL: { [string]: boolean } = { Patinete = true, Rolima = true, Carrinho = true }
-- a cor de cada cartão: a que faz o veículo saltar do fundo
local TONES: { [string]: string | Color3 } = {
	Bicicleta = Color3.fromHex("#FF9A3D"), Patinete = "Raro", Rolima = "Dinheiro", Hoverboard = "Epico", Carrinho = Color3.fromHex("#2FC9D6"), Capivara = "Lendario", Skate = "Evento",
}
local LIST: { string } = table.clone(R.Order)
table.insert(LIST, "Skate")

type Item = { Id: string, Cups: number, Open: boolean, New: boolean }
type Cell = { Card: TextButton, Place: (number, number, number, number) -> (), Paint: (Item, any) -> (), Pic: RidePic.Pic }

local player = Players.LocalPlayer
local rides: any = nil -- o State.Rides: { Cups, Using, Next, Left, Share, List }
local shell: PanelKit.PanelShell? = nil
local cells: { [string]: Cell } = {}
local head: ((any) -> ())? = nil
local busy, started = false, false

local function remote(): RemoteFunction?
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	return if remotes then remotes:FindFirstChild("Rides") :: any else nil
end

local function cupsText(n: number | string): string
	return if n == 1 then Locale.T("RIDE_CUP") else Locale.T("RIDE_CUPS", { n = n })
end

-- o desenho da taça e o número (ou "12 taças", enquanto o desenho não tem ID), no meio de `host`. Devolve quem troca o que está escrito
local function counter(host: GuiObject, side: number, letter: number, z: number): (string?, (number | string)?) -> ()
	local drawn = (AssetIds.veic_taca or "") ~= ""
	local cup = Toy.Image(host, "Cup", "veic_taca", { AnchorPoint = MIDDLE, Size = UDim2.fromOffset(side, side), ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = z })
	local label = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Font = UI.TitleFont, StrokeThickness = 3.5, TextColor3 = C.White, Text = "", ZIndex = z, Parent = host })
	return function(text: string?, cups: (number | string)?)
		local words = text or (if drawn then tostring(cups) else cupsText(cups :: any))
		cup.Visible = drawn and text == nil
		local wide = TextService:GetTextSize(words, letter, UI.TitleFont, Vector2.new(4000, 400)).X + 8
		local shift = if cup.Visible then (side + 4) / 2 else 0
		label.Text, label.Size, label.Position = words, UDim2.new(0, wide, 0, letter + 2), UDim2.new(0.5, shift, 0.5, -1)
		cup.Position = UDim2.new(0.5, -(wide + 4) / 2, 0.5, -3)
	end
end

---------------------------------------------------------------------
-- Um veículo
---------------------------------------------------------------------

local function riding(id: string): boolean
	local body = player.Character
	return body ~= nil and body:GetAttribute("Ride") == id
end

local function itemOf(id: string): Item?
	for _, item in if rides then rides.List else {} do
		if item.Id == id then
			return item
		end
	end
	return nil
end

local function press(id: string)
	local cell, item, fn, mine = cells[id], itemOf(id), remote(), shell
	if busy or not cell or not item or not fn then
		return
	elseif not item.Open then
		local why = if id == "Skate" then "SKATE_NONE" else "RIDE_LOCKED"
		UI.shake(cell.Pic.Object)
		PanelKit.Toast(why, "info")
		return
	end
	busy = true
	local called, ok, reason = pcall(fn.InvokeServer, fn, "Use", id)
	busy = false
	if not called or ok ~= true then
		if type(reason) == "string" then
			PanelKit.Toast(reason, "bad")
		end
		UI.shake(cell.Pic.Object)
		return
	end
	UI.pulse(cell.Pic.Object, 0.14)
	local till = os.clock() + 0.5
	while shell == mine and os.clock() < till and not riding(id) do
		task.wait()
	end
	if mine and shell == mine and riding(id) then
		mine.Close()
	end
end

local function build(host: Frame, id: string, order: number): Cell
	local card = Toy.Card(host, { Name = id, LayoutOrder = order, Radius = RADIUS, Edge = 4, ZIndex = 2 }, "Noite", function()
		press(id)
	end)
	-- o aro de quem está em uso, por fora do cartão
	local ring = UI.create("Frame", { Name = "Ring", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, 14, 1, 14), BackgroundColor3 = Color3.fromHex("#FFF6DC"), Skin = false, Visible = false, ZIndex = -1, Parent = card }, { UI.corner(RADIUS + 6), UI.border(C.Ink, 4) })
	local rays, dots = Toy.Rays(card, 0.26), Toy.Dots(card, 78, 0.12)
	local pic = RidePic.New(card, id, { AnchorPoint = MIDDLE, ZIndex = 3 })
	local name = Toy.Title(card, Locale.T("RIDE_" .. id), { Name = "Name", AnchorPoint = Vector2.new(0.5, 1), StrokeThickness = 4, ZIndex = 5 })
	local foot = Toy.Card(card, { Name = "Foot", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -11), Size = UDim2.new(1, -22, 0, FOOT), Radius = 12, Edge = 3, ZIndex = 5 }, "Dinheiro")
	local write = counter(foot, FOOT - 2, 25, 3)
	local new = Toy.Sign(card, Locale.T("RIDE_NEW"), Color3.fromHex(Config.UI.Kit.Tones.Perigo[1]), UDim2.new(0, 44, 0, 10), 34, 130, 8) -- na quina da esquerda: o cartão do lado passa por cima do que sai pela direita
	new.Rotation = -7

	return {
		Card = card, Pic = pic,
		Place = function(x: number, y: number, w: number, h: number)
			card.Position, card.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
			local room = h - FOOT - 14 -- a figurinha enche o que sobra em cima da plaquinha, passa um pouco do alto do cartão e fica atrás do nome
			local tall = TALL[id] == true -- as de pé vão até embaixo no desenho: um pouco menores e mais altas, para o nome não tapar as rodas
			local side = math.min(w * 0.9, if tall then room - 8 else room + 8)
			pic.Object.Position, pic.Object.Size = UDim2.fromOffset(w / 2, room / 2 - (if tall then 16 else 8)), UDim2.fromOffset(side, side)
			name.Position, name.Size = UDim2.new(0.5, 0, 1, -FOOT - 13), UDim2.new(1, -26, 0, NAME)
		end,
		Paint = function(item: Item, all: any)
			local using, next = all.Using == id, all.Next == id
			Skin.Tone(card, if item.Open then TONES[id] else "Noite")
			pic.Set(id, if item.Open or next or id == "Skate" then nil else "shade")
			rays.Visible, dots.Visible, ring.Visible, new.Visible = item.Open or next, item.Open, using, item.New
			if using then
				Skin.Tone(foot, "Lendario")
				write(Locale.T("RIDE_USING"))
			elseif item.Open then
				Skin.Tone(foot, "Dinheiro")
				write(Locale.T("RIDE_USE"))
			else
				Skin.Tone(foot, if next then "Lendario" else "Comum")
				write(if id == "Skate" then Locale.T("RIDE_SHOP") else nil, if next then all.Cups .. "/" .. item.Cups else item.Cups)
			end
		end,
	}
end

-- a última vaga: o que cada lugar da corrida dá
local function lesson(host: Frame): (number, number, number, number) -> ()
	local card = Toy.Card(host, { Name = "How", Radius = RADIUS, Edge = 4, ZIndex = 2 }, "Noite")
	Toy.Title(card, Locale.T("RIDE_RACE"), { Name = "Name", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 10), Size = UDim2.new(1, -20, 0, NAME), StrokeThickness = 4, ZIndex = 3 })
	local rows: { Frame } = {}
	for i, row in { { { "medalha_1" }, R.Cups.First }, { { "medalha_2", "medalha_3" }, R.Cups.Podium }, { { "corrida" }, R.Cups.Finish } } :: { any } do
		local line = UI.create("Frame", { Name = "Line" .. i, BackgroundTransparency = 1, ZIndex = 3, Parent = card })
		for k, image in row[1] do
			PanelKit.Sticker(line, "Icon" .. k, image, UDim2.new(0.27, (k - (#row[1] + 1) / 2) * 34, 0.5, 0), 54, 3 + k)
		end
		local spot = UI.create("Frame", { Name = "Cups", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(0.44, 0, 1, 0), BackgroundTransparency = 1, ZIndex = 3, Parent = line })
		counter(spot, 44, 32, 3)(nil, row[2])
		rows[i] = line
	end
	return function(x: number, y: number, w: number, h: number)
		card.Position, card.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
		local from = NAME + 14
		local each = (h - from - 8) / #rows
		for i, line in rows do
			line.Position, line.Size = UDim2.fromOffset(0, from + (i - 1) * each), UDim2.new(1, 0, 0, each)
		end
	end
end

---------------------------------------------------------------------
-- A janela
---------------------------------------------------------------------

local function paint()
	if not shell or not rides then
		return
	end
	for _, item in rides.List do
		local cell = cells[item.Id]
		if cell then
			cell.Paint(item, rides)
		end
	end
	if head then
		head(rides)
	end
end

-- a taça, a barra até o próximo e a frase
local function top(host: Frame): (any) -> ()
	local drawn = (AssetIds.veic_taca or "") ~= ""
	local left = if drawn then 100 else 0
	if drawn then
		Toy.Image(host, "Cup", "veic_taca", { AnchorPoint = MIDDLE, Position = UDim2.fromOffset(46, 36), Size = UDim2.fromOffset(104, 104), Rotation = -7, ScaleType = Enum.ScaleType.Fit, ZIndex = 4 })
	end
	local _, fill, count = Toy.Tube(host, { Name = "Tube", Position = UDim2.fromOffset(left, 0), Size = UDim2.new(1, -left, 0, 40), ZIndex = 2 }, C.Gold, "")
	local words = UI.label({ Name = "Left", Position = UDim2.fromOffset(left + 4, 47), Size = UDim2.new(1, -left - 8, 0, 28), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = C.Paper, StrokeThickness = 2.5, Text = "", ZIndex = 2, Parent = host })
	local first = true
	return function(all: any)
		local goal = if all.Next then R.List[all.Next].Cups else all.Cups
		if count then
			count.Text = if all.Next then all.Cups .. "/" .. goal else cupsText(all.Cups)
		end
		if first then
			fill(0)
		end
		fill(if all.Next then all.Cups / math.max(1, goal) else 1, nil, if first then 0.6 else 0.35)
		first = false
		words.Text = if not all.Next then Locale.T("RIDE_FULL")
			elseif all.Left == 1 then Locale.T("RIDE_LEFT_ONE", { ride = Locale.T("RIDE_TO_" .. all.Next) })
			else Locale.T("RIDE_LEFT", { n = all.Left, ride = Locale.T("RIDE_TO_" .. all.Next) })
	end
end

function RidePanel.IsOpen(): boolean
	return shell ~= nil
end

function RidePanel.Close()
	if shell then
		shell.Close()
	end
end

function RidePanel.Open()
	if shell then
		return
	elseif not rides then
		PanelKit.Toast("LOADING", "info")
		return
	end
	local mine = PanelKit.Shell({
		Name = "RidePanel", Width = W, Height = H, TallHeight = TALL_H, Title = Locale.T("RIDE_TITLE"),
		OnClose = function()
			shell, head = nil, nil
			table.clear(cells)
			for _, item in rides.List do
				item.New = false
			end
		end,
	})
	shell = mine
	local strip = UI.create("Frame", { Name = "Top", Size = UDim2.new(1, 0, 0, TOP), BackgroundTransparency = 1, ZIndex = 3, Parent = mine.Body })
	head = top(strip)
	local cards: { GuiObject } = {}
	for i, id in LIST do
		cells[id] = build(mine.Body, id, i)
		table.insert(cards, cells[id].Card)
	end
	local how = lesson(mine.Body)
	local function place()
		local w, h = mine.Room()
		local cols = if w >= 760 then 4 else 2
		local rows = math.ceil((#LIST + 1) / cols)
		local cw, ch = (w - (cols - 1) * GAP) / cols, (h - TOP - (rows - 1) * GAP) / rows
		for i = 1, #LIST + 1 do
			local put = if i <= #LIST then cells[LIST[i]].Place else how
			put(((i - 1) % cols) * (cw + GAP), TOP + math.floor((i - 1) / cols) * (ch + GAP), cw, ch)
		end
	end
	place()
	mine.Fitted.Event:Connect(function()
		if shell == mine then
			place()
		end
	end)
	paint()
	if not UI.lessMotion() then
		UI.queue(cards, 0.05)
	end
	-- viu a garagem: o "NOVO!" fica até ela fechar, e a bolinha do MENU apaga já
	local fn = remote()
	for _, item in rides.List do
		if item.New and fn then
			task.spawn(pcall, fn.InvokeServer, fn, "Seen")
			break
		end
	end
end

function RidePanel.Update(snapshot: any)
	local now = if type(snapshot) == "table" then snapshot.Rides else nil
	if type(now) ~= "table" or type(now.List) ~= "table" then
		return
	end
	local new, fresh = 0, {}
	for _, item in if shell and rides then rides.List else {} do
		fresh[item.Id] = item.New -- com a janela aberta, o que era novo continua marcado
	end
	for _, item in now.List do
		new += if item.New then 1 else 0
		item.New = item.New or fresh[item.Id] == true
	end
	rides = now
	local bell = (Hud :: any).Count -- a bolinha do ladrilho GARAGEM, no MENU novo
	if bell then
		bell("Garage", new)
	end
	paint()
end

function RidePanel.Start(snapshot: any?)
	RidePanel.Update(snapshot)
	if started then
		return
	end
	started = true
	local state = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("State") :: RemoteEvent
	state.OnClientEvent:Connect(RidePanel.Update)
end

if not R.On then
	(RidePanel :: any).Open = nil -- desligados no Config: sem janela, o MENU nem mostra o ladrilho
end

return RidePanel
