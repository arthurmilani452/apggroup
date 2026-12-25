-- A cadeia em movimento: a cela e o Sargento em peças simples (Shared/JailLook) e as cenas e os desafios desenhados (Shared/JailActs), só com contas.
return function(t)
	local roblox = require("@lune/roblox")
	local serde = require("@lune/serde")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Acts = t.require("ReplicatedStorage/Shared/JailActs")
	local Look = t.require("ReplicatedStorage/Shared/JailLook")
	local Rules = t.require("ReplicatedStorage/Shared/JailRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local J = Config.Jail

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end
	local function good(size)
		return size.X > 0 and size.Y > 0 and size.Z > 0 and math.max(size.X, size.Y, size.Z) < 60
	end

	-- as peças simples: tudo o que o contrato da arte combina também existe em blocos, no lugar combinado ---------------------------
	local LABELS = {
		Cela = { "Parede", "Piso", "Grade", "Barra1", "Barra2", "Barra3", "Ladrilho", "Beliche", "Poster", "Relogio", "Ponteiro", "Corredor", "Luminaria" },
		SargentoBigode = { "Corpo", "Cabeca", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Rabo", "Quepe", "Chave" },
	}
	for name, labels in LABELS do
		local has = {}
		for _, p in Look.Get(name) do
			has[p.Label] = true
		end
		for _, label in labels do
			t.check(has[label], name .. ": tem " .. label)
		end
	end
	for _, name in { "ColherPau", "ColherFerro", "ColherOuro", "ColherDiamante", "Serrote", "VaraAnzol", "ChaveDelegacia", "TampaFlor", "MuroFora" } do
		t.check(#(Look.Get(name) or {}) > 0, name .. " tem peças")
	end
	t.eq(Look.Get("NaoExiste"), nil, "nome que não existe não vira peça")
	t.eq(table.concat(Look.Tile, " "), "3 0 1", "o ladrilho no lugar combinado")
	t.eq(table.concat(Look.Bars[2], " "), "0 6 5.9", "a barra do meio no lugar combinado")
	t.eq(table.concat(Look.Clock, " "), "5.8 6.2 0", "o relógio no lugar combinado")
	for kind, names in Acts.Tool do
		t.check(table.find(J.Kinds, kind) ~= nil and Look.Get(names[1]) ~= nil, kind .. " tem ferramenta")
	end
	t.eq(#Acts.Tool.Dig, #J.Spoons, "uma colher desenhada para cada colher do Config")

	-- os sons: toda batida tem som, e todo som está no jogo -------------------------------------------------------------------
	for scene, beats in Acts.Beats do
		for _, b in beats do
			t.check(Acts.Sounds[b[2]] ~= nil, scene .. ": a batida " .. b[2] .. " tem som")
			t.check(b[1] >= 0 and b[1] <= Acts.Length[scene], scene .. ": a batida " .. b[2] .. " cabe na cena")
		end
	end
	for name, list in Acts.Sounds do
		for _, s in list do
			t.check(Config.Sounds[s[1]] ~= nil, name .. ": o som " .. s[1] .. " existe")
		end
	end

	-- as cenas são curtas: 1,4 s para entrar, até 3 s na fuga, 1,6 s para quem não conseguiu
	t.eq(Acts.Length.Enter, 1.4, "a entrada")
	t.eq(Acts.Length.Fail, 1.6, "quem não conseguiu")
	for _, kind in J.Kinds do
		t.check(Acts.Length["Out" .. kind] <= 3, "a fuga pelo " .. kind .. " cabe em 3 s")
	end

	-- o boneco R15 padrão, o mesmo das fotos
	local file = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json"))
	local joints = {}
	for name, j in file.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	local RIG = { Stand = file.hip + 1, Scale = 1, Joints = joints }

	-- um instante: nada vira NaN, a câmera fica dentro do lugar, o Sargento não afunda no chão, poucas peças soltas; devolve o que está errado
	local most = 0
	local function wrong(s)
		if not finite(s.Camera) or not finite(s.Dog) then
			return "conta quebrada"
		end
		local c = s.Camera.Position
		if math.abs(c.X) > 6.2 or c.Y < 0.3 or c.Y > 9 or c.Z < -20.5 or c.Z > 13 then
			return "câmera fora do lugar: " .. tostring(c)
		end
		if s.Fov < 25 or s.Fov > 100 then
			return "lente estranha: " .. s.Fov
		end
		if s.Dog.Position.Y < -0.01 then
			return "o Sargento afundou no chão"
		end
		for label, move in s.Cell do
			if move ~= false and not finite(move) then
				return "peça da cela quebrada: " .. label
			end
		end
		for label, move in s.DogMoves do
			if move ~= false and not finite(move) then
				return "junta do Sargento quebrada: " .. label
			end
		end
		for _, one in s.Tools do
			if not Look.Get(one.Name) or not finite(one.At) then
				return "ferramenta quebrada: " .. one.Name
			end
		end
		for _, p in s.Draw.Parts do
			if not finite(p.At) or not good(p.Size) then
				return "pecinha quebrada"
			end
		end
		if s.Body then
			if not finite(s.Body.Root) then
				return "corpo quebrado"
			end
			for name, cf in s.Body.Joints do
				if not finite(cf) then
					return "junta quebrada: " .. name
				end
			end
		end
		most = math.max(most, #s.Draw.Parts)
		if #s.Draw.Parts > 160 or #s.Draw.Lamps > 6 or #s.Draw.Shafts > 6 then
			return string.format("peças demais: %d, %d luzes", #s.Draw.Parts, #s.Draw.Lamps)
		end
		return nil
	end

	-- as cenas inteiras, quadro a quadro, em toda combinação de colher, gráficos leves e menos movimento
	for scene, length in Acts.Length do
		for spoon = 1, #J.Spoons do
			local bad = nil
			for i = 0, math.ceil(length * 30) + 3 do
				local at = i / 30
				local s = Acts.At(scene, at, { Rig = RIG, Spoon = spoon, Low = spoon == 3, Less = spoon == 4, Aspect = if spoon == 2 then 4 / 3 else 2.165 })
				bad = bad or (wrong(s) and string.format("%.2f s: %s", at, wrong(s)))
			end
			t.check(bad == nil, string.format("cena %s, colher %d: %s", scene, spoon, tostring(bad)))
		end
		t.check(Acts.At(scene, length, {}).Body == nil, scene .. ": sem boneco a cena também roda")
	end

	-- a grade: começa em cima e fecha na entrada; abre na fuga da chave e em quem não conseguiu
	local function gate(scene, at)
		return Acts.At(scene, at, { Rig = RIG }).Cell.Grade.Position.Y
	end
	t.check(gate("Enter", 0) > 7 and math.abs(gate("Enter", 1.4)) < 0.05, "a grade desce na entrada")
	t.check(gate("OutKey", 2.8) > 7 and gate("Fail", 0.6) > 7, "a grade abre na chave e na falha")
	-- o ponteiro dá uma volta inteira no tempo que a pessoa tem, e fica parado na entrada
	local function hand(scene, at, extra)
		local opts = { Rig = RIG, Seconds = 15 }
		for k, v in extra or {} do
			opts[k] = v
		end
		return Acts.At(scene, at, opts).Cell.Ponteiro.UpVector
	end
	t.check((hand("Enter", 0.2) - hand("Enter", 1.3)).Magnitude < 1e-3, "o relógio ainda não anda na entrada")

	-- os três desafios, jogados sozinhos: cada instante desenhado, no normal e na primeira prisão ----------------------------------
	local function hits(cam, p, piece, size) -- a linha do olho até p passa por dentro da peça (como uma bola achatada)?
		local a, b = piece:PointToObjectSpace(cam) / (size / 2), piece:PointToObjectSpace(p) / (size / 2)
		local d = b - a
		local u = math.clamp(-a:Dot(d) / d:Dot(d), 0, 1)
		return (a + d * u).Magnitude < 1
	end
	local seen, hidden, off = 0, 0, 0
	for _, kind in J.Kinds do
		for seed = 1, 3 do
			local easy = seed == 3
			local round = Rules.New(kind, seed * 101, easy, 15)
			local taps, down = {}, false
			local bad = nil
			for i = 0, 15 * 15 do
				local at = i / 15
				local play = Rules.Play(round, taps, at)
				local opts = { Rig = RIG, Play = play, Set = round.Set, Seconds = 15, Aspect = if i % 2 == 0 then 2.165 else 16 / 9 }
				for _, w in round.Wakes or {} do
					if at >= w.Ear and at < w.Shut then
						opts.EarAge, opts.OpenAge = at - w.Ear, at - w.Open
					end
				end
				local s = Acts.At(kind, at, opts)
				bad = bad or (wrong(s) and string.format("%.2f s: %s", at, wrong(s)))
				if kind == "Key" and play.Eye == "Ear" and opts.EarAge > 0.15 then
					-- o "!" é o aviso de soltar: tem que estar na tela e fora do quepe
					seen += 1
					for _, p in s.Draw.Parts do
						if p.Color == 0xFFC634 then
							local eye = s.Camera:PointToObjectSpace(p.At.Position)
							local k = math.tan(math.rad(s.Fov / 2)) * -eye.Z
							if eye.Z > 0 or math.abs(eye.Y / k) > 0.95 or math.abs(eye.X / (k * opts.Aspect)) > 0.95 then
								off += 1
							end
							for _, piece in Look.Get("SargentoBigode") do
								local move = s.DogMoves[piece.Label]
								if move ~= false then
									local cf = s.Dog * (move or CFrame.new()) * CFrame.new(table.unpack(piece.At)) * CFrame.Angles(math.rad(piece.Turn[1]), math.rad(piece.Turn[2]), math.rad(piece.Turn[3]))
									if hits(s.Camera.Position, p.At.Position, cf, Vector3.new(table.unpack(piece.Size))) then
										hidden += 1
									end
								end
							end
						end
					end
				end
				-- quem joga: erra um pouco de propósito
				if kind == "Dig" then
					if play.Ring and at >= play.Ring.To - (if i % 7 == 0 then 0.4 else 0.03) and not play.Won then
						table.insert(taps, { At = at, Down = true })
					end
				elseif kind == "Saw" then
					if i % (if i < 60 then 2 else 5) == 0 and not play.Won then
						table.insert(taps, { At = at, Down = true })
					end
				else
					local want = play.Eye == "Shut" or i % 40 > 33
					if want ~= down and not play.Won then
						down = want
						table.insert(taps, { At = at, Down = down })
					end
				end
			end
			t.check(bad == nil, string.format("desafio %s, semente %d: %s", kind, seed, tostring(bad)))
			local turn = hand(kind, 7.5, { Play = Rules.Play(round, {}, 7.5), Set = round.Set })
			t.check(turn.Y < -0.95, kind .. ": na metade do tempo o ponteiro está na metade da volta")
		end
	end
	t.check(seen > 20, "o aviso da orelha apareceu nas contas: " .. seen)
	t.eq(off, 0, "o aviso da orelha fica dentro da tela")
	t.eq(hidden, 0, "o aviso da orelha não fica atrás do Sargento nem do quepe")
	t.check(most > 40, "as cenas têm pó e faísca: " .. most)

	-- menos movimento: a grade bate e a câmera não dá tranco
	local function shake(less)
		local before = Acts.At("Enter", 0.61, { Rig = RIG, Less = less }).Camera
		local after = Acts.At("Enter", 0.63, { Rig = RIG, Less = less }).Camera
		return (before.Position - after.Position).Magnitude
	end
	t.check(shake(false) > 0.05 and shake(true) < 0.03, string.format("o tranco só para quem quer: %.3f e %.3f", shake(false), shake(true)))

	-- os risquinhos de giz: um por fuga, dentro da pedra lisa, e o que não cabe vira número
	for _, n in { 0, 1, 5, 7, 30, 45 } do
		local lines, rest = Acts.Chalk(n)
		t.eq(#lines, math.min(n, 30), n .. " fugas: um risquinho para cada")
		t.eq(rest, n - #lines, n .. " fugas: o resto vira número")
		for _, line in lines do
			local p = line.At.Position
			t.check(math.abs(p.X - Look.Marks[1]) < Look.Marks[4] / 2 and math.abs(p.Y - Look.Marks[2]) < Look.Marks[5] / 2, n .. " fugas: o risquinho cabe na pedra")
		end
	end
end
