--[[
	HomeAlarmRules (ModuleScript em ReplicatedStorage > Shared): as contas do alarme da casa que está sendo roubada (os números, Config.HomeAlarm). Quem usa é o
	Game/Invasion, uma vez por volta do laço dele. Puro: sem serviços do Roblox; o `now` vem de fora.
	  HomeAlarmRules.new() -> s                a memória de um terreno
	  HomeAlarmRules.Step(s, inside, now)      quem está lá dentro agora: { [UserId] = tem o que roubar e pode? }. Devolve o UserId de quem acabou de entrar
	                                           e faz a buzina tocar, ou nil. Quem já contou como ladrão continua contando até sair, mesmo com o cofre vazio
	  HomeAlarmRules.Grab(s, id, now) -> bool  essa pessoa pegou a mala: toca?
	  s.Who                                    de quem é a foto na faixa e o toque baixo: o último que entrou (ou pegou a mala) e ainda está lá; nil = ninguém
	O teto: PerMinute buzinas em qualquer minuto. Entrar gasta até uma a menos, então pegar a mala sempre tem a dela. Quem sai e volta em menos de Again s não
	toca de novo e o tempo dele continua de onde estava; depois de Horn + Stay s parado lá dentro ele deixa de contar.
]]
local C = require(script.Parent.Config).HomeAlarm

local HomeAlarmRules = {}

type State = {
	In: { [number]: number }, -- quem está lá dentro roubando, e desde quando
	Out: { [number]: { At: number, In: number } }, -- quem já saiu: quando, e o desde quando de antes
	Horns: { number }, -- as buzinas do último minuto
	Who: number?,
}

function HomeAlarmRules.new(): State
	return { In = {}, Out = {}, Horns = {}, Who = nil }
end

-- cabe mais uma buzina agora?
local function room(s: State, now: number, most: number, gap: number): boolean
	while s.Horns[1] and now - s.Horns[1] >= 60 do
		table.remove(s.Horns, 1)
	end
	local last = s.Horns[#s.Horns]
	return #s.Horns < most and (last == nil or now - last >= gap)
end

local function newest(s: State, now: number): number?
	local who, since = nil, -math.huge
	for id, at in s.In do
		if now - at < C.Horn + C.Stay and (at > since or (at == since and id > (who :: number))) then
			who, since = id, at
		end
	end
	return who
end

function HomeAlarmRules.Step(s: State, inside: { [number]: boolean }, now: number): number?
	for id, since in s.In do
		if inside[id] == nil then
			s.In[id] = nil
			s.Out[id] = { At = now, In = since }
		end
	end
	for id, out in s.Out do
		if now - out.At >= C.Again then
			s.Out[id] = nil
		end
	end
	local rang = nil
	for id, threat in inside do
		if threat and not s.In[id] then
			local before = s.Out[id]
			s.In[id] = if before then before.In else now
			if not before and room(s, now, C.PerMinute - 1, C.Gap) then
				table.insert(s.Horns, now)
				rang = id
			end
		end
	end
	s.Who = rang or newest(s, now)
	return rang
end

function HomeAlarmRules.Grab(s: State, id: number, now: number): boolean
	s.In[id], s.Who = now, id
	if not room(s, now, C.PerMinute, 1) then
		return false
	end
	table.insert(s.Horns, now)
	return true
end

return HomeAlarmRules
