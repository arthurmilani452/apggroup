--[[
	GuardPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	GUARDAS DA CASA (Config.HomeGuards): um cartão para o cachorro do quintal, que sai da casinha dele, e outro para o segurança do salão, na porta com o
	toldo e o tapete. Cada um mostra quem mora ali (ou o primeiro, para quem ainda não tem ninguém), com o nome na tábua, a força dele em barrinhas, o vulto
	do próximo e o botão com o preço. O nome do cachorro se escolhe numa lista pronta. Comprou o cachorro: o painel fecha, para a pessoa ver a caixa
	chegar no quintal (HomeDogs); e o segurança, com ela dentro do salão: ele está chegando pela porta (StaffDoor).
	VISUAIS RAROS: a galeria, no lugar dos cartões. O de sempre e os cinco que se levam com biscoitos de ouro (os dos presentes por tempo de jogo); só
	mudam o jeito do cachorro. Trocou: se der para filmar (GuardPanel.Stage, do HomeDogs), o painel sai da frente da transformação.
	Quem confere é o servidor (Buy "Dog" e "Guard", as regras no PurchaseRules; Remotes.HomeGuards "Name" e "Look", as do LookRules).
	  GuardPanel.Open(snapshot, view?)   view = "Looks": já na galeria
	  GuardPanel.Update(snapshot)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local LookRules = require(Shared:WaitForChild("LookRules"))
local Rules = require(Shared:WaitForChild("HomeGuardRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GuardPanel = {}
GuardPanel.Stage = nil :: (() -> boolean)? -- o cachorro está em casa, calmo, e dá para filmar?

local C = UI.Colors
local L = Config.UI.Guards
local H = Config.HomeGuards
local SHADE = Color3.fromHex("#2A2350") -- o vulto do próximo
local SIDES = {
	{ Kind = "Dog", Art = "cao_", Name = "DOG_", Say = "DOG_SAY_", Where = "GUARDS_DOG", Take = "GUARDS_ADOPT", Power = "GUARDS_BITE", Levels = H.Dog.Levels },
	{ Kind = "Guard", Art = "seg_", Name = "GUARD_", Say = "GUARD_SAY_", Where = "GUARDS_GUARD", Take = "GUARDS_HIRE", Power = "GUARDS_HIT", Levels = H.Guard.Levels },
}
-- a casa de cada um. Air = o fundo, de cima para baixo (onde a cor troca de uma vez, duas marcas coladas); Roof e Wall = as peças; Hole = o escuro da porta
local HOMES = {
	Dog = { Air = { { 0, "#2F9FE6" }, { 0.8, "#A9E2F7" }, { 0.801, "#6BD257" }, { 1, "#3FA345" } }, Roof = "toy_telhado", RoofTall = 210 / 1020, Wall = "toy_nicho", Hole = "#3A2114" },
	Guard = { Air = { { 0, "#43246F" }, { 0.8, "#7C49B4" }, { 0.801, "#FFCB52" }, { 0.822, "#FFCB52" }, { 0.823, "#D93352" }, { 1, "#A61F40" } }, Roof = "toy_toldo", RoofTall = 180 / 1020, Wall = "toy_nicho_ouro", Hole = "#22103F" },
}
local BARS = { Health = Color3.fromHex("#4BE06F"), Damage = Color3.fromHex("#FF6A4D"), Speed = Color3.fromHex("#3FC3FF") }

type Card = { Paint: (Rules.Save) -> (), Place: (number, number, number, number) -> (), Frame: Frame }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

local function saveOf(snap: any): Rules.Save
	return Rules.Clean(if type(snap) == "table" then snap.Guards else nil)
end

-- um número do nível: o do cachorro está no próprio nível; o do segurança, na ficha dele (Config.Guards)
local function force(def: any, key: string): number?
	local kind = Config.Guards[def.Kind]
	return def[key] or (kind and kind[key]) or nil
end

local function top(list: { any }, key: string): number
	local most = 0
	for _, def in list do
		most = math.max(most, force(def, key) or 0)
	end
	return most
end

-- a cena do cartão: o quintal com a cerca e a casinha, ou o salão com a porta, o toldo e o cordão. Devolve quem arruma tudo no tamanho pedido e diz onde a
-- casa ficou: o meio dela, a largura, a altura do parapeito (em cima dele fica quem mora; nele, o nome) e o alto da casa
local function scene(card: Instance, kind: string): (Frame, (number, number) -> (number, number, number, number))
	local home = HOMES[kind]
	local keys = {}
	for _, stop in home.Air do
		table.insert(keys, ColorSequenceKeypoint.new(stop[1], Color3.fromHex(stop[2])))
	end
	local view = UI.create("Frame", { Name = "Scene", Position = UDim2.fromOffset(L.Pad, L.Pad), BackgroundColor3 = C.White, Skin = false, ZIndex = 2, Parent = card }, { UI.corner(12), UI.border(C.Ink, 3), UI.create("UIGradient", { Color = ColorSequence.new(keys), Rotation = 90 }) })
	Toy.Image(view, "Rays", "kit_raios", { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromScale(1, 0.8), ImageTransparency = 0.86, ScaleType = Enum.ScaleType.Crop, ZIndex = 1 })
	local pickets: { Frame } = {}
	local rope: Frame? = nil
	if kind == "Dog" then -- a cerca do quintal
		for i = 1, L.Pickets do
			pickets[i] = UI.create("Frame", { Name = "Picket", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 16 + (i - 1) * 32, 0.83, 0), Size = UDim2.fromOffset(25, 44), BackgroundColor3 = Color3.fromHex("#FFF0D0"), Skin = false, ZIndex = 1, Parent = view }, { UI.corner(9), UI.border(C.Ink, 2.5) })
		end
		PanelKit.Sticker(view, "Bone", "cao_osso", UDim2.new(1, -78, 1, -34), 74, 3, 8)
	else -- o cordão da entrada: dois pinos dourados e a corda vermelha, que é o pedaço de baixo de uma roda
		local gate = UI.create("Frame", { Name = "Rope", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -16, 1, -12), Size = UDim2.fromOffset(L.RopeW, 74), BackgroundTransparency = 1, ZIndex = 3, Parent = view })
		local window = UI.create("Frame", { Name = "Cord", Position = UDim2.fromOffset(8, 16), Size = UDim2.new(1, -16, 0, 46), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 1, Parent = gate })
		for _, ring in { { 13, C.Ink }, { 7, Color3.fromHex("#FF4F64") } } do
			UI.create("Frame", { Name = "Round", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, 32), Size = UDim2.fromOffset(L.RopeW + 22, L.RopeW + 22), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = window }, { UI.corner(999), UI.border(ring[2], ring[1]) })
		end
		for _, x in { 0, 1 } do
			local post = UI.create("Frame", { Name = "Post", AnchorPoint = Vector2.new(x, 0), Position = UDim2.new(x, 0, 0, 14), Size = UDim2.new(0, 13, 1, -18), BackgroundColor3 = C.Action, Skin = false, ZIndex = 2, Parent = gate }, { UI.corner(4), UI.border(C.Ink, 2.5) })
			UI.create("Frame", { Name = "Ball", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, 7), Size = UDim2.fromOffset(22, 22), BackgroundColor3 = Color3.fromHex("#FFE08A"), Skin = false, ZIndex = 2, Parent = post }, { UI.corner(99), UI.border(C.Ink, 2.5) })
			UI.create("Frame", { Name = "Foot", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 5), Size = UDim2.fromOffset(30, 11), BackgroundColor3 = C.Action, Skin = false, ZIndex = 2, Parent = post }, { UI.corner(5), UI.border(C.Ink, 2.5) })
		end
		rope = gate
	end
	local hole = UI.create("Frame", { Name = "Hole", BackgroundColor3 = Color3.fromHex(home.Hole), Skin = false, ZIndex = 4, Parent = view }, { UI.corner(40) })
	local wall = Toy.Image(view, "Wall", home.Wall, { ZIndex = 5 })
	local roof = Toy.Image(view, "Roof", home.Roof, { AnchorPoint = Vector2.new(0.5, 0), ZIndex = 6 })
	return view, function(wide: number, high: number): (number, number, number, number)
		view.Size = UDim2.fromOffset(wide, high)
		-- a casa ocupa a altura toda, sem apertar a coluna do lado
		local w = math.min((high - L.RoofUp - 8) * 332 / 392, (wide - L.Column - 32) / (1 + L.RoofOut))
		local tall = w * 392 / 332
		local over = w * L.RoofOut
		local x, y = over / 2 + 8, high - 8 - tall
		wall.Position, wall.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, tall)
		hole.Position, hole.Size = UDim2.fromOffset(x + w * 0.09, y + tall * 0.08), UDim2.fromOffset(w * 0.82, tall * 0.76)
		roof.Position, roof.Size = UDim2.fromOffset(x + w / 2, y - L.RoofUp + 4), UDim2.fromOffset(w + over, (w + over) * home.RoofTall)
		for i, picket in pickets do
			picket.Visible = 16 + i * 32 < wide - 8
		end
		if rope then
			rope.Visible = wide - x - w - over / 2 > L.RopeW + 20
		end
		return x + w / 2, w, y + tall * 0.79, y - L.RoofUp
	end
end

-- um cartão: quem mora ali, a força e a compra do próximo
local function buildCard(body: Instance, side: any, rename: () -> ()): Card
	local levels = side.Levels
	local colors = L.Colors[side.Kind]
	local frame = Toy.Card(body, { Name = side.Kind, Radius = 18, ZIndex = 4 }, Color3.fromHex(colors[1]))
	local view, build = scene(frame, side.Kind)
	local picture = Toy.Image(frame, "Picture", side.Art .. 1, { ScaleType = Enum.ScaleType.Fit, ZIndex = 6 })
	-- onde ele trabalha: a plaquinha torta no telhado
	local tag = UI.create("Frame", { Name = "Where", AnchorPoint = Vector2.new(0.5, 0), Size = UDim2.fromOffset(L.TagW, L.TagH), Rotation = -2, BackgroundTransparency = 1, ZIndex = 5, Parent = frame })
	Toy.Plate(tag, C.Action, 0.36)
	UI.label({ Name = "Text", Position = UDim2.fromOffset(9, 4), Size = UDim2.new(1, -18, 1, -9), Text = Locale.T(side.Where), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tag })
	-- os cinco: uma estrela por nível
	local stars: { ImageLabel } = {}
	for n in levels do
		stars[n] = PanelKit.Sticker(view, "Star" .. n, "kit_i_estrela", UDim2.new(), L.Star, 7)
	end
	-- a força
	local rows: { { Key: string, Label: TextLabel, Tube: Frame, Fill: (number, Color3?, number?) -> () } } = {}
	for _, row in { { "Health", "GUARDS_LIFE" }, { "Damage", side.Power }, { "Speed", "GUARDS_SPEED" } } do
		if force(levels[1], row[1]) then
			local label = UI.label({ Name = row[1], Size = UDim2.fromOffset(10, 24), Text = Locale.T(row[2]), Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 7, Parent = frame })
			local tube, fill = Toy.Tube(frame, { Name = row[1] .. "Tube", Size = UDim2.fromOffset(L.TubeW, L.TubeH), ZIndex = 7 }, BARS[row[1]])
			table.insert(rows, { Key = row[1], Label = label, Tube = tube, Fill = fill })
		end
	end
	local name = UI.label({ Name = "Who", AnchorPoint = Vector2.new(0.5, 0.5), Text = "", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = frame })
	local say = UI.label({ Name = "Say", Text = "", StrokeThickness = 2.5, ZIndex = 8, Parent = frame })
	-- o próximo: o vulto numa roda da cor dele, e quem é
	local wheel = UI.create("Frame", { Name = "Next", AnchorPoint = Vector2.new(0, 1), BackgroundColor3 = C.White, Skin = false, ZIndex = 7, Parent = frame }, { UI.corner(99), UI.border(C.Ink, 4) })
	local rim = UI.create("Frame", { Name = "Rim", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -10, 1, -10), Skin = false, ZIndex = 7, Parent = wheel }, { UI.corner(99) })
	local shape = Toy.Image(wheel, "Shape", side.Art .. 2, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.98, 0.98), ImageColor3 = SHADE, ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
	local coming = UI.label({ Name = "Coming", Text = "", Font = UI.TitleFont, TextColor3 = C.White, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 8, Parent = frame })
	local button: TextButton, caption: TextLabel
	button, caption = UI.button({ Name = "Buy" .. side.Kind, AnchorPoint = Vector2.new(1, 1), BackgroundColor3 = C.Gray, Radius = 16, ZIndex = 8, Parent = frame }, "", function()
		if PanelKit.Buy(button, side.Kind, nil, latest) and shell and (side.Kind == "Dog" or Players.LocalPlayer:GetAttribute("HomeIn") ~= nil) then
			shell.Close() -- a caixa está caindo no quintal; o segurança, entrando no salão
		end
	end)
	-- o nome do cachorro
	local pen: TextButton? = nil
	if side.Kind == "Dog" then
		pen = UI.button({ Name = "Rename", BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 9, Parent = frame }, Locale.T("GUARDS_NAME"), rename)
	end

	local wide, high, had, shown = 0, 0, -1, false
	local function lay(hasNext: boolean, named: boolean)
		local pad = L.Pad
		local viewH = high - pad - (if hasNext then L.FootH else L.FootShort)
		local mid, w, sill, roof = build(wide - 2 * pad, viewH)
		-- quem mora ali sai pela porta, maior que ela, com o parapeito na frente dele
		local art = w * L.Art
		picture.Position, picture.Size = UDim2.fromOffset(pad + mid - art / 2, math.max(0, pad + sill + 10 - art)), UDim2.fromOffset(art, art)
		tag.Position = UDim2.fromOffset(pad + mid, pad + math.max(-4, roof - 4))
		name.Position, name.Size = UDim2.fromOffset(pad + mid, pad + sill + (viewH - sill) * 0.4), UDim2.fromOffset(w + 34, 44)
		-- a coluna: as estrelas, a força e o botão do nome
		local x = mid + w * (1 + L.RoofOut) / 2 + 12
		local room = wide - 2 * pad - x - 12
		local star = math.min(L.Star, room / #levels)
		for n, one in stars do
			one.Position, one.Size = UDim2.fromOffset(x + (n - 0.5) * star, 14 + star / 2), UDim2.fromOffset(star + 4, star + 4)
		end
		local first = pad + 24 + star
		for i, row in rows do
			local y = first + (i - 1) * L.BarStep
			row.Label.Position, row.Label.Size = UDim2.fromOffset(pad + x, y), UDim2.fromOffset(room, 25)
			row.Tube.Position, row.Tube.Size = UDim2.fromOffset(pad + x, y + 25), UDim2.fromOffset(room, L.TubeH)
		end
		if pen then
			pen.Position, pen.Size = UDim2.fromOffset(pad + x, pad + viewH - L.PenH - 12), UDim2.fromOffset(math.min(room, L.PenW), L.PenH)
			local bone = view:FindFirstChild("Bone") :: ImageLabel
			bone.Visible = not named
		end
		say.Position, say.Size = UDim2.fromOffset(16, pad + viewH + 7), UDim2.fromOffset(wide - 32, 26)
		wheel.Position, wheel.Size = UDim2.new(0, 14, 1, -13), UDim2.fromOffset(L.Next, L.Next)
		local left = if hasNext then L.Next + 24 else 12
		coming.Position, coming.Size = UDim2.new(0, left + 4, 1, -49 - L.ButtonH), UDim2.fromOffset(wide - left - 20, 26)
		button.Position, button.Size = UDim2.new(1, -12, 1, -13), UDim2.fromOffset(wide - left - 12, L.ButtonH)
	end
	local card = { Frame = frame } :: any
	function card.Place(x: number, y: number, w: number, h: number)
		frame.Position, frame.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
		wide, high = w, h
		if latest then
			card.Paint(saveOf(latest))
		end
	end
	function card.Paint(save: Rules.Save)
		local level = (save :: any)[side.Kind]
		local who = math.max(1, level)
		local def, after = levels[who], levels[level + 1]
		local skin = if side.Kind == "Dog" and level > 0 then LookRules.Skin(latest.Looks) else 0 -- o visual raro que ele está usando
		Skin.Tone(frame, Color3.fromHex(if skin > 0 then L.LookColors[skin - #levels + 1] else colors[who]))
		picture.Image = AssetIds[if skin > 0 then "fera_" .. skin - #levels else side.Art .. who] or ""
		name.Text = UI.upper(if side.Kind == "Dog" and level > 0 then Rules.DogName(save.Name) or Locale.T(side.Name .. who) else Locale.T(side.Name .. who))
		say.Text = Locale.T(side.Say .. who)
		for n, star in stars do
			star.ImageColor3 = if n <= level then C.White else Color3.fromHex("#1B2146")
			star.ImageTransparency = if n <= level then 0 else 0.35
		end
		for _, row in rows do
			row.Fill((force(def, row.Key) or 0) / top(levels, row.Key), nil, if shown and had ~= level then 0.4 else nil)
		end
		local more = level > 0 and after ~= nil
		wheel.Visible, coming.Visible = more, more
		if more then
			shape.Image = AssetIds[side.Art .. level + 1] or ""
			rim.BackgroundColor3 = Color3.fromHex(colors[level + 1])
			coming.Text = Locale.T("GUARDS_NEXT", { name = Locale.T(side.Name .. level + 1) })
		end
		if pen then
			pen.Visible = level > 0
		end
		lay(more, pen ~= nil and level > 0)
		if after then
			local cash, price = tonumber(latest.Wallet) or 0, PurchaseRules.Price(latest, side.Kind) or 0
			PanelKit.Style(button, caption, if cash >= price then "green" else "gray", Locale.T(if level > 0 then "GUARDS_SWAP" else side.Take) .. "  " .. PanelKit.Money(price))
		else
			PanelKit.Style(button, caption, "gray", Locale.T("BASE_MAX"))
		end
		if shown and had ~= level then -- chegou alguém novo
			UI.popIn(picture)
			UI.pulse(frame, 0.02)
		end
		had, shown = level, true
	end
	return card
end

-- a lista de nomes, no lugar dos cartões: o primeiro devolve o nome de fábrica
local function buildNames(body: Instance, done: () -> ()): (Frame, (number, number, number) -> (), () -> ())
	local frame = UI.create("Frame", { Name = "Names", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 5, Parent = body })
	Toy.Title(frame, Locale.T("GUARDS_PICK"), { Name = "Pick", Position = UDim2.fromOffset(84, L.PickTop), Size = UDim2.new(1, -84, 0, 42), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6 })
	local face = PanelKit.Sticker(frame, "Face", "cao_1", UDim2.fromOffset(40, L.PickTop + 22), 84, 7, -6)
	local buttons: { [number]: TextButton } = {}
	for n = 0, #H.Names do
		local button: TextButton, text: TextLabel
		button, text = UI.button({ Name = "Name" .. n, Radius = 14, ZIndex = 6, Parent = frame }, if n == 0 then Locale.T("GUARDS_FACTORY") else UI.upper(H.Names[n]), function()
			local remotes = ReplicatedStorage:FindFirstChild("Remotes")
			local remote = remotes and remotes:FindFirstChild("HomeGuards")
			if remote and n ~= saveOf(latest).Name then
				local called, ok = pcall(remote.InvokeServer, remote, "Name", n)
				if not called or not ok then
					PanelKit.Toast("BUY_ERROR", "bad")
					return
				end
				local guards = table.clone(saveOf(latest))
				guards.Name = n
				latest.Guards = guards -- o State confirma logo depois
			end
			done()
		end)
		UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(30 * math.max(1, UI.currentScale())), Parent = text }) -- (o limite é na tela, não no desenho)
		buttons[n] = button
	end
	local function paint()
		local save = saveOf(latest)
		local now, skin = save.Name, LookRules.Skin(latest.Looks)
		face.Image = AssetIds[if skin > 0 then "fera_" .. skin - #H.Dog.Levels else "cao_" .. math.max(1, save.Dog)] or ""
		for n, button in buttons do
			button.BackgroundColor3 = if n == now then C.Action else Color3.fromHex(L.NameColors[n % #L.NameColors + 1])
		end
	end
	return frame, function(wide: number, high: number, cols: number)
		local lines = math.ceil((#H.Names + 1) / cols)
		local head = L.PickTop + 60
		local w, h = (wide - (cols - 1) * L.Gap) / cols, (high - head - (lines - 1) * L.Gap) / lines
		for n, button in buttons do
			button.Position = UDim2.fromOffset(n % cols * (w + L.Gap), head + n // cols * (h + L.Gap))
			button.Size = UDim2.fromOffset(w, h)
		end
	end, paint
end

-- a galeria dos visuais raros, no lugar dos cartões
local function buildLooks(body: Instance, back: () -> ()): (Frame, (number, number, number) -> (), () -> ())
	local frame = UI.create("Frame", { Name = "Looks", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 5, Parent = body })
	UI.button({ Name = "Back", Size = UDim2.fromOffset(L.BackW, L.Bar - 14), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 6, Parent = frame }, Locale.T("LOOKS_BACK"), back)
	local head = Toy.Title(frame, Locale.T("LOOKS_TITLE"), { Name = "Head", Position = UDim2.fromOffset(L.BackW + 10, 4), ZIndex = 6 })
	local purse = Toy.Card(frame, { Name = "Purse", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 0, 0, 2), Size = UDim2.fromOffset(L.JarW - 14, L.Bar - 18), ZIndex = 6 }, "Noite")
	PanelKit.Sticker(purse, "Jar", "biscoito_ouro", UDim2.new(0, 22, 0.5, -2), 62, 6, -8)
	local count = UI.label({ Name = "Cookies", Position = UDim2.fromOffset(54, 2), Size = UDim2.new(1, -62, 1, -8), Text = "0", Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 6, Parent = purse })
	local kinds = { "" }
	for _, look in H.Dog.Looks do
		table.insert(kinds, look.Kind)
	end

	-- pede ao servidor: o que já é da pessoa só veste; o que não é, compra. Um pedido por vez (o segundo toque viraria um "não deu" à toa)
	local asking = false
	local function pick(kind: string, card: Frame)
		if asking then
			return
		end
		local looks = LookRules.Clean(latest.Looks)
		local def = LookRules.Def(kind)
		local why: string? = nil
		if kind == looks.On then
			return
		elseif saveOf(latest).Dog == 0 then
			why = "LOOK_NODOG"
		elseif def and not looks.Own[kind] and looks.Cookies < def.Cookies then
			why = "LOOK_SHORT"
		else
			local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("HomeGuards", 10) :: any
			asking = true
			local called, ok, reason = pcall(function()
				return remote:InvokeServer("Look", kind)
			end)
			asking = false
			if not called or ok ~= true then
				why = if called and type(reason) == "string" then reason else "BUY_ERROR"
			end
		end
		if why then
			PanelKit.Toast(why, "bad")
			UI.shake(card)
			return
		end
		if not LookRules.Wear(looks, kind) then
			LookRules.Buy(looks, kind)
		end
		latest.Looks = looks -- o State confirma logo depois
		local stage = GuardPanel.Stage
		if shell and stage and stage() then
			shell.Close() -- ele está se transformando no quintal
		elseif repaint and card.Parent then -- (fechou o painel com o pedido no ar: não há o que mostrar)
			repaint()
			UI.popIn(card:FindFirstChild("Picture") :: GuiObject)
		end
	end

	local cards: { { Frame: Frame, Button: TextButton, Text: TextLabel, Whole: UDim2, Picture: ImageLabel, Coin: ImageLabel } } = {}
	for i, kind in kinds do
		local card = Toy.Card(frame, { Name = "Look" .. i - 1, Radius = 16, ZIndex = 6 }, Color3.fromHex(L.LookColors[i]))
		UI.corner(16).Parent = Toy.Image(card, "Glow", "kit_raios", { Size = UDim2.new(1, 0, 1, -6), ImageTransparency = 0.8, ScaleType = Enum.ScaleType.Crop, ZIndex = 6 })
		local picture = Toy.Image(card, "Picture", if i == 1 then "cao_1" else "fera_" .. i - 1, { AnchorPoint = Vector2.new(0.5, 0), ScaleType = Enum.ScaleType.Fit, ZIndex = 7 })
		UI.label({
			Name = "Who", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.LookButton - 9), Size = UDim2.new(1, -14, 0, L.LookName), Text = Locale.T(if i == 1 then "LOOKS_USUAL" else "LOOK_" .. kind),
			Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 8, Parent = card,
		})
		local button, text = UI.button({
			Name = "Pick" .. i - 1, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -7), Size = UDim2.new(1, -14, 0, L.LookButton), BackgroundColor3 = C.Blue, Radius = 14, ZIndex = 8, Parent = card,
		}, "", function()
			pick(kind, card)
		end)
		local coin = PanelKit.Sticker(button, "Coin", "biscoito_ouro", UDim2.new(0.5, -34, 0.5, -2), 42, 9, -8)
		cards[i] = { Frame = card, Button = button, Text = text, Whole = text.Size, Picture = picture, Coin = coin }
	end

	local function paint()
		local looks, level = LookRules.Clean(latest.Looks), saveOf(latest).Dog
		count.Text = tostring(looks.Cookies)
		cards[1].Picture.Image = AssetIds["cao_" .. math.max(1, level)] or ""
		for i, card in cards do
			local kind = kinds[i]
			local def = LookRules.Def(kind)
			local own = def == nil or looks.Own[kind] == true
			local on = looks.On == kind
			local price = if def and not own then def.Cookies else 0
			PanelKit.Style(card.Button, card.Text, if on or level == 0 or (not own and looks.Cookies < price) then "gray" else "green", if on then Locale.T("LOOKS_ON") elseif own then Locale.T("LOOKS_WEAR") else tostring(price))
			-- o que ele está usando: a beirada dourada
			local edge = card.Frame:FindFirstChildOfClass("UIStroke") :: UIStroke
			edge.Color, edge.Thickness = if on then C.Action else C.Ink, if on then 5 else 4
			-- o preço: o biscoito e o número do lado
			card.Coin.Visible = not own
			card.Text.Position, card.Text.Size = if own then UDim2.fromOffset(6, 3) else UDim2.new(0.5, -4, 0, 3), if own then card.Whole else UDim2.new(0, 70, card.Whole.Y.Scale, card.Whole.Y.Offset)
			card.Text.TextXAlignment = if own then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left
		end
	end
	return frame, function(wide: number, high: number, cols: number)
		local lines = math.ceil(#cards / cols)
		local w, h = (wide - (cols - 1) * L.Gap) / cols, (high - L.Bar - (lines - 1) * L.Gap) / lines
		local size = h - L.LookButton - L.LookName - 16 + L.LookOver
		-- no meio do painel; em pé não cabe folga igual dos dois lados: fica no meio do que sobra entre o VOLTAR e o biscoito
		head.Size = UDim2.new(1, -L.BackW - 10 - (if cols < L.LookCols then L.JarW else L.BackW + 10), 0, 38)
		for i, card in cards do
			card.Frame.Position = UDim2.fromOffset((i - 1) % cols * (w + L.Gap), L.Bar + (i - 1) // cols * (h + L.Gap))
			card.Frame.Size = UDim2.fromOffset(w, h)
			card.Picture.Position, card.Picture.Size = UDim2.new(0.5, 0, 0, 3), UDim2.fromOffset(w - 12, size)
		end
	end, paint
end

function GuardPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function GuardPanel.Open(snapshot: any, view: string?)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local panel = PanelKit.Shell({
		Name = "GuardPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("GUARDS_TITLE"),
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	-- as patas andando na faixa, do lado do X (na janela estreita o lugar é do título)
	local steps = UI.create("Frame", { Name = "Steps", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 4, Parent = panel.Band })
	for i = 1, L.Steps do
		PanelKit.Sticker(steps, "Paw", "cao_pata", UDim2.new(1, -78 - i * 62, 0, if i % 2 == 0 then 21 else 41), 44, 4, 78)
	end
	local names: Frame, placeNames: (number, number, number) -> (), paintNames: () -> ()
	local looks: Frame, placeLooks: (number, number, number) -> (), paintLooks: () -> ()
	local cards: { Card } = {}
	local door: TextButton
	-- o placar: quantos já correram
	local board = Toy.Card(panel.Body, { Name = "Score", AnchorPoint = Vector2.new(0, 1), ZIndex = 6 }, "Noite")
	PanelKit.Sticker(board, "Thief", "cara_1", UDim2.new(0, 30, 0.5, -5), 62, 6, -8)
	local score = UI.label({ Name = "Out", Position = UDim2.new(0, 66, 0.5, -16), Size = UDim2.new(1, -80, 0, 28), Text = "", Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 6, Parent = board })
	local function tally()
		local on = saveOf(latest).Out > 0
		score.Visible, board.Visible = on, on and door.Visible
	end
	local function turn(to: string) -- os cartões, a lista de nomes ou a galeria
		names.Visible, looks.Visible = to == "Names", to == "Looks"
		door.Visible = to == "Cards"
		tally()
		for _, card in cards do
			card.Frame.Visible = to == "Cards"
		end
		paintNames()
		paintLooks()
	end
	for i, side in SIDES do
		cards[i] = buildCard(panel.Body, side, function()
			turn("Names")
			UI.popIn(names)
		end)
	end
	-- a porta da galeria: o botão com a cara do primeiro visual raro saindo dele
	door = UI.button({ Name = "OpenLooks", AnchorPoint = Vector2.new(1, 1), Size = UDim2.fromOffset(L.LooksW, L.LooksH), BackgroundColor3 = C.Purple, Radius = 16, ZIndex = 8, Parent = panel.Body }, Locale.T("LOOKS_TITLE"), function()
		turn("Looks")
		UI.popIn(looks)
	end)
	local label = door:FindFirstChildOfClass("TextLabel") :: TextLabel
	label.Position, label.Size = UDim2.fromOffset(74, 3), label.Size - UDim2.fromOffset(68, 0)
	PanelKit.Sticker(door, "Face", "fera_1", UDim2.new(0, 38, 0.5, -7), 78, 9, -6)
	looks, placeLooks, paintLooks = buildLooks(panel.Body, function()
		turn("Cards")
	end)
	names, placeNames, paintNames = buildNames(panel.Body, function()
		turn("Cards")
		if repaint then
			repaint()
		end
		UI.pulse(cards[1].Frame, 0.02)
	end)
	local function place()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		steps.Visible = not narrow
		-- no pé, o placar e a porta da galeria; com o celular em pé, um em cima do outro
		local any = saveOf(latest).Out > 0
		local foot = L.LooksH + 12 + (if narrow and any then L.ScoreH + 12 else 0)
		door.Size = UDim2.fromOffset(if narrow or not any then wide else L.LooksW, L.LooksH)
		door.Position = UDim2.fromScale(1, 1)
		board.Position = UDim2.new(0, 0, 1, if narrow then -L.LooksH - 12 else 0)
		board.Size = UDim2.fromOffset(if narrow then wide else wide - L.LooksW - L.Gap, if narrow then L.ScoreH else L.LooksH)
		if narrow then
			local h = (high - foot - L.Gap) / 2
			for i, card in cards do
				card.Place(0, (i - 1) * (h + L.Gap), wide, h)
			end
		else
			local w = (wide - L.Gap) / 2
			for i, card in cards do
				card.Place((i - 1) * (w + L.Gap), 0, w, high - foot)
			end
		end
		placeNames(wide, high, if narrow then 3 else 5)
		placeLooks(wide, high, if narrow then L.LookTall else L.LookCols)
	end
	repaint = function()
		score.Text = Locale.T("GUARDS_OUT", { n = saveOf(latest).Out })
		tally()
		place()
		paintNames()
		paintLooks()
	end
	turn(if view == "Looks" then "Looks" else "Cards")
	panel.Fitted.Event:Connect(place);
	(repaint :: () -> ())()
end

return GuardPanel
