--[[
	PoliceRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da polícia (parte C; decisões C-1 e C-4 do plano 2026-12-18-avenida-fase3-parteC-policia). Sem serviços do
	Roblox: testadas no Lune (tests/police_spec). Todo número vem do Config.Police. O servidor decide; a IA da Task 4 usa isto.

	  PoliceRules.ZoneAt(x, z)            zona do ponto: 0 fora da avenida (a praça, as bases, o mar de trás); de 1 a
	                                      Config.Map.ActiveZones pela faixa AvenueStartX + ZoneLength × (n − 1) em X, com
	                                      |z| <= Config.Terrain.Edge.Side (o mundo todo entre os muros, não só as lojas)
	  PoliceRules.Safe(x, z)              lugar seguro: a praça (distância da origem <= PlazaRadius) e tudo com ZoneAt == 0
	  PoliceRules.Speed(zone, legs?)      WalkSpeed do policial da zona (Config.Police.Speed); legs = as pernas de quem ele persegue: quanto mais
	                                      ela treinou, mais ele corre (SpeedGate.Chase)
	  PoliceRules.Health(zone)            a vida do policial da zona, e PoliceRules.Damage(zone), quanto a cassetada dele tira do fôlego
	  PoliceRules.LevelToEscape(zone)     menor nível de esteira L com SpeedMult × (Base + Per × L) > Speed(zone, as pernas dele): quem passa
	                                      disso foge correndo (C-1)
	  PoliceRules.Pick(officer, people, now)
	                                      Id do alvo ou nil. Fora: quem está no tutorial, nocauteado, em lugar seguro ou fora
	                                      da zona do policial. Ordem: 1) o agressor (AttackerId até AttackerUntil), 2) quem
	                                      segura (Holding) na loja do alarme (AlarmShop), 3) quem carrega a até ChaseRadius,
	                                      do mais perto para o mais longe. Com Target ainda válido, fica com ele
	  PoliceRules.GiveUp(lastNear, now)   now − lastNear >= GiveUpAfter
	  PoliceRules.Reinforce(zone, officers)
	                                      Ids dos policiais da zona e mais Config.Police.Reinforce livres (Busy = false) de uma
	                                      zona vizinha que tenha polícia; a de baixo primeiro, no empate vale a ordem do Id

	Officer = { Zone, X, Z, AttackerId?, AttackerUntil, AlarmShop?, Target? }
	Person  = { Id, X, Z, Carrying, Holding (shopId do HeldBy)?, Tutorial (ainda no tutorial), Knocked,
	            Vanished? (fumaça ou esconderijo: ninguém escolhe), PickRadius? (rastro frio: só de perto; nil = ChaseRadius) }
]]

local Config = require(script.Parent.Config)
local SpeedGate = require(script.Parent.SpeedGate)

local PoliceRules = {}

local MAP = Config.Map
local P = Config.Police
local EPS = 1e-9

export type Officer = {
	Zone: number,
	X: number,
	Z: number,
	AttackerId: number?,
	AttackerUntil: number,
	AlarmShop: string?,
	Target: number?,
}
export type Person = {
	Id: number,
	X: number,
	Z: number,
	Carrying: boolean,
	Holding: string?,
	Tutorial: boolean,
	Knocked: boolean,
	Vanished: boolean?,
	PickRadius: number?,
}

function PoliceRules.ZoneAt(x: number, z: number): number
	-- o mundo jogável vai até os muros invisíveis (Terrain.Edge.Side), bem além das lojas (ZoneWidth / 2): o quintal de trás
	-- e o mar da zona 2 também são da zona, senão bastava dar 100 studs de lado para a perseguição acabar
	if math.abs(z) > Config.Terrain.Edge.Side then
		return 0
	end
	local along = x - MAP.AvenueStartX
	if along < 0 then
		return 0
	end
	local zone = math.floor(along / MAP.ZoneLength) + 1
	if zone > MAP.ActiveZones then
		return 0
	end
	return zone
end

function PoliceRules.Safe(x: number, z: number): boolean
	if math.sqrt(x * x + z * z) <= MAP.PlazaRadius then
		return true
	end
	return PoliceRules.ZoneAt(x, z) == 0
end

function PoliceRules.Speed(zone: number, legs: number?): number
	return SpeedGate.Chase(zone, legs)
end

function PoliceRules.Health(zone: number): number
	return P.Health[zone]
end

function PoliceRules.Damage(zone: number): number
	return P.Damage[zone]
end

function PoliceRules.LevelToEscape(zone: number): number
	local T = Config.Treadmill
	local level = 0
	-- o EPS evita que 0,75 × 20 = 15,000000000000002 conte como "mais rápido que 15"
	while Config.Carry.SpeedMult * (T.Base + T.Per * level) <= PoliceRules.Speed(zone, T.Base + T.Per * level) + EPS do
		level += 1
	end
	return level
end

-- pode ser alvo desta zona? (fora: tutorial, nocauteado, sumido, lugar seguro, outra zona)
local function eligible(officer: Officer, person: Person): boolean
	return not person.Tutorial
		and not person.Knocked
		and not person.Vanished
		and not PoliceRules.Safe(person.X, person.Z)
		and PoliceRules.ZoneAt(person.X, person.Z) == officer.Zone
end

local function holdsAlarm(officer: Officer, person: Person): boolean
	return officer.AlarmShop ~= nil and person.Holding == officer.AlarmShop
end

local function isAttacker(officer: Officer, person: Person, now: number): boolean
	return officer.AttackerId ~= nil and person.Id == officer.AttackerId and now <= officer.AttackerUntil
end

function PoliceRules.Pick(officer: Officer, people: { Person }, now: number): number?
	local candidates: { Person } = {}
	for _, person in people do
		if eligible(officer, person) then
			table.insert(candidates, person)
		end
	end

	local function dist(person: Person): number
		local dx, dz = person.X - officer.X, person.Z - officer.Z
		return math.sqrt(dx * dx + dz * dz)
	end
	-- o mais perto de um grupo (empate: o menor Id, para o resultado não depender da ordem da lista)
	local function nearest(group: { Person }): number?
		local best: Person? = nil
		local bestD = math.huge
		for _, person in group do
			local d = dist(person)
			if best == nil or d < bestD - EPS or (math.abs(d - bestD) <= EPS and person.Id < best.Id) then
				best, bestD = person, d
			end
		end
		return if best then best.Id else nil
	end

	-- continua com o alvo de antes, se ele ainda for um alvo (não troca a cada passo)
	if officer.Target ~= nil then
		for _, person in candidates do
			if person.Id == officer.Target and (person.Carrying or holdsAlarm(officer, person) or isAttacker(officer, person, now)) then
				return person.Id
			end
		end
	end

	local attackers, holders, carriers = {}, {}, {}
	for _, person in candidates do
		if isAttacker(officer, person, now) then
			table.insert(attackers, person)
		end
		if holdsAlarm(officer, person) then
			table.insert(holders, person)
		end
		if person.Carrying and dist(person) <= (person.PickRadius or P.ChaseRadius) then
			table.insert(carriers, person)
		end
	end
	return nearest(attackers) or nearest(holders) or nearest(carriers)
end

function PoliceRules.GiveUp(lastNear: number, now: number): boolean
	return now - lastNear >= P.GiveUpAfter
end

function PoliceRules.Reinforce(zone: number, officers: { { Id: string, Zone: number, Busy: boolean } }): { string }
	local result: { string } = {}
	for _, o in officers do
		if o.Zone == zone then
			table.insert(result, o.Id)
		end
	end
	local need = P.Reinforce
	for _, neighbour in { zone - 1, zone + 1 } do
		local free: { string } = {}
		for _, o in officers do
			if o.Zone == neighbour and not o.Busy then
				table.insert(free, o.Id)
			end
		end
		table.sort(free)
		-- uma zona vizinha só: a de baixo, e a de cima só se a de baixo não tinha ninguém livre
		if #free > 0 then
			for i = 1, math.min(need, #free) do
				table.insert(result, free[i])
			end
			break
		end
	end
	return result
end

return PoliceRules
