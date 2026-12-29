--[[
	Museum: o golpe do Museu do Sol (Workspace.BigHeists.MuseuSol, builder/museum.py; os números em Config.BigHeists.MuseuSol; as contas no
	Shared/MuseumRules). Segurar E no pedestal começa; o servidor sorteia os símbolos e manda um por vez (Event "MuseumStep"); o jogador
	responde pelo remote HeistKey (passo, símbolo). Acertar todos dentro do tempo dá o malote pelo mesmo caminho das lojas (Carry.Give com
	Kind = "shop": o pagamento é na base, uma vez só). Errar, demorar ou se afastar encerra e toca o alarme (reforço da polícia).
	Um jogador por vez: HeldBy no pedestal esconde o prompt dos outros. Vencer fecha o museu para ele por Reopen s; falhar, por Retry s.
	  Museum.Begin(player)              o prompt disparou
	  Museum.Answer(player, step, key)  a resposta (o HeistKey cai aqui; nada do que chega é confiável)
	  Museum.Tick(now)                  confere tempo, distância e nocaute do golpe em andamento
	  Museum.Player()                   quem está no desafio agora (ou nil)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local MuseumRules = require(ReplicatedStorage.Shared.MuseumRules)
local Rng = require(ReplicatedStorage.Shared.Rng)
local Registry = require(script.Parent.Registry)

local Museum = {}

local ID = "MuseuSol"
local H = Config.BigHeists[ID]
local TICK = 0.2 -- de quanto em quanto tempo o golpe em andamento é conferido (s)
local FAIL_TEXT = { wrong = "MUSEUM_WRONG", late = "MUSEUM_LATE", away = "MUSEUM_AWAY" }

type Run = { player: Player, session: MuseumRules.Session }

local register: BasePart? = nil
local run: Run? = nil -- o golpe em andamento
local rng: any = nil

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function send(player: Player, kind: string, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, kind, data)
	end
end

-- a distância do jogador até o pedestal (nil sem personagem)
local function distanceOf(player: Player): number?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if register and root and root:IsA("BasePart") then
		return (root.Position - register.Position).Magnitude
	end
	return nil
end

local function isKnocked(player: Player): boolean
	return player.Character ~= nil and player.Character:GetAttribute("Knocked") == true
end

local function sendStep(r: Run)
	local s = r.session
	send(r.player, "MuseumStep", {
		step = s.Step,
		total = #s.Keys,
		key = s.Keys[s.Step], -- só o símbolo deste passo: o seguinte sai quando este for respondido
		left = math.max(0, s.Stop - os.clock()),
		seconds = H.Seconds,
	})
end

---------------------------------------------------------------------
-- O golpe
---------------------------------------------------------------------

-- encerra o golpe em andamento: solta o pedestal, toca o alarme se for o caso, avisa a tela e fecha o museu para este jogador
local function finish(r: Run, reason: string, closeFor: number)
	if run ~= r then
		return
	end
	run = nil -- primeiro: outra resposta no mesmo instante não encontra nada
	r.session.Done = true
	if register then
		register:SetAttribute("HeldBy", 0)
	end
	local shops = Registry.Shops
	if shops then
		if closeFor > 0 then
			shops.Close(r.player, ID, closeFor)
		end
		if MuseumRules.Alarms(reason) then
			shops.StartAlarm(ID)
		end
	end
	send(r.player, "MuseumEnd", { reason = reason })
	local text = FAIL_TEXT[reason]
	if text then
		notify(r.player, text, nil, "bad")
	end
end

local function push(player: Player)
	if player.Parent and Registry.Economy then
		Registry.Economy.Push(player)
	end
end

local function lose(r: Run, reason: string)
	finish(r, reason, H.Retry)
	push(r.player)
end

local function win(r: Run)
	local carry = Registry.Carry
	local ok, key = false, nil
	if carry then
		ok, key = carry.Give(r.player, { Kind = "shop", Amount = H.Money, ShopId = ID, BackModel = H.BackModel })
	end
	if not ok then
		-- já estava com um malote (pegou outro no meio): nada é pago e o museu continua aberto para ele
		finish(r, "carrying", 0)
		if key then
			notify(r.player, key, nil, "bad")
		end
		return
	end
	finish(r, "won", H.Reopen)
	-- um erro aqui não pode pular o Push
	local okRobbed, err = pcall(Registry.Shops.Robbed, r.player, ID, register)
	if not okRobbed then
		warn("[Museum] Robbed falhou:", err)
	end
	if Registry.Missions then
		Registry.Missions.Count(r.player, "Caixas", 1)
	end
	push(r.player)
	-- como no caixa das lojas: quem está no começo do tutorial já aprendeu a roubar, e a seta aponta para a base
	if Registry.Tutorial and Registry.Tutorial.OnEvent then
		Registry.Tutorial.OnEvent(r.player, "RegisterDone", { shop = ID })
	end
end

function Museum.Player(): Player?
	return if run then run.player else nil
end

function Museum.Tick(now: number)
	local r = run
	if not r then
		return
	end
	local reason = MuseumRules.Broken(r.session, now, distanceOf(r.player), H.Leave, isKnocked(r.player))
	if reason then
		lose(r, reason)
	end
end

function Museum.Begin(player: Player)
	if run or not register or (Registry.Race and Registry.Race.IsRacing(player)) then
		return -- outro jogador já está no pedestal, ou este está na corrida
	end
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "MuseumBegin", Config.Robbery.RateLimit) then
		return
	end
	-- o prompt pode ser disparado de longe por um cliente modificado
	local distance = distanceOf(player)
	if not distance or distance > H.PromptDistance + Config.Robbery.DistanceSlack or distance > H.Leave then
		return
	end
	local shops, carry = Registry.Shops, Registry.Carry
	if not shops or not carry then
		return
	end
	local left = shops.ClosedFor(player, ID)
	if left > 0 then
		notify(player, "SHOP_CLOSED", { time = left }, "bad")
		return
	end
	if carry.IsCarrying(player) then
		notify(player, "ROB_CARRYING", nil, "bad")
		return
	end
	if isKnocked(player) then
		notify(player, "ROB_KNOCKED", nil, "bad")
		return
	end
	if shops.Slow and shops.Slow(player, ID) then
		return
	end
	local r: Run = { player = player, session = MuseumRules.New(rng, H.Keys, os.clock(), H.Seconds) }
	run = r
	register:SetAttribute("HeldBy", player.UserId)
	sendStep(r)
	if Registry.Analytics and Registry.Analytics.OnRegisterStarted then
		local ok, err = pcall(Registry.Analytics.OnRegisterStarted, player, ID)
		if not ok then
			warn("[Museum] Analytics falhou:", err)
		end
	end
	task.spawn(function()
		while run == r do
			local ok, err = pcall(Museum.Tick, os.clock())
			if not ok then
				warn("[Museum] erro no laço:", err)
				finish(r, "left", 0) -- o pedestal nunca fica preso
			end
			task.wait(TICK)
		end
	end)
end

function Museum.Answer(player: Player, step: any, key: any)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "HeistKey", H.AnswerRate) then
		return
	end
	if not run or run.player ~= player then
		return
	end
	Museum.Tick(os.clock()) -- longe, tonto ou sem tempo: a resposta já não vale
	local r = run
	if not r then
		return
	end
	local result = MuseumRules.Answer(r.session, step, key, os.clock())
	if result == "next" then
		sendStep(r)
	elseif result == "won" then
		win(r)
	elseif result == "wrong" or result == "late" then
		lose(r, result)
	end
end

function Museum.OnPlayerRemoving(player: Player)
	local r = run
	if r and r.player == player then
		finish(r, "left", H.Retry)
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

function Museum.Init()
	local folder = Workspace:WaitForChild("BigHeists", 10)
	local model = folder and folder:FindFirstChild(ID)
	local pedestal = model and model:FindFirstChild("Register")
	if not (model and pedestal and pedestal:IsA("BasePart")) then
		warn("[Museum] Workspace.BigHeists." .. ID .. ".Register não existe")
		return
	end
	register = pedestal
	rng = Rng.new(math.floor(os.clock() * 1e6) + os.time())
	local alarm = model:FindFirstChild("Alarm")
	if Registry.Shops then
		Registry.Shops.AddAlarm(ID, if alarm and alarm:IsA("BasePart") then alarm else nil)
	end

	pedestal:SetAttribute("ShopId", ID)
	pedestal:SetAttribute("HeldBy", 0)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Prompt"
	prompt.ActionText = "Pegar a máscara"
	prompt.ObjectText = "Museu do Sol"
	prompt.HoldDuration = H.Hold
	prompt.MaxActivationDistance = H.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("Gate", ID)
	prompt:SetAttribute("Hold", H.Hold)
	prompt:SetAttribute("ActionKey", "PROMPT_MUSEUM")
	prompt:SetAttribute("ObjectKey", "SHOP_" .. ID)
	prompt.Triggered:Connect(Museum.Begin)
	prompt.Parent = pedestal

	Registry.Remotes.HeistKey.OnServerEvent:Connect(Museum.Answer)
end

return Museum
