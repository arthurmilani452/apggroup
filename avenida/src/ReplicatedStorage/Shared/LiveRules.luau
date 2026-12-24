--!strict
--[[
	LiveRules (ModuleScript em ReplicatedStorage.Shared): o que o boneco vivo faz (StarterPlayerScripts/LiveBody). Lógica pura (sem Roblox), testada no Lune.
	  LiveRules.New(now)                       a memória de um boneco
	  LiveRules.Decide(one, see, now, L, roll) o nome do clipe que ele deve tocar agora, ou nil. see = { free, moving, air, fell, shop, armed, breath }:
	      free = nada mais importante acontece com ele; fell = acabou de cair de alto; shop = dentro de uma loja sem alarme, ou na casa dos outros; armed = arma na mão; breath = fôlego (0 a 1);
	      roll = um sorteio de 0 a 1. L = Config.LiveBody
	  LiveRules.Fall(one, y, dt, L)            conta a queda (a altura da raiz a cada quadro): true quando ele para no chão (dois quadros seguidos: o
	                                           trampolim devolve no segundo) depois de cair L.Roll.Fall studs ou mais
	  LiveRules.Speed(v, T)                    a velocidade do clipe na ponta dos pés, em degraus
	  LiveRules.Coin(t, C)                     a altura da moeda acima da mão no segundo t do clipe; nil = na mão
]]

local LiveRules = {}

export type One = { since: number, next: number?, act: string?, ends: number, winded: boolean, last: string?, y: number?, top: number?, falling: boolean, rest: number }
export type See = { free: boolean, moving: boolean, air: boolean, fell: boolean, shop: boolean, armed: boolean, breath: number }

local IDLES = { "CountCash", "CoinFlip", "LookAround" }

function LiveRules.New(now: number): One
	return { since = now, next = nil, act = nil, ends = 0, winded = false, last = nil, y = nil, top = nil, falling = false, rest = 0 }
end

function LiveRules.Decide(one: One, see: See, now: number, L: any, roll: number): string?
	if not see.free then
		one.since, one.next, one.act, one.winded = now, nil, nil, false
		return nil
	end
	if see.fell then
		one.act, one.ends, one.since, one.next = "RollLand", now + L.Roll.Time, now, nil
		return one.act
	elseif one.act == "RollLand" and now < one.ends and not see.air then
		return one.act
	end
	if see.moving or see.air then
		one.since, one.next, one.winded = now, nil, false
		one.act = if see.shop and not see.air then "TipToe" else nil
		return one.act
	end
	one.winded = see.breath < (if one.winded then L.Winded.High else L.Winded.Low)
	if one.winded then
		one.act, one.since, one.next = "Winded", now, nil
		return one.act
	end
	local idle = one.act ~= nil and L.Acts[one.act] ~= nil
	if idle and now < one.ends then
		return one.act
	elseif one.act then
		one.act = nil
		one.next = if idle then now + L.Gap[1] + (L.Gap[2] - L.Gap[1]) * roll else nil
	end
	if now < (one.next or one.since + (if see.shop then L.ShopAfter else L.After)) then
		return nil
	end
	local pick = "LookAround" -- dentro da loja ele só vigia; e com o taco na mão não dá para contar dinheiro
	if not (see.shop or see.armed) then
		local n = math.clamp(1 + math.floor(roll * #IDLES), 1, #IDLES)
		pick = if IDLES[n] == one.last then IDLES[n % #IDLES + 1] else IDLES[n]
	end
	one.act, one.last, one.ends = pick, pick, now + L.Acts[pick]
	return pick
end

function LiveRules.Fall(one: One, y: number, dt: number, L: any): boolean
	local before = one.y
	one.y = y
	if not before or dt <= 0 then
		return false
	end
	local v = (y - before) / dt
	if v < -L.Roll.Warp or v > L.Roll.Landed then -- levado a outro lugar, ou subindo (o trampolim devolve)
		one.falling = false
		return false
	elseif v <= -L.Roll.Falling then
		if not one.falling then
			one.falling, one.top = true, before
		end
		one.rest = 0
	elseif one.falling and v >= -L.Roll.Landed then
		one.rest += 1
		if one.rest >= 2 then
			one.falling = false
			return (one.top or y) - y >= L.Roll.Fall
		end
	end
	return false
end

function LiveRules.Speed(v: number, T: any): number
	return math.floor(math.clamp(v / T.Stride, T.Slowest, T.Fastest) / T.Step + 0.5) * T.Step
end

function LiveRules.Coin(t: number, C: any): number?
	if t <= C.Out or t >= C.Back then
		return nil
	end
	local u = (t - C.Out) / (C.Back - C.Out)
	return 4 * C.High * u * (1 - u)
end

return LiveRules
