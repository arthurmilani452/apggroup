--[[
	MissionBoard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os desenhos das missões do dia: a aba MISSÕES da janela dos golpes, o aviso no alto e o cartão de 7 carimbos ("Ladrão Fiel"). Só mostra e
	chama a função que recebeu: quem pede, espera a vez e toca os sons é o Missions; quem conta, paga e vira o dia é o servidor.
	  MissionBoard.Tabs(open, aba, pronto, pick, cartao)  as abas na faixa do cabeçalho (PhonePanel); pronto = tem prêmio esperando;
	                                               cartao = com a terceira, CARTÃO (CardPanel)
	  MissionBoard.Mount(open, state, act)         a página: três cartões (figura, barra e prêmio; pronto = PEGAR), o KIT com as três bolinhas e a fila
	                                               dos dias em folhinhas (MissionRules.Week). state = State.Missions (At = quando chegou) + Natal e
	                                               Farm; act(número | "Kit" | "Card")
	  MissionBoard.Paid(número | "Kit" | "Card")   o servidor pagou: as moedas saem do cartão
	  MissionBoard.Notice(host, order, notice)     o aviso no alto. notice = { Mission | Icon, Title, Text, Items?, Press? }; tocar nele o fecha
	                                               (e chama Press). Items = os do NatalScreenRules.Items, em figuras, depois do Text
	  MissionBoard.Card(state, take, título?)      o cartão. state = { Stamp, Income }; take() pede o carimbo de hoje, também ao fechar no X.
	                                               Devolve o painel com Stamped(): o carimbo cai, e o cartão fecha sozinho
	  MissionBoard.Foot = função(painel, em pé?) -> peça?   a faixa do amanhã, pendurada no pé da janela onde há lugar (o Tomorrow põe)
	  MissionBoard.Noel = função()                 no Natal a fila mostra os presentes do Noel: o BUSCAR leva até ele (o Tomorrow põe)
	  MissionBoard.Add(aba, texto, curto?, desenho?)  mais uma aba (a página dela fica em PhonePanel.Pages); curto = o nome dela quando falta lugar
	  MissionBoard.Words, Tape e Follow            o texto no papel, a fita crepe e o refazer quando a tela gira, para as outras páginas
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MissionBoard = {}

MissionBoard.Foot = nil :: ((panel: GuiObject, tall: boolean) -> Instance?)?
MissionBoard.Noel = nil :: (() -> ())?

local C = UI.Colors
local M = Config.Missions
local S = Config.UI.Missions
local TAPE, MARKER, INK_RED = Color3.fromHex("#FFEDA6"), Enum.Font.PermanentMarker, Color3.fromHex("#E0263A") -- a fita crepe, o canetão e a tinta do carimbo
local TEETH = 4 -- os dentes de cada ponta da fita
local TICK = 5 -- s entre as voltas do relógio das novas
-- cada aba: o nome dela, o texto, o texto curto (quando falta lugar) e o desenho que o jogo já tem. FRESH: o desenho novo dela (PanelBits.Icon)
local TABS: { { any } } = {
	{ "Heists", "PHONE_TITLE", nil, "celular" }, { "Missions", "MISSIONS_TITLE", nil, "malote" }, { "Card", "MARK_TAB", nil, "MeuCartao" },
}
local FRESH = { Heists = "golpes", Missions = "missoes", Card = "cartao", Gang = "quadrilha" }
local BODY = Color3.fromHex(Config.UI.Kit.Body[1]) -- o alto do corpo da janela: a aba aberta é um pedaço dele
local LEFT, CENTER, MIDDLE = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center, Vector2.new(0.5, 0.5)

type Box = { X: number, Y: number, W: number, H: number }

-- o texto que se lê (escuro, no papel): letra de no máximo `size` pixels de referência. A altura do rótulo é a das linhas dele, então a letra
-- acompanha a escala da tela (o UITextSizeConstraint não acompanha). `box`: onde ele fica; no meio da altura, ou no alto com top = true
local function words(parent: Instance, name: string, text: string, size: number, box: Box, props: { [string]: any }): TextLabel
	local _, breaks = string.gsub(text, "\n", "")
	local tall = math.min(box.H, size * (breaks + 1))
	props.Name, props.Text, props.TextColor3, props.StrokeThickness, props.Parent = name, text, C.Ink, 0, parent
	props.Position, props.Size = UDim2.fromOffset(box.X, box.Y + (if props.Top then 0 else (box.H - tall) / 2)), UDim2.fromOffset(box.W, tall)
	props.Top = nil
	return UI.label(props)
end

-- a fita crepe, com o nome escrito de canetão
local function tape(parent: Instance, name: string, text: string, center: UDim2, w: number, h: number, tilt: number, z: number)
	local strip = UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(w, h), Rotation = tilt, BackgroundColor3 = TAPE, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	})
	for i = 1, 2 * TEETH do -- as pontas rasgadas no serrote do rolo: dentes de um lado e do outro
		local tooth = h / TEETH
		UI.create("Frame", {
			Name = "Tooth", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new((i - 1) // TEETH, 0, 0, tooth * ((i - 1) % TEETH + 0.5)), Size = UDim2.fromOffset(tooth * 0.7, tooth * 0.7), Rotation = 45,
			BackgroundColor3 = TAPE, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = strip,
		})
	end
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -12, 0, h * 0.72), Text = text, Font = MARKER, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = z + 1, Parent = strip })
end

-- um carimbo caindo no papel
local function slam(object: GuiObject)
	if not UI.lessMotion() then
		local scale = UI.create("UIScale", { Name = "Slam", Scale = 2.4, Parent = object })
		TweenService:Create(scale, TweenInfo.new(0.17, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 1 }):Play()
	end
end

-- refaz quando o painel muda de tamanho (girou o celular), enquanto a página existir
local function follow(open: any, page: Instance, draw: () -> ())
	local fitted = open.Fitted.Event:Connect(draw)
	page.Destroying:Once(function()
		fitted:Disconnect()
	end)
end

local function span(seconds: number): string
	local minutes = math.max(1, math.ceil(seconds / 60))
	return if minutes >= 60 then Locale.T("MISSIONS_HOURS", { h = minutes // 60, m = minutes % 60 }) else Locale.T("MISSIONS_MINUTES", { m = minutes })
end

MissionBoard.Words, MissionBoard.Tape, MissionBoard.Follow = words, tape, follow

---------------------------------------------------------------------
-- As abas, dentro da faixa do cabeçalho, sempre na mesma ordem e no mesmo lugar: a aberta é da cor do corpo da janela e desce até ele, com o nome
-- grande em dourado (o desenho dela é o da janela); as outras têm o desenho e o nome. Com o celular em pé ficam só os nomes curtos
---------------------------------------------------------------------
function MissionBoard.Add(name: string, key: string, short: string?, icon: string?)
	table.insert(TABS, { name, key, short, icon })
end

function MissionBoard.Tabs(open: any, on: string, ready: boolean, pick: (string) -> (), card: boolean?)
	open.Panel.TitlePlate.Visible = false
	local old = open.Panel:FindFirstChild("Tabs")
	if old then
		old:Destroy()
	end
	local bar = UI.create("Frame", { Name = "Tabs", Position = UDim2.fromOffset(0, -6), Size = UDim2.new(1, 0, 0, S.TabH), BackgroundTransparency = 1, ZIndex = 7, Parent = open.Panel })
	local function draw()
		bar:ClearAllChildren()
		local tabs = {}
		for _, tab in TABS do
			if tab[1] ~= "Card" or card then
				table.insert(tabs, tab)
			end
		end
		local each = math.min(S.TabMax, math.floor((open.Panel.Size.X.Offset - S.TabFrom - S.TabSide - S.TabGap * (#tabs - 1)) / #tabs))
		local roomy = each >= S.TabRoomy
		local spare = if roomy then 28 else 16 -- a folga dos lados da palavra
		for i, tab in tabs do
			local name, mine = tab[1], tab[1] == on
			local button = UI.bare({ Name = "Tab" .. name, Position = UDim2.fromOffset(S.TabFrom + (i - 1) * (each + S.TabGap), 0), Size = UDim2.fromOffset(each, S.TabH), ZIndex = if mine then 2 else 1, Parent = bar }, "", function()
				if not mine then
					pick(name)
				end
			end)
			local text = UI.upper(Locale.T(if tab[3] and not roomy then tab[3] else tab[2]))
			local image = Bits.Icon(FRESH[name] or "", tab[4] or "celular")
			if mine then
				UI.create("Frame", { Name = "Flap", Position = UDim2.fromOffset(0, 8), Size = UDim2.new(1, 0, 1, 2), BackgroundColor3 = BODY, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = button }, { UI.corner(16) })
				UI.create("Frame", { Name = "Root", Position = UDim2.fromOffset(0, 40), Size = UDim2.new(1, 0, 1, -30), BackgroundColor3 = BODY, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = button })
				local size = math.min(38, math.floor(38 * (each - spare) / Bits.Wide(text, 38)))
				Toy.Title(button, text, { Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, 4), Size = UDim2.new(1, 8 - spare, 0, size), ZIndex = 3 })
				Bits.Head(open, image)
			else
				local plate = UI.create("Frame", { Name = "Plate", Position = UDim2.fromOffset(0, 10), Size = UDim2.new(1, 0, 1, -20), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.62, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = button }, { UI.corner(14) })
				local side = if roomy then S.TabH - 16 else 0
				local size = math.min(27, math.floor(27 * (each - side - (if roomy then 22 else spare)) / Bits.Wide(text, 27)))
				local long = Bits.Wide(text, size) + 8
				local x = (each - side - 4 - long) / 2
				if roomy then
					PanelKit.Sticker(button, "Icon", image, UDim2.fromOffset(x + side / 2, S.TabH / 2), side, 3)
				end
				Bits.Text(button, "Text", text, size, { x + side + 4, 0, long, S.TabH }, { TextXAlignment = CENTER, ZIndex = 3 })
				if name == "Missions" and ready then
					local _, show = Toy.Badge(plate, nil, 34)
					show("!")
				end
			end
		end
	end
	draw()
	follow(open, bar, draw)
end

---------------------------------------------------------------------
-- A página das missões: as três do dia em cartões da cor de cada uma, o kit de quem faz as três e a fila dos dias em folhinhas
---------------------------------------------------------------------

-- o desenho de cada uma (Config.Missions.Kinds.Art; enquanto ele não tem ID, o Icon, que o jogo já tem). Cabe num quadro de w por h
local function art(parent: Instance, mission: any, w: number, h: number)
	local kind = M.Kinds[mission.Kind]
	local function put(name: string, image: string, x: number, y: number, size: number, tilt: number?): ImageLabel
		return PanelKit.Sticker(parent, name, image, UDim2.new(0.5, x, 0.5, y), size, if name == "Icon" then 5 else 6, tilt)
	end
	local own = kind.Art ~= nil and AssetIds[kind.Art] ~= nil
	local image = if own then kind.Art else mission.Icon or kind.Icon
	local size = math.min(w * 0.86, h * 0.98)
	if mission.Kind == "Melhorar" then
		size = math.min(w * 0.74, h * 0.96)
		put("Icon", image, -size * 0.1, 0, size)
		put("Up", "toy_seta", size * 0.4, -size * 0.1, size * 0.5, 6).ImageColor3 = Color3.fromHex("#5BE36B")
	elseif mission.Kind == "Fuga" then
		size = math.min(w * 0.72, h)
		put("Icon", "sirene", size * 0.3, size * 0.06, size * 0.7, 8)
		put("Face", if own then image else "cara_3", -size * 0.24, 0, size * (if own then 0.96 else 0.76), if own then 0 else -8)
	else
		put("Icon", image, 0, 0, size)
	end
end

-- a missão de levar dinheiro é contada em preço de loja (Game/Missions). Na tela ela aparece no dinheiro de quem joga, o mesmo do cartão da entrega e dos golpes do
-- MENU: num nível alto da base o mesmo roubo vale mais, e a barra tem de andar tanto quanto o que chegou
local function cash(n: number): number
	return n * LevelRules.Loot(game:GetService("Players").LocalPlayer:GetAttribute("BaseLevel") :: any)
end

local function title(mission: any): string
	return Locale.T("MISSION_" .. mission.Kind, { n = if M.Kinds[mission.Kind].Shops then PanelKit.Full(cash(mission.Goal)) else mission.Goal })
end

local function done(mission: any): boolean
	return mission.Have >= mission.Goal
end

-- o fundo escuro de um pedaço do cartão: o que se lê em cima dele se lê em qualquer cor
local function shade(parent: Instance, name: string, box: Box): Frame
	return UI.create("Frame", {
		Name = name, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.6, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = parent,
	}, { UI.corner(12) })
end

-- o prêmio: o malote e o dinheiro. `left` = encostado à esquerda (senão, no meio da caixa)
local function purse(parent: Instance, money: number, box: Box, left: boolean?)
	local text, size, side = PrizeWords.Money(money), math.floor(box.H * 0.8), box.H + 12
	local long = math.min(box.W - side - 4, Bits.Wide(text, size) + 8)
	local x = if left then box.X else box.X + (box.W - side - 4 - long) / 2
	PanelKit.Sticker(parent, "Bag", "malote", UDim2.fromOffset(x + side / 2, box.Y + box.H / 2 - 1), side, 5, -6)
	Bits.Text(parent, "Money", text, size, { x + side + 4, box.Y, long, box.H }, { TextColor3 = C.Gain, StrokeThickness = 4, ZIndex = 5 })
end

local function grab(parent: Instance, box: Box, text: string, act: () -> ())
	UI.button({ Name = "Primary", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = parent }, Locale.T(text), act)
end

-- o aro dourado em volta do que dá para pegar agora
local function halo(card: GuiObject)
	UI.create("Frame", { Name = "Halo", Position = UDim2.fromOffset(-6, -6), Size = UDim2.new(1, 12, 1, 12), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = card }, { UI.corner(20), UI.border(C.Action, 4) })
end

-- o que já foi: o certo verde em cima da figura. `fresh`: acabou de ser pago com a janela aberta
local function checked(parent: Instance, center: UDim2, side: number, fresh: boolean)
	local ball = Bits.Check(parent, center, side, 8)
	if fresh then
		UI.popIn(ball)
	end
end

-- uma missão. `flat` (tela deitada): uma coisa embaixo da outra; em pé, a figura à esquerda e o resto do lado
local function mission(parent: Instance, i: number, m: any, box: Box, flat: boolean, fresh: boolean, act: () -> ()): GuiObject
	local w, h, pad = box.W, box.H, 14
	local paid = m.Paid
	local ready = not paid and done(m)
	local card = Toy.Card(parent, { Name = "Mission" .. i, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(w, h), ZIndex = 4 }, if paid then "Noite" else Color3.fromHex(M.Kinds[m.Kind].Color))
	local side = math.floor(math.min(w * 0.3, h - 24)) -- em pé: a figura
	local x, wide = if flat then pad else side + 30, if flat then w - 2 * pad else w - side - 30 - pad
	local foot = h - 18 -- (a beirada do cartão fica de fora)
	local last = if ready then S.Take else S.Prize -- o pé: o botão ou o prêmio
	local what = if flat then S.What else S.What / 2 + 4
	local bar, middle = foot - last - 10 - S.Bar, if ready then S.Prize elseif paid then 0 else what
	if paid then
		bar = foot - last -- já pagou: sem a barra
	elseif ready and not flat then
		middle = 0 -- em pé o prêmio fica do lado do botão
	end
	local name = bar - 6 - middle - (if middle > 0 then 2 else 0) - S.Name
	local lift = if flat then 0 else math.max(0, (name - pad) / 2) -- em pé: as palavras no meio da altura
	local align = if flat then CENTER else LEFT

	local figure = if flat then { X = pad, Y = 8, W = w - 2 * pad, H = name - 12 } else { X = pad, Y = 10, W = side, H = h - 28 }
	local shot = UI.create("Frame", { Name = "Shot", Position = UDim2.fromOffset(figure.X, figure.Y), Size = UDim2.fromOffset(figure.W, figure.H), BackgroundTransparency = 1, ZIndex = 4, Parent = card })
	local glow = math.min(figure.W, figure.H)
	UI.create("Frame", { Name = "Glow", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(glow, glow), BackgroundColor3 = C.White, BackgroundTransparency = if paid then 0.94 else 0.78, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = shot }, { UI.corner(999) })
	art(shot, m, figure.W, figure.H)
	Bits.Text(card, "Name", UI.upper(Locale.T("MISSION_NAME_" .. m.Kind)), S.Name - 2, { x, name - lift, wide, S.Name }, { TextXAlignment = align, TextColor3 = if paid then C.Mute else C.White, StrokeThickness = 4 })
	if paid then
		for _, image in shot:GetChildren() do
			if image:IsA("ImageLabel") then
				image.ImageTransparency = 0.45
			end
		end
		checked(shot, UDim2.fromScale(0.5, 0.52), math.min(84, glow * 0.62), fresh)
		-- acabou de ser pago com a janela aberta: o TÁ PAGO! cai como um carimbo
		local mark = UI.create("Frame", { Name = "Done", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(x + wide / 2, bar - lift + S.Prize / 2), Size = UDim2.fromOffset(wide, S.Prize), BackgroundTransparency = 1, ZIndex = 5, Parent = card })
		Bits.Text(mark, "Text", Locale.T("MISSION_DONE"), 36, { 0, 0, wide, S.Prize }, { TextXAlignment = align, TextColor3 = C.Gain, StrokeThickness = 4 })
		if fresh then
			slam(mark)
		end
		return card
	end
	if ready then
		halo(card)
	else
		local text = title(m)
		Bits.Text(card, "Title", if flat then text else (string.gsub(text, "\n", " ")), 24, { x, name - lift + S.Name + 2, wide, what }, { Font = UI.NumberFont, StrokeThickness = 2.5, Lines = if flat then 2 else 1, TextXAlignment = align })
	end
	local have = if M.Kinds[m.Kind].Shops then PanelKit.Money(cash(m.Have)) .. "/" .. PanelKit.Money(cash(m.Goal)) else m.Have .. "/" .. m.Goal
	local _, fill = Toy.Tube(card, { Name = "Progress", Position = UDim2.fromOffset(x, bar - lift), Size = UDim2.fromOffset(wide, S.Bar), ZIndex = 3 }, C.Buy, have)
	fill(m.Have / m.Goal)
	if not ready then
		shade(card, "Under", { X = x, Y = foot - last - lift, W = wide, H = last })
		purse(card, m.Money, { X = x, Y = foot - last - lift, W = wide, H = last })
	elseif flat then
		purse(card, m.Money, { X = x, Y = bar - 6 - S.Prize, W = wide, H = S.Prize })
		grab(card, { X = x, Y = foot - last, W = wide, H = last }, "MISSION_TAKE", act)
	else
		local half = math.floor(wide * 0.56)
		purse(card, m.Money, { X = x, Y = foot - last - lift + 6, W = half - 8, H = 42 }, true)
		grab(card, { X = x + half, Y = foot - last - lift, W = wide - half, H = last }, "MISSION_TAKE", act)
	end
	return card
end

-- três bolinhas ligadas: cada missão feita acende a dela
local function dots(parent: Instance, list: { any }, x: number, y: number, side: number, gap: number)
	UI.create("Frame", {
		Name = "Trail", Position = UDim2.fromOffset(x + side / 2, y + side / 2 - 5), Size = UDim2.fromOffset((#list - 1) * (side + gap), 10), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.35, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = parent,
	})
	for i, m in list do
		local center = UDim2.fromOffset(x + (i - 1) * (side + gap) + side / 2, y + side / 2)
		if done(m) then
			Bits.Check(parent, center, side, 4)
		else
			local hole = UI.create("Frame", { Name = "Dot" .. i, AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(side, side), BackgroundColor3 = Color3.fromHex(Config.UI.Kit.Line), Skin = false, ZIndex = 3, Parent = parent }, { UI.corner(99), UI.border(C.Ink, 3) })
			Bits.Text(hole, "Number", tostring(i), 26, { 0, 0, side, side - 2 }, { TextXAlignment = CENTER, TextColor3 = C.Mute })
		end
	end
end

-- o kit de quem faz as três, e quanto falta para as novas
local function kit(open: any, parent: Instance, state: any, box: Box, flat: boolean, fresh: boolean, act: () -> ()): GuiObject
	local w, h, pad = box.W, box.H, 14
	local paid, ready = state.Kit == "paid", state.Kit == "ready"
	local card = Toy.Card(parent, { Name = "Kit", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(w, h), ZIndex = 4 }, if paid then "Noite" else "Lendario")
	local count = #state.List
	local side, gap = S.Dot, 14
	local trail = count * side + (count - 1) * gap
	-- onde cada coisa fica: deitada, em coluna; em pé, em três pedaços lado a lado
	local foot = if flat then { X = pad, Y = h - 18 - S.Take, W = w - 2 * pad, H = S.Take } else { X = w - 212, Y = (h - 6 - S.Take) / 2, W = 198, H = S.Take }
	local head = if flat then { X = pad, Y = 10, W = w - 2 * pad, H = S.Name } else { X = pad + 4, Y = 14, W = 232, H = S.Name }
	local row = if flat then foot.Y - 12 - side else h - 18 - side
	local show = if flat then { X = pad, Y = 42, W = w - 2 * pad, H = row - 48 } else { X = 256, Y = 8, W = w - 212 - 262, H = h - 22 }
	Bits.Text(card, "Name", UI.upper(Locale.T("MISSIONS_KIT_NAME")), S.Name - 2, { head.X, head.Y, head.W, head.H }, { TextXAlignment = if flat then CENTER else LEFT, TextColor3 = if paid then C.Mute else C.White, StrokeThickness = 4 })
	dots(card, state.List, if flat then (w - trail) / 2 else pad + 4, row, side, gap)
	-- as duas ferramentas: na diagonal quando há altura, senão uma do lado da outra
	local high = show.H > show.W
	local size = if high then math.min(show.W * 0.74, show.H * 0.58) else math.min(show.H, show.W * 0.56)
	for i, prize in { { "fumaca", M.Kit.Smoke }, { "casca_banana", M.Kit.Banana } } do
		local x = show.X + (if i == 1 then size / 2 else show.W - size / 2)
		local y = if high then show.Y + show.H / 2 + size * 0.36 * (i * 2 - 3) else show.Y + show.H / 2
		PanelKit.Sticker(card, prize[1], prize[1], UDim2.fromOffset(x, y), size, 3 + i, if i == 1 then -6 else 6).ImageTransparency = if paid then 0.45 else 0
		if not paid and prize[2] > 1 then
			Bits.Text(card, prize[1] .. "N", "x" .. prize[2], 32, { if high and i == 2 then x - size * 0.5 - 20 else x + size * 0.5 - 42, y + size * 0.5 - 34, 48, 32 }, { StrokeThickness = 4, ZIndex = 6 })
		end
	end
	if paid then
		checked(card, UDim2.fromOffset(show.X + show.W / 2, show.Y + show.H / 2), math.min(84, show.H * 0.8), fresh)
	end
	if ready then -- as três feitas: o botão entra no lugar do relógio
		halo(card)
		grab(card, foot, "MISSION_TAKE", act)
		return card
	end
	shade(card, "Under", foot)
	local clock = Bits.Text(card, "Next", "", Bits.Small + 1, { foot.X + 6, foot.Y, foot.W - 12, foot.H }, { Font = UI.NumberFont, StrokeThickness = 2.5, Lines = 2, TextXAlignment = CENTER })
	task.spawn(function() -- o relógio anda enquanto a página existir
		while clock:IsDescendantOf(open.Panel) do
			clock.Text = Locale.T("MISSIONS_NEXT", { time = span(state.Left - (os.clock() - (state.At or os.clock()))) })
			task.wait(TICK)
		end
	end)
	return card
end

-- o prêmio de um dia, em desenhos: { { Icon, Money } | { Icon, Text } }
local function gifts(gift: MissionRules.Gift): { { Icon: string, Text: string, Money: boolean } }
	local list = {}
	if gift.Money > 0 then
		table.insert(list, { Icon = "malote", Text = PrizeWords.Money(gift.Money), Money = true })
	end
	for _, item in { { "Banana", "casca_banana" }, { "Smoke", "fumaca" }, { "Parts", Bits.Icon("pecas", "pecas") } } do
		local n = (gift :: any)[item[1]]
		if n > 0 then
			table.insert(list, { Icon = item[2], Text = "x" .. n, Money = false })
		end
	end
	if gift.Decoder then
		local id = "decod_" .. string.lower(gift.Decoder)
		table.insert(list, { Icon = Bits.Icon(id, id), Text = UI.upper(Locale.T("HUD_DEC_" .. gift.Decoder)), Money = false })
	end
	return list
end

-- o carimbo de borracha: a cara do ladrão num anel de tinta e PEGO! por cima do pé dele, cada um torto do seu jeito
local function stamp(parent: Instance, day: number, center: UDim2, size: number)
	local mark = UI.create("Frame", { Name = "Stamp", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size, size), Rotation = ({ -12, 9, -7, 12, -9, 8, -10 })[day], BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	UI.create("Frame", { Name = "Ring", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -10, 1, -10), BackgroundTransparency = 1, Skin = false, Parent = mark }, { UI.corner(999), UI.border(INK_RED, 5) })
	PanelKit.Sticker(mark, "Face", "cara_3", UDim2.fromScale(0.5, 0.4), size * 0.68, 2)
	local band = UI.create("Frame", { Name = "Band", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(size * 1.16, size * 0.34), BackgroundColor3 = C.White, Skin = false, ZIndex = 3, Parent = mark }, { UI.corner(10), UI.border(INK_RED, 5) })
	UI.label({ Name = "Got", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -16, 0.8, 0), Text = Locale.T("CARD_TAKEN"), Font = UI.TitleFont, TextColor3 = INK_RED, StrokeThickness = 0, ZIndex = 4, Parent = band })
end

-- uma folhinha da fila dos dias: a de hoje é dourada e, se ainda dá para pegar, é o botão (Word = o texto dele); a que já foi leva o certo; a última é
-- a do prêmio maior. Stamp = no cartão de 7 dias: a que já foi é papel, com o carimbo de borracha
type LeafOptions = { Word: string?, Press: (() -> ())?, Stamp: boolean? }
local function leaf(parent: Instance, day: MissionRules.WeekDay, box: Box, o: LeafOptions): GuiObject
	local w, h, word = box.W, box.H, o.Word
	local taken, open = day.State == "taken", day.State == "today"
	local card = Toy.Card(parent, { Name = "Day" .. day.Day, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(w, h), ZIndex = if day.Lit then 6 else 4 }, if taken then (if o.Stamp then C.Paper else "Noite") elseif open then "Lendario" elseif day.Last then "Epico" else "Raro", if open then o.Press else nil)
	for i = 0, 1 do -- as argolas da folhinha
		UI.create("Frame", { Name = "Ring", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, (i - 0.5) * math.min(w * 0.62, 110), 0, -2), Size = UDim2.fromOffset(10, 20), BackgroundColor3 = C.Paper, Skin = false, ZIndex = 7, Parent = card }, { UI.corner(99), UI.border(C.Ink, 3) })
	end
	local head = 28
	shade(card, "Head", { X = 6, Y = 10, W = w - 12, H = head })
	local label = if day.Lit then Locale.T("CARD_TODAY") elseif day.Tomorrow then Locale.T("TOMORROW_TITLE") else Locale.T("BACK_DAY") .. " " .. day.Day
	Bits.Text(card, "Label", UI.upper(label), Bits.Small + 1, { 3, 11, w - 6, head }, { TextXAlignment = CENTER, TextColor3 = if day.Lit then C.Action else C.White })
	if day.Lit then
		halo(card)
	end
	if taken then -- só a marca, sem o prêmio aparecendo por trás dela
		local middle, high = UDim2.fromOffset(w / 2, (h + head) / 2), h - head - 20
		if o.Stamp then
			stamp(card, day.Day, middle, math.min(high + 12, w * 0.6))
		else
			Bits.Check(card, middle, math.min(48, high * 0.8), 5)
		end
		return card
	end
	-- a figura do que não é dinheiro; a do dinheiro só quando é só ele, ou no último dia, que mostra tudo
	local list = gifts(day.Gift)
	local shown = {}
	for _, item in list do
		if not item.Money or #list == 1 or day.Last then
			table.insert(shown, item)
		end
	end
	local line = 28
	local act = if open and word then 38 else 0 -- com o botão, a figura fica de um lado e o resto do outro
	local area = if act > 0 then { X = 8, Y = head + 10, W = w * 0.42, H = h - head - 20 } else { X = 8, Y = head + 10, W = w - 16, H = h - head - 20 - line }
	local slot = area.W / #shown
	local size = math.min(area.H, slot * 1.1)
	for i, item in shown do
		local x, y = area.X + slot * (i - 0.5), area.Y + area.H / 2
		-- a quantidade: na folhinha estreita, do lado da figura; na de hoje, no pé dela
		local count = not item.Money and #shown < #list and item.Text ~= "x1" and string.sub(item.Text, 1, 1) == "x"
		local aside = if count and act == 0 and #shown == 1 then Bits.Wide(item.Text, Bits.Small + 2) else 0
		x -= aside / 2
		PanelKit.Sticker(card, "Icon" .. i, item.Icon, UDim2.fromOffset(x, y), size, 3)
		if count then
			Bits.Text(card, "Count" .. i, item.Text, Bits.Small + 2, if aside > 0 then { x + size / 2 - 1, y - 12, 60, 24 } else { x - size * 0.06, y + size / 2 - 24, 60, 24 }, { StrokeThickness = 4, ZIndex = 5 })
		end
	end
	local price = { TextXAlignment = CENTER, TextColor3 = if list[1].Money then C.Gain else C.White, StrokeThickness = 4 }
	if act > 0 then
		local x = area.X + area.W + 4
		Bits.Text(card, "Amount", list[1].Text, line, { x, head + 12, w - x - 10, line }, price)
		local button = Toy.Card(card, { Name = "Act", Position = UDim2.fromOffset(x, h - 8 - act), Size = UDim2.fromOffset(w - x - 12, act), Radius = 12, ZIndex = 4 }, "Dinheiro")
		Bits.Text(button, "Text", word :: string, act * 0.62, { 4, 0, w - x - 20, act - 5 }, { TextXAlignment = CENTER })
	else
		local each = #shown > 1 -- no último dia, cada figura com a palavra dela embaixo; onde não cabe, só o dinheiro
		for _, item in shown do
			each = each and Bits.Wide(item.Text, line - 3) <= slot
		end
		for i, item in if each then shown else { list[1] } do
			local x, wide = if each then area.X + slot * (i - 1) - 3 else 6, if each then slot + 6 else w - 12
			Bits.Text(card, if i == 1 then "Amount" else "Amount" .. i, item.Text, line - 3, { x, h - 10 - line, wide, line }, { TextXAlignment = CENTER, TextColor3 = if item.Money then C.Gain else C.White, StrokeThickness = 4 })
		end
	end
	return card
end

-- a fila dos dias. Devolve as folhinhas e a altura dela
local function week(open: any, parent: Instance, state: any, wide: number, flat: boolean, act: (number | string) -> ()): ({ GuiObject }, number)
	local days = MissionRules.Week(M, Config.Natal, state.Days, state.Natal, Formulas.FarmIncome(state.Farm or 1))
	if not days then
		return {}, 0
	end
	local row = UI.create("Frame", { Name = "Days", BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	local walk = MissionBoard.Noel
	local word, press = Locale.T("MISSION_TAKE"), function()
		act("Card")
	end
	if days.Noel then -- o presente do Natal é entregue na praça: o botão leva até ele
		word, press = Locale.T("MISSION_NOEL"), function()
			open.Close();
			(walk :: () -> ())()
		end
	end
	local reachable = not days.Noel or walk ~= nil
	local gap, h, from, top = S.DayGap, S.Days, 0, 0
	if days.Noel and flat then -- de quem são: a cara dele sai um pouco da fila
		PanelKit.Sticker(row, "Noel", "noel", UDim2.fromOffset(58, h / 2 - 2), 126, 5, -6)
		Bits.Text(row, "Whose", Locale.T("TOMORROW_GIFT_Natal"), 27, { 122, 0, 104, h }, { Lines = 3 })
		from = 236
	elseif days.Noel then
		Bits.Line(row, "Whose", "noel", Locale.T("TOMORROW_GIFT_Natal"), 28, 2, 18, 5)
		top = 44
	end
	local tiles = {}
	local lines = { days.List }
	if not flat and #days.List > 3 then -- em pé, duas filas
		local half = math.ceil(#days.List / 2)
		lines = { table.move(days.List, 1, half, 1, {}), table.move(days.List, half + 1, #days.List, 1, {}) }
	end
	for r, list in lines do
		local function weight(day: MissionRules.WeekDay): number
			return if day.State == "today" and reachable then S.DayOpen elseif day.Last then S.DayLast else 1
		end
		local total = 0
		for _, day in list do
			total += weight(day)
		end
		local unit = (wide - from - gap * (#list - 1)) / total
		local x = from
		for _, day in list do
			local w = unit * weight(day)
			table.insert(tiles, leaf(row, day, { X = x, Y = top + (r - 1) * (h + gap + 8), W = w, H = h }, if reachable then { Word = word, Press = press } else {}))
			x += w + gap
		end
	end
	local tall = top + #lines * h + (#lines - 1) * (gap + 8)
	row.Size = UDim2.fromOffset(wide, tall)
	return tiles, tall
end

-- a faixa do amanhã (Tomorrow) fica pendurada no pé da janela, por fora, onde sobra tela embaixo dela (tablet, celular em pé). No celular deitado não
-- sobra, e quem conta o amanhã é a folhinha dele
local function tomorrow(open: any, flat: boolean): Instance?
	local hang, T = MissionBoard.Foot, Config.UI.Tomorrow.Strip
	local drop = 6 -- ela desce um pouco mais, para não tapar o contorno da folhinha de hoje
	local under = (UI.viewport().Y / UI.currentScale() - open.Panel.Size.Y.Offset) / 2 - Config.UI.Panel.Low - drop
	if not hang or (if flat then T.H else T.HTall) - T.Over > under then
		return nil
	end
	local ok, made = pcall(hang, open.Panel, not flat)
	if not ok then
		warn("[MissionBoard] a faixa do amanhã falhou:", made)
	elseif made then
		made.Position += UDim2.fromOffset(0, drop)
	end
	return if ok then made else nil
end

local current: Frame? = nil -- a página que está na tela

function MissionBoard.Mount(open: any, state: any, act: (number | string) -> ())
	local first = open.Seen == nil -- só na primeira vez os cartões entram em fila: o State refaz a página a toda hora
	local seen = open.Seen or {} -- o que já estava pago da última vez: o certo só cai no que acabou de ser pago
	open.Seen = seen
	local sheet = UI.create("Frame", { Name = "Missions", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	current = sheet
	local hung: Instance? = nil
	local function drop()
		if hung then
			hung:Destroy()
			hung = nil
		end
	end
	sheet.Destroying:Once(drop)
	local function draw()
		sheet:ClearAllChildren()
		drop()
		local w, h = open.Room()
		local flat, gap = w > h, S.Gap -- a tela deitada: os cartões lado a lado
		local bottom = h
		hung = tomorrow(open, flat)
		if hung then
			bottom -= 6 -- (ela sobe um pouco na moldura)
		end
		local days, tall = week(open, sheet, state, w, flat, act)
		if tall > 0 then
			bottom -= tall;
			(sheet:FindFirstChild("Days") :: Frame).Position = UDim2.fromOffset(0, bottom)
			bottom -= gap + 8 -- (as argolas passam da folhinha)
		end
		local cards = {}
		local count = #state.List
		local kitW, kitH = if flat then S.Kit else w, if flat then bottom - 6 else S.KitTall
		local nw = if flat then math.floor((w - kitW - gap * count) / count) else w
		local nh = if flat then kitH else math.floor((bottom - 6 - kitH - gap * count) / count)
		for i, m in state.List do
			table.insert(cards, mission(sheet, i, m, { X = if flat then (i - 1) * (nw + gap) else 0, Y = 6 + (if flat then 0 else (i - 1) * (nh + gap)), W = nw, H = nh }, flat, m.Paid and seen[i] == false, function()
				act(i)
			end))
			seen[i] = m.Paid
		end
		table.insert(cards, kit(open, sheet, state, { X = w - kitW, Y = 6 + (if flat then 0 else count * (nh + gap)), W = kitW, H = kitH }, flat, state.Kit == "paid" and seen.Kit == false, function()
			act("Kit")
		end))
		seen.Kit = state.Kit == "paid"
		if first then
			UI.queue(table.move(days, 1, #days, #cards + 1, cards))
			first = false
		end
	end
	draw()
	follow(open, sheet, draw)
end

-- o servidor pagou: as moedas saem do cartão até o dinheiro da pessoa
function MissionBoard.Paid(which: number | string)
	local card = current and current.Parent and current:FindFirstChild(if type(which) == "number" then "Mission" .. which else tostring(which))
	if card and which ~= "Kit" then
		Toy.Coins(card :: GuiObject)
	end
end

---------------------------------------------------------------------
-- O aviso no alto: a missão que ficou pronta, ou o prêmio que ficou guardado
---------------------------------------------------------------------
function MissionBoard.Notice(host: GuiObject, order: number, notice: any): TextButton
	local N = S.Notice
	local card = UI.create("TextButton", { Name = "MissionCall", LayoutOrder = order, Text = "", AutoButtonColor = false, Selectable = false, Skin = false, Size = UDim2.fromOffset(N.W, N.H), Parent = host })
	Toy.Plate(card, C.Buy, 0.62)
	local size = N.H - 2 * N.Pad
	local face = UI.create("Frame", { Name = "Face", Position = UDim2.fromOffset(N.Pad + 4, N.Pad), Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = 2, Parent = card })
	if notice.Mission then
		art(face, notice.Mission, size * 1.1, size * 1.06)
	else
		PanelKit.Sticker(face, "Icon", notice.Icon, UDim2.fromScale(0.5, 0.5), size, 5)
	end
	local x = size + 2 * N.Pad + 8
	UI.label({ Name = "Title", Position = UDim2.fromOffset(x, 11), Size = UDim2.new(1, -x - 16, 0, 35), Text = notice.Title, Font = UI.TitleFont, TextColor3 = C.Buy, StrokeThickness = 3, TextXAlignment = LEFT, ZIndex = 2, Parent = card })
	local items = notice.Items or {}
	local long = N.W - x - 16
	if #items > 0 then
		long = TextService:GetTextSize(notice.Text, 27, UI.NumberFont, Vector2.new(4000, 400)).X + 4
	end
	words(card, "Text", notice.Text, 27, { X = x, Y = 45, W = long, H = 30 }, { TextXAlignment = LEFT, ZIndex = 2 })
	local at = x + long + 6
	for i, item in items do
		local amount = PrizeWords.Amount(item)
		local wide = TextService:GetTextSize(amount, 27, UI.NumberFont, Vector2.new(4000, 400)).X + 4
		if item.Kind ~= "Money" then
			PanelKit.Sticker(card, "Item" .. i, item.Icon, UDim2.fromOffset(at + 17, 60), 34, 2)
			at += 36
		end
		words(card, "Amount" .. i, amount, 27, { X = at, Y = 45, W = wide, H = 30 }, { TextXAlignment = LEFT, ZIndex = 2 })
		at += wide + 8
	end
	card.Size = UDim2.fromOffset(math.max(N.W, at + N.Pad), N.H) -- com três prêmios ele cresce para os dois lados
	UI.popIn(card)
	local gone = false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(function()
		if not gone and notice.Press then
			notice.Press()
		end
		close()
	end)
	task.delay(N.Life, close)
	return card
end

---------------------------------------------------------------------
-- O cartão de 7 dias
---------------------------------------------------------------------

function MissionBoard.Card(state: any, take: () -> (), name: string?): any
	local K = S.Card
	local open: any
	local asked, got = false, false
	local function claim()
		if not asked then
			asked = true
			take()
		end
	end
	open = PanelKit.Shell({ Name = "DayCard", Width = K.W, Height = K.H, TallHeight = K.TallH, Title = name or Locale.T("CARD_TITLE"), OnClose = claim }) -- fechar também pega: nada fica para trás
	local sheet = UI.create("Frame", { Name = "Days", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	local function draw(): { GuiObject }
		sheet:ClearAllChildren()
		local w, h = open.Room()
		local flat, gap = w > h, K.Gap
		local cols, rows = if flat then 4 else 3, if flat then 2 else 3
		local foot = if flat then K.Foot else K.FootTall
		local tw, th = (w - gap * (cols - 1)) / cols, (h - foot - 12 - (gap + 8) * rows) / rows
		local days = MissionRules.Week(M, Config.Natal, { Stamp = state.Stamp + (if got then 1 else 0), Open = not got }, nil, state.Income) :: MissionRules.Week
		local tiles = {}
		for i, day in days.List do
			local col, row = (i - 1) % cols, (i - 1) // cols
			local x = col * (tw + gap)
			tiles[i] = leaf(sheet, day, { X = x, Y = 12 + row * (th + gap + 8), W = if day.Last then w - x else tw, H = th }, { Press = claim, Stamp = true }) -- o sétimo dia enche o resto da fila
		end
		local y = h - foot
		local text = Locale.T(if got then "CARD_DONE" else "CARD_KEEP")
		local room = if flat then { 4, y, w - (if got then 8 else K.Take + 30), foot } else { 0, y, w, if got then foot else foot - S.Take - 12 }
		Bits.Text(sheet, "Keep", text, 28, room, { Font = UI.NumberFont, Lines = 2, TextXAlignment = if flat and not got then LEFT else CENTER })
		if not got then
			grab(sheet, if flat then { X = w - K.Take, Y = y + (foot - S.Take) / 2, W = K.Take, H = S.Take } else { X = (w - K.Take) / 2, Y = h - S.Take, W = K.Take, H = S.Take }, "CARD_TAKE", claim)
		end
		return tiles
	end
	UI.queue(draw())
	follow(open, sheet, draw)
	-- o servidor confirmou: o carimbo cai no dia de hoje, e o cartão fecha sozinho
	function open.Stamped()
		if got or sheet.Parent == nil then
			return
		end
		got = true
		draw()
		local tile = sheet:FindFirstChild("Day" .. state.Stamp + 1)
		local mark = tile and tile:FindFirstChild("Stamp")
		if mark then
			slam(mark :: GuiObject)
		end
		task.delay(K.Stay, open.Close)
	end
	return open
end

return MissionBoard
