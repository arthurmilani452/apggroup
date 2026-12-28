return function(t)
	local CR = t.require("ReplicatedStorage/Shared/CarryRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	t.check(math.abs(CR.TeleportLimit(16, 0.15) - 17.3) < 1e-9, "limite em 16 e 0,15 s")

	local function at(x)
		return { X = x, Y = 0, Z = 0 }
	end
	local track = { Strikes = 0 }
	t.eq(CR.Check(track, at(0), 0, 16), "ok", "primeira chamada só registra")
	t.eq(CR.Check(track, at(2), 0.15, 16), "ok", "andando normal")
	t.eq(CR.Check(track, at(42), 0.30, 16), "ok", "salto de 40 uma vez")
	t.eq(track.Strikes, 1)
	t.eq(CR.Check(track, at(82), 0.45, 16), "drop", "duas seguidas")
	t.eq(track.Strikes, 0, "zera depois de soltar")

	local t2 = { Strikes = 0 }
	CR.Check(t2, at(0), 0, 16)
	CR.Check(t2, at(40), 0.15, 16)
	t.eq(t2.Strikes, 1)
	t.eq(CR.Check(t2, at(42), 0.30, 16), "ok")
	t.eq(t2.Strikes, 0, "uma dentro zera as faltas")
	t.eq(CR.Check(t2, at(82), 0.45, 16), "ok", "falta isolada de novo")

	-- distância 3D
	local t3 = { Strikes = 0 }
	CR.Check(t3, { X = 0, Y = 0, Z = 0 }, 0, 16)
	CR.Check(t3, { X = 0, Y = 40, Z = 0 }, 0.15, 16)
	t.eq(t3.Strikes, 1, "salto vertical conta")

	-- entrega
	t.eq(CR.MinDeliveryTime(130, 10), 10, "130 / (10 * 1,3)")
	t.eq(Config.Carry.DeliverySlack, 1.3)

	-- pegar e expirar
	local inv = { Kind = "invasion", VictimId = 7 }
	t.eq(CR.OnPickup(inv, 7), "return_to_vault", "dono pega o malote da invasão")
	t.eq(CR.OnPickup(inv, 8), "carry", "invasor pega")
	t.eq(CR.OnPickup({ Kind = "shop" }, 7), "carry")
	-- o da casa de um vizinho que está fora do jogo (Game/Neighbors) é dinheiro do jogo: nunca vai para o cofre de ninguém, nem se ele acabou de voltar
	local away = { Kind = "invasion", VictimId = 7, Amount = 165, Neighbor = true }
	t.eq(CR.OnPickup(away, 7), "carry", "o dono que voltou e achou o malote no chão só o leva")
	t.eq(CR.OnExpire(away), "vanish")
	t.eq(CR.OnPolice(away), "vanish")
	t.eq(CR.StatFor(away.Kind), "Invasions", "e a entrega conta como invasão")
	t.eq(CR.OnExpire(inv), "return_to_vault")
	t.eq(CR.OnExpire({ Kind = "shop" }), "vanish", "assalto some")
	t.check(not CR.Expired(0, 179.9))
	t.check(CR.Expired(0, 180), "limite inclusivo")
	t.check(CR.Expired(10, 500))

	-- tipo "loot" (item da vitrine nas costas)
	local loot = { Kind = "loot", Amount = 500, ShopId = "Padaria", Item = "Coxinha", Rarity = "Raro" }
	t.eq(CR.OnPickup(loot, 7), "carry", "item roubado: qualquer um pega")
	t.eq(CR.OnExpire(loot), "vanish", "item no chão some")
	t.eq(CR.StatFor("loot"), "Loot")
	t.eq(CR.StatFor("shop"), "Robberies")
	t.eq(CR.StatFor("invasion"), "Invasions")
	t.check(type(Config.Carry.ItemBackSize) == "number" and Config.Carry.ItemBackSize > 0, "tamanho do item nas costas")

	-- a polícia recupera (parte C, Task 5): o que cada tipo de malote vira
	local shop = { Kind = "shop", Amount = 300, ShopId = "Padaria" }
	local invasion = { Kind = "invasion", Amount = 900, VictimId = 5 }
	local item = { Kind = "loot", Amount = 500, ShopId = "Padaria", Item = "Coxinha", Rarity = "Raro", Slot = 2, Round = 41 }
	t.eq(CR.OnPolice(shop), "vanish", "malote do assalto some")
	t.eq(CR.OnPolice(invasion), "return_to_vault", "malote da invasão volta para o cofre da vítima")
	t.eq(CR.OnPolice(item), "return_to_showcase", "item volta para a vitrine")
	t.eq(CR.OnPolice({ Kind = "estranho" }), "vanish", "tipo desconhecido: some, nunca fica no chão")
	-- o registro do item leva a vitrine e a rodada para o chão e de volta (o Carry usa table.clone nos dois caminhos)
	local onFloor = table.clone(item)
	local back = table.clone(onFloor)
	t.eq(back.Slot, 2, "o lugar sobrevive à ida ao chão")
	t.eq(back.Round, 41, "a rodada sobrevive à ida ao chão")
	t.eq(CR.OnPolice(back), "return_to_showcase", "e a polícia ainda recupera depois da volta")
	t.eq(CR.OnExpire(item), "vanish", "sem a polícia o item no chão continua sumindo")
	t.eq(Config.Analytics.PoliceRecovered, "policia_recuperou", "evento da polícia")

	-- velocidade máxima entrega: a trava real (Check) usa a velocidade do carregador (base x SpeedMult) e não pode
	-- pegar quem corre a 72 de base (a esteira no máximo) com malote (+ lag), mas pega quem passa muito do teto
	local top = (Config.Treadmill.Base + Config.Treadmill.Per * Config.Treadmill.MaxLevel) * Config.Carry.SpeedMult
	t.eq(top, 54, "o carregador mais rápido, sem skate")
	local function run(rate, ticks, dt)
		local tr, x, now = { Strikes = 0 }, 0, 0
		CR.Check(tr, at(x), now, top)
		for _ = 1, ticks do
			x, now = x + rate * dt, now + dt
			if CR.Check(tr, at(x), now, top) == "drop" then
				return false
			end
		end
		return true
	end
	t.check(run(top, 40, Config.Carry.CheckEvery), "correndo a 48 x 0,75 passa em todas as checagens")
	t.check(run(top * 1.5, 40, Config.Carry.CheckEvery), "com 50% a mais (lag) ainda passa")
	t.check(run(top, 10, 1.0), "checagem atrasada em 1 s a 48 x 0,75 passa")
	t.check(not run(top * 8, 10, Config.Carry.CheckEvery), "muito acima do teto (teleporte) é flagrado")
	for _, d in { 50, 130, 400, 1000 } do
		t.check(CR.MinDeliveryTime(d, top) < d / top, "tempo mínimo de entrega abaixo do de correr (d = " .. d .. ")")
	end
end
