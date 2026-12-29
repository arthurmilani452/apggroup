#!/usr/bin/env python3
"""
Confere o PRÓXIMO ANDAR À VISTA (a obra do nível seguinte no alto da base) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/obra_check.py              # as duas partes (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/obra_check.py --servidor   # só o servidor: a etapa que ele publica no terreno
    python3 avenida/tools/smoke/obra_check.py --telas      # só a tela: a obra em cima dos prédios de verdade, a festa da base e a coroa
    python3 avenida/tools/smoke/obra_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: Economy, Plots e PlotBuilder de verdade (o palco do disputa_check), com a compra pelo mesmo Buy da tela. Telas: ScaffoldFX, BaseUp, CrownFX, MalaModel e FX de verdade, em
cima das bases que o PlotBuilder monta com os modelos do grupo; enquanto o AndaimeBase e os outros não têm ID, a obra sai nas peças simples. Os jogadores são de mentira e nenhum
DataStore é tocado. Não exercitado aqui: a rede entre o servidor e a tela, o som, um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import disputa_check as disputa  # noqa: E402
import game_check  # noqa: E402

disputa.SERVER = r"""
	local Rules, Levels = require(Shared.ScaffoldRules), require(Shared.LevelRules)
	Registry.Analytics.Log = function() end
	Registry.Remotes.State = { FireClient = function() end }
	Registry.Remotes.Event = { FireClient = function() end, FireAllClients = function() end }
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Ranking = setmetatable({}, { __index = function() return function() end end })
	Registry.Neighbors = { Bases = function() return {} end, PlayerList = function() return people end, Avenged = function() end, Yield = function() return nil end, PlotOf = function() return nil end }
	local Economy = Registry.Economy
	local function buy(p, kind) -- (o handleBuy de verdade: o mesmo caminho do botão)
		return Registry.Remotes.Buy.OnServerInvoke(p, kind)
	end
	Registry.Remotes.Buy = {}
	Registry.RateLimit = { Allow = function() return true end }
	Economy.Init()
	local costs = Config.Farm.Costs
	local ana = fake("Ana", { House = 3, Farm = 8, Wallet = math.floor(costs[9] * 0.2), Treadmill = { Tier = 3, Level = 8 } })
	ana.profile.CanSave = true
	Economy.OnLoaded(ana)
	local n = Plots.Assign(ana)
	local plot = Plots.Models()[n]
	local function now() return { plot:GetAttribute("NextFloor") or "nada", plot:GetAttribute("BaseLevel") or "nada" } end
	pivot(ana, baseOf(n) * CFrame.new(0, 0.6 + standing(ana), 24))
	r.nasce = now()
	local changes = 0
	plot:GetAttributeChangedSignal("NextFloor"):Connect(function() changes += 1 end)
	-- a entrega: a carteira muda, e o terreno acompanha no próximo SignTick
	Economy.AddWallet(ana, math.floor(costs[9] * 0.4) + 1)
	r.antes = plot:GetAttribute("NextFloor")
	task.wait(Config.Plots.SignTick + 0.4)
	r.entrega = now()
	-- o freio: a carteira indo e voltando sessenta vezes por segundo, na beirada de duas etapas
	changes = 0
	local t0 = os.clock()
	for k = 1, 120 do
		ana.profile.Data.Wallet = math.floor(costs[9] * (if k % 2 == 0 then 0.65 else 0.68))
		Economy.Push(ana)
		task.wait()
	end
	r.freio = { changes, math.ceil((os.clock() - t0) / Config.Plots.SignTick) + 1 }
	-- gastou em outra coisa: volta de etapa
	ana.profile.Data.Wallet = math.floor(costs[9] * 0.34)
	task.wait(Config.Plots.SignTick + 0.4)
	r.gastou = now()
	-- o preço inteiro, e a compra pelo Buy da tela: o nível e a etapa mudam juntos
	ana.profile.Data.Wallet = costs[9] + math.floor(costs[10] * 0.55)
	task.wait(Config.Plots.SignTick + 0.4)
	r.pronta = now()
	local seen = {}
	plot:GetAttributeChangedSignal("BaseLevel"):Connect(function() task.defer(function() table.insert(seen, now()) end) end)
	local ok, why = buy(ana, "Level")
	r.compra = { ok, why or "", now(), #plot:GetChildren() }
	task.wait(0.3)
	r.junto = seen
	-- nada do dinheiro aparece no terreno
	r.valor = {}
	for name, value in plot:GetAttributes() do
		if value == ana.profile.Data.Wallet or value == costs[10] then table.insert(r.valor, name) end
	end
	-- o último nível, e a casa de quem está fora do jogo
	ana.profile.Data.Farm = 30
	Plots.Rebuild(ana)
	r.ultimo = now()
	local free = Plots.Vacant()[1]
	local ghost = { UserId = 4242, Name = "Vizinha", DisplayName = "Vizinha", Neighbor = true, Data = { House = 2, Fence = 2, Farm = 5, Wallet = 1e9, Pistons = {}, Treadmill = { Tier = 1, Level = 0, Bar = 0 } } }
	r.vizinha = { Plots.Settle(free, ghost), Plots.Models()[free]:GetAttribute("NextFloor") or "nada", Plots.Models()[free]:GetAttribute("BaseLevel") }
	Plots.Unsettle(free)
	-- quem sai leva a obra
	ana.profile.Data.Farm = 8
	Plots.Rebuild(ana)
	r.volta = now()
	Plots.Release(ana)
	r.saiu = plot:GetAttribute("NextFloor") or "nada"
"""

TELAS = r"""
local Obra, BaseUp, Crown, PanelKit = require(Client.ScaffoldFX), require(Client.BaseUp), require(Client.CrownFX), require(Client.PanelKit)
local Rules, Look, Levels = require(Shared.ScaffoldRules), require(Shared.ScaffoldLook), require(Shared.LevelRules)
PanelKit.Init(playerGui, function() end)
player:SetAttribute("LessMotion", nil)
local old = ReplicatedStorage:FindFirstChild("Dispute")
if old then old:Destroy() end
local state = Instance.new("Folder")
state.Name, state.Parent = "Dispute", ReplicatedStorage
for _, i in { 3 } do plots[i] = Workspace.Plots["Plot" .. i] end
local function house(i, level, stage, owner) -- como o Plots.Rebuild: o Built novo, o velho sai, e os atributos
	local plot = plots[i]
	local gives = Levels.Gives(level)
	local built = Builder.Build(plot, i, { House = gives.House, Fence = gives.Fence, Farm = level, Pistons = { Ferro = 1, Aco = 0, Blindado = 0 }, Vault = 1000, Treadmill = { Tier = gives.Tier, Level = 12 } })
	built:SetAttribute("LocksOut", 0)
	if plot:FindFirstChild("Built") then plot.Built:Destroy() end
	built.Parent = plot
	plot:SetAttribute("Owner", owner)
	plot:SetAttribute("BaseLevel", level)
	plot:SetAttribute("NextFloor", stage)
end
local NAMES = Look.Names()
local function mine(name) local list = {} for _, d in FX.Folder():GetChildren() do if d.Name == name then table.insert(list, d) end end return list end
local function count() local out = {} for i, name in NAMES do out[i] = #mine(name) end return out end
local function box(list, at) -- a caixa das peças que aparecem, no quadro `at`
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, p in list do
		if p:IsA("BasePart") and p.Transparency < 0.95 and p.LocalTransparencyModifier < 1 and math.abs(p.Position.Y) < 1000 then
			local rel, h = at:ToObjectSpace(p.CFrame), p.Size / 2
			local reach = Vector3.new(math.abs(rel.RightVector.X) * h.X + math.abs(rel.UpVector.X) * h.Y + math.abs(rel.LookVector.X) * h.Z,
				math.abs(rel.RightVector.Y) * h.X + math.abs(rel.UpVector.Y) * h.Y + math.abs(rel.LookVector.Y) * h.Z, math.abs(rel.RightVector.Z) * h.X + math.abs(rel.UpVector.Z) * h.Y + math.abs(rel.LookVector.Z) * h.Z)
			lo, hi = lo:Min(rel.Position - reach), hi:Max(rel.Position + reach)
		end
	end
	return lo, hi
end
local function round(v) return math.round(v * 100) / 100 end
local function parts() local out = {} for _, name in NAMES do for _, m in mine(name) do for _, d in m:GetDescendants() do if d:IsA("BasePart") then table.insert(out, d) end end end end return out end

put(base(1) * CFrame.new(0, FLOOR + standing, 24))
house(1, 8, 3, 1)
house(2, 16, 2, 2)
house(3, 2, 5, 3)
task.spawn(Obra.Start)
task.spawn(BaseUp.Start)
task.wait(1)

-- 1) cada obra em cima da base dela: a parede de tijolo assenta na laje (o corpo do prédio) e nenhuma peça segura ninguém
run("lugar", function()
	r.conta = count()
	r.lugar = {}
	for i, level in { 8, 16, 2 } do
		local at, body = base(i), -math.huge
		for _, d in plots[i].Built.Tower:GetDescendants() do
			if d:IsA("BasePart") and d.Name == "Body" then body = math.max(body, at:PointToObjectSpace(d.Position).Y + d.Size.Y / 2) end
		end
		local place, row = Rules.Place(level), nil
		for _, m in mine("AndaimeFileira") do
			local lo, hi = box(m:GetDescendants(), at)
			if math.abs((lo.X + hi.X) / 2 - place.X) < 1 and lo.Z > -60 and hi.Z < 10 and (row == nil or lo.Y < row[1].Y) then row = { lo, hi } end
		end
		table.insert(r.lugar, { level, round(body), row and round(row[1].Y) or "sem", row and round(row[2].X - row[1].X) or 0, row and round(row[2].Z - row[1].Z) or 0 })
	end
	local hold = 0
	for _, d in parts() do if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then hold += 1 end end
	r.solta = { hold, #parts() }
	-- um raio que atravessa a obra da base 1 de lado a lado, na altura dos tijolos, não bate nela
	local at = base(1) * CFrame.new(0, Rules.Place(8).Y + 1.5, Rules.Place(8).Z)
	local hit = Workspace:Raycast(at * Vector3.new(-24, 1.5, 0), at:VectorToWorldSpace(Vector3.new(48, 0, 0)))
	r.raio = hit and hit.Instance:GetFullName() or "livre"
	local lo, hi = box(mine("AndaimePalete")[1]:GetDescendants(), base(1))
	r.palete = { round(lo.X), round(hi.X), round(lo.Y), round(hi.Y), round(lo.Z), round(hi.Z) }
	-- nada do que já mora no quintal entra no palete
	r.vizinhos = {}
	for _, d in plots[1].Built:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 0.95 then
			local a, b = box({ d }, base(1))
			if a.X < hi.X - 0.05 and b.X > lo.X + 0.05 and a.Z < hi.Z - 0.05 and b.Z > lo.Z + 0.05 and a.Y < hi.Y - 0.05 and b.Y > lo.Y + 0.3 then table.insert(r.vizinhos, d:GetFullName()) end
		end
	end
end)

-- 2) refeita três vezes (LateModels, uma prateleira nova): uma obra só. Quieta, nenhum quadro é gasto com ela
run("refeita", function()
	for _ = 1, 3 do house(1, 8, 3, 1) task.wait(0.35) end
	r.refeita = count()
	local p = mine("AndaimeBase")[1]:FindFirstChildWhichIsA("BasePart")
	local moved = 0
	local link = p:GetPropertyChangedSignal("CFrame"):Connect(function() moved += 1 end)
	task.wait(1)
	link:Disconnect()
	r.quieta = moved
end)

-- 3) a etapa sobe uma, com o pulinho, e o preço inteiro traz a fita
run("etapa", function()
	plots[1]:SetAttribute("NextFloor", 4)
	local worst, frames, high = 0, 0, 0
	local at = base(1)
	local top = Rules.Place(8).Y + 4 * Rules.High
	watch = function(dt)
		frames += 1
		worst = math.max(worst, dt)
		for _, m in mine("AndaimeFileira") do
			local lo, hi = box(m:GetDescendants(), at)
			if math.abs((lo.X + hi.X) / 2) < 1 and lo.Z > -60 and hi.Z < 10 then high = math.max(high, hi.Y - top) end
		end
	end
	task.wait(1.2)
	watch = nil
	r.etapa = { count(), round(high) }
	plots[1]:SetAttribute("NextFloor", Rules.Steps)
	task.wait(2)
	r.pronta = count()
end)

-- 4) a coroa no mesmo telhado: ela não encosta na obra pronta, e do meio da praça a parede não a tapa
run("coroa", function()
	for _, pair in { { "Crown", 1 }, { "CrownUser", 0 }, { "CrownName", "Vizinha" }, { "CrownFrom", 0 }, { "CrownHow", "best" }, { "CrownRest", 0 }, { "CrownGold", 0 }, { "Shoe", 0 }, { "Taps", "" }, { "Rows", "[]" }, { "CrownAt", Workspace:GetServerTimeNow() - 50 } } do
		state:SetAttribute(pair[1], pair[2])
	end
	task.spawn(Crown.Start)
	task.wait(1.6)
	local big = mine("CoroaAvenida")[1]
	local at, close = base(1), 999
	local lo, hi = box(big:GetDescendants(), at)
	for _, d in parts() do
		if (d.Position - at * ((lo + hi) / 2)).Magnitude < 80 and math.abs(d.Position.Y) < 1000 then
			local a, b = box({ d }, at)
			local gap = Vector3.new(math.max(a.X - hi.X, lo.X - b.X, 0), math.max(a.Y - hi.Y, lo.Y - b.Y, 0), math.max(a.Z - hi.Z, lo.Z - b.Z, 0)).Magnitude
			close = math.min(close, gap)
		end
	end
	local place = Rules.Place(8)
	local wall, front, eye = place.Y + Rules.Steps * Rules.High, place.Z + Look.Wall[2], 6
	local line = wall + (front - (lo.Z + hi.Z) / 2) * (wall - eye) / (160 - front)
	r.coroa = { round(close), round(lo.Y), round(line), round(hi.Y - lo.Y) }
	state:SetAttribute("Crown", 0)
	state:SetAttribute("CrownAt", Workspace:GetServerTimeNow())
	task.wait(0.6)
end)

-- 5) melhorou a base: a obra antiga fica até o telhado tremer, some com ele, e a nova só aparece depois da festa
run("festa", function()
	put(base(1) * CFrame.new(0, FLOOR + standing, 30))
	task.wait(0.5)
	local steps, last, t0 = {}, "", os.clock()
	watch = function()
		local site = Obra.Site(1)
		local rows = 0
		for _, m in mine("AndaimeLaco") do if m:FindFirstChildWhichIsA("BasePart") then rows += 1 end end
		local now = (BaseUp.Stage() or "fim") .. " " .. (if site then site.Level .. ":" .. site.Stage else "sem") .. " " .. rows
		if now ~= last then last = now table.insert(steps, now) end
	end
	local done = BaseUp.Before("Level", nil, { Farm = 8 })
	house(1, 9, 1, 1)
	done(true)
	BaseUp.On.Bought({ kind = "Level" })
	untilTrue(function() return BaseUp.Stage() == nil end, 9)
	task.wait(1.6)
	watch = nil
	r.festa = { steps, count(), camera.CameraType.Name, round(os.clock() - t0) }
	local lo = box(mine("AndaimeBase")[1]:GetDescendants(), base(1))
	local want = Rules.Place(9).Y + Rules.Foot
	r.lugarNovo = { Obra.Site(1) and Obra.Site(1).Level, round(want) }
end)

-- 6) o último nível e o terreno vago: nada. Gráficos leves: menos peças à vista
run("fim", function()
	local function visible() local n = 0 for _, d in parts() do if math.abs(d.Position.Y) < 1000 then n += 1 end end return n end
	local full = visible()
	player:SetAttribute("LowGfx", true)
	task.wait(0.8)
	r.leve = { full, visible(), count() }
	player:SetAttribute("LowGfx", nil)
	house(1, 30, nil, 1)
	plots[2]:SetAttribute("NextFloor", nil)
	plots[2].Built:Destroy()
	plots[3]:SetAttribute("NextFloor", nil)
	task.wait(1)
	r.fim = count()
end)
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
return HttpService:JSONEncode(out)
"""


def build_telas():
    disputa.TELAS = TELAS
    disputa.WINDOWS = ("ScaffoldFX", "CrownFX", "TreadmillFX")
    disputa.palco.casa.MODELS = tuple(disputa.palco.casa.MODELS) + tuple(f"{kind}{n}" for kind in ("Predio", "Andar") for n in range(2, 6)) + ("Predio1", "CoroaAvenida")
    return disputa.build_telas()


def check_servidor(result):
    get, row, lines = disputa.judge(result)
    row(not get("err"), f"tudo roda até o fim {get('err') or ''}")
    row(get("nasce") == [1, 8], f"a base nasce com a etapa dela: 20% do preço, a primeira fileira ({get('nasce')})")
    row(get("antes") == 1 and get("entrega") == [3, 8], f"a entrega muda a etapa no próximo segundo, e não a cada centavo ({get('antes')}, {get('entrega')})")
    brake = get("freio") or [99, 0]
    row(brake[0] <= brake[1], f"o freio: 120 mudanças da carteira viram no máximo uma por segundo ({brake})")
    row(get("gastou") == [2, 8], f"gastou: a obra volta de etapa ({get('gastou')})")
    row(get("pronta") == [6, 8], f"o preço inteiro: pronta ({get('pronta')})")
    buy = get("compra") or [None] * 4
    row(buy[0] is True and buy[2] == [3, 9], f"a compra: o nível novo, já com a etapa do que sobrou ({buy})")
    row(get("junto") == [[3, 9]], f"os dois mudam juntos ({get('junto')})")
    row(get("valor") in ([], {}), f"nenhum atributo conta quanto dinheiro a pessoa tem ({get('valor')})")
    row(get("ultimo") == ["nada", 30], f"no nível 30, nada ({get('ultimo')})")
    ghost = get("vizinha") or [None] * 3
    row(ghost[0] is True and ghost[1] == "nada" and ghost[2] == 5, f"a casa de quem está fora do jogo não tem obra ({ghost})")
    row((get("volta") or [0, 0])[1] == 8 and get("saiu") == "nada", f"quem sai leva a obra ({get('volta')}, {get('saiu')})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Plots|Economy|PlotBuilder)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


def check_telas(result):
    get, row, lines = disputa.judge(result)
    for name in ("lugar", "refeita", "etapa", "coroa", "festa", "fim"):
        row(not get("erro_" + name), f"roda até o fim: {name} {get('erro_' + name) or ''}")

    def g(name, size=12):
        value = get(name)
        return value if isinstance(value, list) else [None] * size
    row(g("conta") == [3, 10, 1, 0], f"uma obra em cada base, e um palete, o do dono (andaimes, fileiras, paletes, laços: {get('conta')})")
    spots = g("lugar", 0)
    row(len(spots) == 3 and all(s[2] != "sem" and -0.2 < s[2] - s[1] < (0.3 if s[0] >= 4 else 4.5) for s in spots), f"a parede de tijolo assenta em cima do que está de pé ({spots})")
    row(g("solta")[0] == 0 and g("solta")[1] and get("raio") == "livre", f"nenhuma peça segura, toca ou para um raio ({get('solta')}, {get('raio')})")
    row(get("vizinhos") in ([], {}), f"o palete não entra em nada do quintal ({get('palete')}, {get('vizinhos')})")
    row(g("refeita") == [3, 10, 1, 0], f"a base refeita três vezes: nada dobra ({get('refeita')})")
    row(get("quieta") == 0, f"parada, ela não trabalha ({get('quieta')})")
    step = g("etapa")
    row(step[0] == [3, 11, 1, 0] and step[1] is not None and 1.5 < step[1] <= 3.3, f"etapa nova: mais uma fileira, que cai de {step[1]} studs ({step})")
    row(g("pronta") == [3, 13, 1, 1], f"pronta: seis fileiras e a fita ({get('pronta')})")
    crown = g("coroa")
    row(crown[0] is not None and crown[0] > 0.3 and crown[2] < crown[1] + 0.12 * crown[3], f"a coroa não encosta na obra ({crown[0]} studs) e aparece por cima dela da praça (o pé em {crown[1]}, a parede tapa até {crown[2]})")
    party = g("festa")
    steps = party[0] or []
    row(steps and any(s.startswith("playing 8:6") for s in steps) and any(re.match(r"playing sem", s) for s in steps) and not any(re.match(r"(asked|waiting|playing) 9:", s) for s in steps)
        and steps[-1] == "fim 9:1 0" and party[2] == "Custom", f"a festa da base: a antiga some com o telhado, a nova vem depois, e a câmera volta ({party})")
    row(party[1] == [3, 8, 1, 0], f"e fica uma só ({party[1]})")
    light = g("leve")
    row(light[0] and light[1] < light[0] and light[2] == [3, 8, 1, 0], f"nos gráficos leves, menos peças ({light})")
    row(g("fim") == [0, 0, 0, 0], f"no último nível e no terreno vago, nada ({get('fim')})")
    errors = [q["text"][:300] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(ScaffoldFX|BaseUp|CrownFX|MalaModel|FX)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:6]}")
    return lines


def main():
    parts = {"servidor": (disputa.build_servidor, check_servidor), "telas": (build_telas, check_telas)}
    chosen = [n for n in parts if "--" + n in sys.argv] or list(parts)
    scripts = {n: parts[n][0]() for n in chosen}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    total = bad = 0
    for name in chosen:
        print("--", name, len(scripts[name].encode()), "bytes")
        result = game_check.run_one(f"da obra ({name})", scripts[name], "240s")
        if "--dump" in sys.argv and result:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False)
        for ok, text in parts[name][1](result) if result else [(False, "o Roblox não respondeu")]:
            print("ok     " + text if ok else "FALHOU " + text)
            total, bad = total + 1, bad + (not ok)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
