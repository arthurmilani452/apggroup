-- O túnel em movimento: as peças simples (Shared/TunnelLook), a rotina do Doutor Tatu e a viagem (TunnelPose), só com contas.
return function(t)
	local roblox = require("@lune/roblox")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local Look = t.require("ReplicatedStorage/Shared/TunnelLook")
	local MalaPose = t.require("ReplicatedStorage/Shared/MalaPose")
	local Pose = t.require("ReplicatedStorage/Shared/TunnelPose")
	local Rules = t.require("ReplicatedStorage/Shared/TunnelRules")
	local C = Config.Tunnel

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end

	-- as peças simples: o tamanho e os rótulos combinados com quem faz os modelos --------------------------------------------------
	local PARTS = {
		Alcapao = { {}, "Moldura", "Tampa", "Escada", "Lanterna", "Placa" },
		DoutorTatu = { { nil, 2.6, nil }, "Corpo", "Cabeca", "Capacete", "Oculos", "BracoE", "BracoD", "Pa", "Rabo" },
		Carrinho = { { nil, nil, 3.6 }, "Caixa", "RodaF", "RodaT" },
		CarrinhoOuro = { { nil, nil, 3.6 }, "Caixa", "RodaF", "RodaT" },
		TunelTrecho = { { nil, nil, 12 }, "Terra", "Trilho", "Lampiao" },
		MapaLinhas = { { 4.6, 2.6, nil } },
	}
	-- só as peças de um rótulo (nil = todas)
	local function only(label)
		return {
			Get = function(name)
				local list = {}
				for _, p in Look.Get(name) do
					if not label or p.Label == label then table.insert(list, p) end
				end
				return list
			end,
		}
	end
	for name, want in PARTS do
		local size = MalaPose.Box(Look, nil, name)
		for i, axis in { "X", "Y", "Z" } do
			local n = want[1][i]
			if n then
				t.check(math.abs(size[axis] - n) <= n * 0.09, name .. ": " .. axis .. " combinado " .. n .. ", deu " .. tostring(size[axis]))
			end
		end
		local labels = {}
		for _, p in Look.Get(name) do
			labels[p.Label or ""] = true
		end
		for i = 2, #want do
			t.check(labels[want[i]], name .. ": tem o rótulo " .. want[i])
		end
		t.check(Config.Models[name] ~= nil, name .. " está no Config.Models")
		t.check(#Look.Get(name) <= 130, name .. ": poucas peças (" .. #Look.Get(name) .. ")")
	end
	for _, name in Look.Names() do
		t.check(PARTS[name] ~= nil, name .. " está no contrato")
	end
	-- o alçapão no salão: a boca é de 4,4 x 4,4; o poste da lanterna e a placa em pé passam um pouco dela, para trás. O chão que ele ocupa de verdade não
	-- encosta em móvel nem na faixa livre das casas de tijolo em diante
	do
		local lid = MalaPose.Box(only("Tampa"), nil, "Alcapao")
		t.check(math.abs(lid.X - 4.4) < 0.5 and math.abs(lid.Z - 4.4) < 0.5, "a tampa é de 4,4 x 4,4: " .. tostring(lid))
		t.check(math.abs(MalaPose.Box(only("Placa"), nil, "Alcapao").Y - 3) < 0.3, "a placa em pé tem 3 de altura")
		local size, mid = MalaPose.Box(Look, nil, "Alcapao")
		local H = Layout.Tunnel
		local at = CFrame.new(H.X, 0, H.Z) * CFrame.Angles(0, math.rad(H.Yaw), 0)
		local one, two = (at * CFrame.new(mid - size / 2)).Position, (at * CFrame.new(mid + size / 2)).Position
		local x0, x1, z0, z1 = math.min(one.X, two.X), math.max(one.X, two.X), math.min(one.Z, two.Z), math.max(one.Z, two.Z)
		local function gap(a0, a1, b0, b1) -- a menor distância até um retângulo do chão
			local dx, dz = math.max(a0 - x1, x0 - a1, 0), math.max(b0 - z1, z0 - b1, 0)
			return math.sqrt(dx * dx + dz * dz)
		end
		for level = C.House, Layout.Levels do
			for k, s in Layout.Solids[level] do
				t.check(s[3] > 6 or gap(s[1], s[2], s[5], s[6]) >= 0.3, "casa " .. level .. ": o alçapão longe do móvel " .. k .. " (" .. gap(s[1], s[2], s[5], s[6]) .. ")")
			end
		end
		for k, s in Layout.Clear do
			t.check(gap(s.X0, s.X1, s.Z0, s.Z1) > 0.3, "e fora da faixa livre " .. k)
		end
		t.check(z1 < Layout.Room.Z1 - 1, "e longe da parede da porta")
	end
	-- a tampa é baixinha: passa-se por cima sem pular
	local lid, lidAt = MalaPose.Box(only("Tampa"), nil, "Alcapao")
	t.check(lidAt.Y + lid.Y / 2 < 1.1, "a tampa fechada é baixa")
	-- os pedaços do túnel encaixam: o trilho vai de ponta a ponta
	local rail = MalaPose.Box(only("Trilho"), nil, "TunelTrecho")
	t.check(math.abs(rail.Z - Pose.Piece) < 0.05, "o trilho encaixa no do pedaço seguinte")

	-- as juntas, medidas nas caixas dos rótulos ------------------------------------------------------------------------------------------
	local function box(name, label)
		return MalaPose.Box(only(label), nil, name)
	end
	local J = Pose.Joints(box)
	for _, name in { "Cabeca", "BracoE", "BracoD", "Rabo", "Tampa", "Lanterna", "Escada" } do
		t.check(J[name] and J[name].Magnitude < 6, "junta " .. name)
	end
	t.check(J.Tampa.Z < -1.5, "a dobradiça da tampa fica atrás")
	t.check(J.BracoE.X * J.BracoD.X < 0, "um braço de cada lado")
	local B = Pose.Boards(box)
	for _, name in { "Sign", "Lid" } do
		for i = 1, 5 do
			t.check(math.abs(B[name][i] - Pose[name][i]) < 0.6, "o quadro escrito medido na peça bate com o combinado: " .. name .. i .. " (" .. B[name][i] .. " e " .. Pose[name][i] .. ")")
		end
	end

	-- a rotina: em qualquer hora, em ordem e no lugar --------------------------------------------------------------------------------------
	local STATES = {
		{ Digging = true, Level = 2 }, { Digging = false, Level = 0 }, { Digging = false, Level = 3 }, { Digging = false, News = true, Level = 2 }, { Digging = false, Full = true, Level = 6 },
		{ Digging = true, Hidden = true, Level = 1 }, { Digging = false, Hidden = true, Level = 1 },
	}
	local eyes = { X = -3, Z = 6, W = 1, Since = 1 }
	for i = 0, 900 do
		local clock = i * 0.217
		for n, state in STATES do
			for _, look in { false, eyes } do
				local p = Pose.Idle(clock, state, look or nil)
				local f = Pose.Frames(p, J)
				t.check(finite(f.At), "pose em ordem")
				for label, cf in f.Moves do t.check(finite(cf), "junta em ordem: " .. label) end
				for label, cf in f.Hatch do t.check(finite(cf), "alçapão em ordem: " .. label) end
				if state.Hidden or state.Digging then
					t.check(math.abs(p.X) < 2 and math.abs(p.Z) < 2, "o tatu fica no buraco dele")
				end
				if state.Hidden then
					t.check(p.Y < -1.6 and p.Lid < 20, "casa roubada: só os óculos na fresta")
				elseif state.Digging then
					t.check(p.Lid == Pose.Open and p.Y < -0.7, "cavando: a tampa em pé e ele dentro do buraco (" .. n .. ")")
				else
					t.check(p.Lid == 0 and p.Y >= 0 and p.Y < 0.9 and p.X == Pose.Stand[1] and p.Z == Pose.Stand[2], "sem obra: em pé no chão, do lado da tampa fechada")
				end
			end
		end
	end
	-- onde ele espera: fora da moldura, fora da faixa livre e dos móveis, longe da parede, e sem tapar a placa para quem chega pela frente
	do
		local size, mid = MalaPose.Box(only(nil), nil, "DoutorTatu")
		local frame, frameMid = MalaPose.Box(only("Moldura"), nil, "Alcapao")
		local half = size.X / 2 + math.abs(mid.X)
		local left, right = Pose.Stand[1] - half, Pose.Stand[1] + half
		t.check(left > frameMid.X + frame.X / 2 - 0.1, "ele não pisa na moldura (" .. left .. " e " .. frameMid.X + frame.X / 2 .. ")")
		local sign = Pose.Sign[1] + Pose.Sign[4] / 2
		for _, from in { { 0, 5 }, { 0, 14 }, { 1.5, 7 }, { -4, 9 } } do -- os olhos de quem chega e a câmera atrás dele
			local f = (from[2] - Pose.Stand[2] - 0.6) / (from[2] - Pose.Sign[3])
			t.check(from[1] + (sign - from[1]) * f < left + 0.1, "de " .. from[1] .. ", " .. from[2] .. " a placa aparece inteira")
		end
		local L = Layout.Tunnel
		local at = (CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0) * CFrame.new(Pose.Stand[1], 0, Pose.Stand[2])).Position
		t.check(at.Z + half < Layout.Room.Z1 - 1, "longe da parede da porta (" .. at.Z + half .. ")")
		for level = C.House, Layout.Levels do
			for k, s in Layout.Solids[level] do
				t.check(s[3] > 3 or at.X + half < s[1] or at.X - half > s[2] or at.Z + half < s[5] or at.Z - half > s[6], "casa " .. level .. ": ele fora do móvel " .. k)
			end
		end
		for k, s in Layout.Clear do
			t.check(at.X + half < s.X0 or at.X - half > s.X1 or at.Z + half < s.Z0 or at.Z - half > s.Z1, "ele fora da faixa livre " .. k)
		end
	end
	local a, b = Pose.Idle(1234.5, STATES[1]), Pose.Idle(1234.5, STATES[1])
	for k, v in a do t.eq(b[k], v, "o mesmo relógio, a mesma pose para todo mundo: " .. k) end
	-- a terra que voa cai dentro do quadro, nunca embaixo do piso, e são poucas peças
	local most = 0
	for i = 0, 3000 do
		local list = Pose.Clods(i * 0.031)
		most = math.max(most, #list)
		for _, e in list do
			local at = e.At.Position
			t.check(at.Y > -0.3 and at.Y < 6 and Vector3.new(at.X, 0, at.Z).Magnitude < 5, "a terra cai perto do buraco")
		end
	end
	t.check(most > 0 and most <= 30, "no máximo 30 torrões de uma vez (deu " .. most .. ")")
	local small, big = Pose.Site(0), Pose.Site(1)
	t.eq(#small, #big, "o monte cresce sem peça nova")
	t.check(big[1].Size.X > small[1].Size.X * 1.5, "o monte cresce com a obra")
	-- alguém embarca: a tampa abre e termina fechada, com ele no lugar de esperar
	local open = 0
	for i = 0, 26 do open = math.max(open, Pose.Depart(i / 10).Lid) end
	t.check(open > 85, "no embarque a tampa abre")
	local last = Pose.Depart(C.Ride)
	t.check(math.abs(last.Lid) < 1 and math.abs(last.Y) < 0.1 and last.X == Pose.Stand[1], "e no fim está fechada, com ele do lado")

	-- a viagem -------------------------------------------------------------------------------------------------------------------------------------
	local R = Pose.RideTimes
	t.eq(R.Long, C.Ride, "a cena dura o que o servidor leva")
	t.check(R.Hall < C.Jump and C.Jump <= R.Street, "o corpo muda de lugar com o túnel na tela")
	t.check(R.End <= 3, "menos de 3 s até a câmera voltar: não precisa de PULAR")
	for i, beat in Pose.Beats do
		t.check(beat[1] >= (if i > 1 then Pose.Beats[i - 1][1] else 0) and beat[1] < R.Long, "os sons na ordem")
		t.check(type(Config.Sounds[beat[2]]) == "string" and Config.Sounds[beat[2]] ~= "", "som que existe: " .. beat[2])
	end
	local H = Layout.Tunnel
	local place = CFrame.new(H.X, 0, H.Z) * CFrame.Angles(0, math.rad(H.Yaw), 0)
	local room = Layout.Room
	for _, from in { Vector3.new(0, 0, 3.6), Vector3.new(-6, 0, 7.5), Vector3.new(4, 0, 1), Vector3.new(0, 0, -9), Vector3.new(0, 0, 0), Vector3.new(11, 0, 0) } do
		for _, zoom in { 4, 12, 24 } do
			local before, phase
			for i = 0, 354 do
				local now = i / 120
				local r = Pose.Ride(now, from, 2, zoom)
				t.check(finite(r.Camera) and r.Fov > 40 and r.Fov < 100, "números em ordem em " .. now)
				local eye = r.Camera.Position
				if r.Phase == "Hall" then
					local at = (place * r.Camera).Position
					t.check(at.X > room.X0 + 0.5 and at.X < room.X1 - 0.5 and at.Z > room.Z0 + 0.5 and at.Z < room.Z1 - 0.5 and at.Y > 0.5 and at.Y < room.H - 0.5, "no salão a câmera não atravessa parede em " .. now)
					for level = C.House, Layout.Levels do
						for k, s in Layout.Solids[level] do
							t.check(not (at.X > s[1] and at.X < s[2] and at.Y > s[3] and at.Y < s[4] and at.Z > s[5] and at.Z < s[6]), "casa " .. level .. ": a câmera não entra no móvel " .. k)
						end
					end
				elseif r.Phase == "Tunnel" then
					-- o ar livre do pedaço de túnel do Blender (test_tunel_modelos.py): de -1,3 a 2 para os lados (menos um dedo, da mão-francesa), até 4 de altura
					t.check(eye.X > -1.3 and eye.X < 1.9 and eye.Y > 0.8 and eye.Y < 4, "a câmera não atravessa a terra nem as vigas em " .. now .. ": " .. tostring(eye))
					t.check(eye.Z > r.Cart.Position.Z + 2, "e vai atrás do carrinho")
					t.check(math.abs(r.Cart.Position.X) < 0.2 and r.Cart.Position.Z >= -Pose.Far - 0.01, "o carrinho não sai do trilho nem passa da parada")
				else
					t.check(eye.Y > 0.8, "na rua, acima do chão")
				end
				if phase == r.Phase then
					t.check((eye - before).Magnitude * 120 < 210, r.Phase .. ": a câmera não pula em " .. now .. " (" .. math.floor((eye - before).Magnitude * 120) .. " studs/s)")
				end
				phase, before = r.Phase, eye
			end
			-- onde a cena acaba, a câmera do jogo começa: na mesma distância
			local done = Pose.Ride(R.End, from, 2, zoom).Camera
			t.check(math.abs((done.Position - Vector3.new(0, 4.5, 0)).Magnitude - zoom) < 0.1, "a câmera do jogo assume sem pulo")
		end
	end
	-- o Doutor Tatu e a placa esperam na frente de onde o carrinho para, dentro do túnel
	local stop = Pose.Ride(R.Street - 0.01, Vector3.new(0, 0, 3), 2, 12)
	t.check(stop.Guide.Position.Z < stop.Cart.Position.Z - 2 and stop.Sign.Position.Z < stop.Cart.Position.Z - 5, "o tatu e a placa ficam na frente")
	t.check(math.abs(stop.Guide.Position.X) < 2.8 and math.abs(stop.Sign.Position.X) < 1, "dentro do túnel")
	t.check(math.abs(stop.Sign.Position.Z % Pose.Piece - 0.5) < 0.05, "a placa da parada fica pregada na viga de uma escora (" .. stop.Sign.Position.Z .. ")")
	t.eq(Pose.Slot(0), 0, "o primeiro pedaço")
	t.eq(Pose.Slot(-6.1), 1, "e o segundo")
	for i = 0, 60 do
		t.check(#Pose.Sparks(i / 20, 1, 0.5) <= 24, "poucas faíscas")
		t.check(#Pose.Rumble(R.Street + i / 60) <= 24, "poucas pedrinhas")
	end
	t.eq(#Pose.Rumble(R.End), 0, "e no fim não sobra nenhuma")
	-- a hora dos efeitos do dono (ReplicatedStorage/VFX): a terra conta uma vez por pazada e por espirro, e as raspadas são todas na freada
	local before = Pose.Tosses(1000 * Pose.Cycle)
	for i = 1, 6000 do
		local now = 1000 * Pose.Cycle + i * Pose.Cycle / 3000 + 0.0005
		local count = Pose.Tosses(now)
		t.check(count == before or count == before + 1, "uma por vez")
		if count > before then
			t.check(#Pose.Clods(now + 0.02) > 0, "e é quando a terra voa")
		end
		before = count
	end
	t.eq(Pose.Tosses(1002 * Pose.Cycle + 0.01) - Pose.Tosses(1000 * Pose.Cycle + 0.01), 10, "cinco por ciclo: três pazadas e dois espirros")
	t.eq(#Pose.Scrapes, 3, "três raspadas")
	for i, at in Pose.Scrapes do
		t.check(Pose.Ride(at, Vector3.new(0, 0, 3), 2, 12).Brake > 0 and at < R.Street - 0.1 and at > (Pose.Scrapes[i - 1] or 0), "a raspada " .. i .. " é na freada")
	end
	for i = 0, 60 do
		for _, e in Pose.Sparks(i / 20, -1, 0.5) do
			t.check(e.Shape == "Cylinder", "com a faísca do dono, a nossa some e o vento fica")
		end
	end
	-- a cor de cada linha: seis, todas diferentes
	local seen = {}
	for i = 1, 6 do
		t.check(Rules.Color[i] and not seen[Rules.Color[i]], "a cor da parada " .. i)
		seen[Rules.Color[i]] = true
	end
end
