-- DogBox e TossActs: a chegada do cachorro na caixa e o ladrão jogado na rua (sem Roblox; o CFrame é o do @lune/roblox)
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local DogBox = t.require("ReplicatedStorage/Shared/DogBox")
	local DogLook = t.require("ReplicatedStorage/Shared/DogLook")
	local TossActs = t.require("ReplicatedStorage/Shared/TossActs")

	local B = DogBox.Beats
	for level, rig in DogLook.Rigs do
		local before = nil
		for i = 0, math.floor(DogBox.Length * 60) do
			local at = i / 60
			local row = DogBox.At(level, at)
			if row.Caixa then
				t.check(row.Caixa.Position.Y * row.Scale > -0.4, `{rig.Kind} {at}: a caixa entrou no chão`)
			end
			if row.Dog then
				local y = row.Dog.At.Position.Y
				t.check(y > -0.5 and y < 9, `{rig.Kind} {at}: o cachorro na altura {y}`)
				t.check(before == nil or math.abs(y - before) < 1.2, `{rig.Kind} {at}: pulou de {before} para {y} num quadro`)
				before = y
			end
			local eye, look, lens = DogBox.Cam(level, at)
			t.check(eye.Y > 0.8 and (eye - look).Magnitude > 4 and lens > 30 and lens < 70, `{rig.Kind} {at}: a câmera`)
		end
		t.check(DogBox.At(level, 0).Caixa.Position.Y > 20, "ela cai do alto")
		t.check(DogBox.At(level, B.Open - 0.3).Dog == nil, "fechada, ninguém vê o cachorro")
		local peek = DogBox.At(level, B.Jump - 0.3).Dog
		t.check(peek.At.Position.Y + rig.Crown[2] > 4.4 * DogBox.At(level, 0).Scale + 0.5, rig.Kind .. ": a cabeça sai da caixa")
		t.check(DogBox.At(level, DogBox.Length).Caixa == nil, "no fim não há caixa")
		t.check(DogBox.At(level, B.Land + 0.02).Dog.At.Position.Magnitude < 0.2, "e ele cai onde vai morar")
	end

	-- as abas abrem para cima e para fora, uma para cada lado
	local row = DogBox.At(1, B.Open + 0.1)
	local left, right = row.TampaE * roblox.Vector3.new(0, 4.4, 0), row.TampaD * roblox.Vector3.new(0, 4.4, 0)
	t.check(left.X < right.X - 2, "cada aba para o seu lado")

	-- o voo: sai da porta, passa por cima do portão e termina onde o servidor pôs a pessoa
	local T = Config.HomeGuards.Toss
	local first, _, w0 = TossActs.Body(0)
	t.check(math.abs(first.Position.Z - TossActs.Door[3]) < 0.01 and w0 == 1, "sai da porta")
	local over, high = math.huge, 0
	local last = first.Position
	for i = 0, math.floor(TossActs.Length * 60) do
		local cf, pose, weight = TossActs.Body(i / 60)
		local p = cf.Position
		t.check((p - last).Magnitude < 2.6, `o voo pulou em {i / 60}`)
		t.check(p.Y > 0.7, `entrou no chão em {i / 60}`) -- deitada: metade da grossura do corpo
		t.check(weight >= 0 and weight <= 1, "o peso")
		for joint, v in pose do
			t.check(#v == 3 and math.abs(v[1]) < 200, joint)
		end
		if math.abs(p.Z - 34) < 1 then
			over = math.min(over, p.Y)
		end
		high, last = math.max(high, p.Y), p
		local eye, look, lens = TossActs.Cam(i / 60)
		t.check(eye.Y > 1.5 and eye.Z > 45 and lens > 18 and lens < 70 and (eye - look).Magnitude > 4, `a câmera em {i / 60}`)
	end
	t.check(over > 10.5, "por cima do portão: " .. over)
	t.check(high > 16 and high < 26, "a altura do voo: " .. high)
	t.check(math.abs(last.X - T.To[1]) < 0.01 and math.abs(last.Z - T.To[2]) < 0.01, "cai onde o servidor diz")
	t.check(select(3, TossActs.Body(TossActs.Length)) < 0.01, "e solta o corpo no fim")
	t.check(T.At + TossActs.Length <= Config.Combat.KnockTime + 0.25, "acaba junto com o tonto")

	-- dentro: a câmera fica baixa, do lado de quem caiu, olhando para cima
	local fallen, guard = roblox.Vector3.new(3, 260, -20), roblox.Vector3.new(3, 260, -26)
	for i = 0, 10 do
		local eye, look = TossActs.Inside(T.At * i / 10, fallen, guard, 7)
		t.check(eye.Y < guard.Y + 2 and look.Y > guard.Y + 4, "de baixo para cima")
		t.check(eye.Z > guard.Z + 3, "do lado de quem caiu")
	end
end
