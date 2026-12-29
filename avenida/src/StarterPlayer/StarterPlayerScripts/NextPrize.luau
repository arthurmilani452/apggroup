--[[
	NextPrize (ModuleScript em StarterPlayer > StarterPlayerScripts): o bilhete do PRÓXIMO PRÊMIO, dentro do MENU (MenuPanel monta e desmonta). Um só:
	no canhoto, o desenho; no papel, um texto curto e a barra que enche. Mostra sempre o prêmio que sai primeiro (a conta é do Shared/NextRules, com o
	que o servidor mandou) e nunca um que custe Robux.
	  • o tempo dele só anda enquanto o bilhete está na tela: o PRONTO! não passa escondido;
	  • pronto: no lugar da barra aparece o botão verde, e o bilhete inteiro se toca. O toque fecha o MENU e leva até lá: abre a tela certa, traça a rota
	    ou, dentro de casa, aponta o cofre, a bancada das malas e a estante. Enquanto a pessoa vai, o prêmio não muda.
	  NextPrize.Start({ Open, Close })  - depois do Hud.Mount. Open("Base") abre o painel da base; Close() fecha o MENU
	  NextPrize.Mount(quadro, largura, altura), NextPrize.Unmount() - desenha o bilhete ali dentro / ele saiu da tela
	  NextPrize.Update(snapshot)        - cada State do servidor
	  NextPrize.Delivered(data)         - o Event "Delivered": o tempo de uma volta e o relógio inteiro da mala que chegou
	  NextPrize.Source(nome, função)    - um prêmio de outra parte do jogo entra na fila. A função roda a cada Config.NextPrize.Tick s e recebe
	                                      { Snapshot, Pace, Now }; devolve um Prize (NextRules), uma lista deles ou nil. Exemplo:
	        NextPrize.Source("Porquinho", function(x)
	            return { Id = "Porquinho", Icon = "cofre", Color = "Pink", Key = "NEXT_PORQUINHO", N = 3, Have = 7, Need = 10, Seconds = 3 * x.Pace.Trip, Go = abrir }
	        end)
	    Id muda quando o prêmio é outro; Seconds = em quanto tempo de jogo sai, de verdade; Key = um texto do Strings com {n}, {money}, {time} ou
	    {name}; Ready = true quando é só pegar; Go = uma função, ou um dos lugares do NextRules. Chamar de novo com o mesmo nome troca a função; com
	    nil, tira.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local Rules = require(Shared:WaitForChild("NextRules"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local NextPrize = {}

export type Ask = { Snapshot: any, Pace: Rules.Pace, Now: number }
type Source = (Ask) -> any

local N = Config.NextPrize
local U = Config.UI.NextPrize
local C = UI.Colors
local LATE = 1 -- (s) a mala só está destrancada um segundo depois: o relógio desta tela pode estar um tico adiantado (o mesmo do Malas)
local LEAD = 60 -- (s) em casa, as setas até o cofre desistem depois disso
local PIN = { Vault = "cofre", Bench = "mala_comum", Shelf = "vitrine", Hatch = "tunel" } -- o que fica dentro da casa, e o desenho do marco
local player = Players.LocalPlayer

local snapshot: any = nil
local trips: { Rules.Trip } = {}
local whole: { [string]: number } = {} -- o tempo inteiro de cada mala que chegou nesta visita
local sources: { [string]: Source } = {}
local broken: { [string]: boolean } = {}
local memory: Rules.Memory = {}
local current: Rules.Prize? = nil
local clock, asked, looked = 0, -1e9, 0 -- o relógio do bilhete: só anda com ele na tela
local openPanel: ((string) -> ())? = nil
local closeMenu: (() -> ())? = nil

local parts: any = nil -- o bilhete desenhado (nil = o MENU está fechado)
local face: string? = nil -- o prêmio desenhado nele

---------------------------------------------------------------------
-- O texto
---------------------------------------------------------------------

local function money(n: number): string
	return "$" .. (if n >= 1e6 then Format.Short(n) else Format.Number(math.ceil(n), 0, if Locale.Language() == "pt" then "." else ","))
end

local function words(prize: Rules.Prize): string
	local name = ""
	if prize.What then
		local key, n = prize.What[1], prize.What[2]
		name = Locale.T(key, { money = if n then money(n) else nil, n = n })
		if n and key ~= "NEXT_MISSION" and string.sub(key, 1, 5) ~= "MARK_" then
			name ..= " " .. n
		end
	end
	return UI.upper(Locale.T(prize.Key, {
		n = if prize.N then math.ceil(prize.N) else nil,
		money = if prize.Money then money(prize.Money) else nil,
		time = if prize.Time then MalaRules.Clock(prize.Time) else nil,
		name = name,
	}))
end

---------------------------------------------------------------------
-- O bilhete
---------------------------------------------------------------------

-- escreve o prêmio de agora. Outro prêmio: o desenho pula e a barra enche do começo
local function paint()
	local prize, p = current, parts
	if p and p.stub.Parent == nil then -- a janela foi embora sem avisar (Unmount): o bilhete já não existe
		parts, p = nil :: any, nil :: any
	end
	if not p then
		return
	end
	local id = if prize then prize.Id else ""
	local fresh = id ~= face
	face = id
	local ready = prize ~= nil and prize.Ready == true
	local color = if ready then C.Buy elseif prize then (C :: any)[prize.Color] or C.Action else C.Action
	p.text.Text = if prize then words(prize) else Locale.T("MENU_NEXT_NONE")
	p.icon.Image = MenuRules.Picture({ if prize then prize.Icon else "presente", "presente" }) -- um desenho sem ID ainda: a caixa de presente
	local plain = prize ~= nil and prize.Plain == true -- um passo só: sem barra, e o texto usa o lugar dela
	p.bar.Visible, p.take.Visible, p.tap.Visible = prize ~= nil and not ready and not plain, ready, ready
	p.title.Visible = not ready -- o texto do que está pronto já diz tudo: ele toma o lugar do título, e o botão, o da barra
	p.text.Position, p.text.Size = UDim2.fromOffset(p.left, if ready then 2 else 11 + U.Title), UDim2.fromOffset(p.room, p.tall - (if ready then U.Take + 22 elseif plain then U.Title + 20 else U.Bar + U.Title + 27))
	if fresh then
		p.stub.BackgroundColor3 = color
		p.fill(0, color)
		UI.popIn(p.icon)
		if ready then
			UI.pulse(p.take, 0.2)
		end
	end
	p.stub.BackgroundColor3 = color
	p.fill(if prize then Rules.Fill(prize) else 0, color, U.Fill)
end

---------------------------------------------------------------------
-- O toque: leva até o prêmio
---------------------------------------------------------------------

local guide = Wayfinder.new("AvenidaNextFX")
local lead: { Goal: string, Id: string, Until: number? }? = nil -- Until: conta de quando ela chegou em casa
local walking: RBXScriptConnection? = nil

local function plotIndex(): number?
	return tonumber(snapshot and snapshot.PlotIndex)
end

local function stop()
	lead = nil
	if walking then
		walking:Disconnect()
		walking = nil
	end
	guide:Clear()
end

-- onde fica cada um, para quem está dentro da casa. Da rua, todos são a porta (Wayfinder)
local function indoor(goal: string): Attachment?
	local index = tostring(player:GetAttribute("HomeIn"))
	if goal == "Bench" then
		local homes = Workspace:FindFirstChild("Homes")
		local home = homes and homes:FindFirstChild("Home" .. index)
		return Wayfinder.On(home and home:FindFirstChild("MalaPoint", true), 1)
	elseif goal == "Hatch" then -- o alçapão do Doutor Tatu
		local homes = Workspace:FindFirstChild("Homes")
		local home = homes and homes:FindFirstChild("Home" .. index)
		return Wayfinder.On(home and home:FindFirstChild("TunnelPoint", true), 1)
	elseif goal == "Shelf" then
		local plots = Workspace:FindFirstChild("Plots")
		local plot = plots and plots:FindFirstChild("Plot" .. index)
		local shelf = plot and plot:FindFirstChild("Shelf", true)
		return Wayfinder.On(shelf and shelf:FindFirstChild("Anchor"), 1)
	end
	return Wayfinder.Find("Vault", plotIndex())
end

-- o que fica dentro da casa: da rua, a rota marcada leva até o terreno; dali, as setas até a porta; dentro, o marco em cima do alvo
local function walk()
	local now = lead
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not now or (now.Until and os.clock() > now.Until) or (current and current.Id ~= now.Id) or not (root and root:IsA("BasePart")) then
		stop()
		return
	end
	local place = Wayfinder.Home(plotIndex())
	if not place then
		guide:Hide()
		if RouteGuide.Marked() ~= "Base" then
			stop() -- a pessoa tirou a rota
		end
		return
	elseif RouteGuide.Marked() == "Base" then
		RouteGuide.Mark(nil) -- chegou em casa: daqui para a frente é com estas setas
	end
	now.Until = now.Until or os.clock() + LEAD
	local inside = place == "In"
	-- (num andar de cima da casa o marco espera: o alvo está no salão, lá embaixo)
	local goal = if not inside then Wayfinder.Find("Vault", plotIndex()) elseif player:GetAttribute("HomeFloor") == nil then indoor(now.Goal) else nil
	if not goal then
		guide:Hide()
	elseif inside and ((goal.WorldPosition - root.Position) * Vector3.new(1, 0, 1)).Magnitude <= Config.Tutorial.Arrive then
		stop()
	else
		guide:Show(root, goal, {
			Color = Config.Route.Color, Icon = (PIN :: any)[now.Goal], Arrive = 2, Inside = inside,
			Arrows = not inside and player:GetAttribute("RouteOff") ~= true,
		})
	end
end

local function go()
	local prize = current
	if not (prize and (prize.Ready or prize.Tap) and parts) then
		return
	end
	if closeMenu then
		closeMenu()
	end
	local goal: any = prize.Go
	if type(goal) == "function" then
		local ok, err = pcall(goal)
		if not ok then
			warn("[NextPrize] o toque de", prize.Id, "falhou:", err)
		end
	elseif goal == "Missions" then
		PhonePanel.Show("Missions")
	elseif goal == "Base" and Wayfinder.Home(plotIndex()) and openPanel then
		openPanel("Base")
	elseif (PIN :: any)[goal] then
		stop()
		lead = { Goal = goal, Id = prize.Id }
		if not Wayfinder.Home(plotIndex()) then
			RouteGuide.Mark("Base")
		end
		walking = RunService.RenderStepped:Connect(walk)
	elseif type(goal) == "string" then
		RouteGuide.Mark(goal)
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

-- a mordida redonda do picote, na beirada do papel (a cor é a do contorno: parece um furo)
local function bite(paper: Frame, x: number, top: boolean)
	local hole = UI.create("Frame", {
		Name = "Bite", AnchorPoint = Vector2.new(0.5, if top then 0 else 1), Position = UDim2.new(0, x, if top then 0 else 1, 0), Size = UDim2.fromOffset(U.Bite, U.Bite / 2), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 4, Parent = paper,
	})
	UI.create("Frame", { Name = "Hole", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, if top then 0 else 1), Size = UDim2.fromOffset(U.Bite, U.Bite), BackgroundColor3 = C.Ink, Skin = false, ZIndex = 4, Parent = hole }, { UI.corner(U.Bite) })
end

local function build(host: Frame, w: number, h: number)
	local S = U.Stub
	local paper = UI.create("Frame", { Name = "Ticket", Size = UDim2.fromOffset(w, h), BackgroundColor3 = C.White, Skin = false, ZIndex = 2, Parent = host }, {
		UI.corner(U.Radius), UI.border(C.Ink, 4), UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new(Color3.fromHex(U.Paper[1]), Color3.fromHex(U.Paper[2])) }),
	})
	-- o canhoto: a cor do prêmio, reto do lado do picote
	local stub = UI.create("Frame", { Name = "Stub", Size = UDim2.fromOffset(S, h), BackgroundColor3 = C.Action, Skin = false, ZIndex = 2, Parent = paper }, { UI.corner(U.Radius) })
	UI.create("Frame", { Name = "Shade", Size = UDim2.fromScale(1, 0.42), BackgroundColor3 = C.White, BackgroundTransparency = 0.8, Skin = false, ZIndex = 3, Parent = stub }, { UI.corner(U.Radius) })
	local dash = { NumberSequenceKeypoint.new(0, 1) }
	for i = 1, 4 do
		for _, mark in { { i * 0.2 - 0.05, 1 }, { i * 0.2 - 0.049, 0 }, { i * 0.2 + 0.05, 0 }, { i * 0.2 + 0.051, 1 } } do
			table.insert(dash, NumberSequenceKeypoint.new(mark[1], mark[2]))
		end
	end
	table.insert(dash, NumberSequenceKeypoint.new(1, 1))
	UI.create("Frame", { Name = "Cut", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(S, 0), Size = UDim2.fromOffset(4, h), BackgroundColor3 = C.Ink, BorderSizePixel = 0, ZIndex = 4, Parent = paper }, { UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(dash) }) })
	bite(paper, S, true)
	bite(paper, S, false)
	local icon = Toy.Image(paper, "Icon", "presente", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, S / 2, 0.5, 0), Size = UDim2.fromOffset(U.Icon, U.Icon), Rotation = -7, ScaleType = Enum.ScaleType.Fit, ZIndex = 5,
	})
	local left = S + 18
	local room = w - left - 14
	local title = UI.label({
		Name = "Title", Position = UDim2.fromOffset(left, 9), Size = UDim2.fromOffset(room, U.Title), Text = Locale.T("MENU_NEXT"), Font = UI.TitleFont, TextColor3 = Color3.fromHex(U.Color), StrokeThickness = 0, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 4, Parent = paper,
	})
	local text = UI.label({
		Name = "Text", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, Text = "", TextWrapped = true, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 4, Parent = paper,
	})
	UI.create("UITextSizeConstraint", { MaxTextSize = U.Text, Parent = text })
	local bar, fill = Toy.Tube(paper, { Name = "Bar", Position = UDim2.fromOffset(left, h - U.Bar - 12), Size = UDim2.fromOffset(room, U.Bar), ZIndex = 4 }, C.Action)
	local tap = UI.bare({ Name = "Tap", Size = UDim2.fromScale(1, 1), Selectable = false, Visible = false, ZIndex = 6, Parent = paper }, "", go)
	local take = UI.button({ Name = "Take", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(left + room / 2, h - 10 - U.Take / 2), Size = UDim2.fromOffset(room, U.Take), BackgroundColor3 = C.Buy, Visible = false, ZIndex = 7, Parent = paper }, Locale.T("MENU_TAKE"), go)
	parts = { left = left, room = room, tall = h, stub = stub, icon = icon, title = title, text = text, bar = bar, fill = fill, tap = tap, take = take }
end

---------------------------------------------------------------------
-- Qual prêmio
---------------------------------------------------------------------

local function collect(): { Rules.Prize }
	local now = Workspace:GetServerTimeNow()
	local pace = Rules.Pace(snapshot, trips)
	local list = Rules.All(snapshot, pace, now)
	local closed = Rules.Closed(current, snapshot)
	if closed then
		table.insert(list, closed)
	end
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. tostring(plotIndex()))
	local mala = MalaRules.Next(MalaRules.Decode(plot and plot:GetAttribute("Malas")))
	if mala then
		local at = if mala.Ready + LATE <= now then now else math.min(now, mala.Ready - 0.001)
		table.insert(list, Rules.Mala(mala, at, whole[mala.Slot .. mala.Kind .. mala.Ready]) :: Rules.Prize)
	end
	for name, source in sources do
		local ok, got = pcall(source, { Snapshot = snapshot, Pace = pace, Now = now })
		if not ok then
			if not broken[name] then
				broken[name] = true
				warn("[NextPrize] o prêmio de", name, "falhou:", got)
			end
		elseif type(got) == "table" then
			for _, one in if got.Id then { got } else got do
				if type(one) == "table" and one.Id and one.Key and type(one.Seconds) == "number" then
					table.insert(list, one)
				end
			end
		end
	end
	return list
end

-- a escolha só anda com o bilhete na tela ou com a pessoa indo buscar um prêmio
local function look()
	local now = os.clock()
	if parts then
		clock += now - looked
	end
	looked = now
	if snapshot and (parts or lead) and now - asked >= N.Tick then
		asked = now
		current = Rules.Pick(collect(), memory, clock, if lead then lead.Id else nil)
		paint()
	end
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

function NextPrize.Source(name: string, source: Source?)
	sources[name], broken[name] = source :: any, nil :: any
end

function NextPrize.Update(value: any)
	if type(value) == "table" then
		snapshot = value
	end
end

function NextPrize.Delivered(data: any)
	if type(data) ~= "table" then
		return
	end
	table.insert(trips, { At = os.clock(), Money = tonumber(data.amount) or 0 })
	while #trips > N.Trips do
		table.remove(trips, 1)
	end
	local mala = data.mala
	if type(mala) == "table" and mala.Slot and mala.Ready and tonumber(mala.Time) then
		whole[mala.Slot .. mala.Kind .. mala.Ready] = mala.Time
	end
end

-- o que está no bilhete agora (nil = o MENU está fechado)
function NextPrize.Now(): Rules.Prize?
	return if parts then current else nil
end

function NextPrize.Mount(host: Frame, w: number, h: number)
	build(host, w, h)
	face, asked, looked = nil, -1e9, os.clock()
	look()
	paint()
end

function NextPrize.Unmount()
	if parts then
		look() -- o tempo que ele ficou na tela
	end
	parts = nil
end

local started = false
function NextPrize.Start(x: { Open: (string) -> (), Close: (() -> ())? })
	if started then
		return
	end
	started, openPanel, closeMenu = true, x.Open, x.Close
	looked = os.clock()
	task.spawn(function()
		while true do
			local ok, err = pcall(look)
			if not ok then
				warn("[NextPrize]", err)
				task.wait(5)
			end
			task.wait(U.Look)
		end
	end)
end

return NextPrize
