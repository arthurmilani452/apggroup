--[[
	RevengeFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a VINGANÇA na tela de quem foi roubado. O servidor (Game/Revenge) diz quem é o
	marcado; aqui só se mostra:
	  • depois da TV velha do VaultCam, o cartaz de PROCURADO cai na tela, com a cara de verdade do ladrão, e dois pregos batem nele. O botão IR ATRÁS
	    marca a rota até a base dele; um toque fora fecha, e ele sai sozinho (Config.RevengeLook.Card.Stay). Com a pessoa ocupada (fuga, malote,
	    painel, cena), espera a vez
	  • no mundo (RevengeWorld), o cartaz no portão do marcado, o carimbo no malote e a marca "DEVOLVIDO COM JUROS"
	  • no mural dos golpes (PhonePanel), a foto do marcado que está no servidor, com a etiqueta "+50%"
	  • entrou na casa dele: a pessoa estala os dedos e a música dá uma pancada. Dura 1,2 s e não segura ninguém
	  RevengeFX.Start()             liga tudo (ClientMain)
	  RevengeFX.Update(state)       o Revenge do State: { Count, List }
	  RevengeFX.Show(dados)         o cartaz agora: { id, name, took, count }; devolve false se já tem um
	  RevengeFX.Build(parent, dados, ir?) -> (madeira, pregos, botão?)   o cartaz parado (as fotos de conferência usam)
	  RevengeFX.Close()
	"Menos movimento": o cartaz aparece e some, sem queda; sem o empurrão da câmera.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("RevengeRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeScene = require(script.Parent:WaitForChild("HomeScene"))
local Lens = require(script.Parent:WaitForChild("Lens"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local RevengeWorld = require(script.Parent:WaitForChild("RevengeWorld"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RevengeFX = {}

local L = Config.RevengeLook
local C, E = L.Card, L.Enter
local HAND = Enum.Font.PermanentMarker
local T = Locale.T
local rgb = SceneKit.Color
local localPlayer = Players.LocalPlayer

local mine: { Count: number, List: { any } } = { Count = 0, List = {} }
local live: { Rules.Live } = {}
local waiting: any = nil -- o cartaz que espera a tela ficar livre
local current: ((boolean?) -> ())? = nil
local started = false

-- estala os dedos: as mãos se encontram na frente do peito, os braços empurram para fora (o estalo), a cabeça vai para um lado e para o outro
BodyClips.Add({
	Estalo = {
		Length = 1.2, Priority = 3, In = 0.12, Out = 0.2,
		Keys = {
			{ T = 0, Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 58, 40, 0 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 58, -40, 0 }, LeftElbow = { 84, 0, 0 } } },
			{ T = 0.28, Ease = "Out", Pose = { Waist = { 5, 0, 0 }, Neck = { -9, 0, 0 }, RightShoulder = { 66, 48, 0 }, RightElbow = { 78, 0, 0 }, LeftShoulder = { 66, -48, 0 }, LeftElbow = { 78, 0, 0 } } },
			{ T = 0.36, Ease = "In", Pose = { Waist = { -7, 0, 0 }, Neck = { -4, 0, 17 }, RightShoulder = { 84, 30, 0 }, RightElbow = { 14, 0, 0 }, RightWrist = { 46, 0, 0 }, LeftShoulder = { 84, -30, 0 }, LeftElbow = { 14, 0, 0 }, LeftWrist = { 46, 0, 0 } } },
			{ T = 0.54, Ease = "InOut", Pose = { Neck = { -4, 0, 17 } } },
			{ T = 0.62, Ease = "In", Pose = { Waist = { -4, 0, 0 }, Neck = { -4, 0, -19 }, RightShoulder = { 80, 30, 0 }, LeftShoulder = { 80, -30, 0 } } },
			{ T = 0.86, Ease = "InOut", Pose = { Waist = { -10, 0, 0 }, Neck = { 7, 0, 0 }, RightShoulder = { 20, 0, 14 }, RightElbow = { 58, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 20, 0, -14 }, LeftElbow = { 58, 0, 0 }, LeftWrist = { 0, 0, 0 } } },
			{ T = 1.2, Ease = "Out", Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 0, 0, 4 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 0, 0, -4 }, LeftElbow = { 20, 0, 0 } } },
		},
	},
})

---------------------------------------------------------------------
-- Quem é o marcado
---------------------------------------------------------------------

-- [id do dono] = o número da base, só de quem está no servidor
local function plotsNow(): { [number]: number }
	local out: { [number]: number } = {}
	local plots = Workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		local owner, index = tonumber(plot:GetAttribute("Owner")), tonumber(plot:GetAttribute("Index"))
		if owner and index and Players:GetPlayerByUserId(owner) then
			out[owner] = index
		end
	end
	return out
end

local function look()
	live = Rules.Live(mine.List, Workspace:GetServerTimeNow(), plotsNow())
	RevengeWorld.Gates(live, Workspace:GetServerTimeNow())
	RevengeWorld.Bags()
	-- a rota até a base de quem não é mais o marcado (pagou, venceu ou saiu do servidor) se apaga
	local goal = RouteGuide.Marked()
	local index = goal and tonumber(string.match(goal, "^Plot(%d+)$"))
	if index then
		for _, one in live do
			if one.Plot == index then
				return
			end
		end
		RouteGuide.Mark(nil)
	end
end

function RevengeFX.Update(state: any)
	if type(state) == "table" then
		mine = { Count = tonumber(state.Count) or 0, List = if type(state.List) == "table" then state.List else {} }
	end
end

---------------------------------------------------------------------
-- O cartaz na tela
---------------------------------------------------------------------

local function write(parent: Instance, name: string, y: number, h: number, text: string, color: { number }, props: { [string]: any }?): TextLabel
	local all: { [string]: any } = {
		Name = name, Position = UDim2.fromOffset(18, y), Size = UDim2.new(1, -36, 0, h), BackgroundTransparency = 1, Font = HAND, Text = text, TextColor3 = rgb(color), TextScaled = true, ZIndex = 5, Parent = parent,
	}
	for key, value in props or {} :: any do
		all[key] = value
	end
	return UI.create("TextLabel", all)
end

local function nail(parent: Instance, name: string, x: number, y: number): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(34, 34), BackgroundColor3 = Color3.fromHex("#AEB7CA"), Skin = false, ZIndex = 8, Parent = parent,
	}, {
		UI.corner(17), UI.border(UI.Colors.Ink, 3), UI.create("UIGradient", { Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromHex("#7E879C")), Rotation = 60 }), UI.create("UIScale", { Name = "Hit" }),
		UI.create("Frame", { Name = "Shine", Position = UDim2.fromOffset(8, 7), Size = UDim2.fromOffset(9, 7), BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, ZIndex = 9 }, { UI.corner(5) }),
	})
end

function RevengeFX.Build(parent: Instance, data: any, go: (() -> ())?): (Frame, { Frame }, TextButton?)
	local tall = if go then C.H else C.H - C.Button - 6
	local board = UI.create("Frame", {
		Name = "Board", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(C.W, tall), Rotation = C.Tilt, BackgroundTransparency = 1, Active = true, Parent = parent,
	})
	UI.autoScale(board).Name = "Fit"
	Toy.Shadow(board, 0.45, 14)
	-- a madeira: quatro tábuas de comprimentos um pouco diferentes, com os veios
	local count = #C.Wood
	for i, tone in C.Wood do
		local out = if i % 2 == 0 then 0 else 7
		local plank = UI.create("Frame", {
			Name = "Plank" .. i, Position = UDim2.new(0, -out, (i - 1) / count, 0), Size = UDim2.new(1, out * 2, 1 / count, 2), BackgroundColor3 = rgb(tone), Skin = false, ZIndex = 1, Parent = board,
		}, { UI.corner(14), UI.border(UI.Colors.Ink, 4), UI.create("UIGradient", { Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromHex("#D8C4AE")), Rotation = 90 }) })
		for n = 1, 2 do
			UI.create("Frame", {
				Name = "Grain" .. n, Position = UDim2.fromScale(if n == 1 then 0.03 else 0.5 + 0.1 * (i % 2), 0.28 * n + 0.09 * (i % 2)), Size = UDim2.new(0.4, 0, 0, 3), BackgroundColor3 = rgb(C.Grain), BackgroundTransparency = 0.55, BorderSizePixel = 0, ZIndex = 1, Parent = plank,
			}, { UI.corner(2) })
		end
	end
	-- o papel, com a beirada de baixo rasgada e uma marca de xícara de café
	local at = C.Paper
	local paper = UI.create("Frame", {
		Name = "Paper", Position = UDim2.fromOffset(at[1], at[2]), Size = UDim2.fromOffset(at[3], at[4]), BackgroundColor3 = Color3.new(1, 1, 1), Skin = false, ZIndex = 3, Parent = board,
	}, { UI.corner(8), UI.create("UIGradient", { Color = ColorSequence.new(rgb(C.Sheet[1]), rgb(C.Sheet[2])), Rotation = 90 }) })
	Toy.Shadow(paper, 0.55, 7)
	for i = 0, 11 do
		local side = 24 + 7 * (i * 5 % 3)
		UI.create("Frame", {
			Name = "Tear" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new((i + 0.5) / 12, 0, 1, -7 + 3 * (i % 2)), Size = UDim2.fromOffset(side, side), Rotation = 45 + 7 * (i % 3), BackgroundColor3 = rgb(C.Sheet[2]), BorderSizePixel = 0, ZIndex = 3, Parent = paper,
		})
	end
	UI.create("Frame", { Name = "Cup", Position = UDim2.fromOffset(at[3] - 128, at[4] - 236), Size = UDim2.fromOffset(112, 112), BackgroundTransparency = 1, ZIndex = 4, Parent = paper }, {
		UI.corner(56), UI.create("UIStroke", { Color = rgb(C.Grain), Thickness = 7, Transparency = 0.84 }),
	})
	write(paper, "Title", 12, 72, T("REVENGE_WANTED"), C.Ink, { Font = UI.TitleFont, Position = UDim2.fromOffset(46, 12), Size = UDim2.new(1, -92, 0, 72) }) -- (entre os dois pregos)
	local photo = UI.create("Frame", {
		Name = "Photo", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 90), Size = UDim2.fromOffset(196, 186), Rotation = 1.6, BackgroundColor3 = Color3.new(1, 1, 1), Skin = false, ZIndex = 4, Parent = paper,
	}, { UI.border(rgb(C.Ink), 5), UI.create("UIGradient", { Color = ColorSequence.new(rgb(C.Photo[1]), rgb(C.Photo[2])), Rotation = 90 }) })
	RevengeWorld.Portrait(photo, tonumber(data.id) or 0, { Size = UDim2.fromScale(1, 1), ZIndex = 5 })
	-- o quanto a mais, num estouro na quina da foto: quem ainda não lê entende
	local star = Toy.Image(paper, "Extra", "kit_estouro", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 142, 0, 118), Size = UDim2.fromOffset(140, 140), Rotation = 10, ZIndex = 6 })
	write(star, "Text", 0, 0, T("REVENGE_TAG", { n = math.floor(Config.Revenge.Share * 100 + 0.5) }), C.Ink, { Position = UDim2.fromScale(0.16, 0.3), Size = UDim2.fromScale(0.68, 0.4), Font = UI.TitleFont, ZIndex = 7 })
	write(paper, "Who", 282, 38, tostring(data.name or ""), C.Ink)
	write(paper, "Took", 319, 56, T("REVENGE_TOOK", { amount = SceneKit.Money(tonumber(data.took) or 0) }), C.Red, { Font = UI.TitleFont })
	write(paper, "Pays", 377, 60, T("REVENGE_PAYS", { h = Config.Revenge.Hours, n = math.floor(Config.Revenge.Share * 100 + 0.5) }), C.Ink, { TextWrapped = true })
	local near = Rules.Next(tonumber(data.count) or 0)
	if near then
		local tier = 1
		for i, stamp in Config.Revenge.Stamps do
			tier = if stamp.Id == near.Id then i else tier
		end
		-- o próximo carimbo: o anel na cor dele e quantas faltam
		UI.create("Frame", { Name = "Ring", Position = UDim2.fromOffset(26, 448), Size = UDim2.fromOffset(44, 44), Rotation = -12, BackgroundTransparency = 1, ZIndex = 5, Parent = paper }, {
			UI.corner(22), UI.border(rgb(Config.Revenge.Stamps[tier].Color), 7),
		})
		local text = T(if near.Left == 1 then "REVENGE_NEXT_1" else "REVENGE_NEXT", { n = near.Left, stamp = T("REVENGE_STAMP_" .. near.Id) })
		write(paper, "Next", 442, 58, text, C.Ink, { Position = UDim2.fromOffset(82, 442), Size = UDim2.new(1, -100, 0, 58), TextWrapped = true })
	end
	local nails = { nail(board, "Nail1", at[1] + 24, at[2] + 20), nail(board, "Nail2", at[1] + at[3] - 24, at[2] + 20) }
	local button: TextButton? = nil
	if go then
		button = (UI.button({
			Name = "Go", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -14), Size = UDim2.new(1, -72, 0, C.Button), BackgroundColor3 = UI.Colors.Action, Radius = 22, ZIndex = 7, Parent = board,
		}, T("REVENGE_GO"), go))
	end
	return board, nails, button
end

local function inside(obj: GuiObject, at: Vector3): boolean
	local from, size = obj.AbsolutePosition, obj.AbsoluteSize
	return at.X >= from.X and at.Y >= from.Y and at.X <= from.X + size.X and at.Y <= from.Y + size.Y
end

function RevengeFX.Close()
	if current then
		current(true)
	end
end

function RevengeFX.Show(data: any): boolean
	if current or type(data) ~= "table" then
		return false
	end
	local still = SceneKit.Still()
	local plot = plotsNow()[tonumber(data.id) or 0]
	local gui = UI.create("ScreenGui", { Name = "SceneWanted", DisplayOrder = C.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = localPlayer:WaitForChild("PlayerGui") })
	local alive, t0, held = true, os.clock(), false
	local link: RBXScriptConnection? = nil
	local board: Frame, nails: { Frame }, button: TextButton? = nil :: any, {}, nil
	local function finish(quick: boolean?, chosen: boolean?)
		if not alive then
			return
		end
		alive, current = false, nil
		if link then
			link:Disconnect()
		end
		if still or quick then
			gui:Destroy()
			return
		end
		if chosen then
			UI.popOut(board, C.Out)
		else -- despenca da parede
			TweenService:Create(board, TweenInfo.new(C.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromScale(0.5, 1.6), Rotation = C.Tilt + 14 }):Play()
		end
		task.delay(C.Out + 0.05, gui.Destroy, gui)
	end
	current = finish
	board, nails, button = RevengeFX.Build(gui, data, if plot then function()
		if alive then
			RouteGuide.Mark("Plot" .. plot)
			finish(false, true)
		end
	end else nil)
	if button then
		button.InputBegan:Connect(function(input)
			held = held or input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1
		end)
		button.InputEnded:Connect(function(input)
			held = held and not (input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1)
		end)
	end
	link = UserInputService.InputBegan:Connect(function(input)
		local kind = input.UserInputType
		local touch = (kind == Enum.UserInputType.Touch or kind == Enum.UserInputType.MouseButton1) and not inside(board, input.Position)
		if os.clock() - t0 > C.Grace and (touch or input.KeyCode == Enum.KeyCode.ButtonB) then
			finish()
		end
	end)
	if not still then
		-- cai de cima, torto, e cada prego acerta ele na parede
		board.Position, board.Rotation = UDim2.fromScale(0.5, -0.7), C.Tilt - 9
		TweenService:Create(board, TweenInfo.new(C.Fall, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromScale(0.5, 0.5), Rotation = C.Tilt - 5 }):Play()
		for i, one in nails do
			one.Visible = false
			task.delay(C.Nails[i], function()
				if not alive then
					return
				end
				one.Visible = true
				local hit = one:FindFirstChild("Hit") :: UIScale
				hit.Scale = 2.4
				TweenService:Create(hit, TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 1 }):Play()
				FX.Sound("Hit_TacoMadeira", nil, 0.55, 1.25 + 0.2 * i)
				board.Rotation = C.Tilt + (if i == 1 then 4 else -2.5)
				board.Position = UDim2.new(0.5, 0, 0.5, 9)
				TweenService:Create(board, TweenInfo.new(0.34, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out), { Rotation = if i == 1 then C.Tilt + 2 else C.Tilt, Position = UDim2.fromScale(0.5, 0.5) }):Play()
			end)
		end
	end
	task.spawn(function()
		local last = t0 + (if still then 0 else C.Nails[2]) + C.Stay
		while alive and (os.clock() < last or (held and os.clock() < last + C.Hold)) do
			task.wait()
		end
		finish()
	end)
	return true
end

-- a tela está livre para ele? O alarme da própria casa não conta: a hora do cartaz é justamente essa
local function free(): boolean
	local gui = localPlayer:WaitForChild("PlayerGui")
	if gui:FindFirstChild("SceneVaultCam") or gui:FindFirstChild("SceneMugShot") or ScreenTurn.PanelOpen() then
		return false
	end
	for reason, on in ScreenTurn.Busy() do
		if on and reason ~= "Alarm" then
			return false
		end
	end
	return true
end

local function wanted(data: any)
	if type(data) ~= "table" then
		return
	end
	local first = waiting == nil
	waiting = data
	if not first then
		return -- já tem um esperando: vale o último ladrão
	end
	local t0 = os.clock()
	task.wait(C.Tv) -- a TV velha chega junto com este aviso
	while os.clock() - t0 < C.Wait and not (free() and current == nil) do
		task.wait(0.1)
	end
	local show = waiting
	waiting = nil
	if os.clock() - t0 < C.Wait then
		RevengeFX.Show(show)
	end
end

---------------------------------------------------------------------
-- Entrou na casa do marcado
---------------------------------------------------------------------

local function entered()
	local index = tonumber(localPlayer:GetAttribute("HomeIn"))
	local target = false
	for _, one in live do
		target = target or one.Plot == index
	end
	if not (index and target) then
		return
	end
	local t0 = os.clock()
	repeat -- a cena da porta passa antes
		task.wait(0.1)
	until not HomeScene.Busy() or os.clock() - t0 > E.Wait
	local character = SceneKit.Body()
	if not character or HomeScene.Busy() or tonumber(localPlayer:GetAttribute("HomeIn")) ~= index or (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or character:GetAttribute("Knocked") == true then
		return
	end
	BodyAnim.Play(character, "Estalo")
	for i, at in E.Cracks do
		task.delay(at, FX.Sound, "Hit_TacoMadeira", nil, 0.28, 2.3 + 0.25 * i)
	end
	task.delay(E.Hit, function()
		FX.Sound("Heist", nil, 0.8, 0.86)
		FX.Sound("Hit_TacoMadeira", nil, 0.6, 0.55)
		if not SceneKit.Still() then
			Lens.Set("Revenge", E.Lens)
			task.wait(E.LensTime)
			Lens.Set("Revenge", 0)
		end
	end)
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------

function RevengeFX.Start()
	if started then
		return
	end
	started = true
	ScreenTurn.Start()
	PhonePanel.Wanted = function(): Rules.Live?
		return live[1]
	end
	PhonePanel.Portrait = RevengeWorld.Portrait
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("State").OnClientEvent:Connect(function(snapshot: any)
		RevengeFX.Update(if type(snapshot) == "table" then snapshot.Revenge else nil)
	end)
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "Wanted" then
			wanted(data)
		end
	end)
	localPlayer:GetAttributeChangedSignal("HomeIn"):Connect(entered)
	local failed = false
	while true do
		local ok, err = pcall(look)
		if not ok and not failed then
			failed = true
			warn("[RevengeFX]", err)
		end
		task.wait(L.Every)
	end
end

return RevengeFX
