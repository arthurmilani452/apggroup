--[[
	O aviso do roubo (dono do jogo, 29/12: "esta com muita cara de ia e tambem muito grande poderia ser mais tranquilo"): a faixa calma do UIKit.strip, com o UIKit
	de verdade em tools/preview/telas. Pequena, lisa, sem estouro, sem letra torta; cabe com o maior nome e o maior valor; entra e some inteira.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local H = Config.HeistTitle
	for _, size in { { 1280, 720 }, { 844, 390 }, { 375, 812 } } do
		for _, lang in { "pt", "en" } do
			local w = Telas(t.readFile, { lang = lang })
			w.view = roblox.Vector2.new(size[1], size[2])
			w.services.Workspace.CurrentCamera.ViewportSize = w.view
			local UI, Locale = w.client("UIKit"), w.shared("Locale")
			local label = ("%d x %d, %s"):format(size[1], size[2], lang)
			local wide = 0
			for id in Config.Shops do
				local gui = w.make("ScreenGui", w.gui)
				local frame, fade = UI.strip(gui, "HeistTitle", H.Y, { Icon = "malote", Small = Locale.T("HEIST_TITLE"), Text = Locale.T("SHOP_" .. id), Value = "$999Qi", In = H.In, Rise = H.Rise })
				t.check(frame:FindFirstChild("Burst") == nil and (frame.Rotation or 0) == 0 and frame.Text.Rotation == 0, label .. ": sem estouro e sem letra torta")
				t.check(frame:FindFirstChildOfClass("UIStroke") == nil and frame.Text:FindFirstChildOfClass("UIStroke") == nil, label .. ": lisa, sem contorno")
				t.check(frame.Size.Y.Offset <= 56, label .. ": baixinha")
				wide = math.max(wide, frame.Size.X.Offset)
				w.run(H.In + 0.1)
				t.check(frame.Text.TextTransparency == 0 or frame.Text.TextTransparency == nil or frame.Text.TextTransparency < 0.05, label .. ": apareceu")
				fade(H.Fade)
				w.run(H.Fade + 0.1)
			end
			t.check(wide <= 400, label .. ": a mais comprida tem " .. wide .. " pontos (o estouro tinha 504)")
		end
	end
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'UI.strip(heistGui, "HeistTitle"', 1, true) ~= nil and not string.find(main, "Juice.Shake(H.", 1, true), "o roubo usa a faixa, e a tela não treme")
	t.check(string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau"), 'UI.strip(screen, "Banner"', 1, true) ~= nil, "o ESCAPOU! também")
end
