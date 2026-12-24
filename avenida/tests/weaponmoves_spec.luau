--[[
	weaponmoves_spec: as animações das armas (Shared/WeaponMoves e WeaponKits) em contas, sem Roblox: só o CFrame e o Vector3 do Lune. O boneco é o R15
	padrão (tools/preview/boneco_r15.json) e a arma fica no RightGrip, como no jogo.
	  - toda arma ligada tem o conjunto inteiro; sacar cabe em 0,45 s e bater cabe no Cooldown; nada é igual de uma arma para a outra;
	  - segurar é só braço, cintura e cabeça (as pernas são do Roblox), fecha a volta sem pulo e fica por baixo de todo o resto;
	  - as mãos chegam onde o movimento manda e a arma não entra na cabeça, no tronco nem no chão;
	  - o clipe pronto (a cada 1/60 s) é igual à conta exata; o rastro, o pião e a borracha respondem na hora certa;
	  - cada gesto tem um lugar de ID em Config.Animations e cada arma tem a palavra do acerto nas duas línguas.
	No Roblox: tools/smoke/armas_check.py. As fotos de estudo: tools/preview/armas.py.
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local Config = t.require(SHARED .. "Config")
	local Strings = t.require(SHARED .. "Strings")
	local B, W = t.require(SHARED .. "BodyClips"), t.require(SHARED .. "WeaponMoves")
	local before = 0
	for _ in B.Clips do
		before += 1
	end
	t.eq(before, 21, "carregar o WeaponMoves não mexe na lista do dono")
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
	t.eq(#ids, 7, "as sete armas ligadas")
	local slots = 0
	for name in W.Moves do
		slots += 1
		t.check(type((Config.Animations :: any)[name]) == "string", name .. " tem lugar de ID em Config.Animations")
		t.check(W.Clips[name] ~= nil and B.Get(name) ~= nil, name .. " é um clipe")
	end
	t.eq(slots, 43, "os gestos")
	local looks: { [string]: string } = {}
	for _, id in ids do
		local kit, def = W.Kits[id], (Config.Weapons :: any)[id]
		if not t.check(kit ~= nil, id .. " tem o seu conjunto") then
			continue
		end
		local draw = W.Moves[kit.Draw]
		t.check(draw.Length <= 0.45, id .. ": sacar em até 0,45 s, deu " .. draw.Length)
		t.check((draw.Show or 0) <= 0.12, id .. ": a arma aparece logo")
		t.eq(#kit.Strikes, 2, id .. ": dois golpes que se revezam")
		for _, name in kit.Strikes do
			local move = W.Moves[name]
			t.check(move.Length <= def.Cooldown, string.format("%s dura %.2f e o intervalo é %.2f", name, move.Length, def.Cooldown))
			t.check(move.Hit >= (if def.Kind == "Ranged" and id == "Pistola" then 0.04 else 0.12) and move.Hit <= 0.21, name .. ": antes da pancada tem o preparo, sem demorar")
			t.check(move.Length - move.Hit >= 0.25, name .. ": depois da pancada tem a volta")
			t.check(move.Priority > draw.Priority, name .. " passa por cima do sacar")
			if move.Trail then
				t.check(move.Trail[1] <= move.Hit and move.Trail[2] >= move.Hit and move.Trail[2] < move.Length, name .. ": o rastro cobre a pancada")
			end
		end
		t.check(W.Moves[kit.Hurt].Length <= 0.65, id .. ": quem apanha volta logo")
		t.check(kit.Pause >= 0.05 and kit.Pause <= 0.08, id .. ": a paradinha é de 0,05 a 0,08 s")
		t.check(kit.Mark.Life <= 0.6 and #kit.Mark.Shapes <= 40, id .. ": o adesivo é curto e leve")
		for _, shape in kit.Mark.Shapes do
			t.check((shape[1] == "Box" or shape[1] == "Oval") and #shape[7] == 3 and math.abs(shape[2]) <= 0.55 and math.abs(shape[3]) <= 0.55, id .. ": forma do adesivo")
		end
		for i = 0, 30 do -- o adesivo: já se vê no primeiro quadro, não some no meio e não vira gigante
			local size, spin = W.Show(kit.Mark.Show, kit.Mark.Life * i / 30)
			t.check(size >= 0.2 and size <= 1.85 and spin == spin, string.format("%s: o adesivo fica %.2f do tamanho", id, size))
		end
		for lang, list in Strings do
			t.check(type(list["POW_" .. id]) == "string", "POW_" .. id .. " em " .. tostring(lang))
		end
		-- nada repetido: o jeito de aparecer do adesivo, as cores do rastro e as poses de cada gesto
		local look = kit.Mark.Show .. "/" .. table.concat(kit.Word, ",")
		for other, had in looks do
			t.check(had ~= look and W.Kits[other].Mark.Show ~= kit.Mark.Show and W.Kits[other].Mark.Shapes ~= kit.Mark.Shapes, id .. " e " .. other .. " têm adesivos diferentes")
		end
		looks[id] = look
	end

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
		if far(ka.Strikes[1], ka.Strikes[2]) < 0.4 and a ~= "Pistola" then
			table.insert(same, ka.Strikes[1] .. " = " .. ka.Strikes[2])
		end
		for j = i + 1, #ids do
			local kb = W.Kits[ids[j]]
			for _, field in { "Draw", "Hold", "Run", "Hurt" } do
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
				if not UPPER[joint] and not (joint == "Root" and W.Legs[name]) then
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
					local _, turn = lastJoints[joint]:ToObjectSpace(cf):ToAxisAngle()
					if math.abs(math.deg(turn)) > 90 then
						bad(string.format("%s: %s gira %.0f graus num quadro (%.2f s)", name, joint, math.deg(math.abs(turn)), at))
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
						if gap(parts.Head, rows.parts.Head, p) - piece[3] < -0.1 then
							bad(string.format("%s: a arma entra na cabeça em %.2f s", name, at))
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
	for _, v in turn do
		seen[string.format("%.2f", v)] = true
	end
	local kinds = 0
	for _ in seen do
		kinds += 1
	end
	t.check(kinds >= 6, "o pião acerta um por vez, deu " .. kinds)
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
				local spot = W.Path(name, kit.Tip, W.Moves[name].Hit, W.Moves[name].Hit, 2)[1][1]
				t.check(spot.Z < -2, string.format("%s: na pancada a ponta está na frente (%.1f)", name, spot.Z))
			end
		end
	end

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
		for i, name in { kit.Draw, kit.Hold or "", kit.Run or "", kit.Strikes[1], kit.Strikes[2], kit.Hurt } do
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
