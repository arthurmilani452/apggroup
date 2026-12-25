--[[
	speedlook_spec: as contas do que se sente correndo (Shared/SpeedLook; a tela é o StarterPlayerScripts/SpeedFeel e a câmera, o Lens).
	  - a câmera abre com a velocidade de verdade do corpo: 70 parado, ~84 a 72 studs/s, e nunca passa do teto (o turbo pago corre a 144);
	  - o vento: nada até o nível 4, um fiozinho no 5 (90 km/h), mais forte a cada nível, no máximo a 240 km/h;
	  - os riscos ficam na beirada, nunca no meio da tela nem em cima dos botões, em toda tela (computador, celular deitado e em pé, tablet);
	  - o empurrãozinho de 2 s de cada nível: sobe depressa, some no fim, e é maior na esteira nova;
	  - a arrancada e a freada: uma poeirinha em cada, nunca andando igual, no ar ou parado.
]]
return function(t)
	local L = t.require("ReplicatedStorage/Shared/SpeedLook")
	local R = t.require("ReplicatedStorage/Shared/TreadmillRules")
	local H = t.require("ReplicatedStorage/Shared/HudLayout")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local S = Config.FX.Speed
	local TOP = R.Speed(Config.Treadmill.MaxLevel)

	-- a câmera
	t.eq(L.Lens(0), 0, "parado a câmera não abre"); t.eq(L.Lens(-5), 0); t.eq(L.Lens(0 / 0), 0, "número ruim não mexe na câmera")
	t.check(L.Lens(R.Speed(0)) <= 1.5, "sem treino, quase nada")
	t.check(math.abs(70 + L.Lens(TOP) - 84) <= 1, ("no máximo da esteira a câmera chega perto de 84 (%.1f)"):format(70 + L.Lens(TOP)))
	t.eq(L.Lens(TOP * 2), L.Lens(TOP), "o turbo pago não abre mais que isso")
	for level = 1, Config.Treadmill.MaxLevel do
		t.check(L.Lens(R.Speed(level)) > L.Lens(R.Speed(level - 1)), "cada nível abre um pouco mais: " .. level)
	end
	local most = L.Lens(TOP) + Config.Police.Screen.Fov + S.Push.New.Open
	t.check(S.Lens.Max >= L.Lens(TOP) + Config.Police.Screen.Fov and 70 + S.Lens.Max <= 90, "a soma cabe a corrida com a perseguição e nunca vira olho de peixe")
	t.eq(L.Sum({ A = most, B = 50 }), S.Lens.Max, "a soma para no teto"); t.eq(L.Sum({}), 0); t.eq(L.Sum({ Chase = 3, Speed = 4 }), 7, "as partes se somam")

	-- o vento
	t.eq(L.Wind(0), 0); t.eq(L.Wind(R.Speed(4)), 0, "no nível 4 ainda não venta")
	t.check(L.Wind(R.Speed(5)) >= 0.1 and L.Wind(R.Speed(5)) <= 0.2, "no nível 5 (90 km/h) já dá para ver um fiozinho")
	for level = 6, Config.Treadmill.MaxLevel do
		t.check(L.Wind(R.Speed(level)) > L.Wind(R.Speed(level - 1)), "cada nível venta um pouco mais: " .. level)
	end
	t.check(L.Wind(TOP * Config.Carry.SpeedMult) > 0.2 and L.Wind(TOP * Config.Carry.SpeedMult) < 0.8, "com o malote, no máximo da esteira, venta menos")
	t.eq(L.Wind(TOP), 1, "a 240 km/h, tudo"); t.eq(L.Wind(TOP * 2), 1)
	t.check(L.Wind(40) > L.Wind(36) and L.Wind(36) > L.Wind(30), "mais rápido, mais vento")

	-- a subida e a descida suaves, no mesmo tempo em qualquer celular
	local function ride(fps: number): number
		local v = 0
		for _ = 1, fps do
			v = L.Ease(v, 10, 1 / fps, 0.35, 0.5)
		end
		return v
	end
	t.check(math.abs(ride(60) - ride(20)) < 0.35 and ride(60) > 9, "em 1 s chega, a 60 ou a 20 quadros por segundo")
	t.eq(L.Ease(3, 3, 0.1, 0.35, 0.5), 3); t.check(L.Ease(10, 0, 0.1, 0.35, 0.5) < 10); t.eq(L.Ease(0.001, 0, 0.1, 0.35, 0.5), 0, "perto do fim, termina de verdade")

	-- o empurrãozinho
	local P = S.Push
	t.eq(P.Time, 2, "dura 2 s"); t.eq(L.Push(-1), 0); t.eq(L.Push(0), 0); t.eq(L.Push(P.Time), 0, "e acaba"); t.eq(L.Push(99), 0)
	t.check(math.abs(L.Push(P.Rise) - 1) < 1e-6 and P.Rise <= 0.3, "sobe depressa")
	local last = 1
	for k = 1, 20 do
		local v = L.Push(P.Rise + (P.Time - P.Rise) * k / 20)
		t.check(v <= last + 1e-9 and v >= 0, "e desce sem degrau")
		last = v
	end
	t.check(P.New.Open > P.Open and P.New.Wind >= P.Wind, "a esteira nova empurra mais")

	-- a cor do vento é a da esteira, clareada: os riscos finos quase brancos, os grossos com a cor dela
	for stage, row in Config.Treadmill.Stages do
		local thin, thick = L.Tint(row.Level, 0), L.Tint(row.Level, 1)
		for i = 1, 3 do
			t.check(thick[i] >= row.Color[i] - 1e-6 and thin[i] >= thick[i] and thin[i] <= 255, "a cor da esteira " .. stage .. " clareada")
			t.check(math.abs(thick[i] - row.Color[i]) <= 0.4 * 255, "no risco grosso dá para reconhecer a cor da esteira " .. stage)
		end
	end
	t.check(table.concat(L.Tint(0, 1), ",") ~= table.concat(L.Tint(17, 1), ","), "cada esteira, uma cor")

	-- os riscos: só na beirada e fora dos botões
	local SCREENS = {
		pc = { W = 1280, H = 720, Touch = false, Scale = 0.8, Inset = 36, Menu = 3, Small = 2, Dock = 80, DockW = 470 },
		celular = { W = 750, H = 381, Touch = true, Scale = 0.55, Inset = 36, Menu = 3, Small = 2, Dock = 80, DockW = 470 },
		iphone = { W = 832, H = 440, Touch = true, Scale = 0.55, Inset = 36, Menu = 3, Small = 2, Dock = 80, DockW = 470 },
		em_pe = { W = 390, H = 844, Touch = true, Scale = 0.55, Inset = 60, Menu = 3, Small = 2, Dock = 80, DockW = 470 },
		tablet = { W = 1180, H = 820, Touch = true, Scale = 0.9, Inset = 36, Menu = 3, Small = 2, Dock = 80, DockW = 470 },
	}
	local W = S.Wind
	t.check(W.Near[2] >= 0.62 and W.Near[1] > W.Near[2], "o risco nunca entra no meio da tela, e entra mais com o vento forte")
	for name, s in SCREENS do
		local rects = L.Keep(s)
		t.check(#rects >= (if s.Touch then 5 else 3), name .. ": guarda o lugar dos botões e do dinheiro")
		if s.Touch then -- o canto de baixo à esquerda é do direcional: nenhum risco ali, nem perto do pulo
			rects = table.clone(rects)
			table.insert(rects, { X = -400, Y = s.H - 90, W = s.W + 800, H = 600 })
		end
		local ways = L.Ways(s.W, s.H, rects)
		t.check(#ways >= 10, ("%s: sobram lugares para o vento (%d)"):format(name, #ways))
		local left, right = 0, 0
		for _, a in ways do
			if math.cos(a) > 0 then right += 1 else left += 1 end
			for k = 0, 9 do
				for _, seed in { 0, 0.5, 1 } do
					local x, y, long, see = L.Streak(a, seed, k % 5 / 4, s.W, s.H, if k < 5 then 1 else 0.1)
					local dx, dy = math.cos(a), math.sin(a)
					local inner = { x - dx * long / 2, y - dy * long / 2 }
					local rim = math.max(math.abs(inner[1] - s.W / 2) / (s.W / 2), math.abs(inner[2] - s.H / 2) / (s.H / 2))
					t.check(rim >= W.Near[2] - 1e-6, ("%s: a ponta de dentro fica na beirada (%.2f)"):format(name, rim))
					t.check(see >= 0 and see <= 1 and long > 0, "a força do risco vai de 0 a 1")
					for _, r in rects do
						for _, at in { inner, { x, y } } do
							t.check(not (at[1] > r.X and at[1] < r.X + r.W and at[2] > r.Y and at[2] < r.Y + r.H), name .. ": nunca atrás de um botão nem do dinheiro")
						end
					end
				end
			end
		end
		t.check(left >= 2 and right >= 2, ("%s: vento dos dois lados (%d e %d)"):format(name, left, right))
	end
	local function see(u: number): number
		return select(4, L.Streak(0, 0.3, u, 1280, 720, 1)) :: number
	end
	t.check(see(0) < 0.05 and see(1) < 0.05 and see(0.5) > 0.8 and see(0.08) < 0.6, "cada risco nasce e some sem piscar")
	-- mais rápido, o risco começa mais para dentro
	t.check(select(1, L.Streak(0, 0.3, 0, 1280, 720, 1)) < select(1, L.Streak(0, 0.3, 0, 1280, 720, 0.2)), "o vento forte entra mais na tela")

	-- a inclinada: para a frente, pouca, e nada andando devagar
	t.eq(L.Lean(0), 0); t.eq(L.Lean(R.Speed(0)), 0, "sem treino corre reto")
	t.check(L.Lean(TOP) > math.rad(5) and L.Lean(TOP) <= math.rad(14) and L.Lean(TOP * 2) == L.Lean(TOP), "no máximo, poucos graus")

	-- a arrancada e a freada
	local function walk(list: { number }, ground: boolean?): { string }
		local f = L.Feet()
		local out = {}
		for i, v in list do
			local what = L.Foot(f, v, 40, ground ~= false, i * 0.1)
			if what then
				table.insert(out, what)
			end
		end
		return out
	end
	t.eq(table.concat(walk({ 0, 0, 10, 26, 40, 40, 40, 40, 40, 40, 40, 40 }), ","), "Start", "saiu do lugar correndo: uma poeirinha só")
	t.eq(table.concat(walk({ 40, 40, 40, 40, 40, 40, 40, 40, 12, 0, 0, 0, 0 }), ","), "Brake", "parou de repente: uma")
	t.eq(#walk({ 40, 40, 38, 40, 39, 40, 40, 40, 40, 40 }), 0, "correndo igual, nada")
	t.eq(#walk({ 0, 0, 3, 5, 4, 3, 2, 0, 0, 0 }), 0, "um passinho, nada")
	t.eq(#walk({ 0, 0, 10, 26, 40, 40, 12, 0, 0 }, false), 0, "no ar, nada")
	local many = {}
	for i = 1, 40 do
		many[i] = if i % 4 < 2 then 0 else 40
	end
	t.check(#walk(many) <= 40 * 0.1 / S.Dust.Rest + 1, "para e anda sem parar não vira nuvem")
end
