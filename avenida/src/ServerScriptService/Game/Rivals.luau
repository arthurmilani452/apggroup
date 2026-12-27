--[[
	Rivals (servidor): os LADRÕES RIVAIS (Config.Rivals; as contas no Shared/RivalRules). Com pouca gente no servidor, até três ladrões nossos moram nas casas vagas da
	praça, roubam as lojas de perto de quem joga e fogem com o saco; quem alcança e derruba fica com ele. De vez em quando um deles tenta a casa de alguém.
	- Cada um anda sempre em cima de uma rota (builder/trilhas.py), então nunca atravessa parede. O servidor guarda só "em que ponto estava, a que horas e a que
	  velocidade": cada tela faz a mesma conta e desenha o corpo liso. Aqui, uma caixa invisível (IsGuard, Rival = o Id) anda junto: é nela que se bate.
	- Nunca gastam o estoque das lojas, nunca ficam na frente do caixa, e o dinheiro do saco é o deles: ninguém perde um assalto por causa deles.
	- Ninguém aparece do nada: cada um sai do bueiro da primeira quadra (um de cada vez), corre até o terreno vago, e a casa levanta quando ele está chegando. Com mais
	  gente no servidor ele volta para o bueiro, e a casa some quando ele se afasta.
	- A casa de alguém: só de quem já perdeu o escudo de novato, não está protegido, já terminou a lição, tem dinheiro que valha a pena e não está sendo invadido. O
	  cachorro morde, o segurança joga na rua, e o dono no salão assusta. O que ele leva é pouco, e quem recupera ganha um tanto a mais.
	- O atributo Leg do corpo diz tudo à tela, de uma vez só (RivalRules.Say): a rota, o ponto, a hora, a velocidade, o que ele está fazendo e o saco.
	  Rivals.Make(deps)                  - as mesmas regras com o relógio, a sorte, as pessoas e o mundo de fora (o spec do Lune usa falsos)
	  Rivals.Hurt(corpo, dano, quem)     - o golpe (o Combat chama); true = acertou
	  Rivals.Bodies / Slip               - para a fuga (Escape): a casca de banana derruba o rival também
	  Rivals.Yield()                     - precisam de uma casa agora (o Plots, quando não há vaga): o último deles devolve o terreno, e diz qual é
	  Rivals.OnPlayerRemoving(pessoa)    - o que um deles tirou do cofre dela volta antes de o save ser gravado
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeGuardRules = require(ReplicatedStorage.Shared.HomeGuardRules)
local PoliceRules = require(ReplicatedStorage.Shared.PoliceRules)
local Rules = require(ReplicatedStorage.Shared.RivalRules)
local Registry = require(script.Parent.Registry)

local Rivals = {}

local C = Config.Rivals
local R = C.Raid

Rivals.Warn = warn -- o spec troca

export type Person = { Id: any, X: number, Z: number, Speed: number, Zone: number, Done: boolean, Ready: boolean } -- Done = já terminou a lição; Ready = e está em pé, no mapa
export type House = { Plot: number, Fence: number, Level: number?, Vault: number, Income: number, Security: number, Dog: number, Guard: number, Inside: boolean } -- Inside = o dono está no salão
export type Actor = {
	Who: any, Index: number, Home: number, Key: string, Route: Rules.Route,
	Kind: string, S: number, T: number, V: number, Since: number, Till: number?, -- a perna de agora: o ponto, a hora e a velocidade; Till = quando o jeito acaba
	Health: number, Smokes: number, Safe: number, Bag: any?, Goal: any?, Plot: number, Shop: string?, -- Goal e Plot = de quem é a casa que ele tenta, e em que terreno
	Seen: boolean, Prey: boolean, Loud: boolean, -- Seen = já pisou no quintal; Prey = o cachorro percebeu e vai atrás; Loud = a sirene da casa está ligada por ele
	Met: boolean, -- deu de cara com o dono no salão, ao entrar
	Pile: number, -- quantos sacos ele já levou para casa (o monte no quintal)
	Lot: boolean, Built: boolean, Gone: boolean, -- Lot = o terreno é dele; Built = a casa já levantou; Gone = está indo embora
}
export type Deps = {
	Now: () -> number,
	Random: () -> number,
	Book: () -> any, -- { Lines, Plots }: as trilhas e os terrenos
	People: () -> { Person },
	Lodge: (who: any) -> number?, -- guarda um terreno vago para ele; nil = não há
	Raise: (index: number, who: any) -> boolean, -- ele chegou: a casa levanta. false = não deu
	Vacate: (index: number, who: any) -> (), -- o terreno volta a ser de quem chegar
	Draw: (actor: Actor, x: number, y: number, z: number, dx: number, dz: number) -> (),
	Remove: (actor: Actor) -> (),
	Busy: (shopId: string) -> boolean, -- alguém está roubando ali
	Door: (shopId: string, x: number, y: number, z: number, dx: number, dz: number) -> (), -- ele está passando por aqui, indo para lá: abre a porta, se for a hora
	Alarm: (shopId: string) -> (),
	Spill: (m: any, x: number, y: number, z: number) -> (), -- o saco no chão
	House: (person: any) -> House?, -- a casa dela, se um rival pode tentar agora
	Siren: (person: any, who: any, on: boolean) -> (), -- o alarme da casa
	Take: (person: any, amount: number) -> number, -- tira do cofre; diz quanto saiu
	Back: (person: any, amount: number) -> (), -- devolve ao cofre
	Tell: (person: any, what: string, who: any, value: any?) -> (), -- um recado (as chaves RIVAL_ do Strings)
}

-- o que ele pode estar fazendo sem ninguém poder bater nele
local AWAY = { rest = true, inside = true, smoke = true, down = true, up = true, thrown = true, won = true, rise = true, dive = true }

function Rivals.Make(deps: Deps)
	local system = {}
	local actors: { [number]: Actor } = {} -- pelo número dele no Config
	local homes: { [number]: any } = {} -- quem mora em cada terreno
	local due: { [any]: number } = {} -- quando cada pessoa pode ter a casa tentada de novo
	local told: { [any]: number } = {}
	local lastShop: string? = nil
	local clock = deps.Now()
	local turn: number? = nil -- quando o próximo pode sair do bueiro (nil = não é hora de ladrão)

	local function between(range: { number }): number
		return range[1] + (range[2] - range[1]) * deps.Random()
	end

	local function where(a: Actor, now: number): number
		return Rules.Where(a.Route, a.S, a.V, now - a.T)
	end

	-- começa um jeito novo a partir de onde ele está
	local function go(a: Actor, kind: string, v: number, seconds: number?)
		local now = clock
		a.S = where(a, now)
		a.T, a.V = now, v
		if a.Kind ~= kind then
			a.Kind, a.Since = kind, now
		end
		a.Till = if seconds then now + seconds else nil
	end

	local function path(key: string): Rules.Route?
		local book = deps.Book()
		return Rules.Route({ Lines = book.Lines, Plots = book.Plots, People = homes }, key)
	end

	local function route(a: Actor, key: string): boolean
		local new = path(key)
		if not new then
			return false
		end
		a.Key, a.Route = key, new
		a.S, a.T, a.V = 0, clock, 0
		return true
	end

	local function nearest(people: { Person }, x: number, z: number, reach: number): (Person?, number)
		local best: Person?, least = nil, reach
		for _, person in people do
			local d = math.sqrt((person.X - x) ^ 2 + (person.Z - z) ^ 2)
			if d <= least then
				best, least = person, d
			end
		end
		return best, least
	end

	local function rest(a: Actor, seconds: number)
		a.Bag, a.Goal, a.Shop = nil, nil, nil
		a.Seen, a.Prey, a.Loud, a.Met = false, false, false, false
		a.Health, a.Smokes = a.Who.Health, a.Who.Smokes
		a.S, a.T, a.V = 0, clock, 0
		go(a, "rest", 0, seconds)
	end

	-- no alto do salto por cima do portão? (de onde até onde vai o salto)
	local function aloft(a: Actor): { number }?
		local hop, s = a.Route.Hop, where(a, clock)
		return if hop and s > hop[1] and s < hop[2] then hop else nil
	end

	-- derrubado lá em cima, cai no chão, do lado mais perto
	local function land(a: Actor)
		local hop = aloft(a)
		if hop then
			local s = where(a, clock)
			a.S, a.T, a.V = if s - hop[1] < hop[2] - s then hop[1] else hop[2], clock, 0
		end
	end

	-- o que ele levava do cofre de alguém volta para lá
	local function refund(a: Actor): boolean
		local m = a.Bag
		if m and m.VictimId ~= nil then
			a.Bag = nil
			deps.Back(m.VictimId, m.Amount)
			return true
		end
		return false
	end

	-- a sirene da casa que ele estava tentando
	local function quiet(a: Actor)
		if a.Goal ~= nil and a.Loud then
			a.Loud = false
			deps.Siren(a.Goal, a.Who, false)
		end
	end

	-- vai embora de mãos abanando: para casa, ou para o bueiro se ele já não mora aqui
	local function leave(a: Actor, kind: string)
		quiet(a)
		a.Prey = false
		if a.Gone then
			go(a, "gone", Rules.Trip(a.Who, a.Route.Length))
		else
			go(a, kind, -Rules.Trip(a.Who, where(a, clock)))
		end
	end

	local function flee(a: Actor, people: { Person })
		local x, _, z = Rules.At(a.Route, where(a, clock))
		local near = nearest(people, x, z, C.Speed.Watch)
		local v = -Rules.Flee(a.Who, if near then near.Speed else nil)
		if a.Kind ~= "haul" or math.abs(v - a.V) >= 1 then
			go(a, "haul", v)
		end
	end

	-- o saco que ele carregava, no chão onde ele caiu
	local function spill(a: Actor)
		local m = a.Bag
		if m then
			a.Bag = nil
			local x, y, z = Rules.At(a.Route, where(a, clock))
			deps.Spill(m, x, y, z)
		end
	end

	local function fall(a: Actor)
		quiet(a)
		a.Prey = false
		land(a)
		spill(a)
		go(a, "down", 0, C.Down)
	end

	---------------------------------------------------------------------
	-- Chegar e ir embora
	---------------------------------------------------------------------

	-- o terreno volta a ser de quem chegar (a casa, se já levantou, some)
	local function empty(a: Actor)
		if a.Lot then
			a.Lot, a.Built = false, false
			homes[a.Home] = nil
			deps.Vacate(a.Home, a.Who)
		end
	end

	-- some já, esteja onde estiver
	local function evict(k: number)
		local a = actors[k]
		if not a then
			return
		end
		actors[k] = nil
		quiet(a)
		if not refund(a) then -- foi embora no meio da fuga: nada se perde
			spill(a)
		end
		deps.Remove(a)
		empty(a)
	end

	-- hora de ir embora, para quem está em casa ou ainda chegando: volta correndo para o bueiro
	local function depart(a: Actor)
		local key = Rules.Arrival(a.Home)
		if a.Key == key or route(a, key) then
			a.Gone = true
			go(a, "gone", Rules.Trip(a.Who, a.Route.Length))
		else
			evict(a.Index)
		end
	end

	-- o bueiro é um só: outro deles está saindo ou entrando nele agora?
	local function taken(me: Actor?): boolean
		for _, a in actors do
			if a ~= me and (a.Kind == "rise" or a.Kind == "dive") then
				return true
			end
		end
		return false
	end

	---------------------------------------------------------------------
	-- O que fazer agora
	---------------------------------------------------------------------

	-- alguém com a casa na hora de ser tentada (no máximo um rival de cada vez)
	local function victim(people: { Person }): (any?, House?)
		if not R.On then
			return nil, nil
		end
		for _, a in actors do
			if a.Goal ~= nil then
				return nil, nil
			end
		end
		for _, person in people do
			if person.Ready and due[person.Id] and clock >= due[person.Id] then
				local house = deps.House(person.Id)
				if house and Rules.Loot(house.Vault, house.Income) > 0 then
					return person.Id, house
				end
			end
		end
		return nil, nil
	end

	local function plan(a: Actor, people: { Person })
		local goal, house = victim(people)
		if goal ~= nil and house and route(a, Rules.Raid(a.Home, house)) then
			a.Goal, a.Plot = goal, house.Plot
			due[goal] = clock + between(R.Every) * 60
			go(a, "jog", Rules.Trip(a.Who, a.Route.Length))
			return
		end
		local ready = {}
		for _, person in people do
			if person.Ready then
				table.insert(ready, person)
			end
		end
		local person = ready[math.min(#ready, math.floor(deps.Random() * #ready) + 1)]
		local id = if person
			then Rules.Shop(person.X, math.max(person.Zone, 1), deps.Random(), lastShop, function(shopId)
				for _, other in actors do
					if other.Shop == shopId then
						return true
					end
				end
				return deps.Busy(shopId)
			end)
			else nil
		if not id or not route(a, "loja:" .. a.Home .. ":" .. id) then
			go(a, "rest", 0, between(C.Rest))
			return
		end
		a.Shop, lastShop = id, id
		go(a, "jog", Rules.Trip(a.Who, a.Route.Length))
	end

	-- na loja: o saco cheio, o alarme e a fuga
	local function grab(a: Actor, people: { Person })
		local shop = a.Shop :: string
		a.Bag = { Kind = "shop", ShopId = shop, Amount = Rules.Worth(a.Who, shop), Plain = true, Rival = a.Who.Id, BackModel = "Saco" .. a.Who.Id }
		deps.Alarm(shop)
		local x, _, z = Rules.At(a.Route, a.Route.Length)
		for _, person in people do
			if math.sqrt((person.X - x) ^ 2 + (person.Z - z) ^ 2) <= C.Hear and clock >= (told[person.Id] or -math.huge) then
				told[person.Id] = clock + C.Tell
				deps.Tell(person.Id, "RIVAL_ROB", a.Who, shop)
			end
		end
		flee(a, people)
	end

	-- saiu de dentro da casa: com o saco, assustado ou voando pela porta
	local function outcome(a: Actor, people: { Person })
		local goal = a.Goal
		local house = deps.House(goal)
		quiet(a)
		if not house then
			leave(a, "run") -- a casa mudou enquanto ele estava lá: não leva nada
			return
		end
		if a.Met or house.Inside then
			deps.Tell(goal, "RIVAL_SCARED", a.Who)
			leave(a, "scare")
			return
		elseif Rules.Catches(R.Guard, house.Guard, deps.Random()) then
			deps.Tell(goal, "RIVAL_GUARD", a.Who)
			local hop = a.Route.Hop :: { number }
			go(a, "thrown", -(a.Route.Length - hop[2]) / R.Thrown, R.Thrown) -- voa da porta até o meio do quintal
			return
		end
		local want = Rules.Loot(house.Vault, house.Income)
		local got = if want > 0 then deps.Take(goal, want) else 0
		if got <= 0 then
			leave(a, "run")
			return
		end
		a.Bag = { Kind = "invasion", Amount = got, VictimId = goal, Rival = a.Who.Id, BackModel = "Saco" .. a.Who.Id }
		deps.Tell(goal, "RIVAL_STOLE", a.Who, got)
		flee(a, people)
	end

	-- em casa outra vez
	local function home(a: Actor)
		local m = a.Bag
		if m then
			a.Bag = nil
			if m.VictimId ~= nil then
				deps.Tell(m.VictimId, "RIVAL_LOST", a.Who, m.Amount)
			end
			a.Pile = math.min(a.Pile + 1, C.Pile)
			a.S, a.T, a.V = 0, clock, 0
			go(a, "won", 0, C.Laugh)
		else
			rest(a, between(C.Rest))
		end
	end

	---------------------------------------------------------------------
	-- Um passo de um deles
	---------------------------------------------------------------------

	local function step(a: Actor, people: { Person })
		local s = where(a, clock)
		local kind, till = a.Kind, a.Till
		local over = till ~= nil and clock >= till
		if a.Lot and a.Gone then
			if s >= a.Route.Street + C.Arrive.Away then
				empty(a) -- já se afastou: a casa some atrás dele
			end
		elseif a.Lot and not a.Built and s <= a.Route.Street + C.Arrive.Near then
			a.Built = deps.Raise(a.Home, a.Who) -- está chegando: a casa levanta
			if not a.Built then
				depart(a)
				return
			end
		end
		if kind == "rest" then
			if over then
				plan(a, people)
			end
		elseif kind == "won" then
			if over then
				rest(a, between(C.Won))
			end
		elseif kind == "jog" or kind == "sneak" then
			local left = a.Route.Length - s
			local hop = a.Route.Hop
			if a.Goal ~= nil and hop and s >= hop[2] and not a.Seen then -- pisou no quintal: o cachorro percebeu?
				a.Seen = true
				local house = deps.House(a.Goal)
				if not house then
					leave(a, "run")
					return
				end
				a.Prey = Rules.Catches(R.Dog, house.Dog, deps.Random())
			end
			if left <= 0 then
				if a.Goal ~= nil then
					local house = deps.House(a.Goal)
					if not house then
						leave(a, "run")
						return
					end
					go(a, "pry", 0, Rules.Pry(house.Security))
					a.Loud = true
					deps.Siren(a.Goal, a.Who, true)
				else
					go(a, "grab", 0, a.Who.Grab)
				end
			elseif kind == "jog" and left <= C.Speed.Tiptoe then
				go(a, "sneak", a.Who.Out)
			end
		elseif kind == "grab" then
			if over then
				grab(a, people)
			end
		elseif kind == "pry" then
			if deps.House(a.Goal) == nil then
				leave(a, "run")
			elseif over then
				local house = deps.House(a.Goal)
				a.Met = house ~= nil and house.Inside
				go(a, "inside", 0, R.In)
			end
		elseif kind == "inside" then
			if over then
				outcome(a, people)
			end
		elseif kind == "haul" then
			if s <= 0 then
				home(a)
				return
			end
			local x, _, z = Rules.At(a.Route, s)
			if a.Smokes > 0 and s > C.Smoke.Jump + 12 and nearest(people, x, z, C.Smoke.Range) then -- alcançada: some na fumaça e aparece mais adiante
				a.Smokes -= 1
				go(a, "smoke", 0, C.Smoke.Time)
				return
			end
			flee(a, people)
		elseif kind == "smoke" then
			if over then
				a.S, a.T, a.V = math.max(0, s - C.Smoke.Jump), clock, 0
				a.Safe = clock + C.Smoke.Safe
				flee(a, people)
			end
		elseif kind == "hit" then
			if over then
				if a.Bag then
					flee(a, people)
				else
					leave(a, "run") -- apanhou antes de roubar: desiste
				end
			end
		elseif kind == "bitten" or kind == "angry" then
			if over then
				leave(a, "run")
			end
		elseif kind == "thrown" then
			if over then
				land(a)
				go(a, "down", 0, C.Down)
			end
		elseif kind == "down" then
			if over then
				go(a, "up", 0, C.Up)
			end
		elseif kind == "up" then
			if over then
				a.Health = a.Who.Health
				go(a, "angry", 0, C.Angry) -- bate o pé e sacode o punho para quem o derrubou
			end
		elseif kind == "rise" then
			if over then
				if a.Gone then
					go(a, "dive", 0, C.Arrive.Dive) -- a vaga acabou enquanto ele saía
				else
					go(a, "come", -Rules.Trip(a.Who, a.Route.Length))
				end
			end
		elseif kind == "gone" then
			if s >= a.Route.Length then
				if taken(a) then
					go(a, "angry", 0, C.Angry) -- tem outro no bueiro: bate o pé e espera a vez
				else
					go(a, "dive", 0, C.Arrive.Dive)
				end
			end
		elseif kind == "dive" then
			if over then
				turn = clock + C.Arrive.Gap -- a tampa fecha antes de alguém sair de novo
				evict(a.Index)
			end
		elseif s <= 0 then -- come, run, scare: chegou em casa
			if kind == "come" then
				rest(a, between(C.Settle))
			else
				home(a)
			end
		end
	end

	local function draw(a: Actor)
		local s = where(a, clock)
		local x, y, z, dx, dz = Rules.At(a.Route, s)
		if a.Shop and a.V ~= 0 and a.Route.Length - s <= C.Indoors then
			local side = if a.V < 0 then -1 else 1
			deps.Door(a.Shop, x, y, z, dx * side, dz * side) -- entrando ou saindo da loja
		end
		deps.Draw(a, x, y, z, dx, dz)
	end

	---------------------------------------------------------------------
	-- Quem mora aqui agora
	---------------------------------------------------------------------

	local function settle(people: { Person })
		local ready = false -- (quem está renascendo, sem corpo por um instante, conta: a turma não se muda por isso)
		for _, person in people do
			ready = ready or person.Done
		end
		local want = if ready then Rules.Count(#people) else 0
		for k = #C.People, 1, -1 do
			local a = actors[k]
			if a and k > want and not a.Gone and (a.Kind == "rest" or a.Kind == "won" or a.Kind == "come") then -- com mais gente, ele se muda quando está em casa
				depart(a)
			end
		end
		if want == 0 then
			turn = nil
		elseif turn == nil then
			turn = clock + C.Arrive.First
		end
		for k = 1, want do -- o primeiro fica com a última casa: as de perto do começo são de quem chega
			if actors[k] or clock < (turn :: number) or taken() then
				continue
			end
			local who = C.People[k]
			local index = deps.Lodge(who)
			if not index then
				return
			end
			homes[index] = who
			local key = Rules.Arrival(index)
			local way = path(key)
			if not way then
				homes[index] = nil
				deps.Vacate(index, who)
				turn = clock + C.Arrive.First -- mapa sem o caminho: tenta de novo só daqui a pouco
				return
			end
			local first = next(actors) == nil
			actors[k] = {
				Who = who, Index = k, Home = index, Key = key, Route = way, Kind = "rise", S = way.Length, T = clock, V = 0, Since = clock, Till = clock + C.Arrive.Rise,
				Health = who.Health, Smokes = who.Smokes, Safe = 0, Bag = nil, Goal = nil, Plot = 0, Shop = nil, Seen = false, Prey = false, Loud = false, Met = false, Pile = 0,
				Lot = true, Built = false, Gone = false,
			}
			turn = clock + C.Arrive.Gap -- um de cada vez
			if first then
				for _, person in people do
					if person.Ready then
						deps.Tell(person.Id, "RIVAL_COMES", who)
					end
				end
			end
		end
	end

	function system.Step()
		clock = deps.Now()
		local people = deps.People()
		local here = {}
		for _, person in people do
			here[person.Id] = true
			if due[person.Id] == nil then
				due[person.Id] = clock + R.After * 60
			end
		end
		for _, list in { due, told } do
			for id in list do
				if not here[id] then
					list[id] = nil
				end
			end
		end
		settle(people)
		for k, a in actors do
			local ok, err = pcall(step, a, people)
			if not ok then
				Rivals.Warn("[Rivals] " .. a.Who.Id .. ":", err)
				pcall(quiet, a) -- a sirene para e o dinheiro da pessoa volta, aconteça o que acontecer
				pcall(refund, a)
				if a.Built and actors[k] == a then
					rest(a, C.Rest[2]) -- um erro nunca o deixa parado no meio da rua
				else
					evict(k)
				end
			end
			if actors[k] then
				ok, err = pcall(draw, a)
			end
			if not ok then
				Rivals.Warn("[Rivals] o corpo de " .. a.Who.Id .. ":", err)
			end
		end
	end

	-- a pancada: true = acertou
	function system.Hurt(k: number, amount: number, by: any?): boolean
		clock = deps.Now()
		local a = actors[k]
		if not a or AWAY[a.Kind] or clock < a.Safe then
			return false
		end
		a.Health -= Rules.Weight(amount)
		if a.Health <= 0 then
			local had = a.Bag ~= nil
			fall(a)
			if had and by ~= nil then
				deps.Tell(by, "RIVAL_FELL", a.Who)
			end
		else
			quiet(a)
			go(a, "hit", (if a.V == 0 then -a.Who.Out else a.V) * (if aloft(a) then 1 else C.Stagger.Keep), C.Stagger.Time) -- no meio do salto não perde o passo: cai onde ia cair
		end
		draw(a)
		return true
	end

	-- a casca de banana: cai de uma vez, com saco e tudo
	function system.Slip(k: number): boolean
		clock = deps.Now()
		local a = actors[k]
		if not a or AWAY[a.Kind] or clock < a.Safe then
			return false
		end
		fall(a)
		draw(a)
		return true
	end

	-- quem o cachorro deste terreno está perseguindo: { Id = o User dele, X, Z, Dx, Dz } (no mundo)
	function system.Yard(index: number): { any }
		local list = {}
		for _, a in actors do
			if a.Prey and a.Plot == index then
				local x, y, z, dx, dz = Rules.At(a.Route, where(a, deps.Now()))
				table.insert(list, { Id = a.Who.User, X = x, Y = y, Z = z, Dx = dx, Dz = dz })
			end
		end
		return list
	end

	-- a mordida pegou: ele larga a porta, arrasta o cachorro um pouco e foge sem nada
	function system.Bitten(user: any): boolean
		clock = deps.Now()
		for _, a in actors do
			if a.Who.User == user and a.Prey and (a.Kind == "jog" or a.Kind == "sneak" or a.Kind == "pry") then
				quiet(a)
				deps.Tell(a.Goal, "RIVAL_DOG", a.Who)
				local hop = a.Route.Hop
				local yard = if hop then math.max(0, where(a, clock) - hop[2]) / R.Bite else math.huge -- com o cachorro na calça ele não chega a pular o portão
				go(a, "bitten", -math.min(a.Who.Out * R.Drag, yard), R.Bite)
				draw(a)
				return true
			end
		end
		return false
	end

	function system.Down(k: number): boolean
		local a = actors[k]
		return a == nil or AWAY[a.Kind] == true
	end

	function system.Yield(): number?
		clock = deps.Now()
		for k = #C.People, 1, -1 do
			local a = actors[k]
			if a and a.Lot then
				local index = a.Home
				if a.Kind == "rise" then
					a.Gone = true -- mal saiu e já perdeu a vaga
				elseif a.Kind == "rest" or a.Kind == "won" or a.Kind == "come" then
					depart(a)
				elseif not a.Gone then
					evict(k) -- na rua, trabalhando: some numa nuvem, e o saco fica
				end
				empty(a) -- a casa some já; ele vai embora a pé
				if actors[k] then
					draw(a)
				end
				return index
			end
		end
		return nil
	end

	-- a pessoa está saindo do jogo: o que um deles levava do cofre dela volta já
	function system.OnLeave(id: any)
		clock = deps.Now()
		for _, a in actors do
			local m = a.Bag
			if m and m.VictimId == id then
				refund(a)
				leave(a, "run")
			elseif a.Goal == id then
				quiet(a)
				if not (a.Kind == "down" or a.Kind == "up") then
					leave(a, "run")
				end
			end
		end
		due[id], told[id] = nil, nil
	end

	function system.Actor(k: number): Actor?
		return actors[k]
	end

	-- (o spec e a conferência ao vivo) a casa desta pessoa pode ser tentada já
	function system.Due(id: any)
		due[id] = -math.huge
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

local system: any = nil
local folder: Folder
local bodies: { [any]: Model } = {} -- pelo Id de cada um
local lines: any = nil
local leaving: Player? = nil -- quem está saindo agora ainda recebe o que é dele

local function serverNow(): number
	return workspace:GetServerTimeNow()
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- a pessoa deste UserId (o Id das pessoas daqui, que é também o VictimId do malote)
local function playerOf(id: any): any?
	if leaving and leaving.UserId == id then
		return leaving
	end
	return if type(id) == "number" then Registry.Carry.PlayerOf(id) else nil
end

local function dataOf(player: any): any?
	local profile = player and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function put(model: Instance, name: string, value: any)
	if model:GetAttribute(name) ~= value then
		model:SetAttribute(name, value)
	end
end

-- quem está no servidor (a conferência ao vivo troca por jogadores falsos)
function Rivals.PlayerList(): { Player }
	return game:GetService("Players"):GetPlayers()
end

local function people(): { Person }
	local list = {}
	for _, player in Rivals.PlayerList() do
		local root, character = rootOf(player), player.Character
		local at = if root then root.Position else Vector3.new(1e6, 0, 0) -- sem corpo ainda: conta como gente, e longe de tudo
		local speed = character and character:GetAttribute("BaseWalkSpeed") -- a da esteira: o turbo da loja e o skate são vantagem de quem corre atrás
		local done = dataOf(player) ~= nil and Registry.Tutorial.Step(player) > Config.Tutorial.Steps
		table.insert(list, {
			Id = player.UserId, X = at.X, Z = at.Z, Speed = if type(speed) == "number" then speed else Config.Treadmill.Base, Zone = PoliceRules.ZoneAt(at.X, at.Z),
			Done = done, Ready = done and root ~= nil,
		})
	end
	return list
end

local function book(): any
	if not lines then
		local map = workspace:FindFirstChild("Map")
		local value = map and map:FindFirstChild("Trilhas")
		lines = Rules.Read(if value and value:IsA("StringValue") then value.Value else nil)
	end
	local plots = {}
	for index, plot in Registry.Plots.Models() do
		local anchors = plot:FindFirstChild("Anchors")
		if anchors and anchors:IsA("BasePart") then
			plots[index] = Rules.Plot(anchors.CFrame)
		end
	end
	return { Lines = lines, Plots = plots }
end

-- a casa desta pessoa, se um deles pode tentar agora
local function houseOf(id: any): House?
	local player = playerOf(id)
	local data = dataOf(player)
	local index = data and Registry.Plots.IndexOf(player)
	if not data or not index or Registry.Tutorial.Step(player) <= Config.Tutorial.Steps then
		return nil
	end
	local invasion = Registry.Invasion
	if invasion.ShieldLeft(player) > 0 or serverNow() < (tonumber(data.ProtectedUntil) or 0) or invasion.Busy(index) then
		return nil
	elseif (Registry.Jail and Registry.Jail.IsJailed(player)) or (Registry.Race and Registry.Race.IsRacing(player)) or (Registry.Wheel and Registry.Wheel.IsRiding(player)) then
		return nil -- quem não pode correr atrás não é roubado
	end
	local house = Config.House[data.House] or Config.House[1]
	local guards = HomeGuardRules.Clean(data.Guards)
	return {
		Plot = index, Fence = math.floor(tonumber(data.Fence) or 0), Level = math.floor(tonumber(data.House) or 1), Vault = tonumber(data.Vault) or 0, Income = Formulas.FarmIncome(math.floor(tonumber(data.Farm) or 1)),
		Security = Formulas.Security(data.Pistons or {}, house.Slots), Dog = if Registry.HomeGuards.Awake(index) then guards.Dog else 0, Guard = guards.Guard,
		Inside = Registry.Home.InsideOf(player) == index,
	}
end

local function draw(a: Actor, x: number, y: number, z: number, dx: number, dz: number)
	local id = a.Who.Id
	local model = bodies[id]
	if not model then
		model = Instance.new("Model")
		model.Name = "Rival_" .. id
		local root = Instance.new("Part") -- o alvo dos golpes e dos tiros; quem se vê é o ladrão de cada tela
		root.Name = "HumanoidRootPart"
		root.Anchored = true
		root.CanCollide, root.CanTouch, root.CastShadow = false, false, false
		root.Transparency = 1
		root.Size = Vector3.new(C.Hit[1], C.Hit[2], C.Hit[3])
		root.Parent = model
		model.PrimaryPart = root
		model:SetAttribute("IsGuard", true)
		model:SetAttribute("Rival", id)
		model:SetAttribute("Number", a.Index)
		bodies[id] = model
	end
	put(model, "Home", a.Home)
	put(model, "Pile", a.Pile)
	put(model, "MaxHealth", a.Who.Health)
	put(model, "Health", math.max(a.Health, 0))
	put(model, "Knocked", system.Down(a.Index)) -- quem não pode apanhar agora não segura o golpe de ninguém
	put(model, "Leg", Rules.Say({ Key = a.Key, S = a.S, T = a.T, V = a.V, Kind = a.Kind, Bag = if not a.Bag then "" elseif a.Bag.VictimId then "casa" else "loja" }))
	local root = model.PrimaryPart :: BasePart
	local at, side = Vector3.new(x, y + C.Hit[2] / 2, z), if a.V < 0 then -1 else 1
	root.CFrame = CFrame.lookAt(at, at + Vector3.new(dx * side, 0, dz * side))
	if not model.Parent then
		model.Parent = folder
	end
end

local function siren(id: any, who: any, on: boolean)
	local player = playerOf(id)
	if player then
		Registry.Invasion.RivalAlarm(player, "RIVAL_" .. who.Id, on)
	end
end

local function take(id: any, amount: number): number
	local player = playerOf(id)
	local data = dataOf(player)
	if not data then
		return 0
	end
	local got = math.min(amount, tonumber(data.Vault) or 0)
	data.Vault -= got
	local ok, err = pcall(function() -- já saiu do cofre: nada daqui para baixo pode impedir o ladrão de ficar com o saco (e a pessoa, de tomar de volta)
		Registry.Plots.SetSignAttributes(player)
		Registry.Economy.Push(player)
		Registry.Analytics.Log(player, C.EventRaid, math.floor(got), { fim = "levou" })
	end)
	if not ok then
		warn("[Rivals] a placa e a tela de quem foi roubado:", err)
	end
	return got
end

-- volta para o cofre; o que não couber vai para a carteira (como no Carry)
local function back(id: any, amount: number)
	local player = playerOf(id)
	if dataOf(player) then
		local fit = tonumber(Registry.Economy.AddVault(player, amount)) or 0
		if fit < amount then
			Registry.Economy.AddWallet(player, amount - fit)
		end
		if player ~= leaving then
			Registry.Remotes.NotifyPlayer(player, "MALOTE_RETURNED", { amount = math.floor(amount) }, "good")
		end
	end
end

local GOOD = { RIVAL_FELL = true, RIVAL_SCARED = true, RIVAL_DOG = true, RIVAL_GUARD = true }

local function tell(id: any, what: string, who: any, value: any?)
	local player = playerOf(id)
	if not player or player == leaving then
		return
	end
	if what == "RIVAL_DOG" or what == "RIVAL_GUARD" then
		Registry.HomeGuards.Caught(player) -- mais um ladrão posto para correr
		Registry.Analytics.Log(player, C.EventRaid, 0, { fim = if what == "RIVAL_DOG" then "cachorro" else "seguranca" })
	elseif what == "RIVAL_SCARED" then
		Registry.Analytics.Log(player, C.EventRaid, 0, { fim = "susto" })
	end
	Registry.Remotes.NotifyPlayer(player, what, {
		rival = who.Id, shop = if what == "RIVAL_ROB" then value else nil, amount = if type(value) == "number" then math.floor(value) else nil,
	}, if GOOD[what] then "good" elseif what == "RIVAL_COMES" then "info" else "bad")
end

function Rivals.Hurt(model: Instance, amount: number, attacker: Player?): boolean
	local k = model:GetAttribute("Number")
	return system ~= nil and type(k) == "number" and system.Hurt(k, amount, attacker and attacker.UserId)
end

function Rivals.Bodies(): { any }
	local list = {}
	for _, model in bodies do
		if model.PrimaryPart then
			table.insert(list, { Model = model, Root = model.PrimaryPart, Down = model:GetAttribute("Knocked") == true, Harmless = true, System = Rivals })
		end
	end
	return list
end

function Rivals.Slip(model: Model, _seconds: number): boolean
	local k = model:GetAttribute("Number")
	return system ~= nil and type(k) == "number" and system.Slip(k)
end

-- quem o cachorro deste terreno pode perseguir, e a mordida nele (o HomeGuards pergunta)
function Rivals.Yard(index: number): { any }
	return if system then system.Yard(index) else {}
end

function Rivals.Bitten(user: any): boolean
	return system ~= nil and system.Bitten(user)
end

function Rivals.Yield(): number?
	return if system then system.Yield() else nil
end

function Rivals.OnPlayerRemoving(player: Player)
	if system then
		leaving = player
		local ok, err = pcall(system.OnLeave, player.UserId)
		leaving = nil
		if not ok then
			warn("[Rivals]", err)
		end
	end
end

-- o servidor vai fechar: o que eles levavam volta para o cofre de cada um
function Rivals.OnClosing()
	for _, player in if system then Rivals.PlayerList() else {} do
		Rivals.OnPlayerRemoving(player)
	end
end

-- (a conferência ao vivo) a máquina por dentro
function Rivals.System(): any
	return system
end

function Rivals.Init()
	if not C.On then
		return
	end
	folder = Instance.new("Folder")
	folder.Name = "Rivals"
	folder.Parent = workspace
	local rng = Random.new()
	system = Rivals.Make({
		Now = serverNow,
		Random = function()
			return rng:NextNumber()
		end,
		Book = book,
		People = people,
		Lodge = function(who)
			return Registry.Plots.Lodge(who.Id)
		end,
		Raise = function(index, who)
			return Registry.Plots.Raise(index, { House = who.House, Fence = who.Fence, Farm = 1 })
		end,
		Vacate = function(index)
			Registry.Plots.Vacate(index)
		end,
		Draw = draw,
		Remove = function(a)
			local model = bodies[a.Who.Id]
			bodies[a.Who.Id] = nil
			if model then
				model:Destroy()
			end
		end,
		Busy = function(shopId)
			return Registry.Shops.Holder(shopId) ~= nil
		end,
		Door = function(shopId, x, y, z, dx, dz)
			local from = Vector3.new(x, y + 3, z)
			if Registry.ShopDoors.Blocks(shopId, from, from + Vector3.new(dx, 0, dz) * C.Push) then
				Registry.ShopDoors.PushFor(shopId, from)
			end
		end,
		Alarm = function(shopId)
			Registry.Shops.StartAlarm(shopId, true)
		end,
		Spill = function(m, x, y, z)
			Registry.Carry.Spill(m, Vector3.new(x, y + 3, z))
		end,
		House = houseOf,
		Siren = siren,
		Take = take,
		Back = back,
		Tell = tell,
	})
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			local ok, err = pcall(system.Step)
			if not ok then
				warn("[Rivals]", err)
			end
		end
	end)
end

return Rivals
