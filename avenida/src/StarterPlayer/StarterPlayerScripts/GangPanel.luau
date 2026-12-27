--[[
	GangPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A QUADRILHA na tela: a última aba do mural dos GOLPES (montar o bando, ou o bando em volta da mesa redonda e o baú da semana), o cartãozinho de convite
	e os avisos dela. Só mostra e pede (Remotes.Gangs): quem decide tudo é o Game/Gangs. As cenas são do GangFX.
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

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local GangRules = require(Shared:WaitForChild("GangRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local GangBadge = require(script.Parent:WaitForChild("GangBadge"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local FriendPanel = require(script.Parent:WaitForChild("FriendPanel"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local SettingsPanel = require(script.Parent:WaitForChild("SettingsPanel"))
local Skin = require(script.Parent:WaitForChild("Skin"))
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
local MIDDLE = Vector2.new(0.5, 0.5)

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
local function look(): any
	return { A = G.First[draft[1]], B = G.Second[draft[2]], Emblem = G.Emblems[draft[3]], Color = draft[4] }
end

local function button(parent: Instance, name: string, box: Box, color: Color3, text: string, act: () -> ()): TextButton
	local btn, label = UI.button({ Name = name, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundColor3 = color, ZIndex = 5, Parent = parent }, text, act)
	label.AnchorPoint, label.Position, label.Size = MIDDLE, UDim2.new(0.5, 0, 0.5, -1), UDim2.new(1, -22, 0, math.floor(math.min(box.H * 0.6, 46)))
	return btn
end

-- o nome de uma pessoa, claro: do tamanho certo para ler; comprido demais, acaba em reticências
local function personName(parent: Instance, text: string, size: number, box: Box, align: Enum.TextXAlignment)
	UI.label({
		Name = "Who", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), Text = text, TextScaled = false, TextSize = size, TextTruncate = Enum.TextTruncate.AtEnd, Font = UI.NumberFont, TextColor3 = C.White, StrokeThickness = 3,
		TextXAlignment = align, ZIndex = 6, Parent = parent,
	})
end

local function disc(parent: Instance, name: string, x: number, y: number, size: number, color: Color3, z: number, line: number?): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = color, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, if line then { UI.corner(999), UI.border(C.Ink, line) } else { UI.corner(999) })
end

-- um cartão grande com os raios saindo do meio
local function den(parent: Instance, name: string, box: Box, tone: string | Color3): any
	local card = Toy.Card(parent, { Name = name, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), Radius = 18, ZIndex = 4 }, tone)
	UI.corner(18).Parent = Toy.Image(card, "Rays", "kit_raios", { Size = UDim2.new(1, 0, 1, -6), ImageTransparency = 0.85, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	return card
end

---------------------------------------------------------------------
-- Montar o bando: a bandeira fincada no morro, as duas palavras do nome, os 12 emblemas e as 8 cores, tudo à vista
---------------------------------------------------------------------

-- quem está escolhido na fila ganha a beirada dourada e o certo
local function pick(cell: any, on: boolean)
	local ring = cell:FindFirstChildOfClass("UIStroke") :: UIStroke
	ring.Color, ring.Thickness = if on then C.Action else C.Ink, if on then 5 else 4
	cell.ZIndex = if on then 6 else 5 -- a beirada dele passa por cima dos vizinhos
	local check = cell:FindFirstChild("Check")
	if on and not check then
		Bits.Check(cell, UDim2.new(1, -8, 0, 8), 30, 6)
	elseif check and not on then
		check:Destroy()
	end
end

-- os quadradinhos de uma escolha; `fill(cell, i)` desenha cada um. Devolve quem marca o escolhido
local function grid(parent: Instance, name: string, box: Box, cols: number, gap: number, tones: { string | Color3 }, slot: number, fill: (cell: any, i: number, w: number, h: number) -> ()): () -> ()
	local rows = math.ceil(#tones / cols)
	local w, h = (box.W - gap * (cols - 1)) / cols, (box.H - gap * (rows - 1)) / rows
	local cells = {}
	local function mark()
		for i, cell in cells do
			pick(cell, i == draft[slot])
		end
	end
	for i, tone in tones do
		local cell = Toy.Card(parent, { Name = name .. i, Position = UDim2.fromOffset(box.X + (i - 1) % cols * (w + gap), box.Y + (i - 1) // cols * (h + gap)), Size = UDim2.fromOffset(w, h), Radius = 14, ZIndex = 5 }, tone, function()
			draft[slot] = i
			mark()
			if hooks.Paint then
				hooks.Paint()
			end
		end)
		cells[i] = cell
		fill(cell, i, w, h)
	end
	mark()
	return mark
end

-- uma palavra do nome, com uma seta de cada lado
local function wheel(parent: Instance, name: string, box: Box, list: { string }, slot: number, say: (id: string) -> string): () -> ()
	local side = math.floor(box.H * 1.16)
	local plate = Toy.Card(parent, { Name = name, Position = UDim2.fromOffset(box.X + side + 8, box.Y), Size = UDim2.fromOffset(box.W - 2 * side - 16, box.H), Radius = 14, ZIndex = 4 }, "Noite")
	local text = UI.label({ Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.new(1, -24, 0, math.min(46, box.H * 0.6)), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 5, Parent = plate })
	local function show()
		text.Text = say(list[draft[slot]])
	end
	for i, step in { -1, 1 } do
		local arrow = UI.button({ Name = name .. (if step < 0 then "Back" else "Next"), Position = UDim2.fromOffset(if i == 1 then box.X else box.X + box.W - side, box.Y), Size = UDim2.fromOffset(side, box.H), BackgroundColor3 = C.Action, ZIndex = 5, Parent = parent }, "", function()
			draft[slot] = (draft[slot] - 1 + step) % #list + 1
			show()
			UI.pulse(plate, 1.06)
			if hooks.Paint then
				hooks.Paint()
			end
		end)
		PanelKit.Sticker(arrow, "Arrow", "toy_seta", UDim2.fromScale(0.5, 0.46), box.H * 0.62, 6, if step < 0 then -90 else 90)
	end
	show()
	return show
end

local function makePage(body: Frame, w: number, h: number, flat: boolean)
	local need = if state then state.Need or 0 else 0
	local gap = S.Gap
	local foot = h - S.Foot
	local left = if flat then S.Left else w
	local tall = if flat then foot - gap - 4 else S.LeftTall
	-- a cena: o céu, o morro e a bandeira fincada nele
	local sky = UI.create("Frame", { Name = "Sky", Size = UDim2.fromOffset(left, tall), BackgroundColor3 = C.White, ClipsDescendants = true, Skin = false, ZIndex = 4, Parent = body }, {
		UI.corner(18), UI.border(C.Ink, 4), UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex("#4FBDFF"), Color3.fromHex("#D6F5FF")), Rotation = 90 }),
	})
	UI.corner(18).Parent = Toy.Image(sky, "Rays", "kit_raios", { Size = UDim2.fromScale(1, 1), ImageTransparency = 0.72, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	local flagW = if flat then left - 34 else math.floor(w * 0.46)
	local flagH = math.floor(flagW * 0.8)
	local ground = if flat then flagH - 4 else tall - 62 -- onde o morro começa
	UI.create("Frame", { Name = "Hill", Position = UDim2.fromOffset(0, ground), Size = UDim2.fromOffset(left, tall - ground), BackgroundColor3 = Color3.fromHex("#46B85A"), BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = sky }, {
		UI.corner(18), UI.create("UIGradient", { Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromHex("#B9C9BE")), Rotation = 90 }),
	})
	local bushes = math.ceil(left / 56)
	for i = 0, bushes do -- o mato na beirada
		disc(sky, "Bush", 26 + (left - 52) * i / bushes, ground + 10 + (i % 2) * 6, 52 + (i * 17) % 22, Color3.fromHex(if i % 2 == 0 then "#46B85A" else "#53C768"), 1)
	end
	local _, paint = GangBadge.Flag(sky, { Position = UDim2.fromOffset(if flat then 14 else 20, 14), Size = UDim2.fromOffset(flagW, flagH), ZIndex = 4 })
	local signX, signY, signW, signH = if flat then 12 else flagW + 40, if flat then ground + 10 else 26, if flat then left - 24 else w - flagW - 58, if flat then 86 else 100
	local sign = Toy.Card(sky, { Name = "Sign", Position = UDim2.fromOffset(signX, signY), Size = UDim2.fromOffset(signW, signH), Rotation = -1.6, Radius = 14, ZIndex = 9 }, GangBadge.Color(look()))
	local written = Toy.Title(sign, "", { Name = "Name", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -3), Size = UDim2.new(1, -20, 1, -18), TextWrapped = true, ZIndex = 5 })
	Bits.Text(sky, "Pitch", Locale.T("GANG_PITCH"), 26, { signX, signY + signH + 6, signW, if flat then tall - signY - signH - 14 else ground - signY - signH - 12 }, { Lines = if flat then 4 else 5, Font = UI.NumberFont, TextWrapped = true, TextXAlignment = CENTER, ZIndex = 6 })

	local x, wide = if flat then left + gap + 6 else 0, if flat then w - left - gap - 6 else w
	local y = if flat then 0 else tall + gap + 4
	local row = if flat then S.Row else S.RowTall
	local shows = {}
	table.insert(shows, wheel(body, "First", { X = x, Y = y, W = wide, H = row }, G.First, 1, function(id)
		return Locale.T("GANG_A_" .. id)
	end))
	y += row + gap
	table.insert(shows, wheel(body, "Second", { X = x, Y = y, W = wide, H = row }, G.Second, 2, function(id)
		return Locale.T("GANG_B_" .. id)
	end))
	y += row + gap + 4
	local dots = if flat then S.Dots else S.DotsTall
	local dark = table.create(#G.Emblems, "Noite") :: { any }
	local room = foot - gap - 4 - dots - gap - 4 - y
	local badges: { Frame } = {}
	local spots: { { any } } = {}
	table.insert(shows, grid(body, "Emblem", { X = x, Y = y, W = wide, H = room }, if flat then 6 else 4, gap, dark, 3, function(cell, i, _, high)
		spots[i] = { cell, high - 14 }
	end))
	y += room + gap + 4
	local tints = {}
	for i, hex in G.Colors do
		tints[i] = Color3.fromHex(hex)
	end
	table.insert(shows, grid(body, "Color", { X = x, Y = y, W = wide, H = dots }, #G.Colors, gap, tints, 4, function() end))
	local tinted = 0
	hooks.Paint = function()
		local l = look()
		paint(l)
		Skin.Tone(sign, GangBadge.Color(l))
		written.Text = GangBadge.Name(l)
		if tinted ~= l.Color then -- os 12 emblemas já aparecem na cor escolhida
			tinted = l.Color
			for i, spot in spots do
				if badges[i] then
					badges[i]:Destroy()
				end
				badges[i] = GangBadge.Draw(spot[1], { Emblem = G.Emblems[i], Color = l.Color }, { AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -3), Size = UDim2.fromOffset(spot[2], spot[2]), ZIndex = 3 })
			end
		end
	end
	local mixW = if flat then left else math.floor(w * 0.34)
	button(body, "Mix", { X = 0, Y = foot, W = mixW, H = S.Foot }, PURPLE, Locale.T("GANG_MIX"), function()
		for slot, list in { G.First, G.Second, G.Emblems, G.Colors } :: { { any } } do
			draft[slot] = math.random(#list)
		end
		for _, show in shows do
			show()
		end
		hooks.Paint()
	end)
	local go = { X = if flat then x else mixW + 14, Y = foot, W = if flat then wide else w - mixW - 14, H = S.Foot }
	if need > 0 then
		local plate, fill = Toy.Tube(body, { Name = "Need", Position = UDim2.fromOffset(go.X, go.Y + 8), Size = UDim2.fromOffset(go.W, go.H - 16), ZIndex = 5 }, C.Blue, plural("GANG_NEED", need))
		fill((G.MinDelivered - need) / G.MinDelivered)
		local text = plate:FindFirstChild("Text") :: TextLabel
		text.Size, text.TextWrapped, text.Font = UDim2.new(1, -28, 0, if flat then 34 else 58), true, UI.NumberFont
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
	hooks.Paint()
end

---------------------------------------------------------------------
-- O bando: a mesa redonda vista de cima, com o emblema no meio e os 6 lugares em roda; do lado, o baú da semana
---------------------------------------------------------------------
local AROUND = { { 0, -1 }, { 1, -0.53 }, { 1, 0.53 }, { 0, 1 }, { -1, 0.53 }, { -1, -0.53 } } -- os lugares em roda, a partir da cabeceira

local function invite()
	calling = true
	redraw()
end

-- um lugar, com o meio em (x, y): a foto redonda, os pontos na semana e o nome. Dourada, a da pessoa
local function seat(parent: Instance, i: number, member: any, x: number, y: number, first: boolean): GuiObject
	local w, h, face = S.Seat[1], S.Seat[2], S.Face
	local place = { Name = "Seat" .. i, AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), ZIndex = 5, Parent = parent } :: { [string]: any }
	local mine = member and member.Id == player.UserId
	local card: GuiObject
	if state.Boss and not member then -- lugar vago: para o chefe, tocar nele também chama gente
		card = UI.bare(place, "", invite)
	elseif state.Boss and not mine then
		card = UI.bare(place, "", function()
			UI.confirm((page :: any).Open.Panel, Locale.T("GANG_KICK_ASK", { name = member.Name }), Locale.T("GANG_KICK_SAY"), Locale.T("GANG_KICK"), C.Danger, function()
				ask(nil, "Kick", member.Id)
			end)
		end)
	else
		place.BackgroundTransparency = 1
		card = UI.create("Frame", place)
	end
	local cx, cy = w / 2, face / 2 + 8
	local tape = UI.create("Frame", { Name = "Plate", Position = UDim2.fromOffset(0, h - 34), Size = UDim2.fromOffset(w, 32), BackgroundColor3 = C.Ink, BackgroundTransparency = if member then 0.12 else 0.5, BorderSizePixel = 0, Skin = false, ZIndex = 5, Parent = card }, { UI.corner(12) })
	if not member then
		local hole = disc(card, "Hole", cx, cy, face, C.Ink, 4)
		hole.BackgroundTransparency = 0.45
		UI.create("UIStroke", { Color = C.White, Thickness = 3, Transparency = 0.45, Parent = hole })
		local mask = PanelKit.Sticker(card, "Mask", "cara_3", UDim2.fromOffset(cx, cy + 2), face * 0.8, 5)
		mask.ImageColor3, mask.ImageTransparency = Color3.new(), 0.45
		if state.Boss then
			local plus = Toy.Card(card, { Name = "Plus", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(cx + face * 0.36, cy + face * 0.3), Size = UDim2.fromOffset(42, 42), Radius = 21, Edge = 3, ZIndex = 7 }, "Dinheiro")
			for _, bar in { { 20, 7 }, { 7, 20 } } do
				UI.create("Frame", { Name = "Bar", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.fromOffset(bar[1], bar[2]), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 3, Parent = plus }, { UI.corner(3) })
			end
		end
		Bits.Text(tape, "Text", Locale.T("GANG_SEAT"), 24, { 4, 0, w - 8, 32 }, { TextXAlignment = CENTER, TextTransparency = if state.Boss then 0 else 0.35 })
		return card
	end
	disc(card, "Rim", cx, cy, face + 18, if mine then C.Action else C.White, 4, 4)
	PanelKit.Face(card, member.Id, UDim2.fromOffset(cx - face / 2, cy - face / 2), face, 5, face / 2)
	Bits.Tag(card, "Points", tostring(member.Points), if member.Points > 0 then "Dinheiro" else "Comum", UDim2.fromOffset(cx + face * 0.5, cy + face * 0.34), 38, 7)
	personName(tape, member.Name, Bits.Small, { X = 4, Y = 1, W = w - 8, H = 30 }, CENTER)
	if member.Boss then
		Bits.Tag(card, "Boss", Locale.T("GANG_BOSS"), "Lendario", UDim2.fromOffset(cx - face * 0.66, cy - face * 0.36), 34, 8, -8)
	end
	if first then -- quem mais fez pontos na semana
		PanelKit.Sticker(card, "First", "medalha_1", UDim2.fromOffset(cx + face * 0.5, cy - face * 0.3), 50, 8, 8)
	end
	if member.Here and not mine then -- está neste servidor agora
		disc(card, "Here", cx - face * 0.4, cy + face * 0.34, 24, Color3.fromHex("#4BE06A"), 8, 3)
	end
	return card
end

-- a mesa: a madeira, o pano da cor do bando, o emblema grande e os pontos da semana
local function roundTable(parent: Instance, x: number, y: number, size: number, mine: any)
	local color = GangBadge.Color(mine)
	disc(parent, "Shade", x, y + 12, size + 8, C.Ink, 1).BackgroundTransparency = 0.72
	local rim = disc(parent, "Rim", x, y, size, WOOD, 2, 4)
	UI.create("UIGradient", { Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromHex("#B98F72")), Rotation = 90, Parent = rim })
	local cloth = disc(parent, "Cloth", x, y, size - 46, Skin.Deep(Skin.Deep(color)), 2, 3)
	disc(cloth, "Line", (size - 46) / 2, (size - 46) / 2, size - 74, color, 1).BackgroundTransparency = 0.72
	GangBadge.Draw(parent, mine, { Name = "Big", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x, y - 12), Size = UDim2.fromOffset(S.Emblem, S.Emblem), ZIndex = 3 }, state.Crown)
	Bits.Tag(parent, "Total", plural("GANG_POINTS", state.Points or 0), "Lendario", UDim2.fromOffset(x, y + S.Emblem * 0.44), 42, 4)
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
	local line = 26 -- embaixo de cada baú, o que ele paga
	local step = box.W / count
	local size = math.min(box.H - line - 4, step - 6, 104)
	local mid, tube = math.floor(size * 0.6), 32
	local before = if level > 0 then G.Chest[level].Points else 0
	local after = if level < count then G.Chest[level + 1].Points else before
	local part = if after > before then (points - before) / (after - before) else 0
	local have = if level >= count then box.W elseif level == 0 then part * step / 2 else (level - 0.5 + part) * step
	local _, fill = Toy.Tube(bar, { Name = "Progress", Position = UDim2.fromOffset(0, mid - tube / 2), Size = UDim2.fromOffset(box.W, tube), ZIndex = 4 }, C.Buy)
	fill(have / box.W)
	for i, goal in G.Chest do
		local x, open, paid = (i - 0.5) * step, i <= level, i <= (state.Took or 0)
		local it = chest(bar, "Chest" .. i, UDim2.fromOffset(x, size / 2), size, open, 6)
		if i == level + 1 then
			UI.pulse(it, 1.12) -- o próximo dá um pulinho quando a página abre
		end
		if not open then -- quantos pontos ele pede, na frente dele
			UI.label({ Name = "Goal" .. i, AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x, size * 0.74), Size = UDim2.fromOffset(size * 0.96, math.max(26, size * 0.4)), Text = tostring(goal.Points), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 9, Parent = bar })
		end
		UI.label({
			Name = "Worth" .. i, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(x, size + 3), Size = UDim2.fromOffset(step - 2, line - 1), Text = if paid then Locale.T("CARD_TAKEN") else PanelKit.Money(state.Worth and state.Worth[i] or 0), Font = UI.TitleFont,
			TextColor3 = if paid then C.White else GOLD, StrokeThickness = 3.5, ZIndex = 9, Parent = bar,
		})
	end
end

-- o cartão da semana: o próximo baú, quanto falta, o que ele paga, a fila dos 5 e o relógio (ou o que falta para mim)
local function loot(open: any, parent: Instance, box: Box)
	local card = den(parent, "Loot", box, "Epico")
	local points = state.Points or 0
	local level, goal, left = GangRules.Level(points), GangRules.Next(points)
	local rail = 132 -- a altura da fila dos baús
	local top = box.H - 8 - 38 - rail -- o que sobra em cima dela
	local size = math.min(top - 6, box.W * 0.42, 210)
	local cx, cy = 12 + size / 2, top / 2 + 2
	chest(card, "Next", UDim2.fromOffset(cx, cy), size, goal == nil, 3)
	local x = size + 24
	local wide = box.W - x - 14
	local prize = if goal then state.Worth and state.Worth[level + 1] or 0 else 0
	local lines = if wide > 330 then 2 else 3
	local say = 34 * lines
	Bits.Text(card, "Left", if goal then plural("GANG_LEFT", left) else Locale.T("GANG_ALL"), 34, { x, (top - say) / 2 + 4, wide, say }, { Lines = lines, TextWrapped = true, StrokeThickness = 4, ZIndex = 5 })
	if prize > 0 then -- o que ele paga, escrito no pé do baú
		Bits.Text(card, "Prize", PanelKit.Money(prize), 36, { cx - size / 2 - 6, cy + size / 2 - 32, size + 12, 36 }, { TextXAlignment = CENTER, TextColor3 = C.Gain, StrokeThickness = 4.5, ZIndex = 6 })
	end
	ladder(card, { X = 12, Y = top + 2, W = box.W - 24, H = rail })
	local under = Bits.Text(card, "Under", "", 25, { 14, box.H - 8 - 36, box.W - 28, 32 }, { Font = UI.NumberFont, TextXAlignment = CENTER, StrokeThickness = 3.5, ZIndex = 5 })
	local mine = G.MinPoints - (state.Mine or 0)
	if mine > 0 and (goal or level > (state.Took or 0)) then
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

local function gangPage(open: any, body: Frame, w: number, h: number, flat: boolean, fresh: boolean)
	local mine = GangRules.Decode(state.Look)
	if not mine then -- a ficha ainda não chegou do servidor
		Bits.Text(body, "Wait", Locale.T("LOADING"), 40, { 0, 0, w, h }, { TextXAlignment = CENTER, ZIndex = 4 })
		return
	end
	local tw, th = if flat then S.Den else w, if flat then h else S.DenTall
	-- o nome vem antes dos lugares: é ele que quem procura "Name" acha primeiro
	local x, wide = if flat then tw + 16 else 0, if flat then w - tw - 16 else w
	local y = if flat then 0 else th + 14
	Toy.Title(body, GangBadge.Name(mine), { Name = "Name", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(wide, S.Name), TextXAlignment = CENTER, ZIndex = 5 })
	y += S.Name + 6
	-- o lugar no placar da praça
	local rank = if state.Place then Locale.T("GANG_PLACE", { n = state.Place }) else Locale.T("GANG_PLACE_LEFT", { n = state.Short or 1 })
	Bits.Tag(body, "Place", rank, if state.Place then "Lendario" else "Noite", UDim2.fromOffset(x + wide / 2, y + S.Place / 2), S.Place, 5)
	y += S.Place + 12

	local room = den(body, "Den", { X = 0, Y = 0, W = tw, H = th }, GangBadge.Color(mine))
	local cx, cy = tw / 2, th / 2 - 3
	roundTable(room, cx, cy, S.Table, mine)
	local best, who = 0, 0
	for i, member in state.Members do
		if member.Points > best then
			best, who = member.Points, i
		end
	end
	local ring = if flat then S.Ring else S.RingTall
	local reach = math.min(ring[2], th / 2 - S.Seat[2] / 2 - 13) -- na janela mais baixa, a roda aperta para o lugar de baixo caber
	local seats = {}
	for i = 1, G.Size do
		seats[i] = seat(room, i, state.Members[i], cx + AROUND[i][1] * ring[1], cy + AROUND[i][2] * reach, i == who and #state.Members > 1)
	end
	if fresh then
		UI.queue(seats, 0.05)
	end
	button(room, "Leave", { X = 14, Y = th - 78, W = 128, H = 60 }, C.Gray, Locale.T("GANG_LEAVE"), function()
		UI.confirm(open.Panel, Locale.T("GANG_LEAVE_ASK"), Locale.T("GANG_LEAVE_SAY"), Locale.T("GANG_LEAVE"), C.Danger, function()
			ask(nil, "Leave")
		end)
	end)
	local call = state.Boss and #state.Members < G.Size
	loot(open, body, { X = x, Y = y, W = wide, H = h - y - (if call then S.Foot + 14 else 0) })
	if call then
		local btn = button(body, "Primary", { X = x, Y = h - S.Foot, W = wide, H = S.Foot }, C.Buy, Locale.T("GANG_CALL"), invite)
		PanelKit.Sticker(btn, "Icon", "amigo_mais", UDim2.new(0.5, -Bits.Wide(Locale.T("GANG_CALL"), 46) / 2 - 58, 0.5, -4), S.Foot - 6, 6, -6)
	end
end

---------------------------------------------------------------------
-- Chamar quem?
---------------------------------------------------------------------
local function callPage(body: Frame, w: number, h: number, flat: boolean)
	Toy.Title(body, Locale.T("GANG_CALL_WHO"), { Name = "Title", Position = UDim2.fromOffset(4, 10), Size = UDim2.fromOffset(w - 200, 48), TextXAlignment = LEFT, ZIndex = 5 })
	button(body, "Return", { X = w - 180, Y = 0, W = 180, H = 68 }, C.Gray, Locale.T("GANG_BACK"), function()
		calling = false
		redraw()
	end)
	local people = {}
	for _, one in Players:GetPlayers() do
		if one ~= player and one:GetAttribute("Gang") == nil then
			table.insert(people, one)
		end
	end
	local y = 82
	if #people == 0 then
		local card = den(body, "Alone", { X = 0, Y = y, W = w, H = if flat then h - y else 560 }, "Raro")
		local tall = card.Size.Y.Offset
		local art = if flat then math.min(tall - 40, 340) else 240
		PanelKit.Sticker(card, "Art", Bits.Icon("quadrilha", "Quadrilha"), UDim2.fromOffset(if flat then 40 + art / 2 else w / 2, if flat then tall / 2 - 4 else 30 + art / 2), art, 3, -4)
		local tx, tw = if flat then art + 80 else 30, if flat then w - art - 120 else w - 60
		local ty = if flat then tall / 2 - 134 else art + 50
		Bits.Text(card, "None", Locale.T("GANG_CALL_NONE"), 34, { tx, ty, tw, 140 }, { Lines = 4, Font = UI.NumberFont, TextWrapped = true, TextXAlignment = CENTER, StrokeThickness = 4, ZIndex = 5 })
		button(card, "Friend", { X = tx + (tw - 420) / 2, Y = ty + 158, W = 420, H = 90 }, C.Buy, Locale.T("GANG_FRIEND_CALL"), function()
			FriendPanel.Invite() -- a janela de convite do próprio Roblox
		end)
		return
	end
	local cols = if flat then 2 else 1
	local list = PanelKit.Scroller({ Name = "People", Position = UDim2.fromOffset(-6, y), Size = UDim2.fromOffset(w + 12, h - y), ZIndex = 3, Parent = body }, {})
	local cellW, cellH = math.floor((w - 14 * (cols - 1)) / cols), 108
	for i, one in people do
		local card = Toy.Card(list, { Name = "Person" .. i, Position = UDim2.fromOffset(6 + (i - 1) % cols * (cellW + 14), 6 + (i - 1) // cols * (cellH + 12)), Size = UDim2.fromOffset(cellW, cellH), Radius = 16, ZIndex = 4 }, "Raro")
		local face = cellH - 32
		disc(card, "Rim", 18 + face / 2, 13 + face / 2, face + 16, C.White, 4, 4)
		PanelKit.Face(card, one.UserId, UDim2.fromOffset(18, 13), face, 5, face / 2)
		personName(card, one.DisplayName, 30, { X = face + 40, Y = 0, W = cellW - face - 40 - 192, H = cellH - 8 }, LEFT)
		local function waiting(): boolean
			return called[one.UserId] ~= nil and os.clock() - called[one.UserId] < G.InviteEvery
		end
		local btn: TextButton
		btn = button(card, "Call", { X = cellW - 186, Y = 14, W = 172, H = cellH - 34 }, C.Buy, Locale.T(if waiting() then "GANG_CALLED" else "GANG_CALL"), function()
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
	local fresh = true -- os lugares só entram em fila na primeira vez
	local function draw()
		body:ClearAllChildren()
		hooks.Paint = nil
		local w, h = open.Room()
		local flat = w > h
		if not state then
			Bits.Text(body, "Wait", Locale.T("LOADING"), 40, { 0, 0, w, h }, { TextXAlignment = CENTER, ZIndex = 4 })
		elseif not state.Id then
			makePage(body, w, h, flat)
		elseif calling and state.Boss then
			callPage(body, w, h, flat)
		else
			gangPage(open, body, w, h, flat, fresh)
			fresh = false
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
	local card = Toy.Card(host, { Name = "GangCall", LayoutOrder = hooks.Order(), Size = UDim2.fromOffset(K.W, K.H), Radius = 18, Active = true }, GangBadge.Color(mine))
	UI.corner(18).Parent = Toy.Image(card, "Rays", "kit_raios", { Size = UDim2.new(1, 0, 1, -6), ImageTransparency = 0.82, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	disc(card, "Patch", 56, 47, 72, C.Paper, 2, 4)
	GangBadge.Draw(card, mine, { AnchorPoint = MIDDLE, Position = UDim2.fromOffset(56, 47), Size = UDim2.fromOffset(68, 68), Rotation = -6, ZIndex = 3 })
	Toy.Title(card, UI.upper(Locale.T("GANG_INVITE", { name = notice.Name })), { Name = "Who", Position = UDim2.fromOffset(106, 14), Size = UDim2.new(1, -122, 0, 36), TextXAlignment = LEFT, ZIndex = 3 })
	Bits.Text(card, "Gang", GangBadge.Name(mine), 30, { 106, 54, K.W - 122, 30 }, { StrokeThickness = 3.5 })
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
	button(card, "No", { X = 16, Y = K.H - 18 - K.Button, W = half, H = K.Button }, C.Gray, Locale.T("GANG_NO"), function()
		answer(false)
	end)
	button(card, "Yes", { X = 28 + half, Y = K.H - 18 - K.Button, W = half, H = K.Button }, C.Buy, Locale.T("GANG_YES"), function()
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
