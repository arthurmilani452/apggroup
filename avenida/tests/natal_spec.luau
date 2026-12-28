-- Natal: as regras puras (a data, o presente do dia, a neve por rótulo), o Config, os textos e o servidor com um mundo falso
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Rules = t.require("ReplicatedStorage/Shared/NatalRules")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local C = Config.Natal

	-- segundos Unix de uma hora de Brasília (UTC-3) de dezembro de 2026 (dia 23 = 0h do primeiro dia)
	local function brt(day, hour, minute, second)
		return C.From + (day - 23) * 86400 + hour * 3600 + (minute or 0) * 60 + (second or 0)
	end

	---------------------------------------------------------------------
	-- o período
	---------------------------------------------------------------------
	t.eq(C.From, 1797994800, "começa em 23/12/2026 0h de Brasília")
	t.eq(C.Until, 1799290800, "acaba em 7/1/2027 0h de Brasília")
	t.eq(C.Test, nil, "Test nunca vai ligado")
	t.check(not Rules.Active(C, C.From - 1), "um segundo antes não é Natal")
	t.check(Rules.Active(C, C.From), "liga no primeiro segundo")
	t.check(Rules.Active(C, C.Until - 1), "o último segundo ainda é")
	t.check(not Rules.Active(C, C.Until), "desliga na data fim")
	t.check(not Rules.Active(nil, C.From), "sem a tabela, não é")
	local test = table.clone(C)
	test.Test = true
	t.check(Rules.Active(test, 0) and Rules.Active(test, C.Until + 1e6), "Test liga fora do período")

	-- o dia vira à meia-noite de Brasília, não à de Greenwich
	t.eq(Rules.Day(C, brt(23, 0)), Rules.Day(C, brt(23, 23, 59, 59)), "o dia inteiro é o mesmo")
	t.eq(Rules.Day(C, brt(24, 0)), Rules.Day(C, brt(23, 0)) + 1, "meia-noite de Brasília: dia novo")
	t.eq(Rules.Day(C, brt(23, 20, 59, 59)), Rules.Day(C, brt(23, 21)), "21h (meia-noite de Greenwich) não vira o dia")
	t.eq((C.Until - C.From) / 86400, 15, "15 dias de presente")

	---------------------------------------------------------------------
	-- pode pegar?
	---------------------------------------------------------------------
	local function can(state, now, cfg)
		local ok, why = Rules.CanClaim(cfg or C, state, now)
		return tostring(ok) .. ":" .. tostring(why)
	end
	local day = Rules.Day(C, brt(25, 0))
	t.eq(can({ Day = 0, Count = 0 }, brt(25, 10)), "true:nil", "nunca pegou")
	t.eq(can({ Day = day, Count = 1 }, brt(25, 23, 59, 59)), "false:NATAL_TODAY", "já pegou hoje")
	t.eq(can({ Day = day, Count = 1 }, brt(26, 0)), "true:nil", "na virada, de novo")
	t.eq(can({ Day = day, Count = 1 }, brt(24, 12)), "false:NATAL_TODAY", "relógio para trás não paga")
	t.eq(can({ Day = 0, Count = 0 }, C.Until), "false:NATAL_OVER", "acabou")
	t.eq(can({ Day = 0, Count = 0 }, C.From - 1), "false:NATAL_OVER", "ainda não começou")
	t.eq(can(nil, brt(25, 10)), "true:nil", "save sem o campo: nunca pegou")
	t.eq(can({ Day = 0 / 0, Count = "x" }, brt(25, 10)), "true:nil", "save estragado conta como nunca")
	t.eq(can({ Day = day, Count = 1 }, C.Until + 400 * 86400, test), "true:nil", "Test: paga fora do período")

	---------------------------------------------------------------------
	-- o presente número n
	---------------------------------------------------------------------
	local income = Formulas.FarmIncome(1)
	local function look(g)
		return ("%d|%d|%d|%d|%d|%s"):format(g.Number, g.Money, g.Smoke, g.Banana, g.Parts, tostring(g.Decoder))
	end
	t.eq(look(Rules.Gift(C, 0, income)), "1|360|1|1|0|nil", "1º: 3 minutos da farm, fumaça e casca")
	t.eq(look(Rules.Gift(C, 1, income)), "2|360|0|0|0|Comum", "2º")
	t.eq(look(Rules.Gift(C, 2, income)), "3|360|0|0|10|nil", "3º")
	t.eq(look(Rules.Gift(C, 3, income)), "4|360|2|0|0|nil", "4º")
	t.eq(look(Rules.Gift(C, 4, income)), "5|1080|0|0|0|Raro", "5º: três vezes o dinheiro")
	t.eq(look(Rules.Gift(C, 5, income)), "6|360|1|1|0|nil", "6º: a roda recomeça e o número segue")
	t.eq(look(Rules.Gift(C, 14, income)), "15|1080|0|0|0|Raro", "15º, o último dia de quem não faltou")
	t.eq(Rules.Gift(C, 0, Formulas.FarmIncome(3)).Money, math.floor(180 * Formulas.FarmIncome(3) + 0.5), "a farm do próprio jogador, arredondada")
	t.eq(Rules.Gift(C, 0, 0 / 0).Money, 0, "renda estranha não vira dinheiro estranho")
	for _, g in C.Gifts do
		t.check(g.Decoder == nil or (Config.Decoders[g.Decoder] and Config.Decoders[g.Decoder].Enabled), "o decodificador existe no jogo")
	end

	---------------------------------------------------------------------
	-- aplica no save, tudo de uma vez
	---------------------------------------------------------------------
	local function save(count, over)
		local data = {
			Wallet = 100, Parts = 3, Farm = 1, Tutorial = Config.Tutorial.Steps + 1,
			Decoders = { Comum = 0, Raro = 0, Epico = 0 },
			Escape = { Smoke = 0, Banana = 0, Skate = false },
			Natal = { Day = 0, Count = count or 0 },
		}
		for k, v in over or {} do
			data[k] = v
		end
		return data
	end
	local d = save(0)
	local g = Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(look(g), "1|360|1|1|0|nil", "o que foi dado")
	t.eq(d.Wallet, 460, "dinheiro na carteira")
	t.eq(d.Escape.Smoke .. ":" .. d.Escape.Banana .. ":" .. tostring(d.Escape.Skate), "1:1:false", "as ferramentas, e o skate como estava")
	t.eq(d.Natal.Day .. ":" .. d.Natal.Count, day .. ":1", "marca o dia e a conta")
	t.eq(Rules.Apply(C, Config, d, brt(25, 10), income), nil, "o segundo pedido do dia não dá nada")
	t.eq(d.Wallet .. ":" .. d.Escape.Smoke .. ":" .. d.Natal.Count, "460:1:1", "e não mexe no save")
	t.eq(Rules.Apply(C, Config, d, brt(24, 10), income), nil, "nem com o relógio para trás")
	t.eq(look(Rules.Apply(C, Config, d, brt(28, 0), income)), "2|360|0|0|0|Comum", "faltou dois dias: segue do segundo")
	t.eq(d.Decoders.Comum, 1, "decodificador no save")
	t.eq(look(Rules.Apply(C, Config, d, brt(29, 0), income)), "3|360|0|0|10|nil", "terceiro")
	t.eq(d.Parts, 13, "peças no save")
	t.eq(Rules.Apply(C, Config, save(0), C.Until, income), nil, "acabou: nada")

	-- mochila cheia: a ferramenta que não cabe vira dinheiro pelo preço dela
	local E = Config.Escape
	d = save(0, { Escape = { Smoke = E.Smoke.Max, Banana = 0, Skate = true } })
	g = Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(look(g), ("1|%d|0|1|0|nil"):format(360 + E.Smoke.Price), "a fumaça virou dinheiro")
	t.eq(d.Wallet, 100 + 360 + E.Smoke.Price, "o dinheiro dela entrou")
	t.eq(d.Escape.Smoke .. ":" .. d.Escape.Banana .. ":" .. tostring(d.Escape.Skate), E.Smoke.Max .. ":1:true", "nunca passa do limite")
	d = save(3, { Escape = { Smoke = E.Smoke.Max - 1, Banana = 0, Skate = false } })
	g = Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(look(g), ("4|%d|1|0|0|nil"):format(360 + E.Smoke.Price), "coube uma das duas")
	d = save(0, { Escape = { Smoke = E.Smoke.Max + 2, Banana = 0, Skate = false } })
	Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(d.Escape.Smoke, E.Smoke.Max + 2, "um save já acima do limite não perde nada")

	-- save antigo, sem os campos
	d = { Wallet = 5, Farm = 1 }
	g = Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(d.Wallet .. ":" .. d.Escape.Smoke .. ":" .. d.Escape.Banana .. ":" .. d.Natal.Count, "365:1:1:1", "save sem Escape nem Natal")
	d = { Wallet = 5, Farm = 1, Natal = { Day = 0, Count = 1 } }
	Rules.Apply(C, Config, d, brt(25, 10), income)
	t.eq(d.Decoders.Comum, 1, "save sem Decoders")

	---------------------------------------------------------------------
	-- o que a tela recebe
	---------------------------------------------------------------------
	local function items(list)
		local out = {}
		for _, i in list do
			table.insert(out, i.kind .. "=" .. i.amount .. (if i.id then "/" .. i.id else ""))
		end
		return table.concat(out, " ")
	end
	t.eq(items(Rules.Items(Rules.Gift(C, 0, income))), "Money=360 Smoke=1 Banana=1", "a lista do 1º")
	t.eq(items(Rules.Items(Rules.Gift(C, 1, income))), "Money=360 Decoder=1/Comum", "a do 2º")
	t.eq(items(Rules.Items(Rules.Gift(C, 2, income))), "Money=360 Parts=10", "a do 3º")

	t.eq(Rules.NextAt(C, brt(25, 10)), brt(26, 0), "o próximo é na meia-noite de Brasília")
	t.eq(Rules.NextAt(C, brt(25, 23, 59, 59)), brt(26, 0), "um segundo antes também")
	t.eq(Rules.NextAt(C, brt(26, 0)), brt(27, 0), "na meia-noite em ponto já é o dia seguinte")
	t.eq(Rules.NextAt(C, C.Until - 1), nil, "no último dia não há amanhã")
	t.eq(Rules.NextAt(C, C.Until - 86400), nil, "nem no começo dele")
	t.eq(Rules.NextAt(C, C.Until - 86401), C.Until - 86400, "na véspera há")
	t.check(Rules.NextAt(test, C.Until + 5) > C.Until + 5, "Test: sempre há amanhã")

	local s = Rules.State(C, { Day = 0, Count = 2 }, brt(25, 10))
	t.eq(tostring(s.Count) .. tostring(s.Ready) .. tostring(s.NextAt), "2true" .. brt(26, 0), "presente esperando")
	s = Rules.State(C, { Day = day, Count = 3 }, brt(25, 10))
	t.eq(tostring(s.Count) .. tostring(s.Ready), "3false", "já pegou hoje")
	t.eq(Rules.State(C, { Day = day, Count = 3 }, brt(26, 0)).Ready, true, "a virada do dia acende de novo")
	t.eq(Rules.State(C, { Day = 0, Count = 0 }, C.Until), nil, "fora do período a tela não recebe nada")

	---------------------------------------------------------------------
	-- a neve por rótulo
	---------------------------------------------------------------------
	local function bright(hex)
		local n = tonumber(hex, 16)
		return (n // 65536) * 0.299 + (n // 256 % 256) * 0.587 + (n % 256) * 0.114
	end
	local SNOWY = { -- modelo, rótulo, cor
		{ "ArvoreRedonda", "Leaves", "76CA4E" }, { "ArvoreRedonda", "Leaves", "54B644" },
		{ "Pinheiro", "Pine", "5CBA62" }, { "Pinheiro", "Pine", "329656" },
		{ "ArvoreAlta", "FolhaClara", "64D34F" }, { "ArvoreFlorida", "CopaClara", "FFB4F0" },
		{ "Arbusto1", "Folha", "54B042" }, { "Arbusto3", "FolhaClara", "64D34F" }, { "ArbustoEsconde", "FolhaClara", "64D34F" },
		{ "CercaViva", "FolhaClara", "307C3A" }, { "ArcoCercaViva", "FolhaClara", "64D34F" },
		{ "TopiariaBola", "FolhaClara", "408C46" }, { "TopiariaTorre", "FolhaClara", "408C46" },
		{ "SebeLonga", "FolhaClara", "7AC654" }, { "SebeArco", "Folha", "50AA4C" }, { "PodaGato", "FolhaClara", "7AC654" }, -- o labirinto
		{ "CasinhaBairro1", "Telhado", "C83C32" }, { "CasinhaBairro2", "ChamineTopo", "7A483C" }, { "CasinhaBairro3", "Arbusto", "4CA042" },
		{ "Mansao", "Telhado", "404A64" }, { "Casa1", "Telhado", "969CA0" }, { "Casa2", "Telha", "643A2B" }, { "Casa4", "Ridge", "344264" },
		{ "TorreRelogio", "Telhado", "D63A34" }, { "PredioFinanceiro1", "Telhado", "606E8C" },
	}
	for _, c in SNOWY do
		local out = Rules.SnowColor(c[1], c[2], c[3])
		local name = c[1] .. "." .. c[2] .. "_" .. c[3]
		t.check(type(out) == "string" and string.match(out, "^%x%x%x%x%x%x$") ~= nil, name .. " recebe neve")
		if out then
			t.check(bright(out) > bright(c[3]) + 15, name .. " fica mais claro")
		end
	end
	local BARE = {
		{ "ArvoreRedonda", "Trunk", "845836" }, { "Pinheiro", "Trunk", "845836" }, { "ArvoreAlta", "Tronco", "845836" },
		{ "Arbusto3", "Florzinha", "FF96C8" }, { "ArbustoEsconde", "Vao", "0E2018" }, { "Vaso", "Vaso", "BEB8B0" },
		{ "TopiariaBola", "Vaso", "F2F0EA" }, { "TopiariaBola", "Cabo", "966842" },
		{ "CasinhaBairro1", "Parede", "F5E8C8" }, { "CasinhaBairro1", "Porta", "6E462D" }, { "CasinhaBairro1", "Luz", "FFD696" },
		{ "Mansao", "Parede", "FFFFFF" }, { "Casa1", "Parede", "967C60" }, { "Casa2", "Teto", "F6ECD6" }, { "Casa2", "Folha", "5ABE5A" },
		{ "Casa3", "Sofa", "3465B6" }, { "Casa4", "Piso", "F0ECE4" },
		{ "Coqueiro", "Folha", "54B042" }, { "PalmeiraImperial", "Folha", "54B042" }, { "PlantaPraia", "Folha", "54B042" },
		{ "Cacto", "Corpo", "54B042" }, { "BolaMato", "Mato", "B49060" },
		{ "DentroJoalheria", "Leaf", "54B042" }, { "DentroPastelaria", "Bush", "54B042" }, { "ItemCoco", "Folha", "54B042" },
		{ "Pombo", "Corpo", "969CA0" }, { "TacoMadeira", "Body", "845836" }, { "CasaVila1", "Laje", "AA5C42" },
		{ "QuiosquePraia", "Palha", "CCA056" }, { "MontanhaNeve1", "Rock", "808080" }, { "NaoExiste", "Telhado", "C83C32" },
	}
	for _, c in BARE do
		t.eq(Rules.SnowColor(c[1], c[2], c[3]), nil, c[1] .. "." .. c[2] .. " não recebe neve")
	end
	-- os morros em volta também: o topo mais branco que o pé
	t.check(Rules.SnowColor("Morro", "GrassHigh", "65B259") ~= nil and Rules.SnowColor("Morro", "Stone", "84827A") == nil, "o morro de grama, menos a pedra")
	-- os telhados das lojas dos bairros nevados: por cima aparece o do modelo da fachada (o bloco Roof fica quase invisível debaixo dele)
	t.check(Rules.SnowColor("FachadaPastelaria", "Telhado", "CE362E") ~= nil and Rules.SnowColor("FachadaJoalheria", "Telhado", "EEECE6") ~= nil, "Pastelaria e Joalheria")
	t.eq(table.concat(C.Snow.Roofs, " "), "Pastelaria Joalheria Padaria Relojoaria PetShop Antiquario", "e o bloco Roof de cada uma")
	-- a folha de cima (clara) fica mais branca que a de baixo (escura): a árvore continua verde por baixo
	local function mixed(model, label, hex)
		local out = Rules.SnowColor(model, label, hex)
		return if out then (bright(out) - bright(hex)) / (bright("F2F7FF") - bright(hex)) else 0
	end
	t.check(mixed("ArvoreAlta", "FolhaClara", "64D34F") > mixed("ArvoreAlta", "Folha", "54B042"), "clara mais branca que a do meio")
	t.check(mixed("ArvoreAlta", "Folha", "54B042") > mixed("ArvoreAlta", "FolhaEscura", "418933"), "a do meio mais que a escura")
	t.check(mixed("ArvoreRedonda", "Leaves", "76CA4E") > mixed("ArvoreRedonda", "Leaves", "328E3A") + 0.2, "o mesmo pela cor, quando o rótulo é um só")
	t.eq(Rules.SnowColor("CasinhaBairro1", "Telhado", "c83c32"), Rules.SnowColor("CasinhaBairro1", "Telhado", "C83C32"), "minúsculas também")
	t.eq(Rules.SnowColor("CasinhaBairro1", "Telhado", "zzz"), nil, "cor que não é cor")

	---------------------------------------------------------------------
	-- textos e modelos
	---------------------------------------------------------------------
	for _, key in { "PROMPT", "GIVER", "READY", "WAIT", "CALL", "TITLE", "THANKS", "TOMORROW", "LAST", "TODAY", "OVER", "TUTORIAL" } do
		for _, lang in { "pt", "en" } do
			t.check(type(Strings[lang]["NATAL_" .. key]) == "string" and #Strings[lang]["NATAL_" .. key] > 0, lang .. ".NATAL_" .. key)
		end
	end
	for _, lang in { "pt", "en" } do
		t.check(string.find(Strings[lang].NATAL_TITLE, "{n}", 1, true) ~= nil, lang .. ": o título tem o número")
		t.check(string.find(Strings[lang].NATAL_TOMORROW, "{what}", 1, true) ~= nil, lang .. ": o de amanhã diz o quê")
	end
	for _, name in { "ArvoreNatal", "VaralNatal", "BengalaDoce", "BonecoNeve", "LadraoNoel", "GorroNatal" } do
		t.check(type(Config.Models[name]) == "number", name .. " está no Config.Models (0 = não enviado)")
	end

	---------------------------------------------------------------------
	-- as âncoras do mapa: o Color_<Rótulo> pinta por cima do modelo (Swaps), então a neve entra no atributo
	---------------------------------------------------------------------
	-- o Game/Natal com as Instances e cores do Lune e os módulos de verdade do Shared; sem Registry: cada caso põe o que precisa
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Natal = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Natal.luau"), {
		debugName = "Natal",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			Color3 = roblox.Color3,
			warn = function() end, -- o caso do erro no salvar avisa de propósito
		}, { __index = getfenv() }),
	})() :: any
	local function anchor(attrs)
		local model = roblox.Instance.new("Model")
		for key, value in attrs do
			model:SetAttribute(key, if string.sub(key, 1, 6) == "Color_" then roblox.Color3.fromHex(value) else value)
		end
		Natal.SnowAnchor(model)
		return function(label)
			return string.upper(model:GetAttribute("Color_" .. label):ToHex())
		end, model
	end
	local hedge, hedgeModel = anchor({ Model3D = "CercaViva", Color_Folha = "286E37", Color_FolhaClara = "308442", Color_FolhaEscura = "1F552A", Model3DScale = 2 })
	t.eq(hedge("Folha"), Rules.SnowColor("CercaViva", "Folha", "286E37"), "cerca viva: a folha com neve, na cor da âncora")
	t.eq(hedge("FolhaClara"), Rules.SnowColor("CercaViva", "FolhaClara", "308442"), "cerca viva: a clara")
	t.eq(hedge("FolhaEscura"), Rules.SnowColor("CercaViva", "FolhaEscura", "1F552A"), "cerca viva: a escura")
	t.eq(hedgeModel:GetAttribute("Model3D") .. hedgeModel:GetAttribute("Model3DScale"), "CercaViva2", "o resto da âncora não muda")
	local blossom = anchor({ Model3D = "ArvoreFlorida", Color_Copa = "FF96C8", Color_CopaClara = "FFB4F0", Color_Folha = "54B042" })
	t.eq(blossom("CopaClara"), Rules.SnowColor("ArvoreFlorida", "CopaClara", "FFB4F0"), "árvore florida: a copa")
	t.check(blossom("Copa") ~= "FF96C8" and blossom("Folha") ~= "54B042", "e o resto dela")
	local flowers = anchor({ Model3D = "Flores", Color_Flor = "FF6FB5", Color_Flor2 = "FFC83D", Color_Folha = "54B042" })
	t.eq(flowers("Flor") .. flowers("Flor2"), "FF6FB5FFC83D", "a flor fica com a cor dela")
	t.check(flowers("Folha") ~= "54B042", "a folha dela, não")
	local house = anchor({ Model3D = "CasinhaBairro1", Color_Parede = "F5E8C8", Color_Telhado = "C83C32", Color_Porta = "6E462D" })
	t.eq(house("Parede") .. house("Porta"), "F5E8C86E462D", "parede e porta sem neve")
	t.eq(house("Telhado"), Rules.SnowColor("CasinhaBairro1", "Telhado", "C83C32"), "telhado com neve")

	---------------------------------------------------------------------
	-- o servidor com um mundo falso
	---------------------------------------------------------------------
	local function world(over)
		local w: any = { now = brt(25, 10), near = true, allow = true, sent = {}, told = {}, saves = 0, earned = 0 }
		w.profile = { Data = save(0), CanSave = true, Final = false }
		for k, v in over or {} do
			w[k] = v
		end
		w.sys = Natal.Make({
			Now = function() return w.now end,
			Profile = function() return w.profile end,
			Near = function() return w.near end,
			Allow = function() return w.allow end,
			Send = function(_, payload) table.insert(w.sent, payload) end,
			Notify = function(_, key) table.insert(w.told, key) end,
			Done = function(_, gift)
				w.saves += 1
				w.earned += gift.Money
			end,
		})
		w.claim = function()
			local ok, why = w.sys.Claim({})
			return tostring(ok) .. ":" .. tostring(why)
		end
		return w
	end
	local w = world()
	t.eq(w.claim(), "true:nil", "abre o presente")
	t.eq(w.claim(), "false:NATAL_TODAY", "o segundo pedido no mesmo instante não paga")
	t.eq(w.profile.Data.Wallet .. ":" .. #w.sent .. ":" .. w.saves .. ":" .. w.earned, "460:1:1:360", "pagou, mandou e salvou uma vez só")
	t.eq(w.told[1], "NATAL_TODAY", "o aviso do segundo")
	local p = w.sent[1]
	t.eq(p.number .. ":" .. p.day, "1:" .. day, "o número e o dia")
	t.eq(items(p.items), "Money=360 Smoke=1 Banana=1", "o que veio")
	t.eq(items(p.next), "Money=360 Decoder=1/Comum", "o de amanhã")
	w.now = brt(24, 10)
	t.eq(w.claim(), "false:NATAL_TODAY", "relógio para trás")
	w.now = brt(26, 0)
	t.eq(w.claim(), "true:nil", "na virada do dia, o segundo")
	t.eq(w.sent[2].number .. ":" .. items(w.sent[2].items), "2:Money=360 Decoder=1/Comum", "com o decodificador")

	-- dois pedidos em que o primeiro ainda está mandando para a tela: o dia já está marcado antes de qualquer espera
	local inside
	w = world()
	w.sys = Natal.Make({
		Now = function() return w.now end, Profile = function() return w.profile end,
		Near = function() return true end, Allow = function() return true end, Notify = function() end,
		Send = function()
			if not inside then
				inside = tostring((w.sys.Claim({})))
			end
		end,
		Done = function() error("salvar falhou") end,
	})
	t.eq(w.claim() .. "/" .. tostring(inside), "true:nil/false", "o pedido de dentro do outro não paga; um erro depois não desfaz")
	t.eq(w.profile.Data.Wallet .. ":" .. w.profile.Data.Natal.Count, "460:1", "um presente")

	-- quem não recebe
	local function refused(over, msg, expect)
		local x = world(over)
		local before = x.profile.Data.Wallet
		t.eq(x.claim(), "false:" .. tostring(expect), msg)
		t.eq(#x.sent + x.saves, 0, msg .. ": nada enviado nem salvo")
		t.eq(x.profile.Data.Wallet .. ":" .. x.profile.Data.Natal.Count, before .. ":0", msg .. ": o save fica")
	end
	w = world()
	w.profile = nil
	t.eq(w.claim() .. #w.sent, "false:nil0", "perfil ainda não carregado")
	refused({ profile = { Data = save(0), CanSave = false } }, "perfil só-leitura")
	refused({ profile = { Data = save(0), CanSave = true, Final = true } }, "já saindo (o último save já foi)")
	refused({ near = false }, "longe, caído ou sem corpo")
	refused({ allow = false }, "pedidos demais")
	refused({ now = C.Until }, "depois do fim", "NATAL_OVER")
	refused({ now = C.From - 1 }, "antes do começo", "NATAL_OVER")
	refused({ profile = { Data = save(0, { Tutorial = Config.Tutorial.Steps }), CanSave = true } }, "no último passo do tutorial", "NATAL_TUTORIAL")
	refused({ profile = { Data = save(0, { Tutorial = 0 }), CanSave = true } }, "jogador novo", "NATAL_TUTORIAL")

	-- o último dia: não há amanhã
	w = world({ now = C.Until - 60 })
	t.eq(w.claim(), "true:nil", "no último minuto ainda abre")
	t.eq(w.sent[1].next, nil, "sem o de amanhã")

	-- o State e a virada do dia
	w = world()
	t.eq(tostring(w.sys.State({}).Ready) .. w.sys.State({}).Count, "true0", "esperando")
	t.eq(w.sys.Turned(), false, "o dia não virou")
	w.claim()
	t.eq(tostring(w.sys.State({}).Ready) .. w.sys.State({}).Count, "false1", "já pegou")
	w.now = brt(26, 0)
	t.eq(tostring(w.sys.Turned()) .. tostring(w.sys.Turned()), "truefalse", "virou: avisa uma vez")
	t.eq(w.sys.State({}).Ready, true, "esperando de novo")
	w.now = C.Until
	t.eq(tostring(w.sys.Turned()) .. tostring(w.sys.State({})), "truenil", "acabou: avisa e o State fica sem o Natal")
	w.profile = nil
	t.eq(w.sys.State({}), nil, "sem perfil")

	-- sem o Init (servidor fora do período) nada acontece
	t.eq(Natal.State({} :: any), nil, "State sem o evento")
	t.eq(tostring((Natal.Claim({} :: any))), "false", "Claim sem o evento")

	-- o save: o campo novo entra nos saves antigos (o fill do Data.luau completa pelo defaultData)
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Data.luau"), "Natal = { Day = 0, Count = 0 }", 1, true) ~= nil, "defaultData tem o Natal")
	-- a ordem: depois do Models (os modelos prontos), antes do Swaps (que troca as âncoras)
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Main.server.luau"), '"Models", "Natal", "PlazaMonth", "Swaps"', 1, true) ~= nil, "Main liga o Natal entre o Models e o Swaps (com a Praça do mês, que é igual, no meio)")
end
