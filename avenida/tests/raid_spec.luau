-- O LEMBRETE de que dá para roubar a base dos outros (Shared/RaidRules): só quando vale a pena, nunca a protegida, sem repetir sempre a mesma pessoa
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local R = t.require("ReplicatedStorage/Shared/RaidRules")
	local C = Config.RaidTip
	local NOW = 1000

	local function base(owner: number, vault: number, level: number?, over: any?): any
		local b: any = { Index = owner, Owner = owner, Name = "P" .. owner, Vault = vault, Level = level or 1, Until = 0, Away = false, Friend = false }
		for k, v in over or {} do
			b[k] = v
		end
		return b
	end

	-- quanto dá: a parte da invasão, na escala de quem leva
	t.eq(R.Prize(base(1, 1000), 1, NOW), 1000 * Config.Invasion.StealCut, "do mesmo nível: 40% do cofre")
	local rich = Config.Farm.Income[30] * 1200
	t.eq(R.Prize(base(1, rich, 30), 1, NOW), LevelRules.Stolen(rich * Config.Invasion.StealCut, 30, 1), "o cofre de um nível 30 dá a quem está no 1 o que vale para ele")
	t.check(R.Prize(base(1, rich, 30), 1, NOW) < 2000, "e nunca os quadrilhões do outro")
	t.eq(R.Prize(base(1, 1000, 1, { Until = NOW + 5 }), 1, NOW), 0, "protegida")
	t.eq(R.Prize(base(1, 1000, 1, { Until = NOW - 1 }), 1, NOW) > 0, true, "a proteção acabou")
	t.eq(R.Prize(base(1, 1000, 1, { Away = true }), 1, NOW), 0, "o dono está fora do jogo")
	t.eq(R.Prize(base(1, 1000, 1, { Friend = true }), 1, NOW), 0, "da mesma quadrilha")
	t.eq(R.Prize(base(0, 1000), 1, NOW), 0, "terreno vago")
	t.eq(R.Prize(base(1, 3), 1, NOW), 0, "cofre quase vazio")

	-- a melhor: só se compensar o passeio
	local income = Config.Farm.Income[1]
	local least = income * C.Minutes * 60 / Config.Invasion.StealCut
	t.eq(R.Best({ base(1, least - 5) }, 1, income, NOW), nil, "pouco: não incomoda ninguém")
	t.eq((R.Best({ base(1, least + 5) }, 1, income, NOW) :: any).Base.Owner, 1, "compensa")
	local list = { base(1, 2 * least), base(2, 3 * least), base(3, 9 * least, 1, { Until = NOW + 60 }) }
	t.eq((R.Best(list, 1, income, NOW) :: any).Base.Owner, 2, "a que dá mais entre as que dá para invadir")
	t.eq((R.Best(list, 1, income, NOW, { Who = 2 }) :: any).Base.Owner, 1, "a pessoa apontada da última vez dá a vez")
	t.eq((R.Best({ base(2, 3 * least) }, 1, income, NOW, { Who = 2 }) :: any).Base.Owner, 2, "se só ela compensa, é ela")
	t.eq(R.Best({}, 1, income, NOW), nil, "sozinho no servidor")

	-- a hora
	local memory: any = {}
	t.check(not R.Due(memory, 50, true), "acabou de entrar")
	t.check(not R.Due(memory, 50 + C.First - 1, true), "ainda não")
	t.check(R.Due(memory, 50 + C.First, true), "o primeiro")
	t.check(not R.Due(memory, 50 + C.First, false), "no meio de alguma coisa, espera")
	memory.Last = 1000
	t.check(not R.Due(memory, 1000 + C.Every - 1, true) and R.Due(memory, 1000 + C.Every, true), "depois, um a cada " .. C.Every .. " s")
	t.check(C.Every >= 300, "no máximo um a cada cinco minutos: não polui")
end
