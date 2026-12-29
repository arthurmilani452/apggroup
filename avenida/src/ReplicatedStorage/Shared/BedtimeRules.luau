--[[
	BedtimeRules (ModuleScript em ReplicatedStorage > Shared): as contas do BOA NOITE, LADRÃO, sem Roblox (o Lune testa). Quem conta, grava e promete é o servidor
	(Game/Bedtime); a tela só mostra.
	HOJE não soma nada novo: o save já conta a vida (Stats.Delivered) e a semana (Week.Earned, do ranking). O campo novo, Today, só lembra quanto eles valiam quando o
	dia começou: { Day, Key = a semana do ranking, Earned, Delivered, Level, Asked = o convite de hoje já apareceu, Slept = deu boa noite hoje }. O dia é o de Brasília, o das missões.
	  BedtimeRules.Turn(hoje, data, agora) -> (hoje, virou?)     o Today certo para agora; virou = é outro dia, e a conta recomeça
	  BedtimeRules.Sum(hoje, data) -> { Runs, Money, From, To }  roubos entregues, dinheiro ganho e o nível do prédio, de quando o dia começou até agora
	  BedtimeRules.Size(dinheiro, renda) -> 1 a 4                o tamanho da cama
	  BedtimeRules.Night(cfg, data, limite, renda, agora) -> dólares   quanto o cofre da noite vai ter depois de Book.Hours horas fora, contando com o que já espera nele
	  BedtimeRules.Mala(lista, agora) -> mala?                   a trancada que abre primeiro, das que ainda não abriram
	  BedtimeRules.Lines(x) -> { { Id, At?, Money?, Kind? } }    as coisas certas do amanhã, no máximo Book.Lines. x = { Mala?, Night, Double, Code, Gift?, Turn }
	  BedtimeRules.Why(tela) -> chave?                           por que agora não dá (o texto do aviso); nil = pode
	  BedtimeRules.May(hoje, jogado, passo) -> bool              o convite do canto pode aparecer?
]]
local Book = require(script.Parent.BedtimeBook)
local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)
local MissionRules = require(script.Parent.MissionRules)
local NightRules = require(script.Parent.NightRules)

local BedtimeRules = {}

export type Today = { Day: number, Key: string, Earned: number, Delivered: number, Level: number, Asked: boolean, Slept: boolean }
export type Line = { Id: string, At: number?, Money: number?, Kind: string?, Gift: any }

-- um número de verdade; o resto (nil, texto, NaN, infinito) vale 0
local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

local function field(box: any, key: string): any
	return if type(box) == "table" then box[key] else nil
end

function BedtimeRules.Turn(today: any, data: any, now: number): (Today, boolean)
	local day = MissionRules.Day(Config.Missions, now)
	if number(field(today, "Day")) == day then
		return today, false
	end
	local week = field(data, "Week")
	local key = field(week, "Key")
	return {
		Day = day, Key = if type(key) == "string" then key else "", Earned = number(field(week, "Earned")), Delivered = number(field(field(data, "Stats"), "Delivered")),
		Level = LevelRules.Level(data), Asked = false, Slept = false,
	}, true
end

function BedtimeRules.Sum(today: any, data: any): { Runs: number, Money: number, From: number, To: number }
	local week, level = field(data, "Week"), LevelRules.Level(data)
	-- a semana do ranking vira junto com um dia: se ela trocou, tudo o que está nela é de hoje
	local before = if field(week, "Key") == field(today, "Key") then number(field(today, "Earned")) else 0
	return {
		Runs = math.max(0, math.floor(number(field(field(data, "Stats"), "Delivered")) - number(field(today, "Delivered")))),
		Money = math.max(0, math.floor(number(field(week, "Earned")) - before)),
		From = math.clamp(number(field(today, "Level")), 1, level), To = level,
	}
end

function BedtimeRules.Size(money: any, income: any): number
	local minutes = number(money) / math.max(1, number(income)) / 60
	local size = 1
	for i, need in Book.Sizes do
		size = if minutes >= need then i + 1 else size
	end
	return size
end

function BedtimeRules.Night(spec: any, data: any, cap: number, income: number, machine: number, now: number): number
	local seconds = NightRules.Seconds(spec, field(data, "Vault"), cap, income, now, now + Book.Hours * 3600)
	return NightRules.Take(NightRules.Add(spec, field(data, "Night"), seconds, machine))
end

function BedtimeRules.Mala(list: any, now: number): any
	local best: any = nil
	for _, one in if type(list) == "table" then list else {} do
		local ready = number(field(one, "Ready"))
		if ready > now and Config.Malas.Kinds[field(one, "Kind") or ""] and (not best or ready < best.Ready) then
			best = one
		end
	end
	return best
end

function BedtimeRules.Lines(x: any): { Line }
	local list: { Line } = {}
	if x.Mala then
		table.insert(list, { Id = "Mala", Kind = x.Mala.Kind, At = x.Mala.Ready } :: Line)
	end
	if number(x.Night) > 0 then
		table.insert(list, { Id = "Night", Money = x.Night } :: Line)
	end
	if x.Double == true then
		table.insert(list, { Id = "Double", At = x.Turn } :: Line)
	end
	if x.Code == true then
		table.insert(list, { Id = "Code", At = x.Turn } :: Line)
	end
	if type(field(x.Gift, "Items")) == "table" and #x.Gift.Items > 0 then
		table.insert(list, { Id = "Gift", Gift = x.Gift, At = x.Turn })
	end
	for i = #list, Book.Lines + 1, -1 do
		table.remove(list, i)
	end
	return list
end

-- o motivo mais útil primeiro
local REASONS = {
	{ "Tutorial", "BED_WHY_LESSON" }, { "Chased", "BED_WHY_CHASED" }, { "Alarm", "BED_WHY_ALARM" }, { "Jailed", "BED_WHY_JAIL" }, { "Racing", "BED_WHY_RACE" },
	{ "Carrying", "BED_WHY_BAG" }, { "Raiding", "BED_WHY_RAID" },
}
local OTHERS = { "Title", "Cinema", "Comic", "Museum", "Scene", "Fight", "Knocked", "Hidden", "Hands", "Holding", "Dead" }
function BedtimeRules.Why(screen: { [string]: any }): string?
	for _, row in REASONS do
		if screen[row[1]] then
			return row[2]
		end
	end
	for _, reason in OTHERS do
		if screen[reason] then
			return "MENU_LATER"
		end
	end
	return nil
end

function BedtimeRules.May(today: any, played: number, step: any): boolean
	return Book.On and field(today, "Asked") ~= true and number(played) >= Book.Invite.After and number(step) > Config.Tutorial.Steps
end

return BedtimeRules
