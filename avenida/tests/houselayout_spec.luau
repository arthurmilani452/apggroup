--[[
	HouseLayout (Task 16, spec A.6b): a planta das casas das bases, a fonte única para o PlotBuilder (Hitbox dos móveis
	grandes e luzes) e para o Blender (avenida/art/blender/CasasBase.py). Puro: roda no Lune e dentro do Roblox
	(game_check). O que o PlotBuilder faz com ela e a casa em blocos estão no plotbuilder_spec.
	- o que a spec pede em cada nível e cada nível mais rico que o anterior;
	- todo móvel dentro das paredes e abaixo do teto do térreo, sem dois se cruzando (o baixinho, tapete ou piso, pode ficar
	  embaixo de outro);
	- nenhum móvel nas áreas livres: o vão e o giro da porta, o caminho da porta até o cofre, o cofre e as travas;
	- a escada do Sobrado é uma rampa que vai do piso ao teto; as luzes ficam dentro da casa (ou na varanda).
]]

local EPS = 1e-6

local function overlap(a0: number, a1: number, b0: number, b1: number): boolean
	return math.min(a1, b1) - math.max(a0, b0) > EPS
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local L = t.require("ReplicatedStorage/Shared/HouseLayout")
	local Look = Config.PlotLook

	-- o que a spec A.6b pede (nome -> mínimo)
	local NEED = {
		[1] = { Colchao = 1, Caixote = 1, Fogareiro = 1, Lampiao = 1 },
		[2] = { Sofa = 1, TV = 1, Mesa = 1, Cama = 1 },
		[3] = { Sofa = 1, TV = 1, Tapete = 1, Geladeira = 1, Fogao = 1, Cama = 1, GuardaRoupa = 1 },
		[4] = { Sofa = 1, TV = 1, Tapete = 1, Geladeira = 1, Fogao = 1, Cama = 1, GuardaRoupa = 1, Escada = 1 },
	}
	local FACING = { ["+z"] = true, ["-z"] = true, ["+x"] = true, ["-x"] = true }

	t.eq(L.Vault[1], 0, "o cofre no meio da porta")
	t.check(L.Vault[2] < -6, "o cofre dentro da casa, atrás da porta")
	t.check(L.GlassAlpha > 0 and L.GlassAlpha < Config.Combat.SeeThrough, "vidro transparente")
	local last = 0
	for lv = 1, 4 do
		local sh = L.Shell(lv)
		local look = Look.House[lv]
		local label = "casa " .. lv
		t.eq(sh.W, look.W, label .. ": largura do Config")
		t.eq(sh.D, look.D, label .. ": fundo do Config")
		t.check(math.abs(sh.Front + Config.Plots.PieceGap) < EPS, label .. ": fachada 0,05 atrás da âncora Door")
		t.check(math.abs(sh.Back - (sh.Front - look.D)) < EPS, label .. ": fundo")
		local x0, x1, z0, z1 = sh.Inside[1], sh.Inside[2], sh.Inside[3], sh.Inside[4]
		t.check(L.Vault[2] > z0 + 3 and L.Vault[2] < z1 - 6, label .. ": o cofre dentro da casa")
		local items = L.Items[lv]
		t.check(items ~= nil and #items > 0, label .. ": móveis")
		if not items then
			continue
		end
		t.check(#items > last, ("%s: %d móveis, mais que o nível de baixo (%d)"):format(label, #items, last))
		last = #items
		local count = {}
		for _, it in items do
			count[it.Name] = (count[it.Name] or 0) + 1
		end
		for name, n in NEED[lv] do
			t.check((count[name] or 0) >= n, ("%s: falta %s"):format(label, name))
		end
		local zones = L.Clear(lv)
		local names = {}
		for _, z in zones do
			names[z.Name] = z
		end
		for _, n in { "Porta", "GiroPorta", "Caminho", "Cofre", "Travas" } do
			t.check(names[n] ~= nil, label .. ": área livre " .. n)
		end
		-- o caminho vai da porta até a frente do cofre, na largura da porta
		local path, vault = names.Caminho, names.Cofre
		if path and vault then
			t.check(path.Min[1] <= -sh.DoorWidth / 2 and path.Max[1] >= sh.DoorWidth / 2, label .. ": caminho na largura da porta")
			t.check(math.abs(path.Min[3] - vault.Max[3]) < EPS and path.Max[3] >= z1 - 0.3 - EPS, label .. ": caminho da porta até o cofre")
			t.check(vault.Min[1] <= L.Vault[1] - 2.6 and vault.Max[1] >= L.Vault[1] + 2.6, label .. ": cofre e tapete livres em x")
			t.check(vault.Min[3] <= L.Vault[2] - 2.1 and vault.Max[3] >= L.Vault[2] + 2.9, label .. ": cofre e tapete livres em z")
		end
		local ceiling = sh.Ceiling - sh.FloorTop
		local boxes = {}
		for i, it in items do
			local name = ("%s: %s #%d"):format(label, it.Name, i)
			t.check(#it.Size == 3 and it.Size[1] > 0 and it.Size[2] > 0 and it.Size[3] > 0, name .. ": tamanho")
			t.check(FACING[it.Facing] == true, name .. ": Facing " .. tostring(it.Facing))
			local sx, sy, sz = it.Size[1], it.Size[2], it.Size[3]
			local b = { it.X - sx / 2, it.X + sx / 2, it.Y, it.Y + sy, it.Z - sz / 2, it.Z + sz / 2 }
			t.check(b[1] >= x0 - EPS and b[2] <= x1 + EPS and b[5] >= z0 - EPS and b[6] <= z1 + EPS,
				("%s: fora das paredes (x %.2f..%.2f, z %.2f..%.2f)"):format(name, b[1], b[2], b[5], b[6]))
			t.check(b[3] >= -EPS and b[4] <= ceiling + EPS, ("%s: fora do piso ao teto (y %.2f..%.2f)"):format(name, b[3], b[4]))
			local c, size = L.Box(lv, it)
			t.check(math.abs(c[2] - (sh.FloorTop + it.Y + sy / 2)) < EPS and size[2] == sy, name .. ": Box no frame")
			local flat = sy <= L.Flat
			if flat then
				t.check(not it.Solid, name .. ": baixinho não colide")
			else
				table.insert(boxes, { name = name, b = b })
				for _, z in zones do
					local hit = overlap(b[1], b[2], z.Min[1], z.Max[1])
						and overlap(sh.FloorTop + b[3], sh.FloorTop + b[4], z.Min[2], z.Max[2])
						and overlap(b[5], b[6], z.Min[3], z.Max[3])
					t.check(not hit, name .. ": dentro da área livre " .. z.Name)
				end
			end
			if it.Ramp then
				t.check(it.Name == "Escada" and it.Solid, name .. ": só a escada é rampa (e colide)")
				t.check(math.abs(b[4] - ceiling) < EPS, name .. ": a escada vai até o teto")
				t.check(FACING[it.Ramp] == true, name .. ": lado da rampa")
			end
		end
		for i = 1, #boxes do
			for j = i + 1, #boxes do
				local a, b = boxes[i].b, boxes[j].b
				local hit = overlap(a[1], a[2], b[1], b[2]) and overlap(a[3], a[4], b[3], b[4]) and overlap(a[5], a[6], b[5], b[6])
				t.check(not hit, boxes[i].name .. " cruza " .. boxes[j].name)
			end
		end
		-- luzes: a da varanda (fora, na frente) e pelo menos uma dentro, até 3 por casa
		local lights = L.Lights[lv]
		t.check(lights ~= nil and #lights >= 2 and #lights <= 3, label .. ": luzes")
		for k, l in lights or {} do
			if k == 1 then
				t.check(l.Name == "Varanda" and l.Z > sh.Front and l.Y > sh.DoorTop, label .. ": a lâmpada da varanda")
			else
				t.check(l.X > x0 and l.X < x1 and l.Z > z0 and l.Z < z1 and l.Y > sh.FloorTop and l.Y < sh.Ceiling, label .. ": luz " .. l.Name .. " dentro")
			end
		end
	end
end
