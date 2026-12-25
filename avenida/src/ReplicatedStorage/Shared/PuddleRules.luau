--[[
	PuddleRules (ModuleScript em ReplicatedStorage > Shared)
	As contas das poças da Cidade Neon (Config.Puddles): onde é água, quanto dela voltou e quantos tombos já houve em cada perseguição. Sem
	serviços do Roblox: testadas no Lune (tests/puddle_spec). O servidor (Game/Puddles) decide com elas; a tela (PuddleFX) usa as mesmas
	para saber quem está pisando na água e para encher a poça de novo.

	  Water(x, z, ux, uz, a, b)              a água: um oval com o meio em (x, z); (ux, uz) = o rumo do X da peça no chão; a e b = os
	                                         meios-eixos no X e no Z dela
	  Inside(water, x, z, reach?)            o ponto está na água (reach = quanto do oval conta: 1 = até a beira)
	  Crossed(water, ax, az, bx, bz, reach?) quem andou de um ponto ao outro passou por ela
	  Level(dry, now)                        quanta água tem agora, de 0 a 1 (dry = quando espirrou tudo; nil = cheia)
	  Track(book, chased, now)               no começo de cada passo: quem está sendo perseguido { [UserId] = true }
	  MayFall(book, id), Fell(book, id)      ainda cabe um tombo na perseguição desta pessoa; conta mais um
]]
local Config = require(script.Parent.Config)

local PuddleRules = {}

local P = Config.Puddles

export type Water = { X: number, Z: number, UX: number, UZ: number, A: number, B: number }
export type Book = { [number]: { Falls: number, Seen: number } }

function PuddleRules.Water(x: number, z: number, ux: number, uz: number, a: number, b: number): Water
	local long = math.sqrt(ux * ux + uz * uz)
	return { X = x, Z = z, UX = ux / long, UZ = uz / long, A = a, B = b }
end

-- o ponto no quadro da poça, com os meios-eixos valendo 1: a água é o círculo de raio 1
local function inside(w: Water, x: number, z: number): (number, number)
	local dx, dz = x - w.X, z - w.Z
	return (dx * w.UX + dz * w.UZ) / w.A, (dz * w.UX - dx * w.UZ) / w.B
end

function PuddleRules.Inside(w: Water, x: number, z: number, reach: number?): boolean
	local u, v = inside(w, x, z)
	local r = reach or 1
	return u * u + v * v <= r * r
end

function PuddleRules.Crossed(w: Water, ax: number, az: number, bx: number, bz: number, reach: number?): boolean
	local au, av = inside(w, ax, az)
	local bu, bv = inside(w, bx, bz)
	local du, dv = bu - au, bv - av
	local len = du * du + dv * dv
	local k = if len > 1e-9 then math.clamp(-(au * du + av * dv) / len, 0, 1) else 0
	local u, v = au + du * k, av + dv * k
	local r = reach or 1
	return u * u + v * v <= r * r
end

function PuddleRules.Level(dry: any, now: number): number
	if type(dry) ~= "number" or dry ~= dry then
		return 1
	end
	return math.clamp((now - dry) / P.Rest, 0, 1)
end

function PuddleRules.Track(book: Book, chased: { [number]: boolean }, now: number)
	for id in chased do
		local c = book[id]
		if c then
			c.Seen = now
		else
			book[id] = { Falls = 0, Seen = now }
		end
	end
	for id, c in book do
		if now - c.Seen >= P.Forget then -- ninguém atrás dela faz tempo: a próxima perseguição é outra
			book[id] = nil
		end
	end
end

function PuddleRules.MayFall(book: Book, id: number): boolean
	local c = book[id]
	return c ~= nil and c.Falls < P.PerChase
end

function PuddleRules.Fell(book: Book, id: number)
	local c = book[id]
	if c then
		c.Falls += 1
	end
end

return PuddleRules
