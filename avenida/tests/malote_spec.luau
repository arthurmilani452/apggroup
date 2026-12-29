-- O malote nas costas (Task 108): o peso pelo valor, o lugar no ombro, a mola do saco e do item, o corpo de quem leva e as notas que escapam.
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local TORSO = Vector3.new(1.943, 1.698, 1.004)

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local B = t.require("ReplicatedStorage/Shared/BagRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	local function finite(v: any): boolean
		return v.X == v.X and v.Y == v.Y and v.Z == v.Z and v.Magnitude < 1e4
	end
	local function near(a: number, b: number, slack: number): boolean
		return math.abs(a - b) <= slack
	end

	-- o peso é do valor: do roubo mais barato ao da Joalheria, sempre subindo, e valor estranho não quebra
	t.eq(B.Weight(35), 0)
	t.eq(B.Weight(40000), 1)
	t.eq(B.Weight(9e9), 1)
	for _, odd in { -5, 0, 0 / 0, "x", false } :: { any } do
		t.eq(B.Weight(odd), 0)
	end
	t.eq(B.Weight(nil), 0)
	local before, size = -1, 0
	for _, value in { 35, 60, 495, 900, 1900, 3500, 4400, 8000, 22000, 40000 } do
		local w = B.Weight(value)
		t.check(w > before, "o peso não sobe em " .. value)
		t.check(B.Scale(w) > size, "o saco não cresce em " .. value)
		before, size = w, B.Scale(w)
	end
	t.check(B.Scale(1) / B.Scale(0) > 1.9, "o saco da Joalheria é bem maior que o do primeiro roubo")

	-- o lugar: a barriga do saco encosta nas costas (sem entrar nelas), a corda dobra na quina do ombro e a tela lê o mesmo lugar do servidor
	for _, w in { 0, 0.5, 1 } do
		for _, body in { 0.8, 1, 1.25 } do
			local torso = TORSO * body
			local seat = B.Sack(torso, w)
			local belly = seat.C0 * Vector3.new(0, -seat.Reach, 0)
			local gap = belly.Z - 0.45 * seat.Size - torso.Z / 2
			t.check(gap > -0.14 and gap < 0.12, string.format("saco %.1f no corpo %.2f: %.2f das costas", w, body, gap))
			t.check(seat.C0.Position.Y > torso.Y / 2, "a corda passa por cima do ombro")
			t.check(math.abs(belly.X) < torso.X / 2, "o saco fica atrás do corpo, não do lado")
			local read = B.Read(torso, "Sack", w, seat.Reach, seat.C0)
			t.check(read.Kind == "Sack" and near(read.Size, seat.Size, 1e-6) and near(read.Reach, seat.Reach, 1e-6) and read.C0 == seat.C0, "a tela lê outro lugar")
		end
	end
	for _, box in { Vector3.new(1.7, 0.5, 0.8), Vector3.new(0.7, 1.7, 0.7), Vector3.new(1.2, 1.2, 1.2) } do
		local mid = Vector3.new(0.1, -0.2, 0.05)
		local seat = B.Item(TORSO, box, 0.5, mid)
		local center = seat.C0 * seat.Model * mid
		t.check(center.Z - box.Z / 2 > TORSO.Z / 2 - 0.1, "o item entra nas costas")
		t.check(math.abs(center.X) < 1e-4 and math.abs(center.Y) < 0.35, "o item fica no meio das costas")
		t.check((seat.C0 * seat.Model).LookVector.Z > 0.9, "a frente do item é para quem vem atrás")
		t.eq(B.Read(TORSO, "Item", 0.5, seat.Reach, seat.C0).Kind, "Item")
	end

	-- a mão: chega na corda em qualquer tamanho de corpo, com o cotovelo para baixo
	local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local function links(scale: number): any
		local out = {}
		for name, j in rig.joints do
			out[name] = { C0 = CFrame.new(Vector3.new(j[3][1], j[3][2], j[3][3]) * scale), C1 = CFrame.new(Vector3.new(j[4][1], j[4][2], j[4][3]) * scale) }
		end
		return out
	end
	local function hand(joints: any, pose: any, side: string): (any, any)
		local upper = joints[side .. "Shoulder"].C0 * pose[side .. "Shoulder"] * joints[side .. "Shoulder"].C1:Inverse()
		local elbow = upper * joints[side .. "Elbow"].C0
		local lower = elbow * pose[side .. "Elbow"] * joints[side .. "Elbow"].C1:Inverse()
		return (lower * joints[side .. "Wrist"].C0 * joints[side .. "Wrist"].C1:Inverse()).Position, elbow.Position
	end
	for _, scale in { 0.8, 1, 1.2 } do
		local joints = links(scale)
		for _, w in { 0, 0.5, 1 } do
			local seats = { B.Sack(TORSO * scale, w), B.Item(TORSO * scale, Vector3.new(1, 1.5, 0.8), w) }
			for _, seat in seats do
				for _, tug in { -0.14, 0, 0.14 } do
					local pose, share = B.Arms(joints, seat, B.Body(seat, B.New(), 0), tug)
					for side, name in { [1] = "Right", [-1] = "Left" } do
						if side == 1 or seat.Kind == "Item" then
							local at, elbow = hand(joints, pose, name)
							local cord = B.Cord(seat, side)
							local way = (cord[2] - cord[1]).Unit
							local off = at - cord[1]
							local far = (off - way * off:Dot(way)).Magnitude
							t.check(far < 0.16 * scale, string.format("%s %s: a mão ficou a %.2f da corda (corpo %.1f)", seat.Kind, name, far, scale))
							t.check(elbow.Y < 0.4 * scale, "o cotovelo fica para baixo")
							t.eq(share[name .. "Shoulder"], 1)
						end
					end
				end
			end
			t.check(select(2, B.Arms(joints, seats[1], B.Body(seats[1], B.New(), 0), 0)).LeftShoulder < 0.9, "o braço livre não trava")
		end
	end
	t.eq(next((B.Arms({}, B.Sack(TORSO, 0), B.Body(B.Sack(TORSO, 0), B.New(), 0), 0))), nil) -- sem juntas (R6) não inventa pose

	-- a mola: anda, para, vira, pula, cai. go(tempo) dá o lugar do corpo
	local function play(seat: any, seconds: number, fps: number, go: (number) -> any, motion: ((number) -> any)?, each: ((number, any) -> ())?): any
		local swing = B.New()
		for i = 0, math.floor(seconds * fps) do
			local now = i / fps
			B.Step(swing, seat, go(now), 1 / fps, if motion then motion(now) else {})
			if each then
				each(now, swing)
			end
		end
		return swing
	end
	-- o -Z é a frente do corpo
	local function dash(speed: number, stop: number): (number) -> any
		return function(now: number)
			return CFrame.new(0, 3, -speed * math.min(now, stop))
		end
	end
	local kinds = { B.Sack(TORSO, 0), B.Sack(TORSO, 0.5), B.Sack(TORSO, 1), B.Item(TORSO, Vector3.new(1, 1.7, 0.8), 0.5) }
	for i, seat in kinds do
		local name = seat.Kind .. " " .. seat.Weight
		local item = seat.Kind == "Item"
		for _, fps in { 30, 60, 144 } do
			-- arrancou: o peso fica para trás; parou de repente: vem para a frente, bate nas costas e sossega
			local behind, front, slap = 0, 9, 0
			local swing = play(seat, 6, fps, dash(26, 2.5), nil, function(now: number, s: any)
				local o = B.Offset(seat, s)
				if now > 0.05 and now < 1 then
					behind = math.max(behind, o.Z)
				elseif now > 2.5 and now < 3.4 then
					front = math.min(front, o.Z)
				end
				slap = math.max(slap, s.slap)
			end)
			t.check(behind > (if item then 0.07 else 0.3), string.format("%s a %d quadros: arranca colado (%.2f)", name, fps, behind))
			t.check(front < 0, string.format("%s a %d quadros: parou e nem mexeu (%.2f)", name, fps, front))
			t.check(slap > 0, name .. ": não bateu nas costas")
			t.check(B.Offset(seat, swing).Magnitude < 0.02 and math.abs(swing.twist) < 0.02, name .. ": não sossegou depois de parar")
			-- o começo e o fim são o lugar de descanso: a junta fica parada
			local at, tug = B.Transform(seat, swing)
			t.check(at.Position.Magnitude < 0.03 and near(tug, 0, 0.03), name .. ": parado fora do lugar")
		end
		-- a curva: vira para a esquerda e o peso abre para a direita
		local side = 0
		play(seat, 1.6, 60, function(now: number)
			local a = if now < 1 then 0 else (now - 1) * 4
			local r = 5
			return if now < 1 then CFrame.new(0, 3, -20 * now) else CFrame.new(-r + r * math.cos(a), 3, -20 - r * math.sin(a)) * CFrame.Angles(0, a, 0)
		end, nil, function(now: number, s: any)
			if now > 1.1 then
				side = math.max(side, B.Offset(seat, s).X)
			end
		end)
		t.check(side > (if item then 0.04 else 0.12), string.format("%s: não abre na curva (%.2f)", name, side))
		-- o pulo: sobe na queda e afunda quando os pés chegam
		local up, down = 0, 0
		play(seat, 2, 60, function(now: number)
			local u = math.clamp(now - 0.5, 0, 0.7)
			return CFrame.new(0, 3 + math.max(0, 50 * u - 71.4 * u * u), 0)
		end, function(now: number)
			return { Air = now > 0.5 and now < 1.2 }
		end, function(now: number, s: any)
			local o = B.Offset(seat, s)
			if now > 0.8 and now < 1.2 then
				up = math.max(up, o.Y)
			elseif now > 1.2 then
				down = math.min(down, o.Y)
			end
		end)
		t.check(up > (if item then 0.05 else 0.15), string.format("%s: não flutua na queda (%.2f)", name, up))
		t.check(down < (if item then -0.03 else -0.08), string.format("%s: não afunda ao cair no chão (%.2f)", name, down))

		-- maluquice: quadros longos, trancos, giros e saltos de lugar. Nunca explode nem passa do limite
		local rng = i * 7919
		local function random(): number
			rng = (rng * 1103515245 + 12345) % 2147483648
			return rng / 2147483648
		end
		local swing = B.New()
		local at = Vector3.new(0, 3, 0)
		for n = 1, 1500 do
			local dt = if n % 40 == 0 then 0.3 + random() * 9 elseif n % 7 == 0 then 0.1 else 0.004 + random() * 0.05
			at += Vector3.new(random() - 0.5, random() - 0.5, random() - 0.5) * (if n % 90 == 0 then 400 else 60 * math.min(dt, 0.2))
			local body = CFrame.new(at) * CFrame.Angles(0, random() * 6.3, 0)
			B.Step(swing, seat, body, dt, { Air = random() < 0.3, Stride = random() * 4 - 2 })
			local o = B.Offset(seat, swing)
			t.check(finite(swing.u) and finite(swing.v) and swing.v.Magnitude < 900, name .. ": a mola explodiu")
			t.check(math.abs(o.X) <= 0.63 and o.Y >= -0.35 and o.Y <= 0.86 and o.Z >= -0.11 and o.Z <= 0.91, name .. ": passou do limite")
			local cf = B.Transform(seat, swing)
			local _, angle = cf:ToAxisAngle()
			t.check(finite(cf.Position) and cf.Position.Magnitude < 0.32, name .. ": soltou do ombro")
			t.check(math.abs(angle) <= math.rad(if item then 36 else 98), string.format("%s: girou %.0f graus", name, math.deg(angle)))
			local look = B.Body(seat, swing, random() * 2 - 1, random())
			t.check(look.Waist[1] >= math.rad(-34.01) and look.Waist[1] <= math.rad(10.01) and look.Sink >= 0 and look.Sink <= 0.421 and look.Hip == look.Hip, name .. ": o corpo dobrou demais")
		end
		-- mudou de lugar de uma vez (teleporte): recomeça parada em vez de voar atrás
		B.Step(swing, seat, CFrame.new(900, 3, 0), 1 / 60, {})
		t.check(swing.u.Magnitude == 0 and swing.v.Magnitude == 0, name .. ": o teleporte estica a mola")
		-- tempo zero, sem número ou negativo não faz nada; "menos movimento" devolve ao descanso
		for _, dt in { 0, -1, 0 / 0 } do
			B.Step(swing, seat, CFrame.new(900, 3, 5), dt, {})
			t.check(finite(swing.u), name .. ": quadro sem tempo")
		end
		play(seat, 1, 60, dash(26, 9))
		B.Step(swing, seat, CFrame.new(901, 3, 0), 1 / 60, {})
		B.Step(swing, seat, CFrame.new(902, 3, 0), 1 / 60, { Still = true, Stride = 1 })
		t.check(swing.u.Magnitude == 0 and (B.Transform(seat, swing)).Position.Magnitude < 1e-5, name .. ": menos movimento ainda balança")
	end

	-- o pesado balança mais devagar que o leve, e puxa mais o corpo
	local light, heavy = B.Sack(TORSO, 0), B.Sack(TORSO, 1)
	local a, b = B.Body(light, B.New(), 0), B.Body(heavy, B.New(), 0)
	t.check(b.Waist[1] < a.Waist[1] - math.rad(5) and b.Free == 1 and a.Free == 0, "o corpo não sente a diferença de peso")
	local pulled = B.New()
	pulled.u = Vector3.new(0, 0, 0.6 * heavy.Reach)
	t.check(B.Body(heavy, pulled, 0).Waist[1] > b.Waist[1] + math.rad(10), "o saco que fica para trás não puxa o tronco")

	-- a ajeitada no ombro: começa e acaba em zero, sem salto
	local s0, u0 = B.Hitch(0)
	local s1, u1 = B.Hitch(B.Hitching)
	t.check(s0 == 0 and u0 == 0 and s1 == 0 and u1 == 0, "a ajeitada não fecha")
	local last, lastUp = 0, 0
	for k = 0, 200 do
		local s, u = B.Hitch(k / 200 * B.Hitching)
		t.check(s >= 0 and s <= 1 and u >= 0 and u <= 1 and math.abs(s - last) < 0.06 and math.abs(u - lastUp) < 0.06, "a ajeitada dá um salto")
		last, lastUp = s, u
	end

	-- as notas: saem da boca, sobem, ficam para trás e descem planando até sumir
	for seed = 1, 30 do
		local from, _, clear = B.Note(seed, 0)
		t.check(from.Magnitude < 0.4 and clear == 0, "a nota não sai da boca do saco")
		local top, was = 0, from
		for k = 1, 60 do
			local at, turn, fade = B.Note(seed, k / 60 * B.NoteLife)
			t.check(finite(at) and (at - was).Magnitude < 0.35 and fade >= 0 and fade <= 1 and turn.Position.Magnitude < 1e-6, "a nota pula")
			top, was = math.max(top, at.Y), at
		end
		local fin, _, gone = B.Note(seed, B.NoteLife)
		t.check(top > 0.3 and fin.Y < top and fin.Z > 0.4 and near(gone, 1, 1e-6), "a nota não desce para trás")
	end

	-- as regras de fora daqui não mudaram: a velocidade com o malote, o tempo e a distância de pegar
	t.eq(Config.Carry.SpeedMult, 0.75)
	t.eq(Config.Carry.MaxCarry, 180)

	-- quem mexe: o servidor põe uma junta parada, a tela só escreve no Transform, e o jogo não depende do módulo para abrir
	local server = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	t.check(string.find(server, 'hinge("BagJoint", torso, body, corner)', 1, true) ~= nil, "o Carry prende o malote pela junta")
	t.check(string.find(server, ".Transform =", 1, true) == nil, "o servidor não anima o saco")
	local screen = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/BagLife.luau")
	for _, never in { "WalkSpeed", "FireServer", "InvokeServer", "root.CFrame =", "AssemblyLinearVelocity =", "PivotTo(torso" } do
		t.check(string.find(screen, never, 1, true) == nil, "a tela não decide isso: " .. never)
	end
	for _, needs in { '"LessMotion"', '"LowGfx"', '"Hidden"', "Config.BodyAnim.FarLow", "RunService.PreSimulation", ":Disconnect()", "BodyAnim.Live.Carry" } do
		t.check(string.find(screen, needs, 1, true) ~= nil, "falta no BagLife: " .. needs)
	end
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'local bagLoaded, BagLife = pcall(function()', 1, true) ~= nil and string.find(main, "BagLife = BagLife.Start", 1, true) ~= nil, "o ClientMain não liga o BagLife")
end
