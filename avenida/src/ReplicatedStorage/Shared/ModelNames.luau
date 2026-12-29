--[[
	ModelNames (ModuleScript em ReplicatedStorage > Shared)
	Regras puras dos modelos 3D do Blender (avenida/art/blender), testadas com o Lune.

	Cada cor de um modelo do Blender vira uma MeshPart chamada "<Rótulo>_<RRGGBB>" ou "<Rótulo>_<RRGGBB>_<Material>"
	(por exemplo "Body_3D8BFF" ou "Light_2EE6D6_Neon"). Sem textura: o servidor pinta cada peça pela cor do nome.
	  ModelNames.Parse(nome)                -> (hex "RRGGBB" ou nil, nome do material ou nil)
	  ModelNames.FitScale(maior, alvo)      -> fator para o maior lado do modelo virar o alvo (1 se não der)
	  ModelNames.FitSizes(config)           -> { [nome do modelo] = maior lado em studs } das peças que cada um troca
	  ModelNames.ServerOnly(nome)           -> fica só no servidor (ServerStorage > Models3D)? As esteiras (Esteira<n>, EsteiraNova<n> e
	                                           EsteiraTema<n>), as máquinas de dinheiro (Maquina1 a Maquina15) dos níveis: cada tela recebe só as que estão nas bases; o
	                                           que é de gente (BODIES: PedCorpo e o povo da rua, os ladrões rivais, a polícia, os seguranças, os atendentes): a tela recebe os
	                                           corpos já montados (PedestrianBodies, GuardBody); e o miolo
	                                           do Banco Cofrão (o cofre por dentro, a montanha, o relógio, as pilhas, a furadeira e as peças dos
	                                           robôs): quem o entrega, quando o golpe existe, é o servidor do golpe. O DELEGADO ROBÔ, a rosquinha e
	                                           os buracos dele também: o Game/Robo os empresta às telas do aviso até ele ir embora. E os 72 degraus das armas
	                                           (ArmaTacoMadeira5): a tela recebe os que estão na mão de alguém e os que olhou na loja (Models.Show)
	  ModelNames.Redone(modelos, nome)      -> foi refeito com outro nome, ou saiu do mapa? O povo da rua de antes (Ped<Quem>, quando há Pov<Quem>), as
	                                           luminárias de antes do vidro e as bengalas continuam na lista para a versão de antes, e nesta ninguém os usa:
	                                           o Models não os carrega
	  ModelNames.Ids(modelos, nome)         -> os IDs a tentar, em ordem: o dele e o do modelo que ele refez (BEFORE). O novo ainda sem ID, ou que não
	                                           carregou, dá lugar ao de antes, com o nome dele: ninguém vê os blocos
	  ModelNames.Retry(try, cfg, sleep)     -> (ok, resultado): chama try() até dar certo, no máximo 1 + cfg.Retries vezes,
	                                           com sleep(cfg.RetryDelay), sleep(2 x RetryDelay)... entre elas (o LoadAsset do
	                                           Models, com cfg = Config.ModelsLoad e sleep = task.wait)
]]

local ModelNames = {}

-- o miolo do Banco Cofrão (com o CofraoPilha... e o CofraoRobo...). O saguão, a parede, a porta e o tubo se veem da rua: vão para todos
local BANK = { CofraoSala = true, CofraoMontanha = true, CofraoRelogio = true, CofraoFuradeira = true }

-- a peça que é só de uma pessoa: as três primeiras letras do nome dizem a turma
local BODIES = { Ped = true, Pov = true, Lad = true, Pol = true, Seg = true, Eli = true, Cas = true, Atd = true, Ven = true, Obr = true, Noe = true }

-- refeito com outro nome: [o novo] = o de antes, que entra no lugar se o novo não vier
local BEFORE: { [string]: string } = {
	PosteJardimVidro = "PosteJardim", PosteRuaVidro = "PosteRua", PosteBairroVidro = "PosteBairro", PostePraiaVidro = "PostePraia", PosteDesertoVidro = "PosteDeserto",
	PosteNobreVidro = "PosteNobre", PosteFinanceiroVidro = "PosteFinanceiro", Quintal3 = "Quintal2", Quintal4 = "Quintal3", PisoPraca2 = "PisoPraca",
}
local GONE: { [string]: boolean } = { Quintal = true, BengalaDoce = true, VaralNatal = true } -- saíram do mapa (a versão de antes ainda os usa)

local ROBO = { DelegadoRobo = true, Rosquinha = true, BuracoPe = true, Rachadura = true } -- o robô do sábado (o mini e as peças dele moram nas casas: vão para todos)

function ModelNames.Parse(name: string): (string?, string?)
	local hex, material = string.match(name, "_(%x%x%x%x%x%x)_(%a+)$")
	if hex then
		return string.upper(hex), material
	end
	hex = string.match(name, "_(%x%x%x%x%x%x)$")
	return if hex then string.upper(hex) else nil, nil
end

function ModelNames.ServerOnly(name: string): boolean
	return string.match(name, "^Esteira%d+$") ~= nil or string.match(name, "^EsteiraNova%d+$") ~= nil or string.match(name, "^EsteiraTema%d+$") ~= nil or string.match(name, "^Maquina%d+$") ~= nil
		or BODIES[string.match(name, "^(%u%l%l)%u") or ""] == true or BANK[name] == true or string.match(name, "^CofraoPilha%u") ~= nil or string.match(name, "^CofraoRobo%u") ~= nil or ROBO[name] == true
		or string.match(name, "^Pol2%u") ~= nil -- a tropa nova (Config.TroopLook)
		or (string.match(name, "^Arma%u%a+%d$") ~= nil and string.match(name, "^ArmaSoco") == nil) -- os degraus das armas (a luva do Soco é cada tela que prende na mão)
end

function ModelNames.Redone(models: { [string]: number }, name: string): boolean
	local who = string.match(name, "^Ped(%u%w*)$")
	if who and models["Pov" .. who] ~= nil or GONE[name] then
		return true
	end
	for new, old in BEFORE do
		if old == name then
			return models[new] ~= nil
		end
	end
	return false
end

function ModelNames.Ids(models: { [string]: number }, name: string): { number }
	local ids: { number } = {}
	for _, one in { name, BEFORE[name] or name } do
		local id = models[one]
		if type(id) == "number" and id > 0 and not table.find(ids, id) then
			table.insert(ids, id)
		end
	end
	return ids
end

function ModelNames.FitScale(longest: number, target: number): number
	if not (longest > 0 and target > 0) or longest ~= longest or target ~= target then
		return 1
	end
	return target / longest
end

local function longestOf(size: { number }): number
	return math.max(size[1], size[2], size[3])
end

-- O maior lado de cada modelo do Blender no jogo é o da peça que ele troca (as armas o WeaponBuilder ajusta;
-- a Caixa o Shops ajusta pelo Register; os decodificadores ainda não aparecem no mapa).
function ModelNames.FitSizes(config: any): { [string]: number }
	local sizes: { [string]: number } = {
		Cofre = longestOf(config.PlotLook.Vault.Size),
		Malote = longestOf(config.Carry.BagSize),
	}
	return sizes
end

function ModelNames.Retry(try: () -> (boolean, any), cfg: any, sleep: (number) -> ()): (boolean, any)
	local ok, result = try()
	local delay = cfg.RetryDelay
	for _ = 1, cfg.Retries do
		if ok then
			break
		end
		sleep(delay)
		delay *= 2
		ok, result = try()
	end
	return ok, result
end

return ModelNames
