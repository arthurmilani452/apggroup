--[[
	A janela DISPUTA na tela (StarterPlayerScripts/DisputePanel, de verdade, em tools/preview/telas): quem está na frente em cada cartão, o meu lugar, quanto
	falta e o caminho; o botão da coroa liga a rota até ela, e a rota acompanha a coroa. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")

	local function row(id: number, name: string, farm: number, level: number, neighbor: boolean?): any
		return { Id = id, Name = name, Plot = id, Farm = farm, Income = Formulas.FarmIncome(farm), Level = level, Neighbor = neighbor }
	end
	local ME = 1 -- o jogador do telas
	local ROWS = { row(ME, "Bia_Relampago", 3, 2), row(2, "Tio_Pombo", 6, 9), row(3, "Dona_Gata", 4, 5, true) }

	local function new(spec: any?): any
		local w = Telas(t.readFile, { lang = (spec and spec.lang) or "pt", pictures = { "farm", "dis_coroa", "dis_tenis", "mi_disputa", "medalha_1", "cara_3" } })
		w.view = (spec and spec.view) or roblox.Vector2.new(1280, 720)
		local inner = w.services.ReplicatedStorage
		w.dispute = if spec and spec.none then nil else w.make("Folder")
		local function ask(_, key: string)
			return if key == "Dispute" then w.dispute else inner:FindFirstChild(key)
		end
		w.services.ReplicatedStorage = setmetatable({ WaitForChild = ask, FindFirstChild = ask }, { __index = ask })
		w.services.HttpService = { JSONDecode = function(_, text) return serde.decode("json", text) end }
		w.others, w.now = {}, 1e6
		w.services.Players.GetPlayerByUserId = function(_, id) return w.others[id] end
		w.marks, w.route = {}, nil
		w.fakes.RouteGuide = {
			Playing = function() return w.playing ~= false end, Marked = function() return w.route end, Fly = function() end, Icon = function() return "dis_coroa" end,
			Mark = function(goal) w.route = goal; table.insert(w.marks, goal or "nil") end,
		}
		function w.set(values: any)
			for key, value in values do
				if key ~= "CrownAt" then
					w.dispute:SetAttribute(key, if key == "Rows" then serde.encode("json", value) else value)
				end
			end
			if values.CrownAt then -- por último, como o servidor
				w.dispute:SetAttribute("CrownAt", values.CrownAt)
			end
		end
		if w.dispute then
			w.set({ Rows = ROWS, Crown = 2, CrownUser = 2, CrownName = "Tio_Pombo", CrownRest = 0, CrownGold = 0, Shoe = 2, ShoeUser = 2, CrownAt = w.now - 12 * 60, ShoeAt = 1 })
		end
		w.P = w.client("DisputePanel")
		return w
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end
	local function card(w: any, id: string): any
		return w.find(id, w.find("DisputePanel"))
	end
	local function text(w: any, id: string, name: string): string
		local label = w.find(name, card(w, id))
		if not label or label.Visible == false then
			return "-"
		end
		return if label.Text ~= nil and label.Text ~= "" then label.Text else "-"
	end
	local function says(w: any, id: string): string
		return table.concat({ text(w, id, "Name"), text(w, id, "Value"), text(w, id, "Head"), text(w, id, "Count"), text(w, id, "Line"), text(w, id, "Tip") }, " | ")
	end
	local function face(w: any, id: string): string?
		local photo = w.find("Photo", card(w, id))
		return photo and string.match(photo.Image, "id=(%-?%d+)")
	end
	local function visible(thing: any): boolean
		while thing and thing.Name ~= "DisputePanel" do
			if thing.Visible == false then
				return false
			end
			thing = thing.Parent
		end
		return thing ~= nil
	end

	---------------------------------------------------------------- com gente na frente
	local w = new()
	w.P.Open()
	w.run(1)
	clean(w, "abrir")
	t.eq(says(w, "Farm"), "Tio_Pombo | $" .. Formulas.FarmIncome(6) .. "/s | VOCÊ: 3º DE 3 | $" .. Formulas.FarmIncome(3) .. "/s | Faltam $" .. (Formulas.FarmIncome(4) - Formulas.FarmIncome(3)) .. "/s para alcançar Dona_Gata. | Suba até o nível 5!", "a máquina")
	t.eq(says(w, "Speed"), "Tio_Pombo | 98 km/h | VOCÊ: 3º DE 3 | 84 km/h | Faltam 6 km/h para alcançar Dona_Gata. | Suba até o nível 6!", "a esteira")
	t.eq(says(w, "Crown"), "Tio_Pombo | há 12 min com ela | - | - | Roube o cofre de lá e entregue em casa: a coroa vem junto! | -", "a coroa")
	t.eq(tostring(face(w, "Crown")) .. tostring(face(w, "Farm")) .. tostring(face(w, "Speed")), "222", "as carinhas de quem está na frente")
	local go = w.find("Primary", card(w, "Crown"))
	t.check(visible(go), "o botão da coroa")
	t.eq(w.find("TextLabel", go) ~= nil or #go:GetChildren() > 0, true)

	-- o placar muda com a janela aberta
	w.set({ Rows = { row(ME, "Bia_Relampago", 7, 2), ROWS[2], ROWS[3] } })
	w.run(0.2)
	t.eq(says(w, "Farm"), "Bia_Relampago | $" .. Formulas.FarmIncome(7) .. "/s | VOCÊ ESTÁ EM 1º! | $" .. Formulas.FarmIncome(7) .. "/s | Tio_Pombo vem atrás: $" .. (Formulas.FarmIncome(7) - Formulas.FarmIncome(6)) .. "/s a menos. | -", "passei: na mesma hora")
	t.eq(face(w, "Farm"), "1", "agora a carinha é a minha")

	-- IR ATÉ LÁ: liga a rota e sai da frente
	w.press(go)
	w.run(0.5)
	t.eq(w.route, "Crown2", "a rota até a casa da coroa")
	t.check(not w.P.IsOpen(), "a janela sai da frente")
	-- a coroa voou para outra casa: a rota vai junto; e, quando ela chega na minha, se apaga
	w.set({ Crown = 3, CrownUser = 3, CrownName = "Dona_Gata", CrownAt = w.now })
	w.run(0.1)
	t.eq(w.route, "Crown3", "a rota acompanha a coroa")
	w.set({ Crown = 1, CrownUser = ME, CrownName = "Bia_Relampago", CrownAt = w.now + 0.5, CrownGold = w.now + 600, CrownRest = w.now + 120 })
	w.run(0.1)
	t.eq(w.route, nil, "é minha: não há mais aonde ir")
	-- a rota de outra coisa não é dela
	w.route = "Padaria"
	w.set({ Crown = 3, CrownUser = 3, CrownAt = w.now + 1 })
	t.eq(w.route, "Padaria", "a rota que a pessoa marcou fica")

	---------------------------------------------------------------- a coroa é minha
	w = new()
	w.set({ Crown = 1, CrownUser = ME, CrownName = "Bia_Relampago", CrownAt = w.now - 20, CrownGold = w.now + 605, CrownRest = w.now + 100 })
	w.P.Open()
	w.run(0.3)
	clean(w, "a minha coroa")
	t.eq(text(w, "Crown", "Head"), "A COROA É SUA!")
	t.eq(text(w, "Crown", "Value"), "acabou de chegar lá", "faz menos de um minuto")
	t.check(string.find(text(w, "Crown", "Count"), "NOTAS DE OURO: 10:0", 1, true) ~= nil, "quanto falta de notas de ouro: " .. text(w, "Crown", "Count"))
	t.eq(text(w, "Crown", "Tip"), "Quem roubar o seu cofre leva a coroa!")
	t.check(not visible(w.find("Primary", card(w, "Crown"))), "ninguém vai até a própria casa buscar a coroa")
	w.run(3)
	t.check(string.find(text(w, "Crown", "Count"), "10:0", 1, true) == nil or text(w, "Crown", "Count") ~= "NOTAS DE OURO: 10:05", "o relógio anda")
	w.set({ CrownGold = 0 })
	w.run(1.2)
	t.eq(text(w, "Crown", "Count"), "-", "acabaram as notas de ouro: a barra some")
	t.eq(text(w, "Crown", "Line"), "De hora em hora, a sua máquina solta notas de ouro.")

	---------------------------------------------------------------- acabou de pousar; é do meu bando; ainda sem dono
	w = new()
	w.set({ CrownRest = w.now + 80, CrownAt = w.now - 40 })
	w.P.Open()
	w.run(0.2)
	t.eq(text(w, "Crown", "Line"), "Acabou de pousar lá: dá para levar em 1:20.", "o descanso")
	w.run(81)
	t.eq(text(w, "Crown", "Line"), "Roube o cofre de lá e entregue em casa: a coroa vem junto!", "acabou o descanso")
	w.others[2] = { GetAttribute = function(_, key) return if key == "Gang" then "G1" else nil end }
	w.player:SetAttribute("Gang", "G1")
	w.set({ CrownAt = w.now })
	w.run(0.2)
	t.eq(text(w, "Crown", "Line"), "Está com o seu bando: aqui ninguém rouba ninguém!")
	t.check(not visible(w.find("Primary", card(w, "Crown"))), "sem rota para roubar o próprio bando")
	w.player:SetAttribute("Gang", nil)
	w.set({ Crown = 0, CrownUser = 0, CrownName = "", CrownAt = w.now })
	w.run(0.2)
	t.eq(says(w, "Crown"), "- | - | - | - | Ainda sem dono: vai para a casa da máquina que imprimir mais. | -")
	t.check(not visible(w.find("Primary", card(w, "Crown"))), "sem dono, sem rota")
	clean(w, "os casos da coroa")

	---------------------------------------------------------------- sozinho, ninguém treinou, sem casa, sem placar
	w = new()
	w.set({ Rows = { row(ME, "Bia_Relampago", 1, 0) }, Shoe = 0, ShoeUser = 0 })
	w.P.Open()
	w.run(0.2)
	t.eq(says(w, "Speed"), "- | - | NINGUÉM TREINOU! | - | Treine na esteira: o tênis de ouro vai para a sua casa! | -", "o convite")
	t.eq(text(w, "Farm", "Line"), "Por enquanto, só a sua casa está na disputa.")
	w.set({ Rows = { ROWS[2] } })
	w.run(0.2)
	t.eq(says(w, "Farm"), "Tio_Pombo | $" .. Formulas.FarmIncome(6) .. "/s | - | - | - | -", "sem a minha linha, só o placar")
	clean(w, "sozinho")
	w = new({ none = true })
	w.P.Open()
	t.check(not w.P.IsOpen(), "sem o placar do servidor, não abre")
	t.eq(#w.toasts, 1, "só avisa que está carregando")

	---------------------------------------------------------------- no tutorial não há rota; e a rota que já está ligada desliga
	w = new()
	w.playing = false
	w.P.Open()
	w.run(0.2)
	w.press(w.find("Primary", card(w, "Crown")))
	t.eq(w.route, nil)
	t.eq(#w.toasts, 1, "termine o tutorial primeiro")
	w.playing, w.route = true, "Crown2"
	w.press(w.find("Primary", card(w, "Crown")))
	t.eq(w.route, nil, "tocar de novo desliga")
	t.check(w.P.IsOpen(), "e a janela fica")
	w.P.Close()
	w.run(1)
	t.check(not w.P.IsOpen())
	w.P.Open()
	w.run(0.2)
	t.check(w.P.IsOpen(), "abre de novo")
	clean(w, "abrir de novo")

	---------------------------------------------------------------- a rota de verdade (RouteGuide e Wayfinder): o portão da casa onde ela está, com o nome
	w = new()
	w.fakes.RouteGuide = nil
	do
		local plots = w.make("Folder", w.workspace)
		plots.Name = "Plots"
		local at = plots
		for _, step in { { "Folder", "Plot2" }, { "Folder", "Anchors" }, { "Attachment", "Gate" } } do
			at = w.make(step[1], at)
			at.Name = step[2]
		end
		local Way, Guide = w.client("Wayfinder"), w.client("RouteGuide")
		t.eq(Way.Find("Crown2"), at, "o portão da casa 2")
		t.eq(Way.Find("Crown5"), nil, "casa que não está no mapa: sem seta, sem erro")
		t.eq(Guide.Name("Crown2"), "A coroa: Tio_Pombo", "o cartão da rota")
		t.eq(Guide.Icon("Crown2"), "dis_coroa", "e o desenho dele")
		clean(w, "a rota")
	end

	---------------------------------------------------------------- em cada tela: tudo dentro do cartão, nada em cima de nada, letra e botão no tamanho
	for _, view in { roblox.Vector2.new(1280, 720), roblox.Vector2.new(812, 375), roblox.Vector2.new(667, 375), roblox.Vector2.new(390, 844), roblox.Vector2.new(1920, 1080) } do
		for _, lang in { "pt", "en" } do
			local label = view.X .. "x" .. view.Y .. " " .. lang
			w = new({ view = view, lang = lang })
			w.set({ CrownRest = w.now + 80 })
			w.P.Open()
			w.run(0.5)
			clean(w, label)
			local scale = w.client("UIKit").currentScale()
			local boxes = {}
			for _, one in Config.DisputePanel.Cards do
				local c = card(w, one.Id)
				local x, y, cw, ch = c.Position.X.Offset, c.Position.Y.Offset, c.Size.X.Offset, c.Size.Y.Offset
				local rw, rh = c.Parent.Size.X.Offset, c.Parent.Size.Y.Offset
				t.check(x >= 0 and y >= 0 and x + cw <= rw + 0.5 and y + ch <= rh + 0.5, label .. ": o cartão " .. one.Id .. " cabe no miolo")
				for _, b in boxes do
					t.check(x >= b[1] + b[3] or y >= b[2] + b[4] or x + cw <= b[1], label .. ": os cartões não se encostam")
				end
				table.insert(boxes, { x, y, cw, ch })
				local lead, me = w.find("Lead", c), w.find("Me", c)
				t.check(lead.Position.Y.Offset + lead.Size.Y.Offset < me.Position.Y.Offset, label .. ": quem está na frente fica em cima do meu lugar")
				local below = me.Position.Y.Offset + me.Size.Y.Offset
				local button = w.find("Primary", c)
				if button then
					t.check(below < button.Position.Y.Offset, label .. ": o botão embaixo do texto")
					below = button.Position.Y.Offset + button.Size.Y.Offset
					t.check(button.Size.Y.Offset * scale >= 36 and button.Size.X.Offset * scale >= 100, label .. ": o botão é grande") -- a área de toque do kit completa os 44
				end
				t.check(below <= ch - 8, label .. ": o pé de " .. one.Id .. " cabe")
				for _, name in { "Name", "Value", "Head", "Line", "Tip" } do
					local thing = w.find(name, c)
					if thing and visible(thing) and thing.Text ~= "" then
						local lines = if name == "Line" or name == "Tip" then thing:GetAttribute("Lines") else 1
						t.check(thing.Size.Y.Offset * scale / lines >= 12, label .. ": letra de " .. one.Id .. "." .. name .. " com 12 px ou mais")
					end
				end
			end
		end
	end
end
