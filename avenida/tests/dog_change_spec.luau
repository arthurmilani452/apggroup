-- DogChange: o biscoito de ouro e a transformação do cachorro (sem Roblox; o CFrame é o do @lune/roblox)
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local V = roblox.Vector3
	local DogLook = t.require("ReplicatedStorage/Shared/DogLook")
	local DogMoves = t.require("ReplicatedStorage/Shared/DogMoves")
	local DogChange = t.require("ReplicatedStorage/Shared/DogChange")
	local B, Length = DogChange.Beats, DogChange.Length

	t.check(0 < B.Bite and B.Bite < B.Rise and B.Rise < B.Born and B.Born < B.Land and B.Land < B.Pose and B.Pose + 1 < Length, "as horas em ordem")
	t.check(Length >= 4.5 and Length <= 5.5, "dura de 4,5 a 5,5 s")

	-- a altura da sola mais baixa das quatro patas
	local function sole(level: number, at: any, frames: any): number
		local rig, low = DogLook.Rigs[level], math.huge
		for i, label in { "PataFE", "PataFD", "PataTE", "PataTD" } do
			local joint, s = rig.Joints[label], if i <= 2 then 0 else 2
			for _, z in { -rig.Soles[1 + s], rig.Soles[2 + s] } do
				low = math.min(low, (at * frames[label] * V.new(joint[1], 0, joint[3] + z)).Y)
			end
		end
		return low
	end

	local function light(spark: any, label: string)
		t.check(spark.Size > 0 and spark.Size < 20 and spark.Alpha >= 0 and spark.Alpha <= 1, `{label}: luz fora da conta ({spark.Size}, {spark.Alpha})`)
	end

	local most, few = 0, 0
	-- um filme inteiro de um para o outro
	local function watch(from: number, to: number)
		local who = `{DogLook.Rigs[from].Kind} -> {DogLook.Rigs[to].Kind}`
		local last = nil
		for i = 0, math.ceil(Length * 60) do
			local at = i / 60
			local label = `{who} em {math.round(at * 100) / 100}`
			local row = DogChange.At(from, to, at)
			t.check((row.Old == nil) ~= (row.New == nil), label .. ": sempre um cachorro, e um só")
			t.eq(row.New ~= nil, at >= B.Born, label .. ": quem está na cena")
			local dog, level = row.Old or row.New, if row.Old then from else to
			for key in dog.Pose do
				t.check(DogMoves.Keys[key] ~= nil, `{label}: {key} não é da pose`)
			end
			t.check(dog.Scale >= 0.79 and dog.Scale <= 1.12, label .. ": o tamanho")
			local frames = DogMoves.Frames(level, dog.Pose)
			local head = dog.At * DogMoves.Mouth(level, frames)
			t.check(head.X == head.X and dog.At.Position.Y < 4, label .. ": a conta fecha")
			if dog.Scale == 1 then
				local low = sole(level, dog.At, frames)
				t.check(low > -0.2, `{label}: a pata entrou na grama ({low})`)
				local grounded = at > 0.15 and at < 0.5 or at > 1.12 and at < B.Rise or at > B.Land + 0.25 and at < B.Pose
				t.check(not grounded or low < 0.12, `{label}: a pata saiu da grama ({low})`)
			end
			-- a câmera: fora do chão, de perto, com ele no quadro
			local eye, look, lens = DogChange.Cam(from, to, at)
			t.check(eye.Y > 0.7 and lens >= 35 and lens <= 60, label .. ": a câmera")
			local middle = dog.At.Position + V.new(0, 1.2, 0)
			t.check((eye - middle).Magnitude > 4 and (eye - middle).Magnitude < 15, label .. ": a distância")
			local off = math.deg(math.acos(math.clamp((look - eye).Unit:Dot((middle - eye).Unit), -1, 1)))
			t.check(off < lens / 2, `{label}: ele saiu do quadro ({off} graus)`)
			-- nada pula de um quadro para o outro
			if last and last.level == level and last.old == (row.Old ~= nil) then
				t.check((dog.At.Position - last.at.Position).Magnitude < 0.45, label .. ": o corpo pulou")
				t.check(math.abs(dog.Scale - last.scale) < 0.09, label .. ": o tamanho pulou")
				local near = (last.at:PointToObjectSpace(last.head.Position) - dog.At:PointToObjectSpace(head.Position)).Magnitude
				t.check(near < 0.62, `{label}: a cabeça pulou ({near})`)
				t.check((eye - last.eye).Magnitude < 0.4 and (look - last.look).Magnitude < 0.45, label .. ": a câmera pulou")
			end
			last = { level = level, old = row.Old ~= nil, at = dog.At, scale = dog.Scale, head = head, eye = eye, look = look }
			for _, one in { row.Glow or false, row.Ring or false } do
				if one then
					light(one, label)
				end
			end
			local kept = 0
			for _, one in row.Sparks do
				light(one, label)
				kept += if one.Extra then 0 else 1
			end
			most, few = math.max(most, #row.Sparks), math.max(few, kept)
			t.check(kept >= #row.Sparks // 3, `{label}: com os gráficos leves ainda tem faísca ({kept} de {#row.Sparks})`)
			-- a luz forte é só no clarão: na pose, ele aparece com as cores dele
			t.check(at < B.Pose or not row.Glow or row.Glow.Alpha <= 0.3, label .. ": luz demais na pose")
			t.check(at < Length - 0.12 or not (row.Glow or row.Ring) and #row.Sparks == 0, label .. ": acaba limpo")
		end
		-- o clarão tampa a troca: os dois cabem na bola, que está cheia
		for _, at in { B.Born - 1 / 120, B.Born } do
			local row = DogChange.At(from, to, at)
			local dog, level = row.Old or row.New, if row.Old then from else to
			t.check(row.Glow.Alpha > 0.97, who .. ": a bola cheia na troca")
			local frames = DogMoves.Frames(level, dog.Pose)
			for name, joint in DogLook.Rigs[level].Joints do
				local place = frames[name] and frames[name] * V.new(joint[1], joint[2], joint[3])
				if place then
					t.check(((dog.At * (place * dog.Scale)) - row.Glow.At).Magnitude < row.Glow.Size / 2, `{who}: {name} para fora do clarão`)
				end
			end
		end
		local done = DogChange.At(from, to, Length).New
		t.check(done.At.Position.Magnitude < 0.08 and done.Scale == 1 and done.At.LookVector.Z < -0.999, who .. ": acaba onde mora, de frente")
	end
	for level in DogLook.Rigs do
		watch(1 + level % 5, level)
		watch(level, 1 + (level + 5) % 10)
	end
	t.check(most <= DogChange.Sparks and few <= 0.55 * DogChange.Sparks, `até {DogChange.Sparks} faíscas de uma vez, e metade com os gráficos leves (teve {most} e {few})`)

	------------------------------------------------ o biscoito: vem de longe, acaba na boca dele e some mastigado
	for level, rig in DogLook.Rigs do
		local first, bite = DogChange.At(level, 7, 0).Biscuit, DogChange.At(level, 7, B.Bite)
		t.check(first.Position.Z < -6 and first.Position.Y > 1.5, rig.Kind .. ": o biscoito vem de longe")
		local mouth = bite.Old.At * DogMoves.Mouth(level, DogMoves.Frames(level, bite.Old.Pose))
		t.check((bite.Biscuit.Position - mouth.Position).Magnitude < 0.05, rig.Kind .. ": abocanha no ar")
		t.check(sole(level, bite.Old.At, DogMoves.Frames(level, bite.Old.Pose)) > 0.4, rig.Kind .. ": pulando")
		local last = first.Position
		for i = 1, 60 * 2 do
			local cookie = DogChange.At(level, 7, i / 60).Biscuit
			if cookie then
				t.check((cookie.Position - last).Magnitude < 0.6, `{rig.Kind}: o biscoito pulou em {i / 60}`)
				last = cookie.Position
			else
				t.check(i / 60 > B.Bite + 0.4 and i / 60 < B.Rise, rig.Kind .. ": some só depois de mastigado")
				break
			end
		end
		t.check(DogChange.At(level, 7, B.Rise).Biscuit == nil, rig.Kind .. ": engoliu antes de subir")
	end

	------------------------------------------------ cada um faz a pose dele
	local function pose(level: number, after: number): any
		return DogChange.At(1, level, B.Pose + after)
	end
	t.check(pose(1, 0.12).New.Pose.Jaw > 0.9 and pose(1, 0.48).New.Pose.Jaw > 0.9 and pose(1, 0.3).New.Pose.Jaw < 0.5, "os de sempre dão dois latidos")
	local turns, side = 0, 0
	for i = 0, 60 do
		local z = pose(6, i / 60).New.Pose.HeadZ
		if math.abs(z) > 12 and math.sign(z) ~= side then
			turns, side = turns + 1, math.sign(z)
		end
	end
	t.check(turns >= 6, `o Cristal se sacode ({turns} vezes)`)
	local angel = pose(7, 0.6).New
	t.check(angel.At.Position.Y > 0.4 and angel.Pose.Wing > 0.55 and angel.Pose.Lids < 0.1, "o Anjo flutua de asa aberta e olho fechado")
	local fire, hot = pose(8, 0.25), 0
	for _, one in fire.Sparks do
		hot += if one.At.Z < fire.New.At.Position.Z - 1.2 then 1 else 0
	end
	t.check(fire.New.Pose.Jaw > 0.9 and hot > 25, `o Bafo de Fogo solta fogo pela frente ({hot})`)
	t.check(pose(8, 0.54).New.At.Position.Y > 0.2 and pose(8, 0.54).New.Pose.Lids > 0.95, "e leva um susto com ele")
	t.check(pose(9, 0.16).New.Pose.FD > 40 and pose(9, 0.29).New.Pose.FD < 5 and pose(9, 0.29).Ring and pose(9, 0.64).Ring, "o Carneiro bate a pata e o chão acende")
	local howl = pose(10, 0.6)
	t.check(howl.New.Pose.HeadX + howl.New.Pose.Pitch > 45 and howl.Glow.At.Y > DogLook.Rigs[10].Crown[2] + 0.3, "o Galáxia uiva para a lua")
	for _, one in howl.Sparks do
		t.check(one.Size < 0.5 or not one.Extra, "a lua aparece com qualquer gráfico")
	end

	------------------------------------------------ o biscoito em peças simples, enquanto o modelo não sobe
	local pieces, low, high = DogChange.Get("BiscoitoOuro"), V.new(9, 9, 9), V.new(-9, -9, -9)
	t.check(DogChange.Get("Outro") == nil, "só ele")
	for _, piece in pieces do
		t.check(piece.Label == "Biscoito" and piece.Shape == "Ball" and #piece.At == 3 and #piece.Size == 3 and #piece.Turn == 3 and piece.Color <= 0xFFFFFF, "a peça")
		for i, axis in { "X", "Y", "Z" } do
			t.check(piece.Size[i] > 0.2 and math.abs(piece.At[i]) + piece.Size[i] / 2 <= 0.75, `a peça cabe no biscoito ({axis})`)
		end
		low = low:Min(V.new(piece.At[1] - piece.Size[1] / 2, piece.At[2] - piece.Size[2] / 2, 0))
		high = high:Max(V.new(piece.At[1] + piece.Size[1] / 2, piece.At[2] + piece.Size[2] / 2, 0))
	end
	t.check(math.abs(high.X - low.X - 1.34) < 0.1 and math.abs(high.Y - low.Y - 0.875) < 0.1, "do tamanho do modelo")
end
