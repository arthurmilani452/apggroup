--[[
	AdminRules (ModuleScript em ReplicatedStorage > Shared): as contas do PAINEL DO DONO, sem serviços do Roblox (o Lune testa: admin_spec). Quem é o
	dono, só o Game/Admin sabe: aqui não existe o número da conta dele, e nada daqui dá permissão a ninguém.
	  AdminRules.Numbers               -> todos os números do painel, do recado e do selo (não moram no Config, que já está no tamanho máximo de um script)
	  AdminRules.Clean(texto)          -> o recado aparado numa linha só, ou nil e a chave do aviso (vazio, comprido ou estragado)
	  AdminRules.Same(antes, depois)   -> o filtro do Roblox devolveu o texto inteiro? Com qualquer palavra cortada, o recado não sai
	  AdminRules.Name(texto)           -> o nome de conta digitado (sem a arroba), ou nil
	  AdminRules.Id(valor)             -> um UserId de verdade (inteiro e maior que zero), ou nil
	  AdminRules.Spans / Seconds(id)   -> os tempos do banimento, na ordem, e quantos segundos cada um tem (-1 = para sempre, como o BanAsync pede)
	  AdminRules.Reasons / Why(id)     -> os motivos prontos e o texto que a pessoa banida lê, nas duas línguas. Nunca é texto digitado
	  AdminRules.Ban(quem, tempo, motivo) -> o pedido inteiro para o Players:BanAsync, ou nil
	  AdminRules.Packet(dados)         -> o que chegou de outro servidor, conferido: { Kind = "Say", Text } ou { Kind = "Vip", Id, On }; senão nil
	  AdminRules.Push(lista, ação)     -> guarda no registro, a mais nova na frente (só as Numbers.Keep últimas)
	  AdminRules.Stay(texto)           -> quantos segundos o recado fica na tela
	  AdminRules.Free(tela, dentro?)   -> o recado pode entrar agora? tela = { [motivo] = true } (o ScreenTurn.Busy). Andando com o malote, pode.
	                                      dentro = já está na tela: aí só uma tela cheia o tira
]]

local Strings = require(script.Parent.Strings) :: any

local A = {
	Store = "AdmVip_v1", -- a DataStore dos VIPs de presente (UserId -> quem deu e quando). Nunca mude o nome: os presentes sumiriam. O save não muda
	Topic = "AdmRecado", -- o canal entre os servidores (MessagingService)
	MaxChars = 120, -- letras de um recado
	SayEvery = 5, AllEvery = 20, -- (s) entre dois recados neste servidor e entre dois para todos
	UseRate = 4, -- pedidos ao remoto Admin por segundo
	Keep = 20, -- quantas ações o registro guarda (só na memória do servidor)
	Again = 4, -- (s) quanto tempo o botão espera o segundo toque
	Late = 12, -- (s) sem resposta do servidor: o painel volta a aceitar toques
	-- o nome em cima da cabeça, com o cargo em cima dele: W x H com o cargo, Plain a altura de quem só tem o nome (pontos); Air = o ar entre o topo da
	-- cabeça, com cabelo, chapéu ou coroa, e o pé da etiqueta; Tall = no máximo quanto o cabelo ou o chapéu sobe a etiqueta (studs)
	-- esse é o maior tamanho, o de quem está a uns 12 studs da câmera (Stud = os pontos de 1 stud ali, na tela de 720 de altura); de longe encolhe até
	-- Keep dele, para os nomes de quem está junto não virarem um monte
	-- Check = de quanto em quanto tempo a tela confere (s), de quem está a menos de Far da câmera (studs)
	Tag = { W = 220, H = 66, Plain = 30, Keep = 0.32, Stud = 43, Air = 0.35, Tall = 3.5, Check = 0.25, Far = 150 },
	-- o recado na tela de todos, na coluna dos avisos do alto. Wait: quanto espera a tela ficar livre (s); Stay: o mínimo e o máximo na tela, e quantas
	-- letras a pessoa lê por segundo; Lines: no máximo tantas linhas; Most: quantos esperam na fila
	Note = { Rim = "#FFC21F", W = 640, Air = 20, Letter = 27, Line = 33, Lines = 5, Pad = 22, Head = 34, Foot = 20, Art = 96, Seal = 36, Wait = 120, Check = 0.25, Stay = { 5, 11 }, Read = 13, Out = 0.25, Most = 3 },
	-- a janela. Em pé (mais estreita que NarrowW) tudo fica um embaixo do outro
	Panel = {
		W = 940, H = 610, TallH = 902, NarrowW = 760, Gap = 14,
		TabH = 58, ButtonH = 82, ActH = 100, FieldH = 64, -- as abas, os botões grandes, os que têm desenho e explicação e o campo do nome
		Line = 40, Text = 29, -- o papel do recado: a altura de cada linha e a letra
		SealH = 82, SwitchW = 150, SwitchH = 58, -- a linha do selo
		RowH = 84, LogH = 60, -- uma pessoa da lista; uma linha do registro
		CardW = 300, CardTall = 190, -- a pessoa escolhida (em pé, a altura do cartão)
		ChipH = 62, -- os botões do tempo e do motivo
	},
}

local AdminRules = { Numbers = A }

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
	return { UserIds = { who }, ApplyToUniverse = true, Duration = seconds, DisplayReason = why, PrivateReason = "Owner panel: " .. reason .. ", " .. span }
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
