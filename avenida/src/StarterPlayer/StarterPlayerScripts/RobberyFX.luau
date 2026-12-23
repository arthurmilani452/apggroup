--[[
	RobberyFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o roubo com cara de filme enquanto alguém segura E (parte D,
	Task 8), só na tela de cada jogador. Vale para todo caixa (o Register de Workspace.Shops.<Loja>) e todo item de vitrine (os
	LootItem de Workspace.Shops.<Loja>.LootItems) com o atributo HeldBy ≠ 0 (o UserId de quem segura, que o servidor escreve: o
	Shops no Register, o Loot no LootItem) e perto da câmera (até Config.Sounds.MaxDistance studs, onde os sons somem). O tempo vem
	do HoldDuration do prompt; o progresso conta de quando o HeldBy chegou nesta tela.
	  • os braços de quem segura vão e voltam (RobberyRules.ArmPose, uma pegada por quarto do segurar: a mão direita e depois a
	    esquerda), pelo Transform dos ombros (RightShoulder e LeftShoulder do R15) a cada RunService.PreSimulation, que
	    vem depois das animações do quadro. Os braços ficam reservados no BodyAnim, que inclina o corpo junto (o clipe GrabCash);
	    com um ID do dono em Config.Animations.GrabCash, a animação dele toca no lugar das duas coisas;
	  • no caixa, a gaveta do modelo do Blender (as peças Gaveta_ do Caixa3D que o Shops.dressRegister põe na loja) sai para a
	    frente em Config.FX.Holding.DrawerTime s: Config.RobberyFX.DrawerOut (a "distance" do slide_axes da Caixa, em studs do
	    modelo) vezes a escala do clone (o atributo Scale do Caixa3D), com o som Gaveta; sem o modelo, sem gaveta (D-6);
	  • um anel em volta do caixa/item (na base dele) gira e acende com o progresso: dourado no caixa, a cor da raridade
	    (Config.Loot.Glow) no item. O raio é o Config.RobberyFX.RingRadius na escala do modelo, como a gaveta: no caixa, vezes o
	    Scale do Caixa3D (o modelo de 4 studs cresce com a loja; sem o modelo, escala 1); nos itens (modelos na escala 1), ele
	    mesmo;
	  • a cada quarto novo (RobberyRules.Quarter): o som Tchaching e, no caixa, as notas voando da gaveta para a mão de quem
	    segura (o efeito Notas do FX, com o som Notas; gráficos baixos: metade).
	Os efeitos de uma vez (Tchaching, Gaveta, Notas) passam pelo FX.Play: os sons tocam no caixa ou no item (só quem está perto
	ouve) e um modelo ReplicatedStorage/VFX/<nome> toca no lugar do feito no código.
	Quando o HeldBy volta a 0 (ou troca de dono), ou a câmera se afasta, tudo volta (stop): os ombros no Transform identidade (a
	animação escreve por cima no quadro seguinte), a gaveta no CFrame exato de antes e o anel some.
	  • RobberyFX.Start() - acha os caixas e itens e liga o laço
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local FX = require(script.Parent:WaitForChild("FX"))

local RobberyFX = {}

local X = Config.RobberyFX
local H = Config.FX.Holding
local SLIDE = Vector3.new(0, 0, -1) -- o slide_axes.Gaveta.direction da Caixa (art/blender/out/models.json): a frente do modelo

type Target = {
	inst: Instance, -- quem tem o HeldBy: o Register (peça) ou o LootItem (Model)
	shop: Model,
	at: BasePart, -- onde ficam o anel e os sons: o Register ou a peça Anchor do item
	register: boolean,
	color: Color3, -- a cor do anel aceso
	holder: number, -- o HeldBy visto por último
	since: number, -- o os.clock() em que o HeldBy chegou nesse valor
}
type Arm = { joint: any, side: number } -- Motor6D ou AnimationConstraint (os bonecos novos); side 1 = o ombro direito, 2 = o esquerdo
type Session = {
	holder: number,
	hold: number,
	quarter: number,
	character: Model?,
	arms: { Arm },
	body: { () -> () }, -- o que o BodyAnim faz por este segurar: a reserva dos braços e o corpo inclinado (cada uma, a função que desfaz)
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

local ARMS = { "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist" }

local function freeBody(s: Session)
	for _, undo in s.body do
		undo()
	end
	table.clear(s.body)
end

-- a volta de tudo: os ombros, a gaveta no lugar exato e o anel
local function stop(target: Target)
	local s = sessions[target]
	if not s then
		return
	end
	sessions[target] = nil
	for _, arm in s.arms do
		arm.joint.Transform = CFrame.identity
	end
	freeBody(s)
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
	local hold = prompt.HoldDuration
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
		character = nil,
		arms = {},
		body = {},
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

-- os ombros do personagem de quem segura (o personagem pode trocar no meio: os do antigo voltam)
local function findArms(s: Session, character: Model?)
	for _, arm in s.arms do
		arm.joint.Transform = CFrame.identity
	end
	s.arms = {}
	freeBody(s)
	s.character = character
	if not character then
		return
	end
	-- o corpo inclinado, uma pegada do clipe por quarto do segurar (o passo do ArmPose)
	local clip = BodyClips.Get("GrabCash")
	local own = BodyAnim.HasId("GrabCash", character)
	if not own then
		table.insert(s.body, BodyAnim.Reserve(character, ARMS))
	end
	if clip and s.hold > 0 then
		local stopLean = BodyAnim.Play(character, "GrabCash", { looped = true, speed = clip.Length * 4 / s.hold })
		if stopLean then
			table.insert(s.body, stopLean)
		end
	end
	if own then
		return
	end
	for side, names in { { "RightShoulder", "Right Shoulder" }, { "LeftShoulder", "Left Shoulder" } } do
		local joint = character:FindFirstChild(names[1], true) or character:FindFirstChild(names[2], true)
		if joint and (joint:IsA("Motor6D") or joint:IsA("AnimationConstraint")) then
			table.insert(s.arms, { joint = joint, side = side })
		end
	end
end

local function update(target: Target, s: Session, now: number, dt: number)
	local elapsed = now - target.since
	-- os braços: uma pegada (a direita e depois a esquerda) por quarto do segurar
	local who = Players:GetPlayerByUserId(s.holder)
	local character = who and who.Character
	if character ~= s.character then
		findArms(s, character)
	end
	if #s.arms > 0 then
		local right, left = RobberyRules.ArmPose(if s.hold > 0 then elapsed * 4 / s.hold else 0)
		for _, arm in s.arms do
			arm.joint.Transform = CFrame.Angles(if arm.side == 1 then right else left, 0, 0)
		end
	end
	-- a gaveta sai devagar no começo e fica aberta
	if s.opened < 1 and #s.drawer > 0 then
		s.opened = math.min(1, s.opened + dt / H.DrawerTime)
		local k = 1 - (1 - s.opened) ^ 2
		for i, part in s.drawer do
			part.CFrame = s.rest[i] + s.offset * k
		end
	end
	-- o anel gira e acende com o progresso
	local progress = if s.hold > 0 then math.clamp(elapsed / s.hold, 0, 1) else 1
	local lit = math.floor(progress * #s.segments + 1e-9)
	if lit ~= s.lit then
		s.lit = lit
		paint(s, target.color)
	end
	s.ring:PivotTo(s.base * CFrame.Angles(0, elapsed * H.Spin, 0))
	-- cada quarto novo: o tchaching e, no caixa, as notas da gaveta para a mão
	local quarter = RobberyRules.Quarter(elapsed, s.hold)
	if quarter > s.quarter then
		s.quarter = quarter
		FX.Play("Tchaching", target.at)
		local hand = handOf(character)
		if target.register and hand then
			FX.Play("Notas", billsFrom(target, s), { to = hand })
		end
	end
end

local function step(dt: number)
	local now = os.clock()
	local camera = workspace.CurrentCamera
	local eye = camera and camera.CFrame.Position
	for _, target in targets do
		local s = sessions[target]
		local live = target.holder ~= 0 and target.inst.Parent ~= nil and target.at.Parent ~= nil
		if live and eye and (target.at.Position - eye).Magnitude <= Config.Sounds.MaxDistance then
			s = s or start(target, now)
			if s then
				update(target, s, now, dt)
			end
		elseif s then
			stop(target)
		end
	end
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
	stop(target) -- o segurar de antes acabou: tudo volta (o novo, se houver, começa no próximo quadro)
	target.holder = id
	target.since = os.clock()
end

local function add(inst: Instance, shop: Model, at: BasePart, register: boolean, color: Color3)
	local target: Target = { inst = inst, shop = shop, at = at, register = register, color = color, holder = 0, since = 0 }
	table.insert(targets, target)
	inst:GetAttributeChangedSignal("HeldBy"):Connect(function()
		onHeld(target)
	end)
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
	RunService.PreSimulation:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok and not warned then
			warned = true
			warn("[RobberyFX]", err)
		end
	end)
end

return RobberyFX
