--[[
	TunnelHole (ModuleScript em StarterPlayer > StarterPlayerScripts): o alçapão do Doutor Tatu no salão que está na tela (Config.Tunnel; o lugar é o
	HomeLayout.Tunnel). Só desenho, nesta tela: a obra vem do atributo Tunnel do terreno (TunnelRules.Decode), que quem visita também vê; o tempo é o do
	servidor. As poses são do TunnelPose.
	  • cavando: a tampa em pé com a parada e o tempo que falta, o tatu jogando terra, o monte que cresce com a obra, a lanterna balançando;
	  • parado, ele espera do lado da tampa e acena para quem chega; pronta, faz festa e a placa fica verde; as seis, capacete e placa de ouro;
	  • com a casa sendo roubada ele se esconde lá dentro: só os óculos na fresta;
	  • na parede da porta, a tábua com o mapa das linhas: a cada parada que fica pronta, a linha cresce (TunnelMap.Paper);
	  • menos movimento: parado numa pose, com a placa certa. Gráficos leves: metade dos quadros e sem as luzes;
	  • a terra voando troca pelo efeito do dono (ReplicatedStorage/VFX/TunelTerra), se ele existir.
	  TunnelHole.Start()
	  TunnelHole.Now() -> Hole?                 o alçapão na tela
	  TunnelHole.Depart(base, parada)           alguém embarcou: o tatu abre a tampa, bate continência e fecha
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local ModelStore = require(Shared:WaitForChild("ModelStore"))
local Rules = require(Shared:WaitForChild("TunnelRules"))
local TunnelPose = require(Shared:WaitForChild("TunnelPose"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local TunnelMap = require(script.Parent:WaitForChild("TunnelMap"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TunnelHole = {}

local C = Config.Tunnel
local INK, DARK, YELLOW = Color3.fromHex("#2B2D48"), Color3.fromHex("#1D2140"), Color3.fromHex("#FFC634")
local CREAM, OPEN, GOLD = Color3.fromHex("#FFF1D6"), Color3.fromHex("#8CF59A"), Color3.fromHex("#FFE27A")
local FADE = 1 -- a tela só chama de pronta um segundo depois: o relógio dela pode estar um tico adiantado
local AWAY = CFrame.new(0, 4000, 0)
local PAPER = { 3.72, 2.2, 100 } -- a folha do mapa na tábua da parede: largura, altura e pontos por stud
local player = Players.LocalPlayer

type Board = { Part: Part, Top: TextLabel, Low: TextLabel }
export type Hole = {
	Index: number, Plot: Instance, Frame: CFrame, Folder: Folder, Joints: TunnelPose.Joints, -- Frame = o do alçapão no mundo
	hatch: MalaModel.Rig, tatu: MalaModel.Rig, sign: Board, lid: Board, under: CFrame, draw: MalaModel.Drawer,
	hall: CFrame, map: MalaModel.Rig?, paper: Part, wall: SurfaceGui, drawn: string, -- a tábua das linhas: o salão, a folha dela e o que está pintado
	state: Rules.State, raid: boolean, gold: boolean, trip: { at: number, stop: number, digging: boolean }?,
	links: { RBXScriptConnection }, step: RBXScriptConnection?, skip: boolean, second: number, weight: number, came: number, left: number,
	tosses: number, yours: boolean, -- quantas vezes a terra já voou, e se quem a desenha é o efeito do dono
}

local hole: Hole? = nil -- o que está na tela
local builtAt = 0 -- com quantas caixas de modelos ele foi montado (ModelStore.Stock)
local kept: Hole? = nil -- o último montado, fora do mundo: voltar para a mesma casa não monta de novo
local started = false

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function homeOf(index: number): Instance?
	local homes = Workspace:FindFirstChild("Homes")
	return homes and homes:FindFirstChild("Home" .. index)
end

---------------------------------------------------------------------
-- Montar
---------------------------------------------------------------------

-- uma folha invisível, com o papel na face da frente
local function sheet(folder: Instance, name: string, width: number, height: number, pixels: number): (Part, SurfaceGui)
	local part = Instance.new("Part")
	part.Name, part.Size, part.Transparency, part.CFrame = name, Vector3.new(width, height, 0.05), 1, AWAY
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Parent = folder
	local gui = Instance.new("SurfaceGui")
	gui.Face, gui.SizingMode, gui.PixelsPerStud, gui.LightInfluence = Enum.NormalId.Front, Enum.SurfaceGuiSizingMode.PixelsPerStud, pixels, 0.15
	gui.Parent = part
	return part, gui
end

-- um quadro escrito: a linha de cima e, no visor escuro, a de baixo. rim = a cor do quadro em volta
local function board(folder: Instance, name: string, width: number, height: number, rim: Color3, share: number): Board
	local part, gui = sheet(folder, name, width, height, 90)
	local card = UI.create("Frame", { Name = "Card", Size = UDim2.fromScale(1, 1), BackgroundColor3 = rim, Skin = false, Parent = gui }, { UI.corner(16) })
	local dark = UI.create("Frame", { Name = "Visor", Position = UDim2.new(0, 9, share, 0), Size = UDim2.new(1, -18, 1 - share, -9), BackgroundColor3 = DARK, Skin = false, Parent = card }, { UI.corner(12) })
	local function line(parent: Instance, id: string, y: number, h: number, color: Color3): TextLabel
		return UI.create("TextLabel", {
			Name = id, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, y), Size = UDim2.fromScale(0.92, h), BackgroundTransparency = 1, Font = UI.TitleFont, Text = "", TextColor3 = color,
			TextScaled = true, Skin = false, ZIndex = 3, Parent = parent,
		})
	end
	return { Part = part, Top = line(card, "Top", share * 0.14, share * 0.78, INK), Low = line(dark, "Low", 0.08, 0.84, CREAM) }
end

local function build(index: number): Hole?
	local hall = HomeInside.Frame(index)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	if not (hall and plot) then
		return nil
	end
	local L = HomeLayout.Tunnel
	local frame = hall * CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0)
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaTunel"
	local hatch, tatu = MalaModel.New("Alcapao", folder), MalaModel.New("DoutorTatu", folder)
	if not (hatch and tatu) then
		folder:Destroy()
		return nil
	end
	local function box(name: string, label: string?): (Vector3?, Vector3?)
		return MalaModel.Area(if name == "Alcapao" then hatch else tatu, label)
	end
	local spots = if hatch.Made then TunnelPose.Boards(box) else TunnelPose
	local s, l = spots.Sign, spots.Lid
	local paper, wall = sheet(folder, "TunelLinhas", PAPER[1] * L.Map.Scale, PAPER[2] * L.Map.Scale, PAPER[3] / L.Map.Scale)
	local fresh: Hole = {
		Index = index, Plot = plot, Frame = frame, Folder = folder, Joints = TunnelPose.Joints(box), hatch = hatch, tatu = tatu,
		sign = board(folder, "TunelPlaca", s[4], s[5], YELLOW, 0.38), lid = board(folder, "TunelTampa", l[4], l[5], DARK, 0.36),
		under = CFrame.fromMatrix(Vector3.new(l[1], l[2] - 0.05, l[3]), -Vector3.xAxis, Vector3.zAxis, Vector3.yAxis), -- a face de baixo da tampa
		hall = hall, map = MalaModel.New("MapaLinhas", folder), paper = paper, wall = wall, drawn = "",
		draw = MalaModel.Drawer(folder, frame, false), state = Rules.Decode(nil), raid = false, gold = false, trip = nil,
		links = {}, step = nil, skip = false, second = -1, weight = 0, came = 0, left = -100, tosses = -1, yours = false,
	}
	fresh.sign.Part.CFrame = frame * CFrame.new(s[1], s[2], s[3] + 0.05) * CFrame.Angles(0, math.pi, 0)
	for _, part in hatch.Parts do -- o alçapão faz sombra no chão; o resto é miúdo
		part.CastShadow = part.Size.Magnitude > 3
	end
	task.spawn(function() -- as malhas já vão chegando antes de a porta abrir
		pcall(ContentProvider.PreloadAsync, ContentProvider, { folder })
	end)
	return fresh
end

local function scrap(old: Hole?)
	if old then
		old.draw.Drop()
		old.Folder:Destroy()
	end
end

---------------------------------------------------------------------
-- A obra agora, e o que está escrito
---------------------------------------------------------------------

local function refresh(target: Hole)
	target.state = Rules.Decode(target.Plot:GetAttribute("Tunnel"))
	target.raid = target.Plot:GetAttribute("Owner") ~= player.UserId
	target.second = -1
	local gold = Rules.Full(target.state)
	if gold ~= target.gold then
		target.gold = gold
		for i, part in target.tatu.Parts do -- o capacete de quem fechou a linha
			if target.tatu.Labels[i] == "Capacete" and part.Material ~= Enum.Material.Neon then
				part.Color = if gold then YELLOW else target.tatu.Colors[i]
				part.Reflectance = if gold then 0.18 else 0
			end
		end
	end
end

local function put(label: TextLabel, text: string, color: Color3)
	if label.Text ~= text or label.TextColor3 ~= color then
		label.Text, label.TextColor3 = text, color
	end
end

local function write(target: Hole, time: number)
	local state, trip = target.state, target.trip
	local digging, news = Rules.Left(state, time - FADE) ~= nil, Rules.News(state, time - FADE)
	local count = MalaRules.Clock(math.max(0, state.Digging - time))
	local text, color = Locale.T("TUNNEL_SIGN_JOB"), CREAM
	if target.raid then
		text = Locale.T("TUNNEL_SIGN_JOB")
	elseif digging then
		text, color = count, MalaModel.Color(Rules.Color[state.Level + 1])
	elseif news then
		text, color = Locale.T("TUNNEL_SIGN_DONE"), OPEN
	elseif target.gold then
		text, color = Locale.T("TUNNEL_FULL"), GOLD
	end
	put(target.sign.Low, text, color)
	-- a face de baixo da tampa: a parada que está sendo cavada e o tempo; no embarque, para onde vai
	local stop = if trip then trip.stop elseif digging then state.Level + 1 else state.Level
	if stop > 0 then
		put(target.lid.Top, Locale.T("TUNNEL_STOP_" .. stop), MalaModel.Color(Rules.Color[stop]))
	end
	put(target.lid.Low, if digging then count else Locale.T("TUNNEL_ONE_WAY"), CREAM)
	-- a tábua da parede: só se pinta de novo quando a linha cresce, uma obra começa, a base sobe ou a língua muda
	local open = Rules.Open(state, time - FADE)
	local level = tonumber(target.Plot:GetAttribute("BaseLevel")) or 1 -- o preço da próxima acompanha a base
	local drawn = open .. tostring(digging) .. level .. Locale.Language()
	if target.drawn ~= drawn then
		target.drawn = drawn
		target.sign.Top.Text = Locale.T("TUNNEL_SIGN_NAME")
		target.wall:ClearAllChildren()
		TunnelMap.Paper(target.wall, PAPER[1] * PAPER[3], PAPER[2] * PAPER[3], open, digging, level)
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

-- quem está olhando, e há quanto tempo chegou
local function eyes(target: Hole, time: number, dt: number): TunnelPose.Look?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return nil
	end
	local at = target.Frame:PointToObjectSpace(root.Position)
	local close = at.Z > -2 and Vector3.new(at.X, 0, at.Z).Magnitude < 11
	if close then
		if target.weight <= 0 and time - target.left > 6 then
			target.came = time
		end
		target.left = time
	end
	target.weight = math.clamp(target.weight + (if close then 2.6 else -1.8) * dt, 0, 1)
	return { X = at.X, Z = at.Z, W = target.weight, Since = time - target.came }
end

local function step(target: Hole, dt: number)
	local still, trip = UI.lessMotion(), target.trip
	if trip and os.clock() - trip.at >= C.Ride then
		target.trip, trip, target.second = nil, nil, -1
	end
	if not trip and low() then -- metade dos quadros
		target.skip = not target.skip
		if target.skip then
			return
		end
	end
	local time = Workspace:GetServerTimeNow()
	if math.floor(time) ~= target.second then
		target.second = math.floor(time)
		write(target, time)
	end
	local state, frame, draw = target.state, target.Frame, target.draw
	local left = Rules.Left(state, time - FADE)
	local digging = left ~= nil

	local pose: TunnelPose.Pose
	if trip then
		pose = TunnelPose.Depart(if still then 1 else os.clock() - trip.at, trip.digging)
	else
		pose = TunnelPose.Idle(if still then (if digging then 0.55 else 1) else time, {
			Digging = digging, News = Rules.News(state, time - FADE) ~= nil, Full = target.gold, Hidden = target.raid, Level = state.Level,
		}, if still then nil else eyes(target, time, dt))
	end
	local f = TunnelPose.Frames(pose, target.Joints)
	MalaModel.Put(target.hatch, frame, f.Hatch)
	MalaModel.Put(target.tatu, if trip and target.raid then AWAY else frame * f.At, f.Moves)
	target.lid.Part.CFrame = frame * f.Hatch.Tampa * target.under

	if left then
		for _, e in TunnelPose.Site(1 - math.clamp(left / C.Stops[state.Level + 1].Time, 0, 1)) do
			draw.Part(e.Shape, e.At, e.Size, e.Color, e.Material, e.Alpha)
		end
		if not (trip or still or target.raid) then
			local tosses = TunnelPose.Tosses(time)
			if tosses ~= target.tosses then
				target.tosses = tosses
				target.yours = FX.Template("TunelTerra", frame * CFrame.Angles(0, math.pi, 0), 1) -- a frente do efeito é o lado da pessoa
			end
			if not target.yours then
				for _, e in TunnelPose.Clods(time) do
					draw.Part(e.Shape, e.At, e.Size, e.Color, e.Material, e.Alpha)
				end
			end
		end
	end
	if not low() then
		draw.Lamp((f.Hatch.Lanterna * CFrame.new(target.Joints.Lanterna - Vector3.new(0, 0.56, 0))).Position, 0xFFC46B, 13, 1.3)
		if (pose.Lid or 0) > 30 then
			draw.Lamp(Vector3.new(0, 1.7, 0.9), 0xFFA94D, 9, 0.9)
		end
	end
	draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- Entrar e sair
---------------------------------------------------------------------

local function close()
	local old = hole
	hole = nil
	if old then
		for _, link in old.links do
			link:Disconnect()
		end
		table.clear(old.links)
		if old.step then
			old.step:Disconnect()
			old.step = nil
		end
		old.trip = nil
		old.Folder.Parent = nil
	end
end

local function open(index: number)
	close()
	local home = homeOf(index)
	if not home or (tonumber(home:GetAttribute("Level")) or 0) < C.House then
		return -- o Doutor Tatu só pega obra em casa de tijolo
	end
	local plots = Workspace:FindFirstChild("Plots")
	local stock = ModelStore.Stock() -- (chegaram mais modelos: o Tatu simples dá lugar ao de verdade)
	if not (kept and kept.Index == index and kept.Plot == (plots and plots:FindFirstChild("Plot" .. index)) and builtAt == stock) then
		scrap(kept)
		kept, builtAt = build(index), stock
	end
	local target = kept
	if not target then
		return
	end
	hole = target
	target.weight, target.left = 0, -100
	refresh(target)
	target.Folder.Parent = Workspace
	if target.map then -- a tábua vai para a parede no primeiro quadro, com o resto
		local M = HomeLayout.Tunnel.Map
		local at = target.hall * CFrame.new(M.X, M.Y, M.Z[home:GetAttribute("Level")] or M.Z[C.House]) * CFrame.Angles(0, math.pi, 0)
		MalaModel.Put(target.map, at, nil, M.Scale)
		target.paper.CFrame = at * CFrame.new(0, 0, 0.11 * M.Scale + 0.025) * CFrame.Angles(0, math.pi, 0)
	end
	for _, name in { "Tunnel", "Owner" } do
		table.insert(target.links, target.Plot:GetAttributeChangedSignal(name):Connect(function()
			refresh(target)
		end))
	end
	local warned = false
	target.step = RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(step, target, dt)
		if not ok and not warned then
			warned = true
			warn("[TunnelHole]", err)
		end
	end)
end

function TunnelHole.Now(): Hole?
	return hole
end

function TunnelHole.Depart(index: any, stop: any)
	local target = hole
	if not target or target.Index ~= index or not C.Stops[stop] then
		return
	end
	target.trip = { at = os.clock(), stop = stop, digging = Rules.Left(target.state, Workspace:GetServerTimeNow() - FADE) ~= nil and not target.raid }
	target.second = -1
	FX.Sound("HideIn", target.Frame.Position)
end

function TunnelHole.Start()
	if started or not Config.Home.On then
		return
	end
	started = true
	local function show(index: number, on: boolean)
		local ok, err = pcall(function()
			if on then
				open(index)
			elseif hole and hole.Index == index then
				close()
			end
		end)
		if not ok then
			warn("[TunnelHole]", err)
		end
	end
	HomeInside.Changed:Connect(show)
	local at = HomeInside.Now()
	if at then
		show(at, true)
	end
end

return TunnelHole
