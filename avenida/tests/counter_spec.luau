--[[
	O que o atendente do balcão decide (Shared/CounterRules) e onde ele fica:
	- cumprimenta quem chega, uma vez só; de novo só depois de a pessoa ir embora por um tempo;
	- o assalto começa: susto, se esconde, espia de vez em quando, e só levanta quando acaba e o ladrão foi embora;
	- numa cena nesta tela não faz nada de novo; e o lugar é atrás do balcão, dos dois lados da avenida, virado para a rua.
]]
local SHARED = "ReplicatedStorage/Shared/"
return function(t)
	local Config, R = t.require(SHARED .. "Config"), t.require(SHARED .. "CounterRules")
	local C = Config.Counter
	local function long(kind: string): number
		return C.Time[kind]
	end
	-- anda no tempo e guarda o que ele começou a fazer, com a hora
	local function run(c: any, from: number, seconds: number, see: (number) -> any): { { any } }
		local out = {}
		for k = 1, math.round(seconds * 20) do
			local now = from + k / 20
			local s = see(now - from)
			local kind = R.Step(c, now, { Danger = s.Danger == true, By = s.By, Who = s.Who, Film = s.Film == true }, C, long, function() return 0.5 end)
			if kind then
				table.insert(out, { kind, now - from })
			end
		end
		return out
	end
	local function names(list: { { any } }): string
		local out = {}
		for _, row in list do
			table.insert(out, row[1])
		end
		return table.concat(out, " ")
	end

	-- chegou alguém: um cumprimento e volta à mania; ficando ali, nenhum outro
	local c = R.New(0)
	t.eq(names(run(c, 0, 5, function() return {} end)), "", "sozinho, fica na mania dele")
	t.eq(names(run(c, 5, 60, function() return { Who = 7 } end)), "Greet Idle", "quem chega é cumprimentado uma vez, mesmo ficando ali")
	t.eq(names(run(c, 65, 10, function(at) return { Who = if at > 5 then 7 else nil } end)), "", "saiu e voltou logo: nada")
	t.eq(names(run(c, 75, C.Again + 10, function(at) return { Who = if at > C.Again + 5 then 7 else nil } end)), "Greet Idle", "voltou depois de um tempo: de novo")
	t.eq(names(run(c, 200, 4, function() return { Who = 8 } end)), "Greet Idle", "outra pessoa: o dela")
	t.eq(names(run(R.New(0), 0, 5, function() return { Who = 9, Film = true } end)), "", "no meio de uma cena não cumprimenta")

	-- o assalto: a pessoa 7 rouba por 4 s, o alarme toca por mais 10 e ela foge na hora
	c = R.New(0)
	local list = run(c, 0, 40, function(at)
		return { Danger = at < 14, By = if at < 4 then 7 else nil, Who = if at < 4 then 7 else nil }
	end)
	t.eq(list[1][1], "Scare", "leva o susto"); t.check(list[1][2] < 0.11, "na hora")
	t.eq(list[2][1], "Hide"); t.check(math.abs(list[2][2] - list[1][2] - C.Time.Scare) < 0.11, "e se encolhe assim que o susto acaba")
	t.eq(list[3][1], "Peek", "depois espia")
	t.check(list[3][2] - list[2][2] >= C.Peek[1] - 0.06 and list[3][2] - list[2][2] <= C.Peek[2] + 0.06, "de tempos em tempos")
	local last = list[#list]
	t.eq(list[#list - 1][1] .. " " .. last[1], "Rise Idle", "acabou: levanta e volta à mania")
	t.check(list[#list - 1][2] >= 14 + C.Calm - 0.06 and list[#list - 1][2] <= 14 + C.Calm + C.Time.Peek + 0.2, ("só quando está tudo calmo (%.1f s)"):format(list[#list - 1][2]))
	local peeks = 0
	for _, row in list do
		peeks += if row[1] == "Peek" then 1 else 0
	end
	t.check(peeks >= 2 and peeks <= 5, ("espiou %d vezes"):format(peeks))

	-- o ladrão fica por perto: continua escondido; outra pessoa não o assusta
	c = R.New(0)
	list = run(c, 0, 30, function(at) return { Danger = at < 2, By = if at < 2 then 7 else nil, Who = 7 } end)
	t.check(string.find(names(list), "Rise") == nil, "enquanto o ladrão está ali, não levanta")
	list = run(c, 30, 20, function() return {} end)
	t.eq(list[#list - 1][1] .. " " .. list[#list][1], "Rise Idle", "foi embora: levanta")
	t.eq(names(run(c, 50, 3, function() return { Who = 7 } end)), "Greet Idle", "passou a mágoa: não se assusta mais, e até cumprimenta")
	c = R.New(0)
	run(c, 0, 12, function(at) return { Danger = at < 1, By = if at < 1 then 7 else nil } end)
	t.eq(names(run(c, 12, 3, function() return { Who = 7 } end)):sub(1, 5), "Scare", "o ladrão voltou logo depois: se esconde só de ver")
	c = R.New(0)
	run(c, 0, 12, function(at) return { Danger = at < 1, By = if at < 1 then 7 else nil } end)
	t.eq(names(run(c, 12, 3, function() return { Who = 8 } end)), "Greet Idle", "e quem não roubou é cliente")

	-- a cena do caixa: some da foto e só espia ou levanta depois
	c = R.New(0)
	list = run(c, 0, 20, function(at) return { Danger = at < 2, By = if at < 2 then 7 else nil, Film = at < 12 } end)
	t.eq(names({ list[1], list[2] }), "Scare Hide")
	t.check(list[3][2] >= 12, ("na cena ninguém aparece por cima do balcão (%.1f s)"):format(list[3][2]))
	c = R.New(0)
	run(c, 0, 5.5, function() return { Danger = true } end)
	t.eq(c.Do, "Peek")
	t.eq(names(run(c, 5.5, 0.1, function() return { Danger = true, Film = true } end)), "Hide", "estava espiando quando a cena começou: abaixa")

	-- o lugar: atrás do balcão, olhando para a porta; U é para a direita de quem sai, dos dois lados da avenida
	local x, y, z, ox, oz = R.Spot({ 715, 3.31, 63, 28, 6.22, 6 }, { 715, 36 }, { U = 8, Back = 1.6, Up = 2.2 })
	t.eq(ox, 0); t.eq(oz, -1, "a loja do lado +Z olha para -Z")
	t.eq(x, 723, "a direita de quem sai para -Z é +X"); t.check(math.abs(z - 67.6) < 1e-6 and math.abs(y - 2.4) < 1e-6, ("%.2f %.2f"):format(y, z))
	x, y, z, ox, oz = R.Spot({ 113.5, 1.65, -54, 8, 2.9, 3 }, { 113.5, -37 }, { U = 2.6, Back = 1.6, Up = 0 })
	t.eq(oz, 1, "e a do outro lado, para +Z"); t.check(math.abs(x - 110.9) < 1e-6 and math.abs(z + 57.1) < 1e-6 and math.abs(y - 0.2) < 1e-6, ("%.2f %.2f %.2f"):format(x, y, z))
end
