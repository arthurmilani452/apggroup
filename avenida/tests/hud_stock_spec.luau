-- Relógio e estoque no topo da tela (parte D, Task 2): só a parte pura (as bolinhas e os textos do chip)
return function(t)
	local SR = t.require("ReplicatedStorage/Shared/StockRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	t.eq(SR.Dots(2, 3), "●●○", "2 de 3")
	t.eq(SR.Dots(0, 3), "○○○", "sem estoque")
	t.eq(SR.Dots(3, 3), "●●●", "cheia")
	t.eq(SR.Dots(5, 3), "●●●", "passou do cheio: trava")
	t.eq(SR.Dots(-1, 3), "○○○", "negativo: trava")
	t.eq(SR.Dots(1.9, 3), "●○○", "fração: arredonda para baixo")

	-- a linha da loja no chip: (bolinhas, fechada?)
	local dots, shut = SR.Line(2, false, 3, false)
	t.eq(dots, "●●○", "Line aberta")
	t.eq(shut, false)
	dots, shut = SR.Line(0, false, 3, false)
	t.eq(dots, "○○○", "Line sem estoque")
	t.eq(shut, true, "Line sem estoque = fechada")
	dots, shut = SR.Line(2, true, 3, false)
	t.eq(shut, true, "Line Closed manda, mesmo com estoque")
	dots, shut = SR.Line(nil, false, 3, false)
	t.eq(dots, "●●●", "Line sem dado: cheia")
	t.eq(shut, false)
	dots, shut = SR.Line(0, true, 3, true)
	t.eq(dots, "●●●", "Line isento (tutorial) vê cheia")
	t.eq(shut, false, "Line isento nunca vê fechada")

	t.check(#Strings.pt.HUD_STOCK > 0 and #Strings.en.HUD_STOCK > 0, "o texto do relógio (o tempo fica do lado dele)")
	t.check(Strings.pt.SHOP_FECHADA ~= nil and Strings.en.SHOP_FECHADA ~= nil, "FECHADA reaproveitada")

	-- o relógio fica na faixa dos botões do Roblox: as duas linhas cabem na altura dela no computador de 1280 x 720 e as duas lojas na largura
	local S = Config.UI.Stock
	t.check(S.LineH + S.ShopH <= Config.UI.TopInset, "duas linhas dentro da faixa do topo")
	local widest = 0
	for _, id in { "Pastelaria", "Brinquedos" } do
		local per = t.require("ReplicatedStorage/Shared/ShopBook").PerRound(id)
		widest += S.ShopH + S.IconGap + math.max(S.ShutW, per * (S.Dot + S.DotGap) - S.DotGap)
	end
	t.check(widest + S.Gap <= S.W, "a loja grande e a lojinha lado a lado, até fechadas: " .. widest + S.Gap)
	t.check(S.CaptionH >= 22, "letra que se lê no celular")
end
