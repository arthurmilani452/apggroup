--[[
	Rides (servidor): os VEÍCULOS DA CORRIDA (Config.Rides; as contas no Shared/RideRules). A corrida (Game/Race) dá as taças, as taças abrem os
	veículos, e aqui se decide quem está em cima de quê. O save guarda só { Cups, Using, Seen }: o que abriu sai das taças.
	O veículo é uma cópia do modelo soldada na raiz do boneco (ninguém bate nele, nada muda no corpo): o andar é da tela (RideFX), pelo atributo Ride do
	personagem. Junto vai o atributo Skate, que é como o resto do jogo sabe que o corpo dele está ocupado: a pose, a dança e o rastro ficam quietos.
	  Rides.Won(player, place)    - chegou em tal lugar: a taça entra no save na hora -> { Got, Cups, Id?, Next?, Left } (vai no aviso da chegada)
	  Rides.Show(player)          - o pódio acabou: a cena do veículo novo (Event "RideOpen"); a caixa abre e ele já sobe (Config.Rides.Scene.Mount)
	  Rides.Takes(player)         - a tecla do skate é de um veículo agora? (o Escape pergunta)
	  Rides.Toggle(player)        - sobe ou desce -> (ok, chave do aviso)
	  Rides.Use(player, id)       - a garagem: passa a usar este (ou "Skate") -> (ok, chave do aviso)
	  Rides.Go(player)            - pulou a cena: sobe já
	  Rides.Seen(player)          - abriu a garagem: o NOVO! some
	  Rides.On(player)            - em cima de qual, ou nil      Rides.Bonus(player) - studs/s a mais
	  Rides.Hit(player)           - levou um golpe: cai            Rides.Off(player, quiet) - tira dele (corrida, cadeia, bueiro, roda-gigante)
	  Rides.State(player)         - o que a tela recebe em State.Rides
	  Rides.Make(deps)            - tudo isto com o relógio, o save, o corpo e os envios de fora (o rides_spec usa uns falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local IndoorRules = require(ReplicatedStorage.Shared.IndoorRules)
local RideModel = require(ReplicatedStorage.Shared.RideModel)
local Rules = require(ReplicatedStorage.Shared.RideRules)
local Registry = require(script.Parent.Registry)

local Rides = {}

local C = Config.Rides
local TICK = 0.1 -- de quanto em quanto tempo se olha se ele ainda pode estar em cima (s)

export type Prize = { Got: number, Cups: number, Id: string?, Also: { string }?, Next: string?, Left: number }
export type Deps = {
	Now: () -> number,
	Save: (player: any) -> Rules.Save?, -- a tabela do save dele, já limpa (nil = não carregou ou está saindo)
	Skate: (player: any) -> boolean, -- tem o skate?
	Look: (player: any) -> Rules.Look, -- o corpo dele agora
	Mount: (player: any, id: string) -> boolean, -- põe o veículo embaixo dele
	Unmount: (player: any) -> (),
	SkateOff: (player: any) -> (), -- desce do skate, se estava nele
	Refresh: (player: any) -> (), -- refaz a velocidade
	Push: (player: any) -> (), -- o State de novo
	Tell: (player: any, key: string, args: any, kind: string?) -> (),
	Show: (player: any, kind: string, data: any) -> (), -- para todas as telas: RideOn, RideOff, RideFall
	Scene: (player: any, data: any) -> (), -- a cena do veículo novo, ou o cartão das taças
	Watching: (player: any) -> boolean, -- está ali no pódio, livre? (só para esses a câmera sai do lugar)
	Log: (player: any, event: string, fields: { [string]: string }) -> (),
}

type Rider = {
	On: string?, -- em cima de qual
	Wait: number, -- caiu: só sobe de novo a partir daqui
	Prize: Prize?, -- ganhou, e a cena ainda não saiu
	Scene: number?, New: string?, -- a hora em que ele sobe no veículo da cena, e em qual
	Told: { [string]: boolean }, -- a dica de cada veículo sai uma vez por visita
}

function Rides.Make(deps: Deps)
	local system = {}
	local riders: { [any]: Rider } = {}

	-- um erro num envio ou no corpo só avisa: nunca tira a taça nem segura o resto
	local function try(what: string, fn: (...any) -> ...any, ...: any): any
		local ok, out = pcall(fn, ...)
		if not ok then
			warn("[Rides] " .. what .. " falhou:", out)
			return nil
		end
		return out
	end

	local function riderOf(player: any): Rider
		local rider = riders[player]
		if not rider then
			rider = { On = nil, Wait = 0, Prize = nil, Scene = nil, New = nil, Told = {} }
			riders[player] = rider
		end
		return rider :: Rider
	end

	local function saveOf(player: any): Rules.Save?
		return if C.On then try("o save", deps.Save, player) else nil
	end

	local function skate(player: any): boolean
		return try("o skate", deps.Skate, player) == true
	end

	local function push(player: any)
		try("o State", deps.Push, player)
	end

	-- desce. why = por quê (a tela escolhe o jeito de sumir); nil = calado
	local function off(player: any, kind: string?, why: string?)
		local rider = riders[player]
		local id = rider and rider.On
		if not rider or not id then
			return
		end
		rider.On = nil
		try("tirar o veículo", deps.Unmount, player)
		try("a velocidade", deps.Refresh, player)
		if kind then
			try("a cena", deps.Show, player, kind, { Ride = id, Why = why })
		end
	end

	local function on(player: any, id: string): boolean
		off(player)
		try("descer do skate", deps.SkateOff, player)
		if try("montar", deps.Mount, player, id) ~= true then
			return false
		end
		local rider = riderOf(player)
		rider.On, rider.Scene, rider.New = id, nil, nil
		try("a velocidade", deps.Refresh, player)
		try("a cena", deps.Show, player, "RideOn", { Ride = id })
		if not rider.Told[id] then
			rider.Told[id] = true
			try("a dica", deps.Tell, player, "RIDE_ON_" .. id, nil, "good")
		end
		return true
	end

	-- por que ele não sobe agora (a chave do aviso), ou nil
	local function refusal(player: any): string?
		local look = try("o corpo", deps.Look, player)
		if not look then
			return "RIDE_BUSY"
		end
		return Rules.Refuse(look) or (if deps.Now() < riderOf(player).Wait then "RIDE_WAIT" else nil)
	end

	-------------------------------------------------------------------
	-- As taças
	-------------------------------------------------------------------

	function system.Won(player: any, place: any): Prize?
		local save, got = saveOf(player), Rules.Cups(place)
		if not save or got <= 0 then
			return nil
		end
		local before = save.Cups
		save.Cups += got
		local fresh = Rules.Fresh(before, save.Cups)
		for _, id in fresh do
			try("o registro", deps.Log, player, C.Event, { ride = id })
		end
		local next, left = Rules.Next(save.Cups)
		-- abriu mais de um: a cena e a tecla são do melhor; na primeira corrida da vida, da bicicleta (o prometido é sair pedalando). O outro vai em Also
		local id = table.remove(fresh, if before == 0 then 1 else #fresh)
		local prize: Prize = { Got = got, Cups = save.Cups, Id = id, Also = fresh, Next = next, Left = left }
		riderOf(player).Prize = prize
		push(player)
		return prize
	end

	function system.Show(player: any)
		local rider, save = riders[player], saveOf(player)
		local prize = rider and rider.Prize
		if not rider or not prize or not save then
			return
		end
		rider.Prize = nil
		local id = prize.Id
		local watch = try("o lugar", deps.Watching, player) == true
		if id then
			save.Using = id -- o novo já fica escolhido: a tecla é dele
			if watch then
				off(player, "RideOff", "swap") -- de pé, para a cena do novo
				try("descer do skate", deps.SkateOff, player)
				rider.Scene, rider.New = deps.Now() + C.Scene.Mount, id
			end
		end
		try("a cena", deps.Scene, player, { Id = id, Also = prize.Also, Got = prize.Got, Cups = prize.Cups, Next = prize.Next, Left = prize.Left, Watch = watch })
		push(player)
	end

	-- a caixa abriu (ou ele pulou a cena): sobe no novo, se ainda dá
	function system.Go(player: any): boolean
		local rider = riders[player]
		local id = rider and rider.New
		if not rider or not id then
			return false
		end
		rider.Scene, rider.New = nil, nil
		return refusal(player) == nil and on(player, id)
	end

	-------------------------------------------------------------------
	-- A garagem e a tecla
	-------------------------------------------------------------------

	function system.State(player: any): Rules.State?
		local save = saveOf(player)
		return if save then Rules.State(save, skate(player)) else nil
	end

	function system.Seen(player: any)
		local save = saveOf(player)
		local new = false
		for _, id in if save then C.Order else {} do
			if Rules.Open((save :: Rules.Save).Cups, id) and not (save :: Rules.Save).Seen[id] then
				(save :: Rules.Save).Seen[id] = true
				new = true
			end
		end
		if new then
			push(player)
		end
	end

	function system.Use(player: any, id: any): (boolean, string?)
		local save = saveOf(player)
		if not save or type(id) ~= "string" then
			return false, nil
		elseif id == "Skate" then
			if not skate(player) then
				return false, "SKATE_NONE"
			end
		elseif not C.List[id] then
			return false, nil
		elseif not Rules.Open(save.Cups, id) then
			return false, "RIDE_LOCKED"
		end
		save.Using = id
		if id == "Skate" then
			off(player, "RideOff", "swap")
		elseif system.On(player) ~= id and refusal(player) == nil then
			on(player, id) -- na rua, já aparece embaixo dele; em outro lugar só fica escolhido
		end
		push(player)
		return true, nil
	end

	function system.Takes(player: any): boolean
		if system.On(player) then
			return true
		end
		local save = saveOf(player)
		if not save then
			return false
		end
		local look = try("o corpo", deps.Look, player)
		return Rules.Key(save, skate(player), look ~= nil and look.Bag) ~= nil
	end

	function system.Toggle(player: any): (boolean, string?)
		if system.On(player) then
			off(player, "RideOff", "key")
			return true, nil
		end
		local save = saveOf(player)
		local id = if save then Rules.Key(save, skate(player), false) else nil
		if not id then
			return false, nil
		end
		local why = refusal(player)
		if why then
			return false, why
		end
		return on(player, id), nil
	end

	-------------------------------------------------------------------
	-- O resto do jogo
	-------------------------------------------------------------------

	function system.On(player: any): string?
		local rider = riders[player]
		return if rider then rider.On else nil
	end

	function system.Bonus(player: any): number
		return Rules.Bonus(system.On(player))
	end

	function system.Hit(player: any)
		if not system.On(player) then
			return
		end
		riderOf(player).Wait = deps.Now() + C.FallTime
		off(player, "RideFall", nil)
		try("o aviso", deps.Tell, player, "RIDE_FELL", nil, "bad")
	end

	function system.Off(player: any, quiet: boolean?)
		local rider = riders[player]
		if rider then
			rider.Scene, rider.New = nil, nil
		end
		off(player, if quiet then nil else "RideOff", "busy")
	end

	function system.Step(now: number)
		local list = {}
		for player in riders do
			table.insert(list, player)
		end
		for _, player in list do
			local rider = riders[player]
			if rider.Scene and now >= rider.Scene then
				system.Go(player)
			end
			if rider.On then
				local look = try("o corpo", deps.Look, player)
				local why = if look then Rules.Off(look) else "gone"
				if why == "gone" then
					off(player) -- nasceu de novo: o corpo velho já se foi
				elseif why then
					off(player, "RideOff", why)
				end
			end
		end
	end

	function system.OnPlayerRemoving(player: any)
		local rider, save = riders[player], saveOf(player)
		if rider and save and rider.Prize and rider.Prize.Id then
			save.Using = rider.Prize.Id -- saiu antes da cena: o novo fica escolhido para a volta
		end
		if rider and rider.On then
			try("tirar o veículo", deps.Unmount, player)
		end
		riders[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O de verdade
---------------------------------------------------------------------

type Ride = { Model: Model, Body: Model }

local mounts: { [any]: Ride } = {}
local cleaned: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any -- os dados do save -> os veículos dele já conferidos

local function bodyOf(player: any): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and character.Parent and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return character, root, humanoid
	end
	return nil, nil, nil
end

local function save(player: any): Rules.Save?
	local profile: any = Registry.Data and Registry.Data.Get(player)
	if not profile or profile.CanSave ~= true or profile.Final == true then
		return nil
	end
	local data = profile.Data
	if data.Rides == nil or cleaned[data] ~= data.Rides then
		data.Rides = Rules.Clean(data.Rides)
		cleaned[data] = data.Rides
	end
	return data.Rides
end

-- dentro de uma loja, do Museu, do Banco, de uma casa ou de um vagão do trem
local function indoors(player: any, at: Vector3): boolean
	if player:GetAttribute("HomeIn") ~= nil then
		return true
	end
	for _, box in if Registry.Indoors then Registry.Indoors.Boxes() else {} do
		if IndoorRules.In(box, at.X, at.Y, at.Z) then
			return true
		end
	end
	local train = Workspace:FindFirstChild("Trem")
	local dots = train and train:FindFirstChild("Pontos")
	for _, room in if dots then dots:GetChildren() else {} do
		if room:IsA("BasePart") and string.match(room.Name, "^Carro%d+$") then
			local p, half = room.CFrame:PointToObjectSpace(at), room.Size / 2
			if math.abs(p.X) <= half.X and math.abs(p.Y) <= half.Y and math.abs(p.Z) <= half.Z then
				return true
			end
		end
	end
	return false
end

local BUSY = { Race = "IsRacing", Wheel = "IsRiding", Jail = "IsJailed", Zipline = "IsRiding", Treadmill = "Training", Escape = "IsHidden" }

local function look(player: any): Rules.Look
	local character, root = bodyOf(player)
	local mount = mounts[player]
	if not character or not root or (mount and (mount.Body ~= character or mount.Model.Parent ~= character)) then
		return { Same = false, Down = false, Bag = false, Base = false, Inside = false, Busy = false }
	end
	local busy = mount ~= nil and character:FindFirstChildOfClass("Tool") ~= nil -- puxou uma arma: as mãos são dela
	for name, ask in BUSY do
		busy = busy or (Registry[name] ~= nil and Registry[name][ask](player) == true)
	end
	return {
		Same = true,
		Down = character:GetAttribute("Knocked") == true,
		Bag = (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or (Registry.Carry ~= nil and Registry.Carry.IsCarrying(player)),
		Base = Registry.Escape ~= nil and Registry.Escape.InBase(player),
		Inside = indoors(player, root.Position),
		Busy = busy,
	}
end

local function mount(player: any, id: string): boolean
	local character, root, humanoid = bodyOf(player)
	if not character or not root or not humanoid then
		return false
	end
	humanoid:UnequipTools()
	local feet = humanoid.HipHeight + root.Size.Y / 2
	local model, origin = RideModel.New(id, Rules.Scale(feet))
	model.Name = RideModel.NAME
	-- o chão embaixo dele, olhando para a frente: a origem do modelo encosta aí
	local ground = CFrame.new(0, -feet, 0)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery, d.Massless = false, false, false, false, true
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = root, d
			weld.C0 = ground * origin:ToObjectSpace(d.CFrame)
			d.CFrame = root.CFrame * weld.C0
			weld.Parent = d
		end
	end
	model:SetAttribute("Whole", #model:GetDescendants()) -- na tela ele chega em pedaços: o RideFX espera por todos (BodyAnim.Whole)
	model.Parent = character
	character:SetAttribute("Ride", id) -- antes do Skate: quem espera pelo Skate (EscapeFX) já vê que não é ele
	character:SetAttribute("Skate", true)
	mounts[player] = { Model = model, Body = character }
	return true
end

local function unmount(player: any)
	local ride = mounts[player]
	if not ride then
		return
	end
	mounts[player] = nil
	ride.Model:Destroy()
	if ride.Body.Parent then
		ride.Body:SetAttribute("Skate", nil)
		ride.Body:SetAttribute("Ride", nil)
	end
end

local function tell(player: any, kind: string, data: any, all: boolean)
	local character, root = bodyOf(player)
	local out = table.clone(data)
	out.UserId, out.Model, out.At = player.UserId, character, if root then root.Position else nil
	if all then
		Registry.Remotes.Event:FireAllClients(kind, out)
	else
		Registry.Remotes.Event:FireClient(player, kind, out)
	end
end

local real: Deps = {
	Now = os.clock,
	Save = save,
	Skate = function(player)
		return Registry.Escape ~= nil and Registry.Escape.Owned(player).Skate == true
	end,
	Look = look,
	Mount = mount,
	Unmount = unmount,
	SkateOff = function(player)
		if Registry.Escape then
			Registry.Escape.SkateOff(player)
		end
	end,
	Refresh = function(player)
		if player.Parent and Registry.Economy then
			Registry.Economy.RefreshSpeed(player)
		end
	end,
	Push = function(player)
		if player.Parent and Registry.Economy then
			Registry.Economy.Push(player)
		end
	end,
	Tell = function(player, key, args, kind)
		if player.Parent then
			Registry.Remotes.NotifyPlayer(player, key, args, kind)
		end
	end,
	Show = function(player, kind, data)
		tell(player, kind, data, true)
	end,
	Scene = function(player, data)
		if player.Parent then
			tell(player, "RideOpen", data, data.Id ~= nil) -- o veículo novo, quem está ali perto também vê cair
		end
	end,
	Watching = function(player)
		local _, root = bodyOf(player)
		return root ~= nil and math.abs(root.Position.X - Config.Race.To) <= Config.Race.Podium.Near and player:GetAttribute("Chased") ~= true and Rules.Refuse(look(player)) == nil
	end,
	Log = function(player, event, fields)
		if Registry.Analytics then
			Registry.Analytics.Log(player, event, 1, fields)
		end
	end,
}

local system = Rides.Make(real)

for _, name in { "Won", "Show", "Go", "State", "Seen", "Use", "Takes", "Toggle", "On", "Bonus", "Hit", "Off", "Step", "OnPlayerRemoving" } do
	Rides[name] = system[name]
end

function Rides.Request(player: Player, action: any, id: any): (boolean, string?)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Rides", C.Rate) then
		return false, "TOO_FAST"
	elseif action == "Use" then
		return Rides.Use(player, id)
	elseif action == "Go" then
		return Rides.Go(player), nil
	elseif action == "Seen" then
		Rides.Seen(player)
		return true, nil
	end
	return false, nil
end

function Rides.Init()
	Registry.Remotes.Rides.OnServerInvoke = Rides.Request
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(Rides.Step, os.clock())
			if not ok then
				warn("[Rides] erro no laço:", err)
			end
		end
	end)
end

return Rides
