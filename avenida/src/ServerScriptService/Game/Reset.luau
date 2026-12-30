--[[
	RESETAR VOLTA PARA CASA. O "Redefinir" do menu do Roblox não mata o boneco: a tela (ClientMain) manda o pedido pelo remoto Reset e quem decide é o
	servidor. Ele desfaz o que a pessoa estava fazendo, com o corpo antigo ainda no lugar, e dá um corpo novo dentro da base dela, sem espera.
	Por que não a morte de sempre do Roblox: ela zera a vida só na tela de quem pediu, e aqui o servidor prende o corpo em muita coisa (esconderijo,
	cabine da roda, nocaute, tubo do banco). A pessoa podia ficar morta só na tela dela, e era ainda uma espera de Config.Plots.ReloadDelay.
	As regras (Config.Reset):
	  - quem está com o malote o perde: ele cai onde a pessoa estava (na rua, na loja, no salão dos outros), com um aviso (RESET_BAG). Resetar nunca é uma entrega
	  - quem estava inscrito na corrida e esperava a perua sai da lista: o aviso diz isso e como voltar (RESET_RACE)
	  - quem está preso continua preso (RESET_JAILED); recusado, nada é desfeito e o respiro não gasta
	  - Rest segundos entre um e outro (RESET_WAIT)
	  - a base sempre ganha: o corpo já nasce num ponto de nascer só dela (HomeSpawn) e, por garantia, quem aparecer na praça nos primeiros Hold
	    segundos (o Roblox leva o corpo para o SpawnLocation depois do CharacterAdded) volta para casa. Vale para todo corpo novo, não só o do reset. Só
	    quem é novo no jogo volta para outro lugar: a frente do caixa do primeiro roubo, onde o Newcomer o pôs
	  Reset.Ask(player) -> (boolean, chave?)   o pedido
	  Reset.Born(player, character)            a vigia do corpo que acabou de nascer
	  Reset.Make(deps)                         as regras, sem nada do Roblox (o reset_spec.luau troca o mundo)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config)
local Registry = require(script.Parent.Registry)

local C = Config.Reset

local Reset = {}

type Undo = { any } -- { nome, (player) -> chave? }: a chave é um aviso para a pessoa, do que ela perdeu com isso
export type Deps = {
	Now: () -> number,
	Body: (player: any) -> any?, -- o corpo de agora
	Jailed: (player: any) -> boolean,
	Undo: { Undo }, -- o que solta a pessoa do que ela está fazendo, na ordem, com o corpo antigo
	Bag: (player: any) -> boolean, -- o malote cai onde ela está; true = tinha
	Outside: (player: any) -> (), -- não está mais dentro de casa nenhuma
	Load: (player: any) -> (), -- o corpo novo (espera ele ficar pronto)
	Home: (player: any) -> boolean, -- leva para o lugar de nascer da base
	Shop: (player: any) -> boolean, -- quem é novo e nasceu na loja do primeiro roubo volta para ela; false = não é o caso
	Inside: (player: any) -> boolean, -- está na base dela? (sem base, conta como sim: não há para onde levar)
	Astray: (player: any) -> boolean, -- está fora da base, no ponto de nascer da praça
	Notify: (player: any, key: string, args: { [string]: any }?) -> (),
	Wait: (seconds: number) -> (),
}

function Reset.Make(deps: Deps)
	local system = {}
	local rest: { [any]: number } = {} -- a hora em que cada um pode de novo
	local busy: { [any]: boolean } = {}

	local function try(name: string, f: (any) -> any, player: any): any
		local ok, result = pcall(f, player)
		if not ok then
			warn("[Reset] " .. name .. " falhou:", result)
		end
		return if ok then result else nil
	end

	function system.Ask(player: any): (boolean, string?)
		if busy[player] or deps.Body(player) == nil then
			return false, nil
		end
		if deps.Jailed(player) then
			deps.Notify(player, "RESET_JAILED")
			return false, "RESET_JAILED"
		end
		local now = deps.Now()
		local left = (rest[player] or now) - now
		if left > 0 then
			deps.Notify(player, "RESET_WAIT", { n = math.ceil(left) })
			return false, "RESET_WAIT"
		end
		rest[player], busy[player] = now + C.Rest, true
		local notes = {}
		for _, undo in deps.Undo do
			local note = try(undo[1], undo[2], player)
			if type(note) == "string" then
				table.insert(notes, note)
			end
		end
		local lost = try("malote", deps.Bag, player) == true -- depois de sair do esconderijo e da tirolesa: cai onde dá para pegar
		try("casa", deps.Outside, player)
		try("LoadCharacter", deps.Load, player)
		busy[player] = nil
		if not deps.Inside(player) then
			try("TeleportHome", deps.Home, player)
		end
		if lost then
			table.insert(notes, "RESET_BAG")
		end
		for _, note in notes do
			deps.Notify(player, note)
		end
		return true, nil
	end

	function system.Born(player: any, body: any)
		local till = deps.Now() + C.Hold
		while deps.Now() < till do
			deps.Wait(C.Check)
			if deps.Body(player) ~= body then
				return
			end
			if deps.Astray(player) and not deps.Shop(player) then
				deps.Home(player)
			end
		end
	end

	function system.Forget(player: any)
		rest[player], busy[player] = nil, nil
	end

	return system
end

---------------------------------------------------------------------
-- O jogo de verdade
---------------------------------------------------------------------

local system: any = nil

local function rootOf(player: any): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- chama Registry[name][what](player), se ele existe
local function call(name: string, what: string): Undo
	return { name, function(player: any)
		local module = Registry[name]
		if module and module[what] then
			module[what](player)
		end
	end }
end

-- o ponto de nascer da base: com ele é o próprio Roblox que põe o corpo em casa. Só fica ligado enquanto o corpo nasce (Neutral serve para todos)
local function homeSpawn(player: any): SpawnLocation?
	local plot = Registry.Plots and Registry.Plots.Of(player)
	local anchors = plot and plot:FindFirstChild("Anchors")
	local point = anchors and anchors:FindFirstChild("Spawn")
	if not (plot and point and point:IsA("Attachment")) then
		return nil
	end
	local old = plot:FindFirstChild("HomeSpawn")
	if old and old:IsA("SpawnLocation") then
		return old
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "HomeSpawn"
	spawn.Size, spawn.CFrame = Vector3.new(4, 0.2, 4), point.WorldCFrame
	spawn.Anchored, spawn.CanCollide, spawn.CanTouch, spawn.CanQuery, spawn.CastShadow = true, false, false, false, false
	spawn.Transparency, spawn.Duration, spawn.Neutral, spawn.Enabled = 1, 0, true, false
	spawn.Parent = plot
	return spawn
end

local function load(player: any)
	local spawn = homeSpawn(player)
	if spawn then
		spawn.Enabled = true
		player.RespawnLocation = spawn
	end
	local ok, err = pcall(player.LoadCharacter, player)
	if spawn then
		spawn.Enabled = false
	end
	if not ok then
		error(err, 0)
	end
end

local function inside(player: any): boolean
	local plots = Registry.Plots
	local plot = plots and plots.Of(player)
	return plot == nil or rootOf(player) == nil or plots.IsInside(player, plot)
end

local function astray(player: any): boolean
	local root = rootOf(player)
	local plaza = workspace:FindFirstChild("Spawn", true)
	if not (root and plaza and plaza:IsA("SpawnLocation")) or inside(player) then
		return false
	end
	return ((root.Position - plaza.Position) * Vector3.new(1, 0, 1)).Magnitude <= C.Near
end

function Reset.Ask(player: any): (boolean, string?)
	if not system then
		return false, nil
	end
	return system.Ask(player)
end

function Reset.Born(player: any, character: any)
	if system then
		system.Born(player, character)
	end
end

function Reset.OnPlayerRemoving(player: any)
	if system then
		system.Forget(player)
	end
end

function Reset.Init()
	system = Reset.Make({
		Now = os.clock,
		Body = function(player: any)
			return player.Character
		end,
		Jailed = function(player: any)
			return Registry.Jail ~= nil and Registry.Jail.IsJailed(player)
		end,
		Undo = {
			call("Escape", "Settle"), -- sai do esconderijo, do túnel e do skate, larga o roubo no meio e some para quem o perseguia
			{ "Race", function(player: any): string?
				local race = Registry.Race
				if not race then
					return nil
				end
				local waiting = player:GetAttribute("RaceIn") ~= nil and not race.IsRacing(player) -- inscrito, e a perua ainda não saiu
				race.Leave(player)
				return if waiting then "RESET_RACE" else nil
			end },
			call("Wheel", "OnPlayerRemoving"),
			call("Zipline", "Stop"),
		},
		Bag = function(player: any)
			local carry = Registry.Carry
			if not (carry and carry.IsCarrying(player)) then
				return false
			end
			carry.Drop(player, "left")
			return true
		end,
		Outside = function(player: any)
			if Registry.Home then
				Registry.Home.Gone(player)
			end
		end,
		Load = load,
		Home = function(player: any)
			return Registry.Plots ~= nil and Registry.Plots.TeleportHome(player)
		end,
		Shop = function(player: any)
			return Registry.Newcomer ~= nil and Registry.Newcomer.Again(player)
		end,
		Inside = inside,
		Astray = astray,
		Notify = function(player: any, key: string, args: { [string]: any }?)
			Registry.Remotes.NotifyPlayer(player, key, args, "bad")
		end,
		Wait = task.wait,
	})
	Registry.Remotes.Reset.OnServerEvent:Connect(function(player: Player)
		if Registry.RateLimit.Allow(player, "Reset", C.Rate) then
			Reset.Ask(player)
		end
	end)
	local Players = game:GetService("Players")
	local function hook(player: Player)
		player.CharacterAdded:Connect(function(character)
			Reset.Born(player, character)
		end)
	end
	Players.PlayerAdded:Connect(hook)
	for _, player in Players:GetPlayers() do
		hook(player)
	end
end

return Reset
