--[[
	GangPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A QUADRILHA na tela: a terceira aba do mural dos GOLPES (montar o bando, ou o bando com os 6 lugares e o baú da semana), o cartãozinho de convite e
	os avisos dela. Só mostra e pede (Remotes.Gangs): quem decide tudo é o Game/Gangs. As cenas são do GangFX.
	  GangPanel.Start({ Host, Order })         liga: Host = a coluna dos avisos; Order() = o próximo lugar nela. Com a linha do PRÓXIMO PRÊMIO no jogo
	                                           (NextPrize), o próximo baú entra nela sozinho
	  GangPanel.Mount(open)                    desenha a página dentro do mural (PhonePanel.Pages.Gang)
	  GangPanel.State()                        o último estado do servidor, ou nil
	  GangPanel.Card(notice)                   o cartão de convite; notice = { Id, Name, Look, Members, Life }
	O estado (Gangs.State): sem bando { Need, NoInvite, Left }; com bando, mais { Id, Look, Boss, Points, Mine, Took, Place?, Short, Crown, Members, Worth }.
]]

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SocialService = game:GetService("SocialService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local GangRules = require(Shared:WaitForChild("GangRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local GangBadge = require(script.Parent:WaitForChild("GangBadge"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local SettingsPanel = require(script.Parent:WaitForChild("SettingsPanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local GangPanel = {}

local player = Players.LocalPlayer
local C = UI.Colors
local G = Config.Gang
local S = Config.UI.Gang
local LEFT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center
local GOLD, PURPLE, WOOD = Color3.fromHex("#FFC927"), Color3.fromHex("#8A4BFF"), Color3.fromHex("#C98F57")

type Box = { X: number, Y: number, W: number, H: number }

local remote: RemoteFunction? = nil
local state: any = nil
local stateAt = 0
local page: { Open: any, Draw: () -> (), Body: Frame }? = nil
local calling = false -- na lista de quem chamar
local called: { [number]: number } = {} -- quem eu acabei de chamar (os.clock)
local draft = { 1, 1, 1, 1 } -- a escolha de quem está montando: os lugares em First, Second, Emblems e Colors
local asking = false
local hooks: any = {}

local function plural(key: string, n: number): string
	return Locale.T(if n == 1 then key .. "_ONE" else key, { n = n })
end

-- quanto falta para a semana virar
local function span(seconds: number): string
	local hours = math.max(0, math.ceil(seconds / 3600))
	if hours >= 24 then
		return Locale.T("GANG_DAYS", { d = hours // 24, h = hours % 24 })
	end
	return Locale.T("MISSIONS_HOURS", { h = math.max(0, seconds // 3600), m = math.max(1, seconds // 60 % 60) })
end

local function signature(s: any): string
	if type(s) ~= "table" then
		return ""
	end
	local copy = table.clone(s)
	copy.Left = nil -- o relógio anda sozinho: não refaz a página debaixo do dedo
	return HttpService:JSONEncode(copy)
end

local function redraw()
	if page and page.Body.Parent then
		page.Draw()
	end
end

local function take(new: any)
	if type(new) ~= "table" then
		return
	end
	local before = signature(state)
	state, stateAt = new, os.clock()
	if state.Id == nil then
		calling = false
	end
	if signature(state) ~= before then
		redraw()
	end
end

-- um pedido por vez (false = outro ainda não voltou). `after(ok, why)` roda quando a resposta chega
local function ask(after: ((boolean, string?) -> ())?, action: string, ...: any): boolean
	if asking or not remote then
		return false
	end
	asking = true
	local args = table.pack(...)
	task.spawn(function()
		local ran, ok, why, with, new = pcall(function()
			return (remote :: any):InvokeServer(action, table.unpack(args, 1, args.n))
		end)
		asking = false
		if not ran then
			warn("[GangPanel] " .. action .. " falhou:", ok)
			ok, why, with, new = false, "GANG_BUSY", nil, nil
		end
		take(new)
		if not ok and type(why) == "string" then
			PanelKit.Toast(why, "bad", with)
			UISound.Play("UiDeny")
		end
		if after then
			after(ok == true, if type(why) == "string" then why else nil)
		end
	end)
	return true
end

---------------------------------------------------------------------
-- Peças da página
---------------------------------------------------------------------
local words, tape = MissionBoard.Words, MissionBoard.Tape

local function look(): any
	return { A = G.First[draft[1]], B = G.Second[draft[2]], Emblem = G.Emblems[draft[3]], Color = draft[4] }
end

-- um texto claro direto na cortiça (as `words` são tinta no papel)
local function chalk(parent: Instance, name: string, text: string, size: number, box: Box, props: { [string]: any }?): TextLabel
	local all = props or {}
	all.Name, all.Text, all.Position, all.Size, all.Parent = name, text, UDim2.fromOffset(box.X, box.Y + (box.H - size) / 2), UDim2.fromOffset(box.W, size), parent
	all.TextColor3, all.StrokeThickness, all.TextXAlignment, all.ZIndex = all.TextColor3 or C.White, all.StrokeThickness or 4, all.TextXAlignment or CENTER, all.ZIndex or 5
	return UI.label(all)
end

-- o nome de uma pessoa: do tamanho certo para ler; comprido demais, acaba em reticências
local function personName(parent: Instance, text: string, size: number, box: Box, align: Enum.TextXAlignment)
	UI.label({
		Name = "Name", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), Text = text, TextScaled = false, TextSize = size, TextTruncate = Enum.TextTruncate.AtEnd, Font = UI.NumberFont, TextColor3 = C.Ink, StrokeThickness = 0,
		TextXAlignment = align, ZIndex = 5, Parent = parent,
	})
end

local function button(parent: Instance, name: string, box: Box, color: Color3, text: string, act: () -> ()): TextButton
	local btn, label = UI.button({ Name = name, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundColor3 = color, ZIndex = 5, Parent = parent }, text, act)
	label.AnchorPoint, label.Position, label.Size = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0.5, -1), UDim2.new(1, -22, 0, math.floor(math.min(box.H * 0.6, 46)))
	return btn
end

local function paper(parent: Instance, name: string, box: Box, props: { [string]: any }?): Frame
	local all = props or {}
	all.Name, all.Position, all.Size = name, UDim2.fromOffset(box.X, box.Y), UDim2.fromOffset(box.W, box.H)
	all.BackgroundColor3, all.Skin, all.ZIndex, all.Parent = all.BackgroundColor3 or C.White, false, all.ZIndex or 4, parent
	return UI.create("Frame", all, { UI.corner(16), UI.border(C.Ink, 3) })
end

-- o retrato de uma pessoa: a foto que o Roblox tem do boneco dela; por baixo, o ladrãozinho, para quem a foto não chegou
local BACKS = { "#BFE6FF", "#FFE2A8", "#CDF5C4", "#FFD0DF", "#DCD2FF", "#FFD6B8" }
local function face(parent: Instance, userId: number, box: Box, z: number)
	local frame = UI.create("Frame", {
		Name = "Face", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundColor3 = Color3.fromHex(BACKS[userId % #BACKS + 1]), Skin = false, ClipsDescendants = true, ZIndex = z, Parent = parent,
	}, { UI.corner(12), UI.border(C.Ink, 3) })
	PanelKit.Sticker(frame, "Mask", "cara_3", UDim2.fromScale(0.5, 0.56), box.W * 0.9, z)
	UI.create("ImageLabel", { Name = "Photo", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = ("rbxthumb://type=AvatarHeadShot&id=%d&w=150&h=150"):format(userId), ZIndex = z + 1, Parent = frame }, { UI.corner(12) })
end

---------------------------------------------------------------------
-- Montar o bando
---------------------------------------------------------------------

-- uma fila que rola de lado; `fill(cell, i)` desenha cada quadradinho
local function strip(parent: Instance, name: string, box: Box, count: number, slot: number, fill: (cell: TextButton, i: number) -> ())
	local list = UI.create("ScrollingFrame", {
		Name = name, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundTransparency = 1, BorderSizePixel = 0, ScrollingDirection = Enum.ScrollingDirection.X, CanvasSize = UDim2.fromOffset(count * box.H, 0),
		ScrollBarThickness = 0, ClipsDescendants = true, ZIndex = 4, Parent = parent,
	})
	local picks = {}
	local function mark()
		for i, pick in picks do
			pick.Visible = i == draft[slot]
		end
		-- a escolhida fica à vista (o SORTEAR pode cair fora do pedaço que aparece)
		local x, left = (draft[slot] - 1) * box.H, list.CanvasPosition.X
		if x < left or x + box.H > left + box.W then
			list.CanvasPosition = Vector2.new(math.clamp(x - box.W / 2 + box.H / 2, 0, math.max(0, count * box.H - box.W)), 0)
		end
	end
	for i = 1, count do
		local cell = UI.bare({ Name = name .. i, Position = UDim2.fromOffset((i - 1) * box.H + 4, 4), Size = UDim2.fromOffset(box.H - 8, box.H - 8), ZIndex = 4, Parent = list }, "", function()
			draft[slot] = i
			mark()
			UI.pulse(picks[i], 1.12)
			if hooks.Paint then
				hooks.Paint()
			end
		end)
		picks[i] = UI.create("Frame", { Name = "Pick", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -2, 1, -2), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = cell }, { UI.corner(20), UI.border(C.Ink, 4) })
		fill(cell, i)
	end
	mark()
	return mark
end

-- uma palavra do nome, com uma seta de cada lado
local function wheel(parent: Instance, name: string, box: Box, list: { string }, slot: number, say: (id: string) -> string): () -> ()
	local side = box.H
	local plate = paper(parent, name, { X = box.X + side + 6, Y = box.Y + 4, W = box.W - 2 * side - 12, H = box.H - 8 })
	local text = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -24, 0, math.min(46, box.H * 0.58)), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 5, Parent = plate })
	local function show()
		text.Text = say(list[draft[slot]])
	end
	for i, step in { -1, 1 } do
		local arrow = UI.button({ Name = name .. (if step < 0 then "Back" else "Next"), Position = UDim2.fromOffset(if i == 1 then box.X else box.X + box.W - side, box.Y + 2), Size = UDim2.fromOffset(side, side - 4), BackgroundColor3 = C.Action, ZIndex = 5, Parent = parent }, "", function()
			draft[slot] = (draft[slot] - 1 + step) % #list + 1
			show()
			UI.pulse(plate, 1.06)
			if hooks.Paint then
				hooks.Paint()
			end
		end)
		local mark = PanelKit.Sticker(arrow, "Arrow", "toy_seta", UDim2.fromScale(0.5, 0.48), side * 0.56, 6, if step < 0 then -90 else 90)
		mark.ImageColor3 = C.White
	end
	show()
	return show
end

local function makePage(body: Frame, w: number, h: number, flat: boolean)
	local top = if flat then S.Top else S.TopTall
	local need = if state then state.Need or 0 else 0
	local row, gap = if flat then S.Row else S.RowTall, if flat then 3 else 12
	local left = if flat then S.Left else w
	local flagH = if flat then S.Flag else S.FlagTall
	local _, paint = GangBadge.Flag(body, { Position = UDim2.fromOffset(if flat then 0 else (w - flagH * 1.3) / 2, top - 8), Size = UDim2.fromOffset(if flat then left else math.floor(flagH * 1.3), flagH), ZIndex = 4 })
	local label = UI.create("Frame", { Name = "NameRoom", Position = UDim2.fromOffset(0, top + flagH - 34), Size = UDim2.fromOffset(left, 52), BackgroundTransparency = 1, ZIndex = 9, Parent = body })
	local shows = {}
	hooks.Paint = function()
		paint(look())
		label:ClearAllChildren()
		tape(label, "Name", GangBadge.Name(look()), UDim2.fromScale(0.5, 0.5), math.min(left - 14, if flat then 290 else 460), if flat then 46 else 58, -1.4, 9)
	end
	local x, y, wide = if flat then left + 18 else 0, if flat then top - 4 else top + flagH + 72, if flat then w - left - 18 else w
	table.insert(shows, wheel(body, "First", { X = x, Y = y, W = wide, H = row }, G.First, 1, function(id)
		return Locale.T("GANG_A_" .. id)
	end))
	table.insert(shows, wheel(body, "Second", { X = x, Y = y + row + gap, W = wide, H = row }, G.Second, 2, function(id)
		return Locale.T("GANG_B_" .. id)
	end))
	table.insert(shows, strip(body, "Emblem", { X = x, Y = y + 2 * (row + gap), W = wide, H = row }, #G.Emblems, 3, function(cell, i)
		GangBadge.Draw(cell, { Emblem = G.Emblems[i], Color = 5 }, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.84, 0.84), ZIndex = 5 })
	end))
	table.insert(shows, strip(body, "Color", { X = x, Y = y + 3 * (row + gap), W = wide, H = row }, #G.Colors, 4, function(cell, i)
		UI.create("Frame", { Name = "Dot", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.74, 0.74), BackgroundColor3 = Color3.fromHex(G.Colors[i]), Skin = false, ZIndex = 5, Parent = cell }, { UI.corner(99), UI.border(C.Ink, 4) })
	end))
	local foot = if flat then h - row else y + 4 * (row + gap)
	local mixW = if flat then left - 60 else math.floor(w * 0.34)
	button(body, "Mix", { X = if flat then 30 else 0, Y = foot, W = mixW, H = row - 4 }, PURPLE, Locale.T("GANG_MIX"), function()
		for slot, list in { G.First, G.Second, G.Emblems, G.Colors } :: { { any } } do
			draft[slot] = math.random(#list)
		end
		for _, show in shows do
			show()
		end
		hooks.Paint()
	end)
	local go = { X = if flat then x else mixW + 14, Y = foot, W = if flat then wide else w - mixW - 14, H = row - 4 }
	if need > 0 then
		local plate = paper(body, "Need", go, { BackgroundColor3 = Color3.fromHex("#FFF3C9") })
		words(plate, "Text", plural("GANG_NEED", need), if flat then 28 else 32, { X = 14, Y = 0, W = go.W - 28, H = go.H }, { TextXAlignment = CENTER, ZIndex = 5 })
	else
		button(body, "Primary", go, C.Buy, Locale.T("GANG_MAKE"), function()
			local l = look()
			ask(function(ok)
				if ok then
					UISound.Play("UiBuy")
				end
			end, "Create", l.A, l.B, l.Emblem, l.Color)
		end)
	end
	local say = if flat then { X = 4, Y = top + flagH + 24, W = left - 8, H = math.min(84, foot - top - flagH - 40) } else { X = 0, Y = top + flagH + 20, W = w, H = 48 }
	UI.label({ Name = "Pitch", Position = UDim2.fromOffset(say.X, say.Y), Size = UDim2.fromOffset(say.W, say.H), Text = Locale.T("GANG_PITCH"), TextWrapped = true, TextColor3 = C.White, StrokeThickness = 3, TextXAlignment = CENTER, ZIndex = 5, Parent = body })
	hooks.Paint()
end

---------------------------------------------------------------------
-- O bando: a bandeira, os 6 lugares, o baú da semana
---------------------------------------------------------------------

local function invite()
	calling = true
	redraw()
end

local function seat(parent: Instance, i: number, member: any, box: Box)
	local place = { Name = "Seat" .. i, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), ZIndex = 4, Parent = parent } :: { [string]: any }
	if not member then
		-- lugar vago: só a marca no mural, apagada. Para o chefe, tocar nele também chama gente
		local free: GuiObject
		if state.Boss then
			free = UI.bare(place, "", invite)
		else
			place.BackgroundTransparency = 1
			free = UI.create("Frame", place)
		end
		UI.create("Frame", { Name = "Mark", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.8, Skin = false, ZIndex = 4, Parent = free }, { UI.corner(16) })
		words(free, "Text", Locale.T("GANG_SEAT"), 28, { X = 0, Y = 0, W = box.W, H = box.H }, { TextXAlignment = CENTER, TextTransparency = 0.35, ZIndex = 5 })
		return
	end
	local mine = member.Id == player.UserId
	local card: GuiObject
	if state.Boss and not mine then
		card = UI.bare(place, "", function()
			UI.confirm((page :: any).Open.Panel, Locale.T("GANG_KICK_ASK", { name = member.Name }), Locale.T("GANG_KICK_SAY"), Locale.T("GANG_KICK"), C.Danger, function()
				ask(nil, "Kick", member.Id)
			end)
		end)
	else
		place.BackgroundTransparency = 1
		card = UI.create("Frame", place)
	end
	paper(card, "Paper", { X = 0, Y = 0, W = box.W, H = box.H }, { BackgroundColor3 = if mine then Color3.fromHex("#FFF0B8") else C.White, ZIndex = 4 })
	-- em cima o retrato e os pontos; embaixo, de ponta a ponta, o nome
	local pad, line = 7, math.floor(box.H * 0.28)
	local size = box.H - 2 * pad - line
	face(card, member.Id, { X = pad, Y = pad, W = size, H = size }, 5)
	UI.label({
		Name = "Points", Position = UDim2.fromOffset(pad + size + 6, pad + size * 0.14), Size = UDim2.fromOffset(box.W - size - 3 * pad - 6, size * 0.76), Text = tostring(member.Points), Font = UI.TitleFont, TextColor3 = if member.Points > 0 then C.Buy else Color3.fromHex("#B9BFD3"),
		StrokeThickness = if member.Points > 0 then 4 else 0, ZIndex = 5, Parent = card,
	})
	personName(card, member.Name, math.floor(line * 0.86), { X = pad + 2, Y = box.H - pad - line + 4, W = box.W - 2 * pad - 4, H = line }, LEFT)
	if member.Boss then
		local tag = UI.create("Frame", { Name = "Boss", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(pad + size * 0.42, 9), Size = UDim2.fromOffset(74, 25), Rotation = -7, BackgroundColor3 = GOLD, Skin = false, ZIndex = 8, Parent = card }, { UI.corner(9), UI.border(C.Ink, 3) })
		UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -8, 0, 20), Text = Locale.T("GANG_BOSS"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tag })
	end
	if member.Here and not mine then -- está neste servidor agora
		UI.create("Frame", { Name = "Here", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(pad + size - 3, pad + size - 3), Size = UDim2.fromOffset(20, 20), BackgroundColor3 = Color3.fromHex("#4BE06A"), Skin = false, ZIndex = 8, Parent = card }, { UI.corner(99), UI.border(C.Ink, 3) })
	end
end

-- um baú de madeira com a fita de ouro (sem a imagem do contrato); `open` = já abriu
local function chest(parent: Instance, name: string, center: UDim2, size: number, open: boolean, z: number): Frame
	local art = GangBadge.Image(if open then "BauQuadrilhaAberto" else "BauQuadrilha") or GangBadge.Image("BauQuadrilha")
	local box = UI.create("Frame", { Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = z, Parent = parent })
	if art then
		UI.create("ImageLabel", { Name = "Art", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = art, ScaleType = Enum.ScaleType.Fit, ZIndex = z, Parent = box })
		return box
	end
	local function block(what: string, x: number, y: number, w: number, h: number, color: Color3, round: number, turn: number?, over: number?)
		UI.create("Frame", { Name = what, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h), Rotation = turn or 0, BackgroundColor3 = color, Skin = false, ZIndex = z + (over or 0), Parent = box }, { UI.create("UICorner", { CornerRadius = UDim.new(round, 0) }), UI.border(C.Ink, 3) })
	end
	if open then
		block("Coins", 0.5, 0.42, 0.66, 0.34, GOLD, 0.5)
		block("Lid", 0.5, 0.2, 0.86, 0.26, WOOD, 0.45, -8)
	else
		block("Lid", 0.5, 0.36, 0.88, 0.42, WOOD, 0.45)
	end
	block("Body", 0.5, 0.67, 0.88, 0.46, WOOD, 0.2, 0, 1)
	block("Band", 0.5, 0.5, 0.92, 0.12, GOLD, 0.4, 0, 1)
	block("Lock", 0.5, 0.56, 0.22, 0.24, GOLD, 0.3, 0, 2)
	return box
end
GangPanel.Chest = chest

-- a barra da semana: os 5 baús, na mesma distância um do outro para os números caberem; o líquido anda por trechos
local function ladder(parent: Instance, box: Box)
	local points = state.Points or 0
	local level, count = GangRules.Level(points), #G.Chest
	local bar = UI.create("Frame", { Name = "Ladder", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	local line = 30 -- embaixo de cada baú, o que ele paga
	local size = math.min(box.H - line, 104)
	local head = math.min(92, size + 12)
	local mid, tube = math.floor(size * 0.6), math.floor(size * 0.46)
	local x0, x1 = head - 30, box.W - size / 2 - 6
	local step = (x1 - x0 - 30) / count
	local before = if level > 0 then G.Chest[level].Points else 0
	local after = if level < count then G.Chest[level + 1].Points else before
	local part = if after > before then (points - before) / (after - before) else 0
	local wide = x1 - x0 + size / 2
	local _, fill = Toy.Tube(bar, { Name = "Progress", Position = UDim2.fromOffset(x0, mid - tube / 2), Size = UDim2.fromOffset(wide, tube), ZIndex = 4 }, C.Buy)
	fill(if level >= count then 1 else (30 + (level + part) * step) / wide)
	for i, goal in G.Chest do
		local x, open, paid = x0 + 30 + i * step, i <= level, i <= (state.Took or 0)
		local it = chest(bar, "Chest" .. i, UDim2.fromOffset(x, size / 2), size, open, 6)
		if i == level + 1 then
			UI.pulse(it, 1.12) -- o próximo dá um pulinho quando a página abre
		end
		if not open then -- quantos pontos ele pede, na frente dele
			UI.label({ Name = "Goal" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, size * 0.76), Size = UDim2.fromOffset(size * 0.92, size * 0.42), Text = tostring(goal.Points), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 9, Parent = bar })
		end
		UI.label({
			Name = "Worth" .. i, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(x, size + 2), Size = UDim2.fromOffset(step - 4, line - 3), Text = if paid then Locale.T("CARD_TAKEN") else PanelKit.Money(state.Worth and state.Worth[i] or 0), Font = UI.TitleFont,
			TextColor3 = if paid then C.White else GOLD, StrokeThickness = 4, ZIndex = 9, Parent = bar,
		})
	end
	local ball = UI.create("Frame", { Name = "Points", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(0, mid), Size = UDim2.fromOffset(head, head), BackgroundColor3 = C.Action, Skin = false, ZIndex = 8, Parent = bar }, { UI.corner(99), UI.border(C.Ink, 4) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -14, 0, head * 0.5), Text = tostring(points), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 9, Parent = ball })
end

-- as duas linhas do pé: o que falta para o próximo baú e o que falta para mim (ou o relógio da semana)
local function lines(open: any, parent: Instance, box: Box, flat: boolean)
	local goal, left = GangRules.Next(state.Points or 0)
	local mine = G.MinPoints - (state.Mine or 0)
	local first = if goal then plural("GANG_LEFT", left) else Locale.T("GANG_ALL")
	local big, small = if flat then 34 else 42, if flat then 27 else 34
	UI.label({ Name = "Left", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, big), Text = first, Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 4, TextXAlignment = LEFT, ZIndex = 5, Parent = parent })
	local under = UI.label({ Name = "Under", Position = UDim2.fromOffset(box.X, box.Y + big + 5), Size = UDim2.fromOffset(box.W, small), Text = "", TextColor3 = C.White, StrokeThickness = 3, TextXAlignment = LEFT, ZIndex = 5, Parent = parent })
	if mine > 0 and GangRules.Level(state.Points or 0) > (state.Took or 0) or mine > 0 and goal then
		under.Text, under.TextColor3 = plural("GANG_MINE", mine), GOLD
		return
	end
	task.spawn(function()
		while under:IsDescendantOf(open.Panel) do
			under.Text = Locale.T("GANG_TURNS", { time = span((state.Left or 0) - (os.clock() - stateAt)) })
			task.wait(20)
		end
	end)
end

local function gangPage(open: any, body: Frame, w: number, h: number, flat: boolean)
	local mine = GangRules.Decode(state.Look)
	local top = if flat then S.Top else S.TopTall
	if not mine then -- a ficha ainda não chegou do servidor
		words(body, "Wait", Locale.T("LOADING"), 40, { X = 0, Y = 0, W = w, H = h }, { TextXAlignment = CENTER, ZIndex = 4 })
		return
	end
	local flagW, flagH = if flat then 236 else 280, if flat then 160 else 230
	local _, paint = GangBadge.Flag(body, { Position = UDim2.fromOffset(0, top - 12), Size = UDim2.fromOffset(flagW, flagH), ZIndex = 4 })
	paint(mine, state.Crown)
	local side = if flat then { X = 0, Y = top + flagH - 38, W = flagW, H = 44 } else { X = flagW + 18, Y = top + 34, W = w - flagW - 18, H = 64 }
	tape(body, "Name", GangBadge.Name(mine), UDim2.fromOffset(side.X + side.W / 2, side.Y + side.H / 2), side.W - 4, side.H, -1.4, 9)
	-- o lugar no placar da praça
	local placeH = if flat then 42 else 60
	local plate = UI.create("Frame", { Name = "Place", Position = UDim2.fromOffset(side.X + 6, side.Y + side.H + 8), Size = UDim2.fromOffset(side.W - 12, placeH), BackgroundColor3 = if state.Place then GOLD else C.White, Skin = false, ZIndex = 5, Parent = body }, { UI.corner(12), UI.border(C.Ink, 3) })
	words(plate, "Text", if state.Place then Locale.T("GANG_PLACE", { n = state.Place }) else Locale.T("GANG_PLACE_LEFT", { n = state.Short or 1 }), if flat then 27 else 34, { X = 8, Y = 0, W = side.W - 28, H = placeH }, { Font = UI.TitleFont, TextXAlignment = CENTER, ZIndex = 6 })

	local foot = h - (if flat then S.Foot else S.FootTall)
	local buttonH = (if flat then S.Foot else S.FootTall) - 4
	local seatsX, seatsY, cols = if flat then flagW + 16 else 0, if flat then top - 10 else top + flagH + 16, if flat then 3 else 2
	local rows, gap = math.ceil(G.Size / cols), if flat then 9 else 12
	local seatW, seatH = math.floor((w - seatsX - gap * (cols - 1)) / cols), if flat then S.Seat else S.SeatTall
	for i = 1, G.Size do
		seat(body, i, state.Members[i], { X = seatsX + (i - 1) % cols * (seatW + gap), Y = seatsY + (i - 1) // cols * (seatH + gap), W = seatW, H = seatH })
	end
	local under = seatsY + rows * (seatH + gap)
	local textH = if flat then 0 else 92
	ladder(body, { X = 0, Y = under + (if flat then 0 else 14), W = w, H = math.min(if flat then 120 else 150, foot - textH - under - (if flat then 4 else 28)) })

	local callW, leaveW = if flat then 190 else math.floor(w * 0.6), if flat then 118 else math.floor(w * 0.36)
	local call = state.Boss and #state.Members < G.Size
	lines(open, body, { X = 0, Y = if flat then foot + 5 else foot - textH, W = if flat then w - leaveW - (if call then callW + 12 else 0) - 20 else w, H = buttonH }, flat)
	button(body, "Leave", { X = w - leaveW, Y = foot + 2, W = leaveW, H = buttonH }, C.Gray, Locale.T("GANG_LEAVE"), function()
		UI.confirm(open.Panel, Locale.T("GANG_LEAVE_ASK"), Locale.T("GANG_LEAVE_SAY"), Locale.T("GANG_LEAVE"), C.Danger, function()
			ask(nil, "Leave")
		end)
	end)
	if call then
		button(body, "Primary", { X = if flat then w - leaveW - 12 - callW else 0, Y = foot + 2, W = callW, H = buttonH }, C.Buy, Locale.T("GANG_CALL"), invite)
	end
end

---------------------------------------------------------------------
-- Chamar quem?
---------------------------------------------------------------------
local function callPage(body: Frame, w: number, h: number, flat: boolean)
	local top = if flat then S.Top else S.TopTall
	chalk(body, "Title", Locale.T("GANG_CALL_WHO"), 42, { X = 4, Y = top - 6, W = w - 180, H = 60 }, { Font = UI.TitleFont, TextXAlignment = LEFT })
	button(body, "Return", { X = w - 158, Y = top - 8, W = 158, H = 66 }, C.Gray, Locale.T("GANG_BACK"), function()
		calling = false
		redraw()
	end)
	local people = {}
	for _, one in Players:GetPlayers() do
		if one ~= player and one:GetAttribute("Gang") == nil then
			table.insert(people, one)
		end
	end
	local y = top + 72
	if #people == 0 then
		UI.label({ Name = "None", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(w / 2, y + 30), Size = UDim2.fromOffset(w * 0.86, 96), Text = Locale.T("GANG_CALL_NONE"), TextWrapped = true, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 5, Parent = body })
		button(body, "Friend", { X = (w - 360) / 2, Y = y + 150, W = 360, H = 82 }, C.Buy, Locale.T("GANG_FRIEND_CALL"), function()
			pcall(function()
				SocialService:PromptGameInvite(player) -- a janela de convite do próprio Roblox
			end)
		end)
		return
	end
	local cols = if flat then 2 else 1
	local list = PanelKit.Scroller({ Name = "People", Position = UDim2.fromOffset(-6, y), Size = UDim2.fromOffset(w + 12, h - y), ZIndex = 3, Parent = body }, {})
	local cellW, cellH = math.floor((w - 14 * (cols - 1)) / cols), 98
	for i, one in people do
		local card = paper(list, "Person" .. i, { X = 6 + (i - 1) % cols * (cellW + 14), Y = 4 + (i - 1) // cols * (cellH + 10), W = cellW, H = cellH })
		face(card, one.UserId, { X = 10, Y = 10, W = cellH - 20, H = cellH - 20 }, 5)
		personName(card, one.DisplayName, 28, { X = cellH, Y = 0, W = cellW - cellH - 172, H = cellH }, LEFT)
		local function waiting(): boolean
			return called[one.UserId] ~= nil and os.clock() - called[one.UserId] < G.InviteEvery
		end
		local btn: TextButton
		btn = button(card, "Call", { X = cellW - 168, Y = 11, W = 158, H = cellH - 22 }, C.Buy, Locale.T(if waiting() then "GANG_CALLED" else "GANG_CALL"), function()
			if waiting() then
				return
			end
			ask(function(ok)
				if ok then
					called[one.UserId] = os.clock()
					redraw()
				end
			end, "Invite", one.UserId)
		end)
		if waiting() then
			btn:SetAttribute("State", "gray")
			btn.BackgroundColor3 = C.Gray
		end
	end
end

function GangPanel.Mount(open: any)
	local body = UI.create("Frame", { Name = "Gang", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	calling = false
	local function draw()
		body:ClearAllChildren()
		hooks.Paint = nil
		local w, h = open.Room()
		local flat = w > h
		if not state then
			words(body, "Wait", Locale.T("LOADING"), 40, { X = 0, Y = 0, W = w, H = h }, { TextXAlignment = CENTER, ZIndex = 4 })
		elseif not state.Id then
			makePage(body, w, h, flat)
		elseif calling and state.Boss then
			callPage(body, w, h, flat)
		else
			gangPage(open, body, w, h, flat)
		end
	end
	page = { Open = open, Draw = draw, Body = body }
	body.Destroying:Once(function()
		if page and page.Body == body then
			page = nil
		end
	end)
	draw()
	MissionBoard.Follow(open, body, draw)
	ask(nil, "State") -- o que mudou enquanto o mural estava fechado
end

---------------------------------------------------------------------
-- O cartãozinho: FULANO TE CHAMOU
---------------------------------------------------------------------
function GangPanel.Card(notice: any)
	local host = hooks.Host
	local mine = GangRules.Decode(notice.Look)
	if not host or not mine then
		return
	end
	local old = host:FindFirstChild("GangCall")
	if old then
		old:Destroy()
	end
	local K = S.Card
	local card = UI.create("Frame", { Name = "GangCall", LayoutOrder = hooks.Order(), Size = UDim2.fromOffset(K.W, K.H), Skin = false, Active = true, Parent = host })
	Toy.Plate(card, GangBadge.Color(mine), 0.62)
	GangBadge.Draw(card, mine, { Position = UDim2.fromOffset(16, 12), Size = UDim2.fromOffset(74, 74), Rotation = -6, ZIndex = 3 })
	UI.label({ Name = "Who", Position = UDim2.fromOffset(104, 14), Size = UDim2.new(1, -122, 0, 34), Text = UI.upper(Locale.T("GANG_INVITE", { name = notice.Name })), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, TextXAlignment = LEFT, ZIndex = 3, Parent = card })
	UI.label({ Name = "Gang", Position = UDim2.fromOffset(104, 52), Size = UDim2.new(1, -122, 0, 30), Text = GangBadge.Name(mine), Font = UI.TitleFont, TextColor3 = GangBadge.Color(mine), StrokeThickness = 3, TextXAlignment = LEFT, ZIndex = 3, Parent = card })
	local half = (K.W - 32 - 12) / 2
	local answered = false
	local function answer(yes: boolean)
		if answered then
			return
		end
		answered = true
		local sent = ask(function(ok, why)
			answered = false
			if ok or why ~= "GANG_BUSY" then -- velho, cheio ou de um bando que acabou: não adianta tocar de novo
				card:Destroy()
			end
		end, "Answer", yes, notice.Id)
		if not yes then
			card:Destroy()
		elseif not sent then
			answered = false
		end
	end
	button(card, "No", { X = 16, Y = K.H - 16 - K.Button, W = half, H = K.Button }, C.Gray, Locale.T("GANG_NO"), function()
		answer(false)
	end)
	button(card, "Yes", { X = 28 + half, Y = K.H - 16 - K.Button, W = half, H = K.Button }, C.Buy, Locale.T("GANG_YES"), function()
		answer(true)
	end)
	UISound.Play("UiOpen")
	UI.popIn(card)
	task.delay(math.min(K.Life, tonumber(notice.Life) or K.Life), function()
		if card.Parent then
			card:Destroy()
		end
	end)
end

-- os eventos do servidor (só quem é do bando, ou foi chamado, recebe)
function GangPanel.On(kind: any, data: any)
	if kind == "GangState" then
		take(data)
	elseif type(data) ~= "table" then
		return
	elseif kind == "GangInvite" then
		-- espera a tela ficar livre: nada de cartão no meio de um roubo ou de uma fuga. Sem tempo de responder, ele nem aparece
		local ends = os.clock() + (tonumber(data.Life) or 30)
		task.spawn(function()
			while not ScreenTurn.Free(hooks.Host) do
				task.wait(0.5)
				if ends - os.clock() < 8 then
					return
				end
			end
			data.Life = ends - os.clock()
			GangPanel.Card(data)
		end)
	elseif kind == "GangNear" then
		PanelKit.Toast(if data.Left == 1 then "GANG_LEFT_ONE" else "GANG_LEFT", "info", { n = data.Left })
	elseif kind == "GangOut" then
		PanelKit.Toast(tostring(data.Why), "info")
	elseif kind == "GangBoss" then
		PanelKit.Toast("GANG_NEW_BOSS", "good")
	elseif kind == "GangReady" then
		PanelKit.Toast("GANG_READY", "good")
	end
end

function GangPanel.State(): any
	return state
end

function GangPanel.Start(deps: { Host: GuiObject, Order: () -> number })
	hooks.Host, hooks.Order = deps.Host, deps.Order
	for slot, list in { G.First, G.Second, G.Emblems, G.Colors } :: { { any } } do
		draft[slot] = math.random(#list) -- cada pessoa começa de um bando diferente
	end
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remote = remotes:WaitForChild("Gangs") :: RemoteFunction
	remotes:WaitForChild("Event").OnClientEvent:Connect(GangPanel.On)
	MissionBoard.Add("Gang", "GANG_TITLE", "GANG_TAB", "Quadrilha")
	PhonePanel.Pages.Gang = GangPanel.Mount
	SettingsPanel.Invites = {
		IsOn = function()
			return not (state and state.NoInvite)
		end,
		Toggle = function()
			if state then
				state.NoInvite = not state.NoInvite -- a chave já anda; a resposta do servidor confirma
				ask(nil, "NoInvite", state.NoInvite)
			end
		end,
	}
	ask(nil, "State")
	task.spawn(function() -- a linha do PRÓXIMO PRÊMIO, no jogo que tem: o próximo baú entra na fila com os outros prêmios
		local line = script.Parent:WaitForChild("NextPrize", 10)
		if not line then
			return
		end
		(require(line) :: any).Source("BauQuadrilha", function(x)
			local prize = GangRules.Prize(state, MissionRules.Zone(x.Snapshot.Weapons), x.Pace.Trip)
			if prize and (AssetIds[prize.Icon] or "") == "" then
				prize.Icon = "presente" -- a figura do baú ainda não foi enviada
			end
			return prize
		end)
	end)
end

return GangPanel
