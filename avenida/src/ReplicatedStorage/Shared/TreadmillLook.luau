--[[
	TreadmillLook (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da cara da esteira e da corrida na tela. Sem serviços do Roblox: testadas no Lune (tests/treadmill_look_spec).
	Config.Treadmill.Stages = as 15 esteiras do visual ({ Level = o nível em que aparece, Color, Belt }), uma nova a cada 5 ou 6 níveis; o modelo
	da esteira n é o EsteiraGuarda<n> do Blender (a esteira tradicional com o guardião em cima do arco: art/blender/EsteirasGuarda*.py), se ele já
	foi enviado; senão o EsteiraNova<n> (EsteirasNovas*.py), se esse já foi; e senão o Esteira<n> de sempre (Esteiras.py). O nome e as cores
	seguem o modelo que entrou de verdade: com o guardião, TREAD_NAME_<n> e Color/Belt; sem ele, TREAD_OLD_<n> e Old (os de antes). Nada aqui
	muda a velocidade, a barra ou o preço (isso é do TreadmillRules).

	  TreadmillLook.Stage(level): number          qual das esteiras o nível mostra (1 a #Stages)
	  TreadmillLook.Models(stage, ids?): { string }  os modelos desta esteira, na ordem em que o servidor tenta: a guardiã e a nova (cada uma só se
	                                              tem número no Config.Models), a de sempre e a esteira antiga
	  TreadmillLook.Model(stage, ids?): string    o primeiro deles
	  TreadmillLook.IsNew(name): boolean          é um EsteiraNova<n>?
	  TreadmillLook.IsGuard(name): boolean        é um EsteiraGuarda<n>?
	  TreadmillLook.NameKey(stage, ids?, used?): string  a chave do nome. used = o modelo que entrou (o atributo Skin do Treadmill, que o servidor
	                                              põe; "" = a base ainda em blocos); sem ele, vale o primeiro de Models
	  TreadmillLook.Tones(stage, ids?, used?): { Color, Belt }  as cores, pela mesma regra do nome
	  TreadmillLook.Life(name, stage): any?       o jeito de mexer do modelo que entrou (Config.FX.Treadmill.Guard ou .New); nil no de sempre
	  TreadmillLook.Bodies(name, stage): { { number } }  o corpo que não deixa passar, do modelo que entrou (a guardiã e a nova têm o delas)
	  TreadmillLook.Pose(row, clock, live): (number, number, number)
	                                              uma peça que mexe (os Movers do jeito): quanto gira (radianos, em volta de Axis no ponto At), quanto
	                                              anda no Axis (studs) e quanto some (0 aparece, 1 some). clock = o relógio da esteira (corre mais
	                                              rápido com alguém nela); live = 0 parada, 1 correndo
	  TreadmillLook.Loose(row, i, clock): (number, number, number, number)
	                                              a peça solta i (gota, bolha, nota, moeda): x, y, z no frame da esteira e a transparência (0 a 1);
	                                              cada uma sai, voa e recomeça de outro lugar
	  TreadmillLook.Next(level): (number?, number?)  a próxima esteira e o nível em que ela chega (nil na última)
	  TreadmillLook.Lit(level): number            quantas luzes dos trilhos acendem: uma a cada nível; na última esteira, todas
	  TreadmillLook.Lamps(): { { x, y, z, n } }   as luzes no frame da esteira (n = a ordem em que acende, de trás para o painel)
	  TreadmillLook.Arrows(shift): { { x, alpha } }  as setas que rolam na lona: onde está cada uma depois de `shift` studs rolados e a
	                                              transparência (somem nas duas pontas)
	  TreadmillLook.Roll(speed): number           a quantos studs/s a lona e as pernas são VISTAS correndo quando a corrida é `speed`: cada nível
	                                              rola mais que o anterior, sem virar borrão (Config.FX.Treadmill.Roll)
	  TreadmillLook.Wish(size, toward): string    o que o direcional pede em cima da lona (size = o tamanho do MoveDirection, toward = quanto dele
	                                              aponta para o painel): "Rest" (solto), "Run" (para o painel) ou "Leave" (para o lado ou para trás)
	  TreadmillLook.Grip(held, out, on, feet, wish, jumped): (boolean, boolean)
	                                              um quadro da lona: ela segura o dono? (held) ele pulou fora? (out). Subiu, já corre sozinho; para o
	                                              lado ou para trás a lona solta e ele sai andando; pulou, só corre de novo se sair de cima e
	                                              voltar, ou se empurrar para a frente. on = em cima da lona; feet = com o pé nela (no ar ninguém
	                                              é agarrado, mas quem já corria continua)
	  TreadmillLook.HopSide(z, side): number      para que lado da lona (1 ou -1) ele cai quando pula fora: o que o direcional pede; solto, o lado
	                                              em que está; no meio, o contrário da placa
	  TreadmillLook.Turn(angle, dt): number       que parte do que falta girar até o painel ele gira neste quadro (0 a 1)
	  TreadmillLook.Points(bar): number           a barra em pontos para mostrar (× Step.Points)
	  TreadmillLook.StepPoints(rate): number      os pontos de um passo na esteira de treino `rate`: o que a barra enche em Step.Every
	  TreadmillLook.Center(offset): number        a velocidade que traz o corredor de volta ao meio da lona (studs/s), por eixo
]]

local Config = require(script.Parent.Config)

local TreadmillLook = {}

local T = Config.Treadmill
local BELT = Config.PlotLook.Treadmill.Belt
local FX = Config.FX.Treadmill

local function clean(level: any): number
	if type(level) ~= "number" or level ~= level then
		return 0
	end
	return math.clamp(math.floor(level), 0, T.MaxLevel)
end

function TreadmillLook.Stage(level: number): number
	local l, stage = clean(level), 1
	for i, row in T.Stages do
		if l >= row.Level then
			stage = i
		end
	end
	return stage
end

function TreadmillLook.Models(stage: number, ids: { [string]: any }?): { string }
	local n = math.clamp(math.floor(stage), 1, #T.Stages)
	local list = {}
	for _, kind in { "EsteiraGuarda", "EsteiraNova" } do -- só depois de enviadas ao grupo
		local id = (ids or Config.Models :: any)[kind .. n]
		if type(id) == "number" and id > 0 then
			table.insert(list, kind .. n)
		end
	end
	table.insert(list, "Esteira" .. n)
	table.insert(list, "Esteira")
	return list
end

function TreadmillLook.Model(stage: number, ids: { [string]: any }?): string
	return TreadmillLook.Models(stage, ids)[1]
end

function TreadmillLook.IsNew(name: any): boolean
	return type(name) == "string" and string.match(name, "^EsteiraNova%d+$") ~= nil
end

function TreadmillLook.IsGuard(name: any): boolean
	return type(name) == "string" and string.match(name, "^EsteiraGuarda%d+$") ~= nil
end

-- de quem são o nome e as cores: do guardião? e de que número. O número é o do modelo: se o da vez não veio e o de antes ficou, vale o de antes
local function face(stage: number, ids: { [string]: any }?, used: string?): (boolean, number)
	local n = math.clamp(math.floor(stage), 1, #T.Stages)
	local name = used or TreadmillLook.Model(n, ids)
	return TreadmillLook.IsGuard(name), math.clamp(tonumber(string.match(name, "%d+$")) or n, 1, #T.Stages)
end

function TreadmillLook.NameKey(stage: number, ids: { [string]: any }?, used: string?): string
	local guard, n = face(stage, ids, used)
	return if guard then "TREAD_NAME_" .. n else "TREAD_OLD_" .. n
end

function TreadmillLook.Tones(stage: number, ids: { [string]: any }?, used: string?): { Color: { number }, Belt: { number } }
	local guard, n = face(stage, ids, used)
	local row: any = T.Stages[n]
	return if guard then row else row.Old or row
end

function TreadmillLook.Life(name: any, stage: number): any?
	return if TreadmillLook.IsGuard(name) then FX.Guard[stage] elseif TreadmillLook.IsNew(name) then FX.New[stage] else nil
end

function TreadmillLook.Bodies(name: any, stage: number): { { number } }
	local look = Config.PlotLook.Treadmill
	local own = if TreadmillLook.IsGuard(name) then look.GuardBodies elseif TreadmillLook.IsNew(name) then look.NewBodies else look.Bodies
	return own[stage] or look.Bodies[stage]
end

-- um número de 0 a 1 que parece sorteado, sempre o mesmo para as mesmas contas (a tela de todos vê igual, sem guardar nada)
local function luck(a: number, b: number): number
	local v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
	return v - math.floor(v)
end

function TreadmillLook.Pose(row: any, clock: number, live: number): (number, number, number)
	local wave = math.sin(clock * (row.Rate or 1) * 2 * math.pi + (row.Phase or 0))
	if row.Snap then -- treme em tranquinhos, como coisa com mau contato
		wave = luck(math.floor(clock * row.Snap), row.Phase or 0) * 2 - 1
	end
	local size = (row.Calm or 0.6) + (1 - (row.Calm or 0.6)) * math.clamp(live, 0, 1)
	local angle = (row.Spin or 0) * clock + math.rad(row.Swing or 0) * wave * size
	local slide = ((row.Slide or 0) * wave + (row.Hop or 0) * math.abs(wave)) * size
	local gone = 0
	if row.Flicker then
		gone = if luck(math.floor(clock * row.Flicker), 3) > 0.3 then 0 else 1
	elseif row.Blink then -- a pálpebra: um instante a cada Blink segundos, e às vezes duas piscadas seguidas
		local lap = math.floor(clock / row.Blink)
		local t = clock - lap * row.Blink
		gone = if t < FX.Move.Lid or (luck(lap, 5) > 0.6 and t > 2 * FX.Move.Lid and t < 3 * FX.Move.Lid) then 0 else 1
	elseif row.Pulse then -- a luz que respira: some até Pulse e volta
		gone = row.Pulse * (0.5 - 0.5 * wave)
	end
	return angle, slide, gone
end

function TreadmillLook.Loose(row: any, i: number, clock: number): (number, number, number, number)
	local turn = clock / row.Life + (i - 1) / row.N
	local lap = math.floor(turn)
	local part = turn - lap
	local t = part * row.Life
	local function at(axis: number): number
		local spread = (luck(i + axis * 7, lap + axis) - 0.5) * 2 * row.Mix[axis]
		return row.At[axis] + spread + row.Fly[axis] * t * (0.8 + 0.4 * luck(i + axis * 3, lap)) + (if axis == 2 then row.Fall / 2 * t * t else 0)
	end
	-- nasce em um décimo do caminho e some no último terço
	return at(1), at(2), at(3), math.clamp(math.max(1 - part / 0.1, (part - 0.67) / 0.33), 0, 1)
end

function TreadmillLook.Next(level: number): (number?, number?)
	local stage = TreadmillLook.Stage(level) + 1
	local row = T.Stages[stage]
	if row then
		return stage, row.Level
	end
	return nil, nil
end

function TreadmillLook.Lit(level: number): number
	local stage = TreadmillLook.Stage(level)
	if stage == #T.Stages then
		return FX.Lamps
	end
	return math.min(FX.Lamps, clean(level) - T.Stages[stage].Level)
end

function TreadmillLook.Lamps(): { { x: number, y: number, z: number, n: number } }
	local list = {}
	local first, last = BELT.X1 - FX.LampEdge, BELT.X0 + FX.LampEdge
	for n = 1, FX.Lamps do
		local x = first + (last - first) * (n - 1) / (FX.Lamps - 1)
		for _, side in { -1, 1 } do
			table.insert(list, { x = x, y = BELT.Top + FX.LampUp, z = side * (BELT.Half - FX.LampIn), n = n })
		end
	end
	return list
end

function TreadmillLook.Arrows(shift: number): { { x: number, alpha: number } }
	local list = {}
	local lo, hi = BELT.X0 + FX.ArrowEdge, BELT.X1 - FX.ArrowEdge
	local span = hi - lo
	for i = 1, FX.Arrows do
		local along = ((i - 1) * span / FX.Arrows + shift) % span
		local edge = math.min(along, span - along) -- a que distância da ponta mais perto
		table.insert(list, { x = lo + along, alpha = FX.ArrowAlpha + (1 - FX.ArrowAlpha) * (1 - math.min(1, edge / FX.ArrowFade)) })
	end
	return list
end

function TreadmillLook.Roll(speed: number): number
	if type(speed) ~= "number" or speed ~= speed or speed <= 0 then
		return 0
	end
	return if speed <= T.Base then speed else math.min(FX.Roll.Max, T.Base + (speed - T.Base) * FX.Roll.Share)
end

function TreadmillLook.Wish(size: number, toward: number): string
	if size ~= size or toward ~= toward or size < FX.Rest then
		return "Rest"
	end
	return if toward >= size * FX.Toward then "Run" else "Leave"
end

function TreadmillLook.Grip(held: boolean, out: boolean, on: boolean, feet: boolean, wish: string, jumped: boolean): (boolean, boolean)
	if not on then
		return false, false
	end
	if jumped and held then
		return false, true
	end
	if wish == "Leave" then
		return false, out
	end
	if wish == "Run" then
		return held or feet, out and not feet -- no ar do próprio pulo o "para a frente" ainda não chama de volta
	end
	return not out and (held or feet), out
end

function TreadmillLook.HopSide(z: number, side: number): number
	if math.abs(side) >= FX.Rest then
		return math.sign(side)
	end
	if math.abs(z) > FX.Hop.Middle then
		return math.sign(z)
	end
	return if FX.Sign.Z > 0 then -1 else 1
end

function TreadmillLook.Turn(angle: number, dt: number): number
	if angle ~= angle or math.abs(angle) < math.rad(FX.Turn.Dead) then
		return 0
	end
	return math.clamp(1 - math.exp(-FX.Turn.Rate * math.max(0, dt)), 0, 1)
end

function TreadmillLook.Points(bar: number): number
	return if type(bar) == "number" and bar == bar and bar > 0 then math.floor(bar * FX.Step.Points + 0.5) else 0
end

function TreadmillLook.StepPoints(rate: number): number
	return TreadmillLook.Points(T.FillPerSecond * rate * FX.Step.Every)
end

function TreadmillLook.Center(offset: number): number
	return math.clamp(-offset * FX.Pull, -FX.PullMax, FX.PullMax)
end

return TreadmillLook
