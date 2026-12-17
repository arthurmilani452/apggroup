#!/usr/bin/env python3
"""
Confere o mar mais vivo (Task 31: os atributos Foam, Fish e Dolphin do StarterPlayerScripts/WorldLife) num servidor do Roblox
de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/mar_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/mar_check.py --script   # só imprime o script Luau que seria enviado

Como o worldlife_check.py: o WorldLife.luau DE VERDADE num ModuleScript (o jogador local vira uma pasta falsa com o atributo
LowGfx e a câmera uma tabela), o Shared e o Game do repositório no lugar, e o Models.Init de verdade carregando só o Peixe e
o Golfinho do Config.Models (os assets enviados) para o Models3D. Os saltos ficam mais seguidos só no teste (Every do Fish de
2 a 2,2 s e do Dolphin de 2,6 a 2,8 s: o resto dos números é o do Config). A cena, longe do mapa: duas peças de saltos dos
peixes, uma do golfinho e uma faixa de espuma. Confere:
  1. os modelos chegam no Models3D e os bichos saltam: clones do Peixe e do Golfinho em Workspace.WorldLife, sem colisão,
     toque, consulta nem a peça Pivot, no máximo School peixes por peça de saltos e um golfinho (os clones são reaproveitados:
     contados ao longo de vários saltos), peixes de mais de uma cor;
  2. o arco: cada bicho a até meio Length (mais o cardume) de um ponto Salto, entre Depth abaixo e Height acima da água, o nariz
     para a frente e para cima subindo, para baixo descendo;
  3. um só emissor de respingos (Attachment Respingo) por peça de saltos, feito uma vez;
  4. a espuma vai e volta só no -Z dela (até Foam studs para cada lado), a Texture e a peça na transparência do Config.Foam
     (Alpha e Part);
  5. longe da câmera: os bichos somem e a espuma volta ao lugar, a peça na transparência do gerador;
  6. "gráficos baixos": a espuma parada no lugar (a peça na transparência do gerador) e só uma das duas peças de saltos dos
     peixes salta;
  7. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402
import worldlife_check  # noqa: E402


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local WORLDLIFE_SOURCE = " + game_check.long_string(worldlife_check.worldlife_source()),
        """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

for _, name in { "Shared", "WorldLifeCheck", "Models3D" } do
	local old = ReplicatedStorage:FindFirstChild(name)
	if old then old:Destroy() end
end
for _, old in { ServerScriptService:FindFirstChild("Game"), Workspace:FindFirstChild("MarTest"), Workspace:FindFirstChild("WorldLife") } do
	if old then old:Destroy() end
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
local holder = makeFolder(ReplicatedStorage, "WorldLifeCheck", { { "WorldLife", WORLDLIFE_SOURCE } })

local Config = require(Shared.Config)
local W = Config.WorldLife
local F, D, Fo = W.Fish, W.Dolphin, W.Foam
out.cfg = { school = F.School, fishLength = F.Length, spread = F.Spread, fishHeight = F.Height, fishDepth = F.Depth,
	dolphinLength = D.Length, dolphinHeight = D.Height, dolphinDepth = D.Depth, alpha = Fo.Alpha, part = Fo.Part }
-- só o Peixe e o Golfinho, e saltos mais seguidos (o teste não espera 5 a 60 s)
Config.Models = { Peixe = Config.Models.Peixe, Golfinho = Config.Models.Golfinho }
F.Every = { 2.0, 2.2 }
D.Every = { 2.6, 2.8 }
local okModels, errModels = pcall(require(GameFolder.Models).Init)
out.modelsInit = okModels and true or tostring(errModels)
local M3 = ReplicatedStorage:FindFirstChild("Models3D")
out.models = { Peixe = M3 ~= nil and M3:FindFirstChild("Peixe") ~= nil, Golfinho = M3 ~= nil and M3:FindFirstChild("Golfinho") ~= nil }

local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local O = Vector3.new(-6000, 300, 6000) -- longe do mapa (o do worldlife_check fica em +6000, +6000)
local camera = { CFrame = CFrame.new(O + Vector3.new(0, 12, -70)) }
_G.WorldLifeTestPlayer = fakePlayer
_G.WorldLifeTestCamera = camera

local root = Instance.new("Folder")
root.Name = "MarTest"
root.Parent = Workspace
local function ghost(name, at, attrs, spots)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = Vector3.one
	p.CFrame = CFrame.new(at)
	p.Anchored = true
	p.Transparency = 1
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	for k, v in attrs do
		p:SetAttribute(k, v)
	end
	for _, s in spots do
		local a = Instance.new("Attachment")
		a.Name = "Salto"
		a.Position = s
		a.Parent = p
	end
	p.Parent = root
	return p
end
local fishA = ghost("SaltosPeixe", O + Vector3.new(-70, 0, 0), { Fish = true }, { Vector3.zero, Vector3.new(14, 0, 0), Vector3.new(0, 0, 14) })
local fishB = ghost("SaltosPeixe", O + Vector3.new(70, 0, 0), { Fish = true }, { Vector3.zero, Vector3.new(-14, 0, 0) })
local dolphin = ghost("SaltosGolfinho", O + Vector3.new(0, 0, 60), { Dolphin = true }, { Vector3.zero, Vector3.new(24, 0, 0) })
local foamCF = CFrame.new(O + Vector3.new(0, 0.2, -30)) * CFrame.Angles(0, math.rad(180), 0)
local foam = Instance.new("Part")
foam.Name = "Espuma"
foam.Size = Vector3.new(40, 0.1, 3)
foam.CFrame = foamCF
foam.Anchored = true
foam.Transparency = 0.6 -- como a faixa do gerador (beach.FOAM alpha): a peça é a faixa de espuma
foam.CanCollide = false
foam.CanQuery = false
foam.CanTouch = false
foam:SetAttribute("Foam", 0.8)
local tex = Instance.new("Texture")
tex.Name = "Bolhas"
tex.Face = Enum.NormalId.Top
tex.StudsPerTileU = 12
tex.StudsPerTileV = 3
tex.Parent = foam
foam.Parent = root

local wlOk, WorldLife = pcall(require, holder.WorldLife)
out.loaded = wlOk
if not wlOk then
	out.loadErr = tostring(WorldLife)
	return HttpService:JSONEncode(out)
end
local startOk, startErr = pcall(WorldLife.Start)
out.started = startOk
out.startErr = if startOk then nil else tostring(startErr)

local ghosts = { Peixe = { fishA, fishB }, Golfinho = { dolphin } }
local function spotsOf(g)
	local list = {}
	for _, a in g:GetChildren() do
		if a:IsA("Attachment") and a.Name == "Salto" then
			table.insert(list, a.WorldPosition)
		end
	end
	return list
end
-- o bicho, a peça de saltos mais perto e a distância (no chão) ao ponto Salto mais perto
local function nearest(kind, p)
	local best, bestG = math.huge, nil
	for _, g in ghosts[kind] do
		for _, s in spotsOf(g) do
			local d = Vector3.new(p.X - s.X, 0, p.Z - s.Z).Magnitude
			if d < best then
				best, bestG = d, g
			end
		end
	end
	return bestG, best
end

local s = { seen = { Peixe = {}, Golfinho = {} }, count = { Peixe = 0, Golfinho = 0 }, perGhost = {}, far = { Peixe = 0, Golfinho = 0 },
	low = { Peixe = math.huge, Golfinho = math.huge }, high = { Peixe = -math.huge, Golfinho = -math.huge }, noseBad = 0, noseChecked = 0,
	solid = false, pivot = false, colors = {}, foamMin = math.huge, foamMax = -math.huge, foamSide = 0, alphaMin = math.huge, alphaMax = -math.huge,
	partMin = math.huge, partMax = -math.huge, jumps = { Peixe = 0, Golfinho = 0 } }
local last, lastAt = {}, {}
local wasVisible = {}
local tick = 0
local function sample(lowPhase)
	tick += 1
	local wl = Workspace:FindFirstChild("WorldLife")
	local visible = {}
	for _, m in (wl and wl:GetChildren() or {}) do
		local kind = m.Name
		if (kind == "Peixe" or kind == "Golfinho") and m:IsA("Model") then
			if not s.seen[kind][m] then
				s.seen[kind][m] = true
				s.count[kind] += 1
				for _, d in m:GetDescendants() do
					if d:IsA("BasePart") then
						s.solid = s.solid or d.CanCollide or d.CanQuery or d.CanTouch or not d.Anchored
						s.pivot = s.pivot or d.Name == "Pivot"
					end
				end
			end
			local cf = m:GetPivot()
			local g, dist = nearest(kind, cf.Position)
			s.perGhost[g] = (s.perGhost[g] or 0) + 1
			visible[g] = kind
			if lowPhase then
				s.lowGhosts = s.lowGhosts or {}
				s.lowGhosts[g] = true
			else
				s.far[kind] = math.max(s.far[kind], dist)
				local up = cf.Position.Y - O.Y
				s.low[kind] = math.min(s.low[kind], up)
				s.high[kind] = math.max(s.high[kind], up)
				if kind == "Peixe" then
					for _, d in m:GetDescendants() do
						if d:IsA("BasePart") and string.sub(d.Name, 1, 6) == "Corpo_" then
							s.colors[d.Color:ToHex()] = true
						end
					end
				end
				-- o mesmo salto: o bicho estava na tela na amostra de antes (no salto seguinte ele reaparece em outro ponto)
				local prev = if lastAt[m] == tick - 1 then last[m] else nil
				if prev then
					local mv = cf.Position - prev
					local flat = Vector3.new(mv.X, 0, mv.Z)
					if flat.Magnitude > 0.05 and flat.Magnitude < 3 and math.abs(mv.Y) > 0.05 then
						s.noseChecked += 1
						local look = cf.LookVector
						-- para a frente e o nariz na mesma direção do movimento (subindo: para cima; descendo: para baixo)
						if look:Dot(flat.Unit) <= 0 or (look.Y > 0) ~= (mv.Y > 0) then
							s.noseBad += 1
						end
					end
				end
				last[m] = cf.Position
				lastAt[m] = tick
			end
		end
	end
	-- um salto novo: a peça de saltos que estava sem bicho na tela ganha um (entre dois saltos ela fica um tempo vazia)
	for g, kind in visible do
		if not wasVisible[g] and not lowPhase then
			s.jumps[kind] += 1
		end
	end
	wasVisible = visible
	if not lowPhase then
		local rel = foamCF:ToObjectSpace(foam.CFrame).Position
		local off = -rel.Z -- o -Z da faixa olha a areia
		s.foamMin = math.min(s.foamMin, off)
		s.foamMax = math.max(s.foamMax, off)
		s.foamSide = math.max(s.foamSide, math.abs(rel.X) + math.abs(rel.Y))
		s.alphaMin = math.min(s.alphaMin, tex.Transparency)
		s.alphaMax = math.max(s.alphaMax, tex.Transparency)
		s.partMin = math.min(s.partMin, foam.Transparency)
		s.partMax = math.max(s.partMax, foam.Transparency)
	end
end

local t0 = os.clock()
while os.clock() - t0 < 9 do
	task.wait(0.03)
	sample(false)
end
local splashes = {}
for name, g in { fishA = fishA, fishB = fishB, dolphin = dolphin } do
	local n, fx = 0, 0
	for _, c in g:GetChildren() do
		if c.Name == "Respingo" then
			n += 1
			if c:FindFirstChildWhichIsA("ParticleEmitter") then
				fx += 1
			end
		end
	end
	splashes[name] = { n = n, fx = fx }
end
out.splashes = splashes
out.perGhost = { fishA = s.perGhost[fishA] or 0, fishB = s.perGhost[fishB] or 0, dolphin = s.perGhost[dolphin] or 0 }

-- longe da câmera: os bichos somem, a espuma volta ao lugar
camera.CFrame = CFrame.new(O + Vector3.new(5000, 0, 0))
task.wait(0.3)
local wl = Workspace:FindFirstChild("WorldLife")
out.farAnimals = 0
for _, m in (wl and wl:GetChildren() or {}) do
	if m.Name == "Peixe" or m.Name == "Golfinho" then
		out.farAnimals += 1
	end
end
out.farFoam = (foam.CFrame.Position - foamCF.Position).Magnitude
out.farPart = foam.Transparency

-- "gráficos baixos": a espuma parada e só uma das duas peças de saltos dos peixes
camera.CFrame = CFrame.new(O + Vector3.new(0, 12, -70))
fakePlayer:SetAttribute("LowGfx", true)
s.lowGhosts = {}
t0 = os.clock()
local lowFoam = 0
while os.clock() - t0 < 4 do
	task.wait(0.03)
	sample(true)
	lowFoam = math.max(lowFoam, (foam.CFrame.Position - foamCF.Position).Magnitude)
end
out.lowFoam = lowFoam
out.lowAlpha = tex.Transparency
out.lowPart = foam.Transparency
out.lowFish = (s.lowGhosts[fishA] and 1 or 0) + (s.lowGhosts[fishB] and 1 or 0)
out.lowDolphin = s.lowGhosts[dolphin] == true

local colors = 0
for _ in s.colors do
	colors += 1
end
out.samples = { count = s.count, far = s.far, low = s.low, high = s.high, noseBad = s.noseBad, noseChecked = s.noseChecked,
	solid = s.solid, pivot = s.pivot, colors = colors, foamMin = s.foamMin, foamMax = s.foamMax, foamSide = s.foamSide,
	alphaMin = s.alphaMin, alphaMax = s.alphaMax, partMin = s.partMin, partMax = s.partMax, jumps = s.jumps }

task.wait(0.2)
logConn:Disconnect()
root:Destroy()
return HttpService:JSONEncode(out)
""",
    ])


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    row(out.get("modelsInit") is True and all(out.get("models", {}).values()),
        f"Models.Init carrega o Peixe e o Golfinho no Models3D ({out.get('models')}, {out.get('modelsInit')})")
    row(out.get("loaded"), "o WorldLife.luau carrega" + ("" if out.get("loaded") else f": {out.get('loadErr')}"))
    if not out.get("loaded"):
        return failures
    row(out.get("started"), "WorldLife.Start sem erro" + ("" if out.get("started") else f": {out.get('startErr')}"))
    c, s = out["cfg"], out["samples"]
    row(s["jumps"]["Peixe"] >= 5 and s["jumps"]["Golfinho"] >= 2,
        f"saltam: {s['jumps']['Peixe']} saltos de peixes (2 peças) e {s['jumps']['Golfinho']} do golfinho em 9 s")
    row(0 < s["count"]["Peixe"] <= 2 * c["school"] and s["count"]["Golfinho"] == 1,
        f"os clones são reaproveitados: {s['count']['Peixe']} peixes (no máximo {2 * c['school']}: School por peça de saltos) e "
        f"{s['count']['Golfinho']} golfinho em todos os saltos")
    row(not s["solid"] and not s["pivot"], "os clones não colidem, não tocam, não entram em consulta e não têm a peça Pivot")
    row(s["colors"] >= 2, f"peixes de cores diferentes ({s['colors']} cores no Corpo)")
    fish_r = c["fishLength"] / 2 + c["spread"] * (c["school"] - 1) / 2
    row(s["far"]["Peixe"] <= fish_r + 0.05 and s["far"]["Golfinho"] <= c["dolphinLength"] / 2 + 0.05,
        f"o arco perto do ponto: peixe a até {s['far']['Peixe']:.2f} (até {fish_r:.2f}), golfinho a até {s['far']['Golfinho']:.2f} "
        f"(até {c['dolphinLength'] / 2:.2f})")
    row(-c["fishDepth"] - 0.01 <= s["low"]["Peixe"] and s["high"]["Peixe"] <= c["fishHeight"] + 0.01 and s["high"]["Peixe"] > c["fishHeight"] * 0.7,
        f"peixe entre {s['low']['Peixe']:.2f} e {s['high']['Peixe']:.2f} da água (de -{c['fishDepth']} a {c['fishHeight']})")
    row(-c["dolphinDepth"] - 0.01 <= s["low"]["Golfinho"] and s["high"]["Golfinho"] <= c["dolphinHeight"] + 0.01
        and s["high"]["Golfinho"] > c["dolphinHeight"] * 0.7,
        f"golfinho entre {s['low']['Golfinho']:.2f} e {s['high']['Golfinho']:.2f} da água (de -{c['dolphinDepth']} a {c['dolphinHeight']})")
    row(s["noseChecked"] > 20 and s["noseBad"] == 0,
        f"o nariz segue o arco: para a frente, para cima subindo e para baixo descendo ({s['noseChecked']} conferidos, {s['noseBad']} errados)")
    sp = out["splashes"]
    row(all(v["n"] == 1 and v["fx"] == 1 for v in sp.values()), f"um emissor de respingos por peça de saltos, feito uma vez ({sp})")
    row(out["perGhost"]["fishA"] > 0 and out["perGhost"]["fishB"] > 0 and out["perGhost"]["dolphin"] > 0,
        f"as duas peças de peixes e a do golfinho saltam ({out['perGhost']})")
    row(-0.8 - 1e-3 <= s["foamMin"] < -0.5 and 0.5 < s["foamMax"] <= 0.8 + 1e-3 and s["foamSide"] < 1e-3,
        f"a espuma vai e volta no -Z dela, de {s['foamMin']:.2f} a {s['foamMax']:.2f} (Foam 0,8), sem sair da linha "
        f"({s['foamSide']:.1e})")
    a = c["alpha"]
    row(a[0] - 1e-3 <= s["alphaMin"] < s["alphaMax"] <= a[1] + 1e-3,
        f"a Texture da espuma de {s['alphaMin']:.2f} a {s['alphaMax']:.2f} de transparência (Config {a[0]} a {a[1]})")
    pa = c["part"]
    row(pa[0] - 1e-3 <= s["partMin"] < s["partMax"] <= pa[1] + 1e-3 and s["partMax"] - s["partMin"] > 0.5 * (pa[1] - pa[0]),
        f"a peça da espuma (a faixa) de {s['partMin']:.2f} a {s['partMax']:.2f} de transparência (Config Part {pa[0]} a {pa[1]})")
    row(out["farAnimals"] == 0 and out["farFoam"] < 1e-3 and abs(out["farPart"] - 0.6) < 1e-3,
        f"longe da câmera: os bichos somem ({out['farAnimals']}) e a espuma volta ao lugar ({out['farFoam']:.1e}, a peça em "
        f"{out['farPart']:.2f})")
    row(out["lowFoam"] < 1e-3 and abs(out["lowAlpha"] - a[0]) < 1e-3 and abs(out["lowPart"] - 0.6) < 1e-3 and out["lowFish"] == 1
        and out["lowDolphin"],
        f"gráficos baixos: a espuma parada ({out['lowFoam']:.1e}, Texture {out['lowAlpha']:.2f}, peça {out['lowPart']:.2f}), uma das "
        f"duas peças de peixes salta ({out['lowFish']}) e o golfinho (a única peça dele) também ({out['lowDolphin']})")
    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="120s", wait=180)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
