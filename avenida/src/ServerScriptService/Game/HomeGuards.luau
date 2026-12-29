--[[
	HomeGuards (servidor): os GUARDAS DA CASA de cada um (Config.HomeGuards; as contas no Shared/HomeGuardRules). Comprados com o dinheiro do jogo
	(PurchaseRules "Dog" e "Guard"), com a mesma força para todo mundo. Eles atrasam e assustam: quem vem preparado passa.
	- O cachorro mora na casinha do quintal. Bateram no portão: corre latir lá. Entrou gente de fora: rosna um instante, corre atrás, morde a calça e fica
	  pendurado, com a pessoa mais lenta; soltou, é a hora de bater nele. Do muro para fora ninguém é mordido. Caiu: fica tonto e volta para casa.
	- O segurança fica no salão, do lado do cofre (o corpo e a perseguição são os do Guards, contratado com Guards.Hire). Só existe enquanto há alguém
	  dentro da casa. Derrubou a pessoa: joga ela na calçada pela porta (Home.Toss).
	- Nunca pegam o dono nem quem é do bando dele, quem está caído, protegido, sumido na fumaça ou correndo a corrida; e esses dois não batem neles.
	- O cachorro no servidor é um Model em Workspace.HomeGuards com uma caixa invisível (o alvo dos golpes) e os atributos IsGuard, HomeDog (a base), Level,
	  Name, Health, MaxHealth, Knocked, State, Since (hora do servidor), Prey (UserId de quem ele persegue; negativo = um ladrão rival, o User dele no Config.Rivals), New (a hora em que foi comprado: a caixa da
	  chegada), Skin (o visual raro: o número dele no DogLook, 0 = o do nível) e Turn (a hora em que trocou de visual). O bicho de verdade é de cada tela.
	  HomeGuards.Make(deps)               - as mesmas regras com o relógio, os jogadores e os corpos de fora (o spec do Lune usa falsos)
	  HomeGuards.OnPlot / OnBought / OnRelease / OnGate / OnKnock - o Plots, o Economy, o Invasion e o Combat avisam
	  HomeGuards.Hurt(model, dano, quem)  - o golpe no cachorro (o Combat chama); true = acertou
	  HomeGuards.Spares(model, quem)      - é o dono ou alguém do bando dele? (não bate nos guardas da própria casa)
	  HomeGuards.Bodies / Slip            - para a fuga (Escape): a casca de banana derruba o cachorro também
	  HomeGuards.Pet / Rename / Look      - os pedidos do dono: (ok, chave do motivo?). Look compra (com biscoitos de ouro) ou veste um visual raro; "" = o
	                                        de sempre. As contas são do Shared/LookRules
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local LookRules = require(ReplicatedStorage.Shared.LookRules)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local Rules = require(ReplicatedStorage.Shared.HomeGuardRules)
local Chase = require(script.Parent.Chase)
local Pace = require(script.Parent.Pace)
local Registry = require(script.Parent.Registry)

local HomeGuards = {}

local C = Config.HomeGuards

HomeGuards.Warn = warn -- o spec troca

export type Deps = {
	Now: () -> number,
	Indexes: () -> { number },
	Owner: (index: number) -> any?,
	Save: (player: any) -> any?, -- a tabela Guards do save dele, ou nil (sem save carregado)
	Looks: (player: any, new: LookRules.Save?) -> any?, -- a tabela Looks do save dele, ou nil (sem save que grave); com `new`, guarda essa no lugar
	House: (index: number) -> number, -- o nível da casa
	Yard: (index: number, owner: any) -> { any }, -- quem o cachorro pode pegar agora: { Id = o jogador, X, Z, Fx, Fz } no frame do terreno
	Crowd: (index: number, owner: any) -> (boolean, { any }), -- há alguém no salão? e quem o segurança pode pegar
	Same: (a: any, b: any) -> boolean, -- são do mesmo bando?
	Draw: (index: number, dog: Rules.Dog?, save: Rules.Save, fresh: boolean) -> (), -- põe o cachorro no mundo; dog = nil: tira
	Bite: (player: any, index: number, level: number) -> boolean, -- a mordida pegou?
	Hire: (index: number, level: number?, seen: boolean?) -> (), -- o segurança no salão; nil = some. seen = tem gente olhando: ele chega pela porta
	Toss: (player: any, index: number) -> boolean, -- joga na calçada
	Chased: (set: { [any]: boolean }) -> (),
	Done: (player: any, what: string, value: any) -> (), -- "scare" (o cachorro derrubou alguém) | "toss" | "name" | "pet" | "look": gravar, avisar, State
	Later: (seconds: number, fn: () -> ()) -> (),
}

type House = { dog: Rules.Dog?, hired: number?, empty: number, since: number? } -- empty = a última vez com gente dentro; since = desde quando há gente

function HomeGuards.Make(deps: Deps)
	local system = {}
	local houses: { [number]: House } = {}
	local last = deps.Now()

	local function houseOf(index: number): House
		local house = houses[index]
		if not house then
			house = { dog = nil, hired = nil, empty = 0 } :: House
			houses[index] = house
		end
		return house :: House
	end

	local function saveOf(player: any): Rules.Save?
		local raw = if player then deps.Save(player) else nil
		return if raw then Rules.Clean(raw) else nil
	end

	local function indexOf(player: any): number?
		for _, index in deps.Indexes() do
			if deps.Owner(index) == player then
				return index
			end
		end
		return nil
	end

	local function done(player: any, what: string, value: any)
		local ok, err = pcall(deps.Done, player, what, value)
		if not ok then
			HomeGuards.Warn("[HomeGuards] o depois falhou:", err)
		end
	end

	-- o cachorro do save no quintal: nasce, troca de nível ou some
	local function settle(index: number, save: Rules.Save?, fresh: boolean)
		local house = houseOf(index)
		local dog = house.dog
		if not save or save.Dog == 0 then
			if dog then
				house.dog = nil
				deps.Draw(index, nil, Rules.Clean(nil), false)
			end
			return
		end
		if not dog or dog.Level ~= save.Dog then
			dog = Rules.NewDog(save.Dog, deps.Now())
			house.dog = dog
		end
		deps.Draw(index, dog, save, fresh)
	end

	local function stepDog(index: number, owner: any, save: Rules.Save, now: number, dt: number, chased: { [any]: boolean })
		local dog = houseOf(index).dog
		if not dog then
			return
		end
		for _, event in Rules.Step(dog, { Now = now, Dt = dt, House = deps.House(index), Prey = deps.Yard(index, owner) }) do
			if event[1] == "bite" then
				local ok, fell = pcall(deps.Bite, event[2], index, dog.Level)
				if not ok or not fell then
					dog.Until = now -- escapou da mordida: solta já
				end
			end
		end
		if dog.Target and (dog.State == "chase" or dog.State == "hold" or dog.State == "warn") then
			chased[dog.Target] = true
		end
		deps.Draw(index, dog, save, false)
	end

	-- o segurança só existe com gente dentro da casa (o dono também: ele quer ver quem contratou). Quem entra já o encontra no posto; contratado com alguém lá
	-- dentro, ele chega pela porta da rua
	local function stepGuard(index: number, owner: any, save: Rules.Save, now: number)
		local house = houseOf(index)
		local crowd = deps.Crowd(index, owner)
		local since = if crowd then house.since or now else nil
		house.since = since
		if since and save.Guard > 0 then
			house.empty = now
			if house.hired ~= save.Guard then
				house.hired = save.Guard
				deps.Hire(index, save.Guard, now - since >= C.Guard.Door.After)
			end
		elseif house.hired and (save.Guard == 0 or now - house.empty >= C.Guard.Linger) then
			house.hired = nil
			deps.Hire(index, nil)
		end
	end

	function system.Step()
		local now = deps.Now()
		local dt = math.clamp(now - last, 0, 0.5)
		last = now
		local chased: { [any]: boolean } = {}
		for _, index in deps.Indexes() do
			local owner = deps.Owner(index)
			local save = saveOf(owner)
			if owner and save then
				local ok, err = pcall(stepDog, index, owner, save, now, dt, chased)
				if not ok then
					HomeGuards.Warn("[HomeGuards] cachorro da base " .. index .. ":", err)
				end
				ok, err = pcall(stepGuard, index, owner, save, now)
				if not ok then
					HomeGuards.Warn("[HomeGuards] segurança da base " .. index .. ":", err)
				end
			end
		end
		deps.Chased(chased)
	end

	-- a base ficou pronta (ou foi refeita): os guardas do save
	function system.OnPlot(player: any)
		local index = indexOf(player)
		if index then
			settle(index, saveOf(player), false)
		end
	end

	function system.OnBought(player: any, kind: string)
		local index, save = indexOf(player), saveOf(player)
		if index and save and kind == "Dog" then
			settle(index, save, true)
		end
	end

	function system.OnRelease(index: number)
		local house = houses[index]
		if house then
			settle(index, nil, false)
			if house.hired then
				deps.Hire(index, nil)
			end
			houses[index] = nil
		end
	end

	function system.OnGate(index: number)
		local dog = houseOf(index).dog
		if dog then
			Rules.Gate(dog, deps.Now())
		end
	end

	-- é o dono da base, ou alguém do bando dele?
	function system.Spares(index: number, player: any): boolean
		local owner = deps.Owner(index)
		return owner ~= nil and (owner == player or deps.Same(owner, player))
	end

	function system.Hurt(index: number, amount: number): boolean
		local dog = houseOf(index).dog
		if not dog or dog.State == "down" then
			return false
		end
		Rules.Hurt(dog, amount, deps.Now())
		local save = saveOf(deps.Owner(index))
		if save then
			deps.Draw(index, dog, save, false)
		end
		return true
	end

	function system.Slip(index: number, seconds: number): boolean
		local dog = houseOf(index).dog
		return dog ~= nil and Rules.Slip(dog, seconds, deps.Now())
	end

	-- o segurança derrubou alguém dentro da casa: um instante de susto e ele voa pela porta
	function system.OnKnock(player: any, index: number)
		deps.Later(C.Toss.At, function()
			local owner = deps.Owner(index)
			if deps.Toss(player, index) and owner then
				done(owner, "toss", player)
			end
		end)
	end

	function system.Pet(player: any): (boolean, string?)
		local index = indexOf(player)
		local dog = if index then houseOf(index).dog else nil
		if not index or not dog then
			return false, nil
		end
		if not Rules.Pet(dog, deps.Now()) then
			return false, if dog.State == "pet" or dog.State == "home" or dog.State == "sleep" then nil else "DOG_BUSY"
		end
		done(player, "pet", dog.Level)
		return true, nil
	end

	function system.Rename(player: any, name: any): (boolean, string?)
		local raw = deps.Save(player)
		if type(name) ~= "number" or not raw or Rules.Clean(raw).Dog == 0 then
			return false, nil
		end
		local save = Rules.Clean({ Dog = raw.Dog, Guard = raw.Guard, Name = name, Out = raw.Out })
		if save.Name ~= name then
			return false, nil -- não existe esse nome
		end
		raw.Name = name
		done(player, "name", name)
		return true, nil
	end

	-- o visual raro: o que já é dele só troca; o que não é, compra. A força do cachorro não muda
	function system.Look(player: any, kind: any): (boolean, string?)
		local raw = deps.Looks(player)
		if not raw or type(kind) ~= "string" then
			return false, "BUY_ERROR"
		end
		local looks = LookRules.Clean(raw)
		local was = looks.On
		local bought = false
		if kind == was then
			return false, nil -- já está com ele
		elseif Rules.Clean(deps.Save(player)).Dog == 0 then
			return false, "LOOK_NODOG" -- não gasta o biscoito de quem não tem quem vestir
		elseif not LookRules.Wear(looks, kind) then
			local ok, why = LookRules.Buy(looks, kind)
			if not ok then
				return false, why
			end
			bought = true
		end
		deps.Looks(player, looks)
		done(player, "look", { Kind = kind, Bought = bought })
		return true, nil
	end

	function system.DogOf(index: number): Rules.Dog?
		return houseOf(index).dog
	end

	function system.HiredAt(index: number): number?
		return houseOf(index).hired
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

local system: any = nil
local folder: Folder
local bodies: { [number]: Model } = {}

local function serverNow(): number
	return workspace:GetServerTimeNow()
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function frameOf(index: number): CFrame?
	local plot = Registry.Plots.Models()[index]
	local anchors = plot and plot:FindFirstChild("Anchors")
	return if anchors and anchors:IsA("BasePart") then anchors.CFrame else nil
end

-- o dono desta base: quem está jogando, ou o vizinho que está fora do jogo (Game/Neighbors)
local function holderOf(index: number): any?
	local plot = Registry.Plots.Models()[index]
	return if plot then Registry.Plots.HolderOf(plot) else nil
end

local function same(owner: any, player: any): boolean
	if NeighborRules.Away(owner) then
		return Registry.Neighbors.Friend(player, owner)
	end
	return Registry.Gangs ~= nil and Registry.Gangs.Same(owner, player)
end

-- de fora, em pé, à vista e sem proteção: os guardas podem pegar
local function fair(player: Player, owner: any): BasePart?
	local character, root = player.Character, rootOf(player)
	if player == owner or not (character and root) or character:GetAttribute("Knocked") == true then
		return nil
	end
	local safe = character:GetAttribute("ProtectedUntil")
	if (type(safe) == "number" and serverNow() < safe) or (Registry.Escape and (Registry.Escape.StateOf(player))) or same(owner, player) then
		return nil
	end
	return root
end

-- quem está no servidor (a conferência ao vivo troca por jogadores falsos)
function HomeGuards.PlayerList(): { Player }
	return game:GetService("Players"):GetPlayers()
end

local function yard(index: number, owner: any): { any }
	local frame, list = frameOf(index), {}
	for _, player in if frame then HomeGuards.PlayerList() else {} do
		local root = if player:GetAttribute("HomeIn") == nil then fair(player, owner) else nil
		if frame and root then
			local at, look = frame:PointToObjectSpace(root.Position), frame:VectorToObjectSpace(root.CFrame.LookVector)
			if at.Y > -2 and at.Y < C.Dog.Jump and Rules.InYard(at.X, at.Z) then
				table.insert(list, { Id = player, X = at.X, Z = at.Z, Fx = look.X, Fz = look.Z })
			end
		end
	end
	for _, rival in if frame and Registry.Rivals then Registry.Rivals.Yard(index) else {} do -- o ladrão rival que ele percebeu (Id = o número dele, negativo)
		local at = (frame :: CFrame):PointToObjectSpace(Vector3.new(rival.X, rival.Y, rival.Z))
		local look = (frame :: CFrame):VectorToObjectSpace(Vector3.new(rival.Dx, 0, rival.Dz))
		table.insert(list, { Id = rival.Id, X = at.X, Z = at.Z, Fx = look.X, Fz = look.Z })
	end
	return list
end

local function crowd(index: number, owner: any): (boolean, { any })
	local any, list = false, {}
	for _, player in HomeGuards.PlayerList() do
		if player:GetAttribute("HomeIn") == index then
			any = true
			if player:GetAttribute("HomeFloor") == nil and fair(player, owner) then -- quem está num andar de cima ele não alcança: espera no salão
				table.insert(list, player)
			end
		end
	end
	return any, list
end

local function put(model: Model, name: string, value: any)
	if model:GetAttribute(name) ~= value then
		model:SetAttribute(name, value)
	end
end

-- o visual raro que o dono escolheu para ele (o número no DogLook; 0 = o do nível)
local function skinOf(index: number): number
	local owner = Registry.Plots.OwnerOf(Registry.Plots.Models()[index])
	local profile = owner and Registry.Data.Get(owner)
	return if profile then LookRules.Skin(profile.Data.Looks) else 0
end

local function draw(index: number, dog: Rules.Dog?, save: Rules.Save, fresh: boolean)
	local model = bodies[index]
	local frame = frameOf(index)
	if not dog or not frame then
		if model then
			bodies[index] = nil
			model:Destroy()
		end
		return
	end
	local def = Rules.Def("Dog", dog.Level)
	if not model then
		model = Instance.new("Model")
		model.Name = "Cao" .. index
		local root = Instance.new("Part") -- o alvo dos golpes e dos tiros; quem se vê é o cachorro de cada tela
		root.Name = "HumanoidRootPart"
		root.Anchored = true
		root.CanCollide, root.CanTouch, root.CastShadow = false, false, false
		root.Transparency = 1
		root.Size = Vector3.new(C.Dog.Hit[1], C.Dog.Hit[2], C.Dog.Hit[3])
		root.Parent = model
		model.PrimaryPart = root
		model:SetAttribute("IsGuard", true)
		model:SetAttribute("HomeDog", index)
		bodies[index] = model
	end
	put(model, "Level", dog.Level)
	put(model, "Name", save.Name)
	local skin = skinOf(index)
	if (tonumber(model:GetAttribute("Skin")) or 0) ~= skin then
		if model.Parent then
			model:SetAttribute("Turn", serverNow()) -- a tela de cada um mostra ele se transformando
		end
		model:SetAttribute("Skin", skin)
	end
	put(model, "MaxHealth", def.Health)
	put(model, "Health", dog.Health)
	put(model, "Knocked", dog.State == "down")
	if model:GetAttribute("State") ~= dog.State then
		model:SetAttribute("Since", serverNow())
		model:SetAttribute("State", dog.State)
	end
	local prey = if dog.State ~= "look" then dog.Target else nil -- o ladrão rival já chega como o número dele
	put(model, "Prey", if type(prey) == "number" then prey elseif prey then prey.UserId else nil)
	if fresh then
		model:SetAttribute("New", serverNow())
	end
	local root = model.PrimaryPart :: BasePart
	local at = frame * CFrame.new(dog.X, C.Dog.Hit[2] / 2, dog.Z) * CFrame.Angles(0, dog.Yaw, 0)
	if (root.Position - at.Position).Magnitude > 0.02 or root.CFrame.LookVector:Dot(at.LookVector) < 0.9995 then
		root.CFrame = at
	end
	if not model.Parent then
		model.Parent = folder
	end
end

local function log(player: any, event: string, value: number, fields: { [string]: string }?)
	if Registry.Analytics and Registry.Analytics.Log then
		Registry.Analytics.Log(player, event, value, fields)
	end
end

-- mais um ladrão posto para correr: conta no save do dono e ele fica sabendo
local function scared(owner: Player, key: string, thief: Player)
	local profile = Registry.Data.Get(owner)
	if not profile then
		return
	end
	local save = Rules.Clean(profile.Data.Guards)
	save.Out += 1
	profile.Data.Guards = save
	Registry.Remotes.NotifyPlayer(owner, key, { name = thief.DisplayName }, "good")
	Registry.Economy.Push(owner)
end

-- o mesmo para o ladrão rival (Game/Rivals dá o recado dele)
function HomeGuards.Caught(owner: Player)
	local profile = Registry.Data.Get(owner)
	if profile then
		local save = Rules.Clean(profile.Data.Guards)
		save.Out += 1
		profile.Data.Guards = save
		Registry.Economy.Push(owner)
	end
end

-- o cachorro desta base está de pé?
function HomeGuards.Awake(index: number): boolean
	local dog = system and system.DogOf(index)
	return dog ~= nil and dog.State ~= "down"
end

local function bite(player: any, index: number, level: number): boolean
	if type(player) == "number" then
		return Registry.Rivals ~= nil and Registry.Rivals.Bitten(player)
	end
	local def = Rules.Def("Dog", level)
	if not Registry.Combat.DamagePlayer(player, def.Damage, nil, "dog") then
		return false
	end
	Pace.Set(player, C.Dog.Slow, C.Dog.Hold)
	log(player, C.EventBite, level)
	local owner = Registry.Plots.OwnerOf(Registry.Plots.Models()[index])
	if owner and player.Character and player.Character:GetAttribute("Knocked") == true then
		scared(owner, "DOG_CAUGHT", player)
	end
	return true
end

local function hire(index: number, level: number?, seen: boolean?)
	local id = "Home" .. index
	local def = if level then Rules.Def("Guard", level) else nil
	local hall = Registry.Home.Frame(index)
	if not def or not hall then
		Registry.Guards.Fire(id)
		return
	end
	local function floor(at: any): CFrame
		return hall * CFrame.new(at.X, 0, at.Z) * CFrame.Angles(0, math.rad(at.Yaw), 0)
	end
	Registry.Guards.Hire(id, def.Kind, floor(C.Guard.Post), function()
		local _, list = crowd(index, holderOf(index))
		return list
	end, { HomeGuard = index, Level = level }, if seen then floor(C.Guard.Door) else nil)
end

local function after(player: Player, what: string, value: any)
	if what == "toss" then
		log(value, C.EventToss, 1)
		scared(player, "GUARD_THREW", value)
	elseif what == "name" then
		Registry.Plots.SkinKennel(player)
		Registry.Economy.Push(player)
	elseif what == "look" then
		if value.Bought then
			log(player, Config.Gifts.EventLook, 1, { visual = value.Kind })
			task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		end
		Registry.Economy.Push(player)
	end
end

function HomeGuards.OnPlot(player: Player)
	if system then
		system.OnPlot(player)
	end
end

-- o Economy chama depois de cobrar
function HomeGuards.OnBought(player: Player, kind: string)
	local profile = Registry.Data.Get(player)
	local save = Rules.Clean(if profile then profile.Data.Guards else nil)
	log(player, C.Event, if kind == "Dog" then save.Dog else save.Guard, { what = kind })
	if kind == "Dog" then
		Registry.Plots.SkinKennel(player)
	end
	if system then
		system.OnBought(player, kind)
	end
	Registry.Economy.Push(player)
end

function HomeGuards.OnRelease(index: number)
	if system then
		system.OnRelease(index)
	end
end

function HomeGuards.OnGate(index: number)
	if system then
		system.OnGate(index)
	end
end

function HomeGuards.OnKnock(player: Player)
	local index = Registry.Home.InsideOf(player)
	if system and index and player.Character then
		player.Character:SetAttribute("Tossed", index) -- a tela já prepara a cena; o Combat.getUp não mexe nisto: some ao cair na rua
		system.OnKnock(player, index)
	end
end

local function baseOf(model: Instance): number?
	return model:GetAttribute("HomeDog") or model:GetAttribute("HomeGuard")
end

function HomeGuards.Spares(model: Instance, player: Player): boolean
	local index = baseOf(model)
	return system ~= nil and index ~= nil and system.Spares(index, player)
end

function HomeGuards.Hurt(model: Instance, amount: number, attacker: Player?): boolean
	local index = baseOf(model)
	if not (system and index and system.Hurt(index, amount)) then
		return false
	end
	if attacker and Registry.Escape then
		Registry.Escape.Reveal(attacker) -- bateu: acabou o sumiço, como nos outros
	end
	return true
end

function HomeGuards.Bodies(): { any }
	local list = {}
	for index, model in bodies do
		local dog = system and system.DogOf(index)
		if dog and model.PrimaryPart then
			table.insert(list, { Model = model, Root = model.PrimaryPart, Down = dog.State == "down" or dog.State == "slip" or dog.State == "hold", Harmless = true, System = HomeGuards })
		end
	end
	return list
end

function HomeGuards.Slip(model: Model, seconds: number): boolean
	local index = baseOf(model)
	return system ~= nil and index ~= nil and system.Slip(index, seconds)
end

-- de perto: a tela só mostra o botão a Pet.Reach dele, e aqui sobra a folga de quem estava andando
function HomeGuards.Pet(player: Player): (boolean, string?)
	local index, root = Registry.Plots.IndexOf(player), rootOf(player)
	local body = if index then bodies[index] else nil
	if not (system and root and body and body.PrimaryPart) or (root.Position - body.PrimaryPart.Position).Magnitude > C.Dog.Pet.Reach + 8 then
		return false, nil
	end
	return system.Pet(player)
end

function HomeGuards.Rename(player: Player, name: any): (boolean, string?)
	if not system then
		return false, nil
	end
	return system.Rename(player, name)
end

function HomeGuards.Look(player: Player, kind: any): (boolean, string?)
	if not system then
		return false, nil
	end
	return system.Look(player, kind) -- com o motivo junto (um `and` aqui o deixaria para trás)
end

-- o botão da casinha, só do dono: sem cachorro, abre a tela para adotar; com ele, faz carinho (a tela escolhe o texto e o que fazer: GuardPanel)
local function button(built: Instance)
	local kennel = built:FindFirstChild("Kennel")
	local anchor = kennel and kennel:FindFirstChild("Anchor")
	local plot = built.Parent
	local index = plot and plot:GetAttribute("Index")
	if not kennel or not anchor or type(index) ~= "number" or anchor:FindFirstChild("KennelPrompt") then
		return
	end
	local has = (tonumber(kennel:GetAttribute("Level")) or 0) > 0
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "KennelPrompt"
	prompt.ActionText, prompt.ObjectText = if has then "Fazer carinho" else "Adotar", "Cachorro"
	prompt.HoldDuration = 0
	prompt.RequiresLineOfSight = false
	prompt.MaxActivationDistance = C.Dog.Pet.Reach
	prompt:SetAttribute("For", "Owner")
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", if has then "PROMPT_PET" else "PROMPT_ADOPT")
	prompt:SetAttribute("ObjectKey", "PROMPT_DOG")
	prompt.Parent = anchor
end

local function watch(plot: Model)
	local function onBuilt(built: Instance)
		if built.Name ~= "Built" then
			return
		end
		button(built)
		built.ChildAdded:Connect(function(child)
			if child.Name == "Kennel" then
				button(built)
			end
		end)
	end
	plot.ChildAdded:Connect(onBuilt)
	local now = plot:FindFirstChild("Built")
	if now then
		onBuilt(now)
	end
end

function HomeGuards.Init()
	if not C.On then
		return
	end
	folder = Instance.new("Folder")
	folder.Name = "HomeGuards"
	folder.Parent = workspace
	system = HomeGuards.Make({
		Now = os.clock,
		Indexes = function()
			local list = {}
			for index in Registry.Plots.Models() do
				table.insert(list, index)
			end
			return list
		end,
		Owner = holderOf,
		Save = function(player)
			local data = Registry.Plots.SaveOf(player)
			return if data then data.Guards or {} else nil
		end,
		Looks = function(player, new)
			local profile = Registry.Data.Get(player)
			if not profile or profile.CanSave ~= true or profile.Final == true then
				return nil
			end
			if new then
				profile.Data.Looks = new
			end
			return profile.Data.Looks or {}
		end,
		House = function(index)
			local owner = holderOf(index)
			local data = if owner then Registry.Plots.SaveOf(owner) else nil
			return if data then LevelRules.Level(data) else 1 -- o nível da base: o que ocupa o chão no lugar da casa
		end,
		Yard = yard,
		Crowd = crowd,
		Same = same,
		Draw = draw,
		Bite = bite,
		Hire = hire,
		Toss = function(player, index)
			local ok = Registry.Home.Toss(player, index, C.Toss.To, C.Toss.Fly)
			if player.Character then
				player.Character:SetAttribute("Tossed", nil)
			end
			return ok
		end,
		Chased = function(set)
			for id in set do
				if type(id) == "number" then
					set[id] = nil -- o ladrão rival não tem tela para avisar
				end
			end
			Chase.Report("dogs", set)
		end,
		Done = after,
		Later = function(seconds, fn)
			task.delay(seconds, fn)
		end,
	})
	for _, plot in Registry.Plots.Models() do
		watch(plot)
	end
	Registry.Remotes.HomeGuards.OnServerInvoke = function(player: Player, what: any, value: any)
		if not Registry.RateLimit.Allow(player, "HomeGuards", C.Rate) then
			return false, nil
		end
		if what == "Pet" then
			return HomeGuards.Pet(player)
		elseif what == "Name" then
			return HomeGuards.Rename(player, value)
		elseif what == "Look" then
			return HomeGuards.Look(player, value)
		end
		return false, nil
	end
	task.spawn(function()
		while true do
			task.wait(C.Dog.Tick)
			local ok, err = pcall(system.Step)
			if not ok then
				warn("[HomeGuards] laço falhou:", err)
			end
		end
	end)
end

return HomeGuards
