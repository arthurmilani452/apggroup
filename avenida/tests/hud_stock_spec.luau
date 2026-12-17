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

	local function fill(text: string, time: string): string
		local out = string.gsub(text, "{time}", time)
		return out
	end
	t.eq(fill(Strings.pt.HUD_STOCK_TIMER, "4:32"), "Lojas reabastecem em 4:32", "texto pt")
	t.eq(fill(Strings.en.HUD_STOCK_TIMER, "4:32"), "Shops restock in 4:32", "texto en")
	t.check(Strings.pt.SHOP_FECHADA ~= nil and Strings.en.SHOP_FECHADA ~= nil, "FECHADA reaproveitada")

	local S = Config.UI.Stock
	t.check(S and S.W > 0 and S.TimerH > 0 and S.ShopH > 0, "Config.UI.Stock")
end
