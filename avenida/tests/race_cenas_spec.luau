-- As cenas da corrida (Shared/RaceCut e Shared/RaceClips, com os números do Config.FX.Race): o tempo de cada parte, a câmera e quem anda nelas
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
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
end
