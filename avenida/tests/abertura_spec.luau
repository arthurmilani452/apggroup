--[[
	A cena de abertura de quem entra pela primeira vez (Shared/OpeningRules e Config.Opening): a fuga da polícia.
	Os policiais dela são conferidos com o Opening, o BodyAnim, o ClipCook, o PedestrianBodies e o CraftedBody DE VERDADE, num mundo de mentira
	(tools/preview/telaabertura): quem são, o pé no chão, a corrida de cada um, a cara de bravo, a arma, e a reserva de quem entra num servidor recém-nascido.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local R = t.require("ReplicatedStorage/Shared/OpeningRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local BodyClips = t.require("ReplicatedStorage/Shared/BodyClips")
	local O = Config.Opening
	local TC = Config.Cutscenes.Title
	local PHONE, PC = 390 / 844, 1280 / 720

	local function near(a, b, room, what)
		t.check(math.abs(a - b) <= room, `{what}: {a} e não {b}`)
	end
	-- anda pelo quadro de 0 até o fim, de 1/60 em 1/60 s
	local function each(shot, fn)
		for i = 0, math.floor(shot.Time * 60) do
			fn(math.min(shot.Time, i / 60))
		end
	end

	-- só para quem nunca jogou, e só com o save carregado (sem o Tutorial ainda, não dá para saber)
	t.check(R.Wants(true, 0), "primeira vez")
	t.check(not R.Wants(true, 1) and not R.Wants(true, 6), "quem já jogou vê o título curto")
	t.check(not R.Wants(false, 0) and not R.Wants(nil, 0) and not R.Wants(true, nil) and not R.Wants(true, "0"), "sem saber, não toca")

	-- até 10 s, com o voo pelo letreiro (a pessoa já esperou o jogo carregar); e ninguém fica preso: nem se ela parar no fim e a pessoa não tocar em nada
	local total = R.Total(O.Shots)
	t.check(total >= 8 and total <= 10 + 1e-6, "a cena dura " .. total)
	t.check(TC.LoadWait + O.Prepare + total + O.TitleStay <= 26 + 1e-6, "do começo do título até o jogo, sem tocar em nada")
	t.check(O.TitleStay >= 6, "dá tempo de ver o JOGAR")

	-- os refletores do letreiro (X 47): do lado da praça, mais baixos que as letras e um para cada metade, com o alcance que o Roblox aceita
	local F = O.Flood
	t.check(#F.At == 2 and F.At[1][3] == -F.At[2][3] and F.Range <= 60, "dois refletores iguais")
	for _, at in F.At do
		t.check(at[1] < 40 and at[1] > O.Shots[1].Camera[1][2][1] and at[2] > 8 and at[2] < 20, "na frente do letreiro e fora da vista")
		t.check((47 - at[1]) ^ 2 + (20 - at[2]) ^ 2 + at[3] ^ 2 < F.Range ^ 2, "a luz chega até o meio do nome")
	end
	-- a música: mais baixa que o som cheio, some depressa para quem pula, e o último acorde (1,55 s depois do fim da cena) cabe no prazo
	local M = O.Theme
	t.check(M.Volume >= 0.3 and M.Volume <= 0.8, "a música não passa por cima dos efeitos")
	t.check(M.Fade >= 0.3 and M.Fade <= 1, "quem pula para de ouvir em menos de 1 s, sem estalo")
	t.check(M.Ring >= 2 and M.Ring <= 6, "o último acorde acaba de soar e o som sai da memória")
	-- ela começa no meio da música: a pancada da banda (11,35 s do arquivo) cai no pulo por cima da câmera, e o contrabaixo volta (13,75 s) no corte para o caixa
	local saida, caixa = R.Start(O.Shots, "saida"), R.Start(O.Shots, "caixa")
	near(M.From + caixa, 13.75, 0.02, "a volta da música no corte")
	near(M.From + saida + O.Shots[2].Actors[1].Hop[1][1], 11.35, 0.05, "a pancada no pulo")
	-- o aviso de criar o boneco sai junto com a cena, antes do prazo em que o servidor cria sozinho (2 = a tela de carregamento saindo); quando ela chega na
	-- loja e troca o ator por ele, ele já teve uns segundos para nascer
	t.check(TC.LoadWait + O.Prepare + 2 < Config.Plots.TitleTimeout, "quem manda nascer é a cena")
	t.check(caixa + O.Shots[#O.Shots].Swap >= 7, "ele tem tempo de nascer antes da troca")
	local cuts = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau")
	t.check(string.find(cuts, "behind.Hold()\n\t\ttell()\n\t\tcount(\"Film\")\n\t\tmade.Play({", 1, true) ~= nil, "o aviso sai antes do primeiro quadro, com o boneco já escondido")

	-- os quadros em ordem, sem buraco
	local seen, order = {}, {}
	for i = 0, 1000 do
		local index, seconds, alpha = R.At(O.Shots, total * i / 1000)
		if i < 1000 then
			local shot = O.Shots[index]
			t.check(shot ~= nil and seconds >= 0 and seconds <= shot.Time and alpha >= 0 and alpha <= 1, "quadro " .. i)
			if not seen[index] then
				seen[index] = true
				table.insert(order, shot.Id)
			end
		end
	end
	t.eq(table.concat(order, " "), "letreiro saida casca caixa")
	t.eq(R.At(O.Shots, total + 1e-6), nil, "no fim, acabou")
	t.eq(R.At(O.Shots, -1), 1, "antes do começo é o primeiro")
	t.eq(R.Start(O.Shots, "letreiro"), 0)
	t.eq(R.Start(O.Shots, "saida"), O.Shots[1].Time)
	t.eq(R.Start(O.Shots, "coroa"), nil)

	-- uma legenda só, no fim, com tempo de ler; nada de palavra grande por cima da cena
	local captions = 0
	for _, shot in O.Shots do
		if shot.Caption then
			captions += 1
			t.eq(shot.Id, "caixa")
			local from, to = shot.Caption[1], shot.Caption[2]
			t.check(from >= 0.4 and to - from >= 1.6 and to + O.Caption.Fade <= shot.Time + 1e-6, "a legenda entra e sai dentro do quadro")
		end
		t.check(shot.Verb == nil and shot.Logo == nil, "nada escrito por cima de " .. shot.Id)
	end
	t.eq(captions, 1)
	for _, lang in { "pt", "en" } do
		local text = Strings[lang].OPENING_LAST
		t.check(text and utf8.len(text) <= 28 and text ~= string.upper(text), "legenda de filme: curta e sem gritar")
	end

	-- a curva passa por todas as chaves, não passa do ponto, e quem para numa chave para mesmo
	local keys = { { 0, 0, 5 }, { 1, 10, 5 }, { 2, 10, 5 }, { 3, 4, 5 } }
	local before = 0
	for i = 0, 300 do
		local v = R.Curve(keys, i / 100, 2)
		t.check(v[1] >= -1e-9 and v[1] <= 10 + 1e-9 and math.abs(v[2] - 5) < 1e-9, "dentro das chaves")
		t.check(i > 100 or v[1] >= before - 1e-9, "sobe sem voltar")
		before = v[1]
	end
	for _, k in keys do
		near(R.Curve(keys, k[1], 1)[1], k[2], 1e-9, "na chave")
	end
	near(R.Curve(keys, 1.5, 1)[1], 10, 1e-9, "parado entre duas chaves iguais")
	t.eq(R.Curve(keys, -3, 1)[1], 0)
	t.eq(R.Curve(keys, 99, 1)[1], 4)
	t.eq(R.Curve({ { 0, 7 } }, 5, 1)[1], 7)

	-- a câmera: passa pelos pontos do Config, e com "menos movimento" fica parada e sem tombo
	for i, shot in O.Shots do
		for _, k in shot.Camera do
			local pos, look, fov, roll = R.Camera(shot, k[1])
			for n = 1, 3 do
				near(pos[n], k[2][n], 1e-6, shot.Id)
				near(look[n], k[3][n], 1e-6, shot.Id)
			end
			t.check(fov == k[4] and roll == k[5], shot.Id)
		end
		t.eq(shot.Camera[1][1], 0)
		near(shot.Camera[#shot.Camera][1], shot.Time, 1e-9, "a câmera de " .. shot.Id .. " anda até o corte")
		t.check(shot.Still >= 0 and shot.Still <= shot.Time, "o instante parado de " .. shot.Id)
		local a, _, _, tilt = R.Camera(shot, 0, true)
		local b = R.Camera(shot, 1, true)
		t.check(a[1] == b[1] and a[2] == b[2] and a[3] == b[3] and tilt == 0, "parada: " .. shot.Id)
		if shot.Join then -- o quadro que emenda começa onde o outro acabou
			local last, first = O.Shots[i - 1], shot.Camera[1]
			local pos, look, fov, roll = R.Camera(last, last.Time)
			t.check(shot.Base == last.Base and fov == first[4] and roll == first[5], "emenda")
			for n = 1, 3 do
				near(pos[n], first[2][n], 1e-6, "emenda")
				near(look[n], first[3][n], 1e-6, "emenda")
			end
		end
	end

	-- começa na imagem da tela de carregamento: o letreiro inteiro na tela, visto de baixo, com o boneco nenhum ainda; e atravessa a avenida
	-- por baixo dele (o vão tem 15 studs de altura: a câmera passa no meio, sem encostar)
	local sign = O.Shots[1]
	local eye, aim, lens, tilt = R.Camera(sign, 0)
	t.check(#sign.Actors == 0 and lens == 70 and tilt == 0, "a foto não tem tombo")
	t.check(aim[1] == 46 and aim[2] > eye[2] + 10, "olha para cima, para o letreiro (X 47)")
	local under = nil
	for i = 0, 270 do
		local p = R.Camera(sign, sign.Time * i / 270)
		if not under and p[1] >= 47 then
			under = p
		end
		t.check(p[2] > 2.5 and p[2] < 10, "nem no chão nem na placa")
	end
	t.check(under and math.abs(under[3]) < 2.5 and under[2] < 7, "passa pelo meio do vão do letreiro")

	-- o fim é a câmera do jogo: a do Roblox atrás de quem nasceu na frente do caixa, olhando para ele (o Newcomer.Birth; os quadros são medidos dali)
	local base = O.Shots[#O.Shots]
	local rise, back = O.Eye.Back * math.sin(math.rad(O.Eye.Tilt)), O.Eye.Back * math.cos(math.rad(O.Eye.Tilt))
	local pos, look, fov = R.Camera(base, base.Time)
	local head = 3.1 + O.Eye.Up -- o meio do boneco padrão fica a 3,1 do chão
	near(pos[2], head + rise, 0.3, "altura")
	near(pos[3], back, 0.3, "distância")
	t.check(pos[1] == 0 and look[1] == 0 and fov == 70, "atrás dele, com a lente do jogo")
	near((pos[2] - look[2]) / (pos[3] - look[3]), math.tan(math.rad(O.Eye.Tilt)), 0.02, "a mesma inclinação")
	-- e ela chega lá dando a volta em volta dele, sem passar por cima da cabeça nem entrar no chão, e sem dar um tranco
	local star, yaw = { 0, 0 }, nil
	for i = 0, 125 do
		local at = 1.85 + i / 100
		local p, l = R.Camera(base, at)
		t.check(math.sqrt((p[1] - star[1]) ^ 2 + (p[3] - star[2]) ^ 2) > 9 and p[2] > 4, "perto demais dele em " .. at)
		local now = math.deg(math.atan2(l[1] - p[1], l[3] - p[3]))
		if yaw then
			t.check(math.abs((now - yaw + 180) % 360 - 180) < 3.6, "a câmera gira rápido demais em " .. at)
		end
		yaw = now
	end
	-- ele comemora virado para a câmera e a troca é no meio do giro de volta para o caixa: o boneco de verdade nasce virado para ele
	for at, want in { [base.Swap - 0.22] = 180, [base.Time] = 0 } do
		local _, turned = R.Place(base, "Robber", at)
		near(turned % 360, want, 1, "virado para o lado certo em " .. at)
	end
	local _, spin = R.Place(base, "Robber", base.Swap)
	t.check(spin > 30 and spin < 150, "a troca é no meio do giro")
	-- da porta para dentro a câmera passa pelo vão (a parede da frente fica de 19 a 21 atrás dele; o vão tem 16 de largura e 12 de altura) e não sai da loja
	for i = 0, 310 do
		local p = R.Camera(base, i / 100)
		t.check(p[3] > 8 and p[2] < 15, "nem no balcão nem no teto em " .. i / 100)
		if p[3] < 23 then
			t.check(math.abs(p[1]) < 7 and p[2] > 1 and p[2] < 11, "passa pelo vão em " .. i / 100)
		end
	end
	t.eq(R.Land(base.Time, base.Time, base.Land), 1, "no fim, é toda do jogo")
	t.eq(R.Land(base.Time - base.Land, base.Time, base.Land), 0)
	t.eq(R.Land(0, base.Time, base.Land), 0)
	-- a troca dos bonecos: a nuvem começa junto e some antes do fim
	local smoke = base.Smoke[1]
	t.check(smoke.From == base.Swap and smoke.To + smoke.Life <= base.Time, "a nuvem da troca")
	t.check(O.Cover > 0 and O.Cover < smoke.Life * 0.4, "ele troca com a nuvem ainda abrindo")
	-- a luz volta à hora do jogo aos poucos, sem pressa e sem deixar a noite da cena para trás
	t.check(O.Ease >= 1.5 and O.Ease <= 4, "a luz volta em " .. O.Ease)

	-- em pé, a lente abre para o quadro não virar uma fresta; deitado, é a do Config
	t.eq(R.Fov(55, PC), 55)
	t.eq(R.Fov(55, 0), 55)
	t.check(R.Fov(55, PHONE) > 75 and R.Fov(55, PHONE) <= 95, "celular em pé: " .. R.Fov(55, PHONE))
	t.check(R.Fov(55, 0.75) >= 55 and R.Fov(55, 0.75) < R.Fov(55, 0.5), "tablet em pé")

	-- quem importa cabe na largura: em pé a câmera vira até ele, deitada fica onde está
	local at, to = { 0, 5, 40 }, { 0, 9, 0 }
	local wide = R.Aim(at, to, { -5, 24 }, 58, PC)
	t.check(math.abs(wide[1]) < 1e-9 and math.abs(wide[3]) < 1e-9 and wide[2] == 9, "deitada, não vira")
	for _, star in { { -5, 24 }, { 5, 24 }, { 1, 24 } } do
		local lens = R.Fov(58, PHONE)
		local tall = R.Aim(at, to, star, lens, PHONE)
		local fx, fz = tall[1] - at[1], tall[3] - at[3]
		local sx, sz = star[1] - at[1], star[2] - at[3]
		local side = math.abs((fx * sz - fz * sx) / (fx * sx + fz * sz)) / (math.tan(math.rad(lens / 2)) * PHONE)
		t.check(side < 0.73, "em pé, quem importa a " .. side .. " do meio")
	end

	-- quem anda: passa pelos pontos, olha para onde vai, e parado continua virado para onde ia
	local path = { { 0, 0, 0, 0 }, { 1, 10, 0, 0 }, { 2, 10, 0, 0 }, { 3, 10, 0, -10 } }
	local where, yaw, speed = R.Walk(path, 0.5)
	t.check(where[1] > 4 and where[1] < 8 and speed > 5, "no meio do caminho")
	near(yaw, -90, 1e-6, "para +X: o boneco (que olha para -Z) gira -90")
	where, yaw, speed = R.Walk(path, 1.5)
	t.check(where[1] == 10 and speed == 0 and math.abs(yaw + 90) < 1e-6, "parado continua virado para onde ia")
	where, yaw = R.Walk(path, 2.5)
	t.check(where[3] < -2 and where[3] > -8 and math.abs(yaw) < 1e-6, "para -Z")
	where, _, speed = R.Walk(path, 9)
	t.check(where[3] == -10 and speed == 0, "acabou o caminho")
	t.eq(R.Walk(path, -1)[1], 0)
	t.eq(select(2, R.Walk({ { 0, 1, 2, 3 } }, 5, 45)), 45, "um ponto só: o giro pedido")
	t.eq(select(2, R.Walk({ { 0, 0, 0, 0, 10 }, { 1, 5, 0, 0, 90 } }, 1)), 90, "com o giro escrito, é ele")
	t.eq(R.Hop({ { 1, 2, 5 } }, 1.5), 5)
	t.check(R.Hop({ { 1, 2, 5 } }, 1) == 0 and R.Hop({ { 1, 2, 5 } }, 2) == 0 and R.Hop(nil, 1) == 0, "no chão antes e depois")

	-- o elenco e os modelos de cada quadro
	local cast, siren = {}, 0
	for _, shot in O.Shots do
		local names = {}
		for _, prop in shot.Props or {} do
			local key = prop.Id or prop.Model
			t.check(not names[key], "um " .. key .. " só em " .. shot.Id)
			names[key] = prop
			-- quem falta não quebra a cena; o que não é Optional tem de estar no jogo
			t.check(prop.Optional or Config.Models[prop.Model] ~= nil, "o modelo " .. prop.Model .. " está no jogo")
			t.check(prop.Path[1][5] ~= nil, "o giro do " .. key .. " está escrito")
			for _, spin in prop.Spin or {} do
				t.check(#spin[2] == 3 and (spin[3] == "x" or spin[3] == "y" or spin[3] == "z") and spin[4] > 0, "hélice")
			end
		end
		for _, actor in shot.Actors do
			cast[actor.Who], names[actor.Who] = true, actor
			for i, p in actor.Path do
				t.check(i == 1 and p[1] == 0 or i > 1 and p[1] > actor.Path[i - 1][1], "tempos em ordem em " .. shot.Id)
			end
			for _, clip in actor.Clips or {} do
				t.check(BodyClips.Get(clip.Name) ~= nil and clip.Seconds > 0 and clip.T >= 0, "o clipe " .. clip.Name .. " existe")
			end
			-- ninguém passa correndo mais que um jogador com a esteira no máximo (o tombo no bueiro é para baixo: não conta)
			each(shot, function(s)
				local _, _, fast = R.Place(shot, actor.Who, s)
				t.check(fast <= 30, `{actor.Who} a {fast} studs/s em {shot.Id}`)
			end)
		end
		-- a fumaça, as faíscas, as notas, o facho e a luz saem de alguém que está no quadro
		for _, list in { shot.Smoke or {}, shot.Sparks or {}, shot.Cash or {}, if shot.Beam then { shot.Beam } else {} } do
			for _, spec in list do
				t.check(names[spec.Who] ~= nil, `{spec.Who} está em {shot.Id}`)
			end
		end
		t.check(not shot.Light or names[shot.Light] ~= nil, "a luz de " .. shot.Id)
		t.check(shot.Time >= 1, "corte com pelo menos 1 s do outro")
		each(shot, function(s)
			local call = if type(shot.Wail) == "table" then R.Curve(shot.Wail, s, 2) else { shot.Wail or 0, 1 }
			t.check(call[1] >= 0 and call[1] <= 1 and call[2] > 0.8 and call[2] < 1.2, "a sirene nunca passa do volume normal")
			siren += call[1]
		end)
	end
	t.check(siren > 200, "a sirene acompanha a fuga")
	local count = 0
	for who in cast do
		count += 1
		t.check(who == "Robber" or tonumber(string.match(who, "^Cop(%d)$") or "") ~= nil and tonumber(string.sub(who, 4)) <= O.Cops, "ator " .. who)
	end
	t.eq(count, O.Cops + 1, "o ladrão e os policiais")
	t.check(1 / (2 * O.Siren) < 3, "o giroflex pisca menos de 3 vezes por segundo")

	-- a fumaça, as faíscas e as notas cabem nas guardadas, também pela metade; e a metade é um pedaço da inteira (não troca de lugar)
	for _, kind in { "Puffs", "Sparks", "Cash" } do
		local most = 0
		for _, shot in O.Shots do
			each(shot, function(s)
				local all, half = R[kind](shot, s), R[kind](shot, s, true)
				most = math.max(most, #all)
				t.check(#half <= O.Pool[kind] // 2, `{kind} pela metade em {shot.Id}: {#half}`)
				t.check(#half <= #all and (#all < 8 or #half > 0), "metade")
				for _, row in all do
					t.check(row[1] == row[1] and row[2] > -1 and row[2] < 60, "nem enterrada nem voando longe")
				end
				if #half > 0 then
					local found = false
					for _, row in all do
						found = found or (row[1] == half[1][1] and row[3] == half[1][3])
					end
					t.check(found, "a mesma da inteira")
				end
			end)
		end
		t.check(most > 0 and most <= O.Pool[kind], `{kind}: até {most} de uma vez, e há {O.Pool[kind]} guardadas`)
		t.check(most > O.Pool[kind] * 0.6, `{kind}: {O.Pool[kind]} guardadas para usar {most} é demais`)
	end

	-- a tampa do bueiro: fechada quando ele não está nela, nunca embaixo do chão, e no fim fica caída onde o outro quadro a acha
	local lids = 0
	for i, shot in O.Shots do
		if shot.Lid then
			lids += 1
			each(shot, function(s)
				local spot = R.Lid(shot.Lid, s)
				t.check(spot[2] >= shot.Lid.At[2] - 1e-6, "a tampa não entra no chão")
			end)
			local first = O.Shots[i - 1]
			if shot.Join then
				local a, rx, ry, rz = R.Lid(first.Lid, first.Time)
				local b, sx, sy, sz = R.Lid(shot.Lid, 0)
				t.check(a[1] == b[1] and a[2] == b[2] and a[3] == b[3] and rx == sx and ry == sy and rz == sz, "a tampa fica onde caiu")
			end
		end
	end
	t.eq(lids, 0, "a cena curta não passa por bueiro nenhum")

	-- a porta e as luzes do alarme são da mesma loja, e o mapa tem a loja
	t.check(Config.Shops.Joalheria ~= nil and O.Shots[2].Shop == "Joalheria" and #O.Shots[2].Lamps >= 2, "sai da joalheria")
	t.check(O.Shots[#O.Shots].Shop == Config.Tutorial.TargetShop and Config.Shops[O.Shots[#O.Shots].Shop] ~= nil, "e entra na loja do primeiro roubo, com a porta aberta")

	---------------------------------------------------------------------
	-- Os policiais: as contas
	---------------------------------------------------------------------
	local PoliceClips = t.require("ReplicatedStorage/Shared/PoliceClips")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local PEOPLE: { [string]: any } = {}
	for _, person in Config.PoliceLook.People do
		PEOPLE[person.Id] = person
	end

	-- duas pessoas da ficha, e nenhuma com o corpo parecido com o da outra
	t.eq(#O.Crew, O.Cops)
	for n, id in O.Crew do
		local a = PEOPLE[id]
		t.check(a ~= nil, id .. " é da ficha dos policiais")
		for m = n + 1, #O.Crew do
			local b = PEOPLE[O.Crew[m]]
			t.check(a ~= b and math.abs(a.Scale[1] - b.Scale[1]) + math.abs(a.Scale[2] - b.Scale[2]) > 0.3, `{id} e {O.Crew[m]} se distinguem de longe`)
		end
	end

	-- quais corpos: cada um no papel dele; o de quem faltou é de outra pessoa que não está na cena; repetir, só sem mais ninguém
	local function crew(want: { string }, have: { any }, count: number): string
		return table.concat(R.Crew(want, have, count), " ")
	end
	t.eq(crew({ "A", "B", "C" }, { "C", "B", "A" }, 3), "3 2 1", "na ordem da cena, não na do mapa")
	t.eq(crew({ "A", "B", "C" }, { "A", "A", "B", "D" }, 3), "1 3 4", "falta o C: vai o D, e não outro A")
	t.eq(crew({ "A", "B", "C" }, { "D", "D", "B" }, 3), "1 3 2", "o B é do B, mesmo com o papel do A vazio")
	t.eq(crew({ "A", "B", "C" }, { "A", "A", "A" }, 3), "1 2 3", "só há um tipo: repete")
	t.eq(crew({ "A", "B", "C" }, { false, false, "B", false }, 3), "1 3 2", "o boneco do Roblox não é ninguém: nunca conta como repetido")
	t.eq(crew({ "A", "B", "C" }, { "C", "B", "A" }, 2), "3 2", "gráficos leves: os dois primeiros")
	t.eq(crew({ "A", "B", "C" }, { "B" }, 3), "1", "e com um corpo só, um policial")
	t.eq(crew({ "A", "B", "C" }, {}, 3), "")

	-- a passada anda com o chão: o clipe avança o que o corpo andou, em qualquer ponto do caminho, e cada um está numa parte dela
	for _, shot in O.Shots do
		local phases = {}
		for _, actor in shot.Actors do
			if actor.Who == "Robber" then
				continue
			end
			local per = 0.15
			for i = 2, math.floor(shot.Time * 20) - 2 do
				local s = i / 20
				local _, _, speed = R.Place(shot, actor.Who, s) -- (a média de 0,07 s antes até 0,07 s depois)
				local step = (R.Beat(shot, actor.Who, s + 0.07, per) - R.Beat(shot, actor.Who, s - 0.07, per)) / 0.14
				near(step, speed * per, 0.1 + 0.08 * speed * per, `{actor.Who} em {shot.Id}, {s} s`)
			end
			t.check(R.Beat(shot, actor.Who, 0, per) >= 1, "já entra correndo, sem a entrada do clipe") -- (o BodyAnim dá o peso cheio)
			table.insert(phases, R.Beat(shot, actor.Who, 0, per) % 1)
		end
		for i, a in phases do
			for j = i + 1, #phases do
				local apart = math.abs(a - phases[j]) % 0.5
				t.check(math.min(apart, 0.5 - apart) > 0.03, "ninguém corre em coro em " .. shot.Id)
			end
		end
	end
	for _, shot in O.Shots do
		if shot.Id == "casca" then
			t.check(R.Beat(shot, "Cop1", 1, 0.2, true) == R.Beat(shot, "Cop1", 2, 0.2, true), "menos movimento: a imagem é parada, sempre no mesmo ponto da passada")
			near(math.abs(R.Beat(shot, "Cop1", 1, 0.2, true) - R.Beat(shot, "Cop2", 1, 0.2, true)), 0.5, 1e-9, "um com a perna direita na frente e o outro com a esquerda")
		end
	end

	-- piscam depressa, um de cada vez, e nunca no corte
	local shut = { 0, 0, 0 }
	for i = 0, 40 * 60 do
		local s, both = i / 60, 0
		for n = 1, 3 do
			if R.Blink("Cop" .. n, s) then
				shut[n] += 1
				both += 1
			end
		end
		t.check(both <= 1, "dois piscando juntos")
		t.check(both == 0 or s > 0.2, "ninguém começa o quadro de olho fechado")
	end
	for n = 1, 3 do
		t.check(shut[n] / (40 * 60) > 0.04 and shut[n] / (40 * 60) < 0.12, "olho aberto quase sempre, e vivo")
	end

	---------------------------------------------------------------------
	-- Os policiais: a cena de verdade
	---------------------------------------------------------------------
	local World = luau.load(t.readFile("avenida/tools/preview/telaabertura.luau"), { debugName = "telaabertura" })()
	local function world(spec: any): any
		local w = World(t.readFile, function(name)
			return t.require("ReplicatedStorage/Shared/" .. name)
		end, spec)
		t.check(w.scene ~= nil, "a cena monta")
		t.eq(#w.warns, 0, w.warns[1])
		return w
	end
	-- os cinco com ID, e a tropa nova como se não tivesse sido enviada: este mundo só monta os de sempre (a cena com os novos é conferida no servidor)
	local SENT = { PolCoxinha = 1, PolLurdinha = 1, PolMagrela = 1, PolNovato = 1, PolBigode = 1 }
	for name in Config.Models do
		if string.sub(name, 1, 4) == "Pol2" then
			SENT[name] = 0
		end
	end
	local NUMBER = {}
	for i, shot in O.Shots do
		NUMBER[shot.Id] = i
	end

	-- o que se vê no rosto: quantos pares de olhos, e a boca
	local function face(model: any): (number, boolean)
		local eyes, mouth = 0, false
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				eyes += if d.Name == "HeadOlho" or d.Name == "Olho" then 1 else 0
				mouth = mouth or d.Name == "HeadBoca" or string.sub(d.Name, 1, 4) == "Boca"
			end
		end
		return eyes, mouth
	end
	local function shown(model: any, label: string): number
		local n = 0
		for _, d in model.Wear:GetChildren() do
			n += if d.Name == label and d.Transparency < 1 then 1 else 0
		end
		return n
	end
	-- bravo, de olho aberto do tamanho certo, e com a arma dele presa na mão
	local function fierce(cop: any, id: string)
		local person, model = PEOPLE[id], cop.model
		t.check(shown(model, person.Angry[1]) == 1 and shown(model, person.Calm[1]) == 0, id .. " bravo, sem a sobrancelha calma")
		for _, label in person.Wink do
			t.eq(shown(model, label), 0, `{id}: o olho fechado ({label}) escondido`)
		end
		local eyes, mouth = face(model)
		t.check(eyes == 1 and mouth, id .. " tem olhos e boca")
		local armed = 0
		for _, d in model.Wear:GetChildren() do
			near(d.Size.Y, 0.2 * select(2, PedRig.Scale(person, (PedRig.Limb(d.Name)))), 1e-3, `{id}: a altura de {d.Name}`)
			if string.sub(d.Name, 1, 5) == "HandR" and d.Transparency < 1 then
				armed += 1
				t.eq(d.LookWeld.Part0, model.RightHand, "a arma vai com a mão")
			end
		end
		t.check(armed >= 2, id .. " com a arma e os dedos em volta dela")
	end
	-- o ponto mais baixo das solas, do chão: os quatro cantos dos pés, pelas juntas de verdade
	local function soles(w: any, cop: any, person: any): { any }
		local at, out = w.where(cop.model), {}
		for _, side in { "Left", "Right" } do
			local foot = cop.model[side .. "Foot"]
			for _, z in { -0.6, 0.35 } do
				local x, y, deep = PedRig.Place(Config.PoliceLook, person, side .. "Foot", { if side == "Left" then -0.39 else 0.39, 0, z })
				table.insert(out, (at[foot] * foot.CFrame:Inverse() * roblox.CFrame.new(x, y, deep)).Position)
			end
		end
		return out
	end

	-- 1. o de todo dia: o servidor já deixou os dois prontos
	local w = world({ avatar = true, ids = table.clone(SENT) })
	t.check(w.took < 1, "não espera por quem já está lá")
	t.eq(#w.rs.PoliceBodies:GetChildren(), O.Cops, "o servidor só monta os da cena")
	local seen: { [string]: boolean } = {}
	for n, id in O.Crew do
		local cop, person = w.scene.Actors["Cop" .. n], PEOPLE[id]
		t.eq(cop.own and cop.own.run, "Pol" .. id .. "Run", "cada um no papel dele, com a corrida dele")
		t.check(not w.clips[cop.own.run].Make, "as contas da corrida ficam prontas antes da cena")
		t.check(cop.run ~= nil and cop.idle ~= nil, "a do Roblox continua por baixo")
		near(cop.lift, Config.PoliceLook.Rig.Root * person.Scale[1], 1e-3, id .. ": parado, a sola fica no chão")
		t.check(next(cop.model:GetAttributes()) == "HipHeight", "nada do jogo vai junto na cópia")
		fierce(cop, id)
		seen[id] = true
	end
	for _, body in w.rs.PoliceBodies:GetChildren() do
		t.check(seen[body:GetAttribute("Person")] and body.Parent == w.rs.PoliceBodies, "a cena usa cópias: o corpo pronto fica onde estava")
	end
	-- em cada quadro: o pé não afunda, encosta no chão a cada passo e fica parado nele enquanto o corpo passa por cima; o olho pisca e abre de novo; e ninguém
	-- atravessa ninguém (a mão, o braço, a cabeça, o tronco e o que cada um segura, como bolas em volta do meio de cada peça)
	local ROUND: { { any } } = { { "^Hand[LR]", 0.5 }, { "Hand$", 0.38 }, { "Arm$", 0.38 }, { "^Head$", 0.95 }, { "UpperTorso", 1.05 }, { "LowerTorso", 0.9 }, { "Foot$", 0.55 } }
	local function bulk(name: string): number?
		for _, row in ROUND do
			if string.find(name, row[1]) then
				return row[2]
			end
		end
		return nil
	end
	local function apart(a: any, b: any): (number, string)
		local least, what = math.huge, ""
		for p, at in w.where(a.model) do
			local mine = bulk(p.Name)
			for q, spot in if mine then w.where(b.model) else {} do
				local his = bulk(q.Name)
				local gap = if his then (at.Position - spot.Position).Magnitude - mine :: number - his else math.huge
				if gap < least then
					least, what = gap, `{p.Name} e {q.Name}`
				end
			end
		end
		return least, what
	end
	for index, shot in O.Shots do
		local stat: { [string]: any } = {}
		local dt = 1 / 60
		w.play(index, function(s)
			for n = 1, if math.floor(s * 60) % 4 == 0 then #O.Crew else 0 do
				for m = n + 1, #O.Crew do
					local a, b = w.scene.Actors["Cop" .. n], w.scene.Actors["Cop" .. m]
					if a.root.CFrame.Position.Y < 1000 and b.root.CFrame.Position.Y < 1000 then
						local gap, what = apart(a, b)
						t.check(gap > 0.3, `{O.Crew[n]} e {O.Crew[m]} se atravessam em {shot.Id}, {s} s: {what}, {gap}`)
					end
				end
			end
			for n, id in O.Crew do
				local who = "Cop" .. n
				local cop = w.scene.Actors[who]
				local at, _, speed = R.Place(shot, who, s)
				if not at then
					t.check(cop.root.CFrame.Position.Y > 1000, who .. " não está neste quadro: espera longe")
					continue
				end
				local row = stat[id] or { low = {}, ran = 0, grip = 0, blinks = 0, was = nil }
				stat[id] = row
				local feet, low, still = soles(w, cop, PEOPLE[id]), math.huge, false
				for k, p in feet do
					local high = p.Y - at[2]
					low = math.min(low, high)
					local before = row.was and row.was[k]
					if before and high < 0.1 and speed > 8 then
						still = still or math.sqrt((p.X - before.X) ^ 2 + (p.Z - before.Z) ^ 2) / dt < 0.3 * speed
					end
				end
				row.was = feet
				t.check(low > -0.1, `{id} afunda {-low} em {shot.Id}, {s} s`)
				t.check(low < 0.7 * PEOPLE[id].Scale[1], `{id} voa a {low} em {shot.Id}, {s} s`)
				table.insert(row.low, low)
				if speed > 8 then
					row.ran += 1
					row.grip += if still then 1 else 0
					t.check(cop.own.halt ~= nil and cop.run.On, id .. " corre com a corrida dele por cima da do Roblox")
				end
				local eye = cop.model.Wear.HeadOlho.Size.Y / (0.2 * select(2, PedRig.Scale(PEOPLE[id], "Head")))
				t.check(math.abs(eye - 1) < 1e-3 or math.abs(eye - 0.12) < 1e-3, "o olho está aberto ou fechado")
				row.blinks += if eye < 0.5 then 1 else 0
			end
		end, dt)
		for id, row in stat do
			table.sort(row.low)
			t.check(row.low[1 + #row.low // 4] < 0.06, `{id} encosta no chão em {shot.Id} ({row.low[1 + #row.low // 4]})`)
			t.check(row.ran == 0 or row.grip / row.ran > 0.25, `{id} patina em {shot.Id}: o pé só para no chão em {row.grip} de {row.ran} quadros`)
			t.check(row.blinks > 0 and row.blinks < 0.15 * #row.low, `{id} pisca em {shot.Id}`)
		end
		t.check(shot.Id ~= "casca" or stat[O.Crew[1]] ~= nil and stat[O.Crew[2]] ~= nil, "os dois atrás dele")
	end
	w.scene.Clear()

	-- 2. gráficos leves: um a menos, o primeiro
	w = world({ avatar = true, low = true, ids = table.clone(SENT) })
	t.check(w.scene.Actors.Cop1.own.run == "PolCoxinhaRun" and w.scene.Actors.Cop2 == nil, "um só")

	-- 3. menos movimento: cada quadro é uma imagem, de pernas abertas e olho aberto
	w = world({ avatar = true, still = true, ids = table.clone(SENT) })
	local frozen: { [string]: any } = {}
	w.play(NUMBER.casca, function(s)
		for n, id in O.Crew do
			local cop = w.scene.Actors["Cop" .. n]
			local feet = soles(w, cop, PEOPLE[id])
			if s > 0.3 then
				t.check(not frozen[id] or (feet[1] - frozen[id]).Magnitude < 1e-3, id .. " fica parado na imagem")
				frozen[id] = feet[1]
				t.check(math.abs(feet[1].X - feet[3].X) > 0.8 * PEOPLE[id].Scale[1] or math.abs(feet[1].Z - feet[3].Z) > 0.8 * PEOPLE[id].Scale[1], id .. " no meio da passada")
			end
			t.check(not cop.shut, "ninguém sai na imagem de olho fechado")
		end
	end)

	-- 4. sem os corpos prontos (só os da rua, do jeito que estiverem): a cara volta para o lugar, e as pessoas são diferentes
	local function messy(model: any)
		for _, d in model.Wear:GetChildren() do
			local label = d.Name
			if label == "HeadBrava" then
				d.Transparency = 1
			elseif label == "HeadSobra" or label == "HeadPisca" or label == "HeadPiscaRisco" then
				d.Transparency = 0
			elseif label == "HeadOlho" or label == "HeadPupila" or label == "HeadBoca" then
				d:SetAttribute("Tall", d.Size.Y)
				d.Size = roblox.Vector3.new(d.Size.X, d.Size.Y * (if label == "HeadBoca" then 2.2 else 0.12), d.Size.Z)
			end
		end
	end
	local none = {}
	for name in SENT do
		none[name] = 0
	end
	w = world({ avatar = true, ids = none, police = function(me)
		me.officer("Novato", messy)
		me.officer("Novato", messy)
		me.officer("Magrela", messy)
		me.officer("Novato", messy)
		me.officer("Bigode", messy)
	end })
	t.check(w.rs:FindFirstChild("PoliceBodies") == nil, "sem ID, o servidor não monta os da cena")
	local cast: { string } = {}
	for n = 1, O.Cops do
		local cop = w.scene.Actors["Cop" .. n]
		cast[n] = string.match(cop.own.run, "^Pol(%a+)Run$") :: string
		fierce(cop, cast[n])
		near(cop.lift, 3 * PEOPLE[cast[n]].Scale[1], 1e-3, "o pé no chão do da rua")
		t.check(not w.clips[cop.own.run].Make, "as contas de quem não era do elenco também ficam prontas")
	end
	t.eq(table.concat(cast, " "), "Novato Magrela", "os dois não são a mesma pessoa")
	t.eq(#w.space.Police:GetChildren(), 5, "a rua continua com os dela")

	-- 5. o R15 de sempre (enquanto os modelos não vão para o Roblox): como era
	w = world({ avatar = true, ids = none, police = function(me)
		for _ = 1, 4 do
			me.officer(nil)
		end
	end })
	for n = 1, O.Cops do
		local cop = w.scene.Actors["Cop" .. n]
		t.check(cop.own == nil and cop.run ~= nil and cop.model:FindFirstChild("Uniform") ~= nil, "a farda e a corrida do Roblox")
	end
	w.play(NUMBER.casca)
	t.check(w.scene.Actors.Cop1.run.On and w.scene.Actors.Cop1.run.Speed >= 0.8, "corre")

	-- 6. as contas não ficaram prontas a tempo: a cena não espera por elas nem engasga, e corre com a do Roblox
	w = world({ avatar = true, raw = true, ids = table.clone(SENT) })
	t.check(w.took <= O.Prepare + 0.1, "no prazo")
	w.play(NUMBER.casca, function()
		for n = 1, O.Cops do
			t.check(w.scene.Actors["Cop" .. n].own.halt == nil and w.scene.Actors["Cop" .. n].run.On, "a do Roblox, inteira")
		end
	end)
	t.check(w.clips.PolCoxinhaRun.Make ~= nil, "nenhuma conta no meio da cena")

	-- 7. num servidor que acabou de nascer: espera um pouco pelos corpos, e se eles não vierem segue com a reserva, no prazo
	w = world({ avatar = true, late = 1.5, ids = table.clone(SENT) })
	t.check(w.took > 1.4 and w.took < 2, "esperou por eles: " .. w.took)
	t.eq(w.scene.Actors.Cop2.own.run, "PolLurdinhaRun", "a polícia de verdade")
	w = world({ avatar = true, late = 1.5, ids = table.clone(SENT), police = function(me)
		for _ = 1, 3 do
			me.officer(nil)
		end
	end })
	t.check(w.took < 1, "com polícia na rua, não espera")
	w = world({ avatar = true, late = 60, ids = table.clone(SENT) })
	t.check(w.took > 2.5 and w.took <= O.Prepare + 0.1 and w.scene.Actors.Cop1 == nil, "eles não vieram, nem o povo da rua: a cena sai no prazo, sem polícia")
	t.check(not w.clips.PolCoxinhaRun.Make and not w.clips.PolLurdinhaRun.Make, "as contas não esperam os corpos chegarem")

	---------------------------------------------------------------------
	-- A reserva: um corpo do povo da rua, sem a tralha dele, e com rosto
	---------------------------------------------------------------------
	local function bare(model: any, who: string) -- com olhos e boca, sem chapéu, bolsa, cabelo...
		local eyes, mouth = face(model)
		t.check(eyes == 1, `{who}: {eyes} pares de olhos`)
		t.check(mouth, who .. " tem boca")
		for _, d in model.Wear:GetChildren() do
			t.check(string.sub(d.Name, 1, 4) == "Head", `{who} ficou com {d.Name}`)
			for _, thing in { "Cabelo", "Chapeu", "Bone", "Capacete", "Fone", "Oculos", "Coque", "Lenco" } do
				t.check(not string.find(d.Name, thing), `{who} ficou com {d.Name}`)
			end
		end
	end
	local function robber(actor: any, street: any) -- no boneco redondo a máscara é um anel, e os olhos são os dele, por cima dela
		bare(actor.model, "o ladrão")
		local ring = actor.model.Mascara:GetChildren()
		t.check(#ring == 1 and ring[1].Shape == roblox.Enum.PartType.Cylinder, "só a faixa, redonda")
		for _, name in { "Olho", "Pupila" } do
			local eye = actor.model:FindFirstChild(name)
			for _, body in if eye then street:GetChildren() else {} do
				if body:FindFirstChild(name) and body.Head.Color == actor.model.Head.Color then
					local out = body[name].LookWeld.C0.Position.Z - eye.LookWeld.C0.Position.Z
					near(out, 0.045 * actor.head.Size.Z, 1e-4, "os olhos rasos saltam por cima do anel, só na cópia")
				end
			end
		end
		t.check(actor.model:FindFirstChild("Saco") ~= nil and actor.run ~= nil, "com o saco, e corre")
	end
	w = world({ avatar = false, ids = none })
	robber(w.scene.Actors.Robber, w.rs.PedestrianBodies)
	local skins: { [string]: boolean } = {}
	for n = 1, O.Cops do
		local cop = w.scene.Actors["Cop" .. n]
		bare(cop.model, "Cop" .. n)
		t.check(cop.own == nil and cop.run ~= nil, "corre com a do Roblox")
		t.eq(tostring(cop.model.UpperTorso.Color), tostring(roblox.Color3.fromRGB(46, 99, 200)), "de farda azul")
		t.check(cop.model.Quepe ~= nil and cop.model.Quepe:FindFirstChildWhichIsA("BasePart").Weld.Part0 == cop.model.Head, "de quepe")
		skins[tostring(cop.model.Head.Color) .. cop.lift] = true
	end
	local faces = 0
	for _ in skins do
		faces += 1
	end
	t.check(faces == O.Cops, "pessoas diferentes na reserva também")
	w.play(NUMBER.casca)
	t.eq(#w.warns, 0, w.warns[1])
	-- quem quer que sobre na rua dá um policial e um ladrão com rosto: um servidor com uma pessoa só de cada vez
	for _, person in Config.PedestrianLook.People do
		w = world({ avatar = false, ids = none, models = { Config.PedestrianLook.Body, person.Model } })
		t.eq(#w.rs.PedestrianBodies:GetChildren(), 1, person.Id)
		robber(w.scene.Actors.Robber, w.rs.PedestrianBodies)
		bare(w.scene.Actors.Cop1.model, person.Id)
		t.check(w.scene.Actors.Cop2 ~= nil, "e repete quem há")
		t.eq(#w.rs.PedestrianBodies:GetChildren()[1].Wear:GetChildren() > 0, true, "o da rua não perde nada")
	end
	-- com o avatar de quem joga, a máscara é a de sempre: a faixa e os olhos brancos
	w = world({ avatar = true })
	t.eq(#w.scene.Actors.Robber.model.Mascara:GetChildren(), 5)
end
