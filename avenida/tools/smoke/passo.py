"""O passo dos corpos nas conferências ao vivo. A física não roda na Luau Execution: um motor do teste leva cada um para onde o Humanoid dele quer ir. Este não atravessa
parede: o que colide segura o corpo (uma caixa do tamanho da raiz, acima do degrau), um eixo de cada vez, e ele sobe e desce com o chão.

    Step.Ignore(lista)            quem não segura ninguém: as pastas dos próprios corpos e as pessoas
    Step.Free(x, y, z): boolean   cabe um corpo com a raiz ali?
    Step.Walk(root, humanoid, dt)
"""

LUA = r"""
local Step = (function()
	local solid, down = OverlapParams.new(), RaycastParams.new()
	for _, params in { solid, down } do params.FilterType, params.RespectCanCollide = Enum.RaycastFilterType.Exclude, true end
	local BOX, STRIDE = Vector3.new(2, 2.4, 2), 0.5
	local S = {}
	function S.Ignore(list) solid.FilterDescendantsInstances, down.FilterDescendantsInstances = list, list end
	function S.Free(x, y, z) return #workspace:GetPartBoundsInBox(CFrame.new(x, y, z), BOX, solid) == 0 end
	function S.Walk(root, humanoid, dt)
		local to, at = humanoid.WalkToPoint, root.Position
		local way = Vector3.new(to.X - at.X, 0, to.Z - at.Z)
		if to.Magnitude <= 1 or way.Magnitude <= 0.3 then return end
		local x, z, left = at.X, at.Z, math.min(way.Magnitude, humanoid.WalkSpeed * dt)
		local stuck = not S.Free(x, at.Y, z) -- já estava dentro de alguma coisa (o teste o pôs ali): sai como der
		while left > 0 do -- em passos curtos: um quadro demorado não pula a parede
			local step = way.Unit * math.min(left, STRIDE)
			left -= STRIDE
			if stuck or S.Free(x + step.X, at.Y, z) then x += step.X end
			if stuck or S.Free(x, at.Y, z + step.Z) then z += step.Z end
		end
		local floor = workspace:Raycast(Vector3.new(x, at.Y, z), Vector3.new(0, -12, 0), down)
		local now = Vector3.new(x, if floor then floor.Position.Y + root.Size.Y / 2 + humanoid.HipHeight else at.Y, z)
		root.CFrame = CFrame.lookAt(now, now + way)
	end
	return S
end)()
"""
