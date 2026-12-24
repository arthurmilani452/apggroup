--[[
	ClimaFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o clima maluco na tela de cada um (Config.Clima). O servidor (Game/Clima) diz o que
	é e quando, pelos atributos Clima, ClimaAt e ClimaNext do Workspace; aqui só se desenha:
	  • Apagao: a noite cai em segundos e a rua apaga por quarteirões, de longe até perto (neon, letreiro, poste, luz das lojas). Uma vela enfiada
	    numa garrafa acende na porta de cada loja, e cada ladrão liga a lanterna do celular. No fim alguém sopra as velas e a luz volta em onda;
	  • Pastel: a fumaça da fritura sai do telhado da Pastelaria, cobre a rua inteira, e o tacho ainda cospe uns pastéis queimados na avenida;
	  • Dinheiro: o helicóptero passa na frente de cada um com o saco rasgado, soltando nota. As que dá para pegar são as do NoteRain.
	  ClimaFX.Start()
	  ClimaFX.Eta(): number?        quanto falta para o próximo, só no último minuto (o relógio das lojas, no Hud, mostra)
	  ClimaFX.Now(): { [string]: any }   o que está de pé agora (a conferência ao vivo usa)
	No fim tudo volta ao que era: cada luz guarda como estava, e a que alguém mexeu no meio fica como esse alguém deixou. Quem ainda está na lição
	não vê nada disto. Gráficos leves: só a própria lanterna, vela sem luz em volta, menos fumaça e menos nota. Menos movimento: nada pisca, balança
	ou voa. Modelos: art/blender/Clima.py; sem eles, peças simples.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local ClimaRules = require(Shared:WaitForChild("ClimaRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local NightLights = require(script.Parent:WaitForChild("NightLights"))
local WorldLife = require(script.Parent:WaitForChild("WorldLife"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local ClimaFX = {}

local C = Config.Clima
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local BLOWN = { Texture = SMOKE, Count = 5, Life = 1.1, Speed = 3, Spread = 16, Size = { 0.4, 1.6 }, Alpha = 0.45, Color = { 220, 224, 236 }, Glow = 0, Rise = 3, Drag = 1 }
local player = Players.LocalPlayer

type Show = { Start: (late: boolean) -> (), Step: (dt: number, now: number) -> (), Stop: () -> () }
local on: string? = nil -- o que esta tela está mostrando
local folder: Folder? = nil

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function calm(): boolean
	return player:GetAttribute("LessMotion") == true
end

local function learning(): boolean
	local step = player:GetAttribute("Tutorial")
	return type(step) == "number" and step <= Config.Tutorial.Steps
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function smooth(p: number): number
	return p * p * (3 - 2 * p)
end

-- vai um pouco além de 1 e volta
local function back(p: number): number
	local q = p - 1
	return 1 + 2.7 * q * q * q + 1.7 * q * q
end

local function place(): Folder
	local f = folder
	if not (f and f.Parent) then
		f = Instance.new("Folder")
		f.Name = "AvenidaClima"
		f.Parent = Workspace
		folder = f
	end
	return f :: Folder
end

local function rootOf(who: Player): BasePart?
	local root = who.Character and who.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function eye(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function ghost(size: Vector3): Part
	local part = Instance.new("Part")
	part.Name = "Fumaca"
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Transparency = 1
	part.Size = size
	part.Parent = place()
	return part
end

-- as peças de um modelo de blocos (o que aparece enquanto o do Blender não foi enviado), com a origem em 0
local function blocks(name: string, list: { any }): Model
	local model = Instance.new("Model")
	model.Name = name
	for _, b in list do
		local part = FX.Block(model, Vector3.new(b.Size[1], b.Size[2], b.Size[3]), b.Color, b.Shape)
		part.Name = b.Name or "Bloco"
		part.CFrame = CFrame.new(b.At[1], b.At[2], b.At[3]) * CFrame.Angles(0, 0, math.rad(b.Roll or 0))
		if b.Neon then
			part.Material = Enum.Material.Neon
		end
	end
	model.WorldPivot = CFrame.identity
	return model
end

---------------------------------------------------------------------
-- APAGÃO
---------------------------------------------------------------------
local A = C.Apagao

-- uma coisa ligada na tomada: a peça de neon, a luz ou o letreiro que brilha sozinho
type Plug = { inst: Instance, at: Vector3, color: Color3?, dark: Color3?, glow: number?, off: boolean }
local plugs: { Plug } = {}
local blinkers: { Instance } = {} -- o que pisca (WorldLife): só dá para ver o que é neon nele depois que ele para, aceso
local surveyed = 0 -- a vistoria de qual apagão já foi feita (o ClimaAt dele)
local survey = 0 -- o número da vistoria: começou outra, a de antes para
local wave: { From: number, Time: number, Lit: boolean, Done: number }? = nil

local function place3(inst: Instance): Vector3
	local part = if inst:IsA("BasePart") then inst else inst:FindFirstAncestorWhichIsA("BasePart")
	return if part then part.Position else Vector3.zero
end

-- lava não apaga, e o anel do pedestal é da raridade do item (o Loot cuida dele)
local function natural(name: string): boolean
	return string.find(name, "Lava") ~= nil or string.find(name, "Poca") ~= nil or string.find(name, "^Pedestal") ~= nil or name == "Ring"
end

local function look(inst: Instance)
	if inst:IsA("BasePart") then
		if inst.Material == Enum.Material.Neon and inst.Transparency < 1 and not natural(inst.Name) and not NightLights.Owns(inst) then
			table.insert(plugs, { inst = inst, at = inst.Position, color = inst.Color, off = false })
		end
	elseif inst:IsA("Light") then
		if inst.Enabled and not NightLights.Owns(inst) then
			table.insert(plugs, { inst = inst, at = place3(inst), off = false })
		end
	elseif inst:IsA("SurfaceGui") then
		if inst.LightInfluence < 1 then
			table.insert(plugs, { inst = inst, at = place3(inst), glow = inst.LightInfluence, off = false })
		end
	end
end

local function walk(inst: Instance, breathe: () -> boolean, inside: boolean?): boolean
	if A.Keep[inst.Name] or inst:GetAttribute("Siren") ~= nil then
		return true
	elseif not inside and (inst:GetAttribute("Blink") ~= nil or inst:GetAttribute("Traffic") ~= nil) then
		table.insert(blinkers, inst)
		return true
	end
	look(inst)
	if not breathe() then
		return false
	end
	for _, child in inst:GetChildren() do
		if not walk(child, breathe, inside) then
			return false
		end
	end
	return true
end

-- acha tudo que apaga. Durante o aviso anda aos poucos (slow), para o celular nem sentir
local function surveyStreet(start: number, slow: boolean)
	survey += 1
	local mine = survey
	surveyed = start
	table.clear(plugs)
	table.clear(blinkers)
	local since = os.clock()
	local function breathe(): boolean
		if slow and os.clock() - since > 0.0015 then
			task.wait()
			since = os.clock()
		end
		return mine == survey
	end
	for _, name in A.Folders do
		local root = Workspace:FindFirstChild(name)
		if root and not walk(root, breathe) then
			return
		end
	end
end

local function switch(plug: Plug, lit: boolean)
	local inst = plug.inst :: any
	if plug.off ~= lit then
		return
	end
	plug.off = not lit
	if plug.color then
		if not lit then
			inst.Material = Enum.Material.SmoothPlastic
			inst.Color = plug.color:Lerp(Color3.fromRGB(20, 22, 34), A.Dead)
			plug.dark = inst.Color
		elseif inst.Material == Enum.Material.SmoothPlastic and inst.Color == plug.dark then
			inst.Material = Enum.Material.Neon
			inst.Color = plug.color
		end
	elseif plug.glow then
		if not lit then
			inst.LightInfluence = 1
		elseif inst.LightInfluence == 1 then
			inst.LightInfluence = plug.glow
		end
	else
		inst.Enabled = lit
	end
end

-- a rua apaga (ou acende) de longe para perto, um quarteirão por vez
local function startWave(lit: boolean, seconds: number)
	local from = eye()
	table.sort(plugs, function(a, b)
		return (a.at - from).Magnitude > (b.at - from).Magnitude
	end)
	wave = { From = os.clock(), Time = seconds, Lit = lit, Done = 0 }
end

local function runWave(all: boolean?)
	local w = wave
	if not w then
		return
	end
	local step = if all or w.Time <= 0 then A.Steps else math.min(A.Steps, 1 + math.floor((os.clock() - w.From) / w.Time * A.Steps))
	if step > w.Done then
		local first, last = math.floor(#plugs * w.Done / A.Steps) + 1, math.floor(#plugs * step / A.Steps)
		for i = first, last do
			switch(plugs[i], w.Lit)
		end
		if not all then
			FX.Sound("Pistons", nil, 0.12 + 0.3 * step / A.Steps, if w.Lit then 1.2 + 0.05 * step else 0.8 - 0.05 * step) -- a chave caindo, cada vez mais perto
		end
		if w.Done < A.Steps // 2 and step >= A.Steps // 2 then
			NightLights.Dark(not w.Lit) -- os postes e as janelas vão no meio da onda
		end
		w.Done = step
	end
	if step >= A.Steps then
		NightLights.Dark(not w.Lit)
		wave = nil
		if w.Lit then
			WorldLife.Out = false
			table.clear(plugs)
		end
	end
end

type Flame = { part: BasePart, rel: CFrame, size: Vector3 }
type Candle = { model: Model, root: CFrame, flames: { Flame }, light: PointLight?, born: number, seed: number }
local candles: { [number]: Candle } = {}

local function candleModel(): Model
	local K = A.Candle
	return FX.Made(K.Model) or blocks(K.Model, {
		{ Size = { 0.3, 2.4, 2.4 }, At = { 0, 0.15, 0 }, Roll = 90, Color = { 250, 250, 255 }, Shape = Enum.PartType.Cylinder },
		{ Size = { 1.5, 1.5, 1.5 }, At = { 0, 0.95, 0 }, Color = { 46, 150, 84 }, Shape = Enum.PartType.Ball },
		{ Size = { 1.3, 0.66, 0.66 }, At = { 0, 1.9, 0 }, Roll = 90, Color = { 46, 150, 84 }, Shape = Enum.PartType.Cylinder },
		{ Size = { 1.3, 0.54, 0.54 }, At = { 0, 3, 0 }, Roll = 90, Color = { 255, 246, 222 }, Shape = Enum.PartType.Cylinder },
		{ Size = { 0.6, 0.6, 0.6 }, At = { 0, 3.95, 0 }, Color = { 255, 146, 26 }, Shape = Enum.PartType.Ball, Name = "Chama", Neon = true },
	})
end

local function lightCandle(i: number)
	local K = A.Candle
	local spot = A.Candles[i]
	local model = candleModel()
	local root = CFrame.new(spot[1], K.Floor, spot[2]) * CFrame.Angles(0, i * 2.1, 0)
	model:PivotTo(root)
	local flames: { Flame } = {}
	local light: PointLight? = nil
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and (string.find(d.Name, "Chama") or string.find(d.Name, "Miolo")) then
			table.insert(flames, { part = d, rel = root:ToObjectSpace(d.CFrame), size = d.Size })
			if not light and not low() then
				local made = Instance.new("PointLight")
				made.Color, made.Range, made.Brightness, made.Shadows = rgb(K.Color), K.Range, 0, false
				made.Parent = d
				light = made
			end
		end
	end
	model.Parent = place()
	candles[i] = { model = model, root = root, flames = flames, light = light, born = os.clock(), seed = i * 1.7 }
end

local function stepCandles(now: number)
	local K = A.Candle
	local at = eye()
	for i, spot in A.Candles do
		local near = (Vector3.new(spot[1], at.Y, spot[2]) - at).Magnitude < K.Near
		local c = candles[i]
		if not c then
			if near then
				lightCandle(i)
			end
			continue
		elseif not near then
			c.model:Destroy()
			candles[i] = nil
			continue
		end
		local age = now - c.born
		local still = calm()
		local size = if still or age >= K.Pop then 1 else math.max(back(age / K.Pop), 0.05)
		if math.abs(c.model:GetScale() - size) > 1e-3 then
			c.model:ScaleTo(size)
		end
		if size == 1 then
			-- a chama: incha, encolhe e deita um pouco, sempre a partir do pavio
			local puff = if still then 1 else 1 + 0.12 * math.sin(now * 9.7 + c.seed) + 0.08 * math.sin(now * 17.3 + c.seed * 2)
			local lean = if still then 0 else 0.1 * math.sin(now * 2.3 + c.seed)
			local foot = CFrame.new(0, K.Flame, 0)
			for _, f in c.flames do
				f.part.Size = f.size * puff
				f.part.CFrame = c.root * foot * CFrame.Angles(lean, 0, lean * 0.7) * (foot:Inverse() * f.rel - (foot:Inverse() * f.rel).Position * (1 - puff))
			end
			if c.light then
				c.light.Brightness = K.Brightness * puff
			end
		end
	end
end

type Torch = { beam: Attachment, tip: Attachment, phone: Model?, hand: BasePart? }
local torches: { [Player]: Torch } = {}
local torchTurn = 0

local function dropTorch(who: Player)
	local t = torches[who]
	if t then
		torches[who] = nil
		t.beam:Destroy()
		t.tip:Destroy()
		if t.phone then
			t.phone:Destroy()
		end
	end
end

local function giveTorch(who: Player, root: BasePart)
	local K = A.Torch
	local character = root.Parent :: Instance
	local beam = Instance.new("Attachment")
	beam.Name = "LanternaCelular"
	beam.CFrame = CFrame.new(-0.9, 0.3, -1) * CFrame.Angles(math.rad(-7), 0, 0)
	local spot = Instance.new("SpotLight")
	spot.Face, spot.Range, spot.Angle, spot.Brightness, spot.Color, spot.Shadows = Enum.NormalId.Front, K.Range, K.Angle, K.Brightness, rgb(K.Color), false
	spot.Parent = beam
	if who == player then
		local around = Instance.new("PointLight") -- um claro em volta de si mesmo, para ninguém sumir no escuro
		around.Range, around.Brightness, around.Color, around.Shadows = K.Own, 1, rgb(K.Color), false
		around.Parent = beam
	end
	-- o facho que se vê no ar: fino na lente, largo e sumindo na ponta
	local tip = Instance.new("Attachment")
	tip.Name = "LanternaPonta"
	tip.CFrame = beam.CFrame * CFrame.new(0, 0, -K.Shaft.Long)
	local shaft = Instance.new("Beam")
	shaft.Attachment0, shaft.Attachment1 = beam, tip
	shaft.Width0, shaft.Width1, shaft.Segments, shaft.FaceCamera = 0.25, K.Shaft.Wide, 1, true
	shaft.Color, shaft.LightEmission, shaft.LightInfluence = ColorSequence.new(rgb(K.Color)), 1, 0
	shaft.Transparency = NumberSequence.new(K.Shaft.Alpha, 1)
	shaft.Parent = beam
	tip.Parent = root
	beam.Parent = root
	local hand = character:FindFirstChild("LeftHand") or character:FindFirstChild("Left Arm")
	local phone = if hand and hand:IsA("BasePart") then FX.Made(K.Model) else nil
	if phone then
		phone:ScaleTo(K.Scale)
		local eyeglass = FX.Block(phone, Vector3.one * 0.16, { 255, 252, 230 }, Enum.PartType.Ball) -- a luz acesa nas costas do celular
		eyeglass.Material = Enum.Material.Neon
		eyeglass.CFrame = phone:GetPivot() * CFrame.new(0.12, 1.05, 0.08)
		phone.Parent = place()
	end
	torches[who] = { beam = beam, tip = tip, phone = phone, hand = if hand and hand:IsA("BasePart") then hand else nil }
end

local function stepTorches(dt: number)
	local K = A.Torch
	torchTurn -= dt
	if torchTurn <= 0 then
		torchTurn = 0.4
		local at = eye()
		local list: { { Who: Player, Root: BasePart, Far: number } } = {}
		for _, who in Players:GetPlayers() do
			local root = rootOf(who)
			local far = if root then (root.Position - at).Magnitude else math.huge
			-- dentro de casa (HomeIn) a luz é a do salão, e quem invade já leva a lanterna da cena
			if root and who:GetAttribute("HomeIn") == nil and (who == player or (far < K.Near and not low())) then
				table.insert(list, { Who = who, Root = root, Far = if who == player then -1 else far })
			end
		end
		table.sort(list, function(a, b)
			return a.Far < b.Far
		end)
		local keep: { [Player]: boolean } = {}
		for i = 1, math.min(#list, K.People) do
			local who, root = list[i].Who, list[i].Root
			keep[who] = true
			if torches[who] and torches[who].beam.Parent ~= root then
				dropTorch(who) -- renasceu: a lanterna ficou no corpo de antes
			end
			if not torches[who] then
				giveTorch(who, root)
			end
		end
		for who in table.clone(torches) do
			if not keep[who] then
				dropTorch(who)
			end
		end
	end
	for _, t in torches do
		local root = t.beam.Parent
		if t.phone and t.hand and root and root:IsA("BasePart") then
			-- na mão, sempre de costas para a frente: é de lá que sai a luz
			t.phone:PivotTo(CFrame.new(t.hand.Position) * root.CFrame.Rotation * CFrame.new(0, -0.15, -0.3) * CFrame.Angles(math.rad(-8), math.rad(180), 0))
		end
	end
end

local blackout: Show = {
	Start = function(late: boolean)
		local start = tonumber(Workspace:GetAttribute("ClimaAt")) or 0
		WorldLife.Out = true
		task.spawn(function()
			if surveyed ~= start then
				surveyStreet(start, false)
			end
			local mine = survey
			RunService.Heartbeat:Wait()
			RunService.Heartbeat:Wait() -- o que piscava já parou, aceso
			if on ~= "Apagao" or mine ~= survey then
				return
			end
			for _, inst in blinkers do
				walk(inst, function()
					return true
				end, true)
			end
			table.clear(blinkers)
			startWave(false, if late or calm() then 0 else A.Wave)
		end)
	end,
	Step = function(dt: number, now: number)
		runWave()
		stepCandles(now)
		stepTorches(dt)
	end,
	Stop = function()
		survey += 1
		if wave then
			runWave(true) -- acabou no meio da onda: termina de apagar para acender por inteiro
		end
		surveyed = 0
		startWave(true, if calm() then 0 else A.Wave * 0.5)
		task.spawn(function()
			while wave and wave.Lit do
				runWave()
				RunService.Heartbeat:Wait()
			end
		end)
		for i, c in candles do
			if not calm() then
				FX.Puff(c.root * CFrame.new(0, A.Candle.Flame + 0.4, 0) * CFrame.Angles(math.rad(90), 0, 0), BLOWN) -- sopraram
			end
			c.model:Destroy()
			candles[i] = nil
		end
		for who in table.clone(torches) do
			dropTorch(who)
		end
		torchTurn = 0
	end,
}

---------------------------------------------------------------------
-- NEBLINA DE PASTEL
---------------------------------------------------------------------
local P = C.Pastel
local haze: Part? = nil
local stove: Part? = nil
local spit = 0
type Fried = { model: Model, size: number, smoke: ParticleEmitter?, dies: number }
local fries: { Fried } = {} -- os pastéis queimados no ar e na rua

local function smokeEmitter(parent: Instance, S: any, rise: number): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = SMOKE
	e.Rate = S.Rate * (if low() then P.Smoke.Low else 1)
	e.Lifetime = NumberRange.new(S.Life[1], S.Life[2])
	e.Speed = NumberRange.new(S.Speed[1], S.Speed[2])
	e.Size = NumberSequence.new(S.Size[1], S.Size[2])
	e.Color = ColorSequence.new(rgb(S.Color))
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, S.Alpha), NumberSequenceKeypoint.new(0.7, S.Alpha), NumberSequenceKeypoint.new(1, 1),
	})
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-12, 12)
	e.Acceleration = Vector3.new(0.4, rise, 0.2)
	e.LightInfluence = 1
	e.EmissionDirection = Enum.NormalId.Top
	e.Parent = parent
	return e
end

local function burntPastel(): Model
	local B = P.Burnt
	local model = FX.Made(B.Model) or blocks(B.Model, { { Size = { 3, 1.9, 0.8 }, At = { 0, 1, 0 }, Color = B.Color } })
	for _, d in model:GetDescendants() do
		local paint = d:IsA("BasePart") and B.Paint[string.match(d.Name, "_(%x+)") or ""]
		if paint then
			d.Color = rgb(paint)
		end
	end
	local size = model:GetExtentsSize()
	model:ScaleTo(model:GetScale() * B.Size / math.max(size.X, size.Y, size.Z))
	return model
end

-- no fim cada um para de soltar fumaça, encolhe e some (quem atira e apaga é o FX.Toss)
local function stepFries(now: number)
	for i = #fries, 1, -1 do
		local f = fries[i]
		local left = f.dies - now
		if f.smoke and left < 1 then
			f.smoke.Enabled = false
		end
		if left <= 0 or not f.model.Parent then
			table.remove(fries, i)
		elseif left < 0.3 then
			f.model:ScaleTo(f.size * math.max(0.05, left / 0.3))
		end
	end
end

local fried: Show = {
	Start = function()
		local S = P.Smoke
		local box = ghost(Vector3.new(S.Box[1], S.Box[2], S.Box[3]))
		local e = smokeEmitter(box, S, 0)
		e.Shape = Enum.ParticleEmitterShape.Box
		e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		haze = box
		spit = 0
	end,
	Step = function(_dt: number, now: number)
		local at = eye()
		if haze and player:GetAttribute("HomeIn") == nil then -- dentro de casa a fumaça fica na rua
			local root = rootOf(player)
			haze.CFrame = CFrame.new(at.X, (if root then root.Position.Y - 3 else at.Y - 6) + P.Smoke.Up, at.Z)
		end
		local mouth = Vector3.new(P.Stove.At[1], P.Stove.At[2], P.Stove.At[3])
		local far = (mouth - at).Magnitude
		if far < P.Stove.Near and not stove then
			local pan = ghost(Vector3.new(4, 0.4, 4))
			pan.Position = mouth
			local e = smokeEmitter(pan, P.Stove, 1)
			e.SpreadAngle = Vector2.new(14, 14)
			stove = pan
		elseif far >= P.Stove.Near and stove then
			stove:Destroy()
			stove = nil
		end
		stepFries(now)
		local B = P.Burnt
		if far < B.Near and not calm() and now > spit then
			spit = now + B.Gap * (0.7 + 0.6 * math.random()) * (if low() then 2 else 1)
			local to = Vector3.new(B.To.X[1] + (B.To.X[2] - B.To.X[1]) * math.random(), 0.2, B.To.Z[1] + (B.To.Z[2] - B.To.Z[1]) * math.random())
			local v = (to - mouth) / B.Time + Vector3.new(0, 35 * B.Time, 0) -- cai a 70, como o FX.Toss
			local turn = Vector3.new(4 + 4 * math.random(), 3, 5 * math.random())
			local model = burntPastel()
			local body = model:FindFirstChildWhichIsA("BasePart", true)
			table.insert(fries, { model = model, size = model:GetScale(), smoke = if body and not low() then smokeEmitter(body, B.Smoke, 1) else nil, dies = now + B.Life })
			FX.Toss(model, CFrame.new(mouth) * CFrame.Angles(0, math.random() * 6, 0), v, turn, B.Life, 0.7)
			FX.Sound("Boing", mouth, 0.5, 0.7)
		end
	end,
	Stop = function()
		for _, part in { haze or false, stove or false } :: { any } do
			if part then
				-- para de sair fumaça; a que já está no ar some sozinha
				for _, e in part:GetChildren() do
					e.Enabled = false
				end
				task.delay(P.Smoke.Life[2], part.Destroy, part)
			end
		end
		haze, stove = nil, nil
		for _, f in fries do
			if f.smoke then
				f.smoke.Enabled = false
			end
		end
		table.clear(fries)
	end,
}

---------------------------------------------------------------------
-- CHUVA DE DINHEIRO
---------------------------------------------------------------------
local M = C.Dinheiro
local SPIN = { { Name = "Rotor_", At = Vector3.new(0, 6.35, 0.2), Axis = Vector3.yAxis }, { Name = "RotorCauda_", At = Vector3.new(0, 5.05, -9.7), Axis = Vector3.xAxis } }

type Bill = { part: BasePart, turn: number, from: Vector3, seed: number }
type Flight = { model: Model, bag: Model, rope: BasePart, blades: { { part: BasePart, rel: CFrame, at: Vector3, axis: Vector3 } }, at: Vector3, lift: number, v: number, yaw: number, bills: { Bill }, leaving: number? }
local flight: Flight? = nil

local function bagModel(): Model
	local K = M.Chopper
	return FX.Made(K.Bag) or blocks(K.Bag, {
		{ Size = { 6.2, 6.2, 6.2 }, At = { 0, -4.5, 0 }, Color = { 226, 190, 128 }, Shape = Enum.PartType.Ball },
		{ Size = { 1.6, 1.5, 1.5 }, At = { 0, -0.9, 0 }, Roll = 90, Color = { 188, 146, 84 }, Shape = Enum.PartType.Cylinder },
	})
end

local function hover(now: number?): number
	local root = rootOf(player)
	local x = if root then root.Position.X else eye().X
	return ClimaRules.Hover(x, now or x)
end

local function takeOff()
	local K = M.Chopper
	local model = FX.Made(K.Model)
	if not model then
		return -- sem o helicóptero, as notas caem do céu do mesmo jeito
	end
	model:PivotTo(CFrame.identity)
	model:ScaleTo(K.Scale)
	local blades = {}
	for _, d in model:GetDescendants() do
		for _, s in SPIN do
			if d:IsA("BasePart") and string.sub(d.Name, 1, #s.Name) == s.Name then
				table.insert(blades, { part = d, rel = d.CFrame, at = s.At * K.Scale, axis = s.Axis })
			end
		end
	end
	local bag = bagModel()
	bag:ScaleTo(K.BagScale)
	local home = place()
	local rope = FX.Block(home, Vector3.new(0.22, 0.22, K.Rope), { 70, 60, 54 })
	model.Parent, bag.Parent = home, home
	local bills: { Bill } = {}
	local F = M.Fall
	for i = 1, if calm() then 0 elseif low() then F.Low else F.Bills do
		local part = FX.Block(home, Vector3.new(F.Size[1], F.Size[2], F.Size[3]), if i % 3 == 0 then F.Pale else F.Color)
		part.Transparency = 1
		bills[i] = { part = part, turn = -1, from = Vector3.zero, seed = i * 2.399 }
	end
	flight = { model = model, bag = bag, rope = rope, blades = blades, at = Vector3.new(hover() - 150, 0, 0), lift = 26, v = K.Speed, yaw = 90, bills = bills }
end

local function land()
	local f = flight
	if f then
		flight = nil
		f.model:Destroy()
		f.bag:Destroy()
		f.rope:Destroy()
		for _, b in f.bills do
			b.part:Destroy()
		end
	end
end

local function fly(dt: number, now: number)
	local f = flight
	if not f then
		return
	end
	local K, F = M.Chopper, M.Fall
	local still = calm()
	-- anda no máximo Speed (mais, se ficou longe), freando devagar
	local gap = if f.leaving then 200 else hover(f.at.X) - f.at.X
	local want = math.clamp(gap * 0.9, -1, 1) * math.min(math.max(K.Speed, math.abs(gap) * 0.6), math.abs(gap) * 1.2)
	f.v += (want - f.v) * math.min(1, dt * 1.6)
	-- desce do céu na chegada, segue o caminho por cima dos arcos e sobe na saída
	f.lift = if f.leaving then f.lift + 24 * dt else f.lift * math.max(0, 1 - 0.8 * dt)
	local x = f.at.X + f.v * dt
	f.at = Vector3.new(x, ClimaRules.Height(x) + f.lift, 0)
	-- vira para onde vai
	local face = if f.v < -6 then -90 elseif f.v > 6 then 90 else f.yaw
	f.yaw += math.clamp(face - f.yaw, -110 * dt, 110 * dt)
	local side = if still then 0 else math.sin(now * 0.6) * K.Sway
	local bob = if still then 0 else math.sin(now * 1.7) * 0.8
	local lean = math.clamp(math.abs(f.v) / K.Speed, 0, 1.4)
	local root = CFrame.new(f.at + Vector3.new(0, bob, side)) * CFrame.Angles(0, math.rad(f.yaw), 0)
		* CFrame.Angles(math.rad(9 * lean), 0, if still then 0 else math.rad(math.cos(now * 0.6) * -7))
	f.model:PivotTo(root)
	for _, b in f.blades do
		b.part.CFrame = root * CFrame.new(b.at) * CFrame.fromAxisAngle(b.axis, math.rad(now * K.Rotor % 360)) * CFrame.new(-b.at) * b.rel
	end
	-- o saco pendurado: fica para trás quando ele corre e balança quando ele para
	local hook = root * Vector3.new(0, 0.6, 0)
	local drag = math.rad(math.clamp(f.v * 0.55, -26, 26) + (if still then 0 else math.sin(now * 2.1) * 5))
	local roll = if still then 0 else math.rad(math.sin(now * 1.5 + 1) * 6)
	local hang = CFrame.new(hook) * CFrame.Angles(roll, 0, -drag)
	local knot = hang * Vector3.new(0, -K.Rope, 0)
	f.rope.CFrame = CFrame.lookAt((hook + knot) / 2, knot, Vector3.xAxis)
	f.bag:PivotTo(CFrame.new(knot) * hang.Rotation * CFrame.Angles(0, math.rad(20) + (if still then 0 else math.sin(now * 0.8) * 0.5), 0))
	local mouth = hang * Vector3.new(0.4, -K.Rope - 7.2 * K.BagScale, -0.5)
	local cam = eye()
	for i, b in f.bills do
		local k = now / F.Time + i / #f.bills
		local turn = math.floor(k)
		if turn ~= b.turn then
			b.turn = turn
			b.from = mouth
			b.seed += 1.37
			b.part.Transparency = if f.leaving then 1 else 0
		end
		local p = k - turn
		local drift = smooth(math.min(1, p * 1.6)) * F.Wide
		local a = b.seed * 7
		local at = b.from + Vector3.new(math.cos(a) * drift * 0.7, 0, math.sin(a) * drift * 0.5) * (0.35 + 0.65 * (b.seed % 1))
			+ Vector3.new(math.sin(p * 9 + a) * 1.3, 0, math.cos(p * 7 + a) * 1.1)
		at = Vector3.new(at.X, b.from.Y + (F.Stop - b.from.Y) * p, at.Z)
		local size = math.min(1, p * 9, (1 - p) * 8, ((at - cam).Magnitude - F.Clear[1]) / (F.Clear[2] - F.Clear[1]))
		b.part.Size = Vector3.new(F.Size[1], F.Size[2], F.Size[3]) * math.max(size, 0.02)
		b.part.CFrame = CFrame.new(at) * CFrame.Angles(math.sin(p * 11 + a) * 0.9, p * 7 + a, math.cos(p * 9 + a) * 0.9)
	end
end

local money: Show = {
	Start = function()
		land()
		takeOff()
		fly(0, os.clock()) -- já no lugar, longe: nem um quadro no meio da praça
	end,
	Step = fly,
	Stop = function()
		local f = flight
		if not f then
			return
		end
		f.leaving = os.clock()
		task.spawn(function()
			-- acabou o dinheiro: ele acelera, sobe e vai embora
			while flight == f and os.clock() - (f.leaving :: number) < 5 do
				local dt = RunService.Heartbeat:Wait()
				if not pcall(fly, dt, os.clock()) then
					break
				end
			end
			if flight == f then
				land()
			end
		end)
	end,
}

---------------------------------------------------------------------
-- O que está valendo
---------------------------------------------------------------------
local SHOWS: { [string]: Show } = { Apagao = blackout, Pastel = fried, Dinheiro = money }
local loop: RBXScriptConnection? = nil

local function leave()
	local kind = on
	on = nil
	if loop then
		loop:Disconnect()
		loop = nil
	end
	if kind then
		ZoneLight.Mood(nil)
		local ok, err = pcall(SHOWS[kind].Stop)
		if not ok then
			warn("[ClimaFX] " .. kind .. " não desmontou:", err)
		end
	end
end

local function enter(kind: string, start: number)
	local late = Workspace:GetServerTimeNow() - start > C.Fade + 2 -- entrou no servidor no meio: já chega com tudo mudado
	on = kind
	ZoneLight.Mood(C[kind].Light, if late then 0.5 else nil)
	local function try(what: string, f: (...any) -> (), ...: any)
		local ok, err = pcall(f, ...)
		if not ok then
			warn("[ClimaFX] " .. kind .. " " .. what .. ":", err)
			leave()
		end
	end
	loop = RunService.Heartbeat:Connect(function(dt: number)
		try("parou", SHOWS[kind].Step, dt, os.clock())
	end)
	try("não começou", SHOWS[kind].Start, late)
end

local function refresh()
	local kind, start = Workspace:GetAttribute("Clima"), tonumber(Workspace:GetAttribute("ClimaAt"))
	local want = if type(kind) == "string" and SHOWS[kind] and start and not learning() then kind else nil
	if want ~= on then
		leave()
		if want then
			enter(want, start :: number)
		end
	end
end

function ClimaFX.Eta(): number?
	return if learning() then nil else ClimaRules.Eta(Workspace:GetServerTimeNow(), Workspace:GetAttribute("ClimaNext"))
end

function ClimaFX.Now(): { [string]: any }
	local off, lit, lamps = 0, 0, 0
	for _, plug in plugs do
		off += if plug.off then 1 else 0
	end
	for _ in candles do
		lit += 1
	end
	for _ in torches do
		lamps += 1
	end
	return { Kind = on, Plugs = #plugs, Off = off, Candles = lit, Torches = lamps, Smoke = haze ~= nil, Stove = stove ~= nil, Flight = flight, Wave = wave ~= nil, Folder = folder }
end

function ClimaFX.Start()
	Workspace:GetAttributeChangedSignal("Clima"):Connect(refresh)
	player:GetAttributeChangedSignal("Tutorial"):Connect(refresh)
	-- quando o próximo é um apagão, o tempo do aviso serve para achar tudo que apaga
	local function plan()
		local start = tonumber(Workspace:GetAttribute("ClimaNext"))
		if not start then
			return
		end
		local now = Workspace:GetServerTimeNow()
		local _, kind = ClimaRules.Next(now)
		if kind == "Apagao" then
			task.delay(math.max(0, start - now - C.Warn), function()
				if Workspace:GetAttribute("ClimaNext") == start and surveyed ~= start and on == nil and not learning() then
					surveyStreet(start, true)
				end
			end)
		end
	end
	Workspace:GetAttributeChangedSignal("ClimaNext"):Connect(plan)
	plan()
	refresh()
end

return ClimaFX
