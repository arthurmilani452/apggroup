--[[
	MenuPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a janela do MENU, a porta para as outras telas (menos a LOJA). Doze ladrilhos (as contas no
	Shared/MenuRules; o que cada um abre está no Hud.On), a primeira fila colorida e a segunda da cor da noite; embaixo, a MOCHILA de couro com o que a
	pessoa guarda (os decodificadores na frente, com o número mesmo quando é zero) e o bilhete do PRÓXIMO PRÊMIO (NextPrize).
	  • abre e fecha no mesmo botão (Hud.OnMenu), na tecla M e no gatilho da esquerda do controle (UI.Menu.Keys); fecha também no X, no Esc, no B do
	    controle e tocando fora
	  • não abre em cena, na fuga, na briga, escondido, na corrida nem com as mãos ocupadas: sai um aviso curto (MENU_LATER). Se uma dessas começa com ela
	    aberta, ela fecha sozinha
	  • as bolinhas são as do Hud.Waiting: a do ladrilho e a soma no botão contam a mesma coisa
	  • o dono do jogo tem um botão a mais na faixa, do lado do X: o PAINEL DO DONO (Hud.On.Owner; quem diz que é ele é o servidor)
	  • na faixa, para todos, a plaquinha do BOA NOITE, com a lua de máscara (Hud.On.Night)
	  MenuPanel.Start()             depois do Hud.Mount e do PanelKit.Init
	  MenuPanel.Update(snapshot)    cada State do servidor
	  MenuPanel.Toggle(), Open(), Close(), IsOpen()
	  MenuPanel.Tag(ladrilho, texto ou nil)   a plaquinha verde de um ladrilho ("+10%" no dos amigos)
	  MenuPanel.TileRect(ladrilho)  posição e tamanho dele na tela, com a janela aberta (a seta do tutorial); nil = fechada
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local NextPrize = require(script.Parent:WaitForChild("NextPrize"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local filmed, Cutscenes = pcall(function() -- se as cenas não carregarem, o MENU abre assim mesmo: ele é a porta de tudo
	return require(script.Parent:WaitForChild("Cutscenes")) :: any
end)

local MenuPanel = {}

local M = Config.UI.Menu
local C = UI.Colors
local MIDDLE = Vector2.new(0.5, 0.5)
local LEATHER = Config.UI.Weapons.Belt -- o mesmo couro do cinto
local TONES = Config.UI.Kit.Tones :: { [string]: { string } } -- Comum, Raro e Epico são os nomes dos decodificadores também
local OLD = { Base = "OnBase", Heists = "OnPhone", Gifts = "OnGifts", Dance = "OnDance", Settings = "OnSettings" } -- o nome de antes, no Hud
local player = Players.LocalPlayer

type Tile = { Button: TextButton, Icon: GuiObject, Mark: (string) -> (), Pill: Frame, Tag: TextLabel, Lock: ImageLabel, Shut: boolean }
type Pocket = { Host: Frame, Icon: GuiObject, Count: TextLabel }

local snapshot: any = nil
local shell: any = nil
local tiles: { [string]: Tile } = {}
local pockets: { [string]: Pocket } = {}
local tags: { [string]: string } = {}
local shape = "" -- quais ladrilhos e quantos bolsos estão desenhados

local function opener(name: string): (() -> ())?
	return Hud.On[name] or (if OLD[name] then (Hud :: any)[OLD[name]] else nil)
end

local function names(): { string }
	local list = {}
	for _, name in MenuRules.Tiles do
		if opener(name) then
			table.insert(list, name)
		end
	end
	return list
end

-- a tela de agora, para o MenuRules.May
local function busy(): { [string]: any }
	local now: { [string]: any } = table.clone(ScreenTurn.Busy() :: any)
	now.Scene = filmed and Cutscenes.Busy()
	now.Hands = player:GetAttribute("HandsBusy") == true and player:GetAttribute("Treading") ~= true -- na esteira, pode
	local hit = player.Character and tonumber(player.Character:GetAttribute("LastHit")) -- no relógio do servidor
	now.Fight = hit ~= nil and Workspace:GetServerTimeNow() - hit < M.Fight
	return now
end

---------------------------------------------------------------------
-- Os ladrilhos
---------------------------------------------------------------------

local function press(name: string)
	local open, one = opener(name), tiles[name]
	if MenuRules.Locked(snapshot)[name] then
		if one then
			UI.shake(one.Icon)
		end
		PanelKit.Toast("MENU_LOCKED", "info")
	elseif open then
		MenuPanel.Close()
		open()
	end
end

local function toneOf(name: string): string | Color3
	local look = M.Looks[name]
	return look.Tone or Color3.fromHex(look.Color)
end

local function paint()
	local waiting = Hud.Waiting()
	local locked = MenuRules.Locked(snapshot)
	local gifts = Hud.GiftView()
	local album = if type(snapshot) == "table" and type(snapshot.Album) == "table" then tonumber(snapshot.Album.Percent) or 0 else 0
	for name, one in tiles do
		one.Mark(MenuRules.Mark(waiting[name] or 0))
		local shut = locked[name] == true
		if one.Shut ~= shut then -- trancado: a cor da noite, o desenho no escuro e o cadeado
			one.Shut, one.Lock.Visible = shut, shut
			Skin.Tone(one.Button, if shut then "Noite" else toneOf(name))
			one.Button:SetAttribute("State", if shut then "gray" else nil)
			if one.Icon:IsA("ImageLabel") then
				one.Icon.ImageColor3 = if shut then Color3.fromRGB(70, 78, 120) else C.White
			end
		end
		local text = tags[name] or ""
		if name == "Gifts" and gifts and gifts.Ready <= 0 then
			text = gifts.Text -- quanto falta para o próximo
		elseif name == "Base" and not waiting.Base and MenuRules.Better(snapshot) then
			text = "+"
		elseif name == "Album" and album > 0 then
			text = "+" .. album .. "%" -- o quanto o álbum já paga a mais
		end
		one.Tag.Text = if shut then "" else text
		one.Pill.Visible = one.Tag.Text ~= ""
	end
	for _, item in MenuRules.Bag(snapshot) do
		local pocket = pockets[item.Id]
		if pocket then
			local text, old = "x" .. Format.Short(item.Count), pocket.Count.Text
			pocket.Count.Text = text
			if old ~= "" and old ~= text then
				UI.pulse(pocket.Host, 0.16)
			end
			pocket.Count.TextColor3 = if item.Count > 0 then C.White else C.Mute
			pocket.Host.BackgroundColor3 = Color3.fromHex(if item.Count > 0 and TONES[item.Id] then TONES[item.Id][2] else M.Deep)
			if pocket.Icon:IsA("ImageLabel") then
				pocket.Icon.ImageTransparency = if item.Count > 0 then 0 else 0.55
			end
		end
	end
end

-- um ladrilho: o desenho grande pulando para fora por cima, o nome no pé, a bolinha numa quina e a plaquinha na outra
local function tile(host: Frame, name: string, order: number, x: number, y: number, w: number, h: number, high: boolean): TextButton
	local look = M.Looks[name]
	local button = Toy.Card(host, {
		Name = name, AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x + w / 2, y + h / 2), Size = UDim2.fromOffset(w, h), Radius = M.Radius, ZIndex = 2,
	}, toneOf(name), function()
		press(name)
	end)
	local letters = if high then M.Name else M.NameLow
	local floor = h - 9 - letters + 3 -- o desenho pisa em cima da palavra e, se a fila é baixa, passa do alto
	local art = math.floor(math.min(w * M.Art, floor + M.Out))
	local icon = UI.icon({
		Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0, floor - art / 2), Size = UDim2.fromOffset(art, art), Rotation = if order % 2 == 0 then 3 else -3, ZIndex = 3, Parent = button,
	}, MenuRules.Picture(look.Icons), string.sub(Locale.T("MENU_" .. name), 1, 1))
	UI.label({
		Name = "Word", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -9), Size = UDim2.new(1, -12, 0, letters), Text = Locale.T("MENU_" .. name), Font = UI.TitleFont, TextColor3 = C.Paper, StrokeThickness = 3.5,
		ZIndex = 4, Parent = button,
	})
	local _, show = Toy.Badge(button, UDim2.new(1, -8, 0, 8), M.Badge)
	local wide = if name == "Base" then M.Tag else M.TagW
	local pill = UI.create("Frame", {
		Name = "Tag", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(wide / 2 + 2, 14), Size = UDim2.fromOffset(wide, M.Tag), Rotation = -6, BackgroundColor3 = if name == "Gifts" then C.Ink else C.Buy, Skin = false, Visible = false, ZIndex = 5, Parent = button,
	}, { UI.corner(M.Tag), UI.border(C.Ink, 3) })
	local tag = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -4, 0, 24), Font = UI.TitleFont, Text = "", StrokeThickness = 2.5, ZIndex = 6, Parent = pill })
	local lock = Toy.Image(button, "Lock", "mi_cadeado", {
		AnchorPoint = MIDDLE, Position = icon.Position + UDim2.fromOffset(art * 0.3, art * 0.22), Size = UDim2.fromOffset(art * M.Lock, art * M.Lock), Rotation = 6, ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 3,
	})
	lock.Image = MenuRules.Picture({ "mi_cadeado", "kit_i_cadeado" })
	tiles[name] = { Button = button, Icon = icon, Mark = show, Pill = pill, Tag = tag, Lock = lock, Shut = false }
	return button
end

---------------------------------------------------------------------
-- A mochila
---------------------------------------------------------------------

local function hide(props: { [string]: any }, color: string, radius: number, line: number): Frame
	props.BackgroundColor3, props.Skin = Color3.fromHex(color), false
	return UI.create("Frame", props, { UI.corner(radius), UI.border(C.Ink, line), UI.lid() })
end

-- o zíper: a fita escura, os dentes (cinco por quadro: o degradê aceita até vinte marcas) e o puxador
local function zipper(host: Frame, w: number)
	local tape = UI.create("Frame", { Name = "Zip", Position = UDim2.fromOffset(16, 3 - M.Zip / 2), Size = UDim2.new(1, -32, 0, M.Zip), BackgroundColor3 = Color3.fromHex(M.Deep), Skin = false, ZIndex = 3, Parent = host }, { UI.corner(M.Zip), UI.border(C.Ink, 3) })
	local marks = { NumberSequenceKeypoint.new(0, 0) }
	for i = 1, 5 do
		local stop = i / 5
		for _, mark in { { stop - 0.09, 0 }, { stop - 0.089, 1 }, if i < 5 then { stop - 0.001, 1 } else { 1, 1 } } do
			table.insert(marks, NumberSequenceKeypoint.new(mark[1], mark[2]))
		end
		if i < 5 then
			table.insert(marks, NumberSequenceKeypoint.new(stop, 0))
		end
	end
	local count = math.max(1, math.floor((w - 56) / 80))
	for i = 1, count do
		UI.create("Frame", {
			Name = "Teeth", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 12 + (i - 1) * (w - 56) / count, 0.5, 0), Size = UDim2.new(0, (w - 56) / count, 0.5, 0), BackgroundColor3 = Color3.fromHex(LEATHER.Stitch), BorderSizePixel = 0, ZIndex = 3, Parent = tape,
		}, { UI.create("UIGradient", { Transparency = NumberSequence.new(marks) }) })
	end
	local pull = UI.create("Frame", { Name = "Pull", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(1, -34, 0, -3), Size = UDim2.fromOffset(21, 36), Rotation = 8, BackgroundColor3 = C.Action, Skin = false, ZIndex = 5, Parent = tape }, { UI.corner(7), UI.border(C.Ink, 3), UI.lid() })
	UI.create("Frame", { Name = "Hole", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -7), Size = UDim2.fromOffset(8, 10), BackgroundColor3 = C.Ink, Skin = false, ZIndex = 5, Parent = pull }, { UI.corner(4) })
end

-- um bolso: o desenho, o número e, nos decodificadores, a cor da raridade no fundo (vazio, volta a ser couro)
local function pocket(parent: Frame, item: MenuRules.Pocket, x: number, y: number, w: number, h: number, letters: number)
	local hole = UI.create("Frame", { Name = item.Id, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = Color3.fromHex(M.Deep), Skin = false, ZIndex = 4, Parent = parent }, { UI.corner(12), UI.border(C.Ink, 2.5) })
	local art = math.min(w, h) * 1.02
	local icon = UI.icon({
		Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, -w * 0.06, 0.5, -h * 0.1), Size = UDim2.fromOffset(art, art), ZIndex = 5, Parent = hole,
	}, MenuRules.Picture({ "mi_" .. item.Icon, item.Icon }), "")
	local count = UI.label({
		Name = "Count", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -1, 1, 5), Size = UDim2.new(1, 4, 0, letters), Font = UI.TitleFont, Text = "", StrokeThickness = 3.5, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 6, Parent = hole,
	})
	pockets[item.Id] = { Host = hole, Icon = icon, Count = count }
end

local function backpack(host: Frame, y: number, w: number)
	local h, left = M.BagH, 124
	local body = hide({ Name = "Bag", Position = UDim2.fromOffset(0, y), Size = UDim2.fromOffset(w, h), ZIndex = 2, Parent = host }, LEATHER.Color, 20, 4)
	zipper(body, w)
	UI.icon({
		Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(left / 2 - 2, h * 0.36), Size = UDim2.fromOffset(118, 118), Rotation = -6, TextColor3 = C.Orange, ZIndex = 6, Parent = body,
	}, MenuRules.Picture({ "mi_mochila", "malote" }), "")
	UI.label({
		Name = "Title", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0, left / 2, 1, -10), Size = UDim2.fromOffset(left - 12, 28), Text = Locale.T("MENU_BAG"), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5, ZIndex = 7, Parent = body,
	})
	-- os três decodificadores num bolso só, com o nome, maiores que o resto
	local items = MenuRules.Bag(snapshot)
	local gap, pad, top, foot, rest = 7, 9, 22, 15, #items - 3
	local unit = (w - left - 2 * gap - 2 * pad - 12 - (rest - 1) * gap - 14) / (3 * M.Big + rest)
	local big, small = math.floor(unit * M.Big), math.floor(unit)
	local sleeve = hide({ Name = "Decoders", Position = UDim2.fromOffset(left, top), Size = UDim2.fromOffset(3 * big + 2 * gap + 2 * pad, h - top - foot), ZIndex = 3, Parent = body }, LEATHER.Loop, 14, 3)
	UI.label({
		Name = "Title", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 4), Size = UDim2.new(1, -2 * pad, 0, 24), Text = Locale.T("MENU_DECODERS"), Font = UI.TitleFont, TextColor3 = C.Paper, StrokeThickness = 3, ZIndex = 4, Parent = sleeve,
	})
	for i = 1, 3 do
		pocket(sleeve, items[i], pad + (i - 1) * (big + gap), 31, big, h - top - foot - 31 - 10, M.Count)
	end
	local start, side = left + 3 * big + 2 * gap + 2 * pad + 12, math.min(small + 12, h - top - foot)
	for i = 4, #items do
		pocket(body, items[i], start + (i - 4) * (small + gap), h - foot - side, small, side, M.Count - 2)
	end
end

---------------------------------------------------------------------
-- A janela
---------------------------------------------------------------------

local function build(): { GuiObject }
	local host = shell.Body :: Frame
	NextPrize.Unmount()
	for _, old in host:GetChildren() do
		if old:IsA("GuiObject") then
			old:Destroy()
		end
	end
	table.clear(tiles)
	table.clear(pockets)
	local w, h = shell.Room()
	local narrow = w < M.NarrowW
	local cols, list = if narrow then M.NarrowCols else M.Cols, names()
	shape = table.concat(list, " ") .. #MenuRules.Bag(snapshot)
	local cells, rows = MenuRules.Grid(list, cols)
	local foot = if narrow then M.BagH + M.Gap + M.TicketH else M.BagH -- em pé, o bilhete fica embaixo da mochila
	local free = h - foot - rows * M.RowGap
	local tops, y = {}, 0
	for row = 1, rows do
		local tall = if rows == 2 then free * (if row == 1 then M.First else 1 - M.First) else free / rows
		tops[row] = { y, tall }
		y += tall + M.RowGap
	end
	local queue: { GuiObject } = {}
	for i, cell in cells do
		local top, each = tops[cell.Row], (w - (cell.Of - 1) * M.Gap) / cell.Of
		table.insert(queue, tile(host, cell.Name, i + cell.Row, (cell.Col - 1) * (each + M.Gap), top[1], each, top[2], cell.Row * 2 <= rows))
	end
	local long = if narrow then w else M.TicketW
	backpack(host, h - foot, if narrow then w else w - long - M.Gap - 4)
	local ticket = UI.create("Frame", {
		Name = "Next", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromOffset(w, h), Size = UDim2.fromOffset(long, M.TicketH), BackgroundTransparency = 1, ZIndex = 2, Parent = host,
	})
	NextPrize.Mount(ticket, long, M.TicketH)
	paint()
	return queue
end

-- a plaquinha dourada na faixa, só na tela do dono do jogo
local function ownerButton(panel: Frame)
	local open = Hud.On.Owner
	if not open or player:GetAttribute("GameOwner") ~= true then
		return
	end
	local O = M.Owner
	local button = Toy.Card(panel, {
		Name = "Owner", AnchorPoint = Vector2.new(1, 0.5), Position = Toy.CloseAt() - UDim2.fromOffset(Config.UI.Panel.CloseSize / 2 + O.Gap, 0), Size = UDim2.fromOffset(O.W, O.H), ZIndex = 9,
	}, "Lendario", function()
		MenuPanel.Close()
		open()
	end)
	UI.icon({ Name = "Icon", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(O.H * 0.62, O.H * 0.4), Size = UDim2.fromOffset(O.Art, O.Art), Rotation = -8, ZIndex = 4, Parent = button }, MenuRules.Picture({ "dis_coroa", "EmblemaCoroa" }), "")
	UI.label({
		Name = "Word", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, O.H * 1.24, 0.5, -2), Size = UDim2.new(1, -O.H * 1.24 - 12, 0, O.Word), Text = Locale.T("ADM_SEAL"), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 5, Parent = button,
	})
end

-- a do BOA NOITE, para todos (Hud.On.Night): do lado do X ou, na tela do dono, da dele. Sem lugar para a palavra, fica só a lua
local function nightButton(panel: Frame, wide: number)
	local open = Hud.On.Night
	local old = panel:FindFirstChild("Night")
	if old then
		old:Destroy()
	end
	if not open then
		return
	end
	local N, owner = M.Night, panel:FindFirstChild("Owner")
	local from = Config.UI.Panel.CloseSize / 2 + M.Owner.Gap + (if owner then M.Owner.W + N.Gap else 0)
	local worded = wide - from - M.Title >= N.W
	local button = Toy.Card(panel, {
		Name = "Night", AnchorPoint = Vector2.new(1, 0.5), Position = Toy.CloseAt() - UDim2.fromOffset(from, 0), Size = UDim2.fromOffset(if worded then N.W else N.Low, N.H), ZIndex = 9,
	}, Color3.fromHex("#5560D8"), function()
		MenuPanel.Close()
		open()
	end)
	local center = if worded then UDim2.new(0, N.H * 0.72, 0.5, -5) else UDim2.new(0.5, 0, 0.5, -5)
	if not filmed or not pcall(function()
		(require(script.Parent:WaitForChild("BedtimeCard")) :: any).Moon(button, center, N.Art, 4, -6)
	end) then
		UI.icon({ Name = "Moon", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(N.H, N.H), ZIndex = 4, Parent = button }, nil, "Z")
	end
	if worded then
		UI.label({
			Name = "Word", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, N.H * 1.5, 0.5, -2), Size = UDim2.new(1, -N.H * 1.5 - 12, 0, N.Word), Text = Locale.T("BED_NAME"), Font = UI.TitleFont, TextColor3 = C.Paper,
			StrokeThickness = 3.5, ZIndex = 4, Parent = button,
		})
	end
end

function MenuPanel.IsOpen(): boolean
	return shell ~= nil
end

function MenuPanel.Close()
	if shell then
		shell.Close()
	end
end

function MenuPanel.Open()
	if shell then
		return
	end
	if not MenuRules.May(busy()) then
		PanelKit.Toast("MENU_LATER", "bad")
		return
	end
	local touch = UserInputService.TouchEnabled
	local mine: any = nil
	mine = PanelKit.Shell({
		Name = "Menu", Width = if touch then M.W else M.PcW, Height = if touch then M.H else M.PcH, TallHeight = M.TallH, Title = Locale.T("MENU_TITLE"), Color = Color3.fromHex(M.Color),
		Icon = if (AssetIds.mi_menu or "") ~= "" then "mi_menu" else nil,
		OnClose = function()
			if shell == mine then
				shell = nil
				NextPrize.Unmount()
			end
		end,
	})
	shell = mine
	ownerButton(mine.Panel)
	nightButton(mine.Panel, (mine.Room()))
	UI.queue(build(), 0.05)
	mine.Fitted.Event:Connect(function() -- virou o celular
		build()
		nightButton(mine.Panel, (mine.Room()))
	end)
	task.spawn(function() -- começou uma perseguição, uma cena: ela sai da frente
		while shell == mine do
			task.wait(M.Look)
			if shell == mine and not MenuRules.May(busy()) then
				mine.Close()
			end
		end
	end)
end

function MenuPanel.Toggle()
	if shell then
		MenuPanel.Close()
	else
		MenuPanel.Open()
	end
end

function MenuPanel.Update(value: any)
	snapshot = value
	if shell then
		if table.concat(names(), " ") .. #MenuRules.Bag(value) ~= shape then
			build() -- apareceu um ladrilho ou um bolso
		else
			paint()
		end
	end
end

function MenuPanel.Tag(name: string, text: string?)
	if tags[name] ~= text then
		tags[name] = text :: any
		if shell then
			paint()
		end
	end
end

function MenuPanel.TileRect(name: string): (Vector2?, Vector2?)
	local one = tiles[name]
	if shell and one and one.Button.Parent then
		return one.Button.AbsolutePosition, one.Button.AbsoluteSize
	end
	return nil, nil
end

function MenuPanel.Start()
	Hud.OnMenu = MenuPanel.Toggle
	Hud.BaseSpot = function()
		return MenuPanel.TileRect("Base")
	end
	Hud.OnWaiting = function()
		if shell then
			paint()
		end
	end
end

return MenuPanel
