--[[
	Os números de quem está longe na base (Shared/LevelBook: até septilhões): nenhuma tela escreve "1e+21", número negativo ou letra trocada; o preço de um golpe no
	MENU é o que a entrega paga a quem está naquele nível; a velocidade do canto, a da tela da esteira e a da DISPUTA contam a mesma coisa; e os tesouros rendem na
	placa o que rendem no cofre.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Dispute = t.require("ReplicatedStorage/Shared/DisputeRules")
	local Format = t.require("ReplicatedStorage/Shared/Format")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local Levels = t.require("ReplicatedStorage/Shared/LevelRules")
	local NextMore = t.require("ReplicatedStorage/Shared/NextMore")
	local Next = t.require("ReplicatedStorage/Shared/NextRules")
	local Ranking = t.require("ReplicatedStorage/Shared/RankingRules")
	local Tread = t.require("ReplicatedStorage/Shared/TreadmillRules")
	local Treasures = t.require("ReplicatedStorage/Shared/TreasureRules")
	local LAST = Config.Farm.MaxLevel
	local function none() end

	---------------------------------------------------------------- quem escreve dinheiro
	local function good(text: string): boolean
		return string.match(text, "^%+?%$?%d[%d%.,]*%a?%a?$") ~= nil and utf8.len(text) :: number <= 13
	end
	for _, lang in { "pt", "en" } do
		local w = Telas(t.readFile, { lang = lang })
		local Kit, Words = w.client("PanelKit"), w.client("PrizeWords")
		for _, n in { 0, 7, 999, 1000, 12345, 999999, 1e6, 123456789, 999999999, 1e9, 1.5e12, 8.8e16, 3.4e19, 1e21, 9.99e23 } do
			for who, text in { Money = Kit.Money(n), Full = Kit.Full(n), Prize = Words.Money(n), Ranking = Ranking.Short(n), Digits = Format.Digits(n, ".") } do
				t.check(good(text), lang .. " " .. who .. " de " .. n .. ": " .. text)
			end
		end
	end
	for level = 1, LAST do
		for _, n in { Config.Farm.Income[level], Config.Farm.Costs[level] } do
			local short, board = Format.Short(n), Ranking.Short(n)
			t.eq(string.match(board, "%a+$"), string.match(short, "%a+$"), "nível " .. level .. ": o ranking usa as mesmas letras (" .. board .. " e " .. short .. ")")
		end
	end
	t.eq(Format.Digits(999999, "."), "999.999", "até um milhão, inteiro")
	t.eq(Format.Digits(1e6, "."), "1M", "daí em diante, curto")

	---------------------------------------------------------------- a velocidade
	for tread = 0, Config.Treadmill.MaxLevel, 20 do
		local speed = Tread.Speed(tread)
		t.eq(Tread.Shown(speed, 10), Tread.Shown(speed), "até o nível 10 da base, o número de sempre")
		t.eq(Tread.Shown(speed, 1), Tread.Shown(speed), "no começo também")
		t.check(math.abs(Tread.Shown(speed, 12) - Tread.Shown(speed) * 2.25) <= 2, "cada nível depois do 10 multiplica por 1,5")
		t.check(good(Format.Digits(Tread.Shown(speed, LAST), ".")), "no último nível o número ainda se lê: " .. Format.Digits(Tread.Shown(speed, LAST), "."))
	end
	-- o canto da tela: o mesmo número da esteira (o que as pernas ganham com a base não entra) e a linha cabe
	for _, view in { roblox.Vector2.new(812, 375), roblox.Vector2.new(1280, 720) } do
		local w = Telas(t.readFile, { lang = "pt" })
		w.view = view
		w.services.UserInputService.TouchEnabled = view.X < 1000
		w.player:SetAttribute("LessMotion", true) -- o número troca na hora, sem contar
		w.services.Workspace.CurrentCamera.ViewportSize = view
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return none end })
		local body = w.make("Model")
		w.player.Character = body
		w.player:SetAttribute("BaseLevel", LAST)
		local gui = w.make("ScreenGui", w.panels.Parent)
		gui.Name, gui.AbsoluteSize = "AvenidaHud", view
		local Hud = w.client("Hud")
		body:SetAttribute("BaseWalkSpeed", Tread.Speed(80) + Levels.Legs(LAST))
		Hud.Mount(gui)
		Hud.Update({ Wallet = 1e21, Parts = 0, Treadmill = { Tier = 5, Level = 80, Bar = 0 } })
		w.run(1)
		local speed, wallet = w.find("Speed", gui), w.find("Wallet", gui)
		t.eq(speed:FindFirstChild("Value").Text, Format.Digits(Tread.Shown(Tread.Speed(80), LAST), "."), "a velocidade do canto é a da tela da esteira")
		t.eq(wallet:FindFirstChild("Amount").Text, "$1Sx", "a carteira")
		local value, unit = speed:FindFirstChild("Value"), speed:FindFirstChild("Unit")
		t.check(value.Position.X.Offset + value.Size.X.Offset <= unit.Position.X.Offset + 0.5 and unit.Position.X.Offset + unit.Size.X.Offset <= speed.Size.X.Offset + 0.5, "o número e o km/h cabem na linha")
		w.player:SetAttribute("BaseLevel", 11)
		w.run(1)
		t.eq(speed:FindFirstChild("Value").Text, Format.Digits(Tread.Shown(Tread.Speed(80) + Levels.Legs(LAST) - Levels.Legs(11), 11), "."), "a base mudou: o número muda na hora")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- a DISPUTA: em km/h da tela
	local function row(id: number, base: number, tread: number): any
		return { Id = id, Name = "P" .. id, Plot = id, Farm = base, Income = Config.Farm.Income[base], Level = tread }
	end
	local rows = { row(1, 5, 30), row(2, 20, 10), row(3, 5, 12) }
	t.eq(Dispute.Value(rows[2], "Speed"), Tread.Shown(Tread.Speed(10), 20), "com o nível da base de cada um")
	t.eq((Dispute.Shoe(rows) :: any).Id, 2, "o tênis de ouro é de quem corre mais na tela")
	local card = Dispute.Card(rows, "Speed", 1, 2)
	t.eq((card.First :: any).Id .. " " .. (card.Tip :: any).Key, "2 DISPUTE_BASE", "treinando não alcança: o conselho é melhorar a base")
	card = Dispute.Card(rows, "Speed", 3, 2)
	t.eq((card.Tip :: any).Key .. " " .. (card.Tip :: any).Args.level, "DISPUTE_NEED 31", "e quem está atrás de alguém da mesma base treina até passar")

	---------------------------------------------------------------- os golpes no MENU: o que a entrega paga
	for _, level in { 1, 10, 12, LAST } do
		local w = Telas(t.readFile, { lang = "pt" })
		w.fakes.CardPanel = { Mount = none }
		w.player:SetAttribute("BaseLevel", level)
		local Phone, Words = w.client("PhonePanel"), w.client("PrizeWords")
		Phone.Update({ Weapons = { Soco = 1 } })
		Phone.Toggle("Heists")
		local page, count = w.find("Tiles", w.panels), 0
		for zone = 0, Config.Map.ActiveZones do
			w.press(w.find("Zone" .. zone, w.find("Map", page)))
			for _, one in page:GetChildren() do
				local heist = if one:FindFirstChild("Shot") and one.Visible then HeistBook.Find(one.Name) else nil
				if heist then
					count += 1
					local paid = Levels.Bag({ Kind = "shop", Amount = heist.Money }, level)
					t.eq(one.Prize.Text, Words.Money(paid), "nível " .. level .. ", " .. one.Name)
				end
			end
		end
		t.eq(count, #HeistBook.All())
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- os tesouros e o próximo prêmio
	local a, b = { Key = "a", Id = 1, Name = "A", Text = "Coxinha=1,Coxinha=1" }, { Key = "b", Id = 2, Name = "B", Text = "Coxinha=1", Times = Levels.Scale(12) }
	local rank = Treasures.Rank({ a, b })
	t.eq(rank[1].Id, 2, "a fila da praça é a do número das placas: quem tem a base mais alta rende mais por tesouro")
	t.eq(rank[1].Value, Treasures.Rate("Coxinha", 1) * Levels.Scale(12))
	t.eq(Treasures.Rank({ a, { Key = "b", Id = 2, Name = "B", Text = "Coxinha=1" } })[1].Id, 1, "sem o nível da base, só os tesouros")
	local function snap(farm: number): any
		return {
			Wallet = 0, Vault = 0, Income = Config.Farm.Income[farm], Farm = farm, Weapons = { Soco = 1 }, Trophies = "", Missions = { Left = 0, List = { { Kind = "Dinheiro", Goal = 5000, Have = 0, Money = 10 } } },
			Treasures = { Text = "", Slots = 3, Times = Levels.Scale(farm), Next = { Item = "Coxinha", ShopId = "Padaria", Rarity = "Comum", Zone = 1, Rate = 3 } },
		}
	end
	local low, high = Next.Pace(snap(10), {}), Next.Pace(snap(20), {})
	t.check(math.abs(high.Take / low.Take - Levels.Loot(20)) < 1e-6, "uma volta traz mais a quem está num nível alto")
	local function bring(farm: number, pace: any): number
		for _, one in Next.All(snap(farm), pace, 1000) do
			if one.Id == "Dinheiro" then
				return one.Seconds
			end
		end
		return -1
	end
	t.eq(bring(20, high), bring(10, low), "mas a missão de levar dinheiro conta em preço de loja: leva o mesmo tempo")
	local function left(farm: number): number
		for _, one in Next.All(snap(farm), Next.Pace(snap(farm), {}), 1000) do
			if one.Id == "Dinheiro" then
				return one.Money :: number
			end
		end
		return -1
	end
	t.eq(left(10), 5000, "até o nível 10, o que falta é o preço de loja")
	t.eq(left(20), 5000 * Levels.Loot(20), "daí em diante, no dinheiro que ela vê chegar")

	---------------------------------------------------------------- a missão de levar dinheiro no MENU: na mesma moeda dos golpes
	for _, level in { 1, 10, 20, LAST } do
		for _, lang in { "pt", "en" } do
			local w = Telas(t.readFile, { lang = lang })
			w.fakes.CardPanel = { Mount = none }
			w.player:SetAttribute("BaseLevel", level)
			local Phone, Kit = w.client("PhonePanel"), w.client("PanelKit")
			Phone.Update({ Weapons = { Soco = 1 }, Farm = level, Missions = { Left = 5000, Kit = "wait", List = { { Kind = "Dinheiro", Goal = 160000, Have = 40000, Paid = false, Money = 10 } } } })
			Phone.Toggle("Missions")
			local card = w.find("Mission1", w.panels)
			local goal = 160000 * Levels.Loot(level)
			t.check(string.find(card:FindFirstChild("Title", true).Text, "$" .. Kit.Full(goal), 1, true) ~= nil, lang .. " nível " .. level .. ": o pedido: " .. card:FindFirstChild("Title", true).Text)
			local bar = card:FindFirstChild("Progress", true):FindFirstChildWhichIsA("TextLabel", true).Text
			t.eq(bar, Kit.Money(goal / 4) .. "/" .. Kit.Money(goal), lang .. " nível " .. level .. ": e a barra")
			t.eq(#w.warns, 0, tostring(w.warns[1]))
		end
	end
	t.eq((NextMore.Treasure(snap(12), low) :: any).Money, math.floor(3 * Levels.Scale(12) + 0.5), "o próximo tesouro, com o que ele rende nesta base")
end
