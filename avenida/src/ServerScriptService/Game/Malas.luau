--[[
	Malas (servidor): as malas trancadas (Config.Malas; as contas no Shared/MalaRules). Tudo que vale é decidido aqui: se o roubo dá mala, qual,
	quando ela abre e o que sai. A tela só mostra.
	- O sorteio é no Carry.Give de um roubo novo (caixa, vitrine, museu e todo golpe que entregar um malote por ele), uma vez por golpe: a mala fica
	  escrita no registro do malote (m.Mala). Caiu, caiu junto; quem pega o malote do chão leva; com a polícia, some.
	- A mala conta no save na hora em que é dada (as do começo e a devida depois de doze entregas não se repetem se outra conta a leva). Sumiu sem
	  ninguém ficar com ela: a conta de quem a ganhou volta.
	- Entregou em casa (Carry): vai para o primeiro lugar livre da bancada, com a hora em que abre no save. O tempo corre com a pessoa fora.
	- Abrir é na bancada do Zé Gazua, dentro da casa dela (Remotes.Malas). De dois pedidos juntos, só o primeiro acha a mala.
	  Malas.Roll(player, m)          - sorteia; escreve m.Mala, m.MalaFor (quem ganhou), m.MalaStart (é uma das do começo) e m.MalaDry. Devolve a mala, ou nil
	  Malas.Gone(m, dono?)           - o malote sumiu e ninguém ficou com a mala dele (a polícia, o tempo no chão, a bancada cheia, o dono saiu do jogo)
	  Malas.Popped(player, peça)     - o roubo foi nesta peça: é dela que a mala salta para a mão, na tela de todos
	  Malas.OnDelivered(player, m)   - { Kind, Slot, Ready, Time }, { Kind, Full = true } (não coube) ou nil (sem mala): vai no aviso da entrega
	  Malas.Open(player, lugar)      - (true, { Kind, Slot, Money, Extra, Find?, New, Rich, All }) ou (false, chave do motivo?)
	  Malas.State(player)            - { Worth = { [mala] = quanto ela pagaria agora } } para o State; as malas e os achados vão no atributo Malas do
	                                   terreno (MalaRules.Encode), que quem visita também vê
	  Malas.Make(deps)               - as mesmas regras com o relógio, a sorte, o perfil e os envios de fora (o spec do Lune usa falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local Rules = require(ReplicatedStorage.Shared.MalaRules)
local Registry = require(script.Parent.Registry)

local Malas = {}

local C = Config.Malas

Malas.Warn = warn -- o spec troca

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Owner: (userId: number) -> any?, -- quem tem este UserId, se está no servidor
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Near: (player: any) -> boolean, -- está dentro da casa dele, perto da bancada?
	Now: () -> number, -- segundos Unix
	Rand: () -> number, -- de 0 a 1
	Pay: (player: any, amount: number) -> number, -- com o bônus de dinheiro que ele tem agora (Game/Bonus, "Farm")
	Kept: (player: any, got: Rules.Got) -> (), -- a mala já está na bancada: mostrar
	Done: (player: any, out: any) -> (), -- já está pago no save: gravar, placar, State
}

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Malas.Make(deps: Deps)
	local system = {}
	local heists: { [number]: { [string]: number } } = {} -- por UserId (sair e voltar não faz um golpe novo): os golpes já sorteados (Rules.Once)

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	local function after(fn: (any, any) -> (), player: any, value: any)
		local ok, err = pcall(fn, player, value)
		if not ok then
			Malas.Warn("[Malas] o depois falhou:", err)
		end
	end

	function system.Roll(player: any, m: any): string?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local id = player.UserId
		heists[id] = heists[id] or {}
		if not Rules.Once(heists[id], m, deps.Now()) then
			return nil
		end
		local delivered = tonumber(type(data.Stats) == "table" and data.Stats.Delivered) or 0
		local state = Rules.Clean(data.Malas)
		local draw = Rules.Roll(state, m, delivered, deps.Rand)
		if not draw then
			return nil
		end
		data.Malas = state
		m.Mala, m.MalaFor, m.MalaStart, m.MalaDry = draw.Kind, id, draw.Start, draw.Dry
		return draw.Kind
	end

	-- `owner`: quem a ganhou, quando ele já está saindo do servidor
	function system.Gone(m: any, owner: any?)
		if type(m) ~= "table" or not m.Mala then
			return
		end
		m.Mala = nil -- uma vez só
		local who = owner or (m.MalaFor and deps.Owner(m.MalaFor))
		local data = if who then dataOf(who) else nil
		if data then
			local state = Rules.Clean(data.Malas)
			Rules.Back(state, m)
			data.Malas = state
		end
	end

	function system.OnDelivered(player: any, m: any): Rules.Got?
		if heists[player.UserId] then
			Rules.Home(heists[player.UserId], m)
		end
		local data = dataOf(player)
		if not data then
			return nil
		end
		local state = Rules.Clean(data.Malas)
		local got = Rules.Deliver(state, m, player.UserId, deps.Now())
		data.Malas = state
		if got and got.Full then
			system.Gone(m)
		elseif got then
			after(deps.Kept, player, got)
		end
		return got
	end

	function system.Open(player: any, slot: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data = dataOf(player)
		if not data then
			return false, nil
		elseif not deps.Near(player) then
			return false, "MALA_FAR"
		end
		local state = Rules.Clean(data.Malas)
		local prize, why = Rules.Open(state, slot, deps.Now(), Formulas.FarmIncome(data.Farm), Rules.Zone(data.Weapons), deps.Rand)
		if not prize then
			return false, why
		end
		local out: any = table.clone(prize :: any)
		out.Money, out.Extra = deps.Pay(player, prize.Money), deps.Pay(player, prize.Extra)
		-- daqui até a carteira nada espera: um save no meio nunca grava um lado sem o outro
		data.Malas = state
		data.Wallet += out.Money + out.Extra
		after(deps.Done, player, out)
		return true, out
	end

	function system.State(player: any): any?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local income, zone = Formulas.FarmIncome(data.Farm), Rules.Zone(data.Weapons)
		local worth = {}
		for _, kind in Rules.Kinds do
			worth[kind] = deps.Pay(player, Rules.Money(kind, income, zone))
		end
		return { Worth = worth }
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		Malas.Warn("[Malas] " .. what .. " falhou:", err)
	end
end

local function log(player: Player, event: string, value: number, fields: { [string]: string })
	if Registry.Analytics then
		Registry.Analytics.Log(player, event, value, fields)
	end
end

local function near(player: Player): boolean
	local index = Registry.Plots.IndexOf(player)
	local hall = if index then Registry.Home.Frame(index) else nil
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (hall and root and root:IsA("BasePart")) or Registry.Home.InsideOf(player) ~= index then
		return false
	end
	local bench = hall * CFrame.new(HomeLayout.Malas.X, 0, HomeLayout.Malas.Z)
	return (root.Position - bench.Position).Magnitude <= C.Reach
end

local system = Malas.Make({
	Profile = function(player)
		return Registry.Data.Get(player)
	end,
	Owner = function(userId)
		return Registry.Carry.PlayerOf(userId)
	end,
	Allow = function(player)
		return Registry.RateLimit.Allow(player, "Malas", C.Rate)
	end,
	Near = near,
	Now = os.time,
	Rand = function()
		return Random.new():NextNumber()
	end,
	Pay = function(player, amount)
		return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
	end,
	Kept = function(player, got)
		try("Plots.SetSignAttributes", Registry.Plots.SetSignAttributes, player) -- a bancada de quem está vendo a casa
		log(player, C.EventGot, got.Time, { mala = got.Kind })
	end,
	Done = function(player, out)
		task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		try("Plots.SetSignAttributes", Registry.Plots.SetSignAttributes, player)
		if Registry.Ranking then -- dinheiro ganho conta na semana, como o da máquina
			try("Ranking.Earned", Registry.Ranking.Earned, player, out.Money + out.Extra)
		end
		if Registry.Economy then
			try("Economy.Push", Registry.Economy.Push, player)
		end
		log(player, C.Event, out.Money + out.Extra, { mala = out.Kind, achado = tostring(out.Find or "nenhum") })
	end,
})

-- sem a casa por dentro não há bancada: ninguém ganha uma mala que não teria onde abrir
Malas.Roll = if Config.Home.On then system.Roll else function(_: any, _: any): string?
	return nil
end
Malas.Gone = system.Gone
Malas.OnDelivered = system.OnDelivered
Malas.Open = system.Open
Malas.State = system.State

function Malas.Popped(player: Player, at: Instance)
	local character = player.Character
	local m = if Registry.Carry then Registry.Carry.Get(player) else nil
	if character and m and m.Mala and at:IsA("PVInstance") then
		character:SetAttribute("MalaFrom", at:GetPivot().Position)
	end
end

-- o botão da bancada em cada casa: só a tela do dono o mostra, e quem abre o painel é ela
local function prompt(home: Instance, hall: CFrame, index: number)
	local L = HomeLayout.Malas
	local point = Instance.new("Part")
	point.Name = "MalaPoint"
	point.Anchored = true
	point.CanCollide, point.CanTouch, point.CanQuery, point.CastShadow = false, false, false, false
	point.Transparency = 1
	point.Size = Vector3.new(1, 1, 1)
	point.CFrame = hall * CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0) * CFrame.new(0, C.PromptAt[1], C.PromptAt[2])
	local one = Instance.new("ProximityPrompt")
	one.Name = "MalaPrompt"
	one.ActionText, one.ObjectText = "Ver malas", "Zé Gazua"
	one.HoldDuration = 0
	one.MaxActivationDistance = C.Prompt
	one.RequiresLineOfSight = false
	one:SetAttribute("For", "Owner")
	one:SetAttribute("PlotIndex", index)
	one:SetAttribute("ActionKey", "MALA_LOOK")
	one:SetAttribute("ObjectKey", "MALA_BENCH")
	one.Parent = point
	point.Parent = home
end

function Malas.Init()
	local homes = workspace:FindFirstChild("Homes")
	for index in if homes then Registry.Plots.Models() else {} do
		local home, hall = (homes :: Instance):FindFirstChild("Home" .. index), Registry.Home.Frame(index)
		if home and hall then
			prompt(home, hall, index)
		end
	end
	Registry.Remotes.Malas.OnServerInvoke = function(player: Player, slot: any)
		return Malas.Open(player, slot)
	end
end

return Malas
