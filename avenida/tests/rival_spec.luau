-- Os ladrões rivais: as contas (Shared/RivalRules) em cima das trilhas de verdade do mapa.
local function spec(t)
	local R = t.require("ReplicatedStorage/Shared/RivalRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Rivals

	-- as trilhas -----------------------------------------------------------------------------------------------------------
	local lines = R.Read("Casa1=0,0.2,-115 10,0.2,-60 54,0.2,0\nCasa2=20,0.2,-110 54,0.2,0\nCasa1_2=0,0.2,-115 5,0.2,-118 20,0.2,-110\nLoja_Padaria=54,0.2,0 80,0.2,10 160,1.2,-12\nTorta=1,2,3\n")
	t.eq(#lines.Casa1, 3, "lê os pontos da casa 1")
	t.eq(lines.Loja_Padaria[3][1], 160, "e os da loja")
	t.eq(lines.Loja_Padaria[3][2], 1.2, "com a altura")
	t.eq(lines.Loja_Padaria[3][3], -12, "e o sinal")
	t.eq(lines.Torta, nil, "um ponto só não é caminho")
	t.eq(next(R.Read(nil)), nil, "sem o texto, nenhum caminho")

	-- a perna: o que o servidor escreve no atributo é o que a tela lê -------------------------------------------------------------
	local leg = R.Leg(R.Say({ Key = "casa:7:2:3", S = 12.345, T = 1766789012.5678, V = -24.5, Kind = "haul", Bag = "casa" })) :: any
	t.check(leg ~= nil, "a perna vai e volta")
	t.eq(leg.Key, "casa:7:2:3", "a rota")
	t.check(math.abs(leg.S - 12.345) < 0.006 and math.abs(leg.T - 1766789012.5678) < 0.0006 and leg.V == -24.5, "o ponto, a hora e a velocidade")
	t.eq(leg.Kind .. "/" .. leg.Bag, "haul/casa", "o jeito e o saco")
	t.eq((R.Leg(R.Say({ Key = "loja:7:Padaria", S = 0, T = 1, V = 0, Kind = "rest", Bag = "" })) :: any).Bag, "", "sem saco")
	for _, bad in { "", "oi", "loja:7:Padaria|1|2", "loja:7:Padaria|a|2|3|rest|" } do
		t.eq(R.Leg(bad), nil, "texto estragado não vira perna: " .. bad)
	end
	t.eq(R.Leg(nil), nil, "nem a falta dele")
	-- o que a tela mostra em cada jeito
	local function act(kind, bag, was)
		local base, over = R.Act(kind, bag, was)
		return tostring(base) .. "+" .. tostring(over)
	end
	t.eq(act("haul", true), "Haul+nil", "fugindo com o saco")
	t.eq(act("hit", true, "haul"), "Haul+Hit", "apanhou carregando: as pernas continuam")
	t.eq(act("hit", false, "sneak"), "Jog+Hit", "apanhou antes de roubar")
	t.eq(act("hit", false, "run"), "Run+Hit", "apanhou de mãos vazias")
	t.eq(act("down", false, "haul"), "Fall+nil", "cai")
	t.eq(act("down", false, "thrown"), "Dizzy+nil", "quem já veio voando só fica tonto")
	t.eq(act("scare", false), "Run+Scare", "o susto por cima da corrida")
	t.eq(act("inside", false), "nil+nil", "dentro da casa não aparece")
	t.eq(act("smoke", true), "nil+nil", "nem dentro da nuvem")

	-- dois terrenos de frente para a praça, como no mapa: o meio a 160 studs, a frente (+Z) para o centro
	local function plot(degrees)
		local a = math.rad(degrees)
		local bx, bz = -math.cos(a), -math.sin(a) -- +Z = para a praça
		return { X = 160 * math.cos(a), Y = 0, Z = 160 * math.sin(a), Rx = bz, Rz = -bx, Bx = bx, Bz = bz }
	end
	local people = C.People
	local plots = { plot(270), plot(240) }
	local book = { Lines = {}, Plots = plots, People = { people[1], people[2] } }
	local function front(p, z, x: number?)
		return p.X + p.Bx * z + p.Rx * (x or 0), p.Z + p.Bz * z + p.Rz * (x or 0)
	end
	local fx, fz = front(plots[1], C.Way.Front)
	local gx, gz = front(plots[2], C.Way.Front)
	book.Lines.Casa1 = { { fx, 0.2, fz }, { 20, 0.2, -60 }, { 54, 0.2, 0 } }
	book.Lines.Casa2 = { { gx, 0.2, gz }, { 54, 0.2, 0 } }
	book.Lines.Casa1_2 = { { fx, 0.2, fz }, { gx, 0.2, gz } }
	book.Lines.Casa2_1 = { { gx, 0.2, gz }, { fx, 0.2, fz } }
	book.Lines.Loja_Padaria = lines.Loja_Padaria

	local function far(ax, az, bx, bz)
		return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
	end

	-- da casa dele até o caixa ----------------------------------------------------------------------------------------------
	local route = R.Route(book, "loja:1:Padaria")
	t.check(route ~= nil, "a rota da casa 1 até a Padaria existe")
	local x, y, z, dx, dz = R.At(route, 0)
	local sx, sy, sz = R.Spot(people[1])
	local p = plots[1]
	t.near = function(got, want, slack, msg)
		t.check(math.abs(got - want) <= slack, string.format("%s: %.3f em vez de %.3f", msg, got, want))
	end
	t.near(x, p.X + p.Rx * sx + p.Bx * sz, 0.01, "começa no canto dele (x)")
	t.near(z, p.Z + p.Rz * sx + p.Bz * sz, 0.01, "começa no canto dele (z)")
	t.near(y, C.Stage.Up, 0.01, "em cima do palco")
	for n, who in C.People do
		local spot = Config.RivalLook.People[n].Corner.At
		local ox, _, oz = R.Spot(who)
		t.near(far(ox, oz, C.Stage.At[1], C.Stage.At[2]), math.sqrt(spot[1] ^ 2 + spot[3] ^ 2), 0.01, who.Id .. ": descansa no canto dele")
		t.check(math.sqrt(spot[1] ^ 2 + spot[3] ^ 2) < 6, who.Id .. ": dentro do palco")
	end
	x, y, z = R.At(route, route.Length)
	t.near(x, 160, 0.01, "termina no caixa (x)")
	t.near(y, 1.2, 0.01, "na altura do piso da loja")
	t.near(z, -12, 0.01, "termina no caixa (z)")
	x, y, z = R.At(route, route.Length + 50)
	t.near(x, 160, 0.01, "nunca passa do fim")
	x, y, z = R.At(route, route.Street)
	t.near(far(x, z, fx, fz), 0, 0.01, "Street é onde ele chega na rua")
	t.check(route.Hop == nil, "na loja ninguém salta muro")

	-- anda sem pular: cada passo curto anda um passo curto, e a direção é a do caminho
	local px, py, pz = R.At(route, 0)
	for s = 0.5, route.Length, 0.5 do
		local nx, ny, nz, ux, uz = R.At(route, s)
		t.check(far(px, pz, nx, nz) < 0.75, "sem salto no caminho em s = " .. s)
		t.check(math.abs(ny - py) < 0.4, "sem degrau alto em s = " .. s)
		t.near(math.sqrt(ux * ux + uz * uz), 1, 0.001, "a direção tem tamanho 1")
		px, py, pz = nx, ny, nz
	end

	-- o vaivém de quem corre nunca passa da folga da trilha
	local long = { Lines = { Casa1 = { { fx, 0.2, fz }, { fx + 300, 0.2, fz } }, Loja_Longe = { { fx + 300, 0.2, fz }, { fx + 600, 0.2, fz } } }, Plots = plots, People = book.People }
	local straight = R.Route(long, "loja:1:Longe")
	local widest = 0
	for s = straight.Street, straight.Length, 0.7 do
		local _, _, oz = R.At(straight, s)
		widest = math.max(widest, math.abs(oz - fz))
	end
	t.check(widest <= C.Way.Sway + 0.001 and widest > C.Way.Sway * 0.6, "o vaivém existe e cabe na trilha: " .. widest)

	-- da casa dele até a casa da pessoa -----------------------------------------------------------------------------------------
	for level = 0, 3 do
		local raid = R.Route(book, "casa:1:2:" .. level)
		t.check(raid ~= nil, "a rota da casa 1 até a casa 2 existe")
		x, y, z = R.At(raid, raid.Length)
		local ex, ez = front(plots[2], C.Way.Door + Config.RivalLook.People[1].Gate, C.Way.Side) -- a distância certa para o pé de cabra dele, na fresta da fechadura
		t.near(far(x, z, ex, ez), 0, 0.01, "termina na porta da casa")
		local top = 0
		for s = raid.Hop[1], raid.Hop[2], 0.1 do
			local _, h = R.At(raid, s)
			top = math.max(top, h)
		end
		local fence = if level > 0 then Config.Fence[level].Height else 0
		t.near(y, C.Way.Floor, 0.001, "com o pé no degrau da porta")
		t.check(top > fence, string.format("o salto passa por cima do cercado %d (%.1f > %.1f)", level, top, fence))
		-- no meio do salto ele está em cima do muro
		local gate = R.Where(raid, raid.Hop[1], 1, (C.Way.From - 34))
		local _, over = R.At(raid, gate)
		t.check(over > fence, "e é em cima do muro que ele está mais alto que ele")
	end
	-- com trava na porta, cada um para na frente dela, e não dentro; e o pé fica no degrau ou no chão, conforme a casa
	t.eq(R.Raid(3, { Plot = 5, Fence = 2, Level = 4, Security = 12 }), "casa:3:5:2:4:1", "a rota escrita, com trava")
	t.eq(R.Raid(3, { Plot = 5, Fence = 0 }), "casa:3:5:0:1:0", "e sem saber o nível nem a segurança")
	local levels = 0
	while Config.House[levels + 1] and Config.House[levels + 1].Enabled do
		levels += 1
	end
	t.eq(#C.Way.Porch, levels, "um degrau por nível de casa que existe no jogo")
	local stick = Config.PlotLook.Piston
	t.check(C.Way.Locks >= 0.4 + stick.Barrel / 2 + 0.8 and C.Way.Locks < 2.2, "Locks passa da frente da trava (o modelo sai 0,84 do eixo)")
	for n, who in people do
		local mine = { Lines = book.Lines, Plots = plots, People = { who } }
		local gate = Config.RivalLook.People[n].Gate
		for house = 1, levels do
			for locks = 0, 1 do
				local raid = R.Route(mine, R.Raid(1, { Plot = 2, Fence = 1, Level = house, Security = locks * 5 }))
				local px, py, pz = R.At(raid, raid.Length)
				local at = C.Way.Door + gate + locks * C.Way.Locks
				local ax, az = front(plots[2], at, if locks == 1 then 0 else C.Way.Side)
				local where = string.format("%s, casa %d, %s", who.Id, house, if locks == 1 then "com trava" else "sem trava")
				t.near(far(px, pz, ax, az), 0, 0.01, where .. ": a distância da porta")
				local _, _, _, fx2, fz2 = R.At(raid, raid.Length)
				t.near(fx2 * -plots[2].Bx + fz2 * -plots[2].Bz, 1, 0.001, where .. ": de frente para a porta")
				t.near(py, if at - 0.35 < C.Way.Porch[house] then C.Way.Floor else 0.1, 0.001, where .. ": a altura do pé")
				if locks == 1 then
					t.check(at - C.Way.Door > C.Way.Locks + 1, where .. ": o corpo fica fora das travas")
				end
			end
		end
	end
	local back = R.Route({ Lines = book.Lines, Plots = plots, People = { people[1], people[2] } }, "casa:2:1:0")
	x, y, z = R.At(back, back.Street)
	t.near(far(x, z, gx, gz), 0, 0.01, "a rota da casa 2 até a casa 1 começa na frente da casa 2")
	t.check(R.Route({ Lines = { Casa1_2 = book.Lines.Casa1_2 }, Plots = plots, People = book.People }, "casa:2:1:0") == nil, "a trilha de uma casa não serve para a volta")

	-- a saída do canto: levanta, desvia dos móveis (Corner.Out) e desce do palco pela frente
	for n, who in people do
		local corner = R.Corner(who.Id)
		t.check(corner == Config.RivalLook.People[n].Corner and corner == R.Corner(who.User), who.Id .. ": o canto dele")
		local way = R.Route({ Lines = book.Lines, Plots = plots, People = { who } }, "loja:1:Padaria")
		local cx, cz = p.X + p.Rx * C.Stage.At[1] + p.Bx * C.Stage.At[2], p.Z + p.Rz * C.Stage.At[1] + p.Bz * C.Stage.At[2]
		local last, up = way.Points[#corner.Out + 1], 0
		t.near(far(last[1], last[3], cx, cz), math.sqrt(corner.Out[#corner.Out][1] ^ 2 + corner.Out[#corner.Out][2] ^ 2), 0.01, who.Id .. ": sai do palco pela frente")
		for s = 0, way.S[#corner.Out + 1], 0.25 do
			local _, height = R.At(way, s)
			up = math.max(up, math.abs(height - C.Stage.Up))
		end
		t.near(up, 0, 0.01, who.Id .. ": em cima do palco até a beirada")
		t.near(way.Street, way.S[#corner.Out + 2], 0.001, who.Id .. ": a rua começa depois da saída")
	end
	t.eq(R.Corner("Ninguem"), nil, "quem não existe não tem canto")

	-- rota que não existe: nil, nunca um erro
	for _, bad in { "loja:9:Padaria", "loja:1:Cinema", "casa:1:1:0", "casa:1:7:0", "praia:1:2", "", "loja:1", 5, false } do
		t.eq(R.Route(book, bad), nil, "rota que não existe: " .. tostring(bad))
	end
	t.eq(R.Route({ Lines = book.Lines, Plots = plots, People = {} }, "loja:1:Padaria"), nil, "casa sem rival")

	t.eq(R.Where(route, 10, 20, 0.5), 20, "anda para a frente")
	t.eq(R.Where(route, 10, -20, 0.5), 0, "anda para trás e para no começo")
	t.eq(R.Where(route, route.Length - 1, 20, 5), route.Length, "e no fim")

	-- quantos, e quando ---------------------------------------------------------------------------------------------------------
	local want = { [0] = 0, 3, 2, 1, 0, 0, 0, 0 }
	for n = 0, 7 do
		t.eq(R.Count(n), want[n], n .. " pessoas")
	end

	-- a fuga --------------------------------------------------------------------------------------------------------------------
	local order = {}
	for i, who in people do
		t.check(who.Flee < 1, who.Id .. " foge mais devagar que a pessoa")
		t.near(R.Flee(who, 40), 40 * who.Flee, 0.001, who.Id .. " a partir da velocidade dela")
		t.eq(R.Flee(who, 5), C.Speed.Min, who.Id .. " nunca se arrasta")
		t.eq(R.Flee(who, 500), C.Speed.Max, who.Id .. " nem voa")
		t.eq(R.Flee(who, nil), C.Speed.Alone, who.Id .. " sozinho na rua")
		order[i] = who.Flee
		-- quem começa no jogo (24 studs/s) e quem já tem tudo (72) alcança com 25 studs de atraso antes de ele andar a avenida toda
		for _, speed in { 24, 40, 72 } do
			local gain = speed - R.Flee(who, speed)
			t.check(25 / gain * speed < 420, string.format("%s: a %d studs/s, a pessoa alcança em %.0f studs", who.Id, speed, 25 / gain * speed))
		end
	end
	t.check(order[1] > order[2] and order[2] > order[3], "o Mão Leve é o mais rápido, o Pantufa o mais lento")
	t.check(people[1].Health < people[2].Health and people[2].Health < people[3].Health, "e quem é lento aguenta mais")

	-- as pancadas: a mão vale uma, a arma forte vale duas
	t.eq(R.Weight(Config.Weapons.Soco.Damage), 1, "o soco vale uma")
	t.eq(R.Weight(Config.Weapons.Chinelo.Damage), 1, "o chinelo também")
	t.eq(R.Weight(Config.Weapons.PeDeCabra.Damage), 2, "o pé de cabra vale duas")
	t.eq(R.Weight(Config.Weapons.TacoAluminio.Damage), 2, "o taco de alumínio também")

	-- o saco --------------------------------------------------------------------------------------------------------------------
	t.eq(R.Worth(people[1], "Pastelaria"), 30, "metade da Pastelaria")
	t.eq(R.Worth(people[3], "Pastelaria"), 45, "o do Pantufa vale 75%")
	t.eq(R.Worth(people[2], "Joalheria"), 20000, "metade da Joalheria")
	t.eq(R.Worth(people[2], "Cinema"), 0, "loja que não existe")
	for _, who in people do
		t.check(who.Bag <= 0.75, "nenhum saco paga mais que o próprio roubo")
	end

	-- a casa -----------------------------------------------------------------------------------------------------------------------
	t.eq(R.Loot(0, 10), 0, "cofre vazio")
	t.eq(R.Loot(1000, 0), 0, "sem renda não há conta")
	t.eq(R.Loot(10 * C.Raid.Least - 1, 10), 0, "quase nada no cofre: nem tenta")
	t.eq(R.Loot(1e6, 10), 600, "no máximo um minuto de renda")
	t.eq(R.Loot(4000, 100), 200, "ou 5% do cofre, o que for menor")
	for _, income in { 2, 30, 650 } do
		for _, vault in { 100, 5e3, 1e6 } do
			t.check(R.Loot(vault, income) <= vault * C.Raid.Vault and R.Loot(vault, income) <= income * C.Raid.Income, "nunca passa dos dois limites")
		end
	end
	t.near(R.Pry(0), 4, 0.001, "porta sem pistão")
	t.check(R.Pry(50) > R.Pry(10), "mais segurança, mais tempo")
	t.eq(R.Pry(1e4), C.Raid.Pry[3], "e tem um teto")
	t.eq(R.Catches(C.Raid.Dog, 0, 0), false, "sem cachorro ninguém morde")
	t.eq(R.Catches(C.Raid.Dog, 1, 0.59), true, "o do nível 1 pega 6 em 10")
	t.eq(R.Catches(C.Raid.Dog, 1, 0.61), false, "e erra 4")
	t.eq(R.Catches(C.Raid.Dog, 5, 0.91), true, "o do nível 5 quase sempre")
	t.eq(R.Catches(C.Raid.Guard, 5, 0.91), false, "e o segurança 5 pega 9 em 10")
	t.check(C.Raid.Dog[1] + 4 * C.Raid.Dog[2] < 1 and C.Raid.Guard[1] + 4 * C.Raid.Guard[2] <= 1, "nenhum é certeza absoluta")

	-- a escolha da loja -------------------------------------------------------------------------------------------------------------
	local seen = {}
	for i = 0, 99 do
		local id = R.Shop(100, 1, i / 100, nil, nil)
		t.check(ShopBook.Find(id).Zone == 1, "quem está no Bairro vê roubo no Bairro: " .. tostring(id))
		seen[id] = true
	end
	t.check(seen.Pastelaria and seen.Padaria, "as duas lojas do Bairro entram")
	for i = 0, 99 do
		t.check(R.Shop(100, 1, i / 100, "Padaria", nil) ~= "Padaria", "nunca a mesma duas vezes seguidas")
		local id = R.Shop(1000, 5, i / 100, nil, nil)
		t.check(math.abs(Config.Map.AvenueStartX + ShopBook.Find(id).Start - 1000) <= C.Near, "a loja é perto da pessoa: " .. id)
	end
	t.eq(R.Shop(100, 1, 0.5, nil, function() return true end), nil, "todas ocupadas: fica em casa")
	t.check(R.Shop(100, 1, 1, nil, nil) ~= nil, "a sorte no fim da régua também escolhe")

	-- os nomes: nas duas línguas, e em nenhum lugar em cima deles
	for _, who in people do
		for _, language in { "pt", "en" } do
			t.check(type(Strings[language]["RIVAL_" .. who.Id]) == "string", who.Id .. " tem nome em " .. language)
		end
		t.check(who.User < 0, "o número dele nunca é o de uma pessoa")
	end
end

-- desligados no jogo (rivais_desligados_spec.luau): aqui eles ligam só durante o teste, para as regras continuarem inteiras se um dia voltarem
return function(t)
	local C = t.require("ReplicatedStorage/Shared/Config").Rivals
	local was = C.On
	C.On = true
	local ok, err = pcall(spec, t)
	C.On = was
	if not ok then
		error(err, 0)
	end
end
