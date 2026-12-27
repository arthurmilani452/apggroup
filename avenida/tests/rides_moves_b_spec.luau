--[[
	O jeito de andar do rolimã, do carrinho a jato e da capivara (Shared/RideMoves e RideMovesB): o pé, a mão e os pulos conferidos no boneco montado
	(veiculo_prova.luau), e o que é só deles. Usa o CFrame do @lune/roblox: não roda dentro do game_check.
]]
local luau = require("@lune/luau")

return function(t)
	local prova = luau.load(t.readFile("avenida/tests/veiculo_prova.luau"), { debugName = "veiculo_prova" })()
	local report = prova(t, { "Rolima" })
	for id, w in report do
		print(string.format("     %s: pé %.3f, mão %.3f, maior passo num quadro %.2f, pé no chão %.3f  (%s)", id, w.foot, w.hand, w.step, w.under, w.where))
	end
end
