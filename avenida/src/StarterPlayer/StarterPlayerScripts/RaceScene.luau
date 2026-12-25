--[[
	RaceScene (ModuleScript em StarterPlayer > StarterPlayerScripts): as cenas da CORRIDA DO CAMBURÃO, com o motor de sempre (Cutscenes.Film: a câmera,
	as faixas pretas e o PULAR). Só enfeite, só nesta tela: quem decide é o Game/Race, e sem este módulo a corrida funciona igual.
	  • A LARGADA (Config.FX.Race.Start), só na tela de quem vai correr: a perua velha freia atravessada, a turma pula da porta para a fila e aquece, e a
	    câmera passa baixinho na frente de cada um, com o nome e a velocidade, até voltar para trás da pessoa antes do "3"
	  • A CHEGADA (Config.FX.Race.Finish), só na tela de quem cruza: em câmera lenta, a fita estica no peito e arrebenta, o pombo bate a foto, voa confete
	    e a câmera abre até caber o pórtico com o tempo
	Quem aparece nas cenas é uma cópia do boneco (SceneKit.Statue). O de verdade fica parado e escondido enquanto isso, e volta com os controles, a câmera
	e a tela por qualquer motivo que a cena acabe: a hora dela, o PULAR, a pessoa caiu ou saiu, um erro. Se nada disso avisar, o vigia (Step) devolve.
	Com "menos movimento" a câmera não sai do lugar: fica o que a tela e a rua já mostram paradas (o resultado, o tempo no pórtico, o pódio pronto).
	  RaceScene.Start()    - liga (o RaceScreen chama cada cena depois da parte dele)
	  RaceScene.Step(now)  - o pódio e o vigia da câmera: o quadro chama; a conferência também
	  RaceScene.On()       - o nome da cena que está passando, ou nil
	  RaceScene.Now()      - a hora do servidor (a conferência troca)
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
local RaceClips = require(Shared:WaitForChild("RaceClips"))
local RaceCut = require(Shared:WaitForChild("RaceCut"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local RaceFX = require(script.Parent:WaitForChild("RaceFX"))
local RaceKit = require(script.Parent:WaitForChild("RaceKit"))
local RaceScreen = require(script.Parent:WaitForChild("RaceScreen"))
local RaceWear = require(script.Parent:WaitForChild("RaceWear"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local StoreFX = require(script.Parent:WaitForChild("StoreFX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RaceScene = {}

local R = Config.Race
local F = Config.FX.Race
local KEEP = { AvenidaRace = true, AvenidaRaceCount = true } -- o resultado e a contagem são a única coisa em cima de uma cena
local AWAY = CFrame.new(0, -500, 0) -- onde espera o que ainda não apareceu
local LATE = 0.5 -- quanto o vigia espera depois da hora de a cena acabar (s)

local player = Players.LocalPlayer

type Frame = (number) -> (CFrame, number)
type Stage = {
	Name: string,
	Character: Model,
	Home: Folder, -- as peças da cena
	Until: number,
	Look: CFrame, -- a câmera de antes, contada do corpo
	Hidden: { [Instance]: any }, -- quem está escondido, e como estava
}
local on: Stage? = nil

function RaceScene.Now(): number
	return Workspace:GetServerTimeNow()
end

function RaceScene.On(): string?
	return if on then on.Name else nil
end

---------------------------------------------------------------------
-- Os bastidores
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

-- some com um boneco só nesta tela: o corpo, a sombra, o nome e o que brilha nele. Vale a cada quadro, porque a câmera do Roblox mexe no do próprio
local function veil(s: Stage, model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			if s.Hidden[d] == nil then
				s.Hidden[d] = d.CastShadow
				d.CastShadow = false
			end
			d.LocalTransparencyModifier = 1
		elseif d:IsA("Decal") then
			s.Hidden[d] = true
			d.LocalTransparencyModifier = 1
		elseif s.Hidden[d] == nil then
			if d:IsA("Humanoid") then
				s.Hidden[d] = d.DisplayDistanceType
				d.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
			elseif d:IsA("BillboardGui") or d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Beam") or d:IsA("Light") then
				s.Hidden[d] = (d :: any).Enabled;
				(d :: any).Enabled = false
			end
		end
	end
end

local function unveil(s: Stage)
	for d, was in s.Hidden do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier, d.CastShadow = 0, was
		elseif d:IsA("Decal") then
			d.LocalTransparencyModifier = 0
		elseif d:IsA("Humanoid") then
			d.DisplayDistanceType = was
		else
			(d :: any).Enabled = was
		end
	end
	table.clear(s.Hidden)
end

-- a cena acabou, por qualquer motivo: primeiro o que prende a pessoa, depois o enfeite. Chamar de novo não faz nada
local function close(s: Stage)
	if on ~= s then
		return
	end
	on = nil
	controls(true)
	pcall(unveil, s)
	RaceScreen.Lift(false)
	local _, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if camera and root then
		camera.CFrame = CFrame.new(root.Position + s.Look.Position) * s.Look.Rotation -- olhando para onde olhava antes
	end
	s.Home:Destroy()
end

-- uma cena de `seconds`: make monta o palco e devolve o que desenha cada quadro (a câmera e a lente). since = a hora em que ela começou de verdade, para
-- quem entra no meio. false = não vai passar
local function play(name: string, seconds: number, make: (Stage, ScreenGui) -> Frame, since: number?): boolean
	local character, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if on or not (character and root and camera) or UI.lessMotion() or Cutscenes.Busy() then
		return false
	end
	local from = since or RaceScene.Now()
	local home = Instance.new("Folder")
	home.Name, home.Parent = "CenaCorrida", FX.Folder()
	local s: Stage = {
		Name = name, Character = character, Home = home, Until = from + seconds + LATE, Look = CFrame.new(camera.CFrame.Position - root.Position) * camera.CFrame.Rotation, Hidden = {},
	}
	on = s
	local draw: Frame? = nil
	local filming = Cutscenes.Film(function(): (CFrame?, number?) -- chamado a cada quadro
		local t = RaceScene.Now() - from
		if not draw or t >= seconds or on ~= s or SceneKit.Body() ~= character then
			return nil, nil
		end
		veil(s, character)
		local eye, lens = draw(math.max(0, t))
		local view = camera.ViewportSize
		return eye, OpeningRules.Fov(lens, view.X / math.max(1, view.Y))
	end, {
		blend = 0, high = true, keep = KEEP,
		setup = function(screen: ScreenGui)
			controls(false)
			RaceScreen.Lift(true)
			draw = make(s, screen)
		end,
		done = function()
			close(s)
		end,
	})
	if not filming then -- nem começou: nada foi preso
		on = nil
		home:Destroy()
	end
	return filming
end

-- a cópia do boneco, que aparece mesmo se a câmera da pessoa estava em primeira pessoa (e o corpo dela, invisível)
local function double(home: Instance, character: Model): any
	local statue = SceneKit.Statue(character, home)
	if statue then
		for _, d in statue.Model:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				d.LocalTransparencyModifier = 0
			end
		end
	end
	return statue
end

-- o confete: peças paradas, cada quadro no lugar que a conta manda. at = de onde ele sai; a frente (-Z) é para onde ele vai
local function confetti(home: Instance, at: CFrame, B: any): (number) -> ()
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for i = 1, if SceneKit.Low() then B.Low else B.Count do
		local bit = FX.Block(home, Vector3.new(B.Size[1], B.Size[2], B.Size[3]), B.Colors[(i - 1) % #B.Colors + 1])
		bit.Name = "Confete"
		parts[i] = bit
	end
	return function(t: number)
		for i = 1, #parts do
			local x, y, z, a, b = RaceCut.Bit(i, t, B)
			local p = at * Vector3.new(z, y, -x)
			frames[i] = CFrame.new(p.X, math.max(F.Road + 0.06, p.Y), p.Z) * CFrame.Angles(a, b, 0)
		end
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

type Pose = { [string]: { number } }

local function sampled(name: string, t: number, out: Pose): Pose
	local clip = (RaceClips :: any)[name] or BodyClips.Get(name)
	return if clip then BodyClips.Sample(clip, if clip.Looped then t % clip.Length else math.min(t, clip.Length), out) else out
end

-- duas linhas em cima da cabeça de um boneco: o nome e um número
local function nameTag(model: Model, home: Instance, T: any, name: string, line: string, color: Color3?): BillboardGui
	local gui = UI.create("BillboardGui", {
		Name = "Nome", Adornee = model:FindFirstChild("Head") or model:FindFirstChild("HumanoidRootPart"), Size = UDim2.fromScale(T.W, T.H), StudsOffsetWorldSpace = Vector3.new(0, T.Up, 0),
		LightInfluence = 0, MaxDistance = T.Far, AutoLocalize = false, Parent = home,
	})
	if T.Plate then -- uma plaquinha escura: a placa da zona, lá atrás, não briga com as letras
		UI.create("Frame", { Name = "Plate", Size = UDim2.fromScale(1, 1), BackgroundColor3 = UI.Colors.Night, BackgroundTransparency = T.Plate, BorderSizePixel = 0, ZIndex = 0, Skin = false, Parent = gui }, {
			UI.create("UICorner", { CornerRadius = UDim.new(0.3, 0) }),
		})
	end
	UI.label({ Name = "Who", Size = UDim2.fromScale(1, 0.5), Text = name, Font = UI.TitleFont, TextColor3 = color or UI.Colors.White, Parent = gui })
	UI.label({ Name = "Time", Position = UDim2.fromScale(0, 0.5), Size = UDim2.fromScale(1, 0.5), Text = line, Font = UI.TitleFont, TextColor3 = UI.Colors.Action, Parent = gui })
	return gui
end

---------------------------------------------------------------------
-- A largada
---------------------------------------------------------------------

local B = F.Start
local WARM = { "RaceStretch", "RaceJog", "RaceSquat" } -- o aquecimento de cada um, pela ordem na fila
local AXLES = { RodaF = Vector3.new(0, 1.28, -4.5), RodaT = Vector3.new(0, 1.28, 4.5) } -- as rodas e os tênis do bagageiro, no quadro da perua
local HUNG = { TenisD = Vector3.new(2.28, 7.42, 4.75), TenisE = Vector3.new(-2.28, 7.42, -0.9) }

type Runner = { Statue: any, Body: Model, Index: number, X: number, Z: number, Tag: BillboardGui, Poses: { [string]: Pose } }

local function speedOf(entry: any): string
	return Locale.T("TREADMILL_SPEED", { speed = TreadmillRules.Shown(tonumber(entry.Speed) or 0) })
end

-- a perua inteira no lugar da vez: a porta corre, as rodas giram e os tênis pendurados balançam com o tranco
local function drive(van: RaceKit.Set, t: number)
	local x, z, turn, lean, open, roll = RaceCut.Van(t, B)
	van.At = CFrame.new(R.From + x, F.Road, z) * CFrame.Angles(0, turn, 0) * CFrame.Angles(0, 0, -lean)
	for i, piece in van.Pieces do
		local rel, axle, hook = piece.Rel, AXLES[piece.Label], HUNG[piece.Label]
		if piece.Label == "PortaLado" then
			rel = CFrame.new(0, 0, B.Van.Slide * open) * rel
		elseif axle then
			rel = CFrame.new(axle) * CFrame.Angles(roll, 0, 0) * CFrame.new(-axle) * rel
		elseif hook then
			rel = CFrame.new(hook) * CFrame.Angles(0, 0, lean * 5) * CFrame.new(-hook) * rel
		end
		van.Frames[i] = van.At * rel
	end
	RaceKit.Move(van)
end

local function startStage(data: any): (Stage, ScreenGui) -> Frame
	return function(s: Stage, _: ScreenGui): Frame
		local list, mine = data.List, 1
		local from, to = math.huge, -math.huge
		for i, entry in list do
			from, to = math.min(from, entry.Z), math.max(to, entry.Z)
			if entry.Id == player.UserId then
				mine = i
			end
		end
		-- as cópias de quem está perto na fila; na fila grande, os outros aparecem com o corpo de verdade
		local most = math.min(#list, if SceneKit.Low() then B.Low else B.Most)
		local first = math.clamp(mine - most // 2, 1, #list - most + 1)
		local row: { Runner } = {}
		for i = first, first + most - 1 do
			local entry = list[i]
			local other = Players:GetPlayerByUserId(entry.Id)
			local body = if other then SceneKit.Body(other) else nil
			local statue = if body then double(s.Home, body) else nil
			if body and statue then
				statue.Place(AWAY)
				local tag = nameTag(statue.Model, s.Home, B.Tag, tostring(entry.Name), speedOf(entry), if i == mine then UI.Colors.Gain else nil)
				tag.Enabled = false
				table.insert(row, { Statue = statue, Body = body, Index = i, X = entry.X - R.From, Z = entry.Z, Tag = tag, Poses = {} })
			end
		end
		local van: RaceKit.Set? = RaceKit.Build("PeruaCorrida", AWAY, s.Home)
		local camera = Workspace.CurrentCamera
		local lens = if camera then camera.FieldOfView else 70
		local look, skid, stopped, left = -1, false, false, false
		local gx, gy, gz = RaceCut.Gate(B)
		local gate = Vector3.new(R.From + gx, F.Road + gy, gz)
		return function(t: number): (CFrame, number)
			local behind = t >= B.Cut
			if t - look > 0.4 then -- o corpo de verdade dos outros (o da pessoa, o play esconde a cada quadro)
				look = t
				for _, one in row do
					veil(s, one.Body)
				end
			end
			if van and behind then -- ela já ia longe
				for _, part in van.Parts do
					part:Destroy()
				end
				van = nil
			elseif van then
				drive(van, t)
				if not skid and t >= B.Van.In * B.Van.Skid then
					skid = true
					FX.Sound("Slip", nil, 0.7, 0.75)
				end
				if not stopped and t >= B.Van.In then
					stopped = true
					FX.Sound("Boing", nil, 0.5, 0.7)
					if not FX.Template("CorridaPerua", van.At, 1.5) then
						for _, z in { -5, 5 } do -- a poeira da freada, dos dois pneus do lado da fila
							FX.Puff(CFrame.new((van.At * CFrame.new(3.6, 0.6, z)).Position) * CFrame.Angles(math.pi / 2, 0, 0), Config.BaseUp.Smoke)
						end
					end
				end
				if not left and t >= B.Van.Out then
					left = true
					FX.Puff(CFrame.new((van.At * CFrame.new(0, 0.6, 7)).Position) * CFrame.Angles(math.pi / 2, 0, 0), Config.BaseUp.Smoke)
				end
			end
			for _, one in row do
				local x, y, z, u = RaceCut.Hop(t, one.Index, #list, one.X, one.Z, B)
				if x then
					local name = if u < 1 then "RaceLeap" elseif behind then "RaceReady" else WARM[(one.Index - 1) % #WARM + 1]
					local pose = one.Poses[name]
					if not pose then
						pose = {}
						one.Poses[name] = pose
						if name == "RaceLeap" then
							FX.Sound("UiEquip", gate, 0.6, 1.1)
						end
					end
					local feet = Vector3.new(R.From + x, F.Road + y, z)
					one.Statue.Place(CFrame.lookAt(feet, feet - Vector3.xAxis), sampled(name, if u < 1 then u * B.Hop.Time else t + one.Index * 0.23, pose))
					one.Tag.Enabled = u >= 1 and not behind
				end
			end
			if behind then -- por trás da pessoa, até a câmera do jogo
				local _, root = SceneKit.Body()
				local own = CFrame.new((root :: BasePart).Position + s.Look.Position) * s.Look.Rotation
				local out = (1 - math.clamp((t - B.Cut) / (B.Time - B.Cut), 0, 1)) ^ 3
				return own * CFrame.new(B.Shoulder[1] * out, B.Shoulder[2] * out, B.Shoulder[3] * out), lens
			end
			local x, y, z, lx, ly, lz, angle = RaceCut.Row(t, from, to, B)
			return CFrame.lookAt(Vector3.new(R.From + x, F.Road + y, z), Vector3.new(R.From + lx, F.Road + ly, lz)), angle
		end
	end
end

-- com menos movimento: só a velocidade em cima de cada um, parada, até o 3
local signs: { Home: Folder, Until: number }? = nil
local function dropSigns()
	if signs then
		signs.Home:Destroy()
		signs = nil
	end
end

local function openStart(data: any)
	dropSigns()
	local start = if type(data) == "table" and type(data.List) == "table" then tonumber(data.Start) else nil
	if not start or #data.List == 0 or RaceScene.Now() - start > B.Late then
		return
	end
	if not UI.lessMotion() then
		play("Start", B.Time, startStage(data), start)
		return
	end
	local home = Instance.new("Folder")
	home.Name, home.Parent = "PlaquinhasCorrida", FX.Folder()
	signs = { Home = home, Until = start + B.Time }
	for _, entry in data.List do
		local other = Players:GetPlayerByUserId(entry.Id)
		local body = if other then SceneKit.Body(other) else nil
		if body then
			nameTag(body, home, B.Tag, "", speedOf(entry))
		end
	end
end

---------------------------------------------------------------------
-- A chegada
---------------------------------------------------------------------

-- a fita: cada metade gira na perna do pórtico dela, com o comprimento e a queda da vez
local function stretch(tape: RaceKit.Set, turn: number, long: number, fall: number)
	local D = F.Finish
	for i, piece in tape.Pieces do
		local side = if piece.Rel.X > 0 then 1 else -1
		local post = Vector3.new(D.Half * side, D.Post, 0)
		local along = piece.Rel:VectorToObjectSpace(Vector3.xAxis) -- qual lado da peça é o comprimento
		local from = piece.Rel.Position - post
		piece.Part.Size = piece.Size * (Vector3.one + Vector3.new(math.abs(along.X), math.abs(along.Y), math.abs(along.Z)) * (long - 1))
		tape.Frames[i] = tape.At * CFrame.new(post) * CFrame.Angles(0, turn * side, 0) * CFrame.Angles(0, 0, fall * side) * CFrame.new(from.X * long, from.Y, from.Z) * piece.Rel.Rotation
	end
	RaceKit.Move(tape)
end

local function finishStage(s: Stage, screen: ScreenGui): Frame
	local D = F.Finish
	local statue, humanoid = double(s.Home, s.Character), s.Character:FindFirstChildOfClass("Humanoid")
	-- no quadro do pórtico: a frente do desenho (-Z) olha para quem vem correndo (+X)
	local tape = RaceKit.Build("FitaChegada", CFrame.new(R.To, F.Road, 0) * CFrame.Angles(0, -math.pi / 2, 0), s.Home)
	local white = UI.create("Frame", { Name = "Flash", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(1, 1, 1), BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 0, Parent = screen })
	local pose: { [string]: { number } } = {}
	local snapped, bits = false, nil :: ((number) -> ())?
	return function(t: number): (CFrame, number)
		-- quem chegou antes e está parado no meio do palco sai da frente só nesta tela
		for _, other in Players:GetPlayers() do
			local body, root = SceneKit.Body(other)
			if other ~= player and body and root and math.abs(root.Position.Z) < D.Hide and root.Position.X < R.To + 4 and root.Position.X > R.To + D.Eye[#D.Eye][2] - 6 then
				veil(s, body)
			end
		end
		if humanoid then
			humanoid:Move(Vector3.new(-math.max(0, 1 - t / D.Slow), 0, 0))
		end
		local chest = RaceCut.Chest(t, D)
		if statue then
			local feet = Vector3.new(R.To - chest + D.Chest, F.Road, 0)
			statue.Place(CFrame.lookAt(feet, feet - Vector3.xAxis), BodyClips.Sample(RaceClips.RaceTape, t, pose))
		end
		stretch(tape, RaceCut.Tape(t, D))
		if t >= D.Snap then
			local since = t - D.Snap
			if not snapped then
				snapped = true
				local tear = Vector3.new(R.To - chest, F.Road + D.Post, 0)
				FX.Sound("Boing", nil, 0.6, 1.5)
				FX.Sound("UiTab", nil, 0.7, 1.6) -- o clique da câmera do pombo
				local toward = CFrame.lookAt(tear, tear - Vector3.xAxis)
				if not FX.Template("CorridaFita", toward, 1.5) then
					bits = confetti(s.Home, toward, D.Bits)
				end
			end
			if bits then
				bits(since)
			end
			white.BackgroundTransparency = 1 - D.White[1] * math.max(0, 1 - since / D.White[2])
		end
		local x, y, z, lx, ly, lz, lens = RaceCut.Eye(D.Eye, t)
		return CFrame.lookAt(Vector3.new(R.To + x, y, z), Vector3.new(R.To + lx, ly, lz)), lens
	end
end

---------------------------------------------------------------------
-- O pódio
---------------------------------------------------------------------

local P = F.Podium
local HERE = CFrame.new(P.At[1], P.At[2], P.At[3]) * CFrame.Angles(0, math.pi, 0) -- a frente do desenho (-Z) olha para a rua (+Z)
local USUAL = { "Ventilador", "Varal", "Ventilador" } -- a dança de cada lugar para quem ainda não dançou nesta visita (as duas são de todo mundo)

type Star = {
	Place: number,
	Statue: any,
	Dance: string,
	Medal: RaceKit.Set,
	Fits: { { Limb: BasePart, Offset: CFrame } }, -- onde cada peça da medalha fica no corpo da cópia
	Given: boolean,
	Drop: (() -> ())?, -- tira o objeto da dança das mãos
	Tired: Pose,
	Dancing: Pose,
	Now: Pose,
}
type Show = { From: number, Home: Folder, Cast: Folder, Stand: RaceKit.Set, Stars: { Star }, Places: { [number]: boolean }, Still: boolean, Watch: boolean, Air: number, Bits: ((number) -> ())?, Boom: boolean, Photo: boolean, Over: number? }
local show: Show? = nil
local lastDance: { [number]: string } = {} -- UserId -> a última dança que a pessoa fez

-- de uma pose para a outra: u = quanto já é da segunda
local function mixed(star: Star, u: number): Pose
	if u >= 1 then
		return star.Dancing
	end
	for joint in star.Now do
		if not star.Tired[joint] and not star.Dancing[joint] then
			star.Now[joint] = nil
		end
	end
	for _, side in { star.Tired, star.Dancing } do
		for joint in side do
			local a, b, v = star.Tired[joint], star.Dancing[joint], star.Now[joint] or table.create(6, 0)
			for i = 1, 6 do
				local from = if a then a[i] or 0 else 0
				v[i] = from + ((if b then b[i] or 0 else 0) - from) * u
			end
			star.Now[joint] = v
		end
	end
	return star.Now
end


local function star(entry: any, home: Instance): Star?
	local place = type(entry) == "table" and tonumber(entry.Place)
	if not place or not P.Steps[place] then
		return nil
	end
	for _, other in Players:GetPlayers() do
		local body = SceneKit.Body(other)
		if other.UserId == entry.Id and body then
			local statue = double(home, body)
			if not statue then
				return nil
			end
			RaceWear.Bare(statue.Model)
			local name = RaceWear.Medals[place]
			local medal = RaceKit.Build(name, CFrame.identity, home)
			local fits = {}
			for i, piece in medal.Pieces do
				local limb = RaceWear.Limb(statue.Model, name, piece) or statue.Root
				local offset, size = RaceWear.Fit(name, piece, limb)
				piece.Part.Size, piece.Part.Transparency = size, 1
				fits[i] = { Limb = limb, Offset = offset }
			end
			local seconds = tonumber(entry.Time)
			nameTag(statue.Model, home, P.Tag, tostring(entry.Name or other.DisplayName or other.Name), if seconds then RaceRules.Watch(seconds, Locale.Language()) else "")
			local dance = lastDance[other.UserId]
			return {
				Place = place, Statue = statue, Dance = if dance and BodyClips.Get("Dance_" .. dance) then dance else USUAL[place], Medal = medal, Fits = fits, Given = false, Drop = nil, Tired = {}, Dancing = {}, Now = {},
			}
		end
	end
	return nil
end

local function leaveStage(s: Show)
	for _, one in s.Stars do
		if one.Drop then
			one.Drop()
		end
	end
	table.clear(s.Stars)
end

local function closeShow()
	local s = show
	if s then
		show = nil
		RaceFX.Guest.Judge, RaceFX.Guest.Pigeon = nil, nil
		leaveStage(s)
		s.Home:Destroy()
	end
end

-- a cópia no degrau, com a medalha que cai de cima da cabeça até o peito
local function stand(s: Show, one: Star, t: number, air: number)
	local step, medalAt = P.Steps[one.Place], P.Medal[one.Place]
	local since = if s.Still then math.huge else t - medalAt
	local pose: Pose
	if s.Still then
		pose = sampled("CheerPunch", 0.42, one.Dancing)
	else
		if since < P.Mix then
			sampled("Winded", t + one.Place * 0.37, one.Tired)
		end
		if since > 0 then
			sampled("Dance_" .. one.Dance, since, one.Dancing)
		end
		pose = if since <= 0 then one.Tired else mixed(one, since / P.Mix)
	end
	one.Statue.Place(HERE * CFrame.new(step[1], step[2] * air, 0), pose)
	local drop = if s.Still then 0 else RaceCut.Drop(t, one.Place, P)
	if not drop then
		return
	end
	local set = one.Medal
	for i, piece in set.Pieces do
		local fit = one.Fits[i]
		piece.Part.Transparency = 0
		set.Frames[i] = CFrame.new(0, drop * P.High, 0) * fit.Limb.CFrame * fit.Offset
	end
	RaceKit.Move(set)
	if not one.Given and drop <= 0 then
		one.Given = true
		if s.Still then
			return
		end
		local chest = one.Statue.Root.Position
		FX.Sound("Tchaching", chest, 0.45, if one.Place == 1 then 1.15 else 1)
		SceneKit.Ring(chest, 3, P.Ring)
		if not (SceneKit.Low() and one.Place ~= 1) then
			one.Drop = StoreFX.Hold(one.Statue.Model, one.Dance, s.Cast)
		end
	end
end

local function openShow(data: any)
	closeShow()
	local camera = Workspace.CurrentCamera
	if type(data) ~= "table" or type(data.List) ~= "table" or not camera or (camera.CFrame.Position - HERE.Position).Magnitude > F.Near then
		return
	end
	local home, cast = Instance.new("Folder"), Instance.new("Folder")
	home.Name, home.Parent = "PodioCorrida", FX.Folder()
	cast.Name, cast.Parent = "Gente", home
	local s: Show = {
		From = RaceScene.Now(), Home = home, Cast = cast, Stand = RaceKit.Build("Podio", HERE, home), Stars = {}, Places = {}, Still = UI.lessMotion(), Watch = data.Watch == true, Air = -1, Bits = nil, Boom = false, Photo = false, Over = nil,
	}
	show = s
	for _, entry in data.List do
		local ok, one = pcall(star, entry, cast) -- um boneco que não dá para copiar não leva os outros junto
		if ok and one then
			table.insert(s.Stars, one)
			s.Places[one.Place] = true
		elseif not ok then
			warn("[RaceScene]", one)
		end
	end
	RaceFX.Guest.Judge = function(now: number)
		local x, y, z, pose, there = RaceCut.Judge(if s.Still then math.huge else now - s.From, s.Places, P)
		return HERE * CFrame.new(x, y, z), pose, if there and pose == "Cheer" and not s.Still then math.abs(math.sin(now * 7)) * F.Judge.Hop else 0
	end
	RaceFX.Guest.Pigeon = function(now: number)
		local at = HERE * CFrame.new(P.Pigeon.Side[1], 0, P.Pigeon.Side[2])
		local since = if s.Still then -1 else now - s.From - P.Pigeon.Photo
		local pose = if since < 0 then "Aim" elseif since < F.Pigeon.Click then "Click" else "Cheer"
		return CFrame.lookAt(at.Position, HERE.Position), pose, if pose == "Cheer" then math.abs(math.sin(now * 9)) * F.Pigeon.Hop else 0
	end
	if not s.Still then
		FX.Sound("Boing", HERE.Position, 0.7, 0.8)
	end
end

-- quem passa entre a câmera e o pódio (gente, pedestre, bicho) some só durante a cena, só nesta tela
local function onStage(at: Vector3): boolean
	return math.abs(at.X - P.At[1]) < P.Hide[1] and at.Z > P.At[3] - P.Hide[2] and at.Z < P.At[3] + P.Hide[3]
end

local function podiumStage(s: Stage, _: ScreenGui): Frame
	return function(t: number): (CFrame, number)
		for _, other in Players:GetPlayers() do
			local body, root = SceneKit.Body(other)
			if other ~= player and body and root and onStage(root.Position) then
				veil(s, body)
			end
		end
		for _, name in { "Pedestrians", "Critters" } do
			local crowd = Workspace:FindFirstChild(name)
			for _, model in crowd and crowd:GetChildren() or {} do
				local part = if model:IsA("Model") then model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true) else nil
				if part and onStage(part.Position) then
					veil(s, model :: Model)
				end
			end
		end
		local x, y, z, lx, ly, lz, lens = RaceCut.Eye(P.Eye, t)
		return CFrame.lookAt(Vector3.new(P.At[1] + x, P.At[2] + y, P.At[3] + z), Vector3.new(P.At[1] + lx, P.At[2] + ly, P.At[3] + lz)), lens
	end
end

local function stepShow(now: number)
	local s = show
	if not s then
		return
	end
	local t = now - s.From
	if Workspace:GetAttribute("RaceAt") == nil or t > R.Podium.Time + R.Fold + 1 then
		closeShow()
		return
	end
	if not s.Over and (Workspace:GetAttribute("RaceEnd") ~= nil or t > R.Podium.Time) then
		s.Over = now -- acabou: as cópias vão embora e o pódio murcha com os pórticos
		if not s.Still then
			for _, one in s.Stars do
				FX.Puff(CFrame.new(one.Statue.Root.Position) * CFrame.Angles(math.pi / 2, 0, 0), Config.BaseUp.Smoke)
			end
		end
		leaveStage(s)
		s.Cast:Destroy()
	end
	if s.Watch and not s.Over and (t > P.Late or not Cutscenes.Busy()) then
		s.Watch = false -- a cena da chegada de quem veio por último já acabou: a câmera entra na hora certa
		if t <= P.Late and s.Stars[1] and SceneKit.Calm() then
			play("Podium", P.Time, podiumStage, s.From)
		end
	end
	local air = if s.Still then 1 else RaceCut.Pop(t, P)
	if s.Over then
		local u = math.clamp((now - s.Over) / R.Fold, 0, 1)
		air = if s.Still then P.Flat else math.max(P.Flat, air * (1 - u * u * (3 - 2 * u)))
	end
	if s.Air ~= air then
		s.Air = air
		RaceKit.Blow(s.Stand, air)
	end
	for _, one in s.Stars do
		stand(s, one, t, air)
	end
	if s.Places[1] and not s.Boom and t >= P.Medal[1] and not s.Still and not s.Over then
		s.Boom = true
		local head = HERE * CFrame.new(0, P.Steps[1][2] + 5.4, 0.8) -- por trás da cabeça de quem ganhou: não tapa o rosto
		FX.Sound("LevelUp", HERE.Position, 0.6)
		if not FX.Template("CorridaPodio", head, 2.5) then
			s.Bits = confetti(s.Cast, head, P.Bits)
		end
	end
	if s.Bits and not s.Over then
		s.Bits(t - P.Medal[1])
	end
	if not s.Photo and t >= P.Pigeon.Photo then
		s.Photo = true
		if not s.Still and not s.Over then
			SceneKit.Flash((HERE * CFrame.new(P.Pigeon.Side[1], 2.6, P.Pigeon.Side[2])).Position, F.Pigeon.Flash, F.Pigeon.Range)
		end
	end
end

---------------------------------------------------------------------
-- Liga
---------------------------------------------------------------------

function RaceScene.Step(now: number)
	local s = on
	if s and (now > s.Until or not Cutscenes.Busy()) then
		close(s) -- a cena parou sem avisar
	end
	if signs and now > signs.Until then
		dropSigns()
	end
	stepShow(now)
end

local started = false
function RaceScene.Start()
	if started then
		return
	end
	started = true
	RaceScreen.After.RaceStart = openStart
	RaceScreen.After.RaceFinish = function(_: any)
		play("Finish", F.Finish.Time, finishStage)
	end
	RaceScreen.After.RacePodium = openShow
	RaceScreen.After.Dance = function(data: any) -- a última dança de cada um é a que ele faz no pódio
		local who = if type(data) == "table" and typeof(data.Model) == "Instance" then Players:GetPlayerFromCharacter(data.Model) else nil
		if who and type(data.Id) == "string" then
			lastDance[who.UserId] = data.Id
		end
	end
	local warned = false
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(RaceScene.Step, RaceScene.Now())
		if not ok and not warned then
			warned = true
			warn("[RaceScene]", err)
		end
	end)
end

return RaceScene
