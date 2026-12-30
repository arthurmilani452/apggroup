--[[
	ModelFeed (tela): guarda os modelos que o servidor manda com a pessoa já jogando (Game/ModelFeed) no ReplicatedStorage > Models3D desta tela, onde todo
	mundo já os procura. Quem pediu um modelo antes de ele chegar mostrou a versão de peças, como quando o Roblox demora a entregar um.
	  ModelFeed.Start()        começa quando ninguém está vendo a abertura: quem é novo, Wait s depois de o boneco aparecer; quem já jogou, no título
	  ModelFeed.Whole(model)   as peças dele já chegaram todas?
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local ModelFeed = {}
local player = Players.LocalPlayer

function ModelFeed.Whole(model: Instance): boolean
	return #model:GetDescendants() + 1 >= (tonumber(model:GetAttribute("Whole")) or math.huge)
end

-- guarda o que veio na caixa; devolve os nomes dos que não chegaram inteiros a tempo (o servidor manda de novo)
local function keep(box: Instance, store: Instance): { string }
	local F = Config.ModelFeed
	local left = F.Patience
	local taken: { [Instance]: boolean } = {}
	local count = tonumber(box:GetAttribute("Count")) or 0
	local done = 0
	while done < count and left > 0 and box.Parent do
		for _, model in box:GetChildren() do
			if not taken[model] and ModelFeed.Whole(model) then
				taken[model] = true
				done += 1
				if not store:FindFirstChild(model.Name) then
					local copy = model:Clone() -- a do servidor vai embora com a caixa
					copy:SetAttribute("Whole", nil)
					copy.Parent = store
				end
				task.wait() -- um por quadro: a pessoa está jogando
			end
		end
		if done < count then
			left -= math.min(task.wait(0.1), 0.2) -- (o celular que dormiu no meio não gasta a paciência toda de uma vez)
		end
	end
	local missing = {}
	for _, model in box:GetChildren() do
		if not taken[model] then
			table.insert(missing, model.Name)
		end
	end
	return missing
end

function ModelFeed.Start()
	local F = Config.ModelFeed
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("ModelFeed", 20)
	local store = ReplicatedStorage:WaitForChild("Models3D", 60)
	local gui = player:WaitForChild("PlayerGui")
	if not (remote and store) then
		return
	end
	while player:GetAttribute("Loaded") ~= true or player:GetAttribute("TitleStage") == nil do
		task.wait(0.5)
	end
	if player:GetAttribute("Tutorial") == 0 then -- a abertura: nada disputa o quadro com ela (o boneco já nasceu atrás da cena, e a lição já andou: não servem de sinal)
		while player:GetAttribute("Landed") ~= true and (gui:FindFirstChild("AvenidaTitle") or not player.Character) do
			task.wait(0.5)
		end
		task.wait(F.Wait)
	end
	gui.ChildAdded:Connect(function(box)
		if box.Name == F.Box then
			local missing = keep(box, store)
			store:SetAttribute("Stock", (tonumber(store:GetAttribute("Stock")) or 0) + 1) -- (ModelStore.Stock)
			task.wait(F.Gap)
			remote:FireServer(box:GetAttribute("Turn"), missing)
		end
	end)
	remote:FireServer(0)
end

return ModelFeed
