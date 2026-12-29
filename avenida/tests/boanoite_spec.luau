--[[
	BOA NOITE, LADRÃO: as contas (Shared/BedtimeRules), a cena em números (Shared/BedtimeActs) e o servidor (Game/Bedtime) com o perfil e o relógio de mentira. O que se cobra:
	HOJE bate com o que o save já contava, o AMANHÃ só promete o que existe, dar boa noite não paga nada, o convite é um por dia, e a cena não atravessa a cama.
]]
return function(t)
	local roblox = require("@lune/roblox")
	local Vector3 = roblox.Vector3
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, Vector3
	local Book = t.require("ReplicatedStorage/Shared/BedtimeBook")
	local R = t.require("ReplicatedStorage/Shared/BedtimeRules")
	local Acts = t.require("ReplicatedStorage/Shared/BedtimeActs")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local MissionRules = t.require("ReplicatedStorage/Shared/MissionRules")
	local NightRules = t.require("ReplicatedStorage/Shared/NightRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local HOUR, DAY = 3600, 86400
	local NOW = 1798592400 -- 29/12/2026, 22:00 em Brasília
	local DONE = Config.Tutorial.Steps + 1
	local today = MissionRules.Day(Config.Missions, NOW)
	t.eq(MissionRules.Day(Config.Missions, NOW + 2 * HOUR), today + 1, "duas horas depois já é outro dia em Brasília")

	-- o dia, e o que se fez nele ------------------------------------------------------------------------------------------------
	local data: any = { House = 1, Farm = 3, Tutorial = DONE, Vault = 0, Stats = { Delivered = 40 }, Week = { Key = "2026-53", Earned = 9000, Heists = 12 } }
	local start, turned = R.Turn(nil, data, NOW)
	t.eq(turned, true, "um save antigo, sem o campo: o dia começa agora")
	t.eq(start.Day .. " " .. start.Key .. " " .. start.Earned .. " " .. start.Delivered .. " " .. tostring(start.Asked) .. tostring(start.Slept), today .. " 2026-53 9000 40 falsefalse", "de onde a conta parte")
	local zero = R.Sum(start, data)
	t.eq(zero.Runs .. " " .. zero.Money .. " " .. zero.From .. " " .. zero.To, "0 0 3 3", "ainda não fez nada hoje")
	data.Stats.Delivered += 7
	data.Week.Earned += 48600
	local same, again = R.Turn(start, data, NOW + HOUR)
	t.check(same == start and not again, "no mesmo dia, a conta é a mesma")
	local sum = R.Sum(start, data)
	t.eq(sum.Runs .. " " .. sum.Money, "7 48600", "sete roubos e o dinheiro de hoje")
	data.Week = { Key = "2027-01", Earned = 500, Heists = 1 } -- a semana do ranking virou junto com um dia
	t.eq(R.Sum(start, data).Money, 500, "semana nova: tudo o que está nela é de hoje")
	local next_, flipped = R.Turn(start, data, NOW + 3 * HOUR)
	t.check(flipped and next_.Day == today + 1 and R.Sum(next_, data).Runs == 0 and R.Sum(next_, data).Money == 0, "meia-noite: começa do zero, sem perder nada do save")
	for _, bad in { { Stats = { Delivered = 0 / 0 }, Week = "x" }, { Stats = false }, {}, { Stats = { Delivered = -5 }, Week = { Key = 3, Earned = 1 / 0 } } } do
		local one = R.Sum((R.Turn(bad.Today, bad, NOW)), bad)
		t.check(one.Runs == 0 and one.Money == 0 and one.From >= 1 and one.To >= one.From, "save torto não derruba nem inventa número")
	end
	t.eq(R.Sum({ Day = today, Key = "a", Earned = 50, Delivered = 9, Level = 30 }, { Stats = { Delivered = 3 }, Week = { Key = "a", Earned = 10 } }).Runs, 0, "a conta nunca fica negativa (o renascer zera coisas)")

	-- o tamanho da cama é o do dia, na medida da máquina de cada um ----------------------------------------------------------------
	for _, income in { 3, 4000, 7e12 } do
		local got = {}
		for _, minutes in { 0, 9, 10, 44, 45, 149, 150, 9999 } do
			table.insert(got, R.Size(minutes * 60 * income, income))
		end
		t.eq(table.concat(got, ""), "11223344", "a cama com renda " .. income)
	end
	t.eq(R.Size(nil, nil), 1, "sem nada, a menor")
	t.check(#Book.Scales == #Book.Sizes + 1, "uma escala por tamanho")

	-- o cofre da noite de verdade: igual ao que a pessoa encontra se sair agora e voltar em 8 h ---------------------------------------
	local spec, cap, income = Config.NightVault, 9000, 5
	for _, case in { { 0, nil }, { 4000, { Money = 120, Away = 900 } }, { 9000, nil }, { 9000, { Money = 1e9, Away = 0 } } } do
		local save = { Vault = case[1], Night = case[2] }
		local real = NightRules.Take(NightRules.Add(spec, save.Night, NightRules.Seconds(spec, save.Vault, cap, income, NOW, NOW + Book.Hours * HOUR), income))
		t.eq(R.Night(spec, save, cap, income, income, NOW), real, "a promessa é a conta do cofre da noite, com o cofre em " .. case[1])
	end
	t.eq(R.Night(spec, { Vault = 0 }, 1e9, 1, 1, NOW), 0, "o cofre da base não enche em 8 h: a noite não junta nada, e a linha não aparece")

	-- a mala, as três linhas, os motivos ---------------------------------------------------------------------------------------------
	local list = { { Slot = 1, Kind = "Epica", Ready = NOW + 9 * HOUR }, { Slot = 2, Kind = "Rara", Ready = NOW + 2 * HOUR }, { Slot = 3, Kind = "Comum", Ready = NOW - 5 }, { Slot = 0, Kind = "Nada", Ready = NOW + 1 } }
	t.eq(R.Mala(list, NOW).Kind, "Rara", "a que abre primeiro; a que já abriu e a que não existe não contam")
	t.eq(R.Mala({}, NOW), nil, "sem mala")
	t.eq(R.Mala(nil, NOW), nil, "sem lista")
	local function lines(x)
		local out = {}
		x.Turn = NOW + 2 * HOUR
		for _, one in R.Lines(x) do
			table.insert(out, one.Id)
		end
		return table.concat(out, " ")
	end
	local gift = { Kind = "Carimbo", Items = { {} } }
	t.eq(lines({ Mala = list[1], Night = 500, Double = true, Code = true, Gift = gift }), "Mala Night Double", "as três da ideia")
	t.eq(lines({ Night = 500, Double = true, Code = true, Gift = gift }), "Night Double Code", "sem mala, entra a senha do dia")
	t.eq(lines({ Mala = list[1], Night = 500, Double = false, Code = true, Gift = gift }), "Mala Night Code", "com o dobro desligado, ele nunca é prometido")
	t.eq(lines({ Night = 0, Double = false, Code = true, Gift = gift }), "Code Gift", "o que não vai ter não aparece")
	t.eq(lines({ Night = 0, Double = nil, Code = nil, Gift = { Items = {} } }), "", "nada a prometer: nenhuma linha")
	t.eq(Book.Double, true, "o dobro ligado: o servidor paga (HaulRules, entrega premiada)")
	t.check(t.readFile("avenida/src/ServerScriptService/Game/Carry.luau"):find("Haul", 1, true) ~= nil, "e a entrega passa pelo Haul")
	for _, row in { { "Carrying", "BED_WHY_BAG" }, { "Chased", "BED_WHY_CHASED" }, { "Jailed", "BED_WHY_JAIL" }, { "Racing", "BED_WHY_RACE" }, { "Raiding", "BED_WHY_RAID" }, { "Alarm", "BED_WHY_ALARM" }, { "Tutorial", "BED_WHY_LESSON" }, { "Scene", "MENU_LATER" }, { "Dead", "MENU_LATER" } } do
		t.eq(R.Why({ [row[1]] = true }), row[2], "não dá: " .. row[1])
		for _, lang in { "pt", "en" } do
			t.check(#(Strings[lang][row[2]] or "") > 0, row[2] .. " em " .. lang)
		end
	end
	t.eq(R.Why({ Carrying = false }), nil, "em paz, pode")
	local fresh = { Asked = false }
	t.check(R.May(fresh, 1500, DONE) and not R.May(fresh, 1499, DONE) and not R.May({ Asked = true }, 9999, DONE) and not R.May(fresh, 9999, 2), "o convite: 25 minutos, um por dia, nunca na lição")

	-- a cena -------------------------------------------------------------------------------------------------------------------------
	for _, scale in Book.Scales do
		local top = Acts.Lie * scale
		for step = 0, 160 do
			local at = step / 10
			local root = Acts.Body(at, scale, 1)
			t.check((root * Acts.Mouth).Position.Y > -5 and root.Position.Y > top, "o corpo fica em cima do dinheiro, em " .. at)
		end
	end
	local function height(at) return (Acts.Body(at, 1, 1)):VectorToWorldSpace(Vector3.new(0, 1, 0)).Y end
	t.check(height(1) > 0.9 and height(Acts.Down + 1) < 0.5, "começa sentado e termina deitado")
	local snores = 0
	for step = 1, 3000 do
		snores += if Acts.Snores((step - 1) / 100, step / 100) then 1 else 0
	end
	t.check(snores >= 7 and snores <= 8, "um ronco a cada " .. Acts.Breath .. " s: " .. snores)
	t.eq(Acts.Bill(1), 0, "a nota espera ele dormir")
	t.eq(Acts.Dim(0), 0, "o salão começa aceso")
	t.eq(Acts.Dim(9), 1, "e a noite cai")
	for _, aspect in { 844 / 390, 390 / 844, 1280 / 720, 4 / 3 } do
		local before: any = nil
		for step = 0, 140 do
			local cf, lens = Acts.Camera(step / 10, aspect)
			t.check(lens >= 30 and lens <= 95 and cf.Position.Y > 1.5 and math.abs(cf.Position.X) < 13, "a câmera fica dentro do salão, em " .. step / 10)
			t.check(not before or (cf.Position - before).Magnitude < 1.2, "sem salto, em " .. step / 10)
			before = cf.Position
		end
		-- no descanso, a cama inteira fora do cartão: à esquerda dele, ou em cima
		local cf, lens = Acts.Rest(aspect)
		local tall = math.tan(math.rad(lens / 2))
		for _, x in { -3, 3 } do
			local p = cf:PointToObjectSpace(Vector3.new(x, 2, 0))
			local sx, sy = 0.5 + p.X / -p.Z / (2 * tall * aspect), 0.5 - p.Y / -p.Z / (2 * tall)
			t.check(if aspect > 1 then sx > 0.02 and sx < 0.6 and sy > 0.2 and sy < 0.85 else sx > 0.02 and sx < 0.98 and sy < 0.42, string.format("ele aparece ao lado do cartão: %.2f %.2f em %.2f", sx, sy, aspect))
		end
	end

	-- o servidor -----------------------------------------------------------------------------------------------------------------------
	local Bedtime = t.require("ServerScriptService/Game/Bedtime")
	local P = { UserId = 1 }
	local function world(over: any?)
		local w: any = { now = NOW, played = 0, log = {}, code = true, home = true, allow = true }
		w.data = { House = 1, Farm = 2, Tutorial = DONE, Wallet = 77, Vault = 9000, Stats = { Delivered = 10 }, Week = { Key = "k", Earned = 1000 }, LastSeen = NOW - HOUR, Malas = { List = {}, Dry = 0, Given = 0, Found = {} }, Natal = { Day = 0, Count = 0 }, Card = { Day = 0, Stamp = 0 } }
		for k, v in over or {} do
			w.data[k] = v
		end
		w.profile = { Data = w.data, CanSave = true, Final = false }
		w.system = Bedtime.Make({
			Profile = function() return w.profile end, Now = function() return w.now end, Allow = function() return w.allow end,
			Pay = function(_, amount) return amount * 2 end, Base = function() return 9000, 5 end, Played = function() return w.played end,
			Code = function() return w.code end, Home = function() return w.home end,
			Log = function(_, event, value, fields) table.insert(w.log, event .. " " .. value .. " " .. tostring(fields.passo)) end,
		})
		return w
	end
	local w = world()
	w.system.OnLoaded(P)
	t.eq(w.data.Today.Day .. " " .. w.data.Today.Delivered, today .. " 10", "entrou: o dia começa a contar")
	w.data.Stats.Delivered += 3
	w.data.Week.Earned += 600
	local wallet, vault = w.data.Wallet, w.data.Vault
	local info = w.system.Open(P)
	t.eq(info.Runs .. " " .. info.Money .. " " .. info.Hours .. " " .. info.Size, "3 600 8 1", "o cartão de HOJE")
	t.eq(info.Lines[1].Id, "Night", "sem mala: o cofre da noite na frente")
	t.eq(info.Lines[1].Money, 2 * R.Night(spec, w.data, 9000, 5, t.require("ReplicatedStorage/Shared/Formulas").FarmIncome(2), NOW), "com o bônus que ele tem na hora de pegar")
	t.eq(info.Lines[2].Id .. " " .. info.Lines[2].At - NOW, "Double 7200", "e o dobro do primeiro roubo, na virada de Brasília")
	for _ = 1, 20 do
		w.system.Open(P)
	end
	t.check(w.data.Wallet == wallet and w.data.Vault == vault and w.data.Stats.Delivered == 13, "dar boa noite não paga nada, nem apertando vinte vezes")
	t.eq(table.concat(w.log, ","), "boa_noite 3 viu", "e conta uma vez por dia")
	w.now += 20 * HOUR
	w.system.OnLoaded(P)
	t.eq(w.log[2], "boa_noite 1 voltou", "quem deu boa noite e voltou no dia seguinte")
	w.now += 5 * DAY
	w.system.OnLoaded(P)
	t.eq(#w.log, 2, "sem boa noite, a volta não é dele")
	-- a mala, só com a bancada ligada
	w = world({ Malas = { List = { { Slot = 1, Kind = "Rara", Ready = NOW + 5000 } }, Dry = 0, Given = 1, Found = {} } })
	t.eq(w.system.Open(P).Lines[1].Kind .. w.system.Open(P).Lines[1].At - NOW, "Rara5000", "a mala e a hora certa dela")
	w.home = false
	t.eq(w.system.Open(P).Lines[1].Id, "Night", "sem a bancada, ela não é prometida")
	-- quem não pode
	for _, no in { "Tutorial", "CanSave", "Final", "allow", "profile" } do
		w = world()
		if no == "Tutorial" then w.data.Tutorial = 2 elseif no == "CanSave" then w.profile.CanSave = false elseif no == "Final" then w.profile.Final = true elseif no == "allow" then w.allow = false else w.profile = nil end
		t.eq(w.system.Open(P), nil, "não abre: " .. no)
		w.played = 9999
		t.eq(w.system.Ask(P), false, "nem convida: " .. no)
	end
	-- o convite
	w = world()
	w.played = 1499
	t.eq(w.system.Ask(P), false, "antes dos 25 minutos, não")
	w.played = 1500
	t.eq(tostring(w.system.Ask(P)) .. tostring(w.system.Ask(P)), "truefalse", "um por dia")
	w.system.OnLoaded(P) -- saiu e voltou no mesmo dia
	t.eq(w.system.Ask(P), false, "e entrar de novo não traz outro")
	w.now += DAY
	t.eq(w.system.Ask(P), true, "amanhã, sim")
	-- as ligações
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	t.check((string.find(main, "Registry.Bedtime.OnLoaded", 1, true) :: number) < (string.find(main, '"Economy.OnLoaded"', 1, true) or string.find(main, "Registry.Economy.OnLoaded", 1, true) :: number), "o dia começa antes de a Economy trocar o LastSeen e encher o cofre")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Data.luau"), "Today = { Day = 0", 1, true) ~= nil, "o campo novo tem padrão no save")
	for _, name in { "CamaGrana", "CobertaLadrao", "ToucaDormir", "TapaOlho" } do
		t.check(type(Config.Models[name]) == "number", name .. " tem lugar no Config.Models")
	end
	for key, text in Strings.pt do
		if string.sub(key, 1, 4) == "BED_" then
			t.check(type(Strings.en[key]) == "string" and (Strings.en[key] ~= text), key .. " nos dois idiomas")
		end
	end
end
