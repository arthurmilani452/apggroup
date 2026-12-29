-- Os Tesouros no servidor (Game/Treasures), com um jogo de mentira: a entrega, a renda, levar o dos outros, e nunca sumir nem dobrar
return function(t)
	local Treasures = t.require("ServerScriptService/Game/Treasures")
	local Rules = t.require("ReplicatedStorage/Shared/TreasureRules")
	local Book = t.require("ReplicatedStorage/Shared/TreasureBook")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local DONE = Config.Tutorial.Steps + 1

	local function world(): any
		local w: any = { now = 5000, here = {}, told = {}, events = {}, alarms = {}, logs = {}, bags = {}, near = true, friends = false }
		function w.join(id: number, name: string, x: any?): any
			local o = x or {}
			local p: any = { UserId = id, DisplayName = name, shield = o.shield or 0 }
			p.profile = { CanSave = true, Final = false, Data = {
				House = o.house or 1, Tutorial = o.step or DONE, Weapons = o.weapons or { Soco = 1 }, Wallet = 0, Trophies = { Items = o.trophies or {}, Paid = {} },
				Treasures = if o.items then { List = o.items, Given = true } else { List = {}, Given = false },
			} }
			w.here[id] = p
			w.sys.OnLoaded(p)
			return p
		end
		function w.leave(p: any)
			w.sys.OnPlayerRemoving(p)
			w.here[p.UserId] = nil
		end
		w.sys = Treasures.Make({
			Now = function() return w.now end,
			Profile = function(p) return if w.here[p.UserId] then p.profile else nil end,
			Shield = function(p) return p.shield end,
			Friend = function() return w.friends end,
			Give = function(p, m)
				if w.bags[p] then
					return false, "ALREADY_CARRYING"
				end
				w.bags[p] = m
				return true, nil
			end,
			Near = function() return w.near end,
			PlayerOf = function(id) return w.here[id] end,
			Changed = function(p) p.changed = (p.changed or 0) + 1 end,
			Alarm = function(p, on) table.insert(w.alarms, p.DisplayName .. (if on then " toca" else " para")) end,
			Tell = function(p, key) table.insert(w.told, p.DisplayName .. " " .. key) end,
			Event = function(p, name, payload) table.insert(w.events, { p.DisplayName, name, payload }) end,
			Pay = function(p, amount) p.profile.Data.Wallet += amount end,
			Log = function(_, event) table.insert(w.logs, event) end,
		})
		return w
	end
	local function one(item: string, finish: number?): any
		return { Item = item, Finish = finish or 1 }
	end
	local function text(p: any): string
		return Rules.Encode(p.profile.Data.Treasures, p.profile.Data.House)
	end

	---------------------------------------------------------------- o próximo que a tela manda buscar fica onde ela já pode roubar: a arma e a velocidade (SpeedGate)
	do
		local w = world()
		local ana = w.join(1, "Ana", { weapons = { Soco = 1, Chinelo = 1 }, items = { one("Coxinha") } })
		t.eq(w.sys.State(ana).Next.Zone, 1, "o chinelo já serve para a praia, mas quem começa ainda não corre o bastante")
		ana.profile.Data.Treadmill = { Tier = 1, Level = 5, Bar = 0 }
		t.eq(w.sys.State(ana).Next.Zone, 2, "com 90 km/h, a praia")
	end

	---------------------------------------------------------------- a primeira entrega da vida traz o primeiro, mesmo sendo dinheiro
	do
		local w = world()
		local ana = w.join(1, "Ana", { step = 3 })
		t.eq(w.sys.Income(ana), 0)
		local news = w.sys.OnDelivered(ana, { Kind = "shop", ShopId = "Pastelaria" })
		t.check(news.Item == "Coxinha" and news.First == true and news.Rate == 1 and news.Income == 1 and news.Place == 1, "a coxinha")
		t.eq(w.sys.Income(ana), 1)
		t.eq(w.sys.OnDelivered(ana, { Kind = "shop", ShopId = "Pastelaria" }), nil, "o segundo caixa é só dinheiro")
		news = w.sys.OnDelivered(ana, { Kind = "loot", Item = "PastelGigante", Shine = "Ouro" })
		t.check(news.First == false and news.Rate == 3 and news.Finish == 2, "um da vitrine, dourado")
		t.eq(text(ana), "PastelGigante=2,Coxinha=1")
		t.eq(w.sys.OnDelivered(ana, { Kind = "invasion" }), nil, "do cofre dos outros não vem")
		local s = w.sys.State(ana)
		t.check(s.Text == text(ana) and s.Income == 4 and s.Slots == 3 and s.Next ~= nil and s.Next.Zone == 1, "o que a tela recebe")
		-- o próximo é de um lugar que ela já consegue roubar: com a arma e com as pernas (SpeedGate). É para lá que a rota aponta no fim do tutorial
		local save = ana.profile.Data
		save.Weapons, save.Treadmill = { Soco = 1, Chinelo = 1 }, { Tier = 1, Level = 0, Bar = 0 }
		t.eq(w.sys.State(ana).Next.Zone, 1, "com o Chinelo, mas a 80 km/h: a praia pede 90, e o próximo ainda é do bairro")
		save.Treadmill.Level = 5
		t.eq(w.sys.State(ana).Next.Zone, 2, "aos 90 km/h, a praia")
		save.Weapons = { Soco = 1 }
		t.check(ana.changed == 2 and #w.logs == 2, "avisa o terreno e o registro uma vez por tesouro")
	end

	---------------------------------------------------------------- quem já jogava estreia com os da estante, uma vez só
	do
		local w = world()
		local leo = w.join(2, "Leo", { trophies = { Coxinha = 1, TachoOuro = 1, CaldoCana = 1, PaoFrances = 1 } })
		t.eq(text(leo), "TachoOuro=1,CaldoCana=1,Coxinha=1")
		t.eq(w.sys.OnDelivered(leo, { Kind = "shop", ShopId = "Pastelaria" }), nil, "e não ganha a coxinha de estreia")
		leo.profile.Data.Treasures.List = {}
		w.leave(leo); w.here[2] = leo
		w.sys.OnLoaded(leo)
		t.eq(text(leo), "", "não enche de novo")
	end

	---------------------------------------------------------------- levar: do pedido à entrega
	do
		local w = world()
		local bia = w.join(3, "Bia", { items = { one("TachoOuro"), one("CaldoCana"), one("Coxinha") } })
		local ze = w.join(4, "Ze", { items = { one("Coxinha") } })
		t.eq(w.sys.Try(ze, bia), true)
		t.check(w.bags[ze].Kind == "treasure" and w.bags[ze].Item == "CaldoCana" and w.bags[ze].Amount > 0 and w.bags[ze].VictimId == 3, "vai o segundo: o xodó fica")
		t.eq(text(bia), "TachoOuro=1,CaldoCana=1*,Coxinha=1", "marcado, ainda dela")
		t.eq(w.sys.Income(bia), 6, "e parou de render")
		t.eq(w.sys.Income(ze), 1, "ele ainda não ganhou nada")
		t.eq(select(2, w.sys.Try(w.join(5, "Caio"), bia)), "TREASURE_BUSY", "um por vez")
		w.sys.Arrived(ze, w.bags[ze])
		t.eq(text(bia), "TachoOuro=1,Coxinha=1"); t.eq(text(ze), "CaldoCana=1,Coxinha=1")
		t.eq(table.concat(w.alarms, ","), "Bia toca,Bia para")
		t.eq(table.concat(w.told, ","), "Bia TREASURE_THIEF,Bia TREASURE_GONE")
		t.check(w.events[2][2] == "TreasureStolen" and w.events[2][3].news.Place == 1 and w.events[2][3].cash == 0, "a tela dele comemora")
		-- entregar duas vezes o mesmo não dobra
		w.sys.Arrived(ze, w.bags[ze])
		t.eq(text(ze), "CaldoCana=1,Coxinha=1", "o segundo pedido não acha nada")
		-- dez minutos de sossego
		w.bags = {}
		t.eq(select(2, w.sys.Try(ze, bia)), "TREASURE_REST")
		w.now += Book.Steal.Every
		t.eq(w.sys.Try(ze, bia), true)
	end

	---------------------------------------------------------------- caiu, apanhou, demorou ou saiu: volta para o dono
	do
		for _, reason in { "knocked", "police", "timeout", "teleport", "left" } do
			local w = world()
			local bia = w.join(3, "Bia", { items = { one("TachoOuro"), one("Coxinha") } })
			local ze = w.join(4, "Ze")
			w.sys.Try(ze, bia)
			w.sys.Back(w.bags[ze], ze, reason)
			t.eq(text(bia), "TachoOuro=1,Coxinha=1", reason)
			t.eq(text(ze), "", reason)
			t.eq(w.told[2], "Bia TREASURE_BACK"); t.eq(w.told[3], if reason == "left" then nil else "Ze TREASURE_LOST")
		end
	end

	---------------------------------------------------------------- a dona foi embora no meio: fica com ela, e quem levava não ganha
	do
		local w = world()
		local bia = w.join(3, "Bia", { items = { one("TachoOuro"), one("Coxinha") } })
		local ze = w.join(4, "Ze")
		w.sys.Try(ze, bia)
		w.leave(bia)
		t.eq(text(bia), "TachoOuro=1,Coxinha=1", "o save dela sai inteiro")
		w.sys.Arrived(ze, w.bags[ze])
		t.eq(text(ze), "")
		t.eq(w.told[#w.told], "Ze TREASURE_LOST")
		-- o servidor caiu com um marcado: na volta ele é da dona
		bia.profile.Data.Treasures.List[2].Out = true
		w.here[3] = bia
		w.sys.OnLoaded(bia)
		t.eq(text(bia), "TachoOuro=1,Coxinha=1")
	end

	---------------------------------------------------------------- quem levou já tem todos melhores: vira dinheiro
	do
		local w = world()
		local bia = w.join(3, "Bia", { items = { one("CaldoCana"), one("Coxinha") } })
		local ze = w.join(4, "Ze", { items = { one("TachoOuro"), one("TachoOuro"), one("TachoOuro") } })
		w.sys.Try(ze, bia)
		w.sys.Arrived(ze, w.bags[ze])
		t.eq(ze.profile.Data.Wallet, Book.Steal.Cash); t.eq(text(ze), "TachoOuro=1,TachoOuro=1,TachoOuro=1")
		t.eq(text(bia), "CaldoCana=1")
		-- num nível alto da base o dinheiro acompanha, como tudo o que o tesouro rende (LevelRules.Scale): com $ 24 mil no nível 20 o roubo não valia nada
		local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
		local rico = w.join(5, "Rico", { items = { one("TachoOuro"), one("TachoOuro"), one("TachoOuro") } })
		rico.profile.Data.Farm = 20
		local lia = w.join(6, "Lia", { items = { one("CaldoCana"), one("Coxinha") } })
		w.sys.Try(rico, lia)
		w.sys.Arrived(rico, w.bags[rico])
		local fair = math.floor(Rules.Rate("Coxinha", 1) * LevelRules.Scale(20) * Book.Steal.Cash + 0.5)
		t.eq(rico.profile.Data.Wallet, fair, "no nível 20"); t.eq(w.events[#w.events][3].cash, fair, "e é o que a tela diz")
	end

	---------------------------------------------------------------- quem não pode, e o que não muda nada
	do
		local w = world()
		local bia = w.join(3, "Bia", { items = { one("CaldoCana"), one("Coxinha") } })
		local ze = w.join(4, "Ze", { step = 2 })
		t.eq(select(2, w.sys.Try(ze, bia)), "TREASURE_LESSON", "ainda na lição")
		ze.profile.Data.Tutorial = DONE
		bia.shield = 60
		t.eq(select(2, w.sys.Try(ze, bia)), "TREASURE_SHIELD")
		bia.shield, w.friends = 0, true
		t.eq(select(2, w.sys.Try(ze, bia)), "GANG_FRIEND")
		w.friends, w.near = false, false
		t.eq(w.sys.Try(ze, bia), false, "longe")
		w.near = true
		t.eq(w.sys.Try(bia, bia), false, "o próprio")
		w.bags[ze] = { Kind = "shop" }
		t.eq(select(2, w.sys.Try(ze, bia)), "ALREADY_CARRYING")
		t.eq(text(bia), "CaldoCana=1,Coxinha=1", "nada ficou marcado")
		bia.profile.CanSave = false
		w.bags = {}
		t.eq(w.sys.Try(ze, bia), false, "o save que não grava fica fora")
		t.eq(w.sys.OnDelivered(bia, { Kind = "loot", Item = "TachoOuro" }), nil)
		t.eq(#w.alarms, 0)
	end

	---------------------------------------------------------------- as ligações no resto do jogo
	do
		local function has(path: string, text_: string, why: string)
			t.check(string.find(t.readFile("avenida/src/" .. path), text_, 1, true) ~= nil, why .. " (" .. path .. ")")
		end
		has("ServerScriptService/Game/Data.luau", "Treasures = { List = {}, Given = false }", "o campo do save")
		has("ServerScriptService/Game/Carry.luau", "Registry.Treasures.OnDelivered(player, m)", "a entrega")
		has("ServerScriptService/Game/Carry.luau", "Registry.Treasures.Arrived(player, m)", "a chegada do levado")
		has("ServerScriptService/Game/Carry.luau", "Registry.Treasures.Back(state.m, player, reason)", "a volta")
		has("ServerScriptService/Game/Economy.luau", "Registry.Treasures.State(player)", "o State")
		has("ServerScriptService/Main.server.luau", 'table.insert(SYSTEMS, "Treasures")', "o servidor liga")
		local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
		t.check((string.find(main, "Treasures.OnLoaded", 1, true) :: number) < (string.find(main, 'step("Economy.OnLoaded"', 1, true) :: number), "antes da renda de quem estava fora")
	end
end
