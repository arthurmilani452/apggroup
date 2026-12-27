--[[
	FX (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Todos os efeitos de tela que o servidor pede por Remotes.Effect (name, at, extra), só na tela do jogador:
	  • FX.Start()               - liga o Remotes.Effect
	  • FX.Play(name, at, extra) - se existir ReplicatedStorage/VFX/<name>, clona em `at`, chama :Emit(EmitCount) nos emissores
	                               e apaga depois; senão usa a versão em código abaixo
	  • FX.Sound(name, pos?, volume?, speed?) - toca Config.Sounds[name] (sem ID = mudo)
	  • FX.Puff(at, kind, share?) - um punhado de partículas (vapor, faísca, poeira)
	  • FX.SkateTrail(model, on) - o risco do skate que já está ligado para de nascer (no pulo) e volta (no chão)
	Todo efeito também toca o som do nome e dá uma tremida pequena se acontece perto do jogador (Config.FX.ShakeRange).
	"Gráficos baixos" (atributo LowGfx do jogador): não cria partículas nem luzes; mantém sons, estrelas, balões e anéis (e o
	farol da sirene sem luz).
	Nomes: Siren, Pistons, Decoder, Dizzy, Swing, Hit_<arma|Guard>, Throw, Tracer, Shout, CameraSpot, Laser, CashRain, BagGlow, Bounce, Flip,
	Notas (e, só com som e o modelo do VFX Studio, Tchaching e Gaveta). Da fuga (F-7; quem pede é o EscapeFX): Smoke, Slip, HideShake,
	SewerBurst e SkateTrail. Do labirinto (quem pede é o MazeFX): HedgeShake.
	Corpo (F-7, o BodyAnim toca): Swing é o golpe de outro jogador (quem ataca já viu o seu na hora do clique); o Hit_Guard faz o
	segurança mais perto bater; o Dizzy balança o segurança tonto (o dos jogadores segue o atributo Knocked, no BodyAnim).
	Armas: Swing, Throw, Tracer e Hit_<arma> passam antes pelo FX.Weapon (WeaponFX.On, que o ClientMain põe aqui): ele desenha o de cada
	arma quando ela chega no alvo. O que está aqui é o desenho simples, para quando ele não cuida.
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
local Formulas = require(Shared:WaitForChild("Formulas"))
local EscapeFxRules = require(Shared:WaitForChild("EscapeFxRules"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local SoundRules = require(Shared:WaitForChild("SoundRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))

local FX = {}
FX.GuardSwing = nil :: ((Model) -> string?)? -- o golpe de cada segurança da casa (o HomeKeeper põe aqui)
FX.GuardSound = nil :: ((any) -> any)? -- o som da arma de cada policial e segurança: { Sound, Volume, Speed } (o GuardLife põe aqui)
FX.Weapon = nil :: ((string, any, any) -> boolean)? -- quem desenha as armas (WeaponFX.On); true = ele cuida deste aviso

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

-- Sound em SoundService (sem posição) ou numa peça no ponto (3D). volume multiplica o de sempre; speed acelera (e afina) o som
function FX.Sound(name: string, pos: Vector3?, volume: number?, speed: number?)
	local id = Config.Sounds[name]
	if type(id) ~= "string" or id == "" then
		return
	end
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = Config.Sounds.Volume * (volume or 1)
	s.PlaybackSpeed = speed or 1
	if pos then
		s.RollOffMaxDistance = Config.Sounds.MaxDistance
		s.Parent = anchorPart(pos, 8)
	else
		s.Parent = SoundService
	end
	s:Play()
	Debris:AddItem(s, 8)
end

-- um punhado de partículas que sai de `at` para onde ele olha (vapor, faísca, poeira). kind = { Texture, Count, Life, Speed, Spread, Size, Alpha,
-- Color, Glow, Rise, Drag }, como os do Config.FX.Door; share = a parte dele que sai (gráficos baixos: F.LowPuff disso)
function FX.Puff(at: CFrame, kind: any, share: number?)
	local p = anchorPart(at.Position, kind.Life + 0.3)
	p.Name = "FxPuff"
	p.CFrame = at
	local e = Instance.new("ParticleEmitter")
	e.Texture = kind.Texture
	e.Rate = 0
	e.EmissionDirection = Enum.NormalId.Front
	e.Lifetime = NumberRange.new(kind.Life * 0.6, kind.Life)
	e.Speed = NumberRange.new(kind.Speed * 0.4, kind.Speed)
	e.SpreadAngle = Vector2.new(kind.Spread, kind.Spread)
	e.Size = fade(kind.Size[1], kind.Size[2])
	e.Transparency = fade(kind.Alpha, 1)
	e.Color = ColorSequence.new(rgb(kind.Color))
	e.LightEmission = kind.Glow
	e.Acceleration = Vector3.new(0, kind.Rise, 0)
	e.Drag = kind.Drag
	e.Rotation = NumberRange.new(0, 360)
	e.Parent = p
	e:Emit(math.ceil(kind.Count * (share or 1) * (if lowGfx() then F.LowPuff else 1)))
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
-- seconds: o efeito dura isto (a nuvem): os emissores ligados do modelo param a tempo de a última partícula sumir junto
local function playTemplate(name: string, at: Vector3 | CFrame, seconds: number?): boolean
	local frame = if typeof(at) == "CFrame" then at else CFrame.new(at :: Vector3)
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
		clone.CFrame = frame
	elseif clone:IsA("Model") then
		clone:PivotTo(frame)
	else
		local anchor = anchorPart(frame.Position, 60) -- quem apaga é o Debris do fim, no tempo certo
		anchor.CFrame = frame
		holder = anchor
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
			if seconds then
				task.delay(math.max(0.1, seconds - d.Lifetime.Max), function()
					d.Enabled = false
				end)
			end
		elseif d:IsA("Beam") then
			d.Enabled = true
			task.delay(0.3, function()
				if d.Parent then
					d.Enabled = false
				end
			end)
		end
	end
	if seconds then
		life = math.max(life, seconds)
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
	if model:IsA("Model") and not Players:GetPlayerFromCharacter(model) and not (extra and extra.body == false) then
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
handlers.Hit = function(pos, _, extra, fancy, _, name)
	if name == "Hit_Guard" then
		local by = if type(extra) == "table" then extra.by else nil -- o segurança da casa diz quem bateu: cada um tem o golpe da arma dele
		local guard = if typeof(by) == "Instance" and by:IsA("Model") then by else guardNear(pos)
		if guard then
			BodyAnim.Play(guard, FX.GuardSwing and FX.GuardSwing(guard) or "Punch")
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

-- O segurança viu um ladrão: a cara de bravo em cima da cabeça dele (o Mood usa este módulo: o require fica para a hora)
handlers.Shout = function(_, part)
	if part then
		if part.Parent and part.Parent:IsA("Model") then
			BodyAnim.Play(part.Parent, "Shout") -- (só quem tem o jeito dele de gritar: o pasteleiro)
		end
		require(script.Parent:WaitForChild("Mood")).Pop("Bravo", part, nil, true)
	end
end

-- a porta da sala das câmeras, por onde entra e sai o reforço (o StaffDoor usa este módulo: o require fica para a hora)
handlers.BackDoor = function(_, part, extra)
	require(script.Parent:WaitForChild("StaffDoor")).Open(part, extra ~= nil and extra.out == true)
end

-- a porta da rua, por dentro da casa: o segurança contratado com alguém no salão chega por ela, e o de antes vai embora
handlers.HomeDoor = function(pos, _, extra)
	require(script.Parent:WaitForChild("StaffDoor")).Home(pos, extra ~= nil and extra.out == true)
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
		-- escondido na lixeira ou no bueiro (o servidor apaga o personagem): o brilho não pode entregar onde ele está
		local function dim()
			local shown = character:GetAttribute("Hidden") ~= true
			light.Enabled = shown
			sparkles.Enabled = shown
		end
		local hiddenConn = character:GetAttributeChangedSignal("Hidden"):Connect(dim)
		dim()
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
			hiddenConn:Disconnect()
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
-- A fuga (F-7): a nuvem, o escorregão, o esconderijo, o bueiro e o skate. O modelo ReplicatedStorage/VFX/<nome> toca no lugar.
-- Gráficos baixos: a nuvem com menos bolas (ela conta algo do jogo: não some), a casca e a tampa; nenhuma folha, gota ou estrela.
---------------------------------------------------------------------
local X = F.Escape

local function calm(): boolean
	return player:GetAttribute("LessMotion") == true
end

-- os enfeites que se mexem: um laço só, que existe enquanto há algum. step(t) devolve false quando acabou
type Loop = { t0: number, step: (number) -> boolean, done: (() -> ())? }
local loops: { Loop } = {}
local loopConn: RBXScriptConnection? = nil
local function animate(step: (number) -> boolean, done: (() -> ())?)
	table.insert(loops, { t0 = os.clock(), step = step, done = done })
	if loopConn then
		return
	end
	loopConn = RunService.Heartbeat:Connect(function()
		local now = os.clock()
		for i = #loops, 1, -1 do
			local loop = loops[i]
			local ok, on = pcall(loop.step, now - loop.t0)
			if not ok and not warned.animate then
				warned.animate = true
				warn("[FX] fuga:", on)
			end
			if not ok or not on then
				table.remove(loops, i)
				if loop.done then
					loop.done()
				end
			end
		end
		if #loops == 0 and loopConn then
			loopConn:Disconnect()
			loopConn = nil
		end
	end)
end

local function prop(parent: Instance, size: Vector3, color: { number }, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Material = Enum.Material.SmoothPlastic
	if shape then
		p.Shape = shape
	end
	p.Size = size
	p.Color = rgb(color)
	p.Parent = parent
	return p
end

-- a pasta dos enfeites da tela (o EscapeFX põe a cópia do boneco e a bomba aqui)
function FX.Folder(): Folder
	return folder()
end

-- um bloco (ou bola, ou cilindro) só de enfeite, do mesmo jeito
FX.Block = prop

-- o modelo de ReplicatedStorage/VFX/<name> (feito no VFX Studio), se existir, virado como `at`: true = tocou (ou os gráficos são baixos)
function FX.Template(name: string, at: CFrame, seconds: number?): boolean
	return playTemplate(name, at, seconds)
end

-- um modelo do Blender só de enfeite (ancorado, sem tocar em nada), ou nil se ele não foi enviado
function FX.Prop(name: string): Model?
	local list = ReplicatedStorage:FindFirstChild("Models3D")
	local from = list and list:FindFirstChild(name)
	if not (from and from:IsA("Model")) then
		return nil
	end
	local model = from:Clone()
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.CastShadow = false
		end
	end
	return model
end

-- o mesmo, com o pivô de volta na origem do desenho (a peça Pivot): o que chega ao jogo tem o pivô no meio da caixa (Game/Models)
function FX.Made(name: string): Model?
	local model = FX.Prop(name)
	local pivot = model and model:FindFirstChild("Pivot", true)
	if model and pivot and pivot:IsA("BasePart") then
		model.PrimaryPart = nil
		model.WorldPivot = pivot.CFrame
		pivot:Destroy()
	end
	return model
end

-- atira um enfeite para o ar: cai no chão (`floor`), dá um pulinho e some no fim de `life`
function FX.Toss(thing: Model | BasePart, from: CFrame, velocity: Vector3, spin: Vector3, life: number, floor: number)
	local pv = thing :: PVInstance
	pv:PivotTo(from)
	pv.Parent = folder()
	Debris:AddItem(pv, life + 1)
	local at, v, last, turn = from.Position, velocity, 0, Vector3.zero
	animate(function(t: number): boolean
		local dt = math.min(t - last, 0.05)
		last = t
		v += Vector3.new(0, -70 * dt, 0)
		at += v * dt
		if at.Y < floor then
			at = Vector3.new(at.X, floor, at.Z)
			v = Vector3.new(v.X * 0.4, math.abs(v.Y) * 0.35, v.Z * 0.4)
			spin *= 0.4
		end
		turn += spin * dt
		pv:PivotTo(CFrame.new(at) * from.Rotation * CFrame.Angles(turn.X, turn.Y, turn.Z))
		return t < life and pv.Parent ~= nil
	end, function()
		pv:Destroy()
	end)
end

-- a nuvem de fumaça: bolas grandes e fofas. `pos` é o chão no meio dela; extra.seconds, extra.radius e extra.colors (a roxa, da Dona Fumaça)
handlers.Smoke = function(pos, _, extra, fancy)
	local low = lowGfx()
	if not fancy and not low then
		return -- o modelo do VFX Studio tocou
	end
	local cfg = X.Smoke
	local seconds = math.clamp(tonumber(extra and extra.seconds) or 6, 0.5, 30)
	local radius = math.clamp(tonumber(extra and extra.radius) or cfg.Radius, 2, 30)
	local still = calm()
	local colors = if extra and type(extra.colors) == "table" then extra.colors else cfg.Colors
	local cloud = Instance.new("Model")
	cloud.Name = "Smoke"
	local list = EscapeFxRules.Cloud(if low then cfg.LowBalls else cfg.Balls)
	local balls: { Part } = {}
	for i, b in list do
		local p = prop(cloud, Vector3.one * 0.1, colors[b.Layer], Enum.PartType.Ball)
		p.Transparency = 1
		balls[i] = p
	end
	cloud.Parent = folder()
	Debris:AddItem(cloud, seconds + 2)
	local settled = false
	local alpha = cfg.Alpha
	animate(function(t: number): boolean
		local camera = workspace.CurrentCamera
		-- quem está dentro da nuvem enxerga através dela
		local inside = camera ~= nil and (camera.CFrame.Position - (pos + Vector3.new(0, radius * 0.45, 0))).Magnitude < radius * 1.1
		local goal = if inside then cfg.Inside else cfg.Alpha
		local moving = math.abs(goal - alpha) > 0.01
		alpha += (goal - alpha) * 0.15
		-- parada (gráficos baixos ou menos movimento): só mexe ao nascer, ao sumir e quando a câmera entra ou sai
		if (low or still) and settled and not moving and t < seconds - cfg.Fade then
			return true
		end
		for i, b in list do
			local size, gone = EscapeFxRules.Puff(t, seconds, b.Order * cfg.Stagger, cfg, still)
			local breath = if low or still then 0 else math.sin(t * 1.7 + b.Order * 1.3) * 0.03
			local d = math.max(0.1, 2 * b.R * radius * size * (1 + breath))
			local p = balls[i]
			p.Size = Vector3.new(d, d, d)
			local lift = if still then 0 else gone * radius * 0.25
			p.CFrame = CFrame.new(pos + Vector3.new(b.X * radius, b.Y * radius * (0.6 + 0.4 * size) + lift + breath * radius * 0.4, b.Z * radius))
			p.Transparency = if size <= 0 then 1 else alpha + (1 - alpha) * gone
		end
		settled = t > cfg.Pop + #list * cfg.Stagger
		return t < seconds and cloud.Parent ~= nil
	end, function()
		cloud:Destroy()
	end)
end

local function peelProp(): Model
	local model = FX.Prop("CascaBanana")
	if model then
		return model
	end
	local made = Instance.new("Model")
	for k = 0, 2 do -- sem o modelo do Blender: três gomos redondos
		prop(made, Vector3.new(1.1, 0.35, 0.5), X.Slip.Color, Enum.PartType.Ball).CFrame = CFrame.Angles(0, k * math.pi * 2 / 3, 0.35) * CFrame.new(0.5, 0, 0)
	end
	return made
end

-- o escorregão: estrelinhas e a casca voando (extra.peel = false: só as estrelinhas)
handlers.Slip = function(pos, _, extra, fancy)
	local cfg = X.Slip
	if not fancy and not lowGfx() then
		return
	end
	if not (extra and extra.peel == false) then
		local a = math.random() * math.pi * 2
		FX.Toss(peelProp(), CFrame.new(pos + Vector3.new(0, 0.6, 0)), Vector3.new(math.cos(a) * 7, cfg.Up, math.sin(a) * 7), Vector3.new(9, 4, 6), cfg.Life, pos.Y + 0.3)
	end
	if fancy then
		local stars = burst(pos + Vector3.new(0, 1.2, 0), rgb(cfg.Color), 0.9, cfg.Stars, 18, 0.8)
		stars.Acceleration = Vector3.new(0, -24, 0)
	end
end

-- o modelo da lixeira ou do arbusto que está ali (a peça do esconderijo é fantasma); guardado, porque procurar olha o mapa todo
local shaken: { [Instance]: Model | false } = setmetatable({}, weak) :: any
local function hideoutModel(pos: Vector3, place: BasePart?, kind: string?): Model?
	local known = place and shaken[place]
	if known ~= nil and (known == false or (known :: Model).Parent) then
		return known or nil
	end
	local best: Model?, bestDist = nil, X.HideShake.Reach
	for _, d in workspace:GetDescendants() do
		if d.Name == "Model3D" and d:IsA("Model") and d.Parent then
			local label = d.Parent:GetAttribute("Model3D")
			if type(label) == "string" and string.find(label, kind or "", 1, true) then
				local at = d:GetPivot().Position
				local dist = Vector2.new(at.X - pos.X, at.Z - pos.Z).Magnitude
				if dist < bestDist then
					best, bestDist = d, dist
				end
			end
		end
	end
	if place then
		shaken[place] = best or false
	end
	return best
end

local shaking: { [Instance]: boolean } = setmetatable({}, weak) :: any
-- a lixeira ou o arbusto treme a partir de `wait` s; na lixeira, a tampa (as peças Lid_ do modelo) abre já e bate em `hold` s, junto com o
-- tremor. Com menos movimento, só a tampa abre e fecha. turn = para onde ela balança (o eixo é o X dele); sem ele, o do mundo
local function rattle(model: Model, wait: number, hold: number, turn: CFrame?)
	if shaking[model] then
		return
	end
	shaking[model] = true
	local cfg = X.HideShake
	local rest = model:GetPivot()
	local box, size = model:GetBoundingBox()
	local foot = CFrame.new(box.Position - Vector3.new(0, size.Y / 2, 0)) * (turn or CFrame.identity)
	local from = foot:ToObjectSpace(rest)
	local angle = if calm() then 0 else math.rad(cfg.Angle)
	local hinge = CFrame.new(Vector3.new(table.unpack(cfg.Lid.Hinge)) * model:GetScale())
	local lid: { [BasePart]: CFrame } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 4) == "Lid_" then
			lid[d] = (rest * hinge):ToObjectSpace(d.CFrame)
		end
	end
	local function put(pivot: CFrame, open: number)
		model:PivotTo(pivot)
		for part, offset in lid do
			part.CFrame = pivot * hinge * CFrame.Angles(math.rad(open), 0, 0) * offset
		end
	end
	local last = math.max(wait + cfg.Time, if next(lid) then hold + 2 * cfg.Lid.Down else 0)
	animate(function(t: number): boolean
		if t >= last or not model.Parent then
			return false
		end
		local s = t - wait
		local a = if s > 0 then angle * math.max(0, 1 - s / cfg.Time) * math.sin(s * 34) else 0
		put(foot * CFrame.Angles(a, 0, a * 0.6) * from, EscapeFxRules.Lid(t, hold, cfg.Lid))
		return true
	end, function()
		if model.Parent then
			put(rest, 0)
		end
		shaking[model] = nil
	end)
end

-- alguém está pulando na lixeira: a tampa fica aberta `seconds` s, até a pessoa cair lá dentro, e só então bate e a lixeira treme (o
-- HideShake da chegada solta a poeira). `at` = a peça do esconderijo
function FX.OpenLid(at: any, kind: string?, seconds: number)
	local pos, part = resolve(at)
	local model = if pos then hideoutModel(pos, part, kind) else nil
	if model then
		rattle(model, seconds, seconds)
	end
end

-- as folhas que saltam em volta de `pos` e caem `down` studs abaixo dele
local function leaves(pos: Vector3, down: number)
	local cfg = X.HideShake
	for i = 1, cfg.Leaves do
		local leaf = prop(folder(), Vector3.new(0.55, 0.09, 0.32), cfg.Leaf[i % #cfg.Leaf + 1], Enum.PartType.Ball)
		local a = i / cfg.Leaves * math.pi * 2 + math.random()
		local out = 5 + math.random() * 5
		FX.Toss(leaf, CFrame.new(pos + Vector3.new(math.cos(a), 0.6, math.sin(a))), Vector3.new(math.cos(a) * out, 14 + math.random() * 8, math.sin(a) * out), Vector3.new(6, 8, 3), 0.9, pos.Y - down)
	end
end

-- alguém atravessou uma cerca falsa do labirinto (MazeFX): ela treme, solta folhas e faz barulho. `at` = a Passagem dela; extra.At = onde a pessoa está
handlers.HedgeShake = function(pos, part, extra, fancy)
	local where = extra and extra.At
	where = if typeof(where) == "Vector3" then where else pos
	FX.Sound("HideIn", where)
	local model = if calm() or lowGfx() then nil else hideoutModel(pos, part, "SebeFalsa")
	if model then
		local along = part and part.Size.Z > part.Size.X -- ela balança para os lados do corredor, e não no comprido dela
		rattle(model, 0, X.HideShake.Lid.Pop, if part then part.CFrame.Rotation * CFrame.Angles(0, if along then math.pi / 2 else 0, 0) else nil)
	end
	if fancy then
		leaves(where, 2.9)
	end
end

-- alguém entrou ou saiu: a lixeira (ou o arbusto) treme e solta folhas ou poeira. `at` = a peça do esconderijo; extra.kind
handlers.HideShake = function(pos, part, extra, fancy)
	if not fancy and not lowGfx() then
		return
	end
	local cfg = X.HideShake
	local kind = extra and extra.kind
	kind = if type(kind) == "string" then kind else (part and part:GetAttribute("Kind"))
	local model = if calm() and kind ~= "Lixeira" then nil else hideoutModel(pos, part, if type(kind) == "string" then kind else nil)
	if model then
		rattle(model, 0, cfg.Lid.Pop)
	end
	if not fancy then
		return
	end
	if kind == "Arbusto" then
		leaves(pos, 1.4)
	else
		local dust = burst(pos + Vector3.new(0, 1.2, 0), rgb(cfg.Dust), 2.2, cfg.Leaves, 7, 0.9) -- na boca da lixeira
		dust.LightEmission = 0
	end
end

-- a tampa do bueiro (o aro, o fundo e as barras do mapa, numa peça que se mexe)
local function sewerLid(): Model
	local cfg = X.SewerBurst
	local lid = Instance.new("Model")
	lid.Name = "SewerLid"
	local disc = prop(lid, Vector3.new(cfg.Thick, cfg.Lid, cfg.Lid), cfg.Rim, Enum.PartType.Cylinder)
	disc.CFrame = CFrame.Angles(0, 0, math.pi / 2)
	for k = -2, 2 do
		local off = k * 0.42
		local bar = prop(lid, Vector3.new(0.2, 0.08, 2 * math.sqrt((cfg.Lid * 0.42) ^ 2 - off * off)), cfg.Bar)
		bar.CFrame = CFrame.new(off, cfg.Thick / 2 + 0.03, 0)
	end
	lid.PrimaryPart = disc
	lid.WorldPivot = CFrame.identity
	disc.PivotOffset = disc.CFrame:Inverse()
	return lid
end

-- o bueiro: a tampa salta girando, com respingos (a saída), ou desliza para o lado e volta em extra.seconds (extra.slide: a entrada).
-- O buraco escuro aparece por cima da grade do mapa enquanto a tampa está fora do lugar
handlers.SewerBurst = function(pos, _, extra, fancy)
	local cfg = X.SewerBurst
	local slide = extra ~= nil and extra.slide == true
	local seconds = math.clamp(tonumber(extra and extra.seconds) or cfg.Life, 0.6, 20)
	local hole = prop(folder(), Vector3.new(0.06, cfg.Lid * 0.82, cfg.Lid * 0.82), cfg.Hole, Enum.PartType.Cylinder)
	hole.Name = "SewerHole"
	hole.CFrame = CFrame.new(pos + Vector3.new(0, 0.1, 0)) * CFrame.Angles(0, 0, math.pi / 2)
	Debris:AddItem(hole, seconds + 1)
	local lid = sewerLid()
	lid.Parent = folder()
	Debris:AddItem(lid, seconds + 1)
	local still = calm()
	local home = CFrame.new(pos + Vector3.new(0, 0.12 + cfg.Thick / 2, 0))
	local up = cfg.Up
	local air = if slide or still then 0 else math.min(2 * up / 70, seconds * 0.8)
	animate(function(t: number): boolean
		if slide or still then
			-- abre em 0,2 s, fica de lado e fecha no fim
			local k = math.clamp(math.min(t, seconds - t) / 0.2, 0, 1)
			k = k * k * (3 - 2 * k)
			lid:PivotTo(home * CFrame.new(cfg.Lid * 0.95 * k, 0, 0) * CFrame.Angles(0, k * 0.8, 0))
		else
			local u = math.clamp(t / air, 0, 1)
			local drop = up * u * air * (1 - u) -- sobe e volta ao mesmo lugar
			lid:PivotTo(home * CFrame.new(math.sin(u * math.pi) * 1.6, drop, 0) * CFrame.Angles(u * math.pi * 4, 0, u * math.pi * 2))
		end
		return t < seconds and lid.Parent ~= nil
	end, function()
		lid:Destroy()
		hole:Destroy()
	end)
	if not fancy then
		return
	end
	for i = 1, if slide then cfg.Drops // 3 else cfg.Drops do
		local s = 0.25 + math.random() * 0.3
		local drop = prop(folder(), Vector3.one * s, cfg.Water, Enum.PartType.Ball)
		drop.Transparency = 0.25
		local a = i * 2.4
		local out = 3 + math.random() * 5
		FX.Toss(drop, CFrame.new(pos + Vector3.new(0, 0.4, 0)), Vector3.new(math.cos(a) * out, 16 + math.random() * 12, math.sin(a) * out), Vector3.zero, 0.8, pos.Y + 0.1)
	end
end

-- o risco atrás do skate: extra.on = true liga no personagem, false desliga. O modelo VFX/SkateTrail (se existir) fica ligado atrás dele
local trails: { [Instance]: { Instance } } = setmetatable({}, weak) :: any

-- no ar ele não nasce: a fita em pé, entre a câmera e quem cai do pulo, vira um paredão de luz na cara de quem joga
function FX.SkateTrail(model: Instance, on: boolean)
	for _, d in trails[model] or {} do
		local all = d:GetDescendants()
		table.insert(all, d)
		for _, e in all do
			if e:IsA("Trail") or e:IsA("ParticleEmitter") or e:IsA("Beam") then
				e.Enabled = on
			end
		end
	end
end

handlers.SkateTrail = function(_, _, extra, _, at)
	local old = trails[at]
	if old then
		trails[at] = nil
		for _, d in old do
			d:Destroy()
		end
	end
	local root = typeof(at) == "Instance" and at:FindFirstChild("HumanoidRootPart")
	if not (extra and extra.on == true) or lowGfx() or not (root and root:IsA("BasePart")) then
		return
	end
	local humanoid = at:FindFirstChildOfClass("Humanoid")
	local feet = root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 2)
	-- deitada no chão e um pouco atrás do rabo: alta, colada nele e de frente para a câmera, a fita vista por trás virava uma bola branca de luz
	local behind = CFrame.new(0, -feet + 0.14, 2.9)
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	local tpl = vfx and vfx:FindFirstChild("SkateTrail")
	-- o estilo do skate (a loja de Robux) manda nas cores, na largura e nas faíscas; o efeito do dono é só do skate de sempre: quem
	-- comprou um rastro tem de ver o que comprou
	local styles = Config.Store.Skates
	local classic = styles.Styles[styles.Order[1]]
	local style = styles.Styles[at:GetAttribute("SkateStyle") or ""] or classic
	if tpl and style == classic then
		local clone = tpl:Clone()
		local all = clone:GetDescendants()
		table.insert(all, clone)
		for _, d in all do
			if d:IsA("BasePart") then
				d.CanCollide, d.CanTouch, d.CanQuery, d.Massless, d.Anchored = false, false, false, true, false
			elseif d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Beam") then
				d.Enabled = true
			end
		end
		local first = if clone:IsA("BasePart") then clone else clone:FindFirstChildWhichIsA("BasePart", true)
		if first then
			-- as outras peças seguem a primeira, na posição em que foram desenhadas
			for _, d in all do
				if d:IsA("BasePart") then
					local weld = Instance.new("Weld")
					weld.Part0, weld.Part1 = root, d
					weld.C0 = behind * first.CFrame:ToObjectSpace(d.CFrame)
					weld.Parent = d
				end
			end
			clone.Parent = folder()
			trails[at] = { clone }
		else
			clone.Parent = root
			trails[at] = { clone }
		end
		return
	end
	local cfg = style.Trail
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.CFrame = behind * CFrame.new(-cfg.Width / 2, 0, 0)
	a1.CFrame = behind * CFrame.new(cfg.Width / 2, 0, 0)
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Lifetime = cfg.Life
	trail.MinLength = 0.2
	trail.LightEmission = 0.3
	local keys = {}
	for i, hex in cfg.Colors do
		table.insert(keys, ColorSequenceKeypoint.new((i - 1) / (#cfg.Colors - 1), Color3.fromHex(hex)))
	end
	trail.Color = ColorSequence.new(keys)
	trail.FaceCamera = false
	-- nasce fina e invisível, abre e firma longe da prancha, e termina em ponta
	trail.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.1, 0.6),
		NumberSequenceKeypoint.new(0.28, cfg.Clear),
		NumberSequenceKeypoint.new(0.6, 0.3 + cfg.Clear / 2),
		NumberSequenceKeypoint.new(1, 1),
	})
	trail.WidthScale = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.12),
		NumberSequenceKeypoint.new(0.12, 0.55),
		NumberSequenceKeypoint.new(0.3, 1),
		NumberSequenceKeypoint.new(1, 0.1),
	})
	a0.Parent, a1.Parent, trail.Parent = root, root, root
	trails[at] = { trail, a0, a1 }
	local spark = style.Spark
	if spark then
		local from = Instance.new("Attachment")
		from.CFrame = behind * CFrame.new(0, 0.16, -0.3) -- rente ao rabo da prancha
		local e = emitter(from, Color3.fromHex(spark.Color), spark.Size, spark.Life, 2, spark.Rate)
		e.Acceleration = Vector3.new(0, spark.Rise, 0)
		from.Parent = root
		table.insert(trails[at], from)
	end
end

---------------------------------------------------------------------
-- A loja de Robux: o fogo de artifício da festa e o brilho da pose do VIP
---------------------------------------------------------------------

-- `pos` é o ponto do estouro: o foguete sobe até lá com um rabo de faísca e abre em duas cores (extra.outer e extra.inner, "#RRGGBB")
handlers.Firework = function(pos, _, extra, fancy)
	local cfg = Config.Store.Party
	if not extra or (not fancy and not lowGfx()) then
		return -- o modelo do VFX Studio tocou no lugar
	end
	local outer, inner = Color3.fromHex(extra.outer), Color3.fromHex(extra.inner)
	local rocket = anchorPart(pos - Vector3.new(0, pos.Y * 0.8, 0), cfg.Rise + 2)
	local tail = emitter(rocket, inner, 0.7, 0.5, 2, if lowGfx() then 14 else 46)
	TweenService:Create(rocket, TweenInfo.new(cfg.Rise, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = CFrame.new(pos) }):Play()
	task.delay(cfg.Rise, function()
		tail.Enabled = false
		local n = if lowGfx() then cfg.Sparks // 4 else cfg.Sparks
		for _, layer in { { outer, 1, 1 }, { inner, 0.5, 0.6 } } do
			local color, reach, share = layer[1], layer[2], layer[3]
			local e = burst(pos, color, cfg.Size * (0.6 + 0.4 * reach), math.floor(n * share), cfg.Speed * reach, cfg.Life)
			e.Speed = NumberRange.new(cfg.Speed * reach * 0.85, cfg.Speed * reach) -- quase todas na mesma pressa: abre em bola
			e.Drag = 2.4
			e.Acceleration = Vector3.new(0, -9, 0)
		end
	end)
end

handlers.VipPose = function(_, _, _, fancy, at)
	local root = typeof(at) == "Instance" and at:FindFirstChild("HumanoidRootPart")
	if not fancy or not root or not root:IsA("BasePart") then
		return
	end
	local gold, light = Color3.fromHex(Config.Store.Vip.Gold), Color3.fromHex(Config.Store.Vip.Light)
	burst(root.Position, light, 0.5, 14, 12, 0.7)
	task.delay(0.84, function() -- a queda no joelho
		if root.Parent then
			burst(root.Position - Vector3.new(0, 1.6, 0), gold, 0.8, 34, 20, 0.9)
		end
	end)
end

---------------------------------------------------------------------
-- As poças da Cidade Neon (Config.Puddles): o espirro do pé de quem corre (PuddleStep) e o do policial que caiu (PuddleSplash)
---------------------------------------------------------------------

-- um anel que abre na água e some
local function ripple(pos: Vector3, wide: number, wait: number)
	local cfg = Config.Puddles.Splash
	local p = prop(folder(), Vector3.new(wide, 0.02, wide), cfg.Light)
	p.Name = "PuddleRing"
	p.Transparency = 1
	p.CFrame = CFrame.new(pos + Vector3.new(0, 0.04, 0))
	Debris:AddItem(p, wait + cfg.RingTime + 0.5)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Top
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 30
	gui.LightInfluence = 0
	local ring = Instance.new("Frame")
	ring.AnchorPoint = Vector2.new(0.5, 0.5)
	ring.Position = UDim2.fromScale(0.5, 0.5)
	ring.Size = UDim2.fromScale(0.08, 0.08)
	ring.BackgroundTransparency = 1
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = ring
	local line = Instance.new("UIStroke")
	line.Color = rgb(cfg.Light)
	line.Thickness = 6
	line.Transparency = 1
	line.Parent = ring
	ring.Parent = gui
	gui.Parent = p
	task.delay(wait, function()
		line.Transparency = 1 - cfg.RingAlpha
		local open = TweenInfo.new(cfg.RingTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		TweenService:Create(ring, open, { Size = UDim2.fromScale(0.94, 0.94) }):Play()
		TweenService:Create(line, open, { Transparency = 1, Thickness = 3 }):Play()
	end)
end

-- `pos` é a água embaixo do pé (ou das costas): os anéis, as gotas em coroa (umas altas, outras baixas) e, no tombo, os jatos de borrifo em volta
handlers.PuddleSplash = function(pos, _, _, fancy, _, name)
	if not fancy then
		return -- gráficos baixos, ou o modelo do VFX Studio tocou
	end
	local cfg = Config.Puddles.Splash
	local fell = name ~= "PuddleStep"
	local power = if fell then Config.Puddles.Fall else Config.Puddles.Step
	ripple(pos, cfg.Ring * math.sqrt(power), 0)
	if fell then
		ripple(pos, cfg.Ring * 0.7, 0.16)
	end
	if calm() then
		return
	end
	local count, share = math.ceil(cfg.Drops * power), 0.5 + 0.5 * power
	local first = math.random() * math.pi * 2
	for i = 1, count do
		local a = first + (i + math.random() * 0.5) / count * math.pi * 2
		local thick = cfg.Size[1] + (cfg.Size[2] - cfg.Size[1]) * math.random() * share
		local out = (cfg.Out[1] + (cfg.Out[2] - cfg.Out[1]) * math.random()) * share
		local up = (cfg.Up[1] + (cfg.Up[2] - cfg.Up[1]) * math.random()) * share * (if i % 2 == 0 then 1 else 0.55)
		local drop = prop(folder(), Vector3.new(thick, thick * cfg.Long, thick), if i % 3 == 0 then cfg.Light else cfg.Color)
		drop.Name = "PuddleDrop"
		drop.Transparency = cfg.Alpha
		local round = Instance.new("SpecialMesh") -- a bola do Roblox não estica; esta estica
		round.MeshType = Enum.MeshType.Sphere
		round.Parent = drop
		local way = Vector3.new(math.cos(a), 0, math.sin(a))
		local speed = way * out + Vector3.new(0, up, 0)
		local from = CFrame.lookAlong(pos + way * cfg.From * power + Vector3.new(0, 0.2, 0), speed) * CFrame.Angles(math.pi / 2, 0, 0)
		FX.Toss(drop, from, speed, Vector3.zero, cfg.Life, pos.Y)
	end
	if fell then
		local lift = math.rad(cfg.Tilt)
		for i = 1, cfg.Spray do
			local a = i / cfg.Spray * math.pi * 2
			local way = Vector3.new(math.cos(a), 0, math.sin(a))
			FX.Puff(CFrame.lookAlong(pos + way * cfg.From * 0.8 + Vector3.new(0, 0.3, 0), way * math.cos(lift) + Vector3.new(0, math.sin(lift), 0)), cfg.Mist)
		end
	end
end
handlers.PuddleStep = handlers.PuddleSplash

---------------------------------------------------------------------
-- O Banco Cofrão cuspiu alguém pelo tubo: a baforada e as moedas que vão junto (extra.Look = para onde a boca aponta)
---------------------------------------------------------------------
handlers.CofraoSpit = function(pos, _, extra, fancy)
	if not fancy and not lowGfx() then
		return -- o modelo do Studio tocou
	end
	local S, tube = Config.CofraoLook.Spit, Config.Cofrao.Tube
	local look = extra and extra.Look
	look = if typeof(look) == "Vector3" and look.Magnitude > 0.1 then look.Unit else Vector3.zAxis
	local mouth = CFrame.lookAt(pos, pos + look)
	FX.Puff(mouth, F.Door.Dust, 1.5)
	local floor = pos.Y - (tube.Out[2] - tube.Land[2]) + S.Size[2] / 2
	for _ = 1, if fancy then S.Coins else S.Low do
		local coin = prop(folder(), Vector3.new(S.Size[1], S.Size[2], S.Size[2]), Config.CofraoLook.Coins.Color, Enum.PartType.Cylinder)
		local speed = S.Speed[1] + (S.Speed[2] - S.Speed[1]) * math.random()
		local velocity = mouth:VectorToWorldSpace(Vector3.new((math.random() - 0.5) * 2 * S.Side, S.Up[1] + (S.Up[2] - S.Up[1]) * math.random(), -speed))
		FX.Toss(coin, mouth * CFrame.new((math.random() - 0.5) * 2, 0, -1) * CFrame.Angles(math.random() * 6, math.random() * 6, 0), velocity, Vector3.new(math.random() * 14, 0, math.random() * 10), S.Life, floor)
	end
end

---------------------------------------------------------------------
-- O carimbo da vingança bateu no malote (RevengeWorld): a poeira do papel e os pingos de tinta na cor dele (extra.Color)
---------------------------------------------------------------------
handlers.Juros = function(pos, _, extra, fancy)
	if not fancy then
		return -- o modelo do Studio tocou, ou os gráficos são leves
	end
	local color = if extra and type(extra.Color) == "table" then extra.Color else { 255, 200, 61 }
	FX.Puff(CFrame.lookAlong(pos, Vector3.yAxis), F.Door.Dust, 1)
	for i = 1, 7 do
		local a = i / 7 * math.pi * 2
		local way = Vector3.new(math.cos(a), 0.9, math.sin(a)).Unit
		local drop = prop(folder(), Vector3.one * (0.16 + 0.05 * (i % 3)), color, Enum.PartType.Ball)
		FX.Toss(drop, CFrame.new(pos + way * 0.5), way * (9 + 3 * (i % 2)), Vector3.zero, 0.7, pos.Y - 3)
	end
end

---------------------------------------------------------------------
-- Entrada
---------------------------------------------------------------------
local NO_TEMPLATE = { SkateTrail = true } -- fica ligado: o handler cuida do modelo do VFX Studio
function FX.Play(name: string, at: any, extra: any)
	if type(name) ~= "string" then
		return
	end
	if FX.Weapon then
		local ok, done = pcall(FX.Weapon, name, at, extra)
		if ok and done then
			return
		end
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
		local own = if name == "Hit_Guard" and type(extra) == "table" and FX.GuardSound then FX.GuardSound(extra.by) else nil
		if own then
			FX.Sound(own.Sound, pos, own.Volume, own.Speed)
		elseif name ~= "Siren" then -- a sirene é um laço do alarme (handlers.Siren), não um toque por pedido
			FX.Sound(if type(extra) == "table" and type(extra.sound) == "string" then extra.sound else name, pos) -- sound: o mesmo efeito com a voz de outro
		end
		if not (type(extra) == "table" and extra.By and extra.By ~= player.UserId) then -- By: só a tela de quem bateu treme (o carro-forte)
			nearShake(name, pos)
		end
		local lasts = if name == "Smoke" and type(extra) == "table" then tonumber(extra.seconds) else nil
		template = not NO_TEMPLATE[name] and playTemplate(name, pos, lasts)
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
