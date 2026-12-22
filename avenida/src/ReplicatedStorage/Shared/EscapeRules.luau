--[[
	EscapeRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da fuga (plano 2026-12-22-avenida-fuga; decisões F-1 a F-7): fumaça, casca de banana, skate, esconderijos e
	bueiros. Sem serviços do Roblox: testadas no Lune (tests/escape_spec). Todo número vem do Config.Escape. O servidor
	(Game/Escape) decide com elas; a tela usa as mesmas só para mostrar.

	  State(s, now)                 "vanished" (ninguém escolhe como alvo), "cold" (rastro frio: só de perto) ou nil
	  PickRadius(state)             até onde um policial ou segurança escolhe quem está nesse estado (studs)
	  AfterSmoke(now), AfterHide(now)   (VanishUntil, ColdUntil) de quem usou a fumaça ou saiu do esconderijo
	  Extend(s, vanish, cold)       junta com o que já valia: um uso novo nunca encurta o anterior
	  CanUse, CanHide, CanBanana    (pode, chave do motivo)
	  SkateBonus(on, fallenUntil, inBase, now)   o que o skate soma na velocidade base
	  Escaped(usedAt, lastChasedAt, now)         a fuga contou: EscapedAfter s sem ninguém perseguir depois do uso
	  SewerExit(entry, sewers, look)             o índice do bueiro de saída, ou nil
]]
local Config = require(script.Parent.Config)

local EscapeRules = {}

local E = Config.Escape

export type State = { VanishUntil: number?, ColdUntil: number? }
export type Point = { X: number, Z: number }

function EscapeRules.State(s: State, now: number): string?
	if s.VanishUntil ~= nil and now < s.VanishUntil then
		return "vanished"
	elseif s.ColdUntil ~= nil and now < s.ColdUntil then
		return "cold"
	end
	return nil
end

function EscapeRules.PickRadius(state: string?): number
	if state == "vanished" then
		return 0
	elseif state == "cold" then
		return E.Cold.Radius
	end
	return Config.Police.ChaseRadius
end

function EscapeRules.AfterSmoke(now: number): (number, number)
	local vanish = now + E.Smoke.Cloud + E.Smoke.After
	return vanish, vanish + E.Cold.Time
end

function EscapeRules.AfterHide(now: number): (number, number)
	local vanish = now + E.Hide.Grace
	return vanish, vanish + E.Cold.Time
end

function EscapeRules.Extend(s: State, vanish: number, cold: number): State
	return { VanishUntil = math.max(s.VanishUntil or 0, vanish), ColdUntil = math.max(s.ColdUntil or 0, cold) }
end

function EscapeRules.CanUse(_kind: string, count: number, knocked: boolean, hidden: boolean): (boolean, string?)
	if knocked then
		return false, "ESCAPE_KNOCKED"
	elseif hidden then
		return false, "ESCAPE_HIDDEN"
	elseif count <= 0 then
		return false, "ESCAPE_NONE"
	end
	return true, nil
end

export type HideAsk = { Knocked: boolean, Hidden: boolean, CooldownUntil: number?, SeenDist: number?, Occupied: boolean }

function EscapeRules.CanHide(p: HideAsk, now: number): (boolean, string?)
	if p.Knocked then
		return false, "HIDE_KNOCKED"
	elseif p.Hidden then
		return false, "HIDE_ALREADY"
	elseif p.Occupied then
		return false, "HIDE_BUSY"
	elseif p.CooldownUntil ~= nil and now < p.CooldownUntil then
		return false, "HIDE_WAIT"
	elseif p.SeenDist ~= nil and p.SeenDist <= E.Hide.Seen then
		return false, "HIDE_SEEN"
	end
	return true, nil
end

function EscapeRules.CanBanana(onGround: number, safe: boolean): (boolean, string?)
	if safe then
		return false, "BANANA_NOT_HERE"
	elseif onGround >= E.Banana.OnGround then
		return false, "BANANA_LIMIT"
	end
	return true, nil
end

function EscapeRules.SkateBonus(on: boolean, fallenUntil: number?, inBase: boolean, now: number): number
	if not on or inBase or (fallenUntil ~= nil and now < fallenUntil) then
		return 0
	end
	return E.Skate.Bonus
end

function EscapeRules.Escaped(usedAt: number, lastChasedAt: number?, now: number): boolean
	if lastChasedAt ~= nil and lastChasedAt > usedAt then
		return false
	end
	return now - usedAt >= E.EscapedAfter
end

function EscapeRules.SewerExit(entry: number, sewers: { Point }, look: Point): number?
	if #sewers < E.Sewer.MinPerZone then
		return nil
	end
	local from = sewers[entry]
	local ahead, aheadD, far, farD = nil :: number?, -1, nil :: number?, -1
	for i, p in sewers do
		if i ~= entry then
			local dx, dz = p.X - from.X, p.Z - from.Z
			local d = dx * dx + dz * dz
			if d > farD then
				far, farD = i, d
			end
			if dx * look.X + dz * look.Z > 0 and d > aheadD then
				ahead, aheadD = i, d
			end
		end
	end
	return ahead or far
end

return EscapeRules
