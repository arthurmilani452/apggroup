#!/usr/bin/env python3
"""
Confere as poças da Cidade Neon (o policial escorrega, a pessoa só espirra água) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/pocas_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/pocas_check.py --script   # só imprime o script Luau que seria enviado
    python3 avenida/tools/smoke/pocas_check.py --cru      # imprime também os números

Uma corrida só, no molde do police_moves_check: os módulos de verdade da polícia, do Combat e do Puddles, no mapa publicado. As peças PocaNeon são as
do gerador (builder/neon_chao.py, montadas aqui) e entram no mapa pelo check, porque o publicado pode ser o de antes. A física não roda na Luau
Execution: o MOTOR do check leva o policial pela reta do Humanoid.WalkToPoint na velocidade dele. Quem persegue, quando cai, quanto fica no
chão e a conta dos tombos são do jogo. A tela (PuddleFX e o desenho do FX) roda com o aviso que o servidor mandou, um jogador e uma câmera de
mentira. Não exercitado: o desenho no aparelho, o som e um jogador de verdade no celular.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import game_check  # noqa: E402
import police_check  # noqa: E402
import screens_check  # noqa: E402

SCREEN = ("FX", "PuddleFX")
OLD_MAP = "sem posto nem pista"  # a zona nova ainda não tem posto no mapa publicado (o trem_check faz igual)


def client_source(name):
    """O módulo da tela com o que só existe na tela de um jogador trocado por dublê (_G.Tela)."""
    text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
    for service in ("Players", "RunService"):
        text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
    if name == "FX":
        for other in ("BodyAnim", "Juice"):
            text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{other}"))', "({} :: any)", name)
        return screens_check.swap(text, 'require(script.Parent:WaitForChild("UIKit"))', "_G.Tela.UIKit", name)
    text = screens_check.swap(text, "Workspace.CurrentCamera", "_G.Tela.Camera", name)
    text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return screens_check.swap(text, 'require(script.Parent:WaitForChild("BodyAnim"))', "_G.Tela.BodyAnim", name)


def pools():
    """As poças como o gerador as monta: { CFrame, tamanho, Water, { a imagem: lugar, tamanho e transparência } }."""
    import build
    import world
    m = next(i for i in world.build_world(build.read_asset_ids()) if i.name == "Map")
    home = next(c for c in m.children if c.name == "NeonChao")
    rows = []
    for p in home.children:
        if p.name != "PocaNeon":
            continue
        at, size, water = p.props["CFrame"], p.props["Size"], p.attributes["Water"]
        looks = []
        for label in p.children[0].children:
            where, big = label.props["Position"].v, label.props["Size"].v  # (escala X, px, escala Y, px)
            looks.append("{ %r, %r, %r, %r, %r }" % (where[0], where[2], big[0], big[2], label.props["ImageTransparency"]))
        rows.append("{ CFrame.new(%s), Vector3.new(%r, %r, %r), Vector3.new(%r, %r, %r), { %s } }"
                    % (", ".join(repr(v) for v in (*at.p, *at.r)), size.x, size.y, size.z, water.x, water.y, water.z, ", ".join(looks)))
    return rows


PLACE = r"""
do
	local map = workspace:FindFirstChild("Map")
	local old = map and map:FindFirstChild("NeonChao")
	if old then old:Destroy() end
	local home = Instance.new("Model")
	home.Name = "NeonChao"
	for _, row in POOLS do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Transparency, p.CanCollide, p.CanTouch, p.CanQuery = "PocaNeon", true, 1, false, false, false
		p.CFrame, p.Size = row[1], row[2]
		p:SetAttribute("Water", row[3])
		local gui = Instance.new("SurfaceGui")
		gui.Name, gui.Face = "Gui", Enum.NormalId.Top
		for _, look in row[4] do
			local label = Instance.new("ImageLabel")
			label.Name = "Luz"
			label.Position, label.Size, label.ImageTransparency = UDim2.fromScale(look[1], look[2]), UDim2.fromScale(look[3], look[4]), look[5]
			label.Parent = gui
		end
		gui.Parent = p
		p.Parent = home
	end
	home.Parent = map
end
"""


BODY = r"""
local U = Config.Puddles
P.Dive.Start = 1e9 -- sem o bote, que passa por cima da água: aqui só interessa quem corre
local PuddleRules = require(Shared.PuddleRules)
local Puddles = Registry.Puddles
local folder = Workspace:FindFirstChild("Police")
local pools = {}
for _, p in Workspace.Map.NeonChao:GetChildren() do table.insert(pools, p) end
r.pools = #pools
local list = {}
waitFor(function()
	list = {}
	for _, m in folder:GetChildren() do
		if m:GetAttribute("IsPolice") == true and m:GetAttribute("Zone") == 4 then table.insert(list, m) end
	end
	return #list >= 2
end, 20)
r.officers = #list

-- os avisos: o do tombo vai também para a tela de mentira
local function signal()
	local s = { list = {} }
	function s:Connect(fn) s.list[fn] = true return { Disconnect = function() s.list[fn] = nil end } end
	function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
	return s
end
local falls, screen = {}, signal()
local noop = { Connect = function() return { Disconnect = function() end } end }
local rec = { FireClient = function() end, FireAllClients = function(_, kind, data)
	if kind == "Puddle" then
		table.insert(falls, { at = os.clock(), model = data.Model, spot = data.At, seconds = data.Seconds })
		task.spawn(screen.Fire, screen, kind, data) -- um erro da tela não derruba o laço do servidor
	end
end }
Registry.Remotes = { Event = rec, Effect = rec, Alarm = rec, Notify = rec, State = rec, NotifyPlayer = function() end, NotifyAll = function() end }
Registry.Analytics = { Log = function() end }
Registry.Economy = { AddVault = function(_, n) return n end, AddWallet = function() end, Push = function() end, RefreshSpeed = function() end }

local people, serial = {}, 0
PO.Source = function() return people end
local function fake(at)
	serial += 1
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "Poca_" .. serial, Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:SetAttribute("Stamina", 1e6)
	rig:PivotTo(CFrame.new(at))
	local a = { Tutorial = 6 }
	local p = { Name = rig.Name, UserId = -24251000 - serial, Parent = Players, Character = rig, CharacterRemoving = noop, attrs = a,
		GetAttribute = function(_, k) return a[k] end, SetAttribute = function(_, k, v) a[k] = v end }
	Carry.Give(p, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
	table.insert(people, p)
	return p
end
local function leave(p)
	local i = table.find(people, p)
	if i then table.remove(people, i) end
	p.Parent = nil
	PO.OnPlayerRemoving(p)
	p.Character:Destroy()
end
local function put(p, pos) p.Character:PivotTo(CFrame.new(pos)) end

-- a tela de mentira: um jogador só, a câmera em cima da cena, o relógio dos desenhos tocado aqui
local mine, clips = {}, {}
local camera = {}
local function look(at) camera.CFrame = CFrame.new(at + Vector3.new(0, 20, -20)) end -- a tela só desenha a poça perto da câmera
look(pools[1].Position)
local beat = signal()
_G.Tela = {
	Players = { LocalPlayer = { UserId = 1, GetAttribute = function(_, k) return mine[k] end }, GetPlayers = function() return people end,
		GetPlayerFromCharacter = function() return nil end },
	RunService = { Heartbeat = beat, RenderStepped = beat, PreRender = beat }, Camera = camera,
	Remotes = { WaitForChild = function() return { OnClientEvent = screen } end },
	UIKit = { Colors = { Dark = Color3.new() }, create = function(class, props, kids) -- o bastante para as estrelinhas da tontura
		local made = Instance.new(class)
		for key, value in props do if key ~= "Parent" then made[key] = value end end
		for _, kid in kids or {} do kid.Parent = made end
		made.Parent = props.Parent
		return made
	end, corner = function() return Instance.new("UICorner") end, border = function() return Instance.new("UIStroke") end },
	BodyAnim = { Play = function(model, clip, opts) table.insert(clips, { model, clip, opts and opts.seconds }) return function() end end },
}
local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
local FX, PuddleFX = require(Client.FX), require(Client.PuddleFX)
local drawn = { PuddleDrop = 0, PuddleRing = 0, FxPuff = 0 }
FX.Folder().ChildAdded:Connect(function(p)
	task.defer(function() if drawn[p.Name] then drawn[p.Name] += 1 end end) -- o nome vem depois de entrar na pasta
end)
task.spawn(PuddleFX.Start)
local function counted(fn)
	local before = table.clone(drawn)
	fn()
	return { drops = drawn.PuddleDrop - before.PuddleDrop, rings = drawn.PuddleRing - before.PuddleRing, mist = drawn.FxPuff - before.FxPuff }
end

local running = true
local cop, other = list[1], list[2]
local root = cop.HumanoidRootPart
local y = root.Position.Y
if other then Combat.DamageGuard(other, 1e6, nil) end -- um policial só na cena
task.spawn(function() -- o motor
	while running do
		local dt = task.wait()
		beat:Fire(dt)
		local hum = cop:FindFirstChildOfClass("Humanoid")
		if hum and not root.Anchored then
			local d = hum.WalkToPoint - root.Position
			d = Vector3.new(d.X, 0, d.Z)
			if hum.WalkToPoint.Magnitude > 1 and d.Magnitude > 0.3 then
				local at = root.Position + d.Unit * math.min(d.Magnitude, hum.WalkSpeed * dt)
				root.CFrame = CFrame.lookAt(at, at + d.Unit)
			end
		end
	end
end)

local ray = RaycastParams.new()
ray.FilterType = Enum.RaycastFilterType.Exclude
-- os rumos por onde se atravessa a poça sem nada na frente, no mapa publicado
local function ways(pool)
	local out_, c = {}, pool.Position
	ray.FilterDescendantsInstances = { folder, pool.Parent }
	for k = 0, 11 do
		local a = k * math.pi / 6
		local way = Vector3.new(math.cos(a), 0, math.sin(a))
		local free = PR.ZoneAt(c.X + way.X * 14, c.Z + way.Z * 14) == 4 and PR.ZoneAt(c.X - way.X * 11, c.Z - way.Z * 11) == 4
		for _, up in { 1.5, 4 } do
			local from = Vector3.new(c.X, up, c.Z) - way * 12
			free = free and Workspace:Raycast(from, way * 27, ray) == nil
		end
		if free then table.insert(out_, way) end
	end
	return out_
end
-- o policial de um lado, a pessoa do outro: ele corre por cima da água. Devolve se caiu, e a volta para a cena seguinte
local function cross(pool, who, way, limit)
	local c = pool.Position
	waitFor(function() return not root.Anchored end, 4)
	local n = #falls
	put(who, Vector3.new(c.X, y, c.Z) + way * 14)
	local start = CFrame.lookAlong(Vector3.new(c.X, y, c.Z) - way * 11, way)
	waitFor(function() -- parado do lado de cá até ele escolher a pessoa: senão atravessaria ainda em patrulha
		root.CFrame = start
		return cop:GetAttribute("Chasing") == true and cop:GetAttribute("Target") == who.UserId
	end, 5)
	local passed = false
	waitFor(function()
		passed = passed or (root.Position - Vector3.new(c.X, y, c.Z)):Dot(way) > 6.5
		return #falls > n or passed
	end, limit or 6)
	return #falls > n, passed
end

local ok, err = xpcall(function()
	-- 1) cada poça derruba quem persegue; uma pessoa nova em cada uma
	r.each, r.ways = {}, {}
	local first
	for i, pool in pools do
		local list_ = ways(pool)
		r.ways[i] = #list_
		local way = list_[1] or Vector3.new(1, 0, 0)
		local who = fake(Vector3.new(pool.Position.X, y, pool.Position.Z) + way * 14)
		local fell = cross(pool, who, way)
		local e = { fell = fell }
		r.each[i] = e
		if fell then
			local f = falls[#falls]
			local c = pool.CFrame:PointToObjectSpace(f.spot)
			local half = pool:GetAttribute("Water")
			e.inside = (c.X / half.X) ^ 2 + (c.Z / half.Z) ^ 2
			e.level = math.abs(f.spot.Y - pool.Position.Y) < 0.05
			e.cop = f.model == cop and f.seconds == U.Slip
			e.lies, e.dry = root.Anchored, type(pool:GetAttribute("Dry")) == "number"
			local t0 = f.at
			if i == 1 then
				first = t0
				-- no chão ele não bate nem anda; levanta e continua atrás da mesma pessoa
				local at = root.Position
				task.wait(U.Slip - 0.5)
				r.still = root.Anchored and (root.Position - at).Magnitude < 0.01 and who.Character:GetAttribute("Stamina") == 1e6
				waitFor(function() return not root.Anchored end, 3)
				r.lay = os.clock() - t0
				r.again = waitFor(function() return cop:GetAttribute("Chasing") == true and cop:GetAttribute("Target") == who.UserId end, 2)
				r.kept = Carry.IsCarrying(who)
			end
		end
		leave(who)
	end
	r.pieces = clips[1] and { clip = clips[1][2], seconds = clips[1][3], cop = clips[1][1] == cop }

	-- 2) a poça que acabou de espirrar não derruba; a que descansou, sim
	local tail = pools[#pools]
	local w8 = ways(tail)[1] or Vector3.new(1, 0, 0)
	local who = fake(Vector3.new(tail.Position.X, y, tail.Position.Z) + w8 * 14)
	local fell, passed = cross(tail, who, w8)
	r.dry = { fell = fell, passed = passed, ago = Workspace:GetServerTimeNow() - tail:GetAttribute("Dry") }
	leave(who)
	waitFor(function() return os.clock() - first > U.Rest + 0.5 end, U.Rest)
	local w1 = ways(pools[1])[1] or Vector3.new(1, 0, 0)
	who = fake(Vector3.new(pools[1].Position.X, y, pools[1].Position.Z) + w1 * 14)
	r.rested = { cross(pools[1], who, w1) }
	-- a imagem da poça: encolhida logo depois do tombo, cheia na que descansou
	task.wait(0.75)
	local label = pools[1].Gui:FindFirstChild("Luz")
	r.shrunk = label and label.Size.X.Scale
	leave(who)

	-- 3) no máximo dois tombos na mesma perseguição, em três poças cheias
	waitFor(function()
		for i = 2, 4 do if PuddleRules.Level(pools[i]:GetAttribute("Dry"), Workspace:GetServerTimeNow()) < 1 then return false end end
		return true
	end, U.Rest + 2)
	local full = pools[2].Gui:FindFirstChild("Luz")
	r.refilled = full and full.Size.X.Scale
	who = fake(Vector3.new(0, 900, 0))
	r.chase = {}
	for i = 2, 4 do
		local way = ways(pools[i])[1] or Vector3.new(1, 0, 0)
		local down, through = cross(pools[i], who, way)
		table.insert(r.chase, if down then "caiu" elseif through then "passou" else "nada")
	end
	leave(who)

	-- 4) em patrulha ele anda pela água sem cair, e a pessoa correndo por dentro só espirra
	waitFor(function() return cop:GetAttribute("Chasing") ~= true end, 5)
	local wet = pools[4]
	r.wet = PuddleRules.Level(wet:GetAttribute("Dry"), Workspace:GetServerTimeNow())
	local n = #falls
	local c = Vector3.new(wet.Position.X, y, wet.Position.Z)
	root.Anchored = true
	for k = -10, 10 do root.CFrame = CFrame.new(c + Vector3.new(k * 0.6, 0, 0)) task.wait(0.05) end
	root.Anchored = false
	r.patrol = #falls == n
	local function runThrough(p)
		local stepX = 0
		put(p, c + Vector3.new(-7, 0, 0))
		task.wait(0.15)
		while stepX < 14 do
			stepX += 20 * task.wait()
			put(p, c + Vector3.new(-7 + stepX, 0, 0))
		end
		task.wait(0.1)
	end
	PO.Source = function() return {} end -- só a tela olha para ela
	look(c)
	who = fake(c)
	local breath = who.Character:GetAttribute("Stamina")
	r.run = counted(function() runThrough(who) end)
	r.person = #falls == n and who.Character:GetAttribute("Stamina") == breath and who.Character:GetAttribute("Pace") == nil
	mine.LessMotion = true
	r.calm = counted(function() runThrough(who) end)
	mine.LessMotion, mine.LowGfx = nil, true
	r.low = counted(function() runThrough(who) end)
	mine.LowGfx = nil
	camera.CFrame = CFrame.new(c + Vector3.new(0, 0, 400))
	r.far = counted(function() runThrough(who) end)
	look(c)
	-- o tombo desenhado: o aviso direto na tela, e um aviso torto não quebra
	r.splash = counted(function() PuddleFX.On({ Model = cop, At = wet.Position, Seconds = 2 }) task.wait(0.9) end)
	for _, odd in { false, 7, {}, { At = 3 }, { At = Vector3.zero, Model = 5, Seconds = "x" } } do PuddleFX.On(odd) end
	leave(who)
	r.left = {}
	waitFor(function()
		r.left = {}
		for _, p in FX.Folder():GetChildren() do if drawn[p.Name] then r.left[p.Name] = (r.left[p.Name] or 0) + 1 end end
		return next(r.left) == nil
	end, 4)
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
running = false
r.err = if ok then nil else string.sub(tostring(err), 1, 600)
r.falls = #falls
PO.Source = nil
logConn:Disconnect()
return HttpService:JSONEncode(out)
"""


def build_script():
    texts = dict(game_check.modules(game_check.GAME))
    names = police_check.systems() + [s for s in game_check.systems() if s == "Puddles"]
    if names[-1] != "Puddles":
        raise SystemExit("o Main.server.luau não liga mais o Puddles (atualize o pocas_check.py)")
    head = police_check.BODY[:police_check.BODY.index("-- 1) os policiais nascem em threads")]
    sources = police_check.game_sources() + [("Puddles", texts["Puddles"])]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(sources),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in SCREEN]),
        "local SYSTEMS = { " + ", ".join(json.dumps(n) for n in names) + " }",
        "local POOLS = {\n\t" + ",\n\t".join(pools()) + ",\n}",
        PLACE, head, BODY,
    ])


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok    " if ok else "FALHOU ") + text)

    r = result["r"]
    broken = [i for i in result["inits"] if not i["ok"]]
    row(result["base"]["ok"] and not broken and not r.get("err"), f"os módulos ligam e a cena chega ao fim ({len(result['inits'])} sistemas, com problema: {broken or 'nenhum'}) {r.get('err') or ''}")
    row(r.get("pools") == 8 and (r.get("officers") or 0) >= 2, f"as {r.get('pools')} poças do gerador no mapa, e {r.get('officers')} policiais na zona")
    each = r.get("each") or []
    row(len(each) == 8 and all(e.get("fell") for e in each), f"cada poça derruba quem está perseguindo ({sum(bool(e.get('fell')) for e in each)} de {len(each)}; rumos livres: {r.get('ways')})")
    inside = [round(e.get("inside", 9), 2) for e in each]
    row(all(v <= 1 for v in inside) and all(e.get("level") and e.get("cop") and e.get("lies") and e.get("dry") for e in each),
        f"ele cai dentro da água (0 = no meio, 1 = na beira: {inside}), deitado na hora, e a poça fica seca")
    row(r.get("still") is True and 1.8 <= (r.get("lay") or 0) <= 2.6, f"no chão ele não anda nem bate ({r.get('still')}) e levanta em {r.get('lay', 0):.2f} s")
    row(r.get("again") is True and r.get("kept") is True, f"levantou, continua atrás da mesma pessoa ({r.get('again')}), e o malote é dela ({r.get('kept')})")
    dry = r.get("dry") or {}
    row(dry.get("fell") is False and dry.get("passed") is True and dry.get("ago", 99) < 24, f"a poça que espirrou há {dry.get('ago', 0):.0f} s não derruba: outra perseguição passa por cima")
    row((r.get("rested") or [False])[0] is True, f"depois do descanso ela derruba de novo ({r.get('rested')})")
    row(r.get("chase") == ["caiu", "caiu", "passou"], f"a mesma perseguição em três poças cheias: {r.get('chase')}")
    row(r.get("patrol") is True and (r.get("wet") or 0) == 1, f"em patrulha ele anda pela água (cheia: {r.get('wet')}) sem cair")
    row(r.get("person") is True, "a pessoa corre por dentro e nada acontece com ela")
    p = r.get("pieces") or {}
    row(p.get("clip") == "Slip" and p.get("cop") is True and p.get("seconds") == 2, f"a tela toca o tombo de sempre no policial certo ({p})")
    s = r.get("splash") or {}
    row(s.get("drops", 0) >= 32 and s.get("rings", 0) >= 3 and s.get("mist", 0) == 9, f"o tombo espirra a poça toda ({s})")
    run, calm, low, far = (r.get(k) or {} for k in ("run", "calm", "low", "far"))
    row(run.get("drops", 0) >= 10 and run.get("rings", 0) >= 1 and run.get("mist") == 0, f"quem corre por dentro espirra um pouco a cada passo ({run})")
    row(calm.get("drops") == 0 and calm.get("rings", 0) >= 1, f"menos movimento: só o anel na água ({calm})")
    row(not any(low.values()) and not any(far.values()), f"gráficos baixos ({low}) e longe da câmera ({far}): nada")
    row(abs((r.get("shrunk") or 0) - 0.42) < 0.05 and (r.get("refilled") or 0) > 0.97, f"a imagem encolhe com o tombo ({r.get('shrunk')}) e enche em 25 s ({r.get('refilled')})")
    row(not r.get("left"), f"nada fica para trás na tela ({r.get('left') or 'nada'})")
    errors = [x for x in result["logs"] if (x["kind"] == "MessageError" or re.search(r"\[(Puddles|PuddleFX|FX|Police|Chase|Combat|Carry)\]", x["text"]))
              and OLD_MAP not in x["text"]]
    row(not errors, f"o Output fica sem erro nem aviso do jogo ({len(result['logs'])} linhas, {len(errors)} do jogo) " + "; ".join(x["text"][:200] for x in errors[:4]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    size = len(script.encode("utf-8"))
    print(f"info  script das poças: {size} bytes de {game_check.SIZE_LIMIT}")
    if size > game_check.SIZE_LIMIT:
        print("FALHOU o script passa do limite do Open Cloud")
        return 1
    result = game_check.run_one("das poças", script, "240s")
    if result is None:
        return 1
    if "--cru" in sys.argv:
        print(json.dumps(result.get("r"), ensure_ascii=False, indent=1))
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
