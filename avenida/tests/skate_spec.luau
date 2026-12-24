--[[
	Andar de skate (Shared/SkateRules e Shared/SkateMoves, Task 112): o pé na prancha conferido com números, em três tamanhos de boneco, e a ordem do que
	acontece (parado, arrancada, remada, curva, pulo com a manobra, pouso, freada). Usa o CFrame do @lune/roblox: não roda dentro do game_check.
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local S = t.require("ReplicatedStorage/Shared/SkateRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local X = Config.FX.Escape.Skate
	local body = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any

	-- o boneco padrão, em qualquer tamanho; legs = pernas mais curtas ou mais compridas que o resto
	local function rigOf(scale: number, legs: number)
		local links = {}
		for name, j in body.joints do
			local k = if string.find(name, "Knee") or string.find(name, "Ankle") then scale * legs else scale
			links[name] = { C0 = CFrame.new(j[3][1] * scale, j[3][2] * k, j[3][3] * scale), C1 = CFrame.new(j[4][1] * scale, j[4][2] * k, j[4][3] * scale) }
		end
		local sole = links.RightAnkle.C1.Position.Y + 0.156 * scale
		return S.Rig(links, S.Board(Vector3.new(0, -4.1924 * scale, 0), Vector3.new(1.32, 0.5, 4.6), 0.74), sole), links, sole
	end

	-- as juntas de volta para as peças: onde o pé (a sola) foi parar de verdade
	local function soles(links: any, joints: any, sole: number): { [string]: any }
		local out = { HumanoidRootPart = CFrame.new() }
		for _, name in { "Root", "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle" } do
			local j = body.joints[name]
			out[j[2]] = out[j[1]] * links[name].C0 * joints[name] * links[name].C1:Inverse()
		end
		return { Right = out.RightFoot * CFrame.new(0, -(sole - links.RightAnkle.C1.Position.Y), 0), Left = out.LeftFoot * CFrame.new(0, -(sole - links.LeftAnkle.C1.Position.Y), 0) }
	end

	-- o pé plantado encosta (sem furar nem flutuar), na prancha ou no chão, em todos os movimentos e em todos os corpos
	local worst = { deck = 0, ground = 0, dip = 0, miss = 0 }
	for _, build in { { 1, 1 }, { 0.85, 1 }, { 1.1, 1 }, { 1, 0.9 } } do
		local rig, links, sole = rigOf(build[1], build[2])
		local floor = rig.Board.At.Y
		for _, name in { "Idle", "Glide", "Push", "Kick", "TurnL", "TurnR", "Air", "Hold", "Land", "Brake", "On" } do
			local lean = if name == "TurnL" then X.Lean elseif name == "TurnR" then -X.Lean else 0
			for i = 0, 60 do
				local at = S.Length(name) * i / 60
				local rider = S.Pose(name, at, lean)
				local pose = S.Solve(rig, rider)
				local feet = soles(links, pose.Joints, sole)
				local where = string.format("%s %.2f s (tamanho %.2f, perna %.2f)", name, at, build[1], build[2])
				worst.miss = math.max(worst.miss, pose.Miss)
				t.check(pose.Miss <= 0.03, where .. ": o pé não alcança o lugar por " .. pose.Miss)
				for side, letter in { Right = "R", Left = "L" } do
					local on, y, tip = rider.v[S.At[letter .. "o"]], rider.v[S.At[letter .. "F"] + 1], rider.v[S.At[letter .. "t"]]
					local foot = feet[side]
					if on >= 0.999 then -- na prancha: a sola vista da lixa
						local home = CFrame.new(rig.Board.At)
						local spot = (pose.Deck * home):Inverse() * foot
						local gap = spot.Position.Y - S.Top(rig.Board, spot.Position.Z)
						if y <= 0.001 and math.abs(tip) < 1 then
							worst.deck = math.max(worst.deck, math.abs(gap))
							t.check(math.abs(gap) <= 0.03, where .. ": o pé " .. side .. " a " .. gap .. " da lixa")
							t.check(math.abs(spot.Position.X) <= 0.45, where .. ": o pé fora da prancha")
						else
							t.check(gap >= -0.04, where .. ": o pé " .. side .. " furou a lixa em " .. gap)
						end
					elseif on <= 0.001 then -- no chão: nem a ponta nem o calcanhar entram nele
						for _, z in { -0.4, 0.32 } do
							local low = (foot * Vector3.new(0, 0, z)).Y - floor
							worst.dip = math.min(worst.dip, low)
							t.check(low >= -0.06, where .. ": o pé " .. side .. " entrou no chão " .. low)
						end
						if y <= 0.001 and math.abs(tip) < 1 then
							local gap = math.abs(foot.Position.Y - floor)
							worst.ground = math.max(worst.ground, gap)
							t.check(gap <= 0.03, where .. ": o pé " .. side .. " flutua " .. gap)
						end
					end
				end
			end
		end
	end
	print(string.format("    skate: pé na lixa até %.3f, no chão até %.3f, ponta no chão %.3f, alcance %.3f", worst.deck, worst.ground, worst.dip, worst.miss))

	-- um passeio de verdade: { segundos, velocidade, curva (rad/s), pulo? }
	local DT = 1 / 60
	local function run(rider: any, seconds: number, speed: number, turn: number?, style: string?, carry: boolean?, watch: ((any) -> ())?): { [string]: number }
		local seen: { [string]: number } = {}
		for _ = 1, math.floor(seconds / DT + 0.5) do
			S.Step(rider, { Speed = speed, Turn = turn or 0, Rise = 0, Ground = true, Height = 0, Carry = carry }, DT, style or "Classico", X)
			for name in rider.Events do
				seen[name] = (seen[name] or 0) + 1
			end
			if watch then
				watch(rider)
			end
		end
		return seen
	end
	local function jump(rider: any, speed: number, rise: number, style: string): any
		local top = { Flip = 0, Spin = 0, Whirl = 0, Grab = 0, pops = 0 }
		local y, v = 0, rise
		repeat
			S.Step(rider, { Speed = speed, Turn = 0, Rise = v, Ground = false, Height = y, Gravity = 196.2 }, DT, style, X)
			for _, name in { "Flip", "Spin", "Whirl", "Grab" } do
				top[name] = math.max(top[name], rider[name])
			end
			top.pops += if rider.Events.Pop then 1 else 0
			y += v * DT - 196.2 * DT * DT / 2
			v -= 196.2 * DT
		until y <= 0
		S.Step(rider, { Speed = speed, Turn = 0, Rise = 0, Ground = true, Height = 0 }, DT, style, X)
		top.land = rider.Events.Land
		return top
	end

	-- parado: nunca a pose congelada: um pé no chão, a prancha rola e a cabeça olha em volta
	local r = S.New(0)
	local low, high, look = 9, -9, { 9, -9 }
	run(r, 6, 0, 0, nil, nil, function(now)
		local z, n = now.v[S.At.Bp + 2], now.v[S.At.N + 1]
		low, high = math.min(low, z), math.max(high, z)
		look = { math.min(look[1], n), math.max(look[2], n) }
		t.check(now.v[S.At.Ro] <= 0.001, "parado, o pé direito fica no chão")
	end)
	t.check(high - low >= 0.8, "parado, a prancha rola para a frente e para trás: " .. high - low)
	t.check(look[2] - look[1] >= 50, "parado, ele olha em volta")

	-- a arrancada: três remadas seguidas; em cruzeiro, uma a cada ~2,4 s; mais depressa, mais remadas
	t.eq(run(r, 1.5, X.Pace).Push, X.Kicks, "a arrancada")
	run(r, 3, X.Pace)
	local calm = run(r, 24, X.Pace).Push
	t.check(calm >= 9 and calm <= 11, "uma remada a cada ~2,4 s: " .. calm .. " em 24 s")
	local fast = run(r, 24, X.Pace * X.Rate[2]).Push
	t.check(fast > calm, "mais depressa, mais remadas: " .. fast)
	-- entre uma e outra, os dois pés na prancha e o corpo trocando de lado
	local both, left, right = 0, 0, 0
	run(r, 10, X.Pace, 0, nil, nil, function(now)
		both += if now.v[S.At.Ro] > 0.99 and now.v[S.At.Lo] > 0.99 then 1 else 0
		left, right = math.min(left, now.v[S.At.Bp]), math.max(right, now.v[S.At.Bp])
	end)
	t.check(both >= 200, "o deslize entre as remadas")
	t.check(right - left > 0.35, "a prancha costura a rua: " .. right - left)

	-- a curva: o corpo tomba para o lado dela, até o limite, e não rema no meio
	t.eq(run(r, 2, X.Pace, 3).Push or 0, 0, "não rema na curva fechada")
	t.check(math.abs(r.Lean - X.Lean) < 0.01, "curva para a esquerda: " .. r.Lean)
	run(r, 2, X.Pace, -3)
	t.check(math.abs(r.Lean + X.Lean) < 0.01, "curva para a direita: " .. r.Lean)
	run(r, 1.5, X.Pace)

	-- o pulo: cada estilo com a sua manobra, a volta sempre inteira no pouso; no trampolim, mais voltas
	local names = {}
	for _, style in Config.Store.Skates.Order do
		local trick = S.Tricks[style]
		t.check(trick, "sem manobra: " .. style)
		local once, twice = jump(r, X.Pace, 50, style), nil
		run(r, 1, X.Pace)
		twice = jump(r, X.Pace, 95, style)
		run(r, 1, X.Pace)
		t.eq(once.pops, 1, style .. ": uma batida de rabo")
		t.check(once.land and once.land > 0 and twice.land > once.land, style .. ": o pouso")
		for name, turns in { Flip = trick.Flip or 0, Spin = trick.Spin or 0, Whirl = trick.Whirl or 0 } do
			t.check(math.abs(once[name] - turns * 2 * math.pi) < 0.02, style .. ": " .. name .. " no pulo comum: " .. once[name])
			t.check(math.abs(twice[name] - turns * 4 * math.pi) < 0.02, style .. ": " .. name .. " no trampolim: " .. twice[name])
		end
		t.check((once.Grab > 0.95) == (trick.Grab == true), style .. ": a mão na prancha")
		table.insert(names, string.format("%.0f/%.0f/%.0f/%.0f", once.Flip, once.Spin, once.Whirl, once.Grab))
	end
	table.sort(names)
	for i = 2, #names do
		t.check(names[i] ~= names[i - 1], "duas manobras iguais: " .. names[i])
	end

	-- a freada só de quem vinha depressa; depois, parado de novo
	t.check((run(r, 0.6, 0).Brake or 0) >= 10, "a freada")
	t.eq(run(r, 1, 0).Brake or 0, 0, "a freada acaba")
	t.check(r.v[S.At.Ro] <= 0.001, "e o pé desce")
	run(r, 0.6, X.BrakeFrom * 0.6)
	t.eq(run(r, 0.5, 0).Brake or 0, 0, "devagar não freia")

	-- subir: a prancha sai da mão e ele cai em cima dela
	local new = S.New(1)
	S.Mount(new)
	run(new, S.Length("On") + 0.1, 0)
	t.check(new.on == nil and new.v[S.At.Lo] > 0.99, "subiu")

	-- nada pula de um quadro para o outro: a sola anda no máximo isto por quadro (60 por segundo)
	local rig, links, sole = rigOf(1, 1)
	local who, last, most, where = S.New(0), nil, 0, ""
	local function smooth(now: any)
		local feet = soles(links, S.Solve(rig, now).Joints, sole)
		if last and now.Whirl == 0 then
			for _, side in { "Right", "Left" } do
				local far = (feet[side].Position - last[side].Position).Magnitude
				if far > most then
					most, where = far, string.format("%s %s %.2f", side, now.mode, now.since)
				end
			end
		end
		last = if now.Whirl == 0 then feet else nil
	end
	run(who, 2, 0, 0, nil, nil, smooth)
	run(who, 8, X.Pace, 0, nil, nil, smooth)
	run(who, 1, X.Pace, 3, nil, nil, smooth)
	run(who, 1, X.Pace, -3, nil, true, smooth)
	run(who, 3, 0, 0, nil, true, smooth)
	run(who, 0.3, X.Pace, 0, nil, nil, smooth) -- para no meio da arrancada
	run(who, 2, 0, 0, nil, nil, smooth)
	print(string.format("    skate: o pé anda até %.2f por quadro (%s)", most, where))
	t.check(most <= 0.55, "o pé deu um salto de " .. most .. ": " .. where)

	-- "menos movimento": a pose de andar, parada, com a prancha quieta
	local still = S.New(0)
	local first = nil
	for i = 1, 60 do
		S.Step(still, { Speed = X.Pace, Turn = i, Rise = 0, Ground = i % 9 > 2, Height = 0, Still = true }, DT, "Fogo", X)
		local p = S.Solve(rig, still)
		first = first or p
		t.check((p.Deck.Position - (first :: any).Deck.Position).Magnitude < 1e-4 and still.Flip == 0 and still.Lean == 0, "parada com menos movimento")
		t.eq(next(still.Events), nil)
	end

	-- as distâncias cabem dentro da do BodyAnim
	t.check(X.Near < X.Mid and X.Mid < Config.BodyAnim.Far, "as distâncias")
end
