--[[
	Correndo para a frente, nada aparece do nada (dono, 28/12: "quando estou indo pra frente o mapa está bugando"). O ModelCull DE VERDADE com o mapa de verdade
	(tools/preview/telacorre): a pessoa corre a 54 studs/s pela avenida, e a conta é o que muda na vista de um quadro para o outro. Antes: 34 modelos por segundo
	apareciam de uma vez na frente dela com os gráficos leves, em trancos de até 500 peças num quadro só, com o mapa inteiro olhado duas vezes por segundo.
]]
local luau = require("@lune/luau")

local SHARED = "ReplicatedStorage/Shared/"

return function(t)
	local Config = t.require(SHARED .. "Config")
	local S, L, M = Config.CullSmooth, Config.LowGfx, Config.LowGfxDesk
	local Correr = luau.load(t.readFile("avenida/tools/preview/telacorre.luau"), { debugName = "telacorre", environment = getfenv() })()(t.readFile, function(name)
		return t.require(SHARED .. name)
	end)
	local rows = Correr.Rows()
	t.check(#rows > 1500, "o mapa de verdade: " .. #rows)
	local biggest = 0
	for _, row in rows do
		biggest = math.max(biggest, row.parts)
	end
	local SPEED, STRETCH = 54, 460

	-- quem corre: nada pula na vista, e nenhum quadro leva o mapa inteiro
	local function smooth(what: string, spec: any): (any, any)
		local w = Correr.World(spec)
		w.settle(10)
		w.run(STRETCH, SPEED)
		local s = w.stats()
		t.check(s.pops == 0, ("%s: %.1f modelos por segundo aparecem de repente (o maior com %.0f graus)"):format(what, s.pops, s.worst))
		t.check(s.gone == 0, ("%s: %.1f modelos por segundo somem de repente"):format(what, s.gone))
		t.check(s.visits <= math.max(L.CullPerFrame, math.ceil(#rows / spec.fps / S.Round) + 1), ("%s: %d âncoras olhadas num quadro"):format(what, s.visits))
		t.check(s.moved <= math.max(S.Show, biggest) * 2, ("%s: %d peças postas ou tiradas num quadro"):format(what, s.moved))
		t.check(s.fading <= S.Room + S.OutRoom + biggest, ("%s: %d peças acendendo ao mesmo tempo"):format(what, s.fading))
		t.eq(#w.warns, 0, what .. ": nenhum aviso: " .. table.concat(w.warns, " | "))
		return w, s
	end
	-- o que está na frente da pessoa e perto da câmera (12,5 atrás dela) já está inteiro
	local function whole(what: string, w: any, tiny: number, rest: number)
		for _, one in w.find(function(row)
			return row.x > w.x and math.sqrt((row.x - w.x + 12.5) ^ 2 + (row.z - w.z) ^ 2) < (if row.size <= Config.Details.Size then tiny else rest) and row.attrs.CullAt == nil
		end) do
			if one.see < 1 then
				t.check(false, ("%s: %s na frente e perto ainda não apareceu inteiro (%.2f)"):format(what, one.row.name, one.see))
				return
			end
		end
	end

	local w, s = smooth("computador engasgando", { touch = false, low = true, more = true, auto = true, fps = 24 })
	whole("computador engasgando", w, 165, 225)
	-- de costas: o que fica para trás some aos poucos, ou longe da vista
	w.back = true
	w.settle(2)
	w.run(800, SPEED)
	s = w.stats()
	t.check(s.gone == 0 and s.pops == 0, ("de costas: %.1f por segundo somem de repente"):format(s.gone))
	w.back = false
	-- a câmera pulou (nasceu, voltou para a base): o de perto no mesmo quadro, o resto logo depois, sem um quadro com tudo
	w.reset()
	w.go(200)
	for _, one in w.find(function(row)
		return math.abs(row.x - (200 - 12.5)) < 60 and math.abs(row.z) < 60
	end) do
		t.check(one.see == 1, "pulou: " .. one.row.name .. " já está lá no primeiro quadro")
	end
	w.stand(0.5)
	whole("pulou", w, 165, 235)
	t.check(w.stats().moved <= S.Cut + S.OutRoom, "e nenhum quadro leva o mapa inteiro: " .. w.stats().moved) -- (eram 2.550)
	-- parado, tudo assenta: ninguém fica pela metade, dentro ou fora do mapa (o que se mexe numa loja apagada fica apagado com ela)
	w.settle(4)
	for _, one in w.find(function() return true end) do
		if one.anchor.Parent:GetAttribute("Folded") ~= true and (one.first.LocalTransparencyModifier ~= 0 or one.last.LocalTransparencyModifier ~= 0) then
			t.check(false, one.row.name .. " ficou pela metade")
			break
		end
	end
	-- correr e parar bem na beira não faz nada piscar: em dez idas e voltas de 20 studs ninguém troca mais de uma vez
	local flips: { [any]: number } = {}
	local on: { [any]: boolean } = {}
	for _, one in w.find(function() return true end) do
		on[one], flips[one] = one.on, 0
	end
	for _ = 1, 10 do
		for _, way in { 20, -20 } do
			w.run(w.x + way, SPEED)
			w.stand(0.6)
			for one, was in on do
				if one.on ~= was then
					on[one] = one.on
					flips[one] += 1
				end
			end
		end
	end
	for one, n in flips do
		t.check(n <= 1, ("indo e voltando 20 studs, %s apareceu e sumiu %d vezes"):format(one.row.name, n))
	end

	-- no computador com o jogo normal só o miúdo e o de dentro das lojas somem, e também voltam aos poucos
	w = smooth("computador", { touch = false, fps = 24 })
	-- um grandão entra na rua e vai embora (o miúdo dá o lugar dele): também aos poucos
	for _, on in { true, false } do
		w.reset()
		w.Cull.Crowd("CarroForte", on)
		w.stand(1.5)
		s = w.stats()
		t.check(s.pops == 0 and s.gone == 0, ("o carro-forte %s: %d modelos mudam de repente"):format(if on then "chega" else "vai embora", (s.pops + s.gone) * s.seconds + 0.5))
	end
	-- os gráficos leves ligam sozinhos com a pessoa olhando a rua: nada some de repente, e em oito segundos já está leve
	w.reset()
	w.me:SetAttribute("LowGfxAuto", true)
	w.me:SetAttribute("LowGfx", true)
	w.stand(8)
	s = w.stats()
	t.check(s.gone == 0 and s.pops == 0, ("ligou sozinho: %.0f modelos por segundo somem de repente"):format(s.gone))
	w.settle(0.5)
	w.stand(0.5)
	t.check(w.stats().parts < s.parts * 0.95, "e a tela ficou mais leve")

	-- o celular: o mesmo sossego, e nada mais pesado que antes (as contas de antes, no mesmo trecho: média do que a tela tem, do que cai na vista e o pior quadro)
	local before = { { 6122, 806332, 3476, 451184, 4132 }, { 5241, 690479, 3047, 396365, 3646 } }
	for step, was in before do
		local what = "celular, degrau " .. step
		local phone, now = smooth(what, { touch = true, low = true, more = step == 2, auto = true, fps = 30 })
		local numbers = { now.parts, now.tris, now.inParts, now.inTris, now.mostIn }
		for i, name in { "peças", "triângulos", "peças na vista", "triângulos na vista", "pior vista" } do
			t.check(numbers[i] <= was[i] * 1.01, ("%s: %s %d, antes %d"):format(what, name, numbers[i], was[i]))
		end
		whole(what, phone, 115, if step == 2 then 145 else 245) -- acende a partir da distância de sempre, em meio segundo
	end
	t.check(M.ModelCullRange > L.ModelCullRange and M.SizeFactor > L.SizeFactor and M.More.ModelCullRange > L.More.ModelCullRange and M.More.SizeFactor > L.More.SizeFactor,
		"no computador os gráficos leves vão mais longe que no celular")
end
