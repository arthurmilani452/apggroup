--[[
	Os GOLPES na tela (StarterPlayerScripts/PhonePanel de verdade, em tools/preview/telas): em cada zona, deitado e em pé, todo cartão mostra a foto, o nome,
	quanto paga e o botão, um embaixo do outro e dentro da janela, e no mapa os desenhos do mesmo lado da rua não viram um monte só. A zona que ganhar uma
	loja que não cabe derruba este teste. O desenho em si é conferido por foto.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")

	-- a página dos golpes aberta numa tela
	local function open(width: number, height: number, lang: string): any
		local w = Telas(t.readFile, { lang = lang })
		w.view = roblox.Vector2.new(width, height)
		w.fakes.CardPanel = { Mount = function() end }
		local Kit = w.client("PanelKit")
		local shell = Kit.Shell
		Kit.Shell = function(options)
			w.open = shell(options)
			return w.open
		end
		w.Phone = w.client("PhonePanel")
		w.Phone.Update({ Weapons = { Soco = 1 } })
		return w
	end
	local function top(object: any): number
		return object.Position.Y.Offset
	end
	local function foot(object: any): number
		return object.Position.Y.Offset + object.Size.Y.Offset
	end

	-- quem roubou a pessoa, o primeiro da praça: LEVOU $x só quando saiu dinheiro dela. Com ela fora do jogo quem pagou foi o jogo, e o cartão da volta já
	-- disse "Nada sumiu!" (Neighbors)
	for _, case in {
		{ "pt", 4400, nil, "LEVOU $4.400" }, { "en", 4400, nil, "STOLE $4,400" }, { "pt", 4400, 4400, "INVADIU A SUA CASA" }, { "en", 4400, 4400, "RAIDED YOUR HOUSE" }, { "pt", 4900, 4400, "LEVOU $500" },
	} :: { any } do
		local w = open(812, 375, case[1])
		w.Phone.Wanted = function() return { Id = 7, Name = "Zeca", Took = case[2], Away = case[3], Plot = 2 } end
		w.Phone.Toggle("Heists")
		local card = w.find("Plot2", w.panels)
		t.check(card.Visible, "abre na praça, com o cartão dele")
		t.eq(card.Shot.Took:FindFirstChild("Text").Text, case[4], string.format("levou %d, %s com a pessoa fora", case[2], tostring(case[3])))
	end

	-- deitadas (celular, tablet, computador) e em pé (celular, tablet e a janela do computador mais alta que larga)
	local SCREENS = { { 812, 375 }, { 667, 375 }, { 1024, 768 }, { 1280, 720 }, { 1920, 1080 }, { 375, 667 }, { 360, 640 }, { 390, 844 }, { 412, 915 }, { 768, 1024 }, { 960, 1009 } }
	for _, screen in SCREENS do
		for _, lang in { "pt", "en" } do
			local w = open(screen[1], screen[2], lang)
			w.Phone.Toggle("Heists")
			local page = w.find("Tiles", w.panels)
			local _, high = w.open.Room()
			local seen = 0
			for zone = 0, Config.Map.ActiveZones do
				local block = w.find("Zone" .. zone, w.find("Map", page))
				w.press(block)
				local where = string.format("zona %d em %d x %d (%s)", zone, screen[1], screen[2], lang)
				for _, card in page:GetChildren() do
					if card:FindFirstChild("Shot") and card.Visible then
						local what = card.Name .. ", " .. where
						local shot, title, prize, act = card.Shot, card.Title, card.Prize, card.Act
						seen += if HeistBook.Find(card.Name) then 1 else 0
						t.check(prize.Size.Y.Offset >= 24, string.format("dá para ler o preço (%.0f): %s", prize.Size.Y.Offset, what))
						t.check(foot(title) <= top(prize) + 2 and foot(prize) <= top(act), string.format("o nome, o preço e o botão não se encostam (%.0f, %.0f a %.0f, %.0f): %s", foot(title), top(prize), foot(prize), top(act), what))
						t.check(shot.Size.Y.Offset >= 60 and foot(shot) <= card.Size.Y.Offset - 12, string.format("a foto aparece (%.0f): %s", shot.Size.Y.Offset, what))
						t.check(foot(act) <= card.Size.Y.Offset and foot(card) <= high + 0.5, string.format("cabe na janela (%.0f de %.0f): %s", foot(card), high, what))
					end
				end
				-- o mapa: os desenhos de cada lado da rua
				local sides: { [number]: { any } } = {}
				for _, icon in block:GetChildren() do
					if icon:FindFirstChild("Ring") and icon.ClassName == "ImageLabel" then
						local y = math.floor(top(icon))
						sides[y] = sides[y] or {}
						table.insert(sides[y], icon)
					end
				end
				for _, side in sides do
					table.sort(side, function(a, b) return a.Position.X.Offset < b.Position.X.Offset end)
					for i = 2, #side do
						local step, size = side[i].Position.X.Offset - side[i - 1].Position.X.Offset, side[i].Size.X.Offset
						t.check(step >= size * 0.5, string.format("no mapa, %s não tapa %s (%.0f de %.0f): %s", side[i].Name, side[i - 1].Name, step, size, where))
					end
				end
			end
			t.eq(seen, #HeistBook.All(), string.format("todo golpe tem o seu cartão numa zona só, em %d x %d", screen[1], screen[2]))
			t.eq(#w.warns, 0, "sem erro na tela: " .. tostring(w.warns[1]))
		end
	end
end
