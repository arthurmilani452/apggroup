--[[
	ClubRules (ModuleScript em ReplicatedStorage > Shared): as contas da COMUNIDADE (o grupo do Roblox do estúdio) e do lembrete de CURTIR (Config.Club).
	Puro: o Game/Club manda, as telas (Club, ClubCard e a faixa da janela PRESENTES) desenham.
	Quem é do grupo ganha Cookies biscoitos de ouro, uma vez na vida, e Each a mais no que entrega roubado das lojas enquanto for. O like não dá nada: o jogo
	não consegue ver quem curtiu, e a regra do Roblox não deixa dar prêmio por isso.
	O campo Club do save: Paid = já recebeu os biscoitos; Asked, Liked e Faved = quantas vezes já viu o convite, o lembrete de curtir e o de favoritar; Star =
	já favoritou pela janela que o jogo abre (dono, 29/12: para achar o jogo e voltar amanhã). Favoritar também não dá nada.
	  ClubRules.Clean(save)          { Paid, Asked, Liked } sem nada torto (sempre uma tabela nova)
	  ClubRules.Percent()            5; ClubRules.Times(membro) o mesmo em quantas vezes (1 ou 1,05)
	  ClubRules.Mine(rated)          a nota rápida já teve a vez dela? rated = o Rated do save quando a visita começou: enquanto ela ainda vem (RateRules),
	                                 a visita é dela. Só o PRIMEIRO convite da vida passa na frente: quase ninguém volta no dia seguinte
	  ClubRules.Card(fatos)          o cartão desta entrega: "Club" (o convite), "Like" (o de curtir), "Fav" (o de favoritar) ou nil. O convite vem primeiro; o de curtir espera ele
	                                 acabar, também dentro da visita. Quem é do grupo, ou já ganhou e saiu, nunca vê o convite
	  ClubRules.Seen(save, cartão)   ele apareceu: conta mais um e devolve quantos já foram
	  ClubRules.Pay(save)            marca que recebeu. false = já tinha recebido
	  ClubRules.Strip(club, mine)    o que a faixa da janela PRESENTES mostra: "Join" (ENTRAR), "Take" (PEGAR), "Got" (RECEBIDO) ou nil = sem faixa.
	                                 club = State.Club; mine = o que a tela soube do Roblox (true, false ou nil = ainda não respondeu)
	  ClubRules.Waits(club)          quantos esperam ele ir pegar (a bolinha): 1 só para quem é do grupo e ainda não pegou
]]

local Config = require(script.Parent.Config)

local ClubRules = {}

export type Save = { Paid: boolean, Asked: number, Liked: number, Faved: number, Star: boolean }
export type Facts = {
	Good: boolean, -- esta entrega foi boa (RateRules.Good)
	Goods: number, -- quantas boas já teve nesta visita, com esta
	Grown: boolean, -- já terminou a lição
	Mine: boolean, -- ClubRules.Mine
	Taken: boolean?, -- a nota rápida já perguntou nesta visita
	Seen: boolean, -- já apareceu um nesta visita
	Out: boolean, -- a tela olhou, e ele não é do grupo
	Seconds: number, -- o tempo de jogo somado nas visitas
	Save: Save,
	Fav: boolean?, -- o de favoritar já apareceu nesta visita
	Since: number?, -- há quantos segundos apareceu o outro cartão desta visita (nil = nenhum)
}

local C = Config.Club

local function whole(value: any): number
	return if type(value) == "number" and value == value and value > 0 and value < 2 ^ 53 then math.floor(value) else 0
end

function ClubRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	return { Paid = box.Paid == true, Asked = whole(box.Asked), Liked = whole(box.Liked), Faved = whole(box.Faved), Star = box.Star == true }
end

function ClubRules.Percent(): number
	return math.floor(C.Each * 100 + 0.5)
end

function ClubRules.Times(member: boolean): number
	return if member then 1 + C.Each else 1
end

function ClubRules.Mine(rated: any): boolean
	return type(rated) == "number" and rated ~= 0 and rated ~= 1
end

-- o de favoritar o jogo (a estrela da página): só para quem ainda não favoritou por aqui, uma vez por visita e longe do outro cartão. Não dá prêmio nenhum
local function star(x: Facts): string?
	local save, F = x.Save, C.Fav
	local rested = not (x.Seen or x.Taken) or (x.Since ~= nil and x.Since >= F.Gap)
	return if x.Good and x.Goods >= C.Invite.Good and x.Grown and (x.Mine or x.Taken == true) and not x.Fav and not save.Star and save.Faved < F.Most and x.Seconds >= F.After and rested then "Fav" else nil
end

local function first(x: Facts): string?
	local invites = x.Out and not x.Save.Paid and x.Save.Asked < C.Invite.Most
	local soon = invites and x.Save.Asked == 0 and not x.Taken
	if not (x.Good and x.Grown and (x.Mine or soon)) or x.Seen then
		return nil
	end
	if invites then
		return if x.Goods >= C.Invite.Good then "Club" else nil
	end
	return if x.Seconds >= C.Like.After and x.Save.Liked < C.Like.Most then "Like" else nil
end

function ClubRules.Card(x: Facts): string?
	return first(x) or star(x)
end

function ClubRules.Seen(save: Save, card: any): number
	if card == "Club" then
		save.Asked += 1
		return save.Asked
	elseif card == "Like" then
		save.Liked += 1
		return save.Liked
	elseif card == "Fav" then
		save.Faved += 1
		return save.Faved
	end
	return 0
end

function ClubRules.Pay(save: Save): boolean
	if save.Paid then
		return false
	end
	save.Paid = true
	return true
end

function ClubRules.Strip(club: any, mine: boolean?): string?
	if type(club) ~= "table" then
		return nil
	end
	local member = club.Member == true or mine == true
	if club.Paid == true then
		return if member or mine == nil then "Got" else "Join"
	end
	return if member then "Take" else "Join"
end

function ClubRules.Waits(club: any): number
	return if type(club) == "table" and club.Member == true and club.Paid ~= true then 1 else 0
end

return ClubRules
