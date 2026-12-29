--[[
	PRÓXIMO ANDAR À VISTA (Shared/ScaffoldRules e ScaffoldLook): a etapa que o servidor publica, onde a obra fica em cada um dos 30 níveis (em cima do que já está de pé, sem
	bater na coroa nem tapá-la de quem está na praça), as cores, a queda da fileira, e as peças simples do mesmo tamanho e com os mesmos rótulos do modelo do Blender.
	A tela é o obra_tela_spec; no servidor do Roblox, tools/smoke/obra_check.py.
]]
return function(t)
	local serde = require("@lune/serde")
	local function load(name)
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Rules, Look, Levels, Book, Config = load("ScaffoldRules"), load("ScaffoldLook"), load("LevelRules"), load("LevelBook"), load("Config")
	local COSTS, N = Config.Farm.Costs, Rules.Steps

	-- A ETAPA ------------------------------------------------------------------------------------------------------------------
	t.check(N >= 5 and N <= 8, "poucas etapas")
	for level = 1, 29 do
		local cost, last = COSTS[level + 1], -1
		for share = 0, 130 do
			local stage = Rules.Stage({ Farm = level, Wallet = math.floor(cost * share / 100) })
			t.check(stage ~= nil and stage % 1 == 0 and stage >= last and stage <= N, "nível " .. level .. ": mais dinheiro nunca tira fileira")
			last = stage
		end
		t.eq(Rules.Stage({ Farm = level, Wallet = 0 }), 0, "sem dinheiro, só o andaime")
		t.eq(Rules.Stage({ Farm = level, Wallet = math.min(cost - 1, cost * 0.9999999) }), N - 1, "nível " .. level .. ": falta um nada: ainda não está pronta")
		t.eq(Rules.Stage({ Farm = level, Wallet = cost }), N, "nível " .. level .. ": dá para comprar: pronta")
		t.eq(Rules.Stage({ Farm = level, Wallet = 1e30 }), N, "e com dinheiro sobrando, também")
	end
	t.eq(Rules.Stage({ Farm = 8, Wallet = COSTS[9] * 0.2 }), 1, "20% do preço")
	t.eq(Rules.Stage({ Farm = 8, Wallet = COSTS[9] * 0.6 }), 3, "60% do preço")
	t.eq(Rules.Stage({ Farm = 30, Wallet = 1e30 }), nil, "no último nível não há obra")
	for _, odd in { false, 7, "x", {}, { Farm = 5 }, { Farm = 5, Wallet = "muito" }, { Farm = 5, Wallet = 0 / 0 } } :: { any } do
		t.eq(Rules.Stage(odd), nil, "save torto: nada, e nenhum erro")
	end
	t.eq(Rules.Stage({ Farm = 5, Wallet = -40 }), 0, "carteira negativa: a obra vazia")
	t.eq(Rules.Stage({ Wallet = 0 }), 0, "sem o nível: o primeiro")
	local ficha = load("NeighborRules").Record(7, "Fulano", { Wallet = 5000, House = 2, Farm = 3, PlayTime = 4000, Stats = { Delivered = 12 } }, 4000, 1798400000)
	t.eq(Rules.Stage(ficha), nil, "a ficha de quem está fora do jogo não tem carteira: a casa dele não tem obra")

	-- O LUGAR ------------------------------------------------------------------------------------------------------------------
	t.eq(Rules.Place(30), nil, "no último nível, nenhum lugar")
	t.eq(Rules.Tones(30), nil, "nem cor")
	local crown = Config.Crown
	local CrownRules = load("CrownRules")
	for level = 1, 29 do
		local at, label = Rules.Place(level), "nível " .. level
		t.check(at ~= nil, label .. ": tem obra")
		if Levels.IsTower(level) then
			local mass = Levels.Masses(level, -2)[2]
			t.check(math.abs(at.Y - mass[3]) < 1e-6 and at.Z == Book.Tower.Z and at.X == 0 and at.Scale == 1, label .. ": em cima da laje do prédio, no meio dele")
			-- a parede de tijolo cai em cima da parede do prédio (a mureta e as ameias do telhado ficam dentro dela)
			t.check(Look.Wall[1] > Book.Tower.W / 2 + 1 and Look.Wall[1] - Look.Thick < Book.Tower.W / 2 and Look.Wall[2] > Book.Tower.D / 2 + 1 and Look.Wall[2] - Look.Thick < Book.Tower.D / 2, "a parede da obra é a do prédio")
		else
			t.check(at.Lifts == (if level == 1 then 1 else 0), label .. ": os lances de baixo")
			local foot = at.Y + (Rules.Foot - at.Lifts * (Rules.Top - Rules.Foot)) * at.Scale
			local floor = if level == 1 then 0 else Book.Tower.Floor * (level - 1)
			t.check(foot > floor - (if level == 1 then 4.2 else 2.6) and foot < floor + 0.7, label .. ": os pés no que já existe, não no ar: " .. foot)
			t.check(at.Z + (Look.Post[2] + 0.7) * at.Scale < -2 - 0.95 * Config.PlotLook.House[1].D, label .. ": atrás do barraco, sem entrar no telhado dele")
		end
		local high = at.Y + (Rules.Top + 7) * at.Scale
		t.check(high < load("HomeLayout").Up - 30, label .. ": longe da casa por dentro, lá no alto: " .. high)

		-- a coroa da avenida (CrownFX.Seat): nunca encosta na obra, e de quem está no meio da praça ela aparece inteira por cima da parede pronta
		local roof = Levels.Roof(level)
		local seat = if roof > 0 then crown.Seat[#crown.Seat] else crown.Seat[1]
		local size = if roof > 0 then CrownRules.Size(seat[3], roof) else seat[3]
		local y, z = roof + seat[1] + Rules.Crown(level), if roof > 0 then Book.Tower.Z else -2 + seat[2]
		local RIM = 5.28 * size
		if roof > 0 then
			t.check(RIM < Look.Wall[2] - Look.Thick or y > at.Y + Rules.Top + 2, label .. ": a coroa cabe dentro da obra, ou fica acima dela")
			local wall, front = at.Y + N * Rules.High, at.Z + Look.Wall[2]
			local eye, far = 6, 160
			local line = wall + (front - z) * (wall - eye) / (far - front) -- até onde a parede tapa, na linha da coroa
			t.check(line < y + 0.1, ("%s: da praça se vê a coroa: a parede tapa até %.1f e o pé dela está em %.1f"):format(label, line, y))
			t.check(Rules.Crown(level) < 9, label .. ": a coroa sobe pouco: " .. Rules.Crown(level))
		else
			t.eq(Rules.Crown(level), 0, label .. ": e não sai do lugar")
			t.check(z - RIM > at.Z + (Look.Post[2] + 1.6) * at.Scale, label .. ": a coroa fica na frente da obra, sem encostar")
		end
	end

	-- o palete do quintal: do lado da porta, fora do caminho e de tudo o que já mora ali
	local P = Rules.Pallet
	local half = 2.4 * P.Scale + 0.6
	t.check(P.X - half > Book.Porch.Side[1], "fora das colunas da portaria")
	t.check(P.Z - half > Book.Tower.Z + Book.Tower.D / 2, "na frente da parede do prédio")
	t.check(P.X + half < 25, "dentro do muro")
	local kx, kz = load("HomeGuardRules").Kennel()
	t.check(math.abs(kx - P.X) > half + 4 or math.abs(kz - P.Z) > half + 4, "longe da casinha do cachorro")
	local T = load("TreasureBook").At
	t.check(math.abs(T.X - P.X) > 12, "do outro lado do mostruário")

	-- AS CORES -----------------------------------------------------------------------------------------------------------------
	local function apart(a, b)
		return math.abs(a[1] - b[1]) + math.abs(a[2] - b[2]) + math.abs(a[3] - b[3])
	end
	for level = 1, 29 do
		local tones, ore = Rules.Tones(level), Levels.Ore(level + 1)
		t.eq(tones.Body, ore.Tone[2], "nível " .. level .. ": o tijolo é o do minério que vem")
		t.check(apart(tones.Body, tones.Ribbon) > 90 and apart(tones.Ribbon, tones.Knot) > 60, "nível " .. level .. ": a fita aparece no meio dos tijolos")
		t.check(apart(tones.Body, tones.Tube) > 90, "nível " .. level .. ": os canos também")
	end

	-- A CHEGADA ----------------------------------------------------------------------------------------------------------------
	local F = Rules.Fall
	t.eq(Rules.Drop(0), F.High, "sai do alto")
	t.eq(Rules.Drop(F.Time + F.Rest), 0, "assenta")
	t.eq(Rules.Drop(math.huge), 0, "e fica")
	local last, hop = F.High, 0
	for i = 1, 200 do
		local time = i / 200 * (F.Time + F.Rest)
		local y = Rules.Drop(time)
		t.check(y >= -1e-9 and math.abs(y - last) < 0.12, "sem furar a de baixo nem dar salto")
		last = y
		hop = if time > F.Time then math.max(hop, y) else hop
	end
	t.check(hop > 0.3 and hop < 0.6, "um pulinho curto")
	t.check(F.Time + F.Rest + N * F.Gap + Rules.Grow < 2.5, "a obra inteira em menos de 2,5 s")
	t.eq(Rules.Pop(Rules.Grow), 1)
	t.eq(Rules.Pop(math.huge), 1)
	local most = 0
	for i = 0, 100 do
		most = math.max(most, Rules.Pop(i / 100 * Rules.Grow))
	end
	t.check(most > 1.02 and most < 1.2, "passa só um pouco do tamanho")
	for i = 1, N do
		local y, turned = Rules.Row(i)
		t.check(math.abs(y - (i - 1) * Rules.High) < 1e-9 and turned == (i % 2 == 0), "uma em cima da outra, uma sim outra não de costas")
	end
	t.check(N * Rules.High < Rules.Top - 1.25, "a parede pronta não passa do cano do alto")
	t.check(Rules.Far(true) < Rules.Far(false), "nos gráficos leves, só de mais perto")

	-- AS PEÇAS SIMPLES E O MODELO ----------------------------------------------------------------------------------------------
	local rows = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end
	for _, name in Look.Names() do
		local row, list = rows[name], Look.Get(name)
		t.check(row ~= nil and row.pivot == true, name .. ": o modelo existe, com a Pivot")
		t.check(type(Config.Models[name]) == "number", name .. ": tem lugar no Config.Models")
		local drawn, plain = {}, {}
		for _, part in row.parts do
			drawn[string.match(part, "^[^_]+")] = true
		end
		local lo, hi = { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge }
		for _, p in list do
			plain[p.Label] = true
			-- a caixa da peça girada (CFrame.Angles: X, depois Y, depois Z)
			local a, b, c = math.rad(p.Turn[1]), math.rad(p.Turn[2]), math.rad(p.Turn[3])
			local ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
			local m = { { cb * cc, -cb * sc, sb }, { ca * sc + sa * sb * cc, ca * cc - sa * sb * sc, -sa * cb }, { sa * sc - ca * sb * cc, sa * cc + ca * sb * sc, ca * cb } }
			for k = 1, 3 do
				local reach = (math.abs(m[k][1]) * p.Size[1] + math.abs(m[k][2]) * p.Size[2] + math.abs(m[k][3]) * p.Size[3]) / 2
				lo[k], hi[k] = math.min(lo[k], p.At[k] - reach), math.max(hi[k], p.At[k] + reach)
			end
		end
		drawn.Pivot = nil
		for label in drawn do
			t.check(plain[label], name .. ": falta a peça simples " .. label)
		end
		for label in plain do
			t.check(drawn[label], name .. ": sobra a peça simples " .. label)
		end
		for k = 1, 3 do
			local room = 0.05 * row.longest + 0.35
			t.check(math.abs(lo[k] - row.min[k]) < room and math.abs(hi[k] - row.max[k]) < room, ("%s: o tamanho no eixo %d: peças %.2f a %.2f, modelo %.2f a %.2f"):format(name, k, lo[k], hi[k], row.min[k], row.max[k]))
		end
		t.check(#list <= 52, name .. ": poucas peças: " .. #list)
	end
	t.check(rows.AndaimeBase.triangles <= 2600 and rows.AndaimeFileira.triangles <= 1300 and rows.AndaimeLaco.triangles <= 1000 and rows.AndaimePalete.triangles <= 2600, "leves")
	-- as medidas do Blender são as daqui
	local art = t.readFile("avenida/art/blender/Andaime.py")
	local function same(line)
		t.check(string.find(art, line, 1, true) ~= nil, "no Andaime.py: " .. line)
	end
	same(("POSTE = (%.1f, %.1f)"):format(Look.Post[1], Look.Post[2]))
	same(("PE, TOPO = %.1f, %.1f "):format(Rules.Foot, Rules.Top))
	same(("ANEL = (%.1f, %.1f)"):format(Look.Wall[1], Look.Wall[2]))
	same(("FUNDO = %.1f "):format(Look.Thick))
	same(("FILEIRA = %.1f "):format(Rules.High))
	same(("CAMADA = %.2f "):format(P.Layer))
	same(("PASSADICO = %.1f "):format(Look.Deck))
	same(("y, alto, sai = %.1f,"):format(Rules.Heart))

	-- O SERVIDOR ---------------------------------------------------------------------------------------------------------------
	local plots = t.readFile("avenida/src/ServerScriptService/Game/Plots.luau")
	t.check(string.find(plots, 'plot:SetAttribute("NextFloor", if NeighborRules.Away(player) then nil else ScaffoldRules.Stage(data))', 1, true) ~= nil, "o terreno publica só a etapa, junto do Flow, a cada SignTick")
	t.check(string.find(plots, 'table.insert(SIGN_ATTRIBUTES, "NextFloor")', 1, true) ~= nil, "terreno vago não fica com a obra de quem saiu")
	t.check(Config.Plots.SignTick >= 0.5, "com freio")
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'WaitForChild("ScaffoldFX")).Start()', 1, true) ~= nil, "a tela liga a obra")
end
