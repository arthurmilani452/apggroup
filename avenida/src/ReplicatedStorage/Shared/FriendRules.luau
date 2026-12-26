--[[
	FriendRules (ModuleScript em ReplicatedStorage > Shared): as contas do CHAMAR AMIGO (Config.Friends). Puro: o Game/Friends manda, as telas desenham.
	Amigo do Roblox no mesmo servidor: +Each no que os DOIS entregam roubado das lojas, até Max amigos. Amigo NOVO no jogo que veio por um convite: quando
	ele termina a lição, Cookies biscoitos de ouro para cada um; quem chama ganha por até PerDay amigos por dia.
	  FriendRules.Percent(n)              n amigos aqui -> 10, 20 ou 30 (0 sem nenhum)
	  FriendRules.Times(n)                o mesmo em quantas vezes (1, 1,1, 1,2 ou 1,3)
	  FriendRules.Clean(save)             { By, Paid, Owe, Day, N, Total } sem nada torto (sempre uma tabela nova)
	  FriendRules.Came(save, me, by, fresh)  anota quem chamou, uma vez só na vida. fresh = ainda não terminou a lição. Devolve se anotou
	  FriendRules.Grew(save)              terminou a lição: o prêmio DELE sai agora, uma vez, e fica devendo o de quem chamou. Devolve se sai
	  FriendRules.Brought(save, day)      o de quem chamou: conta mais um no dia. false = já foram os PerDay de hoje (fica para outro dia)
	  FriendRules.Seat(view)              o que o lugar do lado do dinheiro mostra: { Face = o UserId do último que chegou ou nil, Percent }, ou nil = nada.
	                                      view = { Ids, Can, Grown }: os amigos aqui na ordem em que chegaram; ele pode convidar?; já terminou a lição?
]]

local Config = require(script.Parent.Config)

local FriendRules = {}

local C = Config.Friends

export type Save = { By: number, Paid: boolean, Owe: boolean, Day: number, N: number, Total: number }

local function whole(value: any): number
	return if type(value) == "number" and value == value and value > 0 and value < 2 ^ 53 then math.floor(value) else 0
end

function FriendRules.Percent(n: number): number
	return math.floor(math.clamp(n, 0, C.Max) * C.Each * 100 + 0.5)
end

function FriendRules.Times(n: number): number
	return 1 + FriendRules.Percent(n) / 100
end

function FriendRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	return { By = whole(box.By), Paid = box.Paid == true, Owe = box.Owe == true, Day = whole(box.Day), N = whole(box.N), Total = whole(box.Total) }
end

function FriendRules.Came(save: Save, me: number, by: any, fresh: boolean): boolean
	local who = whole(by)
	if who == 0 or who == me or save.By ~= 0 or not fresh then
		return false
	end
	save.By = who
	return true
end

function FriendRules.Grew(save: Save): boolean
	if save.By == 0 or save.Paid then
		return false
	end
	save.Paid, save.Owe = true, true
	return true
end

function FriendRules.Brought(save: Save, day: number): boolean
	if save.Day ~= day then
		save.Day, save.N = day, 0
	end
	if save.N >= C.PerDay then
		return false
	end
	save.N += 1
	save.Total += 1
	return true
end

function FriendRules.Seat(view: any): { Face: number?, Percent: number }?
	if type(view) ~= "table" or view.Grown ~= true then
		return nil
	end
	local ids = if type(view.Ids) == "table" then view.Ids else {}
	if #ids == 0 and view.Can ~= true then
		return nil
	end
	return { Face = ids[#ids], Percent = FriendRules.Percent(#ids) }
end

return FriendRules
