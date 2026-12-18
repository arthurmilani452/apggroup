--[[
	soundrules_spec: quando os sons de efeito tocam (parte D, Task 10b do plano 2026-12-17-avenida-fase3-parteD-roubo).
	  - SoundRules.SirenLoop(ativo, evento): a sirene é UM laço por alarme; o primeiro alarme começa, o que recomeça estica (nunca
	    uma segunda cópia por cima) e o fim para; fim sem laço não faz nada;
	  - SoundRules.ShopClosed(antes, agora, desdeVirada): FECHADA só quando a loja FECHA no meio da rodada (antes aberta, agora
	    fechada); nunca ao entrar (sem leitura de antes), nem ao reabrir, nem junto da virada da rodada;
	  - SoundRules.Grab(raridade): o nome do som do item pela raridade; raridade ruim, nenhum;
	  - SoundRules.BeltRunning(velocidade, distância, alcance): o laço da esteira só com a lona andando e perto;
	  - todos os nomes que a regra devolve existem no Config.Sounds.
	Puro (sem o Lune): roda também dentro do Roblox no game_check.
]]

return function(t)
	local S = t.require("ReplicatedStorage/Shared/SoundRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	-- a sirene: um laço por alarme
	t.eq(S.SirenLoop(false, "alarm"), "start", "primeiro alarme: começa o laço")
	t.eq(S.SirenLoop(true, "alarm"), "extend", "alarme que recomeça: estica, sem segunda cópia")
	t.eq(S.SirenLoop(true, "end"), "stop", "fim do alarme: para o laço")
	t.eq(S.SirenLoop(false, "end"), "none", "fim sem laço: nada")
	t.eq(S.SirenLoop(true, "lixo"), "none", "evento ruim: nada")
	-- uma sequência: começa, estica duas vezes, para; o laço nunca passa de um
	local loops, active = 0, false
	for _, ev in { "alarm", "alarm", "alarm", "end", "end", "alarm" } do
		local act = S.SirenLoop(active, ev)
		if act == "start" then
			loops += 1
			active = true
		elseif act == "stop" then
			loops -= 1
			active = false
		end
		t.check(loops <= 1 and loops >= 0, "nunca mais de um laço (evento " .. ev .. ")")
	end
	t.eq(loops, 1, "o alarme depois do fim começa de novo")

	-- FECHADA: só quando a loja fecha no meio da rodada
	t.eq(S.ShopClosed(false, true, 60), true, "fechou no meio da rodada: toca")
	t.eq(S.ShopClosed(nil, true, 60), false, "ao entrar (sem leitura de antes): não toca")
	t.eq(S.ShopClosed(true, true, 60), false, "já fechada: não toca")
	t.eq(S.ShopClosed(true, false, 60), false, "reabriu: não toca")
	t.eq(S.ShopClosed(false, false, 60), false, "continua aberta: não toca")
	t.eq(S.ShopClosed(false, true, 0.2), false, "junto da virada da rodada: não toca")
	t.eq(S.ShopClosed(false, true, nil), true, "sem virada vista: toca")
	t.eq(S.ShopClosed(false, true, S.RoundGrace), true, "passou a folga da virada: toca")

	-- o som do item pela raridade
	for _, r in { "Comum", "Raro", "Epico", "Lendario" } do
		local name = S.Grab(r)
		t.eq(name, "Grab_" .. r, "Grab " .. r)
		t.check(type(Config.Sounds[name or ""]) == "string" and Config.Sounds[name or ""] ~= "", "Config.Sounds." .. tostring(name) .. " tem ID")
	end
	t.eq(S.Grab("Mitico"), nil, "raridade que não existe: nenhum som")
	t.eq(S.Grab(nil), nil, "sem raridade: nenhum som")

	-- a esteira: lona andando e perto
	local far = Config.Sounds.MaxDistance
	t.eq(S.BeltRunning(16, 10, far), true, "andando e perto: toca")
	t.eq(S.BeltRunning(0, 10, far), false, "parada: não toca")
	t.eq(S.BeltRunning(16, far + 1, far), false, "longe: não toca")
	t.eq(S.BeltRunning(16, far, far), true, "no limite: toca")
	t.eq(S.BeltRunning(0 / 0, 10, far), false, "velocidade NaN: não toca")

	-- os nomes de som que o resto da tela usa (Legendary, LevelUp, ShopClosed, Treadmill, Siren) têm ID
	for _, name in { "Legendary", "LevelUp", "ShopClosed", "Treadmill", "Siren" } do
		t.check(type(Config.Sounds[name]) == "string" and Config.Sounds[name] ~= "", "Config.Sounds." .. name .. " tem ID")
	end

	-- a tela, pelo texto do código: cada som no seu momento
	local fx = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/FX.luau")
	t.check(string.find(fx, 'name ~= "Siren"', 1, true) ~= nil, "FX.Play: a sirene não toca uma vez por cima do laço")
	t.check(string.find(fx, "SoundRules.SirenLoop", 1, true) ~= nil, "FX: o laço da sirene vem da regra")
	t.check(string.find(fx, "function FX.Loop", 1, true) ~= nil, "FX.Loop existe")
	local loopBody = string.match(fx, "function FX%.Loop.-\nend\n") or ""
	t.check(string.find(loopBody, "Config.Sounds.LoopVolume", 1, true) ~= nil, "FX.Loop toca no LoopVolume")
	t.check(string.find(loopBody, "Config.Sounds.Volume", 1, true) == nil, "FX.Loop não usa o volume dos sons de uma vez")
	t.check(Config.Sounds.LoopVolume < Config.Sounds.Volume, "laços mais baixos que os sons de uma vez")
	t.check(Config.Sounds.LegendaryGap > 0, "LegendaryGap no Config")
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'FX.Sound("Legendary")', 1, true) ~= nil, "ClientMain: Legendary para todos, sem posição")
	t.check(string.find(main, 'FX.Sound("LevelUp")', 1, true) ~= nil, "ClientMain: LevelUp só do Event do dono, sem posição")
	t.check(string.find(main, "SoundFX", 1, true) ~= nil, "ClientMain liga o SoundFX")
	local sfx = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/SoundFX.luau")
	t.check(string.find(sfx, 'FX.Loop("Treadmill"', 1, true) ~= nil, "SoundFX: laço da esteira")
	t.check(string.find(sfx, 'FX.Sound("ShopClosed"', 1, true) ~= nil, "SoundFX: FECHADA")
	t.check(string.find(sfx, "SoundRules.ShopClosed", 1, true) ~= nil, "SoundFX: FECHADA vem da regra")
end
