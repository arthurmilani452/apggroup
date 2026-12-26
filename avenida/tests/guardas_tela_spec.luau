--[[
	O painel dos guardas da casa (StarterPlayerScripts/GuardPanel) com o UIKit, o Toy e o PanelKit de verdade (tools/preview/telas): o que cada cartão mostra,
	o que cada botão pede ao servidor, e a lista de nomes. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local function new(lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = { "cao_1", "cao_2", "cao_3", "cao_4", "cao_5", "seg_1", "seg_2", "seg_3", "seg_4", "seg_5" } })
		w.Panel = w.client("GuardPanel")
		return w
	end
	local function said(w: any, name: string, inside: any?): string
		local at = w.find(name, inside)
		local label = if at:IsA("TextButton") then at:FindFirstChildOfClass("TextLabel") else at
		return label.Text
	end
	local AssetIds, Config = nil, t.require("ReplicatedStorage/Shared/Config")
	local C = Config.HomeGuards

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
