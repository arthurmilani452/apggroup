--[[
	Bonus (servidor): quantas vezes mais rende o dinheiro de cada um. Um lugar só: o renascer, o passe de dinheiro em dobro e os eventos põem
	a conta deles aqui e não precisam saber uns dos outros; quem paga (o Carry na entrega, o Economy na máquina) pergunta uma vez.
	  Bonus.Add(name, fn)       - fn(player, kind) -> quantas vezes (1 = nada a mais). O mesmo nome de novo troca a conta
	  Bonus.Of(player, kind)    - o produto de todas, entre 1 e Config.Bonus.Max. kind:
	                                "Rob"  o que se entrega roubado das lojas (caixa, item, relíquia). O dinheiro tirado do cofre de outro
	                                       jogador fica de fora: dois amigos se roubando fabricariam dinheiro
	                                "Farm" o que a máquina de dinheiro imprime (e o tamanho do cofre, que é contado em minutos dela)
	  Bonus.Pay(player, kind, amount) - amount com o bônus, em dinheiro inteiro
	Conta com erro ou número estranho vale 1: um sistema quebrado nunca tira nem inventa dinheiro.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local Bonus = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

local sources: { [string]: (player: any, kind: string) -> number } = {}

function Bonus.Add(name: string, fn: (player: any, kind: string) -> number)
	sources[name] = fn
end

function Bonus.Of(player: any, kind: string): number
	local total = 1
	for name, fn in sources do
		local ok, x = pcall(fn, player, kind)
		if not ok then
			Bonus.Warn("[Bonus] " .. name .. " falhou:", x)
		elseif type(x) == "number" and x == x and x > 1 and x < math.huge then
			total *= x
		end
	end
	return math.min(total, Config.Bonus.Max)
end

function Bonus.Pay(player: any, kind: string, amount: number): number
	return math.floor(amount * Bonus.Of(player, kind) + 0.5)
end

function Bonus.Init() end

return Bonus
