--[[
	NextSources (ModuleScript em StarterPlayer > StarterPlayerScripts): põe os prêmios das novidades na fila da linha do PRÓXIMO PRÊMIO (NextPrize.Source):
	a entrega marcada, o primeiro roubo do dia em dobro, o próximo tesouro, a velocidade que falta para a zona seguinte, a senha do dia, a obra do túnel, as portas que faltam para ser dono da zona e, na volta de um dia novo, o que espera a pessoa, um por vez
	(Tomorrow.Prizes: o cofre da noite, o carimbo, a mala, o Noel e a vingança). As contas moram no Shared (NextMore, CardRules.Line). O baú da
	quadrilha não está aqui: o GangPanel o liga sozinho.
	Cada uma entra sozinha: a que não carregar fica de fora e as outras continuam.
	  NextSources.Start(NextPrize)      - uma vez, depois do NextPrize.Start
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local NextMore = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("NextMore"))

local NextSources = {}

function NextSources.Start(line: any)
	local function add(name: string, module: string?, make: (any) -> (any) -> any)
		task.spawn(function()
			local ok, err = pcall(function()
				line.Source(name, make(if module then require(script.Parent:WaitForChild(module)) :: any else nil))
			end)
			if not ok then
				warn("[NextSources]", name, "ficou de fora:", err)
			end
		end)
	end
	add("Cartao", "CardFX", function(card)
		return card.Prize
	end)
	add("Amanha", "Tomorrow", function(tomorrow)
		return tomorrow.Prizes
	end)
	add("Marcada", nil, function()
		return function(x)
			return NextMore.Mark(x.Snapshot, x.Pace)
		end
	end)
	add("Dobro", nil, function()
		return function(x)
			return NextMore.Double(x.Snapshot, x.Pace)
		end
	end)
	add("Tesouro", nil, function()
		return function(x)
			return NextMore.Treasure(x.Snapshot, x.Pace)
		end
	end)
	add("Velocidade", nil, function()
		return function(x)
			return NextMore.Speed(x.Snapshot)
		end
	end)
	add("Senha", nil, function()
		return function(x)
			return NextMore.Code(x.Snapshot, x.Pace)
		end
	end)
	add("Tunel", nil, function()
		return function(x)
			return NextMore.Tunnel(x.Snapshot, x.Pace, x.Now)
		end
	end)
end

return NextSources
