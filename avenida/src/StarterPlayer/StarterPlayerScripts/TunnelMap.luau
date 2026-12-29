--[[
	TunnelMap (ModuleScript em StarterPlayer > StarterPlayerScripts): o mapa das linhas do Doutor Tatu (Config.Tunnel), um mapa de metrô pintado numa
	tábua: a casa, as paradas abertas na cor delas e, pontilhado, o pedaço que falta cavar, cada parada com o preço. Embaixo, duas placas: para onde ir
	agora e a próxima parada (quantos segundos ela poupa, o tempo da obra ou quanto falta juntar; com a obra andando, a barra do tempo).
	Só mostra: as paradas, a espera e os segundos vêm do State (Tunnel), e quem cobra e leva é o servidor.
	  TunnelMap.Open(snapshot, { Ride = fn(parada), Dig = fn(parada) -> deu certo?, Closed = fn(para viajar?) }, nova?)   nova = a que ficou pronta agora
	  TunnelMap.Update(snapshot)
	  TunnelMap.Shown() -> boolean / TunnelMap.Close()
	  TunnelMap.Lines(tábua, largura, altura, jeito) -> pontos, pontinhos     só a linha pintada
	  TunnelMap.Paper(lugar, largura, altura, abertas, cavando, nível) -> a folha     (nível = o da base dona do túnel) o mapa pregado na tábua da parede do salão (TunnelHole): sem letra miúda
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local Rules = require(Shared:WaitForChild("TunnelRules"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TunnelMap = {}

local C = UI.Colors
local T = Config.Tunnel
local LAST = Rules.Last
local INK, CREAM, GOLD, PAPER = Color3.fromHex("#2B2233"), Color3.fromHex("#FFF6DC"), Color3.fromHex("#FFCF3F"), Color3.fromHex("#FFE9BE")
local PLANK, SEAM = { Color3.fromHex("#B9773A"), Color3.fromHex("#C4853F"), Color3.fromHex("#AD6D34") }, Color3.fromHex("#6F4220")
local FADE = 1 -- a tela só chama de pronta um segundo depois: o relógio dela pode estar um tico adiantado
local DOTS = 9 -- os pontinhos de cada pedaço que falta cavar

-- em pixels da tela de referência (1280 x 720)
local K = {
	W = 1130, H = 616, TallH = 1400, NarrowW = 760, Gap = 12,
	Card = 172, Button = 74, Node = 70, Rim = 9, Side = 92, Line = 20, Dot = 11,
	Wide = { 0.585, 0.585, 0.415, 0.415, 0.585, 0.585, 0.415 }, -- a casa e as seis paradas, deitado: a altura de cada uma, em partes da tábua
	Tall = { 0.13, 0.13, 0.25, 0.25, 0.13, 0.13, 0.25 }, -- em pé: o quanto para a direita
}

type Acts = { Ride: (number) -> (), Dig: (number) -> boolean, Closed: (boolean) -> () }
export type Spot = { X: number, Y: number }
export type Way = { Open: number, Coming: number?, Tall: boolean?, Side: number, Edge: number, Line: number, Dot: number, Z: number, Ink: Color3?, Dots: number?, Swing: number? }
-- Side e Edge = a folga nas pontas; Ink = a cor dos pontinhos; Dots = quantos por pedaço; Swing = vezes o sobe e desce da linha

local latest: any = nil
local readyAt = 0 -- os.clock em que o carrinho já voltou
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

local function tone(stop: number): Color3
	return MalaModel.Color(Rules.Color[stop])
end

local function nameOf(stop: number): string
	return Locale.T("TUNNEL_STOP_" .. stop)
end

local function mine(): Rules.State
	return Rules.Clean(latest and latest.Tunnel)
end

local function priceOf(stop: number): number
	return Rules.Price(stop, LevelRules.Level(latest))
end

---------------------------------------------------------------------
-- A linha pintada
---------------------------------------------------------------------

local function round(parent: Instance, name: string, at: Spot, size: number, color: Color3, z: number, alpha: number?): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(at.X, at.Y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = color, BackgroundTransparency = alpha or 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }) })
end

local function stroke(parent: Instance, a: Spot, b: Spot, thick: number, color: Color3, z: number)
	local dx, dy = b.X - a.X, b.Y - a.Y
	UI.create("Frame", {
		Name = "Line", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset((a.X + b.X) / 2, (a.Y + b.Y) / 2), Size = UDim2.fromOffset(math.sqrt(dx * dx + dy * dy) + thick, thick),
		Rotation = math.deg(math.atan2(dy, dx)), BackgroundColor3 = color, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }) })
end

-- de uma parada à outra como nos mapas de metrô: reto, um pedaço a 45 graus, reto
local function path(a: Spot, b: Spot, tall: boolean): { Spot }
	local dx, dy = b.X - a.X, b.Y - a.Y
	if math.min(math.abs(dx), math.abs(dy)) < 1 then
		return { a, b }
	elseif tall then
		local straight = (math.abs(dy) - math.abs(dx)) / 2 * math.sign(dy)
		return { a, { X = a.X, Y = a.Y + straight }, { X = b.X, Y = b.Y - straight }, b }
	end
	local straight = (math.abs(dx) - math.abs(dy)) / 2 * math.sign(dx)
	return { a, { X = a.X + straight, Y = a.Y }, { X = b.X - straight, Y = b.Y }, b }
end

-- o ponto que fica na parte f (0 a 1) do caminho
local function along(points: { Spot }, f: number): Spot
	local total = 0
	for i = 2, #points do
		total += math.sqrt((points[i].X - points[i - 1].X) ^ 2 + (points[i].Y - points[i - 1].Y) ^ 2)
	end
	local left = total * f
	for i = 2, #points do
		local a, b = points[i - 1], points[i]
		local long = math.sqrt((b.X - a.X) ^ 2 + (b.Y - a.Y) ^ 2)
		if long >= left and long > 0 then
			return { X = a.X + (b.X - a.X) * left / long, Y = a.Y + (b.Y - a.Y) * left / long }
		end
		left -= long
	end
	return points[#points]
end

-- pinta a linha e devolve onde fica cada ponto (1 = a casa, 2 a 7 = as paradas) e os pontinhos do pedaço que se cava agora
function TunnelMap.Lines(board: Instance, w: number, h: number, way: Way): ({ Spot }, { Frame })
	local spots: { Spot }, dots: { Frame } = {}, {}
	for i = 1, LAST + 1 do
		local u = (i - 1) / LAST
		spots[i] = if way.Tall then { X = w * K.Tall[i], Y = way.Edge + u * (h - 2 * way.Edge) } else { X = way.Side + u * (w - 2 * way.Side), Y = h * (0.5 + (K.Wide[i] - 0.5) * (way.Swing or 1)) }
	end
	for pass = 1, 3 do -- por baixo o contorno, no meio a beirada clara e por cima a tinta: assim as quinas emendam
		for i = 1, way.Open do
			local points = path(spots[i], spots[i + 1], way.Tall == true)
			for k = 2, #points do
				stroke(board, points[k - 1], points[k], way.Line * ({ 1.72, 1.44, 1 })[pass], if pass == 1 then INK elseif pass == 2 then CREAM else tone(i), way.Z + pass - 1)
			end
		end
	end
	for i = way.Open + 1, LAST do
		local points = path(spots[i], spots[i + 1], way.Tall == true)
		local many = way.Dots or DOTS
		for n = 1, many do
			local dot = round(board, "Dot", along(points, n / (many + 1)), way.Dot, way.Ink or CREAM, way.Z + 1, if i == way.Coming then 0.2 else 0.62)
			if i == way.Coming then
				table.insert(dots, dot)
			end
		end
	end
	return spots, dots
end

---------------------------------------------------------------------
-- O painel
---------------------------------------------------------------------

function TunnelMap.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		readyAt = os.clock() + (snapshot.Tunnel and tonumber(snapshot.Tunnel.Wait) or 0)
		if shell and repaint then
			repaint()
		end
	end
end

function TunnelMap.Shown(): boolean
	return shell ~= nil
end

function TunnelMap.Close()
	if shell then
		shell.Close()
	end
end

-- letra no papel das placas: escura, ou na cor da parada com o contorno
local function say(parent: Instance, name: string, text: string, at: UDim2, size: UDim2, color: Color3?): TextLabel
	local label = UI.create("TextLabel", {
		Name = name, Position = at, Size = size, BackgroundTransparency = 1, Font = if color then UI.TitleFont else UI.Font, Text = text, TextColor3 = color or INK, TextScaled = true, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 7, Parent = parent,
	})
	if color then
		UI.level(label)
		UI.create("UIStroke", { Color = INK, Thickness = 2.5, LineJoinMode = Enum.LineJoinMode.Round, Parent = label })
	end
	return label
end

-- a folha da tábua do salão, para ler do meio da sala: quantas paradas já existem, a linha e, embaixo, a próxima parada com o preço
function TunnelMap.Paper(parent: Instance, w: number, h: number, open: number, digging: boolean, level: number): Frame
	local full = open >= LAST
	local head, foot = math.floor(h * 0.23), math.floor(h * 0.25)
	local sheet = UI.create("Frame", { Name = "Paper", Size = UDim2.fromOffset(w, h), BackgroundColor3 = PAPER, Skin = false, Parent = parent }, { UI.corner(10) })
	say(sheet, "Title", Locale.T("TUNNEL_TITLE"), UDim2.fromOffset(16, head * 0.24), UDim2.fromOffset(w - 124, head * 0.7)).Font = UI.TitleFont
	local function plate(name: string, x: number, y: number, wide: number, high: number, color: Color3, text: string, ink: Color3)
		local frame = UI.create("Frame", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(wide, high), BackgroundColor3 = color, Skin = false, ZIndex = 6, Parent = sheet }, { UI.corner(high / 2) })
		local label = say(frame, "Text", text, UDim2.new(0, 12, 0.12, 0), UDim2.new(1, -24, 0.76, 0))
		label.Font, label.TextColor3, label.TextXAlignment = UI.TitleFont, ink, Enum.TextXAlignment.Center
	end
	plate("Count", w - 94, head * 0.2, 82, head * 0.76, if full then GOLD else INK, open .. "/" .. LAST, if full then INK else CREAM)
	local area = UI.create("Frame", { Name = "Area", Position = UDim2.fromOffset(0, head), Size = UDim2.fromOffset(w, h - head - foot), BackgroundTransparency = 1, Parent = sheet })
	local spots = TunnelMap.Lines(area, w, h - head - foot, { Open = open, Side = 40, Edge = 0, Line = 13, Dot = 7, Z = 2, Ink = INK, Dots = 3, Swing = 1.9 })
	for stop = 1, LAST do
		local at, ready = spots[stop + 1], stop <= open
		round(area, "Edge", at, if ready then 38 else 28, INK, 6, if stop <= open + 1 then 0 else 0.4)
		round(area, "Ring", at, if ready then 32 else 21, if ready then tone(stop) else PAPER, 6)
		if ready then
			round(area, "Hole", at, 14, CREAM, 6)
		elseif stop == open + 1 then -- a próxima já mostra a cor dela
			round(area, "Coming", at, 13, tone(stop), 6)
		end
	end
	PanelKit.Sticker(area, "Home", "kit_i_casa", UDim2.fromOffset(spots[1].X, spots[1].Y - 6), 62, 8, -4)
	if full then
		plate("Next", 14, h - foot + 2, w - 28, foot - 13, GOLD, Locale.T("TUNNEL_FULL"), INK)
	else
		plate("Next", 14, h - foot + 2, w - 28, foot - 13, tone(open + 1), if digging then Locale.T("TUNNEL_BUSY") .. ": " .. nameOf(open + 1) else nameOf(open + 1) .. "  " .. PanelKit.Money(Rules.Price(open + 1, level)), INK)
	end
	return sheet
end

-- as tábuas pregadas
local function planks(board: Frame, w: number, h: number, count: number)
	for i = 1, count do
		UI.create("Frame", { Name = "Plank", Position = UDim2.new(0, 0, (i - 1) / count, 0), Size = UDim2.fromScale(1, 1 / count), BackgroundColor3 = PLANK[i % 3 + 1], Skin = false, ZIndex = 5, Parent = board }, { UI.corner(16) })
		for n = 0, 2 do -- os veios da madeira
			local y, x = (i - 1 + 0.24 + 0.27 * n) / count, (i * 0.37 + n * 0.29) % 0.6
			UI.create("Frame", { Name = "Grain", Position = UDim2.fromScale(x + 0.03, y), Size = UDim2.new(0.2 + 0.12 * ((i + n) % 3), 0, 0, 3), BackgroundColor3 = SEAM, BackgroundTransparency = 0.82, Skin = false, ZIndex = 5, Parent = board }, { UI.corner(3) })
		end
		if i > 1 then
			UI.create("Frame", { Name = "Seam", Position = UDim2.new(0, 5, (i - 1) / count, -2), Size = UDim2.new(1, -10, 0, 4), BackgroundColor3 = SEAM, BackgroundTransparency = 0.3, Skin = false, ZIndex = 5, Parent = board }, { UI.corner(2) })
		end
		for _, x in { 19, w - 19 } do
			local y = (i - 0.24) * h / count
			round(board, "Nail", { X = x, Y = y + 2 }, 15, SEAM, 5)
			round(board, "Nail", { X = x, Y = y }, 13, Color3.fromHex("#D7DDEB"), 5)
		end
	end
end

function TunnelMap.Open(snapshot: any, acts: Acts, new: number?)
	TunnelMap.Update(snapshot)
	local picked: number? = new -- o destino escolhido
	local ticking, leaving = true, false
	local panel = PanelKit.Shell({
		Name = "TunnelMap", Width = K.W, Height = K.H, TallHeight = K.TallH, Title = Locale.T("TUNNEL_TITLE"), Theme = "estante",
		OnClose = function()
			shell, repaint, ticking = nil, nil, false
			acts.Closed(leaving)
		end,
	})
	shell = panel
	local host: Frame? = nil -- tudo que é refeito quando algo muda
	local tick: (() -> boolean)? = nil

	local function build()
		if host then
			host:Destroy()
		end
		local w, h = panel.Room()
		local tall = panel.Panel.Size.X.Offset < K.NarrowW
		local state, now = mine(), Workspace:GetServerTimeNow()
		local box = latest and latest.Tunnel
		local saves = box and box.Saves or {}
		local open = Rules.Open(state, now - FADE)
		local digging = Rules.Left(state, now - FADE) ~= nil
		local coming = if open < LAST then open + 1 else nil -- a próxima parada
		if not picked or picked > open then
			picked = if open > 0 then open else nil
		end
		local root = UI.create("Frame", { Name = "Map", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = panel.Body })
		host = root
		local mapH = h - (if picked and tall then 2 * K.Card + K.Gap else K.Card) - K.Gap - 4
		local board = UI.create("Frame", { Name = "Board", Position = UDim2.fromOffset(0, 4), Size = UDim2.fromOffset(w, mapH), BackgroundColor3 = PLANK[1], Skin = false, ZIndex = 5, Parent = root }, { UI.corner(18), UI.border(C.Ink, 5) })
		planks(board, w, mapH, if tall then 6 else 3)
		local spots, dots = TunnelMap.Lines(board, w, mapH, { Open = open, Coming = coming, Tall = tall, Side = K.Side, Edge = 64, Line = K.Line, Dot = K.Dot, Z = 5 })
		local pitch = if tall then w else (w - 2 * K.Side) / LAST
		local node = if tall then math.min(K.Node, (mapH - 128) / LAST * 0.6) else K.Node -- num celular baixo, em pé, elas encolhem e a linha continua aparecendo

		-- o que está escrito em volta de um ponto: do lado de fora da linha, ou à direita dele com o celular em pé
		local function words(at: Spot, up: boolean, size: number, text: string, note: string?, alpha: number, color: Color3?, one: boolean?)
			local two = not (tall or one) and string.find(text, " ") ~= nil
			local far = size / 2 + K.Rim + 5
			local x = at.X + node / 2 + 34
			local name = UI.label({
				Name = "Name", AnchorPoint = Vector2.new(if tall then 0 else 0.5, if tall then (if note then 1 else 0.5) elseif up then 1 else 0), Size = UDim2.fromOffset(if tall then w - x - 40 else pitch - 4, if tall then 38 elseif two then 50 else 27),
				Position = if tall then UDim2.fromOffset(x, at.Y + (if note then 6 else 0)) else UDim2.fromOffset(at.X, at.Y + (if up then -far else far)), Text = text, Font = UI.TitleFont, TextTransparency = alpha, StrokeThickness = 3, TextWrapped = true, ZIndex = 9, Parent = board,
				TextXAlignment = if tall then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center, TextYAlignment = if tall then Enum.TextYAlignment.Center elseif up then Enum.TextYAlignment.Bottom else Enum.TextYAlignment.Top,
			});
			(name:FindFirstChildOfClass("UIStroke") :: UIStroke).Transparency = alpha
			UI.create("UITextSizeConstraint", { MaxTextSize = if tall then 38 else 25, Parent = name }) -- todos do mesmo tamanho
			if note then -- o preço (ou os segundos), do outro lado da linha
				local small = UI.label({
					Name = "Note", AnchorPoint = Vector2.new(if tall then 0 else 0.5, if tall then 0 elseif up then 0 else 1), Size = UDim2.fromOffset(if tall then w - x - 40 else pitch - 10, 27), Position = if tall then UDim2.fromOffset(x, at.Y + 7) else UDim2.fromOffset(at.X, at.Y + (if up then far else -far)),
					Text = note, TextColor3 = color or CREAM, TextTransparency = alpha, StrokeThickness = 2.5, ZIndex = 9, Parent = board, TextXAlignment = if tall then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center,
				});
				(small:FindFirstChildOfClass("UIStroke") :: UIStroke).Transparency = alpha
			end
		end
		PanelKit.Sticker(board, "Home", "kit_i_casa", UDim2.fromOffset(spots[1].X, spots[1].Y - 6), 98, 9, -4)
		words(spots[1], false, node, Locale.T("TUNNEL_HOME"), nil, 0, nil, true)

		for stop = 1, LAST do
			local at, ready, nextOne = spots[stop + 1], stop <= open, stop == coming
			local color, chosen = tone(stop), stop == picked
			local size = if chosen then node + 6 else node
			local up = not tall and K.Wide[stop + 1] < 0.5
			round(board, "Edge", at, size + 2 * K.Rim + (if chosen then 20 else 6), INK, 7, if ready or nextOne then 0 else 0.35)
			if chosen then
				round(board, "Halo", at, size + 2 * K.Rim + 14, GOLD, 7)
				round(board, "Edge", at, size + 2 * K.Rim + 4, INK, 7)
			end
			round(board, "Ring", at, size + 2 * K.Rim, if ready then color else CREAM, 7, if ready then 0 elseif nextOne then 0.05 else 0.45)
			local button = UI.button({
				Name = "Stop" .. stop, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(at.X, at.Y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = if ready then CREAM else SEAM, Radius = 99, Skin = false, ZIndex = 8, Parent = board,
			}, "", function()
				if ready then
					picked = stop
					build()
				else
					PanelKit.Toast(if digging and nextOne then "TUNNEL_DIGGING" elseif nextOne then "TUNNEL_CLOSED" else "TUNNEL_ORDER", "bad")
				end
			end)
			button.Lid:Destroy()
			button:SetAttribute("PressSound", if ready then "UiTab" else "UiDeny");
			(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
			if ready then
				local number = say(button, "Number", tostring(stop), UDim2.fromScale(0.08, 0.13), UDim2.fromScale(0.84, 0.74), color)
				number.TextXAlignment, number.ZIndex = Enum.TextXAlignment.Center, 9
			elseif nextOne and digging then -- o Doutor Tatu está lá embaixo
				local tatu = MalaModel.Picture(board, "DoutorTatu", { AnchorPoint = Vector2.new(0.5, 0.56), Position = UDim2.fromOffset(at.X, at.Y), Size = UDim2.fromOffset(112, 112), ZIndex = 9 })
				tatu.Name = "Tatu"
			else
				PanelKit.Sticker(button, "Lock", "kit_i_cadeado", UDim2.fromScale(0.5, 0.5), size * 0.74, 9).ImageTransparency = if nextOne then 0 else 0.4
			end
			local note = if ready then (if tall then Locale.T("TUNNEL_SAVES", { n = saves[stop] or 0 }) else nil) elseif nextOne and digging then (if tall then Locale.T("TUNNEL_BUSY") else nil) else PanelKit.Money(priceOf(stop))
			words(at, up, if chosen then size + 14 else size, nameOf(stop), note, if ready or nextOne then 0 else 0.35, if ready then CREAM else GOLD)
		end
		-- o recado dele, num papel preso na tábua
		local paper = UI.create("Frame", {
			Name = "OneWay", AnchorPoint = Vector2.new(0.5, 0.5), Position = if tall then UDim2.new(1, -150, 0, 58) else UDim2.fromOffset(166, 54), Size = UDim2.fromOffset(236, 62), Rotation = -3, BackgroundColor3 = CREAM, Skin = false, ZIndex = 8, Parent = board,
		}, { UI.corner(10), UI.border(INK, 3) })
		local told = say(paper, "Text", Locale.T("TUNNEL_ONE_WAY"), UDim2.fromOffset(12, 5), UDim2.new(1, -24, 1, -10))
		told.TextWrapped, told.TextXAlignment = true, Enum.TextXAlignment.Center

		-- as placas: para onde ir, e a próxima
		local y = mapH + K.Gap + 4
		local half = if picked and not tall then math.floor((w - K.Gap) / 2) else w
		local function card(name: string, x: number, top: number, color: Color3): Frame
			local frame = UI.create("Frame", { Name = name, Position = UDim2.fromOffset(x, top), Size = UDim2.fromOffset(half, K.Card), BackgroundTransparency = 1, ZIndex = 5, Parent = root })
			Toy.Plate(frame, color, 0.5)
			return frame
		end
		-- as duas linhas do alto de uma placa: o que é e quanto poupa; o nome e, na direita, `more`
		local function heads(frame: Frame, left: number, stop: number, head: string, more: string?)
			say(frame, "Head", head, UDim2.fromOffset(left, 13), UDim2.new(0.5, -left / 2 - 8, 0, 25))
			local save = say(frame, "Saves", Locale.T("TUNNEL_SAVES", { n = saves[stop] or 0 }), UDim2.new(0.5, left / 2, 0, 13), UDim2.new(0.5, -left / 2 - 24, 0, 25))
			save.TextXAlignment = Enum.TextXAlignment.Right
			say(frame, "Stop", nameOf(stop), UDim2.fromOffset(left, 41), UDim2.new(if more then 0.6 else 1, -left * (if more then 0.6 else 1) - 24, 0, 38), tone(stop))
			if more then
				local side = say(frame, "More", more, UDim2.new(0.6, left * 0.4, 0, 47), UDim2.new(0.4, -left * 0.4 - 24, 0, 27))
				side.TextXAlignment = Enum.TextXAlignment.Right
			end
		end
		local go: TextButton?, goText: TextLabel? = nil, nil
		if picked then
			local stop = picked :: number
			local frame = card("Go", 0, y, tone(stop))
			heads(frame, 24, stop, Locale.T("TUNNEL_PICK"), nil)
			if stop == new then -- acabou de ficar pronta
				local flag = Toy.Sign(frame, Locale.T("TUNNEL_NEW"), C.Buy, UDim2.new(1, -128, 0, 62), 42, 206, 10)
				if not UI.lessMotion() then
					UI.pulse(flag, 0.12)
				end
			end
			go, goText = UI.button({ Name = "Primary", Position = UDim2.new(0, 18, 1, -K.Button - 13), Size = UDim2.new(1, -36, 0, K.Button), BackgroundColor3 = C.Buy, Radius = 18, ZIndex = 8, Parent = frame }, Locale.T("TUNNEL_GO"), function()
				if readyAt > os.clock() then
					PanelKit.Toast("TUNNEL_WAIT", "bad", { s = math.ceil(readyAt - os.clock()) })
					return
				end
				leaving = true
				PanelKit.CloseCurrent()
				acts.Ride(stop)
			end)
		end
		local x, top = if picked and not tall then half + K.Gap else 0, if picked and tall then y + K.Card + K.Gap else y
		local fill: ((number, Color3?, number?) -> ())?, clock: TextLabel? = nil, nil
		if coming then
			local stop, def = coming, T.Stops[coming]
			local frame = card("Next", x, top, if digging then GOLD else tone(stop))
			local left = if picked then 24 else 196 -- sozinha embaixo da tábua, o Doutor Tatu aparece do lado
			if not picked then
				MalaModel.Picture(frame, "DoutorTatu", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 100, 0.5, -10), Size = UDim2.fromOffset(206, 206), ZIndex = 7 })
			end
			local wallet = latest and tonumber(latest.Wallet) or 0
			local price = priceOf(stop)
			local rich = wallet >= price
			heads(frame, left, stop, Locale.T(if digging then "TUNNEL_BUSY" else "TUNNEL_NEXT"), if digging then nil elseif rich then Locale.T("TUNNEL_TAKES", { time = Rules.Span(def.Time) }) else Locale.T("TUNNEL_MISSING", { amount = PanelKit.Money(price - wallet) }))
			local low = UDim2.new(0, left - 6, 1, -K.Button - 13)
			if digging then
				local _, level = Toy.Tube(frame, { Name = "Clock", Position = low + UDim2.fromOffset(0, 5), Size = UDim2.new(1, -left - 12, 0, K.Button - 10), ZIndex = 8 }, tone(stop))
				fill = level
				clock = UI.label({ Name = "Left", Position = low + UDim2.fromOffset(20, 12), Size = UDim2.new(1, -left - 52, 0, K.Button - 24), Text = "", Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 11, Parent = frame })
			else
				local dig: TextButton
				dig = UI.button({ Name = if picked then "Dig" else "Primary", Position = low, Size = UDim2.new(1, -left - 12, 0, K.Button), BackgroundColor3 = if rich then C.Buy else C.Off, Radius = 18, ZIndex = 8, Parent = frame }, Locale.T("TUNNEL_DIG") .. " " .. PanelKit.Money(price), function()
					if not rich then
						PanelKit.Toast("NO_MONEY", "bad")
						UI.shake(dig)
						return
					elseif dig:GetAttribute("Busy") then
						return
					end
					dig:SetAttribute("Busy", true)
					UI.fade(dig, 0.45)
					if not acts.Dig(stop) and dig.Parent then
						dig:SetAttribute("Busy", nil)
						UI.fade(dig, 0)
						UI.shake(dig)
					end
				end)
			end
		else -- a linha completa: o carrinho de ouro
			local frame = card("Full", x, top, GOLD)
			MalaModel.Picture(frame, "CarrinhoOuro", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 108, 0.5, -4), Size = UDim2.fromOffset(200, 200), ZIndex = 7 })
			local title = say(frame, "Title", Locale.T("TUNNEL_FULL"), UDim2.new(0, 206, 0.5, -46), UDim2.new(1, -230, 0, 84), GOLD)
			title.TextWrapped = true
		end

		-- o que muda a cada meio segundo; devolve true quando a obra acabou de ficar pronta
		tick = function(): boolean
			if go and goText then
				local wait_ = readyAt - os.clock()
				local text = if wait_ > 0 then math.ceil(wait_) .. " s" else Locale.T("TUNNEL_GO")
				if goText.Text ~= text then
					goText.Text, go.BackgroundColor3 = text, if wait_ > 0 then C.Off else C.Buy
				end
			end
			if not (digging and coming) then
				return false
			end
			local left = state.Digging - Workspace:GetServerTimeNow()
			local share = 1 - math.clamp(left / T.Stops[coming].Time, 0, 1)
			if clock and fill then
				clock.Text = MalaRules.Clock(math.max(0, left))
				fill(share)
			end
			for n, dot in dots do -- o túnel já cavado ganha a cor da parada
				local dug = n / (DOTS + 1) <= share
				dot.BackgroundColor3, dot.BackgroundTransparency = if dug then tone(coming) else CREAM, if dug then 0 else 0.2
			end
			return left <= -FADE
		end
		tick()
	end

	-- o State chega a toda hora (cada moeda da máquina): só o que o mapa mostra faz ele se refazer
	local function sign(): string
		local state, box = mine(), latest and latest.Tunnel
		local coming, wallet = Rules.Next(state), latest and tonumber(latest.Wallet) or 0
		local price = if coming then priceOf(coming) else 0
		return table.concat({ state.Level, state.Digging, price, if wallet >= price then "rico" else PanelKit.Money(price - wallet), table.concat(box and box.Saves or {}, ",") }, "|")
	end
	build()
	local drawn = sign()
	panel.Fitted.Event:Connect(build)
	repaint = function()
		local now = sign()
		if now ~= drawn then
			drawn = now
			build()
		end
	end
	task.spawn(function()
		while ticking do
			task.wait(0.5)
			local again = tick
			if ticking and again and again() then
				build()
			end
		end
	end)
end

return TunnelMap
