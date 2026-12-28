--[[
	GiftPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	PRESENTES (Config.Gifts): o balcão do pombo-correio, que pousa na faixa, com um cartão para cada um dos doze de hoje. Cada cartão mostra a embalagem, o
	que vem nela (nada de surpresa nem de sorteio) e, pendurado no pé, o tempo de jogo em que ela abre; o próximo tem o aro dourado e a barra contando; o
	pronto pula, com o PEGAR; o que já foi fica apagado, aberto e carimbado. Embaixo deles, a faixa do presente da comunidade (ClubStrip) e, no pé, os
	biscoitos de ouro e o próximo visual raro do cachorro. Só mostra: quem conta o tempo, decide e paga é o servidor.
	  GiftPanel.Open({ State, Looks, Take = função(k), Gallery = função() })   State = State.Gifts; Looks = State.Looks; Gallery abre os visuais
	  GiftPanel.Update(state, looks)     o State novo
	  GiftPanel.Tick()                   os tempos andam (quem chama: StarterPlayerScripts/Gifts)
	  GiftPanel.Opened(k, items)         pegou sem a cena do pombo: a embalagem estoura ali mesmo e o prêmio sai
	  GiftPanel.IsOpen(), GiftPanel.Close()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local ClubLook = require(Shared:WaitForChild("ClubLook"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local LookRules = require(Shared:WaitForChild("LookRules"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local Rules = require(Shared:WaitForChild("GiftScreenRules"))
local Club = require(script.Parent:WaitForChild("Club"))
local ClubStrip = require(script.Parent:WaitForChild("ClubStrip"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local GiftPanel = {}

local C = UI.Colors
local L = Config.UI.Gifts
local LIST = Config.Gifts.List
local BAND = ClubLook.Strip
local WIDE = 150 -- o cartão das medidas do Config: o que está no pé cresce com ele
local STAMP = Color3.fromHex("#E0263A")
local TILT = { -9, 7, -6, 10, -8, 6, -10, 8, -7, 9, -6, 7 } -- cada carimbo torto do seu jeito
local SHOW = 1.25 -- (s) a embalagem estourando ali mesmo

type Cell = { Paint: (Rules.Cell) -> (), Place: (number, number, number, number) -> (), Clock: (Rules.Cell) -> (), Burst: ({ any }) -> (), Still: () -> (), Frame: Frame }

local options: any = nil
local shell: PanelKit.PanelShell? = nil
local cells: { Cell } = {}
local shown: { string } = {} -- como cada nicho está pintado agora
local busy: { [number]: number } = {} -- estourando ali mesmo até esta hora
local paintFoot: (() -> ())? = nil
local strip: ClubStrip.Strip? = nil -- a faixa da comunidade (nil = desligada)
local band = 0 -- quanto ela ocupa, com a folga

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- um movimento que fica se repetindo enquanto o objeto existir
local function forever(object: Instance, info: TweenInfo, goal: { [string]: any }): Tween?
	if UI.lessMotion() then
		return nil
	end
	local tween = TweenService:Create(object, info, goal)
	tween:Play()
	return tween
end

---------------------------------------------------------------------
-- Um cartão
---------------------------------------------------------------------

local function buildCell(body: Instance, k: number, press: () -> ()): Cell
	local frame = UI.bare({ Name = "Gift" .. k, Selectable = false, ZIndex = 4, Parent = body }, "", press)
	frame:SetAttribute("PressSound", "")
	local ring = UI.create("Frame", { Name = "Ring", Position = UDim2.fromOffset(-6, -6), BackgroundTransparency = 1, Skin = false, Visible = false, ZIndex = 3, Parent = frame }, { UI.corner(20), UI.border(C.Action, 4) })
	local paper = Toy.Card(frame, { Name = "Paper", ZIndex = 4 }, L.Tones[k])
	local inside = UI.create("Frame", { Name = "Inside", Position = UDim2.fromOffset(5, 5), Size = UDim2.new(1, -10, 1, -14), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 2, Parent = paper })
	local rays = Toy.Image(inside, "Rays", "kit_raios", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.46), ImageTransparency = 0.45, ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 2 })
	Toy.Dots(paper, 80)
	local pack = Toy.Image(frame, "Pack", "pac_" .. k, { AnchorPoint = Vector2.new(0.5, 1), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
	-- o que vem nela, na frente da embalagem
	local chips = UI.create("Frame", { Name = "Chips", BackgroundTransparency = 1, ZIndex = 8, Parent = frame })
	-- pendurado no pé: o tempo; no próximo, a barra enchendo; no pronto, o PEGAR
	local tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), BackgroundColor3 = C.Ink, Skin = false, ZIndex = 7, Parent = frame }, { UI.corner(10), UI.border(C.Ink, 3) })
	local tube: Frame? = nil
	local fill: ((number, Color3?, number?) -> ())? = nil
	local mark = UI.label({ Name = "Mark", AnchorPoint = Vector2.new(0.5, 0.5), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 10, Parent = frame })
	local go = UI.create("Frame", { Name = "Go", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), BackgroundColor3 = C.Buy, ZIndex = 9, Visible = false, Parent = frame }, { UI.corner(14), UI.border(C.Ink, 4) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.new(1, -14, 0.66, 0), Text = Locale.T("GIFTS_TAKE"), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 10, Parent = go })
	-- o carimbo do que já foi
	local stamp = UI.create("Frame", { Name = "Stamp", AnchorPoint = Vector2.new(0.5, 1), Rotation = TILT[k], BackgroundColor3 = C.White, Skin = false, Visible = false, ZIndex = 9, Parent = frame }, { UI.corner(10), UI.border(STAMP, 4) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -12, 0.78, 0), Text = Locale.T("CARD_TAKEN"), Font = UI.TitleFont, TextColor3 = STAMP, StrokeThickness = 0, ZIndex = 10, Parent = stamp })

	local wide, high, s = 0, 0, 1
	local dance: { Tween } = {}
	local look, written = "", ""
	local cell = { Frame = frame } :: any

	local function rest(): UDim2 -- a embalagem em pé, em cima do que está pendurado
		return UDim2.fromOffset(wide / 2, high - (L.Foot + 1) * s)
	end
	local function still()
		for _, tween in dance do
			tween:Cancel()
		end
		table.clear(dance)
		pack.Position, pack.Rotation = rest(), 0
	end
	cell.Still = still
	local function jump()
		still()
		local info = TweenInfo.new(L.HopTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, -1, true)
		for _, tween in { forever(pack, info, { Position = rest() - UDim2.fromOffset(0, L.Hop) }), forever(rays, TweenInfo.new(16, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, -1), { Rotation = 360 }) } do
			table.insert(dance, tween :: any)
		end
	end

	-- os desenhos do que vem: o dinheiro em números, o resto com a figurinha
	local function prizes(items: { any })
		local text = ""
		for _, item in items do
			text ..= item.Icon .. item.Amount .. ";"
		end
		if text == written then
			return
		end
		written = text
		chips:ClearAllChildren()
		local size = L.Chip * s
		local letter = L.ChipText * s
		local parts: { { W: number, Make: (number) -> () } } = {}
		local total = 0
		for i, item in items do
			local money = item.Kind == "Money"
			local words = if money then PrizeWords.Amount(item) elseif item.Amount > 1 then tostring(item.Amount) else ""
			local long = if words == "" then 0 else TextService:GetTextSize(words, letter, UI.TitleFont, Vector2.new(4000, 400)).X + 4
			local w = (if money then 0 else size) + long
			table.insert(parts, { W = w, Make = function(x: number)
				if not money then
					PanelKit.Sticker(chips, "Icon" .. i, item.Icon, UDim2.new(0, x + size / 2, 0.5, 0), size, 8)
				end
				if words ~= "" then
					UI.label({
						Name = "Amount" .. i, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, x + (if money then 0 else size - 2), 0.5, 0), Size = UDim2.fromOffset(long, letter), Text = words,
						Font = UI.TitleFont, TextColor3 = if money then C.Gain else C.White, StrokeThickness = 3.5, ZIndex = 9, Parent = chips,
					})
				end
			end })
			total += w + (if i > 1 then 5 else 0)
		end
		local x = (wide - total) / 2
		for _, part in parts do
			part.Make(x)
			x += part.W + 5
		end
	end

	-- a barra do próximo só existe nele (e muda de tamanho com o cartão)
	local function bar(on: boolean)
		if tube and not on then
			tube:Destroy()
			tube, fill = nil, nil
		elseif on and not tube then
			tube, fill = Toy.Tube(frame, { Name = "Tube", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(wide - 8, L.Foot * s - 2), ZIndex = 7 }, C.Buy)
		end
	end

	function cell.Place(x: number, y: number, w: number, h: number)
		wide, high, s = w, h, math.min(1.3, w / WIDE)
		frame.Position, frame.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
		paper.Size, ring.Size = UDim2.new(1, 0, 1, -L.Drop), UDim2.new(1, 12, 1, 12 - L.Drop)
		rays.Size = UDim2.fromOffset(math.max(w, h) * 1.5, math.max(w, h) * 1.5)
		local size = math.min(w * L.Art, h - (L.Foot + 10) * s)
		pack.Size = UDim2.fromOffset(size, size)
		local letter = L.Mark * s
		mark.Position, mark.Size = UDim2.new(0.5, 0, 1, -L.Foot * s / 2), UDim2.new(1, -24, 0, letter)
		tag.Size = UDim2.fromOffset(w * 0.72, (L.Foot - 4) * s)
		chips.Size = UDim2.new(1, 0, 0, L.Chip * s)
		go.Size = UDim2.fromOffset(w - 8, (L.Foot + 8) * s)
		stamp.Position, stamp.Size = UDim2.new(0.5, 0, 1, -L.Drop * s - 8), UDim2.fromOffset(w * 0.76, 40 * s)
		bar(false)
		written, look = "", ""
	end

	-- só o que muda de segundo em segundo
	function cell.Clock(at: Rules.Cell)
		mark.Text = if at.Look == "next" then Rules.Clock(at.Left) else Rules.Mark(at.At)
		if fill then
			fill(at.Part)
		end
	end

	function cell.Paint(at: Rules.Cell)
		if at.Look ~= look then
			look = at.Look
			local taken, ready = look == "taken", look == "ready"
			Skin.Tone(paper, if taken then "Noite" else L.Tones[k])
			rays.Visible, go.Visible, stamp.Visible, rays.ImageTransparency = ready, ready, taken, 0.45
			bar(look == "next")
			ring.Visible, tag.Visible, mark.Visible, chips.Visible = look == "next", look == "wait", not ready and not taken, not taken
			chips.Position = UDim2.new(0, 0, 1, -(L.Foot + (if ready then 9 else 3)) * s - chips.Size.Y.Offset) -- em cima do botão, no pronto
			pack.Image = AssetIds["pac_" .. k .. (if taken then "_aberto" else "")] or ""
			pack.ImageColor3 = if taken then Color3.fromRGB(150, 156, 190) else C.White
			pack.ZIndex = if ready then 7 else 5 -- a pronta pula para fora do cartão
			frame.Selectable = ready
			if ready then
				jump()
			else
				still()
			end
		end
		prizes(NatalScreenRules.Items(at.Items))
		cell.Clock(at)
	end

	-- pegou sem a cena: estoura, os raios acendem e giram mais depressa, o prêmio sobe, o carimbo cai
	function cell.Burst(items: { any })
		still()
		look = "" -- o State pode ter chegado antes da resposta, já com o carimbo: o Paint do fim pinta tudo de novo
		go.Visible, stamp.Visible, rays.Visible, chips.Visible = false, false, true, false
		pack.ImageColor3, pack.ZIndex = C.White, 7
		rays.ImageTransparency = 0
		local spin = forever(rays, TweenInfo.new(3, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, -1), { Rotation = rays.Rotation + 360 })
		if spin then
			table.insert(dance, spin)
		end
		UISound.Play("GiftPum")
		pack.Image = AssetIds["pac_" .. k .. "_aberto"] or ""
		UI.pulse(pack, 0.3)
		for _, item in items do
			if item.Kind == "Money" then -- as moedas voam para o dinheiro
				Toy.Coins(frame)
				break
			end
		end
		for i, item in items do
			local x = wide / 2 + (i - (#items + 1) / 2) * 62 * s
			local fly = PanelKit.Sticker(frame, "Prize" .. i, item.Icon, UDim2.fromOffset(x, high * 0.52), 64 * s, 12)
			local words = UI.label({
				Name = "PrizeText" .. i, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.86), Size = UDim2.fromOffset(wide, 28), Text = PrizeWords.Amount(item), Font = UI.TitleFont,
				TextColor3 = if item.Kind == "Money" then C.Gain else C.White, StrokeThickness = 4, ZIndex = 13, Parent = fly,
			})
			if not UI.lessMotion() then
				TweenService:Create(fly, TweenInfo.new(0.5, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(x, high * 0.26) }):Play()
			end
			task.delay(SHOW, function()
				if fly.Parent then
					UI.popOut(fly, 0.18)
				end
				words.Visible = false
			end)
		end
	end
	return cell
end

---------------------------------------------------------------------
-- O pé: os biscoitos de ouro e o próximo visual
---------------------------------------------------------------------

local function buildFoot(body: Instance, gallery: () -> ()): (() -> (), (number, number) -> ())
	local foot = Toy.Card(body, { Name = "Foot", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), ZIndex = 5 }, "Noite")
	local cookie = PanelKit.Sticker(foot, "Cookie", "biscoito_ouro", UDim2.new(0, 50, 0.5, -2), 78, 6, -8)
	local count = UI.label({ Name = "Count", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 90, 0.5, -2), Size = UDim2.fromOffset(74, 46), Text = "0", Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4, ZIndex = 6, Parent = foot })
	local face = Toy.Image(foot, "Look", "fera_1", { AnchorPoint = Vector2.new(0.5, 0.5), ScaleType = Enum.ScaleType.Fit, ZIndex = 6 })
	local name = UI.label({ Name = "Name", Text = "", Font = UI.TitleFont, TextColor3 = C.Paper, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 6, Parent = foot })
	local tube, fill, need = Toy.Tube(foot, { Name = "Tube", Size = UDim2.fromOffset(640, 32), ZIndex = 6 }, C.Action, "")
	local go = UI.button({ Name = "Gallery", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -14, 0.5, -3), Size = UDim2.fromOffset(L.GoW, L.GoH), BackgroundColor3 = C.Blue, ZIndex = 6, Parent = foot }, Locale.T("GIFTS_SEE"), gallery)
	local function place(wide: number, high: number)
		foot.Size = UDim2.fromOffset(wide, high)
		local x = 156 + L.Face / 2
		face.Position, face.Size = UDim2.new(0, x, 0.5, -2), UDim2.fromOffset(L.Face, L.Face)
		local from = x + L.Face / 2 + 10
		local long = wide - from - L.GoW - 32
		name.Position, name.Size = UDim2.new(0, from, 0.5, -35), UDim2.fromOffset(long, 28)
		tube.Position, tube.Size = UDim2.new(0, from - 2, 0.5, -3), UDim2.fromOffset(long, 32)
	end
	local had: number? = nil
	return function()
		local looks = LookRules.Clean(options.Looks)
		local coming = LookRules.Next(looks)
		count.Text = tostring(looks.Cookies)
		if had and looks.Cookies > had then
			UI.pulse(cookie, 0.35)
			UI.pulse(count, 0.25)
		end
		had = looks.Cookies
		local row = if coming then LookRules.Rig(coming.Kind) :: number - #Config.HomeGuards.Dog.Levels else #Config.HomeGuards.Dog.Looks
		face.Image = AssetIds["fera_" .. row] or ""
		name.Text = if coming then Locale.T("LOOK_" .. coming.Kind) else Locale.T("GIFTS_ALL_LOOKS")
		tube.Visible = coming ~= nil
		if coming then
			fill(math.min(1, coming.Have / coming.Need), nil, 0.4)
			if need then
				need.Text = math.min(coming.Have, coming.Need) .. "/" .. coming.Need
			end
			go.BackgroundColor3 = if coming.Have >= coming.Need then C.Buy else C.Blue
		end
	end, place
end

---------------------------------------------------------------------
-- O painel
---------------------------------------------------------------------

local function repaint()
	if not shell or not options then
		return
	end
	local done = true
	for k, at in Rules.Cells(options.State, now()) do
		if (busy[k] or 0) <= os.clock() then
			cells[k].Paint(at)
			if at.Look == "taken" and shown[k] == "burst" then -- acabou de estourar: agora o carimbo
				local stamp = cells[k].Frame:FindFirstChild("Stamp") :: GuiObject?
				if stamp then
					UI.pulse(stamp, 0.6)
				end
				UISound.Play("UiEquip")
			end
			shown[k] = at.Look
		end
		done = done and at.Look == "taken"
	end
	-- pegou os doze: a fita crepe atravessada no armário
	local tape = shell.Body:FindFirstChild("Tomorrow")
	if done and not tape then
		local wide, high = shell.Room()
		MissionBoard.Tape(shell.Body, "Tomorrow", Locale.T("GIFTS_TOMORROW"), UDim2.fromOffset(wide / 2, (high - L.FootH - band) / 2), math.min(560, wide * 0.86), 66, -4, 14)
	elseif tape and not done then
		tape:Destroy()
	end
	if paintFoot then
		paintFoot()
	end
	if strip then
		strip.Paint()
	end
end
Club.Changed = repaint -- entrou no grupo com a janela aberta

function GiftPanel.IsOpen(): boolean
	return shell ~= nil
end

function GiftPanel.Close()
	if shell then
		shell.Close()
	end
end

function GiftPanel.Update(state: any, looks: any)
	if options then
		options.State, options.Looks = state, looks
		repaint()
	end
end

function GiftPanel.Tick()
	if not shell or not options then
		return
	end
	for k, at in Rules.Cells(options.State, now()) do
		if at.Look ~= shown[k] and (busy[k] or 0) <= os.clock() then
			repaint() -- um ficou pronto (ou acabou de estourar)
			return
		elseif at.Look == "next" then
			cells[k].Clock(at)
		end
	end
end

function GiftPanel.Opened(k: number, items: { any })
	local cell = cells[k]
	if shell and cell then
		busy[k], shown[k] = os.clock() + SHOW, "burst"
		cell.Burst(items)
	end
end

function GiftPanel.Open(opts: any)
	options = opts
	table.clear(cells)
	table.clear(shown)
	table.clear(busy)
	local club = Club.View() ~= nil
	local panel = PanelKit.Shell({
		Name = "GiftPanel", Width = L.W, Height = if club then BAND.WindowH else L.H, TallHeight = L.TallH + (if club then BAND.HTall else 0), Title = Locale.T("GIFTS_TITLE"), Theme = "pombal",
		OnClose = function()
			shell, paintFoot, strip = nil, nil, nil
			for _, cell in cells do
				cell.Still() -- o que se repete não para sozinho
			end
		end,
	})
	shell = panel
	-- o dono da entrega chega voando e pousa na faixa
	local B = L.Bird
	local perch = UDim2.new(1, -B.X, 0, B.Y)
	local bird = Toy.Image(panel.Panel, "Pigeon", "pombo_correio", { AnchorPoint = Vector2.new(0.5, 1), Position = perch, Size = UDim2.fromOffset(B.Size, B.Size), ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
	if not UI.lessMotion() then
		bird.Position = perch - UDim2.fromOffset(-30, B.Drop)
		TweenService:Create(bird, TweenInfo.new(0.42, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, 0.12), { Position = perch }):Play()
	end
	for k in LIST do
		cells[k] = buildCell(panel.Body, k, function()
			if shown[k] == "ready" then
				opts.Take(k)
			else
				UISound.Play("UiDeny")
				UI.shake(cells[k].Frame:FindFirstChild("Pack") :: GuiObject)
			end
		end)
	end
	local dress, placeFoot = buildFoot(panel.Body, opts.Gallery)
	paintFoot = dress
	strip = ClubStrip.Build(panel.Body)
	local function place()
		local tape = panel.Body:FindFirstChild("Tomorrow")
		if tape then
			tape:Destroy() -- o painel mudou de tamanho: o repaint põe outra no lugar
		end
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		local cols = if narrow then L.TallCols else L.Cols
		local lines = math.ceil(#LIST / cols)
		placeFoot(wide, L.FootH)
		band = 0
		if strip then
			local tall = if narrow then BAND.HTall else BAND.H
			strip.Place(wide, tall, high - L.FootH - BAND.Gap - tall)
			band = tall + BAND.Gap
		end
		local w = (wide - (cols - 1) * L.Gap) / cols
		local h = (high - L.FootH - L.FootGap - (lines - 1) * L.Gap - band) / lines
		for k, cell in cells do
			cell.Place((k - 1) % cols * (w + L.Gap), (k - 1) // cols * (h + L.Gap), w, h)
		end
		table.clear(shown)
		repaint()
	end
	panel.Fitted.Event:Connect(place)
	place()
end

return GiftPanel
