#!/usr/bin/env python3
"""
Ninguém passa por cima do muro da base, num servidor do Roblox de verdade: as bases do PlotBuilder nos sete terrenos do lugar publicado e nos trinta níveis,
com os grupos de colisão do Plots. O próprio motor do Roblox empurra uma caixa do tamanho de uma pessoa contra os quatro lados, em toda altura até o alto da
parede invisível, como quem é de fora, como o dono de outra base e como o dono desta. Só o vão do portão deixa o dono e quem está dentro passarem.

    python3 avenida/tools/smoke/muro_check.py

A conta de cada ponto também roda sem o Roblox em tests/muro_spec.luau. A física não anda nesse servidor (uma peça solta não cai):
não exercitado, um jogador de verdade pulando.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import portao_check  # noqa: E402
import screens_check  # noqa: E402

BODY = r"""
local PhysicsService = game:GetService("PhysicsService")
local Config, LevelRules = require(Shared.Config), require(Shared.LevelRules)
r.cases = {}
local ok, err = pcall(function()
	local Groups, TOP = Config.Plots.Groups, Config.Plots.Sky
	local W, D = Config.Map.PlotWidth, Config.Map.PlotDepth
	local plots = {}
	for _, p in Workspace.Plots:GetChildren() do plots[p:GetAttribute("Index")] = p end
	local Registry = require(GameFolder.Registry)
	Registry.Data, Registry.RateLimit = { Get = function() return nil end, PlayTimeNow = function() return 1e6 end }, { Allow = function() return true end }
	Registry.Remotes = { Effect = { FireAllClients = function() end }, Alarm = { FireClient = function() end }, NotifyPlayer = function() end }
	local Builder, Plots = require(GameFolder.PlotBuilder), require(GameFolder.Plots)
	Plots.Test.Groups()
	-- uma pessoa não serve de degrau para a outra
	r.crowd = 0
	local crowd = { Groups.People }
	for i = 1, #plots do table.insert(crowd, Groups.Owner .. i) table.insert(crowd, Groups.Exit .. i) end
	for _, a in crowd do for _, b in crowd do r.crowd += if PhysicsService:CollisionGroupsAreCollidable(a, b) then 1 else 0 end end

	local BODY = Vector3.new(2, 5, 1)
	local clock = os.clock()
	for level = 1, 30 do
		for index = 1, #plots do
			if index ~= (level - 1) % #plots + 1 and level ~= 1 and level ~= 30 then continue end
			local plot = plots[index]
			local _, fence = LevelRules.Ore(level)
			local built = Builder.Build(plot, index, { House = 1, Fence = fence, Farm = level, Pistons = {}, Vault = 0, Stats = {} })
			built.Parent = plot
			local base, gate = plot.Anchors.CFrame, built.Gate
			local door = base:PointToObjectSpace(gate.Position)
			local list = {}
			for _, d in built:GetDescendants() do
				if d:IsA("BasePart") and (d.Name == "Gate" or string.sub(d.Name, 1, 5) == "Fence" or string.sub(d.Name, 1, 3) == "Sky") then table.insert(list, d) end
			end
			local c = { level = level, plot = index, tried = 0, leaks = 0, door = 0, sky = 0 }
			for _, d in list do c.sky += if string.sub(d.Name, 1, 3) == "Sky" and d.CanCollide then 1 else 0 end
			for kind, group in { out = Groups.People, other = Groups.Owner .. index % #plots + 1, owner = Groups.Owner .. index } do
				local params = RaycastParams.new()
				params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Include, list
				params.CollisionGroup, params.RespectCanCollide = group, true
				local function push(x, y, z, turn, way)
					c.tried += 1
					local hit = Workspace:Blockcast(base * CFrame.new(x, y, z) * CFrame.Angles(0, turn, 0), BODY, base:VectorToWorldSpace(way), params)
					local through = kind == "owner" and turn == 0 and way.Z < 0 and math.abs(x - door.X) + 1 < gate.Size.X / 2
					if through then c.door += if hit then 0 else 1 elseif not hit then
						c.leaks += 1
						c.where = ("%s x %.0f y %.0f z %.0f"):format(kind, x, y, z)
					end
				end
				for y = 2.8, TOP - 3, 3.5 do
					for z = -D / 2 + 1.5, D / 2 - 1.5, 2 do
						push(-W / 2 - 4, y, z, math.pi / 2, Vector3.new(9, 0, 0))
						push(W / 2 + 4, y, z, math.pi / 2, Vector3.new(-9, 0, 0))
					end
					for x = -W / 2 + 1.5, W / 2 - 1.5, 1.5 do
						push(x, y, -D / 2 - 4, 0, Vector3.new(0, 0, 9))
						push(x, y, door.Z + 5, 0, Vector3.new(0, 0, -9))
					end
				end
			end
			table.insert(r.cases, c)
			built:Destroy()
		end
		if os.clock() - clock > 1 then task.wait() clock = os.clock() end
	end
end)
if not ok then r.err = tostring(err) end
out.r = r
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, portao_check.server_source(n, t)) for n, t in game_check.modules(game_check.GAME) if n in portao_check.SERVER]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        museum_check.HEAD, BODY,
    ])


def check(result):
    lines, bad = [], 0
    r = result["r"]

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not r.get("err"), f"roda sem erro {r.get('err') or ''}")
    cases = r.get("cases") or []
    row(len(cases) == 42 and {c["level"] for c in cases} == set(range(1, 31)) and {c["plot"] for c in cases} == set(range(1, 8)),
        f"os 30 níveis e os 7 terrenos ({len(cases)} bases)")
    row(all(c["sky"] == 6 for c in cases), "a parede invisível nos seis pedaços do cercado, em todas")
    leaks = [(c["level"], c["plot"], c["leaks"], c.get("where")) for c in cases if c["leaks"]]
    row(not leaks, f"ninguém passa, em {sum(c['tried'] for c in cases)} tentativas do chão até o alto: nem quem é de fora, nem outro dono, nem o dono dela {leaks[:4] or ''}")
    row(all(c["door"] > 0 for c in cases), f"o dono continua passando pelo vão do portão ({min((c['door'] for c in cases), default=0)} ou mais)")
    row(r.get("crowd") == 0, f"ninguém sobe em cima de ninguém ({r.get('crowd')} pares se seguram)")
    errors = [q["text"][:260] for q in result["logs"] if q["kind"] == "MessageError"]
    if r.get("err"):
        lines.append(f"       {[q['text'] for q in result['logs']][:6]}")
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do muro", script, "150s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
