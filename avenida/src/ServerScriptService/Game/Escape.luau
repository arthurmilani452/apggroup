--[[
	Escape (servidor): a fuga (plano 2026-12-22-avenida-fuga; decisões F-1 a F-7). O servidor decide tudo: quem tem o item, quem
	some, quem escorrega, quem está escondido. As contas são do Shared/EscapeRules; todo número vem do Config.Escape.
	- Estado por jogador (tabela `states`): VanishUntil / ColdUntil (a polícia não escolhe / só de perto), o esconderijo, o skate.
	  A Police põe o StateOf na Person e o Guards pergunta antes de escolher alguém. Só policiais e seguranças ligam para isto:
	  outros jogadores veem a fumaça e as cascas, mas nada muda para eles.
	- Fumaça: gasta 1, solta o caixa ou a vitrine que ele segurava (F-4: nada de roubar sem risco), quem o perseguia larga.
	  Atacar policial ou segurança, ou começar outro roubo, acaba com o sumiço (Reveal).
	- Casca: um modelo no chão atrás dele; o policial ou segurança que passar por ela cai por Banana.Slip s (Police.Slip,
	  Guards.Slip). O laço olha o caminho do policial entre dois passos, senão quem corre pularia por cima dela.
	- Skate: liga e desliga; soma Skate.Bonus na velocidade base (Economy.RefreshSpeed é quem escreve), com o skate soldado
	  embaixo dos pés. Golpe derruba por FallTime s e depois ele volta; nocaute, base, esconderijo e bueiro desligam.
	- Esconderijos (Workspace.Map.Hideouts) e bueiros (Workspace.Map.Sewers): peças fantasmas do gerador, cada uma com o prompt.
	  Escondido: ancorado no meio da peça, invisível para todos, ninguém bate nele; o tempo do malote continua correndo.
	- Aviso para a tela: Remotes.Event "EscapeAnim" { Kind, UserId, Model, At, To?, Seconds?, Place? } (StarterPlayerScripts/EscapeFX).
	O "jogador" pode ser uma tabela com Character, UserId, GetAttribute e SetAttribute (o escape_check): só um Player de verdade
	recebe aviso.
	  Escape.Request(player, action)      o remoto Escape ("Smoke" | "Banana" | "Skate" | "Leave"), com o limite de pedidos
	  Escape.Use(player, action)          (ok, chave do motivo)
	  Escape.Enter(player, place)         entra no esconderijo ou bueiro `place` (a peça), ou sai, se já está nele
	  Escape.Leave(player, reason?)       sai do esconderijo agora
	  Escape.AddPair(a, b, opts)          dois bueiros que dão um no outro, fora da lista da zona (o Banco Cofrão: a praça e a salinha)
	  Escape.StateOf(player)              (sumido, raio de escolha ou nil)
	  Escape.IsHidden(player), Escape.OnSkate(player), Escape.SpeedBonus(player)
	  Escape.Reveal(player)               acaba com o sumiço e o rastro frio
	  Escape.Ride(player, part, ride)     o túnel da casa (Game/Tunnel): some por uns segundos e aparece em cima da tampa `part`, só de ida
	  Escape.Settle(player)               a corrida vai levar a pessoa: sai do esconderijo e do skate, larga o que segurava, ninguém mais a procura
	  Escape.OnHit(player)                o Combat avisa: tomou um golpe
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local EscapeRules = require(ReplicatedStorage.Shared.EscapeRules)
local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local PoliceRules = require(ReplicatedStorage.Shared.PoliceRules)
local Registry = require(script.Parent.Registry)

local Escape = {}

local E = Config.Escape
local TICK = 0.1
local RING = 3.8 -- a que distância do meio do esconderijo o jogador pode sair (studs): a lixeira tem 1,45 de raio
local COP_NEAR = 40 -- só foge do lado de um policial a até isto (studs)
local CHASE_GRACE = 1 -- (s) o Chased leva um passo da IA para apagar: até lá não conta como "voltou a perseguir"

type Place = {
	part: BasePart, kind: string, zone: number, prompt: ProximityPrompt?, occupant: any?,
	pair: Place?, wait: number?, check: ((any, BasePart) -> (boolean, string?))?, -- só nos bueiros de dois em dois (AddPair)
}

-- a viagem de um lado só: Seconds = quanto dura; At = a hora em que o corpo muda de lugar (Moved avisa); May = ainda pode? (perguntado nessa hora);
-- Look = para onde ele olha na chegada; Safe = por quanto tempo ninguém bate nele depois; Out(chegou) = o fim
export type Ride = { Seconds: number, At: number, Safe: number, Look: CFrame, May: () -> boolean, Moved: (() -> ())?, Out: ((arrived: boolean) -> ())? }

type Hidden = {
	place: Place,
	character: Model,
	root: BasePart,
	humanoid: Humanoid?,
	entry: CFrame, -- onde ele estava ao entrar
	untilAt: number,
	exit: Place?, -- bueiro: por onde sai
	moveAt: number?, -- bueiro: a hora em que passa para a saída
	ride: Ride?, -- a viagem do túnel da casa (Escape.Ride)
	restore: { () -> () }, -- devolve a aparência
	conns: { RBXScriptConnection },
}

type State = {
	VanishUntil: number?,
	ColdUntil: number?,
	hidden: Hidden?,
	waits: { [BasePart]: number }, -- esconderijo -> quando pode de novo
	sewerWait: number?,
	pairWait: number?, -- o mesmo, dos bueiros de dois em dois
	skateOn: boolean,
	skateFallen: number?,
	skateModel: Instance?,
	skateBody: Model?, -- o personagem em que o skate foi ligado
	skateLift: number,
	usedAt: number?, -- fuga em andamento (para contar o "escapou")
	chasedAt: number?,
}

type Peel = { model: Instance, owner: any, pos: Vector3, bornAt: number }

local states: { [any]: State } = {}
local places: { [BasePart]: Place } = {}
local peels: { Peel } = {}
local lastSeen: { [Model]: Vector3 } = {} -- onde cada policial ou segurança estava no passo de antes (só com casca no chão)
local peelFolder: Instance

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function stateOf(player: any): State
	local s = states[player]
	if not s then
		s = { waits = {}, skateOn = false, skateLift = 0 } :: State
		states[player] = s
	end
	return s :: State
end

local function isPlayer(player: any): boolean
	return typeof(player) == "Instance" and player:IsA("Player")
end

local function notify(player: any, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function rootOf(player: any): (BasePart?, Model?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and character.Parent then
		return root, character
	end
	return nil, nil
end

local function knocked(character: Model): boolean
	return character:GetAttribute("Knocked") == true
end

local function saved(player: any): any?
	local profile = Registry.Data and Registry.Data.Get(player)
	local data = profile and profile.Data
	if not data then
		return nil
	end
	if type(data.Escape) ~= "table" then
		data.Escape = { Smoke = 0, Banana = 0, Skate = false }
	end
	return data.Escape
end

-- o skate do jogo: comprado com dinheiro ou, enquanto valer, o do passe Skate (que não vai para o save)
local function hasSkate(player: any, own: any): boolean
	return own.Skate == true or (Registry.Store ~= nil and Registry.Store.Has(player, "Skate"))
end

-- o que ele tem, para a tela
function Escape.Owned(player: any): any
	local own = saved(player)
	if not own then
		return {}
	end
	local out = table.clone(own)
	out.Skate = hasSkate(player, own)
	return out
end

local function anim(player: any, kind: string, at: Vector3, extra: { [string]: any }?)
	if not Registry.Remotes then
		return
	end
	local data: { [string]: any } = if extra then table.clone(extra) else {}
	data.Kind = kind
	data.At = at
	if player then
		data.UserId = player.UserId
		data.Model = player.Character
	end
	Registry.Remotes.Event:FireAllClients("EscapeAnim", data)
end

local function log(player: any, event: string, item: string)
	if Registry.Analytics and Registry.Analytics.Log then
		Registry.Analytics.Log(player, event, 1, { item = item })
	end
end

-- os policiais, os seguranças, os cachorros das casas e os ladrões rivais de agora: { Model, Root, Down, Harmless }
local function cops(): { any }
	local list = {}
	for _, name in { "Police", "Guards", "HomeGuards", "Rivals" } do
		local system = Registry[name]
		if system and system.Bodies then
			for _, body in system.Bodies() do
				table.insert(list, body)
			end
		end
	end
	return list
end

-- o policial ou segurança (que bate e está de pé) mais perto de `at`
local function nearestCop(at: Vector3): (number?, Vector3?)
	local best: number?, where: Vector3? = nil, nil
	for _, body in cops() do
		if not body.Down and not body.Harmless then
			local d = (body.Root.Position - at).Magnitude
			if best == nil or d < best then
				best, where = d, body.Root.Position
			end
		end
	end
	return best, where
end

local function inBase(player: any): boolean
	local plots = Registry.Plots
	local folder = Workspace:FindFirstChild("Plots")
	if not plots or not folder then
		return false
	end
	for _, plot in folder:GetChildren() do
		if plot:IsA("Model") and plots.IsInside(player, plot) then
			return true
		end
	end
	return false
end

---------------------------------------------------------------------
-- Sumido e rastro frio
---------------------------------------------------------------------

-- correndo com a capivara (Game/Race), na roda-gigante (Game/Wheel) ou na cadeia (Game/Jail): ninguém o procura, e ele não usa nada da fuga
local function racing(player: any): boolean
	return (Registry.Race ~= nil and Registry.Race.IsRacing(player)) or (Registry.Wheel ~= nil and Registry.Wheel.IsRiding(player))
		or (Registry.Jail ~= nil and Registry.Jail.IsJailed(player))
end

function Escape.IsHidden(player: any): boolean
	local s = states[player]
	return s ~= nil and s.hidden ~= nil
end

function Escape.StateOf(player: any): (boolean, number?)
	if racing(player) then
		return true, nil
	end
	local s = states[player]
	if not s then
		return false, nil
	elseif s.hidden then
		return true, 0
	end
	local state = EscapeRules.State(s, os.clock())
	if state == nil then
		return false, nil
	end
	return state == "vanished", EscapeRules.PickRadius(state)
end

function Escape.Reveal(player: any)
	local s = states[player]
	if s and not s.hidden then
		s.VanishUntil, s.ColdUntil, s.usedAt = nil, nil, nil
	end
end

local function extend(s: State, vanish: number, cold: number)
	local new = EscapeRules.Extend(s, vanish, cold)
	s.VanishUntil, s.ColdUntil = new.VanishUntil, new.ColdUntil
end

-- some da polícia e dos seguranças por tantos segundos (quem acabou de fugir da cadeia)
function Escape.Vanish(player: any, seconds: number)
	extend(stateOf(player), os.clock() + seconds, os.clock() + seconds)
end

-- larga o roubo que estava segurando e faz a polícia e os seguranças esquecerem dele
local function slipAway(player: any)
	local dropped = false
	for _, name in { "Shops", "Loot", "Hacker" } do
		local system = Registry[name]
		if system and system.Release then
			dropped = system.Release(player) == true or dropped
		end
	end
	if dropped then
		notify(player, "ESCAPE_ROB_CANCEL", nil, "bad")
	end
	for _, name in { "Police", "Guards", "HomeGuards" } do
		local system = Registry[name]
		if system and system.Forget then
			system.Forget(player)
		end
	end
end

-- a fuga começou agora: se alguém o perseguia, o laço conta o "escapou" (EscapedAfter s sem ninguém atrás)
local function track(player: any, s: State, now: number)
	if player:GetAttribute("Chased") == true then
		s.usedAt = now
		s.chasedAt = nil
	end
end

---------------------------------------------------------------------
-- Fumaça
---------------------------------------------------------------------

local function useSmoke(player: any, s: State, own: any, root: BasePart): (boolean, string?)
	local now = os.clock()
	own.Smoke -= 1
	track(player, s, now)
	slipAway(player)
	extend(s, EscapeRules.AfterSmoke(now))
	anim(player, "Smoke", root.Position, { Seconds = E.Smoke.Cloud })
	notify(player, "SMOKE_USED", nil, "good")
	return true, nil
end

---------------------------------------------------------------------
-- Casca de banana
---------------------------------------------------------------------

local function template(name: string): Model?
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local model = folder and folder:FindFirstChild(name)
	return if model and model:IsA("Model") then model else nil
end

-- as peças de `inst` só de enfeite: nada colide, nada atrapalha raio nem toque
local function ghostly(inst: Instance, anchored: boolean)
	for _, d in inst:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = anchored
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Massless = true
		end
	end
end

local function block(parent: Instance, size: Vector3, color: Color3, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Size = size
	p.Color = color
	p.Material = Enum.Material.SmoothPlastic
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	if shape then
		p.Shape = shape
	end
	p.Parent = parent
	return p
end

-- a peça de baixo do modelo encosta no chão em `ground`
local function rest(model: Model, ground: Vector3, yaw: number)
	model:PivotTo(CFrame.new(ground) * CFrame.Angles(0, yaw, 0))
	local box, size = model:GetBoundingBox()
	model:PivotTo(model:GetPivot() + Vector3.new(0, ground.Y - (box.Position.Y - size.Y / 2), 0))
end

local function makePeel(): Model
	local from = template("CascaBanana")
	if from then
		return from:Clone()
	end
	local model = Instance.new("Model") -- sem o modelo do Blender: três gomos redondos
	for k = 0, 2 do
		local p = block(model, Vector3.new(0.9, 0.28, 0.4), Color3.fromRGB(255, 214, 40), Enum.PartType.Ball)
		p.CFrame = CFrame.Angles(0, k * math.pi * 2 / 3, 0) * CFrame.new(0.4, 0, 0)
	end
	return model
end

-- o chão embaixo de `at` (sem personagens, malotes nem cascas)
local function groundAt(at: Vector3, up: number, down: number): Vector3?
	local ignore: { Instance } = {}
	for _, name in { "Escape", "Drops", "Police", "Guards", "Rivals" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(ignore, folder)
		end
	end
	for player in states do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(at + Vector3.new(0, up, 0), Vector3.new(0, -(up + down), 0), params)
	return if hit then hit.Position else nil
end

local function useBanana(player: any, own: any, root: BasePart): (boolean, string?)
	local look = root.CFrame.LookVector
	local flat = Vector3.new(look.X, 0, look.Z)
	local back = root.Position - (if flat.Magnitude > 0.01 then flat.Unit else Vector3.zAxis) * 2
	local mine = 0
	for _, peel in peels do
		if peel.owner == player then
			mine += 1
		end
	end
	local ok, reason = EscapeRules.CanBanana(mine, PoliceRules.Safe(back.X, back.Z))
	if not ok then
		return false, reason
	end
	local ground = groundAt(back, 1, 12) or (root.Position - Vector3.new(0, 3, 0))
	own.Banana -= 1
	local model = makePeel()
	model.Name = "CascaBanana"
	ghostly(model, true)
	rest(model, ground, (os.clock() * 7) % (math.pi * 2))
	model.Parent = peelFolder
	table.insert(peels, { model = model, owner = player, pos = ground, bornAt = os.clock() })
	anim(player, "Banana", ground)
	notify(player, "BANANA_DROPPED", nil, "good")
	return true, nil
end

-- a distância no chão de `p` ao trecho a-b
local function segmentDist(p: Vector3, a: Vector3, b: Vector3): number
	local dx, dz = b.X - a.X, b.Z - a.Z
	local len = dx * dx + dz * dz
	local t = if len > 1e-6 then math.clamp(((p.X - a.X) * dx + (p.Z - a.Z) * dz) / len, 0, 1) else 0
	local x, z = a.X + dx * t - p.X, a.Z + dz * t - p.Z
	return math.sqrt(x * x + z * z)
end

local function dropPeel(index: number)
	local peel = table.remove(peels, index)
	if peel then
		peel.model:Destroy()
	end
end

local function stepPeels(now: number)
	if #peels == 0 then
		if next(lastSeen) ~= nil then
			table.clear(lastSeen)
		end
		return
	end
	local bodies = cops()
	for i = #peels, 1, -1 do
		local peel = peels[i]
		if now - peel.bornAt >= E.Banana.Life then
			dropPeel(i)
			continue
		end
		for _, body in bodies do
			local at = body.Root.Position
			local from = lastSeen[body.Model] or at
			if (at - from).Magnitude > 20 then
				from = at -- voltou ao posto (teleporte): não passou por cima
			end
			if not body.Down and math.abs(at.Y - peel.pos.Y) < 6 and segmentDist(peel.pos, from, at) <= E.Banana.Trigger then
				if body.System.Slip(body.Model, E.Banana.Slip) then
					anim(nil, "Slip", peel.pos, { Model = body.Model, Seconds = E.Banana.Slip })
					dropPeel(i)
					break
				end
			end
		end
	end
	for _, body in bodies do
		lastSeen[body.Model] = body.Root.Position
	end
end

---------------------------------------------------------------------
-- Skate
---------------------------------------------------------------------

local function refreshSpeed(player: any)
	if Registry.Economy and Registry.Economy.RefreshSpeed then
		Registry.Economy.RefreshSpeed(player)
	end
end

-- >>> VEÍCULOS DA CORRIDA (Game/Rides): a tecla do skate, a velocidade e o golpe também valem para o veículo em que ele estiver
local function riding(player: any): string?
	return if Registry.Rides then Registry.Rides.On(player) else nil
end

local function rideOff(player: any)
	if riding(player) then
		Registry.Rides.Off(player, true)
	end
end

Escape.InBase = inBase
-- <<< VEÍCULOS DA CORRIDA

function Escape.OnSkate(player: any): boolean
	local s = states[player]
	return s ~= nil and s.skateOn or riding(player) ~= nil
end

function Escape.SpeedBonus(player: any): number
	local s = states[player]
	if riding(player) then
		return Registry.Rides.Bonus(player)
	elseif not s or not s.skateOn then
		return 0
	end
	return EscapeRules.SkateBonus(true, s.skateFallen, false, os.clock()) -- a base já desligou o skate (o laço)
end

-- tira o skate dos pés (e a altura que ele deu)
local function unmount(s: State)
	if s.skateModel then
		s.skateModel:Destroy()
		s.skateModel = nil
	end
	local body = s.skateBody
	local humanoid = body and body:FindFirstChildOfClass("Humanoid")
	if humanoid and s.skateLift ~= 0 then
		humanoid.HipHeight -= s.skateLift
	end
	s.skateLift = 0
	if body and body.Parent then
		body:SetAttribute("Skate", nil)
	end
	s.skateBody = nil
end

-- as cores do estilo (a loja de Robux) nas peças do modelo; o Classico fica com as dele
local function paintSkate(model: Instance, style: string)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local label, own = string.match(d.Name, "^(.-)_(%x%x%x%x%x%x)")
			if label and own then
				d.Color = Color3.fromHex(StoreRules.SkateColor(Config.Store, style, label) or own)
			end
		end
	end
end

local function styleOf(player: any): string
	return if Registry.Store then Registry.Store.StyleOf(player) else Config.Store.Skates.Order[1]
end

local function makeSkate(): Model
	local from = template("Skate")
	if from then
		return from:Clone()
	end
	local model = Instance.new("Model") -- sem o modelo do Blender: a prancha e as rodas, com os nomes que o paintSkate lê
	block(model, Vector3.new(1.3, 0.2, 3.4), Color3.fromRGB(255, 106, 90)).Name = "Prancha_FF6A5A"
	for _, x in { -0.45, 0.45 } do
		for _, z in { -1.1, 1.1 } do
			local wheel = block(model, Vector3.new(0.4, 0.4, 0.4), Color3.fromRGB(250, 250, 250), Enum.PartType.Ball)
			wheel.Name = "Roda_FAFAFA"
			wheel.CFrame = CFrame.new(x, -0.25, z)
		end
	end
	return model
end

-- o skate debaixo dos pés, soldado na raiz: o boneco sobe a altura da prancha
local function mount(player: any, s: State, character: Model, root: BasePart, humanoid: Humanoid)
	local model = makeSkate()
	model.Name = "Skate"
	local style = styleOf(player)
	paintSkate(model, style)
	local body = model:FindFirstChildWhichIsA("BasePart", true)
	if not body then
		model:Destroy()
		return
	end
	local _, size = model:GetBoundingBox()
	local lift = math.clamp(size.Y, 0.2, 1)
	local feet = humanoid.HipHeight + root.Size.Y / 2
	ghostly(model, false)
	local look = root.CFrame.LookVector
	-- já na altura em que os pés vão ficar (o HipHeight sobe `lift` agora): o skate continua no chão
	rest(model, root.Position - Vector3.new(0, feet + lift, 0), math.atan2(-look.X, -look.Z))
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local weld = Instance.new("Weld")
			weld.Part0 = root
			weld.Part1 = d
			weld.C0 = root.CFrame:ToObjectSpace(d.CFrame)
			weld.Parent = d
		end
	end
	humanoid.HipHeight += lift
	model.Parent = character
	character:SetAttribute("SkateStyle", style) -- antes do Skate: o rastro (EscapeFX) já nasce no estilo certo
	character:SetAttribute("Skate", true)
	s.skateModel, s.skateBody, s.skateLift = model, character, lift
end

local function skateOff(player: any, s: State, quiet: boolean?)
	rideOff(player) -- quem manda descer do skate (o bueiro, o túnel, a corrida, a cadeia) manda descer de qualquer um
	if not s.skateOn then
		return
	end
	s.skateOn = false
	s.skateFallen = nil
	unmount(s)
	refreshSpeed(player)
	local root = rootOf(player)
	if root then
		anim(player, "SkateOff", root.Position)
	end
	if not quiet then
		notify(player, "SKATE_OFF")
	end
end

local function toggleSkate(player: any, s: State, own: any, root: BasePart, character: Model): (boolean, string?)
	if s.skateOn then
		skateOff(player, s)
		return true, nil
	end
	if not hasSkate(player, own) then
		return false, "SKATE_NONE"
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return false, nil
	end
	if inBase(player) then
		return false, "SKATE_NOT_HERE"
	end
	humanoid:UnequipTools()
	s.skateOn = true
	s.skateFallen = nil
	mount(player, s, character, root, humanoid)
	refreshSpeed(player)
	anim(player, "SkateOn", root.Position)
	notify(player, "SKATE_ON", nil, "good")
	return true, nil
end

-- o Rides avisa: vai subir num veículo
function Escape.SkateOff(player: any)
	local s = states[player]
	if s and s.skateOn then
		skateOff(player, s, true)
	end
end

-- a loja avisa: escolheu outro estilo (ou o passe acabou de valer). O skate que está nos pés muda na hora
function Escape.Restyle(player: any, style: string)
	local s = states[player]
	if s and s.skateModel and s.skateBody then
		paintSkate(s.skateModel, style)
		s.skateBody:SetAttribute("SkateStyle", style)
	end
end

-- o Combat avisa: tomou um golpe. O nocaute tira do skate; um golpe só derruba por FallTime s
function Escape.OnHit(player: any)
	if riding(player) then
		Registry.Rides.Hit(player)
		return
	end
	local s = states[player]
	local root, character = rootOf(player)
	if not s or not s.skateOn or not root or not character then
		return
	end
	if knocked(character) then
		skateOff(player, s, true)
		return
	end
	if s.skateFallen then
		return
	end
	s.skateFallen = os.clock() + E.Skate.FallTime
	unmount(s)
	refreshSpeed(player)
	anim(player, "SkateFall", root.Position, { Seconds = E.Skate.FallTime })
	notify(player, "SKATE_FELL", nil, "bad")
end

local function stepSkate(player: any, s: State, now: number)
	if not s.skateOn then
		return
	end
	local root, character = rootOf(player)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not root or not character or not humanoid or (s.skateBody and s.skateBody ~= character) then
		s.skateOn, s.skateFallen = false, nil -- nasceu de novo: o corpo novo já vem com a velocidade certa
		unmount(s)
	elseif knocked(character) or inBase(player) then
		skateOff(player, s)
	elseif s.skateFallen and now >= s.skateFallen then
		s.skateFallen = nil
		mount(player, s, character, root, humanoid)
		refreshSpeed(player)
	end
end

---------------------------------------------------------------------
-- Esconderijos e bueiros
---------------------------------------------------------------------

-- some com tudo o que o personagem mostra, e guarda como devolver
local function hideLook(h: Hidden)
	local function hide(d: Instance)
		if d:IsA("BasePart") then
			local alpha, solid = d.Transparency, d.CanCollide
			d.Transparency = 1
			d.CanCollide = false
			table.insert(h.restore, function()
				d.Transparency = alpha
				d.CanCollide = solid
			end)
		elseif d:IsA("Decal") then
			local alpha = d.Transparency
			d.Transparency = 1
			table.insert(h.restore, function()
				d.Transparency = alpha
			end)
		elseif d:IsA("BillboardGui") or d:IsA("Light") or d:IsA("ParticleEmitter") or d:IsA("Trail") then
			local on = d.Enabled
			d.Enabled = false
			table.insert(h.restore, function()
				d.Enabled = on
			end)
		end
	end
	for _, d in h.character:GetDescendants() do
		hide(d)
	end
	table.insert(h.conns, h.character.DescendantAdded:Connect(hide))
	local humanoid = h.humanoid
	if humanoid then
		local display = humanoid.DisplayDistanceType
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		table.insert(h.restore, function()
			humanoid.DisplayDistanceType = display
		end)
	end
end

-- leva o personagem inteiro para a raiz ficar em `cf`, e conta ao Carry (o antitrapaça do malote não pode achar que foi teleporte)
local function carryTo(player: any, h: Hidden, cf: CFrame)
	local from = h.root.Position
	h.character:PivotTo(cf * h.root.CFrame:ToObjectSpace(h.character:GetPivot()))
	h.root.AssemblyLinearVelocity = Vector3.zero
	if Registry.Carry and Registry.Carry.Shift then
		Registry.Carry.Shift(player, h.root.Position - from)
	end
end

-- a altura da raiz acima do chão
local function standing(h: Hidden): number
	return (if h.humanoid then h.humanoid.HipHeight else 2) + h.root.Size.Y / 2
end

-- cabe alguém em pé com a raiz em `at`?
local function fits(h: Hidden, at: Vector3): boolean
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { h.character }
	params.RespectCanCollide = true
	return #Workspace:GetPartBoundsInBox(CFrame.new(at + Vector3.new(0, 0.4, 0)), Vector3.new(2, 3.6, 2), params) == 0
end

-- por onde sair do esconderijo: por onde entrou ou, com um policial por perto, o lado livre mais longe dele
local function exitSpot(h: Hidden): CFrame
	local center = h.place.part.Position
	local near, cop = nearestCop(center)
	if not near or not cop or near > COP_NEAR then
		return h.entry
	end
	local best, bestD = h.entry, (h.entry.Position - cop).Magnitude
	for k = 0, 7 do
		local a = k * math.pi / 4
		local at = Vector3.new(center.X + math.cos(a) * RING, h.entry.Position.Y, center.Z + math.sin(a) * RING)
		local ground = groundAt(at, 1, 6)
		if ground and math.abs(ground.Y + standing(h) - at.Y) < 1.5 then
			local spot = Vector3.new(at.X, ground.Y + standing(h) + 0.05, at.Z)
			local d = (spot - cop).Magnitude
			if d > bestD + 0.5 and fits(h, spot) then
				best, bestD = CFrame.new(spot) * h.entry.Rotation, d
			end
		end
	end
	return best
end

function Escape.Leave(player: any, reason: string?)
	local s = states[player]
	local h = s and s.hidden
	if not s or not h then
		return
	end
	s.hidden = nil
	if h.place.occupant == player then
		h.place.occupant = nil
	end
	for _, c in h.conns do
		c:Disconnect()
	end
	for _, restore in h.restore do
		pcall(restore) -- a peça pode ter sumido (o malote que caiu)
	end
	local now = os.clock()
	extend(s, EscapeRules.AfterHide(now))
	if s.usedAt then
		s.usedAt = now -- os segundos sem ninguém atrás contam da saída
	end
	local ride = h.ride
	if ride then
		if h.moveAt then
			h.exit = nil -- a viagem acabou antes de o corpo mudar de lugar: fica onde estava
		end
		extend(s, now + ride.Safe, now + ride.Safe + E.Cold.Time)
	elseif h.place.pair then
		s.pairWait = now + (h.place.wait or 0)
	elseif h.place.kind == "sewer" then
		s.sewerWait = now + E.Sewer.Cooldown
	else
		s.waits[h.place.part] = now + E.Hide.Cooldown
	end
	player:SetAttribute("HidePlace", nil)
	if not h.character.Parent or not h.root.Parent then
		return
	end
	h.character:SetAttribute("Hidden", nil)
	if reason ~= "gone" then
		local ok, cf = pcall(function()
			if h.exit then
				local part = h.exit.part
				return CFrame.new(part.Position.X, part.Position.Y + standing(h) + 0.1, part.Position.Z) * (if ride then ride.Look else h.entry.Rotation)
			end
			return if ride then h.entry else exitSpot(h)
		end)
		carryTo(player, h, if ok then cf else h.entry)
	end
	if not knocked(h.character) then
		h.root.Anchored = false -- o nocaute é dono da âncora dele
	end
	if ride then
		h.character:SetAttribute("ProtectedUntil", Workspace:GetServerTimeNow() + ride.Safe)
	end
	if h.exit or not ride then
		anim(player, if h.exit then "SewerOut" else "HideOut", h.root.Position, { Place = (h.exit or h.place).part })
	end
	if ride then
		if ride.Out then
			ride.Out(h.exit ~= nil)
		end
	elseif not h.exit then
		notify(player, "HIDE_OUT")
	end
end

function Escape.Settle(player: any)
	rideOff(player)
	local s = states[player]
	if s then
		Escape.Leave(player)
		skateOff(player, s, true)
	end
	slipAway(player)
end

function Escape.Enter(player: any, part: BasePart): (boolean, string?)
	local place = places[part]
	local root, character = rootOf(player)
	if not place or not root or not character or racing(player) then
		return false, nil
	end
	local s = stateOf(player)
	if s.hidden and s.hidden.place == place and not s.hidden.exit then
		Escape.Leave(player)
		return true, nil
	end
	-- o prompt pode ser disparado de longe por um cliente modificado; ancorado, é a tirolesa ou outra cena
	local reach = (if place.prompt then place.prompt.MaxActivationDistance else 8) + Config.Robbery.DistanceSlack
	if (root.Position - part.Position).Magnitude > reach or (root.Anchored and isPlayer(player)) then
		return false, nil
	end
	if place.check then
		local may, why = place.check(player, part)
		if not may then
			if why then
				notify(player, why, nil, "bad")
			end
			return false, why
		end
	end
	local now = os.clock()
	local sewer = place.kind == "sewer"
	local wait = if place.pair then s.pairWait elseif sewer then s.sewerWait else s.waits[part]
	local ok, reason = EscapeRules.CanHide({
		Knocked = knocked(character),
		Hidden = s.hidden ~= nil,
		CooldownUntil = wait,
		SeenDist = (nearestCop(root.Position)),
		Occupied = place.occupant ~= nil,
	}, now)
	if not ok then
		notify(player, reason :: string, { s = if wait then math.ceil(math.max(0, wait - now)) else 0 }, "bad")
		return false, reason
	end
	local exit: Place? = place.pair
	if sewer then
		local list, points, entry = {}, {}, 1
		for _, other in places do
			if other.kind == "sewer" and other.zone == place.zone then
				table.insert(list, other)
			end
		end
		table.sort(list, function(a, b)
			return a.part.Name < b.part.Name
		end)
		for i, other in list do
			points[i] = { X = other.part.Position.X, Z = other.part.Position.Z }
			if other == place then
				entry = i
			end
		end
		local look = root.CFrame.LookVector
		local index = EscapeRules.SewerExit(entry, points, { X = look.X, Z = look.Z })
		if not index then
			return false, nil
		end
		exit = list[index]
	end

	track(player, s, now)
	skateOff(player, s, true)
	slipAway(player)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:UnequipTools()
	end
	local h: Hidden = {
		place = place,
		character = character,
		root = root,
		humanoid = humanoid,
		entry = root.CFrame,
		untilAt = now + (if exit then E.Sewer.Travel else E.Hide.Max),
		exit = exit,
		moveAt = if exit then now + E.Sewer.Travel / 2 else nil,
		restore = {},
		conns = {},
	}
	s.hidden = h
	if not exit then
		place.occupant = player
	end
	root.AssemblyLinearVelocity = Vector3.zero
	root.Anchored = true
	character:SetAttribute("Hidden", true)
	player:SetAttribute("HidePlace", if place.pair then nil else part.Name) -- sem nome, a tela não mostra o SAIR (EscapeBar)
	hideLook(h)
	carryTo(player, h, CFrame.new(part.Position.X, root.Position.Y, part.Position.Z) * root.CFrame.Rotation)
	if exit then
		anim(player, "SewerIn", part.Position, { To = exit.part.Position, Seconds = E.Sewer.Travel, Place = part })
		if isPlayer(player) then
			local to = exit.part.Position
			task.spawn(function()
				pcall(function()
					player:RequestStreamAroundAsync(to, E.Sewer.Travel)
				end)
			end)
		end
	else
		anim(player, "HideIn", part.Position, { Seconds = E.Hide.Max, Place = part })
		notify(player, "HIDE_IN", { s = E.Hide.Max }, "good")
	end
	log(player, Config.Analytics.Hide, if exit then "Bueiro" else tostring(part:GetAttribute("Kind")))
	if exit and Registry.Cards then -- a conta do desenho Tatu
		Registry.Cards.Count(player, "Bueiro")
	end
	return true, nil
end

-- o túnel da casa (Game/Tunnel): some daqui e aparece em cima de `part`. Só de ida: quem confere se pode é quem chama. false = não pôde sair
function Escape.Ride(player: any, part: BasePart, ride: Ride): boolean
	local root, character = rootOf(player)
	local s = stateOf(player)
	if not root or not character or s.hidden or racing(player) or knocked(character) or root.Anchored then
		return false
	end
	skateOff(player, s, true)
	slipAway(player)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:UnequipTools()
	end
	local now = os.clock()
	local place: Place = { part = part, kind = "ride", zone = tonumber(part:GetAttribute("Zone")) or 0 }
	local h: Hidden = {
		place = place, character = character, root = root, humanoid = humanoid, entry = root.CFrame,
		untilAt = now + ride.Seconds, exit = place, moveAt = now + ride.At, ride = ride, restore = {}, conns = {},
	}
	s.hidden = h
	root.AssemblyLinearVelocity = Vector3.zero
	root.Anchored = true
	character:SetAttribute("Hidden", true)
	hideLook(h)
	if isPlayer(player) then
		task.spawn(function()
			pcall(function()
				player:RequestStreamAroundAsync(part.Position, ride.Seconds)
			end)
		end)
	end
	return true
end

local function stepHidden(player: any, s: State, now: number)
	local h = s.hidden
	if not h then
		return
	end
	if player.Character ~= h.character or not h.character.Parent or not h.root.Parent or knocked(h.character) then
		Escape.Leave(player, "gone") -- nasceu de novo, ou ficou tonto (fica onde está, o Combat cuida dele)
	elseif now >= h.untilAt then
		Escape.Leave(player, "time")
	elseif h.exit and h.moveAt and now >= h.moveAt then
		h.moveAt = nil
		if h.ride and not h.ride.May() then
			h.exit = nil -- mudou alguma coisa no caminho (um malote nas costas): volta para onde estava
			Escape.Leave(player, "back")
			return
		end
		local part = h.exit.part
		carryTo(player, h, CFrame.new(part.Position.X, part.Position.Y + standing(h) + 0.1, part.Position.Z) * h.entry.Rotation)
		if h.ride and h.ride.Moved then
			h.ride.Moved()
		end
	end
end

---------------------------------------------------------------------
-- Pedidos
---------------------------------------------------------------------

function Escape.Use(player: any, action: string): (boolean, string?)
	if action == "Leave" then
		local s = states[player]
		if not s or not s.hidden or s.hidden.exit then
			return false, nil -- na viagem do bueiro ninguém desce no meio
		end
		Escape.Leave(player)
		return true, nil
	end
	if not table.find(E.Order, action) then
		return false, nil
	end
	local root, character = rootOf(player)
	local own = saved(player)
	if not root or not character or not own or racing(player) then
		return false, nil -- na corrida é só com as pernas
	end
	local s = stateOf(player)
	local count = if action == "Skate" then 1 else (tonumber(own[action]) or 0)
	local ok, reason = EscapeRules.CanUse(action, count, knocked(character), s.hidden ~= nil)
	if ok then
		if action == "Smoke" then
			ok, reason = useSmoke(player, s, own, root)
		elseif action == "Banana" then
			ok, reason = useBanana(player, own, root)
		elseif not s.skateOn and Registry.Rides and Registry.Rides.Takes(player) then
			return Registry.Rides.Toggle(player) -- o escolhido na garagem é um veículo da corrida
		else
			local was = s.skateOn
			ok, reason = toggleSkate(player, s, own, root, character)
			if was then
				return ok, reason -- desceu: não conta como uso
			end
		end
	end
	if ok then
		log(player, Config.Analytics.EscapeUse, action)
		if action ~= "Skate" and Registry.Economy then
			Registry.Economy.Push(player)
		end
	end
	return ok, reason
end

function Escape.Request(player: any, action: any): (boolean, string?)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Escape", E.UseRate) then
		return false, "TOO_FAST"
	end
	if type(action) ~= "string" then
		return false, nil
	end
	return Escape.Use(player, action)
end

---------------------------------------------------------------------
-- Laço e início
---------------------------------------------------------------------

local function stepEscaped(player: any, s: State, now: number)
	local used = s.usedAt
	if not used or s.hidden then
		return
	end
	if player:GetAttribute("Chased") == true and now - used > CHASE_GRACE then
		s.usedAt = nil -- acharam ele de novo
	elseif EscapeRules.Escaped(used, s.chasedAt, now) then
		s.usedAt = nil
		log(player, Config.Analytics.Escaped, "ok")
		notify(player, "ESCAPED", nil, "good")
		local root = rootOf(player)
		if root then
			anim(player, "Escaped", root.Position)
		end
	end
end

function Escape.Step(now: number)
	stepPeels(now)
	local list = {}
	for player, s in states do
		table.insert(list, { player, s })
	end
	for _, entry in list do
		for _, fn in { stepHidden, stepSkate, stepEscaped } do
			local ok, err = pcall(fn, entry[1], entry[2], now)
			if not ok then
				warn("[Escape] erro no laço:", err)
			end
		end
	end
end

-- liga um esconderijo ou bueiro do mapa (o gerador põe a peça com o prompt)
function Escape.AddPlace(part: Instance, kind: string)
	if not part:IsA("BasePart") or places[part] then
		return
	end
	local prompt = part:FindFirstChildWhichIsA("ProximityPrompt")
	local place: Place = { part = part, kind = kind, zone = tonumber(part:GetAttribute("Zone")) or 0, prompt = prompt, occupant = nil }
	places[part] = place
	if prompt then
		prompt.Triggered:Connect(function(player: Player)
			if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Escape", E.UseRate) then
				return
			end
			Escape.Enter(player, part)
		end)
	end
end

-- opts.Wait = o respiro entre duas viagens (s); opts.Check(player, part) = pode descer por aqui? (se não, a chave do aviso)
function Escape.AddPair(a: BasePart, b: BasePart, opts: { Wait: number, Check: ((any, BasePart) -> (boolean, string?))? })
	Escape.AddPlace(a, "pair")
	Escape.AddPlace(b, "pair")
	local one, two = places[a], places[b]
	one.pair, two.pair = two, one
	for _, place in { one, two } do
		place.wait, place.check = opts.Wait, opts.Check
	end
end

function Escape.OnPlayerRemoving(player: any)
	local s = states[player]
	if not s then
		return
	end
	pcall(Escape.Leave, player)
	pcall(skateOff, player, s, true)
	for i = #peels, 1, -1 do
		if peels[i].owner == player then
			dropPeel(i)
		end
	end
	states[player] = nil
end

function Escape.Init()
	local folder = Workspace:FindFirstChild("Escape")
	if folder then
		folder:Destroy() -- servidor reaproveitado
	end
	local top = Instance.new("Folder")
	top.Name = "Escape"
	peelFolder = Instance.new("Folder")
	peelFolder.Name = "Bananas"
	peelFolder.Parent = top
	top.Parent = Workspace

	if Registry.Remotes and Registry.Remotes.Escape then
		Registry.Remotes.Escape.OnServerInvoke = Escape.Request
	end
	local map = Workspace:FindFirstChild("Map")
	for name, kind in { Hideouts = "hide", Sewers = "sewer" } do
		local list = map and map:FindFirstChild(name)
		for _, part in if list then list:GetChildren() else {} do
			Escape.AddPlace(part, kind)
		end
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(Escape.Step, os.clock())
			if not ok then
				warn("[Escape] erro no laço:", err)
			end
		end
	end)
end

return Escape
