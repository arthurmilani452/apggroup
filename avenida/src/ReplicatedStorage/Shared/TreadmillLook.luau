--[[
	TreadmillLook (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da cara da esteira e da corrida na tela. Sem serviços do Roblox: testadas no Lune (tests/treadmill_look_spec).
	Config.Treadmill.Stages = as 15 esteiras do visual ({ Level = o nível em que aparece, Color, Belt }), uma nova a cada 5 ou 6 níveis; o modelo
	da esteira n é o Esteira<n> do Blender (art/blender/Esteiras.py) e o nome é o texto TREAD_NAME_<n>. Nada aqui muda a velocidade, a
	barra ou o preço (isso é do TreadmillRules).

	  TreadmillLook.Stage(level): number          qual das esteiras o nível mostra (1 a #Stages)
	  TreadmillLook.Model(stage): string          o nome do modelo
	  TreadmillLook.Next(level): (number?, number?)  a próxima esteira e o nível em que ela chega (nil na última)
	  TreadmillLook.Lit(level): number            quantas luzes dos trilhos acendem: uma a cada nível; na última esteira, todas
	  TreadmillLook.Lamps(): { { x, y, z, n } }   as luzes no frame da esteira (n = a ordem em que acende, de trás para o painel)
	  TreadmillLook.Arrows(shift): { { x, alpha } }  as setas que rolam na lona: onde está cada uma depois de `shift` studs rolados e a
	                                              transparência (somem nas duas pontas)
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

function TreadmillLook.Model(stage: number): string
	return "Esteira" .. math.clamp(math.floor(stage), 1, #T.Stages)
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
	return if z > FX.Hop.Middle then 1 else -1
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
