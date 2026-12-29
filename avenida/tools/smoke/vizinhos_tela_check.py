#!/usr/bin/env python3
"""
Confere, num servidor do Roblox de verdade, a casa de quem está fora do jogo chegando e indo embora NA TELA de quem está na praça (StarterPlayerScripts/BaseUp):
cai do céu, some numa nuvem, a vaga cedida troca dentro da nuvem, e a base de quem joga nunca espera.

    python3 avenida/tools/smoke/vizinhos_tela_check.py                # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/vizinhos_tela_check.py --script       # só escreve o script

O palco é o do maquina_casa_check (os módulos da tela de verdade, as casas do PlotBuilder com os modelos do grupo); o "servidor" é o teste, que mexe no terreno na
mesma ordem do Game/Plots (Settle, Unsettle e Rebuild). Quem invade, paga e guarda é do vizinhos_check. Não exercitado: como fica na tela, o som, a rede entre o
servidor e a tela (os pedaços que chegam depois são do vizinhos_casa_spec) e um celular de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import maquina_casa_check as palco  # noqa: E402
import museum_check  # noqa: E402

casa = palco.casa
casa.MODELS = tuple(casa.MODELS) + ("Casa3", "Cerca2", "Portao2", "TufoFlores", "CasinhaCao")

CASA = r"""
local PanelKit, BaseUp, Near = require(Client.PanelKit), require(Client.BaseUp), require(Client.BaseNear)
PanelKit.Init(playerGui, function() end)
local lot = Workspace.Plots.Plot3
local center = lot.Anchors.CFrame
if lot:FindFirstChild("Built") then lot.Built:Destroy() end
for _, name in { "Owner", "Away", "OwnerName" } do lot:SetAttribute(name, nil) end
do -- este lugar entrega os sinais na hora, ou todos juntos no fim da mudança?
	local probe, heard = Instance.new("Folder"), false
	probe.ChildAdded:Connect(function() heard = true end)
	Instance.new("Folder").Parent = probe
	r.sinais = if heard then "na hora" else "adiados"
end
local puffs, thuds = 0, 0
local realPuff, realSound = FX.Puff, FX.Sound
FX.Puff = function(at, ...) if center:PointToObjectSpace(at.Position).Y > 60 then r.altos = (r.altos or 0) + 1 end puffs += 1 return realPuff(at, ...) end
FX.Sound = function(name, ...) if name == "Boing" then thuds += 1 end return realSound(name, ...) end

local LEVELS = { House = 3, Fence = 2, Farm = 6, Pistons = { Ferro = 1, Aco = 1, Blindado = 0 }, Vault = 1000, Treadmill = { Tier = 3, Level = 22 }, HomeGuards = { Dog = 3, Name = 2 }, Guards = { Dog = 3, Name = 2 } }
local function build(plate)
	local data = table.clone(LEVELS)
	data.Plate = plate
	return Builder.Build(lot, 3, data)
end
local function clear() local old = lot:FindFirstChild("Built") if old then old:Destroy() end end
local function settle(id) build({ Name = "Vizinha", Id = 1 }).Parent = lot lot:SetAttribute("Away", true) lot:SetAttribute("Owner", id) end
local function unsettle() lot:SetAttribute("Owner", nil) lot:SetAttribute("Away", nil) clear() end
local function rebuild(id) local new = build(nil) clear() new.Parent = lot lot:SetAttribute("Owner", id) end
local function shown() -- as peças da casa de verdade que esta tela desenha, sem as do salão lá no alto
	local n, all = 0, 0
	local built = lot:FindFirstChild("Built")
	for _, d in if built then built:GetDescendants() else {} do
		if d:IsA("BasePart") and d.Transparency < 0.9 and center:PointToObjectSpace(d.Position).Y < 100 then all += 1 n += if d.LocalTransparencyModifier < 1 then 1 else 0 end
	end
	return n, all
end
local function rig() for _, d in FX.Folder():GetChildren() do if d.Name == "BaseUpRig" then return d end end return nil end
-- o que se viu, quadro a quadro, depois de uma mudança
local function film(change, seconds)
	local row = { quadros = 0, copia = 0, juntas = 0, vazio = 0, alto = -999, baixo = 999, pecas = 0, primeira = -1, lento = 0 }
	puffs, thuds = 0, 0
	local wall, wallY = nil, 0
	change()
	task.wait()
	row.logo = shown()
	local t0 = os.clock()
	watch = function(dt)
		row.quadros += 1
		row.lento = math.max(row.lento, math.floor(dt * 1000))
		local one, seen = rig(), shown()
		if one then
			row.copia += 1
			local low, high, n = 999, -999, 0
			for _, p in one:GetChildren() do
				n += 1
				local y = center:PointToObjectSpace(p.Position).Y
				low, high = math.min(low, y), math.max(high, y)
			end
			row.pecas = math.max(row.pecas, n)
			if low > -100 then row.alto, row.baixo = math.max(row.alto, low), math.min(row.baixo, low) end
			if seen > 0 then row.juntas += 1 end
		elseif seen == 0 then
			row.vazio += 1
		end
		if seen > 0 and row.primeira < 0 then row.primeira = math.floor((os.clock() - t0) * 1000) end
	end
	task.wait(seconds)
	watch = nil
	row.nuvens, row.baques = puffs, thuds
	row.fim, row.todas = shown()
	row.sobra = rig() ~= nil
	for _, key in { "alto", "baixo" } do row[key] = math.floor(row[key] * 10) / 10 end
	return row
end
task.spawn(Near.Start)
Config.Neighbors.On = true -- desligados no jogo (dono, 28/12: "Tirar essas casas"): ligam só aqui
BaseUp.Start()
task.wait(0.5)
local ok, err = pcall(function()
	r.chega = film(function() settle(11) end, 2.4)
	do local t0 = os.clock() local stop = BaseUp.Guest(lot, false) r.custo = math.floor((os.clock() - t0) * 10000) / 10 stop() end -- a cópia de uma casa inteira, em ms
	r.refaz = film(function() local new = build({ Name = "Vizinha", Id = 1 }) clear() new.Parent = lot end, 1)
	r.sai = film(unsettle, 1.6)
	r.outra = film(function() settle(12) end, 2.4)
	r.cede = film(function() unsettle() rebuild(1) end, 1.6)
	r.compra = film(function() rebuild(1) end, 1)
	r.larga = film(function() lot:SetAttribute("Owner", nil) clear() end, 0.5)
	r.vaga = film(function() rebuild(1) end, 1)
	film(function() lot:SetAttribute("Owner", nil) clear() end, 0.5)
	settle(11)
	task.wait(2.4)
	r.troca = film(function() unsettle() settle(12) end, 2.6)
	player:SetAttribute("LowGfx", true)
	r.leve = film(unsettle, 1)
	r.leve2 = film(function() settle(11) end, 1)
	player:SetAttribute("LowGfx", nil)
	unsettle()
	task.wait(1)
	player:SetAttribute("LessMotion", true)
	r.parado = film(function() settle(11) end, 1)
	r.parado2 = film(unsettle, 1)
end)
r.erro = if ok then nil else tostring(err)
FX.Puff, FX.Sound = realPuff, realSound
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def build_script():
    shared, game, clients = casa.sources()
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa.MODELS) + " }",
        "local SIZES = {}",
        casa.stand_ins(), museum_check.HEAD, casa.STAGE, palco.ANTES, casa.PALCO, CASA,
    ])


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    print(f"info  script: {len(script.encode('utf-8'))} bytes de {game_check.SIZE_LIMIT}")
    result = game_check.run_one("da casa do vizinho na tela", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    return judge(result)


def judge(result):
    r = result.get("r") or {}
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def say(p):
        return ", ".join(f"{k} {p.get(k)}" for k in ("logo", "copia", "juntas", "vazio", "alto", "baixo", "primeira", "nuvens", "baques", "fim", "todas"))

    row(not r.get("erro"), f"o roteiro inteiro rodou {r.get('erro') or ''}")
    print(f"info  os sinais do lugar: {r.get('sinais')}; a cópia de uma casa inteira: {r.get('custo')} ms")
    zero = {k: 0 for k in ("logo", "copia", "juntas", "vazio", "alto", "baixo", "primeira", "nuvens", "baques", "fim", "todas")}

    def whole(p, least):  # de longe, o BaseNear apaga o miúdo da casa: o resto dela está todo lá
        return p["todas"] > least and 0.7 * p["todas"] < p["fim"] < p["todas"]

    def fell(key, title):
        p = {**zero, **(r.get(key) or {})}
        row(p["logo"] == 0 and p["copia"] > 20 and p["juntas"] == 0 and p["alto"] > 40 and abs(p["baixo"]) < 2 and 0 < p["primeira"] < 2000 and whole(p, 120)
            and p.get("sobra") is False and p["baques"] == 1, f"{title} ({say(p)})")

    def still(key, title, puffs=False):
        p = {**zero, **(r.get(key) or {})}
        row(p["logo"] == p["todas"] > 100 and p["copia"] == 0 and whole(p, 100) and (p["nuvens"] >= 10 if puffs else p["nuvens"] == 0), f"{title} ({say(p)})")

    fell("chega", "chegou: cai do céu, e a de verdade aparece quando ela assenta")
    row(not r.get("altos"), f"nenhuma nuvem lá no alto, no salão ({r.get('altos')})")
    still("refaz", "a mesma casa refeita com um modelo que chegou depois: troca sem cena")
    p = {**zero, **(r.get("sai") or {})}
    row(8 < p["copia"] < 100 and p["nuvens"] >= 10 and p["fim"] == 0 and p.get("sobra") is False, f"foi embora: treme e some na nuvem ({say(p)})")
    fell("outra", "a próxima, no mesmo terreno, cai do mesmo jeito")
    p = {**zero, **(r.get("cede") or {})}
    row(p["logo"] == 0 and p["copia"] > 8 and p["juntas"] == 0 and p["vazio"] <= 1 and 0 < p["primeira"] < 900 and p["nuvens"] >= 10 and whole(p, 100),
        f"a vaga foi cedida: a base de quem chegou aparece dentro da nuvem ({say(p)})")
    still("compra", "a compra de quem joga: a base nova aparece na hora")
    still("vaga", "quem joga e chega numa vaga também")
    fell("troca", "um vizinho deu o lugar a outro: um some e o outro cai")
    p = {**zero, **(r.get("leve") or {})}
    row(p["copia"] == 0 and p["nuvens"] >= 10 and p["fim"] == 0, f"gráficos leves: sai só com a nuvem ({say(p)})")
    still("leve2", "e chega só com a nuvem", True)
    still("parado", "menos movimento: só aparece")
    p = {**zero, **(r.get("parado2") or {})}
    row(p["copia"] == 0 and p["nuvens"] == 0 and p["fim"] == 0, f"e só some ({say(p)})")
    errors = [q["text"][:220] for q in result.get("logs") or [] if q["kind"] == "MessageError" or re.search(r"\[BaseUp|\[BaseNear|\[PanelKit", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
