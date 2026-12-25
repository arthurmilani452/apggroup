--[[
	NextPrize (ModuleScript em StarterPlayer > StarterPlayerScripts): a linha do PRÓXIMO PRÊMIO. Uma só, pequena, em cima do dinheiro: um desenho, um
	texto curto e a barra que enche. Mostra sempre o prêmio que sai primeiro (a conta é do Shared/NextRules, com o que o servidor mandou) e nunca um que
	custe Robux. Ocupa o lugar da velocidade (Hud.Slot e Hud.Lend), então a tela não ganha uma peça a mais: a velocidade volta quando a linha some,
	por uns segundos quando muda e enquanto dura o turbo comprado.
	  • some com o malote na mão, em cena, com painel aberto, na perseguição, na corrida, na esteira e no tutorial (ScreenTurn);
	  • o tempo dela só anda enquanto a linha está na tela: o PRONTO! não passa escondido. Troca de prêmio com um virar de plaquinha;
	  • pronto: a barra enche, passa uma luz e aparece a bolinha amarela. Só então ela se toca, e o toque leva até lá: abre a tela certa, traça a rota
	    ou, dentro de casa, aponta o cofre, a bancada das malas e a estante. Enquanto a pessoa vai, o prêmio não sai da linha.
	  NextPrize.Start({ Open })         - cria a linha (depois do Hud.Mount). Open("Base") abre o painel da base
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
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local Rules = require(Shared:WaitForChild("NextRules"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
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
local EDGE = 8 -- a folga da plaquinha para o contorno das letras não ser cortado enquanto ela vira
local LEAD = 60 -- (s) em casa, as setas até o cofre desistem depois disso
local PIN = { Vault = "cofre", Bench = "mala_comum", Shelf = "vitrine" } -- o que fica dentro da casa, e o desenho do marco
local player = Players.LocalPlayer

local snapshot: any = nil
local trips: { Rules.Trip } = {}
local whole: { [string]: number } = {} -- o tempo inteiro de cada mala que chegou nesta visita
local sources: { [string]: Source } = {}
local broken: { [string]: boolean } = {}
local memory: Rules.Memory = {}
local current: Rules.Prize? = nil
local clock, asked, looked = 0, -1e9, 0 -- o relógio da linha: só anda com ela na tela
local openPanel: ((string) -> ())? = nil

local line: Frame? = nil
local parts: any = nil
local shown = false -- a linha está na tela
local face: string? = nil -- o prêmio desenhado na plaquinha
local ready = false -- desenhado como pronto
local turn, turning = 0, false
local wide = 0
local speedAt, speedBody, speedUntil = nil :: number?, nil :: Model?, -1e9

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
		name = Locale.T(key, { money = if n then money(n) else nil })
		if n and key ~= "NEXT_MISSION" then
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

local function sizes(): any
	return if UserInputService.TouchEnabled then U.Touch else U
end

local function shoulder(): number -- onde começa o texto: em cima do número do dinheiro
	local L = Config.UI.Hud
	return (if UserInputService.TouchEnabled then L.Touch.Bag else L.Bag) + sizes().Gap
end

---------------------------------------------------------------------
-- A linha
---------------------------------------------------------------------

-- escreve o prêmio de agora na plaquinha. `fresh`: é outro prêmio, a barra enche do começo
local function paint(fresh: boolean)
	local prize, p, P = current, parts, sizes()
	if not (prize and p) then
		return
	end
	local text = words(prize)
	local need = TextService:GetTextSize(text, P.Text, UI.TitleFont, Vector2.new(4000, 200)).X + 6
	wide = math.clamp(if fresh or p.key ~= prize.Key then need else math.max(wide, need), P.Min, P.Max) -- o relógio andando não estica e encolhe a barra
	p.key = prize.Key
	p.text.Text = text
	p.text.TextColor3 = if prize.Ready then C.Action else C.White
	p.text.Size, p.bar.Size = UDim2.fromOffset(wide, P.Text), UDim2.fromOffset(wide, P.Bar)
	p.icon.Image = AssetIds[prize.Icon] or AssetIds.presente or ""
	p.go.Position = UDim2.new(0, shoulder() + wide + 4, 0.5, 0)
	p.go.Visible, p.tap.Visible = prize.Ready == true, prize.Ready == true
	p.tap.Size = UDim2.new(0, shoulder() + wide + P.Go + 8, 1, P.Tap[1] + P.Tap[2])
	local color = if prize.Ready then C.Gain else (C :: any)[prize.Color] or C.Action
	if fresh then
		p.fill(0, color)
	end
	p.fill(Rules.Fill(prize), color, U.Fill)
	face = prize.Id
	if prize.Ready and (fresh or not ready) and not UI.lessMotion() then
		-- a luz que passa uma vez na barra cheia
		p.light.Position = UDim2.fromScale(-0.4, 0)
		TweenService:Create(p.light, TweenInfo.new(U.Sweep, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut, 0, false, U.Fill), { Position = UDim2.fromScale(1, 0) }):Play()
		UI.pulse(line :: Frame, 0.12)
	end
	ready = prize.Ready == true
end

-- o virar da plaquinha: fecha no meio, troca, abre
local function flip(open: boolean?)
	local p = parts
	turn += 1
	local mine, half = turn, U.Flip / 2
	local full = UDim2.new(1, 2 * EDGE, 1, 2 * EDGE)
	if UI.lessMotion() then
		turning = false
		p.flap.Size, p.flap.ClipsDescendants = full, false
		paint(true)
		return
	end
	local shut = UDim2.new(1, 2 * EDGE, 0, 0)
	turning, p.flap.ClipsDescendants = true, true
	local function rise()
		if turn ~= mine then
			return
		end
		turning = false
		paint(true)
		TweenService:Create(p.flap, TweenInfo.new(half, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = full }):Play()
		task.delay(half, function()
			if turn == mine then
				p.flap.ClipsDescendants = false
			end
		end)
	end
	if open then
		p.flap.Size = shut
		rise()
	else
		TweenService:Create(p.flap, TweenInfo.new(half, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Size = shut }):Play()
		task.delay(half, rise)
	end
end

local function show(on: boolean)
	local frame = line
	if not frame or on == shown then
		return
	end
	shown = on
	frame.Visible = on
	Hud.Lend(on)
	if on and current then
		if face == current.Id then
			paint(false) -- o mesmo de antes: a barra anda de onde estava (é aqui que a entrega aparece)
		else
			flip(true)
		end
	end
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
	local goal = if inside then indoor(now.Goal) else Wayfinder.Find("Vault", plotIndex())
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
	if not (prize and prize.Ready and shown) then
		return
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

local function build(host: Frame)
	local L, P = Config.UI.Hud, sizes()
	local Z = if UserInputService.TouchEnabled then L.Touch else L
	local frame = UI.create("Frame", {
		Name = "NextPrize", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromOffset(0, Z.StatsH - Z.MoneyH - P.Up), Size = UDim2.fromOffset(Z.Bag + P.Gap + P.Max, P.H), BackgroundTransparency = 1,
		Visible = false, Parent = host,
	})
	-- a plaquinha que vira é a janela; o que está nela fica parado
	local flap = UI.create("Frame", { Name = "Flap", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, -EDGE, 0.5, 0), Size = UDim2.new(1, 2 * EDGE, 1, 2 * EDGE), BackgroundTransparency = 1, Parent = frame })
	local board = UI.create("Frame", { Name = "Face", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, EDGE, 0.5, 0), Size = UDim2.new(1, -2 * EDGE, 0, P.H), BackgroundTransparency = 1, Parent = flap })
	local icon = Toy.Image(board, "Icon", "presente", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, Z.Bag / 2, 0.5, 0), Size = UDim2.fromOffset(P.Icon, P.Icon), ScaleType = Enum.ScaleType.Fit, ZIndex = 3,
	})
	local left = shoulder()
	local text = UI.label({
		Name = "Text", Position = UDim2.fromOffset(left, 0), Size = UDim2.fromOffset(P.Min, P.Text), Font = UI.TitleFont, StrokeThickness = 3, Text = "", TextColor3 = C.White,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = board,
	})
	local bar, fill = Toy.Bar(board, { Name = "Bar", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, left - 2, 1, 0), Size = UDim2.fromOffset(P.Min, P.Bar), ZIndex = 2 }, C.Action, C.Ink)
	local glass = UI.create("Frame", { Name = "Light", Position = UDim2.new(0, P.Bar * 0.25, 0.2, 0), Size = UDim2.new(1, -P.Bar * 0.5, 0.6, 0), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 8, Parent = bar })
	local light = UI.create("Frame", { Name = "Band", Position = UDim2.fromScale(1, 0), Size = UDim2.fromScale(0.4, 1), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 8, Parent = glass }, {
		UI.create("UIGradient", { Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, 0.25), NumberSequenceKeypoint.new(1, 1) }) }),
	})
	-- a bolinha amarela com a seta: só quando se pode tocar
	local ball = UI.create("Frame", {
		Name = "Go", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, left + P.Min, 0.5, 0), Size = UDim2.fromOffset(P.Go, P.Go), BackgroundColor3 = C.Action, Skin = false, Visible = false, ZIndex = 4, Parent = board,
	}, { UI.corner(P.Go), UI.border(C.Ink, 3) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.54, 0.54), Size = UDim2.fromScale(0.8, 0.8), Font = UI.TitleFont, Text = ">", TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 5, Parent = ball })
	local tap = UI.bare({ Name = "Tap", Position = UDim2.fromOffset(0, -P.Tap[1]), Size = UDim2.fromScale(1, 1), Visible = false, ZIndex = 6, Parent = frame }, "", function()
		UI.pulse(frame, 0.1)
		go()
	end)
	line = frame
	parts = { flap = flap, icon = icon, text = text, bar = bar, fill = fill, light = light, go = ball, tap = tap, key = nil }
end

---------------------------------------------------------------------
-- Qual prêmio, e se a linha pode aparecer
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

local function blocked(): boolean
	for reason, on in ScreenTurn.Busy() do
		if on and reason ~= "Holding" then
			return true
		end
	end
	return ScreenTurn.PanelOpen() or player:GetAttribute("HandsBusy") == true
end

-- a velocidade quer o lugar dela de volta: acabou de mudar, ou o turbo comprado está valendo
local function speeding(now: number): boolean
	local character = player.Character
	local speed = tonumber(character and character:GetAttribute("BaseWalkSpeed"))
	if speed and speed ~= speedAt then
		if speedAt and speedBody == character then
			speedUntil = now + U.Speed
		end
		speedAt, speedBody = speed, character
	end
	return now < speedUntil or (player:GetAttribute("TurboLeft") ~= nil and not (current and current.Ready))
end

local function look()
	local now = os.clock()
	local passed = now - looked
	looked = now
	local fast = speeding(now)
	if not snapshot or blocked() then
		show(false)
		return
	end
	if shown then
		clock += passed
	end
	if clock - asked >= N.Tick or not shown then
		asked = clock
		local before = current
		current = Rules.Pick(collect(), memory, clock, if lead then lead.Id else nil)
		if shown and current and before then
			if current.Id ~= face and not turning then
				flip()
			elseif current.Id == face then
				paint(false)
			end
		end
	end
	show(current ~= nil and not fast)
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

-- o que está na linha agora (nil = nada na tela)
function NextPrize.Now(): Rules.Prize?
	return if shown then current else nil
end

function NextPrize.Start(x: { Open: (string) -> () })
	local host = Hud.Slot()
	if line or not host then
		return
	end
	openPanel = x.Open
	ScreenTurn.Start()
	build(host)
	looked = os.clock()
	task.spawn(function()
		while line and line.Parent do
			local ok, err = pcall(look)
			if not ok then
				warn("[NextPrize]", err)
				show(false)
				task.wait(5)
			end
			task.wait(U.Look)
		end
	end)
end

return NextPrize
