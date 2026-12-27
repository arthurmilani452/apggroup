--[[
	O painel dos guardas da casa (StarterPlayerScripts/GuardPanel) com o UIKit, o Toy e o PanelKit de verdade (tools/preview/telas): o que cada cartão mostra,
	o que cada botão pede ao servidor, e a lista de nomes. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local function new(lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = { "cao_1", "cao_2", "cao_3", "cao_4", "cao_5", "seg_1", "seg_2", "seg_3", "seg_4", "seg_5", "fera_1", "fera_2", "fera_3", "fera_4", "fera_5", "biscoito_ouro" } })
		w.Panel = w.client("GuardPanel")
		return w
	end
	local function said(w: any, name: string, inside: any?): string
		local at = w.find(name, inside)
		local label = if at:IsA("TextButton") then at:FindFirstChildOfClass("TextLabel") else at
		return label.Text
	end
	local AssetIds, Config = nil, t.require("ReplicatedStorage/Shared/Config")
	local C, L = Config.HomeGuards, Config.UI.Guards

	---------------------------------------------------------------- quem ainda não tem ninguém
	local w = new()
	AssetIds = w.shared("AssetIds")
	w.Panel.Open({ Wallet = 100, Parts = 0 })
	local dog, guard = w.find("Dog"), w.find("Guard")
	t.eq(said(w, "Who", dog), "CARAMELO")
	t.eq(said(w, "Who", guard), "SEU ZÉ")
	t.eq(dog.Picture.Image, AssetIds.cao_1)
	t.eq(guard.Picture.Image, AssetIds.seg_1)
	t.eq(said(w, "BuyDog"), "ADOTAR  $2.5K")
	t.eq(said(w, "BuyGuard"), "CONTRATAR  $8K")
	t.eq(w.find("BuyDog"):GetAttribute("State"), "gray", "sem dinheiro: cinza")
	t.check(not dog.Next.Visible and not dog.Coming.Visible and not dog.Rename.Visible, "nem próximo, nem nome para trocar")
	t.check(not w.find("Out").Visible, "nem placar")
	w.press(w.find("BuyDog"))
	w.run(0.2)
	t.eq(#w.calls, 0, "sem dinheiro não pede nada ao servidor")
	t.check(w.toasts[1] ~= nil and w.toasts[1].kind == "bad", "e avisa")

	---------------------------------------------------------------- com dinheiro: adota, e o painel sai da frente da caixa
	w.Panel.Update({ Wallet = 9000, Parts = 0 })
	t.eq(w.find("BuyDog"):GetAttribute("State"), "green")
	w.run(1)
	w.press(w.find("BuyDog"))
	w.run(1)
	t.eq(#w.calls, 1)
	t.check(w.calls[1][1] == "Buy" and w.calls[1][2] == "Dog", "pediu o cachorro")
	t.check(w.find("GuardPanel") == nil, "fechou")

	---------------------------------------------------------------- o segurança: o painel continua aberto e mostra quem chegou
	w.Panel.Open({ Wallet = 9000, Parts = 0, Guards = { Dog = 1 } })
	w.run(1)
	w.press(w.find("BuyGuard"))
	w.run(0.3)
	t.check(w.calls[2][2] == "Guard" and w.find("GuardPanel") ~= nil, "contratou")
	w.Panel.Update({ Wallet = 1000, Parts = 0, Guards = { Dog = 1, Guard = 1, Out = 4 } })
	w.run(0.3)
	dog, guard = w.find("Dog"), w.find("Guard")
	t.eq(said(w, "BuyGuard"), "TROCAR  $80K")
	do -- dentro do salão o painel sai da frente: o segurança novo está entrando pela porta
		local v = new()
		v.answer = function() return true end
		v.services.Players.LocalPlayer:SetAttribute("HomeIn", 1)
		v.Panel.Open({ Wallet = 9000, Parts = 0, Guards = { Dog = 1 } })
		v.press(v.find("BuyGuard"))
		v.run(1)
		t.check(v.find("GuardPanel") == nil, "contratou no salão: o painel fecha para ver ele chegar")
	end
	t.eq(said(w, "Coming", guard), "DEPOIS: DONA NEIDE")
	t.check(guard.Next.Visible and guard.Next.Shape.Image == AssetIds.seg_2 and guard.Next.Shape.ImageColor3 ~= roblox.Color3.new(1, 1, 1), "o vulto da próxima")
	t.eq(said(w, "Out"), "LADRÕES POSTOS PARA CORRER: 4")
	t.check(w.find("Out").Visible and dog.Rename.Visible, "o placar e o nome aparecem")

	---------------------------------------------------------------- o nome do cachorro
	w.press(dog.Rename)
	t.check(w.find("Names").Visible and not dog.Visible and not guard.Visible, "a lista no lugar dos cartões")
	w.press(w.find("Name2"))
	w.run(0.2)
	t.check(w.calls[3][1] == "HomeGuards" and w.calls[3][2] == "Name" and w.calls[3][3] == 2, "pediu o nome")
	t.check(not w.find("Names").Visible and dog.Visible, "voltou aos cartões")
	t.eq(said(w, "Who", dog), string.upper(C.Names[2]))
	w.answer = function() return false end
	w.press(dog.Rename)
	w.press(w.find("Name5"))
	w.run(0.2)
	t.check(w.find("Names").Visible and w.toasts[#w.toasts].kind == "bad", "o servidor disse não: fica na lista")
	w.press(w.find("Name2")) -- o de agora: só volta
	t.check(dog.Visible and #w.calls == 4, "o mesmo nome não pede nada")
	w.answer = function() return true end
	w.press(dog.Rename)
	w.press(w.find("Name0"))
	w.run(0.2)
	t.eq(said(w, "Who", dog), "CARAMELO", "o de sempre")

	---------------------------------------------------------------- os visuais raros: a galeria no lugar dos cartões
	w = new()
	w.answer = function() return true end
	w.Panel.Open({ Wallet = 100, Parts = 0, Looks = { Cookies = 9, Own = {}, On = "" } })
	w.press(w.find("OpenLooks"))
	w.run(0.3)
	t.check(w.find("Looks").Visible and not w.find("Dog").Visible and not w.find("OpenLooks").Visible, "a galeria no lugar dos cartões")
	t.eq(said(w, "Cookies"), "9")
	w.press(w.find("Pick1"))
	w.run(0.2)
	t.check(#w.calls == 0 and w.toasts[1].kind == "bad", "sem cachorro, avisa e não gasta biscoito")
	w.Panel.Update({ Wallet = 100, Parts = 0, Guards = { Dog = 2 }, Looks = { Cookies = 9, Own = {}, On = "" } })
	t.check(w.find("Look0").Picture.Image == AssetIds.cao_2 and w.find("Look5").Picture.Image == AssetIds.fera_5, "o de sempre é o do nível")
	t.check(said(w, "Pick0") == "USANDO" and said(w, "Pick1") == "3" and w.find("Pick1").Coin.Visible and not w.find("Pick0").Coin.Visible, "preço em biscoitos")
	t.check(w.find("Pick2"):GetAttribute("State") == "green" and w.find("Pick3"):GetAttribute("State") == "gray", "dá para o de 8, não para o de 15")
	w.press(w.find("Pick3"))
	w.press(w.find("Pick0"))
	w.run(0.2)
	t.eq(#w.calls, 0, "faltam biscoitos, ou já está usando: nada vai ao servidor")
	w.press(w.find("Pick1"))
	w.run(0.2)
	t.check(#w.calls == 1 and w.calls[1][1] == "HomeGuards" and w.calls[1][2] == "Look" and w.calls[1][3] == "Cristal", "pediu o primeiro")
	t.check(said(w, "Pick1") == "USANDO" and said(w, "Pick0") == "USAR" and said(w, "Cookies") == "6", "vestiu, pagou 3")
	w.press(w.find("Pick0"))
	w.run(0.2)
	t.check(w.calls[2][3] == "" and said(w, "Pick1") == "USAR" and said(w, "Cookies") == "6", "voltar é de graça")
	w.answer = function() return false, "LOOK_SHORT" end
	w.press(w.find("Pick1"))
	w.run(0.2)
	t.check(said(w, "Pick1") == "USAR" and w.toasts[#w.toasts].kind == "bad", "o servidor disse não: nada muda")
	-- com o servidor demorando, dois toques são um pedido só (o segundo viraria um "não deu" à toa)
	w.answer = function()
		table.insert(w.later, { w.now + 0.4, coroutine.running() })
		coroutine.yield()
		return true
	end
	local asked, said_ = #w.calls, #w.toasts
	w.press(w.find("Pick1"))
	w.press(w.find("Pick1"))
	w.run(1)
	t.check(#w.calls == asked + 1 and #w.toasts == said_ and said(w, "Pick1") == "USANDO", `dois toques, um pedido ({#w.calls - asked}, {#w.toasts - said_})`)
	w.press(w.find("Back", w.find("Looks")))
	w.run(0.2)
	t.check(w.find("Dog").Visible and not w.find("Looks").Visible and w.find("Dog").Picture.Image == AssetIds.fera_1, "de volta aos cartões, com a cara nova")
	local filming = false
	w.Panel.Stage = function() return filming end
	w.Panel.Open({ Wallet = 100, Parts = 0, Guards = { Dog = 2 }, Looks = { Cookies = 9, Own = { Cristal = true }, On = "" } }, "Looks")
	w.run(0.2)
	t.check(w.find("Looks").Visible, "aberta direto na galeria")
	filming = true
	w.press(w.find("Pick1"))
	w.run(1)
	t.check(w.find("GuardPanel") == nil, "dá para filmar: o painel sai da frente da transformação")
	-- fechou o painel com o pedido no ar e abriu de novo: a resposta que chega depois não procura o cartão que já não existe
	filming = false
	local mine = { Wallet = 100, Parts = 0, Guards = { Dog = 2 }, Looks = { Cookies = 9, Own = { Cristal = true }, On = "" } }
	w.Panel.Open(mine, "Looks")
	w.press(w.find("Pick1"))
	w.run(0.1)
	w.client("PanelKit").CloseCurrent()
	w.run(0.1)
	w.Panel.Open(mine, "Looks")
	w.run(1)
	t.eq(#w.warns, 0, "pedido no ar: " .. tostring(w.warns[1]))
	-- recusado com o celular deitado, virado e recusado de novo: o cartão treme no lugar dele
	w = Telas(t.readFile, { lang = "pt", motion = true, pictures = { "fera_1", "fera_2", "fera_3", "fera_4", "fera_5", "biscoito_ouro" } })
	w.Panel = w.client("GuardPanel")
	w.view = roblox.Vector2.new(750, 381)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.Panel.Open({ Wallet = 100, Parts = 0, Guards = { Dog = 2 }, Looks = { Cookies = 5, Own = {}, On = "" } }, "Looks")
	w.run(0.5)
	w.press(w.find("Pick5"))
	w.run(0.6)
	w.view = roblox.Vector2.new(390, 844)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.run(0.6)
	local home = w.find("Look5").Position
	w.press(w.find("Pick5"))
	w.run(0.6)
	t.check(w.find("Look5").Position == home and #w.toasts == 2, `o cartão recusado foi para {w.find("Look5").Position}, e o lugar é {home}`)
	t.eq(#w.warns, 0, tostring(w.warns[1]))
	for _, lang in { "pt", "en" } do -- tudo dentro, em toda tela
		w = new(lang)
		w.Panel.Open({ Wallet = 100, Parts = 0, Guards = { Dog = 5, Out = 3 }, Looks = { Cookies = 86, Own = { Cristal = true }, On = "Cristal" } }, "Looks")
		for _, size in { { 1280, 720 }, { 750, 381 }, { 390, 844 } } do
			w.view = roblox.Vector2.new(size[1], size[2])
			w.services.Workspace.CurrentCamera.ViewportSize = w.view
			w.Panel.Update({ Wallet = 100, Parts = 0, Guards = { Dog = 5, Out = 3 }, Looks = { Cookies = 86, Own = { Cristal = true }, On = "Cristal" } })
			for i = 0, #C.Dog.Looks do
				local card = w.find("Look" .. i)
				t.check(card.Position.X.Offset >= 0 and card.Position.Y.Offset >= L.Bar and card.Size.X.Offset >= 150 and card.Size.Y.Offset >= 120, `{lang} {size[1]}: cartão {i}`)
				local foot = card.Picture.Position.Y.Offset + card.Picture.Size.Y.Offset -- o bicho é grande e desce por trás do nome; o nome fica na frente
				t.check(card.Picture.Size.Y.Offset >= 100 and foot <= card.Size.Y.Offset - L.LookButton - 8, `{lang} {size[1]}: a figura {i} grande e sem entrar no botão`)
				t.check(card.Who.ZIndex > card.Picture.ZIndex and card.Picture.Size.X.Offset < card.Size.X.Offset, `{lang} {size[1]}: o nome {i} na frente da figura`)
			end
		end
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	---------------------------------------------------------------- todos os níveis, em pé e deitado, nos dois idiomas; no fim, MÁX
	for _, lang in { "pt", "en" } do
		w = new(lang)
		w.Panel.Open({ Wallet = 1e9, Parts = 0 })
		for level = 1, 5 do
			for _, size in { { 1280, 720 }, { 750, 381 }, { 390, 844 } } do
				w.view = roblox.Vector2.new(size[1], size[2])
				w.services.Workspace.CurrentCamera.ViewportSize = w.view
				w.Panel.Update({ Wallet = 1e9, Parts = 0, Guards = { Dog = level, Guard = level, Name = level, Out = 10 ^ level } })
				for i, kind in { "Dog", "Guard" } do
					local card = w.find(kind)
					local wide, high = card.Size.X.Offset, card.Size.Y.Offset
					for _, one in card:GetChildren() do
						if one:IsA("GuiObject") and one.Visible and one.Name ~= "Glow" and string.sub(one.Name, 1, 4) ~= "Skin" then
							local x = one.Position.X.Scale * wide + one.Position.X.Offset - one.AnchorPoint.X * one.Size.X.Offset
							local y = one.Position.Y.Scale * high + one.Position.Y.Offset - one.AnchorPoint.Y * one.Size.Y.Offset
							t.check(x >= -0.5 and y >= -0.5 and x + one.Size.X.Offset <= wide + 0.5 and y + one.Size.Y.Offset <= high + 0.5, `{lang} {size[1]} nível {level}: {kind}.{one.Name} dentro do cartão`)
						end
					end
					t.check(said(w, "Who", card) ~= "" and string.find(said(w, "Say", card), "_") == nil, "nome e frase")
					local last = level == 5
					t.eq(w.find("Buy" .. kind):GetAttribute("State"), if last then "gray" else "green")
					t.eq(card.Next.Visible, not last)
					t.check(i > 0)
				end
			end
		end
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end
	-- a base: o botão GUARDAS no cartão do cercado abre este painel
	w = new()
	w.player:SetAttribute("HomeIn", 1)
	w.client("BasePanel").Open({ PlotIndex = 1, Wallet = 9000, Parts = 0, House = 1, Fence = 1, Farm = 1, Stamina = 1, Vault = 0, VaultCap = 100 })
	w.press(w.find("Guards"))
	w.run(0.3)
	t.check(w.find("GuardPanel") ~= nil and w.find("BasePanel") == nil, "do cercado para os guardas")
	t.eq(#w.warns, 0, tostring(w.warns[1]))
end
