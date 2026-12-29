--[[
	Jail (servidor): a DELEGACIA DA AVENIDA (Config.Jail; as contas no Shared/JailRules, a cela e as cenas na tela, JailScene). Derrubado pela POLÍCIA
	com o malote, a pessoa acorda numa cela e tem 15 s para escapar num desafio de um botão só.
	  Jail.Seize(player, m) -> boolean   o Carry pergunta na hora em que a polícia derruba: true = o malote fica APREENDIDO aqui e a pessoa vai para a
	                                     cela; false = tudo como sempre (o Carry decide o destino do malote ali mesmo)
	  Jail.IsJailed(player)              está preso? A polícia não o procura, ninguém bate nele, ele não corre nem usa a fuga (perguntam: Combat,
	                                     Escape, Race). No boneco, o atributo Jailed; e ele continua Knocked, que já fecha todo o resto
	  Jail.Free(player) -> boolean       sai na hora, com a mesma metade de quem escapa; não conta como fuga (para uma fiança, se um dia existir)
	  Jail.Step(now)                     um passo (o laço chama; a conferência ao vivo também)
	O malote apreendido mora em UM lugar só (session.m) e sai de lá uma vez só, por um destes caminhos:
	  escapou     um malote novo com a metade (60% se não errou nenhuma vez), marcado Escaped e com a mala trancada; o resto volta para a vítima, ou o
	              item para a vitrine; o dinheiro de loja some (Carry.ReturnPart)
	  não escapou (acabou o tempo, desistiu, saiu do jogo, trocou de corpo): o destino de sempre, inteiro (Carry.Recover)
	Quem decide é o servidor: ele sorteia a semente, guarda os toques que valem e refaz a conta. A tela manda só a hora de cada toque.
	Jail.Make(deps) monta as regras com o relógio, os corpos e os malotes de fora (o spec do Lune usa falsos).
	Para a tela (Remotes.Jail): "In" (a rodada inteira), "Fix" (o toque desta hora não valeu), "Out" (como acabou) e "Rise" (brotou do bueiro).
	Da tela: ("Tap", número, hora, apertou) e ("Quit", número).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local JailRules = require(ReplicatedStorage.Shared.JailRules)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Registry = require(script.Parent.Registry)

local J = Config.Jail

local Jail = {}

type Session = {
	player: any, m: any, id: number, cell: number, step: string, at: number, -- step: "Dark", "Play", "Out", "Rise" ou "Fail"; at = quando ele acaba
	round: JailRules.Round, taps: { JailRules.Tap }, start: number, clean: boolean,
}

export type Deps = {
	Now: () -> number,
	Random: () -> number, -- de 0 a 1
	Save: (player: any) -> any?, -- { Escapes, Tries, Last } da pessoa (nil = sem save: não prende)
	Ask: (player: any) -> any, -- { Racing, Riding, Delivered, Ready }: o que mais o JailRules.May quer saber; Ready = dá para prender este corpo agora
	Same: (player: any) -> boolean, -- ainda é o mesmo corpo, vivo, no jogo?
	Hold: (player: any) -> (), -- preso a partir de agora (o atributo, e a polícia esquece dele)
	Cell: (player: any, n: number) -> any, -- leva para a cela n; devolve onde ela é (vai para a tela)
	Back: (player: any) -> (), -- de volta para onde caiu, em pé e protegido
	Sewer: (player: any) -> any, -- brota do bueiro perto da base, em pé e ainda parado; devolve onde foi
	Loose: (player: any, escaped: boolean) -> (), -- solto de verdade: anda, e (quem escapou) some da polícia por uns segundos
	Give: (player: any, m: any) -> boolean, -- põe o malote nas costas
	ReturnPart: (player: any, m: any, rest: number) -> (), -- o resto para quem era o dono
	Recover: (player: any, m: any, leaving: boolean) -> (), -- o destino de sempre, inteiro
	Send: (player: any, kind: string, data: any) -> (),
	Log: (player: any, won: boolean, fields: { [string]: string }) -> (),
	Where: (n: number) -> any, -- onde é a cela n
}

function Jail.Make(deps: Deps)
	local system = {}
	local sessions: { [any]: Session } = {}
	local serial = 0

	local function freeCell(): number?
		local used = {}
		for _, s in sessions do
			used[s.cell] = true
		end
		for n = 1, J.Most do
			if not used[n] then
				return n
			end
		end
		return nil
	end

	-- o malote inteiro para o destino de sempre: só acha alguma coisa na primeira vez
	local function recover(s: Session, leaving: boolean)
		local m = s.m
		s.m = nil
		if m then
			deps.Recover(s.player, m, leaving)
		end
	end

	-- um recado que falhe não pode parar a conta do malote
	local function tell(player: any, kind: string, data: any)
		pcall(deps.Send, player, kind, data)
	end

	local function close(s: Session)
		if sessions[s.player] == s then
			sessions[s.player] = nil
		end
	end

	local function count(player: any, field: string)
		local save = deps.Save(player)
		if save then
			save[field] = (tonumber(save[field]) or 0) + 1
		end
	end

	local function escapesOf(player: any): number
		local save = deps.Save(player)
		return if save then tonumber(save.Escapes) or 0 else 0
	end

	-- escapou: a cena da fuga passa na tela, e o malote sai só quando a pessoa brotar do bueiro
	local function win(s: Session, now: number, clean: boolean, bail: boolean)
		s.step, s.at, s.clean = "Out", now + J.Leave, clean
		if not bail then
			count(s.player, "Escapes")
		end
		local mine = JailRules.Split(s.m.Amount, clean)
		local escapes = escapesOf(s.player)
		tell(s.player, "Out", { Id = s.id, Won = true, Clean = clean, Bail = bail, Money = mine, Escapes = escapes, At = s.at })
		deps.Log(s.player, true, { kind = s.round.Kind, how = if bail then "bail" elseif clean then "clean" else "escaped" })
	end

	-- não deu: o malote vai embora na hora; a pessoa ainda vê a cena curta e volta para onde caiu
	local function lose(s: Session, now: number, quit: boolean)
		recover(s, false)
		s.step, s.at = "Fail", now + (if quit then 0 else J.Fail)
		tell(s.player, "Out", { Id = s.id, Won = false, Quit = quit, At = s.at })
		deps.Log(s.player, false, { kind = s.round.Kind, how = if quit then "quit" else "failed" })
		if quit then
			close(s)
			deps.Back(s.player)
			deps.Loose(s.player, false)
		end
	end

	-- o corpo mudou (morreu, renasceu) ou a pessoa saiu: acabou, sem cena
	local function drop(s: Session, leaving: boolean)
		close(s)
		if s.m then
			deps.Log(s.player, false, { kind = s.round.Kind, how = "left" })
		end
		recover(s, leaving)
		if not leaving then
			tell(s.player, "Out", { Id = s.id, Won = false, Quit = true, At = deps.Now() })
			deps.Loose(s.player, false)
		end
	end

	function system.IsJailed(player: any): boolean
		return sessions[player] ~= nil
	end

	function system.Seize(player: any, m: any): boolean
		if type(m) ~= "table" or type(m.Amount) ~= "number" or not (m.Amount == m.Amount) then
			return false
		end
		local save = deps.Save(player)
		local ask = deps.Ask(player)
		local cell = freeCell()
		if not save or not JailRules.May({
			Escaped = m.Escaped == true, Racing = ask.Racing == true, Riding = ask.Riding == true, Delivered = tonumber(ask.Delivered) or 0, Amount = math.floor(m.Amount),
			Free = cell ~= nil and ask.Ready == true, Jailed = sessions[player] ~= nil,
		}) then
			return false
		end
		local now = deps.Now()
		local escapes, tries = tonumber(save.Escapes) or 0, tonumber(save.Tries) or 0
		local kind = JailRules.Pick(if type(save.Last) == "string" then save.Last else "", deps.Random())
		local seed = 1 + math.floor(deps.Random() * (2 ^ 31 - 2))
		serial += 1
		local round = JailRules.New(kind, seed, tries == 0, JailRules.Time(escapes))
		local s: Session = {
			player = player, m = m, id = serial, cell = cell :: number, step = "Dark", at = now + J.Dark, round = round, taps = {},
			start = now + J.Dark + J.Enter, clean = false,
		}
		deps.Hold(player)
		save.Tries, save.Last = tries + 1, kind
		sessions[player] = s -- por último: daqui em diante o malote é daqui, e nada mais pode dar erro
		tell(player, "In", {
			Id = s.id, Kind = kind, Seed = seed, Easy = round.Easy, Seconds = round.Seconds, Start = s.start, Escapes = escapes, Cell = deps.Where(s.cell),
			Bag = LevelRules.Slip(m), -- a tela faz a conta do quanto ele vale para esta pessoa
		})
		return true
	end

	-- um toque da tela (nada do que chega é confiável)
	function system.Tap(player: any, id: any, at: any, down: any)
		local s = sessions[player]
		if not s or s.id ~= id or s.step ~= "Play" then
			return
		end
		local now = deps.Now()
		if not JailRules.Accept(s.round, s.taps, at, down, now - s.start) then
			tell(player, "Fix", { Id = s.id, At = at })
			return
		end
		table.insert(s.taps, { At = at, Down = down })
		local state = JailRules.Play(s.round, s.taps, at)
		if state.Won then
			win(s, now, state.Errors == 0, false)
		end
	end

	function system.Quit(player: any, id: any)
		local s = sessions[player]
		if s and s.id == id and (s.step == "Play" or s.step == "Dark") then
			lose(s, deps.Now(), true)
		end
	end

	function system.Free(player: any): boolean
		local s = sessions[player]
		if not s or (s.step ~= "Play" and s.step ~= "Dark") then
			return false
		end
		win(s, deps.Now(), false, true)
		return true
	end

	-- brotou do bueiro: a metade nas costas e o resto para quem era o dono, no mesmo instante. Se o malote não couber nas costas, volta inteiro
	local function rise(s: Session, now: number)
		local m = s.m
		local mine, rest = JailRules.Split(m.Amount, s.clean)
		local half = table.clone(m)
		half.Amount, half.Escaped = mine, true
		half.PickedAt, half.PickPos = os.clock(), nil -- já traz a hora: o Carry não sorteia outra mala
		if m.Kind == "loot" then -- o item volta para a vitrine: o que sai é dinheiro, sem troféu nem peça
			half.Kind, half.Item, half.Rarity, half.Slot, half.Round, half.Shine, half.Plain = "shop", nil, nil, nil, nil, nil, true
		end
		local to = deps.Sewer(s.player)
		s.m = nil
		s.step, s.at = "Rise", now + J.Out
		local ok, given = pcall(deps.Give, s.player, half)
		if ok and given then
			deps.ReturnPart(s.player, m, rest)
		else
			deps.Recover(s.player, m, false)
		end
		tell(s.player, "Rise", { Id = s.id, To = to, At = s.at, Money = if ok and given then mine else 0 })
	end

	local function step(s: Session, now: number)
		if not deps.Same(s.player) then
			drop(s, false)
			return
		end
		if s.step == "Dark" and now >= s.at then
			s.step, s.at = "Play", math.huge
			deps.Cell(s.player, s.cell)
		elseif s.step == "Play" then
			local t = now - s.start
			if s.round.Kind == "Key" and t > 0 then -- a vara chega na chave com o tempo, não com um toque
				local state = JailRules.Play(s.round, s.taps, t)
				if state.Won then
					win(s, now, state.Errors == 0, false)
					return
				end
			end
			if t >= s.round.Seconds + J.Late then
				lose(s, now, false)
			end
		elseif s.step == "Out" and now >= s.at then
			rise(s, now)
		elseif (s.step == "Rise" or s.step == "Fail") and now >= s.at then
			local escaped = s.step == "Rise"
			close(s)
			if not escaped then
				deps.Back(s.player)
			end
			deps.Loose(s.player, escaped)
		end
	end

	function system.Step(now: number)
		local list = {}
		for _, s in sessions do
			table.insert(list, s)
		end
		for _, s in list do
			if sessions[s.player] == s then
				local ok, err = pcall(step, s, now)
				if not ok then
					warn("[Jail] um passo falhou:", err)
					pcall(deps.Back, s.player) -- ninguém fica preso por causa de um erro
					pcall(drop, s, false)
				end
			end
		end
	end

	function system.OnPlayerRemoving(player: any)
		local s = sessions[player]
		if s then
			drop(s, true)
		end
	end

	return system
end

---------------------------------------------------------------------
-- No jogo de verdade
---------------------------------------------------------------------

local system: any = nil
local bodies: { [any]: { character: Model, root: BasePart, humanoid: Humanoid, from: CFrame } } = {} -- o corpo que foi preso, e onde ele caiu
local random: any = nil

Jail.Now = function(): number
	return workspace:GetServerTimeNow()
end

local function try(what: string, fn: (...any) -> ...any, ...: any): any
	local ok, got = pcall(fn, ...)
	if not ok then
		warn("[Jail] " .. what .. " falhou:", got)
		return nil
	end
	return got
end

local function dataOf(player: any): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile and not profile.Final then profile.Data else nil
end

local function saveOf(player: any): any
	local data = dataOf(player)
	if data and type(data.Jail) ~= "table" then
		data.Jail = { Escapes = 0, Tries = 0, Last = "" }
	end
	return if data then data.Jail else nil
end

local function bodyOf(player: any): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if player.Parent and character and character.Parent and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return character, root, humanoid
	end
	return nil, nil, nil
end

local function cellAt(n: number): CFrame
	return CFrame.new(J.At[1] + J.Apart * (n - 1), J.At[2], J.At[3])
end

-- quem mexeu nele foi o jogo: o corpo inteiro vai para `to` (o quadro da raiz)
local function carryTo(body: any, to: CFrame)
	body.character:PivotTo(to * body.root.CFrame:ToObjectSpace(body.character:GetPivot()))
	body.root.AssemblyLinearVelocity, body.root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
end

local function standing(body: any): number
	return (if body.humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else body.humanoid.HipHeight) + body.root.Size.Y / 2
end

-- os bueiros da avenida: os da fuga (Map.Sewers) e a tampa redonda da primeira quadra, que é só de enfeite no resto do jogo
local function sewers(): { Vector3 }
	local list = {}
	local map = workspace:FindFirstChild("Map")
	local folder = map and map:FindFirstChild("Sewers")
	for _, part in if folder then folder:GetChildren() else {} do
		if part:IsA("BasePart") then
			table.insert(list, part.Position)
		end
	end
	local decor = map and map:FindFirstChild("AvenueDecor")
	for _, model in if decor then decor:GetChildren() else {} do
		local rim = if model.Name == "RoadManhole" then model:FindFirstChild("Manhole") else nil
		if rim and rim:IsA("BasePart") then
			table.insert(list, rim.Position)
		end
	end
	return list
end

-- o bueiro mais perto da base da pessoa, e para que lado fica a base
local function exitFor(player: any, body: any): CFrame
	local plot = Registry.Plots and Registry.Plots.Of(player)
	local home = if plot then plot:GetPivot().Position else Vector3.zero
	local list = sewers()
	local index = JailRules.Near(list :: any, home.X, home.Z)
	local at = if index then list[index] else Vector3.new(home.X, body.from.Y - standing(body), home.Z)
	local spot = Vector3.new(at.X, at.Y + standing(body) + 0.1, at.Z)
	local look = Vector3.new(home.X - at.X, 0, home.Z - at.Z)
	return CFrame.lookAt(spot, spot + (if look.Magnitude > 1 then look.Unit else -Vector3.xAxis))
end

local function rise(player: any)
	if Registry.Combat and Registry.Combat.Rise then
		Registry.Combat.Rise(player)
	end
end

local real: Deps = {
	Now = function()
		return Jail.Now()
	end,
	Random = function()
		return random:NextNumber()
	end,
	Save = saveOf,
	Ask = function(player)
		local data, character, root = dataOf(player), bodyOf(player)
		local stats = data and data.Stats
		local home = Registry.Home
		return {
			Racing = Registry.Race ~= nil and Registry.Race.IsRacing(player) == true,
			Riding = Registry.Wheel ~= nil and Registry.Wheel.IsRiding(player) == true,
			Delivered = if type(stats) == "table" then tonumber(stats.Delivered) or 0 else 0,
			-- dentro de uma casa, o Game/Home traz de volta quem sai do salão: ali é como sempre
			Ready = character ~= nil and root ~= nil and not (home and home.InsideOf and home.InsideOf(player) ~= nil),
		}
	end,
	Same = function(player)
		local body = bodies[player]
		local character = bodyOf(player)
		return body ~= nil and character == body.character and body.root.Parent ~= nil
	end,
	Hold = function(player)
		local character, root, humanoid = bodyOf(player)
		if not (character and root and humanoid) then
			error("sem corpo")
		end
		bodies[player] = { character = character, root = root, humanoid = humanoid, from = root.CFrame }
		character:SetAttribute("Jailed", true)
	end,
	Cell = function(player, n)
		local body = bodies[player]
		if Registry.Escape then
			try("a polícia esquecer", Registry.Escape.Settle, player)
		end
		body.root.Anchored = true
		carryTo(body, cellAt(n) * CFrame.new(0, standing(body), 0))
	end,
	Where = cellAt,
	Back = function(player)
		local body = bodies[player]
		if body and bodyOf(player) == body.character then
			carryTo(body, body.from)
		end
	end,
	Sewer = function(player)
		local body = bodies[player]
		rise(player) -- em pé, para o malote poder ir nas costas
		body.root.Anchored = true -- e parado até a tampa cair de volta
		local to = exitFor(player, body)
		carryTo(body, to)
		return to
	end,
	Loose = function(player, escaped)
		local body = bodies[player]
		bodies[player] = nil
		if not body then
			return
		end
		if body.character.Parent then
			body.character:SetAttribute("Jailed", nil)
		end
		if bodyOf(player) ~= body.character then
			return
		end
		if escaped then
			body.root.Anchored = false
			if Registry.Escape then
				try("sumir da polícia", Registry.Escape.Vanish, player, J.Vanish)
			end
		else
			rise(player)
		end
	end,
	Give = function(player, m)
		-- se a conta dele deu erro no meio, o que vale é se o malote ficou nas costas
		return Registry.Carry ~= nil and (try("devolver o malote", Registry.Carry.Give, player, m) == true or Registry.Carry.IsCarrying(player))
	end,
	ReturnPart = function(_, m, rest)
		if Registry.Carry then
			try("a parte da vítima", Registry.Carry.ReturnPart, m, rest)
		end
	end,
	Recover = function(player, m, leaving)
		if Registry.Carry then
			try("o destino do malote", Registry.Carry.Recover, player, m, leaving)
		end
	end,
	Send = function(player, kind, data)
		if player.Parent and Registry.Remotes then
			Registry.Remotes.Jail:FireClient(player, kind, data)
			if kind == "Rise" then -- a tampa pula para todo mundo que está perto
				Registry.Remotes.Event:FireAllClients("EscapeAnim", { Kind = "SewerOut", UserId = player.UserId, Model = player.Character, At = data.To.Position })
			end
		end
	end,
	Log = function(player, won, fields)
		if Registry.Analytics then
			try("o registro", Registry.Analytics.Log, player, J.Event, if won then 1 else 0, fields)
		end
		if won and fields.how ~= "bail" and Registry.Gangs then -- fugir da cadeia dá ponto ao bando; sair pagando, não
			try("a quadrilha", Registry.Gangs.Score, player, "Jail")
		end
	end,
}

function Jail.Seize(player: any, m: any): boolean
	return system ~= nil and try("prender", system.Seize, player, m) == true
end

function Jail.IsJailed(player: any): boolean
	return system ~= nil and system.IsJailed(player)
end

function Jail.Free(player: any): boolean
	return system ~= nil and system.Free(player)
end

function Jail.Step(now: number)
	if system then
		system.Step(now)
	end
end

function Jail.OnPlayerRemoving(player: any)
	if system then
		system.OnPlayerRemoving(player)
	end
	bodies[player] = nil
end

function Jail.Init()
	random = Random.new()
	system = Jail.Make(real)
	Registry.Remotes.Jail.OnServerEvent:Connect(function(player: Player, what: any, id: any, at: any, down: any)
		if Registry.RateLimit and not Registry.RateLimit.Allow(player, "Jail", J.Rate) then
			return
		end
		if what == "Tap" then
			system.Tap(player, id, at, down)
		elseif what == "Quit" then
			system.Quit(player, id)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(0.05)
			Jail.Step(Jail.Now())
		end
	end)
end

return Jail
