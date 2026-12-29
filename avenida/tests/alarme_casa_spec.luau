--[[
	O alarme de quem está sendo roubado (pedido do dono, 27/12/2026: "tinha que ter um barulho quando o pessoal roubasse a base do outro"): Config.HomeAlarm.
	  1) as contas (Shared/HomeAlarmRules): entrou, toca; pegou a mala, toca de novo; o teto por minuto; quem entra e sai sem parar;
	  2) o servidor (Game/Invasion de verdade, com o mundo de mentira): quem conta como ladrão, quando a buzina toca e o que cada tela fica sabendo;
	  3) a tela de quem está perto, do ladrão e do dono (HomeSiren): de onde vem o som, o toque baixo, o fim, os Ajustes e a sirene no telhado;
	  4) a tela do dono (Alarm): a faixa com a foto, a beirada vermelha, e nada no meio de uma cena;
	  5) a SENHA DO DIA aberta (CodeGame, Cutscenes e ScreenTurn de verdade): ela sai da frente, sem cortar o prêmio.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local CLIENT = "avenida/src/StarterPlayer/StarterPlayerScripts/"

---------------------------------------------------------------------
-- O mundo de mentira: Instances com pai, filhos, atributos e sinais
---------------------------------------------------------------------
local function signal(): any
	local s: any = { list = {} }
	function s:Connect(fn: any): any
		local c: any = { on = true, fn = fn }
		function c:Disconnect() c.on = false end
		table.insert(s.list, c)
		return c
	end
	function s:Wait() coroutine.yield(0) end
	function s:Fire(...: any)
		for _, c in table.clone(s.list) do
			if c.on then
				c.fn(...)
			end
		end
	end
	return s
end

local methods: { [string]: any } = {}
local meta: any = {}
local SIGNALS = { PromptButtonHoldBegan = true, PromptButtonHoldEnded = true, Triggered = true, CharacterAdded = true, OnClientEvent = true, ChildAdded = true, ChildRemoved = true, Ended = true }

local function new(class: string, name: string?, props: { [string]: any }?, kids: { any }?): any
	local self = setmetatable({ _class = class, _kids = {}, _marks = {}, _heard = {}, _props = { Name = name or class } }, meta)
	for key, value in props or {} do
		self[key] = value
	end
	for _, kid in kids or {} do
		kid.Parent = self
	end
	return self
end
meta.__index = function(self, key)
	if methods[key] then
		return methods[key]
	end
	local value = rawget(self, "_props")[key]
	if value == nil and SIGNALS[key] then
		value = signal()
		rawget(self, "_props")[key] = value
	end
	return value
end
meta.__newindex = function(self, key, value)
	local props = rawget(self, "_props")
	if key == "Parent" then
		assert(not props.Gone, `The Parent property of {props.Name} is locked`) -- como no Roblox: o que foi destruído não volta
		local old = props.Parent
		if old then
			table.remove(rawget(old, "_kids"), table.find(rawget(old, "_kids"), self))
		end
		if value then
			table.insert(rawget(value, "_kids"), self)
		end
	end
	props[key] = value
	if key == "CFrame" then
		props.Position = value.Position
	end
end
function methods:IsA(kind: string): boolean
	local class = rawget(self, "_class")
	return kind == class or (kind == "BasePart" and (class == "Part" or class == "WedgePart")) or (kind == "Light" and string.sub(class, -5) == "Light") or kind == "Instance"
end
function methods:GetChildren(): { any }
	return table.clone(rawget(self, "_kids"))
end
function methods:GetDescendants(): { any }
	local out = {}
	local function walk(one: any)
		for _, kid in rawget(one, "_kids") do
			table.insert(out, kid)
			walk(kid)
		end
	end
	walk(self)
	return out
end
function methods:FindFirstChild(name: string, deep: boolean?): any
	for _, kid in if deep then self:GetDescendants() else rawget(self, "_kids") do
		if kid.Name == name then
			return kid
		end
	end
	return nil
end
methods.WaitForChild = methods.FindFirstChild
function methods:FindFirstChildOfClass(class: string): any
	for _, kid in rawget(self, "_kids") do
		if rawget(kid, "_class") == class then
			return kid
		end
	end
	return nil
end
function methods:GetAttribute(key: string): any
	return rawget(self, "_marks")[key]
end
function methods:SetAttribute(key: string, value: any)
	if rawget(self, "_marks")[key] == value then
		return
	end
	rawget(self, "_marks")[key] = value
	for _, name in { key, "*" } do
		local heard = rawget(self, "_heard")[name]
		if heard then
			heard:Fire(key)
		end
	end
end
function methods:GetAttributeChangedSignal(key: string): any
	local heard = rawget(self, "_heard")
	heard[key] = heard[key] or signal()
	return heard[key]
end
methods.GetPropertyChangedSignal = function() return signal() end
function methods:Destroy() -- leva junto tudo o que está dentro
	for _, kid in table.clone(rawget(self, "_kids")) do
		kid:Destroy()
	end
	if not rawget(self, "_props").Gone then
		self.Parent = nil
	end
	rawget(self, "_props").Gone, rawget(self, "_props").Playing = true, false
end
function methods:Play()
	rawget(self, "_props").Playing = true
	rawget(self, "_props").Plays = (rawget(self, "_props").Plays or 0) + 1
end
function methods:Stop() rawget(self, "_props").Playing = false end
function methods:Cancel() end

-- o texto de um módulo com os serviços de mentira
local function loadIn(t: any, path: string, extra: { [string]: any }): any
	local env = { warn = function(...) error("aviso: " .. table.concat({ tostring((...)), tostring((select(2, ...))) }, " ")) end }
	for _, name in { "CFrame", "Vector3", "Color3", "UDim2", "UDim", "Vector2", "NumberSequence", "NumberSequenceKeypoint", "ColorSequence", "NumberRange", "Enum" } do
		env[name] = (roblox :: any)[name]
	end
	env.TweenInfo = { new = function(...) return { ... } end }
	env.Instance = { new = function(class) return new(class) end }
	env.typeof = function(v) return if getmetatable(v) == meta then "Instance" else typeof(v) end
	for key, value in extra do
		env[key] = value
	end
	return luau.load(t.readFile(path), { debugName = path, environment = setmetatable(env, { __index = getfenv() }) :: any })()
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.HomeAlarm
	t.check(C ~= nil, "Config.HomeAlarm existe")
	if not C then
		return
	end
	local Rules = t.require("ReplicatedStorage/Shared/HomeAlarmRules")
	local THIEF, OTHER = 71, 72

	-----------------------------------------------------------------
	-- 0) os números
	-----------------------------------------------------------------
	t.check(C.Horn >= 3 and C.Horn <= 4, "a buzina dura de 3 a 4 s")
	t.check(C.PerMinute >= 2 and C.PerMinute <= 4, "o teto por minuto")
	t.check(C.Stay <= 30, "o toque baixo não fica para sempre")
	for who, share in C.Low do
		t.check(share < 0.5 * C.Volume[who], "depois, mais baixo: " .. who)
	end
	for name, sound in C.Sounds do
		t.check(type(Config.Sounds[sound[1]]) == "string", name .. ": a chave " .. sound[1] .. " existe no Config.Sounds")
		t.check(string.find(Config.Sounds[sound[2]], "^rbxassetid://%d+$") ~= nil, name .. ": sem o nosso, toca um que já subiu")
	end

	-----------------------------------------------------------------
	-- 1) as contas
	-----------------------------------------------------------------
	do
		local s = Rules.new()
		t.eq(Rules.Step(s, {}, 0), nil, "ninguém: quieto")
		t.eq(Rules.Step(s, { [THIEF] = false }, 1), nil, "lá dentro, mas sem o que roubar: quieto")
		t.eq(s.Who, nil, "e não é ladrão")
		t.eq(Rules.Step(s, { [THIEF] = true }, 2), THIEF, "entrou para roubar: toca na hora")
		t.eq(s.Who, THIEF, "e a foto é a dele")
		t.eq(Rules.Step(s, { [THIEF] = true }, 2.25), nil, "uma vez só por entrada")
		t.eq(Rules.Step(s, { [THIEF] = false }, 4), nil, "o cofre esvaziou com ele lá: continua sendo o ladrão")
		t.eq(s.Who, THIEF, "até sair")
		t.check(Rules.Grab(s, THIEF, 8), "pegou a mala: toca de novo")
		Rules.Step(s, {}, 10)
		t.eq(s.Who, nil, "saiu: acabou")
	end
	do -- entra e sai sem parar: não toca de novo antes de Again, e o relógio do toque baixo é um só
		local s = Rules.new()
		Rules.Step(s, { [THIEF] = true }, 0)
		Rules.Step(s, {}, 3)
		t.eq(Rules.Step(s, { [THIEF] = true }, 6), nil, "voltou logo: sem buzina")
		t.eq(s.Who, THIEF, "mas a casa sabe que ele está lá")
		Rules.Step(s, {}, 9)
		Rules.Step(s, { [THIEF] = true }, C.Horn + C.Stay - 1)
		t.eq(s.Who, THIEF, "o relógio dele não recomeça")
		Rules.Step(s, { [THIEF] = true }, C.Horn + C.Stay + 1)
		t.eq(s.Who, nil, "morando lá dentro: a casa cansa e fica quieta")
		Rules.Step(s, {}, 40)
		t.eq(Rules.Step(s, { [THIEF] = true }, 40 + C.Again), THIEF, "voltou bem depois: toca")
	end
	do -- o teto: em qualquer minuto, com gente entrando sem parar, no máximo PerMinute; e a mala sempre tem a dela
		local s = Rules.new()
		local rings = {}
		for n = 0, 4 * 600 do
			local now = n * 0.25
			local inside = {}
			for id = 1, 12 do
				if (now + id * 7) % 31 < 6 then
					inside[id] = true
				end
			end
			if Rules.Step(s, inside, now) then
				table.insert(rings, now)
			end
		end
		local most = 0
		for i, from in rings do
			local n = 0
			for k = i, #rings do
				if rings[k] - from < 60 then
					n += 1
				end
			end
			most = math.max(most, n)
			t.check(i == 1 or from - rings[i - 1] >= C.Gap, "duas buzinas de entrada não se atropelam")
		end
		t.check(#rings > 10 and most == C.PerMinute - 1, "entradas: até " .. C.PerMinute - 1 .. " por minuto (deu " .. most .. ")")
		local full = Rules.new()
		t.check(Rules.Step(full, { [1] = true }, 0) == 1 and Rules.Step(full, { [1] = true, [2] = true }, C.Gap) == 2, "as duas entradas do minuto")
		t.eq(Rules.Step(full, { [1] = true, [2] = true, [3] = true }, 2 * C.Gap), nil, "a terceira entrada não toca")
		t.check(Rules.Grab(full, 1, 2 * C.Gap + 1), "mas quem pega a mala ainda faz tocar")
		t.check(not Rules.Grab(full, 2, 2 * C.Gap + 4), "e aí acabou o minuto")
		t.check(Rules.Grab(full, 3, 60.5), "um minuto depois da primeira, cabe outra")
	end
	do -- dois ladrões: a foto é a do último que entrou, e volta para o outro quando ele sai
		local s = Rules.new()
		Rules.Step(s, { [THIEF] = true }, 0)
		Rules.Step(s, { [THIEF] = true, [OTHER] = true }, 8)
		t.eq(s.Who, OTHER, "o último que entrou")
		Rules.Step(s, { [THIEF] = true }, 9)
		t.eq(s.Who, THIEF, "o que ficou")
		Rules.Grab(s, THIEF, 10)
		t.eq(s.Who, THIEF, "e quem pega a mala vira a foto")
	end

	-----------------------------------------------------------------
	-- 2) o servidor
	-----------------------------------------------------------------
	local function server(): any
		local w: any = { now = 5000, players = {}, inside = {}, bag = {}, sent = {}, notes = {}, over = {}, tired = {} }
		local plots, owners = {}, {}
		for index = 1, 2 do
			local function part(name: string): any
				return new("Part", name, { Position = Vector3.new(index * 100, 3, 0), Size = Vector3.new(4, 7, 0.5), CFrame = CFrame.new(index * 100, 3, 0) })
			end
			plots[index] = new("Model", "Plot" .. index, nil, { new("Model", "Built", nil, { part("Door"), part("Vault") }) })
		end
		function w.join(name: string, id: number, index: number?, over: { [string]: any }?): any
			local p = { Name = name, DisplayName = name, UserId = id, Parent = w, marks = {} }
			p.Character = new("Model", name, nil, { new("Part", "HumanoidRootPart", { Position = Vector3.new(100, 3, 0) }) })
			p.profile = { Data = { House = 1, Vault = 500, Pistons = {}, Fence = 0, Decoders = {} } }
			for key, value in over or {} do
				p.profile.Data[key] = value
			end
			table.insert(w.players, p)
			if index then
				owners[index] = p
				w.Invasion.ApplyVisuals(index)
			end
			return p
		end
		local quiet = function() end
		local Registry = {
			Plots = {
				Models = function() return plots end, SetSignAttributes = quiet, IsInside = function() return true end, PlayersInside = function() return {} end,
				OwnerOf = function(plot) return owners[table.find(plots, plot) :: number] end,
				HolderOf = function(plot) return owners[table.find(plots, plot) :: number] end, -- quem tem a casa, mesmo fora do jogo
				IndexOf = function(p) for index, one in owners do if one == p then return index end end return nil end,
			},
			Data = { Get = function(p) return p.profile end, PlayTimeNow = function(p) return w.over[p] or 1e6 end },
			Remotes = {
				Alarm = { FireClient = function(_, who, on, name, index, info) table.insert(w.sent, { who = who, on = on, name = name, index = index, info = info, at = w.now }) end },
				Event = { FireClient = quiet }, Effect = { FireAllClients = quiet },
				NotifyPlayer = function(who, key) table.insert(w.notes, who.Name .. " " .. key) end,
			},
			RateLimit = { Allow = function() return true end },
			Home = { PlayerList = function() return w.players end, InsideOf = function(p) return w.inside[p] end, OnDoor = quiet },
			Carry = { IsCarrying = function(p) return w.bag[p] == true end, Give = function(p) w.bag[p] = true return true end },
			Gangs = { Same = function(a, b) return w.gang == a or w.gang == b end },
			Neighbors = { -- a conta do dia, como o Game/Neighbors a faz: marcada assim que o malote sai
				Friend = function() return false end, Refuse = function(p) return w.tired[p] end, Loot = function() return 35 end,
				Stolen = function(p) w.tired[p] = "NEIGHBOR_DONE" end,
			},
			Economy = { Push = quiet },
		}
		local loop
		local Shared = setmetatable({}, { __index = function(_, name) return name end })
		local services: { [string]: any } = {
			ReplicatedStorage = { Shared = Shared }, RunService = { IsStudio = function() return false end },
			TweenService = { Create = function() return { Play = quiet } end }, Players = { GetPlayers = function() return w.players end },
			Workspace = { GetServerTimeNow = function() return w.now end },
		}
		w.Invasion = loadIn(t, "avenida/src/ServerScriptService/Game/Invasion.luau", {
			game = { GetService = function(_, name) return services[name] end }, script = { Parent = { Registry = Registry } },
			require = function(at) return if at == Registry then Registry else t.require("ReplicatedStorage/Shared/" .. at) end,
			os = { clock = function() return w.now end },
			task = { spawn = function(fn) loop = coroutine.create(fn) assert(coroutine.resume(loop)) end, wait = function() coroutine.yield() end, delay = quiet },
		})
		w.Invasion.Init()
		w.plots, w.Registry = plots, Registry
		function w.pass(seconds: number)
			for _ = 1, math.ceil(seconds / Config.Invasion.Tick) do
				w.now += Config.Invasion.Tick
				assert(coroutine.resume(loop))
			end
		end
		function w.steal(p: any, index: number) -- segura o cofre até o fim
			local prompt = plots[index]:FindFirstChild("Built"):FindFirstChild("Vault"):FindFirstChild("StealPrompt")
			p.Character:FindFirstChild("HumanoidRootPart").Position = Vector3.new(index * 100, 3, 0)
			prompt.PromptButtonHoldBegan:Fire(p)
			w.pass(Config.Invasion.StealHold)
			prompt.Triggered:Fire(p)
			prompt.PromptButtonHoldEnded:Fire(p)
		end
		function w.horns(index: number): number
			return plots[index]:GetAttribute("Horn") or 0
		end
		function w.last(): any
			return w.sent[#w.sent]
		end
		return w
	end

	do -- entra, pega, vai embora
		local w = server()
		local ana, beto = w.join("Ana", 1, 1), w.join("Beto", 2, 2)
		w.inside[ana] = 1
		w.pass(3)
		t.eq(w.horns(1), 0, "a dona em casa: nada toca")
		t.eq(#w.sent, 0, "nem aparece")
		w.inside[beto] = 1
		w.pass(0.25)
		t.eq(w.horns(1), 1, "o Beto entrou na casa da Ana: buzina na mesma volta do laço")
		t.eq(w.plots[1]:GetAttribute("Robber"), 2, "e a casa diz quem é")
		t.eq(w.plots[1]:GetAttribute("Alarm"), true, "a casa em alarme")
		t.eq(w.horns(2), 0, "só na casa roubada")
		local first = w.last()
		t.check(#w.sent == 1 and first.who == ana and first.on == true and first.name == "Beto" and first.index == 1, "o aviso vai uma vez, e só para a dona")
		t.check(first.info ~= nil and first.info.Id == 2 and first.info.Horn == true, "com de quem é a foto, e tocando")
		w.pass(2)
		t.eq(#w.sent, 1, "não repete a cada volta")
		w.steal(beto, 1)
		t.check(w.bag[beto] and w.horns(1) == 2, "pegou a mala: buzina de novo")
		local grab = w.last()
		t.check(grab.info and grab.info.Id == 2 and grab.info.Horn == true, "e a dona recebe de novo")
		t.check(table.find(w.notes, "Ana INVADING") == nil, "sem o aviso antigo por cima (a faixa já diz)")
		w.pass(1)
		w.inside[beto] = nil
		w.pass(0.25)
		t.eq(w.plots[1]:GetAttribute("Robber"), nil, "saiu: a casa sabe")
		w.pass(Config.Invasion.OpenFor + C.After + 1)
		t.eq(w.last().on, false, "e o alarme desliga")
		t.eq(w.plots[1]:GetAttribute("Alarm"), false, "na casa também")
		t.eq(w.horns(1), 2, "duas buzinas ao todo")
	end
	do -- só entrou para olhar e saiu
		local w = server()
		local _, beto = w.join("Ana", 1, 1), w.join("Beto", 2, 2)
		w.inside[beto] = 1
		w.pass(4)
		w.inside[beto] = nil
		w.pass(C.After + 0.5)
		t.eq(w.last().on, false, "saiu sem levar: desliga " .. C.After .. " s depois da buzina")
		local n = #w.sent
		w.inside[beto] = 1
		w.pass(2)
		t.eq(w.horns(1), 1, "voltou logo: sem buzina")
		t.check(#w.sent == n + 1 and w.last().info.Horn == false, "a dona vê a faixa, sem a buzina")
	end
	do -- quem não é ladrão
		local cases: { [string]: { over: { [string]: any }?, set: ((any, any, any) -> ())? } } = {
			["protegida depois de um roubo"] = { over = { ProtectedUntil = 5000 + 180 } },
			["escudo de novato"] = { set = function(w, ana) w.over[ana] = 60 end },
			["da mesma quadrilha"] = { set = function(w, _, beto) w.gang = beto end },
			["cofre sem nada"] = { over = { Vault = 3 } },
			["já com uma mala nas costas"] = { set = function(w, _, beto) w.bag[beto] = true end },
		}
		for why, case in cases do
			local w = server()
			local ana, beto = w.join("Ana", 1, 1, case.over), w.join("Beto", 2, 2)
			if case.set then
				case.set(w, ana, beto)
			end
			w.inside[beto] = 1
			w.pass(5)
			t.check(w.horns(1) == 0 and #w.sent == 0 and w.plots[1]:GetAttribute("Robber") == nil, "quieto: " .. why)
		end
	end
	do -- a casa de quem não está no jogo (o dono é só uma ficha, sem Parent): a rua escuta e vê a sirene, e ninguém é chamado
		local w = server()
		local dora, beto = w.join("Dora", 9, 1), w.join("Beto", 2, 2)
		table.remove(w.players, table.find(w.players, dora))
		dora.Parent, dora.Neighbor, dora.Data = nil, true, dora.profile.Data
		w.inside[beto] = 1
		w.pass(1)
		t.check(w.horns(1) == 1 and w.plots[1]:GetAttribute("Robber") == 2 and w.plots[1]:GetAttribute("Alarm") == true, "casa de quem está fora: a rua escuta")
		t.eq(#w.sent, 0, "e nenhum aviso para quem não está")
		w.inside[beto] = nil
		w.pass(C.After + 1)
		t.check(w.plots[1]:GetAttribute("Alarm") == false and w.plots[1]:GetAttribute("Robber") == nil and #w.sent == 0, "saiu: apaga do mesmo jeito")
	end
	do -- a casa de quem não está no jogo: quem levou o cofre ainda põe o gato na mesma porta aberta, e o "uma vez por dia" volta quando ela fecha
		local w = server()
		local dora, beto, caio = w.join("Dora", 9, 1), w.join("Beto", 2, 2), w.join("Caio", 3)
		table.remove(w.players, table.find(w.players, dora))
		dora.Parent, dora.Neighbor, dora.Data = nil, true, dora.profile.Data
		local machine = Vector3.new(100, 3, 0)
		local function tap(p: any): string
			local can, why = w.Invasion.CanTap(1, p, machine)
			return if can then "pode" else tostring(why)
		end
		w.inside[beto] = 1
		w.pass(1)
		t.eq(tap(beto), "pode", "o gato antes do cofre")
		w.steal(beto, 1)
		t.check(w.bag[beto] == true and w.tired[beto] == "NEIGHBOR_DONE", "levou o cofre, e a conta do dia já foi feita")
		t.eq(tap(beto), "pode", "e depois do cofre também, com a porta ainda aberta")
		w.tired[caio] = "NEIGHBOR_DONE"
		t.eq(tap(caio), "NEIGHBOR_DONE", "quem já invadiu mais cedo não aproveita a porta que outro abriu")
		w.pass(Config.Invasion.OpenFor + 1)
		t.eq(tap(beto), "NEIGHBOR_DONE", "a porta fechou: agora, só amanhã")
	end
	do -- quem mora lá dentro não prende a dona num alarme sem fim, e quem sai do jogo também não
		local w = server()
		local _, beto = w.join("Ana", 1, 1), w.join("Beto", 2, 2)
		w.inside[beto] = 1
		w.pass(C.Horn + C.Stay + C.After + 2)
		t.eq(w.last().on, false, "parado lá dentro: o alarme cansa")
		t.eq(w.plots[1]:GetAttribute("Robber"), nil, "e a casa fica quieta")
		local x = server()
		local _, caio = x.join("Ana", 1, 1), x.join("Caio", 3)
		x.inside[caio] = 1
		x.pass(1)
		table.remove(x.players, table.find(x.players, caio))
		x.pass(0.5)
		t.eq(x.plots[1]:GetAttribute("Robber"), nil, "caiu do jogo: não fica ninguém lá")
	end
	do -- o dono foge no meio da invasão: na saída a loja já esqueceu os passes dele (Main: a Store antes da Invasion). O cofre que encheu com o DINHEIRO 4x continua
		-- dividido pela renda com o 4x: senão cada ladrão levava quatro vezes mais, e dois amigos fabricavam dinheiro
		local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
		local w = server()
		local income = Config.Farm.Income
		local ana = w.join("Ana", 1, 1, { Farm = 10, House = 3, Vault = income[10] * 4 * 900 })
		local beto = w.join("Beto", 2, 2, { Farm = 20 })
		local got, times = 0, 4
		w.Registry.Plots.PlayersInside = function() return { beto } end
		w.Registry.Economy.Flow = function() return income[10] * times end
		w.Registry.Economy.AddWallet = function(_, amount) got += amount end
		w.plots[1]:SetAttribute("Flow", income[10] * times) -- a placa, a cada segundo (Plots.SetSignAttributes)
		w.inside[beto] = 1
		w.pass(1)
		w.steal(beto, 1) -- a porta fica aberta: há invasão em andamento
		local vault = ana.profile.Data.Vault
		times = 1 -- a Store já soltou a Ana
		w.Invasion.OnPlayerRemoving(ana)
		local fair = LevelRules.Stolen(math.floor(vault * Config.Invasion.StealCut), 10, 20, income[10] * 4)
		t.check(vault > 0 and math.abs(got - fair) <= fair * 1e-3, `o dono fugiu: o ladrão leva os mesmos minutos da máquina dele (deu {got}, eram {fair})`)
	end
	-- o terreno solto não guarda o ladrão de antes
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Plots.luau"), 'table%.insert%(SIGN_ATTRIBUTES, "Robber"%)') ~= nil, "o Plots limpa o Robber ao soltar o terreno")

	-----------------------------------------------------------------
	-- 3) a sirene e o som em cada tela
	-----------------------------------------------------------------
	local RIDGE = 15.2 -- a ponta da empena da casa de mentira
	local function screen(me: { [string]: any }): any
		local w: any = { now = 100, warns = {} }
		local player = new("Player", "Eu", { UserId = me.UserId })
		for key, value in me.Marks or {} do
			player:SetAttribute(key, value)
		end
		player.Character = new("Model", "Eu", nil, { new("Part", "HumanoidRootPart", { Position = Vector3.new(0, 3, 40) }) })
		local look = me.Look or { W = 20, D = 22, H = 10, Rise = 5.2 } -- a cumeeira no z 0, a parede da frente no +z
		local half = look.D / 2
		local function gable(side: number): any
			local at = CFrame.new(0, look.H + look.Rise / 2, side * half / 2)
			return new("WedgePart", "Gable", { Position = at.Position, Size = Vector3.new(look.W, look.Rise, half), CFrame = at })
		end
		local door = new("Attachment", "Door", { WorldPosition = Vector3.new(0, 0, half), WorldCFrame = CFrame.new(0, 0, half), Position = Vector3.new(0, 0, half) })
		local plot = new("Model", "Plot1", nil, {
			new("Part", "Anchors", { CFrame = CFrame.new(0, 0, 0), Position = Vector3.zero }, { door }),
			new("Model", "Built", nil, { new("Model", "House", nil, if me.Base then { new("Part", "Lintel"), new("Part", "WallFrontL") } else { gable(1), gable(-1) }) }), -- (o prédio não tem empena)
		})
		plot:SetAttribute("BaseLevel", me.Base)
		plot:SetAttribute("Owner", 1)
		local world = new("Workspace", "Workspace", nil, { new("Folder", "Plots", nil, { plot }) })
		local soundService = new("SoundService")
		local gone = new("Folder", "AvenidaFX", { Parent = world })
		local frame = signal()
		w.modules = {
			Config = Config, HomeAlarmRules = Rules, LevelBook = t.require("ReplicatedStorage/Shared/LevelBook"), LevelRules = t.require("ReplicatedStorage/Shared/LevelRules"),
			Locale = { T = function(key, args) return key .. (if args and args.name then ":" .. args.name else "") end },
			FX = {
				Folder = function() return gone end, Sound = function(name) table.insert(w.beeps, name) end,
				Block = function(parent, size, color, shape) return new("Part", "Part", { Size = size, Color = color, Shape = shape, CFrame = CFrame.new(), Transparency = 0, Parent = parent }) end,
			},
		}
		w.beeps, w.tasks = {}, {}
		local services: { [string]: any } = {
			ReplicatedStorage = new("ReplicatedStorage", nil, nil, { new("Folder", "Shared", nil, { new("ModuleScript", "Config"), new("ModuleScript", "HomeAlarmRules"), new("ModuleScript", "Locale"), new("ModuleScript", "LevelBook"), new("ModuleScript", "LevelRules") }), new("Folder", "Remotes", nil, { new("RemoteEvent", "Alarm") }) }),
			Players = { LocalPlayer = player, GetPlayerByUserId = function(_, id) return if id == 2 then { DisplayName = "Beto", UserId = 2 } else nil end },
			RunService = { RenderStepped = frame, Heartbeat = frame }, SoundService = soundService,
			TweenService = { Create = function(_, one, _, goal) return { Play = function() for key, value in goal do one[key] = value end end, Cancel = function() end } end }, Workspace = world,
		}
		w.env = {
			game = { GetService = function(_, name) return services[name] end }, workspace = world,
			os = { clock = function() return w.now end },
			warn = function(...) table.insert(w.warns, table.concat({ ... }, " ")) end,
			task = {
				spawn = function(fn, ...) local co = coroutine.create(fn) table.insert(w.tasks, { co = co, at = w.now }) local ok, wait = coroutine.resume(co, ...) assert(ok, wait) w.tasks[#w.tasks].at = w.now + (wait or 0) return co end,
				wait = function(s) coroutine.yield(s or 0) return s or 0 end,
				delay = function(s, fn) table.insert(w.tasks, { co = coroutine.create(fn), at = w.now + s }) end,
			},
		}
		function w.pass(seconds: number, each: (() -> ())?)
			local steps = math.max(1, math.ceil(seconds * 30))
			for _ = 1, steps do
				w.now += seconds / steps
				for _, one in table.clone(w.tasks) do
					if w.now >= one.at and coroutine.status(one.co) == "suspended" then
						local ok, wait = coroutine.resume(one.co)
						assert(ok, wait)
						one.at = w.now + (wait or 0)
					end
				end
				frame:Fire(seconds / steps)
				if each then
					each()
				end
			end
		end
		w.player, w.plot, w.world, w.soundService, w.folder, w.services = player, plot, world, soundService, gone, services
		-- os sons tocando agora: { alto = o da buzina, baixo = o do laço }
		function w.heard(): { any }
			local out = {}
			for _, root in { world, soundService } do
				for _, d in root:GetDescendants() do
					if rawget(d, "_class") == "Sound" and d.Playing and d.Volume > 0.001 then
						table.insert(out, { sound = d, far = root == world, loop = d.Looped == true, volume = d.Volume })
					end
				end
			end
			return out
		end
		function w.alone(): any
			local list = w.heard()
			t.eq(#list, 1, "um som só")
			return list[1] or { sound = {}, volume = 0 }
		end
		function w.module(name: string): any
			local folder = new("Folder", "Scripts")
			for other in w.modules do
				new("ModuleScript", other, { Parent = folder })
			end
			w.env.script = { Parent = folder }
			w.env.require = function(at) return assert(w.modules[at.Name], at.Name) end
			local made = loadIn(t, CLIENT .. name .. ".luau", w.env)
			w.modules[name] = made
			return made
		end
		function w.ring() -- o que o servidor faz quando o Beto entra
			plot:SetAttribute("Robber", 2)
			plot:SetAttribute("Horn", (plot:GetAttribute("Horn") or 0) + 1)
		end
		return w
	end
	local LOUD = Config.Sounds.Volume

	do -- quem passa perto: o som vem da casa
		local w = screen({ UserId = 9 })
		w.module("HomeSiren").Start()
		w.pass(1)
		t.eq(#w.heard(), 0, "sem ladrão: silêncio")
		t.eq(#w.folder:GetChildren(), 0, "e nenhuma sirene no telhado")
		w.ring()
		w.pass(0.5)
		local one = w.alone()
		t.check(one.far and not one.loop, "vem da casa")
		t.check(math.abs(one.volume - LOUD * C.Volume.Near) < 0.01, "no volume de quem está perto")
		t.eq(one.sound.Parent.Name, "Anchors", "da frente dela, e não de dentro da sirene, que some e troca de telhado")
		w.pass(C.Horn)
		local low = w.alone()
		t.check(low.loop and low.volume < one.volume * 0.5, "depois da buzina, o toque baixo")
		t.check(low.volume > 0.02, "que se escuta")
		w.plot:SetAttribute("Robber", nil)
		w.pass(C.Fade + 0.2)
		t.eq(#w.heard(), 0, "o ladrão saiu: acaba")
		t.eq(table.concat(w.warns, "; "), "", "sem nenhum aviso")
	end
	do -- o caso de sempre: o ladrão demora mais que a sirene e sai com o toque baixo no meio; e a casa trocada no meio da buzina
		local w = screen({ UserId = 9 })
		w.module("HomeSiren").Start()
		w.ring()
		w.pass(C.After + 2)
		t.check(w.alone().loop, "ele ainda está lá")
		w.plot:SetAttribute("Robber", nil)
		w.pass(C.Fade + C.Siren.Rise + 0.3)
		t.eq(#w.heard() + #w.folder:GetChildren(), 0, "saiu: o som e a sirene acabam juntos")
		t.eq(table.concat(w.warns, "; "), "", "sem erro no meio do caminho")
		w.ring()
		w.pass(0.6)
		local before = w.alone()
		w.plot:FindFirstChild("Built"):Destroy()
		w.pass(0.1)
		t.check(w.alone().sound == before.sound and not before.loop, "a casa foi refeita no meio: a buzina continua a mesma")
		new("Model", "Built", { Parent = w.plot }, { new("Model", "House", nil, { new("WedgePart", "Gable", { Size = Vector3.new(20, 5.2, 11), CFrame = CFrame.new(0, RIDGE + 6 - 2.6, 0) }) }) })
		w.pass(C.Siren.Rise + 0.2)
		t.check(#w.folder:GetChildren() == 1 and w.folder:GetChildren()[1]:FindFirstChild("Base").CFrame.Position.Y > RIDGE + 4, "e a sirene sobe no telhado novo")
		t.eq(#w.heard(), 1, "com um som só")
		t.eq(table.concat(w.warns, "; "), "", "sem erro")
	end
	do -- o ladrão: lá dentro o som é na cara
		local w = screen({ UserId = 2, Marks = { HomeIn = 1 } })
		w.module("HomeSiren").Start()
		w.ring()
		w.pass(0.3)
		local one = w.alone()
		t.check(not one.far and math.abs(one.volume - LOUD * C.Volume.Inside) < 0.01, "o ladrão toma o susto")
	end
	do -- a dona: aqui a sirene não toca sozinha (quem manda é o Alarm, que sabe das cenas); mandada, é alta e de qualquer lugar
		local w = screen({ UserId = 1 })
		local HomeSiren = w.module("HomeSiren")
		HomeSiren.Start()
		w.ring()
		w.pass(0.3)
		t.eq(#w.heard(), 0, "a dona: só pelo Alarm")
		t.check(#w.folder:GetChildren() > 0, "mas a sirene da casa dela gira")
		HomeSiren.Ring(1, true)
		w.pass(0.3)
		local one = w.alone()
		t.check(not one.far and math.abs(one.volume - LOUD * C.Volume.Owner) < 0.01 and C.Volume.Owner >= C.Volume.Inside, "de qualquer lugar da avenida")
		w.pass(C.Horn)
		t.check(w.alone().loop and not w.alone().far, "e baixo enquanto o ladrão está lá")
		w.pass(C.Stay + 1)
		t.eq(#w.heard(), 0, "mas não para sempre")
		HomeSiren.Ring(1, true)
		w.pass(0.2)
		HomeSiren.Hush(1)
		w.pass(C.Fade + 0.2)
		t.eq(#w.heard(), 0, "o servidor desligou: silêncio")
	end
	do -- o botão "Som de fundo" dos Ajustes: a buzina é um aviso e continua, mais baixa; o toque baixo some
		local w = screen({ UserId = 9, Marks = { AmbienceOff = true } })
		w.module("HomeSiren").Start()
		w.ring()
		w.pass(0.3)
		t.check(math.abs(w.alone().volume - LOUD * C.Volume.Near * C.Quiet) < 0.01 and C.Quiet < 1, "com o som de fundo desligado, a buzina baixa")
		w.pass(C.Horn)
		t.eq(#w.heard(), 0, "e nada de toque baixo")
	end
	do -- a sirene no telhado: em pé no cume, gira e pisca devagar; "menos movimento" e "gráficos leves"
		local function look(marks: { [string]: any }): (any, any)
			local w = screen({ UserId = 9, Marks = marks })
			w.module("HomeSiren").Start()
			w.ring()
			w.pass(1.2)
			local rig = { parts = 0, lights = {}, beams = 0, low = math.huge, high = -math.huge, side = 0, spin = nil, floats = {} }
			for _, d in w.folder:GetDescendants() do
				if d:IsA("BasePart") and (d.Transparency or 0) < 1 then
					rig.parts += 1
					local half = math.max(d.Size.X, d.Size.Y, d.Size.Z) / 2
					rig.low, rig.high = math.min(rig.low, d.CFrame.Position.Y - half), math.max(rig.high, d.CFrame.Position.Y + half)
					rig.side = math.max(rig.side, math.abs(d.CFrame.Position.X) + half, math.abs(d.CFrame.Position.Z) + half)
				elseif d:IsA("Light") then
					table.insert(rig.lights, d)
				elseif rawget(d, "_class") == "Beam" then
					rig.beams += 1
				end
				if d.Name == "Mirror" then
					rig.spin = d
				end
			end
			return rig, w
		end
		local rig, w = look({})
		t.check(rig.parts >= 5 and rig.parts <= 24, "poucas peças (" .. rig.parts .. ")")
		t.check(rig.low < RIDGE - 0.4, "o pé entra no telhado: nada flutua (" .. rig.low - RIDGE .. ")")
		t.check(rig.high > RIDGE + 2.5 and rig.high < RIDGE + 7 and rig.side < 7, "dá para ver da rua, sem passar da casa")
		t.check(#rig.lights >= 2 and rig.beams == 2, "a luz e os dois fachos")
		local turn = rig.spin.CFrame.LookVector
		local shine, flips, before, up = {}, 0, nil, nil
		w.pass(3, function()
			local b = rig.lights[1].Brightness
			table.insert(shine, b)
			if before and math.abs(b - before) > 1e-4 then
				local rising = b > before
				if up ~= nil and rising ~= up then
					flips += 1
				end
				up = rising
			end
			before = b
		end)
		t.check((rig.spin.CFrame.LookVector - turn).Magnitude > 0.05, "o espelho gira")
		t.check(math.max(table.unpack(shine)) > 2 * math.min(table.unpack(shine)), "a luz pisca")
		t.check(flips / 2 / 3 <= 3, "nunca mais de três piscadas por segundo (" .. flips / 2 / 3 .. ")")
		w.plot:SetAttribute("Robber", nil)
		w.pass(C.After + 1)
		t.eq(#w.folder:GetChildren(), 0, "e ela some sozinha")

		local calm, still = look({ LessMotion = true })
		local at, glow = calm.spin.CFrame, calm.lights[1].Brightness
		local moved = false
		still.pass(2, function()
			moved = moved or (calm.spin.CFrame.Position - at.Position).Magnitude > 1e-3 or (calm.spin.CFrame.LookVector - at.LookVector).Magnitude > 1e-3 or math.abs(calm.lights[1].Brightness - glow) > 1e-3
		end)
		t.check(not moved and glow > 0, "menos movimento: acesa e parada")
		local light = look({ LowGfx = true })
		t.check(light.parts >= 5 and #light.lights == 0 and light.beams == 0, "gráficos leves: a peça, sem luz nem facho")
	end
	do -- a casa da coroa (CrownFX), que paira em cima da cumeeira: a sirene nasce na frente dela, no telhado, sem uma entrar na outra nem tapar a outra
		local RIM = 5.28 -- o raio do aro da coroa grande (CoroaAvenida, no art/blender/Disputa.py), vezes o tamanho dela em cada casa
		for level, look in Config.PlotLook.House do
			local seat, half = Config.Crown.Seat[level], look.D / 2
			local foot, rim, axis = seat[1] - Config.CrownLook.Bob[1], RIM * seat[3], half + seat[2]
			local function rise(crown: number): (any, any)
				local w = screen({ UserId = 9, Look = look })
				local dispute = new("Folder", "Dispute", { Parent = w.services.ReplicatedStorage })
				dispute:SetAttribute("Crown", crown)
				w.module("HomeSiren").Start()
				w.ring()
				w.pass(1.2)
				return w, dispute
			end
			local function base(w: any): any return w.folder:FindFirstChild("Base", true) end
			-- cada peça: o raio dela deitada, e de que altura até que altura
			local function gap(w: any): number
				local least = math.huge
				for _, d in w.folder:GetDescendants() do
					if d:IsA("BasePart") and (d.Transparency or 0) < 1 then
						local at, stands = d.CFrame.Position, d.Name == "Base" or d.Name == "Ring" or d.Name == "Lens" or d.Name == "Leg"
						local r = if stands then d.Size.Y / 2 else math.max(d.Size.X, d.Size.Y, d.Size.Z) / 2
						local tall = if stands then d.Size.X / 2 else r
						if at.Y + tall > foot then
							local wide = if stands then r else math.sqrt(math.max(0, r * r - math.max(0, foot - at.Y) ^ 2)) -- da bola, só a fatia que passa do pé da coroa
							least = math.min(least, math.sqrt(at.X ^ 2 + (at.Z - axis) ^ 2) - wide - rim)
						end
					end
				end
				return least
			end
			local plain = rise(2) -- a coroa está em outra casa
			t.check(math.abs(base(plain).CFrame.Position.Z) < 0.01 and gap(plain) < 0, "casa " .. level .. ": sem a coroa, no meio do telhado")
			local w, dispute = rise(1)
			t.check(gap(w) > 0.2, "casa " .. level .. ": a sirene não entra na coroa (folga " .. string.format("%.2f", gap(w)) .. ")")
			local at, size = base(w).CFrame.Position, base(w).Size
			local ring = w.folder:FindFirstChild("Ring", true)
			t.check(at.Z + ring.Size.Y / 2 < half + Config.PlotLook.Roof.Eave, "casa " .. level .. ": e não passa do beiral")
			local slope = look.Rise / half
			t.check(at.Y - size.X / 2 < look.H + look.Rise - (at.Z + size.Y / 2) * slope + 0.3, "casa " .. level .. ": o pé entra no telhado até na beirada de baixo")
			local dome = w.folder:FindFirstChild("Dome", true)
			local top, z = dome.CFrame.Position.Y + dome.Size.Y / 2, dome.CFrame.Position.Z
			t.check(top > look.H + look.Rise - z * slope + 3, "casa " .. level .. ": e a cúpula aparece inteira")
			local eye = Vector3.new(0, 5.5, half + 32) -- quem está na rua
			local line = top + (top - eye.Y) / (eye.Z - z) * (z - axis - rim)
			t.check(line - foot < 1.6, "casa " .. level .. ": da rua, ela tapa no máximo o rodapé da coroa (" .. string.format("%.2f", line - foot) .. ")")
			-- a coroa chegou no meio do alarme (o dono daqui acabou de tomar): a sirene muda de lugar; foi embora: não precisa voltar
			local late, there = rise(0)
			t.check(math.abs(base(late).CFrame.Position.Z) < 0.01, "casa " .. level .. ": ninguém com a coroa")
			there:SetAttribute("Crown", 1)
			late.pass(1)
			t.check(gap(late) > 0.2 and #late.folder:GetChildren() == 1, "casa " .. level .. ": a coroa pousou, a sirene sai de baixo")
			there:SetAttribute("Crown", 2)
			late.pass(0.1)
			t.check(gap(late) > 0.2 and #late.heard() == 1, "casa " .. level .. ": e a coroa foi embora: tudo continua")
			dispute:SetAttribute("Crown", 1)
			w.plot:SetAttribute("Robber", nil)
			w.pass(C.After + 1)
			t.check(#w.folder:GetChildren() == 0 and #w.warns == 0, "casa " .. level .. ": e some sozinha")
		end
	end
	do -- da Pedra em diante a base é o prédio: a sirene fica em cima da portaria, pousada nela, do lado da porta e à vista do portão; com a coroa ou sem
		local P = t.require("ReplicatedStorage/Shared/LevelBook").Porch
		for _, level in { 4, 10, 30 } do
			for _, crown in { 1, 2 } do
				local w = screen({ UserId = 9, Base = level })
				new("Folder", "Dispute", { Parent = w.services.ReplicatedStorage }):SetAttribute("Crown", crown)
				w.module("HomeSiren").Start()
				w.ring()
				w.pass(1.2)
				local where, low, front = "nível " .. level .. ": ", math.huge, 11 -- (a porta do estúdio: z = half)
				t.eq(#w.folder:GetChildren(), 1, where .. "uma sirene")
				for _, d in w.folder:GetDescendants() do
					if d:IsA("BasePart") and (d.Transparency or 0) < 1 then
						local at, half = d.CFrame.Position, math.max(d.Size.X, d.Size.Y, d.Size.Z) / 2
						low = math.min(low, at.Y - half)
						t.check(math.abs(at.X) + half < P.W / 2 + 0.05 and at.Z + half < front + P.Front + 0.05, where .. d.Name .. " não sobra da portaria")
						t.check(d.Name ~= "Bell" and d.Name ~= "Leg", where .. "sem as cornetas, que ficariam no ar")
					end
				end
				local base = w.folder:FindFirstChild("Base", true).CFrame.Position
				t.check(low < P.H + 0.1 and base.Y > P.H - 0.6 and base.Y < P.H + 3, where .. "o pé pousa em cima da portaria (" .. string.format("%.2f", low - P.H) .. ")")
				t.check(base.Z < front + P.Front and base.Z > front + P.Back, where .. "em cima dela, e não na rua nem dentro do prédio")
				t.eq(#w.warns, 0, where .. "sem aviso na Saída")
			end
		end
	end
	do -- entrou no servidor com o roubo no meio: vê a sirene e escuta o toque baixo, sem a buzina atrasada
		local w = screen({ UserId = 9 })
		w.plot:SetAttribute("Horn", 7)
		w.plot:SetAttribute("Robber", 2)
		w.module("HomeSiren").Start()
		w.pass(1)
		t.check(w.alone().loop, "só o toque baixo")
		t.check(#w.folder:GetChildren() > 0, "e a sirene")
	end

	-----------------------------------------------------------------
	-- 4) a tela da dona
	-----------------------------------------------------------------
	local function owner(marks: { [string]: any }?): any
		local w = screen({ UserId = 1, Marks = marks })
		w.rings, w.hushed, w.edge, w.busy, w.faces, w.shift = {}, 0, false, {}, {}, nil
		local function create(class: string, props: { [string]: any }, kids: { any }?): any
			local one = new(class, nil, nil, kids)
			for key, value in props do
				one[key] = value
			end
			return one
		end
		local quiet = function() end
		w.modules.UIKit = {
			Colors = setmetatable({}, { __index = function() return roblox.Color3.new(1, 0, 0) end }), TOP_INSET = 40, TitleFont = "Titulo", Font = "Texto",
			create = create, corner = function() return nil end, border = function() return nil end, autoScale = quiet, popIn = quiet, pulse = quiet,
			label = function(props) return create("TextLabel", props) end, lessMotion = function() return w.player:GetAttribute("LessMotion") == true end,
		}
		w.modules.Juice = { Punch = quiet, Shake = quiet }
		w.modules.HomeSiren = { Start = quiet, Ring = function(index, loud) table.insert(w.rings, { index = index, loud = loud, at = w.now }) end, Hush = function() w.hushed += 1 end }
		w.modules.ShopAlarmEdge = { Hold = function(on) w.edge = on end }
		w.modules.ScreenTurn = { Busy = function() return w.busy end }
		w.modules.PanelKit = { Face = function(parent, id) table.insert(w.faces, id) return create("Frame", { Name = "Face", Parent = parent }) end }
		local gui = new("ScreenGui")
		w.Alarm = w.module("Alarm")
		w.Alarm.Start(gui, function(on, height) w.shift = if on then height else nil end)
		w.banner = gui:FindFirstChild("AlarmBanner")
		w.remote = w.services.ReplicatedStorage:FindFirstChild("Remotes"):FindFirstChild("Alarm").OnClientEvent
		function w.text(): string
			local out = {}
			for _, d in w.banner:GetDescendants() do
				if rawget(d, "_class") == "TextLabel" and d.Visible ~= false and (d.Parent == w.banner or d.Parent.Visible ~= false) and d.Text ~= "" then
					table.insert(out, d.Text)
				end
			end
			table.sort(out)
			return table.concat(out, " | ")
		end
		function w.rob(horn: boolean)
			w.plot:SetAttribute("Robber", 2)
			w.remote:Fire(true, "Beto", 1, { Id = 2, Horn = horn })
			w.pass(0.1)
		end
		return w
	end
	do
		local w = owner()
		w.rob(true)
		t.check(w.banner.Visible and w.Alarm.IsActive(), "a faixa aparece")
		t.eq(w.text(), "ROBBING | ROBBING_WHO:Beto", "e diz que estão roubando, e quem")
		t.eq(w.faces[#w.faces], 2, "com a foto dele")
		t.eq(w.shift, C.Banner[2] + Config.AlarmBanner.Gap, "os outros avisos descem o tamanho dela")
		t.check(#w.rings == 1 and w.rings[1].index == 1 and w.rings[1].loud == true, "a buzina toca")
		t.check(w.edge, "a beirada vermelha acende")
		t.check(w.player.Character:FindFirstChild("AlarmBeam", true) ~= nil, "a seta até em casa")
		w.remote:Fire(true, "Beto", 1) -- o aviso antigo (o portão, a porta) não troca a faixa do roubo
		w.pass(0.1)
		t.eq(w.text(), "ROBBING | ROBBING_WHO:Beto", "e a faixa continua")
		w.plot:SetAttribute("Robber", nil)
		w.pass(1)
		t.check(not w.edge and w.banner.Visible, "o ladrão saiu: a beirada apaga, a faixa fica até o servidor desligar")
		w.remote:Fire(false)
		w.pass(0.1)
		t.check(not w.banner.Visible and not w.Alarm.IsActive() and w.hushed > 0 and w.player.Character:FindFirstChild("AlarmBeam", true) == nil, "desligou: some tudo")
		w.remote:Fire(true, "Caio", 1)
		w.pass(0.1)
		t.check(w.text() == "INVADING:Caio" and #w.rings == 1 and not w.edge, "mexendo na porta: a faixa de sempre, sem buzina")
		t.eq(w.shift, Config.AlarmBanner.BannerH + Config.AlarmBanner.Gap, "do tamanho de sempre")
		w.rob(true) -- a porta e, logo depois, o roubo: a faixa cresce na hora, e os avisos vão junto
		t.check(w.text() == "ROBBING | ROBBING_WHO:Beto" and w.shift == C.Banner[2] + Config.AlarmBanner.Gap, "e vira a do roubo")
	end
	do -- com uma janela aberta (a loja, o álbum, os golpes) a faixa fica na frente dela; na corrida, embaixo do cronômetro
		local main = t.readFile(CLIENT .. "ClientMain.client.luau")
		t.check(string.find(main, "pcall(Alarm.Start, toastGui, ", 1, true) ~= nil, "a faixa mora na tela dos avisos")
		t.check(string.find(main, 'local toastGui = UI%.create%("ScreenGui", {[^}]-DisplayOrder = Config%.UI%.Panel%.ToastDisplayOrder') ~= nil, "que tem a camada dela")
		t.check(Config.UI.Panel.ToastDisplayOrder > Config.UI.Panel.DisplayOrder, "em cima das janelas")
		local w = owner()
		local spot, tutorial = 66, nil
		local toasts = {}
		local top = luau.load(string.match(main, "\n(local alarmShift = 0\n.-\nend\n)") .. "return function(alarm, race, robo) alarmShift, raceBottom, roboBottom = alarm, race, robo layoutTop() end", {
			debugName = "layoutTop",
			environment = setmetatable({
				Hud = { CenterTop = function() return 0 end }, UI = { TOP_INSET = 58, currentScale = function() return 1 end }, T = { Margin = 8 }, UDim2 = roblox.UDim2, toastHost = toasts,
				TutorialUI = { SetTop = function(y) tutorial = y end }, RouteGuide = { SetTop = function() end }, Alarm = { SetTop = function(y) spot = y w.Alarm.SetTop(y) end },
			}, { __index = getfenv() }) :: any,
		})() :: any
		top(0, 0, 0)
		t.check(toasts.Position.Y.Offset == 66 and tutorial == 66, "sem alarme, os avisos onde sempre estiveram")
		top(78, 0, 0)
		t.check(spot == 66 and w.banner.Position.Y.Offset == 66 and toasts.Position.Y.Offset == 144, "com ele, a faixa no alto e os avisos embaixo dela")
		top(0, 117, 0)
		t.check(toasts.Position.Y.Offset == 117 and tutorial == 66, "correndo: os avisos embaixo do cronômetro, como antes")
		top(78, 117, 0)
		t.check(w.banner.Position.Y.Offset == 117 and toasts.Position.Y.Offset == 195, "correndo e roubado: o cronômetro, a faixa e os avisos, um embaixo do outro")
		top(78, 0, 90)
		t.eq(w.banner.Position.Y.Offset, 90, "e embaixo da vida do robô")
	end
	do -- a beirada não fica acesa o tempo todo, mesmo com o ladrão morando lá
		local w = owner()
		w.rob(true)
		w.pass(C.Edge + 1)
		t.check(not w.edge, "a beirada cansa")
	end
	do -- em casa, a seta não atravessa o chão
		local w = owner({ HomeIn = 1 })
		w.rob(true)
		t.check(w.player.Character:FindFirstChild("AlarmBeam", true) == nil and w.banner.Visible, "a dona já está em casa: sem seta")
	end
	for _, scene in { "Title", "Cinema", "Comic" } do -- no meio de uma cena, nada; acabou e o ladrão continua lá: agora sim
		local w = owner()
		w.busy = { [scene] = true }
		w.rob(true)
		w.pass(3)
		t.check(#w.rings == 0 and not w.banner.Visible and not w.edge and not w.Alarm.IsActive(), scene .. ": nada na tela nem no som")
		w.busy = {}
		w.pass(1)
		t.check(#w.rings == 1 and w.banner.Visible and w.edge, scene .. ": acabou a cena, o alarme toca")
		local gone = owner()
		gone.busy = { [scene] = true }
		gone.rob(true)
		gone.plot:SetAttribute("Robber", nil)
		gone.pass(1)
		gone.busy = {}
		gone.pass(2)
		t.check(#gone.rings == 0 and not gone.banner.Visible, scene .. ": o ladrão já foi: não toca atrasado")
	end
	do -- voltou logo depois de sair: a faixa, sem a buzina
		local w = owner()
		w.rob(false)
		t.check(w.banner.Visible and #w.rings == 1 and w.rings[1].loud == false, "sem a buzina, só o toque baixo")
	end

	-----------------------------------------------------------------
	-- 5) a SENHA DO DIA: para o alarme ela é uma cena, e só acaba quando a pessoa quer
	-----------------------------------------------------------------
	local D = Config.DailyCode
	local function code(state: { [string]: any }, reply: any): any
		local w = owner()
		local shared = w.services.ReplicatedStorage:FindFirstChild("Shared")
		for _, name in { "NatalScreenRules", "CodeRules", "RobberyRules", "HeistRules", "CutRules", "CombatRules", "OpeningRules", "SpeedGate", "StartRules", "TreadmillRules" } do
			new("ModuleScript", name, { Parent = shared })
			w.modules[name] = t.require("ReplicatedStorage/Shared/" .. name)
		end
		local all = new("PlayerGui", "PlayerGui", { Parent = w.player })
		w.toasts = w.banner.Parent -- a tela dos avisos, onde a faixa mora (a cena a esconde)
		w.toasts.Name, w.toasts.Enabled, w.toasts.Parent = "AvenidaToasts", true, all
		w.player:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
		new("Humanoid", "Humanoid", { Health = 100, MoveDirection = Vector3.zero, Jump = false, Parent = w.player.Character })
		w.world.CurrentCamera = new("Camera", "Camera", { CFrame = CFrame.new(0, 10, 20), FieldOfView = 70 })
		local quiet = function() end
		local services = w.services
		services.Players.GetPlayers = function() return { w.player } end
		services.RunService.PreRender, services.RunService.BindToRenderStep, services.RunService.UnbindFromRenderStep = services.RunService.RenderStepped, quiet, quiet
		services.ContextActionService, services.GuiService = { BindActionAtPriority = quiet, UnbindAction = quiet }, {}
		services.ProximityPromptService = { Enabled = true, PromptTriggered = signal() }
		services.UserInputService = { TouchEnabled = true, KeyboardEnabled = false, GetLastInputType = function() return roblox.Enum.UserInputType.Touch end, LastInputTypeChanged = signal() }
		new("RemoteFunction", "DailyCode", { Parent = services.ReplicatedStorage:FindFirstChild("Remotes"), InvokeServer = function() return reply end })
		local UI = w.modules.UIKit
		UI.viewport, UI.popOut = function() return roblox.Vector2.new(812, 375) end, quiet
		UI.button = function(props) return UI.create("TextButton", props) end
		UI.burst = function(parent, name) return UI.create("TextLabel", { Name = name, Parent = parent }) end
		w.modules.FX.Puff, w.modules.UISound, w.modules.Wayfinder = quiet, { Play = quiet }, { Veil = quiet }
		w.modules.CodePig = setmetatable({
			Ready = function() return true end, Frame = function() return CFrame.new() end, Act = function(act, over) if over then w.env.task.delay(D.Scene[act], over) end end,
		}, { __index = function() return quiet end })
		w.cards = 0
		w.modules.CodeScreen = { Build = function()
			return setmetatable({ Card = function() w.cards += 1 end }, { __index = function() return quiet end })
		end }
		w.module("ScreenTurn")
		w.module("Cutscenes")
		w.CodeGame = w.module("CodeGame")
		w.CodeGame.Start()
		w.CodeGame.SetSnapshot(state)
		function w.screen(): any return all:FindFirstChild("AvenidaCode") end
		function w.seen(): boolean return w.banner.Visible == true and w.toasts.Enabled == true end
		return w
	end
	local today = { Day = 7, Left = 3600, Tries = {}, Won = false, Over = false, Total = 0 }
	do
		local w = code(today)
		t.check(w.CodeGame.Open() and w.screen() ~= nil, "a tela da senha abre")
		w.pass(20)
		t.check(w.screen() ~= nil and not w.toasts.Enabled, "fica aberta o tempo que a pessoa quiser, sem os avisos")
		w.rob(true)
		w.pass(0.9)
		t.eq(w.screen(), nil, "estão roubando a casa dela: a senha sai da frente")
		t.check(w.seen() and w.edge, "em 1 s ela vê a faixa e a beirada")
		t.check(#w.rings == 1 and w.rings[1].loud, "e escuta a buzina, uma vez só")
	end
	do -- no meio do prêmio: o porco espirra as moedas, o cartão aparece, e aí sim
		local won = { Day = 7, Left = 3600, Tries = {}, Won = true, Over = true, Total = 1, Code = "1234" }
		local w = code(today, { Ok = true, Money = 900, Result = { Marks = { 2, 2, 2, 2 }, N = 1, Won = true, Over = true, Near = false }, State = won })
		w.CodeGame.Open()
		w.pass(1)
		for n = 1, D.Slots do
			w.CodeGame.Key(n)
		end
		w.env.task.spawn(w.CodeGame.Try)
		w.pass(0.2)
		w.rob(true) -- a resposta ainda está virando
		w.pass(D.Slots * D.Scene.Flip + D.Scene.Read + D.Scene.Sneeze - 0.8)
		t.check(w.screen() ~= nil and w.cards == 0 and #w.rings == 0, "o prêmio dela não é cortado")
		w.pass(1)
		t.check(w.screen() ~= nil and w.cards == 1, "e dá para ver o cartão")
		w.pass(D.UI.Robbed + 1)
		t.check(w.screen() == nil and w.seen() and #w.rings == 1, "depois a senha sai, e o alarme toca")
	end
	do -- com o cartão do dia aberto há muito tempo, sai na hora
		local w = code({ Day = 7, Left = 3600, Tries = {}, Won = false, Over = true, Total = 0, Code = "1234" })
		w.CodeGame.Open()
		w.pass(20)
		t.check(w.screen() ~= nil and w.cards == 1, "o cartão do dia")
		w.rob(true)
		w.pass(0.9)
		t.check(w.screen() == nil and w.seen() and #w.rings == 1, "não segura o alarme")
	end
	do -- quem já viu o alarme e abriu a senha mesmo assim não é expulsa; pegaram a mala: é notícia nova
		local w = code(today)
		w.rob(true)
		w.pass(1)
		t.check(w.seen() and #w.rings == 1, "o alarme")
		w.CodeGame.Open()
		w.pass(3)
		t.check(w.screen() ~= nil, "ela sabe, e escolheu jogar")
		w.rob(true)
		w.pass(0.9)
		t.check(w.screen() == nil and w.seen() and #w.rings == 2, "pegaram a mala: aí ela sai")
	end
end
