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
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.FeedbackRules)
local Registry = require(script.Parent.Registry)

local Feedback = {}

export type Deps = {
	Store: { SetAsync: (any, string, any) -> any }?,
	Now: () -> number,
	PlaceVersion: number,
	Log: ((...any) -> ())?, -- avisos de falha (padrão: warn)
}

function Feedback.Make(deps: Deps)
	local lastSent: { [number]: number } = {} -- UserId -> instante da última opinião (só na memória)
	local system = {}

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
		return true, nil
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
	})
	Feedback.Submit = system.Submit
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
