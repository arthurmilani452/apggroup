--[[
	O aviso do roubo (dono do jogo, 29/12: "muita cara de ia e tambem muito grande poderia ser mais tranquilo", e depois "um negocio mais feito", "bem mais bonito"): o saco com a etiqueta
	de couro (StarterPlayerScripts/LootTag de verdade, em tools/preview/telas). Pequeno, tudo dentro da janela de papel, o dinheiro certo, e some inteiro.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = Config.UI.LootTag

	-- a etiqueta e a janela no lugar: a janela dentro dela, ela dentro do aviso
	t.check(L.Window[1] + L.Window[3] < L.W and L.Window[2] + L.Window[4] < L.H, "a janela cabe na etiqueta")
	t.check(L.Tag[1] + L.W <= L.Size[1] and L.Tag[2] + L.H <= L.Size[2], "a etiqueta cabe no aviso")
	t.check(L.Photo.H < L.Window[4] and L.Money.Top + L.Money.Size <= L.Window[4] and L.Title.Top + L.Title.Size <= L.Money.Top + 2, "a foto, o nome e o dinheiro cabem na janela")
	local art = t.readFile("avenida/art/telas3d/pecas.py")
	t.check(string.find(art, ("FICHA, FICHA_FORA = (%d, %d), (%d, %d, %d, %d)"):format(L.W, L.H, L.Out[1], L.Out[2], L.Out[3], L.Out[4]), 1, true) ~= nil, "as medidas do desenho 3D são as da tela")

	t.check(string.find(art, ("FICHA_CHAPA = (%d, %d, %d, %d)"):format(L.Plate[1], L.Plate[2], L.Plate[3], L.Plate[4]), 1, true) ~= nil, "a chapinha do desenho é a da tela")

	local shops = {}
	for id in Config.Shops do table.insert(shops, id) end
	for id in Config.SmallShops do table.insert(shops, id) end
	for i = #shops, 1, -1 do -- (as que ainda não abriram não têm foto)
		if ((Config.Shops[shops[i]] or Config.SmallShops[shops[i]]) :: any).Enabled == false then
			table.remove(shops, i)
		end
	end
	for _, size in { { 1280, 720 }, { 844, 390 }, { 375, 812 } } do
		for _, lang in { "pt", "en" } do
			local w = Telas(t.readFile, { lang = lang, motion = true })
			w.view = roblox.Vector2.new(size[1], size[2])
			w.services.Workspace.CurrentCamera.ViewportSize = w.view
			local Tag, Locale = w.client("LootTag"), w.shared("Locale")
			local label = ("%d x %d, %s"):format(size[1], size[2], lang)
			t.check(L.Size[1] <= 0.3 * 1280 and L.Size[2] <= 0.15 * 720, "pequeno: menos de um terço da largura")
			for _, id in shops do
				local gui = w.make("ScreenGui", w.gui)
				local tag = Tag.New(gui, { Word = Locale.T("HEIST_TITLE"), Shop = id, Title = Locale.T("SHOP_" .. id), Money = 1900 })
				local arm = tag.Frame:FindFirstChild("Arm")
				t.eq(arm:FindFirstChild("Title").Text, Locale.T("SHOP_" .. id), label .. ": o nome da loja")
				t.eq(arm:FindFirstChild("Word").Text, if lang == "pt" then "ASSALTO!" else "HEIST!", label .. ": a palavra na chapinha")
				t.check((arm:FindFirstChild("Photo"):FindFirstChild("Picture").Image or "") ~= "", label .. ": a foto de " .. id)
				w.run(L.Swing.Time + 0.3)
				t.eq(arm:FindFirstChild("Money").Text, "$1.9K", label .. ": contou até o valor")
				t.check(math.abs(arm.Rotation) < 0.01, label .. ": parou reta")
				tag.Fade(0.2)
				w.run(0.4)
				t.check(arm:FindFirstChild("Tag").ImageTransparency > 0.99 and arm:FindFirstChild("Money").TextTransparency > 0.99 and tag.Frame:FindFirstChild("Bag").ImageTransparency > 0.99, label .. ": some inteiro")
			end
			local escaped = Tag.New(w.make("ScreenGui", w.gui), { Word = Locale.T("ESCAPED_BANNER"), Icon = "sirene" })
			t.check(escaped.Frame:FindFirstChild("Arm"):FindFirstChild("Money") == nil and escaped.Frame:FindFirstChild("Arm"):FindFirstChild("Title") == nil, label .. ": sem malote, só a palavra")
		end
	end
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'WaitForChild("LootTag")', 1, true) ~= nil and not string.find(main, "Juice.Shake(H.", 1, true), "o roubo usa a etiqueta, e a tela não treme")
	t.check(string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau"), 'WaitForChild("LootTag")', 1, true) ~= nil, "o ESCAPOU! também")
end
