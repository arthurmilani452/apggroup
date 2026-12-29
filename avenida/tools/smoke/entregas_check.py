#!/usr/bin/env python3
"""
Confere a ENTREGA PREMIADA (Shared/HaulBook, HaulRules, Game/Haul) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/entregas_check.py            # sai com 1 se algo falhar
    python3 avenida/tools/smoke/entregas_check.py --script   # só escreve o script

Os sistemas de verdade (Data não: o Carry, o Haul, o Economy, o Bonus, as Plots): o fogo que sobe a cada entrega e descansa depois de cinco sacos, a prisão que o apaga, o
dobro do primeiro roubo do dia, as marcas da vida com o prêmio no save, quem já jogava, e o que nunca entra na conta (a casa do vizinho, o Banco). Os jogadores são tabelas:
nenhum DataStore é tocado. Não exercitado: a tela (haul_tela_spec, malote_check), a Analytics de verdade e um celular.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Haul")

SERVER = r"""
	machines() scenes()
	local Book, Rules, Missions = require(Shared.HaulBook), require(Shared.HaulRules), require(Shared.MissionRules)
	local Haul = Registry.Haul
	local sent, logged = {}, {}
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end, OnEvent = function() end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who = who.Name, kind = kind, data = data }) end }
	Registry.Remotes.Alarm = { FireClient = function() end }
	local played = 5000
	Registry.Data.PlayTimeNow = function() return played end
	Registry.Analytics = setmetatable({ Log = function(_, event, value) table.insert(logged, event .. " " .. tostring(value)) end }, { __index = function() return function() end end })
	local today = Missions.Day(Config.Missions, os.time())
	local function join(name, over)
		local p = fake(name, over)
		p.UserId = 9e9 + #people
		p.profile.CanSave, p.profile.Final = true, false
		p.CharacterAdded = noop
		Economy.OnLoaded(p)
		Plots.Assign(p)
		Haul.OnLoaded(p)
		return p
	end
	local function home(p) pivot(p, baseOf(Plots.IndexOf(p)) * CFrame.new(0, 0.1 + standing(p), 20)) end
	local function last(who) for k = #sent, 1, -1 do if sent[k].who == who.Name and sent[k].kind == "Delivered" then return sent[k].data end end return {} end
	local function look(p) return { p.Character:GetAttribute("Hot") or 0, p.Character:GetAttribute("Twice") == true } end
	local function shop(value) return { Kind = "shop", ShopId = "Pastelaria", Amount = value or 1000 } end
	-- pega em casa e o laço de verdade do Carry entrega. Devolve o que o cartão recebe, o que entrou na carteira e o que o personagem mostrava
	local function deliver(p, m)
		home(p)
		local wallet = p.profile.Data.Wallet
		if not Carry.Give(p, m) then return {}, 0, { "não pegou" } end
		local seen = look(p)
		waitFor(function() return not Carry.IsCarrying(p) end, 3)
		return last(p), p.profile.Data.Wallet - wallet, seen
	end
	local function row(p, m)
		local d, wallet, seen = deliver(p, m)
		local run = d.run
		return { seen[1], seen[2], d.amount, wallet, run and run.Hot and run.Hot.Percent or 0, run and run.Hot and run.Hot.Extra or 0, run and run.Twice or 0, run and run.Hot and run.Hot.Rest or false }
	end

	-- 1) quem começa hoje: nada em dobro no primeiro dia; o fogo sobe um degrau por entrega, cinco sacos, e descansa
	local ana = join("Ana", { Tutorial = 6, House = 1, Farm = 1, Wallet = 0, Tomorrow = { Days = 1, Last = today } })
	r.first = {}
	for i = 1, 8 do r.first[i] = row(ana, shop()) end
	r.log = logged
	played += Book.Hot.Refill -- uma hora de jogo depois: acende de novo, e a sequência continuava
	r.again = row(ana, shop())
	-- a polícia leva: apaga
	home(ana)
	Carry.Give(ana, shop())
	r.lost = { look(ana)[1] }
	Carry.Drop(ana, "police")
	r.lost[2] = look(ana)[1]
	r.cold = row(ana, shop())
	-- a casa do vizinho e o Banco: nem fogo, nem dobro, e não mexem na sequência
	r.out = { row(ana, { Kind = "invasion", Amount = 1000, Level = 1, VictimId = 1 }), row(ana, { Kind = "shop", ShopId = "Cofrao", Amount = 1000 }) }
	r.after = row(ana, shop())

	-- 2) as marcas: a 5ª e a 10ª já saíram ali em cima (doze de loja e as outras duas), e o prêmio está no save
	r.marks = {}
	for _, one in sent do
		if one.who == "Ana" and one.kind == "Delivered" and one.data.mark and one.data.mark.Won then
			local w = one.data.mark
			table.insert(r.marks, { w.Number, w.Won.kind, w.Won.amount, w.Won.id or "", w.At, w.Left })
		end
	end
	local data = ana.profile.Data
	r.save = { data.Stats.Delivered, data.Haul.Mark, data.Decoders and data.Decoders.Raro or 0, data.Haul.Twice }

	-- 3) segundo dia: o primeiro em dobro, uma vez só, e não na casa do vizinho; junto com o fogo, soma
	local bia = join("Bia", { Tutorial = 6, House = 1, Farm = 1, Wallet = 0, Tomorrow = { Days = 1, Last = today - 1 } })
	r.offer = Haul.State(bia)
	r.twice = { row(bia, { Kind = "invasion", Amount = 1000, Level = 1, VictimId = 1 }), row(bia, shop()), row(bia, shop()) }
	r.closed = Haul.State(bia)
	-- perdeu o saco do dobro: o dobro fica para o próximo
	local edu = join("Edu", { Tutorial = 6, House = 1, Farm = 1, Wallet = 0, Tomorrow = { Days = 3, Last = today } })
	home(edu)
	Carry.Give(edu, shop())
	r.kept = { look(edu)[2] }
	Carry.Drop(edu, "police")
	r.kept[2] = look(edu)[2]
	r.kept[3] = row(edu, shop())

	-- 4) quem já jogava: 137 entregas. Nada de prêmio atrasado; a de número 150 é a próxima. E a que alcança uma arma rara
	local stats = table.clone(defaultData().Stats)
	stats.Delivered = 137
	local caio = join("Caio", { Tutorial = 6, House = 1, Farm = 1, Wallet = 0, Stats = stats, Tomorrow = { Days = 5, Last = today } })
	r.old = { caio.profile.Data.Haul.Mark, caio.profile.Data.Parts or 0 }
	row(caio, shop())
	local m = last(caio).mark or {}
	r.old[3], r.old[4], r.old[5], r.old[6] = m.At, m.Left, m.Won == nil, caio.profile.Data.Parts or 0
	caio.profile.Data.Stats.Delivered, caio.profile.Data.Haul.Mark = 199, 150
	row(caio, shop())
	local got = last(caio)
	local own = 0
	for _ in ((caio.profile.Data.Arms or {}).Own or {}) do own += 1 end
	r.arm = { got.mark and got.mark.Won and got.mark.Won.kind, own, got.arm and got.arm.Won, got.arm and got.arm.Id, got.mark and got.mark.Won and got.mark.Won.id }

	-- 5) um erro no Haul não para a entrega; sem ele, tudo como antes
	local kept = Registry.Haul
	bia.profile.Data.Stats.Delivered = "torto"
	r.wrong = pcall(function() return Haul.State(bia), Haul.Delivered(bia) end)
	bia.profile.Data.Stats.Delivered = 3
	Registry.Haul = nil
	r.off = row(bia, shop())
	Registry.Haul = kept
	r.steps, r.fuel, r.worth = Book.Hot.Steps, Book.Hot.Fuel, 1000
"""


def build():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


def check(result):
    bad = [0, 0]

    def row(ok, text):
        bad[0 if ok else 1] += 1
        print(("ok     " if ok else "FALHOU ") + text)

    g = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not g("err"), f"a conferência roda até o fim {g('err') or ''}")
    first = g("first") or []
    row(len(first) == 8 and [f[0] for f in first] == [0, 1, 2, 3, 4, 5, 0, 0], f"o fogo de cada saco: sobe um degrau por entrega e, depois de cinco, descansa ({[f[0] for f in first]})")
    row(len(first) == 8 and [f[4] for f in first] == [0, 10, 20, 30, 40, 50, 0, 0], f"em %: {[f[4] for f in first]}")
    row(len(first) == 8 and not any(f[1] for f in first), "no primeiro dia da vida nada vem em dobro")
    base = first[0][2] if first else 0
    row(base > 0 and all(f[2] == base + f[5] and f[2] == f[3] and f[5] == round(base * f[4] / 100) for f in first), f"o cartão diz o que entrou na carteira, sobre {base} ({[f[2] for f in first]})")
    row(len(first) == 8 and [f[7] for f in first] == [False] * 5 + [True, False, False], "o quinto saco avisa que o fogo vai descansar")
    row((g("again") or [0])[0] == 5, f"uma hora de jogo depois ele acende de novo, na mesma sequência ({g('again')})")
    row(g("lost") == [5, 0] and (g("cold") or [9])[0] == 0, f"a polícia levou: apaga, e o próximo começa do zero ({g('lost')}, {g('cold')})")
    out = g("out") or []
    row(len(out) == 2 and all(o[0] == 0 and not o[1] and o[5] == 0 and o[6] == 0 for o in out) and (g("after") or [0])[0] == 1, f"a casa do vizinho e o Banco ficam de fora, e não gastam nem quebram a sequência ({out}, {g('after')})")
    marks = g("marks") or []
    row(marks[:2] == [[5, "Parts", 10, "", 10, 5], [10, "Decoder", 1, "Raro", 25, 15]] and len(marks) == 2, f"a 5ª e a 10ª entrega deram o prêmio, uma vez ({marks})")
    save = g("save") or [0, 0, 0, 1]
    row(save[1] == 10 and save[2] == 1 and save[3] == 0, f"e está no save ({save})")
    twice = g("twice") or []
    row((g("offer") or {}).get("Double") is True and (g("closed") or {}).get("Double") is False, "a tela sabe antes que o próximo vem em dobro, e depois que já saiu")
    row(len(twice) == 3 and not twice[0][1] and twice[1][1] and twice[1][6] == twice[1][2] / 2 and not twice[2][1] and twice[2][6] == 0, f"o dobro sai no primeiro roubo de loja do dia, uma vez ({twice})")
    kept = g("kept") or [0, 0, [0] * 7]
    row(kept[:2] == [True, False] and kept[2][1] and kept[2][6] > 0, f"perdeu o saco: o dobro fica para o próximo ({kept})")
    old = g("old") or []
    row(old[:1] == [100] and old[2:5] == [150, 12, True] and old[1] == old[5], f"quem já jogava: nada atrasado, a próxima é a de número 150 ({old})")
    arm = g("arm") or [None] * 5
    row(arm[0] == "Arm" and arm[1] == 1 and arm[2] is True and arm[3] == arm[4], f"a 200ª dá uma arma rara, com a cena dela ({arm})")
    row(g("wrong") is True, "um save torto não quebra nada")
    off = g("off") or [9] * 8
    row(off[0] == 0 and off[2] == off[3] and off[2] > 0, f"sem o sistema, a entrega é a de antes ({off})")
    row(any(e.startswith("mao_quente") for e in g("log") or []) and any(e.startswith("entrega_marcada") for e in g("log") or []), f"os registros ({g('log')})")
    return bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das entregas", script, "120s")
    good, wrong = check(result) if result else (0, 1)
    print(f"\n{good} ok, {wrong} falharam")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
