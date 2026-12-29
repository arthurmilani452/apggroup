-- O funil do começo (Shared/FunnelRules): só gente nova, um passo por vez, e nenhum passo da frente antes dos de trás.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/FunnelRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = Config.Analytics.Funnel
	local function save(over)
		local data = { Tutorial = 0, Stats = { Delivered = 0, ShopsRobbed = {} } }
		for key, value in over or {} do
			data[key] = value
		end
		return data
	end
	t.check(R.New(save(), 3), "acabou de chegar")
	t.check(not R.New(save({ Tutorial = 3 }), 3), "no meio da lição não é novo")
	t.check(not R.New(save({ Stats = { Delivered = 5 } }), 3), "quem já entregou também não")
	t.check(not R.New(save(), F.Fresh + 1), "nem quem já tinha tempo de jogo")
	t.check(not R.New(save({ Stats = { Funnel = 2, Delivered = 0 } }), 3), "quem já está no funil não começa de novo")

	-- a vida de uma pessoa: cada coisa que ela faz anda um passo
	local data, last = save(), 0
	local function go(seconds, spawned)
		last = R.Reach(last, R.Facts(data, seconds, spawned))
		return last
	end
	t.eq(go(1, false), 1, "entrou")
	t.eq(go(20, true), 2, "saiu da abertura")
	for lesson = 2, 6 do
		data.Tutorial = lesson
		t.eq(go(60, true), lesson + 1, "a lição " .. lesson)
	end
	t.eq(go(700, true), 7, "dez minutos sem outra loja: espera a vez")
	data.Stats.ShopsRobbed = { Pastelaria = true }
	t.eq(go(700, true), 7, "a mesma loja não é outra")
	data.Stats.ShopsRobbed.Padaria = true
	t.eq(go(700, true), 9, "a segunda loja, e os dez minutos que já tinha")
	t.eq(go(9000, true), #F.Steps, "e acabou")

	-- cada passo tem um nome curto, que começa pelo número dele (o painel do Roblox mostra assim), e nenhum repete
	local seen = {}
	for i, step in F.Steps do
		t.check(string.sub(step.Name, 1, 2) == i .. " " and #step.Name <= 24, "nome do passo " .. i .. ": " .. step.Name)
		t.check(not seen[step.Id], "passo repetido: " .. step.Id)
		seen[step.Id] = true
	end
	-- os campos de um registro (a loja, a zona) vão com o NOME da chave: com o item do Enum o Roblox aceita calado e joga fora
	local logs = t.readFile("avenida/src/ServerScriptService/Game/Analytics.luau")
	t.check(string.find(logs, '["CustomField0" .. index].Name', 1, true) ~= nil, "a chave do campo é texto")
end
