--[[
	HomeSiren (ModuleScript em StarterPlayer > StarterPlayerScripts): o alarme da casa que está sendo roubada, visto e ouvido por cada um (Config.HomeAlarm). O
	servidor (Game/Invasion) só escreve no terreno: Robber = quem está lá dentro roubando (nil = ninguém) e Horn = quantas buzinas já tocaram.
	  HomeSiren.Start()             - passa a olhar os terrenos (o Alarm chama; pode chamar de novo)
	  HomeSiren.Ring(base, alto)    - o dono: toca a buzina (alto) e depois o toque baixo; sem `alto`, só o toque baixo. Quem chama é o Alarm, que sabe esperar
	                                  uma cena acabar: a tela do dono não toca nada sozinha
	  HomeSiren.Hush(base)          - cala na hora (o servidor desligou o alarme)
	O som: o dono escuta de qualquer lugar da avenida; quem está dentro da casa roubada, na cara (é o susto do ladrão); os outros escutam vindo da frente da
	casa, até Config.Sounds.MaxDistance. Depois da buzina fica o toque baixo, enquanto o ladrão está lá e no máximo Stay s. Com o "Som de fundo" desligado nos
	Ajustes, a buzina toca mais baixa e o toque baixo não toca. O nosso som ainda sem ID: toca o segundo do Config.HomeAlarm.Sounds no lugar.
	A sirene: pula do meio do telhado de quem está sendo roubado (o cume é o encontro das duas empenas da casa), gira e pisca, com uma corneta de cada lado que
	pula enquanto a buzina toca, e a frente da casa pisca junto. "Menos movimento": acesa e parada. "Gráficos leves": só a peça, sem luz nem facho.
	A coroa da avenida (CrownFX) paira em cima da cumeeira: na casa dela a sirene nasce mais para a frente, no telhado, e as duas aparecem.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local LevelBook = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("LevelBook"))
local LevelRules = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("LevelRules"))
local FX = require(script.Parent:WaitForChild("FX"))

local HomeSiren = {}

local C = Config.HomeAlarm
local S = C.Siren
local LIFT = 0.85 -- da ponta da empena até o alto da cumeeira (medido nos quatro modelos Casa1 a Casa4: 0,80 a 0,85)
local SUNK = 6 -- quanto a sirene espera embaixo do telhado
local ASIDE = 0.8 -- na casa da coroa: a que parte do caminho da cumeeira até a parede da frente ela nasce (o telhado já desceu, e a cúpula cabe na frente do aro)
local GLASS = 1.4 -- o raio da cúpula de vidro (menos um fio, para o facho nascer encostado)
local UP = CFrame.Angles(0, 0, math.pi / 2) -- o eixo do cilindro (X) em pé
local ALONG = CFrame.Angles(0, math.pi / 2, 0) -- e deitado, para a frente

local player = Players.LocalPlayer

type Piece = { Part: BasePart, At: CFrame, Horn: number? }
type Rig = {
	Model: Model, Built: Instance?, Aside: boolean, Frame: CFrame, Pieces: { Piece }, Mirror: BasePart, Lights: { { Light: Light, Power: number } }, Born: number, Gone: number?,
}
type House = {
	Plot: Instance, Index: number, Horns: number,
	Loud: number, Low: number, Up: number, -- até quando: a buzina, o toque baixo, a sirene no telhado
	Mine: boolean, -- o dono só escuta quando o Alarm manda
	Horn: Sound?, Tone: Sound?, Rig: Rig?,
}

local houses: { [number]: House } = {}
local running: RBXScriptConnection? = nil
local started = false

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

---------------------------------------------------------------------
-- O som
---------------------------------------------------------------------

local function roleOf(house: House): string
	if house.Plot:GetAttribute("Owner") == player.UserId then
		return "Owner"
	end
	return if player:GetAttribute("HomeIn") == house.Index then "Inside" else "Near"
end

-- a coroa da avenida está em cima desta casa? (quem diz é o servidor, o Game/Crown)
local function crowned(house: House): boolean
	local dispute = ReplicatedStorage:FindFirstChild("Dispute")
	return dispute ~= nil and dispute:GetAttribute("Crown") == house.Index
end

-- o alto do telhado: o meio das duas empenas da casa em blocos (com o modelo por cima, elas continuam lá, seguram o corpo). Sem casa, em cima da âncora.
-- aside = descendo a água da frente (o +Z do terreno é a rua): a parte ASIDE do fundo e da altura da empena
-- Devolve o lugar, se há onde pousar, e se é em cima da portaria do prédio
local function ridge(plot: Instance, aside: boolean): (CFrame?, boolean, boolean?)
	local anchors = plot:FindFirstChild("Anchors")
	if not (anchors and anchors:IsA("BasePart")) then
		return nil, false
	end
	local built = plot:FindFirstChild("Built")
	local house = built and built:FindFirstChild("House")
	local sum, n, tip = Vector3.zero, 0, 0
	local down = Vector3.zero
	for _, part in if house then house:GetChildren() else {} do
		if part.Name == "Gable" and part:IsA("BasePart") then
			local at = part.CFrame.Position
			sum += at
			n += 1
			tip = at.Y + part.Size.Y / 2
			down = if aside then anchors.CFrame.Rotation * Vector3.new(0, -part.Size.Y * ASIDE, part.Size.Z * ASIDE) else down
		end
	end
	local base = tonumber(plot:GetAttribute("BaseLevel")) or 1
	local door = anchors:FindFirstChild("Door")
	if n == 0 and house and LevelRules.IsTower(base) and door and door:IsA("Attachment") then -- o prédio: em cima da portaria, à vista de quem está no portão
		local P = LevelBook.Porch
		return anchors.CFrame * CFrame.new(door.Position.X + P.Perch[1], P.H + LIFT, door.Position.Z + P.Perch[2]), true, true
	end
	local at = if n > 0 then Vector3.new(sum.X / n, tip + LIFT, sum.Z / n) else anchors.CFrame.Position + Vector3.new(0, 12, 0)
	return CFrame.new(at + down) * anchors.CFrame.Rotation, n > 0
end

local function sound(kind: string, looped: boolean): Sound?
	local spec = (C.Sounds :: any)[kind]
	local ours = Config.Sounds[spec[1]]
	local own = type(ours) == "string" and ours ~= ""
	local id = if own then ours else Config.Sounds[spec[2]]
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local s = Instance.new("Sound")
	s.Name = spec[1]
	s.SoundId = id
	s.Looped = looped
	s.PlaybackSpeed = if own then 1 else spec[4]
	s:SetAttribute("Share", if own then 1 else spec[3])
	return s
end

local function quiet(): boolean -- o "Som de fundo" dos Ajustes
	return player:GetAttribute("AmbienceOff") == true
end

-- de onde e em que volume esta pessoa escuta agora (ela pode entrar e sair da casa com o som tocando)
local function place(s: Sound, house: House, share: { [string]: number }, fade: number)
	local role = roleOf(house)
	-- na âncora do terreno, e não na sirene: ela desce e troca de telhado com o som no meio, e o som iria junto
	local parent = if role == "Near" then house.Plot:FindFirstChild("Anchors") or SoundService else SoundService
	if s.Parent ~= parent then
		local at = s.TimePosition
		s.RollOffMaxDistance = Config.Sounds.MaxDistance
		s.Parent = parent
		s:Play()
		s.TimePosition = at -- trocou de lugar no meio: continua de onde estava
	end
	s.Volume = Config.Sounds.Volume * share[role] * (s:GetAttribute("Share") :: number) * (if quiet() then C.Quiet else 1) * fade
end

local function drop(s: Sound?): nil
	if s then
		s:Destroy()
	end
	return nil
end

local function hear(house: House, now: number, dt: number)
	if now < house.Loud then
		house.Tone = drop(house.Tone)
		local horn = house.Horn
		if horn then
			place(horn, house, C.Volume, math.clamp((house.Loud - now) / 0.12, 0, 1)) -- (a sirene de reserva é mais longa que a buzina: corta macio)
		end
		return
	end
	house.Horn = drop(house.Horn)
	local wanted = now < house.Low and house.Plot:GetAttribute("Robber") ~= nil and not quiet()
	local tone = house.Tone
	if not tone then
		if not wanted then
			return
		end
		tone = sound("Low", true)
		house.Tone = tone
		if not tone then
			house.Low = 0
			return
		end
		(tone :: Sound):SetAttribute("Fade", 0)
	end
	local heard = tone :: Sound
	local fade = math.clamp((heard:GetAttribute("Fade") :: number) + (if wanted then dt else -dt) / C.Fade, 0, 1)
	if fade <= 0 and not wanted then
		house.Tone = drop(heard)
		return
	end
	heard:SetAttribute("Fade", fade)
	place(heard, house, C.Low, fade)
end

---------------------------------------------------------------------
-- A sirene no telhado
---------------------------------------------------------------------

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function still(): boolean
	return player:GetAttribute("LessMotion") == true
end

-- as peças, no quadro do cume (x = o cume da casa, +z = a rua): o pé entra no telhado. porch = em cima da portaria: menor e sem as cornetas, que ficariam
-- no ar, fora da beirada
local function build(house: House, frame: CFrame, aside: boolean, porch: boolean?): Rig
	local scale = if porch then LevelBook.Porch.Siren else S.Scale
	local model = Instance.new("Model")
	model.Name = "HomeSiren"
	local pieces: { Piece } = {}
	local function add(name: string, size: Vector3, color: { number }, at: CFrame, shape: Enum.PartType?, glow: number?, horn: number?): BasePart
		local part = FX.Block(model, size * scale, color, shape)
		part.Name = name
		if glow then
			part.Material = Enum.Material.Neon
			part.Transparency = glow
		end
		table.insert(pieces, { Part = part, At = at + at.Position * (scale - 1), Horn = horn })
		return part
	end
	local cylinder, ball = Enum.PartType.Cylinder, Enum.PartType.Ball
	add("Base", Vector3.new(1.9, 3.5, 3.5), S.Dark, CFrame.new(0, -0.5, 0) * UP, cylinder)
	add("Ring", Vector3.new(0.4, 3.9, 3.9), S.Trim, CFrame.new(0, 0.55, 0) * UP, cylinder)
	local lens = add("Lens", Vector3.new(1.6, 2.9, 2.9), S.Glass, CFrame.new(0, 1.5, 0) * UP, cylinder, 0.15)
	add("Dome", Vector3.new(2.9, 2.9, 2.9), S.Glass, CFrame.new(0, 2.3, 0), ball, 0.15)
	local mirror = add("Mirror", Vector3.new(1.8, 1.5, 0.16), S.Glow, CFrame.new(0, 1.75, 0), nil, 0)
	for _, side in if porch then {} else { -1, 1 } do -- as cornetas: a perna no telhado, a pera de borracha e a boca virada para a rua, um pouco aberta para fora
		local horn = CFrame.new(side * 3.05, 1.25, 0) * CFrame.Angles(math.rad(-8), side * math.rad(20), 0)
		add("Leg", Vector3.new(2.4, 0.5, 0.5), S.Dark, CFrame.new(side * 3.05, 0, 0) * UP, cylinder)
		add("Pear", Vector3.new(1.35, 1.35, 1.35), S.Rubber, horn * CFrame.new(0, 0, -1.05), ball, nil, side)
		add("Neck", Vector3.new(1.3, 0.55, 0.55), S.Gold, horn * CFrame.new(0, 0, 0) * ALONG, cylinder, nil, side)
		add("Bell", Vector3.new(0.45, 1.05, 1.05), S.Gold, horn * CFrame.new(0, 0, 0.75) * ALONG, cylinder, nil, side)
		add("Bell", Vector3.new(0.35, 1.55, 1.55), S.Gold, horn * CFrame.new(0, 0, 1.1) * ALONG, cylinder, nil, side)
		add("Lip", Vector3.new(0.25, 2.05, 2.05), S.Lip, horn * CFrame.new(0, 0, 1.36) * ALONG, cylinder, nil, side)
		add("Hole", Vector3.new(0.1, 1.6, 1.6), S.Dark, horn * CFrame.new(0, 0, 1.46) * ALONG, cylinder, nil, side)
	end
	local lights = {}
	if not low() then
		local function lamp(parent: BasePart, spec: { number })
			local light = Instance.new("PointLight")
			light.Color, light.Range, light.Brightness = rgb(S.Red), spec[1], spec[2]
			light.Parent = parent
			table.insert(lights, { Light = light, Power = spec[2] })
		end
		lamp(lens, S.Light)
		local anchors = house.Plot:FindFirstChild("Anchors")
		local door = anchors and anchors:FindFirstChild("Door")
		if door and door:IsA("Attachment") then -- a frente da casa pisca junto
			local spot = FX.Block(model, Vector3.new(0.2, 0.2, 0.2), S.Red)
			spot.Name, spot.Transparency, spot.CFrame = "DoorGlow", 1, door.WorldCFrame * CFrame.new(0, 7, 4)
			lamp(spot, S.Door)
		end
		for _, way in { -1, 1 } do -- os fachos saem da beirada do vidro, e não do meio dele: a cúpula continua vermelha
			local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
			a0.Position, a1.Position = Vector3.new(0, 0, way * GLASS * scale), Vector3.new(0, 0, way * S.Shaft)
			a0.Parent, a1.Parent = mirror, mirror
			local beam = Instance.new("Beam")
			beam.Attachment0, beam.Attachment1 = a0, a1
			beam.Width0, beam.Width1 = 1.6, S.Wide
			beam.Segments, beam.FaceCamera = 1, true
			beam.LightEmission, beam.LightInfluence = 1, 0
			beam.Color = ColorSequence.new(rgb(S.Red))
			beam.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.4), NumberSequenceKeypoint.new(1, 1) })
			beam.Parent = mirror
		end
	end
	model.Parent = FX.Folder()
	return { Model = model, Built = house.Plot:FindFirstChild("Built"), Aside = aside, Frame = frame, Pieces = pieces, Mirror = mirror, Lights = lights, Born = os.clock(), Gone = nil }
end

-- 0 = escondida embaixo do telhado, 1 = no lugar (passa um pouco e volta, como uma mola)
local function height(rig: Rig, now: number): number
	if rig.Gone then
		return 1 - math.clamp((now - rig.Gone) / S.Rise, 0, 1) ^ 2
	end
	local u = math.clamp((now - rig.Born) / S.Rise, 0, 1) - 1
	return if still() then 1 else 1 + 2.7 * u ^ 3 + 1.7 * u ^ 2
end

local function pose(house: House, rig: Rig, now: number)
	local calm = still()
	local lift = height(rig, now)
	local frame = rig.Frame * CFrame.new(0, (lift - 1) * SUNK, 0)
	local loud = now < house.Up - C.After + C.Horn
	for _, piece in rig.Pieces do
		local at = piece.At
		if piece.Part == rig.Mirror then
			at *= CFrame.Angles(0, if calm then 0.6 else (now - rig.Born) * S.Spin * 2 * math.pi, 0)
		elseif piece.Horn and loud and not calm then
			at = CFrame.new(0, math.abs(math.sin(now * 2.6 * math.pi + piece.Horn)) * S.Jump, 0) * at -- cada corneta pula na vez dela
		end
		piece.Part.CFrame = frame * at
	end
	local glow = if calm then 0.6 else 0.5 + 0.5 * math.sin(now * S.Blink * 2 * math.pi)
	for _, lamp in rig.Lights do
		lamp.Light.Brightness = lamp.Power * (0.15 + 0.85 * glow) * math.clamp(lift, 0, 1)
	end
end

local function show(house: House, now: number)
	local wanted = now < house.Up or house.Plot:GetAttribute("Robber") ~= nil
	local rig, crown = house.Rig, crowned(house)
	-- o terreno foi refeito (casa nova): o telhado pode ser outro. Ou a coroa acabou de pousar em cima dela
	if rig and (rig.Built ~= house.Plot:FindFirstChild("Built") or (crown and not rig.Aside)) then
		rig.Model:Destroy()
		house.Rig, rig = nil, nil
	end
	if wanted and (not rig or rig.Gone) then
		if rig then
			rig.Gone, rig.Born = nil, now
		else
			local frame, roof, porch = ridge(house.Plot, crown)
			if frame and roof then
				house.Rig = build(house, frame, crown, porch)
			end
		end
	elseif not wanted and rig and not rig.Gone then
		rig.Gone = now
	end
	rig = house.Rig
	if not rig then
		return
	end
	if rig.Gone and now - rig.Gone >= S.Rise then
		rig.Model:Destroy()
		house.Rig = nil
		return
	end
	pose(house, rig, now)
end

---------------------------------------------------------------------
-- O laço: só roda com alguma casa em alarme
---------------------------------------------------------------------

local function silence(house: House)
	house.Loud, house.Low, house.Up = 0, 0, 0
	house.Horn, house.Tone = drop(house.Horn), drop(house.Tone)
	if house.Rig then
		house.Rig.Model:Destroy()
		house.Rig = nil
	end
end

local function step(dt: number)
	local now = os.clock()
	local busy = false
	for _, house in houses do
		local ok, err = pcall(function()
			show(house, now)
			hear(house, now, dt)
		end)
		if not ok then
			warn("[HomeSiren]", err)
			silence(house) -- um erro cala a casa (nada fica tocando para sempre)
		end
		busy = busy or house.Rig ~= nil or house.Horn ~= nil or house.Tone ~= nil or now < house.Up
	end
	if not busy and running then
		running:Disconnect()
		running = nil
	end
end

local function wake()
	if not running then
		running = RunService.RenderStepped:Connect(step)
	end
end

local function ring(house: House, loud: boolean)
	local now = os.clock()
	house.Low = now + (if loud then C.Horn else 0) + C.Stay
	if loud then
		house.Horn = drop(house.Horn)
		house.Horn = sound("Horn", false)
		house.Loud = now + C.Horn
	end
	wake()
end

function HomeSiren.Ring(index: number, loud: boolean)
	local house = houses[index]
	if house then
		ring(house, loud)
	end
end

function HomeSiren.Hush(index: number)
	local house = houses[index]
	if house then
		house.Loud, house.Low = 0, 0
	end
end

local function watch(plot: Instance)
	local index = tonumber(string.match(plot.Name, "^Plot(%d+)$"))
	if not index or houses[index] then
		return
	end
	local house: House = {
		Plot = plot, Index = index, Horns = tonumber(plot:GetAttribute("Horn")) or 0, Loud = 0, Low = 0, Up = 0, Mine = false, Horn = nil, Tone = nil, Rig = nil,
	}
	houses[index] = house
	local function changed()
		local horns, robber = tonumber(plot:GetAttribute("Horn")) or 0, plot:GetAttribute("Robber")
		local loud = horns > house.Horns
		house.Horns = horns
		house.Mine = roleOf(house) == "Owner"
		if loud then
			house.Up = os.clock() + C.After
		end
		if (loud or robber ~= nil) and not house.Mine then
			ring(house, loud)
		elseif loud or robber ~= nil then
			wake()
		end
	end
	plot:GetAttributeChangedSignal("Horn"):Connect(changed)
	plot:GetAttributeChangedSignal("Robber"):Connect(changed)
	if plot:GetAttribute("Robber") ~= nil then -- chegou no servidor com o roubo no meio
		changed()
	end
end

function HomeSiren.Start()
	if started then
		return
	end
	started = true
	local plots = Workspace:WaitForChild("Plots", 30)
	if not plots then
		return
	end
	for _, plot in plots:GetChildren() do
		watch(plot)
	end
end

return HomeSiren
