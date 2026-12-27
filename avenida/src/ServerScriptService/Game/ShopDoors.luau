--[[
	ShopDoors: a porta da frente de cada loja (Task 19, spec A.7), duas folhas de vidro que abrem e fecham.
	- O gerador (shops.py, _front_door) põe na loja o Model FrontDoor: as folhas Leaf1 e Leaf2 (cada uma a âncora
	  PortaLojaFolha do Swaps, com a Anchor e a Hinge na dobradiça e o Panel, a colisão da folha) e a peça fantasma Center
	  no meio do vão, olhando para a pista (LookVector para fora), com o DoorPrompt (apertar E, sem segurar).
	- A folha gira inteira no eixo Y da dobradiça: o Panel, as peças fantasmas, a versão em blocos e o clone do modelo 3D
	  que o Swaps pôs nela (no servidor; tudo replica). O TweenService anima o NumberValue Open da porta (0 fechada, 1
	  aberta para dentro, -1 aberta para fora) em Config.ShopDoors.Swing s e cada passo põe cada peça da folha em
	  dobradiça girada * (a peça na folha fechada): o giro não acumula erro. Peça que chega depois (o clone de um modelo
	  que carregou tarde) entra na conta pelo lugar em que o Swaps a pôs (o da Anchor, que gira junto).
	- Abre Angle graus para longe de quem abriu: de fora, para dentro da loja; de dentro, para fora. Aberta, o Panel não
	  colide (a folha aberta não fecha a calçada nem o caminho); fechada (no fim do giro), colide de novo e segura golpe e
	  tiro como as paredes (nunca acima do WallModelAlpha).
	- Ninguém tranca: qualquer um abre. Aberta sem jogador a AutoCloseRadius studs, fecha sozinha em AutoClose s.
	- Seguranças (Guards): Blocks diz se a porta fechada está entre o segurança (ao alcance dela, o mesmo do prompt) e
	  aonde ele vai; PushFor abre para longe dele e devolve quanto ele espera (PushDelay). O PathfindingModifier do Panel
	  (PassThrough) deixa o caminho dos seguranças passar pela porta, mas rente à parede do lado dela, onde um corpo não
	  cabe: perto do vão, quem manda é o Way, que leva pelo meio.
	- Tutorial: a porta da loja do tutorial (Config.Tutorial.TargetShop, a Pastelaria) abre sozinha para quem ainda está
	  nos passos 1 a 3 (ir até a loja, segurar E no caixa, levar o malote para casa) e chega a TutorialReach dela: mais
	  longe que o E, porque ele vem correndo com o turbo do começo.
	O texto do prompt é da tela (PromptFilter, pelo ActionKey PROMPT_DOOR_OPEN / PROMPT_DOOR_CLOSE); o servidor só troca o atributo.
	  ShopDoors.Toggle(shopId, from?)              abre (para longe de `from`) ou fecha
	  ShopDoors.IsOpen(shopId): boolean
	  ShopDoors.PushFor(shopId, from?): number     segurança empurrando: abre se estiver fechada; devolve a espera (ou 0)
	  ShopDoors.Blocks(shopId, from, to): boolean  porta fechada entre `from` (ao alcance dela) e `to`?
	  ShopDoors.Way(from, to, rush?): Vector3      aonde andar agora para chegar a `to`: atravessando uma porta, o meio do vão. Só quando `to` é dentro
	                                               da loja dela, ou na rua para quem está lá dentro (e não atrás do prédio). rush = atrás de alguém: se
	                                               reto já passa pelo vão, vai reto (mirar no meio dele custa uns 4 studs por porta)
	  ShopDoors.Step(now, people?)                 um passo do laço (fecha sozinha, tutorial); people: { position,
	                                               tutorial? } (sem ela, os jogadores de verdade)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Registry = require(script.Parent.Registry)

local ShopDoors = {}

local TICK = 0.25 -- de quanto em quanto tempo o laço confere quem está perto (s)
local RATE = 4 -- toques no prompt por segundo, por jogador
local TUTORIAL_LAST = 3 -- o último passo do tutorial que ainda passa pela loja (3: levar o malote para casa)
local LEAVES = { "Leaf1", "Leaf2" }
-- o Way (studs): até onde vale (Deep da linha da porta, Side para o lado do vão, High em altura), quando já passou (Clear), a folga até a parede (Body) e
-- quanto entra no vão antes de atravessar (In)
local GAP = { Deep = 6, Side = 3, High = 8, Clear = 2.5, Body = 2, In = 2 }

type Leaf = {
	model: Model,
	hinge: CFrame, -- a dobradiça com a folha fechada
	current: CFrame, -- a dobradiça agora
	inward: number, -- 1 ou -1: o sinal do giro que leva a ponta da folha para dentro da loja
	offsets: { [BasePart]: CFrame }, -- cada peça no frame da dobradiça (a folha fechada)
	panel: BasePart,
}

type Door = {
	id: string,
	center: BasePart,
	out: Vector3, -- para fora da loja (para a pista), no chão
	across: Vector3, -- ao longo da porta
	half: number, -- meia largura do vão
	wide: number, -- a loja, vista da porta: até onde vai para os lados
	deep: number, -- e para dentro
	reach: number, -- alcance (o do DoorPrompt)
	prompt: ProximityPrompt?,
	leaves: { Leaf },
	value: NumberValue,
	open: boolean,
	tween: Tween?,
	openedAt: number,
	nearAt: number,
}

export type Person = { position: Vector3, tutorial: number? }

local doors: { [string]: Door } = {}

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

-- põe a folha no giro `open` (de -1 a 1, vezes Angle graus; o sinal de dentro é o da folha)
local function pose(leaf: Leaf, open: number)
	local angle = math.rad(Config.ShopDoors.Angle) * open * leaf.inward
	local pivot = CFrame.new(leaf.hinge.Position) * CFrame.Angles(0, angle, 0) * leaf.hinge.Rotation
	for _, d in leaf.model:GetDescendants() do
		if d:IsA("BasePart") then
			local offset = leaf.offsets[d]
			if offset == nil then
				offset = leaf.current:ToObjectSpace(d.CFrame) -- chegou depois: está no lugar do giro de agora
				leaf.offsets[d] = offset
			end
			d.CFrame = pivot * offset
		end
	end
	leaf.current = pivot
	leaf.model.WorldPivot = pivot
end

-- fechada colide (e segura golpe e tiro: o Swaps deixa a estrutura em WallModelAlpha, mas a folha trocada aberta ficou
-- com Transparency 1); aberta não
local function setSolid(door: Door, solid: boolean)
	for _, leaf in door.leaves do
		leaf.panel.CanCollide = solid
		if solid and leaf.panel.Transparency > Config.Combat.WallModelAlpha then
			leaf.panel.Transparency = Config.Combat.WallModelAlpha
		end
	end
end

local function setPrompt(door: Door)
	if door.prompt then
		door.prompt:SetAttribute("ActionKey", if door.open then "PROMPT_DOOR_CLOSE" else "PROMPT_DOOR_OPEN")
	end
end

local function swing(door: Door, target: number)
	if door.tween then
		door.tween:Cancel()
	end
	local info = TweenInfo.new(Config.ShopDoors.Swing, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local tween = TweenService:Create(door.value, info, { Value = target })
	door.tween = tween
	tween.Completed:Connect(function(state: Enum.PlaybackState)
		if state == Enum.PlaybackState.Completed and door.tween == tween then
			door.tween = nil
			if not door.open then
				setSolid(door, true) -- só depois de fechar de todo: quem estava no vão não fica preso no meio do giro
			end
		end
	end)
	tween:Play()
end

-- abre para longe de `from` (de fora ou sem `from`: para dentro da loja; de dentro: para fora)
local function openDoor(door: Door, from: Vector3?)
	if door.open then
		return
	end
	local inside = from ~= nil and (from - door.center.Position):Dot(door.out) < 0
	door.open = true
	door.openedAt = os.clock()
	setSolid(door, false)
	setPrompt(door)
	swing(door, if inside then -1 else 1)
end

local function closeDoor(door: Door)
	if not door.open then
		return
	end
	door.open = false
	setPrompt(door)
	swing(door, 0)
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

---------------------------------------------------------------------
-- Consultas e ações
---------------------------------------------------------------------

function ShopDoors.Toggle(shopId: string, from: Vector3?)
	local door = doors[shopId]
	if not door then
		return
	end
	if door.open then
		closeDoor(door)
	else
		openDoor(door, from)
	end
end

function ShopDoors.IsOpen(shopId: string): boolean
	local door = doors[shopId]
	return door ~= nil and door.open
end

function ShopDoors.PushFor(shopId: string, from: Vector3?): number
	local door = doors[shopId]
	if not door or door.open then
		return 0
	end
	openDoor(door, from)
	return Config.ShopDoors.PushDelay
end

function ShopDoors.Blocks(shopId: string, from: Vector3, to: Vector3): boolean
	local door = doors[shopId]
	if not door or door.open then
		return false
	end
	local c = door.center.Position
	if flat(from - c).Magnitude > door.reach then
		return false
	end
	return ((from - c):Dot(door.out) > 0) ~= ((to - c):Dot(door.out) > 0)
end

-- a loja medida da porta: a pasta Rooms, de parede a parede (sem ela, não tem fim)
local function measure(shop: Model, door: Door)
	local rooms = shop:FindFirstChild("Rooms")
	for _, p in if rooms then rooms:GetChildren() else {} do
		if p:IsA("BasePart") then
			local d, h = flat(p.Position - door.center.Position), p.Size / 2
			door.wide = math.max(door.wide, math.abs(d:Dot(door.across)) + math.abs(door.across.X) * h.X + math.abs(door.across.Z) * h.Z)
			door.deep = math.max(door.deep, -d:Dot(door.out) + math.abs(door.out.X) * h.X + math.abs(door.out.Z) * h.Z)
		end
	end
	if door.deep == 0 then
		door.wide, door.deep = math.huge, math.huge
	end
end

function ShopDoors.Way(from: Vector3, to: Vector3, rush: boolean?): Vector3
	for _, door in doors do
		local c = door.center.Position
		if math.abs(from.Y - c.Y) > GAP.High then
			continue -- noutro andar (o telhado, o esgoto)
		end
		local goal = flat(to - c):Dot(door.out)
		if goal < 0 and (-goal > door.deep or math.abs(flat(to - c):Dot(door.across)) > door.wide) then
			continue -- vai para trás do prédio, e não para dentro dele: a porta não leva lá
		end
		local side = math.sign(goal) -- o lado para onde ele vai
		local passed = flat(from - c):Dot(door.out) * side -- quanto já passou da linha da porta (negativo: ainda não chegou)
		local along = flat(from - c):Dot(door.across)
		if passed > -GAP.Deep and passed < GAP.Clear and math.abs(goal) > GAP.Clear and math.abs(along) < door.half + GAP.Side then
			local room = math.max(door.half - GAP.Body, 0)
			local share = if passed < 0 then -passed / (math.abs(goal) - passed) else 0 -- quanto do caminho falta até a linha da porta
			if rush and math.abs(along + (flat(to - c):Dot(door.across) - along) * share) <= room then
				continue
			end
			local at: Vector3? = nil
			if math.abs(along) <= room then
				at = c + door.across * along + door.out * side * (GAP.Clear + 1.5) -- em frente
			elseif passed < 0 then
				local x = math.max(room - GAP.In, 0)
				at = c + door.across * math.clamp(along, -x, x) - door.out * side * GAP.Clear -- primeiro para a frente do vão
			end
			if at then
				return Vector3.new(at.X, to.Y, at.Z)
			end
		end
	end
	return to
end

-- os jogadores de verdade, com o passo do tutorial (atributo Tutorial)
local function people(): { Person }
	local list = {}
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root then
			local step = player:GetAttribute("Tutorial")
			table.insert(list, { position = root.Position, tutorial = if type(step) == "number" then step else nil })
		end
	end
	return list
end

function ShopDoors.Step(now: number, list: { Person }?)
	local here = list or people()
	local radius = Config.ShopDoors.AutoCloseRadius
	for _, door in doors do
		local c = door.center.Position
		if door.open then
			for _, p in here do
				if (p.position - c).Magnitude <= radius then
					door.nearAt = math.max(door.nearAt, now)
					break
				end
			end
			if now - math.max(door.openedAt, door.nearAt) >= Config.ShopDoors.AutoClose then
				closeDoor(door)
			end
		elseif door.id == Config.Tutorial.TargetShop then
			for _, p in here do
				if p.tutorial ~= nil and p.tutorial <= TUTORIAL_LAST and (p.position - c).Magnitude <= Config.ShopDoors.TutorialReach then
					openDoor(door, p.position)
					break
				end
			end
		end
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

local function setup(shop: Model)
	local id = shop:GetAttribute("ShopId")
	local model = shop:FindFirstChild("FrontDoor")
	if type(id) ~= "string" or not model then
		return
	end
	local center = model:FindFirstChild("Center")
	if not (center and center:IsA("BasePart")) then
		warn("[ShopDoors] " .. id .. ": FrontDoor sem Center")
		return
	end
	local prompt = center:FindFirstChild("DoorPrompt")
	local out = flat(center.CFrame.LookVector).Unit
	local value = Instance.new("NumberValue")
	value.Name = "Open"
	local door: Door = {
		id = id,
		center = center,
		out = out,
		across = Vector3.new(-out.Z, 0, out.X),
		half = 0,
		wide = 0,
		deep = 0,
		reach = if prompt and prompt:IsA("ProximityPrompt") then prompt.MaxActivationDistance else 8,
		prompt = if prompt and prompt:IsA("ProximityPrompt") then prompt else nil,
		leaves = {},
		value = value,
		open = false,
		tween = nil,
		openedAt = 0,
		nearAt = 0,
	}
	measure(shop, door)
	for _, name in LEAVES do
		local leafModel = model:FindFirstChild(name)
		local hinge = leafModel and leafModel:FindFirstChild("Hinge")
		local panel = leafModel and leafModel:FindFirstChild("Panel")
		if leafModel and leafModel:IsA("Model") and hinge and hinge:IsA("BasePart") and panel and panel:IsA("BasePart") then
			-- girar +a no Y leva o vetor (x, z) da dobradiça até a folha para (z, -x): é para dentro se anda contra `out`
			local tip = flat(panel.Position - hinge.Position)
			local turn = -tip.Z * out.X + tip.X * out.Z
			leafModel.WorldPivot = hinge.CFrame
			door.half = math.max(door.half, math.abs(flat(hinge.Position - center.Position):Dot(door.across)))
			table.insert(door.leaves, {
				model = leafModel,
				hinge = hinge.CFrame,
				current = hinge.CFrame,
				inward = if turn > 0 then 1 else -1,
				offsets = setmetatable({}, { __mode = "k" }) :: any,
				panel = panel,
			})
		else
			warn("[ShopDoors] " .. id .. ": folha " .. name .. " incompleta")
		end
	end
	value.Changed:Connect(function(open: number)
		for _, leaf in door.leaves do
			pose(leaf, open)
		end
	end)
	value.Parent = model
	doors[id] = door
	if door.prompt then
		door.prompt.Triggered:Connect(function(player: Player)
			local root = rootOf(player)
			-- o toque pode vir de longe (cliente modificado)
			if not root or (root.Position - center.Position).Magnitude > door.reach + Config.Robbery.DistanceSlack then
				return
			end
			if Registry.RateLimit and not Registry.RateLimit.Allow(player, "ShopDoor", RATE) then
				return
			end
			ShopDoors.Toggle(id, root.Position)
		end)
	end
end

function ShopDoors.Init()
	local folder = Workspace:FindFirstChild("Shops")
	if not folder then
		warn("[ShopDoors] Workspace.Shops não existe")
		return
	end
	for _, child in folder:GetChildren() do
		if child:IsA("Model") then
			local ok, err = pcall(setup, child)
			if not ok then
				warn("[ShopDoors] " .. child.Name .. " falhou:", err)
			end
		end
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(ShopDoors.Step, os.clock())
			if not ok then
				warn("[ShopDoors] erro no laço:", err)
			end
		end
	end)
end

return ShopDoors
