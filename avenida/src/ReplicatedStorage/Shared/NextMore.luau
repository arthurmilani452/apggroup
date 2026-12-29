--[[
	NextMore (ModuleScript em ReplicatedStorage > Shared): os papelzinhos das novidades para a linha do PRÓXIMO PRÊMIO (NextRules.Prize), sem serviços
	do Roblox (o Lune testa: nextmore_spec). Quem os põe na fila é o NextSources, na tela. O do cartão do ladrão mora no CardRules.Line, e o do baú da
	quadrilha no GangRules.Prize (o próprio GangPanel o liga).
	  NextMore.Treasure(snap, passo)     - o próximo tesouro do mostruário da frente da base, até ele estar cheio: qual é, quanto rende e em que loja está
	  NextMore.Code(snap, passo)         - a senha do dia que ela ainda não abriu: quanto vale a próxima tentativa; a barra são os cofres abertos até o marco
	  NextMore.Speed(snap)               - a próxima zona que ela ainda não corre o bastante para roubar (SpeedGate): quantos km/h faltam, e quanto tempo de esteira é
	  NextMore.Mark(snap, passo)         - a entrega marcada que vem: quantas faltam e o que ela dá (só quando já está perto)
	  NextMore.Double(snap, passo)       - o primeiro roubo do dia, que paga em dobro
	  NextMore.Tunnel(snap, passo, agora) - a obra que está andando, a parada que ficou pronta ou, sem obra, a próxima que dá para mandar cavar
	Cada uma devolve nil quando não há o que mostrar. Os segundos são de jogo de verdade, no passo da pessoa; a obra do túnel anda sozinha.
]]

local Config = require(script.Parent.Config)
local CodeRules = require(script.Parent.CodeRules)
local HaulBook = require(script.Parent.HaulBook)
local HaulRules = require(script.Parent.HaulRules)
local LevelRules = require(script.Parent.LevelRules)
local MissionRules = require(script.Parent.MissionRules)
local NextRules = require(script.Parent.NextRules)
local SpeedGate = require(script.Parent.SpeedGate)
local TreadmillRules = require(script.Parent.TreadmillRules)
local TreasureRules = require(script.Parent.TreasureRules)
local TunnelRules = require(script.Parent.TunnelRules)

local NextMore = {}

local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

function NextMore.Treasure(snap: any, x: NextRules.Pace): NextRules.Prize?
	local state = if type(snap) == "table" then snap.Treasures else nil
	local goal = if type(state) == "table" then state.Next else nil
	if type(goal) ~= "table" or type(goal.Item) ~= "string" then
		return nil
	end
	local have, slots = #TreasureRules.Decode(state.Text), math.max(1, number(state.Slots))
	if have >= slots then
		return nil -- cheio: trocar um por outro melhor é lucro, não é meta
	end
	return {
		Id = "Treasure" .. have .. goal.Item, Icon = "tesouro", Color = "Gold", Key = "NEXT_TREASURE", Money = math.floor(number(goal.Rate) * math.max(1, number(state.Times)) + 0.5), What = { "ITEM_" .. goal.Item },
		Have = have, Need = slots, Seconds = x.Trip, Go = goal.ShopId, Tap = true,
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

function NextMore.Mark(snap: any, x: NextRules.Pace): NextRules.Prize?
	local state = if type(snap) == "table" then snap.Haul else nil
	if type(state) ~= "table" or not HaulBook.Marks.On then
		return nil
	end
	local count = number(snap.Delivered)
	local from = math.min(number(state.Mark), count)
	local at, row = HaulRules.Next(number(state.Mark))
	local left = at - count
	if left < 1 or left > HaulBook.Marks.Seen then
		return nil
	end
	local prize = HaulRules.Prize(row, snap.Arms, snap.Weapons)
	local key, n = HaulRules.Word(prize)
	return {
		Id = "Mark" .. at, Icon = HaulRules.Icon(prize), Color = "Orange", Key = if left == 1 then "NEXT_MARK" else "NEXT_MARKS", N = left, What = { key, n },
		Have = count - from, Need = at - from, Seconds = left * x.Trip,
	}
end

function NextMore.Double(snap: any, x: NextRules.Pace): NextRules.Prize?
	local state = if type(snap) == "table" then snap.Haul else nil
	if type(state) ~= "table" or state.Double ~= true then
		return nil
	end
	return { Id = "Double", Icon = "toy_dobro", Color = "Red", Key = "NEXT_DOUBLE", Have = 0, Need = 1, Plain = true, Seconds = x.Trip }
end

function NextMore.Speed(snap: any): NextRules.Prize?
	if type(snap) ~= "table" or type(snap.Treadmill) ~= "table" then
		return nil
	end
	local kmh, from = SpeedGate.Kmh(snap), 0
	for zone = 1, Config.Map.ActiveZones do
		local need = SpeedGate.Min(zone)
		if kmh < need then
			-- os níveis da esteira até lá, no passo da esteira dela
			local tread = table.clone(snap.Treadmill)
			local work = -number(tread.Bar)
			local try = { Treadmill = tread, Farm = snap.Farm }
			while SpeedGate.Kmh(try) < need do
				local more = TreadmillRules.Need(TreadmillRules.LevelOf(try))
				if not more then
					return nil -- só a esteira não leva até lá
				end
				work += more
				tread.Level = TreadmillRules.LevelOf(try) + 1
			end
			from = math.max(from, SpeedGate.Kmh({ Treadmill = { Level = 0 }, Farm = snap.Farm }))
			return {
				Id = "Speed" .. zone, Icon = "esteira", Color = "Blue", Key = "NEXT_SPEED", N = need - kmh, What = { "PHONE_ZONE_" .. zone },
				Have = math.max(0, kmh - from), Need = need - from, Seconds = Config.NextPrize.Home + math.max(0, work) / math.max(0.01, TreadmillRules.Rate(TreadmillRules.TierOf(snap))),
				Go = "Base", Tap = true,
			}
		end
		from = need
	end
	return nil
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
	return NextRules.Buy(snap, x, TunnelRules.Price(stop, LevelRules.Level(snap)), { Id = "Dig" .. stop, Icon = "tunel", Color = "Orange", What = name, Go = "Hatch" })
end

return NextMore
