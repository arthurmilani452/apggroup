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
	local clicks, lastGate = 0, 0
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
				t.check(f.Gate > 25 and f.Gate < 105, "a catraca gira com a pessoa passando: " .. f.Gate)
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
	near(lastGate, 120, 1.5, "um terço de volta")
	local rise = Rules.Frame("First", out + pop + 0.2, c).Seller
	t.check(rise.Y > -0.3, "surge de repente")
	near(rise.G, 1, 1e-6, "surge com os óculos no rosto")
	local hello = Rules.Frame("First", 99, c).Seller
	near(hello.G, 0, 1e-6, "acaba com os óculos na testa")
	near(hello.Y, 0, 0.05, "em pé")
	t.check(hello.RZ >= 55 and hello.LZ >= 55, "de braços abertos")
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
	t.check(shrug.RZ > 25 and shrug.LZ > 25, "faltou dinheiro: dá de ombros")
	local a, b = Rules.Figure(3, "Idle", 9, 30, 5, true), Rules.Figure(4.3, "Idle", 10.3, 30, 5, true)
	for key, value in a do
		near(value, b[key], 1e-6, "menos movimento: parado (" .. key .. ")")
	end
end
