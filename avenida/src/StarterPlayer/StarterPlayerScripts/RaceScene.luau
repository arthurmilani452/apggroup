--[[
	RaceScene (ModuleScript em StarterPlayer > StarterPlayerScripts): as cenas da CORRIDA DO CAMBURÃO, com o motor de sempre (Cutscenes.Film: a câmera,
	as faixas pretas e o PULAR). Só enfeite, só nesta tela: quem decide é o Game/Race, e sem este módulo a corrida funciona igual.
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

type Pose = { [string]: { number } }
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

local function sampled(name: string, t: number, out: Pose): Pose
	local clip = BodyClips.Get(name)
	return if clip then BodyClips.Sample(clip, if clip.Looped then t % clip.Length else math.min(t, clip.Length), out) else out
end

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

local function nameTag(statue: any, home: Instance, name: string, seconds: number?)
	local T = P.Tag
	local head = statue.Model:FindFirstChild("Head") or statue.Root
	local gui = UI.create("BillboardGui", {
		Name = "Nome", Adornee = head, Size = UDim2.fromScale(T.W, T.H), StudsOffsetWorldSpace = Vector3.new(0, T.Up, 0), LightInfluence = 0, MaxDistance = T.Far, AutoLocalize = false, Parent = home,
	})
	UI.label({ Name = "Who", Size = UDim2.fromScale(1, 0.5), Text = name, Font = UI.TitleFont, TextColor3 = UI.Colors.White, Parent = gui })
	UI.label({ Name = "Time", Position = UDim2.fromScale(0, 0.5), Size = UDim2.fromScale(1, 0.5), Text = if seconds then RaceRules.Watch(seconds, Locale.Language()) else "", Font = UI.TitleFont, TextColor3 = UI.Colors.Action, Parent = gui })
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
			nameTag(statue, home, tostring(entry.Name or other.DisplayName or other.Name), tonumber(entry.Time))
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
	stepShow(now)
end

local started = false
function RaceScene.Start()
	if started then
		return
	end
	started = true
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
