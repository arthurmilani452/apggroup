--[[
	StoreFX (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O que se compra na LOJA de Robux, na tela de cada um: as danças (com o objeto de cada uma na mão), os rastros de quem corre e a prova, que só
	a própria pessoa vê. Só enfeite: nada colide, nada pesa e o servidor não muda nada.
	  StoreFX.Start()              - os rastros passam a seguir o atributo RunTrail dos bonecos (as danças entram no BodyClips ao carregar)
	  StoreFX.Dance({ Model, Id }) - dança até andar, pular, sentar, pegar o malote, se esconder ou cair (o Event "Dance" do servidor). Devolve se dançou
	  StoreFX.Try(key) -> stop?    - prova no próprio boneco, só nesta tela: a dança, a fantasia ou o rastro
	  StoreFX.Hold(model, id, pai?) -> stop?  e  StoreFX.Trail(id, pai?)  - o objeto da dança nas mãos e o rastro, também para o boneco dos quadros (Doll)
	Longe não desenha nada. Gráficos baixos: só o rastro da própria pessoa, sem objeto nos outros. "Menos movimento": a dança vira uma pose
	(BodyAnim), a rabiola não balança e o troco cai de vez em quando.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Costume = require(Shared:WaitForChild("Costume"))
local DanceClips = require(Shared:WaitForChild("DanceClips"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StoreFX = {}

for name, clip in DanceClips do -- as danças entram no BodyClips: o BodyAnim e o boneco dos quadros (Doll) as acham pelo nome
	BodyClips.Clips[name] = clip
end

local player = Players.LocalPlayer
local FAR = Config.FX.Escape.Far -- longe disso (studs) nada disto é desenhado
local CROWD = 6 -- no máximo tantos rastros ao mesmo tempo, os mais perto
local RUN = 8 -- studs/s: mais devagar que isso não é corrida

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function rootOf(model: any): BasePart?
	local root = typeof(model) == "Instance" and model:IsA("Model") and model.Parent and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- a altura do chão embaixo dos pés de quem está de pé
local function floorOf(model: Model, root: BasePart): number
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	return root.Position.Y - root.Size.Y / 2 - (if humanoid then humanoid.HipHeight else 2)
end

local function distance(root: BasePart): number
	local camera = Workspace.CurrentCamera
	return if camera then (camera.CFrame.Position - root.Position).Magnitude else 0
end

-- uma forma lisa e solta: "O" bola que estica, "C" cilindro deitado no X, "B" bloco
local function shape(kind: string, hex: string, size: Vector3): BasePart
	local part = Instance.new("Part")
	part.Name = "Enfeite"
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Color, part.Material = Color3.fromHex(hex), Enum.Material.SmoothPlastic
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	if kind == "O" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = part
	elseif kind == "C" then
		part.Shape = Enum.PartType.Cylinder
	end
	part.Size = size
	part.CFrame = CFrame.new(0, -500, 0) -- até alguém pôr no lugar, fora de vista
	return part
end

---------------------------------------------------------------------
-- O objeto de cada dança, entre as duas mãos
---------------------------------------------------------------------
type Prop = { Parts: { BasePart }, Place: (mid: CFrame, wide: number, floor: number) -> () }

local UPRIGHT = CFrame.Angles(0, 0, math.pi / 2)

local PROPS: { [string]: () -> Prop } = {
	-- a britadeira: o punho nas duas mãos e a ponta no chão
	Britadeira = function()
		local bar, body, cap, band, steel = shape("C", "#2B2A33", Vector3.new(2.7, 0.34, 0.34)), shape("C", "#FFC21F", Vector3.new(1.5, 0.95, 0.95)), shape("O", "#FFC21F", Vector3.new(1.05, 0.7, 1.05)),
			shape("C", "#2B2A33", Vector3.new(0.3, 1.04, 1.04)), shape("C", "#AEB6C4", Vector3.new(1, 0.3, 0.3))
		return {
			Parts = { bar, body, cap, band, steel },
			Place = function(mid, _, floor)
				local at = CFrame.new(mid.Position) * CFrame.fromMatrix(Vector3.zero, mid.RightVector, Vector3.yAxis)
				bar.CFrame = at
				cap.CFrame = at * CFrame.new(0, -0.2, 0)
				body.CFrame = at * CFrame.new(0, -0.95, 0) * UPRIGHT
				band.CFrame = at * CFrame.new(0, -1.35, 0) * UPRIGHT
				local long = math.max(0.4, mid.Position.Y - 1.6 - floor)
				steel.Size = Vector3.new(long, 0.3, 0.3)
				steel.CFrame = at * CFrame.new(0, -1.6 - long / 2, 0) * UPRIGHT
			end,
		}
	end,
	-- a sanfona: a caixa de cada mão e o fole que abre e fecha de verdade
	Sanfona = function()
		local left, right = shape("B", "#D7263D", Vector3.new(0.5, 1.5, 1.05)), shape("B", "#D7263D", Vector3.new(0.5, 1.5, 1.05))
		local keys, buttons = shape("B", "#FFF6E2", Vector3.new(0.3, 1.36, 0.3)), shape("B", "#FFC83D", Vector3.new(0.2, 1.1, 0.5))
		local folds: { BasePart } = {}
		for i = 1, 7 do
			folds[i] = shape("B", if i % 2 == 1 then "#2B2A33" else "#FFF0D6", Vector3.new(0.2, if i % 2 == 1 then 1.2 else 1.4, if i % 2 == 1 then 0.78 else 0.96))
		end
		local parts = { left, right, keys, buttons }
		table.move(folds, 1, #folds, #parts + 1, parts)
		return {
			Parts = parts,
			Place = function(mid, wide)
				local half = math.max(0.55, wide / 2 - 0.62) -- por dentro das mãos
				local at = mid * CFrame.new(0, 0, -0.12)
				left.CFrame, right.CFrame = at * CFrame.new(-half, 0, 0), at * CFrame.new(half, 0, 0)
				keys.CFrame, buttons.CFrame = at * CFrame.new(half + 0.1, 0, -0.6), at * CFrame.new(-half - 0.1, 0, -0.42)
				local span = half * 2 - 0.5
				for i, fold in folds do
					fold.Size = Vector3.new(span / #folds * 1.02, fold.Size.Y, fold.Size.Z)
					-- o fole cai no meio, como uma sanfona aberta
					local u = (i - 0.5) / #folds * 2 - 1
					fold.CFrame = at * CFrame.new(u * span / 2, -0.16 * (1 - u * u) * half, 0)
				end
			end,
		}
	end,
	-- a camiseta que sai do balde e vai para o varal, com os dois pregadores
	Varal = function()
		local body, sleeveL, sleeveR = shape("B", "#FF5C8A", Vector3.new(1.7, 1.8, 0.14)), shape("B", "#FF5C8A", Vector3.new(0.75, 0.62, 0.13)), shape("B", "#FF5C8A", Vector3.new(0.75, 0.62, 0.13))
		local print_, pegL, pegR = shape("O", "#FFE24A", Vector3.new(0.8, 0.8, 0.2)), shape("B", "#2E7AEC", Vector3.new(0.14, 0.42, 0.22)), shape("B", "#2E7AEC", Vector3.new(0.14, 0.42, 0.22))
		return {
			Parts = { body, sleeveL, sleeveR, print_, pegL, pegR },
			Place = function(mid, wide)
				local flat = Vector3.new(mid.RightVector.X, 0, mid.RightVector.Z)
				local at = CFrame.new(mid.Position) * CFrame.fromMatrix(Vector3.zero, if flat.Magnitude > 0.05 then flat.Unit else Vector3.xAxis, Vector3.yAxis) * CFrame.new(0, -0.15, 0)
				local w = math.clamp(wide - 1.7, 0.9, 1.9) -- mãos juntas: amassada; mãos abertas: esticada
				body.Size = Vector3.new(w, 1.8, 0.14)
				body.CFrame = at * CFrame.new(0, -0.9, 0)
				sleeveL.CFrame, sleeveR.CFrame = at * CFrame.new(-w / 2 - 0.18, -0.4, 0) * CFrame.Angles(0, 0, math.rad(34)), at * CFrame.new(w / 2 + 0.18, -0.4, 0) * CFrame.Angles(0, 0, math.rad(-34))
				print_.CFrame = at * CFrame.new(0, -0.95, 0)
				pegL.CFrame, pegR.CFrame = at * CFrame.new(-w / 2 + 0.2, 0.02, 0), at * CFrame.new(w / 2 - 0.2, 0.02, 0)
			end,
		}
	end,
}

-- põe o objeto nas mãos a cada quadro; devolve quem tira
function StoreFX.Hold(model: Model, id: string, parent: Instance?): (() -> ())?
	local make = PROPS[id]
	local left, right = model:FindFirstChild("LeftHand") or model:FindFirstChild("Left Arm"), model:FindFirstChild("RightHand") or model:FindFirstChild("Right Arm")
	local root = rootOf(model)
	if not make or not root or not (left and left:IsA("BasePart") and right and right:IsA("BasePart")) then
		return nil
	end
	local prop = make()
	local box = Instance.new("Model")
	box.Name = "Danca" .. id
	for _, part in prop.Parts do
		part.Parent = box
	end
	box.Parent = parent or FX.Folder()
	local function grip(part: BasePart): Vector3 -- a palma: no boneco antigo, a ponta do braço
		return if part.Size.Y > 1.5 then (part.CFrame * CFrame.new(0, -part.Size.Y * 0.42, 0)).Position else part.Position
	end
	local conn = RunService.PreRender:Connect(function()
		local a, b = grip(left :: BasePart), grip(right :: BasePart)
		local across = b - a
		if across.Magnitude < 0.05 then
			return
		end
		local x = across.Unit
		local back = -(root :: BasePart).CFrame.LookVector
		local up = back:Cross(x)
		local mid = CFrame.fromMatrix((a + b) / 2, x, if up.Magnitude > 0.05 then up.Unit else Vector3.yAxis)
		prop.Place(mid, across.Magnitude, floorOf(model, root :: BasePart))
	end)
	return function()
		conn:Disconnect()
		box:Destroy()
	end
end

---------------------------------------------------------------------
-- As danças
---------------------------------------------------------------------
local dancing: { [Model]: () -> () } = {} -- boneco -> quem para

-- o que tira a pessoa da dança na hora
local STOPS = { "Knocked", "Carrying", "Hidden", "Skate", "Zipline", "Wheel", "Parasol" }

function StoreFX.Dance(data: any): boolean
	local model, id = type(data) == "table" and data.Model, type(data) == "table" and data.Id
	local root = rootOf(model)
	local humanoid = root and model:FindFirstChildOfClass("Humanoid")
	if type(id) ~= "string" or not root or not humanoid or distance(root) > FAR then
		return false
	end
	if dancing[model] then
		dancing[model]()
	end
	local stop = BodyAnim.Play(model, "Dance_" .. id)
	if not stop then
		return false
	end
	local mine = model == player.Character
	local drop = if not mine and lowGfx() then nil else StoreFX.Hold(model, id)
	local conns: { RBXScriptConnection } = {}
	local function finish()
		if not dancing[model] or dancing[model] ~= finish then
			return
		end
		dancing[model] = nil
		for _, conn in conns do
			conn:Disconnect()
		end
		stop()
		if drop then
			drop()
		end
	end
	dancing[model] = finish
	table.insert(conns, humanoid:GetPropertyChangedSignal("MoveDirection"):Connect(function()
		if humanoid.MoveDirection.Magnitude > 0.1 then
			finish()
		end
	end))
	table.insert(conns, humanoid.StateChanged:Connect(function(_, state)
		if state == Enum.HumanoidStateType.Jumping or state == Enum.HumanoidStateType.Seated or state == Enum.HumanoidStateType.Dead or state == Enum.HumanoidStateType.Freefall then
			finish()
		end
	end))
	for _, name in STOPS do
		table.insert(conns, model:GetAttributeChangedSignal(name):Connect(function()
			local value = model:GetAttribute(name)
			if value and value ~= 0 then
				finish()
			end
		end))
	end
	table.insert(conns, model.AncestryChanged:Connect(function()
		if not model.Parent then
			finish()
		end
	end))
	return true
end

-- quem está dançando para agora
function StoreFX.Rest(model: Model?)
	local stop = model and dancing[model]
	if stop then
		stop()
	end
end

---------------------------------------------------------------------
-- Os rastros de quem corre
---------------------------------------------------------------------
-- Step: onde está o corpo, a velocidade dele, a altura do chão, se corre e o tempo que passou; devolve se ainda há o que mostrar
export type Trail = { Step: (at: CFrame, v: Vector3, floor: number, running: boolean, dt: number) -> boolean, Destroy: () -> () }

local BOWS = { "#FF4B4B", "#FFD23F", "#2FA8FF", "#4CD964", "#FF7AC8", "#FFFAF0" }

-- a rabiola: uma linha com laços de pano que vem atrás balançando
local function rabiola(parent: Instance): Trail
	local COUNT, GAP = 6, 1.15
	local box = Instance.new("Model")
	box.Name = "Rabiola"
	local at: { Vector3 }, bows: { { BasePart } }, strings: { BasePart } = {}, {}, {}
	for i = 1, COUNT do
		local hex, k = BOWS[(i - 1) % #BOWS + 1], 1.12 - i * 0.07
		bows[i] = { shape("O", hex, Vector3.new(0.86, 0.46, 0.24) * k), shape("O", hex, Vector3.new(0.86, 0.46, 0.24) * k), shape("O", "#FFFAF0", Vector3.new(0.26, 0.26, 0.26) * k) }
		strings[i] = shape("C", "#FFFAF0", Vector3.new(GAP, 0.07, 0.07))
		for _, part in bows[i] do
			part.Parent = box
		end
		strings[i].Parent = box
	end
	box.Parent = parent
	local grown, clock = 0, 0
	return {
		Step = function(root, _, floor, running, dt)
			local calm = UI.lessMotion()
			clock += dt
			grown = math.clamp(grown + (if running then dt / 0.3 else -dt / 0.5), 0, 1)
			local from = (root * CFrame.new(0, -0.55, 0.75)).Position
			local side = root.RightVector
			local last = from
			for i = 1, COUNT do
				local now = at[i] or from + root.LookVector * -i * GAP
				now -= Vector3.yAxis * dt * 2.4 -- a ponta vai caindo, até o chão
				local pull = now - last
				local dir = if pull.Magnitude > 0.01 then pull.Unit else -root.LookVector
				now = last + dir * GAP
				now = Vector3.new(now.X, math.max(now.Y, floor + 0.35), now.Z)
				at[i] = now
				local wave = if calm then 0 else i / COUNT
				local p = now + side * math.sin(clock * 11 - i * 0.95) * 0.5 * wave + Vector3.yAxis * math.cos(clock * 9 - i * 0.8) * 0.28 * wave
				local before = if i == 1 then from else strings[i - 1]:GetAttribute("End")
				local span = p - before
				local frame = CFrame.lookAt(p, p + (if span.Magnitude > 0.01 then span else dir))
				local show = 1 - math.clamp(grown * COUNT - (i - 1), 0, 1)
				local flap = math.rad(24 + (if calm then 0 else 14 * math.sin(clock * 16 + i)))
				for j, wing in { -1, 1 } do
					bows[i][j].CFrame = frame * CFrame.Angles(0, 0, wing * flap) * CFrame.new(wing * 0.42, 0, 0)
					bows[i][j].Transparency = show
				end
				bows[i][3].CFrame, bows[i][3].Transparency = frame, show
				strings[i].Size = Vector3.new(math.max(0.05, span.Magnitude), 0.07, 0.07)
				strings[i].CFrame = CFrame.lookAt((p + before) / 2, p) * CFrame.Angles(0, math.pi / 2, 0)
				strings[i].Transparency = show
				strings[i]:SetAttribute("End", p)
				last = now
			end
			return running or grown > 0
		end,
		Destroy = function()
			box:Destroy()
		end,
	}
end

-- o troco: moeda e nota pulando do bolso
local function troco(parent: Instance): Trail
	local POOL, EVERY, LIFE = 9, 0.11, 0.95
	local box = Instance.new("Model")
	box.Name = "Troco"
	type Bit = { Part: BasePart, Size: Vector3, At: Vector3, V: Vector3, Turn: Vector3, Spin: Vector3, Age: number }
	local bits: { Bit } = {}
	for i = 1, POOL do
		local coin = i % 3 ~= 0
		local part = if coin then shape("C", "#FFC83D", Vector3.new(0.12, 0.62, 0.62)) else shape("B", "#46C66B", Vector3.new(0.95, 0.06, 0.5))
		if coin then
			part.Reflectance = 0.12
		end
		part.Transparency = 1
		part.Parent = box
		bits[i] = { Part = part, Size = part.Size, At = Vector3.zero, V = Vector3.zero, Turn = Vector3.zero, Spin = Vector3.zero, Age = LIFE }
	end
	box.Parent = parent
	local due, nextOne = 0, 1
	return {
		Step = function(root, v, floor, running, dt)
			due -= dt
			if running and due <= 0 then
				due = if UI.lessMotion() then EVERY * 5 else EVERY
				local bit = bits[nextOne]
				nextOne = nextOne % POOL + 1
				local side = if math.random() < 0.5 then -1 else 1
				bit.At = (root * CFrame.new(side * 0.85, -0.9, 0.45)).Position
				bit.V = v * Vector3.new(0.55, 0, 0.55) + root.RightVector * side * (2 + math.random() * 4) + Vector3.yAxis * (13 + math.random() * 7)
				bit.Spin = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 22
				bit.Age = 0
				bit.Part.Transparency = 0
			end
			local alive = false
			for _, bit in bits do
				if bit.Age >= LIFE then
					continue
				end
				alive = true
				bit.Age += dt
				bit.V -= Vector3.yAxis * 62 * dt
				bit.At += bit.V * dt
				if bit.At.Y < floor + 0.1 then
					bit.At = Vector3.new(bit.At.X, floor + 0.1, bit.At.Z)
					bit.V = Vector3.new(bit.V.X * 0.4, math.abs(bit.V.Y) * 0.42, bit.V.Z * 0.4)
				end
				bit.Turn += bit.Spin * dt
				bit.Part.CFrame = CFrame.new(bit.At) * CFrame.Angles(bit.Turn.X, bit.Turn.Y, bit.Turn.Z)
				local left = LIFE - bit.Age
				bit.Part.Size = bit.Size * math.clamp(left / 0.25, 0.05, 1)
				bit.Part.Transparency = if left <= 0 then 1 else 0
			end
			return running or alive
		end,
		Destroy = function()
			box:Destroy()
		end,
	}
end

local TRAILS: { [string]: (Instance) -> Trail } = { Rabiola = rabiola, Troco = troco }

function StoreFX.Trail(id: string, parent: Instance?): Trail?
	local make = TRAILS[id]
	return if make then make(parent or FX.Folder()) else nil
end

type Runner = { Id: string, Trail: Trail }
local runners: { [Model]: Runner } = {}
local tryingTrail: string? = nil -- o rastro em prova, só no próprio boneco

local function drop(model: Model)
	local runner = runners[model]
	if runner then
		runners[model] = nil
		runner.Trail.Destroy()
	end
end

local function running(model: Model, root: BasePart): boolean
	local v = root.AssemblyLinearVelocity
	return Vector3.new(v.X, 0, v.Z).Magnitude > RUN and model:GetAttribute("Hidden") ~= true and model:GetAttribute("Knocked") ~= true and model:GetAttribute("Skate") ~= true
end

local function trails(dt: number)
	dt = math.min(dt, 0.1)
	local near: { any } = {}
	for _, who in Players:GetPlayers() do
		local model = who.Character
		local root = rootOf(model)
		local own = who == player
		local id = if own and tryingTrail then tryingTrail elseif model then model:GetAttribute("RunTrail") else nil
		if model and root and type(id) == "string" and TRAILS[id] and (own or not lowGfx()) then
			local far = distance(root)
			if far <= FAR then
				table.insert(near, { Model = model, Root = root, Id = id, Far = if own then -1 else far })
			end
		end
	end
	table.sort(near, function(a, b)
		return a.Far < b.Far
	end)
	local seen: { [Model]: boolean } = {}
	for i, it in near do
		if i > CROWD then
			break
		end
		seen[it.Model] = true
		local on = running(it.Model, it.Root)
		local runner = runners[it.Model]
		if runner and runner.Id ~= it.Id then
			drop(it.Model)
			runner = nil :: any
		end
		if not runner and on then
			runner = { Id = it.Id, Trail = TRAILS[it.Id](FX.Folder()) }
			runners[it.Model] = runner
		end
		local root: BasePart = it.Root
		if runner and not runner.Trail.Step(root.CFrame, root.AssemblyLinearVelocity, floorOf(it.Model, root), on, dt) then
			drop(it.Model) -- parou e sumiu: a próxima corrida começa do zero
		end
	end
	for model in runners do
		if not seen[model] then
			drop(model)
		end
	end
end

---------------------------------------------------------------------
-- A prova: só nesta tela
---------------------------------------------------------------------
function StoreFX.Try(key: string): (() -> ())?
	local item = Config.Store.Items[key]
	local model = player.Character
	local kind = item and item.Type
	if not model or not rootOf(model) then
		return nil
	end
	if kind == "Dance" then
		if not StoreFX.Dance({ Model = model, Id = key }) then
			return nil
		end
		return function()
			StoreFX.Rest(model)
		end
	elseif kind == "Outfit" then
		Costume.Wear(model, key, true)
		return function()
			if model.Parent then
				Costume.Wear(model, nil, true)
			end
		end
	elseif kind == "Trail" then
		tryingTrail = key
		return function()
			if tryingTrail == key then
				tryingTrail = nil
			end
		end
	end
	return nil
end

function StoreFX.Start()
	RunService.PreRender:Connect(trails)
end

return StoreFX
