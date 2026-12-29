--[[
	AdminRules (ModuleScript em ReplicatedStorage > Shared): as contas do PAINEL DO DONO, sem serviços do Roblox (o Lune testa: admin_spec). Quem é o
	dono, só o Game/Admin sabe: aqui não existe o número da conta dele, e nada daqui dá permissão a ninguém.
	  AdminRules.Clean(texto)          -> o recado aparado numa linha só, ou nil e a chave do aviso (vazio, comprido ou estragado)
	  AdminRules.Same(antes, depois)   -> o filtro do Roblox devolveu o texto inteiro? Com qualquer palavra cortada, o recado não sai
	  AdminRules.Name(texto)           -> o nome de conta digitado (sem a arroba), ou nil
	  AdminRules.Id(valor)             -> um UserId de verdade (inteiro e maior que zero), ou nil
	  AdminRules.Spans / Seconds(id)   -> os tempos do banimento, na ordem, e quantos segundos cada um tem (-1 = para sempre, como o BanAsync pede)
	  AdminRules.Reasons / Why(id)     -> os motivos prontos e o texto que a pessoa banida lê, nas duas línguas. Nunca é texto digitado
	  AdminRules.Ban(quem, tempo, motivo) -> o pedido inteiro para o Players:BanAsync, ou nil
	  AdminRules.Packet(dados)         -> o que chegou de outro servidor, conferido: { Kind = "Say", Text } ou { Kind = "Vip", Id, On }; senão nil
	  AdminRules.Push(lista, ação)     -> guarda no registro, a mais nova na frente (só as Config.Admin.Keep últimas)
	  AdminRules.Stay(texto)           -> quantos segundos o recado fica na tela
	  AdminRules.Free(tela, dentro?)   -> o recado pode entrar agora? tela = { [motivo] = true } (o ScreenTurn.Busy). Andando com o malote, pode.
	                                      dentro = já está na tela: aí só uma tela cheia o tira
]]

local Config = require(script.Parent.Config)
local Strings = require(script.Parent.Strings) :: any

local A = Config.Admin

local AdminRules = {}

export type Packet = { Kind: string, Text: string?, Id: number?, On: boolean? }

AdminRules.Spans = { "Hour", "Day", "Week", "Forever" }
AdminRules.Reasons = { "Rude", "Talk", "Cheat", "Grief" }

local SECONDS: { [string]: number } = { Hour = 3600, Day = 86400, Week = 7 * 86400, Forever = -1 }
local FULL = { "Title", "Cinema", "Comic", "Museum" }
local STOPS = { "Title", "Cinema", "Comic", "Museum", "Tutorial", "Chased", "Knocked", "Alarm", "Holding", "Dead", "Racing" }

function AdminRules.Clean(text: any): (string?, string?)
	if type(text) ~= "string" then
		return nil, "ADM_SAY_EMPTY"
	elseif #text > A.MaxChars * 4 + 64 then -- o teto em bytes vem antes de aparar (até 4 bytes por letra)
		return nil, "ADM_SAY_LONG"
	end
	local s = string.gsub(text, "[\0-\31\127]", " ") -- a quebra de linha também: o recado é uma linha só
	s = string.gsub(s, "\194[\128-\159]", "")
	s = string.gsub(s, " +", " ")
	s = string.gsub(string.gsub(s, "^ ", ""), " $", "")
	local letters = utf8.len(s)
	if letters == 0 then
		return nil, "ADM_SAY_EMPTY"
	elseif letters == nil or letters > A.MaxChars then -- nil: bytes que não são texto
		return nil, "ADM_SAY_LONG"
	end
	return s, nil
end

function AdminRules.Same(before: string, after: any): boolean
	return type(after) == "string" and after == before
end

function AdminRules.Name(text: any): string?
	if type(text) ~= "string" or #text > 64 then
		return nil
	end
	local name = string.match(text, "^%s*@?([%w_]+)%s*$")
	return if name and #name >= 3 and #name <= 20 then name else nil
end

function AdminRules.Id(value: any): number?
	return if type(value) == "number" and value > 0 and value < 2 ^ 53 and value % 1 == 0 then value else nil
end

function AdminRules.Seconds(span: any): number?
	return if type(span) == "string" then SECONDS[span] else nil
end

function AdminRules.Why(reason: any): string?
	if type(reason) ~= "string" or not table.find(AdminRules.Reasons, reason) then
		return nil
	end
	return Strings.pt["ADM_BAN_" .. reason] .. " / " .. Strings.en["ADM_BAN_" .. reason]
end

function AdminRules.Ban(id: any, span: any, reason: any): { [string]: any }?
	local who, seconds, why = AdminRules.Id(id), AdminRules.Seconds(span), AdminRules.Why(reason)
	if not who or not seconds or not why then
		return nil
	end
	return { UserIds = { who }, ApplyToUniverse = true, Duration = seconds, DisplayReason = why, PrivateReason = "Painel do dono: " .. reason .. ", " .. span }
end

function AdminRules.Packet(data: any): Packet?
	if type(data) ~= "table" then
		return nil
	elseif data.Kind == "Say" then
		local text = AdminRules.Clean(data.Text)
		return if text then { Kind = "Say", Text = text } else nil
	elseif data.Kind == "Vip" and AdminRules.Id(data.Id) and type(data.On) == "boolean" then
		return { Kind = "Vip", Id = data.Id, On = data.On }
	end
	return nil
end

function AdminRules.Push(list: { any }, entry: any)
	table.insert(list, 1, entry)
	while #list > A.Keep do
		table.remove(list)
	end
end

function AdminRules.Stay(text: string): number
	local stay = A.Note.Stay
	return math.clamp(2 + (utf8.len(text) or #text) / A.Note.Read, stay[1], stay[2])
end

function AdminRules.Free(screen: { [string]: any }, inside: boolean?): boolean
	for _, reason in if inside then FULL else STOPS do
		if screen[reason] then
			return false
		end
	end
	return true
end

return AdminRules
