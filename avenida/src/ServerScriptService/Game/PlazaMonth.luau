--[[
	PlazaMonth (servidor): a Praça do mês (Config.PlazaMonth; as contas no Shared/PlazaMonthRules), o irmão do Game/Natal.
	O servidor que LIGA com um tema valendo monta o cenário dele, que fica até o servidor fechar; quem liga sem tema tem a praça de sempre,
	com o chafariz. O presente segue a data certa nos dois: começa e acaba à meia-noite de Brasília, mesmo no meio do servidor.
	  PlazaMonth.Init()       - depois do Models (os modelos já prontos em Models3D) e do Natal, e antes do Swaps (que troca as âncoras).
	                            Nada aqui espera. No Natal, ou com o calendário já no fim, não faz nada. Com um tema valendo, monta:
	                              o palco     com o modelo dele pronto, a âncora do chafariz vira a dele e a estátua sai. As Hitboxes do
	                                          chafariz ficam (a base de 22 de diâmetro e o miolo) e entram as do tema (Hits). As peças que
	                                          se mexem viram Pivot_ e Axis_ da âncora: quem mexe é a tela. Sem o modelo na hora do Init,
	                                          o chafariz fica inteiro até o servidor fechar, e só o presente vale
	                              os enfeites da Scene e as luzes de noite, na pasta Workspace.Map.PlazaMonth
	                            e põe o atributo Plaza (o Id do tema montado) no Workspace, que liga as telas
	  PlazaMonth.Claim(player) - (ok, motivo?) o presente do dia, o que o prompt chama. Confere a taxa, o perfil carregado e salvável, se está
	                            de pé e perto, com o tutorial terminado, e o dia. Manda Event "PlazaGift" { theme, number, of, day, items,
	                            prize, mine, reach, next }
	  PlazaMonth.State(player) - o PlazaMonthRules.State para o Economy.Snapshot, ou nil sem tema valendo
	  PlazaMonth.Make(deps)    - as regras do presente com o relógio, o perfil e os envios de fora (o spec do Lune usa um falso)
	O dinheiro segue o caminho do Natal: o Apply soma tudo no save de uma vez; daí Ranking.Earned e Economy.Push, SEM multiplicar de novo. O
	prêmio do 3º dia é um enfeite (Config.Store, Kind "Prize"): o save diz de quem é, e o Store.Win o põe na pessoa.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Rules = require(ReplicatedStorage.Shared.PlazaMonthRules)
local Registry = require(script.Parent.Registry)

local PlazaMonth = {}

local C, N = Config.PlazaMonth, Config.Natal

export type Deps = {
	Now: () -> number,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Near: (player: any) -> boolean, -- de pé e perto do prompt
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Send: (player: any, payload: any) -> (), -- o cartão do presente
	Notify: (player: any, key: string) -> (), -- por que não
	Done: (player: any, gift: Rules.Gift) -> (), -- já está no save: gravar, placar, o prêmio e o State
}

-- um erro num envio ou num enfeite só avisa: nunca desfaz o presente nem segura o resto
local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[PlazaMonth] " .. what .. " falhou:", err)
	end
end

---------------------------------------------------------------------
-- O presente do dia
---------------------------------------------------------------------

function PlazaMonth.Make(deps: Deps)
	local system = {}

	local function dayKey(): string
		local now = deps.Now()
		local theme = Rules.Theme(C, N, now)
		return (if theme then theme.Id else "") .. ":" .. Rules.Day(C, now)
	end
	local lastKey = dayKey()

	-- o tema que dá presente agora (pela data, seja qual for o cenário)
	function system.Theme(): any?
		return Rules.Theme(C, N, deps.Now())
	end

	function system.State(player: any): any
		local profile = deps.Profile(player)
		return if profile then Rules.State(C, N, profile.Data.Plaza, deps.Now()) else nil
	end

	-- o dia ou o tema virou desde a última pergunta?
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
		local ok, why = Rules.CanClaim(C, N, data.Plaza, now)
		if why ~= "PLAZA_OVER" and (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps then
			ok, why = false, "PLAZA_TUTORIAL"
		end
		if not ok then
			try("o aviso", deps.Notify, player, why :: string)
			return false, why
		end
		-- daqui até o Apply terminar nada espera: de dois pedidos juntos, só o primeiro acha o dia livre
		local income = Formulas.FarmIncome(data.Farm or 1)
		local gift = Rules.Apply(C, N, Config, data, now, income)
		if not gift then
			return false, "PLAZA_TODAY"
		end
		local theme, after = Rules.Theme(C, N, now), Rules.State(C, N, data.Plaza, now)
		try("PlazaGift", deps.Send, player, {
			theme = gift.Theme,
			number = gift.Number,
			of = gift.Of,
			day = Rules.Day(C, now),
			items = Rules.Items(gift),
			prize = gift.Prize, -- ganhou agora
			mine = after.Mine, -- já é dele (agora ou de antes)
			reach = after.Reach, -- ainda dá tempo de ganhar
			next = if after.NextAt then Rules.Items(Rules.Gift(C, theme, gift.Number, income, data.Plaza.Own)) else nil,
		})
		try("o depois do presente", deps.Done, player, gift)
		return true, nil
	end

	return system
end

local system: any = nil -- só com o calendário andando neste servidor

function PlazaMonth.Claim(player: Player): (boolean, string?)
	if not system then
		return false, nil
	end
	return system.Claim(player)
end

function PlazaMonth.State(player: Player): any
	return if system then system.State(player) else nil
end

---------------------------------------------------------------------
-- O cenário
---------------------------------------------------------------------

local function vec(at: { number }): Vector3
	return Vector3.new(at[1], at[2], at[3])
end

-- o modelo está em Models3D, com peças? (o Init do Models já terminou; quem chegar depois não conta)
local function ready(name: string): boolean
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild(name)
	return template ~= nil and template:IsA("Model") and template:FindFirstChildWhichIsA("BasePart", true) ~= nil
end

local function invisible(name: string, size: Vector3, at: CFrame, solid: boolean): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = at
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	return part
end

-- uma colisão redonda, em pé (o cilindro do Roblox nasce deitado no eixo X); size: largura, altura, largura
local function standing(size: Vector3, at: CFrame): Part
	local hit = invisible("Hitbox", Vector3.new(size.Y, size.X, size.Z), at * CFrame.Angles(0, 0, math.rad(90)), true)
	hit.Shape = Enum.PartType.Cylinder
	return hit
end

local function findAnchor(map: Instance, name: string): Model?
	for _, d in map:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Model3D") == name then
			return d
		end
	end
	return nil
end

-- o chafariz vira o palco do tema: primeiro confere tudo, depois muda tudo de uma vez. Devolve se virou
local function raise(theme: any, fountain: Model?, ghost: Instance?, statue: Model?): boolean
	if not fountain or not ghost or not ghost:IsA("BasePart") or not ready(theme.Stage) then
		return false
	end
	fountain:SetAttribute("Model3D", theme.Stage)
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
	for label, move in theme.Movers do
		fountain:SetAttribute("Pivot_" .. label, vec(move.Pivot))
		fountain:SetAttribute("Axis_" .. label, vec(move.Axis))
	end
	for _, row in theme.Hits do
		local at, size = ghost.CFrame * CFrame.new(row[1], row[2], row[3]), Vector3.new(row[4], row[5], row[6])
		local hit = if row[7] == 1 then standing(size, at) else invisible("Hitbox", size, at, true)
		hit.Parent = fountain
	end
	return true
end

-- os enfeites em volta: âncoras como as do gerador (builder/swap.py), que o Swaps troca pelo modelo na hora ou quando ele chegar
local function decorate(folder: Folder, theme: any)
	for _, row in theme.Scene do
		local name, x, y, z, turn, scale, wide, tall = table.unpack(row)
		local model = Instance.new("Model")
		model.Name = name
		model:SetAttribute("Model3D", name)
		if scale ~= 1 then
			model:SetAttribute("Model3DScale", scale)
		end
		local foot = CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(turn), 0)
		invisible("Anchor", Vector3.one * 0.2, foot, false).Parent = model
		if wide then
			local function solid()
				standing(Vector3.new(wide, tall, wide), foot * CFrame.new(0, tall / 2, 0)).Parent = model
			end
			if ready(name) then
				solid()
			else -- só com o modelo no lugar: nunca um cilindro invisível no caminho
				model:GetAttributeChangedSignal("Swapped"):Once(solid)
			end
		end
		model.Parent = folder
	end
end

-- as luzes do palco, apagadas até a noite: quem acende é a tela (o atributo NightLight, como nos postes)
local function light(folder: Folder, theme: any)
	local lamps = theme.Lights
	local ghost = invisible("Luzes", Vector3.one * 0.2, CFrame.identity, false)
	for _, at in lamps.At do
		local point = Instance.new("Attachment")
		point.Position = vec(at)
		local lamp = Instance.new("PointLight")
		lamp.Color = Color3.fromRGB(lamps.Color[1], lamps.Color[2], lamps.Color[3])
		lamp.Range = lamps.Range
		lamp.Brightness = lamps.Brightness
		lamp.Shadows = false
		lamp.Enabled = false
		lamp:SetAttribute("NightLight", true)
		lamp.Parent = point
		point.Parent = ghost
	end
	ghost.Parent = folder
end

---------------------------------------------------------------------
-- O prompt, que segue a data
---------------------------------------------------------------------

local spot: Attachment? = nil -- o ponto do presente
local staged: string? = nil -- o Id do tema que está montado neste servidor

-- põe o prompt do tema que dá presente agora, ou tira. O PromptFilter liga e desliga prompt na tela: aqui ele existe ou não existe
local function offer(theme: any?)
	local point = spot
	if not point then
		return
	end
	local old = point:FindFirstChild("Prompt")
	if old then
		old:Destroy()
	end
	if not theme then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Pegar presente"
	prompt.ObjectText = "PRESENTE DO DIA"
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = C.Hold
	prompt.MaxActivationDistance = C.PromptDistance
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("PlotIndex", 0)
	prompt:SetAttribute("ActionKey", "PLAZA_PROMPT")
	-- o nome de quem dá, se ele está ali; sem o cenário deste tema, o do presente
	prompt:SetAttribute("ObjectKey", if staged == theme.Id then theme.Giver else "PLAZA_READY")
	prompt.Triggered:Connect(function(who: Player)
		try("o pedido", PlazaMonth.Claim, who)
	end)
	prompt.Parent = point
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
	return spot ~= nil and (root.Position - spot.WorldPosition).Magnitude <= C.PromptDistance + Config.Economy.DistanceSlack
end

local function done(player: Player, gift: Rules.Gift)
	task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
	if Registry.Ranking and gift.Money > 0 then -- como a entrega (Carry): dinheiro ganho conta na semana
		try("Ranking.Earned", Registry.Ranking.Earned, player, gift.Money)
	end
	if gift.Prize and Registry.Store and Registry.Store.Win then
		try("Store.Win", Registry.Store.Win, player, gift.Prize)
	end
	if Registry.Economy then
		try("Economy.Push", Registry.Economy.Push, player)
	end
	if Registry.Analytics and Registry.Analytics.Log then
		Registry.Analytics.Log(player, Config.Analytics.PlazaGift, gift.Number, { theme = gift.Theme })
	end
end

function PlazaMonth.Init()
	if Registry.Models and Registry.Models.Natal and Registry.Models.Natal() then
		return -- este servidor é do Natal até fechar: a árvore está no lugar do palco
	end
	if not Rules.Ahead(C, os.time()) then
		return
	end
	local Workspace = game:GetService("Workspace")
	local map = Workspace:FindFirstChild("Map")
	if not map then
		warn("[PlazaMonth] Workspace.Map não existe")
		return
	end
	system = PlazaMonth.Make({
		Now = os.time,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Near = near,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "PlazaGift", C.Rate)
		end,
		Send = function(player, payload)
			Registry.Remotes.Event:FireClient(player, "PlazaGift", payload)
		end,
		Notify = function(player, key)
			Registry.Remotes.NotifyPlayer(player, key, {}, "info")
		end,
		Done = done,
	})
	local folder = Instance.new("Folder")
	folder.Name = "PlazaMonth"
	local ghost = invisible("Presente", Vector3.one * 0.2, CFrame.new(vec(C.GiverAt)), false)
	local point = Instance.new("Attachment")
	point.Name = "PromptPoint"
	point.Position = Vector3.yAxis * C.PromptUp
	point.Parent = ghost
	ghost.Parent = folder
	folder.Parent = map
	spot = point

	local theme = system.Theme()
	if theme then
		local fountain = findAnchor(map, "Chafariz")
		if raise(theme, fountain, fountain and fountain:FindFirstChild("Anchor"), findAnchor(map, "EstatuaMascote")) then
			staged = theme.Id
			try("os enfeites", decorate, folder, theme)
			try("as luzes", light, folder, theme)
			Workspace:SetAttribute("Plaza", theme.Id)
		else
			warn("[PlazaMonth] sem o modelo " .. theme.Stage .. ": o chafariz fica, e o presente também")
		end
	end
	offer(theme)

	-- a virada do dia e do tema: o prompt entra ou sai e o State de todo mundo vai de novo, sem esperar outra mudança
	local Players = game:GetService("Players")
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			if system.Turned() then
				try("o prompt", offer, system.Theme())
				for _, player in if Registry.Economy then Players:GetPlayers() else {} do
					try("Economy.Push", Registry.Economy.Push, player)
				end
			end
		end
	end)
end

return PlazaMonth
