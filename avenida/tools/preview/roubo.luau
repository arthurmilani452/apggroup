--[[
	A cena do roubo do caixa (Shared/RobActs) em números, para o roubo.py montar as fotos e o filme de estudo fora do Roblox: as mesmas contas do
	jogo (Shared/RobPose), no boneco R15 padrão (boneco_r15.json).
	  lune run avenida/tools/preview/roubo entrada.json saida.json     (rode da pasta do repositório)
	entrada: { shop, hold? (sem ele, o segurar da loja), aspect, home = { x, y, z, giro }, high = altura do caixa, times = { segundos desde o
	começo do segurar }, check? = a conferência (mãos que não chegam, o caixa fora da tela), item? = { rarity, size = { x, y, z } }: a cena do item
	de vitrine dessa raridade (Shared/RobItems), no lugar da do caixa; flip? = a câmera espelhada; turns? = o giro de cada câmera (graus);
	part? = "Pop" ou "Shock": as partes que só tocam ao vivo (RobItemsHack), e aí times conta do começo dela }
	saída:   por instante: as peças do corpo, a câmera, o caixa, a gaveta, o saco, a ferramenta e o dinheiro, tudo no quadro do caixa
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local parent = setmetatable({}, {
			__index = function(_, k: string)
				return k
			end,
		})
		local env = setmetatable({ CFrame = roblox.CFrame, Vector3 = roblox.Vector3, script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local RobPose, RobActs, RobMoney, RobGlass = load("RobPose"), load("RobActs"), load("RobMoney"), load("RobGlass")
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local joints = {}
for name, j in rig.joints do
	joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
end
local RIG = { Stand = rig.hip + 1, Scale = 1, Joints = joints }

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

-- as peças do corpo a partir das juntas
local function parts(state: any): { [string]: { number } }
	local out = { HumanoidRootPart = state.Root }
	local left = table.clone(joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = out[j.From]
			if base then
				out[j.To] = base * j.C0 * (state.Joints[name] or CFrame.new()) * j.C1:Inverse()
				left[name] = nil
				moved = true
				break
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	local list = {}
	for name, cf in out do
		list[name] = nums(cf)
	end
	return list
end

local function vec(v: any): { number }
	return { v.X, v.Y, v.Z }
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local Config = load("Config")
local shop = Config.Shops[ask.shop] or Config.SmallShops[ask.shop]
local act = if ask.item then load("RobItems").For(ask.shop, ask.item.rarity) else RobActs.For(ask.shop)
assert(act, "sem cena: " .. tostring(ask.shop))
if ask.flip and ask.item then -- no jogo a cena inteira passa para o outro lado, não só a câmera
	act, ask.flip = RobPose.Mirror(act), false
end
local hold, aspect = ask.hold or (if ask.item then Config.Loot.Hold[ask.item.rarity] or act.Hold else shop.Hold), ask.aspect or 16 / 9
if ask.item then
	(RIG :: any).Item = Vector3.new(ask.item.size[1], ask.item.size[2], ask.item.size[3])
end
local home = CFrame.new(ask.home[1], ask.home[2], ask.home[3]) * CFrame.Angles(0, math.rad(ask.home[4]), 0)
local LIVE = if ask.part then act.Enter.Length + 0.35 * act.Drift else 0 -- a parte ao vivo toca no meio do serviço
local beats = if ask.part then RobMoney.Segment(act, RIG, ask.part, LIVE, home) else RobMoney.Plan(act, RIG, hold, home)
local total = hold + RobPose.Length(act)

local function at(now: number): (any, string, number, number, any)
	local after = if now >= hold then now - hold else nil
	local phase, t, loop = RobPose.At(act, now, hold, after)
	if ask.part then
		phase, t, loop = ask.part, math.min(now - LIVE, act[ask.part].Length), 1
	end
	local shake = RobPose.Shake(act, beats, now)
	local state = RobPose.Solve(act, RIG, phase, t, home, { Shake = shake, Progress = RobPose.Progress(act, now, hold, after) })
	return state, phase, t, loop, shake
end

-- a conferência: o quanto falta para cada mão e pé, o pulo entre a chegada e a Work, e onde o caixa e o ladrão caem na tela
local function check(): any
	local rep: any = { miss = {}, seam = {}, view = {}, cams = {} }
	local function seen(cam: any, fov: number, ratio: number, p: any): { number }
		local q = cam:PointToObjectSpace(p)
		local k = math.tan(math.rad(fov / 2))
		return { q.X / (-q.Z * k * ratio), q.Y / (-q.Z * k), q.Z }
	end
	-- em cada quadro que a cena marcou, a mão (o pé) tem de estar onde ela pediu
	for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab", "Leave" } do
		for _, key in (act[phase] or { Keys = {} }).Keys do
			for _, limb in { "R", "L", "RF", "LF" } do
				local v = key[limb]
				if v and v[1] ~= "B" then
					local state = RobPose.Solve(act, RIG, phase, key.T, home, { Progress = if phase == "Enter" then 0 elseif phase == "Work" or phase == "WorkB" then 0.5 else 1 })
					if state.Miss[limb] > 0.45 then
						table.insert(rep.miss, { phase = phase, at = key.T, limb = limb, far = state.Miss[limb] })
					end
				end
			end
		end
	end
	local step = 1 / 30
	for i = 0, math.floor(total / step) do
		local now = i * step
		local state, phase, t = at(now)
		local row: any = { t = now, phase = phase, at = t }
		local cam, fov = RobPose.Camera(act, phase, t, hold, 16 / 9, nil, now)
		row.cam, row.fov, row.chest, row.head = vec(cam.Position), fov, vec(state.Torso.Position), vec((state.Torso * CFrame.new(0, 1.6, 0)).Position)
		row.view = {}
		for _, ratio in { 2.16, 16 / 9, 4 / 3 } do
			local c2, f2 = RobPose.Camera(act, phase, t, hold, ratio, nil, now)
			table.insert(row.view, { ratio = ratio, box = seen(c2, f2, ratio, if ask.item and state.Item then state.Item * Vector3.new(0, RIG.Item.Y * state.ItemScale / 2, 0) else Vector3.new(0, ask.high / 2, 0)), chest = seen(c2, f2, ratio, state.Torso.Position), head = seen(c2, f2, ratio, (state.Torso * CFrame.new(0, 1.9, 0)).Position) })
		end
		table.insert(rep.view, row)
	end
	-- a Work começa de onde ela mesma acaba: a chegada tem de acabar na mesma pose
	if not act.Work then
		return rep
	end
	local a = RobPose.Solve(act, RIG, "Enter", act.Enter.Length, home)
	local b = RobPose.Solve(act, RIG, "Work", act.Work.Length, home)
	if act.WorkB then -- e a WorkB também
		local c = RobPose.Solve(act, RIG, "WorkB", act.WorkB.Length, home)
		assert((c.Torso.Position - b.Torso.Position).Magnitude < 0.05 and (c.Palms.R.Position - b.Palms.R.Position).Magnitude < 0.05, "a WorkB tem de acabar na pose do fim da Work")
	end
	rep.seam = { torso = (a.Torso.Position - b.Torso.Position).Magnitude, R = (a.Palms.R.Position - b.Palms.R.Position).Magnitude, L = (a.Palms.L.Position - b.Palms.L.Position).Magnitude, drawer = math.abs(a.Drawer - b.Drawer), bag = math.abs(a.Bag - b.Bag) }
	return rep
end

-- procura a inclinação do corpo que faz as mãos chegarem, nos quadros em que faltou: escreve a sugestão (Root e Waist) para copiar no ato
local function tune()
	local rng = 1
	local function random(): number
		rng = (rng * 16807) % 2147483647
		return rng / 2147483647 * 2 - 1
	end
	for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab", "Leave" } do
		for _, key in (act[phase] or { Keys = {} }).Keys do
			local function cost(root: any, waist: any): (number, number)
				local copy = table.clone(act)
				local clip = table.clone(act[phase])
				local keys = table.clone(clip.Keys)
				keys[table.find(clip.Keys, key) :: number] = (function()
					local k = table.clone(key)
					k.Root, k.Waist = root, waist
					return k
				end)()
				clip.Keys = keys
				copy[phase] = clip
				local state = RobPose.Solve(copy, RIG, phase, key.T, home, { Progress = if phase == "Enter" then 0 elseif phase == "Work" or phase == "WorkB" then 0.5 else 1 })
				local far = 0
				for _, limb in { "R", "L", "RF", "LF" } do
					if key[limb] and key[limb][1] ~= "B" then
						far = math.max(far, state.Miss[limb])
					end
				end
				return far, state.Torso.Position.Y
			end
			local now = RobPose.Solve(act, RIG, phase, key.T, home)
			local worst = 0
			for _, limb in { "R", "L", "RF", "LF" } do
				if key[limb] and key[limb][1] ~= "B" then
					worst = math.max(worst, now.Miss[limb])
				end
			end
			if worst < 0.2 then
				continue
			end
			local root = { 0, 0, 0, 0, 0, 0 }
			local waist = { 0, 0, 0 }
			for i, v in key.Root or {} do
				root[i] = v
			end
			for i, v in key.Waist or {} do
				waist[i] = v
			end
			local base, best, bestCost = { table.clone(root), table.clone(waist) }, { root, waist }, 1e9
			local span = { 26, 24, 12, 0.35, 0.45, 0.6 }
			for n = 1, 1600 do
				local k = if n < 800 then 1 else 0.3
				local from = if n < 800 then base else best
				local r2, w2 = {}, {}
				local far = 0
				for i = 1, 6 do
					r2[i] = from[1][i] + random() * span[i] * k
					far += math.abs(r2[i] - base[1][i]) / span[i]
				end
				for i = 1, 3 do
					w2[i] = from[2][i] + random() * ({ 26, 40, 12 })[i] * k
					far += math.abs(w2[i] - base[2][i]) / ({ 26, 40, 12 })[i]
				end
				local c = math.max(0, cost(r2, w2) - 0.1) * 10 + far * 0.12
				if c < bestCost then
					bestCost, best = c, { r2, w2 }
				end
			end
			local function text(list: any, digits: number): string
				local out = {}
				for i, v in list do
					table.insert(out, string.format(if i <= 3 then "%.0f" else "%." .. digits .. "f", v))
				end
				return "{ " .. table.concat(out, ", ") .. " }"
			end
			print(string.format("%s T=%.2f: faltavam %.2f, ficam %.2f com Root = %s, Waist = %s", phase, key.T, worst, (cost(best[1], best[2])), text(best[1], 2), text(best[2], 2)))
		end
	end
end
if ask.tune then
	tune()
end

local out = {}
for _, when in ask.times or {} do
	local now = when + LIVE
	local state, phase, t, loop, shake = at(now)
	local after = if now >= hold then now - hold else nil
	local cam, fov, far = RobPose.Camera(act, phase, t, hold, aspect, beats, now, ask.flip == true, ask.turns)
	local row: any = {
		t = now, phase = phase, at = t, loop = loop, parts = parts(state), cam = nums(cam), fov = fov, far = far, drawer = state.Drawer * (act.Slide or 0),
		register = nums(state.Lift * shake), bag = state.Bag, bagAt = nums(state.BagAt), tool = state.Tool and nums(state.Tool) or nil, model = act.Model,
		noteSize = (act.Money or {}).Scale or 1, drops = {}, bangs = {}, glints = {}, bills = {}, coins = {}, wads = {}, bits = {}, sparks = {}, keys = {}, beats = {}, cut = {},
	}
	for _, side in { "R", "L" } do
		if state.Holding[side] then
			table.insert(row.wads, nums(state.Palms[side]))
		end
	end
	local fly = RobMoney.Flying(act, beats, now)
	for _, cf in fly.Bills do
		table.insert(row.bills, nums(cf))
	end
	for _, cf in fly.Coins do
		table.insert(row.coins, nums(cf))
	end
	for _, v in fly.Confetti do
		table.insert(row.bits, { nums(v[1]), RobMoney.Colors[v[2]] })
	end
	for _, v in fly.Sparks do
		table.insert(row.sparks, { vec(v[1]), v[2] })
	end
	for _, v in fly.Drops do
		table.insert(row.drops, { vec(v[1]), v[2] })
	end
	for _, v in fly.Bangs do
		table.insert(row.bangs, { nums(v[1]), v[2] })
	end
	for _, v in fly.Keys do
		table.insert(row.keys, { vec(v[1]), v[2], v[3] })
	end
	if ask.item then
		row.item, row.itemScale, row.hair = state.Item and nums(state.Item) or nil, state.ItemScale, state.Hair
		row.prop, row.propScale, row.propModel = state.Prop and nums(state.Prop) or nil, state.PropScale, act.Prop
		row.glass, row.lines, row.beams, row.tunes = {}, {}, {}, {}
		for _, v in fly.Glass do
			table.insert(row.glass, { nums(v[1]), v[2] })
		end
		for _, v in fly.Tunes do
			table.insert(row.tunes, { nums(v[1]), v[2], v[3] == true })
		end
		for i, line in state.Lines do
			local def = act.Lines[i]
			local n, last = if def.Sag then 7 else 1, line[1] -- (a barriga do fio mole: como no RobStage)
			for k = 1, n do
				local u = k / n
				local point = line[1]:Lerp(line[2], u) - Vector3.yAxis * (4 * (def.Sag or 0) * u * (1 - u))
				table.insert(row.lines, { vec(last), vec(point), def.Thick or 0.12, def.Color or { 214, 178, 120 } })
				last = point
			end
		end
		if state.Beams > 0.02 then
			for _, v in RobMoney.Beams(act, now) do
				table.insert(row.beams, { vec(v[1]), vec(v[2]), 0.09 * state.Beams })
			end
		end
		-- o vidro, a estrela da pancada, os raios e as luzes: o que o StarterPlayerScripts/RobCase faz no jogo
		local broken = nil
		row.sheets, row.cracks, row.shards, row.stars, row.rays, row.lamps = {}, {}, {}, {}, {}, {}
		for i, b in beats do
			broken = broken or (b.kind == "Burst" and b.t or nil)
			local age = now - b.t
			if (b.kind == "Hit" or b.kind == "Burst") and b.at and age >= 0 and (act.Break or act.Cut) then
				for _, v in RobGlass.Star(i * 20, age, b.power) do
					table.insert(row.stars, { nums(CFrame.new(b.at[1], b.at[2], b.at[3]) * v[1]), vec(v[2]), b.kind == "Hit" })
				end
			end
		end
		row.icy = (act.Break or act.CutGlass) and true or false
		local burst = broken
		broken = (act.Break or act.Cut) and broken and now >= broken
		local function sheet(at: any, rows: any, kinds: any)
			for _, v in rows do
				if kinds[v[1]] then
					table.insert(row.sheets, { v[1], nums(at * CFrame.new(v[2], v[3], 0) * CFrame.Angles(0, 0, math.rad(v[6]))), v[4], v[5] })
				end
			end
		end
		for _, v in RobGlass.Case(act) do
			sheet(v[1], RobGlass.Sheet(v[2], v[3], nil, v[4]), { Glass = true, Shine = true, Edge = true })
		end
		if act.Pane then
			local p, cut = act.Pane, act.Cut
			local place = CFrame.new(p[1], p[2] + p[5] / 2 + p[6] * state.Pane, p[3])
			local hole = if broken and cut and not act.Break then { cut[1] - p[1], cut[2] - p[2] - p[5] / 2, cut[4] } else nil
			local whole = not (broken and act.Break)
			sheet(place, RobGlass.Sheet(p[4], p[5], hole), { Glass = whole, Shine = whole, Edge = true })
		end
		if act.Break and broken then
			row.solid = RobGlass.Solid(now - burst)
			for _, v in RobGlass.Shards(act, now - burst, 1, total - now) do
				table.insert(row.shards, { nums(v[1]), vec(v[2]), v[3], v[4] })
			end
			for _, v in RobGlass.Glints(act, now - burst) do
				table.insert(row.glints, { nums(CFrame.lookAt(v[1], cam.Position) * CFrame.Angles(0, 0, v[3])), v[2] })
			end
		end
		if act.Break then
			for _, v in RobGlass.Cracks(act, state.Web, if broken then now - burst else nil) do
				local at, size = RobGlass.Plate(v[1], v[2], v[3])
				table.insert(row.cracks, { vec(v[1]), vec(v[2]), v[3], nums(at), vec(size) })
			end
		end
		if state.Glory > 0.02 and state.Item then
			local middle = (state.Item * CFrame.new(0, (act.Carry or 2.6) * 0.42, 0)).Position
			local back = CFrame.lookAt(middle, cam.Position) * CFrame.new(0, 0, 1.1)
			for _, v in RobGlass.Rays(now, 3.4 * state.Glory) do
				table.insert(row.rays, { nums(back * v[1]), vec(v[2]) })
			end
		end
		local order = { Enter = 1, Work = 2, WorkB = 2, Pop = 2, Shock = 2, Last = 3, Grab = 4, Leave = 5 }
		for i, v in act.Lights or {} do
			local lit = order[phase] >= order[v[9] or "Enter"] and order[phase] < (if v[10] then order[v[10]] else 9)
			if v[12] then -- só na parte dela
				lit = phase == v[9]
			end
			local pulse = if v[11] then 0.25 + 0.75 * math.max(0, math.sin(now * 2 * math.pi * v[11])) else 1
			row.lamps[i] = { v[1], v[2], v[3], v[4], if lit then v[5] * pulse else 0, v[6], v[7], v[8] }
		end
	end
	if act.CutGlass then
		local done = RobPose.Progress(act, now, hold, after)
		row.cutColor, row.score = act.CutColor, {}
		for i = 0, math.ceil(done * 28) do
			table.insert(row.score, vec((state.Lift * shake * RobPose.CutAt(act, math.min(done, i / 28))).Position))
		end
		row.torch = phase == "Work" or phase == "WorkB"
		if row.torch then
			table.insert(row.cut, nums(state.Lift * shake * RobPose.CutAt(act, done)))
			for _, v in RobMoney.Torch(act, now, hold, state.Lift * shake) do
				table.insert(row.sparks, { vec(v[1]), v[2] })
			end
		end
		if after and done >= 1 and state.Prop then
			row.glassDisc = nums(state.Prop * CFrame.new(0, 0, act.DiscAt or 0) * CFrame.Angles(0, 0, math.pi / 2))
			row.glassDisc[13] = act.Cut[4]
		end
	elseif act.Cut then
		local C = state.Lift * shake
		local done = RobPose.Progress(act, now, hold, after)
		row.torch = phase == "Work" or phase == "WorkB"
		if row.torch then
			for _, v in RobMoney.Torch(act, now, hold, C) do
				table.insert(row.sparks, { vec(v[1]), v[2] })
			end
		end
		for i = 0, math.floor(done * 28) do
			table.insert(row.cut, nums(C * RobPose.CutAt(act, i / 28)))
		end
		if after then
			row.disc = nums(RobMoney.Disc(act, after))
			row.disc[13] = act.Cut[4]
		end
	end
	for _, b in beats do
		local age = now - b.t
		if age >= 0 and age < 0.6 then
			table.insert(row.beats, { kind = b.kind, age = age, power = b.power, at = b.at or b.from and vec(b.from.Position), mouth = b.from and vec(b.from.Position) or nil, to = b.to and vec(b.to) or nil, out = b.from and vec(b.from.LookVector) or nil })
		end
	end
	table.insert(out, row)
end
local list = {}
for _, b in beats do
	table.insert(list, { t = b.t, kind = b.kind, power = b.power, sounds = (act.Sounds or {})[b.kind] or RobActs.Sounds[b.kind] or {} })
end
fs.writeFile(process.args[2], serde.encode("json", { rows = out, beats = list, hold = hold, length = RobPose.Length(act), bag = act.Bag, cut = act.Cut, light = act.Light, grade = act.Grade, shots = act.Shots, report = if ask.check then check() else nil }))
