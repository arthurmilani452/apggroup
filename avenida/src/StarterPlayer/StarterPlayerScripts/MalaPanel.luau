--[[
	MalaPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): o quadro da oficina do Zé Gazua (Config.Malas): os três lugares da bancada, com
	o que cada mala pode trazer (o dinheiro certo e a chance do achado) e o tempo que falta ou o ABRIR!; embaixo, a coleção dos oito achados: tocar
	num deles conta o que é. A mala do amanhã (Config.Tomorrow) não tem chance: mostra o vulto e o nome do achado que vem nela. Só mostra: as malas e os achados vêm do atributo Malas do terreno, o dinheiro vem do State (Malas.Worth).
	  MalaPanel.Open(snapshot, abrir)    abrir(lugar): a pessoa apertou ABRIR!
	  MalaPanel.Update(snapshot)
	  MalaPanel.Shown() -> boolean / MalaPanel.Close()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaPanel = {}

local C = UI.Colors
local M = Config.Malas
local INK, KRAFT, PAPER = Color3.fromHex("#2B2233"), Color3.fromHex("#D9A868"), Color3.fromHex("#FFF6DC")
local MISSING, VACANT = 0.5, 0.17 -- o vulto dos achados que faltam e o da mala no lugar vago: quanto escurecem o papelão
local TINT: { [string]: Color3 } = {
	Comum = Color3.fromHex("#D08A45"), Rara = Color3.fromHex("#2F9BFF"), Epica = Color3.fromHex("#A24BFF"), Lendaria = Color3.fromHex("#FFB82E"),
	Amanha = Color3.fromHex("#7C8CFF"),
}
MalaPanel.Tint = TINT

-- em pixels da tela de referência (1280 x 720)
local K = {
	W = 900, H = 606, TallH = 1180, NarrowW = 760, Gap = 10, Top = 6, -- Top: o letreiro do quadro desce um tiquinho sobre a folha
	Card = 284, Row = 226, Name = 34, Line = 36, Button = 54, ButtonTall = 66, -- Card e Line: tela deitada; Row e ButtonTall: em pé
	Head = 30, Tile = 90, Foot = 48, FootTall = 84,
}

local player = Players.LocalPlayer
local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

type Card = { Frame: Frame, Rim: (Color3) -> (), Parts: { Instance }, Kind: string, Text: TextLabel?, Fill: ((number, Color3?, number?) -> ())?, Ready: number }

-- as malas e os achados de quem está jogando
local function mine(): MalaRules.State
	local plots = Workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			return MalaRules.Decode(plot:GetAttribute("Malas"))
		end
	end
	return MalaRules.Decode(nil)
end

-- letra escura no papel
local function say(parent: Instance, name: string, text: string, z: number, big: boolean?, most: number?): TextLabel
	local label = UI.create("TextLabel", {
		Name = name, BackgroundTransparency = 1, Font = if big then UI.TitleFont else UI.Font, Text = text, TextColor3 = INK, TextScaled = true, TextWrapped = true, ZIndex = z, Parent = parent,
	}, { UI.create("UITextSizeConstraint", { MaxTextSize = most or (if big then 34 else 25) }) })
	if big then
		UI.level(label)
	end
	return label
end

-- a plaquinha do que sai: o número grande e o que ele é: do lado dele (a linha inteira, na tela deitada) ou embaixo
local function chip(parent: Instance, name: string, icon: string, value: string, caption: string, color: Color3, line: boolean): Frame
	local box = UI.create("Frame", { Name = name, BackgroundColor3 = PAPER, Skin = false, ZIndex = 7, Parent = parent }, { UI.corner(12), UI.border(color, 3) })
	PanelKit.Sticker(box, "Icon", icon, if line then UDim2.new(0, 22, 0.5, 0) else UDim2.new(0, 28, 0.5, 0), if line then 40 else 54, 9, -8)
	local top, low = say(box, "Value", value, 8, true, 40), say(box, "What", caption, 8, false, if line then 22 else 30)
	if line then
		top.Position, top.Size = UDim2.fromOffset(44, 3), UDim2.new(0, 76, 1, -6)
		low.Position, low.Size = UDim2.fromOffset(126, 4), UDim2.new(1, -132, 1, -8)
		top.TextXAlignment, low.TextXAlignment = Enum.TextXAlignment.Left, Enum.TextXAlignment.Left
	else
		top.Position, top.Size = UDim2.fromOffset(56, 5), UDim2.new(1, -64, 0.54, -5)
		low.Position, low.Size = UDim2.new(0, 56, 0.54, 0), UDim2.new(1, -64, 0.46, -7)
	end
	return box
end

function MalaPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function MalaPanel.Shown(): boolean
	return shell ~= nil
end

function MalaPanel.Close()
	if shell then
		shell.Close()
	end
end

function MalaPanel.Open(snapshot: any, open: (number) -> ())
	latest = snapshot or latest
	local picked: string? = nil -- o achado escolhido
	local ticking = true
	local panel = PanelKit.Shell({
		Name = "MalaPanel", Width = K.W, Height = K.H, TallHeight = K.TallH, Title = Locale.T("MALA_TITLE"), Theme = "estante",
		OnClose = function()
			shell, repaint, ticking = nil, nil, false
		end,
	})
	shell = panel
	local body = panel.Body
	local cards: { Card } = {}
	for slot = 1, M.Slots do
		local frame = UI.create("Frame", { Name = "Place" .. slot, BackgroundTransparency = 1, ZIndex = 5, Parent = body })
		cards[slot] = { Frame = frame, Rim = Toy.Plate(frame, KRAFT, 0.5), Parts = {}, Kind = "?", Text = nil, Fill = nil, Ready = 0 }
	end
	local head = UI.label({ Name = "Finds", Text = "", Font = UI.TitleFont, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6, Parent = body })
	local foot = UI.create("Frame", { Name = "About", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = body })
	local footRim = Toy.Plate(foot, C.Action, 0.42)
	local footName, footText = say(foot, "FindName", "", 6, true), say(foot, "FindText", "", 6)
	local tiles: { [string]: Instance } = {}
	local show: () -> ()

	-- um lugar da bancada: a mala com o que ela pode trazer, ou o lugar vago
	local function fill(slot: number, one: MalaRules.Mala?, state: MalaRules.State, w: number, h: number, narrow: boolean, hint: boolean)
		local card = cards[slot]
		for _, old in card.Parts do
			old:Destroy()
		end
		table.clear(card.Parts)
		card.Text, card.Fill, card.Ready = nil, nil, 0
		local host = card.Frame
		local function put(object: any): any
			table.insert(card.Parts, object)
			return object
		end
		-- em pé: o desenho de um lado, o resto do outro; deitado: o desenho no alto e o resto embaixo
		local side = if narrow then h - 28 else w - 28
		local x, wide = if narrow then side + 26 else 14, if narrow then w - side - 40 else w - 28
		if not one then
			card.Rim(KRAFT)
			local size = if narrow then side * 0.8 else w * 0.56
			put(MalaModel.Picture(host, "MalaComum", {
				AnchorPoint = Vector2.new(0.5, 0.5), Position = if narrow then UDim2.new(0, 14 + side / 2, 0.5, 0) else UDim2.new(0.5, 0, 0.5, if hint then -34 else -14), Size = UDim2.fromOffset(size, size), ZIndex = 6,
			}, VACANT))
			local spot = put(say(host, "Vacant", Locale.T("MALA_SPOT"), 7, true))
			local how = if hint then put(say(host, "How", Locale.T("MALA_HOW"), 7)) else nil
			if narrow then
				spot.Position, spot.Size = UDim2.fromOffset(x, h / 2 - (if how then 62 else 18)), UDim2.fromOffset(wide, 36)
			else
				spot.Position, spot.Size = UDim2.new(0, 14, 1, if how then -104 else -66), UDim2.new(1, -28, 0, 34)
			end
			if how then
				how.Position, how.Size = if narrow then UDim2.fromOffset(x, h / 2 - 18) else UDim2.new(0, 16, 1, -68), if narrow then UDim2.fromOffset(wide, 60) else UDim2.new(1, -32, 0, 56)
			end
			return
		end
		local tint = TINT[one.Kind]
		card.Rim(tint)
		local tall = if narrow then K.ButtonTall else K.Button
		local y = h - tall - 12 -- o botão, ou a barra do tempo
		local lines = if narrow then 0 else 2 * K.Line + 6
		local artY, artH = if narrow then 14 else 12, if narrow then side else y - lines - 28
		put(PanelKit.Plate(host, "Art", tint, { Position = UDim2.fromOffset(14, artY), Size = UDim2.fromOffset(side, artH), Radius = 14, ZIndex = 6 }))
		-- deitado, o nome vai por cima do alto do desenho e a mala fica logo embaixo dele
		local size = if narrow then side * 1.02 else artH * 1.12
		local picture = put(MalaModel.Picture(host, "Mala" .. one.Kind, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(14 + side / 2, artY + artH * (if narrow then 0.5 else 0.62)), Size = UDim2.fromOffset(size, size), ZIndex = 7 }))
		put(UI.label({ Name = "KindName", Position = UDim2.fromOffset(x, if narrow then 10 else 15), Size = UDim2.fromOffset(wide, K.Name), Text = Locale.T("MALA_NAME_" .. one.Kind), Font = UI.TitleFont, TextColor3 = if narrow then tint else Color3.new(1, 1, 1), StrokeThickness = 3, ZIndex = 8, Parent = host }))

		-- o que tem dentro: o dinheiro é certo; o achado tem uma chance
		local worth = latest and latest.Malas and latest.Malas.Worth and latest.Malas.Worth[one.Kind]
		local chipY = if narrow then 14 + K.Name else y - lines - 8
		local chipW, chipH = if narrow then (wide - 8) / 2 else wide, if narrow then y - chipY - 8 else K.Line
		local cash = put(chip(host, "Cash", "malote", if type(worth) == "number" then PanelKit.Money(worth) else "$", Locale.T("MALA_CASH_SURE"), tint, not narrow))
		cash.Position, cash.Size = UDim2.fromOffset(x, chipY), UDim2.fromOffset(chipW, chipH)
		local rich = #MalaRules.Best(state.Found, one.Kind, MalaRules.Promised(state)) == 0 -- já tem todos os que ela traria
		local find = put(chip(host, "Find", if one.Find then "" else "kit_i_estrela", Locale.T("MALA_FIND_CHANCE", { n = math.floor(M.Kinds[one.Kind].Find * 100 + 0.5) }),
			if one.Find then Locale.T("ACHADO_" .. one.Find) elseif rich then Locale.T("MALA_FIND_MORE", { n = math.floor(M.Twice * 100 + 0.5) }) else Locale.T("MALA_FIND_WHAT"), tint, not narrow))
		if one.Find then -- o achado prometido: só o vulto dele, para a surpresa ficar para a hora de abrir
			local small = if narrow then 50 else 38
			MalaModel.Picture(find, "Achado" .. one.Find, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, if narrow then 28 else 22, 0.5, 0), Size = UDim2.fromOffset(small, small), ZIndex = 9 }, 0.85)
		end
		find.Position, find.Size = if narrow then UDim2.fromOffset(x + chipW + 8, chipY) else UDim2.fromOffset(x, chipY + chipH + 6), UDim2.fromOffset(chipW, chipH)

		if one.Ready + 1 <= Workspace:GetServerTimeNow() then
			local button = put(UI.button({ Name = if panel.Body:FindFirstChild("Primary", true) then "Open" else "Primary", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(wide, tall), BackgroundColor3 = C.Buy, Radius = 14, ZIndex = 8, Parent = host }, Locale.T("MALA_OPEN"), function()
				PanelKit.CloseCurrent()
				open(slot)
			end))
			if not UI.lessMotion() then
				UI.pulse(button)
				UI.pulse(picture, 0.14)
			end
		else
			-- o cadeado, e o tempo por cima da barra: só o número, para a barra aparecer
			local tube, level = Toy.Tube(host, { Name = "Clock", Position = UDim2.fromOffset(x, y + 5), Size = UDim2.new(0, wide, 0, tall - 10), ZIndex = 8 }, tint)
			put(tube)
			put(PanelKit.Sticker(host, "Lock", "kit_i_cadeado", UDim2.fromOffset(x + tall * 0.42, y + tall / 2 - 1), tall * 0.94, 12, -8))
			local text = put(UI.label({ Name = "Left", Position = UDim2.fromOffset(x + tall * 0.9, y + 8), Size = UDim2.fromOffset(wide - tall * 1.2, tall - 16), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 11, Parent = host }))
			card.Text, card.Fill, card.Ready = text, level, one.Ready
		end
	end

	-- o tempo que falta; devolve true quando uma mala acabou de destrancar
	local function clock(): boolean
		local now, turned = Workspace:GetServerTimeNow(), false
		for _, card in cards do
			if card.Text then
				local left = card.Ready - now
				card.Text.Text = MalaRules.Clock(left)
				if card.Fill then
					card.Fill(math.clamp(1 - left / M.Kinds[card.Kind].Time, 0, 1)) -- (a do amanhã pode esperar mais que o tempo dela: até o dia virar)
				end
				turned = turned or left <= -1
			end
		end
		return turned
	end

	local function about(state: MalaRules.State)
		local id, held = picked, MalaRules.At(state, 0)
		if not id then
			if held then -- a que espera com o Zé, enquanto a pessoa não escolhe um achado
				footRim(TINT[held.Kind])
				footName.Text, footText.Text = Locale.T("MALA_NAME_" .. held.Kind), Locale.T("MALA_HELD")
			end
			return
		end
		local kind = M.Finds[MalaRules.Hook[id]].Kind
		footRim(TINT[kind])
		footName.Text = if state.Found[id] then Locale.T("ACHADO_" .. id) else Locale.T("MALA_FIND_MISSING")
		footText.Text = if state.Found[id] then Locale.T("ACHADO_SAY_" .. id) else Locale.T("MALA_FIND_FROM", { name = Locale.T("MALA_NAME_" .. kind) })
	end

	local drawn, fits = "", ""
	function show()
		local state = mine()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < K.NarrowW
		local gap = K.Gap
		local footH = if narrow then K.FootTall else K.Foot
		local cols = if narrow then 4 else 8
		local tile = if narrow then math.min(118, (wide - (cols - 1) * gap) / cols) else K.Tile
		local rows = #M.Finds / cols
		local below = K.Head + rows * tile + (rows - 1) * gap + gap + footH
		local cardW = if narrow then wide else (wide - (M.Slots - 1) * gap) / M.Slots
		local cardH = if narrow then math.min(K.Row, (high - below - K.Top - M.Slots * gap) / M.Slots) else math.min(K.Card, high - below - K.Top - gap)
		local place = table.concat({ wide, high, MalaRules.Encode(state), tostring(latest and latest.Malas and latest.Malas.Worth and latest.Malas.Worth.Comum) }, "|")
		local ready = {}
		for slot = 1, M.Slots do
			local one = MalaRules.At(state, slot)
			ready[slot] = if one and one.Ready + 1 <= Workspace:GetServerTimeNow() then "1" else "0"
		end
		local key = place .. table.concat(ready)
		if key ~= drawn then
			drawn = key
			local hinted = false
			for slot, card in cards do
				local one = MalaRules.At(state, slot)
				card.Kind = if one then one.Kind else ""
				card.Frame.Position = if narrow then UDim2.fromOffset(0, K.Top + (slot - 1) * (cardH + gap)) else UDim2.fromOffset((slot - 1) * (cardW + gap), K.Top)
				card.Frame.Size = UDim2.fromOffset(cardW, cardH)
				fill(slot, one, state, cardW, cardH, narrow, not one and not hinted)
				hinted = hinted or not one
			end
		end

		-- a coleção: os achados nos ganchos deles; o que falta é um vulto
		local held = MalaRules.At(state, 0) ~= nil
		local finds = wide .. "|" .. high .. "|" .. tostring(held) .. MalaRules.Encode({ List = {}, Dry = 0, Given = 0, Found = state.Found })
		if finds ~= fits then
			fits = finds
			local top = high - below
			head.Position, head.Size = UDim2.fromOffset(6, top), UDim2.fromOffset(wide - 12, K.Head - 4)
			head.Text = Locale.T("MALA_FINDS", { have = MalaRules.Count(state.Found), all = #M.Finds })
			for _, old in tiles do
				old:Destroy()
			end
			table.clear(tiles)
			local left = (wide - cols * tile - (cols - 1) * gap) / 2
			for i, find in M.Finds do
				local have, tint = state.Found[find.Id] == true, TINT[find.Kind]
				local button = UI.button({
					Name = find.Id, Position = UDim2.fromOffset(left + (i - 1) % cols * (tile + gap), top + K.Head + (i - 1) // cols * (tile + gap)), Size = UDim2.fromOffset(tile, tile), BackgroundColor3 = if have then PAPER else KRAFT, Radius = 16, Skin = false, ZIndex = 6, Parent = body,
				}, "", function()
					picked = find.Id
					about(mine())
				end)
				button:SetAttribute("PressSound", "UiTab");
				(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = if have then tint else INK
				MalaModel.Picture(button, "Achado" .. find.Id, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.new(1, -8, 1, -8), ZIndex = 7 }, if have then nil else MISSING)
				tiles[find.Id] = button
			end
			foot.Size = UDim2.new(1, 0, 0, footH)
			if narrow then
				footName.Position, footName.Size = UDim2.fromOffset(18, 8), UDim2.new(1, -36, 0, 32)
				footText.Position, footText.Size = UDim2.fromOffset(18, 42), UDim2.new(1, -36, 0, 34)
			else
				footName.Position, footName.Size = UDim2.fromOffset(20, 7), UDim2.new(0.34, -24, 1, -14)
				footText.Position, footText.Size = UDim2.new(0.34, 6, 0, 7), UDim2.new(0.66, -26, 1, -14)
			end
			footName.TextXAlignment, footText.TextXAlignment = Enum.TextXAlignment.Left, Enum.TextXAlignment.Left
			if not picked and not held then -- começa no último que ganhou (ou no primeiro que falta)
				for _, find in M.Finds do
					if state.Found[find.Id] or not picked then
						picked = find.Id
					end
				end
			end
			about(state)
		end
		clock()
	end
	show()
	panel.Fitted.Event:Connect(show)
	repaint = show
	task.spawn(function()
		while ticking do
			task.wait(0.5)
			if ticking and clock() then
				show()
			end
		end
	end)
end

return MalaPanel
