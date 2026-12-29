--[[
	RobHands (ModuleScript em StarterPlayer > StarterPlayerScripts): enquanto alguém está com o dedo num botão, o boneco dele faz o serviço daquele lugar,
	na tela dele e na de quem está perto. Vale para TODO ProximityPrompt que se segura: os gestos são o Shared/RobGestures, e um lugar novo ganha o de sempre.
	De onde vem o dedo:
	  • o meu: o ProximityPromptService avisa nesta tela no mesmo instante. O gesto não espera o servidor, nem pergunta se ele deixa;
	  • o dos outros: o servidor escreve em cada jogador o botão, a hora em que ele começou e se foi até o fim (o ObjectValue "Hands", Game/Hands);
	  • a vitrine do Lendário não se segura (quem está no desafio é o HeldBy dela): o RobberyFX avisa por aqui (Drive e Drop).
	O gesto não prende ninguém. Parado, o corpo DESENHADO chega perto da coisa e as mãos encostam nela (a HumanoidRootPart fica onde está, como na cena do
	RobStage; a minha fica presa só enquanto o corpo está fora do lugar). Andando, no ar, sentado, no skate ou num veículo, as pernas ficam com quem já mexia
	nelas e só o tronco e os braços trabalham. Quem desenha é o RobStage (o gesto no lugar dele); o boneco antigo (R6), ou o que ainda não chegou inteiro, fica com o clipe
	RobHands do BodyAnim.
	Onde há cena (o caixa e as vitrines), o gesto cobre a espera até ela abrir, sai da frente quando ela começa e volta na hora se ela acabar com o botão
	ainda apertado. Soltou: em Config.RobHands.Out s o corpo está de volta. Completou: um soquinho de alegria, se deu mesmo certo.
	Enquanto eu seguro um botão, só ele fica ligado (PromptFilter.Focus): com vários por perto, o Roblox escolhe qual mostrar por onde a câmera olha, e virar a
	câmera no meio trocava o botão debaixo do dedo.
	  • RobHands.Start(hooks)              hooks: Covered(boneco) = uma cena está com este corpo; Soon(botão, desde) = a cena dele pode abrir a qualquer momento (o
	                                       corpo não sai do lugar); Filming() = a câmera está na minha cena; Began(botão) e Ended(botão, completou?) = o meu dedo
	  • RobHands.Step(now, dt)             um quadro (antes do RobStage.Flush)
	  • RobHands.Let(botão) -> boolean     eu já soltei este botão antes do fim, e não apertei de novo
	  • RobHands.Yield(boneco)             uma cena vai começar neste corpo: devolve tudo já
	  • RobHands.Drive(jogador, botão, desde), RobHands.Drop(jogador, botão)      um segurar que não vem de um dedo
	  • RobHands.Of(jogador) -> botão?     o que ele está segurando
	  • RobHands.Quit(jogador, botão, desde) -> boolean     outra pessoa soltou este botão antes do fim, neste segurar que começou em `desde` (é o servidor
	                                       quem diz; o HeldBy dela pode demorar mais)
	  • RobHands.Shove()                   um golpe vai jogar o meu corpo: a trava do gesto sai já, e por Config.RobHands.Shove s nada o prende de novo
	  • RobHands.Shoved() -> boolean       esse tempo ainda não acabou (o Humanoid demora dois quadros a dizer que ele saiu do chão)
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local RobGestures = require(Shared:WaitForChild("RobGestures"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local RobStage = require(script.Parent:WaitForChild("RobStage"))

local RobHands = {}

local R = Config.RobHands
local C = Config.RobberyFX.Scene
local FLAT = Vector3.new(1, 0, 1)
local GRAB = { PROMPT_ROB = true, PROMPT_GRAB = true, PROMPT_HACK = true } -- o ID do dono em Config.Animations.GrabCash vale nestes
local localPlayer = Players.LocalPlayer

type Hooks = {
	Covered: ((Model) -> boolean)?, Soon: ((ProximityPrompt, number) -> boolean)?, Filming: (() -> boolean)?,
	Began: ((ProximityPrompt) -> ())?, Ended: ((ProximityPrompt, boolean) -> ())?,
}
type Grip = {
	who: Player, prompt: ProximityPrompt, key: any, act: any, mine: boolean, driven: boolean,
	since: number, hold: number, -- quando começou (os.clock()) e quanto dura
	before: number, -- o que ele já levava
	done: number?, proud: boolean, -- completou, e já está comemorando
	sure: boolean, -- o botão estourou mesmo (o soltar que chega no fim do tempo pode ser só o dedo que subiu um tiquinho antes)
	stage: RobStage.Stage?, clip: ((number?) -> ())?, of: Model?, retry: number, -- o desenho (ou o clipe do R6), em que boneco, e quando tentar de novo
	box: CFrame, size: Vector3, -- a peça do botão
	from: Vector3?, spot: Vector3, offset: Vector3, extra: number, -- de onde a conta foi feita, o ponto, e o passo que o corpo desenhado dá até ela
	walk: number, turn: number, near: number, -- 0 a 1
	pinned: BasePart?,
	wheel: { { part: BasePart, rest: CFrame } }?, spun: number, hand: number?, -- a peça do mundo que a mão gira (Act.Spin), o quanto já girou e onde a mão estava
}

local hooks: Hooks = {}
local grips: { [Player]: Grip } = {}
local fading: { RobStage.Stage } = {} -- os que já acabaram, saindo
local seen: { [Player]: { value: any, at: any, prompt: any, since: number } } = {} -- o que o servidor já disse de cada um: o último botão, e desde quando
local let: ProximityPrompt? = nil
local shoved = 0 -- até quando (os.clock()) o meu corpo é de um golpe que o jogou
local focused = false -- os outros botões estão desligados por nossa causa
local SURE = 0.04 -- o soltar e o estouro chegam no mesmo quadro, em qualquer ordem: o quanto se espera pelo segundo (s). Os dos outros vêm juntos: metade
local params: RaycastParams? = nil

local function flat(v: Vector3): Vector3?
	local f = v * FLAT
	return if f.Magnitude > 1e-3 then f.Unit else nil
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function toward(from: number, to: number, step: number): number
	return if from < to then math.min(to, from + step) else math.max(to, from - step)
end

local function carrying(character: Model?): number
	return tonumber(character and character:GetAttribute("Carrying")) or 0
end

-- a peça do botão: onde está e de que tamanho é
local function boxOf(prompt: ProximityPrompt): (CFrame?, Vector3)
	local host = prompt.Parent
	if host and host:IsA("Attachment") then
		return host.WorldCFrame, Vector3.one * 0.8
	elseif host and host:IsA("BasePart") then
		return host.CFrame, host.Size
	elseif host and host:IsA("Model") then
		return host:GetBoundingBox()
	end
	return nil, Vector3.one
end

---------------------------------------------------------------------
-- O corpo: onde ele fica, para onde vira e o quanto agacha
---------------------------------------------------------------------

-- parado no chão? (andando, no ar, sentado, em cima do skate ou de um veículo da corrida, ou levando um empurrão, as pernas não são nossas)
local function steady(grip: Grip, character: Model, humanoid: Humanoid, root: BasePart): boolean
	if humanoid.Sit or character:GetAttribute("Skate") == true then -- (os seis veículos ligam o mesmo atributo: Game/Rides)
		return false
	elseif grip.mine then -- (presa, a raiz não cai: o chão que o Humanoid diz não conta)
		return not RobHands.Shoved() and humanoid.MoveDirection.Magnitude <= 0.1 and not humanoid.Jump
			and (grip.pinned ~= nil or humanoid.FloorMaterial ~= Enum.Material.Air)
	end
	local v = root.AssemblyLinearVelocity
	return (v * FLAT).Magnitude <= C.Walk and math.abs(v.Y) < 4
end

local function sieve(): RaycastParams
	local p = params or RaycastParams.new()
	params = p
	local skip: { Instance } = { FX.Folder() }
	for _, one in Players:GetPlayers() do
		if one.Character then
			table.insert(skip, one.Character)
		end
	end
	p.FilterType = Enum.RaycastFilterType.Exclude
	p.FilterDescendantsInstances = skip
	p.RespectCanCollide = true
	return p
end

-- o passo que o corpo desenhado dá para encostar: até Near studs, sem atravessar nada e sem subir nem descer mais que um degrau
local function reach(grip: Grip, feet: Vector3, look: Vector3, scale: number)
	local spot, out = RobGestures.Touch(grip.act, grip.box, grip.size, feet + Vector3.new(0, 2 * scale, 0), look)
	grip.from, grip.spot = feet, spot
	local need = grip.act.Reach * scale
	local way = (spot + out * need - feet) * FLAT
	local far = way.Magnitude
	if far > 0.05 then
		way *= math.min(far, R.Near) / far
		local sort = sieve()
		for _, y in { 1.2, 3.4 } do -- na altura da canela e na do peito
			local hit = workspace:Spherecast(feet + Vector3.new(0, y * scale, 0), 0.5 * scale, way, sort)
			if hit then
				way *= math.clamp((hit.Distance - 0.1) / math.max(0.1, way.Magnitude), 0, 1)
			end
		end
		local ground = workspace:Raycast(feet + way + Vector3.new(0, 2 * scale, 0), Vector3.new(0, -3.5 * scale, 0), sort)
		local step = if ground then ground.Position.Y - feet.Y else math.huge
		way = if math.abs(step) <= R.Floor * scale then way + Vector3.new(0, step, 0) else Vector3.zero
	end
	grip.offset = way
	local gap = (spot - feet - way) * FLAT
	grip.extra = math.clamp(gap.Magnitude - need, 0, R.Extra * scale)
end

local function pin(grip: Grip, root: BasePart?)
	if grip.pinned == root then
		return
	end
	local old = grip.pinned
	grip.pinned = nil
	if old then
		RobStage.Loose(old)
	end
	if root and RobStage.Pin(root) then
		grip.pinned = root
		-- o vigia: aconteça o que acontecer, ninguém fica preso
		task.delay(grip.hold + R.Pin, function()
			if grip.pinned == root then
				pin(grip, nil)
			end
		end)
	end
end

-- o quadro da coisa, o corpo nele, o quanto agacha e o quanto a cintura vira. settled = como fica depois de chegar (é com isso que as notas são planejadas)
local function layout(grip: Grip, root: BasePart, humanoid: Humanoid, settled: boolean?): (CFrame, CFrame, number, number)
	local scale = root.Size.Y / 2
	local feet = root.Position - Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)
	local u = if settled then 1 - grip.walk else smooth(grip.near)
	local hop = 4 * u * (1 - u) * math.min(1.1, (grip.offset * FLAT).Magnitude * 0.28) -- vai e volta num pulinho, não escorregando
	local size, box = grip.size, grip.box
	local half = (math.abs(box.RightVector.Y) * size.X + math.abs(box.UpVector.Y) * size.Y + math.abs(box.LookVector.Y) * size.Z) / 2
	local face = grip.act.Face
	local frame, home, low, twist = RobGestures.Layout(grip.act, {
		Feet = feet + grip.offset * u, Look = flat(root.CFrame.LookVector) or -Vector3.zAxis, Spot = grip.spot,
		Bottom = if face then grip.spot.Y else box.Position.Y - half, Top = if face then grip.spot.Y else box.Position.Y + half,
		Scale = scale, Turn = if settled then 1 else grip.turn, Walk = grip.walk, Extra = grip.extra * u,
	})
	return frame + Vector3.new(0, hop, 0), home, low, twist
end

---------------------------------------------------------------------
-- A roda do cofre: gira com a mão que está nela (Act.Spin)
---------------------------------------------------------------------

-- as peças dela no modelo que está no lugar da peça do botão: o cofre do salão é desenhado por esta tela (HomeInside), numa pasta do Workspace
local function wheelOf(grip: Grip): { { part: BasePart, rest: CFrame } }
	local out = {}
	local name = grip.act.Spin[3]
	for _, folder in workspace:GetChildren() do
		local model = if folder:IsA("Folder") then folder:FindFirstChild("Cofre") else nil
		if model and model:IsA("Model") and (model:GetPivot().Position - grip.box.Position).Magnitude < grip.size.Magnitude and not model:GetAttribute("SceneOpen") then
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") and string.sub(d.Name, 1, #name) == name then
					table.insert(out, { part = d, rest = d.CFrame })
				end
			end
			break
		end
	end
	return out
end

-- de volta ao lugar exato, antes de a porta abrir (o VaultCam conta de onde ela está)
local function unspin(grip: Grip)
	for _, w in grip.wheel or {} do
		w.part.CFrame = w.rest
	end
	grip.wheel, grip.hand = {}, nil
end

local function spin(grip: Grip, stage: RobStage.Stage)
	local def, state = grip.act.Spin, stage.last
	if not def or not state or grip.done or grip.walk > 0 then
		return
	end
	local wheel = grip.wheel or wheelOf(grip)
	grip.wheel = wheel
	local palm = state.Palms.R.Position - Vector3.new(def[1], def[2], 0)
	local far = Vector2.new(palm.X, palm.Y).Magnitude
	if math.abs(palm.Z) > 0.7 or far > 1 or far < 0.2 then -- a mão não está nela
		grip.hand = nil
		return
	end
	local a = math.atan2(palm.Y, palm.X)
	if grip.hand then
		grip.spun += (a - grip.hand + math.pi) % (2 * math.pi) - math.pi
	end
	grip.hand = a
	local turn = stage.frame.Rotation * CFrame.Angles(0, 0, grip.spun) * stage.frame.Rotation:Inverse()
	for _, w in wheel do
		w.part.CFrame = CFrame.new(w.rest.Position) * turn * w.rest.Rotation
	end
end

---------------------------------------------------------------------
-- O desenho
---------------------------------------------------------------------

-- tira o desenho deste boneco; hard = já (outra cena vai começar nele)
local function rest(grip: Grip, now: number, hard: boolean?)
	pin(grip, nil)
	unspin(grip)
	if grip.mine and grip.of then
		grip.of:SetAttribute("AtWork", false)
	end
	local stage, clip = grip.stage, grip.clip
	grip.stage, grip.clip, grip.of = nil, nil, nil
	grip.near, grip.retry = 0, 0
	-- soltou na última hora: o que se esperou para saber se ia até o fim sai do tempo de voltar
	local out = R.Out - (if grip.done and not grip.sure then math.min(now - grip.done, R.Out / 2) else 0)
	if clip then
		clip(out)
	end
	if stage and hard then
		RobStage.Stop(stage)
	elseif stage then
		RobStage.Leave(stage, now, out)
		table.insert(fading, stage)
	end
end

local function draw(grip: Grip, character: Model, root: BasePart, humanoid: Humanoid, now: number)
	if now < grip.retry then
		return
	end
	grip.of = character
	local lean = BodyClips.Get("GrabCash")
	if GRAB[grip.key] and lean and BodyAnim.HasId("GrabCash", character) then -- a animação do dono do jogo
		grip.clip = grip.clip or BodyAnim.Play(character, "GrabCash", { looped = true, speed = lean.Length * 4 / math.max(0.5, grip.hold) })
		grip.retry = if grip.clip then math.huge else now + 0.1
		return
	end
	if RobStage.Can(character) then
		for _, old in fading do -- o de antes, neste boneco, sai de vez
			if old.character == character then
				RobStage.Stop(old)
			end
		end
		local frame, home, low, twist = layout(grip, root, humanoid, true)
		local stage = RobStage.Play({
			act = grip.act, character = character, frame = frame, hold = grip.hold, begin = grip.since, parts = {}, drawer = {}, mine = grip.mine, item = nil,
			stay = { home = home, low = low, twist = twist },
		})
		if stage then
			if grip.clip then
				grip.clip()
			end
			grip.stage, grip.clip = stage, nil
			if grip.mine then
				character:SetAttribute("AtWork", true) -- (a lanterna de quem invade uma casa passa para a boca: HomeInside)
			end
			return
		end
	end
	grip.retry = now + 0.1 -- o boneco ainda está chegando, ou é o antigo
	grip.clip = grip.clip or BodyAnim.Play(character, "RobHands", { looped = true, walks = true, hands = true })
end

-- um quadro de um segurar; false = acabou
local function step(grip: Grip, now: number, dt: number, eye: Vector3?): boolean
	if grip.done and not grip.sure and now - grip.done > (if grip.mine then SURE else SURE / 2) then -- soltou na última hora: não completou
		if grip.mine then
			let = grip.prompt
			if hooks.Ended then
				hooks.Ended(grip.prompt, false)
			end
		end
		return false
	end
	local open = grip.done == nil or not grip.sure
	local character = grip.who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not grip.done then
		local box, size = nil, Vector3.one
		if grip.prompt:IsDescendantOf(workspace) then
			box, size = boxOf(grip.prompt)
		end
		if not box or not grip.who.Parent or now - grip.since > grip.hold + 1 then
			return false -- a coisa sumiu, a pessoa saiu, ou o soltar se perdeu
		end
		if (box.Position - grip.box.Position).Magnitude > 0.3 then
			grip.from = nil
		end
		grip.box, grip.size = box, if grip.act.Box then Vector3.new(grip.act.Box[1], grip.act.Box[2], grip.act.Box[3]) else size
	end
	if not (character and root and root:IsA("BasePart") and humanoid) or character ~= (grip.of or character) then
		rest(grip, now)
		return open
	end
	local covered = hooks.Covered ~= nil and hooks.Covered(character)
	local far = not grip.mine and eye ~= nil and (root.Position - eye).Magnitude > (if localPlayer:GetAttribute("LowGfx") == true then R.FarLow else R.Far)
	if covered or far or RobStage.Tied(character) or humanoid.Health <= 0 then
		if grip.stage or grip.clip then
			rest(grip, now)
		end
		return open
	end

	local still = steady(grip, character, humanoid, root)
	local feet = root.Position - Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)
	if grip.done and grip.from and (feet - grip.from).Magnitude > R.Near then
		return false -- completou e já está em outro lugar (entrou no banco, caiu na cabine da roda-gigante): o gesto ficou para trás
	elseif not grip.from or (feet - grip.from).Magnitude > 0.4 then
		reach(grip, feet, flat(root.CFrame.LookVector) or -Vector3.zAxis, root.Size.Y / 2)
	end
	if not grip.stage then
		if not grip.clip then
			grip.walk = if still then 0 else 1 -- começou andando: as pernas nem são tocadas
		end
		draw(grip, character, root, humanoid, now)
	end
	grip.walk = toward(grip.walk, if still then 0 else 1, dt / R.Walk)
	grip.turn = toward(grip.turn, 1, dt / R.Turn)
	local going = still and not (grip.done and now - grip.done > grip.act.Grab.Length - R.Back) and not (hooks.Soon and hooks.Soon(grip.prompt, grip.since))
	grip.near = toward(grip.near, if going then 1 else 0, dt / (if going then R.Step elseif still then R.Back else R.Walk))

	local stage = grip.stage
	if not stage then
		return grip.done == nil or now - grip.done < 0.1
	end
	if grip.mine then -- (o que não tem soquinho solta a pessoa na hora: o servidor pode levá-la dali)
		local free = grip.done ~= nil and grip.act.Cheer == false
		pin(grip, if still and not free and grip.near > 0 and (grip.offset * FLAT).Magnitude > 0.3 then root else nil)
	end
	stage.frame, stage.home, stage.rig.Low, stage.rig.Twist = layout(grip, root, humanoid)
	stage.legs = 1 - smooth(grip.walk)
	if grip.done and grip.sure and not grip.proud then
		if grip.act.Cheer == false then -- outra coisa começa daqui (a porta do cofre abre, uma tela entra): a última pose espera um instante por ela e sai
			if now - grip.done > R.Linger then
				return false
			end
		elseif not grip.act.Proof or carrying(character) > grip.before then
			grip.proud = true
			RobStage.Done(stage, now)
		elseif now - grip.done > R.Proof then
			return false -- segurou até o fim, mas não levou nada
		end
	end
	local on = RobStage.Step(stage, now)
	spin(grip, stage)
	return on
end

---------------------------------------------------------------------
-- O dedo
---------------------------------------------------------------------

local function begin(who: Player, prompt: ProximityPrompt, since: number, driven: boolean?)
	local now = os.clock()
	local old = grips[who]
	if old then
		rest(old, now)
	end
	local host = prompt.Parent
	local item = host and host.Parent
	local key = prompt:GetAttribute("ActionKey") or prompt.Name
	local box, size = boxOf(prompt)
	local mine = who == localPlayer
	local hold = SpeedGate.Hold(prompt)
	grips[who] = {
		who = who, prompt = prompt, key = key, act = RobGestures.For(key, item and item:GetAttribute("Rarity")), mine = mine, driven = driven == true,
		since = since, hold = if hold > 0 then hold else Config.Hacker.Session,
		before = carrying(who.Character), done = nil, proud = false, sure = driven == true, stage = nil, clip = nil, of = nil, retry = 0,
		box = box or CFrame.identity, size = size, from = nil, spot = Vector3.zero, offset = Vector3.zero, extra = 0, walk = 0, turn = 0, near = 0, pinned = nil,
		wheel = nil, spun = 0, hand = nil,
	}
end

local function over(who: Player, prompt: ProximityPrompt, completed: boolean)
	local grip = grips[who]
	if not grip or grip.prompt ~= prompt or grip.done then
		return
	elseif completed then
		grip.done = os.clock()
		unspin(grip)
	else
		rest(grip, os.clock())
		grips[who] = nil
	end
end

local function onBegan(prompt: ProximityPrompt, who: Player)
	if who ~= localPlayer or prompt.HoldDuration <= 0 then
		return
	end
	let, focused = nil, true
	begin(who, prompt, os.clock())
	PromptFilter.Focus(prompt)
	if hooks.Began then
		hooks.Began(prompt)
	end
end

-- os outros botões de volta (com a câmera na cena, quem os devolve é ela)
local function unfocus()
	if focused then
		focused = false
		if not (hooks.Filming and hooks.Filming()) then
			PromptFilter.Focus(nil)
		end
	end
end

-- o soltar e o estouro chegam juntos no fim do tempo, em qualquer ordem
local function onOver(prompt: ProximityPrompt, who: Player, fired: boolean)
	local grip = grips[who]
	if who ~= localPlayer or not grip or grip.prompt ~= prompt or grip.driven then
		return
	end
	grip.sure = grip.sure or fired
	if grip.done then
		return
	end
	local completed = fired or os.clock() - grip.since >= grip.hold - 0.05
	let = if completed then nil else prompt
	over(who, prompt, completed)
	unfocus()
	if hooks.Ended then
		hooks.Ended(prompt, completed)
	end
end

-- os outros: o que o servidor escreveu mudou?
local function listen(who: Player, now: number)
	local slot = who:FindFirstChild("Hands")
	if not (slot and slot:IsA("ObjectValue")) then
		return
	end
	local value, at = slot.Value, slot:GetAttribute("At")
	local last, grip = seen[who], grips[who]
	if grip and grip.done and at ~= nil and slot:GetAttribute("Fired") == at then
		grip.sure = true
	end
	if last and last.value == value and last.at == at then
		return
	end
	seen[who] = { value = value, at = at, prompt = value or (last and last.prompt), since = now }
	if value and value:IsA("ProximityPrompt") then
		local age = if type(at) == "number" then math.clamp(workspace:GetServerTimeNow() - at, 0, 5) else 0
		if last and last.value == value and last.at == nil and grip then
			grip.since = now - age -- a hora chegou um pouco depois do botão
		else
			begin(who, value, now - age)
		end
	elseif grip and not grip.driven then
		local fired = at ~= nil and slot:GetAttribute("Fired") == at
		over(who, grip.prompt, fired or now - grip.since >= grip.hold - math.min(0.15, grip.hold * 0.2))
		grip.sure = fired
	end
end

function RobHands.Of(who: Player): ProximityPrompt?
	local grip = grips[who]
	return if grip and not grip.done then grip.prompt else nil
end

function RobHands.Let(prompt: ProximityPrompt?): boolean
	return prompt ~= nil and let == prompt
end

function RobHands.Quit(who: Player, prompt: ProximityPrompt?, from: number): boolean
	local slot, last = who:FindFirstChild("Hands"), seen[who]
	if not (slot and last) or last.value ~= nil or last.prompt ~= prompt or last.since < from or os.clock() - last.since <= SURE / 2 then
		return false
	end
	return slot:GetAttribute("Fired") ~= slot:GetAttribute("At")
end

function RobHands.Yield(character: Model)
	for _, grip in grips do
		if grip.of == character then
			rest(grip, os.clock(), true)
		end
	end
	for _, stage in fading do
		if stage.character == character then
			RobStage.Stop(stage)
		end
	end
end

function RobHands.Shoved(): boolean
	return os.clock() < shoved
end

function RobHands.Shove()
	shoved = os.clock() + R.Shove
	local own = grips[localPlayer]
	if own then
		pin(own, nil)
	end
end

-- (só quem não está com o dedo em nada: o dedo manda mais)
function RobHands.Drive(who: Player, prompt: ProximityPrompt, since: number)
	if not grips[who] and os.clock() - since < Config.Hacker.Session then
		begin(who, prompt, since, true)
	end
end

function RobHands.Drop(who: Player, prompt: ProximityPrompt)
	local grip = grips[who]
	if grip and grip.driven then
		over(who, prompt, false)
	end
end

function RobHands.Step(now: number, dt: number)
	local camera = workspace.CurrentCamera
	local eye = camera and camera.CFrame.Position
	for _, who in Players:GetPlayers() do
		if who ~= localPlayer then
			listen(who, now)
		end
	end
	for i = #fading, 1, -1 do
		if not RobStage.Step(fading[i], now) then
			table.remove(fading, i)
		end
	end
	local own = grips[localPlayer]
	if own and not own.done and not own.driven then
		focused = true
		PromptFilter.Focus(own.prompt) -- (a câmera de uma cena que acaba no meio liga todos de novo)
	else
		unfocus()
	end
	for who, grip in grips do
		local ok, on = pcall(step, grip, now, dt, eye)
		if not ok then
			warn("[RobHands]", on)
		end
		if (not ok or not on) and grips[who] == grip then
			grips[who] = nil
			pcall(rest, grip, now)
		end
	end
end

function RobHands.Start(given: Hooks)
	hooks = given
	BodyClips.Add({ RobHands = RobGestures.Clip :: any })
	ProximityPromptService.PromptButtonHoldBegan:Connect(onBegan)
	ProximityPromptService.PromptButtonHoldEnded:Connect(function(prompt: ProximityPrompt, who: Player)
		onOver(prompt, who, false)
	end)
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		onOver(prompt, who, true)
	end)
	Players.PlayerRemoving:Connect(function(who: Player)
		seen[who] = nil
	end)
end

return RobHands
