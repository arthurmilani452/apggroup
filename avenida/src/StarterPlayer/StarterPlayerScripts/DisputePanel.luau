--[[
	DisputePanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a janela DISPUTA, o placar do servidor em três cartões (Config.DisputePanel).
	COROA: com quem ela está, há quanto tempo e como tomar; o botão IR ATÉ LÁ liga a rota até a casa. MÁQUINA e ESTEIRA: quem está em primeiro, em que lugar
	eu estou, quanto falta para alcançar quem está logo na frente e em que nível eu passo (as contas e as frases vêm do Shared/DisputeRules.Card).
	Só mostra: quem decide é o servidor (Game/Crown), que escreve nos atributos de ReplicatedStorage.Dispute. Nada aqui se compra.
	  DisputePanel.Open()    abre (o ladrilho DISPUTA do MENU); DisputePanel.Close(), DisputePanel.IsOpen()
	A rota é "Crown<terreno>" (RouteGuide e Wayfinder): a coroa voou para outra casa, a rota vai junto; chegou na minha, a rota se apaga.
]]

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("DisputeRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local DisputePanel = {}

local C = UI.Colors
local D = Config.DisputePanel
local MIDDLE = Vector2.new(0.5, 0.5)
local LEAD, FACE, BUTTON, PAD = 92, 70, 66, 14 -- a tira de quem está na frente, a carinha, o botão e a folga da beira do cartão
local SHOW, LETTER, ROW = 196, 24, 28 -- a altura do lugar do desenho; a letra das frases e a altura de cada linha delas
local NIGHT, SUN = Color3.fromHex("#181E3E"), Color3.fromHex("#FFE27A") -- o fundo do meu lugar, e a letra do conselho
local SOFT = Color3.fromHex("#5A5280") -- a letra pequena em cima do papel

type Look = {
	Id: number?, Name: string?, Value: string?, -- quem está na frente
	Head: string?, Count: string?, Fill: number, Line: string?, Tip: string?, -- eu
	Go: boolean?, Going: boolean?, -- o botão da coroa
}
type Cell = { Card: any, Place: (number, number, number, number, boolean) -> (), Paint: (Look) -> () }

local player = Players.LocalPlayer
local shell: PanelKit.PanelShell? = nil
local cells: { [string]: Cell } = {}
local following = false

---------------------------------------------------------------------
-- O que o servidor escreveu
---------------------------------------------------------------------

local function board(): Instance?
	return ReplicatedStorage:FindFirstChild("Dispute")
end

local function number(name: string): number
	local folder = board()
	return if folder then tonumber(folder:GetAttribute(name)) or 0 else 0
end

local function rows(): { Rules.Row }
	local folder = board()
	local text = folder and folder:GetAttribute("Rows")
	local ok, list = pcall(HttpService.JSONDecode, HttpService, if type(text) == "string" then text else "[]")
	return Rules.Clean(if ok then list else nil)
end

local function crownIsMine(): boolean
	return number("Crown") > 0 and number("CrownUser") == player.UserId
end

local function inMyGang(id: number): boolean
	local gang, other = player:GetAttribute("Gang"), Players:GetPlayerByUserId(id)
	return gang ~= nil and other ~= nil and other:GetAttribute("Gang") == gang
end

---------------------------------------------------------------------
-- O que cada cartão diz
---------------------------------------------------------------------

local function amount(kind: string, n: number): string
	return if kind == "Farm" then PanelKit.Money(n) .. "/s" else Locale.T("TREADMILL_SPEED", { speed = Format.Digits(n, if Locale.Language() == "pt" then "." else ",") })
end

local function say(kind: string, words: Rules.Words?): string?
	if not words then
		return nil
	end
	local args = table.clone(words.Args)
	if args.n and not args.of then -- quanto falta: em dinheiro por segundo ou em km/h (com `of`, é o lugar)
		args.n = amount(kind, args.n)
	end
	return Locale.T(words.Key, args)
end

local function rankLook(kind: string, list: { Rules.Row }): Look
	local card = Rules.Card(list, kind, player.UserId, if number("Shoe") > 0 then number("ShoeUser") else nil)
	local first = card.First
	local look: Look = {
		Id = if first then first.Id else nil, Name = if first then first.Name else nil, Value = if first then amount(kind, card.Value) else nil,
		Head = say(kind, card.Head), Count = if card.Mine then amount(kind, card.Mine) else nil, Fill = card.Fill, Line = say(kind, card.Line), Tip = say(kind, card.Tip),
	}
	if not look.Line then
		look.Line, look.Tip = look.Tip, nil
	end
	return look
end

local function held(now: number): string
	local minutes = (now - number("CrownAt")) // 60
	if number("CrownAt") <= 0 or minutes < 1 then
		return Locale.T("DISPUTE_HELD_NOW")
	elseif minutes < 60 then
		return Locale.T("DISPUTE_HELD", { n = minutes })
	end
	return Locale.T("DISPUTE_HELD_HOURS", { n = minutes // 60 })
end

local function crownLook(): Look
	local folder, plot, id, now = board(), number("Crown"), number("CrownUser"), Workspace:GetServerTimeNow()
	if plot <= 0 then
		return { Fill = 0, Line = Locale.T("DISPUTE_CROWN_NONE") }
	end
	local look: Look = { Id = id, Name = tostring(folder and folder:GetAttribute("CrownName") or ""), Value = held(now), Fill = 0 }
	if crownIsMine() then
		local gold = number("CrownGold") - now
		look.Head, look.Tip = Locale.T("CROWN_MINE"), Locale.T("DISPUTE_GUARD")
		if gold > 0 then
			look.Count, look.Fill = Locale.T("DISPUTE_GOLD", { time = Locale.Time(gold) }), math.clamp(gold / Config.Crown.Gold, 0, 1)
		else
			look.Line = Locale.T("CROWN_MINE_WHY")
		end
	elseif inMyGang(id) then
		look.Line = Locale.T("DISPUTE_GANG")
	else
		local rest = number("CrownRest") - now
		look.Go, look.Going = true, RouteGuide.Marked() == "Crown" .. plot
		look.Line = if rest > 0 then Locale.T("DISPUTE_REST", { time = Locale.Time(rest) }) else Locale.T("DISPUTE_HOW")
	end
	return look
end

---------------------------------------------------------------------
-- Um cartão
---------------------------------------------------------------------

local function picture(names: { string }): string
	for _, name in names do
		if (AssetIds[name] or "") ~= "" then
			return name
		end
	end
	return names[#names]
end

-- um texto que pode ocupar mais de uma linha: a letra para num tamanho só, para uma frase curta não ficar maior que as outras
local function phrase(host: Instance, name: string, color: Color3): TextLabel
	local label = UI.label({ Name = name, TextWrapped = true, TextColor3 = color, StrokeThickness = 2.5, Text = "", ZIndex = 6, Parent = host })
	UI.create("UITextSizeConstraint", { Name = "Most", MaxTextSize = LETTER, Parent = label })
	return label
end

local function build(host: Frame, spec: any, order: number, onGo: ((TextButton) -> ())?): Cell
	local color = if spec.Bar then Color3.fromHex(spec.Bar) else C.Gold
	local card = Toy.Card(host, { Name = spec.Id, LayoutOrder = order, ZIndex = 2 }, spec.Tone)
	Toy.Rays(card, 0.3)
	Toy.Dots(card, 96, 0.14)
	local pic = Toy.Image(card, "Pic", picture(spec.Pics), { AnchorPoint = MIDDLE, ScaleType = Enum.ScaleType.Fit, ZIndex = 3 })
	local title = Toy.Title(card, UI.upper(Locale.T(spec.Title)), { Name = "Title", AnchorPoint = Vector2.new(0.5, 0), StrokeThickness = 5, ZIndex = 5 })

	-- quem está na frente: a carinha, o nome e o número, num papel
	local lead = Toy.Card(card, { Name = "Lead", Radius = 18, Edge = 4, ZIndex = 4 }, C.Paper)
	local spot = UI.create("Frame", { Name = "Spot", Position = UDim2.fromOffset(9, (LEAD - FACE) / 2 - 2), Size = UDim2.fromOffset(FACE, FACE), BackgroundTransparency = 1, ZIndex = 5, Parent = lead })
	local medal = if spec.Id ~= "Crown" then PanelKit.Sticker(lead, "Medal", "medalha_1", UDim2.fromOffset(FACE + 5, LEAD - 24), 44, 9, 6) else nil
	local left = FACE + (if medal then 30 else 20)
	local name = UI.label({ Name = "Name", Position = UDim2.fromOffset(left, 11), Size = UDim2.new(1, -left - 10, 0, 30), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = SOFT, StrokeThickness = 0, Text = "", ZIndex = 5, Parent = lead })
	local value = UI.label({ Name = "Value", Position = UDim2.fromOffset(left, 42), Size = UDim2.new(1, -left - 10, 0, if medal then 38 else 30), Font = UI.NumberFont, TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = C.Ink, StrokeThickness = 0, Text = "", ZIndex = 5, Parent = lead })

	-- eu: o meu lugar, a barra (quanto eu já tenho do que o da frente tem), quanto falta e como passar
	local me = UI.create("Frame", { Name = "Me", BackgroundColor3 = NIGHT, BackgroundTransparency = 0.08, Skin = false, ZIndex = 4, Parent = card }, { UI.corner(18), UI.border(C.Ink, 4) })
	local head = Toy.Title(me, "", { Name = "Head", Position = UDim2.fromOffset(10, 9), Size = UDim2.new(1, -20, 0, 30), StrokeThickness = 3.5, ZIndex = 6 })
	local tube, fill, count = Toy.Tube(me, { Name = "Tube", Position = UDim2.fromOffset(12, 45), Size = UDim2.new(1, -24, 0, 36), ZIndex = 5 }, color, "")
	local label = count :: TextLabel
	label.Name = "Count"
	local line, tip = phrase(me, "Line", C.White), phrase(me, "Tip", SUN)

	local button: TextButton?, word: TextLabel? = nil, nil
	if onGo then
		button, word = UI.button({ Name = "Primary", Size = UDim2.fromOffset(10, BUTTON), BackgroundColor3 = C.Blue, ZIndex = 5, Parent = card }, Locale.T("DISPUTE_GO"), function()
			onGo(button :: TextButton)
		end)
	end

	local shown: number? = nil -- de quem é a carinha
	local full = false
	local at = { X = 0, Y = 0, W = 0, H = 0 } -- onde fica o meu lugar, com o botão embaixo dele
	-- as linhas do meu lugar, de cima para baixo: o que não há o que dizer sai, e o resto sobe
	local function stack(go: boolean)
		local up = if lead.Visible then 0 else LEAD + 12 -- sem ninguém na frente, o meu lugar sobe para o dele
		local high = at.H + up - (if go then BUTTON + 12 else 0)
		me.Position, me.Size = UDim2.fromOffset(at.X, at.Y - up), UDim2.fromOffset(at.W, high)
		if button then
			button.Position, button.Size = UDim2.fromOffset(at.X, at.Y + at.H - BUTTON), UDim2.fromOffset(at.W, BUTTON)
		end
		local y = 9
		if head.Visible then
			y += 36
		end
		tube.Position = UDim2.fromOffset(12, y)
		if tube.Visible then
			y += 41
		end
		-- as frases, com a mesma letra: cada uma na altura das linhas que ocupa, e as duas juntas no meio do que sobrou
		local texts, total = {}, 0
		for _, one in { line, tip } do
			if one.Visible then
				local wide = TextService:GetTextSize(one.Text, LETTER, UI.Font, Vector2.new(4000, 400)).X
				local lines = math.max(1, math.ceil(wide * 1.08 / math.max(1, at.W - 24)))
				total += lines
				table.insert(texts, { Label = one, Lines = lines })
			end
		end
		local room = high - y - 8
		local each = math.min(ROW, room / math.max(1, total))
		y += (room - each * total) / 2
		for _, one in texts do
			one.Label.Position, one.Label.Size = UDim2.fromOffset(12, y), UDim2.new(1, -24, 0, each * one.Lines)
			one.Label:SetAttribute("Lines", one.Lines);
			(one.Label:FindFirstChild("Most") :: UITextSizeConstraint).MaxTextSize = math.max(12, math.ceil(LETTER * UI.currentScale())) -- este limite é na tela: não acompanha a escala da janela
			y += each * one.Lines
		end
	end

	local cell: Cell
	cell = {
		Card = card,
		-- side = o desenho do lado do texto (no celular em pé); senão, em cima dele
		Place = function(x: number, y: number, w: number, h: number, side: boolean)
			card.Position, card.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
			local column = if side then 214 else w
			local top = if side then (h - 34) / 2 else SHOW / 2 - 4
			pic.Position, pic.Size = UDim2.fromOffset(column / 2, top), UDim2.fromOffset(spec.Side, spec.Side)
			title.Position, title.Size = UDim2.fromOffset(column / 2, top + SHOW / 2 - 14), UDim2.fromOffset(column - 20, 42)
			local from, down = if side then column else PAD, if side then PAD else top + SHOW / 2 + 38
			lead.Position, lead.Size = UDim2.fromOffset(from, down), UDim2.fromOffset(w - from - PAD, LEAD)
			at.X, at.Y, at.W = from, down + LEAD + 12, w - from - PAD
			at.H = h - at.Y - PAD - 2
			stack(button ~= nil and button.Visible)
		end,
		Paint = function(look: Look)
			if look.Id ~= shown then
				shown = look.Id
				spot:ClearAllChildren()
				if look.Id then
					PanelKit.Face(spot, look.Id, UDim2.new(), FACE, 6, 16)
				end
			end
			lead.Visible = look.Id ~= nil
			name.Text, value.Text = look.Name or "", look.Value or ""
			for one, text in { [head] = look.Head or "", [line] = look.Line or "", [tip] = look.Tip or "" } :: { [TextLabel]: string } do
				one.Text, one.Visible = text, text ~= ""
			end
			tube.Visible, label.Text = look.Count ~= nil, look.Count or ""
			fill(look.Fill, if look.Fill >= 1 then C.Gold else color, if full then 0.35 else 0.6)
			full = true
			if button and word then
				button.Visible = look.Go == true
				word.Text = Locale.T(if look.Going then "PHONE_STOP" else "DISPUTE_GO")
				button.BackgroundColor3 = if look.Going then C.Buy else C.Blue
			end
			me.Visible = head.Visible or tube.Visible or line.Visible or tip.Visible
			stack(look.Go == true)
		end,
	}
	return cell
end

---------------------------------------------------------------------
-- A janela
---------------------------------------------------------------------

local function paint(only: string?)
	if not shell then
		return
	end
	if cells.Crown then
		cells.Crown.Paint(crownLook())
	end
	if only then
		return
	end
	local list = rows()
	for _, kind in { "Farm", "Speed" } do
		if cells[kind] then
			cells[kind].Paint(rankLook(kind, list))
		end
	end
end

local function go(button: TextButton)
	local plot, mine = number("Crown"), shell
	local goal = "Crown" .. plot
	if plot <= 0 or crownIsMine() or not mine then
		return
	elseif RouteGuide.Marked() == goal then
		RouteGuide.Mark(nil)
		paint("Crown")
		return
	elseif not RouteGuide.Playing() then
		PanelKit.Toast("PHONE_TUTORIAL", "info")
		return
	end
	RouteGuide.Fly(RouteGuide.Icon(goal), button.AbsolutePosition, button.AbsoluteSize)
	RouteGuide.Mark(goal)
	mine.Close()
end

-- a coroa mudou de telhado: a rota até ela muda junto, com a janela aberta ou fechada
local function follow()
	local marked = RouteGuide.Marked()
	if marked and string.match(marked, "^Crown%d+$") then
		local plot = number("Crown")
		local goal = if plot > 0 and not crownIsMine() then "Crown" .. plot else nil
		if goal ~= marked then
			RouteGuide.Mark(goal)
		end
	end
end

function DisputePanel.IsOpen(): boolean
	return shell ~= nil
end

function DisputePanel.Close()
	if shell then
		shell.Close()
	end
end

function DisputePanel.Open()
	local folder = board()
	if shell then
		return
	elseif not folder then
		PanelKit.Toast("LOADING", "info")
		return
	end
	if not following then
		following = true
		folder:GetAttributeChangedSignal("CrownAt"):Connect(function() -- o último que o servidor escreve: os outros já chegaram
			follow()
			paint("Crown")
		end)
		for _, name in { "Rows", "ShoeAt" } do
			folder:GetAttributeChangedSignal(name):Connect(function()
				paint()
			end)
		end
	end
	local mine = PanelKit.Shell({
		Name = "DisputePanel", Width = D.W, Height = D.H, TallHeight = D.TallH, Title = Locale.T("DISPUTE_TITLE"),
		OnClose = function()
			shell = nil
			table.clear(cells)
		end,
	})
	shell = mine
	local cards: { GuiObject } = {}
	for i, spec in D.Cards do
		cells[spec.Id] = build(mine.Body, spec, i, if spec.Id == "Crown" then go else nil)
		table.insert(cards, cells[spec.Id].Card)
	end
	local function place()
		local w, h = mine.Room()
		local side = w < D.Narrow
		local cw = if side then w else (w - (#D.Cards - 1) * D.Gap) / #D.Cards
		local ch = if side then (h - (#D.Cards - 1) * D.Gap) / #D.Cards else h
		for i, spec in D.Cards do
			cells[spec.Id].Place(if side then 0 else (i - 1) * (cw + D.Gap), if side then (i - 1) * (ch + D.Gap) else 0, cw, ch, side)
		end
	end
	place()
	paint()
	mine.Fitted.Event:Connect(function()
		if shell == mine then
			place()
		end
	end)
	if not UI.lessMotion() then
		UI.queue(cards, 0.05)
	end
	task.spawn(function() -- os relógios da coroa
		while shell == mine do
			task.wait(1)
			if shell == mine then
				paint("Crown")
			end
		end
	end)
end

return DisputePanel
