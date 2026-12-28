--[[
	Os veículos da corrida na tela (StarterPlayerScripts/RidePanel, RidePic, EscapeBar e o recado do RideScene, de verdade, em tools/preview/telas):
	a garagem mostra o que abriu, o próximo e o que falta, pede a troca ao servidor e sai da frente quando ele sobe; o botão do skate vira o do veículo
	escolhido; e o recado das taças leva à garagem. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/RideRules")
	local ORDER = Config.Rides.Order
	local PICTURES = { "skate", "veic_taca", "medalha_1", "medalha_2", "medalha_3", "corrida" }
	for _, id in ORDER do
		table.insert(PICTURES, "veic_" .. string.lower(id))
		table.insert(PICTURES, "veic_" .. string.lower(id) .. "_sombra")
	end

	local function new(lang: string?, bare: boolean?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = if bare then { "skate" } else PICTURES })
		w.models = {}
		w.fakes.RideModel = { Puppet = function(id)
			table.insert(w.models, id)
			return { Middle = roblox.Vector3.new(0, 2, 0), Size = roblox.Vector3.new(4, 4, 7), Place = function() end }
		end }
		w.fakes.FX = { Sound = function(name) table.insert(w.sounds, name) end }
		w.fakes.Cutscenes = { Busy = function() return false end, Film = function() return false end }
		w.fakes.BodyAnim, w.fakes.SceneKit = { Play = function() end }, { Low = function() return false end }
		w.body = w.make("Model")
		w.player.Character = w.body
		w.screen = w.make("ScreenGui", w.panels.Parent)
		w.Hud = w.client("Hud")
		w.Hud.Mount(w.screen)
		return w
	end
	local function state(cups: number, using: string, skate: boolean, seen: { string }?): any
		local save = Rules.Clean({ Cups = cups, Using = using })
		for _, id in seen or {} do
			save.Seen[id] = true
		end
		return { Rides = Rules.State(save, skate), Escape = { Smoke = 0, Banana = 0, Skate = skate } }
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function card(w: any, id: string): any
		return w.find(id, w.find("RidePanel"))
	end
	local function foot(w: any, id: string): string
		return w.find("Text", card(w, id).Foot).Text
	end
	local function calls(w: any, what: string): number
		local n = 0
		for _, call in w.calls do
			n += if call[1] == "Rides" and call[2] == what then 1 else 0
		end
		return n
	end

	---------------------------------------------------------------- a garagem: o que cada cartão diz
	local w = new()
	local P = w.client("RidePanel")
	P.Open()
	t.check(w.find("RidePanel") == nil, "sem o State ainda, não abre")
	t.eq(#w.toasts, 1, "só avisa que está carregando")
	P.Start(state(5, "Patinete", false, { "Bicicleta" }))
	P.Open()
	w.run(1)
	t.check(P.IsOpen(), "abriu")
	for _, id in ORDER do
		t.check(card(w, id) ~= nil, "o cartão de " .. id)
		t.eq(w.find("Name", card(w, id)).Text, w.shared("Locale").T("RIDE_" .. id), "o nome de " .. id)
	end
	t.eq(foot(w, "Bicicleta"), "USAR")
	t.eq(foot(w, "Patinete"), "USANDO")
	t.eq(card(w, "Patinete").Ring.Visible, true, "o aro é de quem está em uso")
	t.eq(card(w, "Bicicleta").Ring.Visible, false)
	t.eq(foot(w, "Rolima"), "5/7", "o próximo diz quanto já tem")
	t.eq(foot(w, "Hoverboard"), "12", "os outros, quantas taças pedem")
	t.eq(foot(w, "Capivara"), "30")
	t.eq(foot(w, "Skate"), "NO FERRO-VELHO", "o skate se compra lá")
	local shade = w.shared("AssetIds").veic_capivara_sombra
	t.eq(card(w, "Capivara").Pic.Image.Image, shade, "o sonho é só uma sombra")
	t.eq(card(w, "Rolima").Pic.Image.Image, w.shared("AssetIds").veic_rolima, "o próximo já aparece")
	t.eq(w.find("Left", w.find("Top", w.find("RidePanel"))).Text, "Faltam 2 taças para o rolimã")
	t.eq(#w.models, 0, "com a figurinha, nenhum modelo na tela")
	for _, id in { "Patinete", "Rolima", "Carrinho" } do -- o desenho destes vai até 3% do pé da figura: o nome não pode tapar as rodas
		local pic, name = card(w, id).Pic, w.find("Name", card(w, id))
		local wheels = pic.Position.Y.Offset + pic.Size.Y.Offset * 0.47
		local top = card(w, id).Size.Y.Offset + name.Position.Y.Offset - name.Size.Y.Offset
		t.check(wheels <= top + 3, id .. ": as rodas atrás do nome (" .. wheels .. " > " .. top .. ")")
	end

	---------------------------------------------------------------- novidade: marca até fechar, e o servidor fica sabendo
	local function marked(id: string): boolean
		for _, one in card(w, id):GetDescendants() do
			if one:IsA("TextLabel") and one.Text == "NOVO!" then
				local at = one
				while at ~= card(w, id) do
					if at.Visible == false then
						return false
					end
					at = at.Parent
				end
				return true
			end
		end
		return false
	end
	t.eq(marked("Patinete"), true, "o patinete é novo")
	t.eq(marked("Bicicleta"), false, "a bicicleta já foi vista")
	t.eq(calls(w, "Seen"), 1, "viu: avisa uma vez")
	P.Update(state(5, "Patinete", false, { "Bicicleta", "Patinete" }))
	t.eq(marked("Patinete"), true, "a resposta do servidor não apaga o NOVO na cara da pessoa")

	---------------------------------------------------------------- o toque: fechado não chega ao servidor; aberto pede, e a janela sai quando ele sobe
	w.toasts = {}
	w.press(card(w, "Hoverboard"))
	w.press(card(w, "Skate"))
	t.eq(calls(w, "Use"), 0, "o que não abriu nem vai ao servidor")
	t.eq(#w.toasts, 2, "mas explica")
	w.answer = function(_, action)
		return action ~= "Use", "RIDE_WAIT"
	end
	w.press(card(w, "Bicicleta"))
	w.run(0.2)
	t.eq(calls(w, "Use"), 1)
	t.eq(#w.toasts, 3, "a recusa do servidor vira recado")
	t.check(P.IsOpen(), "e a janela fica")
	w.answer = function()
		return true
	end
	w.press(card(w, "Bicicleta"))
	w.run(0.7)
	t.check(P.IsOpen(), "escolheu mas não subiu (dentro de uma loja, por exemplo): a janela fica")
	w.answer = function(_, _, id)
		w.body:SetAttribute("Ride", id)
		return true
	end
	w.press(card(w, "Bicicleta"))
	w.run(1)
	t.check(not P.IsOpen(), "subiu: a janela sai da frente")
	t.eq(w.find("RidePanel"), nil)
	P.Open()
	w.run(0.5)
	t.eq(marked("Patinete"), false, "na segunda vez ele não é mais novo")
	P.Close()
	w.run(1)
	clean(w, "a garagem")

	---------------------------------------------------------------- tudo aberto, em inglês, e a bolinha do MENU
	w = new("en")
	local bell = {}
	w.Hud.Count = function(name, n)
		table.insert(bell, name .. n)
	end
	P = w.client("RidePanel")
	P.Update(state(3, "Bicicleta", true))
	t.eq(bell[1], "Garage2", "dois novos na bolinha")
	P.Update(state(31, "Capivara", true, ORDER))
	t.eq(bell[2], "Garage0")
	P.Open()
	w.run(1)
	for _, id in ORDER do
		t.eq(foot(w, id), if id == "Capivara" then "IN USE" else "USE")
		t.eq(card(w, id).Pic.Image.Image, w.shared("AssetIds")["veic_" .. string.lower(id)], "nenhuma sombra: " .. id)
	end
	t.eq(foot(w, "Skate"), "USE")
	t.eq(calls(w, "Seen"), 0, "nada novo: não incomoda o servidor")
	clean(w, "tudo aberto")

	---------------------------------------------------------------- sem as figurinhas (antes do envio), o próprio modelo aparece
	w = new(nil, true)
	local ids = w.shared("AssetIds") -- (com a versão no ar elas têm número: aqui o jogo fica sem elas, como quando uma não carrega)
	for key in table.clone(ids) do
		if string.sub(key, 1, 5) == "veic_" then
			ids[key] = nil
		end
	end
	P = w.client("RidePanel")
	P.Update(state(1, "Bicicleta", false))
	P.Open()
	w.run(1)
	t.eq(#w.models, #ORDER, "um modelo por veículo")
	t.eq(foot(w, "Patinete"), "1/3 taças", "sem o desenho da taça, a palavra")
	t.eq(foot(w, "Capivara"), "30 taças")
	clean(w, "sem figurinhas")

	---------------------------------------------------------------- o botão do skate é o do veículo
	w = new()
	local bar = w.client("EscapeBar")
	bar.Start(w.screen)
	local slot = w.find("Skate", w.find("EscapeBar", w.screen))
	bar.Update(state(0, "", false))
	t.eq(slot.Visible, false, "sem skate e sem veículo, sem botão")
	bar.Update(state(3, "Patinete", false))
	t.eq(slot.Visible, true, "abriu um veículo: o botão aparece")
	t.eq(slot.Icon.Visible, false)
	t.eq(slot.Pic.Visible, true, "com o retrato dele")
	t.eq(slot.Pic.Image.Image, w.shared("AssetIds").veic_patinete)
	t.eq(slot.Pic.Image.ImageTransparency, 0, "aceso")
	w.body:SetAttribute("Carrying", 1)
	t.check(slot.Pic.Image.ImageTransparency > 0, "com o malote ele apaga")
	bar.Update(state(3, "Patinete", true))
	t.eq(slot.Pic.Visible, false, "tem skate: com o malote o botão volta a ser dele")
	t.eq(slot.Icon.Visible, true)
	t.eq(slot.Icon.ImageTransparency, 0, "e aceso")
	w.body:SetAttribute("Carrying", nil)
	t.eq(slot.Pic.Visible, true, "largou o malote: o veículo volta")
	bar.Update(state(3, "Bicicleta", true))
	t.eq(slot.Pic.Image.Image, w.shared("AssetIds").veic_bicicleta, "trocou na garagem, troca aqui")
	bar.Update(state(3, "Skate", true))
	t.eq(slot.Icon.Visible, true, "escolheu o skate")
	t.eq(slot.Pic.Visible, false)
	w.press(slot)
	t.eq(w.calls[#w.calls][1] .. "/" .. w.calls[#w.calls][2], "Escape/Skate", "a tecla é a mesma")
	clean(w, "o botão")

	---------------------------------------------------------------- o recado das taças
	w = new()
	local host, order = w.make("Frame", w.screen), 0
	local scene = w.client("RideScene")
	P = w.client("RidePanel")
	P.Update(state(5, "Patinete", false, { "Bicicleta", "Patinete" }))
	coroutine.wrap(scene.Start)({ Host = host, Order = function()
		order += 1
		return order
	end })
	scene.On("RideOpen", { Got = 3, Cups = 5, Next = "Rolima", Left = 2, UserId = 1 })
	w.run(1)
	local call = w.find("RideCall", host)
	t.check(call ~= nil, "o recado aparece")
	t.eq(call.Title.Text, "+3 TAÇAS")
	t.eq(call.Left.Text, "Faltam 2 taças para o rolimã")
	t.eq(call.Pic.Image.Image, w.shared("AssetIds").veic_rolima_sombra, "o próximo, ainda em sombra")
	t.check(table.find(w.sounds, "VeicTaca") ~= nil, "com o som da taça")
	w.press(call)
	w.run(1)
	t.check(P.IsOpen(), "o toque leva à garagem")
	t.eq(w.find("RideCall", host), nil, "e o recado sai")
	P.Close()
	w.run(1)
	scene.On("RideOpen", { Id = "Capivara", Got = 3, Cups = 32, Left = 0, UserId = 1, Watch = true })
	w.run(1)
	call = w.find("RideCall", host)
	t.eq(call.Title.Text, w.shared("Locale").T("RIDE_Capivara"), "abriu o último: o nome dele")
	t.eq(call.Left.Text, w.shared("Locale").T("RIDE_FULL"))
	t.eq(call:FindFirstChild("Also"), nil, "abriu um só: sem a plaquinha do outro")
	local low = call.Size.Y.Offset
	scene.On("RideOpen", { Id = "Bicicleta", Got = 1, Cups = 1, Next = "Patinete", Left = 2, UserId = 2 })
	w.run(Config.FX.Rides.Scene.Card + 1)
	t.eq(w.find("RideCall", host), nil, "o cartão some sozinho, e o dos outros não vem")
	-- a primeira corrida da vida, em primeiro lugar, sem a cena ("menos movimento", longe do pódio): o cartão é da bicicleta e conta do patinete
	scene.On("RideOpen", { Id = "Bicicleta", Also = { "Patinete", "Foguete" }, Got = 3, Cups = 3, Next = "Rolima", Left = 4, UserId = 1 })
	w.run(1)
	call = w.find("RideCall", host)
	t.eq(call.Title.Text, w.shared("Locale").T("RIDE_Bicicleta"))
	t.eq(call.Also.Title.Text, "E também: o patinete", "o que não existe não entra na conta")
	t.eq(call.Also.Pic.Image.Image, w.shared("AssetIds").veic_patinete, "com o retrato dele")
	t.eq(call.Left.Text, "Faltam 4 taças para o rolimã", "e o próximo continua à vista")
	t.check(call.Size.Y.Offset > low, "o cartão cresce para caber")
	t.check(call.Also.Position.Y.Offset - call.Also.Size.Y.Offset / 2 >= call.Left.Position.Y.Offset + call.Left.Size.Y.Offset - 3, "a plaquinha não cobre o que falta")
	t.check(call.Also.Position.Y.Offset + call.Also.Size.Y.Offset / 2 <= call.Size.Y.Offset, "nem sai do cartão")
	-- o letreiro da cena: o nome de um, e a plaquinha do outro dentro da faixa preta de baixo
	local board, more = scene.Sign(w.screen, "Bicicleta", { "Patinete" })
	t.eq(board.Who.Text, w.shared("Locale").T("RIDE_Bicicleta"))
	t.eq(more.Title.Text, "E também: o patinete"); t.eq(more.Pic.Image.Image, w.shared("AssetIds").veic_patinete)
	t.eq(more.Visible, false, "ela entra depois do nome")
	t.check(more.Position.Y.Scale > 1 - Config.Cutscenes.BarFrac and more.Position.Y.Scale < 1, "na faixa preta: não tapa a cena")
	board, more = scene.Sign(w.screen, "Hoverboard", {})
	t.eq(board.Who.Text, w.shared("Locale").T("RIDE_Hoverboard")); t.eq(more, nil, "abriu um só")
	clean(w, "o recado")

	---------------------------------------------------------------- desligados no Config: o MENU põe o ladrilho de quem tem Open, e uma garagem vazia não pode aparecer lá
	w = new()
	w.shared("Config").Rides.On = false
	t.eq(w.client("RidePanel").Open, nil, "sem veículos, sem ladrilho GARAGEM")
	w.shared("Config").Rides.On = true
	w = new()
	t.eq(type(w.client("RidePanel").Open), "function", "ligados, ele volta")
	clean(w, "desligados")
end
