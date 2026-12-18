--[[
	alarm_fx_spec: o alarme da loja com cara de filme (parte D, Task 9 do plano 2026-12-17-avenida-fase3-parteD-roubo).
	  - RobberyRules.Inside(caixa, ponto): dentro, fora e na parede (a face da caixa conta como dentro; um fio além, fora),
	    a caixa girada (a loja do outro lado da avenida) e entrada ruim (false, sem erro);
	  - Config.FX.Siren.Tint (a cor das luzes da loja no alarme) e Config.FX.ScreenEdge (a borda vermelha da tela: o pulso
	    nunca pisca rápido e, com gráficos baixos, é um pulso calmo e mais fraco);
	  - a caixa de cada loja no lugar gerado (a união das peças fantasmas da pasta Rooms, como a tela calcula): o caixa, os
	    postos dos seguranças e os lugares dos itens dentro; a luz de alarme no telhado, a porta dos fundos e a calçada da
	    frente fora;
	  - o Siren do FX (luzes da loja vermelhas e de volta, farol girando, FX.AlarmedShops), o ShopAlarmEdge (a borda, pelo
	    RobberyRules.Inside, sem pegar clique) e o ClientMain (num pcall com substituto, como os outros enfeites), pelo texto do
	    código.
	Usa o Lune (@lune/roblox para CFrame, Vector3 e o lugar): não roda dentro do game_check.
]]
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local CF = roblox.CFrame
local V3 = roblox.Vector3

return function(t)
	local R = t.require("ReplicatedStorage/Shared/RobberyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	-------------------------------------------------------------------
	-- RobberyRules.Inside
	-------------------------------------------------------------------
	t.check(type(R.Inside) == "function", "RobberyRules.Inside existe")
	local box = { CFrame = CF.new(10, 5, -20), Size = V3.new(8, 4, 6) } -- de x 6 a 14, y 3 a 7, z -23 a -17
	t.eq(R.Inside(box, V3.new(10, 5, -20)), true, "o meio está dentro")
	t.eq(R.Inside(box, V3.new(13.5, 3.2, -17.4)), true, "perto do canto, ainda dentro")
	t.eq(R.Inside(box, V3.new(30, 5, -20)), false, "longe em x: fora")
	t.eq(R.Inside(box, V3.new(10, 12, -20)), false, "em cima (no telhado): fora")
	t.eq(R.Inside(box, V3.new(10, 5, -40)), false, "longe em z: fora")
	t.eq(R.Inside(box, V3.new(10, 2.9, -20)), false, "embaixo do piso: fora")
	-- na parede: a face conta como dentro; um fio além, fora (em cada eixo)
	t.eq(R.Inside(box, V3.new(14, 5, -20)), true, "na parede de x (face): dentro")
	t.eq(R.Inside(box, V3.new(6, 5, -20)), true, "na parede do outro lado de x: dentro")
	t.eq(R.Inside(box, V3.new(10, 5, -17)), true, "na parede de z: dentro")
	t.eq(R.Inside(box, V3.new(10, 7, -20)), true, "no teto: dentro")
	t.eq(R.Inside(box, V3.new(14.05, 5, -20)), false, "um fio além da parede de x: fora")
	t.eq(R.Inside(box, V3.new(10, 5, -16.95)), false, "um fio além da parede de z: fora")
	t.eq(R.Inside(box, V3.new(14, 7, -17)), true, "no canto (três faces): dentro")
	-- caixa girada 90 graus em Y: o lado comprido (x da caixa, 8) fica ao longo do z do mundo
	local turned = { CFrame = CF.new(0, 0, 0) * CF.Angles(0, math.rad(90), 0), Size = V3.new(8, 2, 2) }
	t.eq(R.Inside(turned, V3.new(0, 0, 3.5)), true, "girada: 3,5 ao longo do lado comprido, dentro")
	t.eq(R.Inside(turned, V3.new(3.5, 0, 0)), false, "girada: 3,5 ao longo do lado curto, fora")
	t.eq(R.Inside(turned, V3.new(0, 0, 4)), true, "girada: na parede, dentro")
	-- uma peça (qualquer coisa com CFrame e Size) também serve de caixa
	local part = roblox.Instance.new("Part")
	part.CFrame = CF.new(1, 1, 1)
	part.Size = V3.new(2, 2, 2)
	t.eq(R.Inside(part, V3.new(1.5, 1.5, 1.5)), true, "uma peça como caixa")
	-- entrada ruim: false, sem erro
	for label, args in
		{
			["sem caixa"] = { nil, V3.new(0, 0, 0) },
			["sem ponto"] = { box, nil },
			["caixa sem Size"] = { { CFrame = CF.new() }, V3.new(0, 0, 0) },
			["caixa sem CFrame"] = { { Size = V3.new(2, 2, 2) }, V3.new(0, 0, 0) },
			["ponto que não é Vector3"] = { box, { X = 10, Y = 5, Z = -20 } },
		}
	do
		local ok, inside = pcall(R.Inside, args[1], args[2])
		t.check(ok and inside == false, "entrada ruim (" .. label .. "): false sem erro")
	end

	-------------------------------------------------------------------
	-- Config
	-------------------------------------------------------------------
	local S = Config.FX.Siren
	local function isColor(c: any): boolean
		if type(c) ~= "table" or #c ~= 3 then
			return false
		end
		for _, v in c do
			if type(v) ~= "number" or v < 0 or v > 255 or v % 1 ~= 0 then
				return false
			end
		end
		return true
	end
	t.check(isColor(S.Tint), "Config.FX.Siren.Tint é {r, g, b}")
	t.check(isColor(S.Tint) and S.Tint[1] >= 200 and S.Tint[2] <= 80 and S.Tint[3] <= 80, "Tint é vermelho")
	t.check(type(S.Shaft) == "number" and S.Shaft > 0 and type(S.ShaftWidth) == "number" and S.ShaftWidth > 0,
		"o facho do farol: Shaft e ShaftWidth")
	local E = Config.FX.ScreenEdge
	t.check(type(E) == "table", "Config.FX.ScreenEdge existe")
	if type(E) == "table" then
		t.check(isColor(E.Color) and E.Color[1] >= 200, "a borda é vermelha")
		t.check(type(E.Width) == "number" and E.Width > 0 and E.Width <= 0.3, "Width: até 30% do lado menor da tela")
		t.check(type(E.Bright) == "number" and type(E.Dim) == "number" and 0 <= E.Bright and E.Bright < E.Dim and E.Dim <= 1,
			"Bright (o pico) mais forte que Dim (o vale), em transparência")
		-- nunca pisca rápido: um pulso inteiro leva pelo menos 0,5 s (2 por segundo, abaixo dos 3 do limite de fotossensibilidade)
		t.check(type(E.Period) == "number" and E.Period >= 0.5, "Period: no máximo 2 pulsos por segundo")
		-- gráficos baixos: um pulso calmo (2 s ou mais) e mais fraco
		t.check(type(E.LowPeriod) == "number" and E.LowPeriod >= 2 and E.LowPeriod >= E.Period, "LowPeriod: pulso calmo")
		t.check(type(E.LowBright) == "number" and E.LowBright >= E.Bright and E.LowBright < E.Dim, "LowBright: mais fraca")
		t.check(type(E.Fade) == "number" and E.Fade > 0 and E.Fade <= 1, "Fade")
		-- algumas vezes por segundo
		t.check(type(E.Check) == "number" and E.Check > 0 and E.Check <= 0.5, "Check: de 2 a algumas vezes por segundo")
		t.check(type(E.DisplayOrder) == "number" and E.DisplayOrder < Config.UI.Panel.DisplayOrder,
			"a borda fica abaixo dos painéis")
	end

	-------------------------------------------------------------------
	-- A caixa de cada loja no lugar gerado: a união da pasta Rooms (a mesma conta do ShopAlarmEdge)
	-------------------------------------------------------------------
	local game = roblox.deserializePlace(t.readFile(PLACE))
	local shops = game:GetService("Workspace"):FindFirstChild("Shops")
	t.check(shops ~= nil, "Workspace.Shops existe")
	local function union(parts: { any }): any
		local lo, hi = nil, nil
		for _, p in parts do
			local h = p.Size / 2
			for _, sx in { -1, 1 } do
				for _, sy in { -1, 1 } do
					for _, sz in { -1, 1 } do
						local c = p.CFrame:PointToWorldSpace(V3.new(sx * h.X, sy * h.Y, sz * h.Z))
						lo = if lo then V3.new(math.min(lo.X, c.X), math.min(lo.Y, c.Y), math.min(lo.Z, c.Z)) else c
						hi = if hi then V3.new(math.max(hi.X, c.X), math.max(hi.Y, c.Y), math.max(hi.Z, c.Z)) else c
					end
				end
			end
		end
		return if lo then { CFrame = CF.new((lo + hi) / 2), Size = hi - lo } else nil
	end
	local count = 0
	for _, shop in (if shops then shops:GetChildren() else {}) do
		local id = shop:GetAttribute("ShopId")
		if not id then
			continue
		end
		count += 1
		local rooms = shop:FindFirstChild("Rooms")
		local parts = {}
		for _, name in { "SalesFloor", "DisplayArea", "BackRoom" } do
			local p = rooms and rooms:FindFirstChild(name)
			t.check(p ~= nil and p:IsA("BasePart"), id .. ": Rooms/" .. name)
			if p then
				table.insert(parts, p)
			end
		end
		local shopBox = union(parts)
		if not shopBox then
			continue
		end
		local register = shop:FindFirstChild("Register")
		t.check(register and R.Inside(shopBox, register.CFrame.Position), id .. ": o caixa dentro da loja")
		for _, post in shop:FindFirstChild("GuardPosts"):GetChildren() do
			t.check(R.Inside(shopBox, post.CFrame.Position), id .. ": o posto " .. post.Name .. " dentro da loja")
		end
		for _, spot in shop:FindFirstChild("LootSpots"):GetChildren() do
			t.check(R.Inside(shopBox, spot.CFrame.Position), id .. ": o lugar do item " .. tostring(spot:GetAttribute("Item")) .. " dentro")
		end
		local alarm = shop:FindFirstChild("Alarm")
		t.check(alarm ~= nil and alarm:FindFirstChildWhichIsA("Light") ~= nil, id .. ": a peça Alarm com a luz")
		t.check(alarm and not R.Inside(shopBox, alarm.CFrame.Position), id .. ": a luz de alarme (no telhado) fora da caixa")
		local back = shop:FindFirstChild("BackDoor")
		t.check(back and not R.Inside(shopBox, back.CFrame.Position), id .. ": a porta dos fundos (por fora) fora da caixa")
		-- a calçada da frente: do caixa para a pista (z = 0), 4 studs depois da frente da loja (|z| = 24)
		if register then
			local side = if register.CFrame.Position.Z > 0 then 1 else -1
			local street = V3.new(register.CFrame.Position.X, register.CFrame.Position.Y, side * 20)
			t.check(not R.Inside(shopBox, street), id .. ": a calçada da frente fora da caixa")
		end
		-- o teto da caixa é o das paredes (o jogador pulando lá dentro continua dentro; no telhado, fora)
		t.check(shopBox.Size.Y >= 12 and shopBox.Size.Y <= 24, id .. ": a caixa vai do piso ao teto")
	end
	t.eq(count, 5, "as 5 lojas no lugar")

	-------------------------------------------------------------------
	-- O código da tela (texto)
	-------------------------------------------------------------------
	local SPS = "avenida/src/StarterPlayer/StarterPlayerScripts/"
	local fx = t.readFile(SPS .. "FX.luau")
	local siren = string.match(fx, "\nhandlers%.Siren = function.-\nend\n") or ""
	t.check(siren ~= "", "FX: handlers.Siren existe")
	t.check(string.find(fx, "cfg.Tint", 1, true) ~= nil or string.find(fx, "Siren.Tint", 1, true) ~= nil,
		"FX: as luzes da loja na cor do Config.FX.Siren.Tint")
	t.check(string.find(fx, 'GetPropertyChangedSignal("Color")', 1, true) ~= nil,
		"FX: a cor de volta é a mais nova (a luz que outro código pinta no meio do alarme)")
	t.check(string.find(fx, "function FX.AlarmedShops", 1, true) ~= nil, "FX.AlarmedShops (a borda da tela lê)")
	t.check(string.find(fx, "ShopId", 1, true) ~= nil, "FX: a loja é o ancestral com ShopId")

	local edge = t.readFile(SPS .. "ShopAlarmEdge.luau")
	t.check(string.find(edge, "RobberyRules.Inside", 1, true) ~= nil, "ShopAlarmEdge usa o RobberyRules.Inside")
	t.check(string.find(edge, "FX.AlarmedShops", 1, true) ~= nil, "ShopAlarmEdge confere só as lojas com alarme")
	t.check(string.find(edge, '"Rooms"', 1, true) ~= nil, "ShopAlarmEdge: a caixa da loja vem da pasta Rooms")
	t.check(string.find(edge, "LowPeriod", 1, true) ~= nil and string.find(edge, "LowGfx", 1, true) ~= nil,
		"ShopAlarmEdge: pulso calmo com gráficos baixos")
	t.check(string.find(edge, "Active%s*=%s*true") == nil and string.find(edge, "Modal%s*=%s*true") == nil,
		"ShopAlarmEdge não pega clique nem toque")

	local main = t.readFile(SPS .. "ClientMain.client.luau")
	t.check(string.find(main, 'require(script.Parent:WaitForChild("ShopAlarmEdge"))', 1, true) ~= nil,
		"ClientMain carrega o ShopAlarmEdge")
	t.check(string.find(main, "ShopAlarmEdge = { Start = function() end }", 1, true) ~= nil,
		"ClientMain: se o ShopAlarmEdge falhar ao carregar, entra um substituto vazio")
	t.check(string.find(main, "ShopAlarmEdge = ShopAlarmEdge.Start", 1, true) ~= nil,
		"ClientMain liga o ShopAlarmEdge com os outros enfeites (cada um num pcall)")
end
