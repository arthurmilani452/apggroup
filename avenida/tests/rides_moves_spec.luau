--[[
	O jeito de andar da bicicleta, do patinete e do hoverboard (Shared/RideMoves e RideMovesA): o pé no pedal e a mão no guidão, conferidos no boneco montado
	(veiculo_prova.luau), e o que é só deles. Usa o CFrame do @lune/roblox: não roda dentro do game_check.
]]
local luau = require("@lune/luau")

return function(t)
	local prova = luau.load(t.readFile("avenida/tests/veiculo_prova.luau"), { debugName = "veiculo_prova" })()
	-- o parafuso da arraia leva a pessoa junto, de cabeça para baixo: a mão anda mais num quadro
	local report, rigOf = prova(t, { "Bicicleta", "Patinete", "Hoverboard" }, { Hoverboard = { step = 1 } })
	for id, w in report do
		print(string.format("     %s: pé %.3f, mão %.3f, maior passo num quadro %.2f, pé no chão %.3f  (%s)", id, w.foot, w.hand, w.step, w.under, w.where))
	end

	-- o que é só de cada um
	local R = t.require("ReplicatedStorage/Shared/RideMoves")
	local X = t.require("ReplicatedStorage/Shared/Config").FX.Rides
	local function waits(id: string, seconds: number, event: string): number
		local r, count = R.New(id), 0
		for _ = 1, seconds * 60 do
			R.Step(r, { Speed = 0, Turn = 0, Rise = 0, Ground = true }, 1 / 60, X)
			count += if r.Events[event] then 1 else 0
		end
		return count
	end
	t.eq(waits("Bicicleta", 2, "Horn"), 0, "acabou de parar: sem buzina"); t.eq(waits("Bicicleta", 12, "Horn"), 2, "parado: o fom-fom de vez em quando")
	t.eq(waits("Patinete", 2, "Spin"), 0, "acabou de parar: o guidão quieto"); t.eq(waits("Patinete", 12, "Spin"), 2, "parado: a volta do guidão de vez em quando")
	t.eq(waits("Hoverboard", 3, "Twirl"), 0, "acabou de parar: sem voltinha"); t.eq(waits("Hoverboard", 14, "Twirl"), 2, "parado: a voltinha da arraia de vez em quando")
	-- descer: começa e acaba de pé, sobe no meio, e nenhum pé fura o chão; o veículo sai do tamanho dele e acaba no bolso
	for _, size in { 0.85, 1, 1.15 } do
		local rig, build = rigOf(size, 1)
		local top = 0
		for i = 0, 40 do
			local parts = build(R.Leave(rig, i / 40))
			local sole = math.min((parts.RightFoot.Position.Y), (parts.LeftFoot.Position.Y)) + rig.Feet
			top = math.max(top, sole)
			t.check(sole > 0.05 * size and sole < 3 * size, "descer aos " .. i / 40 .. ": o pé a " .. sole .. " do chão")
			if i == 0 or i == 40 then
				t.check(parts.UpperTorso.UpVector.Y > 0.99 and math.abs(parts.Head.Position.X) < 0.05, "descer começa e acaba de pé")
			end
		end
		t.check(top > 1.4 * size, "o pulo aparece: " .. top)
	end
	local _, whole = R.Fold(0)
	local _, pocket = R.Fold(1)
	t.check(math.abs(whole - 1) < 0.01 and pocket < 0.1, "a dobra: de inteiro a cabe no bolso")
	-- o parafuso: no meio do pulo a arraia está de barriga para cima, e no pouso já voltou
	local r, rig = R.New("Hoverboard"), rigOf(1, 1)
	local height, rise, belly = 0, 0, false
	for i = 1, 90 do
		rise = if i == 30 then 53 elseif height > 0 or rise > 0 then rise - 196.2 / 60 else 0
		height = math.max(0, height + rise / 60)
		R.Step(r, { Speed = 40, Turn = 0, Rise = rise, Ground = height <= 0, Height = height }, 1 / 60, X)
		local up = R.Solve(rig, r).Moves.Corpo.UpVector.Y
		belly = belly or up < -0.95
		t.check(height > 0 or i < 60 or up > 0.9, "no chão, de barriga para baixo")
	end
	t.check(belly, "o pulo vira a arraia de barriga para cima")
end
