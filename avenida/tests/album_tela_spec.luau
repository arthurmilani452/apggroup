--[[
	O álbum de figurinhas na tela (StarterPlayerScripts/ShelfPanel de verdade, em tools/preview/telas): a capa, a página de cada loja, a que falta com o
	que a vitrine tem agora e a rota, e o PEGAR que vai ao servidor uma vez só. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local PICTURES = { "mi_album", "mi_certo", "mi_estrela", "mi_decod_comum", "mi_decod_raro", "mi_decod_epico" }

	-- a tela com a vitrine de mentira (w.stand[item] = "back" ou "maybe"; o resto está lá) e a rota de mentira
	local function new(lang: string?, view: any?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = PICTURES })
		w.view = view or w.view
		w.Rules, w.Album = w.shared("TrophyRules"), w.shared("AlbumRules")
		w.confetti, w.route = 0, { playing = true, state = "open", left = 0, flew = 0 }
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		w.fakes.RouteGuide = {
			Playing = function() return w.route.playing end, Marked = function() return w.route.mark end, Mark = function(goal) w.route.mark = goal end,
			StateOf = function() return w.route.state, w.route.left end, Icon = function() return "casa" end, Fly = function() w.route.flew += 1 end,
		}
		w.items = {}
		local shopBook = w.shared("ShopBook")
		local function folder(name: string, inside: any): any
			local one = inside:FindFirstChild(name) or w.make("Folder", inside)
			one.Name = name
			return one
		end
		folder("Shops", w.workspace):SetAttribute("RoundEndsAt", w.now + 134)
		for _, trophy in w.Rules.List do
			local item = w.make("Model", folder("LootItems", folder(trophy.ShopId, folder(shopBook.Folder(trophy.ShopId), w.workspace))))
			item:SetAttribute("Item", trophy.Item)
			w.items[trophy.Item] = item
		end
		w.Panel = w.client("ShelfPanel")
		return w
	end
	local function snap(w: any, held: { [string]: number }, took: any?): any
		return { Trophies = w.Rules.Encode(held), Album = { Took = took or {} }, Farm = 1, Treadmill = { Tier = 1, Level = w.legs or 80, Bar = 0 } } -- (corre o que qualquer zona pede)
	end
	-- as figurinhas de uma loja, menos as `less` últimas
	local function page(w: any, shop: string, less: number?, into: any?, finish: number?): { [string]: number }
		local held = into or {}
		local items = w.Album.Page(shop).Items
		for i = 1, #items - (less or 0) do
			held[items[i].Item] = finish or 1
		end
		return held
	end
	local function said(w: any, name: string, inside: any?): string
		local at = w.find(name, inside)
		assert(at, "não achei " .. name)
		return (if at:IsA("TextLabel") then at else at:FindFirstChildWhichIsA("TextLabel", true)).Text
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
		for _, one in w.panels:GetDescendants() do
			if one:IsA("TextLabel") then
				t.check(string.find(one.Text, "^%u+_[%u%d_]+") == nil and string.find(one.Text, "{", 1, true) == nil, label .. ": texto sem nome: " .. one.Text)
			end
		end
	end

	---------------------------------------------------------------- a capa: quantas tem, quanto rende, uma página por loja e o próximo passo
	local w = new()
	w.Panel.Open(snap(w, {}))
	w.run(0.5)
	local all, pages = #w.Rules.List, #w.Album.Pages
	t.eq(said(w, "Pages"), "0 DE " .. pages .. " PÁGINAS", "ninguém começou")
	t.eq(said(w, "Progress"), "0/" .. all, "a barra")
	t.check(string.find(said(w, "Bonus"), "ATÉ +", 1, true) ~= nil, "sem nenhuma página, mostra até onde o álbum vai")
	for i in w.Album.Pages do
		t.check(w.find("Page" .. i) ~= nil, "a página " .. i .. " na capa")
	end
	t.check(w.find("Page" .. pages + 1) == nil, "e só elas")
	t.eq(said(w, "Call"), "FALTAM " .. #w.Album.Pages[1].Items, "o próximo passo: a primeira página")
	clean(w, "a capa vazia")

	local first, second = w.Album.Pages[1], w.Album.Pages[2]
	w.Panel.Update(snap(w, page(w, second.ShopId, 1)))
	t.eq(said(w, "Call"), "FALTA SÓ 1!", "o próximo passo: a página em que falta menos")
	w.press(w.find("Primary"))
	t.eq(said(w, "ShopName"), string.upper(w.shared("Locale").T("SHOP_" .. second.ShopId)), "ele abre a página dela")
	w.press(w.find("ToCover"))
	t.check(w.find("Pages") ~= nil, "e o CAPA volta")

	---------------------------------------------------------------- a página: as coladas com o nome, as que faltam em sombra, o que a vitrine tem agora
	w = new()
	local shop = w.Album.Page("Quiosque")
	local last, before = shop.Items[#shop.Items].Item, shop.Items[#shop.Items - 1].Item
	local held = page(w, "Quiosque", 2)
	w.items[before]:SetAttribute("Taken", true)
	w.items[last]:SetAttribute("Absent", true)
	w.Panel.Open(snap(w, held))
	w.press(w.find("Page" .. shop.Index))
	w.run(0.6)
	t.eq(said(w, "Progress"), #shop.Items - 2 .. "/" .. #shop.Items, "quantas ela tem")
	for i, trophy in shop.Items do
		local card = w.find(trophy.Item)
		t.eq(card:IsA("TextButton"), i > #shop.Items - 2, "só a que falta é botão: " .. trophy.Item)
		t.eq(said(w, "ItemName", card), if i > #shop.Items - 2 then "cadê?" else w.shared("Locale").T("ITEM_" .. trophy.Item), "o nome só aparece na que ela tem")
	end
	local foot = w.find("Foot")
	t.eq(said(w, "Title", foot), "ONDE ACHAR: 2 · PRAIA", "onde achar")
	t.check(string.find(said(w, "Text", foot), "^Já levaram. Volta em 2:1") ~= nil, "a que já levaram volta quando a rodada vira: " .. said(w, "Text", foot))
	t.check(not w.find("TitlePlate", w.find(before)).Visible, "sem o TEM AGORA")
	w.press(w.find(last))
	t.check(string.find(said(w, "Text", foot), "talvez em") ~= nil, "a lendária que não saiu: talvez")
	w.items[before]:SetAttribute("Taken", nil) -- a rodada virou
	w.run(0.6)
	t.check(w.find("TitlePlate", w.find(before)).Visible, "voltou para a vitrine: TEM AGORA")
	t.check(string.find(said(w, "Text", foot), "talvez em") ~= nil, "a escolhida continua a escolhida")
	w.press(w.find(before))
	t.eq(said(w, "Text", foot), "Está na vitrine. Corre!", "esta dá para buscar")
	clean(w, "a página pela metade")

	-- o mesmo State não refaz nada; figurinha nova refaz
	local stage = w.find("Stage")
	w.Panel.Update(snap(w, held))
	t.eq(w.find("Stage"), stage, "State igual: a mesma tela")
	held[before] = 2
	w.Panel.Update(snap(w, held))
	t.check(w.find("Stage") ~= stage and w.find("Star", w.find(before)) ~= nil, "colou uma dourada: aparece, com a estrela")

	---------------------------------------------------------------- a rota
	w.route.playing = false
	w.press(w.find("Primary", w.find("Foot")))
	t.eq(#w.toasts, 1, "no tutorial, só o aviso")
	t.check(w.route.mark == nil, "sem rota")
	w.route.playing, w.route.state, w.route.left = true, "closed", 90
	w.press(w.find("Primary", w.find("Foot")))
	t.check(string.find(w.toasts[2].text, "1:30") ~= nil and w.route.mark == nil, "fechada: diz quando abre")
	w.route.state, w.legs = "open", 0
	w.Panel.Update(snap(w, held))
	w.press(w.find("Primary", w.find("Foot")))
	t.eq(w.toasts[3] and w.toasts[3].text, w.shared("Locale").T("ROB_SLOW", { now = 80, need = 90 }), "aberta, mas ela corre pouco para roubar ali: diz quanto falta, como no celular dos golpes")
	t.check(w.route.mark == nil, "e não manda a pessoa à toa")
	w.legs = nil
	w.Panel.Update(snap(w, held))
	w.press(w.find("Primary", w.find("Foot")))
	t.eq(w.route.mark, "Quiosque", "marca a loja")
	t.eq(w.route.flew, 1, "o desenho voa para o cartão da rota")
	w.run(1)
	t.check(w.find("Stage") == nil, "e o álbum fecha")
	w.Panel.Page(snap(w, held), "Quiosque")
	t.eq(said(w, "Primary", w.find("Foot")), "INDO!", "de volta: já está indo")
	w.press(w.find("Primary", w.find("Foot")))
	t.check(w.route.mark == nil and w.find("Stage") ~= nil, "tocar de novo para a rota")
	t.eq(said(w, "Primary", w.find("Foot")), "TRAÇAR ROTA", "e o botão volta")
	clean(w, "a rota")

	---------------------------------------------------------------- página fechada: o prêmio vai ao servidor uma vez, e só o servidor diz que entrou
	w = new()
	held = page(w, first.ShopId)
	w.Panel.Page(snap(w, held), first.ShopId)
	t.eq(said(w, "Title", w.find("Goal")), "PÁGINA FECHADA!", "fechou")
	t.check(w.find("Primary", w.find("Foot")) == nil, "sem rota: não falta nenhuma")
	w.answer = function() return false, "ALBUM_TOOK" end
	w.press(w.find("Primary", w.find("Goal")))
	w.run(0.2)
	t.eq(#w.calls, 1, "pediu")
	t.eq(w.toasts[1].text, w.shared("Locale").T("ALBUM_TOOK"), "o servidor disse não: o motivo")
	t.eq(w.confetti, 0, "sem festa")
	w.answer = function() return true, { prize = "Comum" } end
	w.press(w.find("Primary", w.find("Goal")))
	w.run(0.2)
	t.eq(table.concat(w.calls[2], " "), "Album " .. first.ShopId, "pede a página certa")
	t.eq(w.confetti, 1, "entrou: confete")
	t.eq(w.toasts[2].text, "Decodificador Comum no bolso!", "e o que entrou")
	w.Panel.Update(snap(w, held, { [first.ShopId] = true }))
	t.check(w.find("Primary", w.find("Goal")) == nil, "pegou: o botão some")
	t.eq(said(w, "Title", w.find("Goal")), "TUDO DOURADO", "e o objetivo agora é deixar dourada")
	w.press(w.find("NextPage"))
	t.eq(said(w, "ShopName"), string.upper(w.shared("Locale").T("SHOP_" .. second.ShopId)), "PRÓXIMA: a página que chama")
	clean(w, "o prêmio")
	-- dois toques antes da resposta são um pedido só
	w = new()
	w.answer = function()
		w.later[#w.later + 1] = { w.now + 1, coroutine.running() }
		coroutine.yield()
		return true, { prize = "Comum" }
	end
	w.Panel.Page(snap(w, page(w, first.ShopId)), first.ShopId)
	w.press(w.find("Primary", w.find("Goal")))
	w.press(w.find("Primary", w.find("Goal")))
	w.run(1.5)
	t.eq(#w.calls, 1, "um pedido só")

	-- pela capa: o PEGAR do cartão abre a página e já pede
	w = new()
	w.answer = function() return true, { prize = "Comum" } end
	held = page(w, second.ShopId, 0, page(w, first.ShopId))
	w.Panel.Open(snap(w, held, { [first.ShopId] = true }))
	t.check(w.find("Done", w.find("Page1")) ~= nil and w.find("Badge", w.find("Page2")) ~= nil, "a que já pagou tem o certo; a outra, o selo")
	w.press(w.find("Page2"))
	w.run(0.2)
	t.eq(#w.calls, 1, "um toque só")
	t.eq(w.calls[1][2], second.ShopId, "a dela")
	t.eq(said(w, "ShopName"), string.upper(w.shared("Locale").T("SHOP_" .. second.ShopId)), "na página")
	clean(w, "pela capa")

	---------------------------------------------------------------- tudo dourado, a estante da base (a zona) e o álbum completo
	w = new()
	held = page(w, first.ShopId, 0, nil, 2)
	w.Panel.Open(snap(w, held, { [first.ShopId] = true }), first.Zone)
	t.eq(said(w, "ShopName"), string.upper(w.shared("Locale").T("SHOP_" .. second.ShopId)), "vindo da estante: a primeira página da zona em que falta")
	w.press(w.find("Back"))
	t.eq(said(w, "Title", w.find("Goal")), "PÁGINA DOURADA!", "toda dourada")
	held = {}
	local took = {}
	for _, one in w.Album.Pages do
		page(w, one.ShopId, 0, held)
		took[one.ShopId] = true
	end
	w.press(w.find("ToCover"))
	w.Panel.Update(snap(w, held, took))
	t.eq(said(w, "Pages"), "ÁLBUM COMPLETO!", "tudo")
	t.check(w.find("Primary") == nil, "e nada mais para pedir")
	clean(w, "completo")

	---------------------------------------------------------------- celular em pé, em inglês, e um item sem desenho
	w = new("en", roblox.Vector2.new(375, 812))
	w.Rules.List[1].Icon = "item_que_nao_existe"
	w.Panel.Open(snap(w, { [w.Rules.List[1].Item] = 1 }))
	w.press(w.find("Page1"))
	w.run(0.6)
	t.check(w.find("Dot", w.find(w.Rules.List[1].Item)) ~= nil, "sem desenho: a bola com o ?")
	t.eq(said(w, "Title", w.find("Foot")), "WHERE: 1 · SUBURB", "em inglês")
	clean(w, "em pé, em inglês")
end
