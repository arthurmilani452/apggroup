--[[
	BodyAnim (ModuleScript em StarterPlayer > StarterPlayerScripts): toca as animações do corpo (F-7), só na tela de cada jogador.
	  • BodyAnim.Play(character, clip, opts?) -> stop?  toca o clipe `clip` no boneco e devolve a função que para (nil = não tocou:
	                                                    boneco sem juntas, clipe que não existe, nocauteado, morto)
	      opts: speed, looped, seconds (dura isso: o laço para lá, o resto estica ou espera caído no chão);
	            from (já se passaram tantos segundos: entra no meio; só nos clipes por código);
	            lean() (radianos: tomba o corpo inteiro para o lado, + = esquerda; o skate nas curvas);
	            at (fica parado na pose desse segundo até alguém parar: a cena de abertura com "menos movimento");
	            pose(now) (o giro de cada junta vem de fora, a cada quadro, no lugar do desenho do clipe; a junta que ele não der fica com quem
	            toca por baixo, e nil = o desenho. É o andar de skate: SkateFX);
	            walks (é o andar de alguém: não congela com "menos movimento");
	            legs() (0 a 1: quanto o clipe manda no quadril e nas pernas; 0 = elas ficam com quem toca por baixo, que está correndo);
	            hands (as mãos estão ocupadas: vale como corpo de outro no Taken, e a arma sai da mão. O gesto de quem segura um botão, RobHands)
	  • BodyAnim.Reserve(character, joints) -> release  essas juntas são de outro módulo, que escreve nelas depois
	  • BodyAnim.Pose(character, joints?, weight?)      o corpo inteiro vem de fora (a cena do roubo, o RobStage), quadro a quadro: o Transform de cada
	                                                    junta e o peso dele por cima do que estava tocando; nil = devolve o boneco
	  • BodyAnim.Again(character)                       desenha este boneco de novo já neste quadro: a pose de um clipe dele (opts.pose) acabou de mudar
	  • BodyAnim.Shift(character, shift?)               o corpo inteiro desenhado fora do lugar dele, por cima de tudo o que toca: shift() dá o CFrame, no
	                                                    quadro da raiz (o reforço saindo de dentro da porta: GuardLife); nil = de volta ao lugar
	  • BodyAnim.Live[clip]                             uma função que dá a pose do clipe ao vivo, no lugar do desenho dele (o BagLife, no malote)
	  • BodyAnim.Swap(character, clip, opts)            uma função: quem tem jeito próprio (os policiais e os seguranças, GuardLife) toca o clipe dele no lugar do que foi
	                                                    pedido; devolve o nome e as opções, ou nil. Um clipe com Down = true pode tocar em quem está nocauteado
	  • BodyAnim.Links(character, names)                o encaixe (C0 e C1) dessas juntas; nil se faltar alguma
	  • BodyAnim.Taken(character)                       alguém está com o corpo ou com os braços dele (Pose, Reserve ou um clipe com hands)
	  • BodyAnim.Whole(model), BodyAnim.Arrived(model, limit?)   um boneco montado no servidor chega na tela em pedaços: já estão todas as peças que ele contou
	                                                    (CraftedBody.Count)? O segundo espera por elas, no máximo limit segundos (sem ele, Config.BodyAnim.Arrive)
	  • BodyAnim.HasId(clip, character?)                existe um ID do dono do jogo para esse clipe
	  • BodyAnim.Busy(character)                        algo que manda mais que o boneco parado está tocando? (malote, golpe, queda, dança: a
	                                                    Priority 1 para cima, ou a cena do roubo) O LiveBody pergunta antes de cada mania
	Um clipe novo (uma dancinha, por exemplo) é só isto: a tabela dele no Shared/BodyClips, o nome no Config.Animations (vazio, o lugar do ID) e
	BodyAnim.Play(boneco, "NomeDoClipe"). A função devolvida para antes da hora, em stop(segundos) ou no Out do clipe; sem chamar, ele acaba sozinho (o que
	repete, só parando).
	  • BodyAnim.Start()                                carrega os IDs e liga as poses que seguem atributo: Carrying (malote) e Knocked
	Qual toca (contrato B):
	  1) o ID em Config.Animations[<clip>], feito no Moon Animator ou no editor do Roblox, pelo Animator. O do boneco de um jogador é
	     tocado na tela DELE e o Roblox leva para as outras (aqui, num boneco alheio, nada toca: seria a mesma animação duas vezes);
	  2) o clipe por código de Shared/BodyClips, escrito no Transform das juntas (Motor6D, ou AnimationConstraint dos bonecos novos) a
	     cada RunService.PreSimulation, que vem depois das animações do quadro. Só as juntas do clipe mudam: o resto continua andando.
	     Um ID que não carrega (apagado, ou publicado fora do grupo dono do jogo) cai neste.
	Vários clipes no mesmo boneco se somam por junta: o de maior Priority por cima, entrando e saindo suave (In e Out). O nocaute para
	tudo, menos o próprio Dizzy e as quedas (quem já levantou e volta a pé, com o atributo Back, vale como de pé). O laço de quadros só existe enquanto algo toca, e some junto com o boneco.
	"Menos movimento": os laços (tonto, malote, skate) viram uma pose parada.
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))

local BodyAnim = {}

-- (boneco) -> os giros por junta (nomes do R15, em CFrame), o peso de cada um (sem ele, 1) e o que soma no que já tocava (o quadril que
-- desce, os joelhos). Devolvendo nil, ou no boneco antigo (R6), vale o desenho do clipe
type Pose = (Model) -> ({ [string]: CFrame }?, { [string]: number }?, { [string]: CFrame }?)
BodyAnim.Live = {} :: { [string]: Pose }
BodyAnim.Swap = nil :: ((Model, string, any) -> (string?, any))?

export type Options = {
	speed: number?,
	looped: boolean?,
	seconds: number?,
	from: number?,
	lean: (() -> number)?,
	at: number?,
	pose: ((now: number) -> { [string]: CFrame }?)?,
	walks: boolean?,
	legs: (() -> number)?,
	hands: boolean?,
}
type Joint = { inst: any, rest: CFrame?, base: CFrame?, wrote: CFrame? } -- rest = o giro do C0 no R6; base = a animação de baixo
type Layer = {
	name: string,
	asked: string, -- o nome pedido (antes do Swap)
	clip: any,
	start: number,
	opts: Options,
	order: number,
	stopAt: number?,
	stopTime: number,
	pose: { [string]: { number } },
	pose6: { [string]: { number } }?,
}
type Body = {
	character: Model,
	root: BasePart,
	humanoid: Humanoid?,
	r6: boolean,
	scale: number,
	joints: { [string]: Joint },
	layers: { Layer },
	reserved: { [string]: number },
	driven: { [string]: CFrame }?, -- a pose que veio de fora (BodyAnim.Pose) e o peso dela
	weight: number,
	shift: (() -> CFrame)?, -- (BodyAnim.Shift; só no R15)
	drawn: number, -- quando foi desenhado pela última vez (BodyAnim.Rest)
}

local ROOT_TALL = 2 -- altura da HumanoidRootPart do boneco padrão (studs): os deslocamentos dos clipes são dele
local R6_PIVOT = CFrame.new(0, -1, 0) -- no R6 a junta da raiz fica no meio do tronco; os clipes giram o corpo pelo quadril
local ON_KNOCK = { Dizzy = true, Slip = true, SkateFall = true } -- o que pode tocar em quem está nocauteado
local KNOCK_FADE = 0.12
local LEGS: { [string]: boolean } = { Root = true, RightHip = true, RightKnee = true, RightAnkle = true, LeftHip = true, LeftKnee = true, LeftAnkle = true }
-- a onça da tropa (Shared/BeastRig): correndo, a raiz, a espinha e as quatro pernas são do galope, e a patada é só da cabeça
for _, joint in { "Front", "Fore", "Paw", "Hind", "Shank", "Hock" } do
	LEGS[joint .. "R"], LEGS[joint .. "L"] = true, true
end
LEGS.Spine = true

local localPlayer = Players.LocalPlayer
local bodies: { [Model]: Body } = {}
local tracks: { [string]: Animation } = {}
local broken: { [string]: boolean } = {} -- ID que não carregou: vale o clipe por código
local connection: RBXScriptConnection? = nil
local serial = 0
local warned = false

local function lessMotion(): boolean
	return localPlayer ~= nil and localPlayer:GetAttribute("LessMotion") == true
end

-- o ID do dono para este clipe; no boneco antigo (R6) não vale: a animação dele é feita no R15 e não mexeria nada
local function idOf(name: string, character: Model?): string?
	local id = (Config.Animations :: any)[name]
	if type(id) ~= "string" or id == "" or broken[name] then
		return nil
	end
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return if humanoid and humanoid.RigType == Enum.HumanoidRigType.R6 then nil else id
end

-- no chão, nocauteado (quem já levantou e volta a pé está de pé)
local function fallen(character: Model): boolean
	return character:GetAttribute("Knocked") == true and character:GetAttribute("Back") ~= true
end

local function onKnock(name: string, clip: any): boolean
	return ON_KNOCK[name] == true or clip.Down == true
end

function BodyAnim.HasId(name: string, character: Model?): boolean
	return idOf(name, character) ~= nil
end

---------------------------------------------------------------------
-- O boneco
---------------------------------------------------------------------

local function isJoint(inst: Instance): boolean
	return inst:IsA("Motor6D") or inst:IsA("AnimationConstraint")
end

local function newBody(character: Model): Body?
	local root = character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return nil
	end
	local found: { [string]: Instance } = {}
	for _, d in character:GetDescendants() do
		if isJoint(d) and not found[d.Name] then
			found[d.Name] = d
		end
	end
	local r6 = found["Right Shoulder"] ~= nil and found.RightShoulder == nil
	local joints: { [string]: Joint } = {}
	local any = false
	for name, inst in found do
		joints[name] = { inst = inst, rest = if r6 then (inst :: Motor6D).C0.Rotation else nil }
		any = true
	end
	if not any then
		return nil
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local scale = root.Size.Y / ROOT_TALL
	return { character = character, root = root, humanoid = humanoid, r6 = r6, scale = scale, joints = joints, layers = {}, reserved = {}, driven = nil, weight = 0, drawn = 0 }
end

local function writeJoint(joint: Joint, value: CFrame)
	joint.inst.Transform = value
	joint.wrote = joint.inst.Transform -- como ficou guardado (o Roblox arredonda): é com este que a leitura seguinte é comparada
end

-- a animação de baixo naquela junta: o que está escrito agora, a menos que seja o que nós escrevemos no quadro anterior (quando
-- nenhuma animação do Roblox mexe na junta, ninguém escreve por cima)
local function baseOf(joint: Joint): CFrame
	local now = joint.inst.Transform
	if joint.wrote == nil or not now:FuzzyEq(joint.wrote, 1e-4) then
		joint.base = now
	end
	return joint.base or CFrame.identity
end

local function restore(joint: Joint)
	if joint.wrote then
		if joint.inst.Transform:FuzzyEq(joint.wrote, 1e-4) then
			joint.inst.Transform = joint.base or CFrame.identity
		end
		joint.wrote = nil
		joint.base = nil
	end
end

local function drop(body: Body)
	for _, joint in body.joints do
		pcall(restore, joint) -- a junta pode ter ido embora com o boneco
	end
	table.clear(body.layers)
	if bodies[body.character] == body then
		bodies[body.character] = nil
	end
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local wanted: { [string]: CFrame } = {}

local function poseCFrame(body: Body, layer: Layer, name: string, v: { number }): CFrame
	local isRoot = name == "Root" or name == "RootJoint"
	if not isRoot then
		return CFrame.Angles(v[1], v[2], v[3])
	end
	local s = body.scale
	local cf = CFrame.new(v[4] * s, v[5] * s, v[6] * s) * CFrame.Angles(v[1], v[2], v[3])
	local lean = if layer.opts.lean then layer.opts.lean() else 0
	if lean ~= 0 then
		-- tomba pela sola do pé, não pelo quadril: o skate fica no chão
		cf = CFrame.new(0, -2.2 * s, 0) * CFrame.Angles(0, 0, lean) * CFrame.new(0, 2.2 * s, 0) * cf
	end
	if body.r6 then
		cf = R6_PIVOT * cf * R6_PIVOT:Inverse()
	end
	return cf
end

-- a pose ao vivo de um clipe (BodyAnim.Live). false = não tem agora: vale o desenho
local function live(body: Body, layer: Layer, weight: number): boolean
	local give = BodyAnim.Live[layer.name]
	if not give or body.r6 then
		return false
	end
	local ok, turns, share, added = pcall(give, body.character)
	if not ok or not turns then
		return false
	end
	for name, cf in turns do
		local joint = body.joints[name]
		if joint and not body.reserved[name] then
			local w = weight * (if share and share[name] then share[name] else 1)
			wanted[name] = if w >= 1 then cf else (wanted[name] or baseOf(joint)):Lerp(cf, w)
		end
	end
	for name, cf in added or {} do
		local joint = body.joints[name]
		if joint and not body.reserved[name] then
			wanted[name] = (wanted[name] or baseOf(joint)) * (if weight >= 1 then cf else CFrame.identity:Lerp(cf, weight))
		end
	end
	return true
end

local function stepBody(body: Body, now: number, eye: Vector3?, far: number): boolean
	local character, humanoid = body.character, body.humanoid
	if not character:IsDescendantOf(game) or not body.root.Parent or (humanoid and humanoid.Health <= 0) then
		return false
	end
	local knocked = fallen(character)
	table.clear(wanted)
	local seen = eye == nil or (body.root.Position - eye).Magnitude <= far
	local still = lessMotion()
	for i = #body.layers, 1, -1 do
		local layer = body.layers[i]
		if not layer.stopAt then
			if knocked and not onKnock(layer.name, layer.clip) then
				layer.stopAt, layer.stopTime = now, KNOCK_FADE
			elseif layer.asked == "Dizzy" and not knocked and now - layer.start > 0.5 then
				layer.stopAt = now -- levantou antes do tempo
			end
		end
		local _, _, done = BodyClips.Cursor(layer.clip, layer.opts.at or now - layer.start, layer.opts.seconds, layer.opts.speed, layer.opts.looped)
		if done or (layer.stopAt and now - layer.stopAt >= layer.stopTime) then
			table.remove(body.layers, i)
		end
	end
	if seen then
		for _, layer in body.layers do
			local opts = layer.opts
			local t, weight = BodyClips.Cursor(layer.clip, opts.at or now - layer.start, opts.seconds, opts.speed, opts.looped)
			if still and layer.clip.Looped and not opts.walks then
				t = 0
			end
			if layer.stopAt then
				weight *= 1 - (now - layer.stopAt) / layer.stopTime
			end
			if live(body, layer, weight) then
				continue
			end
			local pose = BodyClips.Sample(layer.clip, t, layer.pose)
			if body.r6 then
				layer.pose6 = BodyClips.ToR6(pose, layer.pose6)
				pose = layer.pose6 :: any
			end
			local given = if opts.pose and not body.r6 then opts.pose(now) else nil
			local legs = if opts.legs then opts.legs() else 1
			for name, v in (given or pose) :: { [string]: any } do
				local joint = body.joints[name]
				if joint and not body.reserved[name] then
					local cf = if given then v else poseCFrame(body, layer, name, v)
					local rest = joint.rest
					if rest then -- o C0 do R6 é girado: o mesmo giro visto pelo lado dele
						cf = rest:Inverse() * cf * rest
					end
					local under = wanted[name] or baseOf(joint)
					local w = if LEGS[name] or (name == "RootJoint" and not body.r6) then weight * legs else weight
					wanted[name] = if w >= 1 then cf else under:Lerp(cf, w)
				end
			end
		end
	end
	for name, cf in body.driven or {} do
		local joint = body.joints[name]
		if joint then
			wanted[name] = if body.weight >= 1 then cf else (wanted[name] or baseOf(joint)):Lerp(cf, body.weight)
		end
	end
	local hip = body.joints.Root
	if body.shift and hip then
		wanted.Root = body.shift() * (wanted.Root or baseOf(hip))
	end
	for name, joint in body.joints do
		local cf = wanted[name]
		if cf then
			writeJoint(joint, cf)
		elseif joint.wrote and not body.reserved[name] then
			restore(joint)
		end
	end
	return #body.layers > 0 or next(body.reserved) ~= nil or body.driven ~= nil or body.shift ~= nil
end

-- ninguém mais mexe nele: sem animação do Roblox tocando, e com a junta como nós a deixamos
local function alone(body: Body): boolean
	local animator = if body.humanoid then body.humanoid:FindFirstChildOfClass("Animator") else body.character:FindFirstChildOfClass("AnimationController")
	if animator and (not animator:IsA("Animator") or #animator:GetPlayingAnimationTracks() > 0) then
		return false
	end
	for _, joint in body.joints do
		if joint.wrote then
			return joint.inst.Transform:FuzzyEq(joint.wrote, 1e-4)
		end
	end
	return false
end

-- de longe, um quadro sim, outro não (ou menos). Só em quem está sozinho com a gente: o Animator do Roblox reescreve as juntas a cada quadro, e um quadro sem nós
-- apareceria com a animação de baixo
local function rests(body: Body, now: number, eye: Vector3?, rows: { { number } }): boolean
	if not eye then
		return false
	end
	local away = (body.root.Position - eye).Magnitude
	for _, row in rows do
		if away >= row[1] then
			return now - body.drawn < row[2] and alone(body)
		end
	end
	return false
end

local function step()
	local now = os.clock()
	local camera = workspace.CurrentCamera
	local eye = camera and camera.CFrame.Position
	local low = localPlayer ~= nil and localPlayer:GetAttribute("LowGfx") == true
	local far = if low then Config.BodyAnim.FarLow else Config.BodyAnim.Far
	local rows = if low then Config.BodyAnim.RestLow else Config.BodyAnim.Rest
	for _, body in bodies do
		if rests(body, now, eye, rows) then
			continue
		end
		body.drawn = now
		local ok, alive = pcall(stepBody, body, now, eye, far)
		if not ok and not warned then
			warned = true
			warn("[BodyAnim]", alive)
		end
		if not ok or not alive then
			drop(body)
		end
	end
	if next(bodies) == nil and connection then
		connection:Disconnect()
		connection = nil
	end
end

BodyAnim.Step = step -- um quadro: quem chama é o PreSimulation (a conferência ao vivo, sem física, chama daqui)

local function bodyOf(character: Model): Body?
	local body = bodies[character]
	if body then
		return body
	end
	body = newBody(character)
	if body then
		bodies[character] = body
		if not connection then
			connection = RunService.PreSimulation:Connect(step)
		end
	end
	return body
end

---------------------------------------------------------------------
-- Tocar
---------------------------------------------------------------------

local function nothing() end

-- o ID do dono, pelo Animator. nil = não deu (sem Animator): toca o clipe por código
local function playId(character: Model, name: string, id: string, clip: any, opts: Options): (() -> ())?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		return nil
	end
	local animation = tracks[name]
	if not animation then
		animation = Instance.new("Animation")
		animation.Name = name
		animation.AnimationId = id
		tracks[name] = animation
	end
	local ok, track = pcall(animator.LoadAnimation, animator, animation)
	if not ok or not track then
		broken[name] = true
		warn("[BodyAnim] animação", name, "não carregou:", track)
		return nil
	end
	local loops = if opts.looped == nil then clip.Looped == true else opts.looped
	track.Looped = loops
	track.Priority = if clip.Priority >= 4 then Enum.AnimationPriority.Action3 elseif clip.Priority >= 3 then Enum.AnimationPriority.Action2 else Enum.AnimationPriority.Action
	track:Play(clip.In)
	local stopped = false
	local watch: RBXScriptConnection? = nil
	local function stop()
		if stopped then
			return
		end
		stopped = true
		if watch then
			watch:Disconnect()
		end
		track:Stop(clip.Out)
		track:Destroy()
	end
	if not onKnock(name, clip) then
		watch = character:GetAttributeChangedSignal("Knocked"):Connect(function()
			if fallen(character) then
				stop()
			end
		end)
	end
	task.spawn(function()
		-- o tamanho só é sabido depois de baixar; aí a velocidade acerta a duração pedida
		local limit = os.clock() + Config.BodyAnim.PreloadTime
		while track.Length == 0 and not stopped and os.clock() < limit do
			task.wait()
		end
		if stopped then
			return
		end
		if track.Length == 0 then
			broken[name] = true
			warn("[BodyAnim] o ID da animação", name, "não carregou: vale a feita por código. Confira se ela foi publicada no grupo dono do jogo")
			stop()
			return
		end
		if opts.at then
			track:AdjustSpeed(0)
			track.TimePosition = math.min(track.Length, if opts.seconds then opts.at * track.Length / opts.seconds else opts.at)
		elseif opts.seconds and opts.seconds > 0 then
			if not loops then
				track:AdjustSpeed(track.Length / opts.seconds)
			end
			task.delay(opts.seconds, stop)
		else
			track:AdjustSpeed(opts.speed or 1)
			if not loops then
				task.delay(track.Length / math.max(0.05, opts.speed or 1), stop)
			end
		end
	end)
	return stop
end

-- quando começou, em cada boneco, o último clipe que manda mais que o boneco parado (o ID do dono não passa pelas camadas daqui)
local touched: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any
local TOUCH = 0.8

function BodyAnim.Busy(character: Model): boolean
	if os.clock() - (touched[character] or -TOUCH) < TOUCH then
		return true
	end
	local body = bodies[character]
	if not body then
		return false
	elseif body.driven then
		return true
	end
	for _, layer in body.layers do
		if layer.clip.Priority >= 1 and not layer.stopAt then
			return true
		end
	end
	return false
end

function BodyAnim.Play(character: Model, asked: string, given: Options?): ((number?) -> ())?
	local name, opts = asked, given
	if BodyAnim.Swap and typeof(character) == "Instance" then
		local own, more = BodyAnim.Swap(character :: any, asked, given)
		if own then
			name, opts = own, more
		end
	end
	local clip = BodyClips.Get(name)
	if not clip or typeof(character) ~= "Instance" or not character:IsA("Model") or not character:IsDescendantOf(game) then
		return nil
	end
	if clip.Cook and clip.Make then
		return nil -- as contas dele ainda estão na fila (ClipCook): feitas todas de uma vez, aqui, elas engasgariam o jogo
	end
	if fallen(character) and not onKnock(name, clip) then
		return nil
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health <= 0 then
		return nil
	end
	if clip.Priority >= 1 then
		touched[character] = os.clock()
	end
	local options: Options = opts or {}
	local id = idOf(name, character)
	if id then
		local owner = Players:GetPlayerFromCharacter(character)
		if owner and owner ~= localPlayer then
			return nothing -- a tela do dono toca e o Roblox mostra aqui
		end
		local stop = playId(character, name, id, clip, options)
		if stop then
			return stop
		end
	end
	local body = bodyOf(character)
	if not body then
		return nil
	end
	local now = os.clock()
	for _, layer in body.layers do
		if layer.name == name and not layer.stopAt then
			layer.stopAt, layer.stopTime = now, math.max(0.05, clip.In) -- o mesmo clipe de novo: o de antes sai enquanto o novo entra
		end
	end
	serial += 1
	local layer: Layer = {
		name = name,
		asked = asked,
		clip = clip,
		start = now - (options.from or 0),
		opts = options,
		order = serial,
		stopAt = nil,
		stopTime = math.max(0.05, clip.Out),
		pose = {},
		pose6 = nil,
	}
	table.insert(body.layers, layer)
	table.sort(body.layers, function(a: Layer, b: Layer): boolean
		if a.clip.Priority ~= b.clip.Priority then
			return a.clip.Priority < b.clip.Priority
		end
		return a.order < b.order
	end)
	return function(time: number?)
		if not layer.stopAt then
			layer.stopAt, layer.stopTime = os.clock(), time or layer.stopTime
		end
	end
end

-- outro módulo escreve nestas juntas (nomes do R15; as do R6 vão junto) até chamar a função devolvida
function BodyAnim.Reserve(character: Model, joints: { string }): () -> ()
	local body = bodyOf(character)
	if not body then
		return nothing
	end
	local names: { string } = {}
	for _, name in joints do
		table.insert(names, name)
		local old = BodyClips.R6(name)
		if old and old ~= name then
			table.insert(names, old)
		end
	end
	for _, name in names do
		body.reserved[name] = (body.reserved[name] or 0) + 1
		local joint = body.joints[name]
		if joint then
			joint.wrote = nil -- daqui para a frente quem escreve é o outro
			joint.base = nil
		end
	end
	local released = false
	return function()
		if released then
			return
		end
		released = true
		for _, name in names do
			local n = (body.reserved[name] or 1) - 1
			body.reserved[name] = if n > 0 then n else nil
		end
	end
end

-- a cena do roubo: escreve já neste quadro, venha ela antes ou depois do nosso passo
function BodyAnim.Pose(character: Model, joints: { [string]: CFrame }?, weight: number?)
	local body = if joints then bodyOf(character) else bodies[character]
	if not body then
		return
	end
	body.driven, body.weight = joints, weight or 1
	if joints then
		stepBody(body, os.clock(), nil, 0)
	end
end

function BodyAnim.Again(character: Model)
	local body = bodies[character]
	if body then
		stepBody(body, os.clock(), nil, 0)
	end
end

function BodyAnim.Shift(character: Model, shift: (() -> CFrame)?)
	local body = if shift then bodyOf(character) else bodies[character]
	if body then
		body.shift = shift
		stepBody(body, os.clock(), nil, 0) -- já neste quadro
	end
end

function BodyAnim.Whole(model: Instance): boolean
	return #model:GetDescendants() >= (tonumber(model:GetAttribute("Whole")) or 0)
end

function BodyAnim.Arrived(model: Instance, limit: number?): boolean
	local deadline = os.clock() + (limit or Config.BodyAnim.Arrive)
	while not BodyAnim.Whole(model) do
		if os.clock() >= deadline or model.Parent == nil then
			return false
		end
		task.wait()
	end
	return true
end

-- outro módulo é dono deste corpo agora (a cena do roubo, os braços de quem segura E): o WeaponFX tira a arma da mão
function BodyAnim.Taken(character: Model): boolean
	local body = bodies[character]
	if not body then
		return false
	elseif body.driven ~= nil or next(body.reserved) ~= nil then
		return true
	end
	for _, layer in body.layers do
		if layer.opts.hands and not layer.stopAt then
			return true
		end
	end
	return false
end

function BodyAnim.Links(character: Model, names: { string }): { [string]: { C0: CFrame, C1: CFrame } }?
	local out = {}
	for _, d in character:GetDescendants() do
		if table.find(names, d.Name) and not out[d.Name] then
			if d:IsA("Motor6D") then
				out[d.Name] = { C0 = d.C0, C1 = d.C1 }
			elseif d:IsA("AnimationConstraint") then -- os bonecos novos: o encaixe são os dois Attachment
				local a, b = (d :: any).Attachment0, (d :: any).Attachment1
				if a and b then
					out[d.Name] = { C0 = a.CFrame, C1 = b.CFrame }
				end
			end
		end
	end
	for _, name in names do
		if not out[name] then
			return nil
		end
	end
	return out
end

---------------------------------------------------------------------
-- As poses que seguem atributo (valem também para quem entrou no meio)
---------------------------------------------------------------------

local function watchCharacter(character: Model): () -> ()
	local connections: { RBXScriptConnection } = {}
	local stops: { [string]: () -> () } = {}
	local function set(name: string, on: boolean)
		local stop = stops[name]
		if on and not stop then
			stops[name] = BodyAnim.Play(character, name) :: any
		elseif not on and stop then
			stops[name] = nil
			stop()
		end
	end
	local function refresh()
		local knocked = character:GetAttribute("Knocked") == true
		set("Dizzy", knocked)
		set("Carry", not knocked and (tonumber(character:GetAttribute("Carrying")) or 0) > 0)
	end
	table.insert(connections, character:GetAttributeChangedSignal("Knocked"):Connect(refresh))
	table.insert(connections, character:GetAttributeChangedSignal("Carrying"):Connect(refresh))
	task.spawn(function()
		character:WaitForChild("Humanoid", 10)
		task.wait() -- as juntas chegam com o boneco
		if #connections > 0 then
			refresh()
		end
	end)
	return function()
		for _, c in connections do
			c:Disconnect()
		end
		table.clear(connections)
		for name in stops do
			set(name, false)
		end
	end
end

local started = false

function BodyAnim.Start()
	if started then
		return
	end
	started = true
	-- baixa os IDs do dono já na entrada: o primeiro soco não pode esperar
	task.spawn(function()
		for name in BodyClips.Clips do
			local id = idOf(name)
			if id then
				local animation = Instance.new("Animation")
				animation.Name = name
				animation.AnimationId = id
				tracks[name] = animation
				local ok, err = pcall(ContentProvider.PreloadAsync, ContentProvider, { animation }, function(_, status: Enum.AssetFetchStatus)
					if status == Enum.AssetFetchStatus.Failure then
						broken[name] = true
						warn("[BodyAnim] o ID da animação", name, "não carregou: vale a feita por código. Confira se ela foi publicada no grupo dono do jogo")
					end
				end)
				if not ok then
					warn("[BodyAnim]", name, err)
				end
			end
		end
	end)
	local unwatch: { [Player]: () -> () } = {}
	local function clear(player: Player)
		local stop = unwatch[player]
		if stop then
			unwatch[player] = nil
			stop()
		end
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			clear(player)
			unwatch[player] = watchCharacter(character)
		end)
		player.CharacterRemoving:Connect(function()
			clear(player)
		end)
		if player.Character then
			clear(player)
			unwatch[player] = watchCharacter(player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	Players.PlayerRemoving:Connect(clear)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
end

return BodyAnim
