#!/usr/bin/env python3
"""
Confere as animações das armas (WeaponFX, WeaponMoves, WeaponKits) num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/armas_check.py                # confere
    python3 avenida/tools/smoke/armas_check.py --dump r.json  # também grava os números medidos

Os módulos são os de avenida/src; os bonecos (R15 e R6) e as sete armas são os de verdade (WeaponBuilder, com os modelos 3D se o lugar os tiver).
Os avisos do servidor (Swing, Throw, Tracer, Hit_<arma>) são os do contrato do Combat, mandados daqui. O que só existe na tela de um jogador
(ele, o quadro de física e o de desenho, a câmera) entra como dublê. Não exercitado: como fica na tela, a animação de andar por baixo, o som, a
rede de verdade e um celular.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import anim_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Juice", "BodyAnim", "FX", "WeaponFX", "Alarm", "ZoneLight", "NightLights", "Opening", "Cutscenes", "EscapeFX")
WEAPONS = ("Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola")


def build_script():
    # o palco (bonecos, dublês, câmera, bent, fxCount) é o do anim_check
    stage = anim_check.BODY[:anim_check.BODY.index("local ok, err = xpcall(function()")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = {}",
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, screens_check.client_source(n)) for n in MODULES]),
        "local WEAPONS = { " + ", ".join(f'"{w}"' for w in WEAPONS) + " }",
        museum_check.HEAD, stage, BODY,
    ])


BODY = r"""
local WeaponBuilder = require(Shared.WeaponBuilder)
local WeaponMoves = require(Shared.WeaponMoves)
local WeaponFX = require(Client.WeaponFX)
FX.Weapon = WeaponFX.On -- como no ClientMain

local function build(id)
	local model = WeaponBuilder.Weapon(id)
	local tool = Instance.new("Tool")
	tool.Name, tool.RequiresHandle, tool.CanBeDropped = id, true, false
	tool:SetAttribute("WeaponId", id)
	for _, child in model:GetChildren() do child.Parent = tool end
	model:Destroy()
	return tool
end
local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
r.madeWeld = 0
-- põe a arma na mão; se este servidor não criar o encaixe (sem física), ele entra como dublê
local function equip(m, id)
	local tool = build(id)
	tool.Parent = m
	local hand = m:FindFirstChild("RightHand") or m:FindFirstChild("Right Arm")
	local weld = hand:FindFirstChild("RightGrip")
	if not weld then
		weld = Instance.new("Weld")
		weld.Name, weld.Part0, weld.Part1, weld.C0, weld.C1, weld.Parent = "RightGrip", hand, tool.Handle, if hand.Name == "RightHand" then GRIP else CFrame.new(0, -1, 0) * CFrame.Angles(-math.pi / 2, 0, 0), tool.Grip, hand
	else
		r.madeWeld += 1
	end
	return tool, weld
end
local function seen(tool)
	for _, d in tool:GetDescendants() do
		if d:IsA("BasePart") and d.LocalTransparencyModifier < 1 then return true end
	end
	return false
end
local function find(name)
	local f = Workspace:FindFirstChild(Config.FX.Folder)
	return if f then f:FindFirstChild(name) else nil
end
local function marks()
	local f, n, words = Workspace:FindFirstChild(Config.FX.Folder), 0, 0
	for _, d in if f then f:GetChildren() else {} do
		if d.Name == "WeaponMark" then
			if d.Mark.Enabled then n += 1 end
			if d.Word.Enabled then words += 1 end
		end
	end
	return n, words
end
local function trailOn(m)
	for _, d in m:GetDescendants() do if d:IsA("Trail") and d.Enabled then return true end end
	return false
end
local function turned(a, b) return math.deg(select(2, a:ToObjectSpace(b):ToAxisAngle())) end
local function shape(m) local out = {} for n, j in joints(m) do out[n] = j.Transform end return out end
local function apart(a, b) local sum = 0 for n, cf in a do if b[n] then sum += turned(cf, b[n]) end end return sum end

local ok, err = xpcall(function()
	look(CFrame.lookAt(HOME + Vector3.new(0, 8, 14), HOME + Vector3.new(0, 3, 0)))
	cop:PivotTo(me:GetPivot() * CFrame.new(0, 0, -5) * CFrame.Angles(0, math.pi, 0)) -- quem apanha, na frente
	BodyAnim.Start()
	WeaponFX.Start()
	WeaponFX.Watch(cop)
	task.wait(0.3)
	r.rigs = WeaponFX.Count()
	r.rest = bent(me)

	-- 1) cada arma: sacar, segurar, andar, bater duas vezes e acertar
	r.weapons = {}
	for _, id in WEAPONS do
		local row = {}
		r.weapons[id] = row
		local kit, def = WeaponMoves.Kits[id], Config.Weapons[id]
		local tool, weld
		if id ~= "Soco" then
			local t0 = os.clock()
			tool, weld = equip(me, id)
			row.model3D = tool:FindFirstChild("Model3D") ~= nil
			local base, top, turn, shownAt = weld.C0, 0, 0, nil
			while os.clock() - t0 < 0.9 do
				task.wait()
				top = math.max(top, bent(me))
				turn = math.max(turn, turned(base, weld.C0))
				if not shownAt and seen(tool) then shownAt = os.clock() - t0 end
			end
			row.draw, row.drawTurn, row.shown = top, turn, shownAt
			row.hold = bent(me)
			local still = shape(me)
			me.HumanoidRootPart.AssemblyLinearVelocity = Vector3.new(0, 0, -16)
			task.wait(0.5)
			row.run = apart(still, shape(me))
			me.HumanoidRootPart.AssemblyLinearVelocity = Vector3.zero
			task.wait(0.4)
			row.base = base
		end
		row.strikes = {}
		for turn = 1, 2 do
			local hit = {}
			row.strikes[turn] = hit
			local before = shape(me)
			local t0 = os.clock()
			hit.ran = WeaponFX.Strike(me, id)
			local target = cop.HumanoidRootPart.Position
			if def.Kind == "Ranged" then
				FX.Play(if id == "Chinelo" then "Throw" else "Tracer", me.Head.Position, { to = target, weapon = id, by = me })
			end
			FX.Play("Hit_" .. id, target, { by = me, on = cop })
			hit.early = marks()
			hit.top, hit.hurt, hit.legs = 0, 0, 0
			while os.clock() - t0 < 1.25 do
				task.wait()
				local now = os.clock() - t0
				hit.top = math.max(hit.top, apart(before, shape(me)))
				local n, words = marks()
				if n > 0 and not hit.mark then hit.mark, hit.words = now, words end
				local hurt = bent(cop)
				if hurt > 15 and not hit.hurtAt then hit.hurtAt = now end
				hit.hurt = math.max(hit.hurt, hurt)
				if trailOn(me) then hit.trail = (hit.trail or 0) + 1 end
				local hip = joints(me).LeftHip
				hit.legs = math.max(hit.legs, turned(CFrame.identity, hip.Transform))
				if tool and not seen(tool) then hit.away = (hit.away or 0) + 1 end
				for _, name in { "FlyingSlipper", "Pebble", "WeaponRay", "WeaponWave" } do if find(name) then hit[name] = true end end
				local band = tool and tool.Handle:FindFirstChild("Band")
				if band and band.Enabled then hit.band = (hit.band or 0) + 1 end
			end
			hit.marksLeft = marks()
			hit.hurtBack = bent(cop)
			hit.back = seen(tool or me)
		end
		if id == "Soco" then
			row.hold = bent(me) -- a guarda fica um pouco
			task.wait(2)
			row.guardGone = bent(me)
		else
			if id == "Pistola" then
				local blow = 0
				local t0 = os.clock()
				while os.clock() - t0 < 1.6 do blow = math.max(blow, turned(row.base, weld.C0)) task.wait() end
				row.blow = blow
			end
			local kept = weld.C0
			tool.Parent = nil
			row.weldBack = turned(row.base, weld.C0)
			task.wait(1)
			row.after = bent(me)
			tool:Destroy()
		end
		row.base = nil
	end

	-- 2) clicar no meio do sacar: corta o gesto na hora e a arma aparece
	do
		local tool = equip(me, "PeDeCabra")
		task.wait()
		r.cutRan = WeaponFX.Strike(me, "PeDeCabra")
		task.wait() task.wait()
		r.cutSeen = seen(tool)
		task.wait(1)
		-- 3) uma cena é dona dos braços: a arma some e volta
		local release = BodyAnim.Reserve(me, { "RightShoulder", "RightElbow", "RightWrist" })
		task.wait(0.1)
		r.takenHidden = not seen(tool)
		for _, name in { "RightShoulder", "RightElbow", "RightWrist" } do joints(me)[name].Transform = CFrame.identity end -- quem reservou devolve (aqui não há o Animator do Roblox)
		release()
		task.wait(0.1)
		r.takenBack = seen(tool)
		-- 4) nocaute no meio do golpe: tudo para, o acerto que faltava aparece, e depois a pose volta
		WeaponFX.Strike(me, "PeDeCabra")
		FX.Play("Hit_PeDeCabra", cop.HumanoidRootPart.Position, { by = me, on = cop })
		me:SetAttribute("Knocked", true)
		task.wait(0.15)
		r.knockMark = marks()
		r.knockStrike = WeaponFX.Strike(me, "PeDeCabra") == false
		me:SetAttribute("Knocked", nil)
		task.wait(1)
		r.knockBack = bent(me) > 25
		-- 5) malote na mão: guardar a arma não faz o gesto de soco
		me:SetAttribute("Carrying", 500)
		tool.Parent = nil
		task.wait(1)
		r.carryOnly = bent(me)
		me:SetAttribute("Carrying", 0)
		tool:Destroy()
		task.wait(0.8)
	end

	-- 6) o golpe de outro jogador (Swing), num R6, e o aviso atrasado ou sem golpe
	do
		local tool = equip(other, "TacoMadeira")
		task.wait(0.8)
		FX.Play("Swing", other, { weapon = "TacoMadeira" })
		local top = 0
		for _ = 1, 20 do task.wait() top = math.max(top, bent(other)) end
		r.r6 = top
		task.wait(1)
		FX.Play("Hit_Chinelo", HOME + Vector3.new(0, 3, -9), { by = other, on = tool }) -- sem golpe na tela: aparece já
		r.lateMark = marks()
		task.wait(0.8)
		r.ownSwing = WeaponFX.On("Swing", me, { weapon = "Soco" }) == false
		r.guardHit = WeaponFX.On("Hit_Guard", HOME, nil) == false and WeaponFX.On("Hit_Soco", HOME, nil) == false and WeaponFX.On("Hit_Nada", HOME, { by = me }) == false and WeaponFX.On("Dizzy", me, {}) == false
		tool:Destroy()
		task.wait(1)
		r.r6Back = bent(other)
	end

	-- 7) menos movimento e gráficos baixos
	do
		attributes:SetAttribute("LessMotion", true)
		local tool = equip(me, "TacoAluminio")
		task.wait(0.9)
		local a = shape(me)
		task.wait(0.4)
		r.calmHold = apart(a, shape(me))
		local spins = 0
		for _ = 1, 2 do
			local t0 = os.clock()
			WeaponFX.Strike(me, "TacoAluminio")
			while os.clock() - t0 < 1 do
				spins = math.max(spins, turned(CFrame.identity, (joints(me).Root).Transform))
				task.wait()
			end
		end
		r.calmSpin = spins
		attributes:SetAttribute("LessMotion", nil)
		attributes:SetAttribute("LowGfx", true)
		task.wait(1)
		local lit, dust = 0, 0
		WeaponFX.Strike(me, "TacoAluminio")
		FX.Play("Hit_TacoAluminio", cop.HumanoidRootPart.Position, { by = me, on = cop })
		local got = 0
		for _ = 1, 50 do
			task.wait()
			if trailOn(me) then lit += 1 end
			if find("WeaponWave") then dust += 1 end
			got = math.max(got, (marks()))
		end
		r.lowTrail, r.lowWave, r.lowMark, r.lowParticles = lit, dust, got, particles()
		attributes:SetAttribute("LowGfx", nil)
		tool:Destroy()
		task.wait(1.2)
	end

	-- 8) o custo: dez bonecos com arma, todos batendo
	do
		local crowd = {}
		for i = 1, 10 do
			local m = rig("R15", HOME + Vector3.new(i * 5 - 25, 0, -26))
			WeaponFX.Watch(m)
			equip(m, WEAPONS[i % 6 + 2])
			crowd[i] = m
		end
		task.wait(1)
		local function cost(frames)
			local sum = 0
			for _ = 1, frames do
				task.wait()
				local t0 = os.clock()
				WeaponFX.Step()
				sum += os.clock() - t0
			end
			return sum / frames * 1000
		end
		r.costHold = cost(30)
		for i, m in crowd do WeaponFX.Strike(m, WEAPONS[i % 6 + 2]) FX.Play("Hit_" .. WEAPONS[i % 6 + 2], m.Head.Position, { by = m, on = m }) end
		r.costStrike = cost(30)
		for _, m in crowd do m:Destroy() end
		task.wait(1.5)
	end

	-- 9) aviso torto não quebra, e no fim nada fica ligado nem no ar
	for _, name in { "Swing", "Throw", "Tracer", "Hit_Soco", "Hit_Chinelo", "Hit_Pistola", "Nada" } do
		for _, extra in { false, 7, {}, { by = me }, { by = 3, weapon = "Soco" }, { by = me, weapon = "Nada", to = HOME }, { by = me, weapon = "Chinelo", to = 1 } } do
			pcall(FX.Play, name, HOME, extra)
			pcall(FX.Play, name, me, extra)
			pcall(FX.Play, name, nil, extra)
		end
	end
	task.wait(9) -- a peça invisível de cada som fica 8 s (FX.Sound)
	r.rigsEnd, r.jobs, r.loop = WeaponFX.Count()
	r.marksEnd = marks()
	r.pool = fxCount("WeaponMark")
	r.leftFlying = fxCount("FlyingSlipper") + fxCount("Pebble") + fxCount("WeaponRay") + fxCount("WeaponWave")
	r.left = fxCount() - r.pool
	r.finalBent = bent(me) + bent(other) + bent(cop)
	r.connectionsEnd = pre:Count()
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
pump:Disconnect()
if oldCamera then Workspace.CurrentCamera = oldCamera end
playerGui:Destroy() stage:Destroy() Client:Destroy()
return HttpService:JSONEncode(out)
"""


def moves():
    """O Hit e a duração de cada golpe, lidos do WeaponKits."""
    text = game_check.read(os.path.join(game_check.SHARED, "WeaponKits.luau"))
    found = {}
    for name, body in re.findall(r"^Moves\.(\w+) = \{(.*?)^\}", text, re.S | re.M):
        head = body.split("Keys", 1)[0]
        hit, length = re.search(r"\bHit = ([\d.]+)", head), re.search(r"\bLength = ([\d.]+)", head)
        if hit and length:
            found[name] = (float(hit.group(1)), float(length.group(1)))
    found.setdefault("PistolaA", (0.05, 0.36))
    found.setdefault("PistolaB", (0.05, 0.36))
    return found


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + "armas: " + text)

    r = result["r"]
    get = r.get

    def num(key, default=-1.0, of=None):
        v = (r if of is None else of).get(key)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default

    hits = moves()
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    lines.append(f"       (o encaixe da mão veio do Roblox em {get('madeWeld')} vezes; onde não veio, entrou o dublê)")
    for weapon in WEAPONS:
        w = (get("weapons") or {}).get(weapon) or {}
        if weapon != "Soco":
            row(num("draw", of=w) > 30 and 0 <= num("shown", 9, w) < 0.2 and (num("drawTurn", of=w) > 20 or weapon in ("Estilingue", "TacoAluminio")),
                f"{weapon}: saca com gesto ({num('draw', of=w):.0f} graus de corpo), a arma gira na mão ({num('drawTurn', of=w):.0f}) e aparece em {num('shown', of=w):.2f} s"
                + ("" if w.get("model3D") else " [sem o modelo 3D neste lugar]"))
            row(num("hold", of=w) > 20 and num("run", of=w) > 15, f"{weapon}: pose de segurar ({num('hold', of=w):.0f}) e outra andando (muda {num('run', of=w):.0f})")
            row(0 <= num("weldBack", 9, w) < 0.1 and 0 <= num("after", 99, w) < 3, f"{weapon}: guardou, a mão e o corpo voltam ({num('weldBack', of=w):.2f}, {num('after', of=w):.2f})")
        else:
            row(num("hold", of=w) > 15 and 0 <= num("guardGone", 99, w) < 3, f"Soco: a guarda fica um pouco e some ({num('hold', of=w):.0f}, {num('guardGone', of=w):.2f})")
        for i, one in enumerate(w.get("strikes") or [{}, {}]):
            name = weapon + "AB"[i]
            hit = hits.get(name, (0, 0))[0]
            mark = num("mark", 9, one)
            fly = {"Chinelo": 0.35, "Estilingue": 0.2}.get(weapon, 0.05)
            late = fly
            row(one.get("ran") is True and num("top", of=one) > 45 and one.get("early") == 0 and hit - 0.02 <= mark <= hit + late + 0.1 and num("words", of=one) >= 1,
                f"{name}: bate ({num('top', of=one):.0f}) e o acerto só aparece quando chega ({mark:.2f} s; a pancada é em {hit:.2f})")
            row(num("hurt", of=one) > 25 and mark - 0.02 <= num("hurtAt", 9, one) <= mark + 0.12 and 0 <= num("hurtBack", 99, one) < 3 and one.get("marksLeft") == 0,
                f"{name}: quem apanhou reage junto ({num('hurt', of=one):.0f}) e volta; o adesivo some")
            if weapon in ("Soco", "TacoMadeira", "PeDeCabra", "TacoAluminio"):
                row(3 <= num("trail", 0, one) <= 32 and num("legs", of=one) > 3, f"{name}: rastro em {num('trail', 0, one):.0f} quadros e as pernas ajudam parado")
            if weapon == "Chinelo":
                row(one.get("FlyingSlipper") is True and num("away", 0, one) > 3 and one.get("back") is True, f"{name}: o chinelo voa ({num('away', 0, one):.0f} quadros fora da mão) e volta")
            if weapon == "Estilingue":
                row(one.get("Pebble") is True and num("band", 0, one) > 3, f"{name}: a borracha estica ({num('band', 0, one):.0f} quadros) e a pedrinha sai")
            if weapon == "Pistola":
                row(one.get("WeaponRay") is True, f"{name}: o raio sai do cano")
            if weapon == "TacoAluminio":
                row(one.get("WeaponWave") is True, f"{name}: a onda no chão")
    row(num("blow", of=(get("weapons") or {}).get("Pistola") or {}) > 60, "Pistola: depois do tiroteio sopra o cano e gira no dedo")
    row(get("cutRan") is True and get("cutSeen") is True, "bater no meio do sacar corta o gesto na hora, com a arma na mão")
    row(get("takenHidden") is True and get("takenBack") is True, "uma cena que usa os braços guarda a arma e devolve")
    row(num("knockMark") >= 1 and get("knockStrike") is True and get("knockBack") is True, "nocaute no meio: o acerto não se perde, não bate caído, e a pose volta")
    row(num("carryOnly") > 25, "com o malote, guardar a arma deixa só a pose do malote")
    row(num("r6") > 20 and 0 <= num("r6Back", 99) < 3, f"R6: o golpe dos outros também ({num('r6'):.0f}) e volta")
    row(num("lateMark") >= 1 and get("ownSwing") is True and get("guardHit") is True, "aviso sem golpe na tela aparece na hora; o meu Swing, a pancada do segurança e o resto ficam com o FX")
    row(0 <= num("calmHold", 99) < 1 and 0 <= num("calmSpin", 999) < 60, f"menos movimento: pose parada ({num('calmHold'):.2f}) e sem pião ({num('calmSpin'):.0f} graus)")
    row(get("lowTrail") == 0 and get("lowWave") == 0 and get("lowParticles") == 0 and num("lowMark") >= 1, "gráficos baixos: sem rastro, onda nem partícula; o adesivo fica")
    row(0 <= num("costHold", 99) < 2.5 and 0 <= num("costStrike", 99) < 4, f"dez bonecos com arma: {num('costHold'):.2f} ms por quadro segurando, {num('costStrike'):.2f} ms com todos batendo")
    row(get("jobs") == 0 and get("loop") is False and get("connectionsEnd") == 0 and get("marksEnd") == 0 and get("leftFlying") == 0 and num("left", 99) == 0 and num("pool", 99) <= 28 and 0 <= num("finalBent") < 1,
        f"no fim nada fica no ar nem ligado ({get('jobs')}, {get('loop')}, {get('left')}; {get('pool')} adesivos guardados; juntas {num('finalBent'):.2f})")
    noise = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(FX|WeaponFX|BodyAnim|ClientMain)", q["text"])]
    row(not noise, f"o Output fica sem erro nem aviso {[q['text'][:300] for q in noise[:4]]}")
    return lines, bad


def run(dump=None):
    result = game_check.run_one("das armas", build_script(), "180s")
    if result is None:
        return ["FALHOU armas: a corrida não completou"], 1
    if dump:
        with open(dump, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    return check(result)


def main():
    if "--script" in sys.argv:
        print(build_script())
        return 0
    lines, bad = run(sys.argv[sys.argv.index("--dump") + 1] if "--dump" in sys.argv else None)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok')) } ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
