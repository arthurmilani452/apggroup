--[[
	TreadmillReferee: o juiz dos mini-jogos da esteira (regras no Shared/TreadmillPlay, números no Config.TreadmillPlay). O servidor decide tudo:
	quando vem um jogo, qual (a semente), se o toque valeu e quanto ele vale.
	- O Treadmill.Step de quem tem esteira chama Step a cada passo, dizendo se ele está correndo em cima da PRÓPRIA lona agora. Correu
	  Config.TreadmillPlay.First segundos sem sair: vem o primeiro jogo; depois um a cada 35 a 40 s, um de cada vez, PULA! e PEGA! alternados.
	  Saiu da lona por mais de Grace: o jogo acaba ali, e sair e voltar não faz o próximo chegar antes. No nível máximo não tem jogo.
	- O jogo vai no atributo Game do modelo da esteira ("número;jogo;semente;começo", no relógio do servidor): a tela de quem corre e a de quem
	  olha montam o mesmo jogo com ele.
	- A tela de quem corre manda cada toque pelo remoto TreadmillPlay (número do jogo, hora do toque, valor). O juiz só aceita o do jogo de agora, de
	  até Lag segundos atrás, na ordem e no ritmo do Play.Accept. Cada coisa é julgada Wait segundos depois de passar por ele, com a mesma
	  conta da tela. O toque aceito vai no atributo Act (os outros veem o boneco pular na hora certa).
	- O prêmio é tempo de corrida: Step devolve quantos segundos a mais a barra ganha agora, e o Treadmill soma com o que ele correu (a esteira
	  de treino e o passe 2x valem igual). Jogando tudo e acertando tudo dá no máximo uns 9% a mais. Errar não tira nada.
	  • Referee.Step(player, model, running, top) -> segundos     top = já está no nível máximo
	  • Referee.OnPress(player, id, t, value)                       o remoto
	  • Referee.Drop(player)                                        a esteira mudou ou ele saiu do jogo
	  • Referee.Now() -> number                                     o relógio (a conferência ao vivo troca)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Play = require(ReplicatedStorage.Shared.TreadmillPlay)
local Registry = require(script.Parent.Registry)

local Referee = {}

local P = Config.TreadmillPlay

type Round = { id: number, game: any, start: number, model: Model, presses: { any }, judged: number, hits: number }
type State = { since: number?, seen: number, nextAt: number, last: number?, count: number, round: Round? }

local states: { [any]: State } = {}
local serial = 0
local random = Random.new()

function Referee.Now(): number
	return Workspace:GetServerTimeNow()
end

local function stateOf(player: any): State
	local state = states[player]
	if not state then
		state = { since = nil, seen = 0, nextAt = 0, last = nil, count = 0, round = nil }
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

local function open(state: State, model: Model, now: number)
	serial += 1
	local kind, seed, start = Play.Kind(state.count), random:NextInteger(1, 2 ^ 31 - 2), now + P.Lead
	state.count += 1
	state.last = start
	state.round = { id = serial, game = Play.Make(kind, seed), start = start, model = model, presses = {}, judged = 0, hits = 0 }
	model:SetAttribute("Act", nil)
	model:SetAttribute("Game", Play.Encode(serial, kind, seed, start))
end

-- as coisas que já passaram há Wait segundos: quantos segundos de corrida os acertos valem
local function judge(round: Round, t: number): number
	local each, perfect = Play.Worth(round.game)
	local items, gain = round.game.Items, 0
	while round.judged < #items and t >= Play.JudgeAt(round.game, items[round.judged + 1]) + P.Wait do
		round.judged += 1
		if Play.Judge(round.game, items[round.judged], round.presses) == "Hit" then
			round.hits += 1
			gain += each
			if round.hits == round.game.Good then
				gain += perfect
			end
		end
	end
	return gain
end

function Referee.Step(player: any, model: Model, running: boolean, top: boolean): number
	local state, now = stateOf(player), Referee.Now()
	if running then
		if not state.since then
			state.since = now
			state.nextAt = Play.NextAt(now, state.last, random:NextNumber())
		end
		state.seen = now
	elseif state.since and now - state.seen > P.Grace then
		state.since = nil
		clear(state)
	end
	local round = state.round
	if round then
		if round.model ~= model then
			clear(state)
			state.nextAt = Play.NextAt(now, state.last, random:NextNumber())
			return 0
		end
		local gain = judge(round, now - round.start)
		if now - round.start >= round.game.Length + P.Wait then
			clear(state)
			state.nextAt = Play.NextAt(now, state.last, random:NextNumber())
		end
		return gain
	end
	if running and not top and now >= state.nextAt then
		open(state, model, now)
	end
	return 0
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
		round.model:SetAttribute("Act", string.format("%d;%d;%.3f", #round.presses, value, t))
	end
end

function Referee.Drop(player: any)
	local state = states[player]
	if state then
		clear(state)
		state.since = nil
	end
end

function Referee.Forget(player: any)
	Referee.Drop(player)
	states[player] = nil
end

return Referee
