--[[
	TrainFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o Expresso Cochilo na tela de cada um. Puro enfeite: quem decide a portada
	e a hora de acordar é o servidor (Game/Train), pelos atributos SlamAt (em cada Porta<n>) e WakeAt (na pasta Trem), com a hora dele.
	  • a PORTA NA CARA: as duas folhas saem da parede, batem no meio com poeira e barulho, e abrem devagar depois; o policial que deu de
	    cara cai com as estrelinhas (o mesmo tombo da casca de banana) e a porta leva o tranco;
	  • ACORDOU: a pálpebra do farol abre e ele acende, apito, baforadas, a touca pula na chaminé, os vagões balançam, as luzes de dentro
	    piscam, o condutor pula do degrau, olha para os lados e cai de novo no sono;
	  • dormindo: a bolha do ronco do condutor enche e murcha e, de vez em quando, sai um "Z" de vapor da chaminé;
	  • quem está dentro: some a casca (Casca_, Vidro_) do carro que fica entre a câmera e a pessoa, e a parede da ponta que tapa a vista. A
	    porta fechada na frente da câmera fica translúcida.
	As contas são do Shared/TrainRules, os números do Config.Train. Servem o modelo do Blender e a versão em blocos: a peça diz de quem é pelo
	começo do nome (Casca, PortaE, Palpebra...). Efeitos com nome no ReplicatedStorage/VFX (TremPorta, TremFumaca, TremApito) ganham dos daqui.
	"Menos movimento": sem balanço, sem bolha e sem "Z". Gráficos leves: também sem luz do farol e com menos fumaça. Longe, nada roda.
	  TrainFX.Start()
	  TrainFX.On(data)   o aviso "TrainSlam" do servidor (pelo ClientMain): { Model, At, Seconds }
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("TrainRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))

local TrainFX = {}

local T = Config.Train
local S, W = T.Slam, T.Wake
local player = Players.LocalPlayer

local SKIP = { Hitbox = true, Anchor = true, Plano = true, Tranca = true }
local LID = 74 -- (graus) o quanto a pálpebra sobe
local NECK = Vector3.new(0.12, 2.6, -0.3) -- o pescoço do condutor, no frame dele
local AXLE = 1.4 -- (studs) o eixo do balanço, abaixo do piso
local HOLE: Rules.Hole = { X = 2.1, Y0 = -0.5, Y1 = 7.4 } -- o vão da porta, com folga
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local PUFF = { Texture = SMOKE, Count = 9, Life = 1.7, Speed = 9, Spread = 16, Size = { 1.6, 5.2 }, Alpha = 0.25, Color = { 244, 240, 232 }, Glow = 0.1, Rise = 5, Drag = 1.6 }
local JET = { Texture = SMOKE, Count = 14, Life = 0.9, Speed = 20, Spread = 10, Size = { 0.5, 2.6 }, Alpha = 0.2, Color = { 255, 255, 255 }, Glow = 0.25, Rise = 3, Drag = 3 }
local DUST = { Texture = SMOKE, Count = 12, Life = 0.6, Speed = 13, Spread = 70, Size = { 0.6, 2.2 }, Alpha = 0.35, Color = { 246, 222, 178 }, Glow = 0.05, Rise = 1, Drag = 4 }
local POP = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 10, Life = 0.4, Speed = 9, Spread = 180, Size = { 0.35, 0 }, Alpha = 0, Color = { 190, 230, 255 }, Glow = 0.6, Rise = -14, Drag = 2 }

type Piece = { part: BasePart, rest: CFrame, label: string, color: Color3, size: Vector3 }
type Group = { models: { Instance }, pieces: { Piece }, known: { [BasePart]: Piece }, stale: boolean, hidden: { [string]: number } }
type Car = { room: BasePart, floor: CFrame, box: Rules.Box, body: Group, lamps: { { light: Light, bright: number } }, rocked: boolean }
type Door = { model: Instance, plane: CFrame, leaves: Group, slamAt: number?, rang: boolean, moved: boolean, bonkAt: number, clear: boolean }

local top: Instance? = nil
local cars: { Car } = {}
local doors: { Door } = {}
local eye: Group, cap: Group, boss: Group
local groups: { Group } = {} -- todos
local eyeAt, smokeAt, whistleAt = CFrame.identity, CFrame.identity, CFrame.identity
local bossAt = CFrame.identity
local beam: SpotLight? = nil
local wakeAt: number? = nil
local rang, puffs, awake = false, 0, false
local nextZ, nextLook = 0, 0
local close, inCar = false, false
local far = math.huge -- (studs) da câmera ao trem
local broken = false

local function flag(name: string): boolean
	return player:GetAttribute(name) == true
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function group(...: Instance?): Group
	local g: Group = { models = {}, pieces = {}, known = setmetatable({}, { __mode = "k" }) :: any, stale = true, hidden = {} }
	for _, model in { ... } do
		if model then
			table.insert(g.models, model)
			for _, signal in { model.DescendantAdded, model.DescendantRemoving } do
				signal:Connect(function()
					g.stale = true -- o modelo do Blender chegou no lugar dos blocos, ou o ModelCull tirou e devolveu
				end)
			end
		end
	end
	table.insert(groups, g)
	return g
end

-- acha as peças de novo, se mudaram. O lugar de descanso (e a cor) de cada uma é o de quando ela apareceu: a que o ModelCull tirou da tela no
-- meio do balanço volta reta e acesa
local function fresh(g: Group)
	if not g.stale then
		return
	end
	g.stale = false
	table.clear(g.pieces)
	for _, model in g.models do
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and not SKIP[d.Name] then
				local piece = g.known[d]
				if piece then
					d.CFrame, d.Color = piece.rest, piece.color
				else
					piece = { part = d, rest = d.CFrame, label = string.match(d.Name, "^(%a+)") or d.Name, color = d.Color, size = d.Size }
					g.known[d] = piece
				end
				table.insert(g.pieces, piece)
				d.LocalTransparencyModifier = g.hidden[piece.label] or 0
			end
		end
	end
end

-- 0 = à vista, 1 = escondida, só nesta tela
local function hide(g: Group, label: string, amount: number)
	if (g.hidden[label] or 0) == amount then
		return
	end
	g.hidden[label] = if amount > 0 then amount else nil
	for _, piece in g.pieces do
		if piece.label == label then
			piece.part.LocalTransparencyModifier = amount
		end
	end
end

local parts: { BasePart }, frames: { CFrame } = {}, {}

-- leva as peças (de um rótulo, ou todas) para `move` * o lugar de descanso
local function pose(g: Group, label: string?, move: CFrame)
	for _, piece in g.pieces do
		if (label == nil or piece.label == label) and piece.part.Parent then
			table.insert(parts, piece.part)
			table.insert(frames, move * piece.rest)
		end
	end
end

local function send()
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(parts)
		table.clear(frames)
	end
end

-- gira em volta de um ponto do mundo
local function around(at: CFrame, turn: CFrame): CFrame
	return at * turn * at:Inverse()
end

local function spot(frame: CFrame, at: Vector3): Rules.Spot
	local p = frame:PointToObjectSpace(at)
	return { X = p.X, Y = p.Y, Z = p.Z }
end

---------------------------------------------------------------------
-- Acordado
---------------------------------------------------------------------

local function sleep()
	awake = false
	for _, car in cars do
		if car.rocked then
			car.rocked = false
			pose(car.body, nil, CFrame.identity)
		end
		for _, lamp in car.lamps do
			lamp.light.Brightness = lamp.bright
		end
		for _, piece in car.body.pieces do
			if piece.label == "Luz" then
				piece.part.Color = piece.color
			end
		end
	end
	pose(eye, nil, CFrame.identity)
	pose(cap, nil, CFrame.identity)
	pose(boss, nil, CFrame.identity)
	hide(boss, "Bolha", 0)
	for _, piece in eye.pieces do
		if piece.label == "Lente" then
			piece.part.Material, piece.part.Color = Enum.Material.SmoothPlastic, piece.color
		end
	end
	if beam then
		beam.Enabled = false
	end
	send()
end

local function lamps(car: Car, k: number, age: number)
	local v = Rules.Lamp(age, k, W)
	for _, lamp in car.lamps do
		lamp.light.Brightness = lamp.bright * v
	end
	for _, piece in car.body.pieces do
		if piece.label == "Luz" then
			piece.part.Color = piece.color:Lerp(Color3.fromRGB(110, 74, 48), 1 - v)
		end
	end
end

local function wakeStep(age: number, near: boolean)
	local low, less = flag("LowGfx"), flag("LessMotion")
	if not awake then
		awake = true
		hide(boss, "Bolha", 1)
		if age < 1 then
			FX.Puff(bossAt * CFrame.new(0.4, 2.8, -2.6), POP) -- a bolha estourou de susto
		end
	end
	if not rang and age < 2 then
		rang = true
		FX.Sound("TremApito", whistleAt.Position)
		if not FX.Template("TremApito", whistleAt, 2) then
			for k = 0, 3 do
				task.delay(k * 0.22, FX.Puff, CFrame.lookAt(whistleAt.Position, whistleAt.Position + Vector3.yAxis), JET, if low then 0.5 else 1)
			end
		end
	end

	-- o farol
	local open = Rules.Eye(age, W)
	pose(eye, "Palpebra", around(eyeAt, CFrame.Angles(math.rad(LID * open), 0, 0)))
	for _, piece in eye.pieces do
		if piece.label == "Lente" then
			local lit = open > 0.05
			piece.part.Material = if lit then Enum.Material.Neon else Enum.Material.SmoothPlastic
			piece.part.Color = if lit then piece.color:Lerp(Color3.fromRGB(255, 226, 140), open) else piece.color
		end
	end
	if beam then
		beam.Enabled = open > 0.05 and not low
		beam.Brightness = W.Beam.Brightness * open
	end

	-- a fumaça, e a touca que pula com cada baforada
	local gap = (W.Time - 1.5) / W.Puffs
	local due = math.floor((age - 0.4) / gap) + 1
	if due > puffs and due <= W.Puffs then
		puffs = due
		if not FX.Template("TremFumaca", smokeAt, 2) then
			FX.Puff(CFrame.lookAt(smokeAt.Position, smokeAt.Position + Vector3.new(0.15, 1, 0.1)), PUFF)
		end
	end
	local beat = math.clamp((age - 0.4) / gap % 1 * 2.4, 0, 1)
	local jump = if less or age < 0.4 or age > W.Time - 1.2 then 0 else 4 * beat * (1 - beat)
	pose(cap, nil, around(smokeAt, CFrame.new(0, 0.9 * jump, 0) * CFrame.Angles(math.rad(9 * jump), 0, math.rad(-6 * jump))))

	-- o condutor: o pulo, a olhada para os dois lados e a cabeça que cai de sono
	local hop = if less then 0 else Rules.Hop(age, W)
	local up = CFrame.new(0, hop, 0)
	local alert = math.clamp(age / 0.2, 0, 1) * (1 - math.clamp((age - 5.5) / 2.5, 0, 1))
	local look = if less then 0 else math.sin(math.clamp(age - 1.6, 0, 4) * 3.1) * 38 * alert
	pose(boss, "Corpo", up)
	pose(boss, "Cabeca", up * around(bossAt * CFrame.new(NECK), CFrame.Angles(math.rad(18 * alert), math.rad(look), math.rad(9 * alert))))
	send()

	-- os vagões
	for k, car in cars do
		lamps(car, k, age)
		if near and not less and not low then
			car.rocked = true
			local at = car.floor * CFrame.new(0, -AXLE, 0)
			pose(car.body, nil, around(at, CFrame.Angles(0, 0, math.rad(Rules.Rock(age, k, W)))))
		end
	end
	send()
end

---------------------------------------------------------------------
-- Dormindo: a bolha do ronco e o "Z"
---------------------------------------------------------------------

local function letterZ(): Model
	local ready = FX.Prop("TremZ")
	if ready then
		return ready
	end
	local model = Instance.new("Model")
	for _, bar in { { 0, 0.8, 1.5, 0 }, { 0, 0, 1.9, 48 }, { 0, -0.8, 1.5, 0 } } do
		local p = FX.Block(model, Vector3.new(bar[3], 0.34, 0.34), { 255, 252, 244 })
		p.CFrame = CFrame.new(bar[1], bar[2], 0) * CFrame.Angles(0, 0, math.rad(bar[4]))
	end
	return model
end

local function snore(now: number, camera: Vector3)
	if now < nextZ then
		return
	end
	nextZ = now + T.Snore.Every[1] + math.random() * (T.Snore.Every[2] - T.Snore.Every[1])
	local from = smokeAt.Position + Vector3.new(0, 4.4, 0)
	if (from - camera).Magnitude > T.Snore.Far or flag("LowGfx") or flag("LessMotion") then
		return
	end
	local z = letterZ()
	z.Parent = FX.Folder()
	local t0 = os.clock()
	local all: { BasePart } = {}
	for _, d in z:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(all, d)
		end
	end
	task.spawn(function()
		while true do
			local t = (os.clock() - t0) / 3.6
			local view = Workspace.CurrentCamera
			if t >= 1 or not view then
				break
			end
			local at = from + Vector3.new(math.sin(t * 5) * 0.8, t * 7, 0)
			z:PivotTo(CFrame.lookAt(at, at - view.CFrame.LookVector * Vector3.new(1, 0, 1)) * CFrame.Angles(0, 0, math.sin(t * 6) * 0.25))
			for _, part in all do
				part.Transparency = math.max(math.clamp(1 - t * 6, 0, 1), math.clamp(t * 2.2 - 1.2, 0, 1))
			end
			RunService.Heartbeat:Wait()
		end
		z:Destroy()
	end)
end

local function bubble(now: number)
	for _, piece in boss.pieces do
		if piece.label == "Bolha" then
			local breath = 0.5 - 0.5 * math.cos(now * 2 * math.pi / 4.2)
			piece.part.Size = piece.size * (0.45 + 0.75 * breath)
		end
	end
end

---------------------------------------------------------------------
-- A porta
---------------------------------------------------------------------

local function doorStep(door: Door, now: number)
	local at = door.slamAt
	local age = if at then now - at else nil
	local shut = Rules.Leaf(age, S)
	if shut <= 0 and not door.moved then
		return
	end
	door.moved = shut > 0
	local push = 0
	local bonk = now - door.bonkAt
	if bonk >= 0 and bonk < 0.35 then
		push = 0.22 * math.sin(bonk * 28) * (1 - bonk / 0.35) -- levou o tranco do policial
	end
	local right, back = door.plane.RightVector * (2.5 * shut), door.plane.LookVector * push
	pose(door.leaves, "PortaE", CFrame.new(right + back))
	pose(door.leaves, "PortaD", CFrame.new(-right + back))
	send()
	if age and age >= S.Close and age < S.Hold and not door.rang then
		door.rang = true
		local center = door.plane.Position
		FX.Sound("TremPorta", center)
		if not FX.Template("TremPorta", door.plane, 1) then
			for _, side in { -1, 1 } do
				FX.Puff(door.plane * CFrame.new(0, -2, side * 0.4) * CFrame.Angles(0, if side > 0 then math.pi else 0, 0), DUST)
			end
		end
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") and (root.Position - center).Magnitude < 24 and not flag("LessMotion") then
			Juice.Shake(0.35, 0.2)
		end
	end
end

function TrainFX.On(data: any)
	if type(data) ~= "table" or typeof(data.At) ~= "Vector3" then
		return
	end
	local at: Vector3 = data.At
	local camera = Workspace.CurrentCamera
	if not camera or (camera.CFrame.Position - at).Magnitude > T.Show.Far then
		return
	end
	local seconds = tonumber(data.Seconds) or S.Fall
	local now = Workspace:GetServerTimeNow()
	for _, door in doors do
		if (door.plane.Position - at).Magnitude < 9 then
			door.bonkAt = now
		end
	end
	FX.Sound("TremTombo", at)
	local model = data.Model
	if typeof(model) == "Instance" and model:IsA("Model") and model:IsDescendantOf(Workspace) then
		BodyAnim.Play(model, "Slip", { seconds = seconds })
		FX.Play("Dizzy", model, { seconds = seconds, body = false })
	end
end

---------------------------------------------------------------------
-- A vista de quem está dentro
---------------------------------------------------------------------

local function clearView()
	for _, car in cars do
		for _, label in { "Casca", "Vidro", "PontaA", "PontaB" } do
			hide(car.body, label, 0)
		end
	end
	for _, door in doors do
		hide(door.leaves, "PortaE", 0)
		hide(door.leaves, "PortaD", 0)
		door.clear = false
	end
end

local function viewStep(camera: Vector3, head: Vector3)
	local inside = false
	for _, car in cars do
		local p, half = car.room.CFrame:PointToObjectSpace(head), car.room.Size / 2
		if math.abs(p.X) <= half.X and math.abs(p.Y) <= half.Y and math.abs(p.Z) <= half.Z then
			inside = true
			break
		end
	end
	if not inside then
		if inCar then
			inCar = false
			clearView()
		end
		return
	end
	inCar = true
	for _, car in cars do
		local from, to = spot(car.floor, camera), spot(car.floor, head)
		local off = if Rules.Blocks(from, to, car.box) then 1 else 0
		hide(car.body, "Casca", off)
		hide(car.body, "Vidro", off)
		hide(car.body, "PontaA", if Rules.EndHides(from, to, -car.box.Z, HOLE) then 1 else 0)
		hide(car.body, "PontaB", if Rules.EndHides(from, to, car.box.Z, HOLE) then 1 else 0)
	end
	for _, door in doors do
		-- fechada, bem na frente da câmera: translúcida, para se ver o policial dar de cara nela
		local foot = door.plane * CFrame.new(0, -4, 0)
		local from, to = spot(foot, camera), spot(foot, head)
		local crosses = (from.Z < 0) ~= (to.Z < 0)
		local amount = if not crosses then 0 elseif Rules.EndHides(from, to, 0, HOLE) then 1 elseif door.moved and door.rang then 0.55 else 0
		if crosses or door.clear then
			door.clear = crosses
			hide(door.leaves, "PortaE", amount)
			hide(door.leaves, "PortaD", amount)
		end
	end
end

---------------------------------------------------------------------
-- O laço
---------------------------------------------------------------------

local function step()
	local camera = Workspace.CurrentCamera
	if not camera or not top then
		return
	end
	local eyePos = camera.CFrame.Position
	local clock = os.clock()
	local now = Workspace:GetServerTimeNow()
	if clock >= nextLook then
		nextLook = clock + 0.25
		local first, last = cars[1].room.Position, cars[#cars].room.Position
		local along = last - first
		local t = math.clamp((eyePos - first):Dot(along) / along:Dot(along), 0, 1)
		far = (first + along * t - eyePos).Magnitude
		close = far <= T.Show.Far
	end
	if not close then
		if awake then
			sleep()
		end
		if inCar then
			inCar = false
			clearView()
		end
		return
	end
	for _, g in groups do
		fresh(g)
	end
	for _, door in doors do
		doorStep(door, now)
	end
	local age = if wakeAt then now - wakeAt else nil
	if age and age >= 0 and age < W.Time then
		wakeStep(age, far <= T.Show.Swing)
	else
		if awake then
			sleep()
		end
		snore(clock, eyePos)
		if not flag("LessMotion") and not flag("LowGfx") and (bossAt.Position - eyePos).Magnitude < T.Show.Swing then
			bubble(clock)
		end
	end
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	if head and head:IsA("BasePart") then
		viewStep(eyePos, head.Position)
	end
end

local function setup(folder: Instance): boolean
	local dots = folder:WaitForChild("Pontos", 20)
	if not dots then
		return false
	end
	local function dot(name: string): CFrame
		local p = dots:FindFirstChild(name)
		return if p and p:IsA("BasePart") then p.CFrame else CFrame.identity
	end
	eyeAt, smokeAt, whistleAt = dot("Olho"), dot("Fumaca"), dot("Apito")
	local rooms = {}
	for _, room in dots:GetChildren() do
		if room:IsA("BasePart") and string.match(room.Name, "^Carro%d+$") then
			table.insert(rooms, room)
		end
	end
	table.sort(rooms, function(a, b)
		return (tonumber(a:GetAttribute("Index")) or 0) < (tonumber(b:GetAttribute("Index")) or 0)
	end)
	if #rooms < 3 then
		return false
	end
	for i, room in rooms do
		local shell = folder:FindFirstChild(if i == 1 then "Loco" else "Vagao" .. (i - 1))
		local core = folder:FindFirstChild("Miolo" .. (i - 1))
		local list = {}
		for _, d in if core then core:GetDescendants() else {} do
			if d:IsA("Light") then
				table.insert(list, { light = d, bright = d.Brightness })
			end
		end
		local floor = room.CFrame * CFrame.new(0, -room.Size.Y / 2, 0)
		local half = tonumber(room:GetAttribute("Half")) or room.Size.Z / 2
		table.insert(cars, {
			room = room, floor = floor, box = { X = room.Size.X / 2 + 0.6, Y0 = -2, Y1 = room.Size.Y + 1.4, Z = half },
			body = group(shell, core), lamps = list, rocked = false,
		})
	end
	for _, model in folder:GetChildren() do
		if string.match(model.Name, "^Porta%d+$") then
			local plane, leaves = model:FindFirstChild("Plano"), model:FindFirstChild("Folhas")
			if plane and plane:IsA("BasePart") and leaves then
				local door: Door = { model = model, plane = plane.CFrame, leaves = group(leaves), slamAt = nil, rang = false, moved = false, bonkAt = -math.huge, clear = false }
				local function read()
					door.slamAt = tonumber(model:GetAttribute("SlamAt"))
					door.rang = false
				end
				model:GetAttributeChangedSignal("SlamAt"):Connect(read)
				read()
				table.insert(doors, door)
			end
		end
	end
	eye, cap, boss = group(folder:FindFirstChild("Farol")), group(folder:FindFirstChild("Touca")), group(folder:FindFirstChild("Tatu"))
	local bossModel = folder:FindFirstChild("Tatu")
	local anchor = bossModel and bossModel:FindFirstChild("Anchor")
	if anchor and anchor:IsA("BasePart") then
		bossAt = anchor.CFrame
	end
	local lens = dots:FindFirstChild("Olho")
	if lens then
		local light = Instance.new("SpotLight")
		light.Name = "Farol"
		light.Face = Enum.NormalId.Front
		light.Range, light.Angle, light.Brightness = W.Beam.Range, W.Beam.Angle, 0
		light.Color = Color3.fromRGB(255, 226, 150)
		light.Shadows = false
		light.Enabled = false
		light.Parent = lens
		beam = light
	end
	local function woke()
		wakeAt = tonumber(folder:GetAttribute("WakeAt"))
		rang, puffs = false, 0
	end
	folder:GetAttributeChangedSignal("WakeAt"):Connect(woke)
	woke()
	return true
end

function TrainFX.Start()
	if top then
		return
	end
	task.spawn(function()
		local folder = Workspace:WaitForChild("Trem", 60)
		if not folder or not setup(folder) then
			return -- mapa sem o trem
		end
		top = folder
		RunService.PreRender:Connect(function()
			if broken then
				return
			end
			local ok, err = pcall(step)
			if not ok then
				broken = true -- um erro avisa uma vez e larga o trem parado e inteiro
				warn("[TrainFX]", err)
				pcall(sleep)
				pcall(clearView)
			end
		end)
	end)
end

return TrainFX
