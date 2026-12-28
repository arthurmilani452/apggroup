--[[
	Treadmill: a esteira de velocidade de cada base (parte D, Task 6; regras no Shared/TreadmillRules, números no
	Config.Treadmill; decisões D-1 e D-2 do plano). O servidor decide tudo: a barra, o nível e a velocidade.
	- Cada base tem a sua: o Built.Treadmill do PlotBuilder (a lona Belt, sólida, e o painel Console com a tela
	  TreadmillScreen). O Plots.Rebuild refaz o Built e chama Treadmill.OnPlot(dono): a esteira nova é ligada (a lona guardada
	  com o dono, parada, e o estado publicado no modelo).
	- A cada Config.Treadmill.CheckEvery, Step(jogador, dt) para cada jogador com esteira: um raio para baixo da raiz (só nas
	  lonas) diz em cima de qual lona ele está. Correndo (a tela dele avisa; subiu, já corre sozinho) em cima da PRÓPRIA lona
	  (TreadmillRules.Running), a barra enche TreadmillRules.Fill(tier, dt); cada nível novo vai para o save
	  (data.Treadmill; o Main salva a cada 60 s e na saída), a velocidade para o personagem (Economy.applyMovement) e o Event
	  "TreadmillLevel" { level, speed, from, stage?, skin } para a tela dele (o aviso "+2 km/h"). Os outros podem subir na lona de
	  alguém, mas só o dono enche a barra (e só o dono faz a lona dele rolar).
	- Quem corre: a tela do jogador avisa pelo remoto TreadmillRun (true na hora e a cada segundo, false quando para), porque o
	  Humanoid.MoveDirection de um jogador não chega direito ao servidor. O aviso só vale por RunFresh segundos e não basta: o
	  servidor confere que ele está em cima da PRÓPRIA lona, e o tempo é o do servidor. Tela que nunca avisou: vale o MoveDirection.
	- Esteira rolante: quem segura o corredor no lugar é a tela dele (TreadmillRun: a lona só empurra o personagem que a própria
	  tela mexe). O servidor publica o atributo Running no modelo: todos veem as setas rolando e ouvem o laço.
	- A esteira fica do lado de fora do muro, à vista de todos. Quem corre na própria não leva golpe, tiro nem empurrão de outro jogador, e
	  também não bate (Training; a regra é do CombatRules.CanHit: quem carrega o malote ou foi visto roubando não ganha isso). Quem sobe na
	  de outra pessoa lê um aviso curto: de quem ela é e onde fica a dele (remind).
	- Os seis mini-jogos são do Game/TreadmillReferee: a cada passo ele diz quantos segundos de corrida os acertos valem, e a barra ganha os dois
	  juntos. O botão do quadro do lado da esteira chega aqui (OnPick): só o dono, de pé e perto da dele. Os recordes e as medalhas vão no
	  atributo Toys do modelo, para o quadro na tela de todo mundo.
	- O nível muda a cara (Shared/TreadmillLook): passou para a próxima das 15, PlotBuilder.SkinTreadmill troca só o modelo.
	- A tela do painel é da tela de cada jogador (WorldSigns, no idioma dele): o servidor publica no modelo Treadmill os
	  atributos Tier, Level e Bar (a barra do nível de agora, em centésimos) e os acerta a cada passo (a esteira comprada no
	  painel da base aparece sem refazer o Built). O nome e as cores são os do modelo que entrou de verdade: o atributo Skin (do PlotBuilder)
	  diz qual é o de agora e o NextSkin qual será o da próxima.
	  • Treadmill.Init()
	  • Treadmill.OnPlot(player)           liga a esteira do Built novo (o Plots.Rebuild chama)
	  • Treadmill.Step(player, dt)         um passo de um jogador (o laço chama; o game_check chama com um dono falso)
	  • Treadmill.OnRun(player, running)   o aviso da tela dele
	  • Treadmill.OnPick(player, kind)     o botão do quadro dos jogos
	  • Treadmill.Training(player)         está correndo na própria esteira agora? (o Combat pergunta)
	  • Treadmill.MoveOf(humanoid)         para onde o personagem anda (o MoveDirection; o game_check troca: sem controle lá)
	  • Treadmill.OnPlayerRemoving(player)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local TreadmillLook = require(ReplicatedStorage.Shared.TreadmillLook)
local TreadmillPlay = require(ReplicatedStorage.Shared.TreadmillPlay)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local PlotBuilder = require(script.Parent.PlotBuilder)
local Registry = require(script.Parent.Registry)
local TreadmillReferee = require(script.Parent.TreadmillReferee)

local Treadmill = {}

local REACH = 1.5 -- o raio passa tanto do pé (studs): pulinho, degrau da lona
local MAX_STEP = 1 -- um passo nunca conta mais que isto (s): o servidor travou, o primeiro passo
local R6_LEGS = 2 -- as pernas do R6 (a HipHeight dele é 0)

type Hook = { model: Model, belt: BasePart }

local hooks: { [any]: Hook } = {} -- dono -> a esteira dele
local ownerOf: { [BasePart]: any } = {} -- lona -> dono
local told: { [any]: number } = {} -- quando a tela dele avisou por último que corre (0 = avisou que parou; nil = nunca avisou)
-- quem está em cima da esteira de outra pessoa: o dono dela e a hora do último aviso (sai sozinho com o jogador)
local guests: { [any]: { Owner: any, At: number } } = setmetatable({}, { __mode = "k" }) :: any
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = {}

local function dataOf(player: any): any?
	if NeighborRules.Away(player) then
		return player.Data -- a esteira da casa de quem está fora do jogo (Game/Neighbors): só os números dela, ninguém treina
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

-- o raio só vê as lonas
local function refreshParams()
	local list = {}
	for belt in ownerOf do
		table.insert(list, belt)
	end
	params.FilterDescendantsInstances = list
end

-- manda a um jogador pelo remoto; o jogador falso do game_check (uma tabela, não um Player) o FireClient recusa e o pcall
-- segura, sem aviso (o game_check troca o Registry.Remotes por um gravador para conferir o que sai)
local function tell(player: any, kind: string, data: any)
	local remotes = Registry.Remotes
	if remotes and remotes.Event then
		pcall(remotes.Event.FireClient, remotes.Event, player, kind, data)
	end
end

local function setAttr(inst: Instance, name: string, value: any)
	if inst:GetAttribute(name) ~= value then
		inst:SetAttribute(name, value)
	end
end

-- o estado do save no modelo (a tela lê): o tier, o nível e a barra do nível de agora (centésimos)
local function publish(hook: Hook, data: any)
	local tread = if type(data.Treadmill) == "table" then data.Treadmill else {}
	local bar = tonumber(tread.Bar) or 0
	setAttr(hook.model, "Tier", TreadmillRules.TierOf(data))
	setAttr(hook.model, "Level", TreadmillRules.LevelOf(data))
	setAttr(hook.model, "Bar", if bar == bar then math.floor(math.max(0, bar) * 100 + 0.5) / 100 else 0)
	setAttr(hook.model, "Toys", TreadmillPlay.EncodeToys(data.Toys)) -- os recordes dos mini-jogos
	local after = TreadmillLook.Next(TreadmillRules.LevelOf(data))
	setAttr(hook.model, "NextSkin", if after then PlotBuilder.TreadmillModel(after) else nil) -- a barra promete a próxima com o nome do modelo que vem
end

-- data.Treadmill sempre uma tabela (save estragado ou de antes da parte D)
local function treadOf(data: any): { Tier: number, Level: number, Bar: number }
	if type(data.Treadmill) ~= "table" then
		data.Treadmill = { Tier = 1, Level = 0, Bar = 0 }
	end
	return data.Treadmill
end

local function unhook(player: any)
	local hook = hooks[player]
	if not hook then
		return
	end
	hooks[player] = nil
	TreadmillReferee.Drop(player)
	ownerOf[hook.belt] = nil
	setAttr(hook.model, "Running", false)
	refreshParams()
end

-- nível novo: a velocidade no personagem, a esteira nova se chegou a hora, o aviso na tela dele e o State (o painel da base)
local function levelUp(player: any, data: any, hook: Hook, from: number)
	local level = TreadmillRules.LevelOf(data)
	local stage = TreadmillLook.Stage(level)
	local built = hook.model.Parent
	if built and stage ~= TreadmillLook.Stage(from) then
		local ok, err = pcall(PlotBuilder.SkinTreadmill, built, level)
		if not ok then
			warn("[Treadmill] a esteira nova não entrou:", err)
		end
	end
	local economy = Registry.Economy
	if economy and economy.applyMovement then
		economy.applyMovement(player, "Treadmill", data)
	end
	tell(player, "TreadmillLevel", {
		level = level, speed = TreadmillRules.Speed(level), from = TreadmillRules.Speed(from), stage = if stage ~= TreadmillLook.Stage(from) then stage else nil,
		skin = hook.model:GetAttribute("Skin") or "", -- o modelo que entrou: o letreiro diz o nome dele
	})
	if economy and economy.Push then
		pcall(economy.Push, player)
	end
end

function Treadmill.MoveOf(humanoid: Humanoid): Vector3
	return humanoid.MoveDirection
end

function Treadmill.Training(player: any): boolean
	local hook = hooks[player]
	return hook ~= nil and hook.belt.Parent ~= nil and hook.model:GetAttribute("Running") == true
end

-- subiu na esteira de outra pessoa: um aviso curto, um por subida e nunca dois colados (Config.Treadmill.GuestGap)
local function remind(player: any, owner: any)
	local guest = guests[player]
	if owner == nil or owner == player then
		if guest then
			guest.Owner = nil
		end
		return
	end
	local now = os.clock()
	if guest and (guest.Owner == owner or now - guest.At < Config.Treadmill.GuestGap) then
		return
	end
	guests[player] = { Owner = owner, At = now }
	local remotes = Registry.Remotes
	if remotes and remotes.NotifyPlayer then
		pcall(remotes.NotifyPlayer, player, "TREAD_OTHER", { name = owner.DisplayName }, "info")
	end
end

function Treadmill.OnRun(player: any, running: any)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "TreadmillRun", Config.Treadmill.RunRate) then
		return
	end
	told[player] = if running == true then os.clock() else 0
end

-- o botão do quadro dos jogos: quem já corre na lona começa na hora; quem está do lado tem uns segundos para subir (a tela dele sobe por ele)
function Treadmill.OnPick(player: any, kind: any)
	local Pick = Config.TreadmillPlay.Pick
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "TreadmillPick", Pick.Rate) then
		return
	end
	local hook, character = hooks[player], player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (hook and hook.belt.Parent and humanoid and humanoid.Health > 0 and root and root:IsA("BasePart")) then
		return
	end
	if (root.Position - hook.belt.Position).Magnitude <= Pick.Near and TreadmillReferee.Pick(player, kind) then
		Treadmill.Step(player, 0)
	end
end

-- o quanto ele anda agora (0 a 1): pelo aviso da tela dele; sem aviso nenhum até hoje, pelo MoveDirection
local function moveSize(player: any, humanoid: Humanoid): number
	local at = told[player]
	if at then
		return if os.clock() - at <= Config.Treadmill.RunFresh then 1 else 0
	end
	local move = Treadmill.MoveOf(humanoid)
	return if typeof(move) == "Vector3" then move.Magnitude else 0
end

function Treadmill.OnPlot(player: any)
	unhook(player)
	local plot = Registry.Plots and Registry.Plots.Of(player)
	local built = plot and plot:FindFirstChild("Built")
	local model = built and built:FindFirstChild("Treadmill")
	local belt = model and model:FindFirstChild("Belt")
	if not (model and model:IsA("Model") and belt and belt:IsA("BasePart")) then
		return
	end
	local hook: Hook = { model = model, belt = belt }
	hooks[player] = hook
	ownerOf[belt] = player
	refreshParams()
	local data = dataOf(player)
	if data then
		publish(hook, data)
	end
end

function Treadmill.Step(player: any, dt: number)
	local hook = hooks[player]
	if not hook then
		return
	end
	if not hook.belt.Parent then
		unhook(player) -- o Built sumiu sem o OnPlot (o terreno foi solto)
		return
	end
	local data = dataOf(player)
	if not data then
		return
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local running = false
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		-- da raiz ao pé: a HipHeight no R15; no R6 (HipHeight 0) as pernas de 2 studs
		local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then R6_LEGS else humanoid.HipHeight
		local hit = Workspace:Raycast(root.Position, Vector3.new(0, -(legs + root.Size.Y / 2 + REACH), 0), params)
		local owner = if hit then ownerOf[hit.Instance :: BasePart] else nil
		remind(player, owner)
		running = TreadmillRules.Running(moveSize(player, humanoid), owner ~= nil, owner ~= nil and owner == player)
	end
	setAttr(hook.model, "Running", running)
	local from = TreadmillRules.LevelOf(data)
	local won = TreadmillReferee.Step(player, hook.model, running, TreadmillRules.Need(from) == nil) -- os acertos do mini-jogo
	if running or won > 0 then
		local tread = treadOf(data)
		local ran = if running then math.clamp(if type(dt) == "number" and dt == dt then dt else 0, 0, MAX_STEP) else 0
		local twice = if Registry.Store and Registry.Store.Train then Registry.Store.Train(player) else 1 -- o passe TREINO 2x
		if TreadmillRules.Add(tread, TreadmillRules.Fill(TreadmillRules.TierOf(data), (ran + won) * twice)) > 0 then
			levelUp(player, data, hook, from)
		end
		if Registry.Missions and ran > 0 then
			Registry.Missions.Run(player, ran * twice)
		end
	end
	publish(hook, data)
end

function Treadmill.OnPlayerRemoving(player: Player)
	unhook(player)
	TreadmillReferee.Forget(player)
	told[player] = nil
end

function Treadmill.Init()
	Registry.Remotes.TreadmillRun.OnServerEvent:Connect(Treadmill.OnRun)
	Registry.Remotes.TreadmillPlay.OnServerEvent:Connect(TreadmillReferee.OnPress)
	Registry.Remotes.TreadmillPick.OnServerEvent:Connect(Treadmill.OnPick)
	task.spawn(function()
		while true do
			local dt = task.wait(Config.Treadmill.CheckEvery)
			for _, player in Players:GetPlayers() do
				if hooks[player] then
					local ok, err = pcall(Treadmill.Step, player, dt)
					if not ok then
						warn("[Treadmill] passo de " .. player.Name .. " falhou:", err)
					end
				end
			end
		end
	end)
end

return Treadmill
