--[[
	CofraoRules (ModuleScript em ReplicatedStorage > Shared): as contas do golpe do Banco Cofrão (Config.Cofrao), sem serviços do Roblox (o Lune
	testa). O servidor (Game/Cofrao) decide com elas e a tela (CofraoScreen, CofraoWorld) desenha com as mesmas.
	Um golpe por servidor. Run.Phase, na ordem:
	  "Closed"   fechado; reabre em Until          "Ready"    livre: segurar E na porta começa
	  "Drilling" furando                           "Opening"  a porta está abrindo (a cena), até Until
	  "Open"     o relógio do cofre, até Until     "Closing"  a porta está fechando, até Until
	  CofraoRules.New(now, seconds?): Run          um golpe livre (ou fechado por seconds)
	  CofraoRules.Speed(crew): number              quantas vezes mais depressa a furadeira anda com tanta gente ajudando (0 = parada)
	  CofraoRules.Start(run, now): boolean         começa a furar (só se estava livre)
	  CofraoRules.Cool(run, now): boolean, string? o toque do ESFRIAR: valeu? Se não: "idle" (não está furando), "stall" (já ferveu) ou "cold"
	                                               (ainda no verde: não muda nada, nunca atrapalha)
	  CofraoRules.Step(run, now, crew): { string } anda até now com crew pessoas na porta e devolve o que aconteceu, na ordem: "boil" (ferveu),
	                                               "alone" (ficou sem ninguém), "back" (voltou gente), "reset" (desistiram), "opening",
	                                               "open", "closing", "closed", "ready"
	  CofraoRules.View(run): View                  os números para a tela, com o quanto andam por segundo: ela completa sozinha entre um aviso e outro
	  CofraoRules.At(view, now): (number, number)  o progresso e o calor (0 a 1) nesta hora
	  CofraoRules.Zone(heat): string               "Green" | "Yellow" | "Red"
	Lugares no quadro do prédio (X, Y, Z em studs):
	  CofraoRules.InVault / InLobby / InRoom(x, y, z)  dentro do cofre (com o vão da porta), do saguão, da salinha do bueiro
	  CofraoRules.AtDoor(x, y, z)                  perto o bastante da porta para ajudar
	  CofraoRules.Points / Values                  onde fica e quanto vale cada pilha
	  CofraoRules.Touch(mask, a, b, reach): { number }  as pilhas que faltam e ficam a até reach do trecho andado de a até b ({ X, Z })
	  CofraoRules.Total(mask): number              quanto valem as pilhas da marca
	  CofraoRules.Weight(amount): (number, number) o peso do malote (0 a 1) e em que tamanho ele está (1 a Config.Cofrao.Bag): cresce a cada pouco
	  CofraoRules.Noticed(since, sneaky, now)      os robôs já perceberam quem fura desde since?
	  CofraoRules.DoorTurn(phase, left): number    quanto a porta está aberta (0 a 1), faltando left segundos para a fase acabar
	  CofraoRules.Launch(n, gravity): (x, y, z)    a velocidade de quem é o n-ésimo cuspido pelo tubo, para cair em Land, cada um para um lado
]]
local Config = require(script.Parent.Config)
local NoteRules = require(script.Parent.NoteRules)

export type Run = { Phase: string, Until: number, Progress: number, Heat: number, StallUntil: number, Alone: number?, Crew: number, At: number }
export type View = { Phase: string, Until: number, Progress: number, Rate: number, Heat: number, Warm: number, StallUntil: number, Crew: number, Stamp: number }
export type Point = { X: number, Z: number }

local CofraoRules = {}

local C = Config.Cofrao
local D, H = C.Drill, C.Heat
local LONG = 1 -- um passo mais longo que isto (o servidor engasgou) conta como este: ninguém ferve nem termina no susto

function CofraoRules.New(now: number, seconds: number?): Run
	local closed = seconds ~= nil and seconds > 0
	return {
		Phase = if closed then "Closed" else "Ready", Until = if closed then now + (seconds :: number) else 0,
		Progress = 0, Heat = 0, StallUntil = 0, Alone = nil, Crew = 0, At = now,
	}
end

function CofraoRules.Speed(crew: number): number
	return if crew <= 0 then 0 else math.min(1 + D.Helper * (crew - 1), D.Most)
end

local function idle(run: Run, phase: string, untilAt: number)
	run.Phase, run.Until, run.Progress, run.Heat, run.StallUntil, run.Alone, run.Crew = phase, untilAt, 0, 0, 0, nil, 0
end

function CofraoRules.Start(run: Run, now: number): boolean
	if run.Phase ~= "Ready" then
		return false
	end
	idle(run, "Drilling", 0)
	run.Crew, run.At = 1, now
	return true
end

function CofraoRules.Cool(run: Run, now: number): (boolean, string?)
	if run.Phase ~= "Drilling" then
		return false, "idle"
	elseif now < run.StallUntil then
		return false, "stall"
	elseif run.Heat < H.Yellow - 0.03 then -- a tela anda um tiquinho na frente do servidor
		return false, "cold"
	end
	run.Heat = 0
	return true, nil
end

local function drill(run: Run, now: number, dt: number, crew: number, out: { string })
	if crew <= 0 then
		run.Heat = math.max(run.Heat - dt / H.Boil, 0)
		if run.Alone == nil then
			run.Alone = now
			table.insert(out, "alone")
		elseif now - (run.Alone :: number) >= D.Alone then
			idle(run, "Ready", 0)
			table.insert(out, "reset")
		end
		return
	end
	if run.Alone ~= nil then
		run.Alone = nil
		table.insert(out, "back")
	end
	if now < run.StallUntil then
		run.Heat = math.clamp((run.StallUntil - now) / H.Stall, 0, 1)
		return
	elseif run.StallUntil > 0 then
		run.StallUntil, run.Heat = 0, 0
	end
	run.Progress = math.min(run.Progress + dt * CofraoRules.Speed(crew) / D.Seconds, 1)
	run.Heat += dt / H.Boil
	if run.Progress >= 1 then
		idle(run, "Opening", now + C.Scene)
		table.insert(out, "opening")
	elseif run.Heat >= 1 + H.Slack / H.Boil then
		run.Heat, run.StallUntil = 1, now + H.Stall
		table.insert(out, "boil")
	end
end

-- o que vem depois de cada fase com hora marcada: a fase, quanto dura e o nome do aviso
local NEXT: { [string]: { any } } = {
	Opening = { "Open", C.Open, "open" },
	Open = { "Closing", C.Closing, "closing" },
	Closing = { "Closed", Config.BigHeists[C.Id].Reopen, "closed" },
	Closed = { "Ready", 0, "ready" },
}

function CofraoRules.Step(run: Run, now: number, crew: number): { string }
	local out: { string } = {}
	local dt = math.clamp(now - run.At, 0, LONG)
	run.At = now
	if run.Phase == "Drilling" then
		run.Crew = crew
		drill(run, now, dt, crew, out)
		return out
	end
	local to = NEXT[run.Phase]
	while to and now >= run.Until do
		idle(run, to[1], if to[2] > 0 then run.Until + to[2] else 0)
		table.insert(out, to[3])
		to = NEXT[run.Phase]
	end
	return out
end

function CofraoRules.View(run: Run): View
	local drilling, stalled = run.Phase == "Drilling", run.At < run.StallUntil
	local speed = if drilling and not stalled then CofraoRules.Speed(run.Crew) else 0
	return {
		Phase = run.Phase, Until = run.Until, StallUntil = run.StallUntil, Crew = run.Crew, Stamp = run.At,
		Progress = run.Progress, Rate = speed / D.Seconds,
		Heat = run.Heat, Warm = if not drilling then 0 elseif stalled then -1 / H.Stall elseif speed > 0 then 1 / H.Boil else -1 / H.Boil,
	}
end

function CofraoRules.At(view: any, now: number): (number, number)
	local age = math.max(now - view.Stamp, 0)
	return math.clamp(view.Progress + view.Rate * age, 0, 1), math.clamp(view.Heat + view.Warm * age, 0, 1)
end

function CofraoRules.Zone(heat: number): string
	return if heat >= H.Red then "Red" elseif heat >= H.Yellow then "Yellow" else "Green"
end

---------------------------------------------------------------------
-- Lugares
---------------------------------------------------------------------

local function inside(box: { number }, x: number, y: number, z: number, high: number): boolean
	return x >= box[1] and x <= box[2] and z >= box[3] and z <= box[4] and y >= -2 and y <= high
end

function CofraoRules.InVault(x: number, y: number, z: number): boolean
	return inside(C.Vault, x, y, z, 17)
end

function CofraoRules.InLobby(x: number, y: number, z: number): boolean
	return inside(C.Lobby, x, y, z, 20)
end

function CofraoRules.InRoom(x: number, y: number, z: number): boolean
	return inside(C.Room, x, y, z, 20)
end

function CofraoRules.AtDoor(x: number, y: number, z: number): boolean
	local foot = C.Door.Foot
	return z <= foot[3] + 1 and y >= -2 and y <= 9 and math.sqrt((x - foot[1]) ^ 2 + (z - foot[3]) ^ 2) <= D.Near
end

CofraoRules.Points = {} :: { Point }
CofraoRules.Values = {} :: { number }
for i, pile in C.Piles do
	CofraoRules.Points[i] = { X = pile[2], Z = pile[3] }
	CofraoRules.Values[i] = C.Values[pile[1]]
end

function CofraoRules.Touch(mask: any, a: Point, b: Point, reach: number): { number }
	return NoteRules.Sweep(CofraoRules.Points, mask, a, b, reach, math.huge)
end

function CofraoRules.Total(mask: any): number
	local sum = 0
	for i, value in CofraoRules.Values do
		if NoteRules.Has(mask, i) then
			sum += value
		end
	end
	return sum
end

function CofraoRules.Weight(amount: number): (number, number)
	local share = math.clamp(amount / Config.BigHeists[C.Id].Full, 0, 1)
	local size = math.clamp(math.ceil(share * C.Bag), 1, C.Bag)
	return 0.3 + 0.7 * (size - 1) / (C.Bag - 1), size
end

function CofraoRules.Noticed(since: number, sneaky: boolean, now: number): boolean
	return now - since >= (if sneaky then C.Robots.Sneak else C.Robots.Notice)
end

-- começa pesada, ganha embalo e assenta
local function ease(k: number): number
	k = math.clamp(k, 0, 1)
	return k * k * (3 - 2 * k)
end

function CofraoRules.DoorTurn(phase: string, left: number): number
	if phase == "Open" then
		return 1
	elseif phase == "Opening" then
		local from, to = C.Door.Swing[1], C.Door.Swing[2]
		return ease((1 - left / C.Scene - from) / (to - from))
	elseif phase == "Closing" then
		return ease(left / C.Closing * 1.6 - 0.6) -- bate antes de a fase acabar: o fim é o tranco das trancas
	end
	return 0
end

local SIDES = { 0, 1, -1 }

function CofraoRules.Launch(n: number, gravity: number): (number, number, number)
	local T = C.Tube
	local drop = T.Out[2] - T.Land[2] - 3 -- a raiz do boneco para a uns 3 studs do chão
	local time = (T.Up + math.sqrt(T.Up ^ 2 + 2 * gravity * drop)) / gravity
	local side = SIDES[(n - 1) % #SIDES + 1] * T.Spread
	return (T.Land[1] + side - T.Out[1]) / time, T.Up, (T.Land[3] - T.Out[3] + T.Clear) / time
end

return CofraoRules
