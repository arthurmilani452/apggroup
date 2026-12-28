--[[
	RoboFight (ModuleScript em StarterPlayer > StarterPlayerScripts): a briga com o DELEGADO ROBÔ na tela (Config.Robo.Look; as contas são do
	Shared/RoboRules e as poses do Shared/RoboPose). O servidor (Game/Robo) só manda os números, nos atributos do Workspace.DelegadoRobo; aqui eles viram:
	  • o robô inteiro, com as juntas: anda, pisa, fica preso, atira rosquinha, gira o facho, perde peça e solta fumaça conforme apanha
	  • o aviso de cada golpe no chão: a beirada acesa diz onde é e a sombra que cresce diz quando; o facho mostra de que lado vem
	  • as rosquinhas gigantes, que caem, rolam, deitam e dá para comer; o buraco do pé e a rachadura de onde ele caiu
	  • a vida dele, pequena, no alto da tela, que na hora boa vira NAS COSTAS!
	  • a pessoa levando: voa e cai sentada, escorrega ou levanta os braços. Quem segura o boneco é esta tela; quem decidiu foi o servidor
	  • no último minuto, o chão treme de leve de dez em dez segundos
	Menos movimento: nada treme e a pose muda sem balanço. Gráficos leves: sem fumaça, sem luz e sem facho no ar. Longe, um passo de vez em quando.
	  RoboFight.Start(onBottom)  - liga tudo; onBottom(px) = até onde a vida dele desce (os avisos do alto ficam embaixo)
	  RoboFight.Eta(): number?   - no último minuto, quanto falta para ele cair do céu (o relógio do canto, no Hud); nil = nada a mostrar
	  RoboFight.Now()            - a hora do servidor (a conferência troca)
	  RoboFight.Step(now, dt)    - um passo: o quadro chama; a conferência também
	  RoboFight.Live()           - o que está na rua: { Model, Body, Phase, Since, Base... } ou nil
	  RoboFight.After            - as cenas do RoboScene: Enter(live), Down(live) e Prize(data)
	  RoboFight.Say(what, at, share?)  - um som dele (Config.Robo.Look.Sounds)
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local RoboPose = require(Shared:WaitForChild("RoboPose"))
local RoboRules = require(Shared:WaitForChild("RoboRules"))
local ArmoredTruck = require(script.Parent:WaitForChild("ArmoredTruck"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Critters = require(script.Parent:WaitForChild("Critters"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local ModelCull = require(script.Parent:WaitForChild("ModelCull"))
local RoboModel = require(script.Parent:WaitForChild("RoboModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RoboFight = {}

local C = Config.Robo
local L = C.Look
local M = L.Marks
local S, D, B = C.Stomp, C.Donut, C.Siren
local player = Players.LocalPlayer
local UP = CFrame.Angles(0, 0, math.pi / 2) -- o cilindro nasce deitado
local AWAY = CFrame.new(0, -600, 0)
local CENTER = Vector3.new(C.At[1], L.Road, C.At[2])

type Mark = { Home: Folder, Until: number, Draw: (number) -> () }
export type Live = {
	Model: Model, Body: RoboModel.Body, Home: Folder,
	Start: number, Phase: string, Since: number, Life: number, Mad: number, X: number, Z: number, Yaw: number, ActText: any, Act: RoboRules.Act?, Lying: { any }, LyingText: any,
	Base: CFrame, Look: number, Hop: number, Tilt: Vector3, TiltV: Vector3, -- a mola das pancadas (graus): x = tomba de lado, z = para a frente
	Mark: Mark?, Hole: Mark?, Donuts: { RoboModel.Set }, Shots: { [number]: number }, Heard: { [string]: boolean }, Smoked: number, Puffs: number, Slept: number, Scared: number, Hidden: { BasePart }, Exit: { number }?, Landed: boolean,
}

RoboFight.After = {} :: { [string]: (any) -> () }
RoboFight.Shoved = nil :: (() -> ())? -- a pisada vai jogar o corpo: solta o que esta tela prendeu (RobberyFX.Shove, que o ClientMain põe aqui)

local live: Live? = nil
local onBottom: (number) -> () = function(_: number) end

function RoboFight.Now(): number
	return Workspace:GetServerTimeNow()
end

function RoboFight.Live(): Live?
	return live
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function eyeAt(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function near(at: Vector3): boolean
	return (at - eyeAt()).Magnitude < L.Near
end

function RoboFight.Say(what: string, at: Vector3?, share: number?)
	local s = L.Sounds[what]
	if not s then
		return
	end
	local own = Config.Sounds[s[1]]
	if type(own) == "string" and own ~= "" then
		FX.Sound(s[1], at, share or 1)
	else
		FX.Sound(s[2], at, s[3] * (share or 1), s[4])
	end
end
local say = RoboFight.Say

-- uma vez só em cada golpe (ou fase): os sons e os estalos de cada momento
local function once(t: Live, key: string): boolean
	if t.Heard[key] then
		return false
	end
	t.Heard[key] = true
	return true
end

local function shake(at: Vector3, power: number, time: number, reach: number)
	local far = (at - eyeAt()).Magnitude
	if far < reach then
		Juice.Shake(power * (1 - far / reach * 0.7), time)
	end
end

---------------------------------------------------------------------
-- Os avisos no chão
---------------------------------------------------------------------

local function newMark(name: string, seconds: number): Mark
	local home = Instance.new("Folder")
	home.Name, home.Parent = name, FX.Folder()
	return { Home = home, Until = seconds, Draw = function() end }
end

local function wipe(mark: Mark?)
	if mark then
		mark.Home:Destroy()
	end
end

-- a altura do que é pintado no chão: passou da guia, em cima da calçada
local function level(z: number, reach: number): number
	return if math.abs(z) + reach > L.Curb then L.High else L.Mark
end

local function disc(home: Instance, x: number, z: number, reach: number, color: { number }): (number, number) -> ()
	local y = level(z, reach)
	local function plate(lift: number, wide: number, tint: { number }): Part
		local part = FX.Block(home, Vector3.new(0.06, wide, wide), tint, Enum.PartType.Cylinder)
		part.CFrame = CFrame.new(x, y + lift, z) * UP
		return part
	end
	local rim, inner, shade = plate(0, reach * 2, color), plate(0.02, (reach - M.Rim) * 2, M.Plate), plate(0.04, 0.2, M.Shade)
	rim.Material = Enum.Material.Neon
	return function(k: number, clear: number) -- k = quanto a sombra já encheu; clear = quanto tudo já sumiu
		local wide = math.max(0.2, (reach - M.Rim) * 2 * math.clamp(k, 0, 1))
		shade.Size = Vector3.new(0.06, wide, wide)
		rim.Transparency, inner.Transparency, shade.Transparency = clear, 0.35 + clear * 0.65, 0.2 + clear * 0.8
	end
end

-- a entrada: a sombra de quem vem do céu nasce pequena no asfalto e fecha no tamanho dele
local function fallMark(t: Live): Mark
	local F = M.Fall
	local land = t.Start + RoboPose.Enter.Land
	local mark = newMark("RoboSombra", land + 0.3)
	local rings = {}
	for i, share in F.Rings do -- uma dentro da outra: a beirada fica macia
		local part = FX.Block(mark.Home, Vector3.new(0.05, 1, 1), M.Shade, Enum.PartType.Cylinder)
		part.CFrame = CFrame.new(C.At[1], L.Mark + 0.02 * i, C.At[2]) * UP
		rings[i] = { Part = part, Share = share }
	end
	function mark.Draw(now: number)
		local k = math.clamp((now - t.Start) / (land - t.Start), 0, 1)
		local wide = (F.From + (F.To - F.From) * k ^ 1.4) * 2
		local clear = 1 - F.Dark * (0.35 + 0.65 * k) * math.clamp((mark.Until - now) / 0.3, 0, 1)
		for _, ring in rings do
			ring.Part.Size = Vector3.new(0.05, wide * ring.Share, wide * ring.Share)
			ring.Part.Transparency = clear
		end
	end
	return mark
end

local function stompMark(act: RoboRules.Act): Mark
	local mark = newMark("RoboPisada", act.At + act.Warn + 0.25)
	local draw = disc(mark.Home, act.SX, act.SZ, S.Radius, M.Stomp)
	function mark.Draw(now: number)
		local k = (now - act.At) / act.Warn
		draw(0.12 + 0.88 * k * k, if k > 1 then math.clamp((k - 1) * act.Warn / 0.25, 0, 1) else 0)
	end
	return mark
end

local function donutMark(act: RoboRules.Act): Mark
	local last = act.At + act.Warn
	for _, spot in act.Spots do
		last = math.max(last, act.At + spot.At)
	end
	local mark = newMark("RoboRosquinhas", last + 0.3)
	local draws = {}
	for i, spot in act.Spots do
		draws[i] = disc(mark.Home, spot.X, spot.Z, D.Radius, M.Donut)
	end
	function mark.Draw(now: number)
		for i, spot in act.Spots do
			local k = (now - act.At) / spot.At
			draws[i](0.12 + 0.88 * k * k, if k > 1 then math.clamp((k - 1) * spot.At / 0.2, 0, 1) else 0)
		end
	end
	return mark
end

-- o facho: um triângulo de luz do tamanho exato do que ele pega, da altura que a pessoa tem de pular
local function wedge(home: Instance, high: number, color: { number }): (CFrame, number, number) -> ()
	local parts = {}
	for i = 1, 2 do
		local part = Instance.new("WedgePart")
		part.Name, part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = "Facho", true, false, false, false, false
		part.Material, part.Color, part.Parent = Enum.Material.Neon, rgb(color), home
		parts[i] = part
	end
	local long = C.Radius + 4
	local half = math.tan(math.rad(B.Half)) * long
	for _, part in parts do
		part.Size = Vector3.new(high, half, long)
	end
	return function(at: CFrame, clear: number, hue: number) -- at = o chão no meio dele, a frente para onde o facho vai
		local out, right = at.LookVector, at.RightVector
		local middle = at.Position + out * (long / 2) + Vector3.new(0, high / 2, 0)
		for i, part in parts do
			local side = if i == 1 then 1 else -1
			-- o fio reto da cunha fica no meio do facho; as duas metades abrem para os lados
			part.CFrame = CFrame.fromMatrix(middle + right * side * half / 2, Vector3.yAxis * side, right * side, -out * -1)
			part.Transparency = clear
			part.Color = Color3.fromRGB(255, 60, 60):Lerp(Color3.fromRGB(70, 130, 255), hue)
		end
	end
end

local function sirenMark(t: Live, act: RoboRules.Act): Mark
	local G = L.Beam
	local mark = newMark("RoboFacho", act.At + act.Warn + act.Sweep + 0.25)
	local main = wedge(mark.Home, B.High - 0.25, M.Siren[1])
	local ghosts = {}
	for i = 1, G.Ghosts do
		ghosts[i] = wedge(mark.Home, 0.08, M.Siren[2])
	end
	-- a luz no ar, da sirene até o chão
	local ray: Beam? = nil
	local from, to = FX.Block(mark.Home, Vector3.one * 0.2, { 255, 255, 255 }), FX.Block(mark.Home, Vector3.one * 0.2, { 255, 255, 255 })
	from.Transparency, to.Transparency = 1, 1
	if not SceneKit.Low() then
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = from, to
		ray = UI.create("Beam", {
			Attachment0 = a, Attachment1 = b, Width0 = G.Ray[1], Width1 = G.Ray[2], FaceCamera = true, LightEmission = 1, LightInfluence = 0, Segments = 1, Enabled = false,
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0.85) }), Parent = mark.Home,
		}) :: Beam
	end
	local here = Vector3.new(act.X, L.Road + 0.1, act.Z)
	function mark.Draw(now: number)
		local since = now - act.At
		local angle = RoboRules.Beam(act, now)
		local hue = if now * G.Beat % 1 < 0.5 then 0 else 1
		local function facing(yaw: number): CFrame
			return CFrame.new(here) * CFrame.Angles(0, yaw, 0)
		end
		if since < act.Warn then -- só mostra: pisca no lugar de onde sai, e os fantasmas dizem para que lado
			main(facing(act.Angle), if since * 5 % 1 < 0.6 then 0.55 else 0.85, hue)
			for i, draw in ghosts do
				draw(facing(act.Angle + act.Dir * math.rad(G.Step * i)), 0.62 + 0.1 * i, 1)
			end
			return
		end
		local tail = math.clamp((since - act.Warn - act.Sweep) / 0.25, 0, 1)
		local yaw = angle or act.Angle + act.Dir * math.rad(B.Arc)
		main(facing(yaw), G.Clear + (1 - G.Clear) * tail, hue)
		for _, draw in ghosts do
			draw(AWAY, 1, 1)
		end
		if ray then
			ray.Enabled = tail < 0.5
			ray.Color = ColorSequence.new(if hue == 0 then Color3.fromRGB(255, 80, 80) else Color3.fromRGB(90, 150, 255))
			from.CFrame = CFrame.new(RoboModel.Spot(t.Body, "Sirene", 0, 23, 0.8))
			to.CFrame = facing(yaw) * CFrame.new(0, 0.5, -(C.Radius - 2))
		end
	end
	return mark
end

---------------------------------------------------------------------
-- O buraco do pé e a rachadura
---------------------------------------------------------------------

local GREYS = { { 92, 94, 108 }, { 74, 76, 90 }, { 110, 112, 126 } }

local function crater(name: string, model: string, at: Vector3, reach: number, count: number, spin: number): Folder
	local home = Instance.new("Folder")
	home.Name = name
	local made = FX.Made(model)
	if made then
		made:PivotTo(CFrame.new(at) * CFrame.Angles(0, spin, 0))
		made.Parent = home
		home.Parent = FX.Folder()
		return home
	end
	local pit = FX.Block(home, Vector3.new(0.05, reach * 1.7, reach * 1.7), { 22, 20, 32 }, Enum.PartType.Cylinder)
	pit.CFrame = CFrame.new(at + Vector3.new(0, 0.03, 0)) * UP
	for i = 1, count do -- as lascas de asfalto em pé em volta, umas maiores que as outras
		local a = i / count * math.pi * 2 + spin
		local big = 0.75 + 0.45 * ((i * 7) % 5) / 4
		local slab = FX.Block(home, Vector3.new(reach * 0.62 * big, 0.55, reach * 0.5 * big), GREYS[i % 3 + 1])
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType, mesh.Parent = Enum.MeshType.Sphere, slab
		slab.CastShadow = true
		slab.CFrame = CFrame.new(at + Vector3.new(math.cos(a) * reach * 0.98, 0.16, math.sin(a) * reach * 0.98)) * CFrame.Angles(0, -a, 0) * CFrame.Angles(0, 0, math.rad(34 + 12 * (i % 3)))
	end
	home.Parent = FX.Folder()
	return home
end

local function crack(home: Instance, at: Vector3)
	local made = FX.Made(L.Crack)
	if made then
		made:PivotTo(CFrame.new(at))
		made.Parent = home
		return
	end
	-- asfalto trincado: os riscos saem do meio em zigue-zague e outros, atravessados, ligam um no outro; o miolo afundou em cacos
	local RAYS, spot, dark = 9, Vector3.new(at.X, L.Mark, at.Z), { 34, 32, 46 }
	local function line(from: Vector3, to: Vector3, wide: number)
		local part = FX.Block(home, Vector3.new(wide, 0.05, (to - from).Magnitude + wide * 0.6), dark)
		part.CFrame = CFrame.lookAt((from + to) / 2, to)
	end
	local knots: { { Vector3 } } = {}
	for i = 0, RAYS - 1 do
		local a = i / RAYS * math.pi * 2 + (i % 3) * 0.16
		local ray = {}
		for j = 1, 3 do
			local way = a + (if (i + j) % 2 == 0 then 0.1 else -0.1) * (4 - j)
			local long = ({ 2.7, 5.6, 9 })[j] + ((i * 5 + j * 3) % 4) * 0.35 * j
			ray[j] = spot + Vector3.new(math.cos(way), 0, math.sin(way)) * long
			if j > 1 then
				line(ray[j - 1], ray[j], 0.62 - j * 0.14)
			end
		end
		knots[i + 1] = ray
	end
	for i, ray in knots do
		local other = knots[i % RAYS + 1]
		line(ray[1], other[1], 0.4)
		if i % 3 ~= 0 then
			line(ray[2], other[2], 0.24)
		end
		local slab = FX.Block(home, Vector3.new(2.5, 0.5, 2), GREYS[i % 3 + 1]) -- os cacos do miolo, cada um tombado para dentro
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType, mesh.Parent = Enum.MeshType.Sphere, slab
		local middle = (spot + ray[1] + other[1]) / 3
		slab.CFrame = CFrame.lookAt(middle, Vector3.new(spot.X, middle.Y - 0.35, spot.Z)) * CFrame.Angles(0, 0, math.rad(if i % 2 == 0 then 8 else -8))
	end
end

---------------------------------------------------------------------
-- As rosquinhas
---------------------------------------------------------------------

local RADIUS, THICK = 2.4, 0.86 -- a rosquinha em pé e deitada

-- d = para onde rola; tilt = 1 em pé, 0 deitada
local function donutAt(x: number, y: number, z: number, dx: number, dz: number, tilt: number, roll: number): CFrame
	local lean = tilt * math.pi / 2
	local high = RADIUS * math.sin(lean) + THICK * math.cos(lean)
	return CFrame.new(x, y + high, z) * CFrame.fromAxisAngle(Vector3.new(dx, 0, dz), lean) * CFrame.Angles(0, -roll, 0)
end

local function floorOf(z: number): number
	return if math.abs(z) > 24 then 0.3 else L.Road
end

local function donuts(t: Live, now: number)
	local list: { CFrame } = {}
	local act = t.Act
	if act and act.Kind == "Donut" then
		for i, spot in act.Spots do
			local since = now - act.At - spot.At
			if since < -RoboPose.Fly then
				continue
			end
			if since < 0 then -- no ar: sai da mão dele, sobe e cai no círculo
				if not t.Shots[i] then
					t.Shots[i] = now
					local mouth = RoboModel.Mouth(t.Body)
					say("Shot", mouth)
					if near(mouth) then
						FX.Puff(CFrame.new(mouth) * CFrame.Angles(math.pi / 2, 0, 0), L.Smoke[1], 3)
					end
				end
				local k = 1 + since / RoboPose.Fly
				local from = RoboModel.Mouth(t.Body)
				local to = Vector3.new(spot.X, floorOf(spot.Z) + RADIUS, spot.Z)
				local at = from:Lerp(to, k) + Vector3.new(0, L.Throw.Up * 4 * k * (1 - k) * (1 - k * 0.3), 0)
				table.insert(list, CFrame.new(at) * CFrame.fromAxisAngle(Vector3.new(spot.DX, 0, spot.DZ), math.pi / 2) * CFrame.Angles(0, k * L.Throw.Spin, 0))
			else
				local x, z = RoboRules.Donut(spot, now - act.At)
				if once(t, "drop" .. i) then
					local at = Vector3.new(spot.X, floorOf(spot.Z), spot.Z)
					say("Drop", at)
					shake(at, 0.25, 0.25, 40)
					if near(at) then
						FX.Puff(CFrame.new(at + Vector3.new(0, 0.6, 0)) * CFrame.Angles(math.pi / 2, 0, 0), L.Crumbs, 1.6)
					end
				end
				local gone = math.sqrt((x :: number - spot.X) ^ 2 + (z :: number - spot.Z) ^ 2)
				local fall = math.clamp((since - D.Roll + 0.75) / 0.6, 0, 1) -- no fim perde a força e deita, bamba
				local tilt = 1 - fall * fall + (if fall > 0 and fall < 1 then math.sin(fall * 14) * 0.1 * (1 - fall) else 0)
				local bounce = if since < 0.5 then math.abs(math.sin(since * 9)) * 1.6 * (1 - since / 0.5) else 0
				table.insert(list, donutAt(x :: number, floorOf(z :: number) + bounce, z :: number, spot.DX, spot.DZ, tilt, gone / RADIUS))
			end
		end
	end
	for _, one in t.Lying do
		local till = if t.Phase == "fight" then one.Till else math.min(one.Till, t.Since + 0.5) -- acabou a briga, some do caminho da cena
		if now < till then
			local shrink = math.clamp((till - now) / 0.4, 0, 1) -- na hora de sumir, afunda
			table.insert(list, CFrame.new(0, (shrink - 1) * 1.8, 0) * donutAt(one.X, floorOf(one.Z), one.Z, 1, 0, 0, one.Id))
		end
	end
	for i = 1, math.max(#list, #t.Donuts) do
		local set = t.Donuts[i]
		if not set and list[i] then
			set = RoboModel.Donut(t.Home)
			t.Donuts[i] = set
		end
		if set then
			RoboModel.Move(set, list[i])
		end
	end
end

---------------------------------------------------------------------
-- A vida, no alto da tela
---------------------------------------------------------------------

type Bar = { Gui: ScreenGui, Frame: Frame, Fill: (number, Color3?, number?) -> (), Caption: TextLabel, Life: number, Good: boolean?, Bottom: number }
local bar: Bar? = nil

local function buildBar(): Bar
	local A = L.Bar
	local gui = UI.create("ScreenGui", { Name = "AvenidaRobo", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = A.Order, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Enabled = false, Parent = player:WaitForChild("PlayerGui") })
	local frame = UI.create("Frame", { Name = "Vida", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 0), Size = UDim2.fromOffset(A.W, A.Caption + A.H), BackgroundTransparency = 1, Parent = gui })
	UI.autoScale(frame)
	local caption = UI.label({ Name = "Caption", Size = UDim2.new(1, 0, 0, A.Caption), Text = UI.upper(Locale.T("ROBO_NAME")), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 3, Parent = frame })
	local _, fill = Toy.Bar(frame, { Name = "Life", Position = UDim2.fromOffset(0, A.Caption), Size = UDim2.new(1, 0, 0, A.H) }, UI.Colors.Green, UI.Colors.Gold)
	fill(1)
	return { Gui = gui :: ScreenGui, Frame = frame :: Frame, Fill = fill, Caption = caption, Life = 1, Good = nil, Bottom = 0 }
end

local function closeBar()
	local b = bar
	if b and b.Gui.Enabled then
		b.Gui.Enabled = false
		b.Bottom = 0
		onBottom(0)
	end
end

local function openNow(t: Live, now: number): boolean
	local act = t.Act
	local since = if act then now - act.At - act.Warn else -1
	return act ~= nil and act.Kind == "Stomp" and since >= S.Open and since < S.Stuck
end

local function paintBar(t: Live, now: number)
	local A = L.Bar
	local _, root = SceneKit.Body()
	local seen = t.Phase == "fight" and root ~= nil and (root.Position - CENTER).Magnitude < A.Reach and not Cutscenes.Busy()
	if not seen then
		closeBar()
		return
	end
	local b = bar or buildBar()
	bar = b
	local screen = Hud.Screen()
	local top = HudLayout.RaceWatch(screen)
	if not b.Gui.Enabled then
		b.Gui.Enabled = true
		b.Life = -1
	end
	local bottom = top + (A.Caption + A.H + A.Gap) * UI.currentScale()
	if bottom ~= b.Bottom then
		b.Bottom = bottom
		b.Frame.Position = UDim2.new(0.5, 0, 0, top)
		onBottom(bottom)
	end
	if b.Life ~= t.Life then
		b.Fill(t.Life, if t.Mad == 0 then UI.Colors.Green elseif t.Mad == 1 then UI.Colors.Orange else UI.Colors.Red, if b.Life < 0 then nil else 0.15)
		b.Life = t.Life
	end
	local good = openNow(t, now)
	if good ~= b.Good then
		b.Good = good
		b.Caption.Text = UI.upper(Locale.T(if good then "ROBO_OPEN" else "ROBO_NAME"))
		b.Caption.TextColor3 = if good then UI.Colors.Gold else UI.Colors.White
		if good then
			UI.pulse(b.Caption, 0.35)
		end
	end
end

---------------------------------------------------------------------
-- As pancadas e os estragos
---------------------------------------------------------------------

local lastTap = 0

local function struck(at: any, extra: any)
	local t = live
	local pos = if typeof(at) == "Vector3" then at elseif typeof(at) == "Instance" and at:IsA("BasePart") then at.Position else nil
	if not (t and pos) or t.Phase ~= "fight" then
		return
	end
	local K = L.Kick
	local clock = os.clock()
	local good = extra.Good == true
	if not UI.lessMotion() then
		local here = t.Base:PointToObjectSpace(pos)
		local way = Vector3.new(-here.X, 0, -here.Z)
		way = if way.Magnitude > 0.1 then way.Unit else Vector3.zAxis
		t.TiltV += Vector3.new(way.X, 0, way.Z) * K.Tap * 12
		if t.TiltV.Magnitude > K.Max * 12 then
			t.TiltV = t.TiltV.Unit * K.Max * 12
		end
	end
	if good then
		if clock - t.Hop > 0.3 then
			t.Hop = clock
			local cell = RoboModel.Spot(t.Body, "Bateria", 0, 12.2, 4.8)
			say("Good", cell, 0.8)
			if near(cell) and not UI.lessMotion() then
				FX.Puff(CFrame.lookAt(cell, cell - t.Base.LookVector), L.Spark)
			end
		end
	elseif clock - lastTap > 0.16 then
		lastTap = clock
		say("Tap", pos)
	end
	if extra.By == player.UserId then
		Juice.Shake(if good then 0.4 else 0.2, 0.2)
		if good and typeof(extra.on) == "Instance" then -- a pancada que vale por três
			local spot = FX.Block(FX.Folder(), Vector3.one * 0.2, { 255, 255, 255 })
			spot.Transparency = 1
			spot.CFrame = CFrame.new(pos)
			game:GetService("Debris"):AddItem(spot, 1.5)
			Juice.MoneyPop(spot, "×" .. S.Times, UI.Colors.Gold, 1.5)
		end
	end
end

local function toss(t: Live, joint: string, up: number)
	local piece = RoboModel.Loose(t.Body, joint)
	if piece then
		local from = piece:GetPivot()
		local out = from.Position - t.Base.Position
		local way = Vector3.new(out.X, 0, out.Z)
		way = if way.Magnitude > 0.5 then way.Unit else t.Base.RightVector
		FX.Toss(piece, from, way * 18 + Vector3.new(0, up, 0), if UI.lessMotion() then Vector3.zero else Vector3.new(4, 7, 3), 3.2, L.Road + 0.5)
	end
end

local function madder(t: Live, mad: number, first: boolean)
	t.Mad = mad
	if first then
		t.Body.Gone.PortaSolta = if mad >= 1 then true else nil :: any
		return
	end
	local head = RoboModel.Spot(t.Body, "Cabeca", 0, 20, 0)
	say("Mad", head)
	shake(head, 0.35, 0.4, 90)
	if near(head) then
		FX.Puff(CFrame.new(head) * CFrame.Angles(math.pi / 2, 0, 0), L.Dust, 0.6)
	end
	if mad == 1 then
		toss(t, "PortaSolta", 26)
	end
end

---------------------------------------------------------------------
-- A pessoa levando
---------------------------------------------------------------------

local CLIPS = { Stomp = "Slip", Donut = "Slip", Siren = "HandsUp" }
local stuckUntil = 0

local function act(character: Model, what: string, seconds: number)
	local clip = CLIPS[what]
	if clip then
		BodyAnim.Play(character, clip, { seconds = seconds })
	end
end

-- enquanto está no chão, o boneco não anda (depois do controle, no mesmo quadro: ele volta a andar sozinho quando acaba)
local HOLD = "RoboHold"
local function hold(seconds: number)
	local was = stuckUntil > os.clock()
	stuckUntil = math.max(stuckUntil, os.clock() + seconds)
	if was then
		return
	end
	RunService:BindToRenderStep(HOLD, Enum.RenderPriority.Input.Value + 5, function()
		local _, _, humanoid = SceneKit.Body()
		if os.clock() >= stuckUntil or not humanoid then
			stuckUntil = 0
			RunService:UnbindFromRenderStep(HOLD)
			return
		end
		humanoid:Move(Vector3.zero)
		humanoid.Jump = false
	end)
end

local heard: { [string]: (any) -> () } = {}

function heard.Caught(data: any)
	local character, root, humanoid = SceneKit.Body()
	if not (character and root and humanoid) then
		return
	end
	local seconds = tonumber(data.Seconds) or 1
	if typeof(data.Velocity) == "Vector3" then
		if RoboFight.Shoved then
			RoboFight.Shoved()
		end
		humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
		root.AssemblyLinearVelocity = if UI.lessMotion() then data.Velocity * 0.6 else data.Velocity
	end
	hold(seconds)
	act(character, tostring(data.What), seconds)
	Juice.Shake(0.5, 0.35)
	say(if data.What == "Siren" then "Sweep" elseif data.What == "Donut" then "Drop" else "Springs", root.Position)
end

function heard.Ate(_: any)
	local _, root = SceneKit.Body()
	if root then
		say("Eat", root.Position)
	end
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

-- a lombada do meio da arena: ele caiu em cima dela
local function flatten(t: Live)
	local map = Workspace:FindFirstChild("Map")
	local decor = map and map:FindFirstChild("AvenueDecor")
	local G = L.Bump
	for _, d in if decor then decor:GetDescendants() else {} do
		if d.Name == G.Name then
			for _, part in if d:IsA("BasePart") then { d :: Instance } else d:GetDescendants() do
				if part:IsA("BasePart") and math.abs(part.Position.X - G.X) < G.Reach and part.LocalTransparencyModifier == 0 then
					part.LocalTransparencyModifier = 1
					table.insert(t.Hidden, part)
				end
			end
		end
	end
end

local function lyingOf(text: any): { any }
	local list = {}
	if type(text) == "string" then
		for _, one in string.split(text, ";") do
			local v = string.split(one, ",")
			local id, x, z, till = tonumber(v[1]), tonumber(v[2]), tonumber(v[3]), tonumber(v[4])
			if id and x and z and till then
				table.insert(list, { Id = id, X = x, Z = z, Till = till })
			end
		end
	end
	return list
end

local function read(t: Live, first: boolean)
	local model = t.Model
	t.X, t.Z, t.Yaw = tonumber(model:GetAttribute("X")) or t.X, tonumber(model:GetAttribute("Z")) or t.Z, tonumber(model:GetAttribute("Yaw")) or t.Yaw
	local lying = model:GetAttribute("Lying")
	if lying ~= t.LyingText then
		if #t.Lying > 0 and not first then -- alguém comeu uma
			local still = {}
			for _, one in lyingOf(lying) do
				still[one.Id] = true
			end
			for _, one in t.Lying do
				if not still[one.Id] and RoboFight.Now() < one.Till - 0.3 then
					local at = Vector3.new(one.X, floorOf(one.Z) + 0.8, one.Z)
					say("Eat", at, 0.7)
					if near(at) then
						FX.Puff(CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0), L.Crumbs, 2)
					end
				end
			end
		end
		t.LyingText, t.Lying = lying, lyingOf(lying)
	end
	local text = model:GetAttribute("Act")
	if text ~= t.ActText then
		t.ActText, t.Act = text, RoboRules.Unpack(text)
		wipe(t.Mark)
		t.Mark = nil
		table.clear(t.Heard)
		table.clear(t.Shots)
		local now = t.Act
		if now then
			t.Mark = if now.Kind == "Stomp" then stompMark(now) elseif now.Kind == "Donut" then donutMark(now) else sirenMark(t, now)
			if not first then
				say(if now.Kind == "Siren" then "Sweep" else "Warn", t.Base.Position + Vector3.new(0, 8, 0))
			end
		end
	end
	local life = tonumber(model:GetAttribute("Life")) or 1
	t.Life = life
	local mad = RoboRules.Mad(life)
	if mad ~= t.Mad or first then
		madder(t, mad, first)
	end
	local phase = tostring(model:GetAttribute("Phase"))
	if phase ~= t.Phase then
		t.Phase, t.Since = phase, tonumber(model:GetAttribute("Since")) or RoboFight.Now()
		table.clear(t.Heard)
		if phase == "enter" then
			wipe(t.Mark)
			t.Mark = fallMark(t)
			if RoboFight.After.Enter then
				task.spawn(RoboFight.After.Enter, t)
			end
		elseif phase == "down" then
			local top = tonumber(model:GetAttribute("Top"))
			if top and not first then
				ArmoredTruck.Crown(top, C.Prize.Crown)
			end
			if RoboFight.After.Down and not first then
				task.spawn(RoboFight.After.Down, t)
			end
		end
	end
end

-- os sons e os estalos do golpe, cada um na hora dele
local function moments(t: Live, now: number)
	local a = t.Act
	if t.Phase == "enter" then
		local since = now - t.Since
		local E = RoboPose.Enter
		if since >= 0.5 and once(t, "fall") then
			say("Fall", t.Base.Position + Vector3.new(0, 30, 0))
		end
		if since >= E.Land and once(t, "land") then
			t.Landed = true
			crack(t.Home, t.Base.Position)
			say("Land", t.Base.Position)
			say("Crash", t.Base.Position)
			shake(t.Base.Position, 1, 0.8, 240)
			if near(t.Base.Position) then
				FX.Puff(t.Base * CFrame.new(0, 1, 0) * CFrame.Angles(math.pi / 2, 0, 0), L.Dust, 1.6)
			end
			RoboFight.Quake = now
		end
		if since >= E.Lit and once(t, "lit") then
			say("Sweep", t.Base.Position)
		end
		if since >= E.Bonk and once(t, "bonk") then
			say("Salute", t.Base.Position + Vector3.new(0, 18, 0))
		end
	elseif t.Phase == "down" then
		local since = now - t.Since
		local Q = RoboPose.Down
		if once(t, "springs") then
			say("Springs", t.Base.Position)
			for _, joint in { "Portinha", "PortaSolta" } do
				toss(t, joint, 34)
			end
			local chest = RoboModel.Spot(t.Body, "Tronco", 0, 13, 0)
			if near(chest) then
				FX.Puff(CFrame.new(chest) * CFrame.Angles(math.pi / 2, 0, 0), L.Smoke[3], 6)
				FX.Puff(CFrame.new(chest) * CFrame.Angles(math.pi / 2, 0, 0), L.Spark, 2)
			end
		end
		if since >= Q.Land and once(t, "bang") then
			local at = (t.Base * CFrame.new(0, 0.5, 11)).Position
			say("Down", at)
			say("Crash", at)
			shake(at, 0.9, 0.7, 200)
			if near(at) then
				for i = -1, 1, 2 do
					FX.Puff(CFrame.new(at) * CFrame.Angles(0, 0, 0) * CFrame.new(0, 0, i * 5) * CFrame.Angles(math.pi / 2, 0, 0), L.Dust, 1)
				end
				SceneKit.Notes(at + Vector3.new(0, 3, 0), L.Road, 34, Config.BaseUp.Note)
			end
		end
		if since >= Q.Pop and once(t, "pop") then
			say("Springs", RoboModel.Spot(t.Body, "Cabeca", 0, 17, 0), 0.7)
		end
	elseif t.Phase == "leave" then
		local since = now - t.Since
		if once(t, "laugh") then
			say("Laugh", t.Base.Position + Vector3.new(0, 16, 0))
		end
		if since >= RoboPose.Leave.Jump and once(t, "jump") then
			say("Springs", t.Base.Position)
			shake(t.Base.Position, 0.4, 0.4, 120)
			if near(t.Base.Position) then
				FX.Puff(t.Base * CFrame.new(0, 1, 0) * CFrame.Angles(math.pi / 2, 0, 0), L.Dust)
			end
		end
	elseif a and a.Kind == "Stomp" then
		local since = now - a.At - a.Warn
		if since >= 0 and since < 1 and once(t, "stomp") then
			local at = Vector3.new(a.SX, L.Road, a.SZ)
			say("Stomp", at)
			shake(at, 0.8, 0.5, 110)
			if near(at) then
				FX.Puff(CFrame.new(at + Vector3.new(0, 0.8, 0)) * CFrame.Angles(math.pi / 2, 0, 0), L.Dust)
			end
			SceneKit.Ring(at + Vector3.new(0, 0.6, 0), S.Radius, Config.BaseUp.Ring)
			wipe(t.Hole)
			local mark: Mark = { Home = crater("RoboBuraco", L.Hole, Vector3.new(a.SX, L.Road + 0.05, a.SZ), 3.4, 11, a.Yaw), Until = a.Over + 1.6, Draw = function() end }
			t.Hole = mark
		end
		if since >= S.Open and since < S.Stuck then
			if once(t, "open") then
				say("Open", RoboModel.Spot(t.Body, "Tronco", 0, 12, 4))
			end
			for i = 1, 3 do
				if since >= 0.55 + (i - 1) * (S.Stuck - 0.55) / 3 and once(t, "pull" .. i) then
					say("Pull", t.Base.Position)
				end
			end
		end
		if since >= S.Stuck and once(t, "free") then
			say("Springs", t.Base.Position, 0.8)
		end
	end
end

RoboFight.Quake = -math.huge -- a hora em que o chão balançou (os postes, no RoboScene)

local function spring(t: Live, dt: number)
	local K = L.Kick
	if t.Tilt.Magnitude < 1e-3 and t.TiltV.Magnitude < 1e-2 then
		t.Tilt, t.TiltV = Vector3.zero, Vector3.zero
		return
	end
	local steps = math.ceil(dt * 90)
	for _ = 1, steps do
		local h = dt / steps
		t.TiltV += (t.Tilt * -K.Stiff - t.TiltV * K.Damp) * h
		t.Tilt += t.TiltV * h
	end
end

local function lookAt(t: Live): number -- para que lado a cabeça olha: a pessoa desta tela, se está por perto (graus)
	local _, root = SceneKit.Body()
	if not root or (root.Position - CENTER).Magnitude > C.Radius + 14 then
		return 0
	end
	local here = t.Base:PointToObjectSpace(root.Position)
	return math.deg(math.atan2(-here.X, -here.Z))
end

local function pose(t: Live, now: number, dt: number)
	local a = t.Act
	local x, z, yaw, lift = t.X, t.Z, t.Yaw, 0
	if a and t.Phase == "fight" then
		x, z, yaw = RoboRules.At(a, now)
	elseif t.Phase == "down" then
		x, z, yaw, lift = RoboPose.Stagger(now - t.Since, x, z, yaw)
	end
	local base = CFrame.new(x, L.Road + lift, z) * CFrame.Angles(0, yaw, 0)
	t.Base = base
	local still = UI.lessMotion()
	if not still then
		spring(t, math.min(dt, 0.1))
	end
	local want = if a then 0 else lookAt(t)
	t.Look += (want - t.Look) * (1 - math.exp(-6 * dt))
	if t.Phase == "down" and not t.Exit then
		local out = (CFrame.new(CENTER) * CFrame.Angles(0, math.pi / 2, 0)):PointToObjectSpace(Vector3.new(L.Manhole[1], L.Road, L.Manhole[2]))
		t.Exit = { out.X, out.Z }
	end
	local joints, extra = RoboPose.At({
		Phase = t.Phase, T = math.max(0, now - t.Since), Act = if t.Phase == "fight" then a else nil, Now = now, Mad = t.Mad, Look = t.Look, Hop = os.clock() - t.Hop, Clock = if still then 0 else now % 1000, Exit = t.Exit,
		Salute = if t.Body.Made then L.Salute else nil,
	})
	local tilt = CFrame.Angles(math.rad(t.Tilt.Z), 0, math.rad(-t.Tilt.X))
	RoboModel.Place(t.Body, base * tilt, joints, extra, if still then 0 else now)
end

local function smoke(t: Live, now: number)
	local K = L.Smoke[t.Mad + 1]
	if now - t.Smoked < K.Gap or t.Phase ~= "fight" or SceneKit.Low() then
		return
	end
	t.Smoked = now
	t.Puffs += 1
	local pipe = RoboModel.Pipe(t.Body, t.Puffs)
	if near(pipe) then
		FX.Puff(CFrame.new(pipe) * CFrame.Angles(math.pi / 2, 0, 0), K)
	end
end

local function begin(model: Model): Live
	local home = Instance.new("Folder")
	home.Name = "RoboTela"
	home:SetAttribute("Low", SceneKit.Low())
	home.Parent = FX.Folder()
	local t: Live = {
		Model = model, Body = RoboModel.Build(home), Home = home,
		Start = tonumber(model:GetAttribute("Start")) or RoboFight.Now(), Phase = "", Since = 0, Life = 1, Mad = 0, X = C.At[1], Z = C.At[2], Yaw = math.pi / 2, ActText = nil, Act = nil, Lying = {}, LyingText = nil,
		Base = CFrame.new(CENTER), Look = 0, Hop = -math.huge, Tilt = Vector3.zero, TiltV = Vector3.zero,
		Mark = nil, Hole = nil, Donuts = {}, Shots = {}, Heard = {}, Smoked = 0, Puffs = 0, Slept = 0, Scared = 0, Hidden = {}, Exit = nil, Landed = false,
	}
	live = t
	ModelCull.Crowd("Robo", true) -- ele é grande: enquanto está aí, o miúdo de longe some mais perto
	read(t, true)
	flatten(t) -- (antes da sombra: ela aparece no asfalto liso)
	if t.Phase ~= "enter" then -- chegou no meio: a rachadura já está lá
		t.Landed = true
		crack(t.Home, Vector3.new(C.At[1], L.Road, C.At[2]))
	end
	return t
end

local function finish()
	local t = live
	if not t then
		return
	end
	live = nil
	ModelCull.Crowd("Robo", false)
	closeBar()
	wipe(t.Mark)
	wipe(t.Hole)
	for _, part in t.Hidden do
		part.LocalTransparencyModifier = 0
	end
	t.Home:Destroy()
end

---------------------------------------------------------------------
-- O último minuto
---------------------------------------------------------------------

local nextAt, checked = -1, 0
local trembled = -1

local function comes(now: number): number?
	if now - checked > 1 or now < checked or nextAt < now then
		checked = now
		nextAt = RoboRules.Next(now)
	end
	return if nextAt < math.huge then nextAt else nil
end

function RoboFight.Eta(): number?
	local now = RoboFight.Now()
	local at = comes(now)
	local left = if at then at - now else nil
	return if left and left <= C.Counter and left > 0 then left else nil
end

local function tremor()
	local left = RoboFight.Eta()
	if not left then
		trembled = -1
		return
	end
	local beat = math.floor(left / C.Tremor)
	if beat == trembled then
		return
	end
	local first = trembled < 0
	trembled = beat
	local T = L.Tremor
	Critters.Scare(C.At[1], C.At[2], T.Pigeons, C.Tremor + 1)
	local far = (CENTER - eyeAt()).Magnitude
	if first or far > T.Reach or UI.lessMotion() then
		return
	end
	local grow = 1 + (1 - left / C.Counter) -- cada passo dele, lá longe, um pouco mais forte
	Juice.Shake(T.Power * grow, T.Time)
	say("Rumble", nil, 0.5 * grow)
end

function RoboFight.Step(now: number, dt: number)
	local model = Workspace:FindFirstChild("DelegadoRobo")
	local t = live
	if t and (model ~= t.Model) then
		finish()
		t = nil
	end
	if not t then
		tremor()
		if not (model and model:IsA("Model") and model:GetAttribute("Phase")) then
			return
		end
		t = begin(model)
	end
	local at = t :: Live
	read(at, false)
	moments(at, now)
	at.Slept += dt
	if (CENTER - eyeAt()).Magnitude > L.Far and at.Slept < L.FarStep then
		return
	end
	local slept = at.Slept
	at.Slept = 0
	if now - at.Scared > 4 then
		at.Scared = now
		Critters.Scare(C.At[1], C.At[2], L.Tremor.Pigeons, 5)
	end
	pose(at, now, slept)
	donuts(at, now)
	local mark, hole = at.Mark, at.Hole
	if mark then
		if now > mark.Until then
			wipe(mark)
			at.Mark = nil
		else
			mark.Draw(now)
		end
	end
	if hole and now > hole.Until then
		wipe(hole)
		at.Hole = nil
	end
	smoke(at, now)
	paintBar(at, now)
end

---------------------------------------------------------------------
-- Liga
---------------------------------------------------------------------

local started = false
function RoboFight.Start(bottomChanged: ((number) -> ())?)
	if started then
		return
	end
	started = true
	onBottom = bottomChanged or onBottom
	-- os modelos dele só chegam a esta tela um minuto antes (o Game/Robo empresta): as malhas já vão baixando, para ele não cair do céu invisível
	task.spawn(function()
		local list = ReplicatedStorage:WaitForChild("Models3D", 60)
		local function fetch(child: Instance)
			if table.find(Config.Robo.Lend, child.Name) then
				pcall(ContentProvider.PreloadAsync, ContentProvider, { child })
			end
		end
		if list then
			list.ChildAdded:Connect(fetch)
			for _, child in list:GetChildren() do
				task.spawn(fetch, child)
			end
		end
	end)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind ~= "Robo" or type(data) ~= "table" then
			return
		end
		local fn, after = heard[data.Kind], RoboFight.After[data.Kind]
		if fn then
			fn(data)
		end
		if after then
			task.spawn(after, data)
		end
	end)
	remotes:WaitForChild("Effect").OnClientEvent:Connect(function(name: any, at: any, extra: any)
		if type(name) ~= "string" or type(extra) ~= "table" then
			return
		end
		if name == "RoboCaught" then
			local character = extra.on
			if extra.id ~= player.UserId and typeof(character) == "Instance" and character:IsA("Model") then -- a própria pessoa já soube pelo Event
				act(character, tostring(extra.what), tonumber(extra.seconds) or 1)
			end
		elseif extra.Robo == true then
			struck(at, extra)
		end
	end)
	local warned = false
	RunService.PreRender:Connect(function(dt: number)
		local ok, err = pcall(RoboFight.Step, RoboFight.Now(), dt)
		if not ok and not warned then
			warned = true
			warn("[RoboFight]", err)
		end
	end)
end

return RoboFight
