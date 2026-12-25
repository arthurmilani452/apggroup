-- As cenas da corrida (Shared/RaceCut e Shared/RaceClips, com os números do Config.FX.Race): o tempo de cada parte, a câmera e quem anda nelas
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/RaceRules")
	local Cut = t.require("ReplicatedStorage/Shared/RaceCut")
	local Clips = t.require("ReplicatedStorage/Shared/RaceClips")
	local Body = t.require("ReplicatedStorage/Shared/BodyClips")
	local R, F = Config.Race, Config.FX.Race
	local function part(name: string, run: () -> ())
		local ok, err = pcall(run)
		t.check(ok, name .. ": " .. tostring(err))
	end
	local function near(a: number, b: number, tol: number, what: string)
		t.check(math.abs(a - b) <= tol, string.format("%s: esperado %.3f, veio %.3f", what, b, a))
	end

	part("os clipes: juntas que existem, quadros em ordem e dentro do tempo", function()
		local joints = {}
		for _, name in { "Root", "Waist", "Neck", "RightShoulder", "LeftShoulder", "RightElbow", "LeftElbow", "RightWrist", "LeftWrist", "RightHip", "LeftHip", "RightKnee", "LeftKnee", "RightAnkle", "LeftAnkle" } do
			joints[name] = true
		end
		for name, clip in Clips do
			t.check(string.sub(name, 1, 4) == "Race" and Body.Get(name) == nil, name .. " tem nome repetido")
			local last = -1
			for _, key in clip.Keys do
				t.check(key.T > last and key.T <= clip.Length, name .. ": quadro fora de ordem")
				last = key.T
				for joint, v in key.Pose do
					t.check(joints[joint] and (#v == 3 or joint == "Root" and #v == 6), name .. ": " .. joint)
				end
			end
			near(last, clip.Length, 1e-6, name .. " acaba no último quadro")
		end
	end)

	part("a chegada: 1,4 s, com a fita no peito desde o começo, arrebentando antes da metade", function()
		local D = F.Finish
		near(D.Time, 1.4, 1e-6, "o tempo da cena")
		near(Clips.RaceTape.Length, D.Time, 1e-6, "o corpo e a cena acabam juntos")
		t.check(D.Snap > 0.35 and D.Snap < D.Time * 0.45, "o rasgo")
		t.check(D.Time < R.Podium.Wait, "a cena de quem chega por último acaba antes do pódio")
		near(D.Half, 25.25, 1e-6, "a fita vai de uma perna do pórtico à outra")
		near(Cut.Chest(0, D), 0, 1e-6, "começa com o peito na fita")
		local before = -1
		for i = 0, 140 do
			local now = i / 100
			local chest = Cut.Chest(now, D)
			t.check(chest > before, "ele nunca para nem volta")
			before = chest
			local turn, long, fall = Cut.Tape(now, D)
			if now <= D.Snap then
				-- a ponta de cada metade está no peito dele
				near(math.sin(turn) * D.Half * long, chest, 0.02, "a fita acompanha o peito")
				near(math.cos(turn) * long, 1, 0.01, "e chega até o meio")
				t.check(fall < 0 and D.Post - math.sin(fall) * D.Half < 4, "o peito levanta o meio dela, sem passar do peito")
			else
				t.check(long > 0.3 and long < 1.01, "encolhe para a perna dela")
				t.check(math.abs(turn) < 1.2, "não dá a volta na perna")
				t.check(D.Post - math.sin(fall) * D.Half * long > 0, "a ponta não entra no chão")
			end
		end
		local _, long = Cut.Tape(D.Time, D)
		t.check(long < 0.5, "no fim da cena o meio da rua está livre")
	end)

	part("a câmera da chegada: perto do peito, sem encostar nele, e no fim cabe o painel com o tempo", function()
		local D = F.Finish
		local last
		for i = 0, 140 do
			local now = i / 100
			local x, y, z, lx, ly, lz, lens = Cut.Eye(D.Eye, now)
			local body = -Cut.Chest(now, D) + D.Chest
			local away = math.sqrt((x - body) ^ 2 + z ^ 2)
			t.check(x < body and away > 5.5, string.format("a câmera anda na frente dele: %.1f em %.2f", away, now))
			t.check(y > 1.5 and math.abs(z) < 12, "na pista, acima do chão")
			t.check(lens >= 40 and lens <= 65)
			if last then -- nenhum pulo de um quadro para o outro
				t.check(math.sqrt((x - last[1]) ^ 2 + (y - last[2]) ^ 2 + (z - last[3]) ^ 2) < 0.75, "um tranco em " .. now)
			end
			last = { x, y, z, lx, ly, lz, lens }
		end
		-- no último quadro, o alto do painel (22,3) e os pés dele cabem na altura da tela
		local x, y, z, lx, ly, lz, lens = table.unpack(last)
		local flat = math.sqrt((lx - x) ^ 2 + (lz - z) ^ 2)
		local tilt, half = math.atan2(ly - y, flat), math.rad(lens / 2)
		t.check(math.atan2(22.3 - y, -x) < tilt + half, "o painel cabe em cima")
		t.check(math.atan2(0.2 - y, -x - Cut.Chest(D.Time, D)) > tilt - half, "os pés cabem embaixo")
	end)

	part("o confete: sai do rasgo, sobe, abre para os dois lados e não é tudo igual", function()
		local B = F.Finish.Bits
		local left, right, seen = 0, 0, {}
		for i = 1, B.Count do
			local x, y, z, _, _, size = Cut.Bit(i, 0, B)
			t.check(math.abs(x) + math.abs(y) + math.abs(z) < 1e-6 and size == 0, "nasce no rasgo")
			x, y, z = Cut.Bit(i, 0.5, B)
			t.check(y > 0 and x > 0 and math.abs(z) > 1, "sobe, vai com ele e não tapa o rosto")
			left, right = left + (if z < 0 then 1 else 0), right + (if z > 0 then 1 else 0)
			local key = string.format("%.1f %.1f %.1f", x, y, z)
			t.check(not seen[key], "dois confetes no mesmo lugar")
			seen[key] = true
		end
		t.check(left > B.Count * 0.3 and right > B.Count * 0.3, "para os dois lados")
		t.check(B.Count <= 40 and B.Low <= 15, "poucas peças")
	end)

	part("o pódio: enche, põe as três medalhas, do 3º para o 1º, e a cena acaba antes de ele murchar", function()
		local P = F.Podium
		t.check(P.Time < R.Podium.Time and P.Late < P.Medal[1], "a cena cabe no tempo do servidor")
		t.check(P.Medal[3] < P.Medal[2] and P.Medal[2] < P.Medal[1] and P.Medal[3] > P.Up, "a do 1º é a última, com o pódio já cheio")
		t.check(P.Medal[1] + 1.5 < P.Time, "sobra tempo de ver o 1º dançar")
		t.check(P.Medal[2] - P.Medal[3] >= P.Judge.Hop * 2 and P.Medal[1] - P.Medal[2] >= P.Judge.Hop * 2, "a capivara cai antes de pular de novo")
		t.check(Cut.Pop(0, P) < 0.1 and math.abs(Cut.Pop(P.Up, P) - 1) < 1e-6 and math.abs(Cut.Pop(4, P) - 1) < 1e-6, "vazio, cheio e parado")
		local top = 0
		for i = 0, 60 do
			top = math.max(top, Cut.Pop(i / 100, P))
		end
		t.check(top > 1.03 and top < 1.2, "passa um pouco do ponto, como balão")
		for place = 1, 3 do
			local at = P.Medal[place]
			t.check(Cut.Drop(at - P.Drop - 0.01, place, P) == nil, "a medalha não aparece antes")
			near(Cut.Drop(at, place, P) :: number, 0, 1e-6, "na hora dela está no peito")
			near(Cut.Drop(at + 2, place, P) :: number, 0, 1e-6, "e fica")
			local before = 2
			for i = 0, 10 do
				local left = Cut.Drop(at - P.Drop * (1 - i / 10) + 1e-6, place, P) :: number
				t.check(left <= before and left <= 1.001, "só desce")
				before = left
			end
		end
	end)

	part("a capivara do pódio: atrás de quem recebe na hora da medalha, sem atravessar ninguém, e depois do lado", function()
		local P = F.Podium
		for _, who in { { 1, 2, 3 }, { 1 }, { 2 }, { 1, 3 }, {} } do
			local places = {}
			for _, place in who do
				places[place] = true
			end
			local last
			for i = 0, 480 do
				local now = i / 100
				local x, y, z, pose, there = Cut.Judge(now, places, P)
				t.check(x == x and y >= 0 and (pose == "Wait" or pose == "Cheer"), "um lugar de verdade")
				if last then
					t.check(math.abs(x - last[1]) < 0.35 and math.abs(y - last[2]) < 0.65 and math.abs(z - last[3]) < 0.25, string.format("um tranco em %.2f com %d no pódio", now, #who))
				end
				-- em cima do degrau de alguém, ela está sempre atrás dele
				if math.abs(x) < 8.4 then
					t.check(z > 3, "passou por dentro do pódio")
				end
				last = { x, y, z }
				if now > 3.6 then
					t.check(there and math.abs(x - P.Judge.Side[1]) < 1e-6 and y < 1e-6, "no fim está no lugar dela")
				end
			end
			for _, place in who do
				local x, y, z = Cut.Judge(P.Medal[place], places, P)
				near(x, P.Steps[place][1], 0.05, "atrás do lugar " .. place)
				near(y, P.Steps[place][2] + P.Judge.Above, 0.05, "no alto do pulo")
				near(z, P.Judge.Behind, 0.05, "do lado de trás")
			end
		end
		local x, y, _, pose = Cut.Judge(math.huge, { true }, P)
		t.check(x == P.Judge.Side[1] and y < 1e-6 and pose == "Cheer", "com menos movimento ela já está no lugar dela")
	end)

	part("a câmera do pódio: anda macio, fora dos postes, e os três cabem com o nome", function()
		local P = F.Podium
		local last
		for i = 0, P.Time * 100 do
			local now = i / 100
			local x, y, z, lx, ly, lz, lens = Cut.Eye(P.Eye, now)
			t.check(y > 1.5 and z > 13 and z < 21 and math.abs(x) < 7.5, "na beirada da calçada, entre os dois postes")
			if last then
				t.check(math.sqrt((x - last[1]) ^ 2 + (y - last[2]) ^ 2 + (z - last[3]) ^ 2) < 0.2, "um tranco em " .. now)
			end
			last = { x, y, z }
			if now >= P.Medal[3] then
				-- a faixa preta come 11% de cada lado: o alto do nome do 1º e os pés do 3º ficam entre elas
				local flat = math.sqrt((lx - x) ^ 2 + (lz - z) ^ 2)
				local tilt, half = math.atan2(ly - y, flat), math.tan(math.rad(lens / 2)) * (1 - 2 * Config.Cutscenes.BarFrac)
				local far = math.sqrt(x ^ 2 + z ^ 2)
				local up = math.tan(math.atan2(P.Steps[1][2] + 5.1 - y, far) - tilt)
				local down = math.tan(math.atan2(0 - y, math.sqrt((x - 4.68) ^ 2 + z ^ 2)) - tilt)
				t.check(up < half, string.format("a cabeça do 1º saiu por cima em %.2f: %.2f de %.2f", now, up, half))
				t.check(-down < half, string.format("os pés do pódio saíram por baixo em %.2f: %.2f de %.2f", now, -down, half))
			end
		end
	end)

	part("a largada: acaba antes do 3, com todo mundo já no lugar quando a câmera passa", function()
		local B = F.Start
		t.check(B.Time <= R.Line - 0.3, "a câmera já é da pessoa quando o 3 aparece")
		t.check(B.Late < B.Cut and B.Cut + 0.6 <= B.Time, "quem entra atrasado ainda vê alguma coisa, e a volta é macia")
		t.check(B.Hop.At >= B.Van.In and B.Van.Door[1] + B.Van.Door[2] <= B.Hop.At + 0.1, "ninguém sai com a perua andando nem pela porta fechada")
		t.check(B.Hop.At + B.Hop.Each < B.Van.Door[3] and B.Van.Door[3] + B.Van.Door[2] <= B.Van.Out, "a porta fecha depois do último, e a perua sai de porta fechada")
		for n = 1, 12 do
			local low, high = math.huge, -math.huge
			for i = 1, n do
				local _, z = Rules.Spot(i, n)
				low, high = math.min(low, z), math.max(high, z)
			end
			for i = 1, n do
				local X, Z = Rules.Spot(i, n)
				X -= R.From
				t.check(Cut.Hop(B.Hop.At - 0.01, i, n, X, Z, B) == nil, "antes da porta abrir ninguém aparece")
				local ended = B.Hop.At + B.Hop.Each + B.Hop.Time
				local x, y, z, u = Cut.Hop(ended, i, n, X, Z, B)
				near(x :: number, X, 1e-6, "no lugar dele") near(y, 0, 1e-6, "no chão") near(z, Z, 1e-6, "no lugar dele") near(u, 1, 1e-6, "acabou")
				-- cada um está no lugar dele antes de a câmera chegar na frente
				for k = 0, 40 do
					local now = B.Eye.Go + (B.Cut - B.Eye.Go) * k / 40
					local ex, _, ez = Cut.Row(now, low, high, B)
					local hx, hy, _, hu = Cut.Hop(now, i, n, X, Z, B)
					t.check(hy >= 0 and (not hx or hx > ex + 4), "ninguém passa por dentro da câmera")
					if math.abs(ez - Z) < 1 and k > 8 then
						t.check(hu == 1, string.format("a câmera chegou antes do %d de %d", i, n))
					end
				end
			end
			-- e a câmera passa por todos
			local _, _, a = Cut.Row(B.Eye.Go, low, high, B)
			local _, _, b = Cut.Row(B.Cut, low, high, B)
			t.check(a <= low + 1e-6 and b >= high - 1e-6, "de uma ponta à outra da fila")
		end
	end)

	part("a perua: não encosta na fila nem na viatura parada, freia sem tranco e vai embora", function()
		local B = F.Start
		local V = B.Van
		local lastX, lastZ, lastTurn
		for i = 0, math.floor(B.Cut * 200) do
			local now = i / 200
			local x, z, turn, lean, open, roll = Cut.Van(now, B)
			t.check(open >= 0 and open <= 1 and math.abs(lean) <= math.rad(V.Rock) + 1e-6 and roll == roll, "números de verdade")
			-- os quatro cantos dela (7,7 por 15)
			for _, cx in { -3.84, 3.8 } do
				for _, cz in { -7.49, 7.46 } do
					local wx, wz = x + cx * math.cos(turn) + cz * math.sin(turn), z - cx * math.sin(turn) + cz * math.cos(turn)
					t.check(wx > R.Grid.Behind + R.Grid.Back + 1.5, string.format("em %.2f s a perua pisou na fila", now))
					t.check(math.abs(wz) < 24 and not (wz > 15.6 and wx > 33.5), string.format("em %.2f s ela subiu na calçada ou bateu na viatura", now))
				end
			end
			if lastX then
				local step = math.sqrt((x - lastX) ^ 2 + (z - lastZ) ^ 2)
				t.check(step < 0.75 and math.abs(turn - lastTurn) < 0.06, string.format("um salto em %.2f s", now))
			end
			lastX, lastZ, lastTurn = x, z, turn
		end
		local x, z, turn, _, open = Cut.Van(V.In + 0.4, B)
		near(x, V.Stop[1], 1e-6, "parou no lugar") near(z, V.Stop[2], 1e-6, "parou no lugar") near(turn, math.pi, 1e-6, "atravessada") near(open, 1, 1e-6, "com a porta aberta")
		local gx, gy, gz = Cut.Gate(B)
		t.check(gx < V.Stop[1] and gx > V.Stop[1] - 4 and gy > 0.5 and math.abs(gz - V.Stop[2]) < 3, "a porta fica do lado da fila")
		t.check((Cut.Van(B.Cut, B)) > V.Stop[1] + 15, "no corte ela já está longe")
	end)

	part("a câmera da largada: baixa, na frente da fila, sem tranco", function()
		local B = F.Start
		for _, row in { { 0, 0 }, { -4.6, 4.6 }, { -18.4, 18.4 } } do
			local last
			for i = 0, math.floor(B.Cut * 100) do
				local x, y, z, lx, ly, lz, lens = Cut.Row(i / 100, row[1], row[2], B)
				t.check(y > 1.5 and y < 3 and math.abs(z) < 19 and lx > x + 5 and lens > 40 and lens < 60, "baixa, olhando para a fila")
				if last then
					t.check(math.sqrt((x - last[1]) ^ 2 + (z - last[2]) ^ 2) < 0.62 and math.abs(ly - last[3]) < 0.1, "um tranco")
				end
				last = { x, z, ly }
			end
			-- na fila cabem os pés, a cabeça e o nome, entre as faixas pretas
			local x, y, _, lx, ly, _, lens = Cut.Row(2, row[1], row[2], B)
			local far, tilt = R.Grid.Behind - x, math.atan2(ly - y, lx - x)
			local half = math.tan(math.rad(lens / 2)) * (1 - 2 * Config.Cutscenes.BarFrac)
			near(lx, R.Grid.Behind, 0.01, "olha para quem está na fila")
			t.check(math.tan(math.atan2(4.62 + B.Tag.Up + B.Tag.H / 2 - y, far) - tilt) < half * 0.95, "o nome saiu por cima")
			t.check(-math.tan(math.atan2(-y, far) - tilt) < half * 0.95, "os pés saíram por baixo")
		end
	end)
end
