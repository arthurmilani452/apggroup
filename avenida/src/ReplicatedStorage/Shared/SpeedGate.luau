--!strict
--[[
	SpeedGate (ModuleScript em ReplicatedStorage > Shared): a VELOCIDADE MÍNIMA para roubar (dono, 29/12; números em Config.SpeedGate). Cada zona pede tantos
	km/h; quem passa disso rouba mais rápido, e a polícia corre mais atrás dele. Sem serviços do Roblox (o Lune testa: speedgate_spec). O servidor decide
	(Shops, Loot, Museum, Cofrao, Police); as telas usam a mesma conta para o botão, a placa e o celular.
	  SpeedGate.Legs(save)          as pernas dela, sem ajuda nenhuma (skate, turbo): esteira e base (studs/s)
	  SpeedGate.Kmh(save)           o número da velocidade que a tela dela mostra. O State também serve
	  SpeedGate.Zone(lugar)         a zona de uma loja, lojinha ou golpe grande, ou nil
	  SpeedGate.Min(zona)           quantos km/h ela pede (0 = livre)
	  SpeedGate.Need(lugar)         o mesmo, pelo id do lugar
	  SpeedGate.May(lugar, kmh)     corre o bastante para roubar ali?
	  SpeedGate.Times(lugar, kmh)   o tempo de segurar, em partes do normal (1 a Least)
	  SpeedGate.Chase(zona, pernas) o WalkSpeed do policial da zona atrás de quem tem essas pernas
	  SpeedGate.Hold(prompt)        quanto demora o segurar de quem está nele agora: o HeldFor que o servidor escreve no caixa ou no item; sem ele, o do prompt
]]

local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)
local ShopBook = require(script.Parent.ShopBook)
local TreadmillRules = require(script.Parent.TreadmillRules)

local SpeedGate = {}

local G = Config.SpeedGate

function SpeedGate.Legs(save: any): number
	return TreadmillRules.Speed(TreadmillRules.LevelOf(save)) + LevelRules.Legs(LevelRules.Level(save))
end

function SpeedGate.Kmh(save: any): number
	return TreadmillRules.Shown(SpeedGate.Legs(save), LevelRules.Level(save))
end

function SpeedGate.Zone(place: any): number?
	local def = ShopBook.Any(place)
	return if def then def.Zone else nil
end

function SpeedGate.Min(zone: any): number
	return G.Min[zone] or 0
end

function SpeedGate.Need(place: any): number
	return SpeedGate.Min(SpeedGate.Zone(place))
end

function SpeedGate.May(place: any, kmh: number): boolean
	return kmh >= SpeedGate.Need(place)
end

function SpeedGate.Times(place: any, kmh: number): number
	local need = SpeedGate.Need(place)
	if need <= 0 then
		return 1 -- a primeira zona é de quem está começando: o mesmo tempo para todos
	end
	return math.max(G.Least, 1 - G.Cut * math.max(0, math.floor((kmh - need) / G.Step)))
end

function SpeedGate.Chase(zone: number, legs: number?): number
	local base = Config.Police.Speed[zone]
	return if legs and base then base + G.Chase * math.max(0, legs - SpeedGate.Min(zone) / Config.Treadmill.Kmh) else base
end

function SpeedGate.Hold(prompt: any): number
	local host = prompt.Parent
	for _, one in { host, host and host.Parent } do
		local own = one and one:GetAttribute("HeldFor")
		if type(own) == "number" and own > 0 then
			return own
		end
	end
	return prompt.HoldDuration
end

return SpeedGate
