--[[
	ModelFeed: os modelos que a tela só usa mais tarde (ModelNames.Late) chegam com a pessoa já jogando. No ReplicatedStorage eles eram a maior parte do que
	o aparelho baixava antes de o jogo começar.
	Vão numa caixa por vez (uma ScreenGui apagada no PlayerGui, que só replica para o dono), até Parts peças em cada uma. A tela copia o que veio para o
	ReplicatedStorage > Models3D dela e pede a próxima: quem tem internet lenta recebe devagar, sem travar o resto. Só enfeite: nada aqui muda dinheiro ou save.
	  Remotes.ModelFeed (jogador -> servidor): (n, faltou) = já guardei a caixa n, manda outra (0 = pode começar); faltou = os nomes que não chegaram inteiros:
	                                           vão de novo, até Again vezes cada um
	Se neste servidor ninguém devolveu caixa nenhuma e uma está parada há Give s, o caminho não funciona: os modelos vão para o ReplicatedStorage de todos, como
	era antes. Depois que uma voltou, o caminho funciona, e quem não responde fica só sem os enfeites.
	  ModelFeed.Make(deps) -> { Ask(player, n, faltou), Came(nome), Leave(player), Check() }   as contas, para os testes
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local ModelNames = require(ReplicatedStorage.Shared.ModelNames)
local Registry = require(script.Parent.Registry)

local ModelFeed = {}

type State = { Turn: number, Given: { [string]: boolean }, Sent: { string }, Again: { [string]: number }, Box: any, At: number, Start: number, Done: boolean, Told: boolean }
export type Deps = {
	Now: () -> number,
	Names: { string }, -- na ordem em que vão
	Find: (name: string) -> any, -- o modelo, ou nil se ainda não carregou
	Parts: (model: any) -> number,
	Send: (player: any, turn: number, models: { any }) -> any, -- põe uma caixa com cópias na tela dele; devolve a caixa
	Drop: (box: any) -> (),
	Done: (player: any, seconds: number, boxes: number) -> (),
	Everyone: () -> (), -- desiste das caixas: tudo para todos
}

function ModelFeed.Make(deps: Deps)
	local F = Config.ModelFeed
	local states: { [any]: State } = {}
	local open = false -- já foi tudo para todos
	local works = false -- uma caixa já voltou neste servidor
	local feed = {}

	local function send(player: any, state: State)
		local models, parts = {}, 0
		state.Sent = {}
		for _, name in deps.Names do
			if state.Given[name] then
				continue
			end
			local model = deps.Find(name)
			local size = if model then deps.Parts(model) else 0
			if model and (#models == 0 or parts + size <= F.Parts) then
				table.insert(models, model)
				parts += size
				state.Given[name] = true
				table.insert(state.Sent, name)
			end
			if parts >= F.Parts then
				break
			end
		end
		state.Done = #models == 0
		if state.Done then
			if not state.Told then
				state.Told = true
				deps.Done(player, deps.Now() - state.Start, state.Turn)
			end
			return
		end
		state.Turn += 1
		state.At = deps.Now()
		state.Box = deps.Send(player, state.Turn, models)
	end

	function feed.Ask(player: any, turn: any, missing: any)
		local state = states[player]
		if open or type(turn) ~= "number" then
			return
		elseif not state then
			if turn ~= 0 then
				return
			end
			state = { Turn = 0, Given = {}, Sent = {}, Again = {}, Box = nil, At = 0, Start = deps.Now(), Done = false, Told = false }
			states[player] = state
		elseif turn ~= state.Turn or not state.Box then
			return -- repetido, ou de uma caixa que não existe
		else
			works = true
			for _, name in state.Sent do -- só vale o que foi mesmo nesta caixa
				if type(missing) == "table" and table.find(missing, name) and (state.Again[name] or 0) < F.Again then
					state.Again[name] = (state.Again[name] or 0) + 1
					state.Given[name] = nil :: any
				end
			end
		end
		if state.Box then
			deps.Drop(state.Box)
			state.Box = nil
		end
		send(player, state)
	end

	-- um modelo que o Roblox demorou a entregar ao servidor: quem já tinha recebido tudo recebe mais este
	function feed.Came(name: string)
		if open or not table.find(deps.Names, name) then
			return
		end
		for player, state in states do
			if state.Done then
				send(player, state)
			end
		end
	end

	function feed.Leave(player: any)
		local state = states[player]
		states[player] = nil
		if state and state.Box then
			deps.Drop(state.Box)
		end
	end

	function feed.Check()
		for _, state in states do
			if not open and not works and state.Box and deps.Now() - state.At > F.Give then
				open = true
				for _, one in states do
					if one.Box then
						deps.Drop(one.Box)
						one.Box = nil
					end
				end
				deps.Everyone()
				return
			end
		end
	end

	return feed
end

local function countParts(model: Instance): number
	return #model:GetDescendants() + 1
end

function ModelFeed.Init()
	local names = ModelNames.LateList(Config.Models)
	local store = ServerStorage:WaitForChild("Models3D", 10) :: Instance
	local feed = ModelFeed.Make({
		Now = os.clock,
		Names = names,
		Find = function(name)
			return store:FindFirstChild(name)
		end,
		Parts = countParts,
		Send = function(player, turn, models)
			local box = Instance.new("ScreenGui") -- (uma pasta solta some quando o boneco renasce; esta não)
			box.Name, box.ResetOnSpawn, box.Enabled = Config.ModelFeed.Box, false, false
			box:SetAttribute("Turn", turn)
			for _, model in models do
				local copy = model:Clone()
				copy:SetAttribute("Whole", countParts(copy)) -- as peças chegam uma a uma: a tela espera estarem todas
				copy.Parent = box
			end
			box:SetAttribute("Count", #models)
			box.Parent = player:FindFirstChild("PlayerGui")
			return box
		end,
		Drop = function(box)
			box:Destroy()
		end,
		Done = function(player, seconds, boxes)
			if Registry.Analytics then
				Registry.Analytics.Entry(player, "Rest", seconds)
			end
			if boxes == 0 then
				warn("[ModelFeed] nenhum modelo para mandar")
			end
		end,
		Everyone = function()
			warn("[ModelFeed] a caixa não voltou: os modelos vão para todos")
			for _, name in names do
				if Registry.Models then
					Registry.Models.Show(name)
				end
				task.wait(Config.ModelFeed.Gap)
			end
		end,
	})
	Registry.Remotes.ModelFeed.OnServerEvent:Connect(function(player: Player, turn: any, missing: any)
		if Registry.RateLimit.Allow(player, "ModelFeed", Config.ModelFeed.Rate) then
			feed.Ask(player, turn, missing)
		end
	end)
	store.ChildAdded:Connect(function(model)
		task.defer(feed.Came, model.Name) -- (adiado um quadro: o Models ainda pinta o modelo logo depois de pô-lo na pasta)
	end)
	Players.PlayerRemoving:Connect(feed.Leave)
	task.spawn(function()
		while true do
			task.wait(5)
			feed.Check()
		end
	end)
end

return ModelFeed
