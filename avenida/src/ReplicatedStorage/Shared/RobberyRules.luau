--[[
	RobberyRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras do roubo com cara de filme (parte D). Sem serviços do Roblox: testadas no Lune (tests/alarm_fx_spec). O
	servidor decide; a tela só mostra.

	  RobberyRules.Inside(box, point)   o ponto está dentro da caixa? box = { CFrame, Size } (uma peça também serve; a caixa
	                                    pode estar girada). A face conta como dentro (quem encosta na parede ainda está na
	                                    loja). Entrada ruim (sem caixa, sem ponto, sem CFrame ou Size): false. A borda vermelha
	                                    da tela (StarterPlayerScripts/ShopAlarmEdge, Task 9) usa com a caixa da loja.
	Segurando E (Task 8; a tela é o StarterPlayerScripts/RobberyFX):
	  RobberyRules.Quarter(elapsed, hold) quantos quartos do segurar já passaram (0 a 4): elapsed s de hold s (o HoldDuration
	                                    do prompt). Passou do tempo, 4; antes de começar, 0; sem tempo (hold <= 0), 4. Entrada
	                                    ruim (não número, NaN): 0. A tela toca o Tchaching (e solta as notas) a cada quarto novo.
	  RobberyRules.ArmPose(t)           os ângulos dos ombros (direito, esquerdo) em rad, de 0 (o braço solto) ao
	                                    Config.RobberyFX.Reach (o braço para a frente, no fundo da gaveta). t em ciclos: em cada
	                                    ciclo a mão direita vai e volta (a 1ª metade) e depois a esquerda (a 2ª), sem pulo; o
	                                    começo de todo ciclo é (0, 0), a mesma pose da volta. Um ciclo por quarto do segurar
	                                    (t = elapsed / (hold / 4)). Entrada ruim (não número, NaN, infinito): 0, 0. Foi o gesto
	                                    de quem não tem a cena até o RobHands chegar; hoje só as folhas de estudo o desenham.
	  RobberyRules.Bills(lowGfx)        as notas que voam a cada quarto: Config.RobberyFX.Bills; com gráficos baixos, metade
	                                    (pelo menos 1).
	A cena do roubo (RobberyFX e RobberyScene):
	  RobberyRules.Films(robbed, last, every)  a câmera de cinema passa neste roubo? robbed = quantos daquela cena já valeram nesta visita; last =
	                                    quantos tinham valido quando ela passou inteira pela última vez (nil = ainda não passou); every = 1 em
	                                    todos, 2 um sim e um não... Roubo sem câmera (perigo perto) não gasta a vez.
	  RobberyRules.Walked(since, now, nudge)   a pessoa está andando de verdade? since = desde quando ela anda sem parar (nil = parada); um toque
	                                    mais curto que nudge s não conta.
]]

local Config = require(script.Parent.Config)

local RobberyRules = {}

local EDGE = 1e-3 -- folga das contas em ponto flutuante (a face de uma caixa girada não sai exata)

function RobberyRules.Inside(box: { CFrame: CFrame, Size: Vector3 }, point: Vector3): boolean
	if box == nil or typeof(point) ~= "Vector3" then
		return false
	end
	local ok, cf, size = pcall(function()
		return box.CFrame, box.Size
	end)
	if not ok or typeof(cf) ~= "CFrame" or typeof(size) ~= "Vector3" then
		return false
	end
	local p = cf:PointToObjectSpace(point)
	return math.abs(p.X) <= size.X / 2 + EDGE and math.abs(p.Y) <= size.Y / 2 + EDGE and math.abs(p.Z) <= size.Z / 2 + EDGE
end

local function isNumber(v: any): boolean
	return type(v) == "number" and v == v
end

function RobberyRules.Quarter(elapsed: number, hold: number): number
	if not isNumber(elapsed) or not isNumber(hold) then
		return 0
	end
	if hold <= 0 then
		return 4
	end
	-- a folga 1e-9: o quarto exato (hold x k / 4) conta, mesmo com o arredondamento da divisão
	return math.clamp(math.floor(elapsed / hold * 4 + 1e-9), 0, 4)
end

-- vai e volta de 0 a 1 e de volta a 0 quando u vai de 0 a 1 (sem quina nas pontas: o braço sai e chega devagar)
local function swing(u: number): number
	return math.sin(math.pi * u) ^ 2
end

function RobberyRules.ArmPose(t: number): (number, number)
	if not isNumber(t) or math.abs(t) == math.huge then
		return 0, 0
	end
	local reach = Config.RobberyFX.Reach
	local u = t % 1 -- o Luau arredonda para baixo: de 0 a 1 também para t negativo
	if u < 0.5 then
		return reach * swing(u * 2), 0
	end
	return 0, reach * swing((u - 0.5) * 2)
end

function RobberyRules.Bills(lowGfx: boolean): number
	local n = Config.RobberyFX.Bills
	return if lowGfx then math.max(1, n // 2) else n
end

function RobberyRules.Films(robbed: number, last: number?, every: number): boolean
	return last == nil or robbed - last >= every - 1
end

function RobberyRules.Walked(since: number?, now: number, nudge: number): boolean
	return since ~= nil and now - since >= nudge
end

return RobberyRules
