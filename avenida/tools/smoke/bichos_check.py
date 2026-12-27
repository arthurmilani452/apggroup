#!/usr/bin/env python3
"""
Confere os bichos com juntas (Config.CritterLook) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/bichos_check.py            # roda as duas partes e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/bichos_check.py rua        # só os da rua (Critters.luau); mar: só os do mar (WorldLife.luau)
    python3 avenida/tools/smoke/bichos_check.py --script   # só imprime o script Luau que seria enviado (o da rua, ou o da parte pedida)

O preparo é o do critters_check.py e o do mar_check.py (as telas de verdade com o jogador, a câmera e a lista de jogadores de mentira; o mapa do gerador de
agora). Os modelos novos ainda não têm número: no lugar de cada um entra um boneco de caixinhas (uma por peça, com os nomes e os lugares do models.json), que
é tudo o que a tela usa. O ponto que pisa no chão (a ponta do dedo) é calculado por essas caixinhas, no mundo, quadro a quadro. Na rua:
  1. a tela pega o modelo de juntas no lugar do de sempre, inteiro, sem colisão e sem a Pivot;
  2. o pombo perto da câmera: a cabeça vai e vem em relação ao corpo, bica o chão, e o pé que está no chão não patina; um gordo em cada bando;
  3. longe (mais de CritterLook.Near), atrás da câmera e com menos movimento: nenhuma junta mexe, e o corpo continua andando;
  4. alguém chega: o bando voa de asa aberta (perto, longe ou com gráficos baixos) e pousa de asa fechada;
  5. o caranguejo anda de lado, para e vira com a pata firme no chão, belisca, e levanta as garras para quem chega a menos de 5 studs;
  6. o cão e o gato: o dono anda, dá meia-volta e para, e a pata que está no chão não patina; aí eles sentam e fazem a mania deles (a orelha, a pata lambida);
  7. o gorro de Natal fica na cabeça e vai junto com ela;
  8. o tempo das contas de 24 pombos e de 8 caranguejos; nenhum erro nem aviso no LogService.
O servidor de teste às vezes trava por um instante, e a tela anda no máximo 0,25 s por quadro. Por isso as esperas contam o tempo como ela conta, a pisada
que uma travada cortou recomeça do zero, as contas são medidas em 21 lotes (vale o do meio), e a linha do fim diz quantas travadas houve.
No mar (os saltos mais seguidos só no teste):
  1. antes dos modelos novos, saltam os de hoje e voam as gaivotas de peças simples; quando os novos chegam, entram no lugar e não sobra nenhum dos outros;
  2. perto, o corpo dobra no salto (o do golfinho para cima e para baixo, o do peixe para os lados), a cambalhota vira o golfinho de barriga para cima, e o
     arco é o de sempre; a asa da gaivota dobra no pulso, e só uma de cada três leva o chinelo;
  3. o cardume é pintado nas cores do Config, com as nadadeiras mais escuras e a faixa branca no lugar;
  4. longe do limite de cada um, com gráficos baixos e com menos movimento: o bicho anda duro, sem junta nenhuma mexendo.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import critters_check  # noqa: E402
import game_check  # noqa: E402
import luau_exec  # noqa: E402
import mar_check  # noqa: E402

CUT = "-- 1) sem Models3D: os de blocos"
SEA_CUT = "-- só o Peixe e o Golfinho, e saltos mais seguidos"


def rows():
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {r["name"]: r for r in json.load(f)}


def stand_ins(*others):
    """{ BicPombo = { { nome, x, y, z }, ... } }: uma caixinha por peça, no centro dela. others: os de hoje que também entram."""
    out = []
    for name, row in rows().items():
        if name.startswith("Bic") or name in others:
            parts = ", ".join(f'{{ "{p}", {c[0]!r}, {c[1]!r}, {c[2]!r} }}' for p, c in row["part_centers"].items() if p != "Pivot")
            out.append(f"{name} = {{ {parts} }}")
    return "{ " + ", ".join(out) + " }"


PUPPET = r"""
local CM = require(Shared.CritterMoves)
local LOOK = Config.CritterLook
local STAND = --STAND-INS--
local models = Instance.new("Folder")
models.Name = "Models3D"
local function puppet(name, list)
	local m = Instance.new("Model")
	m.Name = name
	local function box(label, x, y, z)
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Anchored = label, Vector3.new(0.1, 0.1, 0.1), CFrame.new(20 + x, 900 + y, -30 + z), true
		p.Parent = m
	end
	box("Pivot", 0, 0, 0)
	for _, row in list do
		box(row[1], row[2], row[3], row[4])
	end
	m.Parent = models
end
"""

BODY = r"""
local Critters = require(holder.Critters)
local RunService = game:GetService("RunService")
for name, list in STAND do
	puppet(name, list)
end
puppet("GorroNatal", { { "Pele_F4F9FF", 0, 0, 0 }, { "Gorro_E8303E", 0, 0.35, 0 } })
models.Parent = ReplicatedStorage

local function centerOf(model, piece)
	for _, row in STAND[model] do
		if row[1] == piece then
			return Vector3.new(row[2], row[3], row[4])
		end
	end
	error(model .. " sem " .. piece)
end
-- a primeira peça de um rótulo, no boneco e na tela
local function pieceOf(model, label)
	for _, row in STAND[model] do
		if string.match(row[1], "^([^_]+)_") == label then
			return row[1]
		end
	end
	error(model .. " sem o rótulo " .. label)
end
-- quanto a junta girou e andou desde o desenho, em relação ao corpo do bicho
local function turned(m, model, label)
	local name, base = pieceOf(model, label), pieceOf(model, "Corpo")
	local a, b = m:FindFirstChild(name, true), m:FindFirstChild(base, true)
	local rel = b.CFrame:ToObjectSpace(a.CFrame)
	return rel
end
-- um ponto do desenho, agora, no mundo, preso à peça de um rótulo
local function pointNow(m, model, label, spot)
	local name = pieceOf(model, label)
	return m:FindFirstChild(name, true).CFrame * (spot - centerOf(model, name))
end
local function bodies(kind)
	local list = {}
	local folder = Workspace:FindFirstChild("Critters")
	for _, m in if folder then folder:GetChildren() else {} do
		if m.Name == kind then
			table.insert(list, m)
		end
	end
	return list
end
local function near(list, x, z, r)
	local out_ = {}
	for _, m in list do
		local p = m:FindFirstChildWhichIsA("BasePart").Position
		if (p.X - x) ^ 2 + (p.Z - z) ^ 2 < r * r then
			table.insert(out_, m)
		end
	end
	return out_
end
local function lookAt(x, y, z, dist)
	camera.CFrame = CFrame.lookAt(Vector3.new(x, y + 5, z + dist), Vector3.new(x, y, z))
end

-- um quadro: o tempo que a tela conta nele (no máximo 0,25 s) e se foi uma travada do servidor
local froze = { n = 0, worst = 0, frames = 0 }
local function beat()
	local dt = task.wait()
	froze.frames += 1
	froze.worst = math.max(froze.worst, dt)
	froze.n += if dt > 0.065 then 1 else 0
	return math.min(dt, 0.25), dt > 0.065
end
local function rest(seconds)
	local gone = 0
	while gone < seconds do
		local dt = beat()
		gone += dt
	end
end

-- olha `seconds` s, quadro a quadro: { quanto cada junta girou (o maior menos o menor), o quanto um pé escorregou na pior pisada (slip: tudo o que ele andou
-- desde que encostou no chão até sair, sem descontar quadro nenhum), quantos quadros ele pisou, o mais baixo e o mais alto que um ponto de soles chegou }
local function watch(list, model, labels, soles, ground, seconds)
	local res = { spread = {}, slip = 0, when = 0, down = 0, low = 9, up = 0, frames = 0 }
	local lo, hi, last = {}, {}, {}
	local gone, cut = 0, 0
	while gone < seconds do
		local dt, stuck = beat()
		gone += dt
		res.frames += 1
		-- numa travada a pata sai, anda e pisa de novo dentro de um quadro só (e a tela pode mostrar isso só no seguinte): essa pisada não conta
		cut = if stuck then 2 else cut - 1
		if cut > 0 then
			table.clear(last)
		end
		for i, m in list do
			if m.Parent then
				for _, label in labels do
					local rel = turned(m, model, label)
					local key = i .. label
					local v = Vector3.new(rel.LookVector.Y, rel.Position.Z, rel.RightVector.Y)
					lo[key] = if lo[key] then lo[key]:Min(v) else v
					hi[key] = if hi[key] then hi[key]:Max(v) else v
				end
				for label, sole in soles do
					-- (a pata do gato rola do calcanhar para o dedo: encosta com um dos dois, e quem fica parado é o meio dela)
					local spot, touch = sole, { sole }
					if type(sole) == "table" then
						spot, touch = sole.Middle, sole.Touch
					end
					local h = 9
					for _, q in touch do
						h = math.min(h, pointNow(m, model, label, q).Y - ground)
					end
					res.low = math.min(res.low, h)
					res.up = math.max(res.up, h)
					local p = pointNow(m, model, label, spot)
					local key = i .. label
					local b = last[key]
					if h >= 0.004 then
						last[key] = nil
					elseif b == nil then
						last[key] = { at = p, slid = 0 }
					else
						res.down += 1
						b.slid += math.sqrt((p.X - b.at.X) ^ 2 + (p.Z - b.at.Z) ^ 2)
						b.at = p
						if b.slid > res.slip then
							res.slip, res.when = b.slid, gone
						end
					end
				end
			end
		end
	end
	for _, label in labels do
		local most = 0
		for i in list do
			local key = i .. label
			if hi[key] then
				most = math.max(most, (hi[key] - lo[key]).Magnitude)
			end
		end
		res.spread[label] = most
	end
	return res
end

local okStart, errStart = pcall(Critters.Start, fakePeds)
out.start = { ok = okStart, err = if okStart then false else tostring(errStart) }
local flock = flocks[1]
lookAt(flock.X, flock.Y, flock.Z, 12)
rest(1.5)

-- 1) a tela usa os modelos de juntas
do
	local list = bodies("Pombo")
	local whole, solid, pivots, fat = 0, 0, 0, 0
	for _, m in list do
		local n = 0
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				n += 1
				solid += if d.CanCollide or d.CanQuery or d.CanTouch or not d.Anchored then 1 else 0
				pivots += if d.Name == "Pivot" then 1 else 0
			end
		end
		whole += if n == #STAND.BicPombo then 1 else 0
		fat += if m:FindFirstChild(pieceOf("BicPombo", "Corpo"), true).Size.X > 0.11 then 1 else 0
	end
	out.new = { n = #list, whole = whole, solid = solid, pivots = pivots, fat = fat }
end

-- 2) o pombo de perto
local TOES = { PeE = Vector3.new(-0.145, 0, -0.17), PeD = Vector3.new(0.145, 0, -0.17) }
local mine = near(bodies("Pombo"), flock.X, flock.Z, 12)
local thin = {}
for _, m in mine do
	if m:FindFirstChild(pieceOf("BicPombo", "Corpo"), true).Size.X < 0.11 then
		table.insert(thin, m)
	end
end
out.mine = #mine
out.walk = watch(thin, "BicPombo", { "Cabeca", "PeE", "AsaD" }, TOES, flock.Y, 5)
out.beak = watch(thin, "BicPombo", {}, { Cabeca = Vector3.new(0, 1.21, -0.82) }, flock.Y, 4).low

-- 3) parado de juntas: longe, atrás da câmera e com menos movimento
local function still(set)
	set()
	rest(0.4)
	local list = near(bodies("Pombo"), flock.X, flock.Z, 12)
	local before = {}
	for i, m in list do
		before[i] = m:FindFirstChild(pieceOf("BicPombo", "Corpo"), true).Position
	end
	local res = watch(list, "BicPombo", { "Cabeca", "PeE", "AsaD" }, {}, flock.Y, 2)
	local moved = 0
	for i, m in list do
		moved = math.max(moved, (m:FindFirstChild(pieceOf("BicPombo", "Corpo"), true).Position - before[i]).Magnitude)
	end
	return { n = #list, spread = res.spread, moved = moved }
end
out.far = still(function()
	lookAt(flock.X, flock.Y, flock.Z, 120)
end)
out.behind = still(function()
	camera.CFrame = CFrame.lookAt(Vector3.new(flock.X, flock.Y + 5, flock.Z + 30), Vector3.new(flock.X, flock.Y + 5, flock.Z + 60))
end)
out.calm = still(function()
	lookAt(flock.X, flock.Y, flock.Z, 12)
	fakePlayer:SetAttribute("LessMotion", true)
end)
fakePlayer:SetAttribute("LessMotion", nil)

-- 4) alguém chega: voa de asa aberta, mesmo longe da câmera; e pousa de asa fechada
local TIP = Vector3.new(0.11, 0.62, 0.88)
local function span(m)
	local a = pointNow(m, "BicPombo", "AsaD", TIP)
	local b = pointNow(m, "BicPombo", "AsaE", Vector3.new(-TIP.X, TIP.Y, TIP.Z))
	return (a - b).Magnitude
end
local function widest(list)
	local w = 0
	for _, m in list do
		w = math.max(w, span(m))
	end
	return w
end
lookAt(flock.X, flock.Y, flock.Z, 120)
rest(0.3)
out.shut = widest(mine)
root.CFrame = CFrame.new(flock.X, flock.Y + 3, flock.Z)
rest(0.7)
out.open = widest(mine)
root.CFrame = CFrame.new(0, -500, 0)
rest(P.TakeOff + P.ReturnAfter + P.Landing + 1.5)
lookAt(flock.X, flock.Y, flock.Z, 12)
rest(0.4)
out.landed = widest(mine)

-- 5) o caranguejo
if STAND.BicCaranguejo then
	local sand = sands[1]
	lookAt(sand.X, sand.Y, sand.Z, 14)
	rest(1.2)
	local crabs = near(bodies("Caranguejo"), sand.X, sand.Z, math.max(sand.HalfX, sand.HalfZ) + 3)
	local toes = { Pata1D = Vector3.new(1.12, 0, -0.23), Pata3E = Vector3.new(-1.12, 0, 0.55) }
	out.crabs = #crabs
	out.scuttle = watch(crabs, "BicCaranguejo", { "Pata1D", "Pata3E", "GarraD", "DedoD", "Olhos" }, toes, sand.Y, 12)
	local claw = Vector3.new(0.6, 0.7, -1.4)
	local function highest()
		local best = -9
		for _, m in crabs do
			best = math.max(best, pointNow(m, "BicCaranguejo", "GarraD", claw).Y - sand.Y)
		end
		return best
	end
	out.clawLow = highest()
	local spot = crabs[1]:FindFirstChildWhichIsA("BasePart").Position
	root.CFrame = CFrame.new(spot.X + 2, sand.Y + 3, spot.Z + 2)
	toes.GarraD = claw
	local scared = watch(crabs, "BicCaranguejo", {}, toes, sand.Y, 3)
	out.clawHigh, out.flee = scared.up, scared
	root.CFrame = CFrame.new(0, -500, 0)
	rest(3)
	out.clawAfter = highest()
end

-- 6) o cão e o gato: o dono anda 2,5 s, a 5 studs/s, dá meia-volta, anda mais 2,5 s e para
local function paw(x, toe, heel)
	return { Middle = Vector3.new(x, 0, (toe + heel) / 2), Touch = { Vector3.new(x, 0, toe), Vector3.new(x, 0, heel) } }
end
local PETS_ = {
	{ kind = "Cachorro", id = 4, habit = "CanelaTE", legs = { "CanelaFE", "CanelaTD", "Cabeca", "Rabo" },
		soles = { CanelaFE = Vector3.new(-0.2, 0, -0.53), CanelaFD = Vector3.new(0.2, 0, -0.53), CanelaTE = Vector3.new(-0.21, 0, 0.27), CanelaTD = Vector3.new(0.21, 0, 0.27) } },
	{ kind = "Gato", id = 8, habit = "PataFD", legs = { "PataFE", "PataTD", "Cabeca", "Ponta" },
		soles = { PataFE = paw(-0.115, -0.4665, -0.278), PataFD = paw(0.115, -0.4665, -0.278), PataTE = paw(-0.135, 0.2395, 0.4345), PataTD = paw(0.135, 0.2395, 0.4345) } },
}
out.pets = {}
for _, spec in PETS_ do
	local w = walkers[spec.id]
	local lane = lanes[w.Lane]
	local long = math.sqrt((lane.B[1] - lane.A[1]) ^ 2 + (lane.B[3] - lane.A[3]) ^ 2)
	local model = LOOK[spec.kind].Model
	local function follow()
		local x, y, z = CR.PetSpot(w, lane, PET)
		lookAt(x, y, z, 12)
		return x, y, z
	end
	w.T, w.Dir = 0.2, 1
	follow()
	rest(1)
	local x, y, z = CR.PetSpot(w, lane, PET)
	local mine_ = near(bodies(spec.kind), x, z, 5)
	local gone = 0
	local walking = RunService.Heartbeat:Connect(function(frame)
		local dt = math.min(frame, 0.25) -- (o dono trava junto)
		gone += dt
		w.Dir = if gone < 2.5 then 1 else -1
		w.T += if gone < 5 then w.Dir * 5 * dt / long else 0
		follow()
	end)
	local res = { n = #mine_, long = long, walk = watch(mine_, model, spec.legs, spec.soles, y, 5.8) }
	walking:Disconnect()
	res.t = w.T
	rest(1.4)
	local body = mine_[1] and mine_[1]:FindFirstChild(pieceOf(model, "Corpo"), true)
	res.sit = if body then math.deg(math.asin(body.CFrame.LookVector.Y)) else 0
	local calm = LOOK[spec.kind].Rest
	res.rest = watch(mine_, model, { spec.habit }, {}, y, calm.Every[2] + calm.For).spread[spec.habit]
	out.pets[spec.kind] = res
end

-- 7) o gorro de Natal na cabeça que mexe
Workspace:SetAttribute("Natal", true)
lookAt(flock.X, flock.Y, flock.Z, 12)
rest(C.Retry + 1)
do
	local worst, n = 0, 0
	local hat = LOOK.Pombo.Hat
	local head = pieceOf("BicPombo", "Cabeca")
	local want = CFrame.new(-centerOf("BicPombo", head)) * CFrame.new(hat.At[1], hat.At[2], hat.At[3]) * CFrame.Angles(math.rad(hat.Tilt), 0, 0)
	for _ = 1, 30 do
		task.wait()
		for _, m in near(bodies("Pombo"), flock.X, flock.Z, 12) do
			local bar, part = m:FindFirstChild("Pele_F4F9FF", true), m:FindFirstChild(head, true)
			if bar and part then
				n += 1
				worst = math.max(worst, (part.CFrame:ToObjectSpace(bar.CFrame).Position - want.Position).Magnitude)
			end
		end
	end
	out.hat = { n = n, worst = worst }
end
Workspace:SetAttribute("Natal", nil)

-- 8) o tempo das contas (as poses e as matrizes de 24 pombos, sem o BulkMoveTo)
do
	local f = CR.Flock(flock, P.PerFlock, 1, P)
	f.Gait = LOOK.Pombo.Gait
	local joints = LOOK.Pombo.Joints
	local pose, frames, hop, up = {}, {}, {}, {}
	for j, spec in joints do
		pose[spec.Label] = CFrame.new()
		hop[j], up[j] = CFrame.new(spec.At[1], spec.At[2], spec.At[3]), 0
		for k = 1, j - 1 do
			up[j] = if joints[k].Label == spec.Parent then k else up[j]
		end
	end
	local sum = 0
	-- o lote do meio de 21, em ms por passo
	local function timed(work)
		local list = {}
		for b = 1, 21 do
			local begin = os.clock()
			for step = 1, 10 do
				work(b * 10 + step)
			end
			list[b] = (os.clock() - begin) / 10 * 1000
			task.wait()
		end
		table.sort(list)
		return list[11]
	end
	out.ms = timed(function(step)
		for k = 1, 24 do
			local i = (k - 1) % P.PerFlock + 1
			local x, y, z, yaw = CR.Pigeon(f, i, step / 30, P)
			local act, u, walked, how = CR.PigeonAct(f, i, step / 30, P)
			local cf = CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0)
			CM.Pose("Pombo", "Walk", walked, how, pose)
			if act ~= "Walk" then
				CM.Pose("Pombo", act, u, how, pose)
			end
			for j, spec in joints do
				frames[j] = (if up[j] == 0 then cf else frames[up[j]]) * hop[j] * pose[spec.Label]
			end
			for p = 1, 11 do
				sum += (frames[(p - 1) % 6 + 1] * hop[1]).X
			end
		end
	end)
	-- e as de 8 caranguejos andando, com a trava das patas
	local K = Config.Critters.Crabs
	local herd = CR.Crabs(sands[1], 8, 5, K)
	local dice = Random.new(5)
	local function pick(a, b)
		return dice:NextNumber(a, b)
	end
	out.msCrab = timed(function()
		for _, c in herd do
			local x, y, z, yaw = CR.CrabStep(c, sands[1], 1 / 60, pick, K)
			yaw = CR.CrabFace(c, yaw, 1 / 60, LOOK.Caranguejo)
			CM.Pose("Caranguejo", "Walk", c.Went or 0, 1, pose)
			CM.Pose("Caranguejo", "Spin", c.Spun or 0, c.Spin or 0, pose)
			CM.Tread(c, x, z, yaw, 1 / 60, pose)
			sum += y
		end
	end)
	out.sum = sum
end
out.froze = froze

for _, f in { Workspace:FindFirstChild("Critters"), character, models } do
	if f then
		f:Destroy()
	end
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


SEA = r"""
local F, D = W.Fish, W.Dolphin
F.Every, D.Every = { 0.6, 0.8 }, { 0.6, 0.8 }
W.Retry = 1
local HttpService_ = HttpService
out.cfg = { fish = { F.Height, F.Depth }, dolphin = { D.Height, D.Depth } }
puppet("Peixe", STAND.Peixe)
puppet("Golfinho", STAND.Golfinho)
models.Parent = ReplicatedStorage

local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local O = Vector3.new(-6000, 300, 6000) -- longe do mapa
local camera = { CFrame = CFrame.new() }
local function watchFrom(d)
	camera.CFrame = CFrame.lookAt(O + Vector3.new(0, 8, -d), O + Vector3.new(0, 8, 0))
end
watchFrom(50)
_G.WorldLifeTestPlayer = fakePlayer
_G.WorldLifeTestCamera = camera
local root = Instance.new("Folder")
root.Name = "MarTest"
root.Parent = Workspace
local function ghost(name, at, attr, value)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Anchored, p.Transparency = name, Vector3.one, CFrame.new(at), true, 1
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p:SetAttribute(attr, value)
	if attr ~= "Gulls" then
		local a = Instance.new("Attachment")
		a.Name, a.Parent = "Salto", p
	end
	p.Parent = root
end
ghost("SaltosPeixe", O + Vector3.new(-15, 0, 0), "Fish", true)
ghost("SaltosGolfinho", O + Vector3.new(15, 0, 0), "Dolphin", true)
ghost("Gaivotas", O + Vector3.new(0, 25, 20), "Gulls", 3)

local WorldLife = require(holder.WorldLife)
local startOk, startErr = pcall(WorldLife.Start)
out.start = { ok = startOk, err = if startOk then false else tostring(startErr) }

local function shown(kind)
	local list = {}
	local folder = Workspace:FindFirstChild("WorldLife")
	for _, m in if folder then folder:GetChildren() else {} do
		if m.Name == kind then
			table.insert(list, m)
		end
	end
	return list
end
local function piece(m, label, tone)
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") and string.match(d.Name, "^([^_]+)_") == label and (tone == nil or string.find(d.Name, "_" .. tone, 1, true)) then
			return d
		end
	end
	return nil
end
local palette = {}
for _, c in F.Colors do
	table.insert(palette, Color3.fromRGB(c[1], c[2], c[3]))
end
local function same(a, b)
	return math.abs(a.R - b.R) + math.abs(a.G - b.G) + math.abs(a.B - b.B) < 0.02
end

-- olha `seconds` s: de cada tipo, quantos e com quantas peças, o quanto cada junta girou em relação ao corpo, até onde ele subiu e desceu e o quanto virou
local JOINTS = { Golfinho = { "Cabeca", "Cauda", "NadadeiraD" }, Peixe = { "Cauda", "Rabo", "NadadeiraD", "Crista" }, Gaivota = { "AsaD", "PontaD", "Cabeca" } }
local function look(seconds)
	local res = {}
	for kind, labels in JOINTS do
		local r = { n = 0, parts = {}, spread = {}, high = -99, low = 99, over = 1, solid = 0, colors = {}, badPaint = 0, extra = 0, most = 0 }
		for _, label in labels do
			r.spread[label] = 0
		end
		res[kind] = r
	end
	local first, met = {}, {}
	local stop = os.clock() + seconds
	while os.clock() < stop do
		task.wait()
		for kind, labels in JOINTS do
			local r = res[kind]
			local list = shown(kind)
			r.most = math.max(r.most, #list)
			for _, m in list do
				local body = piece(m, "Corpo")
				if not met[m] then
					met[m] = true
					r.n += 1
					local n = 0
					for _, d in m:GetDescendants() do
						if d:IsA("BasePart") then
							n += 1
							r.solid += if d.CanCollide or d.CanQuery or d.CanTouch or not d.Anchored or d.Name == "Pivot" then 1 else 0
							r.extra += if string.sub(d.Name, 1, 8) == "Chinelo_" then 1 else 0
						end
					end
					r.parts[tostring(n)] = (r.parts[tostring(n)] or 0) + 1
				end
				if body then
					-- a altura do pivô dele: o centro da peça do corpo fica fora do pivô, e gira com o bicho
					local spot = Vector3.zero
					for _, row in STAND["Bic" .. kind] do
						if row[1] == body.Name then
							spot = Vector3.new(row[2], row[3], row[4])
						end
					end
					local up = (body.CFrame * -spot).Y - O.Y
					r.high, r.low = math.max(r.high, up), math.min(r.low, up)
					r.over = math.min(r.over, body.CFrame.UpVector.Y)
					for _, label in labels do
						local p = piece(m, label)
						if p then
							local rel = body.CFrame:ToObjectSpace(p.CFrame)
							first[p] = first[p] or rel
							local turn = math.deg(select(2, (first[p].Rotation:Inverse() * rel.Rotation):ToAxisAngle()))
							r.spread[label] = math.max(r.spread[label], math.abs(turn))
						end
					end
				end
				if kind == "Peixe" and LOOK.Peixe then
					local scale = piece(m, "Corpo", "FF8E1E") or piece(m, "Corpo", "FF9628")
					local fin, band = piece(m, "Rabo", "E2591C"), piece(m, "Corpo", "F8FBFD")
					local mine = nil
					for i, c in palette do
						mine = if scale and same(scale.Color, c) then i else mine
					end
					if mine then
						r.colors[tostring(mine)] = true
					end
					local black = Color3.new()
					if not mine or (fin and not same(fin.Color, palette[mine]:Lerp(black, LOOK.Peixe.Paint.E2591C))) or (fin and same(fin.Color, scale.Color))
						or (band and not same(band.Color, Instance.new("Part").Color)) then
						r.badPaint += 1
					end
				end
			end
		end
	end
	return res
end

-- 1) os de hoje, e a troca
out.old = look(4)
for _, name in { "BicPeixe", "BicGolfinho", "BicGaivota" } do
	puppet(name, STAND[name])
end
task.wait(4)
out.left = {}
for kind in JOINTS do
	out.left[kind] = 0
	for _, m in shown(kind) do
		local n = 0
		for _, d in m:GetDescendants() do
			n += if d:IsA("BasePart") then 1 else 0
		end
		out.left[kind] += if n < #STAND["Bic" .. kind] - 2 then 1 else 0
	end
end
out.want = { Peixe = #STAND.BicPeixe, Golfinho = #STAND.BicGolfinho, Gaivota = #STAND.BicGaivota }

-- 2) perto; e a cambalhota, que aqui vem sempre
LOOK.Golfinho.Flip = 0
out.near = look(9)
LOOK.Golfinho.Flip = 1
task.wait(3)
out.flip = look(6)
LOOK.Golfinho.Flip = 0
task.wait(3)

-- 4) longe do limite de cada um (mas ainda à vista), com gráficos baixos e com menos movimento
watchFrom(330)
task.wait(3)
out.far = look(5)
watchFrom(50)
fakePlayer:SetAttribute("LowGfx", true)
task.wait(3)
out.low = look(5)
fakePlayer:SetAttribute("LowGfx", nil)
fakePlayer:SetAttribute("LessMotion", true)
task.wait(3)
out.calm = look(5)

for _, f in { Workspace:FindFirstChild("WorldLife"), root, models } do
	if f then
		f:Destroy()
	end
end
logConn:Disconnect()
return HttpService_:JSONEncode(out)
"""


def build_script():
    head = critters_check.build_script()
    if head.count(CUT) != 1:
        raise SystemExit("critters_check.py mudou: atualize o corte do bichos_check.py")
    return head.split(CUT)[0] + (PUPPET + BODY).replace("--STAND-INS--", stand_ins())


def build_sea():
    head = mar_check.build_script()
    if head.count(SEA_CUT) != 1:
        raise SystemExit("mar_check.py mudou: atualize o corte do bichos_check.py")
    return head.split(SEA_CUT)[0] + (PUPPET + SEA).replace("--STAND-INS--", stand_ins("Peixe", "Golfinho"))


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    def moves(spread):
        return ", ".join(f"{k} {v:.2f}" for k, v in sorted(spread.items()))

    row(out["start"]["ok"], "Critters.Start sem erro" + (f" ({out['start']['err']})" if out["start"]["err"] else ""))
    n = out["new"]
    row(n["n"] == n["whole"] == out["near"] * out["perFlock"] and n["solid"] == 0 and n["pivots"] == 0,
        f"os {n['n']} pombos vêm do BicPombo, inteiros, sem colisão e sem Pivot")
    row(n["fat"] == out["near"], f"um gordo em cada bando ({n['fat']} em {out['near']})")
    w = out["walk"]
    row(out["mine"] == out["perFlock"] and w["spread"]["Cabeca"] > 0.1 and w["spread"]["PeE"] > 0.1, "perto: a cabeça e os pés mexem (" + moves(w["spread"]) + ")")
    row(w["down"] > 300 and w["slip"] < 0.01 and w["low"] > -0.03, f"o pé no chão não patina (na pior pisada inteira, {w['slip']:.4f} stud, em {w['down']} quadros de pé no chão; o mais fundo {w['low']:.3f})")
    row(-0.05 < out["beak"] < 0.12, f"a ponta do bico chega ao chão ({out['beak']:.3f})")
    for key, text in (("far", "a 120 studs"), ("behind", "atrás da câmera"), ("calm", "com menos movimento")):
        s = out[key]
        row(s["n"] == out["perFlock"] and all(v < 1e-3 for v in s["spread"].values()) and s["moved"] > 0.1, f"{text}: nenhuma junta mexe (" + moves(s["spread"]) + f") e o corpo anda ({s['moved']:.2f})")
    row(out["shut"] < 0.7 and out["open"] > 1.5 and out["landed"] < 0.7, f"a asa: {out['shut']:.2f} fechada, {out['open']:.2f} voando (a 120 studs), {out['landed']:.2f} depois do pouso")
    if "crabs" in out:
        c = out["scuttle"]
        row(out["crabs"] == out["perArea"] and all(c["spread"][k] > 0.05 for k in ("Pata1D", "Pata3E", "GarraD", "DedoD")), "o caranguejo mexe as patas e as garras (" + moves(c["spread"]) + ")")
        row(c["down"] > 100 and c["slip"] < 0.01, f"andando, parando e virando, a pata no chão não patina (na pior pisada inteira, {c['slip']:.4f}, em {c['down']} quadros)")
        f = out["flee"]
        row(f["down"] > 20 and f["slip"] < 0.01, f"correndo de medo também não (na pior pisada inteira, {f['slip']:.4f}, em {f['down']} quadros)")
        row(out["clawLow"] < 1.4 and out["clawHigh"] > 1.5 and out["clawAfter"] < 1.4, f"as garras: {out['clawLow']:.2f} calmo, {out['clawHigh']:.2f} com alguém perto, {out['clawAfter']:.2f} depois")
    # (no gato entra o rolar da pata, do calcanhar para o dedo)
    for kind, name, habit, most in (("Cachorro", "o cão", "coça a orelha", 0.01), ("Gato", "o gato", "lambe a pata", 0.03)):
        p = out["pets"][kind]
        w = p["walk"]
        row(p["n"] == 1 and all(v > 0.1 for v in w["spread"].values()) and 0 < p["t"] < 1, f"{name} anda com o dono: as patas, a cabeça e o rabo mexem (" + moves(w["spread"]) + ")")
        row(w["down"] > 100 and w["slip"] < most and w["low"] > -0.03,
            f"arrancando, andando, dando meia-volta e parando, nenhuma das quatro patas patina (na pior pisada inteira, {w['slip']:.4f}, aos {w['when']:.1f} s, em {w['down']} quadros; o mais fundo {w['low']:.3f})")
        row(p["sit"] > 12 and p["rest"] > 0.25, f"o dono para: {name} senta (o corpo a {p['sit']:.0f} graus) e {habit} (a pata andou {p['rest']:.2f})")
    row(out["hat"]["n"] > 100 and out["hat"]["worst"] < 0.01, f"o gorro vai junto com a cabeça (pior {out['hat']['worst']:.4f}, em {out['hat']['n']} olhadas)")
    row(out["ms"] < 1.5 and out["msCrab"] < 1, f"as contas de 24 pombos: {out['ms']:.3f} ms por passo; de 8 caranguejos: {out['msCrab']:.3f} ms")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    z = out["froze"]
    print(f"     (o servidor travou em {z['n']} de {z['frames']} quadros; a pior vez, {z['worst']:.2f} s)")
    return failures


def check_sea(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    def moves(r):
        return ", ".join(f"{k} {v:.0f}" for k, v in sorted(r["spread"].items()))

    kinds = ("Golfinho", "Peixe", "Gaivota")
    row(out["start"]["ok"], "WorldLife.Start sem erro" + (f" ({out['start']['err']})" if out["start"]["err"] else ""))
    old = out["old"]
    row(old["Golfinho"]["n"] == 1 and old["Peixe"]["n"] >= 1 and old["Gaivota"]["n"] == 3 and all(str(out["want"][k]) not in old[k]["parts"] for k in kinds)
        and all(v < 0.1 for k in ("Golfinho", "Peixe") for v in old[k]["spread"].values()) and old["Peixe"]["badPaint"] == 0,
        "sem os modelos novos: saltam e voam os de hoje, duros e pintados como sempre (" + ", ".join(f"{k} {old[k]['parts']}" for k in kinds) + " peças)")
    n = out["near"]
    row(not any(out["left"].values()) and all(set(n[k]["parts"]) <= {str(out["want"][k]), str(out["want"][k] - 2)} for k in kinds) and all(n[k]["solid"] == 0 for k in kinds),
        "os novos chegam e entram no lugar, inteiros, sem colisão e sem Pivot; não sobra nenhum dos outros (" + ", ".join(f"{k} {n[k]['parts']}" for k in kinds) + ")")
    row(n["Golfinho"]["spread"]["Cabeca"] > 12 and n["Golfinho"]["spread"]["Cauda"] > 30 and n["Golfinho"]["spread"]["NadadeiraD"] > 8, "o golfinho dobra o corpo no salto (graus: " + moves(n["Golfinho"]) + ")")
    row(n["Peixe"]["spread"]["Cauda"] > 20 and n["Peixe"]["spread"]["Rabo"] > 30 and n["Peixe"]["spread"]["Crista"] > 20, "o peixe se debate (graus: " + moves(n["Peixe"]) + ")")
    row(n["Gaivota"]["spread"]["AsaD"] > 20 and n["Gaivota"]["spread"]["PontaD"] > 25 and n["Gaivota"]["most"] == 3, "a gaivota bate a asa, com o pulso dobrando (graus: " + moves(n["Gaivota"]) + ")")
    row(n["Gaivota"]["extra"] == 2, f"só uma das três leva o chinelo ({n['Gaivota']['extra']} peças dele)")
    for k, key in (("Golfinho", "dolphin"), ("Peixe", "fish")):
        high, deep = out["cfg"][key]
        # (medido no pivô e sem as juntas, que levam o corpo um pouco para cima e para baixo do arco)
        top, low = max(out[p][k]["high"] for p in ("low", "calm")), min(out[p][k]["low"] for p in ("low", "calm"))
        row(abs(top - high) < 0.15 and -deep - 0.05 < low < -deep + 1, f"o arco do {k} é o de sempre (de {low:.2f} a {top:.2f}; o Config: {-deep} a {high})")
    row(n["Golfinho"]["over"] > 0.2 and out["flip"]["Golfinho"]["over"] < -0.9, f"a cambalhota vira ele de barriga para cima ({out['flip']['Golfinho']['over']:.2f}; no salto comum, {n['Golfinho']['over']:.2f})")
    row(n["Peixe"]["badPaint"] == 0 and len(n["Peixe"]["colors"]) >= 2, f"o cardume tem {len(n['Peixe']['colors'])} cores do Config, com a nadadeira mais escura e a faixa no lugar ({n['Peixe']['badPaint']} fora)")
    for key, text in (("far", "a 330 studs"), ("low", "com gráficos baixos"), ("calm", "com menos movimento")):
        r = out[key]
        row(all(v < 0.1 for k in kinds for v in r[k]["spread"].values()) and all(r[k]["n"] >= 1 for k in kinds) and r["Golfinho"]["high"] > 4,
            f"{text}: nenhuma junta mexe, e eles continuam lá (" + ", ".join(f"{k} {r[k]['n']}" for k in kinds) + ")")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


PARTS = {"rua": (build_script, check), "mar": (build_sea, check_sea)}


def main():
    wanted = [a for a in sys.argv[1:] if a in PARTS]
    if "--script" in sys.argv:
        print(PARTS[(wanted or ["rua"])[0]][0]())
        return
    failures = 0
    for name in wanted or PARTS:
        build, judge = PARTS[name]
        print(f"== {name}")
        state, results, error, _logs = luau_exec.run(build(), timeout="180s", wait=240)
        if state != "COMPLETE":
            print(f"FALHA tarefa {state}: {error}")
            sys.exit(1)
        failures += judge(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
