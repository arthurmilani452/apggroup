-- Os presentes por tempo de jogo (Shared/GiftRules) e os visuais raros do cachorro (Shared/LookRules), sem Roblox: as horas, o dia, o que cada um dá, o
-- que nunca acontece duas vezes, e quanto isso pesa no dinheiro de quem joga.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Gifts = t.require("ReplicatedStorage/Shared/GiftRules")
	local Looks = t.require("ReplicatedStorage/Shared/LookRules")
	local G = Config.Gifts
	local DAY = 86400
	local noon = 20000 * DAY + 15 * 3600 -- meio-dia de Brasília

	---------------------------------------------------------------------
	-- A lista
	---------------------------------------------------------------------
	t.eq(#G.List, 12, "doze por dia")
	local before, seconds, cookies = 0, 0, 0
	for k, gift in G.List do
		t.check(gift.At > before, "o " .. k .. " abre depois do anterior")
		before = gift.At
		seconds += gift.Seconds or 0
		cookies += gift.Cookies or 0
		local kinds = 0
		for _, key in { "Seconds", "Smoke", "Banana", "Parts", "Decoder", "Cookies" } do
			kinds += if gift[key] then 1 else 0
		end
		t.check(kinds >= 1 and kinds <= 2, "o " .. k .. " cabe na etiqueta: uma ou duas coisas")
		t.check(gift.Decoder == nil or Config.Shops and gift.Decoder == "Comum" or gift.Decoder == "Raro", "decodificador que existe")
	end
	t.eq(G.List[1].At, 120, "o primeiro sai em 2 minutos de jogo")
	t.check(G.List[3].At <= 360 and G.List[3].Cookies ~= nil, "o primeiro biscoito sai numa partida curta")
	t.eq(G.List[12].At, 3600, "o último, em uma hora")
	t.eq(cookies, 4, "quatro biscoitos no dia cheio")
	-- não deixa o jogo fácil: a hora inteira paga menos de um décimo do que a máquina sozinha rende nela
	t.check(seconds <= 0.1 * G.List[12].At, "dinheiro do dia: " .. seconds .. " s da renda")

	---------------------------------------------------------------------
	-- O dia de cada um
	---------------------------------------------------------------------
	local state, owed = Gifts.Visit(nil, noon, 5000)
	t.eq(state.Base, 5000, "o relógio do dia começa na hora em que ele chega")
	t.eq(#owed, 0, "nada atrasado para quem nunca teve")
	t.eq(Gifts.Played(state, 5000), 0, "zero minutos")
	t.eq(Gifts.Ready(state, 1, 5119), false, "faltando um segundo, ainda não")
	t.eq(Gifts.Ready(state, 1, 5120), true, "dois minutos: saiu")
	local k, left = Gifts.Next(state, 5030)
	t.eq(k, 1, "o próximo é o primeiro")
	t.eq(left, 90, "faltam 90 s")
	-- caiu a internet: o tempo já jogado continua valendo, e o tempo fora não conta
	local again, late = Gifts.Visit(state, noon + 3600, 5110)
	t.eq(again.Base, 5000, "voltou no mesmo dia: continua de onde parou")
	t.eq(#late, 0, "e nada é dado sozinho")
	t.eq(Gifts.Ready(again, 1, 5110), false, "a hora que passou fora do jogo não conta")

	-- pegar: só o que está pronto, e uma vez só
	t.eq(Gifts.Take(state, 1, 5119), false, "cedo demais")
	t.eq(Gifts.Take(state, 1, 5120), true, "agora sim")
	t.eq(Gifts.Take(state, 1, 9999), false, "o mesmo, nunca duas vezes")
	t.eq(Gifts.Taken(state, 1), true, "está marcado")
	t.eq(state.Count, 1, "conta quantos ele já pegou na vida")
	for _, wrong in { 0, 13, -1, 1.5, "1", "Kit", {}, 0 / 0, math.huge } :: { any } do
		t.eq(Gifts.Take(state, wrong, 1e9), false, "pedido torto não vale: " .. tostring(wrong))
	end
	t.eq(Gifts.Take(state, nil, 1e9), false, "nem vazio")
	-- fora de ordem também vale: esqueceu o 2, pega o 3
	t.eq(Gifts.Take(state, 3, 5000 + 360), true, "o terceiro antes do segundo")
	t.eq(table.concat(Gifts.Open(state, 5000 + 360), ","), "2", "o segundo continua esperando")
	local nextOne = Gifts.Next(state, 5000 + 360)
	t.eq(nextOne, 4, "e o que vem é o quarto")

	-- a virada do dia: o que estava pronto entra sozinho, e os doze voltam
	local tomorrow = noon + DAY
	local fresh, back = Gifts.Visit(state, tomorrow, 5000 + 560)
	t.eq(table.concat(back, ","), "2,4", "o 2 e o 4 tinham ficado para trás")
	t.eq(fresh.Got, 0, "dia novo, doze novos")
	t.eq(fresh.Base, 5560, "contando de agora")
	t.eq(fresh.Count, 2 + 2, "os que entraram sozinhos também contam")
	t.eq(fresh.Day, state.Day + 1, "o dia de Brasília")
	local same = Gifts.Visit(fresh, tomorrow + 60, 5600)
	t.eq(same.Base, 5560, "dentro do dia nada muda")
	-- o relógio de outro servidor um pouco atrasado não devolve o dia de ontem
	local early, none = Gifts.Visit(fresh, tomorrow - DAY, 5600)
	t.eq(early.Day, fresh.Day, "amanhã ainda vale")
	t.eq(#none, 0, "sem pagar de novo")
	-- todos pegos
	local full = Gifts.Visit(nil, noon, 0)
	for n = 1, 12 do
		t.eq(Gifts.Take(full, n, 3600), true, "o " .. n)
	end
	t.eq(Gifts.Next(full, 3600), nil, "acabaram os de hoje")
	t.eq(#Gifts.Open(full, 1e6), 0, "nada mais espera")

	-- save torto não quebra nem dá presente
	for _, raw in { 5, "x", {}, { Day = "a", Base = {}, Got = -3 }, { Day = 0 / 0, Base = math.huge, Got = 1e300 }, { Day = 1e12, Base = 0, Got = 0 } } :: { any } do
		local clean, gone = Gifts.Visit(raw, noon, 700)
		t.eq(clean.Day, Gifts.Day(noon), "volta ao dia de hoje")
		t.check(clean.Base >= 0 and clean.Base <= 700, "sem tempo inventado")
		t.check(#gone <= 12, "no máximo os doze")
	end
	-- voltamos de uma versão com mais presentes: os doze daqui que ele já pegou continuam pegos (se zerasse, sairiam de novo)
	t.eq(Gifts.Clean({ Day = Gifts.Day(noon), Base = 0, Got = 2 ^ 14 - 1, Count = 14 }).Got, 2 ^ #G.List - 1, "o que já foi não sai outra vez")
	t.eq(Gifts.Clean({ Day = Gifts.Day(noon), Base = 0, Got = 2 ^ 13 + 5, Count = 3 }).Got, 5, "só os daqui")
	local ahead = Gifts.Visit({ Day = Gifts.Day(noon), Base = 9000, Got = 0, Count = 0 }, noon, 700)
	t.eq(Gifts.Played(ahead, 700), 0, "a base maior que o tempo dele não vira tempo negativo")

	---------------------------------------------------------------------
	-- O que vem dentro
	---------------------------------------------------------------------
	local profile: any = { Wallet = 100, Parts = 0, Escape = { Smoke = 0, Banana = 0, Skate = false }, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Looks = { Cookies = 1, Own = {}, On = "" } }
	local items = Gifts.Give(Config.Escape, profile, { 1 }, 8)
	t.eq(items[1].kind, "Money", "o primeiro é dinheiro")
	t.eq(items[1].amount, G.List[1].Seconds * 8, "pela renda da máquina dele")
	t.eq(profile.Wallet, 100 + G.List[1].Seconds * 8, "e entrou na carteira")
	items = Gifts.Give(Config.Escape, profile, { 3 }, 8)
	t.eq(items[1].kind, "Cookie", "o biscoito")
	t.eq(profile.Looks.Cookies, 2, "guardado junto com o que ele já tinha")
	-- vários de uma vez (a virada do dia): soma, uma linha por coisa
	items = Gifts.Give(Config.Escape, profile, { 1, 4, 7 }, 8)
	t.eq(#items, 2, "dinheiro e biscoito, uma linha cada")
	t.eq(items[1].amount, (G.List[1].Seconds + G.List[4].Seconds) * 8, "o dinheiro somado")
	-- a mochila cheia vira dinheiro, como nas missões
	profile.Escape = { Smoke = Config.Escape.Smoke.Max, Banana = Config.Escape.Banana.Max, Skate = false }
	local wallet = profile.Wallet
	Gifts.Give(Config.Escape, profile, { 2 }, 8)
	t.eq(profile.Escape.Smoke, Config.Escape.Smoke.Max, "não passa do limite")
	t.check(profile.Wallet > wallet, "o que não cabe vira dinheiro")
	-- sem a tabela dos visuais (save antigo), ele cria
	local old: any = { Wallet = 0 }
	Gifts.Give(Config.Escape, old, { 12 }, 2)
	t.eq(old.Looks.Cookies, G.List[12].Cookies, "save antigo ganha a dele")
	t.eq(old.Decoders.Raro, 1, "e o decodificador")

	---------------------------------------------------------------------
	-- Os visuais raros
	---------------------------------------------------------------------
	local list = Config.HomeGuards.Dog.Looks
	t.eq(#list, 5, "cinco visuais")
	local total, last = 0, 0
	for i, look in list do
		t.check(look.Cookies > last, "cada um mais raro que o anterior")
		last = look.Cookies
		total += look.Cookies
		t.eq(Looks.Rig(look.Kind), #Config.HomeGuards.Dog.Levels + i, "a ordem dele no DogLook")
	end
	t.eq(list[1].Cookies, 3, "o primeiro sai em 3 biscoitos")
	t.check(total / cookies >= 20, "os cinco levam mais de 20 dias cheios: " .. total)
	t.eq(Looks.Rig(""), nil, "sem visual: o do nível")
	t.eq(Looks.Rig("Nada"), nil, "um que não existe também")

	local own = Looks.Clean(nil)
	t.eq(own.Cookies, 0, "começa sem nenhum")
	t.eq(own.On, "", "com o de sempre")
	t.eq(Looks.Wear(own, "Cristal"), false, "não usa o que não tem")
	local ok, why = Looks.Buy(own, "Cristal")
	t.eq(ok, false, "sem biscoito não leva")
	t.eq(why, "LOOK_SHORT", "e sabe por quê")
	own.Cookies = 5
	t.eq(Looks.Buy(own, "Cristal"), true, "com 5 leva")
	t.eq(own.Cookies, 2, "e paga 3")
	t.eq(own.On, "Cristal", "já sai vestido")
	ok, why = Looks.Buy(own, "Cristal")
	t.eq(ok, false, "o mesmo não se paga duas vezes")
	t.eq(own.Cookies, 2, "nem cobra")
	t.eq(Looks.Wear(own, ""), true, "volta ao de sempre")
	t.eq(own.On, "", "de verdade")
	t.eq(Looks.Wear(own, "Cristal"), true, "e veste de novo de graça")
	for _, wrong in { "Anjo", "cristal", "Own", 1, {}, 0 / 0 } :: { any } do
		t.eq(Looks.Wear(own, wrong), false, "não veste: " .. tostring(wrong))
	end
	t.eq((Looks.Buy(own, "Dono")), false, "nem compra o que não existe")
	local coming = Looks.Next(own)
	t.eq(coming and coming.Kind, "Anjo", "o próximo que falta")
	t.eq(coming.Have, 2, "com 2")
	t.eq(coming.Need, 8, "de 8")
	local all = Looks.Clean({ Cookies = 1, Own = { Cristal = true, Anjo = true, Dragao = true, Carneiro = true, Galaxia = true }, On = "Galaxia" })
	t.eq(Looks.Next(all), nil, "tem todos")
	-- save torto
	local clean = Looks.Clean({ Cookies = -4, Own = { Cristal = true, Fantasma = true, Anjo = "sim" }, On = "Fantasma" })
	t.eq(clean.Cookies, 0, "sem biscoito negativo")
	t.eq(clean.Own.Cristal, true, "o dele fica")
	t.eq(clean.Own.Anjo, nil, "só vale o verdadeiro")
	t.eq(Looks.Clean({ Own = { Cristal = true, [3] = true }, On = "Anjo" }).On, "", "e não veste o que não tem")
	t.eq(Looks.Clean({ Own = { Cristal = true, [3] = true } }).Own[3], nil, "nome é texto")
	-- um visual que esta versão não conhece (voltamos de uma versão mais nova): comprado é para sempre, e aqui o cachorro aparece no jeito de sempre
	t.check(clean.Own.Fantasma == true and clean.On == "Fantasma", "o que ela comprou não some do save")
	t.eq(Looks.Skin(clean), 0, "no quintal, o de sempre")
	t.eq(Looks.Next(clean).Kind, "Anjo", "o próximo é um dos que esta versão tem")
	clean.Cookies = 8
	t.eq(Looks.Buy(clean, "Anjo"), true, "compra outro")
	t.check(clean.Own.Fantasma == true and clean.Own.Anjo == true and Looks.Clean(clean).Own.Fantasma == true, "e o de lá continua guardado")
	t.eq(Looks.Clean({ Cookies = 1e400 }).Cookies, 0, "nem infinito")
	t.eq(Looks.Skin(all), 10, "o que está usando, em número")
	t.eq(Looks.Skin({ Cookies = 0, Own = {}, On = "Anjo" }), 0, "o que não é dele não aparece")
	for _, raw in { 1, "x", {}, { On = "Anjo" }, { Own = {}, On = {} } } :: { any } do
		t.eq(Looks.Skin(raw), 0, "save torto: o de sempre")
	end
	t.eq(Looks.Skin(nil), 0, "sem save também")
end
