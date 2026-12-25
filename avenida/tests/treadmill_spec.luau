--[[
	treadmill_spec: as regras puras da esteira de velocidade (Shared/TreadmillRules; parte D, Task 5; decisões D-1 e D-2
	do plano 2026-12-17-avenida-fase3-parteD-roubo).
	  - Config.Treadmill com os números da D-2 e a melhoria Velocidade (Config.Upgrades.Speed) fora (D-1);
	  - Need: o nível n pede 30 × 1,08^n de barra (Need(level) = o que falta de level a level + 1; nil no máximo);
	  - Speed: 24 + 0,6 por nível, até o nível 80 (72; era 16 + 0,4, até 48: a avenida cresceu e o dono pediu mais de novo em 25/12);
	  - Shown: a velocidade na tela, em km/h inteiros (× Kmh): 80 no nível 0, +2 a cada nível, 240 no 80;
	  - Add: sobe quantos níveis couberem e guarda a sobra; no máximo a barra fica vazia; quantidade ruim não faz nada;
	  - as 80 levas de barra dão de 12 a 14 h na esteira 5 e de 50 a 56 h na 1 ("não pode ser fácil");
	  - TierPrice / Rate dos tiers 1 a 5 e a compra do próximo tier pelo PurchaseRules (tipo "Treadmill");
	  - "migração" (D-1): o save antigo com Speed = s abre com Treadmill.Level = 10 × s (nunca mais devagar que antes) e Speed = 0;
	    um save sem Speed não muda; e o Data chama a migração no carregamento.
	  - Task 6 (a esteira de verdade): CheckEvery e MinMove; Running só para o dono, em cima da lona e andando (>= MinMove);
	    Fill (FillPerSecond × a taxa do tier × o tempo); Progress (a barra da tela); o Treadmill do servidor na lista SYSTEMS depois do Plots e do
	    Economy, o Plots.Rebuild religando a esteira (OnPlot) e o Event "TreadmillLevel". O dono falso correndo 2 s na lona
	    de verdade fica no game_check (linha "esteira").
	  - Near: perto da esteira, do lado de fora do muro, vale como a base para abrir o painel e comprar (tela e servidor).
]]
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TreadmillRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local PR = t.require("ReplicatedStorage/Shared/PurchaseRules")

	local function near(a: any, b: number, eps: number?): boolean
		return type(a) == "number" and math.abs(a - b) <= (eps or 1e-9)
	end

	-- Config (D-1, D-2)
	local T = Config.Treadmill
	t.check(T ~= nil, "Config.Treadmill existe")
	t.eq(T.Base, 24, "Base"); t.eq(T.Per, 0.6, "Per"); t.eq(T.MaxLevel, 80, "MaxLevel"); t.check(near(T.Kmh, 10 / 3), "Kmh")
	t.eq(T.NeedBase, 30, "NeedBase"); t.eq(T.NeedGrowth, 1.08, "NeedGrowth"); t.eq(T.FillPerSecond, 1, "FillPerSecond")
	t.eq(#T.Tiers, 5, "5 esteiras")
	local prices, rates = { 0, 25000, 250000, 2500000, 25000000 }, { 1, 1.5, 2, 3, 4 }
	for i = 1, 5 do
		t.eq(T.Tiers[i].Price, prices[i], "preço da esteira " .. i)
		t.eq(T.Tiers[i].Rate, rates[i], "taxa da esteira " .. i)
	end
	t.eq(Config.Upgrades.Speed, nil, "a melhoria Velocidade saiu (D-1)")
	t.check(Config.Upgrades.Stamina ~= nil, "o Fôlego continua")

	-- Need: o nível n pede 30 × 1,08^n
	t.check(near(R.Need(0), 32.4), "o nível 1 pede 30 × 1,08 = 32,4 (Need(0): de 0 a 1)")
	t.check(near(R.Need(1), 30 * 1.08 ^ 2), "o nível 2 pede 30 × 1,08²")
	t.check(near(R.Need(79), 30 * 1.08 ^ 80, 1e-6), "o nível 80 pede 30 × 1,08^80")
	t.eq(R.Need(80), nil, "no nível 80 (máximo) não pede mais nada")
	t.eq(R.Need(200), nil, "acima do máximo também não")
	local growing = true
	for level = 0, 78 do
		if not (R.Need(level + 1) > R.Need(level)) then
			growing = false
		end
	end
	t.check(growing, "cada nível pede mais que o anterior")

	-- "não pode ser fácil": as 80 levas de barra, na esteira 5 e na 1
	local total = 0
	for level = 0, T.MaxLevel - 1 do
		total += R.Need(level)
	end
	local hours5 = total / (T.FillPerSecond * R.Rate(5)) / 3600
	local hours1 = total / (T.FillPerSecond * R.Rate(1)) / 3600
	t.check(hours5 >= 12 and hours5 <= 14, ("esteira 5: de 12 a 14 h até o máximo (veio %.2f h)"):format(hours5))
	t.check(hours1 >= 50 and hours1 <= 56, ("esteira 1: de 50 a 56 h até o máximo (veio %.2f h)"):format(hours1))
	t.check(total > 185000 and total < 195000, ("≈ 190 mil de barra no total (veio %.0f)"):format(total))

	-- Speed
	t.eq(R.Speed(0), 24, "nível 0 = 24"); t.eq(R.Speed(1), 24.6, "+0,6 por nível"); t.eq(R.Speed(5), 27, "nível 5 = 27")
	t.eq(R.Speed(60), 60, "nível 60 = 60"); t.eq(R.Speed(80), 72, "nível 80 = 72"); t.eq(R.Speed(200), 72, "não passa de 72")
	t.eq(R.Speed(-3), 24, "nível negativo conta como 0"); t.eq(R.Speed(0 / 0), 24, "NaN conta como 0")
	t.eq(R.Speed(nil :: any), 24, "sem nível conta como 0")
	t.eq(F.WalkSpeed(0), 24, "Formulas.WalkSpeed usa a esteira"); t.eq(F.WalkSpeed(80), 72)

	-- Shown: o número da tela, em km/h (WalkSpeed × 10/3), sempre inteiro
	t.eq(R.Shown(R.Speed(0)), 80, "nível 0 = 80 km/h"); t.eq(R.Shown(R.Speed(80)), 240, "nível 80 = 240 km/h")
	for level = 1, 80 do
		t.eq(R.Shown(R.Speed(level)) - R.Shown(R.Speed(level - 1)), 2, "o nível " .. level .. " dá +2 km/h na tela")
	end
	t.eq(R.Shown(R.Speed(6) * Config.Carry.SpeedMult), 69, "com o malote, menos 25%: 92 vira 69")
	t.eq(R.Shown(24.7), 82, "82,33 vira 82: o quebrado não aparece")
	for _, bad in { -1, 0 / 0, math.huge, "16" :: any, nil :: any } do
		t.eq(R.Shown(bad), 0, "velocidade estragada mostra 0: " .. tostring(bad))
	end

	-- Add: sobe quantos níveis couberem e guarda a sobra
	local s = { Level = 0, Bar = 0 }
	t.eq(R.Add(s, R.Need(0) + R.Need(1) + R.Need(2) + 5), 3, "barra para 3 níveis sobe 3")
	t.eq(s.Level, 3, "nível 3")
	t.check(near(s.Bar, 5, 1e-9), "guarda a sobra (5)")
	t.eq(R.Add(s, 1), 0, "menos que um nível não sobe")
	t.check(near(s.Bar, 6, 1e-9), "e soma na barra")
	local exact = { Level = 10, Bar = 0 }
	t.eq(R.Add(exact, R.Need(10)), 1, "a barra exata sobe um nível")
	t.eq(exact.Level, 11); t.check(near(exact.Bar, 0, 1e-9), "sem sobra")
	local top = { Level = 79, Bar = 0 }
	t.eq(R.Add(top, 1e9), 1, "para no máximo")
	t.eq(top.Level, 80, "nível 80"); t.eq(top.Bar, 0, "no máximo a barra fica vazia")
	t.eq(R.Add(top, 100), 0, "no máximo não sobe mais"); t.eq(top.Level, 80); t.eq(top.Bar, 0)
	for _, bad in { -5, 0, 0 / 0, math.huge, -math.huge, "10" :: any, nil :: any } do
		local b = { Level = 2, Bar = 3 }
		t.eq(R.Add(b, bad), 0, "quantidade ruim não sobe: " .. tostring(bad))
		t.eq(b.Level, 2, "nem muda o nível: " .. tostring(bad)); t.eq(b.Bar, 3, "nem a barra: " .. tostring(bad))
	end
	local broken = { Level = "x" :: any, Bar = 0 / 0 }
	t.eq(R.Add(broken, R.Need(0) + 1), 1, "save estragado conta como nível 0 e barra 0")
	t.eq(broken.Level, 1); t.check(near(broken.Bar, 1, 1e-9), "sobra 1")

	-- tiers
	t.eq(R.TierPrice(1), 0, "a esteira 1 vem com a base"); t.eq(R.TierPrice(2), 25000); t.eq(R.TierPrice(3), 250000)
	t.eq(R.TierPrice(4), 2500000); t.eq(R.TierPrice(5), 25000000); t.eq(R.TierPrice(6), nil, "não há esteira 6")
	t.eq(R.TierPrice(0), nil, "nem 0"); t.eq(R.TierPrice(2.5), nil, "nem 2,5")
	for i = 1, 5 do
		t.eq(R.Rate(i), rates[i], "taxa " .. i)
	end
	t.eq(R.Rate(0), 1, "tier ruim: taxa da esteira 1"); t.eq(R.Rate(9), 4, "tier acima do máximo: taxa da 5")
	t.eq(R.TierOf({ Treadmill = { Tier = 3, Level = 0, Bar = 0 } }), 3, "TierOf lê o save")
	t.eq(R.TierOf({}), 1, "sem esteira no save: tier 1"); t.eq(R.TierOf({ Treadmill = { Tier = 99 } }), 5, "tier acima: 5")
	t.eq(R.LevelOf({ Treadmill = { Tier = 1, Level = 12, Bar = 0 } }), 12, "LevelOf lê o save")
	t.eq(R.LevelOf({}), 0, "sem esteira: nível 0"); t.eq(R.LevelOf({ Treadmill = { Level = 500 } }), 80, "nível acima: 80")

	-- compra do próximo tier (PurchaseRules, tipo "Treadmill"; a mesma conta na tela e no servidor)
	local function profile(wallet: number, tier: number?)
		return { Wallet = wallet, Parts = 0, Treadmill = { Tier = tier or 1, Level = 7, Bar = 2 } }
	end
	local p = profile(30000)
	local ok, cost = PR.Validate(p, "Treadmill")
	t.check(ok, "compra a esteira 2"); t.eq(cost and cost.Money, 25000, "por $25K"); t.eq(cost and cost.Parts, 0)
	t.check(PR.Apply(p, "Treadmill"), "aplica")
	t.eq(p.Treadmill.Tier, 2, "vira a esteira 2"); t.eq(p.Wallet, 5000, "cobra $25K")
	t.eq(p.Treadmill.Level, 7, "o nível fica"); t.eq(p.Treadmill.Bar, 2, "a barra fica")
	t.eq(select(3, PR.Validate(p, "Treadmill")), "NO_MONEY", "a 3 custa $250K")
	t.eq(F.UpgradeCost("Treadmill", 3), 250000, "o preço que a tela mostra")
	p = profile(10 ^ 9, 4)
	t.check(PR.Apply(p, "Treadmill"), "compra a 5"); t.eq(p.Treadmill.Tier, 5); t.eq(p.Wallet, 10 ^ 9 - 25000000)
	t.eq(select(2, PR.Apply(p, "Treadmill")), "MAX_LEVEL", "a 5 é a última")
	t.eq(p.Wallet, 10 ^ 9 - 25000000, "sem cobrar de novo")
	local missing = { Wallet = 10 ^ 6, Parts = 0 }
	t.check(PR.Apply(missing, "Treadmill"), "save sem esteira compra a 2 (sem erro depois de cobrar)")
	t.eq(missing.Treadmill and missing.Treadmill.Tier, 2, "esteira ausente vira a 2")
	t.eq(select(3, PR.Validate(profile(10 ^ 9), "Speed")), "NOT_FOR_SALE", "a Velocidade não se compra mais")

	-- migração (D-1): quem tinha Velocidade não perde nada
	local old = { Speed = 6 }
	R.Migrate(old)
	t.eq(old.Treadmill and old.Treadmill.Level, 60, "Speed 6 vira Treadmill.Level 60")
	t.eq(old.Speed, 0, "e Speed vai a 0")
	t.eq(R.Speed(60), 60, "e corre mais que antes (a Velocidade 6 dava 16 + 2 × 6 = 28)")
	t.eq(F.WalkSpeed(old.Treadmill.Level), 60, "Formulas.WalkSpeed também")
	t.eq(old.Treadmill.Tier, 1, "começa na esteira 1"); t.eq(old.Treadmill.Bar, 0, "com a barra vazia")
	R.Migrate(old)
	t.eq(old.Treadmill.Level, 60, "rodar de novo não soma (só com Speed > 0)")
	for speed = 1, 6 do
		local d = { Speed = speed, Treadmill = { Tier = 1, Level = 0, Bar = 0 } }
		R.Migrate(d)
		t.eq(d.Treadmill.Level, 10 * speed, "Velocidade " .. speed .. ": 10 níveis da esteira cada")
		t.check(R.Speed(d.Treadmill.Level) >= 16 + 2 * speed, "Velocidade " .. speed .. ": ninguém fica mais devagar que antes")
		t.eq(d.Speed, 0)
	end
	local fresh = { Wallet = 10, Treadmill = { Tier = 2, Level = 7, Bar = 3.5 } }
	R.Migrate(fresh)
	t.eq(fresh.Speed, nil, "um save sem Speed não ganha Speed"); t.eq(fresh.Treadmill.Tier, 2, "nem muda o tier")
	t.eq(fresh.Treadmill.Level, 7, "nem o nível"); t.eq(fresh.Treadmill.Bar, 3.5, "nem a barra"); t.eq(fresh.Wallet, 10)
	local zero = { Speed = 0, Treadmill = { Tier = 1, Level = 4, Bar = 1 } }
	R.Migrate(zero)
	t.eq(zero.Treadmill.Level, 4, "Speed 0 não muda nada"); t.eq(zero.Speed, 0)
	local junk = { Speed = "x" :: any, Treadmill = { Tier = 1, Level = 4, Bar = 1 } }
	R.Migrate(junk)
	t.eq(junk.Treadmill.Level, 4, "Speed estragado não muda o nível")
	-- um servidor antigo ainda vendeu Velocidade depois da migração: os 10 níveis somam (até o máximo)
	local both = { Speed = 1, Treadmill = { Tier = 3, Level = 75, Bar = 2 } }
	R.Migrate(both)
	t.eq(both.Treadmill.Level, 80, "soma e para no 80"); t.eq(both.Speed, 0); t.eq(both.Treadmill.Tier, 3, "o tier fica")

	-- o Data: save novo com a esteira, sem Speed, e a migração no carregamento
	local data = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
	local defaults = string.match(data, "local function defaultData%(%)(.-)\nend\n")
	t.check(defaults ~= nil, "achou o defaultData")
	if defaults then
		t.check(string.find(defaults, "Treadmill = { Tier = 1, Level = 0, Bar = 0 }", 1, true) ~= nil, "defaultData com a esteira")
		t.check(string.find(defaults, "Speed =", 1, true) == nil, "defaultData sem Speed")
	end
	local reconcile = string.match(data, "local function reconcile%(data: any%)(.-)\nend\n")
	t.check(reconcile ~= nil and string.find(reconcile, "TreadmillRules.Migrate(data)", 1, true) ~= nil,
		"o carregamento (reconcile) chama TreadmillRules.Migrate")

	---------------------------------------------------------------- Task 6: a esteira de verdade na base
	t.eq(T.CheckEvery, 0.25, "CheckEvery: o servidor olha a esteira a cada 0,25 s")
	t.eq(T.MinMove, 0.5, "MinMove: andando = MoveDirection de pelo menos 0,5")

	-- Running(move, onBelt, isOwner): só o dono, em cima da própria lona e andando (>= MinMove)
	t.check(R.Running(1, true, true), "o dono correndo na lona")
	t.check(R.Running(0.5, true, true), "MoveDirection 0,5 (o mínimo) já conta")
	t.check(R.Running(0.73, true, true), "andando devagar (analógico no meio) conta")
	t.check(not R.Running(0.49, true, true), "abaixo do MinMove não conta")
	t.check(not R.Running(0, true, true), "parado na lona não enche")
	t.check(not R.Running(1, false, true), "fora da lona não enche")
	t.check(not R.Running(1, true, false), "outro jogador na lona não enche (só o dono)")
	t.check(not R.Running(1, false, false), "nem fora da lona e sem ser o dono")
	for _, bad in { 0 / 0, math.huge, -1, "1" :: any, nil :: any } do
		t.check(not R.Running(bad, true, true), "andar estragado não conta: " .. tostring(bad))
	end
	t.check(not R.Running(1, 1 :: any, true) and not R.Running(1, true, 1 :: any), "só true conta como na lona e como dono")

	-- Fill(tier, seconds): o que a barra enche correndo tanto tempo (FillPerSecond × a taxa do tier)
	t.check(near(R.Fill(1, 1), 1), "esteira 1: 1 de barra por segundo")
	t.check(near(R.Fill(3, 2), 4), "esteira 3 (×2) em 2 s: 4")
	t.check(near(R.Fill(5, 0.25), 1), "esteira 5 (×4) num passo de 0,25 s: 1")
	t.check(near(R.Fill(2, T.CheckEvery), T.CheckEvery * T.FillPerSecond * 1.5), "esteira 2 num passo: CheckEvery × 1,5")
	t.eq(R.Fill(9, 1), 4, "tier acima do máximo: a taxa da 5")
	for _, bad in { -1, 0 / 0, math.huge, "1" :: any, nil :: any } do
		t.eq(R.Fill(1, bad), 0, "tempo estragado não enche: " .. tostring(bad))
	end
	-- Progress(level, bar): a fração da barra que a tela do painel mostra
	t.eq(R.Progress(0, 0), 0, "barra vazia: 0")
	t.check(near(R.Progress(0, R.Need(0) / 2), 0.5), "metade da barra: 0,5")
	t.check(near(R.Progress(12, R.Need(12) / 4), 0.25), "um quarto no nível 12")
	t.eq(R.Progress(3, 1e9), 1, "barra acima do que pede: 1 (cheia)")
	t.eq(R.Progress(80, 0), 1, "no máximo: cheia")
	t.eq(R.Progress(5, -3), 0, "barra negativa: 0"); t.eq(R.Progress(5, 0 / 0), 0, "barra NaN: 0")
	t.eq(R.Progress(5, nil :: any), 0, "sem barra: 0")
	-- um nível inteiro na esteira 1 leva Need(0) segundos correndo (32,4 s no primeiro)
	local run = { Level = 0, Bar = 0 }
	local steps = 0
	while run.Level == 0 and steps < 1000 do
		R.Add(run, R.Fill(1, T.CheckEvery))
		steps += 1
	end
	t.eq(steps, math.ceil(R.Need(0) / T.CheckEvery), "o 1º nível na esteira 1: 32,4 s em passos de 0,25 s (130 passos)")

	-- o servidor: o Treadmill liga depois do Plots e do Economy, e o Plots.Rebuild religa a esteira do Built novo
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	local list = string.match(main, "local SYSTEMS: { string } = {([^}]*)}")
	t.check(list ~= nil, "achou a lista SYSTEMS do Main")
	if list then
		local at: { [string]: number } = {}
		local count = 0
		for name in string.gmatch(list, '"(%w+)"') do
			count += 1
			at[name] = count
		end
		t.check(at.Treadmill ~= nil, "Treadmill na lista SYSTEMS")
		t.check(at.Treadmill ~= nil and at.Plots ~= nil and at.Economy ~= nil and at.Treadmill > at.Plots and at.Treadmill > at.Economy,
			"o Treadmill liga depois do Plots e do Economy")
	end
	local plots = t.readFile("avenida/src/ServerScriptService/Game/Plots.luau")
	local rebuild = string.match(plots, "function Plots%.Rebuild%(player: Player%)(.-)\nend\n")
	t.check(rebuild ~= nil and string.find(rebuild, "Registry.Treadmill.OnPlot", 1, true) ~= nil,
		"o Plots.Rebuild chama o Treadmill.OnPlot (o Built novo tem uma esteira nova)")
	local server = t.readFile("avenida/src/ServerScriptService/Game/Treadmill.luau")
	for _, name in { "Init", "OnPlot", "Step", "MoveOf", "OnPlayerRemoving" } do
		t.check(string.find(server, "function Treadmill." .. name .. "(", 1, true) ~= nil, "Treadmill." .. name)
	end
	t.check(string.find(server, "TreadmillRules.Running(", 1, true) ~= nil, "o servidor decide pelo TreadmillRules.Running")
	t.check(string.find(server, '"TreadmillLevel"', 1, true) ~= nil, 'o Event "TreadmillLevel" sai no nível novo')

	-- Near(x, y, z): a esteira mora do lado de fora do muro, e perto dela a pessoa também está em casa (o lugar no frame da lona)
	local N = Config.PlotLook.Treadmill.Near
	t.check(R.Near(0, 3, 0), "em pé na lona: está em casa")
	t.check(R.Near(0, 3 + 12, 0), "no meio do pulo do mini-jogo também")
	t.check(R.Near(N.Radius * 0.7, 2, N.Radius * 0.7), "na beira, na diagonal")
	t.check(R.Near(-N.Radius, 0, 0) and not R.Near(-N.Radius - 0.1, 0, 0), "acaba no Radius")
	t.check(not R.Near(0, N.Up + 0.1, 0) and not R.Near(0, -N.Down - 0.1, 0), "lá no alto (a tirolesa) e embaixo do chão, não")
	for _, bad in { 0 / 0, math.huge, "1" :: any, nil :: any } do
		t.check(not R.Near(bad, 0, 0) and not R.Near(0, bad, 0) and not R.Near(0, 0, bad), "lugar estragado não vale: " .. tostring(bad))
	end
	-- a tela e o servidor fazem a mesma conta: senão o painel abre e a compra volta "Vá até a sua base" (foi o defeito da versão 406)
	local panel = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/BasePanel.luau")
	t.check(string.find(plots, "TreadmillRules.Near(", 1, true) ~= nil, "o servidor (Plots) pergunta ao TreadmillRules.Near")
	t.check(string.find(panel, "TreadmillRules.Near(", 1, true) ~= nil, "a tela (BasePanel) pergunta ao TreadmillRules.Near")
	local economy = t.readFile("avenida/src/ServerScriptService/Game/Economy.luau")
	local place = string.match(economy, "local function checkLocation%(.-\nend\n")
	t.check(place ~= nil and string.find(place, "Plots.NearTreadmill(", 1, true) ~= nil, "a compra da base vale também perto da esteira")
end
