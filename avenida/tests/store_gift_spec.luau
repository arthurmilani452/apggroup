--[[
	Dar de presente na loja de Robux (Game/StoreGifts e o Game/Store de verdade, com um mundo falso): quem pode receber, o aviso antes de cobrar, e a promessa mais
	importante: uma compra dá um presente só, mesmo com o servidor caindo antes ou depois de qualquer gravação. O disco é separado da memória, e o Roblox de
	mentira pergunta de novo pelo recibo que ninguém confirmou, como o de verdade.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/StoreRules")
	local Store = t.require("ServerScriptService/Game/Store")
	local rate = Config.Farm.Income

	local cfg = table.clone(Config.Store)
	cfg.Items = {}
	local id = 500
	for key, item in Config.Store.Items do
		id += 1
		cfg.Items[key] = table.clone(item)
		if item.Kind == "Pass" or item.Kind == "Product" then
			cfg.Items[key].Id = id
		end
	end

	local function copy(value: any): any
		if type(value) ~= "table" then
			return value
		end
		local out = {}
		for k, v in value do
			out[k] = copy(v)
		end
		return out
	end

	-- o mundo: o disco, o relógio, as compras no Roblox e os servidores
	local function universe(): any
		local u: any = { disk = {}, now = 0, tasks = {}, owns = {}, purchases = {}, saves = 0, serial = 0 }
		function u.pass(seconds: number)
			local to = u.now + seconds
			while true do
				table.sort(u.tasks, function(a, b) return a.at < b.at end)
				local first = u.tasks[1]
				if not first or first.at > to then
					break
				end
				table.remove(u.tasks, 1)
				u.now = math.max(u.now, first.at)
				if not first.server.dead then
					first.fn()
				end
			end
			u.now = to
		end
		function u.server(): any
			local s: any = { players = {}, dead = false, notices = {}, scenes = {}, prompts = {}, cash = {}, granted = {}, speeds = {} }
			local function entry(player) return s.players[player.UserId] end
			local function profileOf(player) return if entry(player) and entry(player).player == player then entry(player).profile else nil end
			s.sys = Store.Make({
				Cfg = cfg,
				Now = function() return u.now end,
				Time = function() return 1e9 + u.now end,
				PlayerById = function(who) return s.players[who] and s.players[who].player end,
				Players = function()
					local list = {}
					for _, e in s.players do table.insert(list, e.player) end
					table.sort(list, function(a, b) return a.UserId < b.UserId end)
					return list
				end,
				Profile = profileOf,
				Save = function(player)
					if s.dead then
						return false -- um servidor caído não grava mais nada
					end
					u.saves += 1
					local crash = u.crash
					if crash and crash.At == u.saves and crash.When == "antes" then
						s.dead = true
						return false
					end
					if s.onSave then
						s.onSave(player)
					end
					local profile = profileOf(player)
					if not profile or profile.Final or s.stuck and s.stuck[player.UserId] then
						return false
					end
					u.disk[player.UserId] = copy(profile.Data)
					if crash and crash.At == u.saves and crash.When == "depois" then
						s.dead = true
						return false
					end
					return true
				end,
				Peek = function(who)
					if u.deaf then
						return false, nil
					end
					return true, copy(u.disk[who])
				end,
				Owns = function(player, passId)
					if s.noAnswer then
						error("rede")
					end
					return u.owns[player.UserId .. ":" .. passId] == true
				end,
				Bought = function() return false end,
				Prompt = function(player, kind, product) table.insert(s.prompts, { player.UserId, kind, product }) end,
				Allow = function() return true end,
				Changed = function() end,
				Granted = function(player, key, bought, now) table.insert(s.granted, player.UserId .. ":" .. key .. ":" .. tostring(bought) .. ":" .. tostring(now)) end,
				Party = function() end,
				PartyOver = function() end,
				Notify = function(player, key, args) table.insert(s.notices, player.UserId .. ":" .. key .. (if args and args.name then ":" .. args.name else "")) end,
				Pose = function() return true end,
				Dance = function() return true end,
				Dress = function() end,
				Restyle = function() end,
				Free = function() return true end,
				Speed = function(player, left) table.insert(s.speeds, player.UserId .. ":" .. left) end,
				Day = function() return 1 end,
				Later = function(seconds, fn) table.insert(u.tasks, { at = u.now + seconds, fn = fn, server = s }) end,
				Wait = function(seconds) u.pass(seconds) end,
				Cash = function(player, amount) table.insert(s.cash, player.UserId .. ":" .. amount) end,
				Gave = function(player, from, key, amount) table.insert(s.scenes, player.UserId .. "<" .. from.UserId .. ":" .. key .. (if amount then ":" .. amount else "")) end,
			})
			-- o Roblox pergunta pelo que ninguém confirmou
			function s.ask(purchase)
				local ok = s.sys.Receipt({ PlayerId = purchase.By, ProductId = purchase.Product, PurchaseId = purchase.Id })
				if ok == true and not s.dead then
					purchase.Done = true
				end
				return ok
			end
			function s.join(who: number, data: any?): any
				local player = { UserId = who, Name = "p" .. who, DisplayName = "P" .. who }
				s.players[who] = { player = player, profile = { Data = copy(u.disk[who] or data or {}), CanSave = true, Final = false } }
				u.disk[who] = u.disk[who] or copy(data or {})
				s.sys.OnLoaded(player)
				s.sys.OnReady(player)
				for _, purchase in u.purchases do
					if purchase.By == who and not purchase.Done then
						s.ask(purchase)
					end
				end
				return player
			end
			function s.leave(who: number)
				local e = s.players[who]
				s.sys.Remove(e.player)
				if not s.dead then
					u.disk[who] = copy(e.profile.Data)
				end
				e.profile.Final = true
				s.players[who] = nil
			end
			-- a pessoa confirma na janela do Roblox: a última que abriu
			function s.pay(): any
				local last = s.prompts[#s.prompts]
				u.serial += 1
				local purchase = { Id = "compra" .. u.serial, By = last[1], Product = last[3], Done = false }
				table.insert(u.purchases, purchase)
				local e = s.players[last[1]]
				if e then
					s.sys.OnProduct(e.player, last[3], true)
				end
				s.ask(purchase)
				return purchase
			end
			function s.cancel()
				local last = s.prompts[#s.prompts]
				s.sys.OnProduct(s.players[last[1]].player, last[3], false)
			end
			function s.request(who: number, ...): string
				local ok, why = s.sys.Request(s.players[who].player, ...)
				return tostring(ok) .. ":" .. tostring(why)
			end
			function s.data(who: number) return s.players[who].profile.Data end
			function s.has(who: number, key: string) return s.sys.Has(s.players[who].player, key) end
			return s
		end
		-- quantas vezes o presente `key` está nos saves gravados de quem recebe
		function u.count(key: string, ...): number
			local n = 0
			for _, who in { ... } do
				local data = u.disk[who]
				local got = data and data.Store and data.Store.Got
				if key == "Money" then
					n += if got and got.Own.Money then 1 else 0
				elseif key == "Cash1" then
					n += (tonumber(data and data.Wallet) or 0) / (rate[5] * 1200)
				else
					n += Rules.Turbo(data or {}) / cfg.Items.Turbo.Seconds
				end
			end
			return n
		end
		return u
	end
	local function bag(data: any): string
		local list = {}
		for _, gift in Rules.Bag(data) do
			table.insert(list, gift.Key .. ">" .. tostring(gift.To))
		end
		return table.concat(list, " ")
	end
	local FIVE = { Farm = 5 }

	---------------------------------------------------------------------
	-- o caminho comum: escolhe, paga, chega, e a pessoa vê quem deu
	---------------------------------------------------------------------
	do
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.join(3)
		local ok, _, list = s.sys.Request(s.players[1].player, "Who", "Money")
		t.eq(tostring(ok) .. "," .. #list .. "," .. list[1].Name .. "," .. tostring(list[1].Why), "true,2,P2,nil", "a lista é de quem está aqui, sem a própria pessoa")
		t.eq(s.request(1, "Gift", "Money", 2), "true:nil", "pode")
		t.eq(s.prompts[1][2] .. ":" .. s.prompts[1][3], "Product:" .. cfg.Items.Gift_Money.Id, "abre a compra do produto de presente, não a do passe")
		local purchase = s.pay()
		t.check(purchase.Done, "confirmada")
		t.check(s.has(2, "Money") and not s.has(1, "Money"), "o DINHEIRO 2x é de quem recebeu, não de quem pagou")
		t.eq(s.sys.Times(s.players[2].player, "Rob") .. "," .. s.sys.Times(s.players[2].player, "Farm"), "2,2", "e vale igual ao comprado")
		t.eq(table.concat(s.scenes, " "), "2<1:Money", "quem recebe vê uma cena, com quem deu")
		t.eq(s.granted[#s.granted], "2:Money:false:true", "ganhou agora: nada a completar no cofre de quem estava fora")
		t.eq(table.concat(s.notices, " "), "1:GIFT_SENT:P2", "quem pagou sabe que chegou")
		t.eq(bag(u.disk[1]) .. "|" .. table.concat(u.disk[2].Store.Got.Ids, ","), "|compra1", "no save: um número lá, nada guardado aqui")
		-- o Roblox pergunta de novo: nada muda
		t.check(s.ask(purchase), "o recibo repetido é confirmado")
		t.eq(#s.scenes .. "," .. u.count("Money", 2), "1,1", "sem outro presente")
		-- para sempre: volta outro dia, noutro servidor
		s.leave(2)
		local s2 = u.server()
		s2.join(2)
		t.check(s2.has(2, "Money"), "o presente é para sempre")
		t.eq(s2.granted[1], "2:Money:false:nil", "na entrada, vale também para o cofre de quem ficou fora")
		t.eq(s2.sys.Whose(s2.players[2].player, "Money"), "Paid", "conta como comprado")
		t.eq(s2.request(2, "Buy", "Money"), "false:STORE_OWNED", "e ninguém vende de novo para ele")
	end

	---------------------------------------------------------------------
	-- o aviso vem ANTES de cobrar
	---------------------------------------------------------------------
	do
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		t.eq(s.request(1, "Gift", "Money", 1), "false:STORE_FAILED", "para si mesmo não")
		t.eq(s.request(1, "Gift", "Money", 99), "false:GIFT_GONE", "quem não está aqui")
		t.eq(s.request(1, "Gift", "Money", "2") .. " " .. s.request(1, "Gift", "Money", 0 / 0) .. " " .. s.request(1, "Gift", "Money", nil), "false:GIFT_GONE false:GIFT_GONE false:GIFT_GONE", "lixo no lugar da pessoa")
		t.eq(s.request(1, "Gift", "Party", 2) .. " " .. s.request(1, "Gift", "Private", 2) .. " " .. s.request(1, "Gift", "Moto", 2) .. " " .. s.request(1, "Gift", {}, 2) .. " " .. s.request(1, "Gift", "Dono", 2), "false:STORE_SOON false:STORE_SOON false:STORE_SOON false:STORE_SOON false:STORE_SOON", "festa, servidor privado e o que não se vende não se dão")
		-- já tem: comprado, comprado pelo site agora há pouco, ganho, o degrau de cima, ou dentro de outro
		u.owns["2:" .. cfg.Items.Money.Id] = true
		t.eq(s.request(1, "Gift", "Money", 2), "false:GIFT_HAS", "comprou pelo site: o Roblox é que sabe")
		s.sys.OnPass(s.players[2].player, cfg.Items.Kit.Id, true)
		u.owns["2:" .. cfg.Items.Kit.Id] = true
		s.sys.OnPass(s.players[2].player, cfg.Items.Kit.Id, true)
		t.eq(s.request(1, "Gift", "Ninja", 2) .. " " .. s.request(1, "Gift", "Kit", 2), "false:GIFT_HAS false:GIFT_HAS", "veio dentro do kit")
		s.join(3)
		u.owns["3:" .. cfg.Items.Money4.Id] = true
		s.sys.OnPass(s.players[3].player, cfg.Items.Money4.Id, true)
		t.eq(s.request(1, "Gift", "Money", 3) .. " " .. s.request(1, "Gift", "Money4", 3), "false:GIFT_HAS false:GIFT_HAS", "quem tem o 4x não precisa do 2x")
		s.data(3).Store = { Turbo = cfg.Items.Turbo.Max }
		t.eq(s.request(1, "Gift", "Turbo", 3), "false:GIFT_FULL", "o turbo dela está cheio")
		local _, _, list = s.sys.Request(s.players[1].player, "Who", "Money")
		t.eq(tostring(list[#list].Why), "GIFT_HAS", "e a lista já diz")
		-- ainda carregando, ou sem poder gravar
		s.players[4] = { player = { UserId = 4, DisplayName = "P4" }, profile = nil }
		t.eq(s.request(1, "Gift", "Vip", 4), "false:GIFT_WAIT", "ainda carregando")
		s.players[4].profile = { Data = {}, CanSave = true, Final = false }
		t.eq(s.request(1, "Gift", "Vip", 4), "false:GIFT_WAIT", "o Roblox ainda não disse o que ela tem")
		s.sys.OnLoaded(s.players[4].player)
		s.noAnswer = true
		t.eq(s.request(1, "Gift", "Vip", 4), "false:STORE_FAILED", "sem resposta do Roblox ninguém é cobrado")
		s.noAnswer = false
		s.players[4].profile.CanSave = false
		t.eq(s.request(1, "Gift", "Vip", 4), "false:GIFT_WAIT", "o save dela não grava")
		s.players[4].profile.CanSave = true
		s.players[1].profile.CanSave = false
		t.eq(s.request(1, "Gift", "Vip", 4), "false:STORE_FAILED", "nem o de quem paga")
		s.players[1].profile.CanSave = true
		t.eq(#s.prompts, 0, "nenhuma janela de compra abriu")
		t.eq(s.request(1, "Gift", "Vip", 4), "true:nil", "agora pode")
	end

	---------------------------------------------------------------------
	-- o servidor caindo antes e depois de cada gravação: sempre um presente
	---------------------------------------------------------------------
	for _, key in { "Money", "Cash1", "Turbo" } do
		for at = 1, 4 do
			for _, when in { "antes", "depois" } do
				for _, back in { "junto", "sozinho", "outro" } do -- quem ia receber volta com ele, volta depois, ou não volta e o presente vai para outra pessoa
					local name = key .. ", caiu " .. when .. " da gravação " .. at .. ", " .. back
					local u = universe()
					local s = u.server()
					s.join(1)
					s.join(2, FIVE)
					s.join(3, FIVE)
					s.request(1, "Gift", key, 2)
					u.saves, u.crash = 0, { At = at, When = when }
					s.pay()
					u.pass(5)
					local fell = s.dead
					if at <= 3 then
						t.check(fell, name .. ": são três gravações (quem paga, quem recebe, quem paga)")
					end
					s.dead, u.crash = true, nil -- na quarta não cai: fecha o servidor à força
					-- dali a pouco, noutro servidor
					local s2 = u.server()
					u.pass(3)
					if back == "junto" then
						s2.join(2)
					end
					s2.join(3)
					s2.join(1)
					t.check(u.purchases[1].Done or fell, name .. ": o Roblox ouve o sim")
					u.pass(10)
					if back == "sozinho" then
						s2.join(2)
					end
					u.pass(1000) -- passou o tempo de olhar o save de quem ia receber
					t.check(u.purchases[1].Done, name .. ": confirmada")
					local got = u.count(key, 2, 3)
					t.check(got <= 1, name .. ": nunca dois (" .. got .. ")")
					local left = Rules.Bag(s2.data(1))
					if got == 0 then
						t.eq(#left .. tostring(left[1] and left[1].To), "1nil", name .. ": não chegou: está guardado, livre")
						t.eq(s2.request(1, "Hand", key, 3), "true:nil", name .. ": e vai para outra pessoa, sem pagar de novo")
						u.pass(100)
					end
					t.eq(s2.request(1, "Hand", key, 3), "false:STORE_FAILED", name .. ": não sobra outro para dar")
					u.pass(1000)
					t.eq(u.count(key, 2, 3), 1, name .. ": um presente só, no fim de tudo")
					t.eq(bag(u.disk[1]), "", name .. ": e nada guardado")
					t.eq(#s2.prompts, 0, name .. ": ninguém pagou duas vezes")
				end
			end
		end
	end
	-- e caindo no meio da entrega de um guardado
	for at = 1, 3 do
		for _, when in { "antes", "depois" } do
			local name = "guardado, caiu " .. when .. " da gravação " .. at
			local u = universe()
			u.disk[1] = { Store = { Bag = { { Id = "velho", Key = "Money" } } } }
			local s = u.server()
			s.join(1)
			s.join(2)
			t.check(table.find(s.notices, "1:GIFT_KEPT") ~= nil, "na entrada, o aviso do que está guardado")
			u.saves, u.crash = 0, { At = at, When = when }
			s.request(1, "Hand", "Money", 2)
			s.dead, u.crash = true, nil
			local s2 = u.server()
			s2.join(3)
			s2.join(1)
			u.pass(1000) -- a pessoa 2 não volta
			if u.count("Money", 2) == 0 then
				t.eq(s2.request(1, "Hand", "Money", 3), "true:nil", name .. ": vai para outra")
			end
			u.pass(100)
			t.eq(u.count("Money", 2, 3), 1, name .. ": um só")
			t.eq(bag(u.disk[1]), "", name .. ": nada sobra")
		end
	end
	-- antes de passar o tempo, ou sem conseguir ler o save dela, ele não fica livre
	do
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.request(1, "Gift", "Money", 2)
		u.saves, u.crash = 0, { At = 1, When = "depois" }
		s.pay()
		s.dead, u.crash = true, nil
		local s2 = u.server()
		s2.join(3)
		s2.join(1)
		u.pass(cfg.GiftSettle - 30)
		t.eq(s2.request(1, "Hand", "Money", 3), "false:STORE_FAILED", "o servidor antigo ainda podia estar gravando")
		u.deaf = true
		u.pass(5000)
		t.eq(s2.request(1, "Hand", "Money", 3), "false:STORE_FAILED", "sem ler o save de quem ia receber, ninguém sabe")
		u.deaf = false
		u.pass(cfg.GiftRetry + 1)
		t.eq(s2.request(1, "Hand", "Money", 3), "true:nil", "leu: está livre")
	end

	---------------------------------------------------------------------
	-- quem ia receber saiu, já ganhou de outro, ou o save dela engasgou
	---------------------------------------------------------------------
	do
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.join(3)
		s.request(1, "Gift", "Vip", 2)
		s.leave(2)
		local purchase = s.pay()
		t.check(purchase.Done, "a compra é confirmada mesmo assim: o presente está guardado")
		t.eq(table.concat(s.notices, " "), "1:GIFT_GONE:P2 1:GIFT_KEPT", "quem pagou sabe por quê, e onde ele está")
		t.eq(s.sys.State(s.players[1].player).Bag[1].Key .. "," .. #s.sys.State(s.players[1].player).Bag, "Vip,1", "a LOJA mostra")
		s.leave(1)
		s.join(1)
		t.eq(s.request(1, "Hand", "Vip", 3), "true:nil", "outro dia, para outra pessoa")
		t.check(s.has(3, "Vip") and u.disk[3].Store.Got.Own.Vip, "chegou")
		t.eq(#s.prompts .. "," .. bag(u.disk[1]), "1,", "sem pagar de novo, e saiu da lista")
		t.eq(s.request(1, "Hand", "Vip", 2), "false:STORE_FAILED", "um só")
	end
	do -- dois dando a mesma coisa para a mesma pessoa
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.join(3)
		t.eq(s.request(1, "Gift", "Money", 3), "true:nil", "o primeiro abre")
		t.eq(s.request(2, "Gift", "Money", 3), "false:GIFT_BUSY", "o segundo é avisado antes de pagar")
		t.eq(s.request(2, "Gift", "Vip", 3) .. " " .. s.request(2, "Gift", "Cash1", 3), "true:nil true:nil", "outra coisa pode")
		s.prompts = { s.prompts[1] }
		s.cancel()
		t.eq(s.request(2, "Gift", "Money", 3), "true:nil", "o primeiro desistiu: o lugar fica livre")
		u.pass(cfg.GiftHold + 1)
		t.eq(s.request(1, "Gift", "Money", 3), "true:nil", "e a janela esquecida não segura para sempre")
		-- os dois pagaram: um chega, o outro fica guardado
		local first = s.prompts[#s.prompts - 1]
		s.pay()
		s.prompts = { first }
		s.pay()
		t.eq(#s.scenes .. "," .. u.count("Money", 3), "1,1", "só um chega")
		t.eq(bag(u.disk[1]) .. "|" .. bag(s.data(2)), "|Money>nil", "o do outro fica guardado para ele")
		t.check(table.find(s.notices, "2:GIFT_HAS:P3") ~= nil, "e ele sabe por quê")
		t.eq(s.request(2, "Hand", "Money", 1), "true:nil", "dá para outra pessoa")
	end
	do -- a outra compra ainda sem recibo: trocar de pessoa agora mandaria o presente errado
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.join(3)
		s.request(1, "Gift", "Vip", 2)
		s.sys.OnProduct(s.players[1].player, cfg.Items.Gift_Vip.Id, true)
		t.eq(s.request(1, "Gift", "Vip", 3), "false:GIFT_ONE", "espera o primeiro chegar")
		s.pay()
		t.check(s.has(2, "Vip") and not s.has(3, "Vip"), "o primeiro foi para a pessoa certa")
		t.eq(s.request(1, "Gift", "Vip", 3), "true:nil", "e agora o outro")
		-- mudou de ideia sem pagar: vale a última pessoa
		s.cancel()
		s.join(4)
		s.request(1, "Gift", "Vip", 3)
		s.request(1, "Gift", "Vip", 4)
		s.pay()
		t.check(s.has(4, "Vip") and not s.has(3, "Vip"), "vale quem estava na última confirmação")
	end
	do -- o save de quem recebe não grava: ela já tem na memória, e o de quem pagou só sai quando o dela gravar
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2, FIVE)
		s.stuck = { [2] = true }
		s.request(1, "Gift", "Cash1", 2)
		s.pay()
		t.eq(bag(u.disk[1]) .. "|" .. s.data(2).Wallet, "Cash1>2|" .. rate[5] * 1200, "o dinheiro está com ela, e o de quem pagou ainda guarda")
		u.pass(cfg.GiftRetry * 3)
		t.eq(s.data(2).Wallet .. "," .. #s.scenes, rate[5] * 1200 .. ",1", "tentar gravar de novo não paga de novo")
		t.eq(s.request(1, "Hand", "Cash1", 2), "false:STORE_FAILED", "nem dá para dar para outro enquanto isso")
		s.stuck = nil
		u.pass(cfg.GiftRetry + 1)
		t.eq(bag(u.disk[1]) .. "|" .. u.disk[2].Wallet, "|" .. rate[5] * 1200, "gravou: saiu de quem pagou")
	end
	do -- quem pagou sai no meio
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		s.request(1, "Gift", "Money", 2)
		s.onSave = function(player)
			if player.UserId == 1 then
				s.onSave = nil
				table.insert(u.tasks, { at = u.now, server = s, fn = function() s.leave(1) end })
			end
		end
		s.pay()
		u.pass(1)
		t.eq(u.count("Money", 2), 1, "chegou")
		s.join(1)
		u.pass(1000)
		t.eq(bag(u.disk[1]) .. "," .. u.count("Money", 2), ",1", "e nada sobra quando ele volta")
	end

	---------------------------------------------------------------------
	-- o que vale é de QUEM RECEBE: o dinheiro, o turbo, o kit, a roupa
	---------------------------------------------------------------------
	do
		local u = universe()
		local s = u.server()
		s.join(1, { Farm = 30 })
		s.join(2, { Farm = 5, Wallet = 10 })
		u.owns["2:" .. cfg.Items.Money.Id] = true
		s.sys.OnPass(s.players[2].player, cfg.Items.Money.Id, true)
		local _, _, list = s.sys.Request(s.players[1].player, "Who", "Cash2")
		t.eq(list[1].Amount, rate[5] * 5400 * 2, "a lista mostra o que ELA recebe")
		s.request(1, "Gift", "Cash2", 2)
		s.data(2).Farm = 6
		s.pay()
		t.eq(s.data(2).Wallet .. "," .. tostring(s.data(1).Wallet), 10 + rate[6] * 5400 * 2 .. ",nil", "com a máquina e os passes dela, no nível de agora; quem pagou não ganha dinheiro")
		t.eq(s.scenes[1], "2<1:Cash2:" .. rate[6] * 5400 * 2, "e a cena diz quanto")
		-- viu um valor e ele caiu no meio (o VIP que o dono do jogo tirou): recebe o que viu
		s.sys.Gift(s.players[2].player, "Vip", true)
		s.request(1, "Gift", "Cash1", 2)
		s.sys.Gift(s.players[2].player, "Vip", false)
		local had = s.data(2).Wallet
		s.pay()
		t.eq(s.data(2).Wallet - had, rate[6] * 1200 * 2.5, "nunca menos do que quem pagou viu")
		s.request(1, "Gift", "Turbo", 2)
		s.pay()
		t.eq(Rules.Turbo(s.data(2)) .. "," .. Rules.Turbo(s.data(1)) .. "," .. s.speeds[#s.speeds], "600,0,2:600", "o turbo corre para ela")
		s.request(1, "Gift", "Kit", 2)
		s.pay()
		local state = s.sys.State(s.players[2].player)
		t.eq(tostring(state.Outfit) .. "," .. tostring(state.Trail) .. "," .. tostring(s.has(2, "Pombo")) .. "," .. state.Turbo, "Ninja,Rabiola,true,1200", "o kit inteiro: já vestido, com a dança e o turbo dele")
		s.request(1, "Gift", "Vovo", 2)
		s.pay()
		t.eq(s.sys.State(s.players[2].player).Outfit .. "," .. tostring(s.has(2, "Vovo")), "Ninja,true", "a roupa que ela já usa continua; a nova é dela")
		t.eq(s.request(2, "Wear", "Vovo"), "true:nil", "e ela veste quando quiser")
		s.request(1, "Gift", "Money4", 2)
		s.pay()
		t.eq(s.sys.Times(s.players[2].player, "Farm"), 4, "o 4x por cima do 2x que ela comprou")
	end
	do -- o VIP do dono do jogo continua como é, e nunca tira o que um amigo deu
		local u = universe()
		local s = u.server()
		s.join(1)
		s.join(2)
		local who = s.players[2].player
		s.sys.Gift(who, "Vip", true)
		t.eq(s.sys.Whose(who, "Vip") .. "," .. s.request(1, "Gift", "Vip", 2), "Given,false:GIFT_HAS", "com o VIP do dono, ela já tem")
		s.sys.Gift(who, "Vip", false)
		t.check(not s.has(2, "Vip"), "ele tira o que deu")
		s.request(1, "Gift", "Vip", 2)
		s.pay()
		s.sys.Gift(who, "Vip", true)
		s.sys.Gift(who, "Vip", false)
		t.check(s.has(2, "Vip"), "o que o amigo pagou fica")
		t.eq(tostring(u.disk[2].Store.Got.Own.Vip), "true", "no save")
	end

	---------------------------------------------------------------------
	-- o save torto e o antigo
	---------------------------------------------------------------------
	for _, store in { 3, {}, { Bag = 3, Got = "x", Seen = false }, { Bag = { 1, {}, { Id = 5 }, { Id = "a" }, { Id = "", Key = "Vip" } }, Got = { Own = 3, Ids = { 1, false } } }, { Got = { Own = { Vip = 1, Moto = true, Party = true, [1] = true } } } } :: { any } do
		t.eq(#Rules.Bag({ Store = store }) + #Rules.Got(cfg, { Store = store }), 0, "nada torto vira presente")
	end
	do
		local data = { Store = { Bag = { { Id = "a", Key = "Vip", To = "2", Name = 5, At = 0 / 0, Least = -1 }, { Id = "a", Key = "Vip" }, { Id = "b", Key = "Futuro" } } } }
		local list = Rules.Bag(data)
		t.eq(#list .. tostring(list[1].To) .. tostring(list[1].Name) .. tostring(list[1].At) .. tostring(list[1].Least), "2nilnilnilnil", "conserta o presente, sem jogar fora nem repetir")
		local u = universe()
		u.disk[1] = data
		local s = u.server()
		s.join(1)
		s.join(2)
		t.eq(#s.sys.State(s.players[1].player).Bag, 1, "o de um item que este servidor não conhece fica no save, sem aparecer")
		t.eq(s.request(1, "Hand", "Futuro", 2) .. " " .. s.request(1, "Hand", nil, 2), "false:STORE_FAILED false:STORE_FAILED", "nem se entrega")
		t.eq(s.request(1, "Hand", "Vip", 2) .. "," .. bag(u.disk[1]), "true:nil,Futuro>nil", "o outro sim, e o desconhecido continua lá")
	end
	do -- o save de antes: nenhum campo dele muda
		local old = { Wallet = 7, Farm = 4, Store = { Style = "Fogo", Owed = 1, Receipts = { "r1" }, Turbo = 90, Kit = true, Outfit = "Ninja", Trail = "", Quiet = 5 } }
		local u = universe()
		local s = u.server()
		s.join(1, old)
		s.join(2)
		s.request(2, "Gift", "Turbo", 1)
		s.pay()
		local now = u.disk[1]
		t.eq(now.Wallet .. now.Store.Style .. table.concat(now.Store.Receipts, ",") .. tostring(now.Store.Kit) .. now.Store.Outfit .. now.Store.Quiet .. "," .. now.Store.Turbo, "7Fogor1trueNinja5," .. 90 + 600, "o que já estava lá fica")
		local source = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
		t.check(string.find(source, 'Quiet = 0, Seen = {}, Bag = {}, Got = { Own = {}, Ids = {} } },', 1, true) ~= nil, "os campos novos entram pelo save de fábrica, depois dos de sempre")
	end
	do -- o passe comprado nunca vai para o save
		local u = universe()
		local s = u.server()
		s.join(1)
		u.owns["1:" .. cfg.Items.Vip.Id] = true
		s.sys.OnPass(s.players[1].player, cfg.Items.Vip.Id, true)
		s.leave(1)
		t.eq(#Rules.Got(cfg, u.disk[1]), 0, "comprado não é presente: devolveu no Roblox, perdeu")
		u.owns = {}
		s.join(1)
		t.check(not s.has(1, "Vip"), "e o Roblox é que manda")
	end
	-- muitos presentes: a lista de números tem tamanho, e o presente fica
	do
		local data: any = {}
		for i = 1, 130 do
			t.check(Rules.Receive(cfg, {}, data, "Cash1", "n" .. i, 10), "entra")
		end
		t.eq(#data.Store.Got.Ids .. "," .. data.Wallet .. "," .. tostring(Rules.HasGift(data, "n130")), "100,1300,true", "os cem últimos números ficam")
		t.check(not Rules.Receive(cfg, {}, data, "Cash1", "n130", 10) and not Rules.Receive(cfg, {}, data, "Cash1", "", 10) and not Rules.Receive(cfg, {}, data, "Moto", "z", 10), "repetido, sem número ou item que não existe não entra")
	end
end
