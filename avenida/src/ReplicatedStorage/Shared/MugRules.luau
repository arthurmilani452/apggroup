--[[
	MugRules: a foto da delegacia (StarterPlayerScripts/MugShot), a parte que é só conta. Puro (testado no Lune).
	  • MugRules.May(by, bag, now, last) -> boolean        merece foto? (caiu com dinheiro, pela polícia ou pelo segurança, e faz tempo da última)
	  • MugRules.Crime(bag) -> chave do Strings            o crime escrito no papelão: o do item, o da loja ou o do cofre alheio (CRIME_NADA se faltar)
	  • MugRules.Tall(studs) -> number                     a altura da pessoa em coxinhas (a régua da delegacia)
	  • MugRules.Project(right, up, depth, fov, aspect) -> (x, y)   onde um ponto da cena cai na foto, de 0 a 1 (a letra em cima do papelão)
]]

local Config = require(script.Parent.Config)
local Strings = require(script.Parent.Strings)

local MugRules = {}

local M = Config.MugShot
local BY = { police = true, guard = true }

function MugRules.May(by: any, bag: any, now: number, last: number?): boolean
	if not BY[by] or type(bag) ~= "table" or type(bag.Amount) ~= "number" or bag.Amount < 1 then
		return false
	end
	return last == nil or now - last >= M.Every
end

function MugRules.Crime(bag: any): string
	local kind = bag.Kind
	local key = "CRIME_COFRE"
	if kind ~= "invasion" then
		key = "CRIME_" .. tostring(if kind == "loot" then bag.Item else bag.ShopId)
	end
	return if Strings.pt[key] then key else "CRIME_NADA" -- coisa nova que ainda não ganhou frase
end

function MugRules.Tall(studs: number): number
	return math.clamp(math.floor(studs / M.Coxinha + 0.5), 1, 99)
end

function MugRules.Project(right: number, up: number, depth: number, fov: number, aspect: number): (number, number)
	local half = math.max(1e-3, depth) * math.tan(math.rad(fov) / 2)
	return 0.5 + right / (2 * half * aspect), 0.5 - up / (2 * half)
end

return MugRules
