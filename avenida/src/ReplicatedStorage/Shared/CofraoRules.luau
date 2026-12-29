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
	Quem leva o dinheiro (furar, qualquer um fura):
	  CofraoRules.May(data): (boolean, string?)    pelo save: o tutorial terminado, a arma e a velocidade que o golpe pede (BigHeists.Cofrao.Weapon), ou uma melhor.
	                                               Se não, a chave do aviso que diz o que falta
	  CofraoRules.MayPick(malote, data)            o mesmo para um malote do chão: só o do Banco pergunta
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
Só para a tela (Config.CofraoLook):
	  CofraoRules.Left(view, now): number          quantos segundos a furadeira ainda leva, no passo de agora
	  CofraoRules.Taken(mask): number              quantas pilhas a pessoa já pegou
	  CofraoRules.Layers(n): number                quantas camadas da montanha do fundo ainda se vê, com n pilhas na conta
	  CofraoRules.Pin(i, phase, left): number      quanto a tranca i está recolhida (0 a 1); Wheel(phase, left): os graus do volante
	  CofraoRules.Aside(phase, left): number       quanto a furadeira já saiu da frente da porta (0 a 1)
	  CofraoRules.Clear(x, z): (number, number)    para onde vai quem está no caminho da porta que abre (fora dele, o mesmo lugar)
	  CofraoRules.Coin(i, t): Coin?                a moeda i, t segundos depois do começo da cena (nil = ainda não saiu do cofre)
	  CofraoRules.Tube(k): (x, y, z, dx, dy, dz)   o ponto na fração k do cano e para onde ele vai ali
	  CofraoRules.Shot(t, aspect): (eye, look, lens)  a câmera da cena da porta, numa tela tantas vezes mais larga que alta
]]
local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)
local NoteRules = require(script.Parent.NoteRules)
local SpeedGate = require(script.Parent.SpeedGate)

export type Run = { Phase: string, Until: number, Progress: number, Heat: number, StallUntil: number, Alone: number?, Crew: number, At: number }
export type View = { Phase: string, Until: number, Progress: number, Rate: number, Heat: number, Warm: number, StallUntil: number, Crew: number, Stamp: number }
export type Point = { X: number, Z: number }
export type Coin = { X: number, Z: number, Heading: number, Roll: number, Tilt: number }

local CofraoRules = {}

local C = Config.Cofrao
local D, H = C.Drill, C.Heat
local L = Config.CofraoLook
local LONG = 1 -- um passo mais longo que isto (o servidor engasgou) conta como este: ninguém ferve nem termina no susto

-- sem isto, uma conta nova pegava carona na abertura de outra pessoa e fazia, na primeira entrega, o dinheiro do jogo inteiro até a zona 5
function CofraoRules.May(data: any): (boolean, string?)
	if type(data) ~= "table" then
		return false, nil -- o save ainda não chegou
	elseif (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps then
		return false, "COFRAO_TUTORIAL"
	elseif not HeistBook.Ready((HeistBook.Find(C.Id) or Config.BigHeists[C.Id]) :: any, data.Weapons) then
		return false, "COFRAO_WEAPON"
	elseif not SpeedGate.May(C.Id, SpeedGate.Kmh(data)) then
		return false, "COFRAO_SPEED"
	end
	return true, nil
end

function CofraoRules.MayPick(m: any, data: any): (boolean, string?)
	if type(m) == "table" and m.ShopId == C.Id then
		return CofraoRules.May(data)
	end
	return true, nil
end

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

---------------------------------------------------------------------
-- Só para a tela
---------------------------------------------------------------------

function CofraoRules.Left(view: any, now: number): number
	local stall = math.max((view.StallUntil or 0) - math.max(now, view.Stamp), 0)
	return stall + (1 - (CofraoRules.At(view, now))) * D.Seconds / CofraoRules.Speed(math.max(view.Crew, 1))
end

function CofraoRules.Taken(mask: any): number
	return #CofraoRules.Points - NoteRules.Left(mask, #CofraoRules.Points)
end

function CofraoRules.Layers(n: number): number
	return L.Mountain - math.floor(n * L.Mountain / #CofraoRules.Points + 1e-6)
end

function CofraoRules.Pin(i: number, phase: string, left: number): number
	if phase == "Open" then
		return 1
	elseif phase == "Opening" then
		return ease((C.Scene - left - L.Pins.From - (i - 1) * L.Pins.Step) / L.Pins.Time)
	elseif phase == "Closing" then
		return 1 - ease((L.Shut.From - (i - 1) * L.Shut.Step - left) / L.Shut.Time)
	end
	return 0
end

function CofraoRules.Wheel(phase: string, left: number): number
	local W = L.Wheel
	if phase == "Open" then
		return -W.Turn
	elseif phase == "Opening" then
		return -W.Turn * ease((C.Scene - left - W.From) / (W.To - W.From))
	elseif phase == "Closing" then
		return -W.Turn * ease(left / L.Shut.From)
	end
	return 0
end

function CofraoRules.Aside(phase: string, left: number): number
	if phase == "Opening" then
		return ease((C.Scene - left - L.Drill.Leave[1]) / (L.Drill.Leave[2] - L.Drill.Leave[1]))
	end
	return if phase == "Open" or phase == "Closing" then 1 else 0
end

function CofraoRules.Clear(x: number, z: number): (number, number)
	local hinge = C.Door.Hinge
	local dx, dz = x - hinge[1], z - hinge[3]
	local far = math.sqrt(dx * dx + dz * dz)
	local turn = math.deg(math.atan2(-dz, -dx)) -- 0 = encostado na porta fechada; cresce para onde ela abre
	if far < 0.1 or far >= L.Sweep or turn < -4 or turn > C.Door.Angle + 10 then
		return x, z
	end
	return hinge[1] + dx / far * L.Sweep, hinge[3] + dz / far * L.Sweep
end

-- a sorte k da moeda i, sempre a mesma (0 a 1)
local function luck(i: number, k: number): number
	local v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
	return v - math.floor(v)
end

function CofraoRules.Coin(i: number, t: number): Coin?
	local K = L.Coins
	local age = t - C.Scene * C.Door.Swing[1] - 0.35 - 0.9 * luck(i, 1)
	if age < 0 then
		return nil
	end
	local speed = K.Speed[1] + (K.Speed[2] - K.Speed[1]) * luck(i, 2)
	local heading = math.rad(K.Spread[1] + (K.Spread[2] - K.Spread[1]) * luck(i, 3))
	local far = speed / K.Slow * (1 - math.exp(-K.Slow * age))
	return {
		X = (2 * luck(i, 4) - 1) * K.Wide + far * math.sin(heading), Z = K.From - far * math.cos(heading), Heading = heading,
		Roll = far / (K.Size[2] / 2), Tilt = ease((age - math.log(speed / 1.2) / K.Slow) / K.Fall), -- quase parada, cai de lado
	}
end

-- o cano em pontos miúdos, com o comprimento até cada um
local tube: { { number } } = {}
do
	local long = 0
	local function add(x: number, y: number, z: number)
		local last = tube[#tube]
		if last then
			long += math.sqrt((x - last[1]) ^ 2 + (y - last[2]) ^ 2 + (z - last[3]) ^ 2)
		end
		table.insert(tube, { x, y, z, long })
	end
	for _, row in L.Tube.Path do
		if row[1] == "L" then
			add(row[2], row[3], row[4])
		else
			local from = tube[#tube]
			for i = 1, 10 do
				local u = i / 10
				local a, b, c = (1 - u) ^ 2, 2 * u * (1 - u), u * u
				add(a * from[1] + b * row[2] + c * row[5], a * from[2] + b * row[3] + c * row[6], a * from[3] + b * row[4] + c * row[7])
			end
		end
	end
end

function CofraoRules.Tube(k: number): (number, number, number, number, number, number)
	local want = math.clamp(k, 0, 1) * tube[#tube][4]
	local i = 2
	while i < #tube and tube[i][4] < want do
		i += 1
	end
	local a, b = tube[i - 1], tube[i]
	local size = b[4] - a[4]
	local u = (want - a[4]) / size
	local dx, dy, dz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
	return a[1] + dx * u, a[2] + dy * u, a[3] + dz * u, dx / size, dy / size, dz / size
end

local function between(a: { number }, b: { number }, u: number): { number }
	return { a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u }
end

function CofraoRules.Shot(t: number, aspect: number): ({ number }, { number }, number)
	local shots = L.Scene.Shots
	local i = 1
	while i < #shots and t >= shots[i].For do
		t -= shots[i].For
		i += 1
	end
	local shot = shots[i]
	local u = ease(t / shot.For)
	-- na tela estreita a lente abre, para a porta inteira caber de lado a lado
	local half = math.tan(math.rad(shot.Lens / 2)) * math.clamp(1.5 / aspect, 1, 1.75)
	return between(shot.At, shot.To, u), between(shot.Look, shot.Then, u), math.min(math.deg(2 * math.atan(half)), 90)
end

return CofraoRules
