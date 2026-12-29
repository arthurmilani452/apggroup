--[[
	RebirthRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da FICHA LIMPA (Config.Rebirth), o renascer: quem já comprou tudo que a base vende paga e recomeça do zero, com um bônus de
	dinheiro para sempre. Sem serviços do Roblox: testadas no Lune (tests/rebirth_spec). `profile` é a tabela do save (a tela usa o State).
	  RebirthRules.Count(profile): number              quantas vezes já limpou a ficha (0 a Config.Rebirth.Max)
	  RebirthRules.Times(count): number                quantas vezes rende o dinheiro com essa conta (1 = nada a mais)
	  RebirthRules.Price(count): number?               quanto custa a próxima (nil: já fez todas)
	  RebirthRules.Steps(profile): { Step }            o que a próxima pede, na ordem da tela: casa, cercado, máquina e dinheiro
	  RebirthRules.Check(profile): (boolean, string?)  dá para limpar agora? senão o motivo (chave do Strings)
	  RebirthRules.Fresh(profile, default): table      os campos novos do save, todos juntos. O que não está em RESET não muda
	  RebirthRules.Apply(profile, default): (boolean, string?)  confere, monta TODOS os campos e só então escreve, sem parar no meio:
	                                                   ou o save fica inteiro como era, ou inteiro como vai ficar
	`default` é o save de quem entra pela primeira vez (Data.Default): recomeçar é voltar ao começo de todo mundo.
]]

local Config = require(script.Parent.Config)

local RebirthRules = {}

local C = Config.Rebirth

-- o que volta ao começo: o dinheiro (na mão, no cofre e no cofre da noite), a casa, o cercado, a máquina com o visual, as travas e as armas.
-- Compra com Robux, esteira, fôlego, estante, estatísticas, ranking, presentes e o resto ficam: não estão aqui
RebirthRules.Reset = table.freeze({ "Wallet", "Vault", "Night", "House", "Fence", "Farm", "MintLook", "Pistons", "Weapons" })
local ORDER = { "Farm" } -- o nível da base (Shared/LevelRules): casa e cercado sobem com ele

export type Step = { Kind: string, Have: number, Need: number, Ok: boolean }

local function number(v: any): number
	return if type(v) == "number" and v == v then v else 0
end

local function copy(v: any): any
	if type(v) ~= "table" then
		return v
	end
	local new = {}
	for k, x in v do
		new[k] = copy(x)
	end
	return new
end

function RebirthRules.Count(profile: any): number
	local box = type(profile) == "table" and profile.Rebirth
	return if type(box) == "table" then math.clamp(math.floor(number(box.Count)), 0, C.Max) else 0
end

function RebirthRules.Times(count: number): number
	return if C.Enabled then 1 + C.Bonus * math.clamp(math.floor(number(count)), 0, C.Max) else 1
end

function RebirthRules.Price(count: number): number?
	return if count < C.Max then C.Price[count + 1] else nil
end

function RebirthRules.Steps(profile: any): { Step }
	local steps: { Step } = {}
	for _, kind in ORDER do
		local have = number(profile[kind])
		table.insert(steps, { Kind = kind, Have = math.min(have, C.Need[kind]), Need = C.Need[kind], Ok = have >= C.Need[kind] })
	end
	local price = RebirthRules.Price(RebirthRules.Count(profile))
	if price then
		local have = number(profile.Wallet)
		table.insert(steps, { Kind = "Wallet", Have = math.min(have, price), Need = price, Ok = have >= price })
	end
	return steps
end

function RebirthRules.Check(profile: any): (boolean, string?)
	if not C.Enabled then
		return false, "REBIRTH_OFF"
	elseif type(profile) ~= "table" then
		return false, "REBIRTH_NOT_NOW"
	elseif RebirthRules.Price(RebirthRules.Count(profile)) == nil then
		return false, "REBIRTH_MAX"
	end
	for _, step in RebirthRules.Steps(profile) do
		if not step.Ok then
			return false, if step.Kind == "Wallet" then "NO_MONEY" else "REBIRTH_NEED"
		end
	end
	return true, nil
end

function RebirthRules.Fresh(profile: any, default: any): { [string]: any }
	local new: { [string]: any } = {}
	for _, key in RebirthRules.Reset do
		local start = default[key]
		assert(start ~= nil, "o save do começo não tem " .. key)
		new[key] = copy(start)
	end
	-- o ranking dos mais ricos soma o que ficou para trás: limpar a ficha não derruba ninguém do painel
	local box = if type(profile.Rebirth) == "table" then profile.Rebirth else {}
	new.Rebirth = { Count = RebirthRules.Count(profile) + 1, Left = number(box.Left) + math.max(0, math.floor(number(profile.Wallet) + number(profile.Vault))) }
	return new
end

function RebirthRules.Apply(profile: any, default: any): (boolean, string?)
	local ok, why = RebirthRules.Check(profile)
	if not ok then
		return false, why
	end
	local new = RebirthRules.Fresh(profile, default) -- se algo estiver errado, dá erro aqui, com o save ainda intacto
	for key, value in new do
		profile[key] = value
	end
	return true, nil
end

return RebirthRules
