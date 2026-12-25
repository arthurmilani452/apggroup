-- A cena de abertura de quem entra pela primeira vez (Shared/OpeningRules e Config.Opening): a fuga da polícia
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

	-- até 17 s, com o voo pelo letreiro; e ninguém fica preso: nem se ela parar no fim e a pessoa não tocar em nada
	local total = R.Total(O.Shots)
	t.check(total >= 14 and total <= 17 + 1e-6, "a cena dura " .. total)
	t.check(TC.LoadWait + O.Prepare + total + O.TitleStay <= 33 + 1e-6, "do começo do título até o jogo, sem tocar em nada")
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
	-- o aviso de criar o boneco sai no primeiro quadro na base, antes do prazo em que o servidor cria sozinho (2 = a tela de carregamento saindo)
	local spawn = R.Start(O.Shots, "bueiro")
	t.check(TC.LoadWait + O.Prepare + 2 + spawn < Config.Plots.TitleTimeout, "o boneco só nasce na base")
	t.check(total - spawn >= 5, "e a cena ainda dá uns segundos para ele chegar")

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
	t.eq(table.concat(order, " "), "letreiro saida fuga casca helicoptero bueiro base")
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
			t.eq(shot.Id, "base")
			local from, to = shot.Caption[1], shot.Caption[2]
			t.check(from >= 0.4 and to - from >= 1.6 and to + O.Caption.Fade <= shot.Time + 1e-6, "a legenda entra e sai dentro do quadro")
		end
		t.check(shot.Verb == nil and shot.Logo == nil, "nada escrito por cima de " .. shot.Id)
	end
	t.eq(captions, 1)
	for _, lang in { "pt", "en" } do
		local text = Strings[lang].OPENING_BASE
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

	-- o fim é a câmera do jogo: a do Roblox atrás de quem nasceu no Spawn do terreno, olhando a rua (o Plots.TeleportHome vira quem é novo)
	local base = O.Shots[#O.Shots]
	local rise, back = O.Eye.Back * math.sin(math.rad(O.Eye.Tilt)), O.Eye.Back * math.cos(math.rad(O.Eye.Tilt))
	local pos, look, fov = R.Camera(base, base.Time)
	local head = 3.1 + O.Eye.Up -- o meio do boneco padrão fica a 3,1 do chão
	near(pos[2], head + rise, 0.3, "altura")
	near(pos[3], 24 - back, 0.3, "distância")
	t.check(pos[1] == 0 and look[1] == 0 and fov == 70, "atrás dele, com a lente do jogo")
	near((pos[2] - look[2]) / (look[3] - pos[3]), math.tan(math.rad(O.Eye.Tilt)), 0.02, "a mesma inclinação")
	-- e ela chega lá dando a volta em volta dele, sem passar por cima da cabeça nem entrar no chão, e sem dar um tranco
	local star, yaw = { 0, 24 }, nil
	for i = 0, 125 do
		local at = 1.85 + i / 100
		local p, l = R.Camera(base, at)
		t.check(math.sqrt((p[1] - star[1]) ^ 2 + (p[3] - star[2]) ^ 2) > 9 and p[2] > 6, "perto demais dele em " .. at)
		local now = math.deg(math.atan2(l[1] - p[1], l[3] - p[3]))
		if yaw then
			t.check(math.abs((now - yaw + 180) % 360 - 180) < 3.6, "a câmera gira rápido demais em " .. at)
		end
		yaw = now
	end
	-- ele comemora virado para a rua e a troca é no meio de uma volta inteira, que acaba no mesmo lado: o boneco de verdade nasce virado para lá
	for _, at in { base.Swap - 0.22, base.Time } do
		local _, turned = R.Place(base, "Robber", at)
		near(turned % 360, 180, 1, "virado para a rua")
	end
	local _, spin = R.Place(base, "Robber", base.Swap)
	t.check(math.abs(spin - 180) > 90, "a troca é no meio do giro")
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
	t.check(siren > 300, "a sirene acompanha a fuga")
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
	t.eq(lids, 3)

	-- a porta e as luzes do alarme são da mesma loja, e o mapa tem a loja
	t.check(Config.Shops.Joalheria ~= nil and O.Shots[2].Shop == "Joalheria" and #O.Shots[2].Lamps >= 2, "sai da joalheria")
end
