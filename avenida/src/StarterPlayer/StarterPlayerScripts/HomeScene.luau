--[[
	HomeScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena de ENTRAR e SAIR de casa (Config.Home.Scene; as contas no
	Shared/HomeSceneRules). O servidor manda Effect "Home" ({ step, plot, raid, level, by, time }) quando aceita o pedido e leva a pessoa `time`
	segundos depois (o atributo HomeIn). Aqui é só a tela:
	  • o dono: a chave gira, os pistões recolhem um por um, a porta abre pesada, sai luz quente com poeirinha, ele anda até ela e a câmera vai atrás.
	    A porta vira luz, cobre a tela e, do outro lado, uma porta se abre para o salão. Na primeira visita da sessão a câmera voa do cofre até ele,
	    passando pelos troféus (PULAR sai, e mexer no controle também); nas outras é curtinha;
	  • quem invade: a porta range aos trancos, ele passa agachado, o alarme pisca, e o salão aparece no círculo da lanterna;
	  • sair: o contrário, curto, com a claridade da rua;
	  • a porta dos outros abre e fecha na tela de quem está perto, com a luz saindo;
	  • "menos movimento": um clarão só. Entrou ou saiu sem aviso (o Effect se perdeu, renasceu, foi posto para fora): um clarão também;
	  • o nome do lugar, dois segundos, na primeira vez da sessão em cada nível (e em cada casa dos outros).
	Nada mexe no controle depois que a passagem abre. Tudo o que a cena muda (a porta que deixa passar, a lente, a câmera) volta no fim, na morte e
	se o pedido não valeu.
	  HomeScene.Start()
	  HomeScene.Signal(boneco, sinal)     o que o Effect "Home" faz (a conferência chama)
	  HomeScene.Busy() -> boolean         a cena está na tela
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Layout = require(Shared:WaitForChild("HomeLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("HomeSceneRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local DoorFX = require(script.Parent:WaitForChild("DoorFX"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local HouseLayout = require(Shared:WaitForChild("HouseLayout"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local HomeScene = {}
HomeScene.Quiet = false -- o túnel da casa (TunnelRide) tem a passagem dele: enquanto ela corre, a troca de lugar não pisca aqui

local S = Config.Home.Scene
local CAMERA, BODY, EYE = "AvenidaHomeCamera", "AvenidaHomeBody", "AvenidaHomeEye"
local HAND = Enum.Font.PermanentMarker
local BANDS = #S.Steps -- as portas em volta da que se abre
local ROUND = 0.22 -- o canto redondo do alto da porta, em partes da largura
local DOOR = 0.62 -- a largura da porta, em partes da altura
local player = Players.LocalPlayer

type Signal = { step: string, plot: number, raid: boolean?, level: number?, by: number?, time: number? }
type Beat = { t: number, name: string, volume: number, speed: number }
type Scene = {
	into: boolean, raid: boolean, still: boolean, def: any, plot: Instance, index: number, level: number, time: number, t0: number, from: Vector2, door: CFrame, wide: number, tall: number,
	character: Model, root: BasePart, humanoid: Humanoid, phase: string, full: number, openAt: number, openFor: number, lens: number, zoom: number, eye: boolean, undo: { () -> () }, beats: { Beat },
	look: Look, key: Model?, grip: CFrame, rel: { CFrame }, crouch: (() -> ())?, torch: HomeInside.Lantern?,
}
-- as cores da passagem: a cor cheia, o miolo do corredor, o brilho de fora e a poeirinha (quem invade não tem: no escuro ela parece estrela)
type Look = { color: Color3, core: Color3, rim: Color3, dust: Color3? }
-- a luz que sai de uma porta (a minha e a dos outros)
type Shine = { folder: Folder, sheet: BasePart, light: PointLight, strips: { BasePart }, def: any, raid: boolean, t0: number, time: number }

local scene: Scene? = nil
local visited = false -- já voou pelo salão dele nesta sessão
local named: { [string]: boolean } = {}
local shines: { Shine } = {}
local shineStep: RBXScriptConnection? = nil
local titles = 0
local started = false

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function smooth(t: number): number
	local k = math.clamp(t, 0, 1)
	return k * k * (3 - 2 * k)
end

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function plotOf(index: number): (Instance?, BasePart?)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	return plot, if anchors and anchors:IsA("BasePart") then anchors else nil
end

-- a porta da rua: a origem no chão, no meio do vão, +Z para a rua
local function streetDoor(anchors: BasePart): CFrame
	local door = anchors:FindFirstChild("Door")
	local at = if door and door:IsA("Attachment") then door.Position else Vector3.new(0, 0, -2)
	return anchors.CFrame * CFrame.new(at.X, 0, at.Z)
end

function HomeScene.Busy(): boolean
	return scene ~= nil
end

---------------------------------------------------------------------
-- A passagem: a silhueta da porta que cobre a tela e a que se abre do outro lado. As peças nascem uma vez e só mudam de lugar
---------------------------------------------------------------------

local Gate = { gui = nil :: ScreenGui?, flash = nil :: Frame?, plates = {} :: { any }, rings = {} :: { any }, bands = {} :: { any }, dust = {} :: { any } }

local function shape(name: string, parent: Instance, z: number): Frame
	return UI.create("Frame", { Name = name, BorderSizePixel = 0, ZIndex = z, Visible = false, Parent = parent })
end

-- uma porta: o alto redondo e o pé reto (a moldura de fora corta o que sobra embaixo)
local function doorShape(name: string, parent: Instance, z: number): any
	local clip = shape(name, parent, z)
	clip.BackgroundTransparency, clip.ClipsDescendants = 1, true
	local corner = UI.create("UICorner", { CornerRadius = UDim.new(0, 8) })
	local fill = UI.create("Frame", { Name = "Fill", BorderSizePixel = 0, Parent = clip }, { corner })
	return { clip = clip, fill = fill, corner = corner }
end

local function setDoor(one: any, x: number, y: number, wide: number, tall: number, color: Color3, alpha: number)
	local cw, ch = math.floor(wide), math.floor(tall)
	one.clip.Visible = alpha > 0.01 and cw > 1
	one.clip.Position, one.clip.Size = UDim2.fromOffset(math.floor(x - cw / 2), math.floor(y - ch / 2)), UDim2.fromOffset(cw, ch)
	one.fill.Size = UDim2.new(1, 0, 1, math.ceil(cw * ROUND) + 2)
	one.corner.CornerRadius = UDim.new(0, math.floor(cw * ROUND))
	one.fill.BackgroundColor3, one.fill.BackgroundTransparency = color, 1 - alpha
end

function Gate.make(): ScreenGui
	local gui = Gate.gui
	if gui and gui.Parent then
		return gui
	end
	gui = UI.create("ScreenGui", { Name = "HomeDoor", DisplayOrder = S.Order, IgnoreGuiInset = true, ResetOnSpawn = false, Enabled = false, Parent = player:WaitForChild("PlayerGui") })
	Gate.gui, Gate.plates, Gate.rings, Gate.bands, Gate.dust = gui, {}, {}, {}, {}
	local flash = shape("Flash", gui :: ScreenGui, 1)
	flash.Size = UDim2.fromScale(1, 1)
	Gate.flash = flash
	for k = 1, 3 do -- a porta que chega: dois brilhos de fora e ela
		table.insert(Gate.plates, doorShape("Plate" .. k, gui :: ScreenGui, 1 + k))
	end
	for k = 1, S.Ring.Count do -- e o corredor de portas dentro dela
		table.insert(Gate.rings, doorShape("Ring" .. k, gui :: ScreenGui, 5))
	end
	-- a porta que se abre: tudo em volta do buraco, em BANDS camadas (a de cima é a cor cheia, com o buraco maior)
	for k = 1, BANDS do
		local layer = UI.create("Frame", { Name = "Hole" .. k, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 30 + k, Visible = false, Parent = gui })
		local sides, tiles = {}, {}
		for i = 1, 4 do
			sides[i] = shape("Side" .. i, layer, 1)
			local tile = shape("Corner" .. i, layer, 1)
			tile.BackgroundTransparency, tile.ClipsDescendants = 1, true
			local stroke = UI.create("UIStroke", { ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Thickness = 1 })
			local ring = UI.create("Frame", { Name = "Ring", BackgroundTransparency = 1, Parent = tile }, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }), stroke })
			tiles[i] = { tile = tile, ring = ring, stroke = stroke }
		end
		table.insert(Gate.bands, { layer = layer, sides = sides, tiles = tiles })
	end
	for i = 1, S.Dust do
		local dot = shape("Dust" .. i, gui :: ScreenGui, 40)
		UI.create("UICorner", { CornerRadius = UDim.new(1, 0), Parent = dot })
		table.insert(Gate.dust, { dot = dot, x = (i * 0.7549) % 1, y = (i * 0.5698 + 0.13) % 1, s = 0.5 + (i * 0.27) % 1 })
	end
	return gui :: ScreenGui
end

local function hideDoors()
	for _, list in { Gate.plates, Gate.rings } do
		for _, one in list do
			one.clip.Visible = false
		end
	end
end

function Gate.hide()
	if Gate.gui then
		(Gate.gui :: ScreenGui).Enabled = false
		hideDoors()
		for _, one in Gate.dust do
			one.dot.Visible = false
		end
		for _, band in Gate.bands do
			band.layer.Visible = false
		end
		(Gate.flash :: Frame).Visible = false
	end
end

-- a poeirinha que sobe pela passagem
function Gate.motes(t: number, w: number, h: number, show: number, color: Color3?)
	local count = if not color then 0 elseif lowGfx() then S.LowDust else S.Dust
	for i, one in Gate.dust do
		local dot = one.dot
		dot.Visible = show > 0.02 and i <= count
		if dot.Visible then
			local size = math.max(3, h * 0.016 * one.s)
			dot.Size = UDim2.fromOffset(size, size)
			dot.Position = UDim2.fromOffset(one.x * w + math.sin(t * 2 + i) * h * 0.02, ((one.y - t * (0.14 + 0.1 * one.s)) % 1) * h)
			dot.BackgroundColor3, dot.BackgroundTransparency = color :: Color3, 1 - 0.9 * show
		end
	end
end

-- door = { x, y, largura, altura } da porta na tela; t = o tempo da cena (o corredor anda com ele)
function Gate.close(p: number, door: { number }, w: number, h: number, t: number, look: Look)
	Gate.make().Enabled = true
	local x, y, wide, tall, alpha = Rules.Plate(p, door, w, h)
	local halo = h * 0.03
	setDoor(Gate.plates[1], x, y, wide + halo * 4.8, tall + halo * 4, look.rim, alpha * 0.22)
	setDoor(Gate.plates[2], x, y, wide + halo * 2, tall + halo * 1.8, look.rim, alpha * 0.5)
	setDoor(Gate.plates[3], x, y, wide, tall, look.color, alpha)
	for i, one in Gate.rings do
		local size, come = Rules.Ring(t, i, #Gate.rings, S.Ring)
		one.clip.ZIndex = 5 + math.floor((1 - come) * 20) -- a do fundo por cima
		setDoor(one, x, y, math.min(wide, tall * DOOR) * size, tall * size, look.core:Lerp(look.color, come), alpha) -- sempre com jeito de porta
	end
	Gate.motes(t, w, h, math.clamp((p - 0.55) / 0.35, 0, 1), look.dust)
end

-- o buraco x, y (o meio), largura e altura, com o canto r; round = os quatro cantos (a lanterna), senão só os de cima
function Gate.ring(band: any, x: number, y: number, wide: number, tall: number, r: number, round: boolean, w: number, h: number, color: Color3, alpha: number)
	local x0, x1, y0, y1 = math.floor(x - wide / 2), math.floor(x + wide / 2), math.floor(y - tall / 2), math.floor(y + tall / 2)
	local corner = math.floor(math.min(r, (x1 - x0) / 2, (y1 - y0) / 2))
	local rects = { { 0, 0, w, y0 }, { 0, y1, w, h - y1 }, { 0, y0, x0, y1 - y0 }, { x1, y0, w - x1, y1 - y0 } }
	for i, side in band.sides do
		local at = rects[i]
		side.Visible = at[3] > 0 and at[4] > 0
		side.Position, side.Size = UDim2.fromOffset(at[1], at[2]), UDim2.fromOffset(at[3], at[4])
		side.BackgroundColor3, side.BackgroundTransparency = color, 1 - alpha
	end
	local places = { { x0, y0, 0, 0 }, { x1 - corner, y0, -corner, 0 }, { x0, y1 - corner, 0, -corner }, { x1 - corner, y1 - corner, -corner, -corner } }
	for i, one in band.tiles do
		local at = places[i]
		one.tile.Visible = corner > 1 and (round or i <= 2)
		one.tile.Position, one.tile.Size = UDim2.fromOffset(at[1], at[2]), UDim2.fromOffset(corner, corner)
		one.ring.Position, one.ring.Size = UDim2.fromOffset(at[3], at[4]), UDim2.fromOffset(corner * 2, corner * 2)
		one.stroke.Thickness, one.stroke.Color, one.stroke.Transparency = math.ceil(corner * 0.43) + 1, color, 1 - alpha
	end
	band.layer.Visible = true
end

function Gate.open(k: number, torch: boolean, w: number, h: number, t: number, look: Look)
	Gate.make().Enabled = true
	hideDoors();
	(Gate.flash :: Frame).Visible = false
	local x, y, wide, tall, r
	if torch then
		x, y, r = Rules.Torch(k, w, h)
		wide, tall = r * 2, r * 2
	else
		x, y, wide, tall = Rules.Hole(k, w, h)
	end
	for i, band in Gate.bands do
		local step = S.Steps[i]
		if torch then -- a beirada macia da lanterna
			local grow = (i - 1) * h * 0.02
			Gate.ring(band, x, y, wide + grow * 2, tall + grow * 2, r + grow, true, w, h, look.color, if i == BANDS then 1 else 0.42)
		else
			Gate.ring(band, x, y, wide * step[1], tall * step[1], wide * step[1] * ROUND, false, w, h, look.core:Lerp(look.color, step[2]), 1)
		end
	end
	Gate.motes(t, w, h, 1 - k, look.dust)
end

-- "menos movimento" e entrada sem aviso: um clarão só
function Gate.blink(alpha: number, color: Color3)
	Gate.make().Enabled = true
	local flash = Gate.flash :: Frame
	flash.Visible = alpha > 0.01
	flash.BackgroundColor3, flash.BackgroundTransparency = color, 1 - math.clamp(alpha, 0, 1)
end

---------------------------------------------------------------------
-- O nome do lugar (o mesmo desenho do nome das zonas)
---------------------------------------------------------------------

local function title(key: string, args: { [string]: any }?, joke: string, color: Color3, low: boolean)
	local gui = player:FindFirstChildOfClass("PlayerGui")
	if not gui then
		return
	end
	titles += 1
	local mine, N = titles, S.Name
	local old = gui:FindFirstChild("HomeName")
	if old then
		old:Destroy()
	end
	local screen = UI.create("ScreenGui", { Name = "HomeName", DisplayOrder = S.Order + 1, IgnoreGuiInset = true, ResetOnSpawn = false, Parent = gui })
	local group = UI.create("CanvasGroup", { Name = "Group", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, GroupTransparency = 1, Parent = screen })
	local rest = UDim2.fromScale(0.5, if low then N.FlyY else N.Y)
	local box = UI.create("Frame", { Name = "Box", AnchorPoint = Vector2.new(0.5, 0.5), Position = rest, Size = UDim2.fromOffset(N.W, 170), Rotation = N.Tilt, BackgroundTransparency = 1, Parent = group })
	local fit = UI.autoScale(box)
	fit.Name = "Fit"
	local wide = math.min(N.W, UI.viewport().X / fit.Scale - 28) -- o celular em pé é mais estreito que o letreiro
	box.Size = UDim2.fromOffset(wide, 170)
	UI.create("TextLabel", {
		Name = "Place", Size = UDim2.new(1, 0, 0, 112), BackgroundTransparency = 1, Font = UI.TitleFont, Text = UI.upper(Locale.T(key, args)), TextScaled = true, TextColor3 = color, ZIndex = 3, Parent = box,
	}, { UI.create("UIStroke", { Color = UI.Colors.Shadow, Thickness = 7 }), UI.create("UITextSizeConstraint", { MaxTextSize = N.Size, MinTextSize = 22 }) })
	local paper = UI.create("Frame", {
		Name = "Paper", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 104), Size = UDim2.fromOffset(math.min(620, wide), 54), Rotation = -N.Tilt * 0.6, BackgroundColor3 = Color3.fromRGB(246, 238, 206),
		BorderSizePixel = 0, ZIndex = 4, Parent = box,
	}, { UI.corner(5), UI.border(UI.Colors.Shadow, 4) })
	UI.create("TextLabel", {
		Name = "Joke", Position = UDim2.fromOffset(16, 4), Size = UDim2.new(1, -32, 1, -8), BackgroundTransparency = 1, Font = HAND, Text = Locale.T(joke), TextScaled = true, TextColor3 = Color3.fromRGB(44, 34, 52), ZIndex = 5, Parent = paper,
	}, { UI.create("UITextSizeConstraint", { MaxTextSize = N.Joke, MinTextSize = 22 }) })
	local still = UI.lessMotion()
	if not still then -- entra escorregando de lado, como o nome das zonas
		box.Position = rest + UDim2.fromScale(-0.12, 0)
	end
	TweenService:Create(group, TweenInfo.new(N.In), { GroupTransparency = 0 }):Play()
	TweenService:Create(box, TweenInfo.new(if still then 0 else N.In * 1.6, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = rest }):Play()
	task.delay(N.In + N.Hold, function()
		if mine ~= titles then
			return
		end
		TweenService:Create(group, TweenInfo.new(N.Out), { GroupTransparency = 1 }):Play()
		if not still then
			TweenService:Create(box, TweenInfo.new(N.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = rest + UDim2.fromScale(0.1, 0) }):Play()
		end
		task.delay(N.Out + 0.05, function()
			screen:Destroy()
		end)
	end)
end

---------------------------------------------------------------------
-- A luz que sai pela porta (a minha e a de quem está perto)
---------------------------------------------------------------------

local function sheet(name: string, size: Vector3, at: CFrame, color: Color3, material: Enum.Material, alpha: number, parent: Instance): Part
	return UI.create("Part", {
		Name = name, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Size = size, CFrame = at, Color = color, Material = material, Transparency = alpha, Parent = parent,
	})
end

local function dropShine(i: number)
	local one = table.remove(shines, i)
	if one then
		one.folder:Destroy()
	end
	if #shines == 0 and shineStep then
		(shineStep :: RBXScriptConnection):Disconnect()
		shineStep = nil
	end
end

local function shineFrame()
	local now = os.clock()
	for i = #shines, 1, -1 do
		local one = shines[i]
		local u = (now - one.t0) / one.time
		local fade = 1 - math.clamp((u - 1) * one.time / S.Shut, 0, 1)
		if fade <= 0 then
			dropShine(i)
			continue
		end
		local glow = Rules.Span(one.def.Glow or one.def.Door, u) * fade
		if one.raid then -- o vermelho do alarme no lugar da luz
			local wave = 0.5 + 0.5 * math.sin((now - one.t0) / S.Red.Every * math.pi)
			one.light.Brightness = S.Red.Brightness * (0.1 + 0.9 * wave * wave) * fade
		else
			one.light.Brightness = S.Light.Brightness * glow
			for k, strip in one.strips do
				strip.Transparency = 1 - (0.3 - 0.06 * k) * glow
			end
		end
		one.sheet.Transparency = if one.raid then 0 elseif u > 1 then 1 - (1 - S.Light.Alpha) * fade else S.Light.Alpha
	end
end

local function shine(door: CFrame, def: any, raid: boolean, seconds: number)
	local L = S.Light
	local folder = Instance.new("Folder")
	folder.Name = "HomeShine"
	local plane = L.Plane
	local back = sheet("Glow", Vector3.new(plane[4], plane[5], 0.1), door * CFrame.new(plane[1], plane[2], plane[3]), if raid then rgb(S.Raid.Color) else rgb(L.Glow), if raid then Enum.Material.SmoothPlastic else Enum.Material.Neon, L.Alpha, folder)
	local at = Instance.new("Attachment")
	at.Position = Vector3.zero
	at.Parent = back
	at.WorldPosition = if raid then door * Vector3.new(3.4, 7.6, 2.2) else door * Vector3.new(L.At[1], L.At[2], L.At[3])
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness, light.Shadows = if raid then rgb(S.Red.Color) else rgb(L.Color), if raid then S.Red.Range else L.Range, 0, false
	light.Parent = at
	local strips = {}
	if not raid then
		for k = 1, 3 do -- o tapete de luz no chão da varanda
			table.insert(strips, sheet("Strip", Vector3.new(2.8 + k * 0.7, 0.02, 1.8 + k * 0.9), door * CFrame.new(0.3, 0.42 + k * 0.012, 1.1 + k * 0.75), rgb(L.Glow), Enum.Material.Neon, 1, folder))
		end
		FX.Puff(door * CFrame.new(0, 3.2, -0.8) * CFrame.Angles(0, math.pi, 0), S.Motes)
	end
	folder.Parent = FX.Folder()
	table.insert(shines, { folder = folder, sheet = back, light = light, strips = strips, def = def, raid = raid, t0 = os.clock(), time = seconds })
	if not shineStep then
		shineStep = RunService.PreRender:Connect(shineFrame)
	end
end

---------------------------------------------------------------------
-- A cena de quem entra ou sai
---------------------------------------------------------------------

local function alive(s: Scene): boolean
	return s.root.Parent ~= nil and s.humanoid.Health > 0 and player.Character == s.character
end

-- a pessoa já está do outro lado: o atributo mudou e o corpo chegou
local function crossed(s: Scene): boolean
	local hall = HomeInside.Frame(s.index)
	if not hall or not s.root.Parent then
		return false
	end
	local up = hall:PointToObjectSpace(s.root.Position).Y > -Layout.Up / 2
	if s.into then
		return up and player:GetAttribute("HomeIn") == s.index
	end
	return not up and player:GetAttribute("HomeIn") == nil
end

local function doorOnScreen(s: Scene, camera: Camera, w: number, h: number): { number }
	local x0, x1, y0, y1 = math.huge, -math.huge, math.huge, -math.huge
	for _, corner in { Vector3.new(-s.wide / 2, 0.4, 0), Vector3.new(s.wide / 2, 0.4, 0), Vector3.new(-s.wide / 2, s.tall, 0), Vector3.new(s.wide / 2, s.tall, 0) } do
		local at = camera:WorldToViewportPoint(s.door * corner)
		if at.Z <= 0.1 then
			return { w / 2, h / 2, w * 0.5, h }
		end
		x0, x1, y0, y1 = math.min(x0, at.X), math.max(x1, at.X), math.min(y0, at.Y), math.max(y1, at.Y)
	end
	return { (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0 }
end

local function undo(s: Scene)
	for _, back in s.undo do
		pcall(back)
	end
	table.clear(s.undo)
end

local function quit(s: Scene)
	undo(s)
	if s.crouch then
		pcall(s.crouch)
		s.crouch = nil
	end
	if scene == s then
		scene = nil
		pcall(RunService.UnbindFromRenderStep, RunService, CAMERA)
		pcall(RunService.UnbindFromRenderStep, RunService, BODY)
		Gate.hide()
	end
end

-- a primeira visita da sessão: do cofre, pelos troféus, até atrás de quem chegou
local function fly(s: Scene, hall: CFrame, back: number): boolean
	local keys = table.clone(S.Fly) :: { any }
	local count = #keys
	local last = keys[count][1]
	local t0 = os.clock()
	local free, pushed = false, 0
	local function home(): (CFrame, { number }, { number })
		local at = hall:PointToObjectSpace(s.root.Position)
		local pos, look = Rules.Behind(at.X, at.Z, back, S.Behind.Tilt)
		return CFrame.lookAt(hall * Vector3.new(pos[1], pos[2], pos[3]), hall * Vector3.new(look[1], look[2], look[3])), pos, look
	end
	local seen = os.clock()
	return Cutscenes.Film(function(): (CFrame?, number?)
		local now = os.clock()
		local t = now - t0
		-- soltou o controle e empurrou de novo: quer jogar, não ver o voo
		local push = s.humanoid.MoveDirection.Magnitude > 0.3
		free = free or not push
		pushed = if free and push then pushed + (now - seen) else 0
		seen = now
		if t >= last or pushed > 0.25 or not alive(s) or HomeInside.Now() ~= s.index then
			return nil, nil
		end
		local _, pos, look = home()
		keys[count] = { last, pos, look, s.lens }
		local x, y, z, tx, ty, tz, lens = Rules.Fly(keys, t)
		return CFrame.lookAt(hall * Vector3.new(x, y, z), hall * Vector3.new(tx, ty, tz)), lens
	end, {
		blend = 0,
		keep = {},
		done = function()
			local camera = Workspace.CurrentCamera
			if camera and HomeInside.Now() == s.index and s.root.Parent then
				camera.CFrame = home()
				camera.FieldOfView = s.lens
			end
		end,
	} :: any)
end

-- a passagem abre: a câmera de sempre já do outro lado, o nome do lugar e o som
local function arrive(s: Scene)
	local over = crossed(s)
	s.phase, s.openAt = "open", os.clock()
	local O = S.Open
	s.openFor = if s.still then O.Still elseif not s.into then O.Leave elseif s.raid then O.Raid else O.Short
	undo(s)
	pcall(RunService.UnbindFromRenderStep, RunService, BODY)
	pcall(HomeInside.Tick)
	local camera = Workspace.CurrentCamera
	if not (over and camera) then
		return -- o pedido não valeu: a passagem abre onde a pessoa está, com a câmera dela
	end
	if not s.into then
		local _, anchors = plotOf(s.index)
		if anchors and not Cutscenes.Busy() then -- saindo: olha para a rua, com a pessoa de costas
			local look = anchors.CFrame:VectorToWorldSpace(Vector3.new(0, -math.sin(math.rad(S.Behind.Tilt)), math.cos(math.rad(S.Behind.Tilt))))
			local head = s.root.Position + Vector3.new(0, 1.5, 0)
			camera.CFrame = CFrame.lookAt(head - look * math.min(s.zoom, S.Behind.Max), head)
		end
		return
	end
	local hall = HomeInside.Frame(s.index) :: CFrame
	local back = math.clamp(s.zoom, 0.5, S.Behind.Max)
	local flying = false
	if not Cutscenes.Busy() then
		local at = hall:PointToObjectSpace(s.root.Position)
		local pos, look = Rules.Behind(at.X, at.Z, back, S.Behind.Tilt)
		camera.CFrame = CFrame.lookAt(hall * Vector3.new(pos[1], pos[2], pos[3]), hall * Vector3.new(look[1], look[2], look[3]))
		if not s.raid and not visited and not s.still then
			flying = fly(s, hall, back)
			s.openFor = if flying then O.First else s.openFor
		end
	end
	if not s.raid then
		visited = true
		FX.Sound("LevelUp", nil, if flying then 0.4 else 0.18, 0.85)
	end
	local owner = tonumber(s.plot:GetAttribute("Owner"))
	local who = owner and Players:GetPlayerByUserId(owner)
	-- (o vizinho que está fora do jogo não é um Player: o nome dele está no terreno)
	local name = if who then who.DisplayName elseif s.plot:GetAttribute("Away") == true then s.plot:GetAttribute("OwnerName") else nil
	local key, args = Rules.Place(s.level, name, s.raid)
	local once = key .. (if s.raid then tostring(owner) else "")
	if not named[once] and (not s.raid or name) then
		named[once] = true
		local color = rgb(if s.raid then S.RaidColor else S.NameColors[s.level] or S.NameColors[1])
		task.delay(s.openFor * 0.8, function()
			if HomeInside.Now() == s.index then
				title(key, args, if s.raid then "HOME_JOKE_RAID" else "HOME_JOKE_" .. s.level, color, flying)
			end
		end)
	end
end

-- o corpo anda de verdade até a porta e passa por ela (depois do controle do jogador, que neste meio segundo não manda)
local function bodyFrame()
	local s = scene
	if not s or s.phase ~= "walk" or not alive(s) or crossed(s) then
		return
	end
	local u = math.min((os.clock() - s.t0) / s.time, 1)
	local at = s.door:PointToObjectSpace(s.root.Position)
	local x, z = Rules.Walk(s.def, u, s.from.X, s.from.Y)
	local way = s.door:VectorToWorldSpace(Vector3.new(x - at.X, 0, z - at.Z))
	local far = way.Magnitude
	s.humanoid:Move(if far > 0.05 then way.Unit * math.min(far / 0.09 / math.max(s.humanoid.WalkSpeed, 1), 1) else Vector3.zero, false)
end

local function keyFrame(s: Scene, u: number)
	local key = s.key
	if key and s.def.Key then
		local turn = Rules.Span(s.def.Key, u)
		local at = s.grip * CFrame.Angles(0, 0, -math.rad(100) * smooth(turn * 1.3))
		local i = 0
		for _, part in key:GetChildren() do
			i += 1;
			(part :: BasePart).CFrame = at * s.rel[i]
		end
		if u > s.def.Key[2] + 0.12 then
			key:Destroy()
			s.key = nil
		end
	end
end

local function cameraFrame()
	local s = scene
	local camera = Workspace.CurrentCamera
	if not s or not camera then
		return
	end
	local now = os.clock()
	local w, h = camera.ViewportSize.X, camera.ViewportSize.Y
	if s.phase == "open" then
		local k = (now - s.openAt) / s.openFor
		if k >= 1 then
			quit(s)
		elseif s.still then
			Gate.blink(1 - k, s.look.color)
		else
			Gate.open(k, s.raid and s.into, w, h, now - s.t0, s.look)
		end
		return
	end
	local passed = now - s.t0
	local u = passed / s.time
	while s.beats[1] and passed >= s.beats[1].t do
		local beat = table.remove(s.beats, 1) :: Beat
		FX.Sound(beat.name, s.door * Vector3.new(0, 3, 0), beat.volume, beat.speed)
	end
	local over = crossed(s)
	local p = if over then 1 else Rules.Span(s.def.Plate, u)
	if s.still then
		Gate.blink(p, s.look.color)
	else
		keyFrame(s, u)
		if s.torch then
			s.torch.move()
		end
		if s.eye and not over and alive(s) then
			local x, y, z, tx, ty, tz, lens, roll = Rules.Eye(s.def, math.min(u, 1))
			local lead = smooth(u / s.def.Lead)
			local goal = CFrame.lookAt(s.door * Vector3.new(x, y, z), s.door * Vector3.new(tx, ty, tz)) * CFrame.Angles(0, 0, math.rad(roll))
			camera.CFrame = camera.CFrame:Lerp(goal, lead)
			camera.FieldOfView = s.lens + (lens - s.lens) * lead
		end
		if p > 0 then
			Gate.close(p, doorOnScreen(s, camera, w, h), w, h, passed, s.look)
		end
	end
	s.full = if p >= 1 then s.full + 1 else 0
	if (over and s.full >= 2) or passed > s.time + S.Wait or not alive(s) then
		arrive(s)
	end
end

local function guard(name: string, run: () -> ()): () -> ()
	return function()
		local ok, err = pcall(run)
		if not ok then
			warn("[HomeScene]", name, err)
			local s = scene
			if s then
				quit(s)
			end
		end
	end
end

-- a chave dourada na fechadura (a origem no miolo, o cabo para a rua)
local function goldKey(at: CFrame): (Model, { CFrame })
	local model = Instance.new("Model")
	model.Name = "HomeKey"
	local gold, rel = Color3.fromRGB(255, 200, 61), {}
	for _, row in { { "Block", 0.16, 0.16, 0.9, 0, 0, 0.35 }, { "Block", 0.12, 0.34, 0.14, 0, -0.2, 0.02 }, { "Cylinder", 0.16, 0.66, 0.66, 0, 0, 0.98 }, { "Cylinder", 0.2, 0.26, 0.26, 0, 0, 0.98 } } do
		local part = sheet("Key", Vector3.new(row[2], row[3], row[4]), at, if row[3] == 0.26 then Color3.fromRGB(120, 80, 20) else gold, Enum.Material.Metal, 0, model);
		(part :: Part).Shape = (Enum.PartType :: any)[row[1]]
		table.insert(rel, CFrame.new(row[5] :: number, row[6] :: number, row[7] :: number))
	end
	return model, rel
end

local function begin(e: Signal, into: boolean)
	local old = scene
	if old then
		quit(old)
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local plot, anchors = plotOf(e.plot)
	local hall = HomeInside.Frame(e.plot)
	local camera = Workspace.CurrentCamera
	if not (character and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 and plot and anchors and hall and camera) then
		return
	end
	local raid, still = e.raid == true, UI.lessMotion()
	local def: any = if not into then S.Leave elseif raid then S.Raid else S.Own
	local door = if into then streetDoor(anchors) else hall * CFrame.Angles(0, math.pi, 0)
	local at = door:PointToObjectSpace(root.Position)
	local clock = ZoneLight.CycleClock()
	local dark = clock < 5.8 or clock > 18.3 -- a rua de noite
	local seconds = math.max(tonumber(e.time) or Config.Home.WalkTime or 0.55, 0.1)
	local s: Scene = {
		into = into, raid = raid, still = still, def = def, plot = plot, index = e.plot, level = math.clamp(math.floor(tonumber(e.level) or 1), 1, Layout.Levels), time = seconds, t0 = os.clock(),
		from = Vector2.new(at.X, at.Z), door = door, wide = if into then Config.PlotLook.Door.Width else Layout.Door.W, tall = if into then Config.PlotLook.Door.Height + 0.4 else Layout.Door.H,
		character = character, root = root, humanoid = humanoid, phase = "walk", full = 0, openAt = 0, openFor = 1, lens = camera.FieldOfView,
		zoom = math.max((camera.CFrame.Position - root.Position - Vector3.new(0, 1.5, 0)).Magnitude, 0.5), eye = not still and not Cutscenes.Busy(), undo = {}, beats = {},
		look = {
			color = rgb(if into then def.Color elseif dark then def.Night else def.Day), core = rgb(if not into and dark then def.NightCore else def.Core), rim = rgb(def.Rim),
			dust = if def.Dust then rgb(def.Dust) else nil,
		},
		key = nil, grip = door * CFrame.new(1.5, 3.3, 0), rel = {}, crouch = nil, torch = nil,
	}
	if still then
		s.look.color = if into and raid then rgb(S.Raid.Color) else rgb(S.Flash)
	end
	scene = s
	if into then
		task.spawn(HomeInside.Prepare, e.plot, e.level)
	end
	-- a porta deixa passar só na tela de quem entra (é ela que move o próprio boneco) e volta a ser parede no fim
	local built = plot:FindFirstChild("Built")
	local solid = built and built:FindFirstChild("Door")
	if into and solid and solid:IsA("BasePart") and solid.CanCollide then
		solid.CanCollide = false
		table.insert(s.undo, function()
			solid.CanCollide = true
		end)
	end
	if not still then
		if raid and into then -- agachado também do outro lado, até a passagem acabar de abrir (o quit solta)
			s.crouch = BodyAnim.Play(character, "HomeSneak", { seconds = seconds + S.Wait + S.Open.Raid })
			local torch = HomeInside.Lantern(character, FX.Folder())
			if torch then
				s.torch = torch
				table.insert(s.undo, torch.drop)
			end
		else
			local stop = BodyAnim.Play(character, if raid then "HomeSneak" else "HomeKey", { seconds = seconds })
			if stop then
				table.insert(s.undo, stop)
			end
		end
		table.insert(s.undo, function()
			local eye = Workspace.CurrentCamera
			if eye and s.eye then
				eye.FieldOfView = s.lens
			end
		end)
		if into and not raid then
			local key, rel = goldKey(s.grip)
			s.key, s.rel = key, rel
			key.Parent = FX.Folder()
			table.insert(s.undo, function()
				if s.key then
					(s.key :: Model):Destroy()
					s.key = nil
				end
			end)
		end
		for _, beat in S.Beats[if not into then "Leave" elseif raid then "Raid" else "Own"] do
			table.insert(s.beats, { t = beat[1] * seconds, name = beat[2], volume = beat[3], speed = beat[4] })
		end
		RunService:BindToRenderStep(BODY, Enum.RenderPriority.Input.Value + 1, guard("corpo", bodyFrame))
	end
	RunService:BindToRenderStep(CAMERA, Enum.RenderPriority.Camera.Value + 1, guard("câmera", cameraFrame))
end

-- o que todo mundo vê da rua: a porta abre e fecha, com a luz saindo
local function street(e: Signal, into: boolean)
	local plot, anchors = plotOf(e.plot)
	local seconds = math.max(tonumber(e.time) or 0.55, 0.1)
	if not plot or not anchors then
		return
	end
	local raid = e.raid == true
	local def: any = if not into then S.Leave elseif raid then S.Raid else S.Own
	if DoorFX.Pass(plot, def, seconds) then
		shine(streetDoor(anchors), def, raid, seconds)
	end
end

function HomeScene.Signal(_character: Instance?, e: Signal)
	if type(e) ~= "table" or type(e.plot) ~= "number" or not Config.Home.On then
		return
	end
	local mine = e.by == player.UserId
	if e.step == "enter" or e.step == "leave" then
		street(e, e.step == "enter")
		if mine then
			begin(e, e.step == "enter")
		end
	elseif e.step == "out" and mine then
		local s = scene
		if s and s.phase == "walk" then -- o pedido não valeu mais: a passagem abre aqui mesmo
			arrive(s)
		end
	end
end

-- entrou ou saiu sem aviso: um clarão, para o salto não aparecer seco
local function jumped()
	if scene or HomeScene.Quiet then
		return
	end
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local k = (os.clock() - t0) / S.Open.Still
		if k >= 1 or scene then
			link:Disconnect()
			if not scene then
				Gate.hide()
			end
		else
			Gate.blink(1 - k, rgb(S.Flash))
		end
	end)
	Gate.blink(1, rgb(S.Flash))
end

-- na rua, depois da câmera do Roblox: se ela foi parar dentro de uma casa (quem sai pela porta, ou anda de costas para a parede), chega mais perto da
-- pessoa, sem virar. O zoom de quem joga não muda: longe da casa ela volta sozinha para a distância dele
local eyeFar: number?, eyeClock = nil, 0
local function eyeFrame()
	local camera, character = Workspace.CurrentCamera, player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local s, now = scene, os.clock()
	local dt = math.min(now - eyeClock, 0.1)
	eyeClock = now
	if not (camera and root and root:IsA("BasePart")) or camera.CameraType ~= Enum.CameraType.Custom or (s and s.phase == "walk") or HomeInside.Now() or Cutscenes.Busy() then
		eyeFar = nil
		return
	end
	local head, eye = root.Position + Vector3.new(0, 1.5, 0), camera.CFrame.Position
	local way = eye - head
	local full = way.Magnitude
	local free = full
	for index = 1, Config.Map.PlotCount do
		local plot, anchors = plotOf(index)
		local built = plot and plot:FindFirstChild("Built")
		if anchors and built and built:FindFirstChild("House") then
			local door = streetDoor(anchors)
			if (door.Position - head).Magnitude < S.Eye.Reach then
				local level, base = HomeInside.LevelOf(index), tonumber(plot:GetAttribute("BaseLevel")) or 1
				local a, b = door:PointToObjectSpace(head), door:PointToObjectSpace(eye)
				if LevelRules.IsTower(base) then -- o prédio e a portaria dele
					for _, m in LevelRules.Masses(base, anchors.CFrame:PointToObjectSpace(door.Position).Z) do
						free = math.min(free, Rules.Free({ W = m[2] - m[1], H = m[3], Back = m[4], Front = m[5] }, 0, { a.X, a.Y, a.Z }, { b.X, b.Y, b.Z }, S.Eye))
					end
				else
					free = math.min(free, Rules.Free(HouseLayout.Shell(level), Config.PlotLook.House[level].Rise, { a.X, a.Y, a.Z }, { b.X, b.Y, b.Z }, S.Eye))
				end
			end
		end
	end
	local far
	far, eyeFar = Rules.Follow(eyeFar, free, full, dt, S.Eye)
	if far < full - 0.01 then
		camera.CFrame = camera.CFrame.Rotation + head + way.Unit * far
	end
end

function HomeScene.Start()
	if started or not Config.Home.On then
		return
	end
	started = true
	Gate.make()
	player:GetAttributeChangedSignal("HomeIn"):Connect(jumped)
	RunService:BindToRenderStep(EYE, Enum.RenderPriority.Camera.Value + 2, guard("câmera da rua", eyeFrame))
	player.CharacterRemoving:Connect(function()
		local s = scene
		if s then
			quit(s)
		end
	end)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect") :: UnreliableRemoteEvent
	remote.OnClientEvent:Connect(function(name: any, character: any, extra: any)
		if name == "Home" then
			local ok, err = pcall(HomeScene.Signal, character, extra)
			if not ok then
				warn("[HomeScene]", err)
				local s = scene
				if s then
					quit(s)
				end
			end
		end
	end)
end

return HomeScene
