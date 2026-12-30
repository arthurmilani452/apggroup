#!/usr/bin/env python3
"""
Confere as animações das armas (WeaponFX, KnockFX, HitPieces, HitShow, WeaponMoves) num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/armas_check.py                # confere
    python3 avenida/tools/smoke/armas_check.py --dump r.json  # também grava os números medidos
    python3 avenida/tools/smoke/armas_check.py --parte=tela   # só uma das duas: tela (os gestos e os efeitos) ou servidor (o Combat)

São duas corridas. A do servidor liga o Combat de verdade com jogadores de mentira (o save é uma tabela, nenhum DataStore é tocado): conta as pancadas de
cada arma nos degraus 1, 3 e 8 até derrubar uma pessoa e um policial, no tempo de verdade de cada arma, e confere a rede, o leque da espuma, o estouro do
maço e a ferramenta que troca de cara quando sobe de degrau.

Os módulos são os de avenida/src; os bonecos (R15 e R6) e as dez armas, nos oito minérios, são os de verdade (WeaponBuilder, com os modelos 3D se o lugar os tiver).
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

MODULES = screens_check.with_needs(("WeaponFX", "EscapeFX", "Cutscenes", "ArmPhoto"))
WEAPONS = ("Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana")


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
local HitPieces = require(Client.HitPieces)
local KnockFX = require(Client.KnockFX)
FX.Weapon = WeaponFX.On -- como no ClientMain

local Formulas = require(Shared.Formulas)
local ShopView = require(Shared.ShopView)
local ArmPhoto = require(Client.ArmPhoto)
local FLYERS = { LancaRede = "RedeVoando", EscopetaEspuma = "BolaEspuma", BazucaGrana = "MacoGrana" }

local function build(id, star)
	star = star or (table.find(WEAPONS, id) - 1) % Formulas.Stars() + 1 -- cada arma num minério, para passar por todos
	local model = WeaponBuilder.Weapon(id, nil, star)
	local tool = Instance.new("Tool")
	tool.Name, tool.RequiresHandle, tool.CanBeDropped = id, true, false
	tool:SetAttribute("WeaponId", id)
	tool:SetAttribute("Star", star)
	for _, child in model:GetChildren() do child.Parent = tool end
	model:Destroy()
	return tool
end
local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
r.madeWeld = 0
-- põe a arma na mão; se este servidor não criar o encaixe (sem física), ele entra como dublê
local function equip(m, id, star)
	local tool = build(id, star)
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
-- a peça está na tela? Os modelos do Blender têm o nome puro; as versões de reserva, "Hit" na frente
local function piece(name) return find("Hit" .. name) or find(name) end
local function star() return piece("EstrelaPancada") or piece("RaioChoque") end
local MOONS = { Soco = "LuaSoco", Chinelo = "LuaChinelo", TacoMadeira = "LuaTaco", PeDeCabra = "LuaPeDeCabra", TacoAluminio = "LuaAluminio" }
-- nenhum texto nosso flutuando no golpe
local function texts()
	local f, n = Workspace:FindFirstChild(Config.FX.Folder), 0
	for _, d in if f then f:GetDescendants() else {} do
		if d:IsA("TextLabel") or d:IsA("BillboardGui") then n += 1 end
	end
	return n
end
local function longest(tool)
	local m = tool and tool:FindFirstChild("Model3D")
	local best = 0
	for _, d in if m then m:GetDescendants() else {} do if d:IsA("MeshPart") then best = math.max(best, d.Size.X, d.Size.Y, d.Size.Z) end end
	return best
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
	-- o quepe da farda, preso na cabeça como o GuardLook prende
	local cap, capWeld, capUp = Instance.new("Part"), Instance.new("WeldConstraint"), nil
	cap.Name, cap.Size, cap.CanCollide, cap.Massless, cap.CFrame, cap.Parent = "Quepe", Vector3.new(1.3, 0.35, 1.3), false, true, cop.Head.CFrame * CFrame.new(0, 0.7, 0), cop
	capWeld.Name, capWeld.Part0, capWeld.Part1, capWeld.Parent = "UniformWeld", cop.Head, cap, cap
	r.capTop, r.capLow, r.capUp, r.capFlights = 0, 9, 1, 0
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
			row.part = Formulas.StarWait(tool:GetAttribute("Star")) -- o gesto dos degraus de minério é mais ligeiro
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
		local long = longest(tool)
		for turn = 1, 3 do
			local hit = {}
			row.strikes[turn] = hit
			local before = shape(me)
			local t0 = os.clock()
			hit.ran = WeaponFX.Strike(me, id)
			hit.ms = (os.clock() - t0) * 1000
			local target = cop.HumanoidRootPart.Position
			if def.Kind == "Ranged" then
				FX.Play(if id == "Chinelo" then "Throw" else "Tracer", me.Head.Position, { to = target, weapon = id, by = me })
			end
			FX.Play("Hit_" .. id, target, { by = me, on = cop })
			hit.early = star() ~= nil
			hit.top, hit.hurt, hit.legs, hit.most, hit.texts, hit.long = 0, 0, 0, 0, 0, 1
			while os.clock() - t0 < 1.25 do
				task.wait()
				local now = os.clock() - t0
				hit.top = math.max(hit.top, apart(before, shape(me)))
				if star() and not hit.mark then hit.mark = now end
				if hit.mark and star() then hit.gone = now end
				hit.most = math.max(hit.most, HitPieces.Count())
				hit.texts = math.max(hit.texts, texts())
				if long > 0 then hit.long = math.max(hit.long, longest(tool) / long) end
				local hurt = bent(cop)
				if hurt > 15 and not hit.hurtAt then hit.hurtAt = now end
				hit.hurt = math.max(hit.hurt, hurt)
				if MOONS[id] and piece(MOONS[id]) then hit.trail = (hit.trail or 0) + 1 end
				local hip = joints(me).LeftHip
				hit.legs = math.max(hit.legs, turned(CFrame.identity, hip.Transform))
				if tool and not seen(tool) then hit.away = (hit.away or 0) + 1 end
				for _, name in { "FlyingSlipper", "Pebble", "WeaponRay" } do if find(name) then hit[name] = true end end
				if FLYERS[id] and piece(FLYERS[id]) then hit.fly = (hit.fly or 0) + 1 end
				local band = tool and tool.Handle:FindFirstChild("Band")
				if band and band.Enabled then hit.band = (hit.band or 0) + 1 end
				local flyer = find("Quepe")
				if flyer then
					local over = flyer.Position.Y - cop.Head.Position.Y
					r.capTop, r.capLow, capUp = math.max(r.capTop, over), math.min(r.capLow, over), flyer.CFrame.UpVector.Y
				elseif capUp then
					r.capUp, r.capFlights, r.capBack, capUp = math.min(r.capUp, capUp), r.capFlights + 1, cap.LocalTransparencyModifier == 0, nil
				end
			end
			hit.left = HitPieces.Count()
			hit.longBack = if long > 0 then longest(tool) / long else 1
			hit.hurtBack = bent(cop)
			hit.back = seen(tool or me)
		end
		-- o golpe que derruba: o servidor já marcou Knocked antes de avisar
		local function fall()
			local ko = { most = 0, count = 0, bent = 0, low = 99, moved = 0, texts = 0, left = -1 }
			row.ko = ko
			local root = cop.HumanoidRootPart
			local was, stands = root.CFrame, cop.Head.Position.Y
			root.Anchored = true
			WeaponFX.Strike(me, id)
			cop:SetAttribute("Knocked", true)
			if def.Kind == "Ranged" then
				FX.Play(if id == "Chinelo" then "Throw" else "Tracer", me.Head.Position, { to = root.Position, weapon = id, by = me })
			end
			FX.Play("Hit_" .. id, root.Position, { by = me, on = cop })
			local t0 = os.clock()
			while os.clock() - t0 < WeaponMoves.Moves[kit.KO].Length + 0.8 do
				task.wait()
				ko.count = math.max(ko.count, KnockFX.Count())
				if KnockFX.Count() > 0 then ko.time = os.clock() - t0 end
				ko.bent = math.max(ko.bent, bent(cop))
				ko.most = math.max(ko.most, HitPieces.Count())
				ko.moved = math.max(ko.moved, (root.Position - was.Position).Magnitude)
				ko.low = math.min(ko.low, cop.Head.Position.Y - stands)
				ko.texts = math.max(ko.texts, texts())
			end
			ko.after, ko.running, ko.left = bent(cop), KnockFX.Count(), HitPieces.Count()
			cop:SetAttribute("Knocked", nil)
			root.Anchored = false
			root.CFrame = was
			task.wait(0.2)
		end
		if id == "Soco" then
			row.hold = bent(me) -- a guarda fica um pouco
			task.wait(2)
			row.guardGone = bent(me)
			fall()
		else
			if id == "Pistola" then
				local blow = 0
				local t0 = os.clock()
				while os.clock() - t0 < 1.6 do blow = math.max(blow, turned(row.base, weld.C0)) task.wait() end
				row.blow = blow
			end
			fall()
			local kept = weld.C0
			tool.Parent = nil
			row.weldBack = turned(row.base, weld.C0)
			task.wait(1)
			row.after = bent(me)
			tool:Destroy()
		end
		row.base = nil
	end

	-- os oitenta degraus: cada arma em cada minério monta, com a mira e as peças soldadas, e a foto dela na tela também
	do
		r.steps, r.stepBad, r.stepParts, r.stepPhotos = 0, {}, 0, 0
		for _, id in WEAPONS do
			local colors = {}
			for star = 1, Formulas.Stars() do
				local fine, model, handle, muzzle = pcall(WeaponBuilder.Weapon, id, nil, star)
				local parts, loose, look = 0, 0, {}
				if fine then
					for _, d in model:GetDescendants() do
						if d:IsA("BasePart") then
							parts += 1
							if d ~= handle and not d:FindFirstChildWhichIsA("WeldConstraint", true) and not d:FindFirstChildWhichIsA("Weld", true) then loose += 1 end
							if d.Transparency < 1 then table.insert(look, d.Color:ToHex()) end
						end
					end
					table.sort(look)
					look = table.concat(look)
				end
				if not fine or not handle or not muzzle or parts < 2 or parts > 60 or loose > 0 or colors[look] then
					table.insert(r.stepBad, id .. star .. " " .. (if fine then parts .. "/" .. loose .. (if colors[look] then " igual a outro" else "") else tostring(model)))
				end
				colors[look] = true
				r.steps += 1
				r.stepParts = math.max(r.stepParts, parts)
				if fine then model:Destroy() end
				local icon = Instance.new("ImageLabel")
				ArmPhoto.Set(icon, id, star, nil)
				if icon.Image ~= "" or icon:FindFirstChild("Photo") and icon.Photo:FindFirstChildWhichIsA("BasePart", true) and icon.Photo.CurrentCamera then r.stepPhotos += 1 end
				icon:Destroy()
			end
			task.wait()
		end
	end
	-- a luva do Soco: só na briga no de Madeira, sempre à vista nos outros, uma em cada mão; e muda na hora em que sobe
	do
		local function worn() return fxCount("Luva") end
		me:SetAttribute("Fist", 1)
		task.wait(0.6)
		r.gloveIdle = worn()
		WeaponFX.Strike(me, "Soco")
		task.wait(0.5)
		r.gloveFight = worn()
		me:SetAttribute("Fist", 6)
		task.wait(3)
		r.gloveOre = worn()
		local tool = equip(me, "Chinelo", 3)
		task.wait(0.6)
		r.gloveAway = worn()
		tool:Destroy()
		me:SetAttribute("Fist", nil)
		task.wait(1)
		r.gloveEnd = worn()
	end
	-- a rede prende as pernas de quem foi pego e solta quando o servidor manda; quem cai preso não fica com ela
	do
		local tool = equip(me, "LancaRede", 5)
		local root = cop.HumanoidRootPart
		task.wait(0.8)
		local function shoot()
			cop:SetAttribute("Netted", true)
			WeaponFX.Strike(me, "LancaRede")
			FX.Play("Tracer", me.Head.Position, { to = root.Position, weapon = "LancaRede", by = me })
			FX.Play("Hit_LancaRede", root.Position, { by = me, on = cop, net = Config.Weapons.LancaRede.Root })
		end
		shoot()
		local t0, held, knees = os.clock(), 0, 0
		while os.clock() - t0 < 3.2 do
			task.wait()
			if os.clock() - t0 > 2.2 then cop:SetAttribute("Netted", nil) end
			if piece("RedePreso") then
				held = os.clock() - t0
				knees = math.max(knees, turned(CFrame.identity, joints(cop).LeftKnee.Transform))
			end
		end
		r.netHeld, r.netKnees, r.netAfter = held, knees, bent(cop)
		task.wait(0.6)
		shoot()
		task.wait(0.8)
		cop:SetAttribute("Knocked", true)
		task.wait(0.4)
		r.netFell = piece("RedePreso") == nil
		cop:SetAttribute("Knocked", nil)
		cop:SetAttribute("Netted", nil)
		tool:Destroy()
		task.wait(2)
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
		for _ = 1, 9 do task.wait() if star() then r.knockMark = true end end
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
		for _ = 1, 3 do task.wait() if star() then r.lateMark = true end end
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
		cop:SetAttribute("Knocked", true) -- sem o nocaute de desenho: fica o tonto de sempre
		WeaponFX.Strike(me, "TacoAluminio")
		FX.Play("Hit_TacoAluminio", cop.HumanoidRootPart.Position, { by = me, on = cop })
		r.calmKnock = 0
		for _ = 1, 60 do task.wait() r.calmKnock = math.max(r.calmKnock, KnockFX.Count()) end
		cop:SetAttribute("Knocked", nil)
		attributes:SetAttribute("LessMotion", nil)
		attributes:SetAttribute("LowGfx", true)
		task.wait(1)
		local lit, most = 0, 0
		WeaponFX.Strike(me, "TacoAluminio")
		FX.Play("Hit_TacoAluminio", cop.HumanoidRootPart.Position, { by = me, on = cop })
		local got = 0
		for _ = 1, 50 do
			task.wait()
			if piece("LuaAluminio") then lit += 1 end
			most = math.max(most, HitPieces.Count())
			if star() then got += 1 end
		end
		r.lowMoon, r.lowMost, r.lowMark, r.lowParticles = lit, most, got, particles()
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
			equip(m, WEAPONS[(i - 1) % 9 + 2])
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
		for i, m in crowd do WeaponFX.Strike(m, WEAPONS[(i - 1) % 9 + 2]) FX.Play("Hit_" .. WEAPONS[(i - 1) % 9 + 2], m.Head.Position, { by = m, on = m }) end
		r.costStrike = cost(30)
		r.crowdPieces = HitPieces.Count()
		task.wait(1)
		for i, m in crowd do -- e agora cinco caindo ao mesmo tempo
			if i <= 5 then
				m:SetAttribute("Knocked", true)
				FX.Play("Hit_" .. WEAPONS[if i <= 2 then i else i + 5], m.HumanoidRootPart.Position, { by = crowd[i + 5], on = m })
			end
		end
		task.wait(0.2)
		r.fallen = KnockFX.Count()
		r.costKnock = cost(30)
		task.wait(2.5)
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
	r.piecesEnd, r.knocksEnd = HitPieces.Count(), KnockFX.Count()
	r.pool = fxCount("HitGlow") -- os brilhos guardados, desligados
	for _, d in Workspace:FindFirstChild(Config.FX.Folder):GetChildren() do if d.Name == "HitGlow" and d.Enabled then r.glowOn = true end end
	r.leftFlying = fxCount("FlyingSlipper") + fxCount("Pebble") + fxCount("WeaponRay")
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


SERVER = r"""
local function signal()
	local s = { list = {} }
	function s:Connect(fn) table.insert(s.list, fn) return { Disconnect = function() table.remove(s.list, table.find(s.list, fn)) end } end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	return s
end
local Config = require(Shared.Config)
local Formulas = require(Shared.Formulas)
local place = Instance.new("Folder")
place.Name, place.Parent = "ArmasStage", Workspace
local all, byCharacter, told = {}, {}, {}
local mold = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
local function person(at)
	local m = mold:Clone()
	m.HumanoidRootPart.Anchored = true
	m:PivotTo(CFrame.new(at))
	m:SetAttribute("Stamina", 100)
	m:SetAttribute("MaxStamina", 100)
	m.Parent = place
	local bag, attributes = Instance.new("Folder"), Instance.new("Folder")
	local p = {
		Character = m, UserId = #all + 1, Name = "P" .. #all + 1, Parent = true, Bag = bag, CharacterAdded = signal(), ChildAdded = signal(), Data = { Weapons = { Soco = 1 } },
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		WaitForChild = function() return bag end, FindFirstChildOfClass = function() return bag end,
	}
	byCharacter[m] = p
	table.insert(all, p)
	return p
end
local attack = signal()
_G.Tela = { Players = {
	GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
	GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
} }
local Registry = require(GameFolder.Registry)
Registry.Data = { Get = function(p) return { Data = p.Data } end }
Registry.RateLimit = { Allow = function() return true end }
local Pace = require(GameFolder.Pace)
Registry.Economy = { RefreshSpeed = function(p) p.Character.Humanoid.WalkSpeed = 16 * Pace.Of(p.Character) end }
local slips = {}
Registry.Guards = { Slip = function(model, seconds) slips[model] = seconds return true end, OnHit = function() end }
Registry.Remotes = {
	NotifyPlayer = function() end, Attack = { OnServerEvent = attack }, Effect = { FireAllClients = function() end },
	Event = { FireClient = function(_, p, kind, data) told[p] = told[p] or {} table.insert(told[p], { kind, data }) end },
}
local Combat = require(GameFolder.Combat)
local guards = Workspace:FindFirstChild("Guards") or Instance.new("Folder")
guards.Name, guards.Parent = "Guards", Workspace
local function guard(at, health)
	local m = mold:Clone()
	m.HumanoidRootPart.Anchored = true
	m:PivotTo(CFrame.new(at))
	m:SetAttribute("IsGuard", true)
	m:SetAttribute("Health", health)
	m.Parent = guards
	return m
end
local function hold(p, id, star)
	p.Data.Weapons[id] = star
	Combat.GiveWeapons(p)
	local tool = p.Bag:FindFirstChild(id)
	if tool then tool.Parent = p.Character end
	return tool
end
local function chest(m) return m.HumanoidRootPart.Position end
local function lost(p) return 100 - p.Character:GetAttribute("Stamina") end

local ok, err = xpcall(function()
	Combat.Init()
	local spot = 0
	local function corner() spot += 1 return Vector3.new(1500 + 160 * (spot % 12), 900, 1500 + 160 * (spot // 12)) end

	-- 1) as pancadas de cada arma nos degraus 1, 3 e 8, todas ao mesmo tempo, cada par no seu canto
	r.hits = {}
	local running = 0
	for _, id in WEAPONS do
		local def = Config.Weapons[id]
		for _, star in { 1, 3, Formulas.Stars() } do
			for _, zone in if id == "LancaRede" then { 2, 3, 4, 5, 6 } else { 0, 2, 3, 4, 5, 6 } do -- (a rede não derruba gente sozinha: o fôlego volta antes do tiro seguinte)
				running += 1
				local at = corner()
				task.spawn(function()
					local me = person(at)
					local victim = if zone == 0 then person(at + Vector3.new(0, 0, -4)) else nil
					local cop = if zone > 0 then guard(at + Vector3.new(0, 0, -4), Config.Police.Health[zone]) else nil
					local body = if victim then victim.Character else cop
					if id == "Soco" then me.Data.Weapons.Soco = star else hold(me, id, star) end
					local blows, t0 = 0, os.clock()
					while blows < 30 do
						attack:Fire(me, id, chest(body))
						blows += 1
						if (victim and body:GetAttribute("Knocked") == true) or (cop and cop:GetAttribute("Health") <= 0) then break end
						task.wait(Formulas.WeaponWait(id, star) + 0.02)
						if def.Magazine and blows % def.Magazine == 0 then task.wait(def.Reload) end
					end
					r.hits[id .. "/" .. star .. "/" .. zone] = { blows, math.floor((os.clock() - t0) * 100) / 100 }
					body.Parent = nil
					me.Character.Parent = nil
					running -= 1
				end)
			end
			task.wait()
		end
	end
	local t0 = os.clock()
	while running > 0 and os.clock() - t0 < 120 do task.wait(0.1) end
	r.stuck = running

	-- 2) a rede: as pernas param e soltam sozinhas; quem acabou de sair não fica preso de novo; o segurança fica com quem cuida dele
	local at = corner()
	local me, victim, cop = person(at), person(at + Vector3.new(0, 0, -20)), guard(at + Vector3.new(30, 0, 0), 500)
	victim.Character.Humanoid.WalkSpeed = 16
	hold(me, "LancaRede", 1)
	attack:Fire(me, "LancaRede", chest(victim.Character))
	r.net = { victim.Character.Humanoid.WalkSpeed, victim.Character:GetAttribute("Netted") ~= nil, lost(victim) }
	t0 = os.clock()
	while victim.Character:GetAttribute("Netted") ~= nil and os.clock() - t0 < 6 do task.wait() end
	table.insert(r.net, os.clock() - t0)
	table.insert(r.net, victim.Character.Humanoid.WalkSpeed)
	attack:Fire(me, "LancaRede", chest(victim.Character)) -- cedo demais: a arma ainda descansa
	r.netRest = lost(victim)
	task.wait(6.05 - (os.clock() - t0))
	attack:Fire(me, "LancaRede", chest(victim.Character))
	r.netAgain = { victim.Character:GetAttribute("Netted") == nil, victim.Character.Humanoid.WalkSpeed, lost(victim) }
	task.wait(6.05)
	attack:Fire(me, "LancaRede", chest(cop))
	r.netGuard = { slips[cop], cop:GetAttribute("Netted") ~= nil }

	-- 3) a espuma: o leque pega no máximo três, na frente; e o coice é de quem atirou
	at = corner()
	me = person(at)
	local crowd = {}
	for i, off in { { 0, -8 }, { 2, -10 }, { -2, -11 }, { 3, -14 }, { -3, -15 }, { 0, 8 }, { 14, -6 } } do crowd[i] = person(at + Vector3.new(off[1], 0, off[2])) end
	hold(me, "EscopetaEspuma", 1)
	attack:Fire(me, "EscopetaEspuma", chest(crowd[1].Character))
	r.fan = {}
	for i, p in crowd do r.fan[i] = lost(p) end
	r.kick = told[me] and told[me][1][2].kick == true and told[me][1][2].velocity.Z > 5
	r.pushed = told[crowd[1]] and told[crowd[1]][1][1] == "Knockback"

	-- 4) o maço: estoura em quem bateu e pega quem está em volta, longe do atirador; uma parede no meio segura
	at = corner()
	me = person(at)
	crowd = {}
	for i, off in { { 0, -60 }, { 8, -60 }, { -6, -66 }, { 15, -60 }, { 0, -52 } } do crowd[i] = person(at + Vector3.new(off[1], 0, off[2])) end
	local wall = Instance.new("Part")
	wall.Anchored, wall.Size, wall.CFrame, wall.Parent = true, Vector3.new(8, 12, 1), CFrame.new(at + Vector3.new(-6, 0, -63)), place
	hold(me, "BazucaGrana", 1)
	crowd[5].Character:PivotTo(CFrame.new(at + Vector3.new(7, 0, -52)))
	attack:Fire(me, "BazucaGrana", chest(crowd[1].Character))
	r.burst = {}
	for i, p in crowd do r.burst[i] = lost(p) end

	-- 5) quem manda é o servidor: sem ter a arma, sem ela na mão ou com um degrau inventado, nada
	at = corner()
	me, victim = person(at), person(at + Vector3.new(0, 0, -5))
	attack:Fire(me, "BazucaGrana", chest(victim.Character))
	me.Data.Weapons.BazucaGrana = 1
	attack:Fire(me, "BazucaGrana", chest(victim.Character))
	hold(me, "Pistola", 8):SetAttribute("Star", 99)
	attack:Fire(me, "Pistola", chest(victim.Character))
	r.cheat = lost(victim)

	-- 6) subiu de degrau com a arma na mão: a ferramenta troca de cara, e o punho avisa o degrau dele
	me.Data.Weapons.Pistola, me.Data.Weapons.Soco = 4, 5
	Combat.GiveWeapons(me)
	local found = {}
	for _, where in { me.Bag, me.Character } do for _, t in where:GetChildren() do if t.Name == "Pistola" then table.insert(found, t:GetAttribute("Star")) end end end
	r.regear = { #found, found[1], me.Character:GetAttribute("Fist") }

	-- 7) trocar de arma no meio: o tiro da outra só sai depois do SwapWait; e o novato no primeiro malote não leva pancada
	at = corner()
	me, victim = person(at), person(at + Vector3.new(0, 0, -5))
	hold(me, "BazucaGrana", 1)
	attack:Fire(me, "BazucaGrana", chest(victim.Character))
	me.Character.BazucaGrana.Parent = me.Bag
	hold(me, "Pistola", 1)
	attack:Fire(me, "Pistola", chest(victim.Character))
	r.swap = { lost(victim) }
	task.wait(Config.Combat.SwapWait + 0.05)
	attack:Fire(me, "Pistola", chest(victim.Character))
	table.insert(r.swap, lost(victim))
	-- 8) a mão ligeira do Diamante (0,85 s no taco de alumínio): o golpe seguinte entra na hora, na pessoa e no policial
	at = corner()
	me, victim = person(at), person(at + Vector3.new(0, 0, -4))
	victim.Character:SetAttribute("Stamina", 200)
	local tough = guard(at + Vector3.new(4, 0, 0), 1000)
	hold(me, "TacoAluminio", 8)
	local base = Config.Weapons.TacoAluminio.Cooldown
	local function state() return { 200 - victim.Character:GetAttribute("Stamina"), 1000 - tough:GetAttribute("Health") } end
	attack:Fire(me, "TacoAluminio", chest(victim.Character))
	r.quick = { state() }
	task.wait(base * 0.6) -- cedo demais até para ele
	attack:Fire(me, "TacoAluminio", chest(victim.Character))
	table.insert(r.quick, state())
	task.wait(base * 0.27)
	attack:Fire(me, "TacoAluminio", chest(victim.Character))
	table.insert(r.quick, state())
	at = corner()
	me, victim = person(at), person(at + Vector3.new(0, 0, -4))
	victim:SetAttribute("Tutorial", Config.Start.Steps)
	victim.Character:SetAttribute("Carrying", 60)
	attack:Fire(me, "Soco", chest(victim.Character))
	r.learner = { lost(victim) }
	victim:SetAttribute("Tutorial", Config.Start.Steps + 1)
	task.wait(0.55)
	attack:Fire(me, "Soco", chest(victim.Character))
	table.insert(r.learner, lost(victim))
	-- 9) a vida de quem tem a base alta: a cassetada acompanha uma parte dela; o golpe de outra pessoa é o de sempre
	r.life = {}
	for _, most in { 100, 200, 490 } do
		at = corner()
		me, victim = person(at), person(at + Vector3.new(0, 0, -4))
		for _, k in { "MaxStamina", "Stamina" } do victim.Character:SetAttribute(k, most) end
		Combat.DamagePlayer(victim, 40, nil, "police")
		local cop = most - victim.Character:GetAttribute("Stamina")
		attack:Fire(me, "Soco", chest(victim.Character))
		table.insert(r.life, { cop, most - cop - victim.Character:GetAttribute("Stamina") })
	end
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
place:Destroy()
return HttpService:JSONEncode(out)
"""


def server_script():
    players = 'game:GetService("Players")'
    server = [(n, t.replace(players, "(_G.Tela.Players :: any)")) for n, t in game_check.modules(game_check.GAME) if n in ("Registry", "Pace", "Combat")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()), "local GAME_SOURCES = " + game_check.lua_list(server),
        "local WEAPONS = { " + ", ".join(f'"{w}"' for w in WEAPONS) + " }", museum_check.HEAD, SERVER,
    ])


def check_server(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + "armas no servidor: " + text)

    r = result["r"]
    row(not r.get("err"), f"tudo roda sem erro {r.get('err') or ''}")
    hits = r.get("hits") or {}
    row(r.get("stuck") == 0 and len(hits) == 177, f"as dez armas, em três degraus, contra uma pessoa e os policiais das cinco zonas ({len(hits)} brigas)")
    for weapon in WEAPONS:
        got = {k: hits.get(f"{weapon}/{k[0]}/{k[1]}", [99, 99]) for k in ((s, z) for s in (1, 3, 8) for z in (0, 2, 3, 4, 5, 6))}
        blows = {k: v[0] for k, v in got.items()}
        if weapon == "LancaRede":  # ela prende, não derruba: sozinha, com 6 s entre um tiro e outro, o fôlego da pessoa volta antes
            blows = {k: (7 if k[1] == 0 else v) for k, v in blows.items()}
        fine = min(blows[s, 0] for s in (1, 3, 8)) >= 2 and max(blows.values()) <= 12 and all(blows[8, z] <= blows[3, z] <= blows[1, z] for z in (0, 2, 3, 4, 5, 6))
        row(fine, f"{weapon}: pancadas para derrubar uma pessoa e os policiais das zonas 2 a 6, nos degraus 1, 3 e 8: "
            + "; ".join(" ".join("-" if weapon == "LancaRede" and z == 0 else str(blows[s, z]) for z in (0, 2, 3, 4, 5, 6)) + ("" if weapon == "LancaRede" else f" ({got[s, 0][1]:.1f} s a pessoa)") for s in (1, 3, 8))
            + (" (a pessoa ela só prende: o fôlego volta antes do tiro seguinte)" if weapon == "LancaRede" else ""))
    net = r.get("net") or [9, False, 0, 0, 0]
    row(net[0] == 0 and net[1] is True and net[2] == 34 and 1.9 <= net[3] <= 2.2 and net[4] == 16, f"a rede: tira {net[2]}, as pernas param por {net[3]:.2f} s e voltam a {net[4]}")
    again = r.get("netAgain") or [False, 0, 0]
    row(r.get("netRest") == 34 and again[0] is True and again[1] == 16 and again[2] > 0, "a rede de novo antes da hora não sai, e quem acabou de sair dela leva o tiro mas não fica preso")
    row(r.get("netGuard") == [2, True], f"o segurança na rede fica parado pelo tempo dela {r.get('netGuard')}")
    fan = r.get("fan") or []
    row(fan == [55, 55, 55, 0, 0, 0, 0] and r.get("kick") is True and r.get("pushed") is True, f"a espuma pega os três da frente, empurra, e o coice é de quem atirou {fan}")
    burst = r.get("burst") or []
    row(burst == [62, 62, 0, 0, 62], f"o maço pega quem está em volta de onde bateu; longe ou atrás da parede, não {burst}")
    row(abs((r.get("cheat") or 0) - 60.8) < 0.001, f"sem ter a arma ou sem ela na mão, nada; o dano é o do save, não o da ferramenta ({r.get('cheat')})")
    row(r.get("swap") == [62, 100], f"bateu com a bazuca e puxou a pistola: o tiro dela espera o golpe de antes acabar {r.get('swap')}")
    row(r.get("quick") == [[80, 80], [80, 80], [160, 160]], f"no Diamante a mão é 15% mais ligeira, e o golpe entra na hora na pessoa e no policial {r.get('quick')}")
    row(r.get("learner") == [0, 13], f"o novato no primeiro malote não leva pancada; entregou, leva como todos {r.get('learner')}")
    row(r.get("life") == [[40, 13], [40, 13], [69, 13]], f"quem tem 490 de vida perde 69 na cassetada de 40, e o soco de alguém tira o de sempre {r.get('life')}")
    row(r.get("regear") == [1, 4, 5], f"subiu de degrau: uma ferramenta só, com a cara nova, e o punho também {r.get('regear')}")
    noise = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Combat|Pace)", q["text"])]
    row(not noise, f"o Output fica sem erro nem aviso {[q['text'][:300] for q in noise[:4]]}")
    return lines, bad


def clips():
    return "".join(game_check.read(os.path.join(game_check.SHARED, n + ".luau")) for n in ("WeaponClips", "WeaponClipsZoeira"))


def moves():
    """O Hit e a duração de cada golpe, lidos do WeaponClips (o que o Blender assou)."""
    text = clips()
    found = {}
    for name in [w + k for w in WEAPONS for k in "ABC"]:
        head = re.search(r"\b%s = \{(.*?)Joints" % name, text, re.S).group(1)
        found[name] = tuple(float(re.search(r"\b%s = ([\d.]+)" % k, head).group(1)) for k in ("Hit", "Length"))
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
    kos = {n: float(v) for n, v in re.findall(r"\b(\w+KO) = \{[^\n]*?Length = ([\d.]+)", clips())}
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    lines.append(f"       (o encaixe da mão veio do Roblox em {get('madeWeld')} vezes; onde não veio, entrou o dublê)")
    for weapon in WEAPONS:
        w = (get("weapons") or {}).get(weapon) or {}
        if weapon != "Soco":
            row(num("draw", of=w) > 30 and 0 <= num("shown", 9, w) < 0.2 and (num("drawTurn", of=w) > 20 or weapon in ("Estilingue", "TacoAluminio", "LancaRede", "EscopetaEspuma", "BazucaGrana")),
                f"{weapon}: saca com gesto ({num('draw', of=w):.0f} graus de corpo), a arma gira na mão ({num('drawTurn', of=w):.0f}) e aparece em {num('shown', of=w):.2f} s"
                + ("" if w.get("model3D") else " [sem o modelo 3D neste lugar]"))
            row(num("hold", of=w) > 20 and num("run", of=w) > 15, f"{weapon}: pose de segurar ({num('hold', of=w):.0f}) e outra andando (muda {num('run', of=w):.0f})")
            row(0 <= num("weldBack", 9, w) < 0.1 and 0 <= num("after", 99, w) < 3, f"{weapon}: guardou, a mão e o corpo voltam ({num('weldBack', of=w):.2f}, {num('after', of=w):.2f})")
        else:
            row(num("hold", of=w) > 15 and 0 <= num("guardGone", 99, w) < 3, f"Soco: a guarda fica um pouco e some ({num('hold', of=w):.0f}, {num('guardGone', of=w):.2f})")
        for i, one in enumerate(w.get("strikes") or [{}, {}, {}]):
            name = weapon + "ABC"[i]
            hit = hits.get(name, (0, 0))[0] * num("part", 1, w)
            mark = num("mark", 9, one)
            fly = {"Chinelo": 0.35, "Estilingue": 0.2, "LancaRede": 0.25, "EscopetaEspuma": 0.2, "BazucaGrana": 0.3}.get(weapon, 0.05)
            row(one.get("ran") is True and num("top", of=one) > 45 and one.get("early") is False and hit - 0.02 <= mark <= hit + fly + 0.1 and 0 <= num("ms", 99, one) < 12,
                f"{name}: começa na hora do toque ({num('ms', of=one):.1f} ms de conta), o corpo inteiro vai ({num('top', of=one):.0f} graus) e o acerto só aparece quando a arma chega ({mark:.2f} s; a pancada é em {hit:.2f})")
            gun = weapon in ("LancaRede", "EscopetaEspuma", "BazucaGrana")
            if gun:  # a estrela é o estalo na ponta do cano: quem apanha só reage quando a peça chega, e a espuma e as notas ficam mais um pouco
                mark = num("hurtAt", 9, one) if hit < num("hurtAt", 9, one) <= hit + fly + 0.1 else 9
            row(num("hurt", of=one) > 25 and mark - 0.02 <= num("hurtAt", 9, one) <= mark + 0.12 and 0 <= num("hurtBack", 99, one) < 3,
                f"{name}: quem apanhou reage junto ({num('hurt', of=one):.0f} graus) e volta")
            row(one.get("texts") == 0 and 1 <= num("most", 0, one) <= (48 if gun else 16) and (gun or one.get("left") == 0) and 0 <= num("gone", 9, one) - mark < 0.5,
                f"{name}: nenhum texto na tela, no máximo {num('most', 0, one):.0f} peças, e a estrela some em {num('gone', 9, one) - num('mark', 9, one):.2f} s")
            if weapon in ("Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "TacoAluminio"):
                row(3 <= num("trail", 0, one) <= 32 and num("legs", of=one) > 3, f"{name}: a lua fica {num('trail', 0, one):.0f} quadros e as pernas ajudam parado")
            if w.get("model3D"):
                row((num("long", of=one) > 1.1 or weapon in ("Chinelo", "Estilingue", "Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana")) and num("long", 9, one) < 1.5 and abs(num("longBack", 9, one) - 1) < 0.01,
                    f"{name}: a arma espicha ({num('long', of=one):.2f}) e volta ao tamanho dela")
            if weapon == "Chinelo":
                row(one.get("FlyingSlipper") is True and num("away", 0, one) > 3 and one.get("back") is True, f"{name}: o chinelo voa ({num('away', 0, one):.0f} quadros fora da mão) e volta")
            if weapon == "Estilingue":
                row(one.get("Pebble") is True and num("band", 0, one) > 3, f"{name}: a borracha estica ({num('band', 0, one):.0f} quadros) e a pedrinha sai")
            if weapon in ("LancaRede", "EscopetaEspuma", "BazucaGrana"):
                row(num("fly", 0, one) >= 2, f"{name}: a peça dela voa ({num('fly', 0, one):.0f} quadros)")
            if weapon == "Pistola":
                row(one.get("WeaponRay") is True, f"{name}: o raio sai do cano")
        ko = w.get("ko") or {}
        length = kos.get(weapon + "KO", 0)
        row(num("count", 0, ko) == 1 and num("bent", of=ko) > 60 and length - 0.2 <= num("time", of=ko) <= length + 0.5 and num("moved", 9, ko) < 0.01,
            f"{weapon}: o nocaute dela toca inteiro ({num('time', of=ko):.2f} s; {num('bent', of=ko):.0f} graus de corpo) e o corpo de verdade não sai do lugar ({num('moved', of=ko):.3f})")
        row(ko.get("running") == 0 and ko.get("left") == 0 and ko.get("texts") == 0 and 0 <= num("after", 99, ko) < 3 and 1 <= num("most", 0, ko) <= (50 if weapon == "BazucaGrana" else 40),
            f"{weapon}: depois do nocaute tudo some (até {num('most', 0, ko):.0f} peças; juntas {num('after', of=ko):.2f})")
    row(num("blow", of=(get("weapons") or {}).get("Pistola") or {}) > 60, "Pistola: depois do tiroteio sopra o cano e gira no dedo")
    row(get("steps") == 80 and not get("stepBad") and get("stepPhotos") == 80, f"os {num('steps'):.0f} degraus montam (até {num('stepParts'):.0f} peças), cada um com a cara dele, e {num('stepPhotos'):.0f} têm foto na tela {(get('stepBad') or [])[:4]}")
    row(get("gloveIdle") == 0 and get("gloveFight") == 2 and get("gloveOre") == 2 and get("gloveAway") == 0 and get("gloveEnd") == 0,
        f"a luva do Soco: de Madeira só na briga, de minério sempre, e some com outra arma na mão ({get('gloveIdle')}, {get('gloveFight')}, {get('gloveOre')}, {get('gloveAway')}, {get('gloveEnd')})")
    row(1.8 <= num("netHeld") <= 2.6 and num("netKnees") > 5 and 0 <= num("netAfter", 99) < 3 and get("netFell") is True,
        f"a rede prende as pernas por {num('netHeld'):.2f} s, a pessoa pula ({num('netKnees'):.0f} graus de joelho), solta, e quem cai não fica com ela")
    row(get("cutRan") is True and get("cutSeen") is True, "bater no meio do sacar corta o gesto na hora, com a arma na mão")
    row(get("takenHidden") is True and get("takenBack") is True, "uma cena que usa os braços guarda a arma e devolve")
    row(get("knockMark") is True and get("knockStrike") is True and get("knockBack") is True, "nocaute no meio: o acerto não se perde, não bate caído, e a pose volta")
    row(num("carryOnly") > 25, "com o malote, guardar a arma deixa só a pose do malote")
    row(num("r6") > 20 and 0 <= num("r6Back", 99) < 3, f"R6: o golpe dos outros também ({num('r6'):.0f}) e volta")
    row(get("lateMark") is True and get("ownSwing") is True and get("guardHit") is True, "aviso sem golpe na tela aparece na hora; o meu Swing, a pancada do segurança e o resto ficam com o FX")
    row(0 <= num("calmHold", 99) < 1 and 0 <= num("calmSpin", 999) < 60, f"menos movimento: pose parada ({num('calmHold'):.2f}) e sem pião ({num('calmSpin'):.0f} graus)")
    row(get("calmKnock") == 0, "menos movimento: quem cai fica no tonto de sempre, sem o nocaute de desenho")
    row(num("lowMoon") >= 3 and num("lowMark") >= 3 and get("lowParticles") == 0 and 1 <= num("lowMost") <= 5, f"gráficos baixos: só a lua e a estrela (no máximo {num('lowMost'):.0f} peças), sem poeira nem partícula")
    row(num("capFlights") >= 20 and num("capTop") > 1.2 and num("capLow", -9) > 0.3 and num("capUp", -1) > 0.85 and r.get("capBack"),
        f"o quepe do policial voa em cada pancada ({num('capFlights'):.0f} vezes, até {num('capTop'):.1f} studs), nunca passa pela cabeça ({num('capLow', -9):.2f}) e pousa de pé ({num('capUp', -1):.2f})")
    row(0 <= num("costHold", 99) < 2.5 and 0 <= num("costStrike", 99) < 4, f"dez bonecos com arma: {num('costHold'):.2f} ms por quadro segurando, {num('costStrike'):.2f} ms com todos batendo ({num('crowdPieces'):.0f} peças)")
    row(num("fallen") == 5 and 0 <= num("costKnock", 99) < 5, f"cinco caindo ao mesmo tempo: {num('costKnock'):.2f} ms por quadro")
    row(get("jobs") == 0 and get("loop") is False and get("connectionsEnd") == 0 and get("piecesEnd") == 0 and get("knocksEnd") == 0 and not get("glowOn") and get("leftFlying") == 0 and num("left", 99) == 0 and num("pool", 99) <= 4 and 0 <= num("finalBent") < 1,
        f"no fim nada fica no ar nem ligado ({get('jobs')}, {get('loop')}, {get('left')}; {get('pool')} brilhos guardados; juntas {num('finalBent'):.2f})")
    noise = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(FX|WeaponFX|BodyAnim|ClientMain)", q["text"])]
    row(not noise, f"o Output fica sem erro nem aviso {[q['text'][:300] for q in noise[:4]]}")
    return lines, bad


def run(dump=None, part=None):
    lines, bad, kept = [], 0, {}
    for name, make, judge in (("tela", build_script, check), ("servidor", server_script, check_server)):
        if part in (None, name):
            result = game_check.run_one("das armas, " + name, make(), "240s")
            more, wrong = judge(result) if result is not None else ([f"FALHOU armas: a corrida ({name}) não completou"], 1)
            lines, bad = lines + more, bad + wrong
            kept[name] = result
    if dump:
        with open(dump, "w", encoding="utf-8") as f:
            json.dump(kept, f, ensure_ascii=False, indent=1)
    return lines, bad


def main():
    part = next((a[8:] for a in sys.argv if a.startswith("--parte=")), None)
    if "--script" in sys.argv:
        print(server_script() if part == "servidor" else build_script())
        return 0
    lines, bad = run(sys.argv[sys.argv.index("--dump") + 1] if "--dump" in sys.argv else None, part)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok')) } ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
