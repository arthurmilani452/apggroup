-- o desenhinho em cima da cabeça de quem é da cidade (Shared/MoodRules, Config.Mood)
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/MoodRules")
	local M = Config.Mood
	local function can(over: { [string]: any }): boolean
		local s: any = { Now = 100, Quiet = 0, Showing = false, Dist = 10, Busy = false, Chased = false }
		for k, v in over do
			s[k] = v
		end
		return R.Can(s, M)
	end
	t.check(can({}), "de perto, sem nada na tela: aparece")
	t.check(not can({ Showing = true }), "um de cada vez")
	t.check(not can({ Quiet = 101 }), "com o respiro entre dois")
	t.check(not can({ Dist = M.Far + 1 }), "de longe, não")
	t.check(not can({ Busy = true }), "nunca no meio de uma cena")
	t.check(not can({ Chased = true }), "fugindo: o povo da rua não aparece")
	t.check(can({ Chased = true, Chase = true }), "fugindo: quem persegue, sim")
	t.check(can({ Showing = true, Quiet = 101, Sure = true }), "o '?' de quem se perdeu no labirinto passa na frente: é ele que conta que deu certo")
	t.check(not can({ Busy = true, Sure = true }) and not can({ Dist = M.Far + 1, Sure = true }), "mas nem ele no meio de uma cena, nem de longe")
	t.check(M.Gap >= 5 and M.Time <= 1.5, "raro e curto: a tela fica limpa")

	-- pequeno em toda tela: do celular deitado ao computador
	for _, scale in { 0.55, 0.8, 1, 1.25 } do
		local px = R.Pixels(scale, M)
		t.check(px >= M.Least and px <= M.Most, ("%d px na escala %.2f"):format(px, scale))
	end
	t.check(M.Most <= 56, "nunca maior que um botão")

	-- entra passando um pouco do ponto, fica do tamanho certo e some
	local s0, _, a0 = R.Look(0, M, false)
	local s1, r1, a1 = R.Look(M.Time * 0.6, M, false)
	local _, r2, a2 = R.Look(M.Time, M, false)
	t.check(s0 < 0.05 and a0 == 0, "nasce pequeno")
	t.check(math.abs(s1 - 1) < 1e-6 and a1 == 0, "no meio, inteiro")
	t.check(a2 == 1 and r2 > r1, "sobe e some")
	local peak = 0
	for i = 0, 20 do
		peak = math.max(peak, (R.Look(M.In * i / 20, M, false)))
	end
	t.check(peak > 1 and peak < 1.2, ("o pulinho passa um pouco do ponto (%.2f)"):format(peak))
	local s3, r3 = R.Look(0, M, true)
	t.check(s3 == 1 and r3 == 1, "menos movimento: sem pulinho")

	for kind, name in M.Icons do
		t.check(string.match(name, "^mood_%l+$") ~= nil or kind == "Bronca" and name == "cao_bronca", kind .. ": " .. name) -- a do cachorro da casa é da família dele
	end
end
