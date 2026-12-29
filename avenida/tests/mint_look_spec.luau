--[[
	A cara da máquina de dinheiro (Shared/MintLook, Config.PlotLook.Mint e Config.FX.Mint): uma por nível e mais as que abrem com entregas,
	a escolha que só vale para quem já abriu, e o voo da nota da boca até o monte. O visual nunca mexe na renda.
]]
return function(t: any)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Look = t.require("ReplicatedStorage/Shared/MintLook")
	local Purchase = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local S = Config.PlotLook.Mint.Stages
	local FX = Config.FX.Mint
	local LEVELS = 10 -- uma máquina por nível até o 10; daí em diante fica a última
	local function near(a: number, b: number, eps: number)
		t.check(math.abs(a - b) <= eps, a .. " perto de " .. b)
	end

	-- 15 máquinas: a do nível N é a N, e as outras abrem com entregas, cada uma com mais que a anterior
	t.eq(#S, 15)
	t.eq(Look.Stage(Config.Farm.MaxLevel), LEVELS)
	local last = 0
	for n, row in S do
		t.eq(#row.Color, 3)
		t.eq(Look.Model(n), "Maquina" .. n)
		local kind, need = Look.Need(n)
		if n <= LEVELS then
			t.eq(kind, "Level")
			t.eq(need, n)
			t.eq(row.Delivered, nil)
		else
			t.eq(kind, "Delivered")
			t.check(need > last, "cada visual extra pede mais entregas")
			last = need
		end
	end

	-- sem escolha, a base mostra a do nível; subir de nível troca a máquina
	for level = 1, LEVELS do
		t.eq(Look.Stage(level), level)
		t.eq(Look.Stage(level, 0, 0), level)
		t.eq(Look.Next(level), if level < LEVELS then level + 1 else nil)
	end
	t.eq(Look.Stage(-4), 1)
	t.eq(Look.Stage(0 / 0), 1)
	t.eq(Look.Stage(999), LEVELS)

	-- a escolhida só aparece se já abriu; número que não existe ou save estranho cai na do nível
	t.eq(Look.Stage(5, 2, 0), 2)
	t.eq(Look.Stage(5, 6, 0), 5)
	t.eq(Look.Stage(5, 11, S[11].Delivered - 1), 5)
	t.eq(Look.Stage(5, 11, S[11].Delivered), 11)
	for _, bad in { -1, 16, 2.5, "3", {}, 0 / 0 } do
		t.eq(Look.Stage(5, bad :: any, 500), 5)
	end
	t.eq(Look.Unlocked(15, 10, nil), false)
	t.eq(Look.Unlocked(15, 1, S[15].Delivered), true)

	-- mais rápida a cada nível, do primeiro ao último número do Config
	near(Look.Every(1), FX.Every[1], 1e-9)
	near(Look.Every(LEVELS), FX.Every[2], 1e-9)
	for level = 2, LEVELS do
		t.check(Look.Every(level) < Look.Every(level - 1), "a do nível " .. level .. " imprime mais rápido")
	end
	-- as notas de uma máquina na tela chegam: uma volta inteira cabe no que se guarda
	t.check(FX.Pool * FX.Every[2] >= (FX.Fly + FX.Rest + FX.Fade), "as notas guardadas dão para a máquina mais rápida")

	-- o voo: começa na boca, termina no monte, sem afundar no chão e sem pulo no caminho
	for n, row in S do
		local x, y, z = Look.Fly(n, 0)
		near(x, row.Slot[1], 1e-6)
		near(y, row.Slot[2], 1e-6)
		near(z, row.Slot[3], 1e-6)
		x, y, z = Look.Fly(n, 1)
		near(x, row.Pile[1], 1e-6)
		near(y, FX.PileTop, 1e-6)
		near(z, row.Pile[2], 1e-6)
		local bx, by, bz = Look.Fly(n, 0)
		for k = 1, 60 do
			x, y, z = Look.Fly(n, k / 60)
			t.check(y > 0.9, "a nota da " .. n .. " não entra no chão")
			t.check(math.sqrt((x - bx) ^ 2 + (y - by) ^ 2 + (z - bz) ^ 2) < 1.2, "a nota da " .. n .. " anda sem pular")
			bx, by, bz = x, y, z
		end
		t.eq((select(2, Look.Fly(n, 7))), (select(2, Look.Fly(n, 1))))
	end

	-- a compra: de graça, só o que abriu; o visual não muda nem a renda nem o preço do próximo nível
	local function profile(over)
		local p = { Wallet = 0, Vault = 0, House = 1, Fence = 1, Farm = 5, MintLook = 0, Delivered = 12, Stamina = 1, Pistons = {}, Decoders = {}, Parts = 0, Blueprints = {}, Weapons = { Soco = 1 }, Treadmill = { Tier = 1, Level = 0, Bar = 0 }, Escape = {} }
		for k, v in over or {} do
			p[k] = v
		end
		return p
	end
	for id, want in { ["0"] = true, ["1"] = true, ["5"] = true, ["11"] = true } do
		local ok, cost = Purchase.Validate(profile(), "MintLook", id)
		t.eq(ok, want)
		t.eq((cost and cost.Money) or 0, 0)
	end
	for _, id in { "6", "12", "16", "-1", "2.5", "abc", "" } do
		local ok, _, reason = Purchase.Validate(profile(), "MintLook", id)
		t.eq(ok, false)
		t.eq(reason, if id == "6" or id == "12" then "MINT_LOCKED" else "NOT_FOR_SALE", "recusa " .. id)
	end
	t.eq((Purchase.Validate(profile(), "MintLook", nil)), false)
	local p = profile()
	Purchase.Apply(p, "MintLook", "11")
	t.eq(p.MintLook, 11)
	t.eq(p.Farm, 5)
	t.eq(Look.Stage(p.Farm, p.MintLook, p.Delivered), 11)
	Purchase.Apply(p, "MintLook", "0")
	t.eq(p.MintLook, 0)
	-- subir de nível sempre mostra a máquina nova
	p = profile({ MintLook = 2, Wallet = 1e9 })
	local income = Formulas.FarmIncome(p.Farm)
	Purchase.Apply(p, "Level", nil)
	t.eq(p.Farm, 6)
	t.eq(p.MintLook, 0)
	t.eq(Look.Stage(p.Farm, p.MintLook, p.Delivered), 6)
	t.check(Formulas.FarmIncome(6) > income, "e rende mais")

	-- o visual não mexe em dinheiro: a renda só depende do nível
	p = profile({ Farm = 4 })
	Purchase.Apply(p, "MintLook", "2")
	t.eq(Formulas.FarmIncome(p.Farm), Config.Farm.Income[4], "outro visual, a mesma renda")
end
