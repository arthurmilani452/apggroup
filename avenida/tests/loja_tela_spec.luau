--[[
	A LOJA nova na tela (StarterPlayerScripts/StorePanel, StoreGive e StoreGift de verdade, em tools/preview/telas), com o servidor de verdade (Game/Store.Make) do
	outro lado do remoto: as páginas, a cartela do 2x virando a do 4x, quanto cada mala dá, dar de presente do começo ao fim, o guardado, e a cena de quem recebe.
	O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Format = t.require("ReplicatedStorage/Shared/Format")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Server = t.require("ServerScriptService/Game/Store")
	local ROBUX = utf8.char(0xE002)
	local rate = Config.Farm.Income

	-- x: sold = com os números dos itens novos; own = os passes dele; farm, store = o save; size, lang, others = quem mais está aqui
	local function new(given: any?): any
		local x = given or {}
		local w = Telas(t.readFile, { lang = x.lang or "pt", motion = x.motion, pictures = { "presente", "mi_presentes" } })
		w.view = roblox.Vector2.new(table.unpack(x.size or { 844, 390 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.services.UserInputService.TouchEnabled = w.view.X < 1100
		w.services.MarketplaceService = { GetProductInfo = function() w.asked = (w.asked or 0) + 1 error("sem resposta") end }
		w.fakes.Doll = { New = function() return nil end }
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return function() return nil end end })
		w.free, w.confetti = true, 0
		w.fakes.ScreenTurn = { Free = function() return w.free end }
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		local S = w.shared("Config").Store
		local n = 7000
		for key, item in S.Items do
			if x.sold == false and (item.Over or item.Minutes or item.GiftOf) then
				item.Id = 0 -- a loja antes de os novos existirem no Roblox
			end
			if x.sold ~= false and (item.Kind == "Pass" or item.Kind == "Product") and item.Id == 0 then
				n += 1
				item.Id = n
			end
		end
		w.S = S
		-- o servidor
		w.owns, w.prompts, w.told, w.scenes = {}, {}, {}, {}
		w.people = { [1] = { player = w.player, profile = { Data = { Farm = x.farm or 5, Wallet = 0, Store = x.store or {} }, CanSave = true, Final = false } } }
		for i, name in x.others or {} do
			w.people[i + 1] = { player = { UserId = i + 1, DisplayName = name }, profile = { Data = { Farm = 5 + i }, CanSave = true, Final = false } }
		end
		local function none() end
		w.sys = Server.Make({
			Cfg = S, Now = function() return w.now end, Time = function() return 1e9 + w.now end, PlayerById = function(id) return w.people[id] and w.people[id].player end,
			Players = function() local list = {} for i = 1, 9 do if w.people[i] then table.insert(list, w.people[i].player) end end return list end,
			Profile = function(player) return w.people[player.UserId] and w.people[player.UserId].profile end, Save = function() return true end, Peek = function() return true, nil end,
			Owns = function(player, id) return w.owns[player.UserId .. ":" .. id] == true end, Bought = function() return false end,
			Prompt = function(player, kind, id) table.insert(w.prompts, player.UserId .. ":" .. kind .. ":" .. id) end, Allow = function() return true end,
			Changed = function(player) if player == w.player then w.push() end end, Granted = none, Party = none, PartyOver = none,
			Notify = function(player, key) table.insert(w.told, player.UserId .. ":" .. key) end, Pose = none, Dance = none, Dress = none, Restyle = none, Free = none, Speed = none, Day = function() return 1 end,
			Later = none, Wait = none, Cash = none, Gave = function(player, from, key, amount) table.insert(w.scenes, { To = player.UserId, Id = from.UserId, Name = from.DisplayName, Key = key, Amount = amount }) end,
		})
		w.answer = function(key, action, id, to)
			t.eq(key, "Store", "só este remoto")
			return w.sys.Request(w.player, action, id, to)
		end
		w.push = function()
			if w.Panel then
				w.Panel.Update({ Store = w.sys.State(w.player) })
			end
		end
		w.has = function(id: number, key: string)
			w.owns[id .. ":" .. S.Items[key].Id] = true
			w.sys.OnPass(w.people[id].player, S.Items[key].Id, true)
		end
		for _, one in w.people do
			w.sys.OnLoaded(one.player)
		end
		for _, key in x.own or {} do
			w.has(1, key)
		end
		w.Panel = w.client("StorePanel")
		w.push()
		w.open = function(key: string?)
			w.Panel.Open(key)
			w.run(0.5)
		end
		w.tap = function(name: string, inside: any?)
			local button = w.find(name, inside)
			t.check(button ~= nil, "falta o botão " .. name)
			w.press(button)
			w.run(0.3)
		end
		return w
	end
	local function face(button: any): string
		return button:FindFirstChildOfClass("TextLabel").Text
	end
	local function price(card: any): string
		return face(card:FindFirstChild("Primary") or card:FindFirstChild("Action"))
	end
	local function cards(w: any): string
		local list = {}
		for _, card in w.find("Cards"):GetChildren() do
			if card:IsA("Frame") then
				table.insert(list, card.Name)
			end
		end
		return table.concat(list, " ")
	end
	local function tabs(w: any): string
		local list = {}
		for _, one in w.find("Store").Body:GetChildren() do
			local id = string.match(one.Name, "^Tab(.+)$")
			if id then
				table.insert(list, id)
			end
		end
		return table.concat(list, " ")
	end
	local function clean(w: any, what: string)
		t.eq(#w.warns, 0, what .. ": " .. tostring(w.warns[1]))
	end
	local function calls(w: any, action: string): number
		local n = 0
		for _, one in w.calls do
			n += if one[2] == action then 1 else 0
		end
		return n
	end

	---------------------------------------------------------------- com Id 0, a loja é a de hoje
	do
		local w = new({ sold = false, own = { "Money" } })
		w.open("Kit")
		t.eq(tabs(w) .. "|" .. cards(w), "Forte Estilo|Kit Money Train Turbo Party", "duas páginas, e nenhuma cartela nova")
		t.eq(w.find("Gift"), nil, "nem o botão de presente")
		t.eq(price(w.find("Money", w.find("Cards"))), "LIGADO", "quem tem o 2x vê que é dele")
		w.tap("TabEstilo")
		t.eq(w.find("Gift"), nil, "na outra página também não")
		w.open("Outfits")
		t.eq(w.find("Gift"), nil, "nem na escolha")
		clean(w, "a loja de hoje")
	end

	---------------------------------------------------------------- as três páginas
	for _, lang in { "pt", "en" } do
		local w = new({ lang = lang, farm = 7 })
		w.open("Kit")
		t.eq(tabs(w) .. "|" .. cards(w), "Forte Dinheiro Estilo|Kit Money Train Turbo Party", "a primeira página")
		for _, key in { "Kit", "Money", "Train", "Turbo" } do
			t.check(w.find(key, w.find("Cards")):FindFirstChild("Gift") ~= nil, key .. " se dá de presente")
		end
		t.eq(w.find("Party", w.find("Cards")):FindFirstChild("Gift"), nil, "a festa não: ela já é de todo mundo")
		w.tap("TabDinheiro")
		t.eq(cards(w), "Cash1 Cash2 Cash3 Cash4", "a do dinheiro")
		for i, minutes in { 20, 90, 240, 600 } do
			local card = w.find("Cash" .. i)
			t.eq(card.Term.Text, "$" .. string.upper(Format.Short(rate[7] * 60 * minutes)), "a mala " .. i .. " mostra o que ela dá para esta pessoa")
			t.eq(price(card), ROBUX .. " " .. ({ 29, 79, 179, 399 })[i], "e o preço, à vista")
			t.check(card:FindFirstChild("Gift") ~= nil, "e se dá")
			t.check(string.find(card.What.Text, Strings[lang]["STORE_Cash" .. i .. "_WHAT"], 1, true) ~= nil, "e de onde vem o valor")
		end
		w.people[1].profile.Data.Farm = 8
		w.push()
		t.eq(w.find("Cash1").Term.Text, "$" .. string.upper(Format.Short(rate[8] * 1200)), "subiu de nível com a loja aberta: o valor muda")
		w.tap("Action", w.find("Cash3"))
		t.eq(w.prompts[1], "1:Product:" .. w.S.Items.Cash3.Id, "o botão abre a compra do Roblox")
		w.tap("TabEstilo")
		t.eq(cards(w), "Vip Skate Outfits Dances Trails", "a do estilo")
		clean(w, "as páginas em " .. lang)
	end

	---------------------------------------------------------------- a cartela do 2x vira a do 4x, com a loja aberta
	do
		local w = new({})
		w.open("Kit")
		t.eq(price(w.find("Money", w.find("Cards"))), ROBUX .. " 199", "quem não tem nada vê o 2x")
		w.has(1, "Money")
		t.eq(cards(w), "Kit Money4 Train Turbo Party", "comprou: no mesmo lugar, o 4x")
		local card = w.find("Money4")
		t.eq(price(card) .. " " .. card.Picture.Step.Text1.Text .. card.Picture.Step.Text2.Text, ROBUX .. " 399 2x4x", "com o preço dele e a plaquinha 2x, seta, 4x")
		w.tap("Action", card)
		t.eq(w.prompts[1], "1:Pass:" .. w.S.Items.Money4.Id, "e abre a compra do 4x")
		w.has(1, "Money4")
		card = w.find("Money4")
		t.eq(price(card) .. "," .. card.Term.Text .. "," .. tostring(card.Picture:FindFirstChild("Step")), "LIGADO,É SEU!,nil", "depois, é dele")
		w.open("Money4")
		t.eq(w.find("Cards"):FindFirstChild("Money4") ~= nil, true, "a oferta do 4x abre na página certa")
		clean(w, "a escadinha")
	end

	---------------------------------------------------------------- dar de presente, do começo ao fim
	do
		local w = new({ others = { "PipocaDoida", "RexBananada", "LolaTurbo99" } })
		w.has(3, "Money")
		w.people[4].profile.CanSave = false
		w.open("Kit")
		w.tap("Gift", w.find("Money", w.find("Cards")))
		t.eq(calls(w, "Who"), 1, "pergunta ao servidor quem está aqui")
		t.eq(w.find("PickName").Text, "DINHEIRO 2x", "o que se dá")
		local people = w.find("People")
		t.eq(w.find("Person1").Name .. #people:GetChildren(), "Person14", "três pessoas (e a folga da lista), sem a própria")
		t.eq(w.find("Who", w.find("Person1")).Text .. "," .. w.find("Say", w.find("Person1")).Text, "PipocaDoida,", "quem pode vem primeiro")
		t.eq(w.find("Say", w.find("Person2")).Text .. "," .. w.find("Say", w.find("Person3")).Text, "JÁ TEM,ENTRANDO", "e os outros com o motivo")
		t.check(string.find(w.find("Photo", w.find("Person1")).Image, "AvatarHeadShot&id=2", 1, true) ~= nil, "a foto do rosto")
		w.tap("Person2")
		t.eq(w.toasts[#w.toasts].text .. "," .. calls(w, "Gift"), "RexBananada já tem esse,0", "tocar em quem já tem só explica")
		w.tap("Person1")
		t.eq(w.find("Sure").Text .. " " .. w.find("For").Text, "Dar DINHEIRO 2x para PipocaDoida por " .. ROBUX .. " 199?", "a pergunta diz o quê, para quem e por quanto")
		t.eq(face(w.find("Primary")), "DAR  " .. ROBUX .. " 199", "e o botão, o preço de novo")
		t.eq(#w.prompts, 0, "até aqui nada foi pedido ao Roblox")
		w.tap("Back")
		t.check(w.find("Person1") ~= nil and w.find("Sure") == nil, "VOLTAR volta para a lista")
		w.tap("Person1")
		w.tap("Primary")
		t.eq(w.prompts[1], "1:Product:" .. w.S.Items.Gift_Money.Id, "só agora abre a compra")
		t.check(w.find("Cards") ~= nil, "e a loja fica atrás dela, na página de antes")
		-- pagou: chega, e o preço errado nunca
		w.sys.Receipt({ PlayerId = 1, ProductId = w.S.Items.Gift_Money.Id, PurchaseId = "p1" })
		t.eq(w.scenes[1].To .. w.scenes[1].Name .. w.scenes[1].Key, "2Bia_RelampagoMoney", "chegou, com o nome de quem deu")
		clean(w, "o presente")

		-- o 4x na mesma página: dá para escolher o degrau
		w.tap("Gift", w.find("Money", w.find("Cards")))
		t.eq(w.find("Say", w.find("Person1")).Text, "JÁ TEM", "agora ninguém mais pode o 2x")
		w.tap("Step2")
		t.eq(w.find("PickName").Text .. "," .. w.find("Say", w.find("Person1")).Text, "DINHEIRO 4x,", "mas o 4x sim")
		w.tap("Back")
		t.check(w.find("Cards") ~= nil, "e volta para a loja")
		-- saiu enquanto a pergunta estava na tela
		w.tap("Gift", w.find("Turbo", w.find("Cards")))
		w.tap("Person1")
		local gone = w.people[2]
		w.people[2] = nil
		w.tap("Primary")
		t.eq(w.toasts[#w.toasts].text .. "," .. #w.prompts, "PipocaDoida saiu do jogo,1", "avisa antes de cobrar")
		t.check(w.find("Sure") == nil and w.find("Person1") ~= nil and calls(w, "Who") >= 4, "e a lista vem de novo")
		w.people[2] = gone
		clean(w, "o presente que não deu")
	end
	do -- a mala: a lista e a pergunta dizem quanto ELA recebe
		local w = new({ others = { "PipocaDoida" }, farm = 1 })
		w.open("Cash1")
		w.tap("Gift", w.find("Cash2"))
		t.eq(w.find("Say", w.find("Person1")).Text, "recebe $" .. Format.Short(rate[6] * 5400), "o ganho de quem recebe, não o de quem paga")
		w.tap("Person1")
		t.eq(w.find("Gains").Text, "recebe $" .. Format.Short(rate[6] * 5400), "na pergunta também")
		t.eq(w.find("Step1"), nil, "sem degraus")
		clean(w, "a mala")
	end
	do -- sozinho no servidor; e o botão nas escolhas
		local w = new({})
		w.open("Outfits")
		w.tap("Ninja")
		w.tap("Gift")
		t.eq(w.find("PickName").Text .. "," .. w.find("Alone").Text, "NINJA DA LAJE,Só tem você no servidor agora", "a fantasia escolhida, e ninguém para dar")
		w.tap("Back")
		t.check(w.find("Side") ~= nil and w.find("Try") ~= nil, "VOLTAR volta para a escolha")
		w.open("Skate")
		w.tap("Gift")
		t.eq(w.find("PickName").Text, "SKATE", "o skate")
		w.open("Dances")
		w.tap("DancePack")
		w.tap("Gift")
		t.eq(w.find("PickName").Text, "AS QUATRO", "as quatro danças")
		clean(w, "as escolhas")
	end

	---------------------------------------------------------------- o que ficou guardado
	do
		local w = new({ others = { "PipocaDoida" }, store = { Bag = { { Id = "x", Key = "Vip" }, { Id = "y", Key = "Money", To = 9, At = 1e9 } } } })
		w.open("Kit")
		t.eq(w.find("What", w.find("Bag")).Text, "PRESENTE GUARDADO: VIP", "a faixa mostra o que espera; o que está a caminho não")
		w.tap("Hand")
		t.eq(w.find("PickName").Text, "VIP", "a mesma página")
		w.tap("Person1")
		t.eq(w.find("Sure").Text .. "|" .. w.find("For").Text .. "|" .. face(w.find("Primary")), "Dar VIP para PipocaDoida?|Já está pago: é só entregar|ENTREGAR", "sem preço nenhum")
		w.tap("Primary")
		t.eq(#w.prompts .. "," .. w.scenes[1].Key, "0,Vip", "chegou sem cobrar")
		t.check(w.find("Cards") ~= nil and w.find("Bag") == nil and w.find("Note") ~= nil, "e a faixa some")
		clean(w, "o guardado")
	end

	---------------------------------------------------------------- em cada tamanho: nada em cima de nada, e tudo dentro da janela
	for _, size in { { 844, 390 }, { 750, 381 }, { 390, 844 }, { 1280, 720 }, { 1375, 1032 } } do
		local w = new({ size = size, own = { "Money" }, others = { "PipocaDoida", "RexBananada", "LolaTurbo99", "Gui_Sorvete", "CapivaraZika", "MariPastel" } })
		local name = size[1] .. " x " .. size[2]
		for _, tab in { "Forte", "Dinheiro", "Estilo" } do
			w.open(if tab == "Forte" then "Kit" elseif tab == "Dinheiro" then "Cash1" else "Vip")
			local list = w.find("Cards")
			local wide = list.AbsoluteSize.X - 16
			local fits = list.AbsoluteSize.Y - 14
			for _, card in list:GetChildren() do
				if card:IsA("Frame") then
					local at, area = card.Position, card.Size
					t.check(at.X.Offset >= 0 and at.X.Offset + area.X.Offset <= wide + 1, card.Name .. " passa do lado em " .. name)
					t.check(size[1] < size[2] or at.Y.Offset + area.Y.Offset <= fits + 1, card.Name .. " passa do pé em " .. name .. " (" .. at.Y.Offset + area.Y.Offset .. " de " .. fits .. ")")
					local gift, buy = card:FindFirstChild("Gift"), card:FindFirstChild("Action")
					if gift and buy then
						local bottom = buy.Position.Y.Scale * area.Y.Offset + buy.Position.Y.Offset
						t.check(area.Y.Offset - gift.Size.Y.Offset - bottom >= 6, card.Name .. ": o DAR DE PRESENTE não encosta no preço em " .. name)
					end
				end
			end
		end
		w.open("Kit")
		w.tap("Gift", w.find("Money4"))
		local people = w.find("People")
		local last = w.find("Person6")
		t.check(last ~= nil and last.Position.Y.Offset + last.Size.Y.Offset <= people.AbsoluteSize.Y, "as seis pessoas cabem sem rolar em " .. name)
		w.tap("Person1")
		local ask = w.find("Ask")
		local gains = w.find("Gains")
		t.check(gains.Position.Y.Offset + gains.Size.Y.Offset <= ask.AbsoluteSize.Y, "a pergunta cabe em " .. name)
		clean(w, name)
	end

	---------------------------------------------------------------- quem recebe
	for _, motion in { false, true } do
		local w = new({ motion = motion })
		local gui = w.make("ScreenGui", w.gui)
		local host, order = w.make("Frame", gui), 0
		local G = w.client("StoreGift")
		G.Start({ Host = host, Order = function() order += 1 return order end })
		local event = w.shared and w.services.ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event").OnClientEvent
		w.free = false
		event:Fire("StoreGift", { Id = 2, Name = "PipocaDoida", Key = "Money" })
		event:Fire("StoreGift", { Id = 3, Name = "RexBananada", Key = "Cash4", Amount = 8.8e16 })
		w.run(2)
		t.eq(host:FindFirstChild("StoreGift"), nil, "no meio de uma fuga ou de uma cena, espera")
		w.free = true
		w.run(0.7)
		local card = host:FindFirstChild("StoreGift")
		t.eq(card.From.Text .. "," .. tostring(card.Item.Visible) .. "," .. tostring(card:FindFirstChild("Box") ~= nil), "de PipocaDoida,false,true", "a caixa fechada, com quem deu")
		w.run(1.5)
		t.eq(card.Item.Text .. "," .. tostring(card.Item.Visible) .. "," .. card.Gives.Text .. "," .. w.confetti, "DINHEIRO 2x,true,para sempre,1", "abriu: o que é, e papel picado")
		local count = 0
		for _, one in host:GetChildren() do count += if one.Name == "StoreGift" then 1 else 0 end
		t.eq(count, 1, "um de cada vez")
		w.run(8)
		card = host:FindFirstChild("StoreGift")
		t.eq(card.From.Text .. "," .. card.Gives.Text, "de RexBananada,+$88Qa", "o segundo vem depois, com o dinheiro")
		card.Activated:Fire()
		w.run(1)
		t.eq(host:FindFirstChild("StoreGift"), nil, "tocar fecha")
		-- lixo não derruba nem aparece
		for _, bad in { 5, {}, { Id = 2, Name = "X", Key = "Moto" }, { Id = "2", Name = "X", Key = "Vip" }, { Id = 2, Key = "Vip" } } :: { any } do
			event:Fire("StoreGift", bad)
		end
		event:Fire("StoreGift", nil)
		event:Fire("Party", { Name = "X" })
		w.run(2)
		t.eq(host:FindFirstChild("StoreGift"), nil, "só o que faz sentido")
		-- todos os itens que se dão têm desenho e nome
		for key in w.S.Items do
			if w.S.Items["Gift_" .. key] then
				G.Show({ Id = 2, Name = "PipocaDoida", Key = key, Amount = if w.S.Items[key].Minutes then 1000 else nil })
				w.run(1.8)
				local one = host:FindFirstChild("StoreGift")
				t.check(one ~= nil and one.Item.Text == Strings.pt["STORE_" .. key] and one.Art.Image ~= "", key .. ": o nome e o desenho")
				one.Activated:Fire()
				w.run(1.2)
			end
		end
		clean(w, "quem recebe")
	end

	---------------------------------------------------------------- o KIT: quanto daria separado não fica embaixo do DAR DE PRESENTE nem do preço, em nenhuma tela
	for _, lang in { "pt", "en" } do
		for _, size in { { 1280, 720 }, { 844, 390 }, { 667, 375 }, { 390, 844 }, { 375, 667 }, { 768, 1024 } } do
			local w = new({ size = size, lang = lang })
			w.open("Kit")
			local card = w.find("Kit", w.find("Cards"))
			-- os cantos de cada um, no quadro da cartela (as medidas dele são todas em pontos; o preço conta da ponta de baixo, à direita)
			local function box(one: any, x: number, y: number, W: number, H: number): { number }
				local w1, h1 = one.Size.X.Offset, one.Size.Y.Offset
				local left, top = x + one.Position.X.Scale * W + one.Position.X.Offset - one.AnchorPoint.X * w1, y + one.Position.Y.Scale * H + one.Position.Y.Offset - one.AnchorPoint.Y * h1
				return { left, top, left + w1, top + h1 }
			end
			local W, H = card.Size.X.Offset, card.Size.Y.Offset
			local tag = card:FindFirstChild("Apart", true)
			local seen = box(tag, tag.Parent.Position.X.Offset, tag.Parent.Position.Y.Offset, tag.Parent.Size.X.Offset, tag.Parent.Size.Y.Offset)
			for name, one in { Presente = card:FindFirstChild("Give", true) or card:FindFirstChild("Gift", true), Preco = card:FindFirstChild("Primary") } do
				local other = box(one, 0, 0, W, H)
				local wide, tall = math.min(seen[3], other[3]) - math.max(seen[1], other[1]), math.min(seen[4], other[4]) - math.max(seen[2], other[2])
				t.check(wide <= 0 or tall <= 8, `{lang} {size[1]} x {size[2]}: o SEPARADO não fica embaixo do {name} ({tall} pontos)`)
			end
			clean(w, "o kit em " .. size[1])
		end
	end
end
