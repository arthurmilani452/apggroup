--[[
	WeaponFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as armas na mão de cada boneco, só na tela de cada jogador.
	  sacar    a ferramenta apareceu na mão: o gesto dela, em até 0,45 s; bater no meio corta o gesto na hora
	  segurar  a pose de quem está com aquela arma, parado ou andando, por baixo de tudo (só braços e tronco)
	  bater    A, B e, no terceiro golpe seguido, o C, maior (mesmo intervalo e mesmo dano). O corpo inteiro vai junto, a arma espicha na pancada e o
	           borrão é a lua de cada arma (HitShow e HitPieces)
	  acertar  o servidor diz quem, onde e quando, como sempre (dano, alcance, intervalo e mira são do Combat). O desenho espera a arma chegar (o
	           Hit do golpe, ou a coisa que voa) e aí vêm juntos o som, a estrela, o tranco da câmera, a paradinha e o corpo de quem
	           apanhou: pisca, treme parado, escorrega, e o boné voa e volta
	  derrubar o golpe que deixou a pessoa Knocked: o nocaute daquela arma (KnockFX)
	As três de zoeira (Lança-Rede, Escopeta de Espuma e Bazuca de Grana): o que voa, o estouro das notas, a espuma grudada e a rede nas pernas são contas do HitShow
	(Fly, Land, Foam, Net). Quem prende e quem solta é o servidor: aqui a rede fica enquanto o atributo Netted da pessoa estiver ligado, e ela pula no lugar (NetHop).
	A LUVA: quem está de mãos vazias mostra a luva do minério do punho dele (o atributo Fist); a de Madeira, que todo mundo tem, só aparece na hora da briga.
	Do Aço em diante a arma na mão solta uns brilhos da cor do minério.
	Os movimentos são do Shared/WeaponMoves, a cara de cada arma é do Shared/WeaponKits e quem mexe nas juntas é o BodyAnim.
	  • WeaponFX.Start()                    liga em todos os jogadores
	  • WeaponFX.Watch(character)           cuida das armas deste boneco (o Start chama; a conferência ao vivo também)
	  • WeaponFX.Strike(character, arma)    o golpe (o AttackInput na hora do clique; nos outros, o aviso "Swing"). false = não deu: vale o antigo
	  • WeaponFX.On(nome, at, extra)        os avisos do Combat (Swing, Throw, Tracer, Hit_<arma>). false = quem desenha é o FX, como antes
	  • WeaponFX.Step()                     um quadro (quem chama é o PreSimulation; a conferência ao vivo, sem física, chama daqui)
	Animação do dono: um ID em Config.Animations com o nome do movimento ganha; sem ele, o ID antigo do golpe (Punch, Melee, Throw, Shoot); sem
	nenhum, o movimento por código. Com ID a arma fica reta na mão e não há paradinha.
	Efeito do dono (VFX): um modelo Swing_<arma>, Hit_<arma> ou KO_<arma> em ReplicatedStorage/VFX entra no lugar das nossas peças daquele momento.
	Nenhum texto: o golpe se entende pelo corpo e pelas peças. "Menos movimento": as poses ficam paradas; sem pião, sem golpe C, sem paradinha, sem
	tranco de câmera e sem nocaute de desenho. Gráficos baixos, ou muita gente batendo por perto: só a lua, a estrela, o corpo e o som. Tudo do golpe
	some em até 0,5 s. O laço de quadros só existe enquanto alguém tem arma na mão ou algo voa, e tudo que aparece é guardado e usado de novo.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local CombatRules = require(Shared:WaitForChild("CombatRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local HitShow = require(Shared:WaitForChild("HitShow"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local WeaponBuilder = require(Shared:WaitForChild("WeaponBuilder"))
local WeaponMoves = require(Shared:WaitForChild("WeaponMoves"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local HitPieces = require(script.Parent:WaitForChild("HitPieces"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local KnockFX = require(script.Parent:WaitForChild("KnockFX"))

local WeaponFX = {}

local Kits, Moves = WeaponMoves.Kits, WeaponMoves.Moves
BodyClips.Add(WeaponMoves.Clips) -- antes do BodyAnim.Start: ele já baixa os IDs do dono, se houver

type Play = { name: string, clip: any, grip: any?, opts: { at: number? }, start: number, order: number, stopAt: number?, stop: () -> (), legs: (() -> ())?, v: { [string]: { number } } }
type Hit = { name: string, weapon: string, point: Vector3, on: Instance?, at: number?, net: number? } -- at = o segundo do golpe em que aparece
type Strike = {
	weapon: string,
	kit: any,
	move: any,
	name: string,
	play: Play?,
	clock: number,
	rush: number, -- quantas vezes mais ligeiro o relógio dele anda (o degrau da arma)
	freeze: number,
	frozen: boolean,
	to: Vector3?,
	land: number?,
	hits: { Hit },
	board: HitPieces.Board?, -- as peças do golpe na tela
	quiet: boolean?, -- quem desenha é o efeito do dono, ou está longe demais
	low: boolean?, -- só a lua
}
type Rig = {
	character: Model,
	humanoid: Humanoid,
	root: BasePart,
	mine: boolean,
	tool: Tool?,
	kit: any?,
	weapon: string?,
	weld: Weld?,
	base: CFrame?,
	grip: CFrame,
	hidden: boolean,
	away: boolean, -- o chinelo está voando
	plays: { Play },
	idle: Play?,
	idleName: string?,
	retry: number,
	draw: Play?,
	guard: Play?,
	guardUntil: number,
	after: Play?,
	smoke: boolean,
	strike: Strike?,
	turn: number, -- o golpe da vez (A, B, C)
	last: number, -- quando foi o último
	with: string?, -- e com que arma
	long: number, -- quanto a arma está espichada
	pieces: { { part: BasePart, size: Vector3 } }?, -- as peças que espicham
	moving: boolean,
	band: { Beam }?,
	drag: ParticleEmitter?,
	gleam: ParticleEmitter?, -- os brilhos do minério
	gloves: { Model }?, -- as luvas do punho, e de que degrau são
	fist: number?,
	conns: { RBXScriptConnection },
}

local STILL, GO = 1.2, 2.5 -- velocidade no chão (studs/s) para a pose de parado e a de andando
local LATE = 0.08 -- o aviso do servidor chegou até tanto depois da pancada: ainda dá a paradinha
local FAR = 90 -- mais longe que isto (studs) o golpe dos outros não tem peças
local PEBBLE = 190 -- a pedrinha (studs/s)
local AGAIN = 1 -- bateu de novo até tanto depois do intervalo da arma: é golpe seguido (s)
local SHOCK = 0.045 -- quem apanha para no susto neste ponto do tranco (s)
local SHOWN = 0.45 -- quanto as peças de um acerto ficam na tela (s)
local CROWD, FULL = 5, 12 -- tantos acertos na tela ao mesmo tempo: os dos outros ficam leves; e, daí em diante, só o corpo e o som
local SPARKS = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 9, Life = 0.35, Speed = 20, Spread = 55, Size = { 0.42, 0 }, Alpha = 0, Color = { 255, 214, 120 }, Glow = 1, Rise = -40, Drag = 1 }
local SMOKE = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 0.7, Speed = 2.4, Spread = 14, Size = { 0.16, 0.6 }, Alpha = 0.35, Color = { 236, 244, 250 }, Glow = 0.3, Rise = 2.2, Drag = 2 }

local GLEAM = { [4] = 1.2, [5] = 2.5, [6] = 3, [7] = 3, [8] = 5 } -- brilhos por segundo de cada degrau
local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0) -- onde a pega fica na mão (o RightGripAttachment)
local LOOK = 0.35 -- de quanto em quanto tempo se confere a luva de quem está parado (s)

local player = Players.LocalPlayer
local rigs: { [Model]: Rig } = {}
local jobs: { { t0: number, step: (number) -> boolean } } = {} -- o que voa, o que brilha e o corpo de quem apanhou
local connection: RBXScriptConnection? = nil
local last = 0
local serial = 0
local warned = false

local function setting(name: string): boolean
	return player ~= nil and player:GetAttribute(name) == true
end

local function calm(): boolean
	return setting("LessMotion")
end

local function fancy(): boolean
	return not setting("LowGfx")
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function near(pos: Vector3): boolean
	local camera = workspace.CurrentCamera
	return camera == nil or (camera.CFrame.Position - pos).Magnitude <= FAR
end

local function knocked(character: Model): boolean
	return character:GetAttribute("Knocked") == true
end

local function carrying(character: Model): boolean
	return (tonumber(character:GetAttribute("Carrying")) or 0) > 0
end

local wake: () -> ()

local function job(step: (number) -> boolean)
	table.insert(jobs, { t0 = os.clock(), step = step })
	wake()
end

---------------------------------------------------------------------
-- Tocar um movimento no boneco: as juntas pelo BodyAnim, a arma na mão por aqui
---------------------------------------------------------------------

-- driven = quem conta o tempo é o golpe (dá para segurar a pose na pancada)
local function play(rig: Rig, name: string, driven: boolean?): Play?
	local own = BodyAnim.HasId(name, rig.character)
	local opts: { at: number? } = if driven and not own then { at = 0 } else {}
	local stop = BodyAnim.Play(rig.character, name, opts)
	if not stop then
		return nil
	end
	serial += 1
	local clip = WeaponMoves.Clips[name]
	local r6 = rig.humanoid.RigType == Enum.HumanoidRigType.R6
	local p: Play = { name = name, clip = clip, grip = if own or r6 then nil else WeaponMoves.Grip(name), opts = opts, start = os.clock(), order = serial, stop = stop, v = {} }
	table.insert(rig.plays, p)
	table.sort(rig.plays, function(a: Play, b: Play): boolean
		if a.clip.Priority ~= b.clip.Priority then
			return a.clip.Priority < b.clip.Priority
		end
		return a.order < b.order
	end)
	wake()
	return p
end

local function halt(p: Play?)
	if p and not p.stopAt then
		p.stopAt = os.clock()
		p.stop()
		if p.legs then
			p.legs()
			p.legs = nil
		end
	end
end

-- o segundo e o peso do movimento agora, na conta do BodyAnim
local function cursor(p: Play, now: number): (number, number, boolean)
	local t, weight, done = BodyClips.Cursor(p.clip, p.opts.at or now - p.start)
	if p.clip.Looped and calm() then
		t = 0
	end
	if p.stopAt then
		local out = math.max(0.05, p.clip.Out)
		weight *= math.max(0, 1 - (now - p.stopAt) / out)
		done = done or now - p.stopAt >= out
	end
	return t, weight, done
end

local function partsOf(tool: Instance?): { BasePart }
	local out = {}
	for _, d in if tool then tool:GetDescendants() else {} do
		if d:IsA("BasePart") then
			table.insert(out, d)
		end
	end
	return out
end

local function hide(rig: Rig, on: boolean)
	if rig.hidden ~= on then
		rig.hidden = on
		for _, part in partsOf(rig.tool) do
			part.LocalTransparencyModifier = if on then 1 else 0
		end
	end
end

local function handleOf(rig: Rig): BasePart?
	local handle = rig.tool and rig.tool:FindFirstChild("Handle")
	return if handle and handle:IsA("BasePart") then handle else nil
end

-- o encaixe da arma na mão (quem cria é o Roblox, um pouco depois da ferramenta)
local function weldOf(rig: Rig): Weld?
	local weld = rig.weld
	if weld and weld.Parent then
		return weld
	end
	rig.weld, rig.base = nil, nil
	local hand = rig.character:FindFirstChild("RightHand")
	local found = hand and hand:FindFirstChild("RightGrip")
	if found and found:IsA("Weld") and rig.tool and found.Part1 == rig.tool:FindFirstChild("Handle") then
		rig.weld, rig.base, rig.grip = found, found.C0, CFrame.identity
		return found
	end
	return nil
end

local function turnGrip(rig: Rig, grip: CFrame)
	local weld = weldOf(rig)
	if weld and rig.base and not grip:FuzzyEq(rig.grip, 1e-4) then
		rig.grip = grip
		weld.C0 = rig.base * grip
	end
end

---------------------------------------------------------------------
-- O golpe no ar: a lua de cada arma e a arma que espicha. A fita é só do que voa (o chinelo e a pedrinha)
---------------------------------------------------------------------

local function ribbon(parent: Instance, look: any, from: Vector3, to: Vector3): Trail
	local a, b = Instance.new("Attachment"), Instance.new("Attachment")
	a.Name, b.Name = "TrailA", "TrailB"
	a.Position, b.Position = from, to
	a.Parent, b.Parent = parent, parent
	local trail = Instance.new("Trail")
	trail.Name = "WeaponTrail"
	trail.Attachment0, trail.Attachment1 = a, b
	trail.Color = ColorSequence.new(rgb(look.Color[1]), rgb(look.Color[2]))
	trail.Transparency = NumberSequence.new(look.Alpha, 1)
	trail.WidthScale = NumberSequence.new(1, look.Thin)
	trail.Lifetime = look.Life
	trail.LightEmission, trail.LightInfluence = 0.35, 0
	trail.MinLength = 0.02
	trail.FaceCamera = false
	trail.Enabled = false
	trail.Parent = parent
	return trail
end

local blows: { number } = {} -- a hora de cada acerto que ainda está na tela

local function hitting(): number
	while blows[1] and os.clock() - blows[1] > SHOWN do
		table.remove(blows, 1)
	end
	return #blows
end

local function low(): boolean
	return not fancy() or hitting() >= CROWD
end

local function ground(rig: Rig): number
	return rig.root.Position.Y - rig.root.Size.Y / 2 - rig.humanoid.HipHeight
end

local function muzzle(rig: Rig): Vector3
	local handle = handleOf(rig)
	local spot = handle and handle:FindFirstChild("Muzzle")
	if spot and spot:IsA("Attachment") then
		return spot.WorldPosition
	end
	return rig.root.Position + Vector3.new(0, 1, 0)
end

-- a raiz, na altura do boneco padrão: as contas do HitShow têm o chão em -3,19
local function stand(rig: Rig): CFrame
	local at = rig.root.Position
	return CFrame.new(at.X, ground(rig) + 3.19, at.Z) * rig.root.CFrame.Rotation
end

-- as peças do golpe neste instante
local function swing(rig: Rig, strike: Strike)
	if strike.quiet then
		return
	end
	local board = strike.board
	if not board then
		board = HitPieces.Board()
		strike.board = board
	end
	local p = strike.play
	local tip = if HitShow.Guns[strike.weapon] then { Muzzle = CFrame.new(muzzle(rig)) } else nil;
	(board :: HitPieces.Board).Draw(stand(rig), HitShow.Swing(strike.name, strike.clock, p ~= nil and p.legs ~= nil, strike.low), tip)
end

-- a arma espicha na direção dela e volta (só o desenho: o alcance é do servidor)
local function stretch(rig: Rig, long: number)
	if math.abs(long - rig.long) < 0.005 then
		return
	end
	rig.long = long
	local list = rig.pieces
	if not list then
		list = {}
		rig.pieces = list
		local model = rig.tool and rig.tool:FindFirstChild("Model3D")
		for _, d in if model then model:GetDescendants() else {} do
			if d:IsA("MeshPart") then
				table.insert(list, { part = d, size = d.Size })
			end
		end
	end
	local way = if rig.kit and rig.kit.Axis == "Z" then Vector3.new(1, 1, long) else Vector3.new(1, long, 1) -- para o lado da ponta
	for _, one in list :: { { part: BasePart, size: Vector3 } } do
		one.part.Size = one.size * way
	end
end

---------------------------------------------------------------------
-- O que sai da mão: o chinelo que vai e volta, a pedrinha e o raio. Cada um devolve em quantos segundos chega
---------------------------------------------------------------------

local spare: { [string]: { any } } = { Pebble = {}, Ray = {} } -- e os chinelos que voam, uma lista para cada visual ("Slipper", "SlipperPastel"...)

-- uma cópia do chinelo da mão, solta e ancorada
local function anchor(name: string): Part
	local part = FX.Block(FX.Folder(), Vector3.new(0.2, 0.2, 0.2), { 255, 255, 255 })
	part.Name = name
	part.Transparency = 1
	return part
end

local function newSlipper(rig: Rig): any?
	local handle = handleOf(rig)
	local from = rig.tool and rig.tool:FindFirstChild("Model3D") or handle
	if not (handle and from) then
		return nil
	end
	local model = Instance.new("Model")
	model.Name = "FlyingSlipper"
	local core = FX.Block(model, Vector3.new(0.2, 0.2, 0.2), { 255, 255, 255 })
	core.Name = "Core"
	core.Transparency = 1
	core.CFrame = handle.CFrame
	model.PrimaryPart = core
	local copy = from:Clone()
	local list = copy:GetDescendants()
	table.insert(list, copy)
	for _, d in list do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery, d.CastShadow = true, false, false, false, false
			d.LocalTransparencyModifier = 0
		elseif d:IsA("WeldConstraint") or d:IsA("JointInstance") or d:IsA("Trail") then
			d:Destroy()
		end
	end
	copy.Parent = model
	local look = Kits.Chinelo.Trail
	local strip = look.Strips[1]
	return { model = model, trail = ribbon(core, look, Vector3.new(strip[1], 0, 0), Vector3.new(strip[2], 0, 0)) }
end

local function throwSlipper(rig: Rig, from: Vector3, to: Vector3): number
	local cfg = Config.FX.Throw
	local time = math.max(cfg.MinTime, (to - from).Magnitude / cfg.Speed)
	local tool = rig.tool
	local kind = "Slipper" .. (if tool then tostring(tool:GetAttribute("Look") or "") else "")
	local shelf = spare[kind] or {}
	spare[kind] = shelf
	local s = table.remove(shelf) or newSlipper(rig)
	if not s then
		return time
	end
	local way = to - from
	local flat = if Vector3.new(way.X, 0, way.Z).Magnitude > 0.1 then CFrame.lookAt(Vector3.zero, Vector3.new(way.X, 0, way.Z)) else CFrame.identity
	rig.away = true
	hide(rig, true)
	s.model:PivotTo(flat + from)
	s.model.Parent = FX.Folder()
	s.trail:Clear()
	s.trail.Enabled = fancy()
	job(function(t: number): boolean
		if t < time then
			local u = t / time
			s.model:PivotTo(CFrame.new(from:Lerp(to, u) + Vector3.new(0, math.sin(u * math.pi) * 0.5, 0)) * flat * CFrame.Angles(0, -t * 26, 0.25)) -- vai girando deitado
			return true
		end
		-- a volta: uma cambalhota até a mão, onde quer que ela esteja
		local hand = rig.character:FindFirstChild("RightHand") or rig.root
		local u = (t - time) / math.max(cfg.MinTime, time)
		if u >= 1 or not rig.character.Parent or rig.tool ~= tool then
			s.trail.Enabled = false
			s.model.Parent = nil
			table.insert(shelf, s)
			rig.away = false
			if rig.tool == tool then
				hide(rig, false)
			end
			return false
		end
		local home = (hand :: BasePart).Position
		s.model:PivotTo(CFrame.new(to:Lerp(home, u) + Vector3.new(0, math.sin(u * math.pi) * 2.2, 0)) * flat * CFrame.Angles(-t * 20, 0, 0))
		return true
	end)
	return time
end

local function shootPebble(from: Vector3, to: Vector3): number
	local time = math.clamp((to - from).Magnitude / PEBBLE, 0.04, 0.32)
	local s = table.remove(spare.Pebble)
	if not s then
		local ball = FX.Block(FX.Folder(), Vector3.new(0.36, 0.36, 0.36), { 170, 172, 184 }, Enum.PartType.Ball)
		ball.Name = "Pebble"
		local look = Kits.Estilingue.Trail
		local strip = look.Strips[1]
		local trail = ribbon(ball, look, Vector3.new(0, strip[1], 0), Vector3.new(0, strip[2], 0))
		trail.FaceCamera = true
		s = { ball = ball, trail = trail }
	end
	s.trail.Enabled = false
	s.ball.CFrame = CFrame.new(from)
	s.ball.Parent = FX.Folder()
	s.trail:Clear()
	s.trail.Enabled = true -- a pedrinha é pequena: sem o risco ninguém vê, nem com gráficos baixos
	s.ball.Transparency = 0
	job(function(t: number): boolean
		local u = math.min(1, t / time)
		s.ball.CFrame = CFrame.new(from:Lerp(to, u) + Vector3.new(0, math.sin(u * math.pi) * 0.35, 0))
		if u >= 1 then
			s.ball.Transparency = 1
			if t > time + 0.2 then -- o risco acaba de sumir
				s.trail.Enabled = false
				s.ball.Parent = nil
				table.insert(spare.Pebble, s)
				return false
			end
		end
		return true
	end)
	return time
end

local function fireRay(from: Vector3, to: Vector3): number
	local s = table.remove(spare.Ray)
	if not s then
		local part = anchor("WeaponRay")
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = part, part
		local beams = {}
		for i, color in { rgb(Kits.Pistola.Ray), Color3.new(1, 1, 1) } do
			local beam = Instance.new("Beam")
			beam.Attachment0, beam.Attachment1 = a, b
			beam.FaceCamera = true
			beam.LightEmission, beam.LightInfluence = 0.6, 0
			beam.Color = ColorSequence.new(color)
			beam.Transparency = NumberSequence.new(0)
			beam.ZOffset = i * 0.05
			beam.Segments = 1
			beam.Parent = part
			beams[i] = beam
		end
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = rgb(Kits.Pistola.Ray), 9, 1.5
		light.Parent = a
		s = { part = part, a = a, b = b, beams = beams, light = light }
	end
	s.part.CFrame = CFrame.new(from)
	s.a.Position, s.b.Position = Vector3.zero, to - from
	s.part.Parent = FX.Folder()
	s.light.Enabled = fancy()
	job(function(t: number): boolean
		local u = math.min(1, t / 0.14)
		for i, beam in s.beams do
			local width = (if i == 1 then 0.42 else 0.16) * (1 - u)
			beam.Width0, beam.Width1 = width * 0.7, width
			beam.Enabled = u < 1
		end
		if t > 0.06 then
			s.light.Enabled = false
		end
		if u >= 1 then
			s.part.Parent = nil
			table.insert(spare.Ray, s)
			return false
		end
		return true
	end)
	return 0
end

local function say(list: { any }, at: Vector3)
	for _, one in list do
		FX.Sound(one[1], at, one[2], one[3] * (0.96 + math.random() * 0.08))
	end
end

-- a rede, a espuma e o maço: o HitShow diz onde cada peça está; chegando, o que estoura fica mais um pouco
local function lob(rig: Rig, weapon: string, from: Vector3, to: Vector3): number
	local cfg = (Config.FX.Guns :: any)[weapon]
	local far = (to - from).Magnitude
	local time = math.clamp(far / cfg.Speed, cfg.Min, cfg.Max)
	say(cfg.Shot, from)
	if not near(from) and not near(to) then
		return time
	end
	local base = if far > 0.1 then CFrame.lookAt(from, to) else CFrame.new(from)
	local floor = math.clamp(ground(rig) + 0.06 - to.Y, -7, 0)
	local board, light, landed = HitPieces.Board(), low(), false
	job(function(t: number): boolean
		if t < time then
			board.Draw(base, HitShow.Fly(weapon, t / time, t, far, light))
			return true
		end
		if not landed then
			landed = true
			say(cfg.Land, to)
		end
		local list = HitShow.Land(weapon, t - time, light, floor)
		if list then
			board.Draw(CFrame.new(to), list)
			return true
		end
		board.Clear()
		return false
	end)
	return time
end

---------------------------------------------------------------------
-- A borracha do estilingue: da forquilha até a mão esquerda enquanto ele puxa
---------------------------------------------------------------------

local function elastic(rig: Rig, on: boolean)
	local kit = rig.kit
	local handle = handleOf(rig)
	if not (kit and kit.Fork and handle) then
		return
	end
	if not rig.band then
		local hand = rig.character:FindFirstChild("LeftHand")
		if not hand then
			return
		end
		local palm = Instance.new("Attachment")
		palm.Name = "BandPalm"
		palm.Position = Vector3.new(0, -0.05, -0.2)
		palm.Parent = hand
		local list = {}
		for i, at in kit.Fork do
			local tip = Instance.new("Attachment")
			tip.Name = "BandTip"
			tip.Position = Vector3.new(at[1], at[2], at[3])
			tip.Parent = handle
			local beam = Instance.new("Beam")
			beam.Name = "Band"
			beam.Attachment0, beam.Attachment1 = tip, palm
			beam.Width0, beam.Width1 = 0.17, 0.12
			beam.FaceCamera = true
			beam.Segments = 1
			beam.LightEmission, beam.LightInfluence = 0, 1
			beam.Color = ColorSequence.new(rgb(kit.Band))
			beam.Transparency = NumberSequence.new(0)
			beam.Enabled = false
			beam.Parent = handle
			list[i] = beam
		end
		rig.band = list
	end
	local band = rig.band :: { Beam }
	if band[1].Enabled ~= on then
		for _, beam in band do
			beam.Enabled = on
		end
		for _, part in partsOf(rig.tool) do -- a borracha solta do modelo some enquanto está esticada
			if string.match(part.Name, "^Band") or string.match(part.Name, "^Pouch") or string.match(part.Name, "^Stone") then
				part.LocalTransparencyModifier = if on or rig.hidden then 1 else 0
			end
		end
	end
end

local function dropBand(rig: Rig)
	for _, beam in rig.band or {} do
		for _, thing in { beam.Attachment0 :: Instance, beam.Attachment1 :: Instance, beam } do
			thing:Destroy()
		end
	end
	rig.band = nil
end

-- a faísca do taco de alumínio arrastado no chão
local function dragSparks(rig: Rig, on: boolean)
	local handle = handleOf(rig)
	if on and not rig.drag and handle and rig.kit then
		local tip = Instance.new("Attachment")
		tip.Name = "DragTip"
		tip.Position = Vector3.new(0, rig.kit.Tip, 0)
		tip.Parent = handle
		local e = Instance.new("ParticleEmitter")
		e.Texture = SPARKS.Texture
		e.Color = ColorSequence.new(rgb(SPARKS.Color))
		e.Rate = 16
		e.Lifetime = NumberRange.new(0.12, 0.28)
		e.Speed = NumberRange.new(4, 11)
		e.SpreadAngle = Vector2.new(40, 40)
		e.Size = NumberSequence.new(0.24, 0)
		e.LightEmission = 1
		e.Acceleration = Vector3.new(0, -26, 0)
		e.Enabled = false
		e.Parent = tip
		rig.drag = e
	end
	if rig.drag and rig.drag.Enabled ~= on then
		rig.drag.Enabled = on
	end
end

---------------------------------------------------------------------
-- A luva do punho e os brilhos do minério
---------------------------------------------------------------------

local function dropGloves(rig: Rig)
	for _, model in rig.gloves or {} do
		model:Destroy()
	end
	rig.gloves, rig.fist = nil, nil
end

local function gloves(rig: Rig)
	local character = rig.character
	local star = tonumber(character:GetAttribute("Fist"))
	if not star or rig.tool or carrying(character) or BodyAnim.Taken(character) or character:GetAttribute("Hidden") == true or not near(rig.root.Position)
		or (star <= 1 and not rig.strike and not rig.guard) then
		star = nil
	end
	if star == rig.fist then
		return
	end
	dropGloves(rig)
	if not star then
		return
	end
	local list = {}
	for side, name in { "RightHand", "LeftHand" } do
		local hand = character:FindFirstChild(name)
		if hand and hand:IsA("BasePart") then
			local model, handle = WeaponBuilder.Weapon("Soco", nil, star)
			model:ScaleTo(math.clamp(hand.Size.X / 0.98, 0.7, 1.6))
			if side == 2 then -- a esquerda: o dedão do outro lado (o modelo do Blender é o mesmo nas duas)
				for _, d in model:GetDescendants() do
					local at = if d:IsA("BasePart") and string.match(d.Name, "^Dedao") then handle.CFrame:ToObjectSpace(d.CFrame) else nil
					if at then
						(d :: BasePart).CFrame = handle.CFrame * (CFrame.new(-at.X, at.Y, at.Z) * at.Rotation)
					end
				end
			end
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") then
					d.CastShadow = false
				end
			end
			model:PivotTo(hand.CFrame * GRIP)
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1, weld.C0 = hand, handle, GRIP
			weld.Parent = handle
			model.Name = "Luva"
			model.Parent = FX.Folder()
			table.insert(list, model)
		end
	end
	rig.gloves, rig.fist = list, star
end

local function gleam(rig: Rig, tool: Tool)
	local star = tonumber(tool:GetAttribute("Star")) or 0
	local rate, handle = GLEAM[star], tool:FindFirstChild("Handle")
	local spot = handle and handle:FindFirstChild("Muzzle")
	if not (rate and spot and fancy()) then
		return
	end
	local e = Instance.new("ParticleEmitter")
	e.Name = "OreGleam"
	e.Texture = SPARKS.Texture
	e.Color = ColorSequence.new(Color3.fromHex(ShopView.Tone(star)[2]))
	e.Rate = rate
	e.Lifetime = NumberRange.new(0.4, 0.8)
	e.Speed = NumberRange.new(0.6, 2)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.4, 0.34), NumberSequenceKeypoint.new(1, 0) })
	e.LightEmission = 0.9
	e.Parent = spot
	rig.gleam = e
end

---------------------------------------------------------------------
-- Preso na rede, e coberto de espuma
---------------------------------------------------------------------

local tangled: { [Model]: boolean } = {}

-- a rede chegou nas pernas: fica até o servidor soltar (o atributo Netted), ou até ele cair
local function wrap(victim: Model, seconds: number)
	local root = victim:FindFirstChild("HumanoidRootPart")
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if tangled[victim] or not (root and root:IsA("BasePart") and humanoid) then
		return
	end
	tangled[victim] = true
	local board, light = HitPieces.Board(), low()
	local left, right = victim:FindFirstChild("LeftLowerLeg"), victim:FindFirstChild("RightLowerLeg")
	local stop = if calm() then nil else BodyAnim.Play(victim, "NetHop")
	job(function(t: number): boolean
		if t >= seconds or not victim.Parent or not root.Parent or knocked(victim) or (t > 0.4 and victim:GetAttribute("Netted") == nil) then
			tangled[victim] = nil
			board.Clear()
			if stop then
				stop()
			end
			if victim.Parent and near(root.Position) then
				say(Config.FX.Guns.LancaRede.Pop, root.Position)
			end
			return false
		end
		local at = root.Position + Vector3.new(0, -root.Size.Y / 2 - humanoid.HipHeight + 3.19, 0)
		if left and right and left:IsA("BasePart") and right:IsA("BasePart") then -- a rede pula junto com as pernas
			local middle = left.Position:Lerp(right.Position, 0.5)
			at = middle + Vector3.new(0, 2.3, 0)
		end
		board.Draw(CFrame.new(at) * root.CFrame.Rotation, HitShow.Net(t, seconds - t, light))
		return true
	end)
end

local function lather(victim: Model)
	local head, chest = victim:FindFirstChild("Head"), victim:FindFirstChild("UpperTorso") or victim:FindFirstChild("Torso")
	if not (head and head:IsA("BasePart") and chest and chest:IsA("BasePart")) then
		return
	end
	local board, light = HitPieces.Board(), low()
	job(function(t: number): boolean
		local list = if victim.Parent and head.Parent and chest.Parent and not knocked(victim) then HitShow.Foam(t, light) else nil
		if not list then
			board.Clear()
			return false
		end
		board.Draw(CFrame.identity, list, { Head = head.CFrame, Chest = chest.CFrame })
		return true
	end)
end

---------------------------------------------------------------------
-- O acerto
---------------------------------------------------------------------

-- o corpo de quem apanhou: na tela de quem bateu ele para no susto, tremendo, e só depois vai. De pé e parado, os pés escorregam junto; pelas
-- costas, é o mesmo tranco virado
local function hurt(victim: Model, name: string, pause: number, from: Vector3)
	local root = victim:FindFirstChild("HumanoidRootPart")
	local use, legs = name, nil
	if root and root:IsA("BasePart") and not BodyAnim.HasId(name, victim) then
		if WeaponMoves.Behind[name] and root.CFrame:PointToObjectSpace(from).Z > 0.3 then
			use = WeaponMoves.Behind[name]
		elseif root.AssemblyLinearVelocity.Magnitude < STILL then
			legs = WeaponMoves.Legs[name]
		end
	end
	local own = use == name and BodyAnim.HasId(name, victim)
	local opts: { at: number? } = if own then {} else { at = 0 }
	if not BodyAnim.Play(victim, use, opts) or own then
		return
	end
	local stop = if legs then BodyAnim.Play(victim, legs, opts) else nil
	local length = Moves[name].Length
	job(function(t: number): boolean
		local at = if t <= SHOCK then t elseif t < SHOCK + pause then SHOCK + 0.018 * math.sin(t * 130) else t - pause
		opts.at = at
		if stop and (root :: BasePart).AssemblyLinearVelocity.Magnitude > GO then -- saiu andando: as pernas voltam a ser do Roblox
			stop()
			stop = nil
		end
		return at < length
	end)
end

local function contact(hit: Hit, rig: Rig?, strike: Strike?)
	local kit = Kits[hit.weapon]
	local mine = rig ~= nil and rig.mine
	local victim = if hit.on and hit.on:IsA("Model") then hit.on else nil
	local me = victim ~= nil and victim == player.Character
	local down = victim ~= nil and knocked(victim) -- o servidor nunca manda acerto em quem já estava no chão: este foi o que derrubou
	-- o servidor manda o meio do corpo: a estrela fica na pele, do lado de quem bateu
	local pos = hit.point
	local from = if rig then rig.root.Position else pos + Vector3.zAxis
	local way = Vector3.new(from.X - pos.X, 0, from.Z - pos.Z)
	local far = way.Magnitude
	way = if far > 0.1 then way.Unit elseif rig then -rig.root.CFrame.LookVector else Vector3.zAxis
	if victim and rig then
		if kit.Axis == "Y" and hit.weapon ~= "Estilingue" then
			pos += Vector3.new(0, 0.5, 0)
		end
		pos += way * math.min(0.7, far / 2)
	end
	local side = CFrame.lookAt(pos, pos - way) -- o quadro da pancada: -Z é para onde ela vai
	local special = strike ~= nil and strike.move.Special == true
	local light = low()
	FX.Sound(hit.name, hit.point, nil, (if special then 0.88 else 0.94) + math.random() * 0.12) -- nunca igualzinho ao de antes
	if kit.Thud then
		say({ kit.Thud }, hit.point)
	end
	if near(pos) and (mine or me or hitting() < FULL) and not FX.Template(hit.name, side) then
		local board = HitPieces.Board()
		local floor = (if rig then ground(rig) else pos.Y - 3) - pos.Y
		table.insert(blows, os.clock())
		job(function(t: number): boolean
			if t >= SHOWN then
				board.Clear()
				return false
			end
			board.Draw(side, HitShow.Hit(hit.weapon, special, t, floor, light))
			return true
		end)
		if not light then
			if kit.Sparks then
				FX.Puff(CFrame.lookAt(pos, pos - way + Vector3.yAxis), SPARKS)
			end
			local bits = kit.Bits
			for i = 1, if bits then bits[1] else 0 do
				local size, colors = bits[2], bits[3]
				local chip = FX.Block(FX.Folder(), Vector3.new(size[1], size[2] * (0.7 + math.random() * 0.6), size[3]), colors[i % #colors + 1])
				local a = math.random() * math.pi * 2
				FX.Toss(chip, CFrame.new(pos), Vector3.new(math.cos(a) * 11, 12 + math.random() * 10, math.sin(a) * 11), Vector3.new(9, 5, 12), 0.5, if rig then ground(rig) + 0.08 else pos.Y - 3)
			end
		end
	end
	local F = Config.FX
	local power = (F.Shake :: any)[hit.name] or F.Shake.Default
	if mine then -- um tranco só, para o lado da pancada
		Juice.Kick(-way, power * (if down then 1.7 elseif special then 1.35 else 1), 0.16)
	elseif me then
		Juice.Shake(power, F.ShakeTime)
	end
	local pause = if mine and not calm() then kit.Pause else 0
	if victim then
		if down then
			if not calm() then
				KnockFX.Start({ Victim = victim, Weapon = hit.weapon, From = from, Pause = pause, Light = light, Job = job })
			end
		else
			hurt(victim, kit.Hurt, pause, from)
			if hit.net then
				wrap(victim, hit.net)
			elseif hit.weapon == "EscopetaEspuma" and near(pos) then
				lather(victim)
			end
			if fancy() and not calm() then
				KnockFX.Flash(victim, job)
				KnockFX.Cap(victim, job, 0.5, 1.2)
			end
		end
	end
	if pause > 0 and strike and strike.play and strike.play.opts.at and not strike.frozen and strike.clock <= (strike.move.Hit or 0) + LATE then
		strike.frozen = true
		strike.freeze = pause
	end
end

---------------------------------------------------------------------
-- O golpe
---------------------------------------------------------------------

local function launch(rig: Rig, strike: Strike)
	local to = strike.to :: Vector3
	local from = muzzle(rig)
	local time
	if strike.weapon == "Chinelo" then
		FX.Sound("Throw", from)
		time = throwSlipper(rig, from, to)
	elseif strike.weapon == "Estilingue" then
		FX.Sound("Tracer", from, 0.8, 1.35)
		time = shootPebble(from, to)
	elseif (Config.FX.Guns :: any)[strike.weapon] then
		time = lob(rig, strike.weapon, from, to)
	else
		FX.Sound("Tracer", from, nil, 0.96 + math.random() * 0.08)
		time = fireRay(from, to)
	end
	strike.land = strike.clock + time * strike.rush
end

local function endStrike(rig: Rig)
	local strike = rig.strike
	if strike then
		rig.strike = nil
		if strike.board then
			strike.board.Clear()
		end
		if strike.clock < strike.move.Length then
			halt(strike.play) -- cortado no meio
		end
		for _, hit in strike.hits do -- nenhum acerto se perde
			contact(hit, rig, nil)
		end
	end
end

-- um pedaço do golpe; true = continua
local function stepStrike(rig: Rig, strike: Strike, dt: number): boolean
	local move = strike.move
	if strike.freeze > 0 then
		local cut = math.min(dt, strike.freeze)
		strike.freeze -= cut
		dt -= cut
	end
	local before = strike.clock
	strike.clock += dt * strike.rush
	local p = strike.play
	if p and p.opts.at then
		p.opts.at = strike.clock
	end
	if p and p.legs and rig.moving and not (strike.kit.Kick and strike.clock < (move.Hit or 0) + 0.5) then -- saiu andando (o coice da espuma não conta): as pernas voltam a ser do Roblox
		p.legs()
		p.legs = nil
	end
	local hit = move.Hit or 0
	local from = math.max(0.001, if move.Sweep then move.Sweep[1] else hit - 0.07)
	local air = strike.kit.Air
	if before < from and strike.clock >= from then
		strike.low = low()
		strike.quiet = not near(rig.root.Position) or (not rig.mine and hitting() >= FULL) or FX.Template("Swing_" .. strike.weapon, rig.root.CFrame)
		if air then
			FX.Sound("Throw", rig.root.Position, air[1], air[2])
		end
	end
	if strike.clock >= from then
		swing(rig, strike)
	end
	if strike.to and not strike.land and strike.clock >= hit then
		launch(rig, strike)
	end
	for i = #strike.hits, 1, -1 do
		local one = strike.hits[i]
		local ready = one.at or strike.land or (if strike.to then math.huge else hit)
		if strike.clock >= ready then
			table.remove(strike.hits, i)
			contact(one, rig, strike)
		end
	end
	return strike.clock < move.Length or #strike.hits > 0
end

function WeaponFX.Strike(character: Model, weapon: string): boolean
	local kit = Kits[weapon]
	local def = (Config.Weapons :: any)[weapon]
	if not (kit and def) or knocked(character) then
		return false
	end
	local rig = rigs[character] or WeaponFX.Watch(character)
	if not rig then
		return false
	end
	local now, star = os.clock(), CombatRules.Star(character, weapon)
	rig.turn = if rig.with ~= weapon or now - rig.last > Formulas.WeaponWait(weapon, star) + AGAIN then 1 else rig.turn % #kit.Strikes + 1 -- A, B e o terceiro seguido, o C; outra arma começa do A
	rig.last, rig.with = now, weapon
	local name = if calm() then kit.Calm or kit.Strikes[1 + (rig.turn + 1) % 2] else kit.Strikes[rig.turn]
	local move = Moves[name]
	local old = BodyClips.ForWeapon(weapon, def.Kind)
	local p: Play? = nil
	local before = rig.strike
	if not BodyAnim.HasId(name, character) and BodyAnim.HasId(old, character) then
		if not BodyAnim.Play(character, old) then -- a animação que o dono já tinha feito para este golpe
			return false
		end
	else
		p = play(rig, name, true)
		if not p then
			return false
		end
		local legs = WeaponMoves.Legs[name]
		if legs and p.opts.at and not rig.moving and math.abs(rig.root.AssemblyLinearVelocity.Y) < 1.5 then
			p.legs = BodyAnim.Play(character, legs, p.opts)
		end
	end
	if before then
		endStrike(rig)
	end
	halt(rig.draw)
	halt(rig.after)
	rig.draw, rig.after = nil, nil
	if not rig.away then
		hide(rig, false)
	end
	rig.strike = { weapon = weapon, kit = kit, move = move, name = name, play = p, clock = 0, rush = 1 / Formulas.StarWait(star), freeze = 0, frozen = false, hits = {} } -- rush: a mão do degrau alto é mais ligeira, e o gesto cabe na espera dela
	if kit.Guard and p then -- a guarda entra por baixo e fica um pouco depois do golpe
		if not rig.guard or rig.guard.stopAt then
			rig.guard = play(rig, kit.Guard)
		end
		rig.guardUntil = os.clock() + move.Length + kit.GuardTime
	end
	wake()
	return true
end

-- os avisos do Combat. true = o desenho é daqui
function WeaponFX.On(name: string, at: any, extra: any): boolean
	if type(extra) ~= "table" then
		return false
	end
	if name == "Swing" then
		return typeof(at) == "Instance" and at:IsA("Model") and at ~= player.Character and WeaponFX.Strike(at, extra.weapon)
	end
	local weapon = if name == "Throw" or name == "Tracer" then extra.weapon else string.match(name, "^Hit_(%w+)$")
	local by = extra.by
	if not (Kits[weapon] and typeof(by) == "Instance" and typeof(at) == "Vector3") then
		return false
	end
	local rig = rigs[by]
	local strike = rig and rig.strike
	if strike and strike.weapon ~= weapon then
		strike = nil
	end
	if name == "Throw" or name == "Tracer" then
		if not rig or typeof(extra.to) ~= "Vector3" then
			return false
		end
		if not strike then -- o golpe já acabou nesta tela (rede lenta): sai agora
			strike = { weapon = weapon, kit = Kits[weapon], move = Moves[Kits[weapon].Strikes[1]], name = Kits[weapon].Strikes[1], clock = 0, rush = 1, freeze = 0, frozen = true, hits = {} } :: Strike
			rig.strike = strike
			strike.clock = strike.move.Hit
		end
		strike.to = extra.to
		wake()
		return true
	end
	local hit: Hit = { name = name, weapon = weapon, point = at, net = tonumber(extra.net), on = if typeof(extra.on) == "Instance" then extra.on else nil }
	if not (rig and strike) then
		contact(hit, rig, nil)
		return true
	end
	if hit.on and hit.on:IsA("Model") and knocked(hit.on) and not calm() then
		KnockFX.Wait(hit.on, job, 0.5) -- já caiu no servidor, mas nesta tela a arma ainda não chegou
	end
	if strike.move.Sweep then
		local spot = rig.root.CFrame:PointToObjectSpace(at)
		hit.at = WeaponMoves.When(strike.name, spot.X, spot.Z)
	end
	table.insert(strike.hits, hit)
	wake()
	return true
end

---------------------------------------------------------------------
-- Sacar, segurar, guardar
---------------------------------------------------------------------

local function putAway(rig: Rig)
	endStrike(rig)
	for _, p in { rig.idle :: any, rig.draw :: any, rig.guard :: any, rig.after :: any } do
		halt(p)
	end
	rig.idle, rig.idleName, rig.draw, rig.guard, rig.after = nil, nil, nil, nil, nil
	dropBand(rig)
	if rig.drag then
		(rig.drag.Parent :: Instance):Destroy()
		rig.drag = nil
	end
	if rig.gleam then
		rig.gleam:Destroy()
		rig.gleam = nil
	end
	stretch(rig, 1)
	rig.pieces = nil
	hide(rig, false)
	if rig.weld and rig.base then
		rig.weld.C0 = rig.base
	end
	rig.weld, rig.base, rig.grip = nil, nil, CFrame.identity
	rig.tool, rig.kit, rig.weapon, rig.away = nil, nil, nil, false
end

local function takeOut(rig: Rig, tool: Tool, gesture: boolean)
	local weapon = tool:GetAttribute("WeaponId")
	local kit = WeaponMoves.Kit(weapon, tool:GetAttribute("Look"))
	if not kit then
		return
	end
	if rig.tool then
		putAway(rig)
	elseif rig.guard then
		halt(rig.guard)
		rig.guard = nil
	end
	halt(rig.draw)
	rig.tool, rig.kit, rig.weapon, rig.hidden, rig.retry = tool, kit, weapon, false, 0
	gloves(rig)
	gleam(rig, tool)
	if gesture and not carrying(rig.character) and not knocked(rig.character) then
		rig.draw = play(rig, kit.Draw)
		if rig.draw and rig.draw.grip and (Moves[kit.Draw].Show or 0) > 0 then
			hide(rig, true) -- ela aparece no meio do gesto
		end
	end
	wake()
end

-- a pose de baixo: parado ou andando
local function setIdle(rig: Rig, now: number, free: boolean)
	local want = if rig.kit and free then (if rig.moving then rig.kit.Run else rig.kit.Hold) else nil
	if want ~= rig.idleName and (want == nil or now >= rig.retry) then
		halt(rig.idle)
		rig.idle = if want then play(rig, want) else nil
		rig.idleName = if rig.idle then want else nil
		if want and not rig.idle then
			rig.retry = now + 0.5 -- as juntas ainda não chegaram
		end
	end
end

-- um quadro de um boneco; false = nada mais a fazer nele por enquanto
local function stepRig(rig: Rig, now: number, dt: number): boolean
	local character = rig.character
	local v = rig.root.AssemblyLinearVelocity
	local speed = Vector3.new(v.X, 0, v.Z).Magnitude
	rig.moving = speed > (if rig.moving then STILL else GO) or (rig.mine and rig.humanoid.MoveDirection.Magnitude > 0.1)
	local taken = BodyAnim.Taken(character)
	local free = not taken and not knocked(character)

	local strike = rig.strike
	if strike and (not free or not stepStrike(rig, strike, dt)) and rig.strike == strike then
		endStrike(rig)
	end
	-- a arma aparece no segundo dela; numa cena com as mãos ocupadas, some
	if rig.tool and not rig.away then
		local draw = rig.draw
		local wait = draw and not draw.stopAt and draw.grip and now - draw.start < (Moves[draw.name].Show or 0)
		hide(rig, taken or wait == true)
	end
	setIdle(rig, now, free)
	gloves(rig)
	if not free then
		halt(rig.guard)
		halt(rig.after)
		rig.guard, rig.after = nil, nil
	elseif rig.guard and not rig.strike and (now >= rig.guardUntil or (rig.tool and rig.tool:GetAttribute("Ammo") == 0)) then
		halt(rig.guard)
		rig.guard = nil
		if rig.kit and rig.kit.After then
			rig.after = play(rig, rig.kit.After)
			rig.smoke = true
		end
	end
	local after = rig.after
	if after and rig.smoke and now - after.start >= (Moves[after.name].Smoke or 0) then
		rig.smoke = false
		if fancy() and after.grip and near(rig.root.Position) then
			FX.Puff(CFrame.lookAt(muzzle(rig), muzzle(rig) + Vector3.yAxis), SMOKE)
		end
	end

	-- a arma na mão: as mesmas camadas e os mesmos pesos das juntas
	local grip, pull = CFrame.identity, 0
	for i = #rig.plays, 1, -1 do
		local _, _, done = cursor(rig.plays[i], now)
		if done then
			table.remove(rig.plays, i)
		end
	end
	for _, p in rig.plays do
		if p.grip then
			local t, weight = cursor(p, now)
			local g = BodyClips.Sample(p.grip, t, p.v).Grip
			local cf = CFrame.new(g[4], g[5], g[6]) * CFrame.Angles(g[1], g[2], g[3])
			grip = if weight >= 1 then cf else grip:Lerp(cf, weight)
			if weight > 0.5 then
				pull = WeaponMoves.Pull(p.name, t)
			end
		end
	end
	if rig.tool then
		turnGrip(rig, if free then grip else CFrame.identity)
		local blow = rig.strike
		stretch(rig, if blow and blow.play and blow.play.grip and not calm() then HitShow.Stretch(blow.name, blow.clock) else 1)
		if rig.kit and rig.kit.Fork then
			elastic(rig, pull > 0.5 and free and not rig.hidden)
		elseif rig.kit and rig.kit.Drag then
			dragSparks(rig, rig.moving and rig.strike == nil and rig.draw == nil and free and fancy() and math.abs(v.Y) < 1.5)
		end
	end
	if rig.draw and (rig.draw.stopAt or now - rig.draw.start >= Moves[rig.draw.name].Length) then
		rig.draw = nil
	end
	return rig.tool ~= nil or rig.strike ~= nil or #rig.plays > 0
end

local function forget(rig: Rig)
	if rigs[rig.character] == rig then
		rigs[rig.character] = nil
	end
	for _, c in rig.conns do
		c:Disconnect()
	end
	table.clear(rig.conns)
	pcall(putAway, rig)
	pcall(dropGloves, rig)
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local function step()
	local now = os.clock()
	local dt = math.clamp(now - last, 0, 0.1)
	last = now
	local busy = false
	for _, rig in rigs do
		if not rig.character:IsDescendantOf(game) or rig.humanoid.Health <= 0 or not rig.root.Parent then
			forget(rig)
		elseif rig.tool or rig.strike or #rig.plays > 0 then
			local ok, on = pcall(stepRig, rig, now, dt)
			if not ok then
				if not warned then
					warned = true
					warn("[WeaponFX]", on)
				end
				local bad = rig.strike
				rig.strike = nil
				if bad and bad.board then
					bad.board.Clear()
				end
			else
				busy = busy or on
			end
		end
	end
	for i = #jobs, 1, -1 do
		local one = jobs[i]
		local ok, on = pcall(one.step, now - one.t0)
		if not ok and not warned then
			warned = true
			warn("[WeaponFX]", on)
		end
		if not ok or not on then
			table.remove(jobs, i)
		end
	end
	if not busy and #jobs == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end
WeaponFX.Step = step

wake = function()
	if not connection then
		last = os.clock()
		connection = RunService.PreSimulation:Connect(step)
	end
end

-- quantos bonecos, coisas no ar e laço ligado (a conferência ao vivo: nada fica para trás)
function WeaponFX.Count(): (number, number, boolean)
	local n = 0
	for _ in rigs do
		n += 1
	end
	return n, #jobs, connection ~= nil
end

---------------------------------------------------------------------
-- Ligar
---------------------------------------------------------------------

function WeaponFX.Watch(character: Model): Rig?
	local known = rigs[character]
	if known then
		return known
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not (humanoid and root and root:IsA("BasePart")) or humanoid.Health <= 0 then
		return nil
	end
	local rig: Rig = {
		character = character,
		humanoid = humanoid,
		root = root,
		mine = player ~= nil and character == player.Character,
		grip = CFrame.identity,
		hidden = false,
		away = false,
		plays = {},
		retry = 0,
		guardUntil = 0,
		smoke = false,
		turn = 0,
		last = 0,
		long = 1,
		moving = false,
		conns = {},
	}
	rigs[character] = rig
	table.insert(
		rig.conns,
		character.ChildAdded:Connect(function(child)
			if child:IsA("Tool") then
				takeOut(rig, child, true)
			end
		end)
	)
	table.insert(
		rig.conns,
		character.ChildRemoved:Connect(function(child)
			if child ~= rig.tool then
				return
			end
			putAway(rig)
			task.delay(0.05, function() -- guardou e não pegou outra: soco na palma da mão, quem manda agora são os punhos
				if rigs[character] == rig and not rig.tool and not rig.strike and not carrying(character) and not knocked(character) and not BodyAnim.Taken(character) then
					rig.draw = play(rig, Kits.Soco.Draw)
				end
			end)
		end)
	)
	table.insert(
		rig.conns,
		character:GetAttributeChangedSignal("Carrying"):Connect(function()
			if carrying(character) then -- pegou o malote no meio do gesto
				halt(rig.draw)
				rig.draw = nil
			end
		end)
	)
	local tool = character:FindFirstChildOfClass("Tool")
	if tool then
		takeOut(rig, tool, false) -- já estava com ela quando entramos
	end
	return rig
end

local started = false

function WeaponFX.Start()
	if started then
		return
	end
	started = true
	local function onCharacter(character: Model)
		character:WaitForChild("Humanoid", 10)
		character:WaitForChild("HumanoidRootPart", 10)
		task.wait() -- as juntas chegam com o boneco
		if character:IsDescendantOf(game) then
			WeaponFX.Watch(character)
		end
	end
	local function onPlayer(other: Player)
		other.CharacterAdded:Connect(onCharacter)
		other.CharacterRemoving:Connect(function(character: Model)
			local rig = rigs[character]
			if rig then
				forget(rig)
			end
		end)
		if other.Character then
			onCharacter(other.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, other in Players:GetPlayers() do
		task.spawn(onPlayer, other)
	end
	task.spawn(function() -- a luva de quem está parado de mãos vazias (o laço de quadros está desligado para ele)
		while true do
			task.wait(LOOK)
			for character, rig in rigs do
				if character.Parent and rig.root.Parent then
					pcall(gloves, rig)
				end
			end
		end
	end)
end

return WeaponFX
