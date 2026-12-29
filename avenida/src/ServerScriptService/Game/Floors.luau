--[[
	Floors (servidor): os ANDARES POR DENTRO da base (os números: Shared/FloorBook; as contas: Shared/FloorRules; as medidas: Shared/FloorLayout). Da Pedra (nível 4) em
	diante, um andar por minério em cima do salão, com o elevador, e no meio de cada um um monte daquele minério que enche sozinho.
	- Aqui: a colisão invisível de cada sala (Workspace.Homes.Home<n>.Floor<andar>) e do elevador do salão, os botões, o pedido do elevador (Remotes.Floors) e o monte. O
	  cenário é de cada tela, e só o do andar em que a pessoa está. Quem leva de um andar ao outro é o Game/Home (Ride); as regras de quem rouba são do Game/Invasion.
	- O monte é um relógio no save do dono (Floors.Since): desde quando ele enche. O dono recolhe o que tem; o ladrão leva num malote de invasão com a cor do minério. O que
	  volta (malote perdido, a polícia, a porta que fechou) volta para o monte.
	- A casa de um vizinho que está fora do jogo não tem andares: a ficha dele não diz quanto há neles.
	  Floors.OnPlot(player)                 - o Plots: a base ficou pronta ou foi refeita. Nascem os andares que o nível dá
	  Floors.OnRelease(index)               - a base ficou sem dono
	  Floors.TopOf(index)                   - o andar mais alto que ela tem agora (1 = só o salão)
	  Floors.Collect(player, andar)         - o dono recolhe: (deu?, chave do motivo?, quanto?)
	  Floors.Full(dono, andar)              - quanto está cheio (0 = vazio: não há o que levar)
	  Floors.Any(dono)                      - tem algum andar com o que levar?
	  Floors.Take(dono, ladrão, andar)      - esvazia o monte; devolve o registro do malote (Game/Carry) e quanto isso valia para o dono, ou nil
	  Floors.Back(m, dono, quanto, calado?) - o malote voltou (ou uma parte dele): o monte do dono cresce de novo
	  Floors.State(player)                  - { Worth, Zone } para o State
	  Floors.Make(deps)                     - as mesmas regras com o relógio e o save de fora (o spec do Lune usa falsos)
	FloorBook.On = false: nada disto liga, e a casa é a de antes.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Book = require(ReplicatedStorage.Shared.FloorBook)
local Config = require(ReplicatedStorage.Shared.Config)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local Layout = require(ReplicatedStorage.Shared.FloorLayout)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local Rules = require(ReplicatedStorage.Shared.FloorRules)
local Registry = require(script.Parent.Registry)

local Floors = {}

Floors.Warn = warn -- o spec troca

export type Deps = {
	Now: () -> number, -- segundos Unix
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Bonus: (player: any, amount: number) -> number, -- com os bônus da máquina dele
	Locked: (player: any) -> boolean, -- a casa está sendo invadida: o dono não esvazia nada (a regra do cofre)
	Pay: (player: any, amount: number) -> (),
	Changed: (player: any) -> (), -- um monte dele mudou: o atributo do terreno e o State
	Tell: (player: any, key: string, args: any?, kind: string) -> (),
	Log: (player: any, event: string, value: number, fields: { [string]: string }) -> (),
}

function Floors.Make(deps: Deps)
	local system = {}

	-- sem carregar, só-leitura ou já saindo: o que se pagasse agora se perderia
	local function dataOf(player: any): any
		local profile = if player then deps.Profile(player) else nil
		return if type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	-- o save em ordem, com um relógio para cada andar que a base tem hoje: o andar que acabou de nascer começa vazio
	local function open(data: any): Rules.Save
		local save = Rules.Clean(data.Floors, LevelRules.Level(data), deps.Now())
		data.Floors = save
		return save
	end

	function system.Open(player: any)
		local data = dataOf(player)
		if data then
			open(data)
		end
	end

	function system.Full(owner: any, floor: any): number
		local data = dataOf(owner)
		if not data or not Rules.Has(LevelRules.Level(data), floor) then
			return 0
		end
		local fill = Rules.Fill(open(data), floor, deps.Now())
		return if fill >= Book.Least then fill else 0
	end

	function system.Any(owner: any): boolean
		local data = dataOf(owner)
		local save = if data then open(data) else { Since = {} }
		for i in save.Since do
			if Rules.Fill(save, i + 1, deps.Now()) >= Book.Least then
				return true
			end
		end
		return false
	end

	function system.Collect(player: any, floor: any): (boolean, string?, number?)
		local data = dataOf(player)
		if not data or not Rules.Has(LevelRules.Level(data), floor) then
			return false, nil, nil
		elseif deps.Locked(player) then
			return false, "FLOOR_LOCKED", nil
		end
		local fill = Rules.Take(open(data), floor, deps.Now())
		if fill <= 0 then
			return false, "FLOOR_EMPTY", nil
		end
		-- o relógio e o dinheiro na mesma hora, sem esperar por nada: um save no meio nunca grava um lado sem o outro
		local amount = math.floor(deps.Bonus(player, Rules.Own(LevelRules.Level(data), floor, fill)))
		deps.Pay(player, amount)
		deps.Changed(player)
		deps.Log(player, Book.Event, amount, { minerio = Rules.Ore(floor).Id })
		return true, nil, amount
	end

	function system.Take(owner: any, thief: any, floor: any): (any?, number)
		local data, mine = dataOf(owner), dataOf(thief)
		if not data or not mine or owner == thief or not Rules.Has(LevelRules.Level(data), floor) then
			return nil, 0
		end
		local fill = Rules.Take(open(data), floor, deps.Now())
		if fill <= 0 then
			return nil, 0
		end
		local bag = Rules.Bag(floor, Rules.Zone(mine), fill)
		deps.Changed(owner)
		-- Per = quanto do monte volta por dinheiro de rua: o malote que volta pela metade (a fuga da cadeia) devolve metade
		return { Kind = "invasion", Floor = floor, Amount = bag.Amount, Rate = bag.Rate, Per = fill / bag.Amount }, Rules.Own(LevelRules.Level(data), floor, fill)
	end

	function system.Back(m: any, owner: any, amount: number, quiet: boolean?): boolean
		local data = dataOf(owner)
		if not data or type(m) ~= "table" or type(m.Per) ~= "number" or type(amount) ~= "number" or not Rules.Has(LevelRules.Level(data), m.Floor) then
			return false
		end
		Rules.Back(open(data), m.Floor, amount * m.Per, deps.Now())
		deps.Changed(owner)
		if not quiet then
			deps.Tell(owner, "FLOOR_BACK", { ore = Rules.Ore(m.Floor).Id }, "good")
		end
		return true
	end

	function system.State(player: any): any
		local data = dataOf(player)
		if not data or not Rules.On() then
			return nil
		end
		local worth, level = {}, LevelRules.Level(data)
		for floor = 2, Rules.Top(level) do
			table.insert(worth, math.floor(deps.Bonus(player, Rules.Own(level, floor, 1))))
		end
		return { Worth = worth, Zone = Rules.Zone(data) }
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- um erro daqui nunca atrapalha a invasão, a entrega nem o State
local function safe(name: string, otherwise: any?): (...any) -> ...any
	return function(...)
		if not system then
			return otherwise
		end
		local got = table.pack(pcall(system[name], ...))
		if not got[1] then
			Floors.Warn("[Floors] " .. name .. " falhou:", got[2])
			return otherwise
		end
		return table.unpack(got, 2, got.n)
	end
end

Floors.Full = safe("Full", 0)
Floors.Any = safe("Any", false)
Floors.Collect = safe("Collect", false)
Floors.Take = safe("Take")
Floors.Back = safe("Back", false)
Floors.State = safe("State")

local tops: { [number]: number } = {} -- o andar mais alto de cada base que está de pé
local rooms: { [number]: { [number]: Model } } = {} -- as salas (e, no 1, o elevador do salão)

function Floors.TopOf(index: number): number
	return tops[index] or 1
end

-- um botão numa peça invisível. Quem vê cada um é o PromptFilter da tela (For, PlotIndex); quem pode, o servidor confere no pedido
local function pointAt(parent: Instance, name: string, at: CFrame, size: Vector3?): BasePart
	local point = Instance.new("Part")
	point.Name = name
	point.Anchored = true
	point.CanCollide, point.CanTouch, point.CanQuery, point.CastShadow = false, false, false, false
	point.Transparency = 1
	point.Size = size or Vector3.new(1, 1, 1)
	point.CFrame = at
	point.Parent = parent
	return point
end

local function promptOn(point: BasePart, name: string, index: number, who: string, action: string, object: string, texts: { string }, hold: number, far: number): ProximityPrompt
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = name
	prompt.ActionText, prompt.ObjectText = texts[1], texts[2]
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = hold, far, false
	prompt:SetAttribute("For", who)
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", action)
	prompt:SetAttribute("ObjectKey", object)
	prompt.Parent = point
	return prompt
end

-- a porta do elevador: quem abre a janela dos andares é a tela
local function liftPoint(parent: Instance, frame: CFrame, index: number)
	promptOn(pointAt(parent, "LiftPoint", frame * CFrame.new(0, 3.2, -0.4)), "LiftPrompt", index, "All", "LIFT_CALL", "LIFT", { "Escolher andar", "Elevador" }, 0, Book.Ride.Prompt)
end

-- o monte: o botão do dono e o do ladrão, na mesma peça
local function pilePoint(parent: Instance, frame: CFrame, index: number, floor: number)
	local P = Layout.Pedestal
	local point = pointAt(parent, "PilePoint", frame * CFrame.new(P.X, P.Top + 0.9, P.Z), Vector3.new(5, 2.2, 5)) -- do tamanho do monte: as mãos de quem segura encostam nele
	local prompt = promptOn(point, "TakePrompt", index, "Owner", "FLOOR_TAKE", "ORE_" .. Rules.Ore(floor).Id, { "Recolher", "Tesouro" }, Book.Hold.Own, Book.Prompt)
	local since: { [Player]: number } = {} -- quem está segurando, desde quando: o tempo é conferido aqui também
	prompt.PromptButtonHoldBegan:Connect(function(who: Player)
		since[who] = os.clock()
	end)
	prompt.PromptButtonHoldEnded:Connect(function(who: Player)
		local from = since[who]
		task.defer(function() -- (o Triggered pode chegar logo depois)
			if since[who] == from then
				since[who] = nil
			end
		end)
	end)
	prompt.Triggered:Connect(function(who: Player)
		local from = since[who]
		since[who] = nil
		if from and os.clock() - from >= Book.Hold.Own * Config.Invasion.HoldTolerance then
			Floors.Gather(who, index, floor)
		end
	end)
	if Registry.Invasion then
		Registry.Invasion.AttachFloor(index, floor, point)
	end
end

-- o dono segurou até o fim: está mesmo lá, na frente dele?
function Floors.Gather(player: Player, index: number, floor: number)
	local hall, root = Registry.Home.Frame(index), player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (hall and root and root:IsA("BasePart")) or Registry.Plots.IndexOf(player) ~= index or Registry.Home.InsideOf(player) ~= index or Registry.Home.FloorOf(player) ~= floor then
		return
	end
	local at = hall:PointToObjectSpace(root.Position)
	if (player.Character :: Model):GetAttribute("Knocked") == true or not Rules.NearPile(floor, at.X, at.Y, at.Z) or not Registry.RateLimit.Allow(player, "Floors", Book.Ride.Rate) then
		return
	end
	local ok, why, amount = Floors.Collect(player, floor)
	if ok then
		Registry.Remotes.NotifyPlayer(player, "COLLECTED", { amount = amount }, "good")
	elseif why then
		Registry.Remotes.NotifyPlayer(player, why, nil, "bad")
	end
end

local function frameOf(index: number, floor: number): CFrame?
	local hall = Registry.Home.Frame(index)
	if not hall then
		return nil
	elseif floor > 1 then
		return hall * CFrame.new(0, Rules.Up(floor), Layout.Z)
	end
	local at = HomeLayout.Lift
	return hall * CFrame.new(at.X, 0, at.Z) * CFrame.Angles(0, math.rad(at.Yaw), 0)
end

-- o servidor só põe a colisão, que não se vê, e os botões. floor 1 = o elevador do salão
local function build(home: Instance, index: number, floor: number): Model?
	local frame = frameOf(index, floor)
	if not frame then
		return nil
	end
	local model = Instance.new("Model")
	model.Name = "Floor" .. floor
	model:SetAttribute("Floor", floor)
	for _, box in if floor == 1 then Rules.LiftSolids() else Rules.Solids() do
		Registry.Home.Solid(model, frame, box)
	end
	liftPoint(model, frame, index)
	if floor > 1 then
		pilePoint(model, frame, index, floor)
	end
	model.Parent = home
	return model
end

-- põe de pé os andares até `top` e tira os que passam dele
local function fit(index: number, top: number)
	local homes = workspace:FindFirstChild("Homes")
	local home = homes and homes:FindFirstChild("Home" .. index)
	if not home then
		return
	end
	local list = rooms[index] or {}
	rooms[index], tops[index] = list, top
	for floor, model in table.clone(list) do
		if top == 1 or floor > top then
			model:Destroy()
			list[floor] = nil
		end
	end
	for floor = 1, if top > 1 then top else 0 do
		if not list[floor] then
			list[floor] = build(home, index, floor) :: Model
		end
	end
	home:SetAttribute("Floors", top)
	Registry.Home.OnFloors(index)
end

function Floors.OnPlot(player: any)
	local index = Registry.Plots.IndexOf(player)
	local data = if index then Registry.Plots.SaveOf(player) else nil
	if not system or not index or not data then
		return
	end
	if NeighborRules.Away(player) then
		fit(index, 1)
		return
	end
	system.Open(player)
	local top = Rules.Top(LevelRules.Level(data))
	if top ~= Floors.TopOf(index) then
		fit(index, top)
		Registry.Plots.SetSignAttributes(player)
	end
end

function Floors.OnRelease(index: number)
	if system and Floors.TopOf(index) > 1 then
		fit(index, 1)
	end
end

function Floors.Init()
	if not Rules.On() then
		return
	end
	system = Floors.Make({
		Now = function()
			return math.floor(workspace:GetServerTimeNow())
		end,
		Profile = function(player)
			return if NeighborRules.Away(player) then nil else Registry.Data.Get(player)
		end,
		Bonus = function(player, amount)
			return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
		end,
		Locked = function(player)
			return Registry.Invasion ~= nil and Registry.Invasion.VaultLocked(player)
		end,
		Pay = function(player, amount)
			Registry.Economy.AddWallet(player, amount)
			if Registry.Ranking then -- dinheiro ganho conta na semana, como o da máquina
				local ok, err = pcall(Registry.Ranking.Earned, player, amount)
				if not ok then
					Floors.Warn("[Floors] Ranking.Earned falhou:", err)
				end
			end
		end,
		Changed = function(player)
			Registry.Plots.SetSignAttributes(player)
			Registry.Economy.Push(player)
		end,
		Tell = function(player, key, args, kind)
			if player.Parent then
				Registry.Remotes.NotifyPlayer(player, key, args, kind)
			end
		end,
		Log = function(player, event, value, fields)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value, fields)
			end
		end,
	})
	Registry.Remotes.Floors.OnServerInvoke = function(player: Player, what: any, floor: any): (boolean, string?, number?)
		if what ~= "Ride" or not Registry.RateLimit.Allow(player, "Lift", Book.Ride.Rate) then
			return false, nil, nil
		end
		return Registry.Home.Ride(player, floor)
	end
end

return Floors
