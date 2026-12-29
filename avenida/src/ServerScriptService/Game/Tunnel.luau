--[[
	Tunnel (servidor): o túnel da casa (Config.Tunnel; as contas no Shared/TunnelRules). O Doutor Tatu cava, uma parada por vez, do alçapão do salão
	até um bueiro de cada zona. Tudo que vale é decidido aqui: o preço, a hora em que fica pronta e quem pode viajar. A tela só mostra.
	- Cavar: na própria casa, no alçapão, com a casa de tijolo. O pedido diz qual parada quer: repetido, ele não paga duas vezes. O tempo corre com a
	  pessoa fora do jogo; a obra pronta já leva, mesmo antes de ela ver.
	- Viajar: só de ida, só o dono, só da própria casa. Nunca com malote ou mala, com a polícia atrás, preso, no chão, na corrida ou na roda. Quem some
	  com o corpo e o põe no bueiro é o Escape (Ride), o mesmo dos bueiros da fuga; no meio da viagem tudo é conferido outra vez, e se algo mudou a
	  pessoa volta para o alçapão. Chegou: Safe segundos em que ninguém bate nela.
	- O túnel só leva: a loja da zona continua pedindo a arma dela, e o caminho de volta é a pé.
	  Tunnel.Dig(player, parada)     - (true, { Stop, Ready, Price }) ou (false, chave do motivo?)
	  Tunnel.Ride(player, parada)    - (true, { Stop, Seconds }) ou (false, chave do motivo?)
	  Tunnel.Seen(player)            - abriu o mapa das linhas: inaugura a que ficou pronta e devolve a parada, ou nil
	  Tunnel.State(player)           - { Level, Digging, Saves = { segundos que cada parada poupa }, Wait? } para o State; a obra vai também no atributo
	                                   Tunnel do terreno (TunnelRules.Encode), que quem visita vê
	  Tunnel.Make(deps)              - as mesmas regras com o perfil, o relógio e o corpo de fora (o spec do Lune usa falsos)
	Para as telas: Remotes.Event "TunnelRide" { UserId, Model, Plot, Stop, Seconds, To = o alto da tampa } na partida e "TunnelEnd" { Stop, Arrived }
	para quem viajou.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Rules = require(ReplicatedStorage.Shared.TunnelRules)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local Registry = require(script.Parent.Registry)

local Tunnel = {}

local C = Config.Tunnel

Tunnel.Warn = warn -- o spec troca

export type Look = { Carrying: boolean?, Mala: boolean?, Chased: boolean?, Knocked: boolean?, Jailed: boolean?, Busy: boolean? }
export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Now: () -> number, -- segundos Unix
	Clock: () -> number, -- segundos do servidor: a espera entre viagens
	Where: (player: any) -> (boolean, boolean), -- está dentro da própria casa? está no alçapão?
	Look: (player: any, riding: boolean?) -> Look, -- o que ele está fazendo agora; riding = no meio da viagem: sumido, mas por causa dela
	Go: (player: any, stop: number, may: () -> boolean) -> boolean, -- some com o corpo e o leva; no meio pergunta `may`. false = não pôde sair
	Saves: (player: any, data: any) -> { number },
	Done: (player: any, what: string, value: any, price: number?) -> (), -- já está no save: gravar, avisar, State
}

-- sem carregar, só-leitura ou já saindo: o que se cobrasse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Tunnel.Make(deps: Deps)
	local system = {}
	local rest: { [number]: number } = {} -- por UserId: a hora em que pode viajar outra vez

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	local function done(player: any, what: string, value: any, price: number?)
		local ok, err = pcall(deps.Done, player, what, value, price)
		if not ok then
			Tunnel.Warn("[Tunnel] o depois falhou:", err)
		end
	end

	local function waiting(player: any): number
		return math.max(0, (rest[player.UserId] or 0) - deps.Clock())
	end

	function system.Dig(player: any, stop: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data = dataOf(player)
		if not data then
			return false, nil
		end
		local own, near = deps.Where(player)
		if not own then
			return false, "TUNNEL_NOT_YOURS"
		elseif not near then
			return false, "TUNNEL_FAR"
		end
		local now = deps.Now()
		local state = Rules.Clean(data.Tunnel, now)
		local price, why = Rules.Dig(state, stop, data.House, data.Wallet, now, LevelRules.Level(data))
		if not price then
			return false, why
		end
		-- a obra e o pagamento entram no save juntos: daqui até a carteira nada espera
		data.Tunnel = state
		data.Wallet -= price
		done(player, "Dig", stop, price)
		return true, { Stop = stop, Ready = state.Digging, Price = price }
	end

	function system.Ride(player: any, stop: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data = dataOf(player)
		if not data then
			return false, nil
		end
		local function refuse(own: boolean, near: boolean, wait: number, riding: boolean?): string?
			local now = deps.Now()
			local ask: any = table.clone(deps.Look(player, riding) :: any)
			ask.Own, ask.Near, ask.House, ask.Stop, ask.Wait = own, near, data.House, stop, wait
			ask.Open = Rules.Open(Rules.Clean(data.Tunnel, now), now)
			return Rules.Refuse(ask)
		end
		local own, near = deps.Where(player)
		local why = refuse(own, near, waiting(player))
		if why then
			return false, why
		end
		-- no meio ele não está mais de pé no salão, e a espera já é a da próxima: o resto vale igual
		if not deps.Go(player, stop, function()
			return refuse(true, true, 0, true) == nil
		end) then
			return false, "TUNNEL_NOT_NOW"
		end
		rest[player.UserId] = deps.Clock() + C.Rest
		local state = Rules.Clean(data.Tunnel, deps.Now())
		if Rules.Settle(state, deps.Now()) then
			data.Tunnel = state
		end
		done(player, "Ride", stop)
		return true, { Stop = stop, Seconds = C.Ride }
	end

	function system.Seen(player: any): number?
		local data = if deps.Allow(player) then dataOf(player) else nil
		if not data or not deps.Where(player) then
			return nil
		end
		local state = Rules.Clean(data.Tunnel, deps.Now())
		local stop = Rules.Settle(state, deps.Now())
		if stop then
			data.Tunnel = state
			done(player, "Seen", stop)
		end
		return stop
	end

	function system.State(player: any): any?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local state = Rules.Clean(data.Tunnel, deps.Now())
		local wait = waiting(player)
		return { Level = state.Level, Digging = state.Digging, Saves = deps.Saves(player, data), Wait = if wait > 0 then wait else nil }
	end

	function system.Leave(player: any)
		rest[player.UserId] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local mouths: { [number]: BasePart } = {} -- a tampa em que cada parada sai

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		Tunnel.Warn("[Tunnel] " .. what .. " falhou:", err)
	end
end

local function where(player: Player): (boolean, boolean)
	local index = Registry.Plots.IndexOf(player)
	local hall = if index then Registry.Home.Frame(index) else nil
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (hall and root and root:IsA("BasePart")) or Registry.Home.InsideOf(player) ~= index then
		return false, false
	end
	local hatch = hall * CFrame.new(HomeLayout.Tunnel.X, 0, HomeLayout.Tunnel.Z)
	return true, (root.Position - hatch.Position).Magnitude <= C.Reach
end

-- está fazendo outra coisa que segura o corpo dele? (cada sistema pode faltar)
local BUSY: { { string } } = { { "Race", "IsRacing" }, { "Wheel", "IsRiding" }, { "Zipline", "IsRiding" }, { "Escape", "IsHidden" } }

local function look(player: Player, riding: boolean?): Look
	local character = player.Character
	local function on(name: string): any
		return character and character:GetAttribute(name)
	end
	local busy = character == nil or (Registry.Museum ~= nil and Registry.Museum.Player ~= nil and Registry.Museum.Player() == player)
	for _, pair in BUSY do
		local system = if riding and pair[1] == "Escape" then nil else Registry[pair[1]] -- na viagem é o próprio Escape que o esconde
		busy = busy or (system ~= nil and system[pair[2]] ~= nil and system[pair[2]](player) == true)
	end
	return {
		Carrying = Registry.Carry.IsCarrying(player) or (tonumber(on("Carrying")) or 0) > 0,
		Mala = on("Mala") ~= nil,
		Chased = player:GetAttribute("Chased") == true,
		Knocked = on("Knocked") == true,
		Jailed = on("Jailed") ~= nil and on("Jailed") ~= false or player:GetAttribute("Jailed") ~= nil and player:GetAttribute("Jailed") ~= false,
		Busy = busy,
	}
end

local function go(player: Player, stop: number, may: () -> boolean): boolean
	local mouth, plot = mouths[stop], Registry.Plots.IndexOf(player)
	if not mouth then
		return false
	end
	local ok = Registry.Escape.Ride(player, mouth, {
		Seconds = C.Ride, At = C.Jump, Safe = C.Safe,
		Look = CFrame.lookAlong(Vector3.zero, Vector3.xAxis), -- a loja grande de cada zona fica logo adiante, no sentido da avenida
		May = may,
		Moved = function()
			try("Home.Gone", Registry.Home.Gone, player) -- já não está no salão: a tela troca a luz enquanto o túnel passa
		end,
		Out = function(arrived: boolean)
			if player.Parent then
				Registry.Remotes.Event:FireClient(player, "TunnelEnd", { Stop = stop, Arrived = arrived })
				if not arrived then
					Registry.Remotes.NotifyPlayer(player, "TUNNEL_BACK", nil, "bad")
				end
			end
		end,
	})
	if ok then
		Registry.Remotes.Event:FireAllClients("TunnelRide", {
			UserId = player.UserId, Model = player.Character, Plot = plot, Stop = stop, Seconds = C.Ride, To = mouth.Position + Vector3.new(0, mouth.Size.Y / 2, 0),
		})
	end
	return ok
end

local function saves(player: Player, data: any): { number }
	local plot = Registry.Plots.Of(player)
	local at = if plot then plot:GetPivot().Position else Vector3.zero
	local speed = Formulas.WalkSpeed(TreadmillRules.LevelOf(data)) * (if Registry.Store then Registry.Store.SpeedTimes(player) else 1)
	local list = {}
	for stop, def in C.Stops do
		local mouth = mouths[stop]
		list[stop] = Rules.Saves({ X = at.X, Z = at.Z }, { X = if mouth then mouth.Position.X else Rules.Middle(def.Zone), Z = if mouth then mouth.Position.Z else 0 }, speed)
	end
	return list
end

local system = Tunnel.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Tunnel", C.Rate)
	end,
	Now = os.time,
	Clock = os.clock,
	Where = where,
	Look = look,
	Go = go,
	Saves = saves,
	Done = function(player, what, stop, price)
		if what ~= "Ride" then
			task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
			try("Plots.SetSignAttributes", Registry.Plots.SetSignAttributes, player) -- o alçapão de quem está vendo a casa
		end
		try("Economy.Push", Registry.Economy.Push, player)
		if what ~= "Seen" and Registry.Analytics then
			Registry.Analytics.Log(player, if what == "Dig" then C.Event else C.EventRide, price or 1, { parada = tostring(stop) })
		end
	end,
})

Tunnel.Dig = system.Dig
Tunnel.Ride = system.Ride
Tunnel.Seen = system.Seen
Tunnel.State = if Config.Home.On then system.State else function(_: any): any? -- sem a casa por dentro não há alçapão
	return nil
end
Tunnel.OnPlayerRemoving = system.Leave

-- a tampa de cada parada: o bueiro da fuga mais perto do meio da zona. O Bairro não tem bueiro de fuga: vale a tampa que já existe no asfalto
local function findMouths()
	local map = workspace:FindFirstChild("Map")
	local sewers = map and map:FindFirstChild("Sewers")
	local decor = map and map:FindFirstChild("AvenueDecor")
	local parts: { BasePart }, points: { Rules.Point } = {}, {}
	local function add(part: Instance, zone: number)
		if part:IsA("BasePart") then
			table.insert(parts, part)
			table.insert(points, { X = part.Position.X, Z = part.Position.Z, Zone = zone })
		end
	end
	for _, part in if sewers then sewers:GetChildren() else {} do
		add(part, tonumber(part:GetAttribute("Zone")) or 0)
	end
	for _, def in C.Stops do
		if not Rules.Spot(points, def.Zone) then
			for _, part in if decor then decor:GetDescendants() else {} do
				local x = if part:IsA("BasePart") and part.Name == "Manhole" then part.Position.X else math.huge
				if math.abs(x - Rules.Middle(def.Zone)) < Config.Map.ZoneLength / 2 then
					add(part, def.Zone)
				end
			end
		end
	end
	for stop, def in C.Stops do
		local index = Rules.Spot(points, def.Zone)
		if index then
			mouths[stop] = parts[index]
		else
			Tunnel.Warn("[Tunnel] a zona " .. def.Zone .. " não tem tampa: a parada dela não leva a lugar nenhum")
		end
	end
end

function Tunnel.Mouth(stop: number): BasePart?
	return mouths[stop]
end

-- o botão do alçapão: só a tela do dono o mostra, e quem abre o mapa é ela
local function prompt(home: Instance, hall: CFrame, index: number): Instance
	local L = HomeLayout.Tunnel
	local point = Instance.new("Part")
	point.Name = "TunnelPoint"
	point.Anchored = true
	point.CanCollide, point.CanTouch, point.CanQuery, point.CastShadow = false, false, false, false
	point.Transparency = 1
	point.Size = Vector3.new(1, 1, 1)
	point.CFrame = hall * CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0) * CFrame.new(0, C.PromptAt[1], C.PromptAt[2])
	local one = Instance.new("ProximityPrompt")
	one.Name = "TunnelPrompt"
	one.ActionText, one.ObjectText = "Ver linhas", "Doutor Tatu"
	one.HoldDuration = 0
	one.MaxActivationDistance = C.Prompt
	one.RequiresLineOfSight = false
	one:SetAttribute("For", "Owner")
	one:SetAttribute("PlotIndex", index)
	one:SetAttribute("ActionKey", "TUNNEL_LOOK")
	one:SetAttribute("ObjectKey", "TUNNEL_HATCH")
	one.Parent = point
	point.Parent = home
	return point
end

-- o alçapão só existe da casa de tijolo em diante: o botão nasce e some com o nível da casa
local function watch(home: Instance, hall: CFrame, index: number)
	local point: Instance? = nil
	local function fit()
		local want = (tonumber(home:GetAttribute("Level")) or 0) >= C.House
		if want and not point then
			point = prompt(home, hall, index)
		elseif not want and point then
			point:Destroy()
			point = nil
		end
	end
	home:GetAttributeChangedSignal("Level"):Connect(fit)
	fit()
end

function Tunnel.Init()
	findMouths()
	local homes = workspace:FindFirstChild("Homes")
	for index in if homes then Registry.Plots.Models() else {} do
		local home, hall = (homes :: Instance):FindFirstChild("Home" .. index), Registry.Home.Frame(index)
		if home and hall then
			watch(home, hall, index)
		end
	end
	Registry.Remotes.Tunnel.OnServerInvoke = function(player: Player, what: any, stop: any)
		if what == "Dig" then
			return Tunnel.Dig(player, stop)
		elseif what == "Ride" then
			return Tunnel.Ride(player, stop)
		elseif what == "Seen" then
			return true, Tunnel.Seen(player)
		end
		return false, nil
	end
end

return Tunnel
