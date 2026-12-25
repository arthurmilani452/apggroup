-- a cena de entrar no Ferro-Velho e o gambá vendedor (StarterPlayerScripts/JunkScene; as contas no Shared/JunkSceneRules), só com números
return function(t)
	local roblox = require("@lune/roblox")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/JunkSceneRules")
	local C = Config.JunkShop
	local STEP = 1 / 60
	local SHAPES = { 1600 / 900, 1280 / 720, 812 / 375, 1180 / 820, 375 / 812 }

	local function near(a: number, b: number, eps: number, label: string)
		t.check(math.abs(a - b) <= eps, label .. " (" .. tostring(a) .. ", esperado " .. tostring(b) .. ")")
	end
	local function finite(cf): boolean
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end
	-- onde o ponto cai na tela: -1 a 1 em cada lado (fora disso, não aparece)
	local function seen(f, aspect: number, at): (number, number, number)
		local p = f.Camera:PointToObjectSpace(at)
		local k = math.tan(math.rad(f.Fov / 2))
		return p.X / -p.Z / (k * aspect), p.Y / -p.Z / k, -p.Z
	end
	local function ctx(aspect: number?, from: any?): any
		return { Aspect = aspect or 16 / 9, From = from or Vector3.new(0, 0, 5), Door = { X = -5.55, Z = 1.6, Step = 1 }, Gate = { X = -4.4, Z = 1.5 } }
	end

	-- qual cena passa, e quando a loja abre direto --------------------------------------------------------------------------------
	local ok = { Calm = true, Ready = true, Still = false, Seen = false }
	t.eq(Rules.Kind(ok), "First", "a primeira vez da sessão")
	t.eq(Rules.Kind({ Calm = true, Ready = true, Still = false, Seen = true }), "Next", "as outras")
	t.eq(Rules.Kind({ Calm = true, Ready = true, Still = true, Seen = false }), "Still", "menos movimento")
	t.eq(Rules.Kind({ Calm = false, Ready = true, Still = false, Seen = false }), nil, "perseguido, correndo ou com outra cena: direto")
	t.eq(Rules.Kind({ Calm = true, Ready = false, Still = true, Seen = false }), nil, "sem os modelos: direto")
	local bus, nobus = Rules.Length("First", true), Rules.Length("First", false)
	t.check(bus <= 3, "a primeira vez em 3 s no máximo: " .. bus)
	t.check(nobus < bus and nobus > 1.5, "sem a porta no mapa, só lá dentro")
	t.check(Rules.Length("Next", true) <= 0.7, "as outras em 0,7 s")
	t.check(Rules.Length("Still", true) <= 0.5, "menos movimento: um clarão")

	-- cada quadro, em todas as telas -----------------------------------------------------------------------------------------------
	for _, aspect in SHAPES do
		for _, kind in { "First", "Next", "Still" } do
			local label = string.format("%s %.2f: ", kind, aspect)
			local c, length = ctx(aspect), Rules.Length(kind, true)
			local last = nil
			for i = 0, math.floor(length / STEP) do
				local f = Rules.Frame(kind, i * STEP, c)
				t.check(finite(f.Camera) and finite(f.Floor), label .. "números de verdade")
				t.check(f.Flash >= 0 and f.Flash <= 1 and f.Lamps >= 0 and f.Lamps <= 1 and f.Door >= 0 and f.Door <= 1, label .. "tudo de 0 a 1")
				t.check(f.Fov >= 35 and f.Fov <= 80, label .. "a lente")
				t.check(f.Floor.Position.Y >= -1e-6, label .. "ninguém afunda no chão")
				if f.Phase == "In" then
					local e, p = f.Camera.Position, f.Floor.Position
					t.check(math.abs(e.X) < 7.4 and e.Y > 1 and e.Y < 8 and e.Z > 4.5 and e.Z < 14.5, label .. "a câmera fica na boca da loja: " .. tostring(e))
					t.check(p.X > -8 and p.X < 0 and p.Z > 0.3 and p.Z < 3.6, label .. "a pessoa fica do lado de cá do balcão: " .. tostring(p))
				end
				if last and last.Phase == f.Phase then
					t.check((f.Camera.Position - last.Camera.Position).Magnitude < 0.6, label .. "a câmera não pula")
					t.check((f.Floor.Position - last.Floor.Position).Magnitude < 0.75, label .. "a pessoa não pula")
				end
				last = f
			end
			t.eq(last.Phase, "In", label .. "acaba lá dentro")
			local rest = Rules.Frame(kind, length + 5, c)
			near(rest.Flash, 0, 1e-6, label .. "o clarão acaba")
			near(rest.Lamps, 1, 1e-6, label .. "as luzes ficam acesas")
			for _, g in rest.Glint do
				near(g, 0, 1e-6, label .. "nada fica brilhando atrás do painel")
			end
			-- as três acabam no mesmo quadro: é ele que fica atrás do painel
			local other = Rules.Frame("First", 99, c)
			t.check((rest.Camera.Position - other.Camera.Position).Magnitude < 1e-3 and math.abs(rest.Fov - other.Fov) < 1e-3, label .. "o mesmo cenário atrás do painel")
			-- o gambá cabe na tela quando recebe
			local x, y = seen(rest, aspect, Vector3.new(2.6, 3.9, -2.6))
			t.check(math.abs(x) < 0.8 and math.abs(y) < 0.8, label .. string.format("o gambá aparece (%.2f, %.2f)", x, y))
		end
	end

	-- a primeira vez, passo a passo --------------------------------------------------------------------------------------------------
	local c = ctx()
	local out, pop = Rules.Times.Out, Rules.Times.Pop
	local first = Rules.Frame("First", 0, c)
	t.eq(first.Phase, "Out", "começa na rua")
	near(first.Door, 0, 1e-6, "a porta começa fechada")
	near((first.Floor.Position - c.From).Magnitude, 0, 1e-3, "a cópia sai de onde a pessoa está")
	local far = Rules.Frame("First", 0, ctx(nil, Vector3.new(9, 0, 12))).Floor.Position
	t.check((far - Vector3.new(-5.55, 0, 3)).Magnitude < 9.5, "quem está longe da porta começa mais perto dela: a corrida cabe no tempo")
	local clicks, rest = 0, Rules.Frame("First", 0, c).Gate
	local lastGate = rest
	for i = 0, math.floor(Rules.Length("First", true) / STEP) do
		local now = i * STEP
		local f = Rules.Frame("First", now, c)
		if f.Phase == "Out" then
			t.check(now <= out + STEP, "a rua não passa da hora")
			if f.Floor.Position.Z < c.Door.Z + 0.4 then
				t.check(f.Door > 0.95, "só entra com a porta aberta")
				-- os ombros (4 de largura) não cabem no vão (2,65): ela entra de lado
				t.check(2 * 2 * math.abs(f.Floor.RightVector.X) + math.abs(f.Floor.LookVector.X) < 2.75, "e de lado, sem os braços atravessarem a parede")
			end
		else
			local inside = now - out
			t.check(f.Gate >= lastGate - 9, "a catraca só anda para a frente")
			lastGate = f.Gate
			if math.abs(f.Floor.Position.X - c.Gate.X) < 0.15 then
				clicks += 1
				t.check(f.Gate - rest > 25 and f.Gate - rest < 105, "a catraca gira com a pessoa passando: " .. f.Gate - rest)
				t.check(math.abs(f.Floor.Position.Z - c.Gate.Z) > 0.6, "a pessoa não atravessa o pé da catraca")
			end
			local head = 4.7 + Rules.Seller.Y + f.Seller.Y
			if inside < pop - STEP then
				t.check(head < 2.4, "agachado atrás do balcão até a hora: " .. head)
				near(f.Seller.G, 1, 1e-6, "os óculos no rosto")
			end
		end
	end
	t.check(clicks > 0, "a pessoa passa pela catraca")
	near(lastGate - rest, 120, 1.5, "um terço de volta")
	-- a catraca do desenho: três alças, de 0,4 a 1,88 do eixo, na altura do quadril. Nenhuma atravessa a pessoa, nem o pé dela
	local out = Rules.Times.Out
	for i = 0, 206 do
		local f = Rules.Frame("First", out + i / 100, c)
		local function gap(x: number, z: number, thick: number): number
			local at = f.Floor:PointToObjectSpace(Vector3.new(x, 0, z))
			local dx, dz = math.abs(at.X) - 1, math.abs(at.Z) - 0.5
			return math.sqrt(math.max(dx, 0) ^ 2 + math.max(dz, 0) ^ 2) + math.min(math.max(dx, dz), 0) - thick
		end
		for k = 0, 2 do
			local a = math.rad(120 * k - 32 + f.Gate)
			for r = 0.4, 1.9, 0.1 do
				local free = gap(c.Gate.X + math.min(r, 1.88) * math.cos(a), c.Gate.Z - math.min(r, 1.88) * math.sin(a), 0.115)
				t.check(free > 0.1, string.format("%.2f s: a alça %d da catraca longe do corpo (%.2f)", i / 100, k, free))
			end
		end
		t.check(gap(c.Gate.X, c.Gate.Z, 0.56) > 0.1, "o pé da catraca longe do corpo")
	end
	local rise = Rules.Frame("First", out + pop + 0.2, c).Seller
	t.check(rise.Y > -0.3, "surge de repente")
	near(rise.G, 1, 1e-6, "surge com os óculos no rosto")
	local hello = Rules.Frame("First", Rules.Length("First", true), c).Seller
	near(hello.G, 0, 1e-6, "acaba com os óculos na testa")
	t.check(hello.Y > 0.1 and hello.Y < 0.2, "em pé, na ponta dos pés: " .. hello.Y)
	t.check(math.abs(hello.HZ) > 5.5 and math.abs(hello.HZ) < 10.5, "com a cabeça tombada uns 8 graus: " .. hello.HZ)
	local peak = {}
	for i = 0, 180 do
		for k, g in Rules.Frame("First", i * STEP, c).Glint do
			if not peak[k] or g > peak[k][1] then
				peak[k] = { g, i }
			end
		end
	end
	t.eq(#peak, 6, "as seis armas da parede")
	for k = 2, 6 do
		t.check(peak[k][2] > peak[k - 1][2] and peak[k][1] > 0.8, "o brilho passa da esquerda para a direita")
	end
	local nobody = ctx()
	nobody.Door = nil
	t.eq(Rules.Frame("First", 0, nobody).Phase, "In", "sem a porta no mapa, começa lá dentro")
	t.eq(Rules.Frame("Next", 0, c).Phase, "In", "das outras vezes, só lá dentro")
	near(Rules.Frame("Next", 0.3, c).Seller.G, 0, 1e-6, "e ele já está em pé, de óculos na testa")
	t.check(Rules.Frame("Next", 0.3, c).Seller.RX > 100, "acenando")
	near(Rules.Frame("Next", 0, c).Seller.Lean, Rules.Frame("Next", 99, c).Seller.Lean, 0.01, "das outras vezes ele já está apoiado no balcão, acena e volta")
	near((Rules.Frame("Still", 0, c).Camera.Position - Rules.Frame("Still", 9, c).Camera.Position).Magnitude, 0, 1e-6, "menos movimento: a câmera não anda")

	-- em pé, a câmera acompanha quem está em cena ---------------------------------------------------------------------------------
	local tall = 375 / 812
	local gate = Rules.Frame("First", out + 0.5, ctx(tall))
	local x = seen(gate, tall, gate.Floor.Position + Vector3.new(0, 3, 0))
	t.check(math.abs(x) < 1, "no celular em pé, a pessoa aparece na catraca: " .. x)

	-- os sons: na hora de cada coisa e só os que o jogo já tem --------------------------------------------------------------------
	for kind, beats in Rules.Beats do
		local before = -1
		for _, b in beats do
			t.check(b[1] >= before and b[1] < Rules.Length(kind, true), kind .. ": sons em ordem e dentro da cena")
			t.check(type(Config.Sounds[b[2]]) == "string", kind .. ": o som existe: " .. tostring(b[2]))
			t.check(b[3] <= 0.6, kind .. ": som baixo")
			before = b[1]
		end
	end

	-- o gambá: os rótulos pelos lados medidos, qualquer que seja o nome do braço ------------------------------------------------------
	local boxes = {
		Corpo = { Vector3.new(2, 3.2, 1.4), Vector3.new(0, 1.6, 0) }, Cabeca = { Vector3.new(1.9, 1.7, 2), Vector3.new(0, 3.75, -0.2) },
		Oculos = { Vector3.new(1.4, 0.5, 0.5), Vector3.new(0, 4.2, -0.9) }, BracoE = { Vector3.new(0.6, 1.9, 0.6), Vector3.new(1.2, 2.05, 0) },
		BracoD = { Vector3.new(0.6, 1.9, 0.6), Vector3.new(-1.2, 2.05, 0) }, Rabo = { Vector3.new(0.5, 1.6, 1.8), Vector3.new(0, 1.4, 1.4) },
	}
	local J = Rules.Joints(function(label: string)
		local b = boxes[label]
		if b then
			return b[1], b[2]
		end
		return nil, nil
	end)
	t.eq(J.Side.BracoE, 1, "o lado é o da caixa do braço")
	t.eq(J.Side.BracoD, -1, "o lado é o da caixa do braço")
	t.check(J.Neck.Y > 2.6 and J.Neck.Y < 3.4, "o pescoço entre o corpo e a cabeça: " .. tostring(J.Neck))
	t.check(J.Arm.BracoE.Y > 2.6 and J.Arm.BracoE.X > 0.8 and J.Arm.BracoE.X < 1.3, "o ombro no alto do braço: " .. tostring(J.Arm.BracoE))
	t.check(J.Tail.Z > 0.3 and J.Tail.Z < 0.9, "o rabo gira na raiz: " .. tostring(J.Tail))
	local rest = Rules.Frames({}, J)
	for label in boxes do
		t.check((rest[label].Position).Magnitude < 1e-4 and rest[label].LookVector:Dot(Vector3.new(0, 0, -1)) > 0.9999, label .. ": parado, fica onde foi desenhado")
	end
	local wide = Rules.Frames({ RZ = 80, LZ = 80 }, J)
	local handE, handD = wide.BracoE * Vector3.new(1.2, 1.1, 0), wide.BracoD * Vector3.new(-1.2, 1.1, 0)
	t.check(handE.X > 2.2 and handD.X < -2.2, "de braços abertos, cada mão vai para o lado dela")
	local up = Rules.Frames({ RX = 170 }, J)
	t.check((up.BracoE * Vector3.new(1.2, 1.1, 0)).Y > 4 and (up.BracoD * Vector3.new(-1.2, 1.1, 0)).Y < 1.3, "RX levanta só o braço de +X")
	local down = Rules.Frames({ G = 1 }, J)
	local eyes = down.Oculos * Vector3.new(0, 4.2, -0.9)
	t.check(eyes.Y < 3.95 and eyes.Y > 3.3 and eyes.Z < -0.7, "os óculos descem da testa para os olhos: " .. tostring(eyes))
	local look = Rules.Frames({ HY = 40, HX = 10 }, J).Cabeca.LookVector
	t.check(look.X < -0.5 and look.Y > 0.1, "HY vira para -X e HX olha para cima")
	-- os pontos do desenho, quando existirem, mandam na medida
	local told = Rules.Joints(function(label: string)
		return boxes[label][1], boxes[label][2]
	end, { Neck = { 0, 3, 0.1 }, BracoE = { 0.9, 2.9, 0 }, Down = 40 })
	near(told.Neck.Y, 3, 1e-6, "o pescoço do contrato")
	near(told.Arm.BracoE.X, 0.9, 1e-6, "o ombro do contrato")
	near(told.Down, 40, 1e-6, "o giro dos óculos do contrato")

	-- vivo no mapa: olha para quem está perto, devagar, sem virar a cabeça ao contrário ---------------------------------------------
	local yaw, pitch = Rules.Gaze(Vector3.new(-5, 4, -5), Vector3.new(0, 4, 0))
	near(yaw, 45, 0.5, "à esquerda dele (-X): 45 graus")
	near(pitch, 0, 0.5, "na mesma altura")
	for _, p in { Vector3.new(9, 4, 9), Vector3.new(-9, 4, 9), Vector3.new(0, 40, -2), Vector3.new(0, -9, -1), Vector3.new(0, 4, 0) } do
		yaw, pitch = Rules.Gaze(p, Vector3.new(0, 4, 0))
		t.check(math.abs(yaw) <= C.Vendor.Turn and pitch <= C.Vendor.Up and pitch >= -C.Vendor.Down, "o pescoço tem limite: " .. yaw .. ", " .. pitch)
	end
	local v = 0
	for _ = 1, 6 do
		local n = Rules.Chase(v, 60, STEP, C.Vendor.Rate)
		t.check(n > v and n - v < 8, "a cabeça vira devagar")
		v = n
	end
	near(Rules.Chase(0, 60, 10, C.Vendor.Rate), 60, 0.1, "e chega lá mesmo com a tela travada")
	for i = 0, 400 do
		local p = Rules.Vendor(i * 0.05, 20, 4, if i < 40 then i * 0.05 else nil)
		t.check(math.abs(p.Y or 0) < 0.12, "respira sem sair do caixote")
	end
	t.check(Rules.Vendor(3, 0, 0, 0.8).RX > 100 and Rules.Vendor(3, 0, 0, nil).RX < 40, "acena para quem chega, e só para quem chega")
	near(Rules.Vendor(3, 0, 0, 9).RX, Rules.Vendor(3, 0, 0, nil).RX, 1e-3, "depois do aceno, volta ao normal")
	-- a pessoa foi para a porta: ele abaixa os óculos e se esconde, para o susto de lá de dentro
	near(Rules.Vendor(3, 0, 0, nil, 0).Y, Rules.Vendor(3, 0, 0, nil).Y, 1e-3, "começa de onde estava")
	local spy = Rules.Vendor(3, 0, 0, nil, 0.18)
	t.check(spy.G > 0.95 and spy.Y > -0.4, "primeiro os óculos")
	for i = 0, 40 do
		local p = Rules.Vendor(3 + i * 0.05, 30, 5, nil, 0.45 + i * 0.05)
		t.check(1.2 + 4.7 + p.Y < 2.4 and p.G == 1, "depois some atrás do balcão, e fica lá")
	end

	-- no canto do painel ----------------------------------------------------------------------------------------------------------
	local function corner(w: number, h: number)
		local P, scale = Config.UI.Panel, math.clamp(math.min(w / Config.UI.Scale.RefW, h / Config.UI.Scale.RefH), Config.UI.Scale.Min, Config.UI.Scale.Max)
		local pw = math.min(P.Shop.W, math.floor(P.MaxHeightFrac * w / scale))
		local ph = math.min(if h > w then P.Shop.TallH else P.Shop.H, math.floor(P.MaxHeightFrac * h / scale))
		return Rules.Corner(w / scale, h / scale, pw, ph, scale), pw, ph, scale
	end
	for _, s in { { 1280, 720 }, { 1920, 1080 }, { 812, 375 }, { 844, 390 } } do
		local box, pw, _, scale = corner(s[1], s[2])
		local label = s[1] .. "x" .. s[2] .. ": "
		t.check(box ~= nil, label .. "o gambá cabe no canto do painel")
		if box then
			local left = (s[1] / scale - pw) / 2 + box.X - box.W
			t.check(left >= -1, label .. "não sai da tela: " .. left)
			t.check(box.X <= C.Corner.Lap, label .. "só encosta na borda do painel")
			t.check(box.H * scale >= 110, label .. "dá para ver: " .. box.H * scale)
		end
	end
	for _, s in { { 375, 812 }, { 390, 844 }, { 360, 640 } } do
		t.eq((corner(s[1], s[2])), nil, s[1] .. "x" .. s[2] .. ": em pé não cabe, e ele não aparece")
	end
	for _, mood in { "Idle", "Pick", "Bought", "Short" } do
		for i = 0, 40 do
			local p = Rules.Figure(3 + i * 0.05, mood, i * 0.05, 30, 5, false)
			t.check(p.Y >= -0.05 and p.Y < 1.2, mood .. ": não sai do quadro")
		end
	end
	t.check(Rules.Figure(3, "Bought", 0.5, 30, 0, false).RX > 60, "comprou: joinha")
	local shrug = Rules.Figure(3, "Short", 0.4, 30, 0, false)
	t.check(shrug.RZ > 20 and shrug.LZ > 30 and shrug.RX > 45 and shrug.LX > 45 and math.abs(shrug.HZ) > 10, "faltou dinheiro: dá de ombros, com as mãos para a frente e a cabeça de lado")
	t.check(Rules.Figure(3, "Bought", 0.5, 30, 0, false).Fist > 0.9 and not shrug.Fist and not Rules.Figure(3, "Idle", 0.5, 30, 0, false).Fist, "o punho da joinha só aparece na compra")

	-- quem faz o gambá de perto: o redondo; sem ele, o do mapa; sem nenhum dos dois, o boneco de peças -------------------------------------
	local function cast(...: string): string?
		local there = {}
		for _, name in { ... } do
			there[name] = true
		end
		return Rules.Cast(function(name: string)
			return there[name] == true
		end)
	end
	t.eq(cast("LojaSucata", "GambaSucata", "GambaSucataPerto"), "GambaSucataPerto", "com os dois no jogo, o mais redondo")
	t.eq(cast("LojaSucata", "GambaSucata"), "GambaSucata", "sem o redondo (sem número, ou não carregou), o do mapa")
	t.eq(cast("LojaSucata"), nil, "sem nenhum dos dois, o boneco de peças")
	local function measure(list: { any }): any -- a caixa de cada rótulo
		local areas = {}
		for _, p in list do
			local half = Vector3.new(p.Size[1], p.Size[2], p.Size[3]) / 2
			local cf = CFrame.new(p.At[1], p.At[2], p.At[3]) * CFrame.Angles(math.rad(p.Turn[1]), math.rad(p.Turn[2]), math.rad(p.Turn[3]))
			local r, u, l = cf.RightVector, cf.UpVector, cf.LookVector
			local reach = Vector3.new(math.abs(r.X) * half.X + math.abs(u.X) * half.Y + math.abs(l.X) * half.Z, math.abs(r.Y) * half.X + math.abs(u.Y) * half.Y + math.abs(l.Y) * half.Z, math.abs(r.Z) * half.X + math.abs(u.Z) * half.Y + math.abs(l.Z) * half.Z)
			local lo, hi, old = cf.Position - reach, cf.Position + reach, areas[p.Label]
			areas[p.Label] = if old then { Vector3.new(math.min(lo.X, old[1].X), math.min(lo.Y, old[1].Y), math.min(lo.Z, old[1].Z)), Vector3.new(math.max(hi.X, old[2].X), math.max(hi.Y, old[2].Y), math.max(hi.Z, old[2].Z)) } else { lo, hi }
		end
		return areas
	end
	-- as caixas do desenho (GambaSucata.fbx): o tamanho e o meio de cada rótulo
	local drawn = {
		Corpo = { Vector3.new(1.766, 2.98, 1.544), Vector3.new(0, 1.49, -0.097) }, Cabeca = { Vector3.new(2.689, 2.095, 2.53), Vector3.new(0.086, 3.708, -0.487) },
		Oculos = { Vector3.new(1.94, 1.081, 0.944), Vector3.new(0, 4.213, -0.394) }, BracoE = { Vector3.new(0.871, 2.034, 0.862), Vector3.new(0.907, 1.732, -0.171) },
		BracoD = { Vector3.new(0.871, 2.034, 0.876), Vector3.new(-0.907, 1.732, -0.178) }, Rabo = { Vector3.new(2.201, 3.426, 0.865), Vector3.new(-1.032, 2.228, 0.629) },
	}
	local pieces, dolls = measure(Rules.Look.Get(Rules.Doll)), {}
	for label, b in drawn do
		local got = pieces[label]
		t.check(got ~= nil, "o boneco de peças tem o rótulo " .. label)
		dolls[label] = { got[2] - got[1], (got[1] + got[2]) / 2 }
		t.check((dolls[label][2] - b[2]).Magnitude < 0.75 and (dolls[label][1] - b[1]).Magnitude < 1.2, label .. ": no lugar e do tamanho do desenho: " .. tostring(dolls[label][2]) .. ", " .. tostring(dolls[label][1]))
	end
	t.check(measure(Rules.Look.Get(Rules.Fist)).Punho[2].Y > 0.8, "o polegar da joinha aponta para cima")
	t.eq(Rules.Look.Get("OutroNome"), nil, "e só esses dois")

	-- na cena ele aparece inteiro em qualquer tela, do susto ao abraço: entre as duas tarjas e sem passar dos lados (no celular em pé também;
	-- o PULAR fica dentro da tarja de baixo) ---------------------------------------------------------------------------------------------
	local BAR = Config.Cutscenes.BarFrac * 2
	local whole = Rules.Joints(function(label: string)
		return drawn[label][1], drawn[label][2]
	end, C.Joints)
	-- abre os braços num "Y": as duas mãos uns 25 graus acima do ombro, balançando fora de compasso; com o painel aberto, as duas no tampo do balcão
	local place = CFrame.new(Rules.Seller) * CFrame.Angles(0, math.pi, 0)
	local function hands(now: number): any
		local moves, list = Rules.Frames(Rules.Frame("First", now, c).Seller, whole), {}
		for label, side in whole.Side do
			local hand, arm = place * (moves[label] * Vector3.new(whole.Hand.X * side, whole.Hand.Y, whole.Hand.Z)), place * (moves.Corpo * whole.Arm[label])
			local d = hand - arm
			list[side] = { At = hand, Lift = math.deg(math.atan2(d.Y, math.sqrt(d.X ^ 2 + d.Z ^ 2))) }
		end
		return list
	end
	local length, apart, sum, count = Rules.Length("First", true), 0, 0, 0
	for i = 0, 40 do
		local h = hands(length - 0.45 * i / 40)
		for side, one in h do
			t.check(one.Lift > 14 and one.Lift < 36 and (one.At.X - Rules.Seller.X) * side < -1.2, "braços abertos para cima: " .. one.Lift)
			-- a mão (0,55 do meio para fora) livre do tampo do balcão (3,2) e das lâmpadas (7,3) do desenho
			t.check(one.At.Y - 0.55 > 3.2 and one.At.Y + 0.55 < 7.3, "a mão não encosta no balcão nem nas lâmpadas: " .. one.At.Y)
			sum, count = sum + one.Lift, count + 1
		end
		apart = math.max(apart, math.abs(h[1].Lift - h[-1].Lift))
	end
	near(sum / count, 25, 3, "uns 25 graus acima do ombro")
	t.check(apart > 3 and apart < 14, "um lado não balança junto com o outro: " .. apart)
	local settle = length + Rules.Times.Settle
	for side, one in hands(settle) do
		t.check(one.At.Y > 3.3 and one.At.Y < 3.6 and one.At.Z > -1.3 and one.At.Z < -0.2, "apoiado no balcão, a mão no tampo: " .. tostring(one.At))
		t.check((one.At - hands(settle + 9)[side].At).Magnitude < 1e-4, "e aí fica parado")
	end
	local lastHands = hands(length - STEP)
	for i = 0, math.ceil(Rules.Times.Settle / STEP) do
		local h = hands(length + i * STEP)
		for side, one in h do
			t.check((one.At - lastHands[side].At).Magnitude < 0.35, "baixa os braços sem pulo")
		end
		lastHands = h
	end
	for _, aspect in SHAPES do
		for _, now in { out + pop + 0.24, out + 1.17, out + 1.3, out + 1.5, out + 1.56, out + 1.7, out + 1.9, length, 99 } do
			local f = Rules.Frame("First", now, ctx(aspect))
			local moves, home = Rules.Frames(f.Seller, whole), CFrame.new(Rules.Seller) * CFrame.Angles(0, math.pi, 0)
			for label, b in drawn do
				for i = 0, 7 do
					local corner = b[2] + b[1] / 2 * Vector3.new(if i % 2 == 0 then 1 else -1, if i // 2 % 2 == 0 then 1 else -1, if i // 4 == 0 then 1 else -1)
					local px, py = seen(f, aspect, home * (moves[label] * corner))
					t.check(math.abs(px) < 1 and py < 1 - BAR, string.format("%.2f, %.2f s: %s inteiro na tela (%.2f, %.2f)", aspect, now, label, px, py))
					if label == "Cabeca" or label == "Oculos" or string.find(label, "Braco") then
						t.check(py > BAR - 1, string.format("%.2f, %.2f s: %s acima da tarja de baixo (%.2f)", aspect, now, label, py))
					end
				end
			end
		end
	end

	-- as mãos inteiras no quadro, em todos os jeitos, com o desenho ou com o boneco de peças -----------------------------------------------
	for who, list in { desenho = drawn, pecas = dolls } do
		local function box(label: string)
			return list[label][1], list[label][2]
		end
		local G = Rules.Joints(box, C.Joints)
		local lo, hi = Vector3.new(9, 9, 9), Vector3.new(-9, -9, -9)
		for _, b in list do
			lo = Vector3.new(math.min(lo.X, b[2].X - b[1].X / 2), math.min(lo.Y, b[2].Y - b[1].Y / 2), 0)
			hi = Vector3.new(math.max(hi.X, b[2].X + b[1].X / 2), math.max(hi.Y, b[2].Y + b[1].Y / 2), 0)
		end
		local eye, lens = Rules.Lens(box, G, hi - lo)
		local view = { Camera = eye, Fov = lens }
		for _, mood in { "Idle", "Pick", "Bought", "Short" } do
			for i = 0, 40 do
				local pose = Rules.Figure(3 + i * 0.05, mood, i * 0.05, 30, 5, false)
				local moves = Rules.Frames(pose, G)
				for label, side in G.Side do
					local up = side > 0 and (pose.Fist or 0) > 0.5
					local hand = if up then moves.Punho.Position else moves[label] * Vector3.new(G.Hand.X * side, G.Hand.Y, G.Hand.Z)
					local r = if up then 0.44 else 0.34 -- o punho, ou a luva
					for _, d in { Vector3.new(r, 0, 0), Vector3.new(-r, 0, 0), Vector3.new(0, if up then 0.87 else r, 0), Vector3.new(0, -r, 0) } do
						local px, py = seen(view, C.Corner.Ratio, hand + d)
						t.check(math.abs(px) < 1 and math.abs(py) < 1, string.format("%s, %s: a mão de %s inteira no quadro (%.2f, %.2f)", who, mood, label, px, py))
					end
				end
				local top = moves.Oculos * (list.Oculos[2] + Vector3.new(0, list.Oculos[1].Y / 2, 0))
				local _, py = seen(view, C.Corner.Ratio, top)
				t.check(py < 1, string.format("%s, %s: a cabeça inteira no quadro (%.2f)", who, mood, py))
			end
		end
	end

	local a, b = Rules.Figure(3, "Idle", 9, 30, 5, true), Rules.Figure(4.3, "Idle", 10.3, 30, 5, true)
	for key, value in a do
		near(value, b[key], 1e-6, "menos movimento: parado (" .. key .. ")")
	end
end
