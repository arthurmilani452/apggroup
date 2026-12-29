--[[
	Cofrao (servidor): o golpe do Banco Cofrão, na zona 6 (Workspace.BigHeists.Cofrao, builder/cofrao.py). Os números estão no Config.BigHeists.Cofrao
	e no Config.Cofrao; as contas, no Shared/CofraoRules. Sem o prédio no mapa (a zona 6 ainda não abriu) nada daqui roda.
	Um golpe por servidor: segurar E na porta redonda põe a furadeira. Quem fica de pé perto da porta fura junto, mais depressa; o botão ESFRIAR
	não deixa ela ferver. A porta abre, o alarme toca e o cofre fica aberto por Open segundos: cada pessoa pega as SUAS pilhas passando por cima, e
	cada pilha entra no mesmo malote (Game/Carry), que paga na base. No fim o tubo cospe na praça quem ainda está dentro, com o malote.
	Furar, qualquer um fura; levar dinheiro, só quem terminou o tutorial e tem a arma e a velocidade que o golpe pede (CofraoRules.May). Quem não pode é avisado uma
	vez por golpe, já na furadeira, e o Carry faz a mesma pergunta a quem pega do chão um malote daqui.
	A tela não decide nada. O que ela mostra vem de atributos no modelo (quem entra depois também vê): State, Until, Progress, Rate, Heat, Warm,
	Stall, Crew e Stamp (o CofraoRules.View; as horas são do Workspace:GetServerTimeNow) e, em cada jogador, CofraoMask (as pilhas que ele já pegou)
	e CofraoBarred (a chave do aviso de quem não pode levar nada; vazio para quem pode).
	Eventos (só para quem viaja): "CofraoTube" { Seconds } (o tubo engoliu) e "CofraoSpit" { Velocity } (cuspiu: a tela dele, dona do corpo, dá o voo).
	Pedidos, pelo remoto Cofrao: ("Cool") e ("Grab", i).
	Os dois robôs são do Game/Guards; daqui sai a lista de quem eles podem pegar: quem está furando, ou carregando, dentro do saguão.
	O miolo do Banco no Blender (Config.Cofrao.Inside: o cofre por dentro, o relógio, a montanha, a furadeira e as pilhas) mora no ServerStorage
	(ModelNames.ServerOnly) e é emprestado: começou o golpe, uma cópia de cada um vai para o Models3D de todos; acabou, sai.
	  Cofrao.Begin(player)               o prompt da porta
	  Cofrao.Ask(player, kind, value?)   um pedido da tela (nada do que chega é confiável)
	  Cofrao.Prey(): { player }          de quem os robôs vão atrás agora
	  Cofrao.Step(now)                   um passo do laço
	  Cofrao.Source                      a conferência ao vivo entrega por aqui os jogadores de mentira
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local CofraoRules = require(ReplicatedStorage.Shared.CofraoRules)
local NoteRules = require(ReplicatedStorage.Shared.NoteRules)
local Registry = require(script.Parent.Registry)

local Cofrao = {}

local C = Config.Cofrao
local ID = C.Id
local B = Config.BigHeists[ID]
local JUMP = Config.NoteRain.Jump -- andou mais que isto num passo: foi levado de um lugar a outro
local BAGS = 1 -- de quanto em quanto tempo os malotes caídos no cofre trancado são levados para a praça (s)

type Bank = { model: Model, frame: CFrame, register: BasePart, block: BasePart, leaf: BasePart? }
type Spot = { root: BasePart, character: Model, at: Vector3, up: boolean } -- at = no quadro do prédio; up = de pé
type Trip = { root: BasePart, character: Model, at: number, order: number }

local bank: Bank? = nil
local run = CofraoRules.New(0)
local spots: { [any]: Spot } = {} -- onde está cada um, no último passo
local since: { [any]: number } = {} -- desde quando cada um fura (os robôs demoram a perceber)
local near: { [any]: boolean } = {} -- quem está na porta, furando
local sneaky: { [any]: boolean } = {} -- veio pelo bueiro e ainda não passou na frente dos robôs
local lasts: { [any]: Vector3 } = {} -- onde estava no passo de antes (só com o cofre aberto)
local masks: { [any]: number } = {} -- as pilhas que cada um já pegou nesta abertura
local robbed: { [any]: boolean } = {} -- este golpe já contou para ele
local told: { [any]: boolean } = {} -- já ouviu, neste golpe, por que a pilha não vem: falta a arma ou o tutorial, ou é outro malote nas costas
local trips: { [any]: Trip } = {} -- dentro do tubo
local lent: { [string]: Instance } = {} -- os modelos do miolo que estão com as telas
local sentAt, baggedAt = 0, 0
local sentCrew = 0

Cofrao.Source = nil :: (() -> { any })?

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function people(): { any }
	return if Cofrao.Source then Cofrao.Source() else Players:GetPlayers()
end

local function notify(player: any, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function send(player: any, kind: string, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, kind, data)
	end
end

local function spotOf(player: any): Spot?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (bank and root and root:IsA("BasePart") and character.Parent) then
		return nil
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local up = character:GetAttribute("Knocked") ~= true and (humanoid == nil or humanoid.Health > 0) and not (Registry.Escape and Registry.Escape.IsHidden(player))
		and not (Registry.Race and Registry.Race.IsRacing(player)) -- na corrida não se rouba
	return { root = root, character = character, at = bank.frame:PointToObjectSpace(root.Position), up = up }
end

local function atDoor(spot: Spot): boolean
	return spot.up and CofraoRules.AtDoor(spot.at.X, spot.at.Y, spot.at.Z)
end

local function saveOf(player: any): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

-- pode levar dinheiro daqui? O que falta a quem não pode fica escrito nele, para a tela
local function check(player: any): (boolean, string?)
	local ok, missing = CofraoRules.May(saveOf(player))
	player:SetAttribute("CofraoBarred", missing)
	return ok, missing
end

-- a mesma pergunta, dizendo o que falta: uma vez por golpe
local function may(player: any): boolean
	local ok, missing = check(player)
	if missing and not told[player] then
		told[player] = true
		notify(player, missing, nil, "bad")
	end
	return ok
end

-- entrou para a turma da furadeira. Quem não vai poder levar nada fica sabendo agora, e não com o cofre já aberto
local function join(player: any, now: number)
	near[player] = true
	if not since[player] then
		since[player] = now
		may(player)
	end
end

local function carrying(player: any): boolean
	return Registry.Carry ~= nil and Registry.Carry.IsCarrying(player)
end

-- leva o personagem inteiro, com a raiz em `to`, e conta ao Carry (o antitrapaça do malote não pode achar que foi teleporte)
local function move(player: any, character: Model, root: BasePart, to: CFrame)
	local from = root.Position
	character:PivotTo(to * root.CFrame:ToObjectSpace(character:GetPivot()))
	root.AssemblyLinearVelocity, root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
	if Registry.Carry and Registry.Carry.Shift then
		Registry.Carry.Shift(player, root.Position - from)
	end
end

---------------------------------------------------------------------
-- O que a tela lê
---------------------------------------------------------------------

local function publish(now: number)
	if not bank then
		return
	end
	local v = CofraoRules.View(run)
	for name, value in {
		State = v.Phase, Until = v.Until, Stall = v.StallUntil, Crew = v.Crew, Progress = v.Progress, Rate = v.Rate, Heat = v.Heat, Warm = v.Warm, Stamp = v.Stamp,
	} do
		bank.model:SetAttribute(name, value)
	end
	bank.register:SetAttribute("Closed", run.Phase ~= "Ready") -- o prompt de furar só existe com a porta livre
	-- a hora de reabrir, para o celular e a placa da porta
	bank.register:SetAttribute("ReopenAt", if run.Phase == "Closed" then run.Until elseif run.Phase == "Closing" then run.Until + B.Reopen else 0)
	sentAt, sentCrew = now, run.Crew
end

---------------------------------------------------------------------
-- A porta
---------------------------------------------------------------------

local function leafFree(leaf: BasePart): boolean
	for _, part in Workspace:GetPartBoundsInBox(leaf.CFrame, leaf.Size) do
		local owner = part:FindFirstAncestorWhichIsA("Model")
		while owner do
			if owner:FindFirstChildOfClass("Humanoid") then
				return false
			end
			owner = owner:FindFirstAncestorWhichIsA("Model")
		end
	end
	return true
end

-- fechada, o vão é parede; aberta, a folha é que vira, quando não há ninguém no lugar dela
local function doors(b: Bank)
	local open = run.Phase == "Open"
	if b.block.CanCollide == open then
		b.block.CanCollide, b.block.CanQuery = not open, not open
	end
	local leaf = b.leaf
	if leaf and leaf.CanCollide ~= open and (not open or leafFree(leaf)) then
		leaf.CanCollide, leaf.CanQuery = open, open
	end
end

---------------------------------------------------------------------
-- As pilhas
---------------------------------------------------------------------

-- a primeira pilha deste golpe: o mesmo que o caixa de uma loja faz
local function count(player: any, b: Bank)
	if robbed[player] then
		return
	end
	robbed[player] = true
	local ok, err = pcall(function()
		Registry.Shops.Robbed(player, ID, b.register)
		if Registry.Missions then
			Registry.Missions.Count(player, "Caixas", 1)
		end
		if Registry.Tutorial and Registry.Tutorial.OnEvent then
			Registry.Tutorial.OnEvent(player, "RegisterDone", { shop = ID })
		end
	end)
	if not ok then
		warn("[Cofrao] o aviso do roubo falhou:", err)
	end
	if Registry.Economy then
		Registry.Economy.Push(player)
	end
end

local function take(player: any, i: number)
	local b, carry = bank, Registry.Carry
	local mask = masks[player] or 0
	if not b or not carry or NoteRules.Has(mask, i) or not may(player) then
		return
	end
	local bag = carry.Get(player)
	if bag and bag.ShopId ~= ID then
		if not told[player] then
			told[player] = true
			notify(player, "ROB_CARRYING", nil, "bad")
		end
		return
	end
	local value = CofraoRules.Values[i]
	local load = CofraoRules.Weight((if bag then bag.Amount else 0) + value)
	masks[player] = NoteRules.Add(mask, i) -- a marca vem antes do dinheiro: um erro no meio nunca paga duas vezes
	local ok
	if bag then
		ok = carry.Add(player, value, load)
	else
		ok = carry.Give(player, { Kind = "shop", Amount = value, ShopId = ID, Load = load })
	end
	if not ok then
		masks[player] = mask -- nada entrou no malote: a pilha continua lá
		return
	end
	player:SetAttribute("CofraoMask", masks[player])
	count(player, b)
end

-- o que cada um pegou andando desde o passo de antes. Quem confere é a posição no servidor; a folga da rede fica para o pedido da tela (Grab)
local function sweep()
	for player, spot in spots do
		local before = lasts[player]
		lasts[player] = spot.at
		if trips[player] or not spot.up or spot.at.Y > C.High or not CofraoRules.InVault(spot.at.X, spot.at.Y, spot.at.Z) then
			continue
		end
		if not before or (spot.at - before).Magnitude > JUMP then
			before = spot.at
		end
		local a, b = { X = (before :: Vector3).X, Z = (before :: Vector3).Z }, { X = spot.at.X, Z = spot.at.Z }
		for _, i in CofraoRules.Touch(masks[player] or 0, a, b, C.Reach) do
			take(player, i)
		end
	end
end

---------------------------------------------------------------------
-- O tubo
---------------------------------------------------------------------

local function swallow(b: Bank, player: any, spot: Spot, now: number)
	local order = 1
	for _, trip in trips do
		order = math.max(order, trip.order + 1)
	end
	local seconds = C.Tube.Seconds + (order - 1) * C.Tube.Gap
	trips[player] = { root = spot.root, character = spot.character, at = now + seconds, order = order }
	local into = C.Tube.In
	spot.root.Anchored = true -- espera dentro do cano, onde ninguém vê nem alcança
	move(player, spot.character, spot.root, b.frame * CFrame.new(into[1], C.Tube.Pipe, into[3]))
	send(player, "CofraoTube", { Seconds = seconds })
end

local function spit(b: Bank, player: any, trip: Trip)
	trips[player], lasts[player] = nil, nil
	if player.Character ~= trip.character or not trip.character.Parent or not trip.root.Parent then
		return -- nasceu de novo no meio da viagem
	end
	local out = C.Tube.Out
	local mouth = b.frame * CFrame.new(out[1], out[2], out[3] - C.Tube.Clear) -- já do lado de fora, de costas para a parede
	move(player, trip.character, trip.root, mouth)
	if trip.character:GetAttribute("Knocked") ~= true then
		trip.root.Anchored = false -- o nocaute é dono da âncora dele
	end
	local x, y, z = CofraoRules.Launch(trip.order, Workspace.Gravity)
	send(player, "CofraoSpit", { Velocity = b.frame:VectorToWorldSpace(Vector3.new(x, y, z)) }) -- sem a tela dele, cai de pé na frente do tubo
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients("CofraoSpit", mouth.Position, { Look = mouth.LookVector })
	end
	notify(player, "COFRAO_TUBE", nil, "good")
end

-- malote caído lá dentro com a porta fechada: vai para a praça, onde o tubo solta as pessoas
local function freeBags(b: Bank)
	local folder = Workspace:FindFirstChild("Drops")
	local n = 0
	for _, bag in if folder then folder:GetChildren() else {} do
		if bag:IsA("Model") then
			local at = b.frame:PointToObjectSpace(bag:GetPivot().Position)
			if CofraoRules.InVault(at.X, at.Y, at.Z) then
				n += 1
				local land = C.Tube.Land
				bag:PivotTo(b.frame * CFrame.new(land[1] + (n % 3 - 1) * 3, land[2] + Config.Carry.DropLift, land[3] - 3 * (n // 3)))
			end
		end
	end
end

---------------------------------------------------------------------
-- O miolo
---------------------------------------------------------------------

-- Com o golpe correndo, cada tela precisa dos modelos para desenhar a furadeira e as pilhas, e o Swaps troca por eles o cofre, o relógio e a
-- montanha de blocos (uma vez só: o que ele pôs no prédio fica). Quem manda é a fase, a cada passo: acabe o golpe como acabar, no fim ou no meio,
-- as cópias saem; e o modelo que o Models só carregou depois entra no passo seguinte. As peças dos robôs não vão: quem as veste é o servidor
local function lend(on: boolean)
	local store, shared = ServerStorage:FindFirstChild("Models3D"), ReplicatedStorage:FindFirstChild("Models3D")
	for _, name in C.Inside do
		local copy = lent[name]
		if copy and not on then
			copy:Destroy()
			lent[name] = nil
		elseif on and not copy and store and shared and not shared:FindFirstChild(name) then
			local model = store:FindFirstChild(name)
			if model then
				local new = model:Clone()
				new.Parent = shared
				lent[name] = new
			end
		end
	end
end

---------------------------------------------------------------------
-- O golpe
---------------------------------------------------------------------

local HAPPENS: { [string]: (b: Bank) -> () } = {
	alone = function()
		for player in since do
			notify(player, "COFRAO_ALONE", nil, "bad")
		end
	end,
	reset = function()
		for player in since do
			notify(player, "COFRAO_RESET", nil, "bad")
		end
		table.clear(since)
	end,
	opening = function()
		table.clear(since)
		if Registry.Shops then
			Registry.Shops.StartAlarm(ID) -- a polícia vem: daqui para a frente é fuga
		end
	end,
	open = function()
		table.clear(masks)
		table.clear(robbed)
		table.clear(lasts)
		for _, player in people() do
			player:SetAttribute("CofraoMask", 0)
			check(player)
		end
	end,
	closing = function()
		for player, mask in masks do
			local taken = #C.Piles - NoteRules.Left(mask, #C.Piles)
			if taken > 0 and Registry.Analytics and Registry.Analytics.Log then
				Registry.Analytics.Log(player, C.Event, taken)
			end
		end
	end,
}

function Cofrao.Step(now: number)
	local b = bank
	if not b then
		return
	end
	table.clear(spots)
	table.clear(near)
	local crew = 0
	for _, player in people() do
		local spot = spotOf(player)
		if not spot then
			continue
		end
		spots[player] = spot
		local at = spot.at
		if CofraoRules.InRoom(at.X, at.Y, at.Z) then
			sneaky[player] = true
		elseif sneaky[player] and not (CofraoRules.InLobby(at.X, at.Y, at.Z) and at.Z >= C.Robots.Front) and not CofraoRules.InVault(at.X, at.Y, at.Z) then
			sneaky[player] = nil
		end
		if run.Phase == "Drilling" and atDoor(spot) then
			crew += 1
			join(player, now)
		end
	end

	local events = CofraoRules.Step(run, now, crew)
	for _, event in events do
		local happen = HAPPENS[event]
		if happen then
			happen(b)
		end
	end
	doors(b)
	lend(run.Phase ~= "Closed" and run.Phase ~= "Ready")

	if run.Phase == "Open" then
		sweep()
	else
		-- ninguém fica preso: com a porta fechada, quem está lá dentro sai pelo tubo (o fim do tempo é este mesmo caso)
		for player, spot in spots do
			-- (o tonto espera acordar: enquanto isso a âncora dele é do Combat)
			if not trips[player] and CofraoRules.InVault(spot.at.X, spot.at.Y, spot.at.Z) and spot.character:GetAttribute("Knocked") ~= true then
				swallow(b, player, spot, now)
			end
		end
		if now - baggedAt >= BAGS then
			baggedAt = now
			freeBags(b)
		end
	end
	for player, trip in table.clone(trips) do
		if now >= trip.at then
			spit(b, player, trip)
		end
	end
	if #events > 0 or run.Crew ~= sentCrew or (run.Phase == "Drilling" and now - sentAt >= C.Resync) then
		publish(now)
	end
end

function Cofrao.Prey(): { any }
	local list = {}
	local now = Workspace:GetServerTimeNow()
	for player, spot in spots do
		if spot.up and not trips[player] and CofraoRules.InLobby(spot.at.X, spot.at.Y, spot.at.Z) then
			local drills = near[player] and since[player] ~= nil and CofraoRules.Noticed(since[player], sneaky[player] == true, now)
			if drills or carrying(player) then
				table.insert(list, player)
			end
		end
	end
	return list
end

function Cofrao.Begin(player: any)
	if not bank or (Registry.RateLimit and not Registry.RateLimit.Allow(player, "CofraoBegin", Config.Robbery.RateLimit)) then
		return
	end
	local now = Workspace:GetServerTimeNow()
	if run.Phase == "Closed" or run.Phase == "Closing" then
		local left = run.Until - now + (if run.Phase == "Closing" then B.Reopen else 0)
		notify(player, "COFRAO_CLOSED", { time = math.max(math.ceil(left), 1) }, "bad")
		return
	end
	-- o prompt pode ser disparado de longe por um cliente modificado
	local spot = spotOf(player)
	if not spot or (spot.root.Position - bank.register.Position).Magnitude > B.PromptDistance + Config.Robbery.DistanceSlack then
		return
	end
	if spot.character:GetAttribute("Knocked") == true then
		notify(player, "ROB_KNOCKED", nil, "bad")
		return
	end
	if carrying(player) then
		notify(player, "ROB_CARRYING", nil, "bad")
		return
	end
	if not atDoor(spot) or not CofraoRules.Start(run, now) then
		return -- outra pessoa já pôs a furadeira
	end
	lend(true) -- antes do aviso: a tela que vê a furadeira chegar já tem o modelo dela
	table.clear(since)
	table.clear(told)
	join(player, now)
	if Registry.Escape and Registry.Escape.Reveal then
		Registry.Escape.Reveal(player) -- roubar acaba com o sumiço da fumaça
	end
	if Registry.Analytics and Registry.Analytics.OnRegisterStarted then
		local ok, err = pcall(Registry.Analytics.OnRegisterStarted, player, ID)
		if not ok then
			warn("[Cofrao] Analytics falhou:", err)
		end
	end
	publish(now)
end

function Cofrao.Ask(player: any, kind: any, value: any)
	if not bank or (Registry.RateLimit and not Registry.RateLimit.Allow(player, "Cofrao", C.AskRate)) then
		return
	end
	local spot = spotOf(player)
	if not spot or not spot.up or trips[player] then
		return
	end
	if kind == "Cool" then
		local now = Workspace:GetServerTimeNow()
		if CofraoRules.AtDoor(spot.at.X, spot.at.Y, spot.at.Z) and CofraoRules.Cool(run, now) then
			publish(now)
		end
	elseif kind == "Grab" and run.Phase == "Open" and type(value) == "number" then
		local pile = CofraoRules.Points[value]
		if pile and spot.at.Y <= C.High and math.sqrt((spot.at.X - pile.X) ^ 2 + (spot.at.Z - pile.Z) ^ 2) <= C.Reach + Config.NoteRain.Slack then
			take(player, value)
		end
	end
end

function Cofrao.OnPlayerRemoving(player: any)
	for _, list in { spots, since, near, sneaky, lasts, masks, robbed, told, trips } :: { any } do
		list[player] = nil
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

local function sewers(model: Model)
	local folder = model:FindFirstChild("Sewers")
	local street, room = folder and folder:FindFirstChild("Street"), folder and folder:FindFirstChild("Room")
	if not (street and room and Registry.Escape and Registry.Escape.AddPair) then
		return
	end
	Registry.Escape.AddPair(street, room, {
		Wait = C.Sewer.Wait,
		Check = function(player: any, part: BasePart): (boolean, string?)
			if part ~= street then
				return true, nil -- de dentro para a rua é livre
			end
			local data = saveOf(player)
			local weapons = data and data.Weapons
			if type(weapons) == "table" and (tonumber(weapons[C.Sewer.Weapon]) or 0) > 0 then
				return true, nil
			end
			return false, "COFRAO_CROWBAR"
		end,
	})
end

function Cofrao.Init()
	local folder = Workspace:FindFirstChild("BigHeists")
	local model = folder and folder:FindFirstChild(ID)
	if not (model and model:IsA("Model")) then
		return -- a zona 6 ainda não abriu
	end
	local frame, register, block, leaf = model:FindFirstChild("Frame"), model:FindFirstChild("Register"), model:FindFirstChild("DoorBlock"), model:FindFirstChild("DoorLeaf")
	if not (frame and frame:IsA("BasePart") and register and register:IsA("BasePart") and block and block:IsA("BasePart")) then
		warn("[Cofrao] falta peça no prédio: Frame, Register ou DoorBlock")
		return
	end
	local b: Bank = { model = model, frame = frame.CFrame, register = register, block = block, leaf = if leaf and leaf:IsA("BasePart") then leaf else nil }
	bank = b
	run = CofraoRules.New(Workspace:GetServerTimeNow())

	register:SetAttribute("ShopId", ID)
	register:SetAttribute("HeldBy", 0)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Furar"
	prompt.ObjectText = "Porta do cofre"
	prompt.HoldDuration = B.Hold
	prompt.MaxActivationDistance = B.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("ActionKey", "PROMPT_COFRAO")
	prompt:SetAttribute("ObjectKey", "COFRAO_DOOR")
	prompt.Triggered:Connect(Cofrao.Begin)
	prompt.Parent = register
	doors(b)
	publish(Workspace:GetServerTimeNow())

	local alarm = model:FindFirstChild("Alarm")
	if Registry.Shops then
		Registry.Shops.AddAlarm(ID, if alarm and alarm:IsA("BasePart") then alarm else nil)
	end
	if Registry.Guards and Registry.Guards.AddShop then
		Registry.Guards.AddShop(model, Cofrao.Prey)
	end
	sewers(model)
	Registry.Remotes.Cofrao.OnServerEvent:Connect(Cofrao.Ask)

	task.spawn(function()
		while true do
			task.wait(C.Tick)
			local ok, err = pcall(Cofrao.Step, Workspace:GetServerTimeNow())
			if not ok then
				warn("[Cofrao] erro no laço:", err)
			end
		end
	end)
end

return Cofrao
