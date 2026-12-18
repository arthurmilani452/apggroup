--[[
	Chase (servidor): o ÚNICO dono do atributo Chased do jogador (parte C, Task 2; decisão C-4 do plano
	2026-12-18-avenida-fase3-parteC-policia; a D-5 da parte D deixou o atributo com o Guards, que agora só informa).
	Cada fonte que persegue gente (hoje "guards"; a "police" a partir da Task 4) informa, a cada passo da IA dela, o conjunto
	de quem está perseguindo. O jogador fica Chased enquanto QUALQUER fonte o perseguir; só desliga quando nenhuma persegue.
	Quem lê o atributo (Cutscenes, HeistRules pelo cliente) não muda.
	  • Chase.Report(source, chased)      troca o conjunto daquela fonte e reescreve o Chased pela união das fontes
	  • Chase.Clear(source)               a fonte parou de vez: o conjunto dela some
	  • Chase.OnPlayerRemoving(player)    tira o jogador de todas as fontes
	  • Chase.Union(sets)                 a conta pura (testada no Lune): a união de conjuntos { [chave]: boolean }
	Só mexe no atributo de quem entrou ou saiu da união (nada de varrer todos os jogadores a cada passo). Os serviços do
	Roblox não são pedidos ao carregar: o módulo carrega no Lune.
]]

local Chase = {}

local sources: { [string]: { [any]: boolean } } = {} -- fonte -> quem ela persegue (uma cópia: a fonte pode limpar a dela)
local written: { [any]: boolean } = {} -- quem está com Chased ligado por este módulo agora

-- a união de conjuntos { [chave]: boolean }: só entra quem está com true
function Chase.Union(sets: { { [any]: boolean } }): { [any]: boolean }
	local out: { [any]: boolean } = {}
	for _, set in sets do
		for key, on in set do
			if on == true then
				out[key] = true
			end
		end
	end
	return out
end

local function refresh()
	local list = {}
	for _, set in sources do
		table.insert(list, set)
	end
	local union = Chase.Union(list)
	for player in union do
		if written[player] ~= true then
			written[player] = true
			pcall(function()
				player:SetAttribute("Chased", true)
			end)
		end
	end
	for player in written do
		if union[player] ~= true then
			written[player] = nil
			pcall(function()
				player:SetAttribute("Chased", false)
			end)
		end
	end
end

function Chase.Report(source: string, chased: { [any]: boolean })
	local copy: { [any]: boolean } = {}
	for player, on in chased do
		if on == true then
			copy[player] = true
		end
	end
	sources[source] = copy
	refresh()
end

function Chase.Clear(source: string)
	sources[source] = nil
	refresh()
end

function Chase.OnPlayerRemoving(player: any)
	for _, set in sources do
		set[player] = nil
	end
	written[player] = nil
end

function Chase.Init() end

return Chase
