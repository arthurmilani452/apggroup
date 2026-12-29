--[[
	Home (ModuleScript em ServerScriptService > Game): a CASA POR DENTRO de cada base (Config.Home; as medidas no Shared/HomeLayout, as contas no
	Shared/HomeRules).
	- A porta da rua (Built.Door) fica sempre fechada e sólida, para o dono também. O ENTRAR dela vale sempre para o dono (EnterPrompt) e, para os
	  de fora (RaidPrompt), só enquanto a invasão abriu a porta ou a casa não tem pistão: quem diz é o Invasion, pelo Home.OnDoor.
	- Por dentro é um salão só dela, HomeLayout.Up studs em cima do terreno: Workspace.Homes.Home<n>. Ele é fixo (o Plots.Rebuild não mexe nele nem
	  em quem está lá): a colisão invisível, o atributo Level (o nível da casa) e a peça Exit no vão da porta, com o prompt SAIR. O cenário é de cada
	  tela. O cofre (Built.Vault) o PlotBuilder já põe no palco do salão: recolher, roubar, alarme e proteção são os de sempre. A máquina de dinheiro
	  (Built.Mint) também fica lá; quem estiver no lugar dela quando ela troca de tamanho vai para a frente dela.
	- Quem manda é o servidor: pedido aceito -> o sinal "Home" para todas as telas (Remotes.Effect: name, character, { step, plot, raid, level, by,
	  time }) -> `time` depois, o teleporte. Tela que não desenha nada não muda nada aqui. O atributo HomeIn do jogador é a base em que ele está por
	  dentro (nil = na rua).
	    step "enter" / "leave": vai entrar / sair daqui a `time` s;  "out": já está na rua (posto para fora, renasceu, ou o pedido não valeu mais)
	    "toss": o segurança da casa o jogou para fora: já está caído na rua, e a tela mostra o voo pela porta em `time` s
	    "lift" (com from e to): o elevador dos andares de cima vai levá-lo daqui a `time` s;  "stay": não levou (caiu, foi embora da porta)
	- Os ANDARES (Shared/FloorRules; as salas e o monte são do Game/Floors): quem está num deles continua dentro da casa (HomeIn), e o atributo HomeFloor diz qual (2 a 8;
	  nil = o salão). Só o elevador leva e traz, e só quem já está dentro, na porta dele: de lá de cima ninguém sai direto para a rua. Tudo que põe gente para fora do
	  salão vale lá também; a porta fechou com o ladrão lá em cima: ele vai para a rua sem o malote (Upstairs).
	- Sair: andando para dentro do vão da porta (HomeLayout.Leave) ou no SAIR. Vai para a frente da porta na hora: gente de fora quando a porta fecha,
	  todo mundo quando o dono sai do jogo, quem caiu do salão e quem ficou preso na casinha da rua.
	Home.Make(deps) monta as regras de quem está onde com o relógio, os jogadores e o teleporte de fora (o spec do Lune usa falsos).
	Config.Home.On = false: nada disto liga, e a porta, o cofre e a colisão do dono são os de antes.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local HomeRules = require(ReplicatedStorage.Shared.HomeRules)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local FloorRules = require(ReplicatedStorage.Shared.FloorRules)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local Registry = require(script.Parent.Registry)

local C = Config.Home

local Home = {}

-- onde a pessoa está, no frame do salão de uma base (Far = studs até a porta da rua dela; Ready = vivo, em pé e solto)
export type Body = { Ready: boolean, Far: number, X: number, Y: number, Z: number }
type Walk = { step: string, index: number, at: number, to: number? } -- to = o andar para onde o elevador vai

export type Deps = {
	Now: () -> number,
	Players: () -> { any },
	Indexes: () -> { number },
	Owner: (index: number) -> any?,
	Level: (index: number) -> number,
	Machine: (index: number) -> { { number } }?, -- as caixas do corpo da máquina de dinheiro que está lá (o Bodies do visual dela)
	Body: (player: any, index: number) -> Body?, -- nil = sem personagem
	Stuck: (player: any) -> number?, -- a base em cuja casinha da rua ele está preso
	-- leva para o salão (no tapete, ou em at) ou para a rua (na frente da porta, ou em at, no frame do terreno)
	-- (at com um terceiro número = para onde olha; floor = o andar, no lugar do salão)
	Place: (player: any, index: number, inside: boolean, side: number, at: { number }?, floor: number?) -> boolean,
	SetIn: (player: any, index: number?) -> (), -- o atributo HomeIn
	Signal: (player: any, extra: { [string]: any }) -> (),
	Notify: (player: any, key: string) -> (),
	Friend: ((a: any, b: any) -> boolean)?, -- são do mesmo bando? (Game/Gangs)
	Sweep: (index: number, all: boolean) -> (), -- os malotes caídos no salão vão para a frente da porta
	Later: (seconds: number, fn: () -> ()) -> (),
	Top: ((index: number) -> number)?, -- o andar mais alto que essa base tem agora (1 = só o salão)
	SetFloor: ((player: any, floor: number?) -> ())?, -- o atributo HomeFloor
	Upstairs: ((player: any) -> ())?, -- a porta fechou com ele lá em cima: o malote fica
}

function Home.Make(deps: Deps)
	local system = {}
	local inside: { [any]: number } = {}
	local walks: { [any]: Walk } = {} -- pedido aceito, esperando a porta abrir na tela
	local last: { [any]: number } = {} -- a última passagem (pedido, chegada ou posto para fora)
	local settle: { [any]: number } = {} -- até quando a posição antiga da tela dele não conta
	local walked: { [any]: boolean } = {} -- já entrou alguma vez nesta partida
	local free: { [number]: boolean } = {} -- bases em que a porta vale para os de fora
	local turn: { [number]: number } = {}
	local floors: { [any]: number } = {} -- quem está num andar de cima, e em qual

	local function side(index: number): number
		turn[index] = (turn[index] or 0) + 1
		return HomeRules.Side(turn[index])
	end

	local function signal(player: any, step: string, index: number, time: number)
		deps.Signal(player, { step = step, plot = index, raid = deps.Owner(index) ~= player, level = deps.Level(index), by = player.UserId, time = time })
	end

	local function setIn(player: any, index: number?)
		if inside[player] ~= index then
			inside[player] = index
			deps.SetIn(player, index)
		end
	end

	local function setFloor(player: any, floor: number?)
		if floors[player] ~= floor then
			floors[player] = floor
			if deps.SetFloor then
				deps.SetFloor(player, floor)
			end
		end
	end

	local function top(index: number): number
		return if deps.Top then deps.Top(index) else 1
	end

	local function place(player: any, index: number, into: boolean, at: { number }?, floor: number?): boolean
		if not deps.Place(player, index, into, if at then 0 else side(index), at, floor) then
			return false
		end
		settle[player] = deps.Now() + C.Settle
		return true
	end

	-- está na rua: move = leva para a frente da porta (senão já está em outro lugar: renasceu, foi teleportado)
	local function out(player: any, index: number, move: boolean)
		walks[player] = nil
		setIn(player, nil)
		setFloor(player, nil)
		if move then
			last[player] = deps.Now()
			place(player, index, false)
		end
		signal(player, "out", index, 0)
	end

	local function begin(player: any, step: string, index: number)
		local now = deps.Now()
		local time = HomeRules.WalkTime(step == "enter" and not walked[player])
		walks[player] = { step = step, index = index, at = now + time }
		last[player] = now
		signal(player, step, index, time)
		deps.Later(time, system.Step)
	end

	local function since(player: any): number
		return if last[player] then deps.Now() - last[player] else math.huge
	end

	-- o elevador chegou: só leva quem ainda está de pé na porta dele. Quem não foi e já tinha entrado na cabine volta para a frente dela
	local function arrive(player: any, walk: Walk)
		local index, from, to = walk.index, floors[player] or 1, walk.to :: number
		local body = deps.Body(player, index)
		if not body or inside[player] ~= index then
			return
		end
		local near = FloorRules.NearLift(from, body.X, body.Y, body.Z)
		if near and body.Ready and to <= top(index) and place(player, index, true, FloorRules.Out(to, side(index)), to) then
			setFloor(player, if to > 1 then to else nil)
			return
		end
		if near and from <= top(index) then
			place(player, index, true, FloorRules.Out(from, 0), from)
		end
		signal(player, "stay", index, 0)
	end

	-- o fim da espera: confere de novo (a porta pode ter fechado, a pessoa pode ter ido embora ou caído) e leva
	local function finish(player: any, walk: Walk)
		walks[player] = nil
		last[player] = deps.Now()
		if walk.step == "lift" then
			arrive(player, walk)
			return
		end
		local index = walk.index
		local owner, body = deps.Owner(index), deps.Body(player, index)
		if walk.step == "leave" then
			setIn(player, nil)
			if body and HomeRules.InRoom(body.X, body.Y, body.Z) then -- renasceu ou foi para casa no meio: já está em outro lugar
				place(player, index, false)
			end
			return
		end
		local still = body ~= nil and body.Ready and body.Far <= C.Prompt + C.Slack * 2 and owner ~= nil and (owner == player or free[index] == true)
		if still and place(player, index, true) then
			walked[player] = true
			setIn(player, index)
		else
			signal(player, "out", index, 0) -- a tela fecha a porta e volta para a rua
		end
	end

	-- quem está dentro: chegou na porta, caiu ou foi embora de outro jeito (renasceu, teleporte para casa)
	local function checkInside(player: any, index: number)
		local body = deps.Body(player, index)
		if not body then
			out(player, index, false)
			return
		end
		local floor = floors[player]
		local where = if not floor then HomeRules.Where(body.X, body.Y, body.Z) elseif FloorRules.Where(body.X, body.Y, body.Z) == floor then "in" else "out"
		if where == "door" then
			if HomeRules.CanLeave({ Ready = body.Ready, Busy = false, Since = since(player) }) then
				begin(player, "leave", index)
			end
		elseif where == "out" and deps.Now() >= (settle[player] or 0) then
			out(player, index, body.Y > -HomeLayout.Up / 2) -- ainda no alto: caiu do salão
		end
	end

	-- quem está na rua não aparece dentro de um salão sem ter entrado, nem fica preso na casinha
	local function checkStreet(player: any)
		if deps.Now() < (settle[player] or 0) then
			return
		end
		for _, index in deps.Indexes() do
			local body = deps.Body(player, index)
			if not body then
				return
			elseif HomeRules.InRoom(body.X, body.Y, body.Z) or FloorRules.Where(body.X, body.Y, body.Z) then
				out(player, index, true)
				return
			elseif body.Y < -HomeLayout.Up / 2 then
				break -- está no chão: os salões têm todos a mesma altura
			end
		end
		local stuck = deps.Stuck(player)
		if stuck then
			place(player, stuck, false)
		end
	end

	function system.Step()
		local now = deps.Now()
		for player, walk in table.clone(walks) do
			if walks[player] == walk and now >= walk.at - 0.01 then
				finish(player, walk)
			end
		end
		for _, player in deps.Players() do
			if walks[player] == nil then
				local index = inside[player]
				if index then
					checkInside(player, index)
				else
					checkStreet(player)
				end
			end
		end
	end

	-- pedidos (os prompts). Devolve true se vai entrar ou sair
	function system.Enter(player: any, index: number): boolean
		local owner, body = deps.Owner(index), deps.Body(player, index)
		if not owner or not body then
			return false
		end
		if owner ~= player and deps.Friend and deps.Friend(player, owner) then
			deps.Notify(player, "GANG_FRIEND")
			return false
		end
		local ok, why = HomeRules.CanEnter({
			Owner = owner == player, Free = free[index] == true, Ready = body.Ready, Busy = walks[player] ~= nil or inside[player] ~= nil,
			Since = since(player), Far = body.Far,
		})
		if ok then
			begin(player, "enter", index)
		elseif why then
			deps.Notify(player, why)
		end
		return ok
	end

	function system.Leave(player: any, index: number): boolean
		local body = deps.Body(player, index)
		if not body or inside[player] ~= index or floors[player] then -- lá de cima, só pelo elevador
			return false
		end
		-- o Triggered pode vir de longe (cliente modificado)
		local near = math.sqrt(body.X * body.X + body.Z * body.Z) <= C.LeavePrompt + C.Slack
		if not near or not HomeRules.CanLeave({ Ready = body.Ready, Busy = walks[player] ~= nil, Since = since(player) }) then
			return false
		end
		begin(player, "leave", index)
		return true
	end

	-- o elevador: to = o andar (1 = o salão). Devolve se vai, a chave do aviso e quanto demora
	function system.Ride(player: any, to: any): (boolean, string?, number?)
		local index = inside[player]
		local body = if index then deps.Body(player, index) else nil
		if not index or not body then
			return false, nil, nil
		end
		local from = floors[player] or 1
		local ok, why = FloorRules.CanRide({
			Inside = true, Top = top(index), From = from, To = to, Ready = body.Ready, Busy = walks[player] ~= nil, Since = since(player),
			Near = top(index) > 1 and FloorRules.NearLift(from, body.X, body.Y, body.Z),
		})
		if not ok then
			return false, why, nil
		end
		local time = FloorRules.Time(from, to)
		walks[player] = { step = "lift", index = index, at = deps.Now() + time, to = to }
		last[player] = deps.Now()
		deps.Signal(player, { step = "lift", plot = index, from = from, to = to, by = player.UserId, time = time })
		deps.Later(time, system.Step)
		return true, nil, time
	end

	-- a base ficou sem gente de fora (all = nem o dono)
	local function clear(index: number, all: boolean)
		local owner = deps.Owner(index)
		for player, at in table.clone(inside) do
			if at == index and (all or player ~= owner) then
				if floors[player] and not all and deps.Upstairs then
					deps.Upstairs(player)
				end
				out(player, index, true)
			end
		end
		for player, walk in table.clone(walks) do -- estava entrando
			if walk.index == index and (all or player ~= owner) then
				walks[player] = nil
				signal(player, "out", index, 0)
			end
		end
		deps.Sweep(index, all)
	end

	-- o Invasion diz se a porta vale para os de fora; fechou = eles saem
	function system.OnDoor(index: number, open: boolean)
		local was = free[index] == true
		free[index] = if open then true else nil
		if was and not open then
			clear(index, false)
		end
	end

	-- o dono saiu do jogo e o terreno foi solto
	function system.OnRelease(index: number)
		free[index] = nil
		clear(index, true)
	end

	-- a casa mudou de nível em volta de quem está dentro: quem ficou no meio de um móvel novo volta para a entrada
	function system.OnLevel(index: number)
		for player, at in table.clone(inside) do
			local body = if at == index then deps.Body(player, index) else nil
			if body and HomeRules.InFurniture(deps.Level(index), body.X, body.Y, body.Z) then
				place(player, index, true)
			end
		end
	end

	-- os andares da base mudaram (subiu de nível, ou recomeçou do zero): quem estava num que não existe mais, ou no lugar do elevador novo, vai para a entrada do salão
	function system.OnFloors(index: number)
		for player, at in table.clone(inside) do
			local body = if at == index then deps.Body(player, index) else nil
			local gone = (floors[player] or 1) > top(index)
			if body and (gone or (floors[player] == nil and top(index) > 1 and walks[player] == nil and FloorRules.InLift(body.X, body.Y, body.Z))) then
				if gone then
					walks[player] = nil
					setFloor(player, nil)
				end
				place(player, index, true)
			end
		end
	end

	-- a máquina de dinheiro trocou: quem ficou dentro do corpo novo dela sai para a frente
	function system.OnMachine(index: number)
		local bodies = deps.Machine(index)
		for player, at in if bodies then table.clone(inside) else {} do
			local body = if at == index then deps.Body(player, index) else nil
			if bodies and body and HomeRules.InMachine(bodies, body.X, body.Y, body.Z) then
				place(player, index, true, HomeRules.MachineFront(body.Z))
			end
		end
	end

	-- o segurança da casa o derrubou: vai caído para a calçada, em `at` (no frame do terreno), e as telas mostram o voo de `time` segundos
	function system.Toss(player: any, index: number, at: { number }, time: number): boolean
		if inside[player] ~= index or not place(player, index, false, at) then
			return false
		end
		walks[player] = nil
		last[player] = deps.Now()
		setIn(player, nil)
		setFloor(player, nil)
		signal(player, "toss", index, time)
		return true
	end

	-- foi embora por outro caminho (o túnel): já está longe, e a tela não precisa do clarão de quem foi posto para fora
	function system.Gone(player: any)
		walks[player] = nil
		last[player], settle[player] = deps.Now(), deps.Now() + C.Settle
		setIn(player, nil)
		setFloor(player, nil)
	end

	function system.Forget(player: any)
		inside[player], walks[player], last[player], settle[player], walked[player], floors[player] = nil, nil, nil, nil, nil, nil
	end

	function system.FloorOf(player: any): number?
		return floors[player]
	end

	function system.InsideOf(player: any): number?
		return inside[player]
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

type Room = { model: Model, base: CFrame, frame: CFrame, front: CFrame, door: Vector3, house: CFrame, level: number, full: boolean }

local rooms: { [number]: Room } = {}
local system: any = nil

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function humanoidOf(player: Player): Humanoid?
	return player.Character and player.Character:FindFirstChildOfClass("Humanoid")
end

-- quem está jogando, ou o vizinho que está fora do jogo (Game/Neighbors): a casa dele também tem gente entrando
local function ownerOf(index: number): any?
	local plot = Registry.Plots and Registry.Plots.Models()[index]
	return if plot then Registry.Plots.HolderOf(plot) else nil
end

local function bodyOf(player: Player, index: number): Body?
	local room, root, character = rooms[index], rootOf(player), player.Character
	if not (room and root and character) then
		return nil
	end
	local humanoid = humanoidOf(player)
	local held = (Registry.Escape and Registry.Escape.IsHidden(player)) or (Registry.Zipline and Registry.Zipline.IsRiding(player))
	local at = room.frame:PointToObjectSpace(root.Position)
	return {
		Ready = humanoid ~= nil and humanoid.Health > 0 and character:GetAttribute("Knocked") ~= true and not held,
		Far = (root.Position - room.door).Magnitude,
		X = at.X,
		Y = at.Y,
		Z = at.Z,
	}
end

-- a casa da rua cresceu em volta de alguém (comprou a casa nova encostado nela), ou um empurrão passou a parede
local function stuckIn(player: Player): number?
	local root = rootOf(player)
	for index, room in rooms do
		local at = if root and ownerOf(index) then room.house:PointToObjectSpace(root.Position) else nil
		local owner = ownerOf(index)
		local data = if at and owner then Registry.Data.Get(owner) else nil
		local level = if data and data.Data then LevelRules.Level(data.Data) else 1
		local z = room.base:PointToObjectSpace(room.house.Position).Z
		if at and (if LevelRules.IsTower(level) then LevelRules.Within(level, z, at.X, at.Y, at.Z) else HomeRules.InHouse(room.level, at.X, at.Y, at.Z)) then
			return index
		elseif at and LevelRules.Behind(level, z, at.X, at.Y, at.Z) then -- subiu de nível no quintal de trás: o puxadinho nasceu em volta da pessoa
			return index
		end
	end
	return nil
end

local function place(player: Player, index: number, inside: boolean, side: number, at: { number }?, floor: number?): boolean
	local room, root, character, humanoid = rooms[index], rootOf(player), player.Character, humanoidOf(player)
	if not (room and root and character) then
		return false
	end
	local up = (if humanoid then humanoid.HipHeight else 2) + root.Size.Y / 2 + 0.05
	local spot = at or HomeLayout.Enter
	local to = if inside
		then room.frame * CFrame.new(spot[1] + side, FloorRules.Up(floor or 1) + up, spot[2]) * CFrame.Angles(0, math.rad(spot[3] or 0), 0)
		elseif at then room.base * CFrame.new(at[1] + side, up, at[2]) -- caído na calçada
		else room.front * CFrame.new(side, up, 0)
	local from = root.Position
	character:PivotTo(to * root.CFrame:ToObjectSpace(character:GetPivot()))
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
	if Registry.Carry and Registry.Carry.Shift then
		Registry.Carry.Shift(player, to.Position - from) -- com o malote nas costas: não é teleporte suspeito, e a entrega não conta o pulo
	end
	return true
end

-- A porta fechou com malote no chão do salão. O de invasão fica: volta para o cofre da vítima, como sempre (o tempo dele, ou o dono pega). Os outros
-- (e o da casa de um vizinho que está fora do jogo) vão para a frente da porta, senão ninguém os alcança. all = a base ficou sem dono: vão todos
local function sweep(index: number, all: boolean)
	local room, folder = rooms[index], workspace:FindFirstChild("Drops")
	if not (room and folder) then
		return
	end
	local n = 0
	for _, bag in folder:GetChildren() do
		if bag:IsA("Model") and (all or bag:GetAttribute("Kind") ~= "invasion" or bag:GetAttribute("Neighbor") == true) then
			local at = room.frame:PointToObjectSpace(bag:GetPivot().Position)
			if HomeRules.InRoom(at.X, at.Y, at.Z) or FloorRules.Where(at.X, at.Y, at.Z) then
				n += 1
				bag:PivotTo(room.front * CFrame.new(HomeRules.Side(n), Config.Carry.DropLift, -1.5))
			end
		end
	end
end

local function solid(parent: Instance, frame: CFrame, box: HomeRules.Box): BasePart
	local part: BasePart = if box.Wedge then Instance.new("WedgePart") else Instance.new("Part")
	part.Name = box.Name
	part.Anchored = true
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1 -- a colisão, só: o cenário é de cada tela
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.Size = Vector3.new(box.Size[1], box.Size[2], box.Size[3])
	part.CFrame = frame * CFrame.new(box.At[1], box.At[2], box.At[3]) * CFrame.Angles(0, math.rad(box.Yaw or 0), 0)
	part.Parent = parent
	return part
end
Home.Solid = solid -- o Game/Floors faz as salas de cima com ele

-- quem vê cada um é o PromptFilter da tela (For, PlotIndex); quem pode, o servidor confere no pedido
local PROMPTS = {
	EnterPrompt = { For = "Owner", Action = "PROMPT_ENTER", Object = "PROMPT_HOUSE", Text = { "Entrar", "Casa" }, Far = C.Prompt },
	RaidPrompt = { For = "Invader", Action = "PROMPT_RAID", Object = "PROMPT_HOUSE", Text = { "Invadir", "Casa" }, Far = C.Prompt },
	LeavePrompt = { For = "All", Action = "PROMPT_LEAVE", Object = "PROMPT_STREET", Text = { "Sair", "Rua" }, Far = C.LeavePrompt },
}

local function setPrompt(parent: Instance?, name: string, index: number, on: boolean)
	local old = parent and parent:FindFirstChild(name)
	if not parent or (old ~= nil) == on then
		return
	elseif old then
		old:Destroy()
		return
	end
	local def = PROMPTS[name]
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = name
	prompt.ActionText, prompt.ObjectText = def.Text[1], def.Text[2]
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = def.Far
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", def.For)
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", def.Action)
	prompt:SetAttribute("ObjectKey", def.Object)
	prompt.Triggered:Connect(function(player: Player)
		if system and (not Registry.RateLimit or Registry.RateLimit.Allow(player, "Home", C.Rate)) then
			if name == "LeavePrompt" then
				system.Leave(player, index)
			else
				system.Enter(player, index)
			end
		end
	end)
	prompt.Parent = parent
end

local function streetDoor(index: number): Instance?
	local plot = Registry.Plots and Registry.Plots.Models()[index]
	local built = plot and plot:FindFirstChild("Built")
	return built and built:FindFirstChild("Door")
end

-- o cenário do Blender daquele nível carregou? sem ele a tela mostra o salão simples (HomeRooms), que não tem esses móveis: um corpo ali seria invisível
local function furnished(level: number): boolean
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	return models ~= nil and models:FindFirstChild("CasaDentro" .. level) ~= nil
end

-- o nível da casa: a tela troca o cenário pelo atributo; aqui trocam os corpos dos móveis grandes
local function setLevel(room: Room, level: number)
	local full = furnished(level)
	if room.level == level and room.full == full then
		return
	end
	room.level, room.full = level, full
	for _, part in room.model:GetChildren() do
		if part.Name == "Solid" then
			part:Destroy()
		end
	end
	for _, box in if full then HomeRules.Solids(level) else {} do
		if box.Name == "Solid" then
			solid(room.model, room.frame, box)
		end
	end
	room.model:SetAttribute("Level", level)
end

local function buildRoom(folder: Instance, index: number, plot: Model)
	local anchors = plot:FindFirstChild("Anchors")
	local door = anchors and anchors:FindFirstChild("Door")
	if not (anchors and anchors:IsA("BasePart") and door and door:IsA("Attachment")) then
		warn("[Home] terreno " .. index .. " sem a âncora da porta: fica sem a casa por dentro")
		return
	end
	local base, at = anchors.CFrame, door.Position
	local model = Instance.new("Model")
	model.Name = "Home" .. index
	model:SetAttribute("PlotIndex", index)
	local room: Room = {
		model = model,
		base = base,
		frame = base * CFrame.new(0, HomeLayout.Up, HomeLayout.DoorZ),
		front = base * CFrame.new(at.X, Config.PlotLook.FloorTop, at.Z + Config.Invasion.EjectOut) * CFrame.Angles(0, math.pi, 0), -- olhando a rua
		door = (base * CFrame.new(at.X, Config.PlotLook.FloorTop + 3, at.Z)).Position,
		house = base * CFrame.new(at.X, 0, at.Z),
		level = 0,
		full = false,
	}
	for _, box in HomeRules.Solids(1) do
		if box.Name ~= "Solid" then
			solid(model, room.frame, box)
		end
	end
	local exit = Instance.new("Part")
	exit.Name = "Exit"
	exit.Anchored = true
	exit.CanCollide, exit.CanTouch, exit.CanQuery, exit.CastShadow = false, false, false, false
	exit.Transparency = 1
	exit.Size = Vector3.new(HomeLayout.Door.W, 6.4, HomeLayout.Leave)
	exit.CFrame = room.frame * CFrame.new(0, 3.2, HomeLayout.Room.Z1 - HomeLayout.Leave / 2)
	exit.Parent = model
	setPrompt(exit, "LeavePrompt", index, true)
	setLevel(room, 1)
	model.Parent = folder
	rooms[index] = room
end

-- quem está no servidor (a conferência ao vivo troca por jogadores falsos)
function Home.PlayerList(): { Player }
	return game:GetService("Players"):GetPlayers()
end

-- o corpo da máquina de dinheiro que está no Built daquela base agora
local function machineOf(index: number): { { number } }?
	local plot = Registry.Plots and Registry.Plots.Models()[index]
	local built = plot and plot:FindFirstChild("Built")
	local mint = built and built:FindFirstChild("Mint")
	for _, child in if mint then mint:GetChildren() else {} do
		local look = Config.PlotLook.Mint.Stages[child:GetAttribute("Stage")]
		if look then
			return look.Bodies
		end
	end
	return nil
end

-- O Plots chama com o Built novo e quando o visual da máquina troca: o ENTRAR do dono na porta, o nível da casa e quem está no lugar da máquina
function Home.OnPlot(player: Player)
	local index = Registry.Plots and Registry.Plots.IndexOf(player)
	local data = if index then Registry.Plots.SaveOf(player) else nil
	local room = if index then rooms[index] else nil
	if index and room and data then
		setPrompt(streetDoor(index), "EnterPrompt", index, not NeighborRules.Away(player)) -- a do vizinho não tem quem entre como dono
		local before = room.level
		setLevel(room, HomeRules.Level(data.House))
		if system and room.level ~= before and room.full then
			system.OnLevel(index)
		end
		if system then
			system.OnMachine(index)
		end
	end
end

-- O Invasion chama quando a porta passa a valer (ou deixa de valer) para os de fora, e com a porta nova do Rebuild
function Home.OnDoor(index: number, open: boolean)
	if system then
		setPrompt(streetDoor(index), "RaidPrompt", index, open)
		system.OnDoor(index, open)
	end
end

-- O Plots.Release chama quando o terreno fica sem dono
function Home.OnRelease(index: number)
	if system then
		system.OnRelease(index)
	end
end

function Home.Enter(player: Player, index: number): boolean
	return system ~= nil and system.Enter(player, index)
end

function Home.Leave(player: Player, index: number): boolean
	return system ~= nil and system.Leave(player, index)
end

-- o HomeGuards chama quando o segurança da casa joga alguém na rua
function Home.Toss(player: Player, index: number, at: { number }, time: number): boolean
	return system ~= nil and system.Toss(player, index, at, time)
end

-- o Tunnel chama na hora em que o corpo troca o salão pelo bueiro da zona
function Home.Gone(player: Player)
	if system then
		system.Gone(player)
	end
end

-- a base em que ele está por dentro (nil = na rua)
function Home.InsideOf(player: Player): number?
	return if system then system.InsideOf(player) else nil
end

-- o andar em que ele está (nil = o salão, ou a rua), o pedido do elevador, e o aviso do Game/Floors: os andares desta base mudaram
function Home.FloorOf(player: Player): number?
	return if system then system.FloorOf(player) else nil
end

function Home.Ride(player: Player, to: any): (boolean, string?, number?)
	if not system then
		return false, nil, nil
	end
	return system.Ride(player, to)
end

function Home.OnFloors(index: number)
	if system then
		system.OnFloors(index)
	end
end

-- o frame do salão de uma base (Shared/HomeLayout)
function Home.Frame(index: number): CFrame?
	return if rooms[index] then rooms[index].frame else nil
end

function Home.OnPlayerRemoving(player: Player)
	if system then
		system.Forget(player)
	end
end

function Home.Init()
	if not C.On then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Homes"
	for index, plot in Registry.Plots.Models() do
		buildRoom(folder, index, plot)
	end
	folder.Parent = workspace
	system = Home.Make({
		Now = os.clock,
		Players = function()
			return Home.PlayerList()
		end,
		Indexes = function()
			local list = {}
			for index in rooms do
				table.insert(list, index)
			end
			return list
		end,
		Owner = ownerOf,
		Level = function(index)
			return if rooms[index] then rooms[index].level else 1
		end,
		Machine = machineOf,
		Body = bodyOf,
		Stuck = stuckIn,
		Place = place,
		SetIn = function(player, index)
			player:SetAttribute("HomeIn", index)
		end,
		Signal = function(player, extra)
			if player.Character and Registry.Remotes then
				Registry.Remotes.Effect:FireAllClients("Home", player.Character, extra)
			end
		end,
		Notify = function(player, key)
			if Registry.Remotes then
				Registry.Remotes.NotifyPlayer(player, key, nil, "bad")
			end
		end,
		Friend = function(a, b)
			if NeighborRules.Away(b) then
				return Registry.Neighbors.Friend(a, b)
			end
			return Registry.Gangs ~= nil and Registry.Gangs.Same(a, b)
		end,
		Sweep = sweep,
		Later = function(seconds, fn)
			task.delay(seconds, fn)
		end,
		Top = function(index)
			return if Registry.Floors then Registry.Floors.TopOf(index) else 1
		end,
		SetFloor = function(player, floor)
			player:SetAttribute("HomeFloor", floor)
		end,
		Upstairs = function(player)
			if Registry.Carry then
				Registry.Carry.Drop(player, "upstairs")
			end
		end,
	})
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			local ok, err = pcall(system.Step)
			if not ok then
				warn("[Home] laço falhou:", err)
			end
		end
	end)
end

return Home
