--[[
	RideScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a CENA DE QUEM ABRIU UM VEÍCULO na corrida (Config.Rides), e o recado das taças de quem
	só chegou mais perto. Quem decide é o servidor (Game/Rides): o aviso "RideOpen" chega quando o pódio acaba.
	  • Abriu: um caixote de feira despenca atrás da pessoa com o guarda-sol fechado e um mico de vigia; o guarda-sol abre no susto, a caixa pousa, leva dois
	    trancos de dentro e abre como flor; o veículo pula para fora, e a pessoa sobe nele de verdade (o RideFX). As contas: Shared/RideCut; os números:
	    Config.FX.Rides.Scene. A câmera e o PULAR são do Cutscenes.Film; o corpo é o de verdade, parado, com o clipe do susto.
	  • Quem está perto vê a caixa do outro cair, sem câmera nem letreiro.
	  • Com "menos movimento", longe do pódio, ou com outra cena na tela: nada cai do céu, só o recado parado no alto, com o retrato do veículo.
	  • Não abriu nada: o recado diz quantas taças entraram, com a barra, e quantas faltam para o próximo. Tocar nele abre a garagem.
	  • Abriu dois de uma vez (quem ganha a primeira corrida da vida): a cena é de um, e o outro vem na plaquinha "E também" e com NOVO! na garagem.
	  RideScene.Start({ Host, Order })  liga; Host = a coluna dos avisos do alto, Order() = o lugar do próximo nela
	  RideScene.On(kind, data)          um aviso do servidor (a conferência chama daqui)
	  RideScene.Step(now)               um quadro das cenas (o jogo chama; a conferência também)
	  RideScene.Playing()               quantas caixas estão na rua agora
	  RideScene.Sign(screen, id, also)  o letreiro da cena e a plaquinha de quem abriu junto (o teste e a foto chamam daqui)
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local RaceCut = require(Shared:WaitForChild("RaceCut"))
local RideCut = require(Shared:WaitForChild("RideCut"))
local RideModel = require(Shared:WaitForChild("RideModel"))
local RideRules = require(Shared:WaitForChild("RideRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local RidePic = require(script.Parent:WaitForChild("RidePic"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RideScene = {}

local X = Config.FX.Rides
local S = X.Scene
local TIME, MOUNT = Config.Rides.Scene.Time, Config.Rides.Scene.Mount
local UP, AWAY = Vector3.yAxis, CFrame.new(0, -500, 0)
local BAGS = { Low = 1, High = 4 } -- quantas caixas ao mesmo tempo (muita gente pode abrir na mesma corrida)
local SETTLE = 0.45 -- na tela dos outros, até aqui a caixa acompanha para onde a pessoa virou (s)
local GONE, SHRINK = 2.62, 0.2 -- a caixa aberta encolhe e some, antes de a câmera voltar para as costas da pessoa (s)
local TURNS = { 0, 45, -45, 90, -90, 135, -135, 180 } -- para que lado ela pode virar, procurando espaço (graus)

local player = Players.LocalPlayer
local options: any = {}
local warned = false

type Stage = {
	Id: string, Model: Model, Root: BasePart, Mine: boolean, From: number, Scale: number,
	Home: Folder, At: CFrame, Side: number, Crate: RideModel.Puppet, Ride: RideModel.Puppet, Ground: number, Done: { [string]: boolean },
	Bits: ((number) -> ())?, Quit: (() -> ())?, Open: boolean,
}
local stages: { Stage } = {}

BodyClips.Add({ VeicSurpresa = RideCut.Clip(S, MOUNT) }) -- o susto e a festa de quem ganhou

local function has(attribute: string): boolean
	return player ~= nil and player:GetAttribute(attribute) == true
end

local function scaled(cf: CFrame, k: number): CFrame
	return cf.Rotation + cf.Position * k
end

---------------------------------------------------------------------
-- O lugar: a caixa precisa de céu livre atrás da pessoa
---------------------------------------------------------------------

-- a sola da pessoa, virada para onde ela olha
local function floorOf(root: BasePart, humanoid: Humanoid): CFrame
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	return CFrame.lookAlong(root.Position - UP * (humanoid.HipHeight + root.Size.Y / 2), if look.Magnitude > 0.01 then look.Unit else -Vector3.zAxis)
end

local function people(): { Instance }
	local list: { Instance } = { FX.Folder() }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(list, other.Character)
		end
	end
	return list
end

-- virar para que lado, e a câmera de que lado (1 ou -1): o primeiro com a caixa e a câmera livres; se nenhum serve, o menos apertado
local function aim(at: CFrame, k: number): (CFrame, number)
	local skip = people()
	local boxes, rays = OverlapParams.new(), RaycastParams.new()
	boxes.FilterType, boxes.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, skip
	rays.FilterType, rays.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, skip
	local wide, high = S.Room[1] * k, (S.Room[2] - 0.8) * k
	local best, side, worst = at, 1, math.huge
	for _, turn in TURNS do
		local now = at * CFrame.Angles(0, math.rad(turn), 0)
		local bad = math.abs(turn) / 200
		for _, part in Workspace:GetPartBoundsInBox(now * CFrame.new(0, 0.8 * k + high / 2, S.Back * k), Vector3.new(wide, high, wide), boxes) do
			if part.Transparency < 0.9 and part.CanCollide then
				bad += 2
			elseif part.Transparency < 0.9 then
				bad += 0.4
			end
			if bad > 8 then
				break
			end
		end
		for _, one in { 1, -1 } do
			local blocked = 0
			for _, t in { 0, S.Burst, MOUNT, TIME } do
				local eye = RideCut.Eye(t, S)
				local head = (now * CFrame.new(0, 4.6 * k, 0)).Position
				local hit = Workspace:Raycast(head, now * Vector3.new(eye.X * one * k, eye.Y * k, eye.Z * k) - head, rays)
				blocked += if hit and hit.Instance.Transparency < 0.9 then 1.2 else 0
			end
			local score = bad + blocked + (if one < 0 then 0.05 else 0)
			if score < worst then
				best, side, worst = now, one, score
			end
		end
		if worst < 0.95 then
			break
		end
	end
	return best, side
end

-- quanto o chão da caixa é mais alto que o da pessoa (a guia, o canteiro)
local function step(at: CFrame, k: number): number
	local params = RaycastParams.new()
	params.FilterType, params.FilterDescendantsInstances, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, people(), true
	local from = (at * CFrame.new(0, 3, S.Back * k)).Position
	local hit = Workspace:Raycast(from, -UP * 8, params)
	local up = if hit then hit.Position.Y - at.Y else 0
	return if math.abs(up) < 1.6 then up else 0
end

---------------------------------------------------------------------
-- A caixa na rua
---------------------------------------------------------------------

local function straw(home: Instance): (CFrame, number) -> ()
	local B = S.Bits
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for i = 1, if SceneKit.Low() then B.Low else B.Count do
		local bit = FX.Block(home, Vector3.new(B.Size[1], B.Size[2], B.Size[3]), B.Colors[(i - 1) % #B.Colors + 1])
		bit.Name = "Palha"
		parts[i] = bit
	end
	return function(at: CFrame, t: number)
		for i = 1, #parts do
			local out, y, _, a, b = RaceCut.Bit(i, t, B)
			local way = i * 2.39996 -- em volta toda, um longe do outro
			local p = at * Vector3.new(math.cos(way) * out, 3 + y, math.sin(way) * out)
			frames[i] = CFrame.new(p.X, math.max(at.Y + 0.06, p.Y), p.Z) * CFrame.Angles(a, b, 0)
		end
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local function once(s: Stage, name: string, t: number, when: number, run: () -> ())
	if t >= when and not s.Done[name] then
		s.Done[name] = true
		run()
	end
end

-- o de verdade já está embaixo dela? (o servidor soldou, e chegou inteiro nesta tela)
local function mounted(s: Stage): boolean
	local real = s.Model:FindFirstChild(RideModel.NAME)
	return s.Model:GetAttribute("Ride") == s.Id and real ~= nil and BodyAnim.Whole(real)
end

local function finish(s: Stage)
	if not s.Open then
		return
	end
	s.Open = false
	local i = table.find(stages, s)
	if i then
		table.remove(stages, i)
	end
	if s.Quit then
		s.Quit()
	end
	s.Home:Destroy()
end

local function draw(s: Stage, t: number)
	local k = s.Scale
	if not s.Mine and t < SETTLE then
		local humanoid = s.Model:FindFirstChildOfClass("Humanoid")
		if humanoid then
			s.At = floorOf(s.Root, humanoid)
		end
	end
	local ground = s.At * CFrame.new(0, s.Ground, 0)
	local box = ground * CFrame.new(0, 0, S.Back * k)
	-- a caixa
	local small = 1 - math.clamp((t - GONE) / SHRINK, 0, 1) ^ 2
	if small > 0 then
		local c = RideCut.Crate(t, S)
		if not c.Up then
			c.Moves.Tampa, c.Moves.Sol, c.Moves.Mico = AWAY, AWAY, AWAY
		end
		local long = 1 + math.max(0, 1 - c.Sun) * 0.8 -- fechado, o pano desce comprido em volta do cabo
		s.Crate.Pose(ground * scaled(c.At, k), Vector3.new(c.Fat, c.Tall, c.Fat) * k * small, c.Moves, { Sol = { By = Vector3.new(c.Sun, long, c.Sun), From = RideCut.Top } })
	end
	-- o veículo, até o de verdade chegar embaixo dela
	local cf, size = RideCut.Ride(t, S)
	if cf and mounted(s) then
		cf = nil
		s.Done.Ride = true
	end
	if cf and not s.Done.Ride then
		local near = 1 - math.clamp((cf.Z - S.Slide) / (S.Back - S.Slide), 0, 1) -- da altura do chão da caixa à do chão da pessoa
		s.Ride.Place(s.At * CFrame.new(0, s.Ground * (1 - near), 0) * scaled(cf, k), size * k)
	else
		s.Ride.Place(AWAY)
	end
	-- o que estala em cada hora
	local low = SceneKit.Low()
	once(s, "Land", t, S.Land, function()
		FX.Sound("VeicCaixaCai", box.Position)
		FX.Puff(CFrame.lookAlong(box.Position + UP * 0.3, UP), X.Slam, 1.5)
		SceneKit.Ring(box.Position + UP * 0.15, 6 * k, S.Ring)
	end)
	once(s, "Burst", t, S.Burst, function()
		FX.Sound("VeicCaixaAbre", box.Position)
		SceneKit.Flash(box.Position + UP * 3 * k, S.Flash, 26)
		if not FX.Template("VeiculoAbre", box * CFrame.new(0, 2 * k, 0), 1.5) then
			s.Bits = straw(s.Home)
			if not low then
				FX.Puff(CFrame.lookAlong(box.Position + UP * 1.4 * k, UP), X.Smoke)
			end
		end
	end)
	once(s, "Out", t, S.Out, function()
		FX.Puff(CFrame.lookAlong((s.At * CFrame.new(0, 0.15, S.Slide * k)).Position, UP), X.Slam, 0.6)
	end)
	once(s, "Gone", t, GONE + SHRINK * 0.6, function()
		s.Crate.Model:Destroy()
		FX.Puff(CFrame.lookAlong(box.Position + UP * 0.8 * k, UP), X.Smoke, 0.7)
	end)
	if s.Bits then
		s.Bits(box, t - S.Burst)
	end
end

function RideScene.Step(now: number)
	for i = #stages, 1, -1 do
		local s = stages[i]
		local t = now - s.From
		if t >= TIME or not s.Model.Parent or not s.Root.Parent then
			if s.Model.Parent and s.Root.Parent and not s.Done.Ride and s.Done.Burst then -- não deu para subir: o veículo dela some numa fumacinha, e está na garagem
				FX.Puff(CFrame.lookAlong((s.At * CFrame.new(0, 1.4, S.Slide * s.Scale)).Position, UP), X.Smoke)
			end
			finish(s)
		else
			local ok, err = pcall(draw, s, math.max(0, t))
			if not ok then
				finish(s)
				if not warned then
					warned = true
					warn("[RideScene]", err)
				end
			end
		end
	end
end

function RideScene.Playing(): number
	return #stages
end

local function open(id: string, model: Model, root: BasePart, humanoid: Humanoid, mine: boolean): Stage
	local k = RideRules.Scale(humanoid.HipHeight + root.Size.Y / 2)
	local home = Instance.new("Folder")
	home.Name, home.Parent = "CaixaVeiculo", FX.Folder()
	local at, side = floorOf(root, humanoid), 1
	if mine then
		at, side = aim(at, k)
		root.CFrame = at.Rotation + root.Position -- de costas para onde a caixa vai cair
	end
	local s: Stage = {
		Id = id, Model = model, Root = root, Mine = mine, From = os.clock(), Scale = k, Home = home, At = at, Side = side, Ground = step(at, k), Done = {},
		Crate = RideModel.Puppet("Caixa", home), Ride = RideModel.Puppet(id, home), Bits = nil, Quit = nil, Open = true,
	}
	s.Crate.Place(AWAY)
	s.Ride.Place(AWAY)
	s.Quit = BodyAnim.Play(model, "VeicSurpresa")
	table.insert(stages, s)
	return s
end

---------------------------------------------------------------------
-- A câmera de quem abriu
---------------------------------------------------------------------

local function controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	pcall(function()
		ProximityPromptService.Enabled = free
	end)
	pcall(function()
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		local keys = module and (require(module) :: any):GetControls()
		if keys then
			(if free then keys.Enable else keys.Disable)(keys)
		end
	end)
end

-- "E também: o patinete", com o retrato dele na ponta da plaquinha; nil = só abriu um
local function plus(parent: Instance, also: { string }, center: UDim2, height: number, max: number, z: number): Frame?
	if #also == 0 then
		return nil
	end
	local names = {}
	for _, id in also do
		table.insert(names, Locale.T("RIDE_TO_" .. id))
	end
	local plate = Toy.Sign(parent, Locale.T("RIDE_ALSO", { ride = table.concat(names, ", ") }), Color3.fromHex(Config.UI.Kit.Tones.Epico[1]), center, height, max, z)
	plate.Name = "Also"
	RidePic.New(plate, also[1], { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, height * 0.36, 0.5, 1), Size = UDim2.fromOffset(height * 1.5, height * 1.5), Rotation = 6, ZIndex = 4 })
	return plate
end

-- o letreiro: a plaquinha e o nome do veículo, no pé da tela, em cima da faixa preta; dentro da faixa, o que abriu junto
local function sign(screen: ScreenGui, id: string, also: { string }): (Frame, Frame?)
	local view = UI.viewport()
	local wide = math.min(760, view.X / UI.currentScale() - 32)
	local box = UI.create("Frame", {
		Name = "Veiculo", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1 - Config.Cutscenes.BarFrac, -8), Size = UDim2.fromOffset(wide, 134), BackgroundTransparency = 1, Visible = false, Parent = screen,
	})
	UI.autoScale(box)
	Toy.Title(box, Locale.T("RIDE_" .. id), { Name = "Who", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, 0, 0, 86), StrokeThickness = 6, ZIndex = 2 })
	local plate = Toy.Sign(box, Locale.T("RIDE_OPENED"), Color3.fromHex(Config.UI.Kit.Tones.Perigo[1]), UDim2.new(0.5, 0, 0, 26), 46, wide, 3)
	plate.Rotation = -2
	local more = plus(screen, also, UDim2.fromScale(0.5, 1 - Config.Cutscenes.BarFrac * 0.52), 42, wide, 3)
	if more then
		more.Visible = false
		UI.autoScale(more)
	end
	return box, more
end

RideScene.Sign = sign

local function ask(action: string)
	task.spawn(function()
		local remotes = ReplicatedStorage:FindFirstChild("Remotes")
		local remote = remotes and remotes:FindFirstChild("Rides")
		if remote and remote:IsA("RemoteFunction") then
			pcall(remote.InvokeServer, remote, action)
		end
	end)
end

local function film(s: Stage, also: { string }): boolean
	local board: Frame?, more: Frame? = nil, nil
	return Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - s.From
		local camera = Workspace.CurrentCamera
		if not s.Open or t >= TIME or not camera or SceneKit.Body() ~= s.Model then
			return nil, nil
		end
		if board and not board.Visible and t > S.Burst + 0.12 then
			board.Visible = true
			UI.popIn(board)
		end
		if more and not more.Visible and t > S.Burst + 0.6 then
			more.Visible = true
			UI.popIn(more)
		end
		local eye, to, lens = RideCut.Eye(t, S)
		local k, side = s.Scale, s.Side
		local view = camera.ViewportSize
		return CFrame.lookAt(s.At * (Vector3.new(eye.X * side, eye.Y, eye.Z) * k), s.At * (Vector3.new(to.X * side, to.Y, to.Z) * k)), OpeningRules.Fov(lens, view.X / math.max(1, view.Y))
	end, {
		blend = S.Blend, out = S.Glide, high = true, keep = {},
		setup = function(screen: ScreenGui)
			controls(false)
			board, more = sign(screen, s.Id, also)
		end,
		skip = function() -- já sobe: o servidor põe o veículo embaixo dela, e o resto da cena some
			ask("Go")
			finish(s)
		end,
		done = function()
			controls(true)
		end,
	})
end

---------------------------------------------------------------------
-- O recado do alto
---------------------------------------------------------------------

local W, H, PIC, PLUS = 500, 118, 132, 42 -- PLUS: quanto ele cresce quando dois abriram de uma vez

local function garage()
	local module = script.Parent:FindFirstChild("RidePanel")
	if module then
		(require(module) :: any).Open()
	end
end

local function near(cups: number, next: string?): (number, string)
	if not next then
		return 1, if cups == 1 then Locale.T("RIDE_CUP") else Locale.T("RIDE_CUPS", { n = cups })
	end
	local goal = Config.Rides.List[next].Cups
	return cups / math.max(1, goal), cups .. "/" .. goal
end

local function notice(data: any)
	local host = options.Host
	if not host then
		return
	end
	local id, left = data.Id, tonumber(data.Left) or 0
	local tall = H + if #data.Also > 0 then PLUS else 0
	local gone = false
	local card: TextButton
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card = Toy.Card(host, { Name = "RideCall", LayoutOrder = if options.Order then options.Order() else 0, Size = UDim2.fromOffset(W, tall), Selectable = false }, if id then "Lendario" else "Noite", function()
		close()
		garage()
	end)
	-- o retrato pula para fora do cartão; o que ainda não abriu é só uma sombra
	local show = id or data.Next
	if show then
		UI.create("Frame", { Name = "Disc", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 70, 0.5, -3), Size = UDim2.fromOffset(94, 94), BackgroundColor3 = Color3.new(1, 1, 1), BackgroundTransparency = if id then 0.55 else 0.72, BorderSizePixel = 0, ZIndex = 2, Skin = false, Parent = card }, { UI.corner(99) })
		RidePic.New(card, show, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 70, 0.5, -10), Size = UDim2.fromOffset(PIC, PIC), Rotation = -5, ZIndex = 3 }).Set(show, if id then nil else "shade")
	end
	local x = 142
	local got = tonumber(data.Got) or 0
	Toy.Title(card, if id then Locale.T("RIDE_" .. id) elseif got == 1 then Locale.T("RIDE_GOT_ONE") else Locale.T("RIDE_GOT", { n = got }), {
		Name = "Title", Position = UDim2.fromOffset(x, 8), Size = UDim2.new(1, -x - 16, 0, 40), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3,
	})
	local share, text = near(tonumber(data.Cups) or 0, data.Next)
	local _, fill = Toy.Tube(card, { Name = "Cups", Position = UDim2.fromOffset(x, 50), Size = UDim2.fromOffset(W - x - 18, 30), ZIndex = 3 }, UI.Colors.Gold, text)
	fill(math.max(0, share - (if data.Next then got / Config.Rides.List[data.Next].Cups else 0)))
	fill(share, nil, 0.7)
	UI.label({
		Name = "Left", Position = UDim2.fromOffset(x, 82), Size = UDim2.new(1, -x - 16, 0, 25), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, StrokeThickness = 2.5, TextColor3 = UI.Colors.Paper, Parent = card,
		Text = if not data.Next then Locale.T("RIDE_FULL") elseif left == 1 then Locale.T("RIDE_LEFT_ONE", { ride = Locale.T("RIDE_TO_" .. data.Next) }) else Locale.T("RIDE_LEFT", { n = left, ride = Locale.T("RIDE_TO_" .. data.Next) }),
	})
	local more = plus(card, data.Also, UDim2.fromOffset(x - 2, H + PLUS / 2 - 7), 34, W - x - 50, 4)
	if more then
		more.AnchorPoint = Vector2.new(0, 0.5) -- alinhada com o texto de cima; o retrato fica na outra ponta, longe dele
	end
	FX.Sound("VeicTaca")
	UI.popIn(card)
	task.delay(S.Card, close)
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------

local function on(kind: string, data: any)
	if kind ~= "RideOpen" or type(data) ~= "table" then
		return
	end
	local mine = data.UserId == player.UserId
	local id = if type(data.Id) == "string" and Config.Rides.List[data.Id] then data.Id else nil
	data.Id = id
	if data.Next and not Config.Rides.List[data.Next] then
		data.Next = nil
	end
	local also: { string } = {}
	for _, one in if type(data.Also) == "table" then data.Also else {} do
		if Config.Rides.List[one] then
			table.insert(also, one)
		end
	end
	data.Also = also
	local model = if typeof(data.Model) == "Instance" and data.Model:IsA("Model") and data.Model.Parent then data.Model else nil
	local root = model and model:FindFirstChild("HumanoidRootPart")
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	local camera = Workspace.CurrentCamera
	local still = UI.lessMotion()
	local filmed = false
	if id and data.Watch == true and not still and camera and model and root and root:IsA("BasePart") and humanoid then
		local far = (camera.CFrame.Position - root.Position).Magnitude > X.Far
		if mine or (not far and #stages < (if has("LowGfx") then BAGS.Low else BAGS.High)) then
			if not mine or not Cutscenes.Busy() then
				local s = open(id, model, root, humanoid, mine)
				filmed = mine and film(s, also)
			end
		end
	end
	if mine and not filmed then
		notice(data)
	end
end

RideScene.On = on

function RideScene.Start(given: any)
	options = given or {}
	RunService.PreRender:Connect(function()
		if #stages > 0 then
			RideScene.Step(os.clock())
		end
	end)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local event = remotes:WaitForChild("Event") :: RemoteEvent
	event.OnClientEvent:Connect(function(kind: string, data: any)
		local ok, err = pcall(on, kind, data)
		if not ok and not warned then
			warned = true
			warn("[RideScene]", kind, err)
		end
	end)
end

return RideScene
