--[[
	TunnelRide (ModuleScript em StarterPlayer > StarterPlayerScripts): a viagem no túnel da casa (Config.Tunnel; as contas são do TunnelPose.Ride), só na
	tela de quem viaja: ele pula no alçapão, desce sentado no carrinho de mina por um túnel de terra com lampiões passando, faísca nos trilhos, a freada
	embaixo da placa da parada, onde o Doutor Tatu acena, e a tampa do bueiro pula na rua. Quem leva o corpo é o servidor (Game/Tunnel); a cena só
	acompanha, e acaba sozinha mesmo que nenhum aviso chegue. O túnel só existe enquanto é usado.
	  • menos movimento: nada corre. Um corte com a placa da parada, e a pessoa já está lá;
	  • gráficos leves: menos pedaços de túnel, menos lampiões acesos e menos faísca;
	  • o efeito do dono, se existir em ReplicatedStorage/VFX, entra no lugar do nosso: TunelFaisca (a freada) e TunelTremor (a tampa da rua tremendo).
	  TunnelRide.Prepare()          deixa o túnel montado, fora do mundo (o mapa das linhas chama ao abrir): na hora da viagem nada engasga
	  TunnelRide.Forget()           desistiu de viajar: desmonta
	  TunnelRide.On(aviso)          o "TunnelRide" do servidor: a minha viagem, ou a de alguém no salão em que estou
	  TunnelRide.Ended(aviso)       o "TunnelEnd": se não chegou lá, a cena para na hora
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
local Rules = require(Shared:WaitForChild("TunnelRules"))
local TunnelPose = require(Shared:WaitForChild("TunnelPose"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local HomeScene = require(script.Parent:WaitForChild("HomeScene"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local TunnelHole = require(script.Parent:WaitForChild("TunnelHole"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TunnelRide = {}

local C = Config.Tunnel
local TIMES = TunnelPose.RideTimes
local UP = 170 -- o túnel é montado no céu, bem acima dos salões
local AWAY = CFrame.new(0, 4000, 0)
local NAVY, CREAM, GLARE = 0x20264F, 0xFFF4E2, Color3.fromHex("#FFF2D8")
local KEEP = { AvenidaCinema = true }
local player = Players.LocalPlayer

type Stage = {
	Folder: Folder, Frame: CFrame, Index: number, Gold: boolean, Source: Model, Joints: TunnelPose.Joints,
	pieces: { MalaModel.Rig }, slots: { number }, cart: MalaModel.Rig, tatu: MalaModel.Rig, draw: MalaModel.Drawer, statue: SceneKit.Statue, hips: number, name: TextLabel, board: BasePart,
	scrapes: number, sparks: boolean, rumble: boolean?, -- as raspadas da freada que já tocaram, e se a faísca e o tremor são os do dono
}

local stage: Stage? = nil
local running: { stop: () -> () }? = nil

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function myPlot(): (number?, Instance?)
	local index = tonumber(player:GetAttribute("Plot"))
	local plots = Workspace:FindFirstChild("Plots")
	return index, if index and plots then plots:FindFirstChild("Plot" .. index) else nil
end

---------------------------------------------------------------------
-- Montar e desmontar
---------------------------------------------------------------------

local function scrap()
	local old = stage
	stage = nil
	if old then
		old.draw.Drop()
		old.Folder:Destroy()
	end
end

-- a cópia do boneco que senta no carrinho. Se o servidor já o apagou (a viagem começou), ela volta a aparecer
local function doll(source: Model, folder: Instance): SceneKit.Statue?
	local statue = SceneKit.Statue(source, folder)
	if statue and source:GetAttribute("Hidden") == true then
		for _, d in statue.Model:GetDescendants() do
			if d:IsA("BasePart") then
				local covered = d.Parent ~= nil and d.Parent:FindFirstChild("Model3D") ~= nil
				d.Transparency = if d == statue.Root or covered then 1 else 0
			elseif d:IsA("Decal") then
				d.Transparency = 0
			end
		end
	end
	return statue
end

local function build(): Stage?
	local character = SceneKit.Body()
	local index, plot = myPlot()
	local hall = if index then HomeInside.Frame(index) else nil
	if not (character and index and hall) then
		return nil
	end
	local gold = Rules.Full(Rules.Decode(plot and plot:GetAttribute("Tunnel")))
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaTunelViagem"
	local cart, tatu = MalaModel.New(if gold then "CarrinhoOuro" else "Carrinho", folder), MalaModel.New("DoutorTatu", folder)
	local pieces = {}
	for i = 1, if low() then 4 else 6 do
		pieces[i] = MalaModel.New("TunelTrecho", folder)
	end
	local statue = doll(character, folder)
	if not (cart and tatu and #pieces > 0 and statue) then
		folder:Destroy()
		return nil
	end
	for _, piece in pieces do
		for _, part in piece.Parts do -- a terra não deixa o sol entrar
			part.CastShadow = part.Size.Magnitude > 8
		end
	end
	local function box(name: string, label: string?): (Vector3?, Vector3?)
		if name == "DoutorTatu" then
			return MalaModel.Area(tatu, label)
		end
		local hole = TunnelHole.Now()
		return if hole then MalaModel.Area(hole.hatch, label) else nil
	end
	-- o nome da parada, na faixa da placa
	local board = FX.Block(folder, Vector3.new(4.4, 0.9, 0.05), { 0, 0, 0 })
	board.Name, board.Transparency = "TunelParada", 1
	local gui = Instance.new("SurfaceGui")
	gui.Face, gui.SizingMode, gui.PixelsPerStud, gui.LightInfluence = Enum.NormalId.Front, Enum.SurfaceGuiSizingMode.PixelsPerStud, 90, 0
	gui.Parent = board
	local name = UI.create("TextLabel", { Name = "Text", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Font = UI.TitleFont, Text = "", TextColor3 = Color3.new(1, 1, 1), TextScaled = true, Skin = false, Parent = gui })
	local torso = statue.At.LowerTorso
	local frame = hall * CFrame.new(0, UP, 0)
	return {
		Folder = folder, Frame = frame, Index = index, Gold = gold, Source = character, Joints = TunnelPose.Joints(box), pieces = pieces, slots = {}, cart = cart, tatu = tatu,
		draw = MalaModel.Drawer(folder, frame, false), statue = statue, hips = if torso then torso.Y - 0.2 else 2, name = name, board = board,
		scrapes = 0, sparks = false, rumble = nil,
	}
end

function TunnelRide.Prepare()
	local index, plot = myPlot()
	local gold = Rules.Full(Rules.Decode(plot and plot:GetAttribute("Tunnel")))
	local have = stage
	if running or UI.lessMotion() or have and have.Index == index and have.Gold == gold and have.Source == player.Character then
		return
	end
	scrap()
	local fresh = build()
	stage = fresh
	if fresh then
		task.spawn(function()
			pcall(ContentProvider.PreloadAsync, ContentProvider, { fresh.Folder })
		end)
	end
end

function TunnelRide.Forget()
	if not running then
		scrap()
	end
end

---------------------------------------------------------------------
-- Um quadro da viagem
---------------------------------------------------------------------

local function paint(s: Stage, r: TunnelPose.Ride, t: number, hatch: CFrame, street: CFrame, stop: number)
	local draw = s.draw
	if r.Phase == "Hall" then
		s.statue.Place(hatch * (r.Floor :: CFrame), SceneKit.Rad(r.Body :: any))
	elseif r.Phase == "Tunnel" then
		-- os pedaços que ficaram para trás passam para a frente
		local first, count = TunnelPose.Slot(r.Camera.Position.Z), #s.pieces
		for k = first, first + count - 1 do
			local i = k % count + 1
			if s.slots[i] ~= k then
				s.slots[i] = k
				MalaModel.Put(s.pieces[i], s.Frame * CFrame.new(0, 0, -TunnelPose.Piece * k))
			end
			if k < first + (if low() then 1 else 4) then
				draw.Lamp(Vector3.new(-1.75, 3.5, -TunnelPose.Piece * k), 0xFFB45A, 19, 2.4)
			end
		end
		draw.Part("Block", CFrame.new(0, 3, -TunnelPose.Piece * (first + count - 0.4)), Vector3.new(14, 14, 1), 0x050302)
		local cart = r.Cart :: CFrame
		local wheel = CFrame.Angles(-(r.Spin % (2 * math.pi)), 0, 0)
		local moves = {}
		for label, z in { RodaF = -1, RodaT = 1 } do
			local _, middle = MalaModel.Area(s.cart, label)
			local at = CFrame.new(0, if middle then middle.Y else 0.4, if middle then middle.Z else z)
			moves[label] = at * wheel * at:Inverse()
		end
		MalaModel.Put(s.cart, s.Frame * cart, moves)
		draw.Lamp((cart * CFrame.new(0, 2.2, -5)).Position, 0xFFE9B0, 22, 1.8)
		s.statue.Place(s.Frame * (r.Floor :: CFrame), SceneKit.Rad(r.Body :: any))
		local wave = r.Wave :: TunnelPose.Pose
		MalaModel.Put(s.tatu, s.Frame * (r.Guide :: CFrame) * CFrame.new(0, wave.Y or 0, 0), TunnelPose.Frames(wave, s.Joints).Moves)
		local scrape = TunnelPose.Scrapes[s.scrapes + 1]
		if scrape and t >= scrape then
			s.scrapes += 1
			s.sparks = FX.Template("TunelFaisca", s.Frame * cart, 0.6)
		end
		for i, e in TunnelPose.Sparks(t, if s.sparks then -1 else r.Brake, r.U) do
			if i % 2 == 0 or not low() then
				draw.Part(e.Shape, cart * e.At, e.Size, e.Color, e.Material, e.Alpha)
			end
		end
		-- a placa da parada: a argola da cor dela e a faixa com o nome
		local sign, flat = r.Sign :: CFrame, CFrame.Angles(0, math.rad(90), 0)
		draw.Part("Cylinder", sign * flat, Vector3.new(0.3, 3.5, 3.5), Rules.Color[stop])
		draw.Part("Cylinder", sign * CFrame.new(0, 0, 0.12) * flat, Vector3.new(0.3, 2.7, 2.7), CREAM)
		draw.Part("Block", sign * CFrame.new(0, 0, 0.24), Vector3.new(4.9, 1.1, 0.3), NAVY)
		s.board.CFrame = s.Frame * sign * CFrame.new(0, 0, 0.43) * CFrame.Angles(0, math.pi, 0)
	else -- a rua: as pedrinhas pulam em volta da tampa (quem a faz pular é o aviso do servidor, no EscapeFX)
		s.statue.Place(AWAY)
		if s.rumble == nil then
			s.rumble = FX.Template("TunelTremor", CFrame.new(street.Position), 0.6)
		end
		local rel = s.Frame:ToObjectSpace(street)
		for _, e in if s.rumble then {} else TunnelPose.Rumble(t) do
			draw.Part(e.Shape, rel * e.At, e.Size, e.Color, e.Material, e.Alpha)
		end
	end
	draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

-- menos movimento: um corte com a placa da parada, e pronto
local function cut(stop: number)
	local host = UI.create("ScreenGui", { Name = "AvenidaTunelCorte", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder, Parent = player:WaitForChild("PlayerGui") })
	local back = UI.create("Frame", { Name = "Earth", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromHex("#2A1810"), BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, Parent = host })
	local tone = MalaModel.Color(Rules.Color[stop])
	local ring = UI.create("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(250, 250), BackgroundColor3 = MalaModel.Color(CREAM), Skin = false, Visible = false, ZIndex = 2, Parent = back }, {
		UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }), UI.create("UIStroke", { Color = tone, Thickness = 30 }),
	})
	local band = UI.create("Frame", { Name = "Band", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(440, 92), BackgroundColor3 = MalaModel.Color(NAVY), Skin = false, ZIndex = 3, Parent = ring }, { UI.corner(16) })
	UI.create("TextLabel", { Name = "Stop", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -36, 1, -22), BackgroundTransparency = 1, Font = UI.TitleFont, Text = Locale.T("TUNNEL_STOP_" .. stop), TextColor3 = Color3.new(1, 1, 1), TextScaled = true, Skin = false, ZIndex = 4, Parent = band })
	UI.autoScale(ring)
	local over = false
	local t0 = os.clock()
	local function finish()
		if not over then
			over = true
			running, HomeScene.Quiet = nil, false
			host:Destroy()
		end
	end
	running = { stop = finish }
	HomeScene.Quiet = true
	task.spawn(function()
		while not over do
			local t = os.clock() - t0
			if t >= TIMES.Long + 0.25 then
				break
			end
			local dark = math.min(1, t / 0.2) * (1 - math.clamp((t - TIMES.Long) / 0.25, 0, 1))
			back.BackgroundTransparency = 1 - dark
			ring.Visible = dark > 0.85
			RunService.RenderStepped:Wait()
		end
		finish()
	end)
end

local function film(s: Stage, stop: number, to: Vector3): boolean
	local L = HomeLayout.Tunnel
	local hall = HomeInside.Frame(s.Index) :: CFrame
	local hatch = hall * CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0)
	local street = CFrame.lookAlong(to, Vector3.xAxis) -- o servidor deixa a pessoa olhando para o lado da avenida
	local camera = Workspace.CurrentCamera
	local _, root = SceneKit.Body()
	local here = if root then root.Position else hatch.Position
	local from = hatch:PointToObjectSpace(here)
	local zoom = if camera then math.clamp((camera.CFrame.Position - here - Vector3.new(0, 1.5, 0)).Magnitude, 4, 24) else 12
	local t0, beat, over, shade = os.clock(), 0, false, nil :: Frame?
	s.name.Text = Locale.T("TUNNEL_STOP_" .. stop)
	table.clear(s.slots)
	s.Folder.Parent = Workspace
	local function finish()
		if not over then
			over = true
			running, HomeScene.Quiet = nil, false
			scrap()
		end
	end
	local on = Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - t0
		if over or t >= TIMES.End then
			return nil, nil
		end
		while beat < #TunnelPose.Beats and t >= TunnelPose.Beats[beat + 1][1] do
			beat += 1
			local b = TunnelPose.Beats[beat]
			FX.Sound(b[2], nil, b[3], b[4])
		end
		local r = TunnelPose.Ride(t, from, s.hips, zoom)
		paint(s, r, t, hatch, street, stop)
		if shade then
			shade.BackgroundTransparency = 1 - r.Flash
		end
		return (if r.Phase == "Hall" then hatch elseif r.Phase == "Tunnel" then s.Frame else street) * r.Camera, r.Fov
	end, {
		blend = 0.14, keep = KEEP,
		setup = function(screen: ScreenGui)
			shade = UI.create("Frame", { Name = "Glare", Size = UDim2.fromScale(1, 1), BackgroundColor3 = GLARE, BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = screen })
		end,
		done = finish,
	})
	if on then
		running = { stop = finish }
		HomeScene.Quiet = true
	else
		finish()
	end
	return on
end

function TunnelRide.On(notice: any)
	if type(notice) ~= "table" or not C.Stops[notice.Stop] then
		return
	end
	TunnelHole.Depart(notice.Plot, notice.Stop)
	if notice.UserId ~= player.UserId or running then
		return
	end
	if UI.lessMotion() then
		cut(notice.Stop)
		return
	end
	TunnelRide.Prepare()
	local s = stage
	if s and typeof(notice.To) == "Vector3" then
		film(s, notice.Stop, notice.To)
	else
		cut(notice.Stop) -- não deu para montar: a placa conta a viagem
	end
end

function TunnelRide.Ended(notice: any)
	local now = running
	if now and type(notice) == "table" and notice.Arrived ~= true then
		now.stop()
	end
end

return TunnelRide
