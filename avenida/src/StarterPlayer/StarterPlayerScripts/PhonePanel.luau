--[[
	PhonePanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os GOLPES: um mural de cortiça (Toy, "mural") com a foto de cada loja do jogo (Shared/HeistBook), o nome, quanto paga e o perigo em
	sirenes acesas (o número da zona), mais duas fotos de atalho (Minha base e Ferro-Velho). A sugestão leva uma etiqueta; a
	loja fechada fica escura, com a hora em que volta carimbada; a arma recomendada só aparece enquanto falta.
	Tocar numa foto traça a rota (RouteGuide) e fecha o mural; tocar na que já está marcada para a rota. Só mostra e guia: quem decide se um
	roubo vale é o servidor.
	  PhonePanel.Toggle(aba?)       - abre ou fecha. Com State.Missions o mural tem abas: GOLPES, MISSÕES (MissionBoard) e, com State.Mark, MEU
	                                  CARTÃO (CardPanel)
	  PhonePanel.Show(aba, desenho?) - abre nela, ou passa para ela se já estiver aberto; desenho = o que o MEU CARTÃO mostra primeiro
	  PhonePanel.Update(snapshot)   - recebe o State (Weapons, Missions); com a aba MISSÕES aberta, refaz os papéis quando algo neles muda
	  PhonePanel.OnTake             - função chamada ao tocar em PEGAR: recebe o número da missão ou "Kit" (só pede; quem paga é o servidor)
	  PhonePanel.BaseTag            - função que diz o que a etiqueta da foto "Minha base" mostra (o tempo da mala: Malas.Tag), ou nil
	  PhonePanel.Wanted / Portrait  - a foto de quem roubou a pessoa, a primeira da fila (RevengeFX)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local RoboRules = require(Shared:WaitForChild("RoboRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local cardLoaded, CardPanel = pcall(function() -- o cartão do ladrão: se ele falhar, o mural continua com as outras abas
	return require(script.Parent:WaitForChild("CardPanel")) :: any
end)
if not cardLoaded then
	warn("[PhonePanel] CardPanel falhou ao carregar:", CardPanel)
end

local PhonePanel = {}
PhonePanel.OnTake = nil :: ((number | string) -> ())?
PhonePanel.BaseTag = nil :: (() -> string?)?
-- a vingança (o RevengeFX põe): quem está marcado e no servidor agora, e o retrato de verdade dele
PhonePanel.Wanted = nil :: (() -> { Id: number, Name: string, Took: number, Plot: number }?)?
PhonePanel.Portrait = nil :: ((Instance, number, { [string]: any }) -> GuiObject)?
PhonePanel.Pages = {} :: { [string]: (open: any) -> () } -- as outras abas do mural: a QUADRILHA (GangPanel)

local C = UI.Colors
local S = Config.UI.Phone
local PIN = { "#FF3B4A", "#FFC927", "#2F8DF0", "#35C45E" } -- os alfinetes, um de cada cor na fila

local weapons: any = nil
local missions: any = nil -- State.Missions; sem ele (tutorial, servidor antigo) o celular é só os golpes, sem abas
local shell: PanelKit.PanelShell? = nil
local redraw: (() -> ())? = nil -- só com a aba MISSÕES aberta
local card: any = nil -- { Mark = State.Mark, Farm, Weapons }: o cartão do ladrão; sem ele, sem a aba
local recard: ((any) -> ())? = nil -- só com a aba MEU CARTÃO aberta
local turn: ((string) -> ())? = nil -- troca a aba do mural aberto

type Tile = { Goal: string, Heist: HeistBook.Heist?, Button: TextButton, Act: TextLabel, Shade: Frame, Ring: ImageLabel, Tag: Frame, Shot: ImageLabel, Weapon: Frame? }

-- a foto de papel (o "foto" do art/telas3d/pecas.py): 240 x 262, a imagem em 14, 14 com 212 x 150
local PAPER, SHOT = Vector2.new(240, 262), { 14, 14, 212, 150 }
local function at(x: number, y: number): UDim2
	return UDim2.fromScale(x / PAPER.X, y / PAPER.Y)
end

local function build(list: Instance, goal: string, order: number): Tile
	local heist = HeistBook.Find(goal)
	local tile: any = { Goal = goal, Heist = heist }
	local button, act = UI.button({ Name = goal, BackgroundColor3 = C.Paper, Skin = false, Radius = 10, ZIndex = 4, Rotation = ({ -1.6, 1.2, -0.7, 1.8, -1.2 })[order % 5 + 1], Parent = list }, "", function()
		tile.Press()
	end)
	button.Lid:Destroy()
	tile.Button, tile.Act = button, act
	Toy.Shadow(button, 0.6, 7, 2)
	tile.Shot = Toy.Image(button, "Picture", "toy_foto_" .. string.lower(goal), { Position = at(SHOT[1], SHOT[2]), Size = at(SHOT[3], SHOT[4]), ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local paper = Toy.Image(button, "Photo", "toy_foto", { Position = at(-6, -6), Size = at(252, 274), Visible = false, ZIndex = 5 })
	Skin.When(function()
		if button.Parent then
			paper.Visible, button.BackgroundTransparency = true, 1;
			(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false
		end
	end)
	local pin = Toy.Image(button, "Pin", "toy_pino", { AnchorPoint = Vector2.new(0.5, 0.5), Position = at(120, 4), Size = at(38, 38), ZIndex = 8 })
	pin.ImageColor3 = Color3.fromHex(PIN[order % #PIN + 1])
	local function label(name: string, x: number, y: number, w: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.Font, props.ZIndex, props.Parent = name, at(x, y), at(w, h), UI.TitleFont, props.ZIndex or 6, button
		return UI.label(props)
	end
	label("Title", 16, 171, 208, 33, { Text = UI.upper(RouteGuide.Name(goal)), TextColor3 = C.Ink, StrokeThickness = 0 })
	if heist then
		-- o perigo: só as sirenes acesas (o número da zona), à direita do prêmio
		local step = 21
		for i = 1, heist.Danger do
			PanelKit.Sticker(button, "Danger" .. i, "sirene", at(222 - 15 - (heist.Danger - i) * step, 229), 10, 6).Size = at(33, 33)
		end
		label("Prize", 18, 209, 208 - 12 - heist.Danger * step, 42, { Text = "$" .. PanelKit.Full(heist.Money), TextColor3 = C.Buy, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left })
		-- a arma recomendada: só aparece enquanto falta
		local want = UI.create("Frame", { Name = "Weapon", AnchorPoint = Vector2.new(1, 1), Position = at(230, 168), Size = at(58, 58), BackgroundColor3 = C.Paper, Skin = false, ZIndex = 6, Parent = button }, { UI.corner(99), UI.border(C.Danger, 3) })
		PanelKit.Sticker(want, "Icon", ShopView.WeaponIcons[heist.Weapon], UDim2.fromScale(0.5, 0.5), 10, 7).Size = UDim2.fromScale(1.05, 1.05)
		tile.Weapon = want
	end
	tile.Tag = UI.create("Frame", { Name = "Tag", Position = at(-8, 18), Size = at(126, 40), Rotation = -6, BackgroundColor3 = C.Action, Skin = false, ZIndex = 7, Visible = false, Parent = button }, { UI.corner(8), UI.border(C.Ink, 3) })
	UI.label({ Name = "TagText", Position = UDim2.fromScale(0.06, 0.12), Size = UDim2.fromScale(0.88, 0.76), Text = Locale.T("PHONE_PICK"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tile.Tag })
	-- fechada: a foto escurece e o aviso vem carimbado; marcada: um círculo de canetão em volta da foto
	tile.Ring = Toy.Image(button, "Ring", "toy_rabisco", { Position = at(-12, -14), Size = at(264, 196), Rotation = -4, ZIndex = 7, Visible = false })
	tile.Shade = UI.create("Frame", { Name = "Shade", Position = at(SHOT[1], SHOT[2]), Size = at(SHOT[3], SHOT[4]), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.45, BorderSizePixel = 0, ZIndex = 5, Visible = false, Parent = button })
	act.Position, act.Size, act.ZIndex, act.Rotation = at(18, 58), at(204, 62), 7, -5
	return tile
end

-- a foto de quem roubou a pessoa vem primeiro, com "+50%". O mural não cresce: se ela abrisse mais uma fila, a foto do ferro-velho dá o lugar
local function wantedFirst(list: Instance, tiles: { Tile }, wanted: any)
	local tile = build(list, "Plot" .. wanted.Plot, 0) :: any
	tile.Wanted = true
	tile.Shot.Visible = false
	UI.create("Frame", {
		Name = "Wall", Position = at(SHOT[1], SHOT[2]), Size = at(SHOT[3], SHOT[4]), BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, ZIndex = 4, Parent = tile.Button,
	}, { UI.create("UIGradient", { Color = ColorSequence.new(Color3.fromHex("#E2C292"), Color3.fromHex("#B68A5A")), Rotation = 90 }) })
	if PhonePanel.Portrait then
		-- (um pouco para a direita: o "+50%" fica do lado da cara, não em cima dela)
		PhonePanel.Portrait(tile.Button, wanted.Id, { Position = at(SHOT[1] + 56, SHOT[2]), Size = at(SHOT[3] - 56, SHOT[4]), ZIndex = 4 })
	end
	UI.label({
		Name = "Prize", Position = at(18, 209), Size = at(208, 42), Text = Locale.T("REVENGE_TOOK", { amount = PanelKit.Full(wanted.Took) }), Font = UI.TitleFont, TextColor3 = C.Danger, StrokeThickness = 3, ZIndex = 6, Parent = tile.Button,
	})
	table.insert(tiles, 1, tile)
	if (#tiles - 1) % S.NarrowCols == 0 or (#tiles - 1) % S.Cols == 0 then
		local last = table.remove(tiles) :: Tile
		last.Button:Destroy()
	end
end

local function refresh(tiles: { Tile })
	local marked = RouteGuide.Marked()
	local pick = if RouteGuide.Playing()
		then HeistBook.Pick(weapons, function(h)
			return RouteGuide.StateOf(h) == "open"
		end)
		else nil
	for _, tile in tiles do
		local heist = tile.Heist
		local mine = marked == tile.Goal
		local state, left = "open", nil :: number?
		if heist then
			state, left = RouteGuide.StateOf(heist)
			-- a arma é só a recomendada (a da placa da loja): sem ela o golpe continua possível
			local want = tile.Weapon
			if want then
				want.Visible = not HeistBook.Ready(heist, weapons)
			end
		end
		local open = state == "open"
		local time = { time = Locale.Time(left or 0) }
		tile.Act.Text = if mine
			then Locale.T("PHONE_STOP")
			elseif open then Locale.T("PHONE_GO")
			elseif state == "closed" then Locale.T("PHONE_CLOSED", time)
			elseif state == "wait" then Locale.T("PHONE_WAIT", time)
			else Locale.T("PHONE_BUSY")
		tile.Act.TextColor3 = if mine then C.Action else C.White
		tile.Act.Visible, tile.Shade.Visible, tile.Ring.Visible = mine or not open, not open and not mine, mine
		tile.Tag.Visible = open and not mine and pick ~= nil and pick.Id == tile.Goal -- a etiqueta é só da sugestão
		local count = if tile.Goal == "Base" and PhonePanel.BaseTag then PhonePanel.BaseTag() else nil -- e, na da base, o tempo da mala
		if (tile :: any).Wanted and not mine then -- a de quem me roubou: quanto a mais ela paga
			count = Locale.T("REVENGE_TAG", { n = math.floor(Config.Revenge.Share * 100 + 0.5) })
		end
		if count then
			(tile.Tag:FindFirstChild("TagText") :: TextLabel).Text, tile.Tag.Visible = count, true
		end
		tile.Button:SetAttribute("State", if open or mine then nil else "gray")
	end
end

-- traça a rota até um alvo e fecha o mural; `picture` = o desenho que voa até o cartão da rota
local function go(goal: string, heist: HeistBook.Heist?, picture: GuiObject)
	if not RouteGuide.Playing() then
		PanelKit.Toast("PHONE_TUTORIAL", "info")
		return
	end
	if heist then
		local state, left = RouteGuide.StateOf(heist)
		if state == "busy" then
			PanelKit.Toast("PHONE_BUSY_TOAST")
			return
		elseif state ~= "open" then
			PanelKit.Toast("PHONE_CLOSED_TOAST", "bad", { shop = RouteGuide.Name(goal), time = Locale.Time(left or 0) })
			return
		end
	end
	RouteGuide.Fly(RouteGuide.Icon(goal), picture.AbsolutePosition, picture.AbsoluteSize)
	RouteGuide.Mark(goal)
	if shell then
		shell.Close()
	end
end

local function press(tile: Tile)
	if RouteGuide.Marked() == tile.Goal then
		RouteGuide.Mark(nil)
		return
	end
	go(tile.Goal, tile.Heist, tile.Shot)
end

-- o que se vê nos papéis. O State chega a toda hora (o dinheiro sobe): sem isto os botões seriam refeitos debaixo do dedo
local function mark(state: any): string
	local parts = { tostring(state.Kit) }
	for _, m in state.List do
		table.insert(parts, table.concat({ m.Kind, m.Goal, m.Have, m.Money, tostring(m.Paid) }, " "))
	end
	return table.concat(parts, "|")
end

function PhonePanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		weapons = snapshot.Weapons
		local before = missions
		missions = if type(snapshot.Missions) == "table" then snapshot.Missions else nil
		if missions then
			missions.At = os.clock() -- o relógio das novas anda daqui
		end
		if redraw and missions and (before == nil or mark(before) ~= mark(missions)) then
			redraw()
		end
		card = if cardLoaded and type(snapshot.Mark) == "table" then { Mark = snapshot.Mark, Farm = snapshot.Farm, Weapons = snapshot.Weapons } else nil
		if recard and card then
			recard(card)
		end
	end
end

-- o DELEGADO ROBÔ no mural: no sábado, quanto falta para ele cair; nos outros dias, o convite
local function roboLine(now: number): string
	if workspace:FindFirstChild("DelegadoRobo") then
		return Locale.T("ROBO_BOARD_NOW")
	elseif RoboRules.Board(now) == "today" then
		local left = RoboRules.Next(now) - now
		return Locale.T("ROBO_BOARD_TODAY", { time = if left < 3600 then Locale.Time(left) else string.format("%dh%02d", left // 3600, left % 3600 // 60) })
	end
	return Locale.T("ROBO_BOARD_WEEK")
end

-- a página dos golpes
local function heists(open: PanelKit.PanelShell)
	local list = PanelKit.Scroller({ Name = "Tiles", Position = UDim2.fromOffset(-10, if missions then 0 else -14), Size = UDim2.new(1, 20, 1, if missions then 10 else 24), ZIndex = 3, Parent = open.Body }, { UI.create("UIPadding", { PaddingLeft = UDim.new(0, 10), PaddingTop = UDim.new(0, 16), PaddingRight = UDim.new(0, 10), PaddingBottom = UDim.new(0, 10) }) })
	-- quanto falta para a corrida da avenida: a mesma conta da placa da praça
	local raceH = Config.UI.Race.PhoneH
	local race = UI.label({ Name = "Race", Size = UDim2.new(1, 0, 0, raceH - 6), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3, ZIndex = 4, Parent = list })
	local robo: TextLabel? = nil
	local topH = raceH
	if Config.Robo.Enabled then
		robo = UI.label({ Name = "Robo", Position = UDim2.fromOffset(0, raceH - 4), Size = UDim2.new(1, 0, 0, raceH - 6), Text = "", Font = UI.TitleFont, TextColor3 = C.Gold, StrokeThickness = 3, ZIndex = 4, Parent = list })
		topH = raceH * 2 - 4
	end
	local tiles: { Tile } = {}
	for _, heist in HeistBook.All() do -- as grandes, o museu e as lojinhas, do que paga menos ao que paga mais (a lista rola)
		table.insert(tiles, build(list, heist.Id, #tiles))
	end
	table.insert(tiles, build(list, "Base", #tiles))
	table.insert(tiles, build(list, "JunkShop", #tiles))
	local wanted = PhonePanel.Wanted and PhonePanel.Wanted()
	if wanted then
		wantedFirst(list, tiles, wanted)
	end

	local function place()
		local wide = open.Room()
		local narrow = open.Panel.Size.X.Offset < S.NarrowW
		local cols, k = if narrow then S.NarrowCols else S.Cols, if narrow then S.NarrowPhoto else S.Photo
		local w, h, slot = math.floor(PAPER.X * k), math.floor(PAPER.Y * k), wide / cols
		for i, tile in tiles do
			tile.Button.Position = UDim2.fromOffset(math.floor(slot * ((i - 1) % cols) + (slot - w) / 2), topH + (i - 1) // cols * (h + S.Gap))
			tile.Button.Size = UDim2.fromOffset(w, h)
		end
	end
	place()
	local fitted = open.Fitted.Event:Connect(place)
	list.Destroying:Once(function()
		fitted:Disconnect()
	end)

	local function update()
		local now = workspace:GetServerTimeNow()
		race.Text = `{Locale.T("RACE_IN")} {RaceRules.Clock(RaceRules.Eta(now, RaceRules.Next(now)))}`
		if robo then
			robo.Text = roboLine(now)
		end
		refresh(tiles)
	end
	for i, tile in tiles do
		(tile :: any).Press = function()
			press(tile)
			if shell == open then
				update()
			end
		end
		if not UI.lessMotion() then
			tile.Button.Visible = false
			task.delay((i - 1) * S.CardStep, function()
				tile.Button.Visible = true
				UI.popIn(tile.Button)
			end)
		end
	end
	update()
	task.spawn(function()
		while shell == open and list.Parent do
			task.wait(S.Tick)
			if shell == open and list.Parent then
				update()
			end
		end
	end)
end

-- tab: "Heists", "Missions" ou "Card"; sem ela, abre nas missões quando tem prêmio esperando
function PhonePanel.Toggle(tab: string?)
	if shell then
		shell.Close()
		return
	end
	local open = PanelKit.Shell({
		Name = "Phone", Width = S.W, Height = S.H, TallHeight = S.TallH, Theme = "mural", Title = Locale.T("PHONE_TITLE"),
		OnClose = function()
			shell, redraw, turn, recard = nil, nil, nil, nil
		end,
	})
	shell = open
	local function show(name: string)
		open.Body:ClearAllChildren()
		recard = nil
		if name == "Card" and not card then
			name = "Heists"
		end
		redraw = if name == "Missions" then function()
			show(name)
		end else nil
		if missions then
			MissionBoard.Tabs(open, name, MissionRules.Waiting(missions), show, card ~= nil)
		end
		if name == "Missions" then
			MissionBoard.Mount(open, missions, function(which)
				if PhonePanel.OnTake then
					PhonePanel.OnTake(which) -- pede ao servidor; o State novo redesenha
				end
			end)
		elseif name == "Card" then
			recard = CardPanel.Mount(open, card, {
				Go = function(id: string, picture: GuiObject)
					go(id, HeistBook.Find(id), picture)
				end,
				Pick = function(style: string): (boolean, string?)
					local called, ok, key = pcall(function()
						return (ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Mark") :: RemoteFunction):InvokeServer("Style", style)
					end)
					return called and ok == true, if called then key else nil
				end,
			})
		elseif PhonePanel.Pages[name] then
			PhonePanel.Pages[name](open)
		else
			heists(open)
		end
	end
	turn = show
	show(if not missions then "Heists" elseif tab then tab elseif MissionRules.Waiting(missions) then "Missions" else "Heists")
end

function PhonePanel.Show(tab: string, style: string?)
	if cardLoaded then
		CardPanel.Focus = style
	end
	if not shell then
		PhonePanel.Toggle(tab)
	elseif turn and missions then
		turn(tab)
	end
end

return PhonePanel
