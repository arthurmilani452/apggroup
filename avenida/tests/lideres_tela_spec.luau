--[[
	Os quatro painéis de líderes na tela (StarterPlayerScripts/RankingBoards de verdade, em tools/preview/telas), com um servidor de mentira escrevendo os
	atributos: o que cada um mostra, a linha VOCÊ, o número rolando, a troca de lugar e o quieto de longe ou com menos movimento. O desenho em si é
	conferido por foto (tools/preview/lideres.py).
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local NAMES = { "Board_Now", "Board_Thieves", "Board_Time", "Board_Gangs" }

	local function new(given: any?): any
		local x = given or {}
		local w = Telas(t.readFile, { lang = x.lang or "pt", motion = true })
		w.services.HttpService = { JSONDecode = function(_, text) return serde.decode("json", text) end }
		local map, folder, data = w.make("Model"), w.make("Folder"), w.make("Folder")
		map.Name, folder.Name, data.Name = "Map", "Ranking", "Ranking"
		map.Parent, folder.Parent = w.workspace, map
		local storage = w.services.ReplicatedStorage
		w.services.ReplicatedStorage = setmetatable({ WaitForChild = function(_, name) return if name == "Ranking" then data else storage:WaitForChild(name) end }, { __index = storage })
		w.services.Workspace.CurrentCamera.CFrame = roblox.CFrame.new(0, 10, x.away or 0)
		for _, name in NAMES do
			local board, screen, gui, status = w.make("Model"), w.make("Part"), w.make("SurfaceGui"), w.make("TextLabel")
			board.Name, screen.Name, gui.Name, status.Name = name, "Screen", "Gui", "Status"
			screen.CFrame = roblox.CFrame.new(0, 10, 20)
			board.Parent, screen.Parent, gui.Parent, status.Parent = folder, board, screen, gui
		end
		w.player.UserId = 5
		w.player:SetAttribute("LessMotion", x.still)
		w.player:SetAttribute("LowGfx", x.low)
		function w.send(name: string, value: any)
			data:SetAttribute(name, serde.encode("json", value))
		end
		w.data = data
		function w.at(name: string, path: string): any
			local at = folder:FindFirstChild(name).Screen.Gui
			for one in string.gmatch(path, "[^%.]+") do
				at = at:FindFirstChild(one)
			end
			return at
		end
		-- as fileiras que têm gente: "1 Ana $900 | ..."
		function w.lines(name: string): string
			local said = {}
			for place = 1, 10 do
				local slot = w.at(name, "Paper." .. (if place <= 3 then "Card" else "Row") .. place)
				if slot.PlayerName.Text ~= "" then
					table.insert(said, place .. " " .. slot.PlayerName.Text .. " " .. slot.Value.Text)
				end
			end
			return table.concat(said, " | ")
		end
		function w.you(name: string): string
			local foot = w.at(name, "Paper.You")
			return if foot.Visible then foot.Left.Text .. " / " .. foot.Right.Text else ""
		end
		w.client("GangBadge") -- já lido do disco: a leitura do Lune espera, e quem está montando os painéis é outra linha
		w.boards = w.client("RankingBoards")
		function w.start() -- numa linha só dela, como o ClientMain: monta um painel por quadro
			coroutine.resume(coroutine.create(w.boards.Start))
			w.run(0.25)
		end
		return w
	end
	local function list(values: { number }): { any }
		local out = {}
		for i, value in values do
			out[i] = { Id = i, Name = "P" .. i, Value = value }
		end
		return out
	end
	local function quiet(w: any)
		t.eq(table.concat(w.warns, " ; "), "", "sem erro nem aviso")
	end

	-- 1) antes da primeira leitura, vazio e cheio
	local w = new()
	w.start()
	quiet(w)
	for _, name in NAMES do
		local status = w.at(name, "Status")
		t.check(status.Visible and status.Text == "Carregando...", name .. ": sem leitura, está carregando")
		t.eq(w.lines(name), "", name .. ": e nenhuma fileira")
		t.check(not w.at(name, "Paper.Row4").Visible and w.at(name, "Paper.Card1").Visible, name .. ": o recado no lugar das fileiras, com o pódio vazio em cima")
	end
	t.eq(w.you("Board_Now"), "", "sem saber o valor da pessoa, a linha VOCÊ não aparece")
	t.eq(w.you("Board_Gangs"), " / Monte o seu bando no MENU!", "sem quadrilha: o convite")
	w.send("Now", {})
	w.send("Thieves", {})
	w.send("Time", {})
	w.send("Gangs", {})
	w.run(0.1)
	t.eq(w.at("Board_Now", "Status").Text, "Ninguém ainda. Seja o primeiro!", "lista vazia chama o primeiro")
	t.eq(w.at("Board_Gangs", "Status").Text, "Nenhuma ainda. Monte a sua no MENU!", "e a das quadrilhas diz onde se monta uma")
	w.send("Now", list({ 1284000000, 342700000, 98100000, 41500000, 12500000, 8730000, 2100000, 950400, 412000, 87300 }))
	w.send("Thieves", list({ 40, 30, 20, 12 }))
	w.send("Time", list({ 742980, 7500, 90 }))
	w.send("Here", { ["5"] = { Now = 12500000, Thieves = 9, Time = 30 } })
	w.run(0.1)
	t.eq(w.lines("Board_Now"), "1 P1 $1,2B | 2 P2 $342,7M | 3 P3 $98,1M | 4 P4 $41,5M | 5 P5 $12,5M | 6 P6 $8,7M | 7 P7 $2,1M | 8 P8 $950,4K | 9 P9 $412K | 10 P10 $87,3K", "os dez mais ricos")
	t.eq(w.lines("Board_Thieves"), "1 P1 40 | 2 P2 30 | 3 P3 20 | 4 P4 12", "os ladrões: quantos roubos")
	t.eq(w.lines("Board_Time"), "1 P1 206h 23min | 2 P2 2h 05min | 3 P3 1min", "o tempo em horas e minutos")
	t.check(not w.at("Board_Now", "Status").Visible, "com gente na lista o aviso some")
	t.eq(w.at("Board_Now", "Paper.Card1.Photo.Face").Image, "rbxthumb://type=AvatarHeadShot&id=1&w=150&h=150", "o retrato da conta")
	t.eq(w.you("Board_Now"), "VOCÊ: 5º lugar / mais $29M para o 4º", "dentro do Top: o lugar e quanto falta para o de cima")
	t.eq(w.you("Board_Thieves"), "VOCÊ: 9 roubos / mais 1 roubo para o Top 10", "fora da lista, com lugar sobrando nela")
	t.eq(w.you("Board_Time"), "VOCÊ: 0min / mais 1min para o Top 10", "falta menos de um minuto: diz um")
	local mine, other = w.at("Board_Now", "Paper.Row5.Plate"), w.at("Board_Now", "Paper.Row7.Plate")
	t.check(mine.BackgroundColor3 ~= other.BackgroundColor3 and mine.UIStroke.Thickness >= 4 and other.UIStroke.Thickness == 0, "a fileira da pessoa fica acesa, e só ela")
	t.check(string.match(w.at("Board_Thieves", "Paper.Turns").Text, "^zera em %d") ~= nil, "quando a semana vira: " .. w.at("Board_Thieves", "Paper.Turns").Text)
	t.eq(w.at("Board_Now", "Paper.Turns").Text, "", "nos ricos nada zera")
	quiet(w)

	-- 2) a novidade: o número rola até o valor novo; quem passou desliza para o lugar novo e acaba nele
	w.run(1)
	local home = w.at("Board_Now", "Paper.Row4").Position
	local below = w.at("Board_Now", "Paper.Row5").Position
	w.send("Now", list({ 1284000000, 342700000, 98100000, 61500000, 12500000, 8730000, 2100000, 950400, 412000, 87300 }))
	w.run(0.35)
	local text = w.at("Board_Now", "Paper.Row4.Value").Text
	t.check(text ~= "$41,5M" and text ~= "$61,5M", "no meio do caminho o número está rolando: " .. text)
	t.eq(w.at("Board_Now", "Paper.Row4").Position, home, "ninguém trocou de lugar: a fileira não anda")
	w.run(1)
	t.eq(w.at("Board_Now", "Paper.Row4.Value").Text, "$61,5M", "e chega no valor certo")
	local swap = list({ 1284000000, 342700000, 98100000, 61500000, 12500000, 8730000, 2100000, 950400, 412000, 87300 })
	swap[4], swap[5] = { Id = 5, Name = "P5", Value = 70000000 }, swap[4]
	w.send("Now", swap)
	w.step(1 / 30)
	w.step(1 / 30)
	local up, down = w.at("Board_Now", "Paper.Row4"), w.at("Board_Now", "Paper.Row5")
	t.check(up.PlayerName.Text == "P5" and up.Position.Y.Offset > home.Y.Offset + 10, "quem passou sai do lugar de baixo")
	t.check(down.PlayerName.Text == "P4" and down.Position.Y.Offset < below.Y.Offset - 10, "e o outro, do de cima")
	w.run(1.2)
	t.check(up.Position == home and down.Position == below, "os dois acabam no lugar certo")
	t.eq(up.Value.Text .. " " .. down.Value.Text, "$70M $61,5M", "com o valor certo")
	-- duas novidades uma em cima da outra: vale a última
	w.send("Now", list({ 9e9, 8e9, 7e9, 6e9 }))
	w.run(0.1)
	w.send("Now", list({ 5e9, 4e9 }))
	w.run(1.5)
	t.eq(w.lines("Board_Now"), "1 P1 $5B | 2 P2 $4B", "a última novidade é a que fica")
	t.eq(w.at("Board_Now", "Paper.Card1").Position, roblox.UDim2.fromOffset(312, 46), "e o pódio no lugar")
	quiet(w)

	-- 3) de longe, com menos movimento ou com gráficos leves: só troca, na hora
	for why, given in { ["de longe"] = { away = 400 }, ["menos movimento"] = { still = true }, ["gráficos leves"] = { low = true } } do
		local still = new(given)
		still.send("Now", list({ 50, 40, 30, 20 }))
		still.start()
		still.run(0.1)
		local first = still.at("Board_Now", "Paper.Row4").Position
		still.send("Now", { { Id = 4, Name = "P4", Value = 90 }, { Id = 1, Name = "P1", Value = 50 }, { Id = 2, Name = "P2", Value = 40 }, { Id = 3, Name = "P3", Value = 30 } })
		still.step(1 / 30)
		t.eq(still.lines("Board_Now"), "1 P4 $90 | 2 P1 $50 | 3 P2 $40 | 4 P3 $30", why .. ": o valor novo na hora")
		t.eq(still.at("Board_Now", "Paper.Row4").Position, first, why .. ": sem deslizar")
		t.eq(next(still.tweens), nil, why .. ": nenhum movimento ligado")
		quiet(still)
	end

	-- 4) as quadrilhas: o nome, o emblema, a coroa da campeã, a do bando dela e a linha SEU BANDO
	w = new()
	w.send("Gangs", { { Id = "a", Look = "Bonde,Pastel,Pombo,1", Value = 312 }, { Id = "b", Look = "Primos,Capivara,Capivara,4", Value = 207 }, { Id = "c", Look = "???", Value = 88 } })
	w.data:SetAttribute("Crown", "b")
	w.send("GangsHere", { b = 207, d = 12 })
	w.player:SetAttribute("Gang", "b")
	w.start()
	w.run(0.1)
	t.eq(w.lines("Board_Gangs"), "1 BONDE DO PASTEL 312 pts | 2 OS PRIMOS DA CAPIVARA 207 pts | 3 ... 88 pts", "o nome e os pontos de cada bando; o estragado não derruba")
	local badge = w.at("Board_Gangs", "Paper.Card2.Photo.GangBadge")
	t.check(badge ~= nil and badge:FindFirstChild("Crown") ~= nil and w.at("Board_Gangs", "Paper.Card1.Photo.GangBadge"):FindFirstChild("Crown") == nil, "a coroa só na campeã da semana passada")
	t.eq(w.you("Board_Gangs"), "SEU BANDO: 2º lugar / mais 105 pts para o 1º", "o lugar do bando dela")
	w.player:SetAttribute("Gang", "d")
	w.run(0.1)
	t.eq(w.you("Board_Gangs"), "SEU BANDO: 12 pts / mais 1 pts para o Top 10", "trocou de bando: a linha acompanha")
	w.player:SetAttribute("Gang", nil)
	w.run(0.1)
	t.eq(w.you("Board_Gangs"), " / Monte o seu bando no MENU!", "saiu do bando")
	quiet(w)

	-- 5) em inglês, com o ponto e a vírgula do inglês
	w = new({ lang = "en" })
	w.send("Now", list({ 1284000000, 12500 }))
	w.send("Time", list({ 4334400, 11100 }))
	w.send("Thieves", list({ 1, 1 }))
	w.send("Here", { ["5"] = { Now = 5000, Thieves = 1, Time = 60 } })
	w.start()
	w.run(0.1)
	t.eq(w.lines("Board_Now"), "1 P1 $1.2B | 2 P2 $12.5K", "o dinheiro em inglês")
	t.eq(w.lines("Board_Time"), "1 P1 1,204h | 2 P2 3h 05min", "o tempo em inglês")
	t.eq(w.you("Board_Thieves"), "YOU: 1 heist / 1 heist more for the Top 10", "a linha VOCÊ em inglês")
	quiet(w)

	-- os números de quem está nos últimos níveis, e a linha VOCÊ no meio deles
	w = new()
	w.send("Now", list({ 3.5e21, 8.8e20, 4.2e17, 9.1e15, 7.5e12, 6e12, 5e12, 4e12, 3e12, 2e12 }))
	w.send("Here", { ["5"] = { Now = 7.5e12, Thieves = 0, Time = 60 } })
	w.start()
	t.eq(w.lines("Board_Now"), "1 P1 $3,5Sx | 2 P2 $880Qi | 3 P3 $420Qa | 4 P4 $9,1Qa | 5 P5 $7,5T | 6 P6 $6T | 7 P7 $5T | 8 P8 $4T | 9 P9 $3T | 10 P10 $2T", "até sextilhões")
	t.eq(w.you("Board_Now"), "VOCÊ: 5º lugar / mais $9Qa para o 4º", "e quanto falta")
	w.send("Now", list({ 3.9e21, 8.8e20, 4.2e17, 9.1e15, 7.5e12, 6e12, 5e12, 4e12, 3e12, 2e12 }))
	w.run(1.2)
	t.eq(w.at("Board_Now", "Paper.Card1.Value").Text, "$3,9Sx", "o número gigante rola e chega no valor certo")
	quiet(w)

	-- 6) o que vier torto não derruba a tela
	w = new()
	w.data:SetAttribute("Now", "isto não é uma lista")
	w.send("Thieves", { { Id = 1 }, "lixo", { Name = 7, Value = "muitos" } })
	w.data:SetAttribute("Here", "?")
	w.start()
	w.run(0.1)
	t.eq(w.at("Board_Now", "Status").Text, "Carregando...", "texto torto: continua carregando")
	quiet(w)
end
