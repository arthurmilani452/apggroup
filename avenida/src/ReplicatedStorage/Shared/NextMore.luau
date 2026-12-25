--[[
	NextMore (ModuleScript em ReplicatedStorage > Shared): os papelzinhos das novidades para a linha do PRÓXIMO PRÊMIO (NextRules.Prize), sem serviços
	do Roblox (o Lune testa: nextmore_spec). Quem os põe na fila é o NextSources, na tela; o do cartão do ladrão mora no CardRules.Line.
	  NextMore.Gang(bando, snap, passo)  - o próximo baú da semana da quadrilha (`bando` = o GangPanel.State). Quando o bando já chegou no baú e só faltam
	                                       os pontos da própria pessoa, é isso que a linha conta
	  NextMore.Code(snap, passo)         - a senha do dia que ela ainda não abriu: quanto vale a próxima tentativa; a barra são os cofres abertos até o marco
	  NextMore.Tunnel(snap, passo, agora) - a obra que está andando, a parada que ficou pronta ou, sem obra, a próxima que dá para mandar cavar
	Cada uma devolve nil quando não há o que mostrar. Os segundos são de jogo de verdade, no passo da pessoa; a obra do túnel anda sozinha.
]]

local Config = require(script.Parent.Config)
local CodeRules = require(script.Parent.CodeRules)
local GangRules = require(script.Parent.GangRules)
local MissionRules = require(script.Parent.MissionRules)
local NextRules = require(script.Parent.NextRules)
local TunnelRules = require(script.Parent.TunnelRules)

local NextMore = {}

local G = Config.Gang

local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

function NextMore.Gang(gang: any, snap: any, x: NextRules.Pace): NextRules.Prize?
	if type(gang) ~= "table" or gang.Id == nil or type(gang.Points) ~= "number" then
		return nil
	end
	local mine, level = number(gang.Mine), GangRules.Level(gang.Points)
	local need, left = GangRules.Next(gang.Points)
	local have, goal = 0, 0
	if level > number(gang.Took) and mine < G.MinPoints then -- o baú já abriu para o bando: falta a parte dela
		left, have, goal = G.MinPoints - mine, mine, G.MinPoints
	elseif need then
		local from = if level > 0 then G.Chest[level].Points else 0
		have, goal = gang.Points - from, need - from
	else
		return nil -- os cinco baús da semana já foram
	end
	local each = math.max(1, GangRules.Points("Shop", MissionRules.Zone(if type(snap) == "table" then snap.Weapons else nil)))
	return {
		Id = "Gang" .. level .. (if goal == G.MinPoints then "Mine" else ""), Icon = "BauQuadrilha", Color = "Purple", Key = if left == 1 then "NEXT_GANG" else "NEXT_GANGS", N = left,
		Have = have, Need = goal, Seconds = math.ceil(left / each) * x.Trip,
	}
end

function NextMore.Code(snap: any, _x: NextRules.Pace): NextRules.Prize?
	local code = if type(snap) == "table" then snap.Code else nil
	if type(code) ~= "table" or code.Over or code.Wait or type(code.Tries) ~= "table" then
		return nil
	end
	local minutes = Config.DailyCode.Minutes[#code.Tries + 1]
	if not minutes then
		return nil
	end
	local total, goal = number(code.Total), code.Next
	local from = 0
	for _, mark in Config.DailyCode.Marks do
		if total >= mark.At then
			from = mark.At
		end
	end
	return {
		Id = "Code" .. tostring(code.Day), Icon = "SenhaDoDia", Color = "Pink", Key = "NEXT_CODE", Money = CodeRules.Money(minutes, number(snap.Income), MissionRules.Zone(snap.Weapons)),
		Have = if goal then total - from else 1, Need = if goal then goal.At - from else 1, Seconds = Config.NextPrize.Code,
	}
end

function NextMore.Tunnel(snap: any, x: NextRules.Pace, now: number): NextRules.Prize?
	if type(snap) ~= "table" or type(snap.Tunnel) ~= "table" or number(snap.House) < Config.Tunnel.House then
		return nil
	end
	local state = TunnelRules.Clean(snap.Tunnel, now)
	local ready, left = TunnelRules.News(state, now), TunnelRules.Left(state, now)
	local stop = ready or TunnelRules.Next(state)
	if not stop then
		return nil -- já vai a todas
	end
	local def, name = Config.Tunnel.Stops[stop], { "NEXT_TUNNEL_NAME", stop }
	if ready then
		return { Id = "Tunnel" .. stop, Icon = "tunel", Color = "Orange", Key = "NEXT_DONE", What = name, Have = 1, Need = 1, Seconds = 0, Ready = true, Go = "Hatch" }
	elseif left then
		return { Id = "Tunnel" .. stop, Icon = "tunel", Color = "Orange", Key = "NEXT_TUNNEL", Time = left, Have = math.max(0, def.Time - left), Need = def.Time, Seconds = left }
	end
	return NextRules.Buy(snap, x, def.Price, { Id = "Dig" .. stop, Icon = "tunel", Color = "Orange", What = name, Go = "Hatch" })
end

return NextMore
