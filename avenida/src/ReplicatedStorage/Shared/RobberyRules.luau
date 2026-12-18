--[[
	RobberyRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras do roubo com cara de filme (parte D). Sem serviços do Roblox: testadas no Lune (tests/alarm_fx_spec). O
	servidor decide; a tela só mostra.

	  RobberyRules.Inside(box, point)   o ponto está dentro da caixa? box = { CFrame, Size } (uma peça também serve; a caixa
	                                    pode estar girada). A face conta como dentro (quem encosta na parede ainda está na
	                                    loja). Entrada ruim (sem caixa, sem ponto, sem CFrame ou Size): false. A borda vermelha
	                                    da tela (StarterPlayerScripts/ShopAlarmEdge, Task 9) usa com a caixa da loja.
]]

local RobberyRules = {}

local EDGE = 1e-3 -- folga das contas em ponto flutuante (a face de uma caixa girada não sai exata)

function RobberyRules.Inside(box: { CFrame: CFrame, Size: Vector3 }, point: Vector3): boolean
	if box == nil or typeof(point) ~= "Vector3" then
		return false
	end
	local ok, cf, size = pcall(function()
		return box.CFrame, box.Size
	end)
	if not ok or typeof(cf) ~= "CFrame" or typeof(size) ~= "Vector3" then
		return false
	end
	local p = cf:PointToObjectSpace(point)
	return math.abs(p.X) <= size.X / 2 + EDGE and math.abs(p.Y) <= size.Y / 2 + EDGE and math.abs(p.Z) <= size.Z / 2 + EDGE
end

return RobberyRules
