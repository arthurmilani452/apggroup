--[[
	Natal (servidor): o evento de Natal (Config.Natal; as contas no Shared/NatalRules).
	O servidor que LIGA dentro do período monta o cenário; fora dele o Init não faz nada e o jogo é o de sempre. Quem atravessa a data
	fim para de dar presente (NATAL_OVER) e fica com o cenário até o servidor fechar. A decisão é uma só por servidor: a do
	Models.Natal(), que pinta os modelos com neve antes deste Init.
	  Natal.Init()          - depois do Models (os modelos já prontos em Models3D) e antes do Swaps (que troca as âncoras) e do
	                          TerrainBuilder (que pinta o terreno). Nada aqui espera. Com o evento ligado, monta:
	                            a neve    nas âncoras com cor (SnowAnchor), no chão em xadrez, no telhado em bloco das lojas e no capim
	                            a árvore  com o modelo ArvoreNatal pronto, a âncora do chafariz vira a dele e a estátua sai; as Hitboxes
	                                      do chafariz ficam (a base de 22 de diâmetro e o miolo): o jogador anda em volta e sobe nela.
	                                      Sem o modelo na hora do Init, o chafariz fica inteiro até o servidor fechar, mesmo que o
	                                      modelo chegue depois (o Swaps só troca o que a âncora pede)
	                            os enfeites da Config.Natal.Scene e o Ladrão Noel, âncoras como as do gerador (builder/swap.py) na pasta
	                                      Workspace.Map.Natal: o Swaps troca cada uma pelo modelo, na hora ou quando ele chegar
	                            o prompt  num Attachment PromptPoint na Anchor do Ladrão Noel (sem a árvore, na do chafariz, no mesmo ponto)
	                          e por fim põe o atributo Natal = true no Workspace, que liga as telas
	  Natal.Claim(player)   - (ok, motivo?) o presente do dia, o que o prompt chama. Confere a taxa, o perfil carregado e salvável, se está
	                          de pé e perto, com o tutorial terminado, e o dia. Manda Event "NatalGift" { number, day, items, next }
	  Natal.State(player)   - { Count, Ready, NextAt } do Economy.Snapshot, ou nil sem o evento
	  Natal.SnowAnchor(a)   - põe a neve nos Color_<Rótulo> da âncora: o Swaps os pinta por cima das cores do modelo (na troca do Init e
	                          na de um modelo atrasado), então sem isto os arbustos, as cercas, as flores e as casas ficavam sem neve
	  Natal.Make(deps)      - as regras do presente com o relógio, o perfil e os envios de fora (o spec do Lune usa um falso)
	O dinheiro do presente entra pelo NatalRules.Apply, que o soma na carteira junto com os itens e o dia (um save no meio nunca grava um
	sem o outro). Daí segue o caminho das outras entradas (Carry.deliver): Ranking.Earned e Economy.Push, SEM multiplicar de novo: a
	renda da farm já é a do nível do jogador.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Rules = require(ReplicatedStorage.Shared.NatalRules)
local Registry = require(script.Parent.Registry)

local Natal = {}

local C = Config.Natal

export type Payload = { number: number, day: number, items: { Rules.Item }, next: { Rules.Item }? }
export type Deps = {
	Now: () -> number,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Near: (player: any) -> boolean, -- de pé e perto do prompt
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Send: (player: any, payload: Payload) -> (), -- o cartão do presente
	Notify: (player: any, key: string) -> (), -- por que não
	Done: (player: any, gift: Rules.Gift) -> (), -- já está no save: gravar, placar e State
}

-- um erro num envio ou num enfeite só avisa: nunca desfaz o presente nem segura o resto
local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Natal] " .. what .. " falhou:", err)
	end
end

---------------------------------------------------------------------
-- O presente do dia
---------------------------------------------------------------------

function Natal.Make(deps: Deps)
	local system = {}

	local function dayKey(): string
		local now = deps.Now()
		return tostring(Rules.Active(C, now)) .. Rules.Day(C, now)
	end
	local lastKey = dayKey()

	function system.State(player: any): any
		local profile = deps.Profile(player)
		return if profile then Rules.State(C, profile.Data.Natal, deps.Now()) else nil
	end

	-- o dia virou (ou o evento acabou) desde a última pergunta?
	function system.Turned(): boolean
		local key = dayKey()
		local turned = key ~= lastKey
		lastKey = key
		return turned
	end

	function system.Claim(player: any): (boolean, string?)
		if not deps.Allow(player) then
			return false, nil
		end
		local profile = deps.Profile(player)
		if not profile or profile.CanSave ~= true or profile.Final == true then
			return false, nil -- sem carregar, só-leitura ou já saindo: o presente se perderia
		end
		if not deps.Near(player) then
			return false, nil
		end
		local data, now = profile.Data, deps.Now()
		local ok, why = Rules.CanClaim(C, data.Natal, now)
		if why ~= "NATAL_OVER" and (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps then
			ok, why = false, "NATAL_TUTORIAL"
		end
		if not ok then
			try("o aviso", deps.Notify, player, why :: string)
			return false, why
		end
		-- daqui até o Apply terminar nada espera: de dois pedidos juntos, só o primeiro acha o dia livre
		local income = Formulas.FarmIncome(data.Farm or 1)
		local gift = Rules.Apply(C, Config, data, now, income)
		if not gift then
			return false, "NATAL_TODAY"
		end
		try("NatalGift", deps.Send, player, {
			number = gift.Number,
			day = Rules.Day(C, now),
			items = Rules.Items(gift),
			next = if Rules.NextAt(C, now) then Rules.Items(Rules.Gift(C, gift.Number, income)) else nil,
		})
		try("o depois do presente", deps.Done, player, gift)
		return true, nil
	end

	return system
end

local system: any = nil -- só com o evento ligado neste servidor

function Natal.Claim(player: Player): (boolean, string?)
	if not system then
		return false, nil
	end
	return system.Claim(player)
end

function Natal.State(player: Player): any
	return if system then system.State(player) else nil
end

---------------------------------------------------------------------
-- A neve
---------------------------------------------------------------------

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function Natal.SnowAnchor(anchor: any)
	local modelName = anchor:GetAttribute("Model3D")
	if type(modelName) ~= "string" then
		return
	end
	for key, value in anchor:GetAttributes() do
		if string.sub(key, 1, 6) == "Color_" then
			local snowy = Rules.SnowColor(modelName, string.sub(key, 7), (value :: any):ToHex())
			if snowy then
				anchor:SetAttribute(key, Color3.fromHex(snowy))
			end
		end
	end
end

-- o chão em xadrez das regiões (Checker_<região>_<n>, com a Texture Xadrez): a imagem e o tom claro da montanha
local function snowGround(map: Instance)
	local image = (require(ReplicatedStorage.Shared.AssetIds) :: any)[C.Snow.Image]
	local checker = map:FindFirstChild("Checker")
	if not checker or not image then
		return
	end
	for _, part in checker:GetChildren() do
		local region = string.match(part.Name, "^Checker_(%a+)_%d+$")
		local texture = part:FindFirstChild("Xadrez")
		if region and table.find(C.Snow.Ground, region) and part:IsA("BasePart") and texture and texture:IsA("Texture") then
			part.Color = rgb(C.Snow.Color)
			texture.Texture = image
			texture.Color3 = rgb(C.Snow.Tint)
		end
	end
end

-- o telhado em bloco das lojas dos bairros nevados (Shell das grandes, Hall das lojinhas): só a cor. Nas grandes quem aparece por
-- cima é o Telhado do modelo da fachada (NatalRules.SnowColor); o bloco nevado vale enquanto o modelo não chega
local function snowRoofs(workspaceNow: Instance)
	for _, place in { { "Shops", "Shell" }, { "SmallShops", "Hall" } } do
		local shops = workspaceNow:FindFirstChild(place[1])
		for _, id in C.Snow.Roofs do
			local shop = shops and shops:FindFirstChild(id)
			local hall = shop and shop:FindFirstChild(place[2])
			local roof = hall and hall:FindFirstChild("Roof")
			if roof and roof:IsA("BasePart") then
				roof.Color = rgb(C.Snow.Color)
			end
		end
	end
end

---------------------------------------------------------------------
-- O cenário
---------------------------------------------------------------------

-- o modelo está em Models3D, com peças? (o Init do Models já terminou; quem chegar depois não conta)
local function ready(name: string): boolean
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild(name)
	return template ~= nil and template:IsA("Model") and template:FindFirstChildWhichIsA("BasePart", true) ~= nil
end

local function invisible(name: string, size: Vector3, at: CFrame): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = at
	part.Anchored = true
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	return part
end

-- uma âncora como as do gerador (builder/swap.py): o Model com o Model3D e a peça fantasma Anchor (o ponto e o giro no chão)
local function anchorAt(parent: Instance, name: string, at: CFrame, scale: number): (Model, Part)
	local model = Instance.new("Model")
	model.Name = name
	model:SetAttribute("Model3D", name)
	if scale ~= 1 then
		model:SetAttribute("Model3DScale", scale)
	end
	local ghost = invisible("Anchor", Vector3.one * 0.2, at)
	ghost.CanCollide = false
	ghost.CanQuery = false
	ghost.Parent = model
	model.Parent = parent
	return model, ghost
end

local function findAnchor(map: Instance, name: string): Model?
	for _, d in map:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Model3D") == name then
			return d
		end
	end
	return nil
end

-- o chafariz vira a árvore: primeiro confere tudo, depois muda tudo de uma vez. Devolve se virou
local function plantTree(fountain: Model?, ghost: Instance?, statue: Model?): boolean
	if not fountain or not ghost or not ready("ArvoreNatal") then
		return false
	end
	fountain:SetAttribute("Model3D", "ArvoreNatal")
	fountain:SetAttribute("Fountain", nil) -- a Vida no mapa não faz mais os jatos
	for key in fountain:GetAttributes() do
		if string.sub(key, 1, 6) == "Alpha_" then
			fountain:SetAttribute(key, nil)
		end
	end
	for _, jet in ghost:GetChildren() do
		if jet:IsA("Attachment") and jet.Name == "Jato" then
			jet:Destroy()
		end
	end
	if statue then
		statue:Destroy()
	end
	return true
end

local function decorate(folder: Folder, tree: boolean)
	for _, row in C.Scene do
		local name, x, y, z, turn, scale = table.unpack(row)
		if tree or not C.NeedsTree[name] then
			anchorAt(folder, name, CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(turn), 0), scale)
		end
	end
end

-- as luzes da árvore, apagadas até a noite: quem acende é a tela (o atributo NightLight, como nos postes)
local function lightTree(folder: Folder)
	local lamps = C.TreeLights
	local ghost = invisible("Luzes", Vector3.one * 0.2, CFrame.identity)
	ghost.CanCollide = false
	ghost.CanQuery = false
	for _, at in lamps.At do
		local point = Instance.new("Attachment")
		point.Position = Vector3.new(at[1], at[2], at[3])
		local light = Instance.new("PointLight")
		light.Color = rgb(lamps.Color)
		light.Range = lamps.Range
		light.Brightness = lamps.Brightness
		light.Shadows = false
		light.Enabled = false
		light:SetAttribute("NightLight", true)
		light.Parent = point
		point.Parent = ghost
	end
	ghost.Parent = folder
end

local function giverFoot(): CFrame
	local at = C.GiverAt
	return CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(C.GiverTurn), 0)
end

-- o Ladrão Noel e a colisão dele (só com o modelo no lugar: nunca um cilindro invisível no caminho). Devolve a Anchor
local function placeGiver(folder: Folder): Part
	local foot = giverFoot()
	local model, ghost = anchorAt(folder, "LadraoNoel", foot, 1)
	local function solid()
		local wide, tall = C.GiverHit[1], C.GiverHit[2]
		local hit = invisible("Hitbox", Vector3.new(tall, wide, wide), foot * CFrame.new(0, tall / 2, 0) * CFrame.Angles(0, 0, math.rad(90)))
		hit.Shape = Enum.PartType.Cylinder
		hit.Parent = model
	end
	if ready("LadraoNoel") then
		solid()
	else
		model:GetAttributeChangedSignal("Swapped"):Once(solid)
	end
	return ghost
end

local function addPrompt(ghost: BasePart, objectKey: string, objectText: string): Attachment
	local point = Instance.new("Attachment")
	point.Name = "PromptPoint"
	point.Parent = ghost
	point.WorldPosition = giverFoot().Position + Vector3.yAxis * C.PromptUp
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Abrir presente"
	prompt.ObjectText = objectText
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = C.Hold
	prompt.MaxActivationDistance = C.PromptDistance
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("PlotIndex", 0)
	prompt:SetAttribute("ActionKey", "NATAL_PROMPT")
	prompt:SetAttribute("ObjectKey", objectKey)
	prompt.Triggered:Connect(function(who: Player)
		try("o pedido", Natal.Claim, who)
	end)
	prompt.Parent = point
	return point
end

local promptPoint: Attachment? = nil

local function mount(workspaceNow: Instance, map: Instance)
	for _, d in map:GetDescendants() do
		if d:IsA("Model") then
			Natal.SnowAnchor(d)
		end
	end
	for _, name in { "Shops", "SmallShops", "Plots" } do -- as âncoras fora do Map (as fachadas das lojas, as casas)
		local group = workspaceNow:FindFirstChild(name)
		for _, d in if group then group:GetDescendants() else {} do
			if d:IsA("Model") then
				Natal.SnowAnchor(d)
			end
		end
	end
	try("a neve do chão", snowGround, map)
	try("a neve dos telhados", snowRoofs, workspaceNow)
	for material, color in C.Snow.Terrain do
		(Config.Terrain.Colors :: any)[material] = color -- o TerrainBuilder, que liga depois, pinta o terreno com estas
	end

	local fountain = findAnchor(map, "Chafariz")
	local fountainGhost = fountain and fountain:FindFirstChild("Anchor")
	local tree = plantTree(fountain, fountainGhost, findAnchor(map, "EstatuaMascote"))
	local folder = Instance.new("Folder")
	folder.Name = "Natal"
	folder.Parent = map
	try("os enfeites", decorate, folder, tree)
	if tree then
		try("as luzes da árvore", lightTree, folder)
		-- a árvore veio e o modelo dele não: o prompt fica no mesmo ponto, com o nome do presente no lugar do dele
		local giver = ready("LadraoNoel")
		promptPoint = addPrompt(placeGiver(folder), if giver then "NATAL_GIVER" else "NATAL_READY", if giver then "Ladrão Noel" else "PRESENTE DO DIA")
	elseif fountainGhost and fountainGhost:IsA("BasePart") then
		promptPoint = addPrompt(fountainGhost, "NATAL_READY", "PRESENTE DO DIA")
	else
		warn("[Natal] sem o chafariz no mapa: ninguém dá o presente")
	end
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

-- de pé e perto: o Triggered pode vir de longe (cliente modificado)
local function near(player: Player): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not character or not root or not root:IsA("BasePart") or not humanoid or humanoid.Health <= 0 or character:GetAttribute("Knocked") == true then
		return false
	end
	return promptPoint ~= nil and (root.Position - promptPoint.WorldPosition).Magnitude <= C.PromptDistance + Config.Economy.DistanceSlack
end

local function done(player: Player, gift: Rules.Gift)
	task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
	if Registry.Ranking and gift.Money > 0 then -- como a entrega (Carry): dinheiro ganho conta na semana
		try("Ranking.Earned", Registry.Ranking.Earned, player, gift.Money)
	end
	if Registry.Economy then
		try("Economy.Push", Registry.Economy.Push, player)
	end
	if Registry.Analytics and Registry.Analytics.Log then
		Registry.Analytics.Log(player, Config.Analytics.NatalGift, gift.Number)
	end
end

function Natal.Init()
	local Models = Registry.Models
	local on = if Models and Models.Natal then Models.Natal() else Rules.Active(C, os.time())
	if not on then
		return
	end
	local Workspace = game:GetService("Workspace")
	local map = Workspace:FindFirstChild("Map")
	if not map then
		warn("[Natal] Workspace.Map não existe")
		return
	end
	mount(Workspace, map)
	system = Natal.Make({
		Now = os.time,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Near = near,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "NatalGift", C.Rate)
		end,
		Send = function(player, payload)
			Registry.Remotes.Event:FireClient(player, "NatalGift", payload)
		end,
		Notify = function(player, key)
			Registry.Remotes.NotifyPlayer(player, key, {}, "info")
		end,
		Done = done,
	})
	Workspace:SetAttribute("Natal", true)
	-- a virada do dia (e o fim do evento): o State de todo mundo de novo, sem esperar outra mudança
	local Players = game:GetService("Players")
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			if system.Turned() and Registry.Economy then
				for _, player in Players:GetPlayers() do
					try("Economy.Push", Registry.Economy.Push, player)
				end
			end
		end
	end)
end

return Natal
