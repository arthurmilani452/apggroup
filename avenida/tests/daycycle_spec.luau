-- Dia e noite (Task 22): as contas puras do Shared/DayCycle (o relógio do servidor vira a hora do dia), o Config.DayCycle e a
-- fiação (ZoneLight usa o DayCycle, NightLights no ClientMain).
return function(t)
	local DayCycle = t.require("ReplicatedStorage/Shared/DayCycle")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local cfg = Config.DayCycle
	local near = function(a, b, e)
		return math.abs(a - b) <= (e or 1e-6)
	end

	-- o Config do brief
	t.eq(cfg.Length, 720, "ciclo de 12 minutos")
	t.eq(cfg.Day, 480, "8 minutos de dia")
	t.eq(cfg.Sunrise, 6.5, "nascer do sol")
	t.eq(cfg.Sunset, 18.5, "pôr do sol")
	t.eq(cfg.NightLights, true, "luzes da noite ligadas")

	-- ClockAt: dia nos primeiros 480 s (6,5 a 18,5), noite nos 240 s seguintes (18,5 a 6,5 do outro dia)
	t.check(near(DayCycle.ClockAt(0, cfg), 6.5), "t = 0 é o nascer do sol")
	t.check(near(DayCycle.ClockAt(240, cfg), 12.5), "meio do dia, meio-dia e meia")
	t.check(near(DayCycle.ClockAt(480, cfg), 18.5), "fim do dia é o pôr do sol")
	t.check(near(DayCycle.ClockAt(600, cfg), 0.5), "meio da noite: meia-noite e meia")
	t.check(near(DayCycle.ClockAt(719.999, cfg), 6.5, 0.01), "o fim da noite encosta no nascer do sol")
	t.check(near(DayCycle.ClockAt(720, cfg), 6.5), "volta do ciclo")
	t.check(near(DayCycle.ClockAt(720 * 5 + 240, cfg), 12.5), "vários ciclos depois")
	t.check(near(DayCycle.ClockAt(-240, cfg), DayCycle.ClockAt(480, cfg)), "tempo negativo também fecha o ciclo")

	-- contínuo: a hora nunca dá salto (passo de 0,5 s) e sempre fica em [0, 24)
	local prev = DayCycle.ClockAt(0, cfg)
	local maxStep = 0
	for i = 1, 2 * 1440 do
		local c = DayCycle.ClockAt(i * 0.5, cfg)
		t.check(c >= 0 and c < 24, "hora dentro de 0 a 24")
		local step = math.abs(c - prev)
		if step > 12 then
			step = 24 - step -- a virada da meia-noite
		end
		maxStep = math.max(maxStep, step)
		prev = c
	end
	t.check(maxStep < 0.1, "sem salto na hora (maior passo " .. maxStep .. ")")

	-- IsNight nas bordas
	t.eq(DayCycle.IsNight(6.5, cfg), false, "6,5 já é dia")
	t.eq(DayCycle.IsNight(6.49, cfg), true, "antes de 6,5 é noite")
	t.eq(DayCycle.IsNight(12, cfg), false, "meio-dia")
	t.eq(DayCycle.IsNight(18.49, cfg), false, "ainda é dia")
	t.eq(DayCycle.IsNight(18.5, cfg), true, "18,5 já é noite")
	t.eq(DayCycle.IsNight(23.99, cfg), true, "quase meia-noite")
	t.eq(DayCycle.IsNight(0, cfg), true, "meia-noite")

	-- os primeiros 480 s são dia, os 240 seguintes noite
	local day, night = 0, 0
	for s = 0, 719 do
		if DayCycle.IsNight(DayCycle.ClockAt(s + 0.5, cfg), cfg) then
			night += 1
		else
			day += 1
		end
	end
	t.eq(day, 480, "480 s de dia")
	t.eq(night, 240, "240 s de noite")
	t.eq(DayCycle.IsNight(DayCycle.ClockAt(479.9, cfg), cfg), false, "479,9 s ainda é dia")
	t.eq(DayCycle.IsNight(DayCycle.ClockAt(480, cfg), cfg), true, "480 s já é noite")
	t.eq(DayCycle.IsNight(DayCycle.ClockAt(719.9, cfg), cfg), true, "719,9 s ainda é noite")
	t.eq(DayCycle.IsNight(DayCycle.ClockAt(720, cfg), cfg), false, "720 s volta ao dia")

	-- LampsOn: com o ciclo, só à noite; sem o ciclo (NightLights = false) sempre, as luzes não ficam mortas
	t.eq(DayCycle.LampsOn(false, cfg), false, "de dia as luzes apagam")
	t.eq(DayCycle.LampsOn(true, cfg), true, "de noite acendem")
	local off = { NightLights = false }
	t.eq(DayCycle.LampsOn(false, off), true, "sem o ciclo ficam ligadas de dia")
	t.eq(DayCycle.LampsOn(true, off), true, "e de noite")
	local nl2 = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/NightLights.luau")
	t.check(string.find(nl2, "LampsOn", 1, true) ~= nil, "NightLights usa o LampsOn")
	t.check(string.find(nl2, "if started or not CFG.NightLights", 1, true) == nil, "sem retorno antecipado que deixa os postes apagados")

	-- Mix: a hora da zona fixa (Cidade Neon) entra pelo caminho curto do relógio de 24 h
	t.check(near(DayCycle.Mix(10, 18.5, 0), 10), "sem peso fica no ciclo")
	t.check(near(DayCycle.Mix(10, 18.5, 1), 18.5), "com peso cheio fica na zona")
	t.check(near(DayCycle.Mix(10, 18, 0.5), 14), "meio a meio")
	t.check(near(DayCycle.Mix(2, 22, 0.5), 0), "o caminho curto passa pela meia-noite")
	t.check(near(DayCycle.Mix(22, 2, 0.5), 0), "e na volta também")
	t.check(DayCycle.Mix(23, 1, 0.25) >= 23 and DayCycle.Mix(23, 1, 0.25) < 24, "passa de 23 para 24 sem cair para 0 antes")

	-- a fiação
	local zone = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ZoneLight.luau")
	t.check(string.find(zone, "DayCycle", 1, true) ~= nil, "ZoneLight usa o DayCycle")
	t.check(string.find(zone, "GetServerTimeNow", 1, true) ~= nil, "a hora vem do relógio do servidor")
	-- SkyPhase (Task 29): qual das três faces do céu (dia, tarde, noite) vale na hora; a tarde cobre SkyDusk h em volta do nascer e do pôr
	t.eq(cfg.SkyDusk, 1, "a tarde vai de uma hora antes a uma hora depois do pôr do sol")
	t.eq(DayCycle.SkyPhase(12, cfg), "dia", "meio-dia")
	t.eq(DayCycle.SkyPhase(14.5, cfg), "dia", "a hora de começo")
	t.eq(DayCycle.SkyPhase(7.5, cfg), "dia", "o dia começa uma hora depois do nascer")
	t.eq(DayCycle.SkyPhase(17.49, cfg), "dia", "ainda dia")
	t.eq(DayCycle.SkyPhase(17.5, cfg), "tarde", "uma hora antes do pôr do sol")
	t.eq(DayCycle.SkyPhase(18.5, cfg), "tarde", "a Cidade Neon (hora fixa 18,5) fica na tarde")
	t.eq(DayCycle.SkyPhase(19.49, cfg), "tarde", "ainda tarde")
	t.eq(DayCycle.SkyPhase(19.5, cfg), "noite", "noite")
	t.eq(DayCycle.SkyPhase(23, cfg), "noite", "às 23 h o céu é o da noite, não o de meio-dia")
	t.eq(DayCycle.SkyPhase(0, cfg), "noite", "meia-noite")
	t.eq(DayCycle.SkyPhase(5.49, cfg), "noite", "antes do amanhecer")
	t.eq(DayCycle.SkyPhase(5.5, cfg), "tarde", "o amanhecer usa o mesmo céu quente")
	t.eq(DayCycle.SkyPhase(7.49, cfg), "tarde", "ainda amanhecer")
	-- o ciclo inteiro: toda hora tem uma fase conhecida, e dia nunca cai na noite
	local seen = {}
	for i = 0, 1439 do
		local phase = DayCycle.SkyPhase(i / 60, cfg)
		t.check(phase == "dia" or phase == "tarde" or phase == "noite", "fase conhecida")
		seen[phase] = (seen[phase] or 0) + 1
		if phase == "dia" then
			t.check(not DayCycle.IsNight(i / 60, cfg), "dia nunca é noite")
		end
	end
	t.check(seen.dia and seen.tarde and seen.noite, "as três fases aparecem")
	t.check(string.find(zone, "SkyPhase", 1, true) ~= nil, "ZoneLight troca o céu pela fase")
	local nl = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/NightLights.luau")
	t.check(string.find(nl, "NightGlow", 1, true) ~= nil, "NightLights acende o NightGlow")
	t.check(string.find(nl, "IsNight", 1, true) ~= nil, "NightLights pergunta ao DayCycle")
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, "NightLights = NightLights.Start,", 1, true) ~= nil, "ClientMain liga o NightLights")
	-- revisão final (M1): puro enfeite, carrega num pcall com um substituto vazio, como os outros do mundo na tela
	t.check(string.find(main, "local nightLightsLoaded, NightLights = pcall(function()", 1, true) ~= nil, "o NightLights carrega num pcall")
	t.check(string.find(main, "NightLights = { Start = function() end }", 1, true) ~= nil, "sem o módulo, um substituto vazio")
	t.check(string.find(main, "local NightLights = require(", 1, true) == nil, "nenhum require solto do NightLights")
	local count = 0
	for _ in string.gmatch(nl, "Heartbeat") do
		count += 1
	end
	t.eq(count, 0, "NightLights não tem laço por quadro")
end
