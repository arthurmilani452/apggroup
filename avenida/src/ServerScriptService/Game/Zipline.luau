--[[
	Zipline: a tirolesa (Task 28, spec A.9 item 4), do topo do morro do Bairro até a areia seca da Praia.
	- O gerador (world.build_zipline; medidas em builder/zipline.py) põe o Model Tirolesa (atributo Zipline = true) com as
	  peças fantasmas Start (a roldana no começo, em cima de quem está no deck), Stop (onde a roldana para), Landing (o pé na
	  areia) e Launch, com o ZiplinePrompt ("Descer", apertar E). Init liga o prompt de cada Tirolesa (a distância de verdade
	  e o RateLimit, como no ShopDoors).
	- Ride(player, line) confere quem pode descer (ZiplineRules.Refuse: vivo, não descendo, fora do intervalo Cooldown, não
	  tonto, sem malote, perto do Launch) e prende o personagem, pelo servidor: o servidor fica dono da física dele
	  (SetNetworkOwner(nil): o cliente não solta nem empurra), o Humanoid em PlatformStand (não anda nem pula), um
	  AlignPosition (OneAttachment, rígido) leva a raiz pelo cabo em Config.Zipline.Time s (ZiplineRules.RootAt, a cada
	  Heartbeat), um AlignOrientation mantém o boneco em pé olhando o cabo e a roldana (peça sem colisão soldada na raiz) vai
	  no cabo. No fim cai na areia e é solto ali (PivotTo de pé no Landing: chega mesmo sem física) e a física volta para o
	  jogador.
	- Solta e limpa tudo (o AlignPosition, o AlignOrientation, o anexo, a roldana, o PlatformStand, o atributo Zipline e a
	  física) quando acaba, quando o personagem morre ou some, quando fica tonto (o Combat desce até o chão embaixo do cabo e
	  ancora) e quando o jogador sai (OnPlayerRemoving). Outra descida no meio desta, ou antes de Cooldown s do fim, é recusada.
	- Malote: quem carrega não desce (aviso ZIPLINE_CARRYING: não vira fuga) e quem está descendo não pega (o Carry.Give recusa
	  com ZIPLINE_RIDING; todo malote passa pelo Give), então nenhum malote anda no cabo. O cabo inteiro fica a 40 studs ou
	  mais de toda base e loja (pytest) e ninguém sai no meio do caminho, então a tirolesa não leva para dentro de uma.
	O "jogador" pode ser uma tabela com Character e UserId (os testes do game_check): só um Player de verdade recebe aviso e a
	física de volta (o resto volta para o automático).
	  Zipline.Ride(player, line): (boolean, string?)   line: o Model Tirolesa (ou uma peça dentro dele); o motivo da recusa
	                                                   é o do ZiplineRules.Refuse ou "line" (não é uma tirolesa)
	  Zipline.IsRiding(player): boolean
	  Zipline.Stop(player)                             solta agora, onde estiver (sem cair na areia)
	  Zipline.OnPlayerRemoving(player)                 o Main chama quando o jogador sai
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local ZiplineRules = require(ReplicatedStorage.Shared.ZiplineRules)
local Registry = require(script.Parent.Registry)

local Zipline = {}

local HANDLE_COLOR = Color3.fromRGB(255, 204, 40)

type Line = {
	model: Model,
	launch: BasePart,
	reach: number,
	look: Vector3, -- o rumo do cabo no chão (de onde se sai para onde se cai)
	path: { Start: Vector3, Stop: Vector3, Landing: Vector3, Hang: number, Time: number, Drop: number, Ease: number },
}

type Ride = {
	player: any,
	character: Model,
	root: BasePart,
	humanoid: Humanoid,
	line: Line,
	started: number,
	stand: number,
	attach: Attachment,
	align: AlignPosition,
	turn: AlignOrientation,
	handle: BasePart,
	conns: { RBXScriptConnection },
}

local lines: { [Model]: Line } = {}
local rides: { [any]: Ride } = {}
local lastEnd: { [any]: number } = {}
local hooked: { [Instance]: boolean } = {}
local stepping: RBXScriptConnection? = nil

local function isPlayer(player: any): boolean
	return typeof(player) == "Instance" and player:IsA("Player")
end

local function notify(player: any, key: string)
	if isPlayer(player) and player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, nil, "bad")
	end
end

local function ghostPosition(model: Model, name: string): Vector3?
	local part = model:FindFirstChild(name)
	return if part and part:IsA("BasePart") then part.Position else nil
end

-- lê os pontos da tirolesa (uma vez por Model)
local function read(model: Model): Line?
	local cached = lines[model]
	if cached then
		return cached
	end
	local start, stop, landing = ghostPosition(model, "Start"), ghostPosition(model, "Stop"), ghostPosition(model, "Landing")
	local launch = model:FindFirstChild("Launch")
	if not (start and stop and landing and launch and launch:IsA("BasePart")) then
		return nil
	end
	local prompt = launch:FindFirstChildWhichIsA("ProximityPrompt")
	local flat = Vector3.new(stop.X - start.X, 0, stop.Z - start.Z)
	local C = Config.Zipline
	local line: Line = {
		model = model,
		launch = launch,
		reach = (if prompt then prompt.MaxActivationDistance else 8) + Config.Robbery.DistanceSlack,
		look = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.new(0, 0, -1),
		path = { Start = start, Stop = stop, Landing = landing, Hang = C.Hang, Time = C.Time, Drop = C.Drop, Ease = C.Ease },
	}
	lines[model] = line
	return line
end

-- a Tirolesa de `target` (o Model ou uma peça dentro dele)
local function lineOf(target: any): Line?
	if typeof(target) ~= "Instance" then
		return nil
	end
	local node: Instance? = target
	while node and node ~= Workspace do
		if node:IsA("Model") and node:GetAttribute("Zipline") == true then
			return read(node)
		end
		node = node.Parent
	end
	return nil
end

-- da raiz ao pé, pelas peças do corpo (R15 ou R6), como o Combat.settleOnGround
local function standing(character: Model, root: BasePart): number
	local lowest = root.Position.Y - root.Size.Y / 2
	for _, part in character:GetChildren() do
		if part:IsA("BasePart") then
			local cf, size = part.CFrame, part.Size
			local half = (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z) / 2
			lowest = math.min(lowest, part.Position.Y - half)
		end
	end
	return root.Position.Y - lowest
end

local function rootAt(ride: Ride, elapsed: number): Vector3
	local x, y, z = ZiplineRules.RootAt(ride.line.path, elapsed, ride.stand)
	return Vector3.new(x, y, z)
end

-- devolve a física ao jogador (ou ao automático); com a raiz ancorada (tonto: o Combat ancorou), quando ela soltar
local function giveBack(root: BasePart, player: any)
	local function give(): boolean
		if not root:IsDescendantOf(Workspace) then
			return true
		end
		if root.Anchored then
			return false
		end
		local ok = pcall(function()
			if isPlayer(player) and player.Parent then
				root:SetNetworkOwner(player)
			else
				root:SetNetworkOwnershipAuto()
			end
		end)
		return ok
	end
	if give() then
		return
	end
	local conns: { RBXScriptConnection } = {}
	local function done()
		for _, c in conns do
			c:Disconnect()
		end
	end
	table.insert(conns, root:GetPropertyChangedSignal("Anchored"):Connect(function()
		if give() then
			done()
		end
	end))
	table.insert(conns, root.AncestryChanged:Connect(function()
		if not root:IsDescendantOf(Workspace) then
			done()
		end
	end))
end

local function finish(player: any, landed: boolean)
	local ride = rides[player]
	if not ride then
		return
	end
	rides[player] = nil -- primeiro: um segundo fim no mesmo instante não acha nada
	for _, c in ride.conns do
		c:Disconnect()
	end
	for _, inst in { ride.align :: Instance, ride.turn, ride.attach, ride.handle } do
		inst:Destroy()
	end
	if ride.humanoid.Parent then
		ride.humanoid.PlatformStand = false
	end
	ride.character:SetAttribute("Zipline", nil)
	local root = ride.root
	if landed and root:IsDescendantOf(Workspace) and not root.Anchored then
		-- de pé na areia, olhando para longe do morro (chega mesmo sem física: o PivotTo põe ali)
		local at = rootAt(ride, ride.line.path.Time)
		root.AssemblyLinearVelocity = Vector3.zero
		root.AssemblyAngularVelocity = Vector3.zero
		ride.character:PivotTo(CFrame.lookAt(at, at + ride.line.look))
	end
	giveBack(root, player)
	lastEnd[player] = os.clock()
	if next(rides) == nil and stepping then
		stepping:Disconnect()
		stepping = nil
	end
end

local function step()
	local now = os.clock()
	local list = {}
	for player, ride in rides do
		table.insert(list, { player, ride })
	end
	for _, entry in list do
		local player, ride = entry[1], entry[2]
		if rides[player] ~= ride then
			continue
		end
		local character = ride.character
		local gone = not (character:IsDescendantOf(Workspace) and ride.root:IsDescendantOf(Workspace)) or ride.humanoid.Health <= 0
		if gone or character:GetAttribute("Knocked") == true then
			-- morreu ou sumiu: só limpa; tonto: o Combat já desceu até o chão embaixo do cabo e ancorou
			finish(player, false)
		elseif now - ride.started >= ride.line.path.Time then
			finish(player, true)
		else
			ride.align.Position = rootAt(ride, now - ride.started)
		end
	end
end

local function attach(player: any, character: Model, root: BasePart, humanoid: Humanoid, line: Line)
	local C = Config.Zipline
	local ride = {
		player = player,
		character = character,
		root = root,
		humanoid = humanoid,
		line = line,
		started = os.clock(),
		stand = standing(character, root),
		conns = {},
	} :: Ride
	local first = rootAt(ride, 0)
	local a = Instance.new("Attachment")
	a.Name = "ZiplineAttach"
	a.Parent = root
	local align = Instance.new("AlignPosition")
	align.Name = "ZiplineAlign"
	align.Mode = Enum.PositionAlignmentMode.OneAttachment
	align.Attachment0 = a
	align.RigidityEnabled = true
	align.Position = first
	align.Parent = root
	local turn = Instance.new("AlignOrientation")
	turn.Name = "ZiplineTurn"
	turn.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turn.Attachment0 = a
	turn.RigidityEnabled = true
	turn.CFrame = CFrame.lookAt(Vector3.zero, line.look)
	turn.Parent = root
	-- a roldana: no cabo, em cima da cabeça, soldada na raiz (sem colisão, sem peso)
	local handle = Instance.new("Part")
	handle.Name = "ZiplineHandle"
	handle.Shape = Enum.PartType.Cylinder
	handle.Size = Vector3.new(0.5, 0.9, 0.9)
	handle.Color = HANDLE_COLOR
	handle.Material = Enum.Material.Metal
	handle.CanCollide = false
	handle.CanTouch = false
	handle.CanQuery = false
	handle.Massless = true
	handle.CastShadow = false
	-- no frame da raiz (a solda guarda esse lugar): Hang acima, o eixo do cilindro para a frente (o AlignOrientation vira a
	-- raiz para o cabo e a roldana vai junto)
	handle.CFrame = root.CFrame * CFrame.new(0, C.Hang, 0) * CFrame.Angles(0, math.rad(90), 0)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = handle
	weld.Parent = handle
	handle.Parent = character
	ride.attach, ride.align, ride.turn, ride.handle = a, align, turn, handle
	humanoid.PlatformStand = true
	pcall(function()
		root:SetNetworkOwner(nil) -- o servidor leva: o cliente não solta o AlignPosition nem empurra o boneco
	end)
	character:SetAttribute("Zipline", true)
	table.insert(ride.conns, humanoid.Died:Connect(function()
		finish(player, false)
	end))
	table.insert(ride.conns, character.AncestryChanged:Connect(function()
		if not character:IsDescendantOf(Workspace) then
			finish(player, false)
		end
	end))
	rides[player] = ride
	if not stepping then
		stepping = RunService.Heartbeat:Connect(step)
	end
end

function Zipline.IsRiding(player: any): boolean
	return rides[player] ~= nil
end

function Zipline.Ride(player: any, target: any): (boolean, string?)
	local line = lineOf(target)
	if not line or (Registry.Race and Registry.Race.IsRacing(player)) then
		return false, "line" -- não é uma tirolesa, ou a pessoa está na corrida da avenida
	end
	local character = if player then player.Character else nil
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local alive = character ~= nil
		and character:IsDescendantOf(Workspace)
		and root ~= nil
		and root:IsA("BasePart")
		and not root.Anchored
		and humanoid ~= nil
		and humanoid.Health > 0
	local last = lastEnd[player]
	local carrying = (Registry.Carry ~= nil and Registry.Carry.IsCarrying(player) == true)
		or (character ~= nil and (tonumber(character:GetAttribute("Carrying")) or 0) > 0)
	local why = ZiplineRules.Refuse({
		Alive = alive,
		Riding = rides[player] ~= nil,
		Since = if last then os.clock() - last else math.huge,
		Knocked = character ~= nil and character:GetAttribute("Knocked") == true,
		Carrying = carrying,
		Distance = if alive then ((root :: BasePart).Position - line.launch.Position).Magnitude else math.huge,
		Reach = line.reach,
	}, Config.Zipline.Cooldown)
	if why == "carrying" then
		notify(player, "ZIPLINE_CARRYING")
	elseif why == "knocked" then
		notify(player, "ZIPLINE_KNOCKED")
	end
	if why then
		return false, why
	end
	attach(player, character :: Model, root :: BasePart, humanoid :: Humanoid, line)
	return true, nil
end

function Zipline.Stop(player: any)
	finish(player, false)
end

function Zipline.OnPlayerRemoving(player: any)
	finish(player, false)
	lastEnd[player] = nil
end

local function hook(model: Instance)
	if not (model:IsA("Model") and model:GetAttribute("Zipline") == true) or hooked[model] then
		return
	end
	local line = read(model)
	if not line then
		warn("[Zipline] " .. model:GetFullName() .. ": sem Start, Stop, Landing ou Launch")
		return
	end
	hooked[model] = true
	local prompt = line.launch:FindFirstChildWhichIsA("ProximityPrompt")
	if prompt then
		prompt.Triggered:Connect(function(player: Player)
			if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Zipline", Config.Zipline.Rate) then
				return
			end
			Zipline.Ride(player, model)
		end)
	end
end

function Zipline.Init()
	for _, d in Workspace:GetDescendants() do
		hook(d)
	end
	Workspace.DescendantAdded:Connect(hook)
end

return Zipline
