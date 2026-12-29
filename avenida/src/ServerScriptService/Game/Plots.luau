--[[
	Plots: os 7 terrenos. Dá um terreno a cada jogador, monta o visual (PlotBuilder), escreve os
	atributos da placa, cuida das colisões do portão (só o dono entra; ninguém fica preso) e
	traz de volta quem cai do mapa.
]]

local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local CodeRules = require(ReplicatedStorage.Shared.CodeRules)
local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local HomeRules = require(ReplicatedStorage.Shared.HomeRules)
local FloorRules = require(ReplicatedStorage.Shared.FloorRules)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local MalaRules = require(ReplicatedStorage.Shared.MalaRules)
local RoboRules = require(ReplicatedStorage.Shared.RoboRules)
local ScaffoldRules = require(ReplicatedStorage.Shared.ScaffoldRules)
local TreasureRules = require(ReplicatedStorage.Shared.TreasureRules)
local TrophyRules = require(ReplicatedStorage.Shared.TrophyRules)
local TunnelRules = require(ReplicatedStorage.Shared.TunnelRules)
local Registry = require(script.Parent.Registry)
local LateModels = require(script.Parent.LateModels)
local PlotBuilder = require(script.Parent.PlotBuilder)

local Plots = {}

local SIGN_ATTRIBUTES = { "Owner", "OwnerName", "Vault", "Security", "ProtectedUntil", "ShieldUntil", "Alarm", "Trophies" }
table.insert(SIGN_ATTRIBUTES, "RoboParts") -- quantas peças do MINI DELEGADO a pessoa já tem (Game/Robo)
table.insert(SIGN_ATTRIBUTES, "Treasures") -- os tesouros do mostruário da frente (Game/Treasures)
table.insert(SIGN_ATTRIBUTES, "Tunnel") -- as paradas do túnel e a obra, no alçapão do Doutor Tatu
table.insert(SIGN_ATTRIBUTES, "CodePig") -- o melhor porquinho da senha do dia, em cima do cofre
table.insert(SIGN_ATTRIBUTES, "Malas") -- as malas trancadas e os achados na bancada do Zé Gazua
table.insert(SIGN_ATTRIBUTES, "Floors") -- desde quando enche o monte de cada andar de cima (Game/Floors)
table.insert(SIGN_ATTRIBUTES, "NextFloor") -- a etapa da obra do próximo nível, de 0 a 6 (Shared/ScaffoldRules)
table.insert(SIGN_ATTRIBUTES, "Robber") -- quem está lá dentro roubando (Game/Invasion): o dono saiu, ninguém fica marcado

local models: { [number]: Model } = {}
local bounds: { [number]: BasePart } = {}
local insets: { [number]: number } = {} -- studs da borda da Bounds até "dentro do cercado" (teste estrito)
local halls: { [number]: CFrame } = {} -- o frame da casa por dentro de cada base (Shared/HomeLayout; vazio com Config.Home.On = false)
local ownerOf: { [number]: Player } = {}
local guestOf: { [number]: string } = {} -- o ladrão rival com quem está um terreno vago (Plots.Lodge)
local guestHome: { [number]: any } = {} -- os níveis da casa que já levantou para ele (Plots.Raise)
local indexOf: { [Player]: number } = {}
local charGroup: { [Model]: string } = {} -- grupo de colisão atual de cada personagem
local neighborOf: { [number]: any } = {} -- o vizinho que está fora do jogo e mora num terreno vago (o bloco VIZINHOS, mais abaixo)

local function groupName(kind: string, index: number): string
	return Config.Plots.Groups[kind] .. index
end

local function registerGroups()
	local function register(name: string)
		if not PhysicsService:IsCollisionGroupRegistered(name) then
			PhysicsService:RegisterCollisionGroup(name)
		end
	end
	for i = 1, Config.Map.PlotCount do
		for _, kind in { "Gate", "Owner", "Exit", "Door" } do
			register(groupName(kind, i))
		end
	end
	local crowd = { Config.Plots.Groups.People } -- os grupos em que uma pessoa pode estar
	register(crowd[1])
	for i = 1, Config.Map.PlotCount do
		table.insert(crowd, groupName("Owner", i))
		table.insert(crowd, groupName("Exit", i))
	end
	for a = 1, #crowd do -- ninguém sobe na cabeça de ninguém (nem tranca o portão dos outros com o corpo)
		for b = a, #crowd do
			PhysicsService:CollisionGroupSetCollidable(crowd[a], crowd[b], false)
		end
	end
	for i = 1, Config.Map.PlotCount do
		-- o portão não segura o dono nem quem está dentro e quer sair (a cerca e o muro seguram todo mundo)
		PhysicsService:CollisionGroupSetCollidable(groupName("Owner", i), groupName("Gate", i), false)
		PhysicsService:CollisionGroupSetCollidable(groupName("Exit", i), groupName("Gate", i), false)
		-- a porta da casa só o dono atravessa (a invasão abre a porta para os outros). Com a casa por dentro (Game/Home) ela segura todo mundo:
		-- quem entra é levado para o salão
		PhysicsService:CollisionGroupSetCollidable(groupName("Owner", i), groupName("Door", i), Config.Home.On)
	end
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- strict = true: só conta quem já passou do cercado (insets[index] studs para dentro da borda, nos 4 lados);
-- quem está encostado no portão por fora não conta
local function pointInside(index: number, position: Vector3, strict: boolean?): boolean
	local box = bounds[index]
	if not box then
		return false
	end
	local hall = halls[index]
	if hall then
		local at = hall:PointToObjectSpace(position)
		if HomeRules.InRoom(at.X, at.Y, at.Z) or FloorRules.Where(at.X, at.Y, at.Z) then
			return true -- dentro da casa também é dentro da base, e nos andares de cima dela
		end
	end
	local rel = box.CFrame:PointToObjectSpace(position)
	local half = box.Size / 2
	local inset = if strict then insets[index] or 0 else 0
	return math.abs(rel.X) <= half.X - inset and math.abs(rel.Y) <= half.Y and math.abs(rel.Z) <= half.Z - inset
end

-- O cercado encosta na borda nas laterais e no fundo; na frente fica na âncora Gate (um pouco para dentro).
-- Dentro de verdade = passou da face de dentro do cercado por Config.Plots.FenceInside studs.
local function fenceInset(plot: Model, box: BasePart): number
	local wall = Config.PlotLook.Wall
	local inset = wall
	local anchors = plot:FindFirstChild("Anchors")
	local gate = anchors and anchors:FindFirstChild("Gate")
	if gate and gate:IsA("Attachment") then
		local z = math.abs(box.CFrame:PointToObjectSpace(gate.WorldPosition).Z)
		inset = math.max(inset, box.Size.Z / 2 - (z - wall / 2))
	end
	return inset + Config.Plots.FenceInside
end

local function setGroup(character: Model, group: string)
	if charGroup[character] == group then
		return
	end
	charGroup[character] = group
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") then
			d.CollisionGroup = group
		end
	end
end

local function ownGroup(player: Player): string
	local index = indexOf[player]
	return if index then groupName("Owner", index) else Config.Plots.Groups.People
end

local function hookCharacter(player: Player, character: Model)
	charGroup[character] = ownGroup(player)
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") then
			d.CollisionGroup = charGroup[character]
		end
	end
	-- peças que entram depois (acessórios, ferramentas) herdam o grupo atual
	character.DescendantAdded:Connect(function(d)
		local group = charGroup[character]
		if group and d:IsA("BasePart") then
			d.CollisionGroup = group
		end
	end)
	character.Destroying:Connect(function()
		charGroup[character] = nil
	end)
end

-- Quem não é dono e já passou do cercado de um terreno (teste estrito) passa a atravessar o portão dele,
-- e continua atravessando até sair da Bounds inteira (assim sai pelo portão sem ficar preso).
-- Encostado no portão por fora (empurrão, golpe, tranco da física) nunca vira "dentro".
local function updateGroup(player: Player)
	local character = player.Character
	local root = rootOf(player)
	local current = character and charGroup[character]
	if character and root and current then
		local group = ownGroup(player)
		for index in models do
			if indexOf[player] ~= index then
				local exit = groupName("Exit", index)
				if pointInside(index, root.Position, current ~= exit) then
					group = exit
					break
				end
			end
		end
		setGroup(character, group)
	end
end

function Plots.Models(): { [number]: Model }
	return models
end

function Plots.IndexOf(player: Player): number?
	return indexOf[player]
end

function Plots.Of(player: Player): Model?
	local index = indexOf[player]
	return if index then models[index] else nil
end

function Plots.OwnerOf(plot: Model): Player?
	local index = plot:GetAttribute("Index")
	return if type(index) == "number" then ownerOf[index] else nil
end

-- strict = true: só quem já passou do cercado (veja pointInside)
function Plots.IsInside(player: Player, plot: Model, strict: boolean?): boolean
	local root = rootOf(player)
	local index = plot:GetAttribute("Index")
	if not root or type(index) ~= "number" then
		return false
	end
	return pointInside(index, root.Position, strict)
end

-- perto da esteira do terreno, que fica do lado de fora do muro: ali a pessoa também compra as melhorias da base (Economy). Para todo o
-- resto (entregar o malote, a proteção, a invasão), a base continua sendo do muro para dentro (IsInside)
function Plots.NearTreadmill(player: Player, plot: Model): boolean
	local root = rootOf(player)
	local built = plot:FindFirstChild("Built")
	local treadmill = built and built:FindFirstChild("Treadmill")
	local belt = treadmill and treadmill:FindFirstChild("Belt")
	if not (root and belt and belt:IsA("BasePart")) then
		return false
	end
	local at = belt.CFrame:PointToObjectSpace(root.Position)
	return TreadmillRules.Near(at.X, at.Y, at.Z)
end

function Plots.PlayersInside(plot: Model, strict: boolean?): { Player }
	local list = {}
	for _, player in Players:GetPlayers() do
		if Plots.IsInside(player, plot, strict) then
			table.insert(list, player)
		end
	end
	return list
end

-- Atributos da placa (a tela lê do modelo do terreno)
function Plots.SetSignAttributes(player: Player)
	local plot = Plots.Of(player)
	local data = Plots.SaveOf(player)
	if not plot or not data then
		return
	end
	local house = Config.House[data.House] or Config.House[1]
	plot:SetAttribute("Owner", player.UserId)
	plot:SetAttribute("OwnerName", player.DisplayName)
	plot:SetAttribute("BaseLevel", LevelRules.Level(data)) -- o nível da base (Shared/LevelRules): o prédio, o muro, a placa e o rendimento dos tesouros na tela
	if (player :: any).SetAttribute then -- (o vizinho que está fora do jogo é só uma ficha: Game/Neighbors)
		player:SetAttribute("BaseLevel", LevelRules.Level(data))
	end
	plot:SetAttribute("Vault", math.floor(tonumber(data.Vault) or 0))
	plot:SetAttribute("Flow", if Registry.Economy and Registry.Economy.Flow then Registry.Economy.Flow(player) else 0) -- quanto a base rende por segundo
	plot:SetAttribute("Security", Formulas.Security(data.Pistons or {}, house.Slots))
	plot:SetAttribute("ProtectedUntil", tonumber(data.ProtectedUntil) or 0)
	plot:SetAttribute("Tunnel", TunnelRules.Encode(data.Tunnel))
	plot:SetAttribute("ShieldUntil", tonumber(data.ShieldUntil) or 0)
	plot:SetAttribute("Trophies", TrophyRules.Encode(data.Trophies and data.Trophies.Items, data.Trophies and data.Trophies.Paid)) -- a tela de cada um desenha as miniaturas
	plot:SetAttribute("Treasures", TreasureRules.Encode(data.Treasures, data.House))
	plot:SetAttribute("Malas", MalaRules.Encode(data.Malas))
	plot:SetAttribute("Floors", if FloorRules.On() and not NeighborRules.Away(player) then FloorRules.Encode(data.Floors, LevelRules.Level(data)) else nil)
	plot:SetAttribute("NextFloor", if NeighborRules.Away(player) then nil else ScaffoldRules.Stage(data)) -- a etapa da obra no alto da base: um número de 0 a 6, nada da carteira
	plot:SetAttribute("RoboParts", RoboRules.Parts(data.Robo))
	plot:SetAttribute("CodePig", CodeRules.Pig(tonumber(type(data.Code) == "table" and data.Code.Total) or 0))
	if plot:GetAttribute("Alarm") == nil then
		plot:SetAttribute("Alarm", false)
	end
end

-- Refaz casa, porta, pistões, cofre, farm, cercado e portão conforme os níveis do save
function Plots.Rebuild(player: Player)
	local plot = Plots.Of(player)
	local index = indexOf[player]
	local profile = Registry.Data and Registry.Data.Get(player)
	if not plot or not index or not profile then
		return
	end
	local built = PlotBuilder.Build(plot, index, profile.Data)
	local old = plot:FindFirstChild("Built")
	if old then
		old:Destroy()
	end
	if built then
		built.Parent = plot
	end
	Plots.SetSignAttributes(player)
	-- o Built foi refeito: o prompt do cofre precisa ser posto de novo
	if Registry.Economy then
		local ok, err = pcall(Registry.Economy.AttachPrompts, player)
		if not ok then
			warn("[Plots] Economy.AttachPrompts falhou:", err)
		end
	end
	-- e os prompts da invasão, o portão aberto, a porta aberta e os pistões recuados também
	if Registry.Invasion and Registry.Invasion.ApplyVisuals then
		local ok, err = pcall(Registry.Invasion.ApplyVisuals, index)
		if not ok then
			warn("[Plots] Invasion.ApplyVisuals falhou:", err)
		end
	end
	-- e o botão de levar um tesouro do mostruário
	if Registry.Treasures then
		local ok, err = pcall(Registry.Treasures.OnPlot, player)
		if not ok then
			warn("[Plots] Treasures.OnPlot falhou:", err)
		end
	end
	-- e a esteira nova (a lona e a tela do Built novo; parte D)
	if Registry.Treadmill and Registry.Treadmill.OnPlot then
		local ok, err = pcall(Registry.Treadmill.OnPlot, player)
		if not ok then
			warn("[Plots] Treadmill.OnPlot falhou:", err)
		end
	end
	-- e o ENTRAR da porta nova e o nível da casa por dentro
	if Registry.Home then
		local ok, err = pcall(Registry.Home.OnPlot, player)
		if not ok then
			warn("[Plots] Home.OnPlot falhou:", err)
		end
	end
	-- e os andares de cima que o nível dá, com o elevador
	if Registry.Floors then
		local ok, err = pcall(Registry.Floors.OnPlot, player)
		if not ok then
			warn("[Plots] Floors.OnPlot falhou:", err)
		end
	end
	-- e o cachorro e o segurança, com a casinha nova
	if Registry.HomeGuards then
		local ok, err = pcall(Registry.HomeGuards.OnPlot, player)
		if not ok then
			warn("[Plots] HomeGuards.OnPlot falhou:", err)
		end
	end
end

-- A máquina de dinheiro com o visual do save de agora (só ela: o resto da base fica como está)
function Plots.SkinMint(player: Player)
	local plot = Plots.Of(player)
	local profile = Registry.Data and Registry.Data.Get(player)
	local built = plot and plot:FindFirstChild("Built")
	if built and profile and not PlotBuilder.SkinMint(built, profile.Data) then
		Plots.Rebuild(player) -- ainda com as máquinas em blocos: refaz tudo
	elseif Registry.Home then -- no salão, quem estava no lugar dela não fica preso
		local ok, err = pcall(Registry.Home.OnPlot, player)
		if not ok then
			warn("[Plots] Home.OnPlot falhou:", err)
		end
	end
end

-- Uma prateleira da estante de troféus ficou completa: refaz só a estante
function Plots.SkinShelf(player: Player)
	local plot = Plots.Of(player)
	local index = indexOf[player]
	local profile = Registry.Data and Registry.Data.Get(player)
	local built = plot and plot:FindFirstChild("Built")
	if plot and index and built and profile then
		PlotBuilder.SkinShelf(plot, index, built, profile.Data)
		Plots.SetSignAttributes(player)
	end
end

-- Cachorro novo ou nome novo: refaz só a casinha dele
function Plots.SkinKennel(player: Player)
	local plot = Plots.Of(player)
	local index = indexOf[player]
	local profile = Registry.Data and Registry.Data.Get(player)
	local built = plot and plot:FindFirstChild("Built")
	if plot and index and built and profile then
		PlotBuilder.SkinKennel(plot, index, built, profile.Data)
	end
end

-- O terreno vago mais longe para um ladrão rival (Game/Rivals): fica guardado, ainda sem casa, enquanto ele vem andando. nil = não há
function Plots.Lodge(id: string): number?
	local free: number? = nil
	for index in models do
		if not ownerOf[index] and not guestOf[index] and not neighborOf[index] and (free == nil or index > free) then
			free = index
		end
	end
	if free then
		guestOf[free] = id
	end
	return free
end

-- Ele está chegando: a casa levanta com estes níveis, sem dono e com o nome dele no portão. false = o terreno já não é dele, ou não deu para montar
function Plots.Raise(index: number, data: any): boolean
	local plot, id = models[index], guestOf[index]
	if not plot or not id then
		return false
	end
	local all = table.clone(data)
	all.Rival = id
	local built = PlotBuilder.Build(plot, index, all)
	if not built then
		return false
	end
	local old = plot:FindFirstChild("Built")
	if old then
		old:Destroy() -- a mesma casa outra vez, agora com um modelo que faltava
	end
	built.Parent = plot
	guestHome[index] = data
	plot:SetAttribute("Rival", id)
	return true
end

function Plots.Vacate(index: number)
	local plot = models[index]
	if plot and neighborOf[index] then
		Plots.Unsettle(index)
	end
	if not plot or not guestOf[index] then
		return
	end
	guestOf[index], guestHome[index] = nil, nil
	plot:SetAttribute("Rival", nil)
	local built = plot:FindFirstChild("Built")
	if built then
		built:Destroy()
	end
end

-- >>> VIZINHOS (Game/Neighbors; Config.Neighbors): a casa de quem está fora do jogo, num terreno vago. O dono dela é uma tabela no lugar do Player:
-- { UserId, Name, DisplayName, Neighbor = true, Data } (Data no formato do save, só com o que se vê da rua). Ela tem terreno como qualquer pessoa
-- (IndexOf, Of, HolderOf), mas o OwnerOf continua respondendo só quem está jogando
-- o dono da casa deste terreno: quem está jogando, ou o vizinho que está fora
function Plots.HolderOf(plot: Model): any?
	local index = plot:GetAttribute("Index")
	return if type(index) == "number" then ownerOf[index] or neighborOf[index] else nil
end

-- o save do dono de uma casa; o do vizinho é a ficha dele, que nunca é gravada
function Plots.SaveOf(holder: any): any?
	if NeighborRules.Away(holder) then
		return holder.Data
	end
	local profile = Registry.Data and Registry.Data.Get(holder)
	return if profile then profile.Data else nil
end

-- os terrenos vagos, em ordem, e quantos há ao todo
function Plots.Vacant(): ({ number }, number)
	local list, total = {}, 0
	for index in models do
		total += 1
		if not ownerOf[index] and not guestOf[index] and not neighborOf[index] then
			table.insert(list, index)
		end
	end
	table.sort(list)
	return list, total
end

-- tem gente dentro do terreno (ou da casa), ou a menos de `near` studs da beira dele?
function Plots.Crowded(index: number, near: number): boolean
	local box = bounds[index]
	for _, player in if box then Registry.Neighbors.PlayerList() else {} do
		local root = rootOf(player)
		if root then
			local rel, half = box.CFrame:PointToObjectSpace(root.Position), box.Size / 2
			if pointInside(index, root.Position) or (math.abs(rel.X) <= half.X + near and math.abs(rel.Z) <= half.Z + near) then
				return true
			end
		end
	end
	return false
end

-- levanta a casa dele (ou refaz, com um modelo que chegou depois). false = o terreno já não está vago, ou não deu para montar
function Plots.Settle(index: number, ghost: any): boolean
	local plot = models[index]
	if not plot or ownerOf[index] or guestOf[index] or (neighborOf[index] or ghost) ~= ghost then
		return false
	end
	local data = table.clone(ghost.Data)
	data.Plate = { Name = ghost.DisplayName, Id = ghost.UserId } -- a placa do portão (PlotBuilder)
	local built = PlotBuilder.Build(plot, index, data)
	if not built then
		return false
	end
	local old = plot:FindFirstChild("Built")
	if old then
		old:Destroy()
	end
	built.Parent = plot
	neighborOf[index], indexOf[ghost] = ghost, index
	plot:SetAttribute("Away", true) -- a tela sabe que o dono está fora do jogo
	Plots.SetSignAttributes(ghost)
	-- os mesmos avisos do Rebuild, menos o do cofre: ninguém recolhe nada aqui
	for _, one in { { "Invasion", "ApplyVisuals", index }, { "Treadmill", "OnPlot", ghost }, { "Home", "OnPlot", ghost }, { "HomeGuards", "OnPlot", ghost } } :: { { any } } do
		local system = Registry[one[1]]
		local ok, err = pcall(if system then system[one[2]] else print, one[3])
		if not ok then
			warn("[Plots] " .. one[1] .. "." .. one[2] .. " falhou na casa do vizinho:", err)
		end
	end
	return true
end

-- o terreno volta a ficar vago: quem estava dentro da casa vai para a rua, e nada do vizinho fica
function Plots.Unsettle(index: number)
	local plot, ghost = models[index], neighborOf[index]
	if not plot or not ghost then
		return
	end
	-- com ele ainda de dono: o decodificador que trabalhava volta para quem o pôs
	for _, one in { { "Invasion", "OnVacate", index }, { "Treadmill", "OnPlayerRemoving", ghost }, { "Tap", "OnPlotGone", index } } :: { { any } } do
		local system = Registry[one[1]]
		if system and system[one[2]] then
			local ok, err = pcall(system[one[2]], one[3])
			if not ok then
				warn("[Plots] " .. one[1] .. "." .. one[2] .. " falhou na casa do vizinho:", err)
			end
		end
	end
	neighborOf[index], indexOf[ghost] = nil, nil
	for _, name in SIGN_ATTRIBUTES do
		plot:SetAttribute(name, nil)
	end
	plot:SetAttribute("Away", nil)
	plot:SetAttribute("Juros", nil) -- o carimbo da vingança era do portão dele
	for _, player in if Registry.Home then Registry.Neighbors.PlayerList() else {} do
		if Registry.Home.InsideOf(player) == index then
			Registry.Remotes.NotifyPlayer(player, "NEIGHBOR_GONE", nil, "info") -- vai para a rua logo abaixo: saiba por quê
		end
	end
	for _, name in { "Home", "HomeGuards" } do
		local ok, err = pcall(if Registry[name] then Registry[name].OnRelease else print, index)
		if not ok then
			warn("[Plots] " .. name .. ".OnRelease falhou na casa do vizinho:", err)
		end
	end
	local built = plot:FindFirstChild("Built")
	if built then
		built:Destroy()
	end
end
-- <<< VIZINHOS

-- Primeiro terreno livre; nil se o servidor está cheio
function Plots.Assign(player: Player): number?
	if indexOf[player] then
		return indexOf[player]
	end
	local free: number? = nil
	for index in models do
		if not ownerOf[index] and not guestOf[index] and not neighborOf[index] and (free == nil or index < free) then
			free = index
		end
	end
	if not free and Registry.Rivals then
		free = Registry.Rivals.Yield() -- só sobraram as dos ladrões rivais: um deles devolve a dele já
	end
	if not free and Registry.Neighbors then
		free = Registry.Neighbors.Yield() -- ou as dos vizinhos que estão fora do jogo: a vaga é de quem chega
	end
	if not free then
		return nil
	end
	ownerOf[free] = player
	indexOf[player] = free
	models[free]:SetAttribute("Alarm", false)
	Plots.Rebuild(player)
	return free
end

function Plots.Release(player: Player)
	local index = indexOf[player]
	if not index then
		return
	end
	indexOf[player] = nil
	ownerOf[index] = nil
	local plot = models[index]
	for _, name in SIGN_ATTRIBUTES do
		plot:SetAttribute(name, nil)
	end
	if Registry.Home then -- quem ficou dentro da casa vai para a rua
		local ok, err = pcall(Registry.Home.OnRelease, index)
		if not ok then
			warn("[Plots] Home.OnRelease falhou:", err)
		end
	end
	if Registry.Floors then -- os andares de cima vão embora com a base (já sem ninguém neles)
		local ok, err = pcall(Registry.Floors.OnRelease, index)
		if not ok then
			warn("[Plots] Floors.OnRelease falhou:", err)
		end
	end
	if Registry.HomeGuards then -- e os guardas vão embora com o dono
		local ok, err = pcall(Registry.HomeGuards.OnRelease, index)
		if not ok then
			warn("[Plots] HomeGuards.OnRelease falhou:", err)
		end
	end
	local built = plot:FindFirstChild("Built")
	if built then
		built:Destroy()
	end
end

-- Leva o personagem para o ponto Spawn do próprio terreno
function Plots.TeleportHome(player: Player): boolean
	local plot = Plots.Of(player)
	local character = player.Character
	local root = rootOf(player)
	local anchors = plot and plot:FindFirstChild("Anchors")
	local spawn = anchors and anchors:FindFirstChild("Spawn")
	if not (character and root and spawn and spawn:IsA("Attachment")) then
		return false
	end
	-- olhando a própria casa; quem é novo, a rua: é para lá que ele vai (o Newcomer)
	local turn = if Registry.Newcomer and Registry.Newcomer.FacesStreet(player) then CFrame.Angles(0, math.pi, 0) else CFrame.identity
	character:PivotTo(spawn.WorldCFrame * CFrame.new(0, Config.Plots.SpawnLift, 0) * turn)
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
	return true
end

function Plots.Init()
	registerGroups()

	local folder = Workspace:WaitForChild("Plots", 10)
	if not folder then
		warn("[Plots] Workspace.Plots não existe")
		return
	end
	for _, child in folder:GetChildren() do
		local index = child:GetAttribute("Index")
		local box = child:FindFirstChild("Bounds")
		if child:IsA("Model") and type(index) == "number" and box and box:IsA("BasePart") then
			models[index] = child
			bounds[index] = box
			insets[index] = fenceInset(child, box)
			local anchors = child:FindFirstChild("Anchors")
			if Config.Home.On and anchors and anchors:IsA("BasePart") then
				halls[index] = anchors.CFrame * CFrame.new(0, HomeLayout.Up, HomeLayout.DoorZ)
			end
		end
	end

	local function trackPlayer(player: Player)
		if player.Character then
			hookCharacter(player, player.Character)
		end
		player.CharacterAdded:Connect(function(character)
			hookCharacter(player, character)
		end)
	end
	Players.PlayerAdded:Connect(trackPlayer)
	for _, player in Players:GetPlayers() do
		trackPlayer(player)
	end

	-- laços sem fim, um passo por jogador: um erro só avisa no Output (o laço continua e os outros jogadores não
	-- param; sem isso o portão, a volta da queda ou a placa parariam para o servidor inteiro)
	local function forever(name: string, every: number, list: () -> { Player }, step: (Player) -> ())
		task.spawn(function()
			while true do
				task.wait(every)
				for _, player in list() do
					local ok, err = pcall(step, player)
					if not ok then
						warn("[Plots] " .. name .. " falhou para " .. player.Name .. ":", err)
					end
				end
			end
		end)
	end
	local function everyone(): { Player }
		return Players:GetPlayers()
	end
	local function owners(): { Player }
		local list = {}
		for _, player in ownerOf do
			table.insert(list, player)
		end
		return list
	end

	-- quem passou do cercado de outro terreno atravessa o portão dele até sair
	forever("grupo de colisão", Config.Plots.GroupCheck, everyone, updateGroup)

	-- quem cai do mapa volta para a própria base
	forever("volta da queda", Config.Plots.FallCheck, everyone, function(player: Player)
		local root = rootOf(player)
		if root and root.Position.Y < Config.Plots.FallY then
			Plots.TeleportHome(player)
		end
	end)

	-- a placa acompanha o cofre
	forever("placa", Config.Plots.SignTick, owners, Plots.SetSignAttributes)

	-- modelo do Blender que chega depois de montar um terreno (LoadAsset lento, revisão final M4): refaz os terrenos que
	-- ficaram em blocos por falta dele (PlotBuilder.Waits), como o Swaps faz nas âncoras do mapa. Os que chegam juntos valem uma refeita só (LateModels)
	local function late(index: number, names: { [string]: boolean }): boolean
		local built = models[index] and models[index]:FindFirstChild("Built")
		for name in if built then names else {} do
			if PlotBuilder.Waits(built :: Instance, name) then
				return true
			end
		end
		return false
	end
	local function redo(what: string, fn: (...any) -> ...any, ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			warn("[Plots] refazer " .. what .. " com os modelos que chegaram falhou:", err)
		end
	end
	local came = LateModels.Make({
		Now = os.clock,
		Later = task.delay,
		Wanted = function(name)
			for index in models do
				if late(index, { [name] = true }) then
					return true
				end
			end
			return false
		end,
		Redo = function(names)
			for index, home in table.clone(guestHome) do -- as dos ladrões rivais (o Raise não espera por nada)
				if late(index, names) then
					redo("Raise", Plots.Raise, index, home)
				end
			end
			for index, ghost in table.clone(neighborOf) do -- e as dos vizinhos que estão fora do jogo
				if late(index, names) then
					redo("Settle", Plots.Settle, index, ghost)
				end
			end
			-- a lista primeiro: um jogador que entra ou sai no meio mexe no ownerOf
			for index, player in table.clone(ownerOf) do
				if ownerOf[index] == player and late(index, names) then -- (ainda é dele, e não foi refeita no meio, por uma melhoria?)
					redo("Rebuild", Plots.Rebuild, player)
					task.wait() -- uma base por quadro: sete de uma vez seria um engasgo
				end
			end
		end,
	})
	local function follow(place: Instance)
		local models3d = place:WaitForChild("Models3D", 30)
		if models3d then
			models3d.ChildAdded:Connect(function(template: Instance)
				task.defer(came, template.Name) -- adiado um quadro: o Models ainda pinta o modelo logo depois de pô-lo na pasta
			end)
		end
	end
	task.spawn(follow, ReplicatedStorage)
	task.spawn(follow, ServerStorage) -- as esteiras dos níveis
end

return Plots
