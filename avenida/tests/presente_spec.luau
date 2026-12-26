-- A entrega do presente: as juntas das doze embalagens e do pombo-correio (Shared/GiftLook) e a linha do tempo da cena (Shared/GiftActs), só com contas.
return function(t)
	local roblox = require("@lune/roblox")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Look = t.require("ReplicatedStorage/Shared/GiftLook")
	local Acts = t.require("ReplicatedStorage/Shared/GiftActs")

	local NAMES = { "PacPao", "PacSapato", "PacBiscoito", "PacSorvete", "PacPizza", "PacMarmita", "PacFragil", "PacIsopor", "PacFerramenta", "PacBau", "PacCofre", "PacDourado" }
	local BIRD = { "Corpo", "Cabeca", "Bico", "OlhoE", "OlhoD", "AsaE", "AsaD", "PontaE", "PontaD", "Rabo", "PeE", "PeD", "Solto" }
	local FLAT = Vector3.new(1, 0, 1)

	local function v3(p)
		return Vector3.new(p[1], p[2], p[3])
	end
	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end
	local function real(v)
		return v == v and math.abs(v) < 1e4
	end

	-- as juntas --------------------------------------------------------------------------------------------------------------
	t.eq(#Look.Packs, 12, "doze embalagens")
	for _, label in BIRD do
		t.check(Look.Bird.Joints[label] ~= nil, "o pombo tem " .. label)
	end
	for n, look in Look.Packs do
		t.eq(look.Name, NAMES[n], "a embalagem " .. n)
		local kinds = (if look.Open then 1 else 0) + (if look.Fly then 1 else 0) + (if look.Swap then 1 else 0)
		t.eq(kinds, 1, look.Name .. ": abre de um jeito só")
		t.check(look.Joints.Tampa and look.Joints.Corda and look.Joints.Dentro, look.Name .. ": tampa, corda e a piada dentro")
		t.eq(look.Open2 ~= nil, look.Joints.Tampa2 ~= nil, look.Name .. ": a segunda aba tem a junta dela")
		local widest = math.max(look.Box[1], look.Box[2], look.Box[3])
		t.check(widest >= 1.8 and widest <= 3, look.Name .. ": de 1,8 a 3 studs, tem " .. widest)
		t.check(look.Top > 0.4 and look.Hook[2] > look.Top, look.Name .. ": o laço fica acima de onde o pombo pousa")
		local labels = {}
		for _, piece in Look.Get(look.Name) do
			labels[piece.Label] = true
			t.check(look.Joints[piece.Label] ~= nil or piece.Label == "Corpo", look.Name .. ": a peça simples de " .. piece.Label)
		end
		for label in look.Joints do
			t.check(labels[label], look.Name .. ": sem peça simples para " .. label)
		end
	end
	t.check(#Look.Get("PomboCorreio") >= 10, "o pombo tem peças simples")
	t.eq(Look.Get("NaoExiste"), nil, "nome desconhecido: nada")

	-- os tempos --------------------------------------------------------------------------------------------------------------
	for n = 1, 12 do
		local b, before = Acts.Beats(n), 0
		for _, key in { "Drop", "Thud", "Land", "Salute", "Shake", "Burst", "Prize", "Pass", "Catch" } do
			t.check(b[key] > before, `{NAMES[n]}: {key} vem depois`)
			before = b[key]
		end
		t.check(Acts.Length(n) >= 4 and Acts.Length(n) <= 5 and before < Acts.Length(n), "de 4 a 5 segundos")
		t.check(b.Prize - b.Burst >= 0.5, "dá tempo de ver a piada")
	end

	-- a cena inteira, das doze, dos seis jeitos ------------------------------------------------------------------------------
	local grip = v3(Look.Bird.Grip)
	for n, look in Look.Packs do
		local b, length = Acts.Beats(n), Acts.Length(n)
		local name, hook, mouth = look.Name, v3(look.Hook), v3(look.Mouth)
		for s, stage in Acts.Stages do
			local lastPack, lastBird, lastEye, flashes, glow, rising = nil, nil, nil, 0, 0, false
			for i = 0, math.ceil(length * 60) + 6 do
				local at = i / 60
				local row = Acts.At(n, at, stage)
				local where = string.format("%s, jeito %d, em %.2f s: ", name, s, at)
				local pack = row.Pack
				local least = if at < length - 0.2 then 0.6 else 0 -- (no fim ele encolhe até sumir)
				t.check(finite(pack.At) and real(pack.Scale.X) and pack.Scale.X > least and pack.Scale.Y > least and pack.Scale.X < 1.4 and pack.Scale.Y < 1.4, where .. "o pacote em ordem")
				t.check(pack.Loose >= 0 and pack.Loose <= 1, where .. "a corda some aos poucos")
				for label, frame in pack.Frames do
					t.check(look.Joints[label] ~= nil and (frame == false or finite(frame)), where .. "a junta " .. label)
				end
				-- nenhum canto da caixa entra no chão, e a posição não pula
				local low = math.huge
				for _, x in { -0.5, 0.5 } do
					for _, z in { -0.5, 0.5 } do
						low = math.min(low, (pack.At * Vector3.new(x * look.Box[1] * pack.Scale.X, 0, z * look.Box[3] * pack.Scale.Z)).Y)
					end
				end
				t.check(low > -0.08, where .. "o pacote no chão: " .. low)
				t.check(at < b.Thud or low < 0.75, where .. "depois da batida ele não sai voando")
				t.check(not lastPack or (pack.At.Position - lastPack).Magnitude < 0.75, where .. "o pacote pulou")
				lastPack = pack.At.Position
				-- o pombo
				local bird = row.Bird
				if bird then
					for _, label in BIRD do
						t.check(bird.Frames[label] and finite(bird.Frames[label]), where .. "o pombo: " .. label)
					end
					local feet = bird.At * grip
					t.check(finite(bird.At) and feet.Y > 0.3, where .. "o pombo acima do chão")
					t.check(not lastBird or (feet - lastBird).Magnitude < (if at > b.Burst then 2.2 else 0.8), where .. "o pombo pulou") -- (no estouro ele vai mesmo longe)
					lastBird = feet
					if at > b.Land and at < b.Burst then
						local top = pack.At * Vector3.new(0, look.Top * pack.Scale.Y, 0)
						t.check((feet - top).Magnitude < 0.02, where .. "os pés dele no pacote")
					end
				else
					lastBird = nil
				end
				-- a corda vai do pé dele ao laço
				if at <= b.Drop then
					t.check(row.Rope and (row.Rope[1] - bird.At * grip).Magnitude < 0.03 and (row.Rope[2] - pack.At * hook).Magnitude < 0.03, where .. "a corda presa nas duas pontas")
				elseif at > b.Thud then
					t.eq(row.Rope, nil, where .. "a corda acabou")
				end
				-- a piada só aparece no estouro; a corda não fica para trás
				t.eq(pack.Frames.Dentro == false, at <= b.Burst, where .. "a piada escondida até o estouro")
				t.check(at < b.Burst or pack.Frames.Corda == false, where .. "a corda já caiu")
				-- o prêmio sai da boca da embalagem, sobe, e chega no peito da pessoa
				local prize = row.Prize
				t.eq(prize ~= nil, at >= b.Prize and at < b.Catch, where .. "o prêmio na hora dele")
				if prize then
					t.check(prize.Scale >= 0 and prize.Scale < 1.3 and prize.Wide > 0 and prize.Wide <= 1 and prize.At.Y > mouth.Y - 0.15, where .. "o prêmio em ordem")
				end
				-- o clarão: no máximo três na cena inteira
				local g = if row.Glow then row.Glow.Alpha else 0
				t.check(g >= 0 and g <= 1, where .. "a luz")
				if g > glow + 0.02 then
					flashes += if rising then 0 else 1
					rising = true
				elseif g < glow - 0.02 then
					rising = false
				end
				glow = g
				-- a câmera: acima do chão, longe da pessoa, sem pular
				local eye, aim, lens = Acts.Cam(n, at, stage)
				t.check(finite(CFrame.new(eye)) and finite(CFrame.new(aim)) and lens > 30 and lens < 65, where .. "a câmera em ordem")
				t.check(eye.Y > 1.2 and ((eye - Acts.Person) * FLAT).Magnitude > 3.2, where .. "a câmera em cima da pessoa")
				t.check(eye.X * stage.Side > 0, where .. "a câmera do lado dela")
				t.check(not lastEye or (eye - lastEye).Magnitude < 0.75, where .. "a câmera pulou")
				lastEye = eye
				-- o que interessa está no quadro (16:9), e a pessoa não tapa
				local target = if prize then prize.At elseif at < b.Land then pack.At * Vector3.new(0, look.Top / 2, 0) else pack.At * Vector3.new(0, look.Top * 0.75, 0)
				if at > 0.1 and at < b.Catch - 0.1 then
					local seen = CFrame.lookAt(eye, aim):PointToObjectSpace(target)
					local tall = math.tan(math.rad(lens / 2)) * -seen.Z
					t.check(seen.Z < -2 and math.abs(seen.Y) < tall * 0.98 and math.abs(seen.X) < tall * 1.6, where .. "fora do quadro")
				end
				if at > 0.4 and at < b.Catch - 0.36 then
					local ray, to = (target - eye) * FLAT, (Acts.Person - eye) * FLAT
					local u = math.clamp(ray:Dot(to) / ray:Dot(ray), 0, 1)
					t.check((to - ray * u).Magnitude > 1.7, where .. "a pessoa tapa o pacote: " .. (to - ray * u).Magnitude)
				end
			end
			t.check(flashes <= 3, name .. ": clarões demais: " .. flashes)

			-- a cena é desmontada de uma vez: nada pode estar à vista nessa hora. E a passada torta: entra pela beirada, dá para ver, e sai pelo alto
			local function onScreen(at: number): boolean -- o meio do pombo no quadro (16:9), com meio pombo de folga
				local bird = Acts.At(n, at, stage).Bird
				if not bird then
					return false
				end
				local eye, aim, lens = Acts.Cam(n, at, stage)
				local seen = CFrame.lookAt(eye, aim):PointToObjectSpace(bird.At * Vector3.new(0, 1.1, 0))
				local tall = math.tan(math.rad(lens / 2)) * -seen.Z
				return seen.Z < 0 and math.abs(seen.Y) < tall + 0.6 and math.abs(seen.X) < tall * 16 / 9 + 0.6
			end
			local tail, way = length - 1 / 60, name .. ", jeito " .. s .. ": "
			t.check(Acts.At(n, tail, stage).Pack.Scale.Magnitude < 0.2, way .. "a embalagem some antes de a cena acabar")
			t.check(not onScreen(tail), way .. "o pombo já saiu do quadro no fim")
			for _, bit in Acts.Bits(n, tail, stage) do
				t.check(bit.Alpha < 0.1 or bit.Kind == "Star", way .. "sobrou no fim: " .. bit.Kind)
			end
			local seconds, came = 0, nil
			for i = math.ceil((b.Burst + 1) * 60), math.floor(length * 60) do
				if onScreen(i / 60) then
					came = came or i / 60
					seconds += 1 / 60
				end
			end
			t.check(seconds > 0.6, way .. "dá para ver a passada: " .. seconds)
			t.check(came and not onScreen(came - 1 / 60) and Acts.At(n, came - 1 / 60, stage).Bird ~= nil, way .. "ele entra pela beirada, não aparece do nada")
		end

		-- a tampa abre do jeito dela, para o lado certo, e fica
		local late = Acts.At(n, b.Burst + 1.6)
		if look.Open then
			for label, open in { Tampa = look.Open, Tampa2 = look.Open2 } do
				local frame = late.Pack.Frames[label]
				local want = CFrame.fromAxisAngle(Vector3.new(open[1], open[2], open[3]), math.rad(open[4]))
				t.check((frame.LookVector - want.LookVector).Magnitude + (frame.UpVector - want.UpVector).Magnitude < 0.05, `{name}: a {label} abre {open[4]} graus`)
				t.check((frame * v3(look.Joints[label]) - v3(look.Joints[label])).Magnitude < 0.01, name .. ": a dobradiça não sai do lugar")
			end
		elseif look.Fly then
			local center = late.Pack.Frames.Tampa * v3(look.Joints.Tampa)
			t.check((center - Vector3.new(look.Rest[1], look.Rest[2], look.Rest[3])).Magnitude < 0.02, name .. ": a tampa cai no lugar dela")
			local top = 0
			for i = 0, 40 do
				top = math.max(top, (Acts.At(n, b.Burst + i / 40).Pack.Frames.Tampa * v3(look.Joints.Tampa)).Y)
			end
			t.check(top > look.Joints.Tampa[2] + 1.6, name .. ": a tampa voa alto: " .. top)
		else
			t.eq(late.Pack.Frames.Tampa, false, name .. ": a trouxa vira o pano aberto")
		end
		t.check(late.Pack.Frames.Dentro.Position.Magnitude < 0.03, name .. ": a piada para no lugar dela")

		-- o prêmio
		t.check((Acts.At(n, b.Prize).Prize.At - mouth).Magnitude < 0.05, name .. ": o prêmio sai da boca")
		local last = Acts.At(n, b.Catch - 1e-3).Prize.At
		t.check(((last - Acts.Person) * FLAT).Magnitude < 1 and last.Y > 2 and last.Y < 4, name .. ": o prêmio chega no peito da pessoa")
		local peak = Acts.At(n, b.Prize + 0.6).Prize
		t.check(peak.At.Y > math.max(look.Joke, look.Top) + 0.6 and peak.Scale > 0.9 and peak.Wide > 0.97, name .. ": o prêmio para no alto, grande e de frente")

		-- os pedacinhos e os feixes cabem no celular, e os gráficos leves fazem menos
		local most, few, rays, thin = 0, 0, 0, 0
		for i = 0, 100 do
			local at = i / 20
			local bits, less = Acts.Bits(n, at), Acts.Bits(n, at, nil, true)
			for _, bit in bits do
				t.check(finite(bit.At) and bit.At.Position.Y > 0 and bit.Size.X > 0 and bit.Alpha >= 0 and bit.Alpha <= 1, name .. ": pedacinho em ordem")
			end
			most, few = math.max(most, #bits), math.max(few, #less)
			local beams = Acts.Rays(n, at)
			for _, ray in beams do
				t.check(finite(CFrame.new(ray[1])) and finite(CFrame.new(ray[2])) and ray[6] >= 0 and ray[6] <= 1 and ray[7] <= 1, name .. ": feixe em ordem")
			end
			rays, thin = math.max(rays, #beams), math.max(thin, #Acts.Rays(n, at, nil, true))
		end
		t.check(most >= 20 and most <= 60 and few <= math.ceil(most * 0.6), `{name}: {most} pedacinhos, {few} nos gráficos leves`)
		t.check(rays >= 8 and rays <= 24 and thin < rays, `{name}: {rays} feixes, {thin} nos gráficos leves`)
	end

	-- o pombo: a continência é com a asa direita, na altura do quepe; e na dourada ele sobe de carona na tampa
	local b = Acts.Beats(1)
	local proud = Acts.At(1, b.Salute + 0.3).Bird
	local joint = Look.Bird.Joints
	local right, left = proud.Frames.PontaD * v3(joint.PontaD), proud.Frames.PontaE * v3(joint.PontaE)
	t.check(right.Y > left.Y + 0.2, "a direita sobe para a continência")
	local ride = Acts.At(12, b.Burst + 0.25)
	local lid = (ride.Pack.At * ride.Pack.Frames.Tampa) * Vector3.new(0, Look.Packs[12].Top, 0)
	t.check((ride.Bird.At * grip - lid).Magnitude < 0.15 and lid.Y > 4, "de carona na tampa da caixa dourada")
	t.check(Acts.At(1, b.Burst + 0.55).Bird.At.Position.Y > 9, "nas outras ele já foi longe")
	-- o corpo da pessoa: quadros em ordem, juntas que existem, a sola perto do chão; no estouro nenhum braço vai para a frente (tapava a caixa)
	local Clips, Body = t.require("ReplicatedStorage/Shared/GiftClips"), t.require("ReplicatedStorage/Shared/BodyClips")
	local known = Body.Clips.HandsUp.Keys[1].Pose
	local above = { Waist = true, Neck = true, RightShoulder = true, RightElbow = true, LeftShoulder = true, LeftElbow = true }
	for name, clip in Clips do
		t.check(Body.Clips[name] == nil or Body.Clips[name] == clip, name .. ": nome só daqui") -- (a tela junta estes aos do jogo: BodyClips.Add)
		t.eq(clip.Keys[1].T, 0, name .. ": começa no zero")
		t.eq(clip.Keys[#clip.Keys].T, clip.Length, name .. ": acaba no fim")
		for i, key in clip.Keys do
			t.check(i == 1 or key.T > clip.Keys[i - 1].T, name .. ": quadros em ordem")
			for part in if name == "GiftSee" then above else known do -- olhando o pombo chegar, só da cintura para cima
				t.check(key.Pose[part] ~= nil, `{name}, quadro {i}: falta {part}`)
			end
			for part in key.Pose do
				t.check((if name == "GiftSee" then above else known)[part] ~= nil, `{name}, quadro {i}: a junta {part} não é daqui`)
			end
			t.check(name == "GiftStart" or (key.Pose.RightShoulder[1] <= 5 and key.Pose.LeftShoulder[1] <= 5), name .. ": os braços ficam do lado do corpo, fora da frente do pacote")
		end
	end
	t.check(Clips.GiftSee.Length <= b.Thud and Clips.GiftStart.Length <= b.Land - b.Thud + 0.1 and Clips.GiftBack.Length <= b.Catch - b.Burst, "um movimento acaba antes do outro")
	-- o som das asas (art/sons/entrega.py, FLAPS) desce junto com a asa do pombo que chega
	local heard = 0
	for at in string.gmatch(string.match(t.readFile("avenida/art/sons/entrega.py"), "\nFLAPS = %[([^%]]+)%]"), "[%d%.]+") do
		local function tip(s: number): number
			return (Acts.At(1, s).Bird.Frames.AsaE * v3(joint.PontaE)).Y
		end
		local s = tonumber(at) :: number
		t.check(tip(s - 0.02) - tip(s + 0.02) > 0.2, "a asa desce em " .. at .. " s")
		heard += 1
	end
	t.eq(heard, 8, "as batidas do som das asas")
	-- a poeira no jeito do FX.Puff
	for _, key in { "Thud", "Burst", "Shine" } do
		local p = Acts.Puffs[key]
		t.check(p.Count > 0 and p.Life <= 1 and #p.Size == 2 and #p.Color == 3 and string.sub(p.Texture, 1, 11) == "rbxasset://", "a poeira " .. key)
	end
end
