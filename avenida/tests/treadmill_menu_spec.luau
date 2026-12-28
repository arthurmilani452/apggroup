-- O quadro dos jogos do lado da esteira (Shared/TreadmillMenu): com a câmera de sempre de quem corre, todo botão é maior que o dedo, aparece inteiro e não
-- fica embaixo dos botões da tela nem de quem corre; o toque acha o botão certo; ele pousa fora do palco e longe da esteira
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local Menu = t.require("ReplicatedStorage/Shared/TreadmillMenu")
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
	local Toys = t.require("ReplicatedStorage/Shared/TreadmillToys")
	local M, S = Config.FX.TreadmillMenu, Config.UI.Scale
	local BAR = Config.FX.Treadmill.Bar
	local Guard = require("@lune/luau").load(t.readFile("avenida/tests/treadmill_guard.luau"))()
	local slope = math.rad(M.Eye.Pitch)
	local EYE = { M.Eye.X + M.Eye.Far * math.cos(slope), M.Eye.Y + M.Eye.Far * math.sin(slope), 0 }
	-- um ponto da placa no frame da esteira (os três eixos dela: a direita de quem vê, o alto e a frente)
	local function onStage(place, right, up, front)
		local tilt, yaw = math.rad(place.Tilt), math.rad(place.Yaw)
		local c, s, ct, st = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)
		local a, b, d = right * place.K, up * place.K, front * place.K
		return place.X - a * c + b * s * st - d * s * ct, place.Y + b * ct + d * st, place.Z + a * s + b * c * st - d * c * ct
	end

	-- a tela de cada aparelho, com a barra da esteira embaixo (a mesma conta do Hud.Screen e do UIKit)
	local function screen(w, h, touch, pouch)
		local wide, tall = math.max(w, h), math.min(w, h)
		local k = math.clamp(math.min(wide / S.RefW, tall / S.RefH), S.Min, S.Max)
		return { W = w, H = h, Touch = touch, Scale = k, Inset = 58, Dock = BAR.H, DockW = BAR.W, Pouch = pouch }
	end
	local SCREENS = {
		{ 812, 375, true }, { 844, 390, true }, { 932, 430, true }, { 740, 360, true }, { 667, 375, true }, { 1024, 768, true }, { 1180, 820, true },
		{ 640, 360, true }, { 780, 360, true }, { 800, 360, true }, { 854, 384, true }, { 915, 412, true }, { 960, 600, true }, { 1280, 800, true }, { 1366, 1024, true },
		{ 390, 844, true }, { 360, 740, true }, { 430, 932, true }, { 375, 667, true }, { 768, 1024, true }, { 360, 800, true }, { 412, 915, true }, { 600, 960, true }, { 800, 1280, true },
		{ 1920, 1080, false }, { 1366, 768, false }, { 1280, 720, false }, { 2560, 1080, false },
	}

	t.check(#Menu.Kinds == 6 and Menu.Kinds == Play.Kinds, "os seis jogos, na ordem do servidor")
	for n, kind in Menu.Kinds do
		local right, up = Menu.Spot(n)
		t.eq(Menu.Cell(right, up), n, "o meio do botão é dele: " .. kind)
		for a = 0, 330, 30 do -- a volta toda do botão, com uma folga de dedo
			local x, y = right + (M.R + 0.05) * math.cos(math.rad(a)), up + (M.R + 0.05) * math.sin(math.rad(a))
			t.eq(Menu.Cell(x, y), n, ("a beirada do %s a %d graus"):format(kind, a))
		end
		t.check(math.abs(right) + M.R < M.W / 2 and math.abs(up) + M.R < M.H / 2, "o botão cabe na placa: " .. kind)
		local thing = Menu.Things[kind]
		t.check(thing ~= nil and Toys.Known(thing.Thing), "o que vai em cima dele existe: " .. kind)
	end
	t.eq(Menu.Cell(M.W / 2 + 0.1, 0), nil, "fora da placa, nada")
	t.eq(Menu.Cell(0, -M.H / 2 - 0.1), nil, "embaixo da placa, nada")

	local function NOTICE(s) -- o aviso do alto da tela (o primeiro da pilha)
		local T = Config.UI.Toast
		return { X = (s.W - T.Width * s.Scale) / 2, Y = HudLayout.Of(s).CenterTop, W = T.Width * s.Scale, H = T.Height * s.Scale }
	end

	-- os retângulos se encostam?
	local function hits(a, x0, x1, y0, y1)
		return a ~= nil and x0 < a.X + a.W and x1 > a.X and y0 < a.Y + a.H and y1 > a.Y
	end
	local function box(s, place, right, up, half, tall, front)
		local x0, x1, y0, y1 = math.huge, -math.huge, math.huge, -math.huge
		for _, dx in { -half, half } do
			for _, dy in { -tall, tall } do
				local x, y, depth = Menu.Pixel(s, place, right + dx, up + dy, front)
				t.check(depth > 4, "na frente da câmera")
				x0, x1, y0, y1 = math.min(x0, x), math.max(x1, x), math.min(y0, y), math.max(y1, y)
			end
		end
		return x0, x1, y0, y1
	end
	for _, row in SCREENS do
		for bag = 0, 1 do -- sem e com a bolsinha dos decodificadores
			local s = screen(row[1], row[2], row[3], if bag == 1 then { W = 90, Kinds = 1, Up = false } else nil)
			local name = ("%dx%d%s"):format(s.W, s.H, if s.Touch then " no dedo" else "")
			local at, tall = HudLayout.Of(s), Menu.Tall(s)
			local place = Menu.Place(s, true)
			t.eq(place.High, tall, name .. ": com o celular em pé o quadro sobe para o alto")
			local small = math.huge
			for n = 1, 6 do
				local right, up = Menu.Spot(n)
				local x0, x1, y0, y1 = math.huge, -math.huge, math.huge, -math.huge
				for a = 0, 345, 15 do
					local x, y = Menu.Pixel(s, place, right + M.R * math.cos(math.rad(a)), up + M.R * math.sin(math.rad(a)), M.Front)
					x0, x1, y0, y1 = math.min(x0, x), math.max(x1, x), math.min(y0, y), math.max(y1, y)
				end
				small = math.min(small, x1 - x0, y1 - y0)
				t.check(x0 > 4 and x1 < s.W - 4 and y0 > s.Inset and y1 < s.H - 4, ("%s: o botão %d aparece inteiro (%d a %d, %d a %d)"):format(name, n, x0, x1, y0, y1))
				for _, part in { "Row", "Stats", "Dock", "Pouch", "Breath" } do
					t.check(at[part] ~= nil and not hits(at[part], x0, x1, y0, y1), ("%s: o botão %d não fica embaixo do %s da tela"):format(name, n, part))
				end
				t.check(not hits(NOTICE(s), x0, x1, y0, y1), ("%s: nem do aviso do alto (%d)"):format(name, n))
				if s.Touch then
					t.check(not hits(HudLayout.Attack(s), x0, x1, y0, y1), name .. ": nem do botão de bater")
				end
			end
			t.check(small >= (if s.Touch then 44 else 60), ("%s: cada botão com pelo menos 44 px (%.1f)"):format(name, small))
			-- as esteiras com o guardião: o corpo dele não atravessa a placa nem tapa os botões
			for n = 1, 6 do
				local right, up = Menu.Spot(n)
				local behind = 0
				for a = 0, 315, 45 do
					local x, y, z = onStage(place, right + M.R * math.cos(math.rad(a)), up + M.R * math.sin(math.rad(a)), M.Front)
					behind += if Guard.Hidden(EYE, x, y, z, 0.05, true) then 1 else 0
				end
				t.check(behind <= 1, ("%s: o guardião não tapa o botão %d (%d de 8)"):format(name, n, behind))
				local x, y, z = onStage(place, right, up, M.Front)
				t.check(not Guard.Hidden(EYE, x, y, z, 0.05, true), ("%s: nem o meio do botão %d"):format(name, n))
				t.check(not Guard.Hidden(EYE, x, y, z, 0.05), ("%s: nem o bico do tucano (%d)"):format(name, n))
			end
			local pierced = 0
			for a = -1, 1, 0.25 do
				for b = -1, 1, 0.5 do
					pierced += if Guard.Free(onStage(place, a * M.W / 2, b * M.H / 2, -0.4)) then 0 else 1
				end
			end
			t.check(pierced == 0, ("%s: o guardião não atravessa a placa (%d de 45)"):format(name, pierced))
			if tall then -- o braço e o mastro dele passam por fora dos braços do guardião e da tela
				local x, y, z = onStage(place, -M.High.Mast, 0, -0.6)
				t.check(z > 5.7 and math.sqrt((x - M.Middle) ^ 2 + z * z) < 9.6, ("%s: o mastro desce no palco, fora de tudo (%.1f, %.1f)"):format(name, x, z))
				local px = Menu.Pixel(s, place, -M.High.Mast, 0, -0.6)
				t.check(px < -4, ("%s: e fora da tela (%.0f)"):format(name, px))
			end
			-- a placa inteira, com as orelhas, contra o corredor (2 studs para cada lado da linha dele, do pé ao alto da cabeça)
			local x0, x1, y0, y1 = box(s, place, 0, M.Ears / 2, M.W / 2, (M.H + M.Ears) / 2, 0)
			local body = { X = math.huge, Y = math.huge, W = 0, H = 0 }
			do
				local a0, b0 = Menu.Pixel(s, { X = M.Eye.X, Y = 6.6, Z = 2, Yaw = -90, Tilt = 0, K = 1, High = false }, 0, 0, 0)
				local a1, b1 = Menu.Pixel(s, { X = M.Eye.X, Y = 0.8, Z = -2, Yaw = -90, Tilt = 0, K = 1, High = false }, 0, 0, 0)
				body = { X = a0, Y = b0, W = a1 - a0, H = b1 - b0 }
			end
			t.check(not hits(body, x0, x1, y0, y1), name .. ": não tapa quem corre")
			-- a moldura inteira, contra o que é da tela: nem a beirada dela entra embaixo dos botões e do dinheiro
			local a0, a1, b0, b1 = box(s, place, 0, 0, M.W / 2 + M.Frame, M.H / 2 + M.Frame, 0)
			for _, part in { "Row", "Stats", "Dock", "Breath" } do
				t.check(not hits(at[part], a0, a1, b0, b1), ("%s: a moldura não entra embaixo do %s"):format(name, part))
			end
			local under = place.Y + Menu.Shift(0, place) + (M.H / 2 + M.Ears) * place.K
			t.check(tall or under < M.Ground and under > M.Ground - 1, ("%s: sumido, nem a orelha fica de fora da grama (%.1f)"):format(name, under))
			local _, top = Menu.Pixel(s, place, 0, M.H / 2, 0)
			t.check(top >= (if tall then at.CenterTop else s.Inset - 10) - 1, name .. ": a placa fica embaixo dos recados do alto da tela (na faixa do Roblox, só a moldura)")
			-- no mundo: do lado, na grama, fora do palco e longe da esteira
			if not tall then
				local far = math.sqrt((place.X - M.Middle) ^ 2 + place.Z ^ 2)
				t.check(far >= M.Ring - 1e-6 and far < M.Ring + 4, ("%s: logo depois do palco (%.1f)"):format(name, far))
				t.check(place.Z - M.W / 2 * place.K >= M.Inner - 0.02, name .. ": longe da esteira")
				t.check(place.K <= 2.05 and place.K > 0.6, ("%s: de um tamanho que cabe na base (%.2f)"):format(name, place.K))
				t.check(place.Y - M.H / 2 * place.K > 1.2, name .. ": a placa não encosta na grama")
			else
				t.check(math.abs(place.Z) < 1e-6 and place.Y - (M.H / 2) * place.K * math.cos(math.rad(place.Tilt)) > 6.45, name .. ": por cima da cabeça dele")
				local stand = Menu.Place(s, false)
				t.check(not stand.High and stand.K == M.Stand.K, name .. ": fora da esteira ele fica no chão")
			end
		end
	end
	-- o poste: enterrado em qualquer lugar em que ele pare, e a placa gira em volta dele sem sair do pé
	for _, row in SCREENS do
		local s = screen(row[1], row[2], row[3])
		for _, place in { Menu.Beside(s), Menu.Stand() } do
			if Menu.Tall(s) and place.K ~= M.Stand.K then
				continue
			end
			t.check(place.Y - M.Pole * place.K < M.Ground - 0.2, ("%dx%d: o poste chega no chão"):format(s.W, s.H))
			local x, z = Menu.Pole(place)
			t.check(math.abs(math.sqrt((place.X - x) ^ 2 + (place.Z - z) ^ 2) - M.Back * place.K) < 1e-6, "atrás do meio da placa")
			for yaw = -180, 170, 10 do
				local turned = Menu.Turned(place, yaw)
				local x2, z2 = Menu.Pole(turned)
				t.check(math.abs(x2 - x) < 1e-6 and math.abs(z2 - z) < 1e-6 and turned.Yaw == yaw and turned.Y == place.Y, "o poste não anda quando a placa gira")
				-- girada para qualquer lado, ela continua longe da lona
				local a = math.rad(yaw)
				for _, side in { -1, 1 } do
					local cz = turned.Z + side * M.W / 2 * place.K * math.sin(a)
					t.check(cz > 3.4, ("%dx%d virada a %d: a ponta da placa não chega na lona (%.1f)"):format(s.W, s.H, yaw, cz))
				end
			end
			local same = Menu.Turned(place, place.Yaw)
			t.check(math.abs(same.X - place.X) < 1e-6 and math.abs(same.Z - place.Z) < 1e-6, "sem girar, no lugar")
		end
	end
	local stand = Menu.Stand()
	t.check(math.sqrt((stand.X - M.Middle) ^ 2 + stand.Z ^ 2) >= M.Ring - 0.2 and stand.Z - M.W / 2 >= M.Inner, "o de quem passa também fica fora do palco")

	---------------------------------------------------------------------
	-- o controle, o botão que afunda, o quadro que sobe
	---------------------------------------------------------------------
	t.eq(Menu.Next(1, 1, 0), 2)
	t.eq(Menu.Next(3, 1, 0), 3, "na ponta, fica")
	t.eq(Menu.Next(2, 0, -1), 5, "para baixo")
	t.eq(Menu.Next(5, 0, 1), 2, "para cima")
	t.eq(Menu.Next(4, -1, -1), 4)
	-- as teclas do controle: em cima da lona os lados chamam o quadro (1) e, escolhendo, o alto, o baixo, A e B também são dele (2)
	t.eq(Menu.Pad(true, false, false), 1, "na lona, os lados chamam o quadro")
	t.eq(Menu.Pad(true, false, true), 2, "escolhendo, A aperta e B larga")
	for _, choosing in { false, true } do
		t.eq(Menu.Pad(true, true, choosing), 0, "com uma janela aberta as teclas são dela, mesmo no meio da escolha")
		t.eq(Menu.Pad(false, false, choosing), 0, "fora da lona (ou sem controle), nenhuma")
		t.eq(Menu.Pad(false, true, choosing), 0)
	end
	local picker = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/TreadmillPicker.luau")
	t.check(string.find(picker, "Menu.Pad(on, PanelKit.IsOpen() or GuiService.SelectedObject ~= nil, ", 1, true) ~= nil, "e é a tela que diz se há janela")
	local D = M.Press
	local whole = D.Down + D.Hold + D.Back
	t.eq(Menu.Dip(0), 0)
	t.eq(Menu.Dip(whole), 0)
	local deep, over, last = 0, 0, 0
	for i = 0, 200 do
		local v = Menu.Dip(i / 200 * whole)
		deep, over = math.max(deep, v), math.min(over, v)
		t.check(math.abs(v - last) < 0.25, "o botão não pula de um quadro para o outro")
		last = v
	end
	t.eq(deep, 1, "afunda até o fundo")
	t.check(over < -0.05 and over > -0.3, "e volta passando um pouquinho")
	t.check(Menu.Shake(0) == 0 and Menu.Shake(M.Deny.Time) == 0 and math.abs(Menu.Shake(M.Deny.Time / 12)) > 0.5, "o quadro dos outros balança e para")
	for n = 1, 6 do
		t.eq(Menu.Wave(n, 0), 0)
		t.check(Menu.Wave(n, (n - 1) * M.Wave.Each + M.Wave.Time / 2) > 0.99, "o convite: um depois do outro")
	end
	t.eq(Menu.Wave(6, 5 * M.Wave.Each + M.Wave.Time), 0)
	for _, high in { false, true } do
		local place = Menu.Stand()
		place.High = high
		t.check(math.abs(Menu.Shift(1, place)) < 1e-9, "no lugar")
		local gone = Menu.Shift(0, place)
		t.check(if high then gone == M.Hoist else place.Y + gone + (M.H / 2 + M.Ears) * place.K < M.Ground, "sumido: em cima da tela ou embaixo da grama")
	end

	---------------------------------------------------------------------
	-- a placa em blocos
	---------------------------------------------------------------------
	local seen = {}
	for _, piece in Menu.Rows() do
		seen[piece.Part] = (seen[piece.Part] or 0) + 1
		t.check(#piece.Size == 3 and #piece.At == 6 and #piece.Color == 3, "peça inteira: " .. piece.Part)
		if not string.find(piece.Part, "Lado$") and not string.find(piece.Part, "Alta$") then
			t.check(math.abs(piece.At[1]) <= M.W / 2 + 0.2 and math.abs(piece.At[2]) <= M.H / 2 + 1.2, "dentro da placa: " .. piece.Part)
		end
	end
	for _, part in { "Quadro", "Moldura", "Claro", "Aro", "AroMedalha", "Coroa", "PosteLado", "BracoAlta" } do
		t.check((seen[part] or 0) >= 1 and seen[part] <= 4, "a peça existe, e são poucas: " .. part)
	end
end
