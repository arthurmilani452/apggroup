#!/usr/bin/env python3
"""
Confere os bichos com juntas (Config.CritterLook) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/bichos_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/bichos_check.py --script   # só imprime o script Luau que seria enviado

O preparo é o do critters_check.py (o Critters.luau de verdade com o jogador, a câmera e a lista de jogadores de mentira; o mapa do gerador de agora). Os
modelos novos ainda não têm número: no lugar de cada um entra um boneco de caixinhas (uma por peça, com os nomes e os lugares do models.json), que é tudo o
que a tela usa. O ponto que pisa no chão (a ponta do dedo) é calculado por essas caixinhas, no mundo, quadro a quadro. Confere:
  1. a tela pega o modelo de juntas no lugar do de sempre, inteiro, sem colisão e sem a Pivot;
  2. o pombo perto da câmera: a cabeça vai e vem em relação ao corpo, bica o chão, e o pé que está no chão não patina; um gordo em cada bando;
  3. longe (mais de CritterLook.Near), atrás da câmera e com menos movimento: nenhuma junta mexe, e o corpo continua andando;
  4. alguém chega: o bando voa de asa aberta (perto, longe ou com gráficos baixos) e pousa de asa fechada;
  5. o caranguejo anda de lado com a pata firme no chão, belisca, e levanta as garras para quem chega a menos de 5 studs;
  6. o gorro de Natal fica na cabeça e vai junto com ela;
  7. o tempo das contas de 24 pombos; nenhum erro nem aviso no LogService.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import critters_check  # noqa: E402
import game_check  # noqa: E402
import luau_exec  # noqa: E402

CUT = "-- 1) sem Models3D: os de blocos"


def rows():
    with open(os.path.join(game_check.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {r["name"]: r for r in json.load(f)}


def stand_ins(prefix="Bic"):
    """{ BicPombo = { { nome, x, y, z }, ... } }: uma caixinha por peça, no centro dela."""
    out = []
    for name, row in rows().items():
        if name.startswith(prefix):
            parts = ", ".join(f'{{ "{p}", {c[0]!r}, {c[1]!r}, {c[2]!r} }}' for p, c in row["part_centers"].items() if p != "Pivot")
            out.append(f"{name} = {{ {parts} }}")
    return "{ " + ", ".join(out) + " }"


BODY = r"""
local Critters = require(holder.Critters)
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

-- olha `seconds` s, quadro a quadro: { quanto cada junta girou (o maior e o menor), o pior escorregão de um pé no chão, quantos quadros ele pisou, o mais
-- baixo que o ponto do bico chegou }
local function watch(list, model, labels, soles, ground, seconds)
	local res = { spread = {}, slip = 0, down = 0, low = 9, up = 0, frames = 0 }
	local lo, hi, last = {}, {}, {}
	local stop = os.clock() + seconds
	while os.clock() < stop do
		task.wait()
		res.frames += 1
		for i, m in list do
			if m.Parent then
				for _, label in labels do
					local rel = turned(m, model, label)
					local key = i .. label
					local v = Vector3.new(rel.LookVector.Y, rel.Position.Z, rel.RightVector.Y)
					lo[key] = if lo[key] then lo[key]:Min(v) else v
					hi[key] = if hi[key] then hi[key]:Max(v) else v
				end
				for label, spot in soles do
					local p = pointNow(m, model, label, spot)
					local h = p.Y - ground
					res.low = math.min(res.low, h)
					res.up = math.max(res.up, h)
					local key = i .. label
					if h < 0.004 then
						local before = last[key]
						if before then
							res.down += 1
							res.slip = math.max(res.slip, math.sqrt((p.X - before.X) ^ 2 + (p.Z - before.Z) ^ 2))
						end
						last[key] = p
					else
						last[key] = nil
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
task.wait(1.5)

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
	task.wait(0.4)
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
task.wait(0.3)
out.shut = widest(mine)
root.CFrame = CFrame.new(flock.X, flock.Y + 3, flock.Z)
task.wait(0.7)
out.open = widest(mine)
root.CFrame = CFrame.new(0, -500, 0)
task.wait(P.TakeOff + P.ReturnAfter + P.Landing + 1.5)
lookAt(flock.X, flock.Y, flock.Z, 12)
task.wait(0.4)
out.landed = widest(mine)

-- 5) o caranguejo
if STAND.BicCaranguejo then
	local sand = sands[1]
	lookAt(sand.X, sand.Y, sand.Z, 14)
	task.wait(1.2)
	local crabs = near(bodies("Caranguejo"), sand.X, sand.Z, math.max(sand.HalfX, sand.HalfZ) + 3)
	local toes = { Pata1D = Vector3.new(1.12, 0, -0.23), Pata3E = Vector3.new(-1.12, 0, 0.55) }
	out.crabs = #crabs
	out.scuttle = watch(crabs, "BicCaranguejo", { "Pata1D", "Pata3E", "GarraD", "DedoD", "Olhos" }, toes, sand.Y, 5)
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
	local best = -9
	for _ = 1, 12 do
		task.wait(0.1)
		best = math.max(best, highest())
	end
	out.clawHigh = best
	root.CFrame = CFrame.new(0, -500, 0)
	task.wait(3)
	out.clawAfter = highest()
end

-- 6) o gorro de Natal na cabeça que mexe
Workspace:SetAttribute("Natal", true)
lookAt(flock.X, flock.Y, flock.Z, 12)
task.wait(C.Retry + 1)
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

-- 7) o tempo das contas (as poses e as matrizes de 24 pombos, sem o BulkMoveTo)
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
	local begin = os.clock()
	local sum = 0
	for step = 1, 200 do
		for k = 1, 24 do
			local i = (k - 1) % P.PerFlock + 1
			local x, y, z, yaw = CR.Pigeon(f, i, step / 30, P)
			local act, u, walked, open = CR.PigeonAct(f, i, step / 30, P)
			local cf = CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0)
			if act ~= "Walk" then
				CM.Pose("Pombo", "Walk", walked, 0, pose)
			end
			CM.Pose("Pombo", act, u, open, pose)
			for j, spec in joints do
				frames[j] = (if up[j] == 0 then cf else frames[up[j]]) * hop[j] * pose[spec.Label]
			end
			for p = 1, 11 do
				sum += (frames[(p - 1) % 6 + 1] * hop[1]).X
			end
		end
	end
	out.ms = (os.clock() - begin) / 200 * 1000
	out.sum = sum
end

for _, f in { Workspace:FindFirstChild("Critters"), character, models } do
	if f then
		f:Destroy()
	end
end
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def build_script():
    head = critters_check.build_script()
    if head.count(CUT) != 1:
        raise SystemExit("critters_check.py mudou: atualize o corte do bichos_check.py")
    return head.split(CUT)[0] + BODY.replace("--STAND-INS--", stand_ins())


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
    row(w["down"] > 300 and w["slip"] < 0.02 and w["low"] > -0.03, f"o pé no chão não patina (pior {w['slip']:.4f} stud entre dois quadros, em {w['down']} quadros de pé no chão; o mais fundo {w['low']:.3f})")
    row(-0.05 < out["beak"] < 0.12, f"a ponta do bico chega ao chão ({out['beak']:.3f})")
    for key, text in (("far", "a 120 studs"), ("behind", "atrás da câmera"), ("calm", "com menos movimento")):
        s = out[key]
        row(s["n"] == out["perFlock"] and all(v < 1e-3 for v in s["spread"].values()) and s["moved"] > 0.1, f"{text}: nenhuma junta mexe (" + moves(s["spread"]) + f") e o corpo anda ({s['moved']:.2f})")
    row(out["shut"] < 0.7 and out["open"] > 1.5 and out["landed"] < 0.7, f"a asa: {out['shut']:.2f} fechada, {out['open']:.2f} voando (a 120 studs), {out['landed']:.2f} depois do pouso")
    if "crabs" in out:
        c = out["scuttle"]
        row(out["crabs"] == out["perArea"] and all(c["spread"][k] > 0.05 for k in ("Pata1D", "Pata3E", "GarraD", "DedoD")), "o caranguejo mexe as patas e as garras (" + moves(c["spread"]) + ")")
        row(c["down"] > 100 and c["slip"] < 0.05, f"a pata no chão não patina (pior {c['slip']:.4f}, em {c['down']} quadros)")
        row(out["clawLow"] < 1.4 and out["clawHigh"] > 1.5 and out["clawAfter"] < 1.4, f"as garras: {out['clawLow']:.2f} calmo, {out['clawHigh']:.2f} com alguém perto, {out['clawAfter']:.2f} depois")
    row(out["hat"]["n"] > 100 and out["hat"]["worst"] < 0.01, f"o gorro vai junto com a cabeça (pior {out['hat']['worst']:.4f}, em {out['hat']['n']} olhadas)")
    row(out["ms"] < 1.5, f"as contas de 24 pombos: {out['ms']:.3f} ms por passo")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="180s", wait=240)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
