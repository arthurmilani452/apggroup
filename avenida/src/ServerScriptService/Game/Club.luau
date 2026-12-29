--[[
	Club (servidor): a COMUNIDADE (o grupo do Roblox do estúdio) e o lembrete de CURTIR (Config.Club; as contas no Shared/ClubRules). É aqui que se decide
	quem é do grupo, o que ele ganha e que cartãozinho aparece: a tela só olha, abre a janela do Roblox e pede.
	ATENÇÃO, o mais fácil de errar: o Roblox guarda a resposta de "é do grupo?" (Player:IsInGroupAsync), e o servidor e a tela têm cada um a sua. Quem entra
	pela janela do jogo limpa só a da tela. Se o servidor perguntar ANTES de a pessoa entrar, ele fica com o "não" até ela sair do jogo. Por isso ele nunca
	pergunta por conta própria: a tela olha primeiro e, só se a pessoa for do grupo (ou acabou de entrar), avisa; aí o servidor faz a primeira pergunta dele,
	com a resposta nova. A segunda chance é o GroupService:GetRolesInGroupAsync, que tem outra guarda e vence depois de um tempo. A tela mentiu? As duas
	respondem que não, e nada muda.
	  remoto Club ("Out")            a tela olhou: não é do grupo (só para os cartões: quem é nunca vê o convite)
	  remoto Club ("Member")         a tela olhou: é. O servidor confirma, e o bônus das lojas passa a valer (Game/Bonus, a conta "Club") -> confirmou?
	  remoto Club ("Take", entrou)   pegar o prêmio; entrou = acabou de entrar pela janela do jogo -> (true, { cookies }) ou (false, "CLUB_LATER")
	  remoto Club ("Seen", cartão)   o cartãozinho apareceu
	  Club.Ask(player, valor)        o Carry chama em cada entrega, antes da nota rápida: que cartão vem agora ("Club", "Like" ou nil: quase sempre)
	  Club.Holds(player)             esta visita já é de um cartão daqui: a nota rápida (Game/Feedback) espera outra
	  Club.State(player)             { Member, Paid } para o State, ou nil (desligado, na lição, ou um save que não pode gravar)
	  Club.Make(deps)                tudo isto com o relógio e o Roblox de fora (o spec do Lune usa uns falsos)
	O prêmio sai uma vez na vida, marcado no save antes de entregar, e nunca para quem não pode salvar.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local LookRules = require(ReplicatedStorage.Shared.LookRules)
local RateRules = require(ReplicatedStorage.Shared.RateRules)
local Rules = require(ReplicatedStorage.Shared.ClubRules)
local Registry = require(script.Parent.Registry)

local Club = {}

local C = Config.Club
local CARDS = { Club = "comunidade", Like = "curtir", Fav = "favoritar" } -- o nome de cada cartão no registro
local PEEK = 0.5 -- (s) entre as olhadas de quem espera a pergunta que já está no ar

export type Deps = {
	Now: () -> number,
	Wait: (seconds: number) -> (),
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	PlayTime: (player: any) -> number, -- o tempo de jogo somado nas visitas
	In: (player: any) -> boolean?, -- é do grupo? A primeira guarda; nil = o Roblox não respondeu
	Role: (player: any) -> boolean?, -- a segunda, separada
	Push: (player: any) -> (),
	Log: (player: any, event: string, value: number, fields: { [string]: string }?) -> (),
	Taken: ((player: any) -> boolean)?, -- a nota rápida já perguntou nesta visita
}

-- esta visita da pessoa: as entregas; se a visita pode ter um cartão daqui; o que a tela disse; os cartões pedidos e se um já apareceu; se é do grupo; a
-- pergunta que está no ar e a hora em que dá para perguntar de novo; e se a entrada pelo jogo já foi para o registro
type Visit = RateRules.Visit & {
	Goods: number, Mine: boolean, Out: boolean?, Asked: { [string]: boolean }, Seen: boolean?, Member: boolean?, Asking: boolean?, Next: number?, Joined: boolean?,
	Fav: boolean?, At: number?, -- o de favoritar já apareceu; a hora em que apareceu o outro
}

function Club.Make(deps: Deps)
	local system = {}
	local visits: { [any]: Visit } = {}

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function grown(data: any): boolean -- já terminou a lição
		return (tonumber(data.Tutorial) or 0) > Config.Tutorial.Steps
	end

	-- nasce no primeiro recado da tela ou na primeira entrega: antes de qualquer cartãozinho desta visita aparecer
	local function visitOf(player: any, data: any): Visit
		local visit = visits[player]
		if not visit then
			visit = { Count = 0, Sum = 0, Goods = 0, Mine = Rules.Mine(data.Rated), Asked = {} } :: Visit
			visits[player] = visit
		end
		return visit
	end

	-- as duas guardas do Roblox. Um "sim" basta; "não" só quando as duas dizem; nil = alguma não respondeu
	local function ask(player: any): boolean?
		local first = deps.In(player)
		if first then
			return true
		end
		local second = deps.Role(player)
		if second then
			return true
		end
		return if first == false and second == false then false else nil
	end

	-- só daqui se pergunta, e só depois que a tela disse que ele é do grupo (veja o alto do arquivo). Espera a resposta; quem sai no meio some das contas
	local function confirm(player: any, visit: Visit): boolean
		while visit.Asking and visits[player] == visit do
			deps.Wait(PEEK)
		end
		if visits[player] ~= visit then
			return false
		elseif visit.Member or deps.Now() < (visit.Next or 0) then
			return visit.Member == true
		end
		visit.Asking = true
		local is: boolean? = nil
		for turn = 1, C.Tries do
			is = ask(player)
			if is ~= nil or visits[player] ~= visit then
				break
			elseif turn < C.Tries then
				deps.Wait(C.Retry)
			end
		end
		visit.Asking = nil
		if visits[player] ~= visit then
			return false
		elseif is then
			visit.Member = true
			deps.Push(player)
			return true
		end
		visit.Next = deps.Now() + C.Again
		return false
	end

	function system.Out(player: any)
		local data = dataOf(player)
		if data then
			visitOf(player, data).Out = true
		end
	end

	function system.Member(player: any): boolean
		local data = dataOf(player)
		if not data then
			return false
		end
		local visit = visitOf(player, data)
		visit.Out = nil
		return confirm(player, visit)
	end

	function system.Take(player: any, joined: any): (boolean, any)
		local data = dataOf(player)
		if not data or not grown(data) or not system.Member(player) then
			return false, "CLUB_LATER"
		end
		data = dataOf(player) -- a pergunta demora: o save pode ter fechado nesse meio
		local visit = visits[player]
		if not data or not visit then
			return false, "CLUB_LATER"
		end
		if joined == true and not visit.Joined then
			visit.Joined = true
			deps.Log(player, C.Event, 1)
		end
		local save = Rules.Clean(data.Club)
		if not Rules.Pay(save) then
			return true, { cookies = 0 } -- já recebeu um dia (saiu do grupo e voltou): fica o bônus
		end
		data.Club = save -- marcado antes de entregar; os dois vão no mesmo save
		local looks = LookRules.Clean(data.Looks)
		looks.Cookies += C.Cookies
		data.Looks = looks
		deps.Push(player)
		return true, { cookies = C.Cookies }
	end

	function system.Ask(player: any, amount: any): string?
		local data = dataOf(player)
		if not data then
			return nil
		end
		local visit = visitOf(player, data)
		local good = RateRules.Good(visit, amount)
		visit.Goods += if good then 1 else 0
		local taken = deps.Taken ~= nil and deps.Taken(player)
		visit.At = visit.At or (if taken then deps.Now() else nil) -- a nota rápida também conta como cartão da visita
		local card = Rules.Card({
			Good = good, Goods = visit.Goods, Grown = grown(data), Mine = visit.Mine, Taken = taken, Seen = visit.Seen == true, Out = visit.Out == true and not visit.Member,
			Seconds = deps.PlayTime(player), Save = Rules.Clean(data.Club), Fav = visit.Fav, Since = if visit.At then deps.Now() - visit.At else nil,
		})
		if card then
			visit.Asked[card] = true -- fica valendo: a tela pode esperar a vez dela até depois da próxima entrega
		end
		return card
	end

	function system.Holds(player: any): boolean
		local visit = visits[player]
		return visit ~= nil and (visit.Seen == true or next(visit.Asked) ~= nil)
	end

	function system.Seen(player: any, card: any)
		local data, visit = dataOf(player), visits[player]
		if not (data and visit) or type(card) ~= "string" or not visit.Asked[card] or (if card == "Fav" then visit.Fav else visit.Seen) then
			return
		end
		if card == "Fav" then
			visit.Fav = true
		else
			visit.Seen, visit.At = true, deps.Now()
		end
		local save = Rules.Clean(data.Club)
		local times = Rules.Seen(save, card)
		data.Club = save
		deps.Log(player, C.EventCard, times, { cartao = CARDS[card] })
	end

	-- a pessoa disse sim na janela de favoritar do Roblox: ninguém pergunta de novo. É só a palavra da tela dela, e não vale prêmio nenhum
	function system.Star(player: any)
		local data, visit = dataOf(player), visits[player]
		if not (data and visit and visit.Fav) then
			return
		end
		local save = Rules.Clean(data.Club)
		if not save.Star then
			save.Star = true
			data.Club = save
			deps.Log(player, C.EventStar, save.Faved, nil)
		end
	end

	function system.Times(player: any, kind: string): number
		local visit = visits[player]
		return if kind == "Rob" then Rules.Times(visit ~= nil and visit.Member == true) else 1
	end

	function system.State(player: any): any
		local data = dataOf(player)
		if not data or not grown(data) then
			return nil
		end
		local visit = visits[player]
		return { Member = visit ~= nil and visit.Member == true, Paid = Rules.Clean(data.Club).Paid }
	end

	function system.OnPlayerRemoving(player: any)
		visits[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- um erro daqui nunca atrapalha a entrega, a saída nem o State
local function safe(name: string): (...any) -> ...any
	return function(...)
		if not system then
			return nil
		end
		local ok, got, more = pcall(system[name], ...)
		if not ok then
			warn("[Club] " .. name .. " falhou:", got)
			return nil
		end
		return got, more
	end
end

Club.Ask = safe("Ask")
Club.Holds = safe("Holds")
Club.State = safe("State")
Club.OnPlayerRemoving = safe("OnPlayerRemoving")

local CALLS = { Out = safe("Out"), Member = safe("Member"), Take = safe("Take"), Seen = safe("Seen"), Star = safe("Star") } -- o que a tela pode pedir

function Club.Init()
	Registry.Remotes.Club.OnServerInvoke = function(player: Player, what: any, extra: any): (any, any)
		local call = if system and type(what) == "string" then CALLS[what] else nil
		if not call or not Registry.RateLimit.Allow(player, "Club", C.UseRate) then
			return nil
		end
		return call(player, extra)
	end
	if not C.On then
		return
	end
	local GroupService = game:GetService("GroupService")
	system = Club.Make({
		Now = os.clock,
		Wait = task.wait,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		PlayTime = function(player)
			return Registry.Data.PlayTimeNow(player)
		end,
		In = function(player)
			local ok, is = pcall(player.IsInGroupAsync, player, C.Group)
			return if ok then is == true else nil
		end,
		Role = function(player)
			local ok, roles = pcall(GroupService.GetRolesInGroupAsync, GroupService, player.UserId, C.Group)
			return if ok and type(roles) == "table" then roles.IsMember == true else nil
		end,
		Push = function(player)
			if Registry.Economy then
				Registry.Economy.Push(player)
			end
		end,
		Log = function(player, event, value, fields)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value, fields)
			end
		end,
		Taken = function(player)
			return Registry.Feedback ~= nil and Registry.Feedback.Took ~= nil and Registry.Feedback.Took(player)
		end,
	})
	if Registry.Bonus then
		Registry.Bonus.Add("Club", system.Times)
	end
end

return Club
