--[[
	Feedback (servidor): o botão de opinião. O jogador manda de 1 a 5 estrelas e um texto curto; a opinião
	vai para o DataStore Config.Feedback.StoreName e só o time lê (tools/feedback/ler.py). Nunca aparece para outros jogadores.
	  Feedback.Init()         - liga o remoto SendFeedback (RemoteFunction): (stars, text) -> (ok, motivo?)
	  Feedback.Make(deps)     - monta o sistema com o DataStore, o relógio e a versão do lugar de fora (o spec do Lune usa um falso)
	                            devolve { Submit(player, stars, text) -> (ok, motivo?) }
	Tudo vem do cliente e é conferido aqui: estrelas inteiras de 1 a 5, texto aparado (sem caracteres de controle:
	FeedbackRules.Clean) de até 300 letras, uma opinião
	a cada 600 s por jogador (guardado na memória do servidor). Falha do DataStore (ou Studio sem acesso à API)
	devolve o motivo FEEDBACK_FAIL; nunca dá erro no jogo.
	A NOTA RÁPIDA (o cartãozinho de 5 estrelas; as contas no Shared/RateRules) vai para o mesmo lugar, no mesmo formato, com o texto vazio:
	  Feedback.Took(player)            - ela já perguntou nesta visita (o convite da comunidade espera outra)
	  Feedback.Ask(player, valor)      - o Carry chama em cada entrega: true = esta é a hora (vai no aviso "Delivered" e a tela espera a vez dela)
	  remoto Rate ("Seen")             - o cartão apareceu: o Rated do save anda, e nesta visita não volta
	  remoto Rate ("Stars", n)         - a nota. 4 e 5 vão na hora; até 3, ela espera Config.UI.Rate.Hold s pelo texto do painel (uma opinião só, e não
	                                     duas); sem texto, ou se a pessoa sai do jogo, vai a nota sozinha
	  Feedback.OnPlayerRemoving(player)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local RateRules = require(ReplicatedStorage.Shared.RateRules)
local Rules = require(ReplicatedStorage.Shared.FeedbackRules)
local Registry = require(script.Parent.Registry)

local Feedback = {}

local Rate = Config.UI.Rate

export type Deps = {
	Store: { SetAsync: (any, string, any) -> any }?,
	Now: () -> number,
	PlaceVersion: number,
	Log: ((...any) -> ())?, -- avisos de falha (padrão: warn)
	-- a nota rápida (sem isto ela não pergunta nada): o save de quem está jogando, o tempo de jogo somado nas visitas e a espera
	Save: ((player: any) -> any)?,
	PlayTime: ((player: any) -> number)?,
	Later: ((seconds: number, fn: () -> ()) -> any)?,
	Held: ((player: any) -> boolean)?, -- a visita já é do convite da comunidade (Game/Club): a nota fica para outra
}

-- esta visita da pessoa: as entregas, se o servidor perguntou, se o cartão apareceu, se ela respondeu e a nota que espera o texto
type Visit = RateRules.Visit & { Asked: boolean?, Seen: boolean?, Done: boolean?, Held: number? }

function Feedback.Make(deps: Deps)
	local lastSent: { [number]: number } = {} -- UserId -> instante da última opinião (só na memória)
	local visits: { [any]: Visit } = {}
	local system = {}

	local function saveOf(player: any): any
		return if deps.Save then deps.Save(player) else nil
	end

	-- já deu a opinião: o cartãozinho não aparece mais
	local function answered(player: any)
		local save = saveOf(player)
		if save then
			save.Rated = 2
		end
	end

	function system.Submit(player: any, stars: any, text: any): (boolean, string?)
		if type(player) ~= "table" and typeof(player) ~= "Instance" then
			return false, "FEEDBACK_FAIL"
		end
		local userId = player.UserId
		if type(userId) ~= "number" then
			return false, "FEEDBACK_FAIL"
		end
		local now = deps.Now()
		if not Rules.CanSend(lastSent[userId], now) then -- a conferência barata vem primeiro
			return false, "FEEDBACK_WAIT"
		end
		local ok, reason = Rules.Validate(stars, text)
		if not ok then
			return false, reason
		end
		local store = deps.Store
		if store == nil then
			return false, "FEEDBACK_FAIL"
		end
		-- marca antes de gravar: dois pedidos ao mesmo tempo não passam; se a gravação falhar, solta de novo
		local before = lastSent[userId]
		lastSent[userId] = now
		local saved, err = pcall(function()
			store:SetAsync(Rules.Key(now, userId), {
				stars = stars,
				text = Rules.Clean(text),
				userId = userId,
				placeVersion = deps.PlaceVersion,
				at = now,
			})
		end)
		if not saved then
			lastSent[userId] = before
			local log = deps.Log or warn
			log("[Feedback] gravar falhou:", err)
			return false, "FEEDBACK_FAIL"
		end
		answered(player)
		local visit = visits[player]
		if visit then
			visit.Held = nil -- a opinião do painel vale pela nota que esperava o texto
		end
		return true, nil
	end

	-- a nota que esperava o texto vai sozinha
	local function flush(player: any, visit: Visit)
		local stars = visit.Held
		if stars then
			visit.Held = nil
			system.Submit(player, stars, "")
		end
	end

	function system.Ask(player: any, amount: any): boolean?
		local save = saveOf(player)
		if not save then
			return nil
		end
		local visit: Visit = visits[player] or { Count = 0, Sum = 0 }
		visits[player] = visit
		local good = RateRules.Good(visit, amount)
		if visit.Seen or deps.Held and deps.Held(player) or not RateRules.Asks(save.Rated, if deps.PlayTime then deps.PlayTime(player) else 0, good) then
			return nil
		end
		visit.Asked = true
		return true
	end

	function system.Took(player: any): boolean
		local visit = visits[player]
		return visit ~= nil and visit.Asked == true
	end

	function system.Seen(player: any)
		local visit, save = visits[player], saveOf(player)
		if visit and save and visit.Asked and not visit.Seen then
			visit.Seen = true
			save.Rated = RateRules.Seen(save.Rated)
		end
	end

	function system.Stars(player: any, stars: any)
		local visit = visits[player]
		if not visit or not visit.Seen or visit.Done or not Rules.Validate(stars, "") then
			return
		end
		visit.Done = true
		answered(player)
		if stars > Rate.Low then
			system.Submit(player, stars, "")
			return
		end
		visit.Held = stars
		if deps.Later then
			deps.Later(Rate.Hold, function()
				flush(player, visit)
			end)
		end
	end

	function system.Leave(player: any)
		local visit = visits[player]
		visits[player] = nil
		if visit then
			flush(player, visit)
		end
	end

	return system
end

function Feedback.Init()
	local store = nil
	local okStore, resultStore = pcall(function()
		return game:GetService("DataStoreService"):GetDataStore(Config.Feedback.StoreName)
	end)
	if okStore then
		store = resultStore
	else
		warn("[Feedback] DataStore indisponível:", resultStore)
	end
	local system = Feedback.Make({
		Store = store,
		Now = os.time,
		PlaceVersion = game.PlaceVersion,
		Save = function(player)
			local profile = Registry.Data.Get(player)
			return if profile and profile.CanSave and not profile.Final then profile.Data else nil
		end,
		PlayTime = function(player)
			return Registry.Data.PlayTimeNow(player)
		end,
		Later = task.delay,
		Held = function(player)
			return Registry.Club ~= nil and Registry.Club.Holds(player) == true
		end,
	})
	Feedback.Submit = system.Submit
	Feedback.Ask = system.Ask
	Feedback.Took = system.Took
	Feedback.OnPlayerRemoving = function(player: Player)
		task.spawn(system.Leave, player) -- gravar espera o Roblox: não segura a saída (e o save) dos outros sistemas
	end
	Registry.Remotes.Rate.OnServerEvent:Connect(function(player: Player, what: any, stars: any)
		if not Registry.RateLimit.Allow(player, "Rate", Rate.UseRate) then
			return
		end
		if what == "Seen" then
			system.Seen(player)
		elseif what == "Stars" then
			system.Stars(player, stars)
		end
	end)
	Registry.Remotes.SendFeedback.OnServerInvoke = function(player: Player, stars: any, text: any): (boolean, string?)
		-- clique duplo (ou de novo logo depois de uma recusa): "espere um segundo", não o "espere uns minutos" do FEEDBACK_WAIT,
		-- que é só para quem já mandou uma opinião
		if not Registry.RateLimit.Allow(player, "SendFeedback", Config.Feedback.CallsPerSecond) then
			return false, "FEEDBACK_SLOW"
		end
		local ok, result, reason = pcall(system.Submit, player, stars, text)
		if not ok then
			warn("[Feedback] SendFeedback falhou:", result)
			return false, "FEEDBACK_FAIL"
		end
		return result, reason
	end
end

return Feedback
