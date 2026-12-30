--[[
	ROUBE A AVENIDA - script principal do servidor (Script "Main" em ServerScriptService).
	Liga os módulos da pasta "Game" e cuida da entrada/saída dos jogadores.
	Pra ajustar o jogo, mexa em ReplicatedStorage > Shared > Config.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Locale = require(ReplicatedStorage.Shared.Locale)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local GameFolder = script.Parent:WaitForChild("Game")
local Registry = require(GameFolder.Registry)

Registry.Remotes = require(GameFolder.Remotes)
Registry.Data = require(GameFolder.Data)
Registry.RateLimit = require(GameFolder.RateLimit)

-- quando cada um entrou: os modelos demoram uns segundos a carregar, e quem abriu o servidor já está esperando (Game/Analytics)
Registry.Joined = {}
local function arrived(player: Player)
	Registry.Joined[player] = Registry.Joined[player] or os.clock()
end
Players.PlayerAdded:Connect(arrived)
for _, player in Players:GetPlayers() do
	arrived(player)
end

Players.CharacterAutoLoads = false -- o jogo decide quando cada um nasce (depois do título)

-- Sistemas que ligam sozinhos (cada tarefa nova acrescenta o nome aqui). Se um der erro, os outros continuam.
-- Models vem primeiro: carrega os modelos 3D em Models3D antes de alguém montar terreno, malote ou arma.
-- Natal (só na época do evento) entre o Models, que deixa a árvore pronta, e o Swaps, que troca as âncoras que ele muda.
-- PlazaMonth (o tema do mês na praça) no mesmo lugar do Natal e pela mesma razão; no Natal ele não faz nada.
-- TerrainBuilder monta o chão (grama, areia, mar) antes de qualquer jogador nascer.
-- ShopStock (o estoque da rodada) liga antes do Shops, que confere e gasta o estoque em cada roubo.
-- Loot (os itens das vitrines) depois do ShopStock, de quem recebe a virada da rodada; o alarme e o malote ele pega no Registry na hora.
-- Hacker (as travas da vitrine do Lendário) depois do Loot, de quem recebe as vitrines, e do Shops, de quem usa o alarme.
-- Museum (o golpe do Museu do Sol) depois do Shops, de quem usa o alarme, a espera e o aviso do roubo.
-- Escape (a fuga: fumaça, casca, skate, esconderijos) depois da Police e do Guards, que perguntam a ele quem está sumido.
-- Treadmill (a esteira de cada base) depois do Plots e do Economy: o Plots.Rebuild a religa e ela usa o Economy.applyMovement.
-- Bonus (quantas vezes mais rende o dinheiro de cada um) antes do Economy e do Carry, que perguntam a ele na hora de pagar.
-- Ranking (a lista do canto e o Top 10) logo depois do Economy, de quem recebe cada mudança do dinheiro.
-- NightVault (o cofre da noite) depois do Economy, que o chama ao carregar o save e no State.
-- Missions (as missões do dia e o cartão de 7 carimbos) depois do Tutorial: só entra quem já terminou.
-- Newcomer (o começo de quem é novo: o turbo e as notas do caminho) depois do Tutorial, do Plots e do Economy, com quem fala.
-- Home (a casa por dentro de cada base) depois do Invasion: na saída do dono a invasão paga quem está na base antes de a casa pôr todos na rua.
-- NoteRain (as notas no chão que os eventos soltam para cada um: o carro-forte e a chuva de dinheiro) depois do Economy, do Bonus e do Ranking, por quem paga.
-- Armored (o carro-forte de cada 10 minutos) depois do NoteRain, que solta o prêmio; quem bate nele é o Combat, que pergunta onde ele está.
-- Clima (o clima maluco de cada 10 minutos) depois do NoteRain, que solta as notas da chuva de dinheiro; os Guards e a Police perguntam a ele.
-- Cofrao (o golpe do Banco Cofrão, na zona 6) depois do Shops, do Guards e do Escape: o alarme, os robôs e o par de bueiros são deles.
-- Store (a loja de Robux) depois do Escape, de quem pinta o skate, e do Economy, que manda o que o jogador tem.
local SYSTEMS: { string } = { "Models", "Natal", "PlazaMonth", "Swaps", "Analytics", "TerrainBuilder", "Plots", "Bonus", "Economy", "Ranking", "NightVault", "Trophies", "Rebirth", "Treadmill", "Carry", "ShopStock", "Loot", "Shops", "Museum", "ShopDoors", "Hacker", "Combat", "Chase", "Guards", "Police", "Escape", "Cofrao", "Store", "PedestrianBodies", "Invasion", "Home", "Tutorial", "Missions", "Newcomer", "NoteRain", "Clima", "Armored", "Trampolines", "Zipline", "Feedback" }
-- Malas (as malas trancadas e a bancada do Zé Gazua) depois do Home: o botão dela fica dentro de cada casa.
table.insert(SYSTEMS, "Malas")
-- Floors (os andares por dentro da base: o elevador e o monte de cada minério) depois do Home, que leva e traz, e do Invasion, de quem são as regras de quem rouba
table.insert(SYSTEMS, "Floors")
table.insert(SYSTEMS, "Tunnel") -- o túnel da casa e o alçapão do Doutor Tatu, depois do Home (o botão fica no salão) e do Escape (quem leva o corpo)
table.insert(SYSTEMS, "Puddles") -- as poças da Cidade Neon em que o policial escorrega, depois da Police, que deita e levanta ele
table.insert(SYSTEMS, "Maze") -- o labirinto do Bairro Nobre: a Police e os Guards perguntam a ele o que a cerca esconde e por onde se passa
-- HomeGuards (o cachorro e o segurança de cada casa) depois do Home, do Guards, a quem ele empresta o corpo do segurança, e do Chase
table.insert(SYSTEMS, "HomeGuards")
-- Race (a corrida da avenida de cada meia hora) por último: põe as pessoas na largada e conta a quem as procurava, segurava ou carregava.
table.insert(SYSTEMS, "Race")
-- Train (o trem do Deserto: a porta que bate na cara da polícia) depois do Chase, da Police e do Guards, a quem ele pergunta quem persegue.
table.insert(SYSTEMS, "Train")
table.insert(SYSTEMS, "Wheel") -- a Roda das Frutas, a roda-gigante da Praia: pergunta a todos os outros se a pessoa pode subir
table.insert(SYSTEMS, "Revenge") -- a vingança: o Invasion e o Carry contam a ela quem roubou quem e o que chegou em casa
table.insert(SYSTEMS, "Jail") -- a delegacia: quem a polícia derruba com malote vai para a cela, e o malote fica apreendido até ela decidir
-- Robo: o DELEGADO ROBÔ dos sábados, que toma o lugar de um carro-forte. Depois do Combat, que pergunta onde ele está
table.insert(SYSTEMS, "Robo")
-- DiscordInfo (o recado que o robô do Discord oficial lê) antes da DailyCode, que conta a ele a senha de cada dia.
table.insert(SYSTEMS, "DiscordInfo")
-- DailyCode (a senha do dia: o porco-cofre da praça) depois do NoteRain, que solta as moedas, do Plots e do Economy, com quem fala.
table.insert(SYSTEMS, "DailyCode")
table.insert(SYSTEMS, "Cards") -- o cartão do ladrão: a marca de quem roubou por último na porta de cada loja. O Shops, o Hacker, a Missions, o Escape e o Carry o avisam
table.insert(SYSTEMS, "Gangs") -- as quadrilhas: depois do Ranking, que cria a pasta onde o painel da praça lê
table.insert(SYSTEMS, "Tomorrow") -- o amanhã: a mala da terceira entrega (o Carry chama) e os dias de quem volta
table.insert(SYSTEMS, "Bedtime") -- o boa noite: como o dia de cada um começou, e o cartão de HOJE e AMANHÃ
table.insert(SYSTEMS, "Gifts") -- os doze presentes por tempo de jogo de cada dia, que o pombo-correio traz
table.insert(SYSTEMS, "Friends") -- o chamar amigo: quem é amigo de quem aqui (o Bonus pergunta a ele) e o prêmio do amigo novo
table.insert(SYSTEMS, "Club") -- a comunidade (o grupo do Roblox) e o lembrete de curtir: o Bonus e o Carry perguntam a ele; ele só pergunta ao Roblox quando a tela avisa
table.insert(SYSTEMS, "Haul") -- a entrega premiada (mão quente, entrega marcada e o dobro do dia): quem chama é o Carry
table.insert(SYSTEMS, "RareArms") -- as armas raras: o Carry pergunta a ele a cada entrega, e o Combat, que cara tem cada arma
table.insert(SYSTEMS, "Rivals") -- os ladrões rivais, com pouca gente no servidor: depois de todos com quem falam (as lojas, o malote, a invasão, os guardas da casa)
table.insert(SYSTEMS, "Neighbors") -- os vizinhos: a casa de quem está fora do jogo nas vagas vazias. Depois de todos com quem fala (os terrenos, a invasão, a casa, a vingança)
table.insert(SYSTEMS, "Gfx") -- a lembrança dos gráficos leves de cada aparelho (quem mede é a tela)
table.insert(SYSTEMS, "Album") -- o álbum de figurinhas: o Carry pergunta quanto o item paga a mais e conta a ele o que foi para a estante
table.insert(SYSTEMS, "Indoors") -- o teto de velocidade dentro das lojas e da casa: mede as lojas e pede ao Economy para refazer a de quem entra ou sai
table.insert(SYSTEMS, "Rides") -- os veículos que as taças da corrida abrem: a Race dá as taças, e o Escape pergunta a ele de quem é a tecla do skate
table.insert(SYSTEMS, "Hands") -- quem está com o dedo em qual botão: a tela dos outros faz o gesto dessa pessoa com isso
-- Crown e Tap (a disputa: a coroa da avenida e o gato da máquina) depois do Bonus, do Economy, do Carry e do Invasion, que perguntam a eles
table.insert(SYSTEMS, "Crown")
table.insert(SYSTEMS, "Tap")
table.insert(SYSTEMS, "Treasures") -- os tesouros da frente da base: o Carry pergunta a ele na entrega, e o Economy quanto rendem
table.insert(SYSTEMS, "ModelFeed") -- os modelos que a tela só usa mais tarde chegam com a pessoa já jogando: depois do Models, que os carrega
table.insert(SYSTEMS, "Admin") -- o painel do dono: recado, banimento e VIP de presente, que ele soma ao comprado no Store
table.insert(SYSTEMS, "Reset") -- resetar volta para casa: por último, porque desfaz o que os outros começaram (e o PlayerRemoving dele não solta nada)
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		Registry[name].Init()
	end)
	if not ok then
		warn("[Main] " .. name .. ".Init falhou:", err)
	end
end

-- quem já saiu da tela de título (o cliente avisa pelo TitleDone)
local titleDone: { [Player]: boolean } = {}
Registry.Remotes.TitleDone.OnServerEvent:Connect(function(player: Player)
	if not Registry.RateLimit.Allow(player, "TitleDone", Config.Plots.TitleDoneRate) then
		return
	end
	titleDone[player] = true
	-- o primeiro State pode ter saído antes do cliente existir: manda de novo agora
	if Registry.Economy then
		local ok, err = pcall(Registry.Economy.Push, player)
		if not ok then
			warn("[Main] Economy.Push falhou:", err)
		end
	end
end)

local function onCharacter(player: Player, character: Model)
	if Registry.Economy then
		task.defer(Registry.Economy.Push, player)
	end
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not humanoid or not root then
		return
	end
	local profile = Registry.Data.Get(player)
	local data = if profile then profile.Data else {}
	local maxStamina = Formulas.MaxStamina(data.Stamina or 0, LevelRules.Level(data))

	-- a esteira dá a velocidade (parte D, D-1); nível ruim ou ausente conta como 0 (TreadmillRules.Speed)
	-- e a base, do nível 11 em diante, dá um tantinho a mais (SpeedGate.Legs): a mesma conta do Economy.applyMovement
	local legs = SpeedGate.Legs(data)
	local baseSpeed = legs
	if Registry.Newcomer then
		baseSpeed = Registry.Newcomer.Speed(player, baseSpeed) -- até a primeira entrega, a do começo
	end
	local free = baseSpeed * (if Registry.Store then Registry.Store.SpeedTimes(player) else 1) -- o turbo da loja: em dobro sem o malote
	humanoid.WalkSpeed = free
	humanoid.UseJumpPower = true
	humanoid.JumpPower = Config.Player.JumpPower
	humanoid.RequiresNeck = false
	humanoid.BreakJointsOnDeath = false
	humanoid.MaxHealth = math.huge -- ninguém morre por dano (Violência Leve); o fôlego é o atributo Stamina
	humanoid.Health = math.huge

	local plots = Registry.Plots
	character:SetAttribute("MaxStamina", maxStamina)
	character:SetAttribute("Stamina", maxStamina)
	character:SetAttribute("Knocked", false)
	character:SetAttribute("Carrying", 0)
	character:SetAttribute("FreeWalkSpeed", free)
	character:SetAttribute("BaseWalkSpeed", baseSpeed)
	character:SetAttribute("Legs", legs) -- a polícia corre conforme elas (SpeedGate.Chase), desde a primeira perseguição
	character:SetAttribute("SpeedLevel", if type(data.Treadmill) == "table" then data.Treadmill.Level else 0) -- o efeito do pé (Stride)
	character:SetAttribute("Plot", if plots then plots.IndexOf(player) or 0 else 0)
	if plots and not (Registry.Newcomer and Registry.Newcomer.Birth(player)) then -- quem é novo nasce na loja, na frente do caixa
		plots.TeleportHome(player)
	end

	-- se o Humanoid morrer mesmo assim (botão Reset), cria o personagem de novo
	humanoid.Died:Connect(function()
		task.delay(Config.Plots.ReloadDelay, function()
			if player.Parent and player.Character == character then
				player:LoadCharacter()
			end
		end)
	end)
end

-- roda um passo da entrada; um erro só avisa no Output (o jogador nasce mesmo assim)
local function step(name: string, fn: (...any) -> ...any, ...: any): (boolean, any)
	local ok, result = pcall(fn, ...)
	if not ok then
		warn("[Main] " .. name .. " falhou:", result)
	end
	return ok, result
end

local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)

	local profile = Registry.Data.Load(player)
	if not player.Parent then
		if profile.CanSave then
			Registry.Data.Save(player, true)
		end
		Registry.Data.Remove(player)
		return
	end
	if not profile.CanSave and not RunService:IsStudio() then
		player:Kick(Locale.For(player, "SAVE_FAILED_KICK"))
		return
	end
	if Registry.Tomorrow then
		step("Tomorrow.OnLoaded", Registry.Tomorrow.OnLoaded, player) -- é um dia novo para ele? Antes da Economy, que troca o LastSeen
	end
	if Registry.Haul then
		step("Haul.OnLoaded", Registry.Haul.OnLoaded, player) -- as entregas marcadas que já ficaram para trás não pagam mais
	end
	if Registry.Bedtime then
		step("Bedtime.OnLoaded", Registry.Bedtime.OnLoaded, player) -- o dia dele começa a contar aqui, com o que a máquina fez enquanto ele dormia
	end
	if Registry.Economy then
		if Registry.Treasures then
			step("Treasures.OnLoaded", Registry.Treasures.OnLoaded, player) -- antes do Economy: os tesouros também rendem com a pessoa fora
		end
		step("Economy.OnLoaded", Registry.Economy.OnLoaded, player) -- farm offline (antes de qualquer save mexer no LastSeen)
	end
	if Registry.Rebirth then
		step("Rebirth.OnLoaded", Registry.Rebirth.OnLoaded, player) -- quem já limpou a ficha aparece de ouro
	end
	if Registry.Tutorial then
		-- passo salvo vira o atributo Tutorial (a tela escolhe o voo do título por ele) antes de avisar que carregou
		step("Tutorial.OnLoaded", Registry.Tutorial.OnLoaded, player)
	end
	if Registry.Missions then
		Registry.Missions.OnLoaded(player) -- depois do Tutorial, que diz quem já terminou
	end
	if Registry.Gifts then
		Registry.Gifts.OnLoaded(player) -- o relógio dos presentes de hoje começa agora (ou continua de onde parou)
	end
	if Registry.Friends then
		Registry.Friends.OnLoaded(player) -- veio por um convite? Depois do Tutorial, que diz se ele é novo
	end
	if Registry.Gfx then
		step("Gfx.OnLoaded", Registry.Gfx.OnLoaded, player) -- o aparelho dele já precisou dos gráficos leves? Antes do Loaded, que a tela espera
	end
	if Registry.Store then
		task.spawn(step, "Store.OnLoaded", Registry.Store.OnLoaded, player) -- pergunta ao Roblox: não segura a entrada
	end
	if Registry.Admin then
		step("Admin.OnLoaded", Registry.Admin.OnLoaded, player) -- é o dono do jogo? Tem VIP de presente? Também não espera a resposta
	end
	if Registry.Gangs then
		Registry.Gangs.OnLoaded(player) -- a ficha do bando vem em outra thread
	end
	if Registry.Neighbors then
		Registry.Neighbors.OnLoaded(player) -- a casa dele, se estava aqui de vizinha, vai embora antes de ele ganhar o terreno
	end
	player:SetAttribute("Loaded", true)

	local plots = Registry.Plots
	if plots then
		local ok, plotIndex = step("Plots.Assign", plots.Assign, player)
		if ok and not plotIndex then
			player:Kick(Locale.For(player, "SERVER_FULL")) -- só quando não sobrou terreno (não num erro)
			return
		end
		if not ok then
			-- erro no meio da montagem: se o terreno chegou a ser dado, nasce nele; senão no Spawn da praça
			local _, index = step("Plots.IndexOf", plots.IndexOf, player)
			plotIndex = index
			warn("[Main] " .. player.Name .. " entra " .. (if plotIndex then "no terreno " .. plotIndex else "no Spawn da praça"))
		end
		if plotIndex then
			player:SetAttribute("Plot", plotIndex) -- o voo do título termina no terreno do jogador
		end
		-- o personagem só nasce depois do título (ou do tempo limite)
		local started = os.clock()
		while not titleDone[player] and player.Parent and os.clock() - started < Config.Plots.TitleTimeout do
			task.wait(0.1)
		end
	else
		warn("[Main] Plots indisponível: criando o personagem no ponto padrão")
	end
	if player.Parent then
		step("LoadCharacter", function()
			player:LoadCharacter()
		end)
		if Registry.Store then
			step("Store.OnReady", Registry.Store.OnReady, player)
		end
	end
end

local function onPlayerRemoving(player: Player)
	-- ganchos de saída dos sistemas (ex.: o malote cai onde o jogador estava), antes de salvar e soltar o terreno
	for _, name in SYSTEMS do
		local system = Registry[name]
		if system and type(system.OnPlayerRemoving) == "function" then
			local ok, err = pcall(system.OnPlayerRemoving, player)
			if not ok then
				warn("[Main] " .. name .. ".OnPlayerRemoving falhou:", err)
			end
		end
	end
	Registry.Data.Save(player, true)
	if Registry.Plots then
		Registry.Plots.Release(player)
	end
	Registry.Data.Remove(player)
	titleDone[player] = nil
end

Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(onPlayerRemoving)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayerAdded, player)
end

-- Salva todo mundo de tempos em tempos
task.spawn(function()
	while true do
		task.wait(60)
		for _, player in Players:GetPlayers() do
			task.spawn(Registry.Data.Save, player)
		end
	end
end)

-- Salva quando o servidor fecha
game:BindToClose(function()
	-- quem ainda deve dinheiro a alguém paga antes (a senha do dia: as moedas no chão); nenhum pode esperar nada
	for _, name in SYSTEMS do
		local system = Registry[name]
		if system and type(system.OnClosing) == "function" then
			local ok, err = pcall(system.OnClosing)
			if not ok then
				warn("[Main] " .. name .. ".OnClosing falhou:", err)
			end
		end
	end
	local pending = 0
	for _, player in Players:GetPlayers() do
		pending += 1
		task.spawn(function()
			Registry.Data.Save(player, true)
			pending -= 1
		end)
	end
	local started = os.clock()
	while (pending > 0 or Registry.Data.ActiveSaves() > 0) and os.clock() - started < 25 do
		task.wait(0.1)
	end
end)
