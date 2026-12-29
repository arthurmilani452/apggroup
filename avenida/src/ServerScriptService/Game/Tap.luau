--[[
	Tap (servidor): O GATO DA MÁQUINA (Config.Tap; as contas no Shared/TapRules). O gatinho mecânico mascarado morde a máquina de dinheiro da casa
	invadida e, por alguns minutos, manda uma parte do que ela imprime para o cofre de quem o pôs. Quem decide é aqui: a tela não pede nada, só mostra.
	- Pôr: dentro da casa invadida, segurando o botão da máquina, com as mesmas travas do cofre (Invasion.CanTap). Um por máquina e um por ladrão. Ele é
	  de corda: depois de voltar descansa conforme o que trouxe, e o save guarda até quando.
	- Puxar: o Economy pergunta a cada passo da máquina da vítima (Tap.Pull) e só o que coube no cofre do ladrão sai dela. O vizinho que não está
	  jogando não perde nada: quem paga é o jogo, com o mesmo teto.
	- Arrancar: o dono, ou alguém da quadrilha dele, na caixinha da parede da casa, do lado de fora. O gatinho foge para o bueiro (a cena é da tela).
	- Os dois entraram na mesma quadrilha com o gato na máquina: ele volta na hora, e os dois sabem por quê.
	  Tap.Check(player, plot)         - dá para pôr agora? (a resposta, a chave do aviso)
	  Tap.Put(player, plot) / Cut(player, plot) - (deu certo, a chave do aviso)
	  Tap.Pull(player, renda, dt)     - quanto sai da máquina dele neste passo (já foi para o cofre de quem pôs o gato)
	  Tap.State(player)               - { Ready, On?, Bite? } para o State: a corda, o gato dele e o que está na máquina dele
	  Tap.OnPlot(index)               - a casa foi refeita: o botão de novo na máquina (o Invasion chama)
	  Tap.OnPlotGone(index)           - a casa saiu do terreno: o gato volta
	  Tap.Make(deps)                  - as mesmas regras com o relógio, as casas e os envios de fora (o spec do Lune usa falsos)
	As telas leem o atributo Taps de ReplicatedStorage.Dispute (TapRules.Decode).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Rules = require(ReplicatedStorage.Shared.TapRules)
local Registry = require(script.Parent.Registry)

local Tap = {}

local C = Config.Tap

Tap.Warn = warn -- o spec troca

export type Victim = { Id: number, Name: string, Player: any?, Income: number }
export type Live = { Plot: number, From: number, At: number, Until: number, Thief: any, Victim: Victim, Got: number, Worth: number }
export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Now: () -> number, -- segundos Unix
	Victim: (plot: number) -> Victim?, -- quem mora no terreno; sem Player = um vizinho que não está jogando
	PlotOf: (player: any) -> number?,
	Income: (player: any) -> number, -- o que a máquina dele rende por segundo, com tudo
	Same: (a: any, b: any) -> boolean, -- os dois são da mesma quadrilha?
	Can: (plot: number, player: any) -> (boolean, string?), -- está na máquina, com a porta aberta e sem nada que proteja a casa?
	Near: (plot: number, player: any) -> boolean, -- está na caixinha da parede?
	Pay: (player: any, amount: number) -> number, -- põe no cofre dele e devolve quanto coube
	Show: (taps: { Rules.Tap }) -> (), -- o que toda tela lê
	Tell: (player: any, key: string, args: { [string]: any }?) -> (),
	Ended: (tap: Live, how: string) -> (), -- "cut", "time" ou "gone": a cena e as contas
}

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Tap.Make(deps: Deps)
	local system = {}
	local byPlot: { [number]: Live } = {} -- o terreno da vítima -> o gato que está nele

	local function after(fn: (...any) -> (), ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			Tap.Warn("[Tap] o depois falhou:", err)
		end
	end

	-- o campo Tap do save, sempre inteiro; nil = não dá para escrever nele agora
	local function saveOf(player: any): Rules.Save?
		local profile = if player then deps.Profile(player) else nil
		if not open(profile) then
			return nil
		end
		local data = (profile :: any).Data
		local save = Rules.Clean(data.Tap, deps.Now())
		data.Tap = save
		return save
	end

	local function of(thief: any): Live?
		for _, tap in byPlot do
			if tap.Thief == thief then
				return tap
			end
		end
		return nil
	end

	local function show()
		local list = {}
		for _, tap in byPlot do
			table.insert(list, tap)
		end
		after(deps.Show, list)
	end

	-- o gato volta: a corda conta a partir de agora, conforme o que trouxe
	local function finish(tap: Live, how: string)
		byPlot[tap.Plot] = nil
		local save = saveOf(tap.Thief)
		if save then
			save.Ready = deps.Now() + Rules.Wind(tap.Worth)
			save.Brought += tap.Got
		end
		show()
		after(deps.Ended, tap, how)
	end

	-- dá para pôr agora? (false, a chave do aviso): o botão pergunta quando a pessoa começa a segurar, e o Put de novo no fim. Não muda nada
	function system.Check(player: any, plot: number): (boolean, string?)
		local save, from, victim = saveOf(player), deps.PlotOf(player), deps.Victim(plot)
		if not save or not from or not victim or from == plot or victim.Player == player then
			return false, nil
		end
		if of(player) then
			return false, "TAP_BUSY"
		end
		if byPlot[plot] then
			return false, "TAP_TAKEN"
		end
		local ok, why = deps.Can(plot, player)
		if not ok then
			return false, why
		end
		if save.Ready > deps.Now() then
			return false, "TAP_WIND"
		end
		return true, nil
	end

	function system.Put(player: any, plot: number): (boolean, string?)
		local ok, why = system.Check(player, plot)
		if not ok then
			return false, why
		end
		local now, save, victim = deps.Now(), saveOf(player) :: Rules.Save, deps.Victim(plot) :: Victim
		local tap: Live = {
			Plot = plot, From = deps.PlotOf(player) :: number, At = now, Until = now + C.Last, Thief = player, Victim = victim, Got = 0, Worth = 0,
		}
		byPlot[plot] = tap
		save.Put += 1
		save.Ready = tap.Until + Rules.Wind(C.Cap * C.Last) -- a corda cheia desde já: sair do jogo no meio não a dá de graça. Quando ele volta, é a de verdade
		show()
		after(deps.Tell, player, "TAP_PUT", { name = victim.Name })
		if victim.Player then
			after(deps.Tell, victim.Player, "TAP_IN", { name = player.DisplayName })
		end
		return true, nil
	end

	function system.Cut(player: any, plot: number): boolean
		local tap = byPlot[plot]
		local owner = if tap then tap.Victim.Player else nil
		if not tap or not owner or player == tap.Thief then
			return false
		end
		if player ~= owner and not deps.Same(player, owner) or not deps.Near(plot, player) then
			return false
		end
		finish(tap, "cut")
		after(deps.Tell, tap.Thief, "TAP_CUT", { name = player.DisplayName, amount = math.floor(tap.Got) })
		if player == owner then
			after(deps.Tell, owner, "TAP_OFF", { name = tap.Thief.DisplayName })
		else
			after(deps.Tell, player, "TAP_OFF", { name = tap.Thief.DisplayName })
			after(deps.Tell, owner, "TAP_OFF_BY", { name = player.DisplayName })
		end
		return true
	end

	-- um passo do gato: põe a parte dele no cofre do ladrão e devolve o que coube
	local function pull(tap: Live, income: number, dt: number): number
		local own = deps.Income(tap.Thief)
		local got = deps.Pay(tap.Thief, Rules.Rate(income, own) * dt)
		if got > 0 then
			tap.Got += got
			tap.Worth += got / own
		end
		return got
	end

	function system.Pull(player: any, income: number, dt: number): number
		local plot = deps.PlotOf(player)
		local tap = if plot then byPlot[plot] else nil
		return if tap and tap.Victim.Player == player then pull(tap, income, dt) else 0
	end

	function system.Tick(dt: number)
		local now = deps.Now()
		for plot, tap in table.clone(byPlot) do
			if now > tap.Until then
				finish(tap, "time")
				after(deps.Tell, tap.Thief, "TAP_DONE", { name = tap.Victim.Name, amount = math.floor(tap.Got) })
			elseif tap.Victim.Player and deps.Same(tap.Thief, tap.Victim.Player) then
				finish(tap, "gone") -- viraram da mesma quadrilha com ele na máquina: amigo não puxa luz de amigo
				after(deps.Tell, tap.Thief, "TAP_MATE", { name = tap.Victim.Name })
				after(deps.Tell, tap.Victim.Player, "TAP_MATE", { name = tap.Thief.DisplayName })
			elseif not tap.Victim.Player then
				local neighbor = deps.Victim(plot)
				if neighbor and neighbor.Id == tap.Victim.Id then
					pull(tap, neighbor.Income, dt) -- quem paga é o jogo
				else
					system.OnPlotGone(plot)
				end
			end
		end
	end

	function system.OnPlotGone(plot: number)
		local tap = byPlot[plot]
		if tap then
			finish(tap, "gone")
			after(deps.Tell, tap.Thief, "TAP_GONE", { name = tap.Victim.Name, amount = math.floor(tap.Got) })
		end
	end

	-- antes do save final: o ladrão guarda a corda; a vítima leva a casa embora
	function system.OnPlayerRemoving(player: any)
		for _, tap in table.clone(byPlot) do
			if tap.Thief == player then
				finish(tap, "gone")
			elseif tap.Victim.Player == player then
				system.OnPlotGone(tap.Plot)
			end
		end
	end

	function system.State(player: any): any?
		local save = saveOf(player)
		if not save then
			return nil
		end
		local out: any = { Ready = if save.Ready > deps.Now() then save.Ready else 0 }
		local mine = of(player)
		if mine then
			out.On = { Plot = mine.Plot, Name = mine.Victim.Name, Until = mine.Until, Got = math.floor(mine.Got) }
		end
		local plot = deps.PlotOf(player)
		local bite = if plot then byPlot[plot] else nil
		if bite then
			out.Bite = { Plot = bite.From, Name = bite.Thief.DisplayName, Until = bite.Until }
		end
		return out
	end

	function system.On(plot: number): boolean
		return byPlot[plot] ~= nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil
local boxes: { [number]: BasePart } = {} -- o terreno da vítima -> a caixinha da parede, enquanto o gato está lá
local holds: { [any]: { [string]: number } } = {} -- desde quando cada um segura cada botão
local told: { [any]: { [string]: number } } = {} -- o mesmo aviso não se repete em seguida

local function dataOf(player: any): any?
	local profile = Registry.Data.Get(player)
	return if type(profile) == "table" and type(profile.Data) == "table" then profile.Data else nil
end

local function rootOf(player: any): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function tell(player: any, key: string, args: { [string]: any }?)
	local fields = args or {}
	if key == "TAP_WIND" then -- quanto falta da corda: o aviso leva o tempo já escrito
		local state = system.State(player)
		local left = math.max(1, math.ceil((if state then state.Ready else 0) - workspace:GetServerTimeNow()))
		fields.time = string.format("%d:%02d", left // 60, left % 60)
	end
	local good = key == "TAP_PUT" or key == "TAP_OFF" or key == "TAP_OFF_BY" or key == "TAP_DONE"
	Registry.Remotes.NotifyPlayer(player, key, fields, if good then "good" elseif key == "TAP_GONE" or key == "TAP_MATE" then "info" else "bad")
end

-- o "não" de um botão, sem repetir enquanto a pessoa insiste
local function refuse(player: any, key: string?)
	if not key then
		return
	end
	local list = told[player] or {}
	told[player] = list
	local now = os.clock()
	if now - (list[key] or -math.huge) >= Config.Invasion.NotifyEvery then
		list[key] = now
		tell(player, key)
	end
end

-- segurou até o fim? O servidor confere o tempo, como nos botões da invasão
local function held(prompt: ProximityPrompt, key: string, hold: number, began: ((player: any) -> ())?, done: (player: any) -> ())
	prompt.PromptButtonHoldBegan:Connect(function(player: Player)
		local list = holds[player] or {}
		holds[player] = list
		list[key] = os.clock()
		if began then
			began(player)
		end
	end)
	prompt.Triggered:Connect(function(player: Player)
		local list = holds[player]
		local from = list and list[key]
		if from then
			list[key] = nil
			local time = os.clock() - from
			if time >= hold * Config.Invasion.HoldTolerance and time <= hold + Config.Invasion.HoldMargin and Registry.RateLimit.Allow(player, key, 2) then
				done(player)
			end
		end
	end)
end

local function button(parent: Instance, name: string, who: string, index: number, keys: { string }, texts: { string }, hold: number, near: number): ProximityPrompt
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = name
	prompt.ActionText, prompt.ObjectText = texts[1], texts[2]
	prompt.HoldDuration = hold
	prompt.MaxActivationDistance = near
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", who)
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", keys[1])
	prompt:SetAttribute("ObjectKey", keys[2])
	prompt.Parent = parent
	return prompt
end

-- o ponto do botão na máquina daquele terreno (o Built é refeito a cada melhoria)
local function pointOf(index: number): Attachment?
	local plot = Registry.Plots.Models()[index]
	local mint = plot and plot:FindFirstChild("Built") and plot.Built:FindFirstChild("Mint")
	local anchor = mint and mint:FindFirstChild("Anchor")
	local point = anchor and anchor:FindFirstChild("TapPoint")
	return if point and point:IsA("Attachment") then point else nil
end

function Tap.OnPlot(index: number)
	if not C.On or not system then
		return
	end
	local plot = Registry.Plots.Models()[index]
	local mint = plot and plot:FindFirstChild("Built") and plot.Built:FindFirstChild("Mint")
	local anchor = mint and mint:FindFirstChild("Anchor")
	if not anchor or anchor:FindFirstChild("TapPoint") then
		return
	end
	local point = Instance.new("Attachment")
	point.Name = "TapPoint"
	point.Position = Vector3.new(C.Point[1], C.Point[2], C.Point[3])
	point.Parent = anchor
	local prompt = button(point, "TapPrompt", "Invader", index, { "PROMPT_TAP", "PROMPT_TAP_AT" }, { "Puxar um gato", "Máquina de dinheiro" }, C.Hold, C.Near)
	held(prompt, "Tap", C.Hold, function(player)
		local ok, why = system.Check(player, index)
		if not ok then
			refuse(player, why)
		end
	end, function(player)
		local ok, why = system.Put(player, index)
		if not ok then
			refuse(player, why)
		end
	end)
	Tap.Boxes() -- a casa pode ter mudado de nível: a caixinha vai para a parede nova
end

-- a caixinha de cada casa com um gato: uma peça invisível com o botão ARRANCAR, só para o dono e a quadrilha dele. O desenho é de cada tela
function Tap.Boxes()
	local on: { [number]: boolean } = {}
	for index, plot in Registry.Plots.Models() do
		local owner = Registry.Plots.OwnerOf(plot)
		local data = if owner and system.On(index) then dataOf(owner) else nil
		local anchors = plot:FindFirstChild("Anchors")
		local door = anchors and anchors:FindFirstChild("Door")
		if data and anchors and anchors:IsA("BasePart") and door and door:IsA("Attachment") then
			on[index] = true
			local at = C.Box[if LevelRules.IsTower(LevelRules.Level(data)) then #C.Box else math.clamp(math.floor(tonumber(data.House) or 1), 1, #C.Box - 1)] -- o último é o do prédio
			local box = boxes[index]
			if not box then
				box = Instance.new("Part")
				box.Name = "TapBox"
				box.Anchored, box.Transparency = true, 1
				box.CanCollide, box.CanTouch, box.CanQuery, box.CastShadow = false, false, false, false
				box.Size = Vector3.new(C.BoxSize[1], C.BoxSize[2], C.BoxSize[3])
				local prompt = button(box, "CutPrompt", "Home", index, { "PROMPT_TAP_CUT", "PROMPT_TAP_BOX" }, { "Arrancar o gato", "Caixa de luz" }, C.CutHold, C.CutNear)
				held(prompt, "TapCut", C.CutHold, nil, function(player)
					system.Cut(player, index)
				end)
				boxes[index] = box
			end
			box.CFrame = anchors.CFrame * CFrame.new(door.Position.X + at[1], at[2], door.Position.Z + C.BoxSize[3] / 2)
			box.Parent = workspace
		end
	end
	for index, box in boxes do
		if not on[index] then
			box:Destroy()
			boxes[index] = nil
		end
	end
end

-- quanto a máquina dele imprime por segundo, com tudo (o que o Economy paga a cada passo)
local function incomeOf(player: any): number
	local data = dataOf(player)
	return if data then Formulas.FarmIncome(data.Farm) * Registry.Bonus.Of(player, "Farm") * Registry.Crown.Times(player) else 0
end

local HOW = { cut = "cortado", time = "tempo", gone = "saiu" }

function Tap.Init()
	if not C.On then
		return
	end
	local folder = Registry.Crown.Folder()
	system = Tap.Make({
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Now = function()
			return workspace:GetServerTimeNow()
		end,
		Victim = function(plot)
			local model = Registry.Plots.Models()[plot]
			local owner = model and Registry.Plots.OwnerOf(model)
			if owner then
				return { Id = owner.UserId, Name = owner.DisplayName, Player = owner, Income = incomeOf(owner) }
			end
			local neighbors = Registry.Neighbors
			local ok, list = pcall(function()
				return if neighbors and neighbors.Bases then neighbors.Bases() else {}
			end)
			for _, other in if ok and type(list) == "table" then list else {} do
				if other.Plot == plot then
					return { Id = other.Id, Name = tostring(other.Name), Income = tonumber(other.Income) or 0 }
				end
			end
			return nil
		end,
		PlotOf = function(player)
			return Registry.Plots.IndexOf(player)
		end,
		Income = incomeOf,
		Same = function(a, b)
			local gangs = Registry.Gangs
			local ok, same = pcall(function()
				return gangs ~= nil and gangs.Same(a, b) == true
			end)
			return ok and same
		end,
		Can = function(plot, player)
			local point = pointOf(plot)
			if not point then
				return false, nil
			end
			return Registry.Invasion.CanTap(plot, player, point.WorldPosition)
		end,
		Near = function(plot, player)
			local box, root = boxes[plot], rootOf(player)
			return box ~= nil and root ~= nil and player.Character:GetAttribute("Knocked") ~= true
				and (root.Position - box.Position).Magnitude <= C.CutNear + Config.Invasion.DistanceSlack
		end,
		Pay = function(player, amount)
			local fit = Registry.Economy.AddVault(player, amount)
			if fit > 0 and Registry.Ranking then
				Registry.Ranking.Earned(player, fit) -- dinheiro que entrou conta na semana, como o da própria máquina
			end
			return fit
		end,
		Show = function(taps)
			folder:SetAttribute("Taps", Rules.Encode(taps))
			Tap.Boxes()
		end,
		Tell = tell,
		Ended = function(tap, how)
			Registry.Remotes.Event:FireAllClients("TapEnd", { plot = tap.Plot, from = tap.From, how = how })
			if tap.Victim.Player and how == "cut" then
				Registry.Economy.Push(tap.Victim.Player) -- a máquina dele voltou inteira
			end
			if Registry.Analytics then
				Registry.Analytics.Log(tap.Thief, C.Event, math.floor(tap.Got), { como = HOW[how] })
			end
		end,
	})
	for _, name in { "Check", "Put", "Cut", "Pull", "State", "On", "OnPlotGone" } do
		(Tap :: any)[name] = system[name]
	end
	folder:SetAttribute("Taps", "")
	for index in Registry.Plots.Models() do
		Tap.OnPlot(index) -- as casas que já estavam de pé
	end
	task.spawn(function()
		local last = os.clock()
		while true do
			task.wait(C.Tick)
			local now = os.clock()
			local dt = math.min(now - last, 5)
			last = now
			local ok, err = pcall(system.Tick, dt)
			if not ok then
				Tap.Warn("[Tap] o passo falhou:", err)
			end
		end
	end)
end

function Tap.OnPlayerRemoving(player: Player)
	holds[player], told[player] = nil, nil
	if system then
		system.OnPlayerRemoving(player)
	end
end

return Tap
