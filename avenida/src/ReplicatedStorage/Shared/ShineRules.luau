--[[
	ShineRules (ModuleScript em ReplicatedStorage > Shared): os itens dourados e arco-íris das vitrines (Config.Loot.Shine), sem serviços do
	Roblox (testado no Lune). O acabamento de um item é "Ouro", "ArcoIris" ou nil (o item de sempre).
	  ShineRules.Of(value): string?                       - o acabamento, se for um dos dois; qualquer outra coisa é nil
	  ShineRules.Roll(index, shopId, slot, seed): string? - como o item nasce nesta rodada. seed é do servidor: ninguém de fora adivinha
	  ShineRules.Worth(money, times, shine): number       - quanto ele vale: o caixa da loja vezes `times`, com o acabamento e o teto (Cap)
	  ShineRules.Name(T, item, shine): string             - o nome dele ("Coxinha de ouro"); T = Locale.T
	  ShineRules.Glow(shine, now): (r, g, b)              - a cor da luz, 0 a 1: a do ouro, ou a da vez no arco-íris
	  ShineRules.Gold(light): (r, g, b)                   - a peça virada ouro, 0 a 1, pelo claro/escuro dela (0 a 1)
	  ShineRules.Rainbow(high, light, now, turn): (hue, sat, value) - a cor da vez de uma peça a `high` (0 embaixo, 1 em cima) do item
	  ShineRules.Light(r, g, b): number                   - o claro/escuro de uma cor
]]
local Config = require(script.Parent.Config)
local Rng = require(script.Parent.Rng)

local ShineRules = {}

local S = Config.Loot.Shine

function ShineRules.Of(value: any): string?
	return if value == "Ouro" or value == "ArcoIris" then value else nil
end

function ShineRules.Roll(index: number, shopId: string, slot: number, seed: number): string?
	local dice = Rng.new(Rng.Hash(string.format("%d|%s:%d#%d", seed, shopId, slot, index)), 11):NextFloat()
	if dice < S.ArcoIris.Chance then
		return "ArcoIris"
	end
	return if dice < S.ArcoIris.Chance + S.Ouro.Chance then "Ouro" else nil
end

function ShineRules.Worth(money: number, times: number, shine: any): number
	local kind = ShineRules.Of(shine)
	if kind then
		times = math.max(times, math.min(times * S[kind].Times, S.Cap))
	end
	return math.floor(money * times)
end

function ShineRules.Name(T: (string, any?) -> string, item: string, shine: any): string
	local kind = ShineRules.Of(shine)
	local name = T(if kind and S.Names[item] then S.Names[item] else "ITEM_" .. item)
	if not kind then
		return name
	end
	return T(if kind == "Ouro" and S.Solid[item] then "SHINE_NAME_Macico" else "SHINE_NAME_" .. kind, { item = name })
end

function ShineRules.Light(r: number, g: number, b: number): number
	return 0.3 * r + 0.59 * g + 0.11 * b
end

-- de volta para vermelho, verde e azul (o Color3.fromHSV, sem o Roblox)
local function rgb(hue: number, sat: number, value: number): (number, number, number)
	local function at(n: number): number
		local k = (n + hue * 6) % 6
		return value - value * sat * math.clamp(math.min(k, 4 - k), 0, 1)
	end
	return at(5), at(3), at(1)
end

function ShineRules.Glow(shine: any, now: number): (number, number, number)
	if shine == "ArcoIris" then
		return rgb((now * S.Look.Turn) % 1, 0.7, 1)
	end
	local c = S.Ouro.Glow
	return c[1] / 255, c[2] / 255, c[3] / 255
end

function ShineRules.Gold(light: number): (number, number, number)
	local ramp = S.Look.Ramp
	-- o meio da rampa pega quase todas as peças: só o que é bem escuro vira ouro velho, e só o que é bem claro, quase branco
	local at = math.clamp(0.12 + light * 0.88, 0, 1) * (#ramp - 1)
	local i = math.min(math.floor(at), #ramp - 2)
	local a, b, k = ramp[i + 1], ramp[i + 2], at - i
	return (a[1] + (b[1] - a[1]) * k) / 255, (a[2] + (b[2] - a[2]) * k) / 255, (a[3] + (b[3] - a[3]) * k) / 255
end

function ShineRules.Rainbow(high: number, light: number, now: number, turn: number?): (number, number, number)
	local look = S.Look
	return (now * (turn or look.Turn) + high * look.Bands) % 1, look.Sat - 0.18 * light, 0.62 + 0.38 * math.clamp(light * 1.25, 0, 1)
end

return ShineRules
