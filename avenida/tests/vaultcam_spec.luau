-- A câmera de segurança (Shared/VaultCamRules e o Config.VaultCam): quando a TV aparece, o chuvisco, a imagem que encolhe e a porta do cofre
return function(t)
	local R = t.require("ReplicatedStorage/Shared/VaultCamRules")
	local Clips = t.require("ReplicatedStorage/Shared/BodyClips")
	local V = t.require("ReplicatedStorage/Shared/Config").VaultCam

	t.eq(R.May(V.Near + 1, 100, nil), true)
	t.eq(R.May(V.Near - 1, 100, nil), false, "do lado do cofre a pessoa vê ao vivo")
	t.eq(R.May(200, 100, 100 - V.Every + 1), false)
	t.eq(R.May(200, 100, 100 - V.Every), true)
	t.check(V.Life <= 3.5, "uns 3 segundos")

	t.eq(R.Static(0), 1, "liga no chuvisco")
	t.check(R.Static(V.On) < 0.2 and R.Static(1) < 0.2, "e limpa")
	t.check(R.Static(1.92) > 0.6, "soluça quando ele repara na câmera")
	local x, y = R.Squash(1)
	t.check(x == 1 and y == 1, "imagem inteira")
	x, y = R.Squash(V.Life - V.Off * 0.45)
	t.check(x == 1 and y < 0.2, "vira uma linha")
	x = R.Squash(V.Life)
	t.eq(x, 0, "e some no meio")
	t.check(R.Rec(0) and not R.Rec(0.6) and R.Rec(0.9), "o REC pisca")

	local O = V.Open
	t.eq(R.Door(0), 0)
	t.eq(R.Door(O.Life), 0, "a porta fecha sozinha")
	t.check(math.abs(R.Door(O.Time) - O.Turn) < 1e-6 and R.Door(O.Time * 0.75) > O.Turn, "abre com um pulo")
	local before = R.Door(O.Life - O.Time)
	for i = 1, 10 do
		local now = R.Door(O.Life - O.Time + O.Time * i / 10)
		t.check(now <= before + 1e-6, "fechando, nunca volta a abrir")
		before = now
	end

	-- o que o ladrão faz: começa com a mão no cofre, olha para a lente e termina acenando
	local clip = V.Clip
	t.eq(clip.Keys[1].T, 0)
	t.eq(clip.Keys[#clip.Keys].T, clip.Length)
	t.eq(clip.Length, V.Life)
	for i = 2, #clip.Keys do
		t.check(clip.Keys[i].T > clip.Keys[i - 1].T, "quadros em ordem")
	end
	local grab, bye = Clips.Sample(clip, 0.1), Clips.Sample(clip, 2.32)
	t.check(math.deg(grab.RightShoulder[1]) < 100 and math.deg(bye.RightShoulder[1]) > 150, "a mão sobe para o tchau")
	t.check(math.deg(grab.Neck[2]) < 12 and math.deg(bye.Neck[2]) + math.deg(bye.Waist[2]) > 30, "a cabeça vira para a câmera")
	local swing = math.deg(Clips.Sample(clip, 2.54).RightShoulder[3]) - math.deg(bye.RightShoulder[3])
	t.check(swing > 20, "a mão balança")
end
