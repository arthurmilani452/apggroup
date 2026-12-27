--[[
	TreadmillReferee: o juiz dos seis mini-jogos da esteira (regras no Shared/TreadmillPlay, números no Config.TreadmillPlay). O servidor decide tudo:
	quando vem um jogo, qual (a semente), se o toque valeu, quanto ele vale e que medalha deu.
	- Sozinho: o Treadmill.Step de quem tem esteira chama Step a cada passo, dizendo se ele está correndo em cima da PRÓPRIA lona agora. Correu
	  Config.TreadmillPlay.First segundos sem sair: vem o primeiro jogo; depois um a cada 35 a 40 s, um de cada vez, sorteado (nunca o mesmo duas vezes
	  seguidas). Saiu da lona por mais de Grace: o jogo acaba ali, e sair e voltar não faz o próximo chegar antes. Ninguém tocou em nada: vai embora.
	- Do quadro (Pick, pelo Treadmill): começa na hora, no lugar do que estiver rolando; quem está fora da lona tem Pick.Wait segundos para subir. Só
	  paga se já passou a hora de um jogo pagar (Play.PaysAt, contado do último que pagou alguma coisa): antes disso, e no nível máximo, vale pela medalha.
	- O jogo vai no atributo Game do modelo da esteira ("número;jogo;semente;começo", no relógio do servidor): a tela de quem corre e a de quem
	  olha montam o mesmo jogo com ele.
	- A tela de quem corre manda cada toque pelo remoto TreadmillPlay (número do jogo, hora do toque, valor). O juiz só aceita o do jogo de agora, de
	  até Lag segundos atrás, na ordem e no ritmo do Play.Accept. Tudo é julgado Wait segundos depois, com a mesma conta da tela (Play.Tally). Os toques
	  aceitos vão no atributo Act (os outros veem o boneco pular na hora certa, e quem chega no meio monta o jogo como ele está).
	- O prêmio é tempo de corrida: Step devolve quantos segundos a mais a barra ganha agora, e o Treadmill soma com o que ele correu (a esteira
	  de treino e o passe 2x valem igual). Jogando tudo e acertando tudo dá no máximo uns 9% a mais. Errar não tira nada.
	- O fim: o recorde e a medalha entram no save (Data.Toys, Play.Finish); o primeiro ouro de cada jogo dá um decodificador raro e os seis de ouro, um
	  épico, uma vez na vida (a marca e o prêmio mudam juntos, sem esperar nada no meio, como nas Missions).
	  • Referee.Step(player, model, running, top) -> segundos     top = já está no nível máximo
	  • Referee.Pick(player, kind) -> aceitou?                      o botão do quadro (quem é e onde está, o Treadmill já conferiu)
	  • Referee.OnPress(player, id, t, value)                       o remoto
	  • Referee.Drop(player)                                        a esteira mudou ou ele saiu do jogo
	  • Referee.Now() -> number                                     o relógio (a conferência ao vivo troca)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Play = require(ReplicatedStorage.Shared.TreadmillPlay)
local Registry = require(script.Parent.Registry)

local Referee = {}

local P = Config.TreadmillPlay
local MEDALS = { [0] = "nenhuma", "bronze", "prata", "ouro" } -- só para o registro

-- hits = os acertos já pagos; pays = este paga; picked = veio do quadro; over = o fim já foi para o save
type Round = { id: number, game: any, start: number, model: Model, presses: { any }, hits: number, pays: boolean, picked: boolean, over: boolean }
-- begun = o começo do último jogo que podia pagar (o próximo sozinho conta dele); last = o do último que pagou mesmo (o do quadro conta deste)
type State = {
	since: number?, seen: number, nextAt: number, begun: number?, last: number?, roll: number, kind: string?, round: Round?,
	wanted: { kind: string, till: number }?,
}

local states: { [any]: State } = {}
local serial = 0
local random = Random.new()

function Referee.Now(): number
	return Workspace:GetServerTimeNow()
end

local function stateOf(player: any): State
	local state = states[player]
	if not state then
		state = { since = nil, seen = 0, nextAt = 0, begun = nil, last = nil, roll = random:NextNumber(), kind = nil, round = nil, wanted = nil }
		states[player] = state
	end
	return state
end

local function clear(state: State)
	local round = state.round
	state.round = nil
	if round and round.model.Parent then
		round.model:SetAttribute("Game", nil)
		round.model:SetAttribute("Act", nil)
	end
end

local function open(state: State, model: Model, now: number, kind: string, pays: boolean, picked: boolean)
	serial += 1
	local seed, start = random:NextInteger(1, 2 ^ 31 - 2), math.floor((now + P.Lead) * 1000 + 0.5) / 1000 -- (os milésimos que cabem no atributo)
	state.kind = kind
	if pays then
		state.begun, state.roll = start, random:NextNumber()
	end
	state.round = { id = serial, game = Play.Make(kind, seed), start = start, model = model, presses = {}, hits = 0, pays = pays, picked = picked, over = false }
	model:SetAttribute("Act", nil)
	model:SetAttribute("Game", Play.Encode(serial, kind, seed, start))
end

-- um erro num envio só avisa: nunca desfaz o prêmio nem segura o jogo
local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[TreadmillReferee] " .. what .. " falhou:", err)
	end
end

-- o jogo acabou, com a conta fechada: o recorde e a medalha no save, e o prêmio do ouro
local function settle(player: any, round: Round, tally: any)
	local kind, score = round.game.Kind, Play.Score(round.game, tally)
	if Registry.Analytics then
		try("o registro", Registry.Analytics.Log, player, Config.Analytics.Toy, tally.Hits, {
			jogo = kind, medalha = MEDALS[Play.Medal(kind, score)], veio = if round.picked then "quadro" else "sozinho",
		})
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	if not profile or profile.CanSave ~= true or profile.Final == true then
		return
	end
	local data = profile.Data
	data.Toys = Play.Clean(data.Toys)
	local fin = Play.Finish(data.Toys, kind, score)
	for _, prize in { if fin.First then "Gold" else false, if fin.All then "All" else false } do
		if prize then
			MissionRules.Give(Config.Missions, Config.Escape, data, { Decoder = P.Prize[prize].Decoder }, 0)
		end
	end
	for _, prize in { if fin.First then "Gold" else false, if fin.All then "All" else false } do
		if prize and Registry.Remotes then
			try("o aviso", Registry.Remotes.NotifyPlayer, player, P.Prize[prize].Text, nil, "good")
		end
	end
	if (fin.First or fin.All) and Registry.Economy then
		try("o State", Registry.Economy.Push, player)
	end
end

-- a conta até t: quantos segundos de corrida os acertos novos valem; no fim, a medalha
local function judge(player: any, state: State, round: Round, t: number): number
	if #round.presses == 0 then
		return 0 -- ninguém está jogando: o que caiu sozinho na faixa dele não conta
	end
	local tally, gain = Play.Tally(round.game, round.presses, t), 0
	local each, perfect = Play.Worth(round.game)
	if tally.Hits > round.hits then
		if round.pays then
			gain = each * (tally.Hits - round.hits)
			state.last = round.start
		end
		round.hits = tally.Hits
	end
	if tally.Over and not round.over then
		round.over = true
		gain += if round.pays and Play.Perfect(round.game, tally) then perfect else 0
		settle(player, round, tally)
	end
	return gain
end

-- tira o jogo da esteira. O que já aconteceu nele é julgado agora: quem emenda outro na festa, ou pula fora, não perde a medalha
local function close(player: any, state: State, now: number): number
	local round = state.round
	if not round then
		return 0
	end
	local gain = judge(player, state, round, now - round.start)
	clear(state)
	state.nextAt = Play.NextAt(now, state.begun, state.roll)
	return gain
end

function Referee.Step(player: any, model: Model, running: boolean, top: boolean): number
	local state, now = stateOf(player), Referee.Now()
	local gain = 0
	if state.round and state.round.model ~= model then
		gain += close(player, state, now)
	end
	if running then
		if not state.since then
			state.since = now
			state.nextAt = Play.NextAt(now, state.begun, state.roll)
		end
		state.seen = now
	elseif state.since and now - state.seen > P.Grace then
		state.since = nil
		gain += close(player, state, now)
	end
	local wanted = state.wanted
	if wanted and (running or now > wanted.till) then
		state.wanted = nil
		if now <= wanted.till then
			gain += close(player, state, now)
			open(state, model, now, wanted.kind, not top and now + P.Lead >= Play.PaysAt(state.last, state.roll), true)
			return gain
		end
	end
	local round = state.round
	if round then
		local t = now - round.start - P.Wait
		gain += judge(player, state, round, t)
		if t >= Play.EndsAt(round.game, round.presses) or Play.Idle(round.presses, t) then
			gain += close(player, state, now)
		end
	elseif running and not top and now >= state.nextAt then
		open(state, model, now, Play.Draw(state.kind, random:NextNumber()), true, false)
	end
	return gain
end

function Referee.Pick(player: any, kind: any): boolean
	if type(kind) ~= "string" or not table.find(Play.Kinds, kind) then
		return false
	end
	stateOf(player).wanted = { kind = kind, till = Referee.Now() + P.Pick.Wait }
	return true
end

function Referee.OnPress(player: any, id: any, t: any, value: any)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "TreadmillPlay", P.Rate) then
		return
	end
	local state = states[player]
	local round = state and state.round
	if not round or id ~= round.id or type(t) ~= "number" or t ~= t then
		return
	end
	local late = Referee.Now() - t
	if late > P.Lag or late < -P.Ahead then
		return
	end
	if Play.Accept(round.game, round.presses, t - round.start, value) then
		round.model:SetAttribute("Act", Play.EncodePresses(round.presses))
	end
end

function Referee.Drop(player: any)
	local state = states[player]
	if state then
		clear(state)
		state.since, state.wanted = nil, nil
	end
end

function Referee.Forget(player: any)
	Referee.Drop(player)
	states[player] = nil
end

return Referee
