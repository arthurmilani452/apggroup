--[[
	Wheel (servidor): a Roda das Frutas, a roda-gigante da Praia em que dá para subir. As contas do giro, da fila e do voo são do Shared/WheelRides
	(as telas usam as mesmas) e os números, de Config.Wheel; a roda e as peças fantasma (Hub, Board, Leave) vêm do builder/fruit_wheel.py.
	- SUBIR: o prompt do deck põe a pessoa na fila (grátis). A roda para com uma cabine livre embaixo, e ela senta: o corpo fica ancorado e o
	  servidor diz onde está a cada C.PlaceEvery s; entre um aviso e outro, cada tela leva o corpo junto com a cabine, pela mesma conta. Com malote ou
	  com a polícia atrás ninguém sobe, e quem está nela não pega malote, não leva golpe, não bate e não é procurado (Carry, Combat, Escape, Race).
	- PULA!: do alto (WheelRides.CanJump). O corpo fica solto e é da tela de quem pulou, que o leva de guarda-sol; aqui, a cada C.CheckEvery s, a
	  conferência: longe demais do lugar onde pulou volta para o deck; alto demais ou tempo demais acaba o voo; no chão, na água ou num telhado, pousou.
	- NINGUÉM FICA PRESO: quem morre, some, fica tonto, sai do jogo ou é levado por outra parte do jogo solta a cabine no passo seguinte, e ela serve
	  ao próximo. Se o passo quebrar, todos voltam para o chão e a roda recomeça (Reset). Nada disto vai para o save.
	O que as telas leem: no modelo FruitWheel, o atributo Plan (WheelRides.Read). No boneco, Wheel (a cabine, de 1 a 12), WheelIn e WheelOut (a hora em
	que sentou e em que levantou) e Parasol (a hora em que pulou, até pousar).
	  Wheel.Make(deps)          quem está na fila, na cabine e no ar, sem peça nenhuma (tests/wheel_server_spec.luau)
	  Wheel.Ask(player), Wheel.Jump(player)   o que o prompt e o PULA! pedem (a conferência ao vivo chama daqui)
	  Wheel.IsRiding(player)    sentado, descendo o degrau ou no ar
	  Wheel.OnPlayerRemoving(player)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local WheelRides = require(ReplicatedStorage.Shared.WheelRides)
local Registry = require(script.Parent.Registry)

local C = Config.Wheel

local Wheel = {}

export type Body = {
	Alive: boolean, -- de pé, com o mesmo corpo com que sentou
	Busy: boolean, -- na mão de outra parte do jogo: escondido, na tirolesa, na corrida
	Knocked: boolean,
	Moved: boolean, -- alguém o tirou da cabine
	Carrying: boolean,
	Chased: boolean,
	Invading: boolean,
	Far: number, -- até o lugar de esperar, no deck
	X: number,
	Y: number,
	Z: number,
}
type Deps = {
	Now: () -> number, -- a hora do servidor, a mesma em todas as telas
	Pods: number,
	Reach: number, -- até onde do deck o pedido vale
	Floor: number, -- a altura da areia
	Body: (any) -> Body?,
	Grounded: (any) -> boolean, -- chão, água ou telhado logo abaixo do pé?
	Publish: (string) -> (),
	Sit: (any, number, number) -> (), -- (quem, cabine, hora)
	Place: (any, number, number) -> (), -- (quem, cabine, ângulo da roda)
	Stand: (any, number) -> (), -- começou a descer o degrau
	Free: (any) -> (), -- de pé no deck, solto
	Fly: (any, number, number, number) -> (number, number, number), -- (quem, cabine, ângulo, hora) -> de onde pulou
	Land: (any, boolean) -> (), -- acabou o voo; true = de volta ao deck
	Drop: (any) -> (), -- solto onde estiver
	Notify: (any, string, string) -> (),
}
type Flight = { From: number, X: number, Y: number, Z: number, Next: number }

-- o aviso de cada recusa: um só para o malote e a polícia; as outras quem pediu já vê sozinho
local NOTES = { carrying = "WHEEL_NOT_NOW", chased = "WHEEL_NOT_NOW", full = "WHEEL_FULL", waiting = "WHEEL_COMING" }
local LOST = { carrying = "WHEEL_NOT_NOW", chased = "WHEEL_NOT_NOW", far = "WHEEL_LOST" }

---------------------------------------------------------------------
-- Quem está na fila, na cabine e no ar
---------------------------------------------------------------------

function Wheel.Make(deps: Deps)
	local system = {}
	local ring = WheelRides.New(deps.Now(), deps.Pods)
	local published: any = nil
	local seated: { [any]: number } = {} -- na cabine -> quando sentou
	local leaving: { [any]: number } = {} -- descendo o degrau -> quando pisa no deck
	local flights: { [any]: Flight } = {}
	local ended: { [any]: number } = {} -- quando acabou a última volta de cada um
	local nextPlace = 0

	function system.IsRiding(player: any): boolean
		return seated[player] ~= nil or leaving[player] ~= nil or flights[player] ~= nil
	end

	local function riders(): { any }
		local list = {}
		for _, set in { seated, leaving, flights } :: { { [any]: any } } do
			for player in set do
				table.insert(list, player)
			end
		end
		return list
	end

	-- waited = já estava na fila: só importa se ainda dá para sentar
	local function refusal(player: any, waited: boolean): string?
		local body = deps.Body(player)
		if not body then
			return "character"
		end
		local last = ended[player]
		return WheelRides.Refuse({
			Alive = body.Alive and not body.Busy,
			Riding = system.IsRiding(player),
			Since = if last and not waited then deps.Now() - last else math.huge,
			Knocked = body.Knocked,
			Carrying = body.Carrying,
			Chased = body.Chased,
			Invading = body.Invading,
			Distance = body.Far,
			Reach = deps.Reach,
		}, C.Cooldown)
	end

	local function clear(player: any): boolean
		local was = system.IsRiding(player)
		WheelRides.Leave(ring, player)
		seated[player], leaving[player], flights[player] = nil, nil, nil
		if was then
			ended[player] = deps.Now()
		end
		return was
	end

	function system.Ask(player: any): (boolean, string?)
		local why = refusal(player, false) or WheelRides.Ask(ring, player)
		if why and NOTES[why] then
			deps.Notify(player, NOTES[why], if why == "waiting" then "info" else "bad")
		end
		if why then
			return false, why
		end
		deps.Notify(player, "WHEEL_COMING", "info")
		return true, nil
	end

	function system.Jump(player: any): boolean
		local now, body = deps.Now(), deps.Body(player)
		if not (body and body.Alive and not body.Knocked) or not WheelRides.CanJump(ring, player, now, C) then
			return false
		end
		local pod = WheelRides.Leave(ring, player) :: number
		local angle = WheelRides.Turn(ring.Plan, now, C)
		seated[player] = nil
		local x, y, z = deps.Fly(player, pod, angle, now)
		flights[player] = { From = now, X = x, Y = y, Z = z, Next = now + C.CheckEvery }
		return true
	end

	-- saiu do jogo, ou outra parte do jogo precisa dele: solto onde estiver
	function system.Forget(player: any)
		if clear(player) then
			deps.Drop(player)
		end
		ended[player] = nil
	end

	local function stepFlight(player: any, flight: Flight, now: number)
		local body = deps.Body(player)
		if now < flight.Next or not body then
			return
		end
		flight.Next = now + C.CheckEvery
		local distance = math.sqrt((body.X - flight.X) ^ 2 + (body.Z - flight.Z) ^ 2)
		local why = WheelRides.Astray(now - flight.From, distance, body.Y - flight.Y, flight.Y - deps.Floor, C)
		if why or (now - flight.From > C.HopTime and deps.Grounded(player)) then
			clear(player)
			deps.Land(player, why == "far")
		end
	end

	function system.Step()
		local now = deps.Now()
		for _, player in riders() do
			local body = deps.Body(player)
			if not body or not body.Alive or body.Knocked or (body.Moved and not flights[player]) then
				clear(player)
				deps.Drop(player)
			end
		end
		for _, event in
			WheelRides.Step(ring, now, C, function(player: any): boolean
				local why = refusal(player, true)
				if why and LOST[why] then
					deps.Notify(player, LOST[why], "bad")
				end
				return why == nil
			end)
		do
			if event.Kind == "Seat" then
				seated[event.Id] = now
				deps.Sit(event.Id, event.Pod :: number, now)
			elseif event.Kind == "Out" then
				seated[event.Id], leaving[event.Id] = nil, now + C.HopTime
				deps.Stand(event.Id, now)
			end
		end
		if ring.Plan ~= published then
			published = ring.Plan
			deps.Publish(WheelRides.Write(ring.Plan))
		end
		if now >= nextPlace then
			nextPlace = now + C.PlaceEvery
			local angle = WheelRides.Turn(ring.Plan, now, C)
			for player, since in seated do
				if now >= since + C.HopTime then
					deps.Place(player, ring.Riders[player].Pod, angle)
				end
			end
		end
		for player, at in table.clone(leaving) do
			if now >= at then
				clear(player)
				deps.Free(player)
			end
		end
		for player, flight in table.clone(flights) do
			stepFlight(player, flight, now)
		end
	end

	-- o passo quebrou: todos no chão, e a roda recomeça de onde está
	function system.Reset()
		local now = deps.Now()
		local angle = WheelRides.Turn(ring.Plan, now, C)
		local flying, all = table.clone(flights), riders()
		for _, player in all do
			clear(player)
		end
		ring = WheelRides.New(now, deps.Pods)
		ring.Plan.From = angle % 360
		for _, player in all do
			local ok, err = pcall(if flying[player] then deps.Land else deps.Free, player, false)
			if not ok then
				warn("[Wheel] não deu para soltar alguém:", err)
			end
		end
	end

	return system
end

---------------------------------------------------------------------
-- A roda e os corpos de verdade
---------------------------------------------------------------------

local AWAY = 12 -- studs: mais longe que isto de onde o servidor o pôs, outra parte do jogo o levou

type Place = { model: Model, hub: CFrame, board: Vector3, leave: CFrame, seat: Vector3, radius: number, pods: number, floor: number }
type Ride = { character: Model, root: BasePart, stand: number, at: Vector3, flying: boolean }

local system: any = nil
local rides: { [any]: Ride } = {}

local function isPlayer(player: any): boolean
	return typeof(player) == "Instance" and player:IsA("Player") -- a conferência usa jogadores falsos (tabelas)
end

local function partsOf(player: any): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and character:IsDescendantOf(workspace) and root and root:IsA("BasePart") and humanoid then
		return character, root, humanoid
	end
	return nil, nil, nil
end

-- dentro da base (ou do salão) de outra pessoa?
local function invading(player: any): boolean
	local plots = Registry.Plots
	local own = plots and plots.Of(player)
	for _, plot in if plots then plots.Models() else {} do
		if plot ~= own and plots.OwnerOf(plot) and plots.IsInside(player, plot) then
			return true
		end
	end
	return false
end

local function bodyOf(place: Place, player: any): Body?
	local character, root, humanoid = partsOf(player)
	if not (character and root and humanoid) then
		return nil
	end
	local ride, at = rides[player], root.Position
	local carry, escape, zipline, race = Registry.Carry, Registry.Escape, Registry.Zipline, Registry.Race
	return {
		Alive = humanoid.Health > 0 and (ride == nil or ride.root == root),
		Busy = (ride == nil and root.Anchored)
			or (escape ~= nil and escape.IsHidden(player))
			or (zipline ~= nil and zipline.IsRiding(player))
			or (race ~= nil and race.IsRacing(player)),
		Knocked = character:GetAttribute("Knocked") == true,
		Moved = ride ~= nil and (at - ride.at).Magnitude > AWAY,
		Carrying = (carry ~= nil and carry.IsCarrying(player) == true) or (tonumber(character:GetAttribute("Carrying")) or 0) > 0,
		Chased = isPlayer(player) and player:GetAttribute("Chased") == true,
		Invading = ride == nil and invading(player),
		Far = (at - place.board).Magnitude,
		X = at.X,
		Y = at.Y,
		Z = at.Z,
	}
end

local function grounded(player: any): boolean
	local ride = rides[player]
	if not ride then
		return false
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { ride.character }
	params.RespectCanCollide = true
	params.IgnoreWater = false -- na água também acaba: ele sai nadando
	return workspace:Raycast(ride.root.Position, Vector3.new(0, -ride.stand - C.Fly.Skin, 0), params) ~= nil
end

local function mark(character: Model, name: string, value: any)
	character:SetAttribute(name, value)
end

-- quem leva o corpo é o servidor (ancorado) ou a tela do dono dele (solto)
local function giveBack(player: any, root: BasePart)
	root.Anchored = false
	pcall(function()
		if isPlayer(player) and player.Parent then
			root:SetNetworkOwner(player)
		else
			root:SetNetworkOwnershipAuto()
		end
	end)
end

local function move(player: any, ride: Ride, to: CFrame)
	local from = ride.root.Position
	ride.root.CFrame = to
	ride.root.AssemblyLinearVelocity, ride.root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
	ride.at = to.Position
	if Registry.Carry and Registry.Carry.Shift then
		local ok, err = pcall(Registry.Carry.Shift, player, to.Position - from) -- quem mexeu nele foi o jogo
		if not ok then
			warn("[Wheel] Carry.Shift falhou:", err) -- e a volta segue: quem está nela ainda tem de sair
		end
	end
end

local function seatAt(place: Place, pod: number, angle: number, root: BasePart): CFrame
	local x, y, z = WheelRides.Seat(angle, pod, place.pods, place.radius, place.seat, root.Size.Y)
	return place.hub * CFrame.new(x, y, z)
end

-- acaba a volta para este corpo e devolve o que se sabia dele
local function takeRide(player: any): Ride?
	local ride = rides[player]
	rides[player] = nil
	if ride then
		for _, name in { "Wheel", "WheelIn", "WheelOut", "Parasol" } do
			mark(ride.character, name, nil)
		end
	end
	return if ride and ride.root:IsDescendantOf(workspace) then ride else nil
end

local function toDeck(place: Place, player: any)
	local ride = takeRide(player)
	if ride then
		move(player, ride, place.leave * CFrame.new(0, ride.stand, 0))
		giveBack(player, ride.root)
	end
end

local function readPlace(model: Model): Place?
	local function ghost(name: string): BasePart?
		local part = model:FindFirstChild(name)
		return if part and part:IsA("BasePart") then part else nil
	end
	local hub, board, leave = ghost("Hub"), ghost("Board"), ghost("Leave")
	local seat, radius, pods = model:GetAttribute("Seat"), model:GetAttribute("Radius"), model:GetAttribute("Pods")
	if not (hub and board and leave) or typeof(seat) ~= "Vector3" or type(radius) ~= "number" or type(pods) ~= "number" then
		return nil
	end
	local drop = CFrame.new(0, -C.GhostUp, 0) -- as peças fantasma ficam na altura do peito
	return {
		model = model,
		hub = hub.CFrame,
		board = board.Position,
		leave = leave.CFrame * drop,
		seat = seat,
		radius = radius,
		pods = pods,
		floor = (leave.CFrame * drop).Position.Y,
	}
end

-- liga uma roda do mapa: o prompt e as peças dela; nil = falta alguma
local function open(model: Model): any
	local place = readPlace(model)
	if not place then
		warn("[Wheel] " .. model:GetFullName() .. ": sem Hub, Board, Leave ou os atributos da roda")
		return nil
	end
	local prompt = model:FindFirstChildWhichIsA("ProximityPrompt", true)
	local it = Wheel.Make({
		Now = function()
			return workspace:GetServerTimeNow()
		end,
		Pods = place.pods,
		Reach = (if prompt then prompt.MaxActivationDistance else 8) + C.Slack,
		Floor = place.floor,
		Body = function(player)
			return bodyOf(place, player)
		end,
		Grounded = grounded,
		Publish = function(text)
			model:SetAttribute("Plan", text)
		end,
		Sit = function(player, pod, now)
			local character, root, humanoid = partsOf(player)
			if not (character and root and humanoid) then
				return
			end
			if Registry.Escape then
				local ok, err = pcall(Registry.Escape.Settle, player) -- desce do skate e larga o que estava segurando
				if not ok then
					warn("[Wheel] Escape.Settle falhou:", err)
				end
			end
			humanoid.Sit = false
			humanoid:UnequipTools()
			root.AssemblyLinearVelocity, root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
			root.Anchored = true
			local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight
			rides[player] = { character = character, root = root, stand = legs + root.Size.Y / 2, at = root.Position, flying = false }
			mark(character, "WheelIn", now)
			mark(character, "Wheel", pod)
		end,
		Place = function(player, pod, angle)
			local ride = rides[player]
			if ride then
				move(player, ride, seatAt(place, pod, angle, ride.root))
			end
		end,
		Stand = function(player, now)
			local ride = rides[player]
			if ride then
				mark(ride.character, "WheelOut", now)
			end
		end,
		Free = function(player)
			toDeck(place, player)
		end,
		Fly = function(player, pod, angle, now)
			local ride = rides[player]
			move(player, ride, seatAt(place, pod, angle, ride.root))
			for _, name in { "Wheel", "WheelIn" } do
				mark(ride.character, name, nil)
			end
			mark(ride.character, "Parasol", now)
			giveBack(player, ride.root)
			return ride.at.X, ride.at.Y, ride.at.Z
		end,
		Land = function(player, back)
			if back then
				toDeck(place, player)
			else
				takeRide(player)
			end
		end,
		Drop = function(player)
			local ride = takeRide(player)
			if ride and ride.character:GetAttribute("Knocked") ~= true then -- o nocaute é dono da âncora dele
				giveBack(player, ride.root)
			end
		end,
		Notify = function(player, key, tone)
			if isPlayer(player) and player.Parent and Registry.Remotes then
				Registry.Remotes.NotifyPlayer(player, key, nil, tone)
			end
		end,
	})
	if prompt then
		prompt.Triggered:Connect(function(player: Player)
			if not Registry.RateLimit or Registry.RateLimit.Allow(player, "Wheel", C.Rate) then
				it.Ask(player)
			end
		end)
	end
	return it
end

function Wheel.IsRiding(player: any): boolean
	return system ~= nil and system.IsRiding(player)
end

-- o que o prompt do deck e o botão PULA! pedem
function Wheel.Ask(player: any): (boolean, string?)
	if not system then
		return false, "character"
	end
	return system.Ask(player)
end

function Wheel.Jump(player: any): boolean
	return system ~= nil and system.Jump(player)
end

function Wheel.OnPlayerRemoving(player: any)
	if system then
		system.Forget(player)
	end
end

function Wheel.Init()
	local model = workspace:FindFirstChild("FruitWheel", true)
	system = if model and model:IsA("Model") then open(model) else nil
	if not system then
		warn("[Wheel] a roda-gigante não está no mapa")
		return
	end
	Registry.Remotes.Wheel.OnServerEvent:Connect(function(player: Player, what: any)
		if what == "Jump" and Registry.RateLimit.Allow(player, "WheelJump", C.Rate) then
			Wheel.Jump(player)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(C.CheckEvery)
			local ok, err = pcall(system.Step)
			if not ok then
				warn("[Wheel] laço falhou:", err)
				system.Reset()
			end
		end
	end)
end

return Wheel
