-- As contas das cenas da fuga (Shared/CutRules)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/CutRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local S = Config.Cutscenes.Sewer

	-- o relógio do bueiro: dura a viagem; se o jogador demora a chegar, a tela fica escura esperando
	t.eq(R.Clock(0, 2, nil, S.Gate), 0)
	t.eq(R.Clock(5, 2, nil, S.Gate), S.Gate, "sem chegar, espera no escuro")
	t.eq(R.Clock(2, 2, 1, S.Gate), 1, "chegou no meio (o normal): acaba com a viagem")
	t.check(math.abs(R.Clock(2, 2, 2, S.Gate) - S.Gate) < 1e-9, "chegou tarde: continua dali, sem pulo")
	t.eq(R.Clock(9, 2, 2, S.Gate), 1)

	-- olha o buraco, escurece, túnel, abre na saída
	local seen, last = {}, 0
	for i = 0, 200 do
		local part, u, dark = R.Sewer(i / 200, S)
		seen[part] = true
		t.check(u >= 0 and u <= 1 and dark >= 0 and dark <= 1, "partes de 0 a 1")
		t.check(math.abs(dark - last) < 0.12, "a tela não pisca")
		last = dark
	end
	t.check(seen.dive and seen.tunnel and seen.out, "as três partes")
	t.eq(select(3, R.Sewer(0, S)), 0, "começa aberta")
	t.eq(select(3, R.Sewer(1, S)), 0, "termina aberta")
	t.eq(select(3, R.Sewer(0.5, S)), 1, "no meio, escura: é quando o servidor passa o jogador para a saída")

	-- o mergulho: fica atrás e acima, e no fim está em cima do buraco, olhando para baixo
	local back, height, aim = R.Dive(0, S)
	t.eq(back, S.Back)
	t.eq(height, S.Eye)
	t.eq(aim, S.Aim)
	back, height, aim = R.Dive(1, S)
	t.eq(back, 0)
	t.eq(height, 1)
	t.eq(aim, 0)

	for i = 1, S.Rings do
		local r = R.Ring(0.4, i, S.Rings)
		t.check(r >= 0 and r <= 1, "anel")
	end

	-- a câmera do ESCAPOU! começa e termina no lugar dela
	t.eq(R.Pull(0), 0)
	t.eq(R.Pull(1), 0)
	t.eq(R.Pull(0.5), 1)

	-- os quadros do Moon Animator: fora de ordem, pulados e com lixo no meio
	local n = R.Numbers({ "10", "Origem", "0", "2", "x", "30" })
	t.eq(table.concat(n, " "), "0 2 10 30")
	local a, b, k = R.Pick(n, 0)
	t.check(a == 0 and b == 2 and k == 0, "começo")
	a, b, k = R.Pick(n, 0.5)
	t.check(a == 10 and b == 30 and math.abs(k - 0.25) < 1e-9, "no meio, entre 10 e 30")
	a, b, k = R.Pick(n, 1)
	t.check(b == 30 and k == 1, "fim")
	t.eq(R.PathTime({ 0, 90 }), 1.5)
	t.eq(R.PathTime({ 0, 1 }), 0.5)
	t.eq(R.PathTime({ 0, 9000 }), 4, "cena feita longa demais não prende o jogador")

	-- a viagem é a do servidor (F-6) e as cenas são curtas
	t.check(Config.Cutscenes.Escaped.Seconds >= 1 and Config.Cutscenes.Escaped.Seconds <= 2, "ESCAPOU! curto")

	-- a fonte: devolve a câmera, não roda com nocaute, respeita as duas chaves e aceita o caminho do dono
	local cut = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau")
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	for _, what in { "function Cutscenes.Sewer(at: Vector3, to: Vector3, seconds: number?): boolean", "function Cutscenes.Escaped(): boolean",
		'"CameraPaths"', '"LessMotion"', '"LowGfx"', '"ESCAPED_BANNER"', 'GetAttribute("Knocked") ~= true', "pcall(restoreCamera)" } do
		t.check(string.find(cut, what, 1, true) ~= nil, "Cutscenes: " .. what)
	end
	for _, name in { "Sewer", "Escaped" } do
		t.check(string.find(main, "\t\t" .. name .. " = function()\n\t\t\treturn false", 1, true) ~= nil, "o substituto do ClientMain tem " .. name)
	end
end
