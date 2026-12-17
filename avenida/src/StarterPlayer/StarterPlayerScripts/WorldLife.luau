--[[
	WorldLife (ModuleScript em StarterPlayer > StarterPlayerScripts): a Vida no mapa, o que se mexe só na tela de cada
	jogador (o servidor não gasta nada). Task 21 (Cidade Neon) põe:
	  • Screens  (a peça Screen do telão): troca a imagem do ImageLabel a cada Config.WorldLife.ScreenEvery s, pelas chaves do
	             atributo ("tela_1,tela_3,...", os IDs do Shared/AssetIds);
	  • Hover    (a âncora do holograma, "<rótulo>:<studs>"): a peça <rótulo> do modelo (o Model que o Swaps monta pelo
	             Pivot_/Axis_) sobe e desce; se a âncora também tem Spin no mesmo rótulo, gira aqui junto (a Task 24, que põe o
	             Spin dos marcos, pula as âncoras com Hover);
	  • Sky      (a âncora do holofote, o ângulo de saída em graus): o feixe (Beam do Attachment Beam da âncora até um ponto
	             lá no alto) e a Cabeca do modelo varrem o céu de um lado para o outro, mais fortes à noite;
	  • Portal   (a cortina entre os pilares do arco da zona): os brilhos (Texture) sobem e a Transparency pulsa; sem colisão;
	             com "gráficos baixos" a cortina fica parada
	  • Steam    (o aro do bueiro): o vapor iluminado subindo (ParticleEmitter);
	  • SkyRoutes (a pasta de rotas): um CarroVoador (ReplicatedStorage.Models3D) em cada rota, voando em laço pelos pontos P1,
	             P2... na velocidade Speed, na cor Color_Body (e o Alpha_ do vidro), sem colisão.
	  • WorldLife.Start()
	Como fica leve:
	  - um laço só (RunService.Heartbeat) para tudo;
	  - cada coisa com um atributo da tabela HANDLERS (e cada rota do céu) vira uma entrada quando aparece (o Workspace
	    inteiro no começo e o DescendantAdded depois), com o ponto e o alcance dela;
	  - a cada quadro só andam as entradas a até o alcance da câmera (Config.WorldLife.Range; as rotas, SkyRoutes.Range); a
	    que se afasta dorme (o vapor, o feixe e o carro somem) e o telão só mexe quando a imagem muda;
	  - "gráficos baixos" (atributo LowGfx do jogador): sem vapor, metade dos feixes e metade dos carros voadores.
	Para pôr um efeito novo (Task 24): uma entrada em HANDLERS com o nome do atributo e as funções add (monta a entrada;
	devolve nil se não der), step (cada quadro, perto da câmera) e, se precisar, sleep (quando se afasta). As contas puras
	ficam no Shared/WorldLifeRules (o Lune testa).
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local R = require(Shared:WaitForChild("WorldLifeRules"))

local WorldLife = {}

local W = Config.WorldLife
local player = Players.LocalPlayer

type Entry = {
	kind: any,
	inst: Instance,
	pos: Vector3,
	range: number,
	index: number,
	awake: boolean,
	[string]: any,
}

local entries: { Entry } = {}
local seen: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local counts: { [string]: number } = {}
local low = false
local localFolder: Folder? = nil

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- a peça fantasma Anchor de uma âncora (o ponto e o giro no chão)
local function ghostOf(model: Instance): BasePart?
	local g = model:FindFirstChild("Anchor")
	return if g and g:IsA("BasePart") then g else nil
end

-- o Model <rótulo> que o Swaps montou no clone (a peça que se mexe), ou nil se o modelo ainda não chegou
local function mover(model: Instance, label: string): Model?
	local clone = model:FindFirstChild("Model3D")
	local found = clone and clone:FindFirstChild(label)
	return if found and found:IsA("Model") then found else nil
end

-- a pasta só da tela (os carros voadores)
local function folder(): Folder
	local f = localFolder
	if f and f.Parent then
		return f
	end
	local created = Instance.new("Folder")
	created.Name = "WorldLife"
	created.Parent = Workspace
	localFolder = created
	return created
end

---------------------------------------------------------------------
-- Os efeitos, por atributo
---------------------------------------------------------------------
local HANDLERS: { [string]: any } = {
	Screens = {
		add = function(inst: Instance)
			local gui = inst:FindFirstChildWhichIsA("SurfaceGui")
			local label = gui and gui:FindFirstChildWhichIsA("ImageLabel")
			local keys = R.List(inst:GetAttribute("Screens"))
			if not (inst:IsA("BasePart") and label and #keys > 0) then
				return nil
			end
			return { pos = inst.Position, label = label, keys = keys, last = -1 }
		end,
		step = function(e: Entry, t: number)
			local i = R.ScreenIndex(t, #e.keys, W.ScreenEvery, e.index)
			if i ~= e.last then
				e.last = i
				local url = AssetIds[e.keys[i]]
				if url then
					e.label.Image = url
				end
			end
		end,
	},
	Hover = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			local label, amp = R.LabelValue(inst:GetAttribute("Hover"))
			if not (inst:IsA("Model") and ghost and label and amp) then
				return nil
			end
			local spinLabel, rpm = R.LabelValue(inst:GetAttribute("Spin"))
			return { pos = ghost.Position, label = label, amp = amp, rpm = if spinLabel == label then rpm or 0 else 0 }
		end,
		step = function(e: Entry, t: number)
			local m = e.part or mover(e.inst, e.label)
			if not m then
				return
			end
			if e.part ~= m then
				e.part, e.base = m, m:GetPivot()
			end
			local up = R.Hover(t, e.amp, W.Hover.Period, e.index)
			m:PivotTo(e.base * CFrame.new(0, up, 0) * CFrame.Angles(0, R.SpinAngle(t, e.rpm), 0))
		end,
	},
	Sky = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			local start = ghost and ghost:FindFirstChild("Beam")
			local phase = inst:GetAttribute("Sky")
			if not (ghost and start and start:IsA("Attachment") and type(phase) == "number") then
				return nil
			end
			local tip = Instance.new("Attachment")
			tip.Name = "BeamTip"
			tip.Position = start.Position + Vector3.new(0, W.Sky.Length, 0)
			tip.Parent = ghost
			local beam = Instance.new("Beam")
			beam.Name = "SkyBeam"
			beam.Attachment0 = start
			beam.Attachment1 = tip
			beam.FaceCamera = true
			beam.Segments = 1
			beam.Width0 = W.Sky.Width[1]
			beam.Width1 = W.Sky.Width[2]
			beam.LightEmission = 1
			beam.LightInfluence = 0
			beam.Color = ColorSequence.new(rgb(W.Sky.Color))
			beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.45),
				NumberSequenceKeypoint.new(0.6, 0.8),
				NumberSequenceKeypoint.new(1, 1),
			})
			beam.Enabled = false
			beam.Parent = ghost
			return { pos = ghost.Position, phase = phase, start = start, tip = tip, beam = beam }
		end,
		step = function(e: Entry, t: number)
			local on = not (low and e.index % W.LowGfx.BeamsEvery ~= 0)
			e.beam.Enabled = on
			if not on then
				return
			end
			local yaw = R.SkyYaw(t, e.phase, W.Sky.Swing, W.Sky.Period)
			local x, y, z = R.SkyDir(yaw, W.Sky.Tilt)
			e.tip.Position = e.start.Position + Vector3.new(x, y, z) * W.Sky.Length
			e.beam.Brightness = W.Sky.Day + (W.Sky.Night - W.Sky.Day) * R.Night(Lighting.ClockTime)
			local head = e.part or mover(e.inst, "Cabeca")
			if head then
				if e.part ~= head then
					e.part, e.base = head, head:GetPivot()
				end
				head:PivotTo(e.base * CFrame.Angles(0, yaw, 0))
			end
		end,
		sleep = function(e: Entry)
			e.beam.Enabled = false
		end,
	},
	Portal = {
		add = function(inst: Instance)
			if not inst:IsA("BasePart") then
				return nil
			end
			local textures = {}
			for _, c in inst:GetChildren() do
				if c:IsA("Texture") then
					table.insert(textures, c)
				end
			end
			return { pos = inst.Position, textures = textures, base = inst.Transparency }
		end,
		step = function(e: Entry, t: number)
			local P = W.Portal
			local part = e.inst :: BasePart
			if low then
				part.Transparency = e.base
				return
			end
			part.Transparency = R.PortalAlpha(t, e.base, P.Amp, P.Period, e.index)
			local up = R.PortalOffset(t, P.Speed, P.Tile)
			for _, tex in e.textures do
				tex.OffsetStudsV = up
			end
		end,
		sleep = function(e: Entry)
			(e.inst :: BasePart).Transparency = e.base
		end,
	},
	Steam = {
		add = function(inst: Instance)
			if not inst:IsA("BasePart") then
				return nil
			end
			local S = W.Steam
			local at = Instance.new("Attachment")
			at.Name = "Steam"
			at.Parent = inst
			at.WorldCFrame = CFrame.new(inst.Position + Vector3.new(0, 0.15, 0))
			local fx = Instance.new("ParticleEmitter")
			fx.Name = "Steam"
			fx.Texture = "rbxasset://textures/particles/smoke_main.dds"
			fx.Rate = S.Rate
			fx.Lifetime = NumberRange.new(S.Life[1], S.Life[2])
			fx.Speed = NumberRange.new(S.Speed[1], S.Speed[2])
			fx.SpreadAngle = Vector2.new(14, 14)
			fx.Acceleration = Vector3.new(0.6, 1.2, 0)
			fx.Drag = 0.6
			fx.Rotation = NumberRange.new(0, 360)
			fx.RotSpeed = NumberRange.new(-25, 25)
			fx.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, S.Size[1]), NumberSequenceKeypoint.new(1, S.Size[2]) })
			fx.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.55),
				NumberSequenceKeypoint.new(0.3, 0.7),
				NumberSequenceKeypoint.new(1, 1),
			})
			fx.Color = ColorSequence.new(rgb(S.Color))
			fx.LightEmission = 0.35
			fx.LightInfluence = 0.6
			fx.Enabled = false
			fx.Parent = at
			return { pos = inst.Position, fx = fx }
		end,
		step = function(e: Entry)
			e.fx.Enabled = not low
		end,
		sleep = function(e: Entry)
			e.fx.Enabled = false
		end,
	},
}

-- as rotas do céu (a pasta SkyRoutes, não um atributo): um carro voador por rota
local ROUTES = {
	add = function(route: Instance)
		local pts = {}
		for _, p in route:GetChildren() do
			local k = tonumber(string.match(p.Name, "^P(%d+)$"))
			if k and p:IsA("BasePart") then
				pts[k] = { p.Position.X, p.Position.Y, p.Position.Z }
			end
		end
		local speed = route:GetAttribute("Speed")
		if #pts < 3 or type(speed) ~= "number" then
			return nil
		end
		local sum = Vector3.zero
		for _, q in pts do
			sum += Vector3.new(q[1], q[2], q[3])
		end
		return { pos = sum / #pts, range = W.SkyRoutes.Range, points = pts, speed = speed, length = R.RouteLength(pts) }
	end,
	step = function(e: Entry, t: number)
		local hidden = low and e.index % W.LowGfx.CarsEvery ~= 0
		local car = e.car
		if not car then
			local models = ReplicatedStorage:FindFirstChild("Models3D")
			local template = models and models:FindFirstChild("CarroVoador")
			if hidden or not (template and template:IsA("Model")) then
				return -- o modelo ainda não chegou (ou o carro está desligado): tenta de novo no próximo quadro
			end
			car = WorldLife.PrepareCar(template, e.inst)
			e.car = car
		end
		if hidden then
			car.Parent = nil
			return
		end
		local x, y, z, tx, ty, tz = R.Route(e.points, t * e.speed + e.length * (e.index - 1) / 4)
		local at = Vector3.new(x, y, z)
		car:PivotTo(CFrame.lookAt(at, at + Vector3.new(tx, ty, tz)))
		car.Parent = folder()
	end,
	sleep = function(e: Entry)
		if e.car then
			e.car.Parent = nil
		end
	end,
}

-- o clone do CarroVoador para uma rota: a origem na peça Pivot (o pé), nada colide, a cor e o vidro pelos atributos
-- Color_<Rótulo> e Alpha_<Rótulo> da rota (como o Swaps faz nas âncoras)
function WorldLife.PrepareCar(template: Model, route: Instance): Model
	local car = template:Clone()
	local pivot = car:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		car.WorldPivot = pivot.CFrame
		pivot:Destroy()
	end
	for _, d in car:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.CastShadow = false
			for key, value in route:GetAttributes() do
				local prefix = string.sub(key, 7) .. "_"
				if string.sub(d.Name, 1, #prefix) == prefix then
					if string.sub(key, 1, 6) == "Color_" and typeof(value) == "Color3" then
						d.Color = value
					elseif string.sub(key, 1, 6) == "Alpha_" and type(value) == "number" then
						d.Transparency = value
					end
				end
			end
		end
	end
	car.Name = "CarroVoador"
	return car
end

---------------------------------------------------------------------
-- Entradas e o laço
---------------------------------------------------------------------
local function register(kind: any, name: string, inst: Instance)
	local ok, entry = pcall(kind.add, inst)
	if not ok then
		warn("[WorldLife] " .. name .. " em " .. inst:GetFullName() .. " falhou:", entry)
		return
	end
	if entry then
		counts[name] = (counts[name] or 0) + 1
		entry.kind, entry.inst, entry.index, entry.awake = kind, inst, counts[name], false
		entry.range = entry.range or W.Range
		table.insert(entries, entry :: any)
	end
end

local function consider(inst: Instance)
	if seen[inst] then
		return
	end
	if inst.Name == "SkyRoutes" and inst:IsA("Folder") then
		seen[inst] = true
		for _, route in inst:GetChildren() do
			register(ROUTES, "SkyRoutes", route)
		end
		return
	end
	for name, kind in HANDLERS do
		if inst:GetAttribute(name) ~= nil then
			seen[inst] = true
			register(kind, name, inst)
		end
	end
end

local started = false
local t0 = 0

local function step()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	local t = os.clock() - t0
	low = player:GetAttribute("LowGfx") == true
	local i = 1
	while i <= #entries do
		local e = entries[i]
		if not e.inst.Parent then
			if e.kind.sleep then
				pcall(e.kind.sleep, e)
			end
			table.remove(entries, i)
			continue
		end
		local d = e.pos - eye
		if R.Near(d.X, d.Y, d.Z, e.range) then
			e.awake = true
			local ok, err = pcall(e.kind.step, e, t)
			if not ok then
				warn("[WorldLife] " .. e.inst:GetFullName() .. " parou:", err)
				table.remove(entries, i)
				continue
			end
		elseif e.awake then
			e.awake = false
			if e.kind.sleep then
				pcall(e.kind.sleep, e)
			end
		end
		i += 1
	end
end

function WorldLife.Start()
	if started then
		return
	end
	started = true
	t0 = os.clock()
	for _, d in Workspace:GetDescendants() do
		consider(d)
	end
	Workspace.DescendantAdded:Connect(consider)
	RunService.Heartbeat:Connect(step)
end

return WorldLife
