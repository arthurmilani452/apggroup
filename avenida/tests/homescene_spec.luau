-- a cena de entrar em casa e o salão na tela (Config.Home.Scene, .Inside e .Worlds; Shared/HomeSceneRules e HomeRooms)
local SIZES = { { 1280, 720 }, { 1920, 1080 }, { 844, 390 }, { 667, 375 }, { 390, 844 }, { 1180, 820 } } -- as seis telas das conferências

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local Rules = t.require("ReplicatedStorage/Shared/HomeSceneRules")
	local Rooms = t.require("ReplicatedStorage/Shared/HomeRooms")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local S, I, W = Config.Home.Scene, Config.Home.Inside, Config.Home.Worlds
	local function near(a: number, b: number, eps: number, label: string)
		t.check(math.abs(a - b) <= eps, label .. " (" .. tostring(a) .. ", esperado " .. tostring(b) .. ")")
	end

	-- a fila das travas e a porta: tudo começa fechado, termina aberto e a porta só anda com a primeira trava já solta
	for name, def in { Own = S.Own, Leave = S.Leave } do
		for count = 1, 5 do
			for k = 1, count do
				t.eq(Rules.Lock(def, 0, k, count), 0, name .. ": trava trancada no começo")
				near(Rules.Lock(def, 1, k, count), 1, 1e-6, name .. ": trava recolhida no fim")
			end
			t.check(Rules.Lock(def, def.Door[1], 1, count) > 0.5, name .. ": a porta só sai do lugar com a primeira trava solta")
		end
	end
	for name, def in { Own = S.Own, Raid = S.Raid, Leave = S.Leave } do
		t.eq(Rules.Door(def, 0), 0, name .. ": porta fechada no começo")
		near(Rules.Door(def, 1), def.Open, 1e-6, name .. ": porta aberta no fim")
		-- o corpo parte de onde estava, chega ao outro lado da porta e nunca dá um pulo
		local x, z = Rules.Walk(def, 0, 2.4, 7)
		near(x, 2.4, 1e-6, name .. ": sai de onde está")
		near(z, 7, 1e-6, name .. ": sai de onde está")
		x, z = Rules.Walk(def, 1, 2.4, 7)
		near(z, def.Past[2], 1e-6, name .. ": atravessa")
		local lastX, lastZ = Rules.Walk(def, 0, 1, 5)
		for i = 1, 60 do
			x, z = Rules.Walk(def, i / 60, 1, 5)
			t.check(math.abs(x - lastX) < 0.6 and math.abs(z - lastZ) < 0.6, name .. ": o caminho não pula")
			lastX, lastZ = x, z
		end
		-- a câmera fica do lado de fora até a passagem cobrir a tela, acima do chão, e a lente não passa do razoável
		for i = 0, 20 do
			local _, y, ez, _, _, _, lens = Rules.Eye(def, i / 20)
			t.check(y > 1 and ez > 0.5 and lens >= 45 and lens <= 75, name .. ": a câmera de fora fica no lugar")
		end
		near(def.Plate[2], 1, 1e-6, name .. ": a tela está coberta na hora do teleporte")
	end

	-- a passagem cobre a tela inteira na hora do teleporte e some inteira no fim, em qualquer tela
	for _, size in SIZES do
		local w, h = size[1], size[2]
		local label = w .. "x" .. h
		local x, y, wide, tall, alpha = Rules.Plate(1, { w * 0.4, h * 0.6, w * 0.1, h * 0.3 }, w, h)
		local round = wide * 0.22 -- o canto redondo do alto fica fora da tela
		t.check(alpha == 1 and x - wide / 2 + round * 0.3 <= 0 and x + wide / 2 - round * 0.3 >= w and y - tall / 2 + round * 0.3 <= 0 and y + tall / 2 >= h, label .. ": a porta de luz cobre a tela")
		t.check((Rules.Plate(0, { w * 0.4, h * 0.6, w * 0.1, h * 0.3 }, w, h)) == w * 0.4, label .. ": ela nasce em cima da porta")
		x, y, wide, tall = Rules.Hole(1, w, h)
		round = wide * 0.22
		t.check(x - wide / 2 + round * 0.3 <= 0 and x + wide / 2 - round * 0.3 >= w and y - tall / 2 + round * 0.3 <= 0 and y + tall / 2 >= h, label .. ": a porta que se abre mostra a tela toda")
		local last = 0
		for i = 0, 10 do
			local _, _, now = Rules.Hole(i / 10, w, h)
			t.check(now > last, label .. ": ela só cresce")
			last = now
		end
		local cx, cy, r = Rules.Torch(1, w, h)
		t.check(r * r >= math.max(cx, w - cx) ^ 2 + math.max(cy, h - cy) ^ 2, label .. ": a lanterna termina mostrando a tela toda")
		cx, cy, r = Rules.Torch(0, w, h)
		t.check(cx - r >= -1 and cy + r <= h + 1, label .. ": a lanterna nasce dentro da tela")
	end
	-- o corredor de portas nunca fica maior que a porta da passagem, e as portas vêm espaçadas
	for i = 1, S.Ring.Count do
		local size, come = Rules.Ring(0.37, i, S.Ring.Count, S.Ring)
		t.check(size > 0 and size <= 1 and come >= 0 and come < 1, "corredor: a porta cabe na passagem")
	end

	-- os tempos do pedido: a primeira visita até 3 s, as outras curtinhas (andar + abrir até 0,9 s), a saída também
	local walk = Config.Home.WalkTime
	t.check(S.Fly[#S.Fly][1] <= 3, "o voo da primeira visita dura no máximo 3 s")
	t.check(walk + S.Open.Short <= 0.9001, "a entrada de sempre não passa de 0,9 s")
	t.check(walk + S.Open.Leave <= 0.9001, "a saída não passa de 0,9 s")
	near(S.Name.In + S.Name.Hold + S.Name.Out, 2, 1e-6, "o nome do lugar fica dois segundos")

	-- o voo fica dentro do salão, abaixo do lustre, sem entrar no chão, e chega na câmera de sempre
	local keys = table.clone(S.Fly)
	local pos, look = Rules.Behind(Layout.Enter[1], Layout.Enter[2], 12, S.Behind.Tilt)
	keys[#keys] = { keys[#keys][1], pos, look, 70 }
	t.check(keys[#keys][1] <= 3, "voo: até 3 segundos")
	for i = 0, 60 do
		local s = i / 60 * keys[#keys][1]
		local x, y, z, _, _, _, lens = Rules.Fly(keys, s)
		t.check(x > Layout.Room.X0 + 2 and x < Layout.Room.X1 - 2 and y > 2 and y < 9.5 and z > Layout.Room.Z0 + 4 and lens > 40 and lens < 80, "voo: dentro do salão em " .. string.format("%.2f", s))
		for _, at in Layout.Heroes.At do -- não atravessa nenhuma redoma
			t.check((x - at[1]) ^ 2 + (z - at[2]) ^ 2 > 3 ^ 2, "voo: longe dos pedestais")
		end
	end
	local x, y, z = Rules.Fly(keys, 99)
	t.check(math.abs(x - pos[1]) + math.abs(y - pos[2]) + math.abs(z - pos[3]) < 1e-6, "voo: termina na câmera de sempre")

	-- a câmera na rua, com a pessoa na frente da casa: as paredes que seguram gente são quase invisíveis, e dessas a câmera do Roblox passa. Quem saía
	-- pela porta via a casa por dentro e por baixo do telhado (gravação do dono, 28/12)
	local House, Eye = t.require("ReplicatedStorage/Shared/HouseLayout"), S.Eye
	local rise = Config.PlotLook.House
	local function inside(level: number, x: number, y: number, z: number): boolean
		local h = House.Shell(level)
		return math.abs(x) < h.W / 2 and z < h.Front and z > h.Back and y > 0 and y < h.H + rise[level].Rise
	end
	for level = 1, 4 do
		local name = "nível " .. level .. ": "
		local shell = House.Shell(level)
		local function free(x: number, y: number, z: number, ex: number, ey: number, ez: number): number
			return Rules.Free(shell, rise[level].Rise, { x, y, z }, { ex, ey, ez }, Eye)
		end
		for _, tilt in { -10, 0, S.Behind.Tilt, 30, 50 } do
			local up, back, last = math.sin(math.rad(tilt)), math.cos(math.rad(tilt)), 0
			for step = 0, 40 do -- sai pela porta, de costas para ela, e vai para a rua
				local z = Config.Invasion.EjectOut * 0.5 + step * 0.5
				local far = 15
				local d = free(0, 4.5, z, 0, 4.5 + up * far, z - back * far)
				t.check(d >= math.min(Eye.Least, far) - 1e-6 and d <= far + 1e-6, name .. "a câmera nem entra na cabeça nem se afasta mais do que estava")
				t.check(d <= Eye.Least + 1e-6 or not inside(level, 0, 4.5 + up * d, z - back * d), string.format("%sa câmera não entra na casa (a %.1f da porta, %d graus)", name, z, tilt))
				t.check(d >= last - 1e-6 and (tilt > S.Behind.Tilt or step == 0 or d - last < 1.2), name .. "andando para a rua ela só se afasta, sem pular")
				last = d
			end
			near(last, 15, 1e-6, name .. "longe da casa ela é a de sempre")
		end
		near(free(0, 4.5, 6, 0, 8, 18), math.sqrt(3.5 ^ 2 + 12 ^ 2), 1e-6, name .. "de frente para a casa nada muda")
		near(free(shell.W / 2 + 4, 4.5, -8, shell.W / 2 + 4, 7, 4), math.sqrt(2.5 ^ 2 + 12 ^ 2), 1e-6, name .. "do lado da casa também não")
		near(free(0, 4.5, -5, 0, 4.5, 5), 10, 1e-6, name .. "e quem está dentro dela fica com a câmera dele")
	end

	-- a casa entrou no caminho: a câmera chega perto no mesmo quadro. Saiu (olhando de cima, por cima do telhado): ela volta aos poucos
	local far, keep = Rules.Follow(nil, 4, 15, 1 / 60, Eye)
	t.check(far == 4 and keep == 4, "chega perto na hora")
	local frames = 0
	while keep and frames < 200 do
		local before = far
		far, keep = Rules.Follow(keep, 15, 15, 1 / 60, Eye)
		t.check(far > before and far - before <= Eye.Speed / 60 + 1e-6, "volta sem pular")
		frames += 1
	end
	t.check(far == 15 and frames >= 12 and frames <= 40, "e em menos de um segundo é a de sempre: " .. frames .. " quadros")
	t.eq(select(2, Rules.Follow(nil, 15, 15, 1 / 60, Eye)), nil, "longe da casa ninguém mexe nela")

	-- as pilhas: nada, um pouco, cheio
	local steps = I.Piles.Steps
	t.eq(Rules.Pile(0, 1000, steps), 0, "cofre vazio, sem pilha")
	t.eq(Rules.Pile(1, 1000, steps), 1, "qualquer dinheiro já aparece")
	t.eq(Rules.Pile(1000, 1000, steps), #steps, "cofre cheio, a maior pilha")
	t.eq(Rules.Pile(10, 0, steps), 0, "sem limite conhecido não divide por zero")
	t.eq(#I.Piles.Sets, #steps, "um arranjo de pilhas para cada tamanho")
	for _, set in I.Piles.Sets do
		t.eq(#set, #Layout.Piles, "um tamanho para cada lugar de pilha")
	end
	local up, squash = Rules.Hop(0, I.Piles.Hop)
	t.check(up == 0 and squash == 1, "o pulinho começa parado")
	t.check((Rules.Hop(I.Piles.Hop.Time / 2, I.Piles.Hop)) > 0.5, "e sobe no meio")

	-- o que mais vale no pedestal do meio
	local heroes = Rules.Heroes({ "a", "b", "c" })
	t.check(heroes[2] == "a" and heroes[1] == "b" and heroes[3] == "c", "o troféu mais caro fica no meio")
	t.eq(next(Rules.Heroes({})), nil, "sem troféu, os três vazios")

	-- os mundos: um por nível, com som que já existe no jogo e uma luz diferente da outra
	t.eq(#W, Layout.Levels, "um mundo para cada nível da casa")
	t.eq(#S.NameColors, Layout.Levels, "uma cor de nome para cada nível")
	local clocks = {}
	for level, world in W do
		t.check(AssetIds[world.Sound] ~= nil, "mundo " .. level .. ": o som existe no jogo")
		t.check(not clocks[world.Clock], "mundo " .. level .. ": hora própria")
		clocks[world.Clock] = true
		for _, lang in { "pt", "en" } do
			for _, key in { "HOME_NAME_" .. level, "HOME_JOKE_" .. level, "HOME_OF", "HOME_JOKE_RAID" } do
				local text = Strings[lang][key]
				t.check(type(text) == "string" and #text > 3, lang .. ": falta " .. key)
				t.check(not string.find(text, "→") and not string.find(text, "★"), lang .. ": " .. key .. " sem seta nem estrela")
			end
		end
	end
	-- a casa invadida é de madrugada: o céu pintado de cada uma escurece e fica azul, e o sol continua o mais claro (vira a lua)
	local N = I.Raid.Night
	local function lum(r: number, g: number, b: number): number
		return 0.3 * r + 0.59 * g + 0.11 * b
	end
	local moon, top = lum(Rules.Dusk(1, 0.87, 0.55, true, N)), 0
	for _, c in { { 0.08, 0.26, 0.54 }, { 0.2, 0.45, 0.66 }, { 0.59, 0.63, 0.65 }, { 0.7, 0.41, 0.15 }, { 0.42, 0.18, 0.55 } } do
		local r, g, b = Rules.Dusk(c[1], c[2], c[3], true, N)
		t.check(b > r and b > g and lum(r, g, b) < 0.45, "céu de madrugada escuro e azul")
		t.check(lum(r, g, b) < lum(c[1], c[2], c[3]) + 0.02, "o céu de madrugada não acende o que já era escuro")
		top = math.max(top, lum(r, g, b))
	end
	t.check(moon > top + 0.05, "o sol vira a lua: continua mais claro que o céu")
	local r, g, b = Rules.Dusk(1, 0.5, 0, false, N)
	t.check(math.abs(r - N.Glow) < 1e-6 and math.abs(g - N.Glow / 2) < 1e-6 and b == 0, "o neon da casa invadida cai por igual")

	local key, args = Rules.Place(3, "Bia", true)
	t.check(key == "HOME_OF" and args and args.name == "Bia", "quem invade vê CASA DE <nome>")
	t.eq((Rules.Place(9, nil, false)), "HOME_NAME_4", "nível fora da conta fica no último nome")

	-- a luz que chega no chão de cada salão (o ambiente e as lâmpadas, cada uma caindo até o fim do alcance dela): o dono achou a mansão "muito
	-- iluminada" (era o dobro das outras) e depois pediu menos brilho em todas (elas recebiam de 2,0 a 3,2). Nenhuma passa de 1,2, a mansão à noite
	-- nunca é mais clara que a manhã da vó, e com o gráfico leve nenhuma vira um breu
	local function bright(level: number, count: number): number
		local look, D, M = W[level], I.Door, I.Machine
		local rows = {
			{ D.At[1], D.At[2], D.At[3], D.Range, D.Brightness, look.Lamp[1], look.Lamp[2], look.Lamp[3] },
			{ Layout.Machine.X - M.Out, M.Up, Layout.Machine.Z, M.Range, M.Brightness, M.Color[1], M.Color[2], M.Color[3] },
		}
		for _, row in Layout.Lights[level] do
			table.insert(rows, row)
		end
		t.check(#rows <= I.Lamps, "as lâmpadas do nível " .. level .. " cabem no limite: " .. #rows)
		local sum, spots = 0, 0
		for x = -24, 24, 4 do
			for z = -40, 0, 4 do
				spots += 1
				for i = 1, math.min(count, #rows) do
					local r = rows[i]
					local far = ((r[1] - x) ^ 2 + r[2] ^ 2 + (r[3] - z) ^ 2) / (r[4] * r[4])
					sum += math.max(0, 1 - far) ^ 2 * r[5] * lum(r[6] / 255, r[7] / 255, r[8] / 255)
				end
			end
		end
		local a = look.Ambient
		return lum(a[1] / 255, a[2] / 255, a[3] / 255) + sum / spots
	end
	local granny, mansion = bright(2, math.huge), bright(4, math.huge)
	t.check(mansion < granny, string.format("a mansão à noite não é mais clara que a manhã da vó: %.2f e %.2f", mansion, granny))
	for level, world in W do
		local all, low = bright(level, math.huge), bright(level, I.LowLamps)
		t.check(all <= 1.2, string.format("casa %d: luz demais (%.2f)", level, all))
		t.check(low >= 0.62 and all >= 0.9, string.format("casa %d: um breu (%.2f e, no gráfico leve, %.2f)", level, all, low))
		t.check(world.Bloom <= 0.35 and world.Glow >= 0.5 and world.Glow <= 0.8, "casa " .. level .. ": o neon não lava a tela")
		t.check(world.Grade.Brightness <= 0 and world.Air.Glare <= 0.1, "casa " .. level .. ": nem a cor nem o ar clareiam a tela")
		t.check(world.Brightness <= 1.7, "casa " .. level .. ": o sol que entra é fraco")
	end

	-- a versão em peças simples: um lugar de verdade, com lado de fora, luzes e coisas que se mexem, e nada na frente de quem anda
	for level = 1, Layout.Levels do
		local parts = Rooms.Parts(level)
		t.check(#parts >= 40 and #parts <= 420, "peças simples do nível " .. level .. ": " .. #parts)
		t.check(#Rooms.Lights(level) >= 3, "peças simples do nível " .. level .. ": luzes")
		local moves = 0
		for name in Rooms.Moves(level) do
			moves += 1
			t.check(string.find(name, "^Gira") or string.find(name, "^Balanca") or string.find(name, "^Pisca"), "o que se mexe tem o nome certo: " .. name)
		end
		t.check(moves >= 1, "peças simples do nível " .. level .. ": alguma coisa se mexe")
	end
end
