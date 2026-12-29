--[[
	RobberyFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o roubo com cara de filme enquanto alguém segura E, só na tela de cada
	jogador. Vale para todo caixa (o Register de Workspace.Shops.<Loja>) e todo item de vitrine (os LootItem de Workspace.Shops.<Loja>.LootItems)
	com o atributo HeldBy ≠ 0 (o UserId de quem segura, que o servidor escreve: o Shops no Register, o Loot no LootItem) e perto da câmera (até
	Config.Sounds.MaxDistance studs, onde os sons somem). O tempo vem do HoldDuration do prompt; conta de quando o HeldBy chegou nesta tela.
	Cada segurar é de um de dois jeitos:
	A CENA, quando dá: no caixa (Shared/RobActs: cada loja tem a dela) a pessoa sobe no balcão, arrebenta o caixa e enche o saco; no item da
	vitrine (Shared/RobItems: um jeito por raridade) quebra ou corta o vidro, troca por areia, hackeia a tranca... Quem desenha é o RobStage e a
	câmera é do RobberyScene; aqui fica o quando:
	  • começa se há cena para o lugar, o boneco é R15 e não está tonto. Espera a pessoa parar no chão (depois de Config.RobberyFX.Scene.Wait s
	    o jeito simples faz as vezes, até ela parar) e não começa com menos de Scene.Short s pela frente;
	  • ter alguém atrás (Chased) NÃO tira a cena: das zonas 2 a 5 o alarme chama o segurança e a polícia no primeiro instante, e com essa regra
	    a cena só passava na zona 1. Com o perigo perto, quem volta é a câmera (RobberyScene);
	  • o HeldBy volta a 0 no fim do tempo: o roubo valeu, vêm a gaveta aberta e a volta. Antes do fim: ela volta para o lugar;
	  • na vitrine do Lendário ninguém segura nada (Act.Live): o HeldBy é quem está no desafio (Game/Hacker), cada trava que estoura (Popped) e cada
	    choque (Shock) entram na cena na hora, e a última abre a vitrine;
	  • acaba na hora se a pessoa cai tonta, se eu pulo ou ando de verdade (mais que Scene.Nudge s; depois do segurar, qualquer passo: o controle
	    nunca é tirado de mim), se o outro anda, ou se o malote não veio. Ainda segurando, o resto do segurar segue do jeito simples.
	O CORPO, nos outros casos (e enquanto a cena não abre), é do RobHands: o gesto de cada lugar começa no instante em que o dedo desce no botão, sem
	esperar o HeldBy, e não para enquanto ele não sobe. Aqui ficam só os avisos entre os dois (hooks): quando uma cena está com o corpo, quando ela pode
	abrir a qualquer momento, e o meu dedo: soltei antes do fim, a cena acaba já; apertei de novo, o segurar é outro (o HeldBy pode nem mudar).
	O JEITO SIMPLES, sem a cena:
	  • no caixa, a gaveta do modelo do Blender (as peças Gaveta_ do Caixa3D que o Shops.dressRegister põe na loja) sai para a frente em
	    Config.FX.Holding.DrawerTime s: Config.RobberyFX.DrawerOut (a "distance" do slide_axes da Caixa, em studs do modelo) vezes a escala do
	    clone (o atributo Scale do Caixa3D), com o som Gaveta; sem o modelo, sem gaveta (D-6);
	  • um anel em volta do caixa/item (na base dele) gira e acende com o progresso: dourado no caixa, a cor da raridade (Config.Loot.Glow) no
	    item. O raio é o Config.RobberyFX.RingRadius na escala do modelo, como a gaveta: no caixa, vezes o Scale do Caixa3D (o modelo de 4 studs
	    cresce com a loja; sem o modelo, escala 1); nos itens (modelos na escala 1), ele mesmo;
	  • a cada quarto novo (RobberyRules.Quarter): o som Tchaching e, no caixa, as notas voando da gaveta para a mão de quem segura (o efeito
	    Notas do FX, com o som Notas; gráficos baixos: metade).
	Os efeitos de uma vez (Tchaching, Gaveta, Notas) passam pelo FX.Play: os sons tocam no caixa ou no item (só quem está perto ouve) e um modelo
	ReplicatedStorage/VFX/<nome> toca no lugar do feito no código. No fim tudo volta (stop): a gaveta no CFrame exato de antes e o anel some.
	  • RobberyFX.Start()                 acha os caixas e itens e liga o laço
	  • RobberyFX.Stand(item, âncora, pessoa, espaço?) -> CFrame   o quadro da cena de um item de vitrine (espaço = o Far da cena)
	  • RobberyFX.Robbed(loja, assalto)   o servidor pagou o meu roubo: true = a minha cena está passando e chama assalto(comCâmera) na hora certa
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local RobActs = require(Shared:WaitForChild("RobActs"))
local RobItems = require(Shared:WaitForChild("RobItems"))
local RobHands = require(script.Parent:WaitForChild("RobHands"))
local RobStage = require(script.Parent:WaitForChild("RobStage"))
local RobberyScene = require(script.Parent:WaitForChild("RobberyScene"))
local VaultLock = require(script.Parent:WaitForChild("VaultLock"))

local RobberyFX = {}

local localPlayer = Players.LocalPlayer
local X = Config.RobberyFX
local C = X.Scene
local H = Config.FX.Holding
local SLIDE = Vector3.new(0, 0, -1) -- o slide_axes.Gaveta.direction da Caixa (art/blender/out/models.json): a frente do modelo

type Target = {
	inst: Instance, -- quem tem o HeldBy: o Register (peça) ou o LootItem (Model)
	shop: Model,
	at: BasePart, -- onde ficam o anel e os sons: o Register ou a peça Anchor do item
	register: boolean,
	color: Color3, -- a cor do anel aceso
	shopId: string,
	act: any, -- a cena deste lugar (nil = só o jeito simples)
	scene: string, -- o nome dela para a conta de vezes: a loja (o caixa) ou o jeito de roubar (os itens da mesma raridade)
	holder: number, -- o HeldBy visto por último
	since: number, -- o os.clock() em que o HeldBy chegou nesse valor
	show: Show?, -- a cena deste segurar
	plain: boolean, -- este segurar é do jeito simples
}
type Show = {
	stage: RobStage.Stage,
	target: Target,
	who: Player,
	humanoid: Humanoid,
	from: Vector3, -- onde ele estava quando começou
	walk: number?, -- desde quando eu ando sem parar
	title: ((boolean) -> ())?, -- o ASSALTO!, esperando a hora
}
type Session = {
	holder: number,
	hold: number,
	quarter: number,
	drawer: { BasePart },
	rest: { CFrame }, -- o CFrame de cada peça da gaveta antes de abrir (a volta é exata)
	offset: Vector3, -- a gaveta toda aberta, no mundo
	opened: number, -- 0 fechada, 1 aberta
	ring: Model,
	segments: { BasePart },
	lit: number,
	base: CFrame, -- o meio do anel
}

local targets: { Target } = {}
local sessions: { [Target]: Session } = {}
local shows: { Show } = {}
local fxFolder: Folder? = nil
local warned = false

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function folder(): Folder
	local f = fxFolder
	if f and f.Parent then
		return f
	end
	f = Instance.new("Folder")
	f.Name = "RobberyFX"
	f.Parent = workspace
	fxFolder = f
	return f
end

---------------------------------------------------------------------
-- Peças de cada efeito
---------------------------------------------------------------------

-- o modelo do caixa na loja (o Caixa3D que o Shops.dressRegister põe) e a escala que o clone ganhou (o modelo do Blender chega
-- na escala 1); item ou caixa sem o modelo: nil, 1
local function caixaOf(target: Target): (Model?, number)
	local caixa = if target.register then target.shop:FindFirstChild("Caixa3D") else nil
	if not (caixa and caixa:IsA("Model")) then
		return nil, 1
	end
	return caixa, tonumber(caixa:GetAttribute("Scale")) or caixa:GetScale()
end

-- as peças Gaveta_ do modelo do caixa e o quanto a gaveta sai, no mundo (nenhuma peça: sem gaveta)
local function drawerOf(caixa: Model?, scale: number): ({ BasePart }, Vector3)
	local parts: { BasePart } = {}
	if not caixa then
		return parts, Vector3.zero
	end
	for _, d in caixa:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 7) == "Gaveta_" then
			table.insert(parts, d)
		end
	end
	return parts, caixa:GetPivot():VectorToWorldSpace(SLIDE) * (X.DrawerOut * scale)
end

-- o anel deitado na base do caixa/item, de raio `radius`: Segments pedaços em volta, o 1º acende primeiro
local function buildRing(target: Target, radius: number): (Model, { BasePart }, CFrame)
	local at = target.at
	local base = CFrame.new(at.Position - Vector3.new(0, at.Size.Y / 2 - H.Lift, 0))
	local ring = Instance.new("Model")
	ring.Name = "HoldRing"
	local n = H.Segments
	local arc = 2 * math.pi * radius / n
	local segments: { BasePart } = {}
	for i = 1, n do
		local p = Instance.new("Part")
		p.Name = "Segment"
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		p.CastShadow = false
		p.Size = Vector3.new(H.Thick, H.Tall, arc * 0.7) -- o X aponta para fora, o Z segue a volta
		p.CFrame = base * CFrame.Angles(0, -(i - 1) * 2 * math.pi / n, 0) * CFrame.new(radius, 0, 0)
		p.Parent = ring
		segments[i] = p
	end
	ring.WorldPivot = base
	ring.Parent = folder()
	return ring, segments, base
end

-- acende os `lit` primeiros pedaços na cor do anel; os outros, apagados
local function paint(s: Session, color: Color3)
	local dim = rgb(H.DimColor)
	for i, p in s.segments do
		local on = i <= s.lit
		p.Color = if on then color else dim
		p.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
		p.Transparency = if on then 0 else H.Dim
	end
end

-- de onde as notas saem: o meio da gaveta aberta, ou o alto do caixa sem ela
local function billsFrom(target: Target, s: Session): Vector3
	if #s.drawer == 0 then
		return target.at.Position + Vector3.new(0, target.at.Size.Y / 2, 0)
	end
	local sum = Vector3.zero
	for _, part in s.drawer do
		sum += part.Position
	end
	return sum / #s.drawer
end

local function handOf(character: Model?): BasePart?
	local hand = character and (character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm"))
	return if hand and hand:IsA("BasePart") then hand else nil
end

---------------------------------------------------------------------
-- Começo, quadro a quadro e volta
---------------------------------------------------------------------

-- a volta de tudo: a gaveta no lugar exato e o anel
local function stop(target: Target)
	local s = sessions[target]
	if not s then
		return
	end
	sessions[target] = nil
	for i, part in s.drawer do
		part.CFrame = s.rest[i]
	end
	s.ring:Destroy()
end

local function start(target: Target, now: number): Session?
	local prompt = target.inst:FindFirstChildWhichIsA("ProximityPrompt", true)
	if not prompt then
		return nil
	end
	local hold = SpeedGate.Hold(prompt)
	local caixa, scale = caixaOf(target)
	local drawer, offset = drawerOf(caixa, scale)
	local rest = {}
	for i, part in drawer do
		rest[i] = part.CFrame
	end
	local ring, segments, base = buildRing(target, X.RingRadius * scale)
	local s: Session = {
		holder = target.holder,
		hold = hold,
		-- quem chega no meio do segurar não ouve os quartos que já passaram
		quarter = RobberyRules.Quarter(now - target.since, hold),
		drawer = drawer,
		rest = rest,
		offset = offset,
		opened = 0,
		ring = ring,
		segments = segments,
		lit = -1,
		base = base,
	}
	sessions[target] = s
	if #drawer > 0 then
		FX.Play("Gaveta", target.at)
	end
	return s
end

-- as travas da vitrine do Lendário (o servidor escreve no item): quantas já estouraram, de quantas
local function popped(item: Instance): number
	return tonumber(item:GetAttribute("Popped")) or 0
end
local function locks(item: Instance): number
	return math.max(1, tonumber(item:GetAttribute("Locks")) or 1)
end

local function update(target: Target, s: Session, now: number, dt: number)
	local elapsed = now - target.since
	-- a gaveta sai devagar no começo e fica aberta
	if s.opened < 1 and #s.drawer > 0 then
		s.opened = math.min(1, s.opened + dt / H.DrawerTime)
		local k = 1 - (1 - s.opened) ^ 2
		for i, part in s.drawer do
			part.CFrame = s.rest[i] + s.offset * k
		end
	end
	-- o anel gira e acende com o progresso
	local progress = if s.hold > 0 then math.clamp(elapsed / s.hold, 0, 1) else popped(target.inst) / locks(target.inst)
	local lit = math.floor(progress * #s.segments + 1e-9)
	if lit ~= s.lit then
		s.lit = lit
		paint(s, target.color)
	end
	s.ring:PivotTo(s.base * CFrame.Angles(0, elapsed * H.Spin, 0))
	-- cada quarto novo: o tchaching e, no caixa, as notas da gaveta para a mão
	local quarter = RobberyRules.Quarter(elapsed, s.hold)
	if s.hold > 0 and quarter > s.quarter then
		s.quarter = quarter
		FX.Play("Tchaching", target.at)
		local who = Players:GetPlayerByUserId(s.holder)
		local hand = handOf(who and who.Character)
		if target.register and hand then
			FX.Play("Notas", billsFrom(target, s), { to = hand })
		end
	end
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

local function promptOf(target: Target): ProximityPrompt?
	return target.inst:FindFirstChildWhichIsA("ProximityPrompt", true)
end

local function moving(humanoid: Humanoid): boolean
	return humanoid.MoveDirection.Magnitude > 0.1 or humanoid.Jump
end

-- o quadro da cena de um item: o meio do tampo do pedestal (o item flutua Scene.Float acima dele), -Z para o lado de quem rouba. far = a cena
-- quer tantos studs livres desse lado (Act.Far: a pesca, de longe): fica o lado mais perto da pessoa que tiver; sem nenhum, o dela mesmo
function RobberyFX.Stand(inst: Instance, anchor: BasePart, thief: Vector3, far: number?): CFrame
	local low = math.huge
	for _, d in inst:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "Anchor" and d.Name ~= "ItemLight" then
			local cf, size = d.CFrame, d.Size
			local half = math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z
			low = math.min(low, d.Position.Y - half / 2)
		end
	end
	local at = anchor.Position
	local top = Vector3.new(at.X, if low < math.huge then low - C.Float else at.Y, at.Z)
	local to = thief - top
	local side = if math.abs(to.X) > math.abs(to.Z) then Vector3.xAxis * math.sign(to.X) else Vector3.zAxis * (if to.Z < 0 then -1 else 1)
	if far then
		local ways = { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis }
		table.sort(ways, function(a, b)
			return a:Dot(to) > b:Dot(to)
		end)
		local params = RobberyScene.Sieve(CFrame.new(top))
		for _, way in ways do
			if not workspace:Spherecast(top - Vector3.yAxis, 0.8, way * far, params) then
				side = way
				break
			end
		end
	end
	return CFrame.lookAt(top, top + side)
end

-- o quadro da cena no mundo (o meio da base do caixa, -Z para a rua) e as peças dele que se mexem
local function placeOf(target: Target, thief: Vector3): (CFrame, { BasePart }, { [BasePart]: boolean })
	if not target.register then
		return RobberyFX.Stand(target.inst, target.at, thief, target.act and target.act.Far), {}, {}
	end
	local at = target.at
	local caixa = caixaOf(target)
	local look = ((if caixa then caixa:GetPivot() else at.CFrame).LookVector) * Vector3.new(1, 0, 1)
	local base = at.Position - Vector3.new(0, at.Size.Y / 2, 0)
	local parts: { BasePart }, drawer: { [BasePart]: boolean } = {}, {}
	for _, d in if caixa then caixa:GetDescendants() else {} do
		if d:IsA("BasePart") then
			table.insert(parts, d)
			drawer[d] = string.sub(d.Name, 1, 7) == "Gaveta_"
		end
	end
	return CFrame.lookAt(base, base + (if look.Magnitude > 1e-3 then look else -Vector3.zAxis)), parts, drawer
end

-- este segurar pode ter a cena? true = agora; false = não; nil = espera mais um pouco
local function ready(target: Target, now: number): boolean?
	local act = target.act
	local who = Players:GetPlayerByUserId(target.holder)
	local character = who and who.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local prompt = promptOf(target)
	if not (act and who and character and humanoid and prompt) or character:GetAttribute("Knocked") == true then
		return false
	end
	local spent = now - target.since
	if (not act.Live and SpeedGate.Hold(prompt) - spent < C.Short) or not RobStage.Can(character) then
		return false
	end
	if who == localPlayer then
		return if moving(humanoid) or humanoid.FloorMaterial == Enum.Material.Air or RobHands.Shoved() then nil else true
	end
	local root = character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") and (root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)).Magnitude > C.Walk then nil else true
end

local function open(target: Target, now: number): Show?
	local who = Players:GetPlayerByUserId(target.holder) :: Player
	local character = who.Character :: Model
	local prompt = promptOf(target) :: ProximityPrompt
	local mine = who == localPlayer
	-- a minha começa agora, com o que falta segurar; a dos outros já vinha andando (a menos que a pessoa também tenha demorado para parar)
	local begin = if mine or now - target.since > C.Wait then now else target.since
	local frame, parts, drawer = placeOf(target, (character:FindFirstChild("HumanoidRootPart") :: BasePart).Position)
	RobHands.Yield(character)
	local stage = RobStage.Play({
		act = target.act, character = character, frame = frame, begin = begin,
		hold = if target.act.Live then target.act.Hold else SpeedGate.Hold(prompt) - (begin - target.since),
		parts = parts, drawer = drawer, mine = mine, item = if target.register then nil else target.inst,
	})
	if not stage then
		return nil
	end
	local show: Show = {
		stage = stage, target = target, who = who, humanoid = character:FindFirstChildOfClass("Humanoid") :: Humanoid, from = stage.root.Position, walk = nil, title = nil,
	}
	table.insert(shows, show)
	if stage.act.Live then
		VaultLock.Face(target.inst, frame) -- a tomada fica do lado de quem pluga
	end
	if mine then
		RobberyScene.Ask(stage, target.scene, prompt, if target.register then nil else target.inst:GetAttribute("Rarity"))
	end
	return show
end

local LET = Config.RobHands.Out -- soltou: em quanto tempo o corpo volta

-- quem segura já soltou, e o servidor ainda não tirou o HeldBy (perto do fim ele espera pelo estouro)
local function quit(target: Target): boolean
	local who = Players:GetPlayerByUserId(target.holder)
	local prompt = promptOf(target)
	return if who == localPlayer then RobHands.Let(prompt) else who ~= nil and RobHands.Quit(who, prompt, target.since)
end

-- a cena tem de acabar agora? (e em quanto tempo, se não for o de sempre)
local function broken(show: Show, now: number): (boolean, number?)
	local stage = show.stage
	if stage.character:GetAttribute("Knocked") == true or show.humanoid.Health <= 0 then
		return true
	end
	if not stage.mine and show.target.show == show and RobHands.Quit(show.who, promptOf(show.target), show.target.since) then
		return true, LET
	end
	if stage.finished and now - stage.finished > C.Proof and (tonumber(stage.character:GetAttribute("Carrying")) or 0) <= 0 then
		return true -- soltou no último instante: não levou nada
	end
	if stage.mine then
		show.walk = if moving(show.humanoid) then show.walk or now else nil
		return show.humanoid.Jump or RobberyRules.Walked(show.walk, now, if stage.finished then 0 else C.Nudge)
	end
	return (stage.root.Position - show.from).Magnitude > C.Walk
end

local function stepShow(show: Show, now: number): boolean
	local stage = show.stage
	if not stage.leaving then
		local ended, time = broken(show, now)
		if ended then
			RobStage.Leave(stage, now, time)
		end
	end
	if stage.mine then
		RobberyScene.Step(stage)
	end
	local on = RobStage.Step(stage, now)
	-- o ASSALTO!: já, ou, com a câmera da cena, quando ele pula de volta com o saco nas costas
	local title = show.title
	if title and (not on or stage.leaving or not stage.filmed or RobStage.Clock(stage, now) == "Leave") then
		show.title = nil
		title(stage.filmed)
	end
	return on
end

local function step(dt: number)
	local now = os.clock()
	local camera = workspace.CurrentCamera
	local eye = camera and camera.CFrame.Position
	for i = #shows, 1, -1 do
		local show = shows[i]
		local ok, on = pcall(stepShow, show, now)
		if not ok then
			warn("[RobberyFX] a cena parou:", on)
			RobStage.Stop(show.stage)
		end
		if not ok or not on then
			table.remove(shows, i)
		end
		if show.target.show == show and (not ok or not on or show.stage.leaving) then
			show.target.show, show.target.plain = nil, true -- ainda segurando: o resto é do jeito simples
		end
	end
	for _, target in targets do
		local s = sessions[target]
		local live = target.holder ~= 0 and target.inst.Parent ~= nil and target.at.Parent ~= nil
		if live and not target.show and quit(target) then
			live = false
		end
		if live and eye and (target.at.Position - eye).Magnitude <= Config.Sounds.MaxDistance then
			local waiting = false
			if not target.show and not target.plain then
				local go = ready(target, now)
				if go then
					stop(target) -- o jeito simples, que fazia as vezes enquanto a pessoa andava
					s, target.show = nil, open(target, now)
				end
				target.plain = go == false or (go == true and not target.show)
				waiting = go == nil and now - target.since >= C.Wait
			end
			if target.plain or waiting then
				s = s or start(target, now)
				if s then
					update(target, s, now, dt)
					if s.hold <= 0 then -- a vitrine do Lendário não se segura: quem está no desafio também trabalha
						local who, prompt = Players:GetPlayerByUserId(target.holder), promptOf(target)
						if who and prompt then
							RobHands.Drive(who, prompt, target.since)
						end
					end
				end
			end
		elseif s then
			stop(target)
		end
	end
	RobHands.Step(now, dt)
	RobStage.Flush()
end

---------------------------------------------------------------------
-- Caixas e itens
---------------------------------------------------------------------

local function onHeld(target: Target)
	local id = target.inst:GetAttribute("HeldBy")
	id = if type(id) == "number" then id else 0
	if id == target.holder then
		return
	end
	local now = os.clock()
	local show = target.show
	if show then
		local stage = show.stage
		local done = now - stage.begin >= stage.hold - C.Slack
		if stage.act.Live then
			done = popped(target.inst) >= locks(target.inst)
		end
		if done then
			RobStage.Done(stage, now)
		else
			local prompt = promptOf(target)
			if stage.mine and prompt then
				RobberyScene.Lost(stage, prompt)
			end
			RobStage.Leave(stage, now, if stage.mine then nil else LET)
		end
	end
	stop(target) -- o segurar de antes acabou: tudo volta (o novo, se houver, começa no próximo quadro)
	local was, driven = Players:GetPlayerByUserId(target.holder), promptOf(target)
	if was and driven then
		RobHands.Drop(was, driven)
	end
	if id ~= 0 then
		for _, other in shows do -- outra pessoa no mesmo caixa: o resto da cena de antes sai da frente
			if other.target == target then
				RobStage.Stop(other.stage)
			end
		end
	end
	target.holder = id
	target.since = now
	target.show, target.plain = nil, false
end

local function add(inst: Instance, shop: Model, at: BasePart, register: boolean, color: Color3)
	local id: any = shop:GetAttribute("ShopId")
	id = if type(id) == "string" then id else shop.Name
	local act = if register then RobActs.For(id) else RobItems.For(id, inst:GetAttribute("Rarity"))
	local target: Target = {
		inst = inst, shop = shop, at = at, register = register, color = color, shopId = id, holder = 0, since = 0,
		act = act, scene = if register or not act then id else "item:" .. act.Style,
		show = nil, plain = false,
	}
	table.insert(targets, target)
	local function tint() -- item dourado ou arco-íris: o anel vai na cor dele
		local shine = ShineRules.Of(inst:GetAttribute("Shine"))
		target.color = if shine then rgb(Config.Loot.Shine[shine].Glow) else color
	end
	tint()
	inst:GetAttributeChangedSignal("Shine"):Connect(tint)
	inst:GetAttributeChangedSignal("HeldBy"):Connect(function()
		onHeld(target)
	end)
	if act and act.Live then -- cada trava que estoura e cada choque, na hora
		for name, phase in { Popped = "Pop", Shock = "Shock" } do
			inst:GetAttributeChangedSignal(name):Connect(function()
				local stage = target.show and (target.show :: Show).stage
				if not stage or (name == "Popped" and popped(inst) == 0) then
					return
				elseif name == "Popped" and popped(inst) >= locks(inst) then
					RobStage.Done(stage, os.clock())
				else
					RobStage.Cue(stage, phase, os.clock())
				end
			end)
		end
	end
	onHeld(target)
end

local function addShop(shop: Instance)
	if not shop:IsA("Model") then
		return
	end
	local gold = rgb(Config.FX.Highlights.Gold)
	local register = shop:FindFirstChild("Register")
	if register and register:IsA("BasePart") then
		add(register, shop, register, true, gold)
	end
	local items = shop:FindFirstChild("LootItems")
	for _, item in (if items then items:GetChildren() else {}) do
		local at = item:FindFirstChild("Anchor") or item:FindFirstChildWhichIsA("BasePart", true)
		if item:IsA("Model") and at and at:IsA("BasePart") then
			local rarity = item:GetAttribute("Rarity")
			local glow = if type(rarity) == "string" then Config.Loot.Glow[rarity] else nil
			add(item, shop, at, false, if glow then rgb(glow) else gold)
		end
	end
end

function RobberyFX.Robbed(shopId: any, title: (boolean) -> ()): boolean
	for _, show in shows do
		local stage = show.stage
		if stage.mine and show.target.shopId == shopId and not (stage.leaving or stage.over) then
			RobStage.Done(stage, os.clock()) -- o aviso pode chegar antes do HeldBy
			RobberyScene.Count(show.target.scene, stage.filmed)
			show.title = title
			return true
		end
	end
	return false
end

---------------------------------------------------------------------
-- O dedo (RobHands)
---------------------------------------------------------------------

local function targetOf(prompt: ProximityPrompt): Target?
	for _, target in targets do
		if prompt:IsDescendantOf(target.inst) then
			return target
		end
	end
	return nil
end

local hooks = {}

-- uma cena está com este corpo
function hooks.Covered(character: Model): boolean
	for _, show in shows do
		if show.stage.character == character and not (show.stage.leaving or show.stage.over) then
			return true
		end
	end
	return false
end

-- a cena deste lugar pode abrir a qualquer momento: até lá o corpo não sai do lugar (ela começa de onde ele está)
function hooks.Soon(prompt: ProximityPrompt, since: number): boolean
	local target = targetOf(prompt)
	return target ~= nil and target.act ~= nil and not target.plain and os.clock() - since < C.Wait
end

function hooks.Filming(): boolean
	for _, show in shows do
		if show.stage.mine and show.stage.filmed then
			return true
		end
	end
	return false
end

-- a minha cena sai da frente já, e o corpo fica solto
local function leave()
	for _, show in shows do
		if show.stage.mine then
			RobStage.Leave(show.stage, os.clock(), LET)
		end
	end
end

-- apertei: a minha cena de antes (a comemoração) sai da frente. No mesmo botão, antes de o servidor soltar o segurar de antes (o HeldBy fica igual), é
-- outro segurar, do começo
function hooks.Began(prompt: ProximityPrompt)
	leave()
	local target = targetOf(prompt)
	if target and target.holder == localPlayer.UserId then
		stop(target)
		target.since, target.show, target.plain = os.clock(), nil, false
	end
end

-- soltei: antes do fim, a cena acaba agora (completou, ela espera o HeldBy, como sempre)
function hooks.Ended(prompt: ProximityPrompt, completed: boolean)
	local target = targetOf(prompt)
	local show = target and target.show
	if completed or not (target and show) or not show.stage.mine or show.stage.finished then
		return
	end
	RobberyScene.Lost(show.stage, prompt)
	RobStage.Leave(show.stage, os.clock(), LET)
	target.show, target.plain = nil, true
end

-- um golpe que empurra (ou o trampolim) vai jogar o meu corpo: quem o prende no lugar é só esta tela, e o golpe manda mais. Quem põe a velocidade chama antes
function RobberyFX.Shove()
	leave()
	RobHands.Shove()
end

function RobberyFX.Start()
	local shops = workspace:WaitForChild("Shops", 30)
	if not shops then
		warn("[RobberyFX] Workspace.Shops não existe")
		return
	end
	for _, place in { shops, workspace:WaitForChild("SmallShops", 10) } :: { Instance? } do -- as lojas e as lojinhas
		for _, shop in if place then place:GetChildren() else {} do
			addShop(shop)
		end
	end
	RobHands.Start(hooks)
	RunService.PreSimulation:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok and not warned then
			warned = true
			warn("[RobberyFX]", err)
		end
	end)
end

return RobberyFX
