--[[
	Shops: assaltos aos estabelecimentos (GDD 7.2).
	- Cada caixa (Register) das lojas (Workspace.Shops) e das lojinhas (Workspace.SmallShops) ganha um ProximityPrompt de segurar
	  (o Hold dela; quem acha a loja pelo id é o Shared/ShopBook).
	- Quem começa a segurar "ocupa" o caixa (atributo HeldBy do Register = UserId; 0 = livre) e liga o alarme.
	- Triggered confere tudo de novo e entrega o malote (Carry.Give); a loja fecha SÓ para esse jogador (Reopen).
	  O fechamento fica guardado pelo UserId enquanto o servidor existir: sair e voltar não reabre a loja.
	- Estoque (parte D, Task 1, o ShopStock): a loja sem estoque na rodada recusa o começo do segurar (SHOP_FECHADA); o
	  Triggered gasta 1 do estoque da rodada daquele instante antes do malote (sem estoque: FECHADA e nada de malote). O
	  "Reabre" de cada jogador continua valendo por cima.
	- O malote saiu (aqui e no Loot): Shops.Robbed marca Stats.ShopsRobbed[loja] e manda Event "Robbed" { shopId, first } (first só na
	  primeira vez do jogador naquela loja, HeistRules.FirstTime) e o efeito Heist no caixa/item (a tela faz o ASSALTO! e a cutscene).
	- Soltar o botão, ser nocauteado, trocar de personagem ou sair do jogo libera o caixa.
	O servidor nunca liga/desliga o prompt: a tela esconde o que não vale para cada jogador (PromptFilter).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local HeistRules = require(ReplicatedStorage.Shared.HeistRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local Registry = require(script.Parent.Registry)

local Shops = {}

type Station = {
	id: string,
	model: Model,
	register: BasePart,
	prompt: ProximityPrompt,
	alarm: BasePart?,
	holder: Player?,
	token: number, -- muda a cada ocupação: temporizadores velhos não soltam o caixa de outro
	beganAt: number,
	hold: number, -- quanto quem está nele precisa segurar (s)
	conns: { RBXScriptConnection },
}

-- um lugar com alarme: a loja (a Station inteira) ou um golpe grande, que só empresta daqui o alarme e a espera (Shops.AddAlarm)
type Post = { id: string, alarm: BasePart? }

local stations: { [string]: Station } = {}
local posts: { [string]: Post } = {}
local cooldowns: { [number]: { [string]: number } } = {} -- [UserId][loja] = os.time() em que reabre (sobrevive a sair e voltar)
local alarmUntil: { [string]: number } = {} -- [loja] = os.clock() em que o alarme acaba
local lightUntil: { [string]: number } = {} -- o mesmo, da luz e da sirene (que também tocam sem alarme: o roubo de um ladrão rival)
local nextToken = 0

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

-- a velocidade que a tela dela mostra
local function kmhOf(player: Player): number
	local profile = Registry.Data and Registry.Data.Get(player)
	return SpeedGate.Kmh(if profile then profile.Data else nil)
end

-- corre menos do que o lugar pede? Avisa quanto falta (a tela já mostra na placa e no botão). A mesma pergunta no caixa, na vitrine e no Museu
function Shops.Slow(player: Player, id: string): boolean
	local kmh = kmhOf(player)
	if SpeedGate.May(id, kmh) then
		return false
	end
	notify(player, "ROB_SLOW", { now = kmh, need = SpeedGate.Need(id) }, "bad")
	return true
end

-- quanto do tempo de segurar ela gasta ali (quem corre mais que o mínimo é mais rápido)
function Shops.Times(player: Player, id: string): number
	return SpeedGate.Times(id, kmhOf(player))
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function isKnocked(player: Player): boolean
	return player.Character ~= nil and player.Character:GetAttribute("Knocked") == true
end

-- segundos que faltam para a loja reabrir para este jogador (0 = aberta)
local function closedFor(player: Player, shopId: string): number
	local list = cooldowns[player.UserId]
	local reopenAt = list and list[shopId]
	if not reopenAt then
		return 0
	end
	return math.max(0, reopenAt - os.time())
end

---------------------------------------------------------------------
-- Alarme
---------------------------------------------------------------------

local function alarmLight(station: Post): Light?
	local part = station.alarm
	local light = part and part:FindFirstChildWhichIsA("Light")
	return light
end

-- show = só a luz e a sirene, sem chamar segurança nem polícia: é o de quem não é jogador (Game/Rivals), e ninguém paga por ele
local function alarmOn(station: Post, show: boolean?)
	local duration = Config.Alarm.Duration
	local until_ = os.clock() + duration -- vale a partir do início mais recente
	lightUntil[station.id] = until_
	if not show then
		alarmUntil[station.id] = until_
	end
	local light = alarmLight(station)
	if light then
		light.Enabled = true
	end
	if station.alarm and Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients("Siren", station.alarm, { duration = duration })
	end
	task.delay(duration, function()
		if lightUntil[station.id] == until_ then -- ninguém reiniciou o alarme nesse meio tempo
			local l = alarmLight(station)
			if l then
				l.Enabled = false
			end
		end
	end)
end

-- Os seguranças leem isto: o alarme dessa loja está tocando?
function Shops.AlarmOn(shopId: string): boolean
	local untilAt = alarmUntil[shopId]
	return untilAt ~= nil and os.clock() < untilAt
end

-- Liga o alarme de fora (lasers da joalheria): mesmo efeito de começar a segurar o caixa. show = só a luz e a sirene
function Shops.StartAlarm(shopId: string, show: boolean?)
	local station: Post? = stations[shopId] or posts[shopId]
	if station then
		alarmOn(station, show)
	end
end

-- Golpes grandes (Game/Museum): o mesmo alarme e a mesma espera das lojas, sem o caixa
function Shops.AddAlarm(id: string, alarm: BasePart?)
	posts[id] = { id = id, alarm = alarm }
end

-- segundos que faltam para reabrir para este jogador (0 = aberta)
function Shops.ClosedFor(player: Player, id: string): number
	return closedFor(player, id)
end

-- fecha para este jogador por `seconds` (vai no State, em Cooldowns: o prompt some da tela dele)
function Shops.Close(player: Player, id: string, seconds: number)
	local list = cooldowns[player.UserId] or {}
	cooldowns[player.UserId] = list
	list[id] = os.time() + seconds
end

---------------------------------------------------------------------
-- Caixa ocupado / livre
---------------------------------------------------------------------

local function release(station: Station)
	for _, c in station.conns do
		c:Disconnect()
	end
	table.clear(station.conns)
	station.holder = nil
	station.token = 0
	station.register:SetAttribute("HeldBy", 0)
	station.register:SetAttribute("HeldFor", nil)
end

-- from = desde quando o dedo está no botão, com a pessoa ao alcance (o segurar conta daí)
local function occupy(station: Station, player: Player, hold: number, from: number)
	nextToken += 1
	local token = nextToken
	station.holder = player
	station.token = token
	station.beganAt = from
	station.hold = hold
	station.register:SetAttribute("HeldFor", hold) -- as telas dos outros contam por aqui (SpeedGate.Hold)
	station.register:SetAttribute("HeldBy", player.UserId)

	local function dropIfHolder()
		if station.holder == player and station.token == token then
			release(station)
		end
	end
	local character = player.Character
	if character then
		table.insert(
			station.conns,
			character:GetAttributeChangedSignal("Knocked"):Connect(function()
				if character:GetAttribute("Knocked") == true then
					dropIfHolder()
				end
			end)
		)
		table.insert(station.conns, character.AncestryChanged:Connect(function(_, parent)
			if parent == nil then
				dropIfHolder()
			end
		end))
	end
	table.insert(station.conns, player.CharacterRemoving:Connect(dropIfHolder))
	-- guarda: se o evento de soltar se perder, o caixa não fica preso
	task.delay(hold + Config.Robbery.HoldMargin, dropIfHolder)
end

-- o primeiro roubo de quem é novo, passo a passo (Analytics.FirstRob: só conta; um erro lá não pode parar o roubo)
local function note(station: Station, player: Player, step: string, held: number?)
	local analytics = Registry.Analytics
	if station.id == Config.Tutorial.TargetShop and analytics and analytics.FirstRob then
		local ok, err = pcall(analytics.FirstRob, player, step, held)
		if not ok then
			warn("[Shops] a conta do primeiro roubo falhou:", err)
		end
	end
end

-- o dedo de cada um, desde que desceu até subir, tenha o servidor deixado ou não. from = desde quando ele está ao alcance
type Press = { station: Station, at: number, from: number? }
local pressing: { [Player]: Press } = {}

-- true = começou; nil = não pode; false = recusado por um instante só: quem chega correndo ainda está longe para o servidor (a tela dele vai na
-- frente), e quem aperta sem parar passa do limite. O botão enche do mesmo jeito na tela: quem chamou confere de novo enquanto o dedo não sobe
local function try(station: Station, player: Player, press: Press): boolean?
	local shop = ShopBook.Find(station.id)
	if station.holder and station.holder ~= player and station.holder.Parent then
		return nil -- outro jogador já está no caixa
	end
	if Registry.Race and Registry.Race.IsRacing(player) then
		return nil -- na corrida não se rouba
	end
	-- o começo do segurar pode vir de longe (cliente modificado): sem isso daria para ocupar o caixa e
	-- disparar o alarme de qualquer lugar
	local root = rootOf(player)
	if not root or (root.Position - station.register.Position).Magnitude > station.prompt.MaxActivationDistance + Config.Robbery.DistanceSlack then
		return false
	end
	press.from = press.from or os.clock()
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "RobBegin", Config.Robbery.RateLimit) then
		return false
	end
	local stock = Registry.ShopStock
	if stock and not stock.CanRob(player, station.id) then
		notify(player, "SHOP_FECHADA", nil, "bad") -- sem estoque até a rodada seguinte (vale para todo mundo)
		return nil
	end
	local left = closedFor(player, station.id)
	if left > 0 then
		notify(player, "SHOP_CLOSED", { time = left }, "bad")
		return nil
	end
	local carry = Registry.Carry
	if carry and carry.IsCarrying(player) then
		notify(player, "ROB_CARRYING", nil, "bad")
		return nil
	end
	if isKnocked(player) then
		notify(player, "ROB_KNOCKED", nil, "bad")
		return nil
	end
	if Shops.Slow(player, station.id) then
		return nil
	end
	-- o dono antigo já tinha saído, ou é o mesmo jogador apertando de novo dentro da folga (HoldGrace) do soltar:
	-- começa uma ocupação nova (senão o segurar novo não valeria e o Triggered dele seria ignorado)
	if station.holder then
		release(station)
	end
	occupy(station, player, shop.Hold * Shops.Times(player, station.id), press.from :: number)
	if Registry.Escape then
		Registry.Escape.Reveal(player) -- roubar acaba com o sumiço da fumaça
	end
	alarmOn(station)
	if Registry.Analytics and Registry.Analytics.OnRegisterStarted then
		Registry.Analytics.OnRegisterStarted(player, station.id)
	end
	return true
end

local function insist(player: Player, press: Press)
	task.delay(Config.RobHands.Again, function()
		if pressing[player] == press and os.clock() - press.at <= Config.RobHands.For and try(press.station, player, press) == false then
			insist(player, press)
		end
	end)
end

local function onHoldBegan(station: Station, player: Player)
	local press: Press = { station = station, at = os.clock(), from = nil }
	pressing[player] = press
	note(station, player, "Began")
	if try(station, player, press) == false then
		insist(player, press)
	end
end

local function lift(station: Station, player: Player)
	local press = pressing[player]
	if press and press.station == station then
		pressing[player] = nil
	end
end

local function onHoldEnded(station: Station, player: Player)
	local press = pressing[player]
	local held = if press and press.station == station then os.clock() - press.at else nil
	if held and held < ShopBook.Find(station.id).Hold * Config.Robbery.HoldTolerance then
		note(station, player, "Quit", held)
	end
	lift(station, player)
	if station.holder ~= player then
		return
	end
	local token = station.token
	-- se o botão foi solto no fim do tempo, o Triggered pode chegar logo depois: espera um pouco
	if os.clock() - station.beganAt >= station.hold * Config.Robbery.HoldTolerance then
		task.delay(Config.Robbery.HoldGrace, function()
			if station.holder == player and station.token == token then
				release(station)
			end
		end)
	else
		release(station)
	end
end

-- O malote saiu (caixa ou item da vitrine): marca a loja como roubada por este jogador, avisa a tela dele (Robbed; first = só
-- na primeira vez dele nesta loja, para sempre) e toca o Heist em `at` para quem estiver perto.
function Shops.Robbed(player: Player, shopId: string, at: Instance)
	local profile = Registry.Data and Registry.Data.Get(player)
	local stats = profile and profile.Data and profile.Data.Stats
	local first = true
	if type(stats) == "table" then
		if type(stats.ShopsRobbed) ~= "table" then
			stats.ShopsRobbed = {}
		end
		first = HeistRules.FirstTime(stats.ShopsRobbed, shopId)
		stats.ShopsRobbed[shopId] = true
	end
	if Registry.Malas then -- veio uma mala trancada: é daqui que ela salta para a mão
		Registry.Malas.Popped(player, at)
	end
	if Registry.Cards then -- o cartão do ladrão: na saída ele voa para a plaquinha da porta
		Registry.Cards.Robbed(player, shopId)
	end
	if Registry.Remotes then
		if player.Parent then
			Registry.Remotes.Event:FireClient(player, "Robbed", { shopId = shopId, first = first })
		end
		Registry.Remotes.Effect:FireAllClients("Heist", at)
	end
end

local function onTriggered(station: Station, player: Player)
	lift(station, player)
	if station.holder ~= player then
		-- quem corre pouco tem um botão de tocar, sem volta para encher: o toque só diz quanto falta
		if station.holder == nil and Registry.RateLimit and Registry.RateLimit.Allow(player, "RobBegin", Config.Robbery.RateLimit) then
			Shops.Slow(player, station.id)
		end
		return
	end
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Rob", Config.Robbery.RateLimit) then
		return
	end
	local root = rootOf(player)
	local carry = Registry.Carry
	local ok = root ~= nil
		and os.clock() - station.beganAt >= station.hold * Config.Robbery.HoldTolerance
		and (root.Position - station.register.Position).Magnitude <= station.prompt.MaxActivationDistance + Config.Robbery.DistanceSlack
		and closedFor(player, station.id) <= 0
		and carry ~= nil
		and not carry.IsCarrying(player)
		and not isKnocked(player)
	if not ok then
		release(station)
		return
	end
	-- o estoque da rodada deste instante (quem começou na rodada anterior gasta da nova); o último estoque é de quem chega
	-- primeiro: o outro recebe FECHADA e não perde nada
	local stock = Registry.ShopStock
	if stock and not stock.Take(player, station.id) then
		notify(player, "SHOP_FECHADA", nil, "bad")
		release(station)
		return
	end
	local shop = ShopBook.Find(station.id)
	if carry.Give(player, { Kind = "shop", Amount = shop.Money, ShopId = station.id }) then
		local list = cooldowns[player.UserId] or {}
		cooldowns[player.UserId] = list
		list[station.id] = os.time() + shop.Reopen
		release(station)
		note(station, player, "Done") -- antes do passo do tutorial: depois dele já não é o primeiro
		-- um erro aqui não pode pular o Push nem o passo do tutorial
		local okRobbed, errRobbed = pcall(Shops.Robbed, player, station.id, station.register)
		if not okRobbed then
			warn("[Shops] Robbed falhou:", errRobbed)
		end
		if Registry.Missions then
			Registry.Missions.Count(player, "Caixas", 1)
		end
		if Registry.Economy then
			Registry.Economy.Push(player)
		end
		if Registry.Tutorial and Registry.Tutorial.OnEvent then
			Registry.Tutorial.OnEvent(player, "RegisterDone", { shop = station.id })
		end
	else
		if stock then
			stock.Refund(player, station.id) -- o malote não saiu: o estoque volta
		end
		release(station)
	end
end

---------------------------------------------------------------------
-- Consultas
---------------------------------------------------------------------

function Shops.Holder(shopId: string): Player?
	local station = stations[shopId]
	local holder = station and station.holder
	if holder and holder.Parent then
		return holder
	end
	return nil
end

-- { [lojaId] = os.time() em que reabre } só com as lojas ainda fechadas (vai no State)
function Shops.Cooldowns(player: Player): { [string]: number }
	local out = {}
	local list = cooldowns[player.UserId]
	if list then
		local now = os.time()
		for shopId, reopenAt in list do
			if reopenAt > now then
				out[shopId] = reopenAt
			else
				list[shopId] = nil
			end
		end
	end
	return out
end

-- solta o caixa que o jogador estiver segurando (a fuga, F-4; o alarme continua). Devolve se soltou algum
function Shops.Release(player: Player): boolean
	local dropped = false
	for _, station in stations do
		if station.holder == player then
			release(station)
			dropped = true
		end
	end
	return dropped
end

function Shops.OnPlayerRemoving(player: Player)
	Shops.Release(player)
	pressing[player] = nil
	-- o fechamento fica (sair e voltar não reabre a loja); só limpa o que já venceu
	local list = cooldowns[player.UserId]
	if list then
		local now = os.time()
		for shopId, reopenAt in list do
			if reopenAt <= now then
				list[shopId] = nil
			end
		end
		if next(list) == nil then
			cooldowns[player.UserId] = nil
		end
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

-- Caixa registradora do Blender (Models3D.Caixa): fica no lugar do Register e da tela, com a frente (-Z)
-- virada para a pista, a base na base do Register e a largura dele. A placa da loja não serve de guia: a troca pelo
-- letreiro 3D (Swaps) apaga a de blocos antes de o Shops ligar.
-- O Register continua lá, invisível: o prompt e os atributos não mudam. O clone (Caixa3D) leva o atributo Scale.
local function dressRegister(model: Model, register: BasePart)
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild("Caixa")
	if not (template and template:IsA("Model")) then
		return
	end
	local clone = template:Clone()
	local _, size = clone:GetBoundingBox()
	local longest = math.max(size.X, size.Y, size.Z)
	local width = math.max(register.Size.X, register.Size.Z)
	if longest > 0 then
		clone:ScaleTo(clone:GetScale() * width / longest)
	end
	local box, scaled = clone:GetBoundingBox()
	local look = Vector3.new(0, 0, if register.Position.Z > 0 then -1 else 1) -- a pista corre no Z = 0
	local base = register.Position - Vector3.new(0, register.Size.Y / 2, 0)
	local center = base + Vector3.new(0, scaled.Y / 2, 0)
	clone:PivotTo(CFrame.lookAt(center, center + look) * box:ToObjectSpace(clone:GetPivot()))
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
		end
	end
	clone.Name = "Caixa3D"
	-- a escala que o clone ganhou (o modelo do Blender chega na escala 1): a tela multiplica por ela a distância da gaveta
	-- (Config.RobberyFX.DrawerOut, a "distance" do slide_axes, em studs do modelo) ao animar o roubo (RobberyFX, Task 8)
	clone:SetAttribute("Scale", clone:GetScale())
	clone.Parent = model
	register.Transparency = 1
	local screen = model:FindFirstChild("RegisterScreen")
	if screen and screen:IsA("BasePart") then
		screen.Transparency = 1
	end
end

local function setup(model: Model)
	local id = model:GetAttribute("ShopId")
	local shop = if type(id) == "string" then ShopBook.Find(id) else nil
	if not shop or not shop.Enabled then
		return -- loja "depois": sem prompt
	end
	local register = model:FindFirstChild("Register")
	if not (register and register:IsA("BasePart")) then
		warn("[Shops] " .. tostring(id) .. " sem Register")
		return
	end
	local alarm = model:FindFirstChild("Alarm")

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Assaltar"
	prompt.ObjectText = id :: string
	prompt.HoldDuration = shop.Hold
	prompt.MaxActivationDistance = ShopBook.PromptDistance(id :: string)
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("ActionKey", "PROMPT_ROB")
	prompt:SetAttribute("Gate", id) -- a velocidade mínima do lugar e o tempo de cada um: cada tela ajusta o seu botão (PromptFilter)
	prompt:SetAttribute("Hold", shop.Hold)
	prompt:SetAttribute("ObjectKey", "SHOP_" .. (id :: string))
	register:SetAttribute("ShopId", id)
	register:SetAttribute("HeldBy", 0)

	local station: Station = {
		id = id :: string,
		model = model,
		register = register,
		prompt = prompt,
		alarm = if alarm and alarm:IsA("BasePart") then alarm else nil,
		holder = nil,
		token = 0,
		beganAt = 0,
		hold = 0,
		conns = {},
	}
	stations[id :: string] = station

	prompt.PromptButtonHoldBegan:Connect(function(player: Player)
		onHoldBegan(station, player)
	end)
	prompt.PromptButtonHoldEnded:Connect(function(player: Player)
		onHoldEnded(station, player)
	end)
	prompt.Triggered:Connect(function(player: Player)
		onTriggered(station, player)
	end)
	prompt.Parent = register
	dressRegister(model, register)
end

function Shops.Init()
	local folder = Workspace:WaitForChild("Shops", 10)
	if not folder then
		warn("[Shops] Workspace.Shops não existe")
		return
	end
	for _, place in { folder, Workspace:FindFirstChild("SmallShops") } :: { Instance? } do
		for _, child in if place then place:GetChildren() else {} do
			if child:IsA("Model") then
				setup(child)
			end
		end
	end
end

return Shops
