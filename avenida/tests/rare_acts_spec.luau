-- A arma rara aparecendo (Shared/RareActs): a linha do tempo das oito, só com contas. Nada atravessa o chão nem a câmera, nada pula de um quadro para o outro, e a arma acaba na mão de quem ganhou.
-- (o tests/test_armas_raras.py confere a mesma cena com os vértices dos modelos de verdade)
return function(t)
	local roblox = require("@lune/roblox")
	local serde = require("@lune/serde")
	t.env.CFrame, t.env.Vector3, t.env.Color3 = roblox.CFrame, roblox.Vector3, roblox.Color3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Acts = t.require("ReplicatedStorage/Shared/RareActs")
	local Gift = t.require("ReplicatedStorage/Shared/GiftClips")
	local Body = t.require("ReplicatedStorage/Shared/BodyClips")

	local FLAT = Vector3.new(1, 0, 1)
	local SHAPES = { Ball = true, Block = true, Cylinder = true }
	local MOVES = { [5] = { "Band", "Pouch", "Stone" }, [6] = { "Cuco", "Mola" }, [7] = { "AsaD", "AsaE" } } -- as peças que se mexem
	local TIMES = { Raro = 3.6, Epico = 4.4, Lendario = 5.4 }

	local center = {} -- o meio de cada modelo, o de verdade
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) :: any do
		center[row.name] = Vector3.new(row.center[1], row.center[2], row.center[3])
	end

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end
	local function near(a, b, gap: number?): boolean
		return (a - b).Magnitude < (gap or 1e-3)
	end
	local function mirrored(p)
		return Vector3.new(-p.X, p.Y, p.Z)
	end

	-- quem é quem -------------------------------------------------------------------------------------------------------------
	t.eq(table.concat(Acts.Ids, " "), "RaraPastel RaraPicole RaraBrasa RaraCabra RaraGalaxia RaraCuco RaraArara RaraPorco", "as oito, na ordem das figurinhas")
	t.eq(table.concat(Acts.Kind, " "), "Raro Raro Epico Lendario Epico Epico Lendario Lendario", "a raridade de cada uma")
	for kind, rgb in { Raro = { 70, 140, 255 }, Epico = { 175, 90, 255 }, Lendario = { 255, 200, 50 } } do
		t.eq(Acts.Rarity[kind], roblox.Color3.fromRGB(rgb[1], rgb[2], rgb[3]), "a cor de " .. kind)
	end
	t.eq(Acts.Person, Vector3.new(0, 0, -6), "a pessoa no mesmo lugar do GiftActs")

	-- as horas ---------------------------------------------------------------------------------------------------------------
	for n, id in Acts.Ids do
		local b, before = Acts.Beats(n), 0
		for _, key in { "Thud", "Jolt1", "Jolt2", "Jolt3", "Open", "Rise", "Act", "Hit1", "Hit2", "Hit3", "Fly", "Catch" } do
			t.check(b[key] > before, `{id}: {key} vem depois`)
			before = b[key]
		end
		t.eq(Acts.Length(n), TIMES[Acts.Kind[n]], id .. ": quanto mais rara, mais tempo")
		t.check(Acts.Length(n) - b.Catch >= 0.45, id .. ": dá tempo de ver a arma na mão")
		t.check(b.Fly - b.Act >= 1.2, id .. ": dá tempo de ver a graça")
		t.check(b.Shake >= 0 and b.Shake < b.Jolt1 and math.abs(b.Open - b.Shake - 0.9) < 1e-6, id .. ": o som do malote tremendo (0,9 s) acaba na hora em que ele abre")
	end

	-- a cena inteira, das oito, dos dois lados -------------------------------------------------------------------------------
	for n, id in Acts.Ids do
		local b, length = Acts.Beats(n), Acts.Length(n)
		for _, side in { 1, -1 } do
			local lastBag, lastArm, lastTurn, lastSize, lastEye, lastLens, glow, rising, flashes = nil, nil, nil, nil, nil, nil, 0, false, 0
			for i = 0, math.ceil(length * 60) + 6 do
				local at = i / 60
				local where = string.format("%s, lado %d, em %.2f s: ", id, side, at)
				local row = Acts.At(n, at, side)
				-- o malote: no chão, sem pular, e some antes do fim
				local bag = row.Bag
				if bag then
					t.check(finite(bag.At) and bag.Stretch.X > 0 and bag.Stretch.Y > 0 and bag.Stretch.Z > 0 and bag.Stretch.X < 1.8 and bag.Stretch.Y < 1.6, where .. "o malote em ordem")
					t.check(bag.Open >= 0 and bag.Open <= 1, where .. "a boca do malote")
					local low = math.huge
					for _, x in { -0.55, 0.55 } do
						for _, z in { -0.45, 0.45 } do
							low = math.min(low, (bag.At * Vector3.new(x * bag.Stretch.X, 0, z * bag.Stretch.Z)).Y)
						end
					end
					t.check(low > -0.05, where .. "o malote no chão: " .. low)
					t.check(at < b.Thud or low < 0.8, where .. "o malote não sai voando: " .. low)
					t.check(not lastBag or near(bag.At.Position, lastBag, 0.4), where .. "o malote pulou")
					lastBag = bag.At.Position
				else
					t.check(at > b.Fly, where .. "o malote sumiu cedo")
				end
				t.eq((bag ~= nil and bag.Open > 0.02) or bag == nil, at > b.Open - 0.02 + 1e-6, where .. "a boca abre na hora do som")
				-- a arma: só depois de abrir; inteira, sem pular nem dar volta de um quadro para o outro; e na mão no fim
				local arm = row.Arm
				t.eq(arm ~= nil, at >= b.Rise, where .. "a arma na hora dela")
				if arm then
					t.check(finite(arm.At) and arm.Scale > 0.1 and arm.Scale < 2 and arm.Glow >= 0 and arm.Glow <= 1, where .. "a arma em ordem")
					t.eq(arm.Held, at >= b.Catch, where .. "na mão só depois de pegar")
					t.check(not lastArm or near(arm.At.Position, lastArm, 0.95), where .. "a arma pulou " .. (if lastArm then (arm.At.Position - lastArm).Magnitude else 0))
					t.check(not lastTurn or (arm.At.LookVector:Dot(lastTurn) > 0.75), where .. "a arma virou de uma vez")
					t.check(not lastSize or math.abs(arm.Scale - lastSize) < 0.3, where .. "o tamanho pulou")
					lastArm, lastTurn, lastSize = arm.At.Position, arm.At.LookVector, arm.Scale
					for label, frame in arm.Frames do
						t.check(MOVES[n] ~= nil and table.find(MOVES[n], label) ~= nil and (frame == false or finite(frame)), where .. "a peça " .. label)
					end
					local g = arm.Glow
					if g > glow + 0.02 then
						flashes += if rising then 0 else 1
						rising = true
					elseif g < glow - 0.02 then
						rising = false
					end
					glow = g
				end
				-- a câmera: acima do chão, longe da pessoa e da arma, do lado certo, sem pular
				local eye, aim, lens = Acts.Cam(n, at, side)
				t.check(finite(CFrame.new(eye)) and finite(CFrame.new(aim)) and lens > 30 and lens < 70, where .. "a câmera em ordem")
				t.check(eye.Y > 1.2 and ((eye - Acts.Person) * FLAT).Magnitude > 3.2, where .. "a câmera em cima da pessoa")
				t.check(eye.X * side > 1.5, where .. "a câmera do lado dela")
				t.check(not lastEye or near(eye, lastEye, 0.75), where .. "a câmera pulou " .. (if lastEye then (eye - lastEye).Magnitude else 0))
				t.check(not lastLens or math.abs(lens - lastLens) < 7.5, where .. "a lente pulou")
				t.check((eye * FLAT).Magnitude > 2.4 or eye.Y > 3.2, where .. "a câmera em cima do malote")
				lastEye, lastLens = eye, lens
				-- o que interessa está no quadro (16:9): o malote até abrir, a arma do começo da graça ao fim
				local target = if at < b.Open and bag then bag.At * Vector3.new(0, 0.85 * bag.Stretch.Y, 0) elseif arm and at > b.Act - 0.1 then arm.At * (center[id] * arm.Scale) else nil
				if target then
					local see = CFrame.lookAt(eye, aim):PointToObjectSpace(target)
					local tall = math.tan(math.rad(lens / 2)) * -see.Z
					t.check(see.Z < -2.2 and math.abs(see.Y) < tall * 0.97 and math.abs(see.X) < tall * 1.6, where .. string.format("fora do quadro: %.2f %.2f de %.2f", see.X, see.Y, tall))
				end
			end
			t.check(flashes <= 3, id .. ": clarões demais: " .. flashes)
			-- a cena é desmontada de uma vez: nada solto à vista nessa hora
			local tail = length - 1 / 60
			t.eq(Acts.At(n, tail, side).Bag, nil, id .. ": o malote já sumiu")
			t.eq(#Acts.Bits(n, tail, false, side), 0, id .. ": nenhum pedacinho sobrou")
			t.eq(#Acts.Rays(n, tail, false, side), 0, id .. ": nenhum feixe sobrou")
		end

		-- ela sobe girando em volta do meio dela, e para no alto (o MIDDLE do RareActs é o do modelo de verdade)
		local top = Acts.At(n, b.Act).Arm
		t.check(near(top.At * (center[id] * top.Scale), Vector3.new(0, 3.15, -0.9), 0.02), `{id}: o meio dela no alto: {top.At * (center[id] * top.Scale)}`)
		t.check(Acts.At(n, b.Rise).Arm.Scale < 0.4 and (Acts.At(n, b.Rise).Arm.At * (center[id] * 0.2)).Y < 1.6, id .. ": sai pequena, da boca do malote")

		-- o lado -1 é o espelho do 1, menos a mão: a direita é sempre a direita
		for i = 0, 80 do
			local at = i / 80 * (b.Fly - 0.06)
			local one, two = Acts.At(n, at, 1), Acts.At(n, at, -1)
			t.check(near(mirrored(one.Bag.At.Position), two.Bag.At.Position), id .. ": o malote espelhado")
			if one.Arm then
				t.check(near(mirrored(one.Arm.At.Position), two.Arm.At.Position) and near(mirrored(one.Arm.At.LookVector), two.Arm.At.LookVector), id .. ": a arma espelhada")
			end
			local eye, aim, lens = Acts.Cam(n, at, 1)
			local eye2, aim2, lens2 = Acts.Cam(n, at, -1)
			t.check(near(mirrored(eye), eye2) and near(mirrored(aim), aim2) and lens == lens2, id .. ": a câmera espelhada")
		end
		local a1, a2 = Acts.At(n, b.Catch + 0.3, 1).Arm, Acts.At(n, b.Catch + 0.3, -1).Arm
		local hold = if n == 1 or n == 3 then Vector3.new(0, 0, 0.55) elseif n == 4 then Vector3.new(0, 0.3, 0) else Vector3.zero
		t.check(near(a1.At * hold, a2.At * hold, 0.01) and (a1.At * hold).X < -0.2 and (a1.At * hold).Y > 4.6, id .. ": erguida pela mão direita, dos dois lados")
		t.check(near((CFrame.new(a1.At * hold) * a1.Grip).Position, a1.At.Position, 0.01), id .. ": o Grip põe a pega na palma")
		t.check(finite(Acts.At(n, -0.5).Bag.At) and Acts.At(n, length + 1).Arm.Held, id .. ": antes e depois da cena não quebra")
		t.check(near(Acts.At(n, 0.7).Bag.At.Position, Acts.At(n, 0.7, 1).Bag.At.Position), id .. ": sem dizer o lado, é o 1")

		-- o corpo dela: poses que existem, na ordem, e cada uma cabe até a outra
		local poses, last = {}, nil
		for i = 0, math.floor(length * 60) do
			local now = Acts.At(n, i / 60).Person
			if now ~= last then
				last = now
				if now then
					table.insert(poses, now)
				end
			end
		end
		t.eq(poses[1], "GiftStart", id .. ": o primeiro tranco assusta")
		t.eq(poses[2], "GiftBack", id .. ": a boca abre e ela recua")
		t.eq(poses[#poses], "RareCatch", id .. ": acaba com a arma erguida")
		for _, pose in poses do
			t.check(Gift[pose] ~= nil or Acts.Clips[pose] ~= nil, id .. ": a pose " .. pose)
		end

		-- os pedacinhos e os feixes cabem no celular; nos gráficos leves são a metade, e os mesmos
		local most, few, rays, thin = 0, 0, 0, 0
		for i = 0, math.floor(length * 20) do
			local at = i / 20
			local bits, less = Acts.Bits(n, at), Acts.Bits(n, at, true)
			local have = {}
			for _, bit in bits do
				t.check(finite(bit.At) and SHAPES[bit.Shape] and bit.At.Position.Y > 0.02 and bit.Size.X > 0 and bit.Size.Y > 0 and bit.Size.Z > 0 and bit.Alpha > 0 and bit.Alpha <= 1, `{id}: pedacinho em ordem ({bit.Kind} em {at})`)
				t.check(type(bit.Color) == "number" and type(bit.Neon) == "boolean" and type(bit.Kind) == "string", id .. ": o pedacinho tem cor, brilho e nome")
				have[bit.Kind .. tostring(bit.At.Position)] = true
			end
			for _, bit in less do
				t.check(have[bit.Kind .. tostring(bit.At.Position)], `{id}: nos leves, só os que já havia ({bit.Kind} em {at})`)
			end
			most, few = math.max(most, #bits), math.max(few, #less)
			local beams = Acts.Rays(n, at)
			for _, ray in beams do
				t.check(finite(CFrame.new(ray[1])) and finite(CFrame.new(ray[2])) and ray[1].Y > 0 and ray[2].Y > 0 and ray[3] > 0 and ray[4] > 0 and ray[6] >= 0 and ray[6] <= 1 and ray[7] <= 1, id .. ": feixe em ordem")
			end
			rays, thin = math.max(rays, #beams), math.max(thin, #Acts.Rays(n, at, true))
		end
		t.check(most >= 20 and most <= 60 and few <= math.ceil(most * 0.62), `{id}: {most} pedacinhos, {few} nos gráficos leves`)
		t.check(rays >= 8 and rays <= 24 and thin < rays, `{id}: {rays} feixes, {thin} nos gráficos leves`)

		-- a poeira: em ordem, com o jeito dela, dentro da cena
		local rows, before = Acts.Dust(n), 0
		t.check(#rows >= 5 and rows[1].T == b.Thud and rows[2].T == b.Open and rows[#rows].T == b.Catch, id .. ": poeira na batida, na abertura e na mão")
		for _, row in rows do
			t.check(row.T >= before and Acts.Puffs[row.Puff] ~= nil and row.At.Y > 0 and row.At.Y < 9, `{id}: a poeira {row.Puff}`)
			before = row.T
		end
		local other = Acts.Dust(n, -1)
		t.check(near(mirrored(rows[3].At), other[3].At) and near(rows[#rows].At, other[#other].At), id .. ": a poeira do outro lado; a da mão não muda")
	end

	-- quanto mais rara, mais tem: mais trancos, mais feixes, mais pedacinhos na abertura e mais tempo de graça ----------------
	local function count(n: number, kind: string): number
		local most = 0
		for i = 0, 100 do
			local many = 0
			for _, bit in Acts.Bits(n, Acts.Beats(n).Open + i / 100) do
				many += if bit.Kind == kind then 1 else 0
			end
			most = math.max(most, many)
		end
		return most
	end
	for _, pair in { { 1, 3 }, { 3, 4 } } do
		local a, b = pair[1], pair[2]
		t.check(count(b, "Pop") > count(a, "Pop"), "mais pedacinhos na abertura")
		t.check(#Acts.Rays(b, Acts.Beats(b).Open + 0.12) > #Acts.Rays(a, Acts.Beats(a).Open + 0.12), "mais feixes na abertura")
		t.check(Acts.Beats(b).Fly - Acts.Beats(b).Act > Acts.Beats(a).Fly - Acts.Beats(a).Act, "mais tempo de graça")
	end

	-- a graça de cada uma acontece na hora que o Beats diz (é a hora do som) --------------------------------------------------
	local function kinds(n: number, at: number): { [string]: number }
		local out = {}
		for _, bit in Acts.Bits(n, at) do
			out[bit.Kind] = (out[bit.Kind] or 0) + 1
		end
		return out
	end
	local function arm(n: number, at: number)
		return Acts.At(n, at).Arm
	end
	-- o pastel bate no óleo nas três, e pula alto entre a segunda e a terceira
	local b = Acts.Beats(1)
	for _, key in { "Hit1", "Hit2", "Hit3" } do
		t.check(arm(1, b[key] - 0.05).At.Position.Y > arm(1, b[key]).At.Position.Y + 0.1 and (kinds(1, b[key] + 0.05).Drop or 0) >= 8, "o pastel espirra óleo em " .. key)
	end
	local function height(at: number): number -- do meio dele (a pega roda junto com a virada)
		local row = arm(1, at)
		return (row.At * (center.RaraPastel * row.Scale)).Y
	end
	local short, tall = height((b.Hit1 + b.Hit2) / 2) - height(b.Hit1), height((b.Hit2 + b.Hit3) / 2) - height(b.Hit2)
	t.check(short > 0.5 and tall > 1.4 and tall > short * 1.7, `o pastel pula, e depois pula alto: {short} e {tall}`)
	-- o picolé finca, congela, e fica fincado até o último pingo
	b = Acts.Beats(2)
	t.check(not kinds(2, b.Hit1 - 0.03).Ice and kinds(2, b.Hit1 + 0.1).Ice and (kinds(2, b.Hit2).Crystal or 0) >= 6, "o gelo cresce quando ele finca")
	t.check(near(arm(2, b.Hit1).At.Position, arm(2, b.Hit3).At.Position, 0.4), "o picolé fica fincado")
	-- o chinelo pisa duas vezes, em dois lugares, e cada pisada deixa a pegada debaixo dele
	b = Acts.Beats(3)
	t.check(not kinds(3, b.Hit1 - 0.02).Print and kinds(3, b.Hit1 + 0.04).Print == 6 and kinds(3, b.Hit2 + 0.04).Print == 12, "uma pegada por pisada")
	for i, key in { "Hit1", "Hit2" } do
		local prints, middle = {}, Vector3.zero
		for _, bit in Acts.Bits(3, b[key] + 0.06) do
			if bit.Kind == "Scorch" then
				table.insert(prints, bit.At.Position)
			end
		end
		middle = prints[i]
		t.check(((middle - arm(3, b[key]).At * Vector3.new(0, 0, -0.18)) * FLAT).Magnitude < 0.35, "a pegada fica debaixo do chinelo em " .. key)
	end
	-- a cabra vem para cima da câmera na cabeçada, recua antes, e a câmera leva o tranco
	b = Acts.Beats(4)
	local eye = Acts.Cam(4, b.Hit2 - 0.3)
	local far, close = (arm(4, b.Hit2 - 0.2).At * Vector3.new(0, 2, 0) - eye).Magnitude, (arm(4, b.Hit2).At * Vector3.new(0, 2, 0) - eye).Magnitude
	t.check(far - close > 3 and close > 1.8, `a cabeçada: de {far} para {close}`)
	local _, _, calm = Acts.Cam(4, b.Hit2 - 0.05)
	local _, _, hit = Acts.Cam(4, b.Hit2 + 0.05)
	t.check(hit > calm + 3 and kinds(4, b.Hit2 + 0.05).Star, "a pancada mexe na lente e solta estrelas")
	-- o estilingue puxa, solta, e o planeta estoura; a pedra some só enquanto está voando, e a borracha é uma só de cada vez
	b = Acts.Beats(5)
	t.check(arm(5, b.Hit2 - 0.03).Frames.Pouch.Position.Z > 1 and math.abs(arm(5, b.Hit2 + 0.2).Frames.Pouch.Position.Z) < 0.15, "a borracha puxa e solta")
	t.check(arm(5, b.Hit2 - 0.02).Frames.Stone ~= false and arm(5, b.Hit2 + 0.02).Frames.Stone == false and arm(5, b.Fly - 0.05).Frames.Stone ~= false, "a pedra vai e volta outra")
	t.check(kinds(5, b.Hit2 + 0.1).Planet == 2 and (kinds(5, b.Hit3 + 0.1).Star or 0) >= 15 and kinds(5, b.Hit3 + 0.1).Planet == 6, "o planeta voa e estoura em estrelas e filhotes")
	for i = 0, 200 do
		local at = b.Rise + 0.05 + i / 200 * (Acts.Length(5) - b.Rise - 0.1)
		local frames = arm(5, at).Frames
		t.eq(frames.Band == false, (kinds(5, at).Band or 0) == 2, "a borracha: a do modelo ou a dos pedacinhos, em " .. at)
	end
	-- o cuco está guardado até a hora, sai no canto, volta, e fica para fora no fim
	b = Acts.Beats(6)
	local function peek(at: number): number
		return arm(6, at).Frames.Cuco.Position.Z
	end
	t.check(peek(b.Hit1 - 0.02) > 0.7 and peek(b.Hit1 + 0.12) < 0.1 and peek(b.Hit2 - 0.05) > 0.6 and peek(b.Fly - 0.05) < 0.1, "o cuco sai, volta e sai")
	t.check((kinds(6, b.Hit1 + 0.3).Note or 0) >= 3, "as notas saem com ele")
	-- a arara abre as asas para os dois lados, igual, e grita com as rodas saindo do bico
	b = Acts.Beats(7)
	local wide = arm(7, b.Hit3 + 0.1).Frames
	local right, left = wide.AsaD * Vector3.new(0.42, 1.02, 0.95), wide.AsaE * Vector3.new(-0.42, 1.02, 0.95)
	t.check(right.X > 1.4 and near(right, mirrored(left), 0.05), "as asas abertas: " .. tostring(right))
	t.check((kinds(7, b.Hit3 + 0.12).Cry or 0) >= 10 and not kinds(7, b.Hit3 - 0.03).Cry, "o grito sai na hora")
	t.check(next(arm(7, Acts.Length(7) - 0.1).Frames) == nil, "na mão, as asas do jeito do modelo")
	-- o porquinho solta moeda em cada tossida, e a bolada no fim; moeda nenhuma entra no chão
	b = Acts.Beats(8)
	t.check(not kinds(8, b.Hit1 - 0.02).Coin and kinds(8, b.Hit1 + 0.12).Coin == 5 and kinds(8, b.Hit2 + 0.12).Coin == 12 and kinds(8, b.Hit3 + 0.5).Coin >= 36, "5, 7 e a bolada")

	-- o movimento dela: quadros em ordem, juntas que existem, e o nome é só daqui ----------------------------------------------
	local known = Body.Clips.HandsUp.Keys[1].Pose
	for name, clip in Acts.Clips do
		t.check(Gift[name] == nil and (Body.Clips[name] == nil or Body.Clips[name] == clip), name .. ": nome só daqui")
		t.eq(clip.Keys[1].T, 0, name .. ": começa no zero")
		t.eq(clip.Keys[#clip.Keys].T, clip.Length, name .. ": acaba no fim")
		t.eq(clip.HoldAt, clip.Length, name .. ": fica na última pose, de arma erguida")
		for i, key in clip.Keys do
			t.check(i == 1 or key.T > clip.Keys[i - 1].T, name .. ": quadros em ordem")
			for part in known do
				t.check(key.Pose[part] ~= nil, `{name}, quadro {i}: falta {part}`)
			end
			for part in key.Pose do
				t.check(known[part] ~= nil, `{name}, quadro {i}: a junta {part} não existe`)
			end
		end
	end
	-- a poeira no jeito do FX.Puff
	for key, p in Acts.Puffs do
		t.check(p.Count > 0 and p.Count <= 30 and p.Life <= 1 and #p.Size == 2 and #p.Color == 3 and string.sub(p.Texture, 1, 11) == "rbxasset://", "a poeira " .. key)
	end
end
