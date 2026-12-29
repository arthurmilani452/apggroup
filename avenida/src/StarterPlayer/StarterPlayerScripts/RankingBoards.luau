--[[
	RankingBoards (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os quatro painéis grandes de líderes, nos gramados da boca da avenida (Workspace.Map.Ranking, builder/ranking.py): Board_Now (os mais ricos),
	Board_Thieves (os ladrões da semana), Board_Time (o tempo de jogo) e Board_Gangs (as quadrilhas da semana). O mapa traz a tela (peça Screen) com o
	"Carregando..." e o letreiro; daqui saem o pódio dos três primeiros, as sete fileiras de baixo e a linha VOCÊ, cada painel com a cara dele: placas de
	ouro no dos ricos, cartazes de PROCURADO no dos ladrões, mostradores de relógio no do tempo e estandartes na cor do bando no das quadrilhas.
	O que está escrito vem do servidor (Game/Ranking e Game/Gangs), nos atributos de ReplicatedStorage.Ranking: Now, Thieves, Time e Gangs (as listas), Here
	e GangsHere (os valores de quem está neste servidor) e Crown (a quadrilha campeã da semana passada). O retrato é o da conta (rbxthumb), só na tela.
	A cada novidade o número sobe rolando e quem passou outro troca de lugar com ele; de longe, com gráficos leves ou "menos movimento", só troca.
	  • RankingBoards.Start()
	  • RankingBoards.Open(screen, name)     -- monta a tela de um painel; devolve o quadro dele: { Show(lista?, linha), Turns(texto) }
	  • RankingBoards.List(name, json, mine, crown) -- a lista do atributo no jeito do painel (nil = ainda carregando)
	  • RankingBoards.You(name, list, id, value)    -- os dois textos da linha VOCÊ
]]

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local GangRules = require(Shared:WaitForChild("GangRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("RankingRules"))

local RankingBoards = {}

local TOP = Config.Ranking.Top
local W, H = 930, 720 -- a tela em pontos (a peça tem 18,6 x 14,4, a 50 pontos por stud)
local NEAR = 150 -- studs: de mais longe que isto ninguém vê o número rolando nem a troca de lugar
local ROLL, BEAT = 0.8, 1 / 20 -- quanto um número leva para chegar (s) e de quanto em quanto tempo ele muda
local MOVE = TweenInfo.new(0.5, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

local function rgb(hex: string): Color3
	return Color3.fromHex(hex)
end
local WHITE, INK, SOFT = Color3.new(1, 1, 1), rgb("#272A3E"), rgb("#C9D3EA")
local MEDALS = { rgb("#FFC83D"), rgb("#CBD6E8"), rgb("#E8965A") } -- ouro, prata e bronze
local TITLE, TEXT = Enum.Font.LuckiestGuy, Enum.Font.FredokaOne

-- a cara de cada um. Paper e Deep = o fundo, de cima para baixo; Row e Row2 = as fileiras; Money = o valor; Accent = o detalhe; Corner = o canto da
-- fileira; Card = o jeito do pódio
local THEMES: { [string]: any } = {
	Board_Now = {
		Data = "Now", Card = "Plaque", Paper = "#1B6A4B", Deep = "#0E3529", Row = "#175740", Row2 = "#134A37", Money = "#9BFFB0", Accent = "#FFD75E", Corner = 14,
		Sub = "RANKING_SUB_NOW", Empty = "RANKING_EMPTY",
	},
	Board_Thieves = {
		Data = "Thieves", Card = "Poster", Paper = "#6A2447", Deep = "#35122B", Row = "#5A2040", Row2 = "#4B1937", Money = "#FFD166", Accent = "#FFA58C", Corner = 7,
		Sub = "RANKING_SUB_THIEVES", Empty = "RANKING_EMPTY", Week = true,
	},
	Board_Time = {
		Data = "Time", Card = "Clock", Paper = "#21559B", Deep = "#132B52", Row = "#1F4884", Row2 = "#193C70", Money = "#7FF0E6", Accent = "#FF9A3D", Corner = 21,
		Sub = "RANKING_SUB_TIME", Empty = "RANKING_EMPTY",
	},
	Board_Gangs = {
		Data = "Gangs", Card = "Banner", Paper = "#5B36B5", Deep = "#2A1B57", Row = "#492C96", Row2 = "#3D2480", Money = "#FFD75E", Accent = "#FF9A3D", Corner = 11,
		Sub = "RANKING_SUB_GANGS", Empty = "GANG_BOARD_EMPTY", Week = true,
	},
}

export type Item = { Id: any, Name: string, Value: number, Mine: boolean, Look: any?, Crown: boolean? }
export type You = { Left: string, Right: string, Photo: number? }

local GangBadge: any = nil -- o desenho do emblema (carregado no Start: sem ele o painel das quadrilhas mostra só os nomes)

---------------------------------------------------------------------
-- O que se escreve
---------------------------------------------------------------------
-- os números das regras saem com a vírgula do português
local function tongue(text: string): string
	if Locale.Language() ~= "en" then
		return text
	end
	return (string.gsub(text, "[%.,]", { ["."] = ",", [","] = "." }))
end

-- o valor de uma fileira
local function valueText(name: string, value: number): string
	if name == "Board_Now" then
		return tongue(Rules.Short(value))
	elseif name == "Board_Time" then
		return tongue(Rules.Played(value))
	elseif name == "Board_Gangs" then
		return Locale.T("GANG_BOARD_VALUE", { n = math.floor(value) })
	end
	return tostring(math.floor(value))
end

-- o mesmo no meio de uma frase
local function spoken(name: string, value: number): string
	if name == "Board_Thieves" then
		return if value == 1 then Locale.T("RANKING_HEIST_ONE") else Locale.T("RANKING_HEISTS", { n = math.floor(value) })
	end
	return valueText(name, value)
end

local function decode(json: any): { [any]: any }?
	if type(json) ~= "string" then
		return nil
	end
	local ok, rows = pcall(HttpService.JSONDecode, HttpService, json)
	return if ok and type(rows) == "table" then rows else nil
end

function RankingBoards.List(name: string, json: any, mine: any, crown: any): { Item }?
	local rows = decode(json)
	if not rows then
		return nil
	end
	local list = {}
	for i, row in ipairs(rows) do
		if i > TOP then
			break
		end
		local look = if name == "Board_Gangs" then GangRules.Decode(row.Look) else nil
		local called = if look and GangBadge then GangBadge.Name(look) elseif type(row.Name) == "string" and row.Name ~= "" then row.Name else "..."
		table.insert(list, { Id = row.Id, Name = called, Value = tonumber(row.Value) or 0, Mine = mine ~= nil and row.Id == mine, Look = look, Crown = crown ~= nil and crown ~= "" and row.Id == crown })
	end
	return list
end

-- a linha de baixo: quem é a pessoa neste painel e quanto falta para o próximo lugar. nil = ainda não se sabe
function RankingBoards.You(name: string, list: { Item }?, id: any, value: number?): You?
	local gang = name == "Board_Gangs"
	if gang and id == nil then
		return { Left = "", Right = Locale.T("RANKING_NO_GANG") }
	elseif not list or id == nil or not value then
		return nil
	end
	local place, gap = Rules.Chase(list, id, value, TOP)
	if name == "Board_Time" then
		gap = math.max(60, gap) -- menos de um minuto se lê como um
	end
	local left = if place
		then Locale.T(if gang then "RANKING_YOU_GANG_PLACE" else "RANKING_YOU_PLACE", { place = place })
		else Locale.T(if gang then "RANKING_YOU_GANG" else "RANKING_YOU", { value = spoken(name, value) })
	local right = if place == 1 then Locale.T("RANKING_FIRST") elseif place then Locale.T("RANKING_MORE_NEXT", { value = spoken(name, gap), place = place - 1 }) else Locale.T("RANKING_MORE_TOP", { value = spoken(name, gap) })
	return { Left = left, Right = right, Photo = if gang then nil else id }
end

---------------------------------------------------------------------
-- As peças da tela
---------------------------------------------------------------------
local function new(class: string, props: { [string]: any }, parent: Instance?): any
	local object = Instance.new(class) :: any
	for key, value in props do
		object[key] = value
	end
	object.Parent = parent
	return object
end

local function frame(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3?, corner: number?, z: number?): Frame
	local f = new("Frame", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BorderSizePixel = 0, BackgroundTransparency = if color then 0 else 1, BackgroundColor3 = color or WHITE, ZIndex = z or 1 }, parent)
	if corner then
		new("UICorner", { CornerRadius = UDim.new(0, corner) }, f)
	end
	return f
end

local function stroke(parent: Instance, color: Color3, thick: number): UIStroke
	return new("UIStroke", { Color = color, Thickness = thick, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, parent)
end

local function label(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, font: Enum.Font, align: Enum.TextXAlignment?, z: number?): TextLabel
	local text = new("TextLabel", {
		Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Text = "", TextScaled = true, Font = font, TextColor3 = color,
		TextXAlignment = align or Enum.TextXAlignment.Center, ZIndex = z or 2,
	}, parent)
	if font == TITLE then -- a gordinha nasce alta na linha: desce um pouco, como nas telas (UIKit.level)
		new("UIPadding", { Name = "Level", PaddingTop = UDim.new(0.13, 0), PaddingBottom = UDim.new(-0.13, 0) }, text)
	end
	return text
end

local function outline(text: TextLabel, color: Color3, thick: number)
	new("UIStroke", { Color = color, Thickness = thick }, text) -- num texto, o contorno é da letra
end

local function write(text: TextLabel, said: string)
	if text.Text ~= said then
		text.Text = said
	end
end

-- o retrato: um disco (ou um quadrado de cantos macios) com a foto da conta por cima
type Photo = { Root: Frame, Image: ImageLabel, Letter: TextLabel }
local function photo(parent: Instance, x: number, y: number, size: number, corner: number, back: Color3, z: number): Photo
	local root = frame(parent, "Photo", x, y, size, size, back, corner, z)
	local letter = label(root, "Letter", 0, size * 0.16, size, size * 0.68, INK, TITLE, nil, z + 1)
	local image = new("ImageLabel", { Name = "Face", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = "", ScaleType = Enum.ScaleType.Crop, ZIndex = z + 1 }, root)
	new("UICorner", { CornerRadius = UDim.new(0, corner) }, image)
	return { Root = root, Image = image, Letter = letter }
end

local function face(p: Photo, id: any, name: string)
	local real = type(id) == "number" and id > 0
	local image = if real then `rbxthumb://type=AvatarHeadShot&id={id}&w=150&h=150` else ""
	if p.Image.Image ~= image then
		p.Image.Image = image
	end
	write(p.Letter, if real or name == "..." then "" else string.upper(string.sub(name, 1, utf8.offset(name, 2) and (utf8.offset(name, 2) :: number) - 1 or 1)))
end

type Slot = {
	Root: Frame, Home: UDim2, Middle: Vector2, Plate: Frame, Photo: Photo, Name: TextLabel, Value: TextLabel, Rim: UIStroke, RimColor: Color3, RimThick: number, Color: Color3, Badge: Frame?,
	Z: number, Shows: Item?, Said: number,
}

-- os três do pódio: o primeiro no meio e mais alto, o segundo à esquerda e o terceiro à direita
local CARDS = { { 312, 46, 306, 272 }, { 22, 76, 278, 242 }, { 630, 76, 278, 242 } }
local ROWS = { X = 22, Y = 328, W = 886, H = 41, Step = 45.5 }
local FOOT = { 22, 652, 886, 56 }

local function medal(parent: Instance, x: number, y: number, size: number, place: number, z: number)
	local disc = frame(parent, "Medal", x, y, size, size, MEDALS[place], size, z)
	stroke(disc, INK, 3)
	local n = label(disc, "Place", 0, size * 0.17, size, size * 0.72, INK, TITLE, nil, z + 1)
	n.Text = tostring(place)
end

local function card(parent: Instance, place: number, theme: any): Slot
	local x, y, w, h = table.unpack(CARDS[place])
	local first = place == 1
	local z = 4
	local root = frame(parent, "Card" .. place, x, y, w, h, nil, nil, z)
	local color, corner, rim, thick, text, money = rgb(theme.Row), 22, MEDALS[place], 5, WHITE, rgb(theme.Money)
	local size = if first then 138 else 112
	local top = if first then 16 else 14
	local round, back = size, MEDALS[place]
	if theme.Card == "Poster" then
		color, corner, rim, thick, text, money = rgb("#F1DFB8"), 9, rgb("#C9A66B"), 4, rgb("#3A2413"), rgb("#C4302B")
		root.Rotation = ({ 0, -3, 3 })[place]
		size, top, round, back = if first then 120 else 96, if first then 47 else 43, 12, rgb("#D9BE8A")
	elseif theme.Card == "Banner" then
		rim, thick, corner = rgb("#2A1B57"), 4, 16
	end
	local plate = frame(root, "Plate", 0, 0, w, h, color, corner, z)
	local line = stroke(plate, rim, thick)
	new("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(205, 205, 214)) }, plate)
	local px = (w - size) / 2
	if theme.Card == "Poster" then -- o cartaz: a palavra em cima e o alfinete
		local wanted = label(root, "Wanted", 18, 15, w - 36, if first then 29 else 26, text, TITLE, nil, z + 1)
		wanted.Text = Locale.T("REVENGE_WANTED")
		local pin = frame(root, "Pin", w / 2 - 11, -13, 22, 22, rgb("#E2463C"), 22, z + 5)
		stroke(pin, rgb("#8E1F24"), 2)
	elseif theme.Card == "Clock" then -- o mostrador: os doze riscos em volta do retrato
		local ring = frame(root, "Dial", px - 13, top - 13 + 6, size + 26, size + 26, rgb("#132B52"), size, z + 1)
		stroke(ring, MEDALS[place], 4)
		for k = 0, 11 do
			local a = math.rad(30 * k)
			local r, long = size / 2 + 6.5, if k % 3 == 0 then 11 else 7
			new("Frame", {
				Name = "Tick", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(size / 2 + 13 + r * math.sin(a), size / 2 + 13 - r * math.cos(a)), Size = UDim2.fromOffset(if k % 3 == 0 then 5 else 3, long), Rotation = 30 * k,
				BackgroundColor3 = if k % 3 == 0 then WHITE else rgb(theme.Money), BorderSizePixel = 0, ZIndex = z + 2,
			}, ring)
		end
		top += 6
		size -= 4
		px += 2
		round = size
	elseif theme.Card == "Banner" then -- o estandarte: pendurado numa vara de madeira
		local pole = frame(root, "Pole", -9, -8, w + 18, 14, rgb("#B9773F"), 7, z + 3)
		stroke(pole, INK, 3)
		top += 6
	end
	local head = photo(root, px, top, size, round, back, z + 2)
	if theme.Card ~= "Clock" and theme.Card ~= "Banner" then
		stroke(head.Root, if theme.Card == "Poster" then rgb("#8A5A2C") else INK, 4)
	end
	medal(root, px - (if first then 18 else 16), top + size - (if first then 44 else 38), if first then 50 else 42, place, z + 5)
	local under = top + size + (if theme.Card == "Clock" then 15 else 8)
	local room = h - under - 8
	local name = label(root, "PlayerName", 12, under, w - 24, room * 0.47, text, TEXT, nil, z + 3)
	local value = label(root, "Value", 12, under + room * 0.48, w - 24, room * 0.52, money, TITLE, nil, z + 3)
	if theme.Card ~= "Poster" then
		outline(name, INK, 2)
		outline(value, INK, 2.5)
	end
	return { Root = root, Home = root.Position, Middle = Vector2.new(x + w / 2, y + h / 2), Plate = plate, Photo = head, Name = name, Value = value, Rim = line, RimColor = rim, RimThick = thick, Color = color, Z = z, Said = 0 }
end

local function row(parent: Instance, place: number, theme: any): Slot
	local x, y, w, h = ROWS.X, ROWS.Y + ROWS.Step * (place - 4), ROWS.W, ROWS.H
	local color = rgb(if place % 2 == 0 then theme.Row else theme.Row2)
	local root = frame(parent, "Row" .. place, x, y, w, h, nil, nil, 2)
	local plate = frame(root, "Plate", 0, 0, w, h, color, theme.Corner, 2)
	local line = stroke(plate, color, 0)
	local n = label(root, "Place", 10, 3, 56, h - 5, SOFT, TITLE, nil, 3)
	n.Text = tostring(place)
	local head = photo(root, 76, 2.5, h - 5, h, SOFT, 3)
	local name = label(root, "PlayerName", 128, 1, 500, h - 3, WHITE, TEXT, Enum.TextXAlignment.Left, 3)
	local value = label(root, "Value", 640, 1, 230, h - 3, rgb(theme.Money), TEXT, Enum.TextXAlignment.Right, 3)
	return { Root = root, Home = root.Position, Middle = Vector2.new(x + w / 2, y + h / 2), Plate = plate, Photo = head, Name = name, Value = value, Rim = line, RimColor = color, RimThick = 0, Color = color, Z = 2, Said = 0 }
end

---------------------------------------------------------------------
-- Os números rolando: um laço só, que dorme quando ninguém rola
---------------------------------------------------------------------
type Roll = { From: number, To: number, At: number, Text: (number) -> string }
local rolls: { [Slot]: Roll } = {}
local beat: RBXScriptConnection? = nil
local since = 0

local function settle(slot: Slot)
	local roll = rolls[slot]
	rolls[slot] = nil
	if roll then
		slot.Said = roll.To
		write(slot.Value, roll.Text(roll.To))
	end
end

local function pump(dt: number)
	since += dt
	if since < BEAT then
		return
	end
	since = 0
	local now = os.clock()
	for slot, roll in table.clone(rolls) do
		local t = (now - roll.At) / ROLL
		if t >= 1 then
			settle(slot)
		else
			slot.Said = roll.From + (roll.To - roll.From) * (1 - (1 - t) ^ 3)
			write(slot.Value, roll.Text(math.floor(slot.Said)))
		end
	end
	if next(rolls) == nil and beat then
		beat:Disconnect()
		beat = nil
	end
end

local function roll(slot: Slot, to: number, text: (number) -> string)
	rolls[slot] = { From = slot.Said, To = to, At = os.clock(), Text = text }
	beat = beat or RunService.Heartbeat:Connect(pump)
end

---------------------------------------------------------------------
-- Um painel
---------------------------------------------------------------------
local function calm(): boolean
	local player = Players.LocalPlayer
	return player == nil or player:GetAttribute("LessMotion") == true or player:GetAttribute("LowGfx") == true
end

local function far(screen: Instance): boolean
	local camera = workspace.CurrentCamera
	return camera == nil or (camera.CFrame.Position - (screen :: BasePart).Position).Magnitude > NEAR
end

function RankingBoards.Open(screen: Instance, name: string): any
	local theme = THEMES[name]
	local gui = screen:FindFirstChildOfClass("SurfaceGui")
	if not (gui and theme) then
		return nil
	end
	local paper = frame(gui, "Paper", 0, 0, W, H, WHITE, nil, 1)
	new("UIGradient", { Rotation = 90, Color = ColorSequence.new(rgb(theme.Paper), rgb(theme.Deep)) }, paper)
	-- a tira de cima: o que conta, quando zera e o AO VIVO
	local sub = label(paper, "Sub", 24, 9, 330, 28, SOFT, TEXT, Enum.TextXAlignment.Left)
	sub.Text = Locale.T(theme.Sub)
	local turns = label(paper, "Turns", 420, 9, 344, 28, rgb(theme.Accent), TEXT, Enum.TextXAlignment.Right)
	local live = label(paper, "Live", 806, 9, 104, 28, rgb("#8DFF9B"), TEXT, Enum.TextXAlignment.Left)
	live.Text = Locale.T("RANKING_LIVE")
	local dot = new("Frame", { Name = "Dot", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(790, 23), Size = UDim2.fromOffset(15, 15), BackgroundColor3 = rgb("#4DEB6B"), BorderSizePixel = 0, ZIndex = 2 }, paper)
	new("UICorner", { CornerRadius = UDim.new(0.5, 0) }, dot)

	local slots: { Slot } = {}
	for place = 1, TOP do
		slots[place] = if place <= 3 then card(paper, place, theme) else row(paper, place, theme)
	end

	local foot = frame(paper, "You", FOOT[1], FOOT[2], FOOT[3], FOOT[4], rgb("#F3E6C4"), 18, 2)
	stroke(foot, rgb(theme.Accent), 4)
	local mug = photo(foot, 9, 6, 44, 44, rgb(theme.Accent), 3)
	local left = label(foot, "Left", 64, 9, 368, 38, INK, TEXT, Enum.TextXAlignment.Left, 3)
	local right = label(foot, "Right", 440, 9, 428, 38, rgb("#B5452A"), TEXT, Enum.TextXAlignment.Right, 3)
	foot.Visible = false

	local status = gui:FindFirstChild("Status")
	if status and status:IsA("TextLabel") then
		status.ZIndex, status.Parent = 20, gui
	end

	local function text(value: number): string
		return valueText(name, value)
	end

	-- o que um lugar mostra. Sem ninguém: o lugar vazio, apagado, só com o número
	local function put(slot: Slot, item: Item?, rolling: boolean)
		local same = item ~= nil and slot.Shows ~= nil and slot.Shows.Id == item.Id
		slot.Shows = item
		local mine = item ~= nil and item.Mine
		slot.Plate.BackgroundTransparency = if item then 0 else 0.55
		slot.Rim.Color, slot.Rim.Thickness = if mine then rgb("#FFF1A8") else slot.RimColor, if mine then math.max(4, slot.RimThick + 2) else slot.RimThick
		slot.Plate.BackgroundColor3 = if theme.Card == "Banner" and item and item.Look and GangBadge and slot.Z == 4 then GangBadge.Color(item.Look):Lerp(INK, 0.18) elseif mine and slot.Z == 2 then rgb(theme.Accent):Lerp(INK, 0.35) else slot.Color
		write(slot.Name, if item then item.Name else "")
		slot.Photo.Root.BackgroundTransparency = if item and not item.Look then 0 else if theme.Card == "Banner" then 1 else 0.7
		face(slot.Photo, if item and not item.Look then item.Id else nil, if item and not item.Look then item.Name else "...")
		local key = if item and item.Look then GangRules.Encode(item.Look) .. tostring(item.Crown) else nil
		if slot.Badge and slot.Badge:GetAttribute("Look") ~= key then
			slot.Badge:Destroy()
			slot.Badge = nil
		end
		if key and not slot.Badge and GangBadge then
			slot.Badge = GangBadge.Draw(slot.Photo.Root, (item :: Item).Look, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.06, 1.06), ZIndex = slot.Z + 2 }, (item :: Item).Crown);
			(slot.Badge :: Frame):SetAttribute("Look", key)
		end
		if not item then
			rolls[slot] = nil
			slot.Said = 0
			write(slot.Value, "")
		elseif rolling and same and slot.Said ~= item.Value then
			roll(slot, item.Value, text)
		else
			rolls[slot] = nil
			slot.Said = item.Value
			write(slot.Value, text(item.Value))
		end
	end

	-- a troca: cada um sai de onde estava e desliza para o lugar novo; quem é novo na lista entra pela direita
	local function slide(slot: Slot, from: Slot?)
		local start = slot.Home + (if from then UDim2.fromOffset(from.Middle.X - slot.Middle.X, from.Middle.Y - slot.Middle.Y) else UDim2.fromOffset(70, 0))
		slot.Root.Position = start
		slot.Root.ZIndex = slot.Z + (if from and from.Middle.Y > slot.Middle.Y then 1 else 0)
		TweenService:Create(slot.Root, MOVE, { Position = slot.Home }):Play()
	end

	local board = {}
	local before: { Item }? = nil

	function board.Show(list: { Item }?, you: You?)
		local still = calm() or far(screen)
		local was: { [any]: Slot } = {}
		if before then
			for i, item in before do
				was[item.Id] = slots[i]
			end
		end
		-- quem mudou de lugar leva o número que estava mostrando
		local said: { [any]: number } = {}
		for id, slot in was do
			said[id] = slot.Said
		end
		for place, slot in slots do
			local item = list and list[place]
			local from = if item then was[item.Id] else nil
			local moved = before ~= nil and item ~= nil and from ~= slot
			if moved and item and said[item.Id] and not still then
				rolls[slot] = nil
				slot.Shows, slot.Said = item, said[item.Id]
			end
			put(slot, item, not still)
			slot.Root.Visible = place <= 3 or (list ~= nil and #list > 0) -- sem ninguém, o recado fica no lugar das fileiras
			if moved and not still then
				slide(slot, from)
			elseif still then
				slot.Root.Position = slot.Home
			end
		end
		before = list or before
		if status and status:IsA("TextLabel") then
			local key = if list then theme.Empty else "RANKING_LOADING"
			status:SetAttribute("TextKey", key) -- o WorldSigns pode traduzir as placas depois daqui
			write(status, Locale.T(key))
			status.Visible = list == nil or #list == 0
		end
		foot.Visible = you ~= nil
		if you then
			local alone = you.Left == ""
			mug.Root.Visible = you.Photo ~= nil
			if you.Photo then
				face(mug, you.Photo, "...")
			end
			left.Position = UDim2.fromOffset(if you.Photo then 64 else 22, 9)
			right.Position, right.Size = UDim2.fromOffset(if alone then 22 else 440, 9), UDim2.fromOffset(if alone then FOOT[3] - 44 else 428, 38)
			right.TextXAlignment = if alone then Enum.TextXAlignment.Center else Enum.TextXAlignment.Right
			write(left, you.Left)
			write(right, you.Right)
		end
		if list and not still then -- chegou novidade: a luzinha do AO VIVO pisca
			dot.Size = UDim2.fromOffset(25, 25)
			TweenService:Create(dot, MOVE, { Size = UDim2.fromOffset(15, 15) }):Play()
		end
	end

	function board.Turns(said: string)
		write(turns, said)
	end

	return board
end

---------------------------------------------------------------------
-- No jogo
---------------------------------------------------------------------
local function watch(screen: Instance, name: string, data: Instance)
	local theme = THEMES[name]
	local board = RankingBoards.Open(screen, name)
	if not board then
		return
	end
	local player = Players.LocalPlayer -- nil só na conferência ao vivo
	local gang = name == "Board_Gangs"
	local due = false
	local function draw()
		due = false
		local id = if gang then player and player:GetAttribute("Gang") elseif player then player.UserId else nil
		local list = RankingBoards.List(name, data:GetAttribute(theme.Data), id, data:GetAttribute("Crown"))
		local here = decode(data:GetAttribute(if gang then "GangsHere" else "Here")) or {}
		local own = if id ~= nil then here[tostring(id)] else nil
		local value = if gang then tonumber(own) else tonumber(type(own) == "table" and own[theme.Data])
		board.Show(list, if player then RankingBoards.You(name, list, id, value) else nil)
	end
	-- a lista e a linha VOCÊ chegam juntas: um desenho só para as duas
	local function soon()
		if not due then
			due = true
			task.defer(draw)
		end
	end
	for _, attribute in if gang then { "Gangs", "GangsHere", "Crown" } else { theme.Data, "Here" } do
		data:GetAttributeChangedSignal(attribute):Connect(soon)
	end
	if gang and player then
		player:GetAttributeChangedSignal("Gang"):Connect(soon)
	end
	draw()
	if theme.Week then
		task.spawn(function()
			while screen.Parent do
				board.Turns(Locale.T("RANKING_TURNS", { time = Rules.Left(GangRules.WeekLeft(workspace:GetServerTimeNow())) }))
				task.wait(20)
			end
		end)
	end
end

function RankingBoards.Start()
	local map = workspace:WaitForChild("Map", 30)
	local boards = map and map:WaitForChild("Ranking", 30)
	local data = ReplicatedStorage:WaitForChild("Ranking", 60) -- a pasta que o servidor (Game/Ranking) cria
	if not (boards and data) then
		return
	end
	local maker = script.Parent:FindFirstChild("GangBadge")
	if maker then
		local ok, got = pcall(require, maker)
		if ok then
			GangBadge = got
		else
			warn("[RankingBoards] o emblema das quadrilhas não carregou:", got)
		end
	end
	for name in THEMES do
		local board = boards:WaitForChild(name, 10)
		local screen = board and board:WaitForChild("Screen", 10)
		if screen then
			local ok, err = pcall(watch, screen, name, data)
			if not ok then
				warn("[RankingBoards] " .. name .. " falhou:", err)
			end
			task.wait() -- um painel por quadro: montar os quatro de uma vez seria um engasgo no celular
		end
	end
end

return RankingBoards
