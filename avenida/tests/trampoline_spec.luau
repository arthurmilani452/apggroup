-- Trampolins (Task 14): a velocidade do pulo, a altura com e sem malote e a curva em que a lona afunda e volta com mola.
return function(t)
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local T = Config.Trampoline
	local near = function(a, b, e) return math.abs(a - b) <= (e or 1e-6) end

	t.eq(T.Height, 30, "altura do trampolim")
	t.eq(T.CarryHeight, 8, "altura com malote")
	t.eq(T.Cooldown, 0.5, "intervalo")
	t.check(T.CarryHeight < T.Height, "com malote pula menos (não dá para fugir por cima do muro)")

	-- v = raiz(2 g h): sobe exatamente a altura pedida
	local g = 196.2
	t.check(near(F.BounceSpeed(30, g), math.sqrt(2 * g * 30)), "velocidade com a altura de 30")
	t.check(near(F.BounceSpeed(30, g), 108.5, 0.1), "o número: 108,5 studs/s")
	t.check(near(F.BounceSpeed(8, g), math.sqrt(2 * g * 8)) and near(F.BounceSpeed(8, g), 56.03, 0.01), "velocidade com malote")
	t.check(near(F.BounceSpeed(30, g) ^ 2 / (2 * g), 30), "a altura volta da velocidade")
	t.eq(F.BounceSpeed(0, g), 0, "altura zero")
	t.eq(F.BounceSpeed(-5, g), 0, "altura negativa não vira número imaginário")
	t.eq(F.BounceSpeed(30, 0), 0, "sem gravidade não calcula")

	-- a altura: sem malote Height, com malote CarryHeight
	t.eq(F.BounceHeight(false), 30, "sem malote")
	t.eq(F.BounceHeight(true), 8, "com malote")

	-- a lona afunda e volta em DipTime com mola
	t.eq(F.PadDip(0), 0, "começa parada")
	t.eq(F.PadDip(-1), 0, "antes do pulo")
	t.eq(F.PadDip(T.DipTime), 0, "volta ao lugar")
	t.eq(F.PadDip(T.DipTime + 1), 0, "depois de acabar")
	t.check(near(F.PadDip(T.DownTime), T.Dip, 1e-9), "no fundo: 0,6")
	local deepest, highest = 0, 0
	local steps = 700
	for i = 0, steps do
		local d = F.PadDip(T.DipTime * i / steps)
		deepest = math.max(deepest, d)
		highest = math.min(highest, d)
	end
	t.check(near(deepest, T.Dip, 1e-3), "nunca afunda mais que Dip")
	t.check(highest < -0.02 and highest > -0.5 * T.Dip, "a mola passa do ponto e sobe um pouco acima da lona parada")
	local prev = 0
	for i = 1, 20 do
		local d = F.PadDip(T.DownTime * i / 20)
		t.check(d >= prev - 1e-9, "desce sem voltar")
		prev = d
	end
	t.check(T.DownTime > 0 and T.DownTime < T.DipTime / 2, "a descida é a parte curta")

	-- o pulo vai à tela de quem pulou (revisão final, I2): a mensagem do servidor e a leitura da tela
	local top = F.BounceSpeed(T.Height, g)
	t.eq(F.LaunchSpeed(F.LaunchData(top), g), top, "a tela lê a velocidade que o servidor manda")
	t.eq(F.LaunchSpeed(F.LaunchData(F.BounceSpeed(T.CarryHeight, g)), g), F.BounceSpeed(T.CarryHeight, g), "com malote também")
	t.eq(F.LaunchSpeed(nil, g), nil, "sem mensagem")
	t.eq(F.LaunchSpeed("108", g), nil, "mensagem que não é tabela")
	t.eq(F.LaunchSpeed({ speed = "108" }, g), nil, "velocidade em texto")
	t.eq(F.LaunchSpeed({ speed = 0 / 0 }, g), nil, "NaN")
	t.eq(F.LaunchSpeed({ speed = 0 }, g), nil, "zero")
	t.eq(F.LaunchSpeed({ speed = -50 }, g), nil, "para baixo")
	t.eq(F.LaunchSpeed({ speed = top * 1.01 }, g), nil, "acima do pulo mais alto")
	t.eq(F.LaunchSpeed({ speed = math.huge }, g), nil, "infinito")

	-- a ligação: o servidor manda o "Launch" pelo Event (confiável) com LaunchData, e a tela (AttackInput) lê com LaunchSpeed e
	-- põe na raiz; o Bounce continua indo para todos e o Flip só para quem pulou
	local server = t.readFile("avenida/src/ServerScriptService/Game/Trampolines.luau")
	t.check(string.find(server, 'tell(remotes.Event, player, "Launch", Formulas.LaunchData(speed))', 1, true) ~= nil,
		"Trampolines manda Event \"Launch\" a quem pulou")
	t.check(string.find(server, 'remotes.Effect:FireAllClients("Bounce"', 1, true) ~= nil, "Bounce (boing) para todos")
	t.check(string.find(server, 'tell(remotes.Effect, player, "Flip"', 1, true) ~= nil, "Flip só para quem pulou")
	local client = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/AttackInput.luau")
	local at = string.find(client, 'kind == "Launch"', 1, true)
	t.check(at ~= nil, "AttackInput trata o Event \"Launch\"")
	if at then
		local block = string.sub(client, at, (string.find(client, 'kind == "', at + 10, true) or at + 900) - 1) -- até o próximo aviso
		t.check(string.find(block, "Formulas.LaunchSpeed(data", 1, true) ~= nil, "a tela confere com Formulas.LaunchSpeed")
		t.check(string.find(block, "root.AssemblyLinearVelocity = Vector3.new(v.X, speed, v.Z)", 1, true) ~= nil,
			"a tela põe a velocidade para cima na raiz, mantendo X e Z")
	end
	t.check(string.find(client, 'Remotes:WaitForChild("Event").OnClientEvent', 1, true) ~= nil, "pelo Event (confiável)")
end
