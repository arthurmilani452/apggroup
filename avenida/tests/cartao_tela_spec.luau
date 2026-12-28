--[[
	MEU CARTÃO na tela (StarterPlayerScripts/CardPanel de verdade, dentro da janela do celular, em tools/preview/telas): com as lojas de hoje, com as seis
	novas e só com as 12 portas do começo, em cada tamanho de tela, toda porta aparece inteira no tapete, o tapete acaba antes do botão do próximo prêmio e
	o cartão grande não encolhe a ponto de o nome nele ficar miúdo. E no botão do próximo prêmio, seja qual for a loja que falta, a letra dá para ler. O
	desenho em si é conferido por foto.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local NEW = { "PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio" }
	local NAME = 0.137 -- a letra do nome, de cada ponto de altura do cartão grande (medido na foto: 13,5 num de 99)

	-- a largura de cada letra da fonte dos títulos, em milésimos do tamanho dela, e a conta do TextScaled: a maior letra que cabe na caixa, quebrando a
	-- linha só entre as palavras
	local WIDE = { [" "] = 195 }
	for letter, wide in string.gmatch("0634 1388 2510 3529 4540 5532 6574 7507 8572 9556 :248 A627 B595 C516 D584 E480 F488 G627 H627 I297 J511 K615 L453 M792 N705 O639 P597 Q692 "
		.. "R607 S532 T544 U624 V614 W909 X589 Y608 Z488 Á627 Â627 Ã627 Ç516 É480 Ê480 Í297 Ú624 Õ639 Ó639 Ô639", "([^%s]-)(%d%d%d)%f[%s%z]") do
		WIDE[letter] = tonumber(wide)
	end
	local function wideOf(text: string, size: number): number
		local n = 0
		for _, code in utf8.codes(text) do
			n += WIDE[utf8.char(code)] or error("letra sem medida: " .. utf8.char(code) .. " em " .. text)
		end
		return n * size / 1000
	end
	local function letterOf(label: any): number
		local w, h = label.Size.X.Offset, label.Size.Y.Offset
		for size = 60, 8, -0.5 do
			local lines, fits = 0, true
			for _, part in string.split(label.Text, "\n") do
				local line = ""
				lines += 1
				for word in string.gmatch(part, "%S+") do
					local more = if line == "" then word else line .. " " .. word
					if wideOf(more, size) > w then
						lines, more = lines + 1, word
					end
					fits, line = fits and wideOf(word, size) <= w, more
				end
			end
			if fits and lines * size <= h then
				return size
			end
		end
		return 0
	end

	-- shops = "hoje" (o que o Config diz), "todas" (as seis novas abertas) ou "doze" (nenhuma nova); least = a menor bolinha, no lugar da do Config
	local function new(size: { number }, shops: string, least: number?, lang: string?): (any, any, any)
		local w = Telas(t.readFile, { lang = lang or "pt" })
		w.view = roblox.Vector2.new(size[1], size[2])
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.player:SetAttribute("LessMotion", true)
		local Config = w.shared("Config")
		if shops ~= "hoje" then
			for _, id in NEW do
				if shops == "todas" and not Config.SmallShops[id] then -- a que ainda não chegou
					Config.SmallShops[id] = { Zone = 6, Start = 1300, Side = 1, Hold = 7, Money = 60000, Reopen = 120, Weapon = "Estilingue", Drops = {} }
				end
				if Config.SmallShops[id] then
					Config.SmallShops[id].Enabled = shops == "todas"
					Config.Card.Doors[id] = Config.Card.Doors[id] or { 6.1, 4.8, 1.06, 0, 0.86 }
				end
			end
		end
		Config.Card.Panel.DotMin = least or Config.Card.Panel.DotMin
		local state = {
			Wallet = 184500, Income = 104, House = 2, Fence = 1, Farm = 6, Weapons = { Chinelo = 1 }, Tutorial = Config.Tutorial.Steps + 1, PlotIndex = 1,
			Mark = { Style = "Coxinha", Own = { Coxinha = true }, Have = {}, Zones = 0 },
			Missions = { Left = 20000, Kit = "open", List = { { Kind = "Caixas", Goal = 3, Have = 1, Money = 12500, Paid = false, Icon = "pastelaria" } } }, -- sem elas o mural não tem abas
		}
		-- as plaquinhas da rua ficam de fora: quem tem cada porta é o w.owners (ninguém), e a que falta é a primeira da lista
		w.owners = {}
		w.fakes.CardFX = { Owners = function() return w.owners end, King = function() return nil end, Target = function(ids) return ids[1] end }
		local Phone = w.client("PhonePanel")
		Phone.Update(state)
		w.client("RouteGuide").Update(state)
		Phone.Toggle("Card")
		w.run(0.5)
		return w, w.shared("CardRules"), state
	end

	-- as portas que saem do tapete, a menor bolinha (na tela), as pastilhas, e se o tapete acaba antes do botão
	local function look(w: any, Rules: any): (string, number, { any }, boolean)
		local mat, button = w.find("Mat"), w.find("Primary")
		local wide, tall = mat.Size.X.Offset, mat.Size.Y.Offset
		local hidden, small, seen, pills = {}, 1e9, {}, {}
		for _, door in Rules.Doors() do
			local dot = w.find(door.Id, mat)
			local pill = dot.Parent
			local half = dot.Size.Y.Offset / 2 + 2.5 -- com o contorno
			local x, y = pill.Position.X.Offset + dot.Position.X.Offset, pill.Position.Y.Offset + pill.Size.Y.Offset / 2
			if x - half < 0 or x + half > wide or y + half > tall then
				table.insert(hidden, door.Id)
			end
			small = math.min(small, dot.Size.X.Offset * w.client("UIKit").currentScale())
			if not seen[pill] then
				seen[pill] = true
				table.insert(pills, pill)
			end
		end
		return table.concat(hidden, " "), small, pills, mat.Position.Y.Offset + tall <= button.Position.Y.Offset
	end

	for _, shops in { "hoje", "todas", "doze" } do
		for _, size in { { 1280, 720 }, { 1920, 1080 }, { 812, 375 }, { 667, 375 }, { 375, 812 } } do
			local w, Rules = new(size, shops)
			local at = `{size[1]}x{size[2]}, {Rules.Total()} portas`
			if shops == "todas" then
				t.eq(Rules.Total(), 18, "as seis novas entraram na conta")
			elseif shops == "doze" then
				t.eq(Rules.Total(), 12, "sem as novas, as do começo")
			end
			local hidden, small, pills, before = look(w, Rules)
			t.eq(hidden, "", at .. ": portas que saem do tapete")
			t.check(before, at .. ": o tapete entra por baixo do botão")
			t.check(small >= 16, `{at}: bolinha de {small} na tela`)
			for i, a in pills do
				for j = i + 1, #pills do
					local b = pills[j]
					local apart = a.Position.X.Offset + a.Size.X.Offset <= b.Position.X.Offset or b.Position.X.Offset + b.Size.X.Offset <= a.Position.X.Offset
						or a.Position.Y.Offset + a.Size.Y.Offset <= b.Position.Y.Offset or b.Position.Y.Offset + b.Size.Y.Offset <= a.Position.Y.Offset
					t.check(apart, `{at}: {a.Name} por cima de {b.Name}`)
				end
			end
			local letter = w.find("Big").Size.Y.Offset * NAME * w.client("UIKit").currentScale()
			t.check(letter >= 12, string.format("%s: o nome no cartão grande com letra de %.1f", at, letter))
			t.eq(#w.warns, 0, at .. ": " .. tostring(w.warns[1]))
		end
	end

	-- se um dia nem a menor bolinha couber em duas fileiras, abre outra, e quem cede é o cartão grande: nada some atrás do botão
	local w, Rules = new({ 812, 375 }, "todas", 40)
	local hidden, _, pills, before = look(w, Rules)
	local rows = {}
	for _, pill in pills do
		rows[pill.Position.Y.Offset] = true
	end
	local n = 0
	for _ in rows do
		n += 1
	end
	t.eq(n, 3, "sem poder diminuir a bolinha, três fileiras")
	t.eq(hidden, "", "três fileiras: portas que saem do tapete")
	t.check(before, "três fileiras: o tapete entra por baixo do botão")

	-- o botão do próximo prêmio no celular: falta uma porta só, uma de cada vez
	for _, lang in { "pt", "en" } do
		local w, Rules, state = new({ 812, 375 }, "hoje", nil, lang)
		w.services.TextService.GetTextSize = function(_, text, size) return roblox.Vector2.new(math.ceil(wideOf(text, size)), size) end
		for id in w.shared("Config").Weapons do
			state.Weapons[id] = 1 -- encara qualquer zona
		end
		local scale, button = w.client("UIKit").currentScale(), w.find("Primary")
		local top, low, go = button:FindFirstChild("Text", true), button:FindFirstChild("Where", true), button:FindFirstChild("Go", true)
		local tiny, right = {}, button.Size.X.Offset + go.Position.X.Offset - go.Size.X.Offset / 2
		for _, zone in Rules.Zones() do
			for _, id in Rules.Zone(zone) do
				w.owners = {}
				for _, other in Rules.Zone(zone) do
					w.owners[other] = if other ~= id then { UserId = w.player.UserId, Name = "Bia", Style = "Coxinha" } else nil
				end
				w.client("PhonePanel").Update(state)
				for _, label in { top, low } do
					local size = letterOf(label) * scale
					if size < 12 then
						table.insert(tiny, string.format("%s (%.1f)", label.Text, size))
					end
					t.check(label.Position.X.Offset + label.Size.X.Offset <= right, `{lang}, {id}: "{label.Text}" vai até a seta`)
				end
				t.check(top.Position.Y.Offset + top.Size.Y.Offset <= low.Position.Y.Offset + 1, `{lang}, {id}: uma linha em cima da outra`)
				t.check(wideOf(string.gsub(top.Text, "\n", " "), 22) <= top.Size.X.Offset or string.find(top.Text, ":\n", 1, true) ~= nil, `{lang}, {id}: "{top.Text}" quebra no meio do nome`)
				t.check(low.Position.Y.Offset + low.Size.Y.Offset <= button.Size.Y.Offset - 10, `{lang}, {id}: a de baixo sai do botão`)
			end
		end
		t.eq(table.concat(tiny, ", "), "", lang .. ": letra menor que 12 no botão")
		t.eq(#w.warns, 0, lang .. ": " .. tostring(w.warns[1]))
	end
end
