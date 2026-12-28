--[[
	ShoeFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o TÊNIS DE OURO em cada tela (Config.ShoeLook; os movimentos moram no Shared/ShoeActs).
	Quem está com ele é o servidor que diz (Game/Crown), nos atributos Shoe... de ReplicatedStorage.Dispute; aqui só se mostra:
	  • o tênis de asas em cima da esteira de quem corre mais: paira quietinho, e de vez em quando bate as asas
	  • alguém passou treinando: ele levanta voo e vai para a esteira nova, por cima da praça. Ninguém perde a câmera por isso
	  • as pegadas douradas de quem está com ele, na rua e dentro de casa, que somem logo
	  • o nome da esteira (TreadmillFX) sobe um pouco enquanto ele está ali, para não ficar em cima dele
	Antes do brilho do pouso, procura o efeito do dono em ReplicatedStorage/VFX, TenisPousa (docs/animacoes-do-dono.md): com ele, o nosso não sai.
	  ShoeFX.Start()                       liga tudo (ClientMain)
	  ShoeFX.Seat(terreno) -> (Vector3?, graus)   onde a sola dele paira ali, e para onde o bico olha
	Sem o modelo (ID 0), ele é montado em peças redondas (Shared/DisputeLook). Com "menos movimento" ele fica parado e muda de lugar sem voar.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Acts = require(Shared:WaitForChild("ShoeActs"))
local Kit = require(script.Parent:WaitForChild("DisputeKit"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local TreadmillFX = require(script.Parent:WaitForChild("TreadmillFX"))

local ShoeFX = {}

local L = Config.ShoeLook
local P = L.Print
local SHOE, PRINT = "TenisAsa", "PegadaOuro"
local CHECK = 0.25 -- de quanto em quanto tempo confere a esteira e quem está com ele (s)
local POP = 0.4 -- nasce ou muda de lugar sem voar (s)
local FAR = 600 -- com a câmera mais longe que isto ele não se mexe (studs)
local BESIDE = 14 -- o nome daquela esteira está a menos que isto dela (studs)
local QUIET = { "Hidden", "Knocked", "Skate", "Zipline" } -- com um destes no personagem, o pé não está no chão, ou ele não quer ser visto
local random = Random.new()

type Flight = { T0: number, From: { number }, To: { number }, Down: boolean }
type Mark = { Rig: any, Born: number, On: boolean, At: CFrame }

local rig: any = nil
local glint: ParticleEmitter? = nil
local plot = 0 -- o terreno em que ele está
local foot: Vector3? = nil -- onde a sola está agora, sem o sobe e desce
local goal: Vector3?, goalYaw = nil, 0 -- onde devia estar: a esteira nova de um nível é mais alta
local yaw, since, born, sparkAt = 0, 0, 0, 0
local flight: Flight? = nil
local tag: BillboardGui? = nil -- o nome da esteira que está levantado
local marks: { Mark } = {} -- as pegadas, da mais velha à mais nova
local walk: ((number, number, boolean) -> any)? = nil
local walker: Model? = nil
local ray = RaycastParams.new()
local started = false

local number, sound = Kit.Number, Kit.Sound

---------------------------------------------------------------------
-- Onde ele fica
---------------------------------------------------------------------

local function treadmill(index: number): (CFrame?, string?)
	local _, _, model = Kit.Plot(index)
	local made = model and model:FindFirstChild("Built")
	local tread = made and made:FindFirstChild("Treadmill")
	local belt = tread and tread:FindFirstChild("Belt")
	if not (tread and belt and belt:IsA("BasePart")) then
		return nil, nil
	end
	for _, one in tread:GetChildren() do
		local name = one:GetAttribute("Model3D")
		if type(name) == "string" then
			return TreadmillFX.FrameOf(belt), name
		end
	end
	return TreadmillFX.FrameOf(belt), nil
end

function ShoeFX.Seat(index: number): (Vector3?, number)
	local frame, name = treadmill(index)
	if not frame then
		return nil, 0
	end
	local x, y = Acts.Perch(name)
	local look = frame.LookVector
	return (frame * CFrame.new(x, y, 0)).Position, math.deg(math.atan2(-look.X, -look.Z))
end

---------------------------------------------------------------------
-- O tênis
---------------------------------------------------------------------

local function build()
	rig = Kit.Model(SHOE)
	if not rig then
		return
	end
	local cloud = FX.Block(FX.Folder(), Vector3.new(4, 3, 4) * L.Size, { 255, 255, 255 })
	cloud.Name, cloud.Transparency = "ShoeDust", 1
	local S = L.Spark
	local e = Instance.new("ParticleEmitter")
	e.Texture, e.Rate, e.LightEmission = S.Texture, 0, 1
	e.Lifetime, e.Speed = NumberRange.new(S.Life[1], S.Life[2]), NumberRange.new(S.Speed[1], S.Speed[2])
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.35, S.Size), NumberSequenceKeypoint.new(1, 0) })
	e.Color, e.ZOffset = ColorSequence.new(Color3.new(1, 1, 1), SceneKit.Color(S.Color)), 1
	e.Shape, e.ShapeStyle = Enum.ParticleEmitterShape.Box, Enum.ParticleEmitterShapeStyle.Surface
	e.Parent = cloud
	glint = e
end

local function drop()
	MalaModel.Drop(rig)
	if glint and glint.Parent then
		glint.Parent:Destroy()
	end
	rig, glint, foot, goal, flight, plot = nil, nil, nil, nil, nil, 0
end

local function land(at: Vector3)
	local place = CFrame.new(at)
	if not FX.Template("TenisPousa", place) then
		FX.Puff(place * CFrame.Angles(math.pi / 2, 0, 0), L.Land)
	end
	sound("ShoeLand", "Tchaching", at, 0.7, 1.35)
end

local function step(dt: number)
	local camera = Workspace.CurrentCamera
	if not (rig and foot and camera) then
		return
	end
	local now, still = os.clock(), SceneKit.Still()
	local at, face, nose, wing = foot :: Vector3, yaw, 0, L.Fold[1]
	local f = flight
	if f then
		local fly = Acts.Fly(now - f.T0, f.From, f.To)
		at, face, nose, wing = Vector3.new(fly.X, fly.Y, fly.Z), fly.Yaw, fly.Pitch, fly.Wing
		if glint then
			glint.Rate = if fly.Down then 0 elseif SceneKit.Low() then L.Trail.Low else L.Trail.Rate
		end
		if fly.Down and not f.Down then
			f.Down = true
			land(at)
		end
		foot = at
		if fly.Done then
			flight, since, sparkAt, yaw = nil, now, now + L.Spark.Every, goalYaw
		end
	elseif (at - camera.CFrame.Position).Magnitude > FAR then
		return
	else
		if goal then -- a esteira dela mudou: ele vai para o lugar novo sem pressa
			at = at:Lerp(goal, 1 - math.exp(-5 * dt))
			foot, yaw = at, goalYaw
		end
		local rest = Acts.Rest(if still then 0 else now - since)
		face, wing = yaw + rest.Yaw, rest.Wing
		at += Vector3.new(0, rest.Up, 0)
		if glint and now > sparkAt then
			sparkAt = now + L.Spark.Every * random:NextNumber(0.6, 1.4)
			if not (still or SceneKit.Low()) then
				glint:Emit(1)
			end
		end
	end
	local k, size = math.clamp((now - born) / POP, 0, 1), L.Size
	if k < 1 and not still then -- nasce crescendo e passa um pouco do tamanho
		size *= math.max(0.02, 1 + 2.7 * (k - 1) ^ 3 + 1.7 * (k - 1) ^ 2)
	end
	MalaModel.Put(rig, CFrame.new(at) * CFrame.Angles(0, math.rad(face), 0) * CFrame.Angles(math.rad(nose), 0, 0), Acts.Wings(wing), size)
	MalaModel.Flush()
	if glint and glint.Parent then
		(glint.Parent :: BasePart).CFrame = CFrame.new(at + Vector3.new(0, 1.7 * L.Size, 0))
	end
end

-- ele mudou de esteira. first = a pessoa acabou de entrar: ele já está lá
local function moved(first: boolean?)
	local to = number("Shoe")
	local seat, look = ShoeFX.Seat(to)
	if to <= 0 or not seat then
		if to <= 0 then
			drop()
		end
		return
	end
	if not rig then
		build()
	end
	if not rig then
		return
	end
	local now, from = os.clock(), if plot > 0 then plot else number("ShoeFrom")
	local start, was = ShoeFX.Seat(from)
	local here = foot or start
	plot, goal, goalYaw = to, seat, look
	if first or from <= 0 or from == to or not here or SceneKit.Still() then
		flight, foot, yaw, since, born = nil, seat, look, now, now
		if glint then
			glint.Rate = 0
		end
		return
	end
	local face = (if foot then yaw else was) + (if flight then 0 else Acts.Rest(now - since).Yaw)
	flight = { T0 = now, From = { here.X, here.Y, here.Z, face }, To = { seat.X, seat.Y, seat.Z, look + Acts.Rest(0).Yaw }, Down = false }
	born = 0
	sound("ShoeFly", "Flight", here, 0.6, 1.3)
end

-- o nome da esteira mora bem onde ele fica: sobe, e desce de volta quando ele vai embora
local function lift()
	local frame = if rig and not flight then treadmill(plot) else nil
	local want: BillboardGui? = nil
	if frame then
		for _, view in FX.Folder():GetChildren() do
			local shine = if view.Name == "TreadmillView" then view:FindFirstChild("Shine") else nil
			local name = shine and shine:FindFirstChild("TreadmillTag")
			if shine and shine:IsA("BasePart") and name and name:IsA("BillboardGui") and (shine.Position - frame.Position).Magnitude < BESIDE then
				want = name
				break
			end
		end
	end
	if tag and tag ~= want then
		tag.StudsOffset = Vector3.zero
	end
	tag = want
	if want then
		want.StudsOffset = Vector3.new(0, L.Tag, 0)
	end
end

---------------------------------------------------------------------
-- As pegadas
---------------------------------------------------------------------

local function show(mark: Mark, hidden: number)
	for _, part in mark.Rig.Parts do
		part.Transparency = hidden
	end
	mark.On = hidden < 1
end

local function stamp(at: CFrame, now: number)
	local most = if SceneKit.Low() then P.Low else P.Most
	while #marks > most do
		MalaModel.Drop(table.remove(marks, 1).Rig)
	end
	local mark: Mark? = if marks[1] and (not marks[1].On or #marks >= most) then table.remove(marks, 1) else nil
	if not mark then
		local new = Kit.Model(PRINT)
		if not new then
			return
		end
		mark = { Rig = new, Born = now, On = false, At = at }
	end
	local m = mark :: Mark
	m.Born, m.At = now, at
	MalaModel.Put(m.Rig, at, nil, P.Size)
	show(m, 0)
	table.insert(marks, m)
end

local function follow(now: number)
	for _, mark in marks do
		if mark.On then
			local gone = Acts.Fade(now - mark.Born)
			if gone > 0 then
				show(mark, gone)
			end
		end
	end
	local id = number("ShoeUser")
	local who = if id > 0 and rig then Players:GetPlayerByUserId(id) else nil
	local character, root, humanoid = nil :: Model?, nil :: BasePart?, nil :: Humanoid?
	if who then
		character, root, humanoid = SceneKit.Body(who)
	end
	local camera = Workspace.CurrentCamera
	if not (character and root and humanoid and camera) or (root.Position - camera.CFrame.Position).Magnitude > P.See then
		walk, walker = nil, nil
		return
	end
	if walker ~= character or not walk then
		walk, walker = Acts.Walk(), character
		ray.FilterType = Enum.RaycastFilterType.Exclude
		ray.FilterDescendantsInstances = { FX.Folder(), character }
	end
	local quiet = humanoid.SeatPart ~= nil
	for _, name in QUIET do
		quiet = quiet or (character :: Model):GetAttribute(name) ~= nil and (character :: Model):GetAttribute(name) ~= false
	end
	local print = (walk :: any)(root.Position.X, root.Position.Z, not quiet)
	if not print then
		return
	end
	local reach = root.Size.Y / 2 + humanoid.HipHeight + 1
	local hit = Workspace:Raycast(Vector3.new(print.X, root.Position.Y, print.Z), Vector3.new(0, -reach, 0), ray)
	if hit then
		local up = hit.Normal
		local ahead = CFrame.Angles(0, math.rad(print.Yaw), 0).LookVector
		ahead = (ahead - up * ahead:Dot(up)).Unit
		stamp(CFrame.lookAt(hit.Position + up * 0.03, hit.Position + up * 0.03 + ahead, up), now)
	end
end

---------------------------------------------------------------------

function ShoeFX.Start()
	if started or not Config.Crown.On then
		return
	end
	started = true
	local folder = Kit.Folder()
	if not folder then
		return
	end
	Workspace:WaitForChild("Plots", 60)
	local guard = Kit.Guard("ShoeFX")
	guard("primeira", function()
		moved(true)
	end)
	folder:GetAttributeChangedSignal("ShoeAt"):Connect(function() -- o último que o servidor escreve: os outros já chegaram
		guard("troca", moved)
	end)
	RunService.PreRender:Connect(function(dt)
		if rig then
			local ok, err = pcall(step, dt)
			if not ok then
				warn("[ShoeFX]", err)
				drop() -- a volta de baixo monta de novo, sem repetir o erro a cada quadro
				return
			end
			ok, err = pcall(follow, os.clock())
			if not ok then
				warn("[ShoeFX]", err)
				walk, walker = nil, nil
			end
		end
	end)
	while true do
		guard("esteira", function()
			local seat, look = ShoeFX.Seat(plot)
			if seat then
				goal, goalYaw = seat, look
			end
		end)
		if not flight and Kit.Late(rig) then
			guard("modelo", function() -- o modelo chegou depois: o mesmo tênis continua, no mesmo lugar, agora com ele
				MalaModel.Drop(rig)
				rig = Kit.Model(SHOE)
				step(0)
			end)
		end
		guard("nome", lift)
		if number("Shoe") > 0 and not rig then
			guard("de novo", function()
				moved(true)
			end)
		end
		task.wait(CHECK)
	end
end

return ShoeFX
