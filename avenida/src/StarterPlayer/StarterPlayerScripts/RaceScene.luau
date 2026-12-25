--[[
	RaceScene (ModuleScript em StarterPlayer > StarterPlayerScripts): as cenas da CORRIDA DO CAMBURÃO, com o motor de sempre (Cutscenes.Film: a câmera,
	as faixas pretas e o PULAR). Só enfeite, só nesta tela: quem decide é o Game/Race, e sem este módulo a corrida funciona igual.
	  • A CHEGADA (Config.FX.Race.Finish), só na tela de quem cruza: em câmera lenta, a fita estica no peito e arrebenta, o pombo bate a foto, voa confete
	    e a câmera abre até caber o pórtico com o tempo
	Quem aparece nas cenas é uma cópia do boneco (SceneKit.Statue). O de verdade fica parado e escondido enquanto isso, e volta com os controles, a câmera
	e a tela por qualquer motivo que a cena acabe: a hora dela, o PULAR, a pessoa caiu ou saiu, um erro. Se nada disso avisar, o vigia (Step) devolve.
	Com "menos movimento" não tem cena: fica o que a tela e a rua já mostram paradas (o resultado, o tempo no pórtico).
	  RaceScene.Start()    - liga (o RaceScreen chama cada cena depois da parte dele)
	  RaceScene.Step(now)  - o vigia: o quadro chama; a conferência também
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
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local RaceClips = require(Shared:WaitForChild("RaceClips"))
local RaceCut = require(Shared:WaitForChild("RaceCut"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local RaceKit = require(script.Parent:WaitForChild("RaceKit"))
local RaceScreen = require(script.Parent:WaitForChild("RaceScreen"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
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

-- uma cena de `seconds`: make monta o palco e devolve o que desenha cada quadro (a câmera e a lente). false = não vai passar
local function play(name: string, seconds: number, make: (Stage, ScreenGui) -> Frame): boolean
	local character, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if on or not (character and root and camera) or UI.lessMotion() or Cutscenes.Busy() then
		return false
	end
	local from = RaceScene.Now()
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
local function double(s: Stage, character: Model): any
	local statue = SceneKit.Statue(character, s.Home)
	if statue then
		for _, d in statue.Model:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				d.LocalTransparencyModifier = 0
			end
		end
	end
	return statue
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

-- o confete que sai do rasgo: peças paradas, cada quadro no lugar que a conta manda
local function confetti(home: Instance, at: Vector3): (number) -> ()
	local B = F.Finish.Bits
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for i = 1, if SceneKit.Low() then B.Low else B.Count do
		local bit = FX.Block(home, Vector3.new(B.Size[1], B.Size[2], B.Size[3]), B.Colors[(i - 1) % #B.Colors + 1])
		bit.Name = "Confete"
		parts[i] = bit
	end
	return function(t: number)
		for i = 1, #parts do
			local x, y, z, a, b = RaceCut.Bit(i, t, B)
			frames[i] = CFrame.new(at.X - x, math.max(F.Road + 0.06, at.Y + y), at.Z + z) * CFrame.Angles(a, b, 0)
		end
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local function finishStage(s: Stage, screen: ScreenGui): Frame
	local D = F.Finish
	local statue, humanoid = double(s, s.Character), s.Character:FindFirstChildOfClass("Humanoid")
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
				if not FX.Template("CorridaFita", CFrame.lookAt(tear, tear - Vector3.xAxis), 1.5) then
					bits = confetti(s.Home, tear)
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
-- Liga
---------------------------------------------------------------------

function RaceScene.Step(now: number)
	local s = on
	if s and (now > s.Until or not Cutscenes.Busy()) then
		close(s) -- a cena parou sem avisar
	end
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
