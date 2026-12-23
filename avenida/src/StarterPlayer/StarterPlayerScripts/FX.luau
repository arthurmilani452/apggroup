--[[
	FX (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Todos os efeitos de tela que o servidor pede por Remotes.Effect (name, at, extra), só na tela do jogador:
	  • FX.Start()               - liga o Remotes.Effect
	  • FX.Play(name, at, extra) - se existir ReplicatedStorage/VFX/<name>, clona em `at`, chama :Emit(EmitCount) nos emissores
	                               e apaga depois; senão usa a versão em código abaixo
	  • FX.Sound(name, pos?)     - toca Config.Sounds[name] (sem ID = mudo)
	Todo efeito também toca o som do nome e dá uma tremida pequena se acontece perto do jogador (Config.FX.ShakeRange).
	"Gráficos baixos" (atributo LowGfx do jogador): não cria partículas nem luzes; mantém sons, estrelas, balões e anéis (e o
	farol da sirene sem luz).
	Nomes: Siren, Pistons, Decoder, Dizzy, Swing, Hit_<arma|Guard>, Throw, Tracer, Shout, CameraSpot, Laser, CashRain, BagGlow, Bounce, Flip,
	Notas (e, só com som e o modelo do VFX Studio, Tchaching e Gaveta).
	Corpo (F-7, o BodyAnim toca): Swing é o golpe de outro jogador (quem ataca já viu o seu na hora do clique); o Hit_Guard faz o
	segurança mais perto bater; o Dizzy balança o segurança tonto (o dos jogadores segue o atributo Knocked, no BodyAnim).
	Sirene (parte D, Task 9): as luzes da loja ficam vermelhas pelo alarme e voltam, um farol gira em cima da peça Alarm e
	FX.AlarmedShops() diz as lojas com alarme (a borda vermelha da tela de quem está dentro, ShopAlarmEdge); veja o Siren abaixo.
	Segurando E (parte D, Task 8): o RobberyFX pede o Tchaching a cada quarto, a Gaveta quando ela abre e as Notas (as notas voando da
	gaveta para a mão de quem segura; gráficos baixos: metade) pelo FX.Play, sem o servidor: os sons no caixa ou no item.
	Trampolim: Bounce (para todos) afunda a Lona do modelo (Model3D) 0,6 e solta com mola (Formulas.PadDip) com poeira de estrelas e
	o som Boing; Flip (só para quem pulou) é a cambalhota de 360 graus do personagem em Config.Trampoline.FlipTime (o pulo em si
	é o Event "Launch", confiável, que o AttackInput põe na raiz).
	O remoto é não confiável (um aviso pode se perder): o que fica ligado também confere um estado confiável do
	servidor. Dizzy dura extra.seconds e some quando o atributo Knocked volta a false; CameraSpot some quando o
	atributo Spotting da câmera não é true; Laser some quando o atributo On da faixa não é true; o brilho do malote
	segue o atributo Carrying de cada personagem (vale também para quem entrou depois).
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local SoundRules = require(Shared:WaitForChild("SoundRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))

local FX = {}

local player = Players.LocalPlayer
local F = Config.FX
local C = UI.Colors
local weak = { __mode = "k" }

local fxFolder: Folder? = nil
local warned: { [string]: boolean } = {}

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------
local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function folder(): Folder
	local f = fxFolder
	if f and f.Parent then
		return f
	end
	f = Instance.new("Folder")
	f.Name = F.Folder
	f.Parent = workspace
	fxFolder = f
	return f
end

-- posição (e peça, se houver) de um Vector3 / peça / modelo / attachment
local function resolve(at: any): (Vector3?, BasePart?)
	if typeof(at) == "Vector3" then
		return at, nil
	elseif typeof(at) == "Instance" then
		if at:IsA("BasePart") then
			return at.Position, at
		elseif at:IsA("Model") then
			local ok, cf = pcall(at.GetPivot, at)
			if ok then
				return cf.Position, at.PrimaryPart or at:FindFirstChildWhichIsA("BasePart", true)
			end
		elseif at:IsA("Attachment") and at.Parent and at.Parent:IsA("BasePart") then
			return at.WorldPosition, at.Parent
		end
	end
	return nil, nil
end

-- peça invisível, ancorada, só na tela; some sozinha
local function anchorPart(pos: Vector3, life: number): Part
	local p = Instance.new("Part")
	p.Name = "FXAnchor"
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Transparency = 1
	p.Size = Vector3.new(0.2, 0.2, 0.2)
	p.CFrame = CFrame.new(pos)
	p.Parent = folder()
	Debris:AddItem(p, life)
	return p
end

local function fade(from: number, to: number): NumberSequence
	return NumberSequence.new({ NumberSequenceKeypoint.new(0, from), NumberSequenceKeypoint.new(1, to) })
end

local function emitter(parent: Instance, color: Color3, size: number, life: number, speed: number, rate: number?): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Rate = rate or 0
	e.Lifetime = NumberRange.new(life * 0.6, life)
	e.Speed = NumberRange.new(speed * 0.5, speed)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Size = fade(size, 0)
	e.Transparency = fade(0, 1)
	e.Color = ColorSequence.new(color)
	e.LightEmission = 1
	e.Drag = 2
	e.Parent = parent
	return e
end

local function burst(pos: Vector3, color: Color3, size: number, count: number, speed: number, life: number): ParticleEmitter
	local a = anchorPart(pos, life + 0.6)
	local e = emitter(a, color, size, life, speed)
	e:Emit(count)
	return e
end

-- Sound em SoundService (sem posição) ou numa peça no ponto (3D)
function FX.Sound(name: string, pos: Vector3?)
	local id = Config.Sounds[name]
	if type(id) ~= "string" or id == "" then
		return
	end
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = Config.Sounds.Volume
	if pos then
		s.RollOffMaxDistance = Config.Sounds.MaxDistance
		s.Parent = anchorPart(pos, 8)
	else
		s.Parent = SoundService
	end
	s:Play()
	Debris:AddItem(s, 8)
end

-- um laço (Looped) numa peça, na distância e no volume dos outros sons; quem chama apaga (:Destroy) quando o efeito acaba. Sem ID, nil
function FX.Loop(name: string, parent: Instance): Sound?
	local id = Config.Sounds[name]
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local s = Instance.new("Sound")
	s.Name = name .. "Loop"
	s.SoundId = id
	s.Volume = Config.Sounds.LoopVolume
	s.Looped = true
	s.RollOffMaxDistance = Config.Sounds.MaxDistance
	s.Parent = parent
	s:Play()
	return s
end

local function nearShake(name: string, pos: Vector3)
	local power = F.Shake[name]
	if power == nil then
		power = F.Shake.Default
	end
	if power <= 0 then
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and (root.Position - pos).Magnitude <= F.ShakeRange then
		Juice.Shake(power, F.ShakeTime)
	end
end

-- Modelo de ReplicatedStorage/VFX/<name> (feito no Studio): clona, solta os emissores e apaga. true = tocou.
local function playTemplate(name: string, pos: Vector3): boolean
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	local tpl = vfx and vfx:FindFirstChild(name)
	if not tpl then
		return false
	end
	if lowGfx() then
		return true -- existe, mas gráficos baixos: sem partículas (o código de tela também não cria)
	end
	local clone = tpl:Clone()
	local holder: Instance = clone
	if clone:IsA("BasePart") then
		clone.CFrame = CFrame.new(pos)
	elseif clone:IsA("Model") then
		clone:PivotTo(CFrame.new(pos))
	else
		holder = anchorPart(pos, F.VFXMinLife)
		clone.Parent = holder
	end
	local life = F.VFXMinLife
	local all = clone:GetDescendants()
	table.insert(all, clone)
	for _, d in all do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
		elseif d:IsA("ParticleEmitter") then
			d:Emit(tonumber(d:GetAttribute("EmitCount")) or F.VFXEmitCount)
			life = math.max(life, d.Lifetime.Max + 0.3)
		elseif d:IsA("Beam") then
			d.Enabled = true
			task.delay(0.3, function()
				if d.Parent then
					d.Enabled = false
				end
			end)
		end
	end
	holder.Parent = folder()
	Debris:AddItem(holder, life)
	return true
end

---------------------------------------------------------------------
-- Versões em código
---------------------------------------------------------------------
-- handler(pos, part, extra, fancy, at, name); fancy = pode criar partículas e luzes (sem VFX do Studio e sem gráficos baixos)
local handlers: { [string]: (Vector3, BasePart?, any, boolean, any, string) -> () } = {}

-- Sirene da loja, com cara de filme (parte D, Task 9). `at` = a peça Alarm da loja (a loja é o Model ancestral com o atributo
-- ShopId); extra.duration = o tempo do alarme (o Config.Alarm.Duration do servidor).
--   • as luzes da loja (toda Light dentro do Model da loja, menos a da própria peça Alarm, que o servidor liga) ficam na cor
--     Config.FX.Siren.Tint e voltam à cor delas no fim. A cor de volta é sempre a mais nova, nunca uma foto velha: se outro
--     código pinta a luz no meio do alarme, essa vira a cor de volta e a luz fica vermelha de novo; o alarme que recomeça no
--     meio não fotografa o vermelho. O Enabled nunca muda (quem acende e apaga é o NightLights). A luz que aparece na loja no
--     meio do alarme (o clone de um modelo voltando) também fica vermelha;
--   • um farol vermelho gira em cima da peça Alarm: a cúpula vermelha e, dentro dela, o espelho girando; com gráficos bons,
--     também as luzes (a SpotLight girando e uma PointLight), os dois fachos (Beam) e a fumacinha. Gráficos baixos: só a cúpula
--     e o espelho (nenhuma luz nem partícula). Com o modelo ReplicatedStorage/VFX/Siren (VFX Studio), ele toca no lugar do
--     farol (as luzes da loja e a borda da tela continuam);
--   • FX.AlarmedShops(): as lojas com alarme agora (a borda vermelha da tela, o ShopAlarmEdge, lê).
-- O fim: no fim do duration; antes, se a luz da peça Alarm (o estado confiável do servidor; o remoto não é) apagou depois de
-- acesa; depois, enquanto ela continua acesa (o Siren de um alarme que recomeçou pode ter se perdido), até mais um duration.
type Tinted = { base: Color3, conn: RBXScriptConnection? }
type ShopAlarm = {
	shop: Model?,
	alarm: BasePart,
	t0: number,
	untilAt: number, -- os.clock() do fim pelo duration (o do Siren mais recente)
	hardUntil: number, -- até quando a luz do servidor acesa ainda segura o alarme
	seenOn: boolean, -- a luz do servidor foi vista acesa neste alarme
	lights: { [Light]: Tinted },
	beacon: Model?,
	sound: Sound?, -- o laço da sirene, na peça Alarm (um por alarme)
	mirror: BasePart?,
	center: Vector3,
	conns: { RBXScriptConnection },
}
local shopAlarms: { [BasePart]: ShopAlarm } = {} -- pela peça Alarm (uma por loja)

-- a loja da peça: o Model ancestral com o atributo ShopId
local function shopOf(part: Instance): Model?
	local node = part.Parent
	while node and node ~= workspace do
		if node:IsA("Model") and node:GetAttribute("ShopId") ~= nil then
			return node
		end
		node = node.Parent
	end
	return nil
end

local function sameColor(a: Color3, b: Color3): boolean
	return math.abs(a.R - b.R) + math.abs(a.G - b.G) + math.abs(a.B - b.B) < 0.01
end

local function tintLight(state: ShopAlarm, light: Light)
	if state.lights[light] or light.Parent == state.alarm then
		return
	end
	local tint = rgb(F.Siren.Tint)
	local entry: Tinted = { base = light.Color }
	state.lights[light] = entry
	light.Color = tint
	entry.conn = light:GetPropertyChangedSignal("Color"):Connect(function()
		if not sameColor(light.Color, tint) then
			entry.base = light.Color -- outro código pintou no meio do alarme: essa é a cor de volta
			light.Color = tint
		end
	end)
end

local function endAlarm(state: ShopAlarm)
	if shopAlarms[state.alarm] ~= state then
		return
	end
	shopAlarms[state.alarm] = nil
	for _, c in state.conns do
		c:Disconnect()
	end
	for light, entry in state.lights do
		if entry.conn then
			entry.conn:Disconnect()
		end
		light.Color = entry.base -- também na luz fora do mapa agora (o clone que o ModelCull tirou volta com a cor certa)
	end
	table.clear(state.lights)
	if state.beacon then
		state.beacon:Destroy()
	end
	if SoundRules.SirenLoop(state.sound ~= nil, "end") == "stop" and state.sound then
		state.sound:Destroy()
		state.sound = nil
	end
end

local function sirenPart(parent: Instance, name: string, size: Vector3, color: Color3, alpha: number, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Color = color
	p.Transparency = alpha
	if shape then
		p.Shape = shape
	end
	p.Size = size
	p.Parent = parent
	return p
end

-- o farol em cima da peça Alarm: a cúpula (cilindro em pé e meia bola em cima) e o espelho que gira dentro dela; fancy: a
-- SpotLight no espelho (gira junto), a PointLight na cúpula, os dois fachos e a fumacinha
local function buildBeacon(state: ShopAlarm, fancy: boolean)
	local cfg = F.Siren
	local alarm = state.alarm
	local color = rgb(cfg.Color)
	local d = math.min(alarm.Size.X, alarm.Size.Z) * 0.8
	local h = d * 0.7
	local center = alarm.Position + Vector3.new(0, alarm.Size.Y / 2 + h / 2, 0)
	local m = Instance.new("Model")
	m.Name = "Siren"
	local lens = sirenPart(m, "Lens", Vector3.new(h, d, d), color, 0.4, Enum.PartType.Cylinder)
	lens.CFrame = CFrame.new(center) * CFrame.Angles(0, 0, math.pi / 2) -- o eixo do cilindro (X) em pé
	local dome = sirenPart(m, "Dome", Vector3.new(d, d, d), color, 0.4, Enum.PartType.Ball)
	dome.CFrame = CFrame.new(center + Vector3.new(0, h / 2, 0))
	local mirror = sirenPart(m, "Mirror", Vector3.new(d * 0.75, h * 0.85, 0.12), Color3.fromRGB(255, 236, 214), 0)
	mirror.CFrame = CFrame.new(center)
	if fancy then
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Front
		spot.Angle = cfg.Angle
		spot.Range = cfg.Range
		spot.Brightness = cfg.Brightness
		spot.Color = color
		spot.Parent = mirror
		local glow = Instance.new("PointLight")
		glow.Color = color
		glow.Range = 14
		glow.Brightness = 2
		glow.Parent = lens
		-- os fachos: do meio do espelho para a frente e para trás (giram com ele), abrindo até ShaftWidth
		local a0 = Instance.new("Attachment")
		a0.Parent = mirror
		for _, dir in { -1, 1 } do
			local a1 = Instance.new("Attachment")
			a1.Position = Vector3.new(0, 0, dir * cfg.Shaft)
			a1.Parent = mirror
			local beam = Instance.new("Beam")
			beam.Attachment0 = a0
			beam.Attachment1 = a1
			beam.Width0 = d * 0.6
			beam.Width1 = cfg.ShaftWidth
			beam.Segments = 1
			beam.FaceCamera = true
			beam.LightEmission = 1
			beam.LightInfluence = 0
			beam.Color = ColorSequence.new(color)
			beam.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1) })
			beam.Parent = mirror
		end
		emitter(dome, color, 1.4, 0.7, 3, 6)
	end
	m.Parent = folder()
	state.beacon, state.mirror, state.center = m, mirror, center
end

-- o laço do alarme da loja: gira o espelho a cada quadro e, 4 vezes por segundo, confere o fim
local function runAlarm(state: ShopAlarm)
	local shop = state.shop
	if shop then
		for _, d in shop:GetDescendants() do
			if d:IsA("Light") then
				tintLight(state, d)
			end
		end
		table.insert(
			state.conns,
			shop.DescendantAdded:Connect(function(d)
				if d:IsA("Light") then
					tintLight(state, d)
				end
			end)
		)
	end
	local serverLight = state.alarm:FindFirstChildWhichIsA("Light")
	local nextCheck = 0
	local function step()
		local now = os.clock()
		local mirror = state.mirror
		if mirror then
			mirror.CFrame = CFrame.new(state.center) * CFrame.Angles(0, (now - state.t0) * F.Siren.SpinSpeed, 0)
		end
		if now < nextCheck then
			return
		end
		nextCheck = now + 0.25
		local on = serverLight ~= nil and serverLight.Parent ~= nil and serverLight.Enabled
		if on then
			state.seenOn = true
		end
		local over
		if not state.alarm.Parent or (shop ~= nil and not shop.Parent) then
			over = true
		elseif state.seenOn then
			over = not on or now >= state.hardUntil
		else
			over = now >= state.untilAt
		end
		if over then
			endAlarm(state)
		end
	end
	table.insert(
		state.conns,
		RunService.Heartbeat:Connect(function()
			local ok, err = pcall(step)
			if not ok then
				warn("[FX] Siren:", err)
				endAlarm(state)
			end
		end)
	)
end

handlers.Siren = function(_, part, extra, fancy)
	if not part then
		return
	end
	local duration = tonumber(extra and extra.duration) or 10
	local now = os.clock()
	local state = shopAlarms[part]
	local loop = SoundRules.SirenLoop(state ~= nil, "alarm")
	if loop == "extend" and state then -- o alarme recomeçou: só estica (a cor de volta das luzes continua a de antes do vermelho)
		state.untilAt = math.max(state.untilAt, now + duration)
		state.hardUntil = math.max(state.hardUntil, now + 2 * duration)
	else
		state = {
			shop = shopOf(part),
			alarm = part,
			t0 = now,
			untilAt = now + duration,
			hardUntil = now + 2 * duration,
			seenOn = false,
			lights = {},
			center = part.Position,
			conns = {},
		}
		shopAlarms[part] = state
		state.sound = FX.Loop("Siren", part) -- o som dura o alarme todo e para junto das luzes (endAlarm)
		runAlarm(state)
	end
	-- o farol: o modelo do VFX Studio (fancy = false sem gráficos baixos) toca no lugar dele
	local template = not fancy and not lowGfx()
	if not template and not state.beacon then
		buildBeacon(state, fancy)
	end
end

-- as lojas com alarme agora (o ShopAlarmEdge confere só nelas se o jogador está dentro)
function FX.AlarmedShops(): { Model }
	local out = {}
	for _, state in shopAlarms do
		local shop = state.shop
		if shop and shop.Parent then
			table.insert(out, shop)
		end
	end
	return out
end

-- Pistões: fumaça + faíscas
handlers.Pistons = function(pos, _, _, fancy)
	if not fancy then
		return
	end
	local smoke = burst(pos, Color3.fromRGB(235, 235, 240), 3, F.Pistons.Smoke, 7, 0.9)
	smoke.SpreadAngle = Vector2.new(35, 35)
	smoke.Acceleration = Vector3.new(0, 4, 0)
	smoke.Transparency = fade(0.3, 1)
	smoke.Size = fade(1, 3.5)
	burst(pos, Color3.fromRGB(255, 190, 80), 0.5, F.Pistons.Sparks, 22, 0.5)
end

-- Decodificador: faíscas e anel que enche. rings[porta][por] = { gui, anchor, tweens }
type Ring = { gui: BillboardGui, anchor: Part?, tweens: { Tween } }
local rings: { [Instance]: { [string]: Ring } } = setmetatable({}, weak) :: any

local function killRing(set: { [string]: Ring }, key: string)
	local ring = set[key]
	if not ring then
		return
	end
	set[key] = nil
	for _, tw in ring.tweens do
		tw:Cancel()
	end
	ring.gui:Destroy()
	if ring.anchor then
		ring.anchor:Destroy()
	end
end

-- metade do anel: o quadro recorta a metade, o círculo dentro tem a borda com UIGradient girando
local function halfRing(parent: Instance, right: boolean, size: number, thick: number, color: Color3): UIGradient
	local clip = UI.create("Frame", {
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		Size = UDim2.new(0.5, 0, 1, 0),
		Position = UDim2.fromScale(if right then 0.5 else 0, 0),
		Parent = parent,
	})
	local gradient = UI.create("UIGradient", {
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.5, 0),
			NumberSequenceKeypoint.new(0.501, 1),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Rotation = if right then 0 else 180,
	})
	UI.create("Frame", {
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(size - 2 * thick, size - 2 * thick),
		Position = UDim2.fromOffset(if right then thick - size / 2 else thick, thick),
		Parent = clip,
	}, {
		UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }),
		UI.create("UIStroke", { Thickness = thick, Color = color, Transparency = 0 }, { gradient }),
	})
	return gradient
end

handlers.Decoder = function(pos, part, extra, fancy)
	if not part then
		return
	end
	local set = rings[part]
	if not set then
		set = {}
		rings[part] = set
	end
	local by = if extra and extra.by ~= nil then tostring(extra.by) else "0"
	if extra and extra.stop then
		if extra.by ~= nil then
			killRing(set, by)
		else
			for key in set do
				killRing(set, key)
			end
		end
		return
	end
	killRing(set, by)
	local cfg = F.Decoder
	local seconds = math.max(0.1, tonumber(extra and extra.seconds) or 1)
	local count = 0
	for _ in set do
		count += 1
	end
	local size, thick = cfg.RingSize, cfg.RingThickness
	local gui = UI.create("BillboardGui", {
		Name = "DecoderRing",
		Adornee = part,
		Size = UDim2.fromOffset(size, size),
		StudsOffsetWorldSpace = Vector3.new(count * cfg.Spread, cfg.Offset, 0),
		AlwaysOnTop = false,
		LightInfluence = 0,
		MaxDistance = Config.Signs.DetailMax,
		Parent = part,
	}, {
		UI.create("Frame", {
			BackgroundTransparency = 1,
			Size = UDim2.fromOffset(size - 2 * thick, size - 2 * thick),
			Position = UDim2.fromOffset(thick, thick),
		}, {
			UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }),
			UI.create("UIStroke", { Thickness = thick, Color = C.Dark, Transparency = 0.35 }),
		}),
	})
	local rightG = halfRing(gui, true, size, thick, C.Gold)
	local leftG = halfRing(gui, false, size, thick, C.Gold)
	local half = seconds / 2
	local ring: Ring = {
		gui = gui,
		anchor = nil,
		tweens = {
			TweenService:Create(rightG, TweenInfo.new(half, Enum.EasingStyle.Linear), { Rotation = 180 }),
			TweenService:Create(leftG, TweenInfo.new(half, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, 0, false, half), { Rotation = 360 }),
		},
	}
	for _, tw in ring.tweens do
		tw:Play()
	end
	if fancy then
		local a = anchorPart(pos, seconds + cfg.Grace + 1)
		emitter(a, Color3.fromRGB(255, 200, 80), 0.4, 0.4, 14, cfg.SparkRate)
		ring.anchor = a
	end
	set[by] = ring
	-- o remoto é não confiável: o anel some sozinho depois do tempo + folga
	task.delay(seconds + cfg.Grace, function()
		if set[by] == ring then
			killRing(set, by)
		end
	end)
end

-- Tonto: três estrelas girando sobre a cabeça (modelo do jogador ou do segurança)
local dizzies: { [Instance]: () -> () } = setmetatable({}, weak) :: any
handlers.Dizzy = function(_, part, extra, _, at)
	local model = if typeof(at) == "Instance" then at else nil
	local head = model and model:FindFirstChild("Head") or part
	if not (model and head and head:IsA("BasePart")) then
		return
	end
	if model:IsA("Model") and not Players:GetPlayerFromCharacter(model) then
		BodyAnim.Play(model, "Dizzy", { seconds = math.min(tonumber(extra and extra.seconds) or Config.Combat.KnockTime, F.Dizzy.MaxTime) })
	end
	local stopOld = dizzies[model]
	if stopOld then
		stopOld()
	end
	local cfg = F.Dizzy
	local gui = UI.create("BillboardGui", {
		Name = "DizzyStars",
		Adornee = head,
		Size = UDim2.fromOffset(150, 70),
		StudsOffsetWorldSpace = Vector3.new(0, cfg.Height, 0),
		LightInfluence = 0,
		MaxDistance = Config.Signs.DetailMax,
		Parent = head,
	})
	local stars = {}
	for i = 1, cfg.Stars do
		stars[i] = UI.create("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			BackgroundColor3 = rgb(cfg.Color),
			Size = UDim2.fromOffset(cfg.Size, cfg.Size),
			Parent = gui,
		}, { UI.corner(4), UI.border(C.Dark, 2) })
	end
	local conn: RBXScriptConnection? = nil
	local function stop()
		if conn then
			conn:Disconnect()
			conn = nil
		end
		gui:Destroy()
		if dizzies[model] == stop then
			dizzies[model] = nil
		end
	end
	dizzies[model] = stop
	local t0 = os.clock()
	local knockConn: RBXScriptConnection? = nil
	local spin = RunService.Heartbeat:Connect(function()
		local t = os.clock() - t0
		for i, star in stars do
			local a = t * cfg.Speed + (i - 1) * math.pi * 2 / #stars
			local depth = math.sin(a) -- >0: na frente
			star.Position = UDim2.new(0.5, math.cos(a) * 52, 0.5, depth * 8)
			star.Rotation = t * 240 + i * 40
			local s = cfg.Size * (0.8 + 0.2 * depth)
			star.Size = UDim2.fromOffset(s, s)
			star.ZIndex = if depth > 0 then 2 else 1
		end
	end)
	conn = spin
	-- levantou (o segurança volta antes, ou o servidor mandou outro tempo): as estrelas somem junto
	knockConn = model:GetAttributeChangedSignal("Knocked"):Connect(function()
		if model:GetAttribute("Knocked") == false then
			stop()
		end
	end)
	local seconds = tonumber(extra and extra.seconds) or Config.Combat.KnockTime
	task.delay(math.clamp(seconds, 0.1, cfg.MaxTime), stop)
	head.Destroying:Connect(stop)
	gui.Destroying:Connect(function()
		if knockConn then
			knockConn:Disconnect()
			knockConn = nil
		end
	end)
end

-- o golpe de outro jogador (o próprio o AttackInput já tocou na hora do clique)
handlers.Swing = function(_, _, extra, _, at)
	local id = extra and extra.weapon
	local def = if type(id) == "string" then Config.Weapons[id] else nil
	if def and typeof(at) == "Instance" and at:IsA("Model") and at ~= player.Character then
		BodyAnim.Play(at, BodyClips.ForWeapon(id, def.Kind))
	end
end

-- o segurança ou policial de pé mais perto de onde o golpe acertou
local function guardNear(pos: Vector3): Model?
	local best: Model?, bestDist = nil, F.GuardReach
	for _, name in { "Guards", "Police" } do
		local list = workspace:FindFirstChild(name)
		for _, model in (if list then list:GetChildren() else {}) do
			if model:IsA("Model") and model:GetAttribute("IsGuard") == true and model:GetAttribute("Knocked") ~= true then
				local dist = (model:GetPivot().Position - pos).Magnitude
				if dist < bestDist then
					best, bestDist = model, dist
				end
			end
		end
	end
	return best
end

-- Impacto: um estouro por arma (cor, tamanho e quantidade em Config.FX.Hit)
handlers.Hit = function(pos, _, _, fancy, _, name)
	if name == "Hit_Guard" then
		local guard = guardNear(pos)
		if guard then
			BodyAnim.Play(guard, "Punch")
		end
	end
	if not fancy then
		return
	end
	local spec = F.Hit[string.sub(name, 5)] or F.Hit.Soco
	burst(pos, rgb(spec.Color), spec.Size, spec.Count, spec.Speed, F.HitLife)
end

-- Chinelo: sai da mão até o alvo e volta
handlers.Throw = function(pos, _, extra)
	local to = extra and extra.to
	if typeof(to) ~= "Vector3" or (to - pos).Magnitude < 0.05 then
		return
	end
	local cfg = F.Throw
	local p = Instance.new("Part")
	p.Name = "ThrownSlipper"
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Size = Vector3.new(cfg.Size[1], cfg.Size[2], cfg.Size[3])
	p.Color = rgb(cfg.Color)
	p.Material = Enum.Material.SmoothPlastic
	p.CFrame = CFrame.new(pos)
	p.Parent = folder()
	local t = math.max(cfg.MinTime, (to - pos).Magnitude / cfg.Speed)
	local info = TweenInfo.new(t, Enum.EasingStyle.Linear)
	local out = TweenService:Create(p, info, { CFrame = CFrame.lookAt(to, to + (to - pos).Unit) })
	out.Completed:Connect(function()
		if p.Parent then
			local back = TweenService:Create(p, info, { CFrame = CFrame.new(pos) })
			back.Completed:Connect(function()
				p:Destroy()
			end)
			back:Play()
		end
	end)
	out:Play()
	Debris:AddItem(p, t * 2 + 1)
end

-- Estilingue / Pistola: raio fino de lá até aqui + clarão na boca
handlers.Tracer = function(pos, _, extra, fancy)
	local to = extra and extra.to
	if typeof(to) ~= "Vector3" then
		return
	end
	local cfg = F.Tracer
	local colorSpec = cfg.Colors[extra and extra.weapon or ""] or { 255, 255, 255 }
	local color = rgb(colorSpec)
	local a0 = anchorPart(pos, cfg.Time + 0.6)
	local a1 = anchorPart(to, cfg.Time + 0.6)
	local at0 = Instance.new("Attachment")
	at0.Parent = a0
	local at1 = Instance.new("Attachment")
	at1.Parent = a1
	local beam = Instance.new("Beam")
	beam.Attachment0 = at0
	beam.Attachment1 = at1
	beam.Width0 = cfg.Width
	beam.Width1 = cfg.Width
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.Color = ColorSequence.new(color)
	beam.Parent = a0
	TweenService:Create(beam, TweenInfo.new(cfg.Time), { Width0 = 0, Width1 = 0 }):Play()
	if fancy then
		burst(pos, color, cfg.FlashSize, 6, 10, 0.2)
		local light = Instance.new("PointLight")
		light.Color = color
		light.Range = 10
		light.Brightness = 3
		light.Parent = a0
		Debris:AddItem(light, 0.1)
	end
end

-- Balão "PEGA LADRÃO!" sobre a cabeça do segurança
handlers.Shout = function(_, part)
	if not part then
		return
	end
	local cfg = F.Shout
	local gui = UI.create("BillboardGui", {
		Name = "ShoutBubble",
		Adornee = part,
		Size = UDim2.fromOffset(cfg.W, cfg.H),
		StudsOffsetWorldSpace = Vector3.new(0, cfg.Height, 0),
		LightInfluence = 0,
		AlwaysOnTop = false,
		MaxDistance = cfg.MaxDistance,
		Parent = part,
	}, {
		UI.create("Frame", {
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = C.White,
		}, {
			UI.corner(14),
			UI.border(C.Dark, 3),
			UI.label({
				Size = UDim2.new(1, -16, 1, -10),
				Position = UDim2.fromOffset(8, 5),
				Text = Locale.T("PEGA_LADRAO"),
				TextColor3 = C.Red,
				StrokeThickness = 1.5,
			}),
		}),
	})
	Debris:AddItem(gui, cfg.Time)
end

-- Câmera de segurança: cone vermelho (Beam) e luz enquanto vê alguém. spots[câmera] = { instâncias }
local spots: { [Instance]: { Instance } } = setmetatable({}, weak) :: any
handlers.CameraSpot = function(_, part, extra, fancy)
	if not part then
		return
	end
	local old = spots[part]
	if old then
		for _, inst in old do
			inst:Destroy()
		end
		spots[part] = nil
	end
	if not (extra and extra.on) then
		return
	end
	local cfg = F.CameraSpot
	local color = rgb(cfg.Color)
	local a0 = Instance.new("Attachment")
	a0.Name = "SpotFxA"
	a0.Parent = part
	local a1 = Instance.new("Attachment")
	a1.Name = "SpotFxB"
	a1.CFrame = CFrame.new(0, 0, -cfg.Reach) -- o cone sai pela frente (-Z) da peça
	a1.Parent = part
	local beam = Instance.new("Beam")
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.Width0 = 0.3
	beam.Width1 = cfg.Width
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.Transparency = NumberSequence.new(0.65)
	beam.Color = ColorSequence.new(color)
	beam.Parent = a0
	local made: { Instance } = { a0, a1 }
	if fancy then
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Front
		spot.Angle = cfg.Angle
		spot.Range = cfg.Range
		spot.Brightness = 4
		spot.Color = color
		spot.Parent = part
		table.insert(made, spot)
	end
	spots[part] = made
	-- o "desligou" vem pelo remoto não confiável: o atributo Spotting da câmera (confiável) também apaga
	local function off()
		if spots[part] == made then
			for _, inst in made do
				inst:Destroy()
			end
			spots[part] = nil
		end
	end
	local conn = part:GetAttributeChangedSignal("Spotting"):Connect(function()
		if part:GetAttribute("Spotting") ~= true then
			off()
		end
	end)
	a0.Destroying:Connect(function()
		conn:Disconnect()
	end)
	task.spawn(function()
		while spots[part] == made do
			task.wait(cfg.Recheck)
			if spots[part] == made and part:GetAttribute("Spotting") ~= true then
				off()
			end
		end
	end)
end

-- Laser: brilho vermelho enquanto ligado (a transparência já é do servidor)
local lasers: { [Instance]: PointLight } = setmetatable({}, weak) :: any
handlers.Laser = function(_, part, extra, fancy)
	if not part then
		return
	end
	local light = lasers[part]
	if not (extra and extra.on) then
		if light then
			light:Destroy()
			lasers[part] = nil
		end
		return
	end
	if not fancy then
		return
	end
	local cfg = F.Laser
	if not (light and light.Parent) then
		local made = Instance.new("PointLight")
		made.Color = rgb(cfg.Color)
		made.Range = cfg.Range
		made.Brightness = 0
		made.Parent = part
		lasers[part] = made
		light = made
		-- o "desligou" vem pelo remoto não confiável: o atributo On da faixa (confiável) também apaga
		local conn = part:GetAttributeChangedSignal("On"):Connect(function()
			if part:GetAttribute("On") ~= true and lasers[part] == made then
				made:Destroy()
				lasers[part] = nil
			end
		end)
		made.Destroying:Connect(function()
			conn:Disconnect()
		end)
	end
	TweenService:Create(light, TweenInfo.new(cfg.Pulse, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Brightness = cfg.Brightness }):Play()
end

-- Trampolim: a Lona do clone (Model3D, o Model que o Swaps montou com o pivô no centro e o UpVector para cima) desce Dip e
-- volta com mola (Formulas.PadDip), com poeira de estrelas e o som Boing. `at` é a peça Bounce (irmã do Model3D).
local lonaRest: { [Instance]: CFrame } = setmetatable({}, weak) :: any
local lonaTask: { [Instance]: thread } = setmetatable({}, weak) :: any
handlers.Bounce = function(pos, part, _, fancy)
	FX.Sound("Boing", pos)
	local cfg = Config.Trampoline
	if fancy then
		local stars = burst(pos + Vector3.new(0, 0.5, 0), rgb(cfg.StarColor), cfg.StarSize, cfg.Stars, cfg.StarSpeed, 0.7)
		stars.SpreadAngle = Vector2.new(60, 60)
		stars.Acceleration = Vector3.new(0, -20, 0)
	end
	local holder = part and part.Parent
	local model3d = holder and holder:FindFirstChild("Model3D")
	local lona = model3d and model3d:FindFirstChild("Lona")
	if not (lona and lona:IsA("Model")) then
		return -- sem modelo (a versão em blocos): só as estrelas e o som
	end
	local rest = lonaRest[lona]
	if not rest then
		rest = lona:GetPivot()
		lonaRest[lona] = rest
	end
	local old = lonaTask[lona]
	if old then
		pcall(task.cancel, old)
	end
	lonaTask[lona] = task.spawn(function()
		local t0 = os.clock()
		while lona.Parent do
			local t = os.clock() - t0
			if t >= cfg.DipTime then
				break
			end
			lona:PivotTo(rest * CFrame.new(0, -Formulas.PadDip(t), 0))
			RunService.Heartbeat:Wait()
		end
		if lona.Parent then
			lona:PivotTo(rest)
		end
		lonaTask[lona] = nil
	end)
end

-- Cambalhota: o personagem de quem pulou dá uma volta de 360 graus em FlipTime e termina de pé, de frente para onde olhava
local flipping = false
handlers.Flip = function()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if flipping or not (root and root:IsA("BasePart") and humanoid and humanoid.Health > 0) then
		return
	end
	flipping = true
	local time = Config.Trampoline.FlipTime
	task.spawn(function()
		local t0, done = os.clock(), 0
		while root.Parent and humanoid.Health > 0 do
			local a = math.min((os.clock() - t0) / time, 1)
			root.CFrame = root.CFrame * CFrame.Angles(-(a - done) * 2 * math.pi, 0, 0)
			done = a
			if a >= 1 then
				break
			end
			RunService.Heartbeat:Wait()
		end
		if root.Parent then
			local look = root.CFrame.LookVector
			root.CFrame = CFrame.new(root.Position) * CFrame.Angles(0, math.atan2(-look.X, -look.Z), 0)
		end
		flipping = false
	end)
end

-- Chuva de dinheiro: notas caindo + brilho
handlers.CashRain = function(pos, _, _, fancy)
	local cfg = F.CashRain
	local n = if lowGfx() then cfg.LowBills else cfg.Bills
	local color = rgb(cfg.Color)
	for _ = 1, n do
		local bill = Instance.new("Part")
		bill.Name = "FxBill"
		bill.Anchored = true
		bill.CanCollide = false
		bill.CanTouch = false
		bill.CanQuery = false
		bill.Size = Vector3.new(1.1, 0.05, 0.55)
		bill.Color = color
		bill.Material = Enum.Material.SmoothPlastic
		local sx, sz = (math.random() - 0.5) * cfg.Spread, (math.random() - 0.5) * cfg.Spread
		bill.CFrame = CFrame.new(pos + Vector3.new(sx, cfg.Height + math.random() * 2, sz)) * CFrame.Angles(math.random() * 6, math.random() * 6, 0)
		bill.Parent = folder()
		local t = cfg.Fall * (0.8 + math.random() * 0.4)
		local tw = TweenService:Create(bill, TweenInfo.new(t, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			CFrame = CFrame.new(pos + Vector3.new(sx * 0.6, 0.4, sz * 0.6)) * CFrame.Angles(math.random() * 6, math.random() * 6, 0),
		})
		tw.Completed:Connect(function()
			bill:Destroy()
		end)
		tw:Play()
		Debris:AddItem(bill, t + 1)
	end
	if fancy then
		burst(pos + Vector3.new(0, 1.5, 0), Color3.fromRGB(255, 220, 90), 0.7, 16, 12, 0.8)
	end
end

-- O assalto (parte D, Task 7): notas caindo em volta do caixa/item e confete colorido subindo. Gráficos baixos: menos notas e
-- nenhum confete (partícula). Com o modelo ReplicatedStorage/VFX/Heist (VFX Studio), ele toca no lugar e este código não cria nada.
-- O som (Config.Sounds.Heist, no ponto) já toca no FX.Play.
handlers.Heist = function(pos, _, _, fancy)
	if not fancy and not lowGfx() then
		return -- o modelo do Studio tocou
	end
	-- longe da câmera as notas não aparecem: só o visual é pulado (o som posicional some sozinho)
	local camera = workspace.CurrentCamera
	if camera and (camera.CFrame.Position - pos).Magnitude > Config.Sounds.MaxDistance then
		return
	end
	local cfg = F.Heist
	local n = if lowGfx() then cfg.LowBills else cfg.Bills
	local color = rgb(cfg.Color)
	for _ = 1, n do
		local bill = Instance.new("Part")
		bill.Name = "FxBill"
		bill.Anchored = true
		bill.CanCollide = false
		bill.CanTouch = false
		bill.CanQuery = false
		bill.Size = Vector3.new(1.1, 0.05, 0.55)
		bill.Color = color
		bill.Material = Enum.Material.SmoothPlastic
		local sx, sz = (math.random() - 0.5) * cfg.Spread, (math.random() - 0.5) * cfg.Spread
		bill.CFrame = CFrame.new(pos + Vector3.new(sx, cfg.Height + math.random() * 3, sz)) * CFrame.Angles(math.random() * 6, math.random() * 6, 0)
		bill.Parent = folder()
		local t = cfg.Fall * (0.8 + math.random() * 0.4)
		local tw = TweenService:Create(bill, TweenInfo.new(t, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			CFrame = CFrame.new(pos + Vector3.new(sx * 0.6, 0.4, sz * 0.6)) * CFrame.Angles(math.random() * 6, math.random() * 6, 0),
		})
		tw.Completed:Connect(function()
			bill:Destroy()
		end)
		tw:Play()
		Debris:AddItem(bill, t + 1)
	end
	if fancy then
		for _, c in cfg.Colors do
			burst(pos + Vector3.new(0, 2, 0), rgb(c), 0.5, math.floor(cfg.Confetti / #cfg.Colors), 22, 1.4)
		end
	end
end

-- Notas do caixa (parte D, Task 8): o RobberyFX pede a cada quarto do segurar E. Saem de `pos` (a gaveta aberta), uma a cada
-- Config.FX.Notas.Stagger s, e voam num arco até extra.to (a mão de quem segura: uma peça, seguida até o fim do voo, ou um ponto),
-- onde somem. Quantas: RobberyRules.Bills (Config.RobberyFX.Bills; gráficos baixos: metade). O modelo ReplicatedStorage/VFX/Notas
-- (VFX Studio) toca no lugar delas.
type Bill = { part: Part, start: number, from: Vector3, spin: Vector3 }
handlers.Notas = function(pos, _, extra, fancy)
	if not fancy and not lowGfx() then
		return -- o modelo do VFX Studio tocou no lugar
	end
	local to = extra and extra.to
	local function goal(): Vector3?
		if typeof(to) == "Instance" and to:IsA("BasePart") and to.Parent then
			return to.Position
		end
		return if typeof(to) == "Vector3" then to else nil
	end
	local last = goal()
	if not last then
		return
	end
	local cfg = F.Notas
	local size = Vector3.new(cfg.Size[1], cfg.Size[2], cfg.Size[3])
	local color = rgb(F.CashRain.Color)
	local bills: { Bill } = {}
	for i = 1, RobberyRules.Bills(lowGfx()) do
		local bill = Instance.new("Part")
		bill.Name = "FxBill"
		bill.Anchored = true
		bill.CanCollide = false
		bill.CanTouch = false
		bill.CanQuery = false
		bill.CastShadow = false
		bill.Size = size
		bill.Color = color
		bill.Material = Enum.Material.SmoothPlastic
		bill.Transparency = 1 -- aparece quando sai da gaveta
		bill.CFrame = CFrame.new(pos)
		bill.Parent = folder()
		local from = pos + Vector3.new((math.random() - 0.5) * size.X, 0, (math.random() - 0.5) * size.X)
		local spin = Vector3.new(math.random() * 6, math.random() * 6, math.random() * 6)
		table.insert(bills, { part = bill, start = (i - 1) * cfg.Stagger, from = from, spin = spin })
	end
	local total = (#bills - 1) * cfg.Stagger + cfg.Flight
	for _, b in bills do
		Debris:AddItem(b.part, total + 1)
	end
	local t0 = os.clock()
	local conn: RBXScriptConnection? = nil
	conn = RunService.Heartbeat:Connect(function()
		local t = os.clock() - t0
		last = goal() or last
		for _, b in bills do
			local u = (t - b.start) / cfg.Flight
			if u >= 1 then
				b.part:Destroy()
			elseif u >= 0 then
				-- o arco (Bézier quadrática): da gaveta à mão, subindo Arc studs no meio
				local mid = (b.from + last) / 2 + Vector3.new(0, cfg.Arc, 0)
				local p = b.from * ((1 - u) * (1 - u)) + mid * (2 * u * (1 - u)) + last * (u * u)
				b.part.Transparency = 0
				b.part.CFrame = CFrame.new(p) * CFrame.Angles(b.spin.X * u, b.spin.Y * u, b.spin.Z * u)
			end
		end
		if t >= total and conn then
			conn:Disconnect()
			conn = nil
		end
	end)
end

-- Brilho dourado no malote das costas enquanto Carrying > 0. Liga pelo efeito BagGlow e também pelo atributo
-- Carrying de cada personagem (o efeito pode chegar antes do atributo, ou se perder, e quem entra depois não o
-- recebe). Um brilho por personagem (glowing).
local glowing: { [Instance]: boolean } = setmetatable({}, weak) :: any
local function carrying(character: Instance): boolean
	return (tonumber(character:GetAttribute("Carrying")) or 0) > 0
end

local function startGlow(character: Model)
	if glowing[character] or lowGfx() then
		return
	end
	local cfg = F.BagGlow
	glowing[character] = true
	task.spawn(function()
		-- o malote é posto nas costas logo depois do atributo: espera um pouco por ele
		local bag = character:FindFirstChild("MaloteBack") or character:WaitForChild("MaloteBack", cfg.WaitBag)
		local body = bag and (if bag:IsA("Model") then bag.PrimaryPart or bag:FindFirstChildWhichIsA("BasePart", true) else bag)
		if not (body and body:IsA("BasePart")) or not carrying(character) then
			glowing[character] = nil
			return
		end
		local color = rgb(cfg.Color)
		local light = Instance.new("PointLight")
		light.Color = color
		light.Range = cfg.Range
		light.Brightness = cfg.Brightness
		light.Parent = body
		local sparkles = emitter(body, color, 0.5, 0.8, 3, cfg.Rate)
		local conn: RBXScriptConnection? = nil
		local done = false
		local function cleanup()
			if done then
				return
			end
			done = true
			glowing[character] = nil
			if conn then
				conn:Disconnect()
			end
			light:Destroy()
			sparkles:Destroy()
		end
		conn = character:GetAttributeChangedSignal("Carrying"):Connect(function()
			if not carrying(character) then
				cleanup()
			end
		end)
		body.Destroying:Connect(cleanup)
		task.delay(cfg.MaxTime, cleanup)
	end)
end

handlers.BagGlow = function(_, _, _, fancy, at)
	if not fancy or typeof(at) ~= "Instance" or not at:IsA("Model") then
		return
	end
	local character = at :: Model
	task.spawn(function()
		-- o efeito pode chegar antes do atributo Carrying: espera ele um pouco
		local waited = 0
		while not carrying(character) and waited < F.BagGlow.WaitBag do
			waited += task.wait(0.1)
		end
		if carrying(character) then
			startGlow(character)
		end
	end)
end

-- todo personagem: Carrying > 0 liga o brilho (quem entrou depois também vê)
local function watchCarrying(character: Model)
	character:GetAttributeChangedSignal("Carrying"):Connect(function()
		if carrying(character) then
			startGlow(character)
		end
	end)
	if carrying(character) then
		startGlow(character)
	end
end

local function watchPlayer(other: Player)
	if other.Character then
		watchCarrying(other.Character)
	end
	other.CharacterAdded:Connect(watchCarrying)
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------
function FX.Play(name: string, at: any, extra: any)
	if type(name) ~= "string" then
		return
	end
	local pos, part = resolve(at)
	if not pos then
		return
	end
	local handler = handlers[name]
	if not handler and string.sub(name, 1, 4) == "Hit_" then
		handler = handlers.Hit
	end
	local stopping = type(extra) == "table" and (extra.stop == true or extra.on == false)
	local template = false
	if not stopping then
		if name ~= "Siren" then -- a sirene é um laço do alarme (handlers.Siren), não um toque por pedido
			FX.Sound(name, pos)
		end
		nearShake(name, pos)
		template = playTemplate(name, pos)
	end
	if handler then
		handler(pos, part, if type(extra) == "table" then extra else nil, not template and not lowGfx(), at, name)
	end
end

function FX.Start()
	Players.PlayerAdded:Connect(watchPlayer)
	for _, other in Players:GetPlayers() do
		watchPlayer(other)
	end
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Effect") :: UnreliableRemoteEvent
	remote.OnClientEvent:Connect(function(name: any, at: any, extra: any)
		local ok, err = pcall(FX.Play, name, at, extra)
		if not ok and not warned[tostring(name)] then
			warned[tostring(name)] = true
			warn("[FX]", name, err)
		end
	end)
end

return FX
