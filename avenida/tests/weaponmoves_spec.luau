--[[
	weaponmoves_spec: as animações das armas (Shared/WeaponMoves e WeaponKits) em contas, sem Roblox: só o CFrame e o Vector3 do Lune. O boneco é o R15
	padrão (tools/preview/boneco_r15.json) e a arma fica no RightGrip, como no jogo.
	  - toda arma ligada tem o conjunto inteiro (saca, golpes A, B e C, tranco e nocaute); sacar cabe em 0,45 s, bater cabe no Cooldown e o nocaute
    cabe no tempo que a pessoa fica no chão; nada é igual de uma arma para a outra;
	  - segurar é só braço, cintura e cabeça (as pernas são do Roblox), fecha a volta sem pulo e fica por baixo de todo o resto;
	  - as mãos chegam onde o movimento manda e a arma não entra na cabeça, no tronco nem no chão;
	  - o clipe pronto (a cada 1/60 s) é igual à conta exata; o pião e a borracha respondem na hora certa;
  - as peças do efeito (Shared/HitShow): a lua passa onde a arma passa, tudo do golpe some em até 0,5 s, são poucas por quadro (e menos ainda no
    modo leve), e o meio de cada modelo é o que saiu do Blender;
	  - cada gesto tem um lugar de ID em Config.Animations e cada arma tem a palavra do acerto nas duas línguas.
	No Roblox: tools/smoke/armas_check.py. As fotos e o filme de estudo: tools/preview/golpes.py.
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local Config = t.require(SHARED .. "Config")
	local Strings = t.require(SHARED .. "Strings")
	local B = t.require(SHARED .. "BodyClips")
	local owned = 0
	for _ in B.Clips do
		owned += 1
	end
	local W, H = t.require(SHARED .. "WeaponMoves"), t.require(SHARED .. "HitShow")
	local before = 0
	for _ in B.Clips do
		before += 1
	end
	t.eq(before, owned, "carregar o WeaponMoves não mexe na lista dos outros clipes")
	B.Add(W.Clips)
	local rows = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
	local FLOOR = -3.1924

	local function cframe(v: { number }): any
		return CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
	end

	-- o boneco inteiro no segundo at do movimento: as peças e o cabo da arma, na frente do HumanoidRootPart
	local STAND = { RightShoulder = { 4, 0, 6 }, LeftShoulder = { 4, 0, -6 }, RightElbow = { 10, 0, 0 }, LeftElbow = { 10, 0, 0 } }
	local function pose(name: string, at: number, legs: boolean?): (any, any, any)
		local joints: any = {}
		for joint, v in STAND do
			joints[joint] = CFrame.Angles(math.rad(v[1]), math.rad(v[2]), math.rad(v[3]))
		end
		for _, clip in { name, if legs then W.Legs[name] else nil } :: { string } do
			for joint, v in B.Sample(B.Get(clip), at) do
				joints[joint] = cframe(v)
			end
		end
		local out: any, left = { HumanoidRootPart = CFrame.new() }, table.clone(rows.joints)
		while next(left) do
			for joint, j in left do
				local base = out[j[1]]
				if base then
					out[j[2]] = base * CFrame.new(j[3][1], j[3][2], j[3][3]) * (joints[joint] or CFrame.new()) * CFrame.new(j[4][1], j[4][2], j[4][3]):Inverse()
					left[joint] = nil
					break
				end
			end
		end
		local grip = W.Grip(name)
		return out, out.RightHand * GRIP * (if grip then cframe(B.Sample(grip, at).Grip) else CFrame.new()), joints
	end

	-- do ponto à caixa da peça (negativo = dentro)
	local function gap(cf: any, size: any, p: any): number
		local q = cf:PointToObjectSpace(p)
		local x, y, z = math.abs(q.X) - size[1] / 2, math.abs(q.Y) - size[2] / 2, math.abs(q.Z) - size[3] / 2
		return Vector3.new(math.max(x, 0), math.max(y, 0), math.max(z, 0)).Magnitude + math.min(math.max(x, y, z), 0)
	end

	-------------------------------------------------------------------
	-- o conjunto de cada arma
	-------------------------------------------------------------------
	local ids: { string } = {}
	for id, def in Config.Weapons do
		if def.Enabled then
			table.insert(ids, id)
		else
			t.check(W.Kits[id] == nil, id .. " está desligada: sem gesto")
		end
	end
	t.eq(#ids, 10, "as dez armas ligadas")
	local slots = 0
	for name in W.Moves do
		slots += 1
		t.check(type((Config.Animations :: any)[name]) == "string", name .. " tem lugar de ID em Config.Animations")
		t.check(W.Clips[name] ~= nil and B.Get(name) ~= nil, name .. " é um clipe")
	end
	t.eq(slots, 81, "os gestos")
	for _, id in ids do
		local kit, def = W.Kits[id], (Config.Weapons :: any)[id]
		if not t.check(kit ~= nil, id .. " tem o seu conjunto") then
			continue
		end
		local draw = W.Moves[kit.Draw]
		t.check(draw.Length <= 0.45, id .. ": sacar em até 0,45 s, deu " .. draw.Length)
		t.check((draw.Show or 0) <= 0.12, id .. ": a arma aparece logo")
		t.eq(#kit.Strikes, 3, id .. ": A, B e, no terceiro seguido, o C")
		for i, name in kit.Strikes do
			local move = W.Moves[name]
			t.eq(move.Special == true, i == 3, name .. ": só o C é o especial")
			t.check(move.Length <= def.Cooldown, string.format("%s dura %.2f e o intervalo é %.2f", name, move.Length, def.Cooldown))
			t.check(move.Hit >= (if def.Kind == "Ranged" and id == "Pistola" then 0.04 else 0.12) and move.Hit <= 0.24, name .. ": antes da pancada tem o preparo, sem demorar")
			t.check(move.Length - move.Hit >= 0.25, name .. ": depois da pancada tem a volta")
			t.check(move.Priority > draw.Priority, name .. " passa por cima do sacar")
		end
		t.check(W.Moves[kit.Hurt].Length <= 0.66, id .. ": quem apanha volta logo")
		local fall = W.Moves[kit.KO]
		t.check(fall.Whole == true and fall.Length <= 2.4 and fall.Length < Config.Combat.KnockTime - 0.5, id .. ": o nocaute cabe no tempo do chão")
		t.check(W.Behind[kit.Hurt] ~= nil and B.Get(W.Behind[kit.Hurt]) ~= nil, id .. ": o tranco de quem leva pelas costas")
		t.check(kit.Pause >= 0.05 and kit.Pause <= 0.08, id .. ": a paradinha é de 0,05 a 0,08 s")
	end

	-- o visual raro na mão (Config.RareArms): o jeito é o da arma de sempre, fora o que o WeaponKits.Looks diz
	local boxes = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) :: any do
		boxes[row.name] = row
	end
	-- o ponto mais baixo da caixa do modelo, correndo (studs acima do chão)
	local function lowest(kit: any, box: any): number
		local low = math.huge
		for i = 0, 12 do
			local _, tool = pose(kit.Run, W.Moves[kit.Run].Length * i / 12)
			for n = 0, 7 do
				local corner = Vector3.new(
					if n % 2 == 0 then box.min[1] else box.max[1],
					if n % 4 < 2 then box.min[2] else box.max[2],
					if n < 4 then box.min[3] else box.max[3]
				)
				low = math.min(low, (tool * corner).Y - FLOOR)
			end
		end
		return low
	end
	for _, look in Config.RareArms.List do
		local base, kit = W.Kits[look.Weapon], W.Kit(look.Weapon, look.Id)
		t.check(kit == W.Kit(look.Weapon, look.Id), look.Id .. ": a ficha é feita uma vez só")
		for _, field in { "Draw", "Hold", "Hurt", "KO", "Strikes", "Tip", "Slip", "Air", "Trail", "Pause" } do
			t.check(kit[field] == base[field], look.Id .. ": o " .. field .. " é o da arma de sempre")
		end
		t.check(W.Moves[kit.Run] ~= nil, look.Id .. ": o gesto de correr existe")
		local low = lowest(kit, boxes[look.Model])
		t.check(low > 0.1, string.format("%s: correndo, a arma fica %.2f acima do chão", look.Id, low))
	end
	t.check(W.Kits.TacoAluminio.Run == "TacoAluminioRun" and W.Kits.TacoAluminio.Drag == true, "o taco de alumínio continua arrastado")
	t.check(W.Kit("TacoAluminio", "Porco").Drag == false and W.Kit("TacoAluminio", nil) == W.Kits.TacoAluminio, "o Porco-Cofre vai no alto, sem a faísca")
	t.check(W.Kit("Nada", "Porco") == nil and W.Kit(nil, nil) == nil and W.Kit("Pistola", "Nada") == W.Kits.Pistola, "arma ou visual que não existe")

	-- dois gestos são diferentes se as mãos ou a arma passam longe uma da outra em algum instante
	local function far(a: string, b: string): number
		local most = 0
		for i = 0, 6 do
			local pa, ta = pose(a, W.Moves[a].Length * i / 6)
			local pb, tb = pose(b, W.Moves[b].Length * i / 6)
			for _, hand in { "RightHand", "LeftHand" } do
				most = math.max(most, (pa[hand].Position - pb[hand].Position).Magnitude)
			end
			most = math.max(most, (ta * Vector3.new(0, 1.5, 0) - tb * Vector3.new(0, 1.5, 0)).Magnitude)
		end
		return most
	end
	local same = {}
	for i, a in ids do
		local ka = W.Kits[a]
		for _, pair in { { 1, 2 }, { 1, 3 }, { 2, 3 } } do
			local x, y = ka.Strikes[pair[1]], ka.Strikes[pair[2]]
			if far(x, y) < 0.4 and a ~= "Pistola" then
				table.insert(same, x .. " = " .. y)
			end
		end
		for j = i + 1, #ids do
			local kb = W.Kits[ids[j]]
			for _, field in { "Draw", "Hold", "Run", "Hurt", "KO" } do
				if ka[field] and kb[field] and far(ka[field], kb[field]) < 0.45 then
					table.insert(same, ka[field] .. " = " .. kb[field])
				end
			end
			for _, x in ka.Strikes do
				for _, y in kb.Strikes do
					if far(x, y) < 0.6 then
						table.insert(same, x .. " = " .. y)
					end
				end
			end
		end
	end
	t.eq(table.concat(same, ", "), "", "cada arma com o seu jeito")

	-------------------------------------------------------------------
	-- cada movimento, a cada 1/60 s
	-------------------------------------------------------------------
	local UPPER = { Waist = true, Neck = true, RightShoulder = true, RightElbow = true, RightWrist = true, LeftShoulder = true, LeftElbow = true, LeftWrist = true }
	local LEGS = { Root = true, RightHip = true, RightKnee = true, RightAnkle = true, LeftHip = true, LeftKnee = true, LeftAnkle = true }
	local wrong: { string } = {}
	local function bad(text: string)
		if #wrong < 12 then
			table.insert(wrong, text)
		end
	end
	for name, move in W.Moves do
		local kit = W.Kits[move.Weapon or ""]
		local clip = B.Get(name)
		for _, key in clip.Keys do
			for joint in key.Joints do
				if not UPPER[joint] and not move.Whole and not (joint == "Root" and W.Legs[name]) then
					bad(name .. " mexe em " .. joint)
				end
			end
		end
		if W.Legs[name] then
			t.check(clip.Looped ~= true, name .. ": perna só nos golpes")
			for _, key in B.Get(W.Legs[name]).Keys do
				for joint in key.Joints do
					if not LEGS[joint] then
						bad(W.Legs[name] .. " mexe em " .. joint)
					end
				end
			end
		end
		if clip.Looped then
			t.check(move.Priority < 1, name .. ": a pose de baixo não ganha de ninguém")
			for joint, v in B.Sample(clip, 0) do
				local last = B.Sample(clip, clip.Length - 1e-6)[joint]
				local _, turn = cframe(v):ToObjectSpace(cframe(last)):ToAxisAngle()
				if math.abs(turn) > 0.03 then
					bad(string.format("%s não fecha a volta: %s pula %.0f graus", name, joint, math.deg(math.abs(turn))))
				end
			end
		end
		local steps = math.ceil(move.Length * 60)
		local lastJoints
		for i = 0, steps do
			local at = move.Length * i / steps
			local parts, tool, joints = pose(name, at, true)
			for joint, cf in joints do
				local x, y, z = cf:ToEulerAnglesXYZ()
				if not (x == x and y == y and z == z) then
					bad(name .. " tem número torto em " .. joint)
				end
				if lastJoints and joint ~= "RightWrist" and lastJoints[joint] then
					local _, raw = lastJoints[joint]:ToObjectSpace(cf):ToAxisAngle()
					local turn = math.deg(math.abs(raw)) % 360
					turn = math.min(turn, 360 - turn)
					if turn > (if move.Hit or move.Whole then 170 else 90) then -- no estouro do golpe o corpo gira rápido; meia volta num quadro seria um estalo
						bad(string.format("%s: %s gira %.0f graus num quadro (%.2f s)", name, joint, turn, at))
					end
				end
			end
			lastJoints = joints
			local exact = W.At(name, at)
			for what, miss in exact.Far do
				if miss > 0.3 then
					bad(string.format("%s: %s fica a %.2f do lugar em %.2f s", name, what, miss, at))
				end
			end
			if kit and kit.Body and at >= (move.Show or 0) then
				for _, piece in kit.Body do
					for k = 0, 10 do
						local d = piece[1] + (piece[2] - piece[1]) * k / 10
						local p = if kit.Axis == "Y" then tool * Vector3.new(0, d, 0) else tool * Vector3.new(0, piece[4] or 0, -d)
						local deep = gap(parts.Head, rows.parts.Head, p) - piece[3]
						if deep < -0.1 then
							bad(string.format("%s: a arma entra %.2f na cabeça em %.2f s", name, -deep, at))
						end
						for _, body in { "UpperTorso", "LowerTorso" } do
							if gap(parts[body], rows.parts[body], p) - piece[3] < -0.2 then
								bad(string.format("%s: a arma entra em %s em %.2f s", name, body, at))
							end
						end
						if p.Y - piece[3] < FLOOR - 0.12 then
							bad(string.format("%s: a arma afunda no chão em %.2f s", name, at))
						end
					end
				end
			end
		end
	end
	t.eq(table.concat(wrong, "; "), "", "mãos, arma, chão e juntas no lugar")

	-------------------------------------------------------------------
	-- as respostas que o WeaponFX pede
	-------------------------------------------------------------------
	local spin = "TacoAluminioA"
	local turn = {}
	for i = 0, 7 do -- quem está em volta apanha um depois do outro, na ordem do giro
		local a = math.rad(i * 45)
		turn[i] = W.When(spin, math.sin(a) * 4, -math.cos(a) * 4)
		t.check(turn[i] >= W.Moves[spin].Sweep[1] - 1e-6 and turn[i] <= W.Moves[spin].Sweep[2] + 1e-6, "a vez de cada um cabe no giro")
	end
	local seen = {}
	local seenList = {}
	for i = 0, 7 do
		seen[string.format("%.2f", turn[i])] = true
		seenList[i + 1] = string.format("%.3f", turn[i])
	end
	local kinds = 0
	for _ in seen do
		kinds += 1
	end
	t.check(kinds >= 4, "o pião acerta um por vez, deu " .. kinds .. ": " .. table.concat(seenList, " "))
	t.check(math.abs(turn[0] - W.Moves[spin].Hit) < 0.03, "quem está na frente apanha na primeira passada, deu " .. turn[0])
	t.eq(W.When("SocoA", 1, -3), W.Moves.SocoA.Hit, "sem pião: na hora da pancada")
	t.eq(W.Pull("EstilingueA", W.Moves.EstilingueA.Hit - 0.03) > 0.5, true, "a borracha está puxada antes de soltar")
	t.eq(W.Pull("EstilingueA", W.Moves.EstilingueA.Hit + 0.1) > 0.5, false, "e soltou")
	t.eq(W.Pull("TacoMadeiraA", 0.1), 0, "só o estilingue tem borracha")
	-- o alvo está na frente (−Z): na pancada a ponta da arma de perto está lá
	for _, id in { "TacoMadeira", "PeDeCabra", "TacoAluminio" } do
		local kit = W.Kits[id]
		for _, name in kit.Strikes do
			if not W.Moves[name].Sweep then
				local spot = W.Spot(name, kit.Tip, W.Moves[name].Hit)
				t.check(spot.Z < -2, string.format("%s: na pancada a ponta está na frente (%.1f)", name, spot.Z))
			end
		end
	end

	-------------------------------------------------------------------
	-- as peças do efeito, em números (o jogo e o filme de estudo leem daqui)
	-------------------------------------------------------------------
	local made: { [string]: any } = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) :: any do
		made[row.name] = row
	end
	-- as quatro das armas de zoeira têm a versão de reserva do HitPieces enquanto o modelo não chega; quando chegar, o meio delas entra no HitShow.Center
	local reserve = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/HitPieces.luau")
	local waiting = { RedeVoando = true, RedePreso = true, BolaEspuma = true, MacoGrana = true }
	for name, at in H.Center do
		local row = made[name]
		if waiting[name] then
			t.check(string.find(reserve, 'name == "' .. name .. '" then', 1, true) ~= nil, name .. ": tem a versão de reserva")
			if not row or not (Config.Models :: any)[name] then
				continue
			end
		end
		if t.check(row ~= nil and (Config.Models :: any)[name] ~= nil, name .. " saiu do Blender e tem lugar no Config.Models") then
			t.check((at - Vector3.new(row.center[1], row.center[2], row.center[3])).Magnitude < 0.002, name .. ": o meio do modelo é o do Blender")
			t.check(row.triangles <= 300, name .. ": peça leve, tem " .. row.triangles .. " triângulos")
		end
	end
	local known = { Ball = true, Block = true }
	for name in H.Center do
		known[name] = true
	end
	local function look(list: { any }, what: string, at: number)
		for _, p in list do
			local v, k = p.CF.Position, p.Size
			if not known[p.Name] or v ~= v or k ~= k or v.Magnitude > 14 or math.min(k.X, k.Y, k.Z) < 0 or math.max(k.X, k.Y, k.Z) > 9 or p.Alpha < 0 or p.Alpha > 1 then
				bad(string.format("%s: %s torta em %.2f s", what, p.Name, at))
			end
		end
	end
	for _, id in ids do
		local kit = W.Kits[id]
		for i, name in kit.Strikes do
			local move = W.Moves[name]
			local most, least, moons = 0, 0, 0
			for f = 0, 90 do
				local at = f / 60
				local list, low = H.Swing(name, at, true), H.Swing(name, at, true, true)
				look(list, name, at)
				most, least = math.max(most, #list), math.max(least, #low)
				moons += if #low > 0 then 1 else 0
				t.check(#list == 0 or at < move.Hit + 0.5, name .. ": as peças do golpe somem em até 0,5 s")
				local long = H.Stretch(name, at)
				t.check(long >= 1 and long <= 1.33, name .. ": a arma espicha até um terço")
			end
			t.eq(H.Stretch(name, move.Length), 1, name .. ": no fim a arma está do tamanho dela")
			t.check(most <= 9 and least <= 1, string.format("%s: %d peças num quadro e %d no modo leve", name, most, least))
			t.eq(moons > 0, H.Moons[id] ~= nil, name .. ": lua só nas armas de perto")
			if H.Moons[id] then -- na pancada a ponta da lua está onde está a ponta da arma
				local moon = H.Swing(name, move.Hit, true)[1]
				local tip = moon.CF * Vector3.new(0, 0, -H.Moons[id].R * moon.Size.Z)
				local arm = W.Spot(name, if move.Weapon then kit.Tip else 0, move.Hit, true)
				local chest = moon.CF.Position
				local off = math.deg(math.acos(math.clamp((tip - chest).Unit:Dot((arm - chest).Unit), -1, 1)))
				t.check(off < 30, string.format("%s: na pancada a lua aponta a %.0f graus da ponta da arma", name, off))
			end
			for _, special in { false, true } do
				for f = 0, 60 do
					local list = H.Hit(id, special, f / 60, -2.6)
					look(list, "acerto de " .. id, f / 60)
					t.check(#list <= 6 and (#list == 0 or f / 60 <= 0.5), id .. ": o acerto é leve e some em até 0,5 s")
				end
			end
			if i == 1 then
				t.check(#H.Hit(id, false, 0.02, -2.6) >= 1 and #H.Hit(id, false, 0.02, -2.6, true) <= 3, id .. ": a estrela aparece já no primeiro quadro")
			end
		end
		local fall, most, least = W.Moves[kit.KO], 0, 0
		for f = 0, math.ceil(fall.Length * 60) do
			local at = f / 60
			local list = H.Knock(id, at)
			look(list, "nocaute de " .. id, at)
			most, least = math.max(most, #list), math.max(least, #H.Knock(id, at, true))
			local face = H.Look(id, at)
			t.check(face.Flash >= 0 and face.Flash <= 1 and face.Dark >= 0 and face.Dark <= 1 and (not face.Bones or id == "Pistola"), id .. ": a cara do corpo")
		end
		t.check(most >= 3 and most <= 34, string.format("%s: o nocaute tem até %d peças num quadro", id, most))
		t.check(least <= most, id .. ": e o modo leve não tem mais que isso")
		t.eq(#H.Knock(id, fall.Length), 0, id .. ": no fim do nocaute não sobra peça")
		t.check(H.Thumps[id][1] > 0 and H.Thumps[id][#H.Thumps[id]] < fall.Length, id .. ": o som do tombo cabe no nocaute")
	end
	local start, stop = H.Cap(0, 0.5, 1.2), H.Cap(0.5, 0.5, 1.2)
	t.check(start[1] == 0 and start[2] == 0 and stop[1] == 1 and math.abs(stop[2]) < 1e-6 and math.abs(math.sin(stop[3])) < 1e-6, "o boné sai da cabeça e volta certinho")
	t.eq(table.concat(wrong, "; "), "", "peças no lugar")

	-------------------------------------------------------------------
	-- o guia do dono (docs/animacoes-do-dono.md, parte 4) diz os números que o código tem
	-------------------------------------------------------------------
	local guide = string.split(t.readFile("avenida/docs/animacoes-do-dono.md"), "\n## 4. ")[2]
	local function number(text: string): number
		return tonumber((string.gsub(text, ",", "."))) :: number
	end
	local told = 0
	for id, kit in W.Kits do
		local row = string.match(guide, "\n| `" .. id .. "` |([^\n]*)")
		t.check(row ~= nil, "o guia tem a linha de " .. id)
		local cells = string.split(row or "", "|")
		for i, name in { kit.Draw, kit.Hold or "", kit.Run or "", kit.Strikes[1], kit.Strikes[2], kit.Strikes[3], kit.Hurt, kit.KO } do
			local long, hit = string.match(cells[i] or "", "([%d,]+) s"), string.match(cells[i] or "", "%(([%d,]+) s%)")
			if name == "" then
				t.eq(long, nil, "o guia não promete o que " .. id .. " não tem")
			else
				told += 1
				t.check(long ~= nil and math.abs(number(long) - W.Moves[name].Length) < 0.006, "o guia diz a duração certa de " .. name)
				t.eq(hit and number(hit), W.Moves[name].Hit, "e a hora da pancada de " .. name)
			end
		end
	end
	for _, name in { "SocoGuard", "PistolaGuard", "PistolaBlow" } do
		local long = string.match(guide, "`" .. name .. "` %([^)]-([%d,]+) s")
		t.check(long ~= nil and math.abs(number(long) - W.Moves[name].Length) < 0.006, "o guia diz a duração certa de " .. name)
		told += 1
	end
	local all = 0
	for _ in W.Moves do
		all += 1
	end
	t.eq(told, all, "o guia fala de todos os movimentos das armas")

	-------------------------------------------------------------------
	-- os ganchos: quem decide o acerto continua no servidor
	-------------------------------------------------------------------
	local PLAYER = "avenida/src/StarterPlayer/StarterPlayerScripts/"
	local fx, input, main = t.readFile(PLAYER .. "WeaponFX.luau"), t.readFile(PLAYER .. "AttackInput.luau"), t.readFile(PLAYER .. "ClientMain.client.luau")
	t.check(not string.find(fx, "FireServer", 1, true) and not string.find(fx, "InvokeServer", 1, true), "o WeaponFX não manda nada para o servidor")
	t.check(string.find(main, "AttackInput.Strike, FX.Weapon = WeaponFX.Strike, WeaponFX.On", 1, true) ~= nil and string.find(main, "WeaponFX = WeaponFX.Start,", 1, true) ~= nil, "o ClientMain liga o WeaponFX")
	local shown, sent = string.find(input, "AttackInput.Strike, player.Character", 1, true), string.find(input, 'WaitForChild("Attack"):FireServer(weaponId, aimPoint())', 1, true)
	t.check(shown ~= nil and sent ~= nil and shown < sent, "o golpe aparece e o pedido ao servidor segue igual")
end
