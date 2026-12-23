-- A cena de abertura de quem entra pela primeira vez (Shared/OpeningRules e Config.Opening)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/OpeningRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local O = Config.Opening
	local TC = Config.Cutscenes.Title

	-- só para quem nunca jogou, e só com o save carregado (sem o Tutorial ainda, não dá para saber)
	t.check(R.Wants(true, 0), "primeira vez")
	t.check(not R.Wants(true, 1) and not R.Wants(true, 6), "quem já jogou vê o título curto")
	t.check(not R.Wants(false, 0) and not R.Wants(nil, 0) and not R.Wants(true, nil) and not R.Wants(true, "0"), "sem saber, não toca")

	-- no máximo 12 s; e o jogador nunca fica preso: a espera, a cena e o título depois dela somam menos de 30 s
	local total = R.Total(O.Shots)
	t.check(total > 8 and total <= 12, "a cena dura " .. total)
	t.check(TC.LoadWait + O.Prepare + total + O.TitleStay <= 30, "do começo do título até o jogo, sem tocar em nada")
	t.check(O.TitleStay >= 6, "dá tempo de ver o JOGAR")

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
	t.eq(table.concat(order, " "), "loja coroa rua casca rico")
	t.eq(R.At(O.Shots, total), nil, "no fim, acabou")
	t.eq(R.At(O.Shots, -1), 1, "antes do começo é o primeiro")

	-- a história inteira em três palavras: a mesma frase do título
	local verbs = {}
	for _, shot in O.Shots do
		if shot.Verb and verbs[#verbs] ~= shot.Verb then
			table.insert(verbs, shot.Verb)
		end
	end
	t.eq(table.concat(verbs, " "), "OPENING_ROB OPENING_RUN OPENING_RICH")
	for _, key in verbs do
		t.check(Strings.pt[key] and Strings.en[key], key .. " nos dois idiomas")
		t.check(utf8.len(Strings.pt[key]) <= 12 and utf8.len(Strings.en[key]) <= 12, "palavra curta")
	end

	-- a câmera: começa e acaba nos pontos do Config, e com "menos movimento" fica parada no meio
	for _, shot in O.Shots do
		local pos, look = R.Camera(shot, 0, false)
		local pos1, look1 = R.Camera(shot, 1, false)
		for k = 1, 3 do
			t.check(math.abs(pos[k] - shot.Camera.From.Pos[k]) < 1e-6 and math.abs(look1[k] - shot.Camera.To.Look[k]) < 1e-6, shot.Id)
			t.check(math.abs(pos1[k] - shot.Camera.To.Pos[k]) < 1e-6 and math.abs(look[k] - shot.Camera.From.Look[k]) < 1e-6, shot.Id)
		end
		local a, b = R.Camera(shot, 0, true), R.Camera(shot, 1, true)
		t.check(a[1] == b[1] and a[2] == b[2] and a[3] == b[3], "parada: " .. shot.Id)
	end
	-- em pé, a lente abre para o quadro não virar uma fresta; deitado, é a do Config
	t.eq(R.Fov(55, 1280 / 720), 55)
	t.eq(R.Fov(55, 0), 55)
	t.check(R.Fov(55, 390 / 844) > 75 and R.Fov(55, 390 / 844) <= 95, "celular em pé: " .. R.Fov(55, 390 / 844))
	t.check(R.Fov(55, 0.75) >= 55 and R.Fov(55, 0.75) < R.Fov(55, 0.5), "tablet em pé")

	-- quem importa cabe na largura: em pé a câmera vira até ele, deitada fica onde está
	local at, to = { 0, 5, 40 }, { 0, 9, 0 }
	local wide = R.Aim(at, to, { -5, 24 }, 58, 1280 / 720)
	t.check(math.abs(wide[1]) < 1e-9 and math.abs(wide[3]) < 1e-9 and wide[2] == 9, "deitada, não vira")
	for _, star in { { -5, 24 }, { 5, 24 }, { 1, 24 } } do
		local fov = R.Fov(58, 390 / 844)
		local tall = R.Aim(at, to, star, fov, 390 / 844)
		local fx, fz = tall[1] - at[1], tall[3] - at[3]
		local sx, sz = star[1] - at[1], star[2] - at[3]
		local side = math.abs((fx * sz - fz * sx) / (fx * sx + fz * sz)) / (math.tan(math.rad(fov / 2)) * 390 / 844)
		t.check(side < 0.73, "em pé, quem importa a " .. side .. " do meio")
	end
	for _, shot in O.Shots do
		if shot.Star then
			local last = shot.Actors[1].Path[#shot.Actors[1].Path]
			t.check(shot.Star[1] == last[2] and shot.Star[2] == last[4], "a câmera de " .. shot.Id .. " guarda onde o ator para")
		end
	end

	-- os atores: o caminho no tempo, virados para onde vão, e a corrida na velocidade do passo
	local path = { { 0, 0, 0, 0 }, { 1, 10, 0, 0 }, { 2, 10, 0, 0 }, { 3, 10, 0, -10 } }
	local pos, yaw, speed = R.Walk(path, 0.5)
	t.check(pos[1] == 5 and speed == 10 and math.abs(yaw + 90) < 1e-6, "para +X: o boneco (que olha para -Z) gira -90")
	pos, yaw, speed = R.Walk(path, 1.5)
	t.check(pos[1] == 10 and speed == 0 and math.abs(yaw + 90) < 1e-6, "parado continua virado para onde ia")
	pos, yaw, speed = R.Walk(path, 2.5)
	t.check(pos[3] == -5 and math.abs(yaw) < 1e-6 and speed == 10, "para -Z")
	pos, _, speed = R.Walk(path, 9)
	t.check(pos[3] == -10 and speed == 0, "acabou o caminho")
	t.eq(R.Walk(path, -1)[1], 0)
	t.eq(select(2, R.Walk({ { 0, 1, 2, 3 } }, 5, 45)), 45, "um ponto só: o giro pedido")

	local cast = {}
	for _, shot in O.Shots do
		t.check(shot.Still >= 0 and shot.Still <= shot.Time, "o instante parado de " .. shot.Id)
		for _, actor in shot.Actors do
			cast[actor.Who] = true
			t.check(O.Cast[actor.Who] ~= nil, "ator " .. actor.Who)
			local last = -1
			for _, p in actor.Path do
				t.check(p[1] > last or (last == -1 and p[1] == 0), "tempos em ordem em " .. shot.Id)
				last = p[1]
			end
			for _, clip in actor.Clips or {} do
				t.check(t.require("ReplicatedStorage/Shared/BodyClips").Get(clip.Name) ~= nil, "o clipe " .. clip.Name .. " existe")
			end
			-- ninguém passa correndo mais que um jogador com a esteira no máximo
			for i = 1, #actor.Path - 1 do
				local _, _, s = R.Walk(actor.Path, (actor.Path[i][1] + actor.Path[i + 1][1]) / 2)
				t.check(s <= 30, `{actor.Who} a {s} studs/s em {shot.Id}`)
			end
		end
		for _, prop in shot.Props or {} do
			t.check(Config.Models[prop.Model] ~= nil, "o modelo " .. prop.Model .. " está no jogo")
		end
	end
	t.check(cast.Robber and cast.Cop1 and cast.Cop2 and cast.Cop3, "o ladrão e três policiais")

	-- a casa cresce até a mansão, e a última fica um tempo na tela
	local rich = O.Shots[#O.Shots]
	local step, age = R.Step(rich.Houses, 0)
	t.eq(step, 1)
	step, age = R.Step(rich.Houses, rich.Time)
	t.check(step == #rich.Houses and age >= 0.7, "a mansão aparece por " .. age)
	for i, h in rich.Houses do
		t.eq(h.Model, "Casa" .. i)
	end
	t.eq(R.Pop(0), 0)
	t.eq(R.Pop(9), 1)
	t.check(R.Pop(0.18) > 1, "passa do tamanho e volta")

	-- o dinheiro sobe sem voltar e para num número redondo
	local before = -1
	for i = 0, 100 do
		local v = R.Money(i / 100, rich.Money)
		t.check(v >= before and v == math.floor(v), "inteiro e sem voltar")
		before = v
	end
	t.eq(R.Money(0, rich.Money), 0)
	t.eq(R.Money(1, rich.Money), rich.Money)
	t.eq(R.Money(7, rich.Money), rich.Money)

	-- a chuva de notas: sempre dentro da área, e a mesma nota no mesmo lugar a cada vez
	for i = 1, O.Notes.Count do
		for s = 0, 30 do
			local x, y, z, spin = R.Note(i, s / 10, O.Notes)
			t.check(math.abs(x) <= O.Notes.Wide / 2 and math.abs(z) <= O.Notes.Deep / 2 and y >= 0 and y <= O.Notes.High, "nota " .. i)
			t.eq((R.Note(i, s / 10, O.Notes)), x)
			t.check(spin == spin, "giro")
		end
	end

	-- a coroa sai do pedestal e entra no saco em cima da mão
	local a = R.Arc({ 0, 0, 0 }, { 4, 0, 0 }, 3, 0.5)
	t.check(a[1] == 2 and a[2] == 3, "arco no meio")
	t.eq(R.Arc({ 0, 0, 0 }, { 4, 2, 0 }, 3, 1)[2], 2)
	t.eq(R.Arc({ 0, 0, 0 }, { 4, 2, 0 }, 3, -1)[1], 0)
end
