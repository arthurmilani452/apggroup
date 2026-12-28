--[[
	MEU CARTÃO na tela (StarterPlayerScripts/CardPanel de verdade, dentro da janela do celular, em tools/preview/telas): com as lojas de hoje, com as seis
	novas e só com as 12 portas do começo, em cada tamanho de tela, toda porta aparece inteira no tapete, o tapete acaba antes do botão do próximo prêmio e
	o cartão grande não encolhe a ponto de o nome nele ficar miúdo. O desenho em si é conferido por foto.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local NEW = { "PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio" }
	local NAME = 0.137 -- a letra do nome, de cada ponto de altura do cartão grande (medido na foto: 13,5 num de 99)

	-- shops = "hoje" (o que o Config diz), "todas" (as seis novas abertas) ou "doze" (nenhuma nova); least = a menor bolinha, no lugar da do Config
	local function new(size: { number }, shops: string, least: number?): (any, any)
		local w = Telas(t.readFile, { lang = "pt" })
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
		-- as plaquinhas da rua ficam de fora: ninguém tem porta nenhuma, e a que falta é a primeira da zona
		w.fakes.CardFX = { Owners = function() return {} end, King = function() return nil end, Target = function(ids) return ids[1] end }
		local Phone = w.client("PhonePanel")
		Phone.Update(state)
		w.client("RouteGuide").Update(state)
		Phone.Toggle("Card")
		w.run(0.5)
		return w, w.shared("CardRules")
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
end
