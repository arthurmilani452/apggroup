--[[
	DiscordInfo (servidor): o recado do dia para o DISCORD OFICIAL (Config.Discord). A cada virada do dia (meia-noite de Brasília), e quando um servidor abre,
	o primeiro que chegar grava num DataStore só disto a senha do dia e a próxima vinda do DELEGADO ROBÔ. Quem lê é um programa de fora, pela Open Cloud: o
	jogo nunca lê isto para decidir nada, e nada de jogador nenhum entra aqui.
	  DiscordInfo.Of(day, code, now) - o recado, que vira o JSON da entrada: dia, diaNumero (dias desde 1970), senha, senhaDesenhos, senhaNumeros,
	                                   senhaMudaUnix, e do Delegado: proximoDelegado, proximoDelegadoUnix, ultimoDelegado, ultimoDelegadoUnix (o último do
	                                   mesmo sábado) e delegadoCadaMinutos. Hora com o fuso de Brasília; Unix em segundos
	  DiscordInfo.Newer(old, info)   - grava por cima do que está lá? Dia mais novo; no mesmo dia, só com outra senha ou depois de o Delegado vir
	  DiscordInfo.Day(day, code)     - a DailyCode avisa qual é a senha do mundo. Não espera a rede: grava numa thread à parte e, se falhar, tenta de novo
	  DiscordInfo.Make(deps)         - as mesmas regras com o DataStore e o relógio de fora (o discord_spec usa falsos)
	O DataStore leva no nome o mesmo fim que o da senha (DailyCode.StoreSuffix): no Studio e nas conferências, "_check".
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CodeRules = require(ReplicatedStorage.Shared.CodeRules)
local Config = require(ReplicatedStorage.Shared.Config)
local RoboRules = require(ReplicatedStorage.Shared.RoboRules)
local Registry = require(script.Parent.Registry)

local DiscordInfo = { Warn = warn :: (...any) -> () } -- o teste troca o aviso

local C = Config.Discord
local HOURS = Config.Missions.UtcOffset -- o fuso de Brasília

export type Deps = {
	Store: () -> any, -- pode dar erro
	Now: () -> number,
	Later: (fn: () -> ()) -> (), -- numa thread à parte
}

-- "2027-01-02T09:02:30-03:00"
local function clock(at: number): string
	return os.date("!%Y-%m-%dT%H:%M:%S", at + HOURS * 3600) .. string.format("%s%02d:00", if HOURS < 0 then "-" else "+", math.abs(HOURS))
end

function DiscordInfo.Of(day: number, code: string, now: number): { [string]: any }
	local names, numbers = {}, {}
	for i = 1, #code do
		numbers[i] = tonumber(string.sub(code, i, i)) :: number
		names[i] = C.Names[numbers[i]]
	end
	local info: { [string]: any } = {
		dia = CodeRules.Key(day), diaNumero = day, senha = table.concat(names, ", "), senhaDesenhos = names, senhaNumeros = code,
		senhaMudaUnix = (day + 1) * 86400 - HOURS * 3600,
	}
	local at = RoboRules.Next(now)
	if at < math.huge then
		local every = Config.Robo.Every * Config.Robo.Turn
		local last = at
		while RoboRules.Takes(last + every) and RoboRules.Day(last + every) == RoboRules.Day(at) do
			last += every
		end
		info.proximoDelegado, info.proximoDelegadoUnix = clock(at), at
		info.ultimoDelegado, info.ultimoDelegadoUnix = clock(last), last
		info.delegadoCadaMinutos = every / 60
	end
	return info
end

function DiscordInfo.Newer(old: any, info: { [string]: any }): boolean
	local day = if type(old) == "table" then tonumber(old.diaNumero) or 0 else 0
	if day ~= info.diaNumero then
		return day < info.diaNumero -- relógio atrasado nunca volta o dia
	end
	return old.senhaNumeros ~= info.senhaNumeros or (tonumber(old.proximoDelegadoUnix) or 0) < (info.proximoDelegadoUnix or 0)
end

function DiscordInfo.Make(deps: Deps)
	local system = {}
	local today: number?, secret: string? = nil, nil
	local sent: { [string]: any }? = nil -- o que com certeza já está lá

	function system.Write(): boolean
		local now = deps.Now()
		if not today or not secret or CodeRules.Day(now) ~= today then
			return true -- a senha do dia novo ainda não chegou
		end
		local info = DiscordInfo.Of(today, secret, now)
		if sent and not DiscordInfo.Newer(sent, info) then
			return true
		end
		local ok, err = pcall(function()
			deps.Store():UpdateAsync(C.Key, function(old: any): any
				return if DiscordInfo.Newer(old, info) then info else nil -- outro servidor já gravou
			end)
		end)
		if ok then
			sent = info
		else
			DiscordInfo.Warn("[DiscordInfo] o recado do dia não gravou:", err)
		end
		return ok
	end

	function system.Day(day: number, code: string)
		if today and day < today then
			return -- a resposta de ontem chegou atrasada, depois da de hoje
		end
		today, secret = day, code
		deps.Later(function()
			system.Write()
		end)
	end

	return system
end

function DiscordInfo.Day(_day: number, _code: string) end

function DiscordInfo.Init()
	if not C.Enabled then
		return
	end
	local system = DiscordInfo.Make({
		Store = function()
			local suffix = if Registry.DailyCode then Registry.DailyCode.StoreSuffix else "_check"
			return game:GetService("DataStoreService"):GetDataStore(C.Store .. suffix)
		end,
		Now = os.time,
		Later = task.spawn,
	})
	DiscordInfo.Day = system.Day
	task.spawn(function()
		while true do
			task.wait(C.Again)
			local ok, err = pcall(system.Write)
			if not ok then
				DiscordInfo.Warn("[DiscordInfo] falhou:", err)
			end
		end
	end)
end

return DiscordInfo
