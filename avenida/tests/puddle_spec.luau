--[[
	puddle_spec: as poças da Cidade Neon em que o policial escorrega (Shared/PuddleRules, Config.Puddles e o Game/Puddles com um mundo falso).
	  - os números: o tombo é o da casca de banana, cada poça descansa 25 s, no máximo 2 tombos por perseguição;
	  - a água é um oval no quadro da peça: dentro, fora, girada, e quem passa correndo por cima entre dois passos também conta;
	  - a água volta aos poucos depois de um tombo;
	  - no servidor: só cai quem persegue alguém, cada pessoa tem a conta dela, e a conta só zera depois de Forget s sem perseguição.
]]
local luau = require("@lune/luau")

return function(t)
	local R = t.require("ReplicatedStorage/Shared/PuddleRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P = Config.Puddles

	-- os números do dono
	t.eq(P.Slip, Config.Escape.Banana.Slip, "o mesmo tombo da casca de banana")
	t.eq(P.Rest, 25, "cada poça descansa 25 s"); t.eq(P.PerChase, 2, "no máximo 2 tombos por perseguição")
	t.check(P.Forget >= 10, "ligar e desligar a perseguição não devolve os tombos")
	t.check(P.Rest > P.Slip * 5, "a mesma poça não segura o policial")

	---------------------------------------------------------------------
	-- a água: um oval no quadro da peça (meio, o rumo do X dela no chão, meio-eixo no X e no Z)
	---------------------------------------------------------------------
	local flat = R.Water(100, 50, 1, 0, 3, 5)
	t.check(R.Inside(flat, 100, 50), "no meio"); t.check(R.Inside(flat, 102.9, 50), "na beira do X"); t.check(R.Inside(flat, 100, 54.9), "na beira do Z")
	t.check(not R.Inside(flat, 103.1, 50), "passou da beira do X"); t.check(not R.Inside(flat, 100, 55.1), "passou da beira do Z")
	t.check(not R.Inside(flat, 102.6, 54), "no canto não tem água: é redonda")
	t.check(R.Inside(flat, 104.4, 50, 1.5), "com folga, mais longe"); t.check(not R.Inside(flat, 102.9, 50, 0.9), "com aperto, a beira não conta")
	-- girada 90 graus: o X da peça corre no Z do mundo
	local turned = R.Water(100, 50, 0, 1, 3, 5)
	t.check(R.Inside(turned, 104.9, 50) and not R.Inside(turned, 100, 53.1), "o lado comprido girou junto")
	-- girada 30 graus, com um rumo que não vem normalizado (a peça deitada nunca vem, mas a conta não depende disso)
	local c, s = math.cos(math.rad(30)), math.sin(math.rad(30))
	local tilted = R.Water(0, 0, c * 2, s * 2, 3, 5)
	t.check(R.Inside(tilted, c * 2.9, s * 2.9) and not R.Inside(tilted, c * 3.1, s * 3.1), "a beira do X girado")
	t.check(R.Inside(tilted, -s * 4.9, c * 4.9) and not R.Inside(tilted, -s * 5.1, c * 5.1), "a beira do Z girado")
	-- entre dois passos do laço (0,1 s) ele anda quase 2 studs: vale o caminho, não só as pontas
	t.check(R.Crossed(flat, 90, 50, 110, 50), "atravessou de ponta a ponta"); t.check(R.Crossed(flat, 100, 50, 100, 50), "parado dentro")
	t.check(not R.Crossed(flat, 90, 56, 110, 56), "passou do lado"); t.check(not R.Crossed(flat, 90, 50, 96, 50), "ainda não chegou")
	t.check(R.Crossed(flat, 96, 50, 97.5, 50) and not R.Crossed(flat, 96, 50, 97.5, 50, 0.8), "a beira só molha a sola")

	---------------------------------------------------------------------
	-- a poça que derrubou alguém: vazia, enche em Rest s
	---------------------------------------------------------------------
	t.eq(R.Level(nil, 500), 1, "nunca usada: cheia"); t.eq(R.Level(500, 500), 0, "acabou de espirrar tudo")
	t.eq(R.Level(500, 500 + P.Rest), 1, "cheia de novo"); t.eq(R.Level(500, 900), 1); t.eq(R.Level(500, 499), 0, "o relógio um tico atrás")
	local last = -1
	for k = 0, P.Rest do
		local now = R.Level(500, 500 + k)
		t.check(now >= last and now <= 1, "só enche"); last = now
	end
	for _, odd in { "x", 0 / 0, true, {} } do
		t.eq(R.Level(odd, 10), 1, "atributo estranho: cheia")
	end

	---------------------------------------------------------------------
	-- a conta de cada perseguição
	---------------------------------------------------------------------
	local book = {}
	R.Track(book, { [7] = true }, 0)
	t.check(R.MayFall(book, 7), "começo da perseguição"); t.check(not R.MayFall(book, 8), "ninguém persegue o 8")
	R.Fell(book, 7); t.check(R.MayFall(book, 7), "um tombo: ainda pode outro")
	R.Fell(book, 7); t.check(not R.MayFall(book, 7), "dois tombos: chega")
	R.Track(book, { [7] = true, [8] = true }, 60)
	t.check(not R.MayFall(book, 7) and R.MayFall(book, 8), "cada pessoa tem a conta dela, e o tempo sozinho não zera a do 7")
	R.Track(book, {}, 60 + P.Forget - 0.1); t.check(not R.MayFall(book, 7), "despistou faz pouco")
	R.Track(book, { [7] = true }, 60 + P.Forget - 0.05); t.check(not R.MayFall(book, 7), "e a mesma perseguição continua")
	R.Track(book, {}, 200); t.eq(next(book), nil, "acabou de vez: a conta some")
	R.Track(book, { [7] = true }, 201); t.check(R.MayFall(book, 7), "outra perseguição, dois tombos de novo")

	---------------------------------------------------------------------
	-- o servidor com um mundo falso
	---------------------------------------------------------------------
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Puddles = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Puddles.luau"), {
		debugName = "Puddles",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function() end,
		}, { __index = getfenv() }) :: any,
	})()

	local function world(): any
		local w: any = { bodies = {}, fell = {} }
		w.sys = Puddles.Make({
			Bodies = function() return w.bodies end,
			Prey = function(model) return model.prey end,
			Fell = function(pool, model) table.insert(w.fell, model.name .. "@" .. pool.Id) end,
		})
		w.pool = function(id, x, z)
			w.sys.Add({ Id = id, Water = R.Water(x, z, 1, 0, 3, 5), Y = 0 })
		end
		w.cop = function(name, x, z, prey, y)
			local body: any = { Model = { name = name, prey = prey }, Root = { Position = { X = x, Y = y or 3, Z = z } }, Down = false, slips = 0 }
			body.System = { Slip = function(_, seconds)
				if body.stuck then return false end
				body.Down, body.slips, body.seconds = true, body.slips + 1, seconds
				return true
			end }
			table.insert(w.bodies, body)
			return body
		end
		w.go = function(body, x, z) body.Root.Position = { X = x, Y = body.Root.Position.Y, Z = z } end
		return w
	end
	local function log(w) return table.concat(w.fell, " ") end

	local w = world(); w.pool("A", 100, 50); w.pool("B", 140, 50)
	local cop = w.cop("Um", 90, 50, 7)
	w.sys.Step(0); t.eq(log(w), "", "longe da água")
	w.go(cop, 98, 50); w.sys.Step(0.1); t.eq(log(w), "Um@A", "pisou correndo atrás de alguém: caiu"); t.eq(cop.seconds, P.Slip, "pelo tempo da casca")
	cop.Down = false; w.sys.Step(3); t.eq(log(w), "Um@A", "levantou dentro da poça vazia: segue")
	w.go(cop, 146, 50); w.sys.Step(4); t.eq(log(w), "Um@A", "um salto de 48 studs por cima da B é teleporte (voltou ao posto): não conta como passar")
	w.go(cop, 139, 50); w.sys.Step(4.1); t.eq(log(w), "Um@A Um@B", "a outra poça ainda tinha água")
	cop.Down = false
	w.go(cop, 90, 50); w.sys.Step(29); w.go(cop, 98, 50); w.sys.Step(29.1); t.eq(#w.fell, 2, "dois tombos nesta perseguição: a poça cheia não derruba mais")
	cop.Model.prey = nil; w.sys.Step(30); w.go(cop, 90, 50); w.sys.Step(30 + P.Forget)
	cop.Model.prey = 7; w.go(cop, 98, 50); w.sys.Step(30.1 + P.Forget); t.eq(#w.fell, 3, "despistou e começou outra: vale de novo")

	w = world(); w.pool("A", 100, 50)
	cop = w.cop("Um", 98, 50, nil); w.sys.Step(0); t.eq(log(w), "", "em patrulha, ele anda pela água sem cair")
	cop.Model.prey = 7; cop.Down = true; w.sys.Step(1); t.eq(log(w), "", "já está no chão"); cop.Down = false
	cop.Root.Position = { X = 98, Y = 9, Z = 50 }; w.sys.Step(2); t.eq(log(w), "", "no ar, por cima")
	cop.Root.Position = { X = 98, Y = 3, Z = 50 }; cop.stuck = true; w.sys.Step(3); t.eq(log(w), "", "a polícia não deixou")
	cop.stuck = false; w.sys.Step(4); t.eq(log(w), "Um@A", "e a poça não gastou à toa")

	-- dois atrás da mesma pessoa dividem os dois tombos; quem persegue outra tem a conta dela
	w = world(); w.pool("A", 100, 50); w.pool("B", 140, 50); w.pool("C", 180, 50); w.pool("D", 220, 50)
	local one, two, three = w.cop("Um", 98, 50, 7), w.cop("Dois", 138, 50, 7), w.cop("Tres", 178, 50, 7)
	local other = w.cop("Quatro", 218, 50, 8)
	w.sys.Step(0); t.eq(#w.fell, 3, "dois dos três e o da outra pessoa")
	t.eq(one.slips + two.slips + three.slips, 2, "no máximo 2 por perseguição, somando os policiais"); t.eq(other.slips, 1, "a outra perseguição é outra")

	-- a peça do mapa: o que o servidor lê dela (o rumo do X no chão e o atributo Water)
	local part = { Position = { X = 5, Y = 0.05, Z = -9 }, CFrame = { RightVector = { X = 0, Y = 0, Z = 1 } }, half = { X = 3, Y = 0, Z = 5 } }
	function part.GetAttribute(self, name) return if name == "Water" then self.half else nil end
	local pool = Puddles.Read(part)
	t.check(pool ~= nil and R.Inside(pool.Water, 5, -6.1) and R.Inside(pool.Water, 9.9, -9) and not R.Inside(pool.Water, 5, -5.9), "leu o lugar, o giro e o tamanho")
	part.half = nil; t.eq(Puddles.Read(part), nil, "peça sem o tamanho da água: não vale")
	part.half = { X = 0, Y = 0, Z = 5 }; t.eq(Puddles.Read(part), nil, "nem com tamanho zero")
end
