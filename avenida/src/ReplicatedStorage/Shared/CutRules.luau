--[[
	CutRules: as contas das cenas da fuga (F-7) e do caminho de câmera feito no Moon Animator. Puro (testado no Lune).
	  • Clock(elapsed, seconds, arrivedAt, gate) - o andamento da cena do bueiro (0 a 1): espera em `gate` até o jogador chegar na
	                              saída (arrivedAt = quantos segundos depois do começo; nil = ainda não)
	  • Sewer(alpha, cfg)       - ("dive" | "tunnel" | "out", quanto daquela parte já passou, quanto a tela está escura)
	  • Dive(u, cfg)            - a câmera do mergulho, contada do buraco: (quanto atrás, que altura, que altura ela mira). Olha o boneco
	                              pular de trás e de cima e só depois entra atrás dele: não pode atravessar o corpo
	  • Ring(u, i, count)       - o tamanho (0 a 1) do anel i do túnel: nasce pequeno no fundo e cresce até passar pela câmera
	  • Pull(alpha)             - a câmera do "ESCAPOU!": vai longe depressa e volta ao lugar no fim, sem pulo (0 a 1)
	  • Numbers(names)          - os nomes dos quadros que são números, em ordem
	  • Pick(numbers, u)        - (quadro antes, quadro depois, mistura) na parte u (0 a 1) do caminho; quadro pulado não faz falta
	  • PathTime(numbers)       - quanto dura o caminho (s), a 60 quadros por segundo, entre MIN e MAX
]]

local CutRules = {}

local FPS = 60 -- o Moon Animator grava a 60 quadros por segundo
local MIN_TIME, MAX_TIME = 0.5, 4 -- uma cena não pode segurar o jogador mais do que isto (s)

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

function CutRules.Clock(elapsed: number, seconds: number, arrivedAt: number?, gate: number): number
	local alpha = elapsed / seconds
	if not arrivedAt then
		return math.min(alpha, gate)
	elseif arrivedAt > gate * seconds then
		alpha = gate + (elapsed - arrivedAt) / seconds
	end
	return math.clamp(alpha, 0, 1)
end

function CutRules.Sewer(alpha: number, cfg: { Dive: number, Gate: number }): (string, number, number)
	if alpha < cfg.Dive then
		local u = math.clamp(alpha / cfg.Dive, 0, 1)
		return "dive", u, smooth((u - 0.5) / 0.45)
	elseif alpha < cfg.Gate then
		return "tunnel", (alpha - cfg.Dive) / (cfg.Gate - cfg.Dive), 1
	end
	local u = math.clamp((alpha - cfg.Gate) / (1 - cfg.Gate), 0, 1)
	return "out", u, 1 - smooth(u / 0.6)
end

function CutRules.Dive(u: number, cfg: { Back: number, Eye: number, Aim: number, Plunge: number }): (number, number, number)
	local left = 1 - smooth((u - cfg.Plunge) / (1 - cfg.Plunge))
	return cfg.Back * left, 1 + (cfg.Eye - 1) * left, cfg.Aim * left
end

function CutRules.Ring(u: number, i: number, count: number): number
	local k = (u * 1.6 + i / count) % 1
	return k * k
end

function CutRules.Pull(alpha: number): number
	return if alpha < 0.4 then smooth(alpha / 0.4) else 1 - smooth((alpha - 0.6) / 0.4)
end

function CutRules.Numbers(names: { string }): { number }
	local list: { number } = {}
	for _, name in names do
		local n = tonumber(name)
		if n and n == n and math.abs(n) < 1e6 then
			table.insert(list, n)
		end
	end
	table.sort(list)
	return list
end

function CutRules.Pick(numbers: { number }, u: number): (number, number, number)
	local first, last = numbers[1], numbers[#numbers]
	local at = first + (last - first) * math.clamp(u, 0, 1)
	for i = 2, #numbers do
		if at <= numbers[i] then
			local a, b = numbers[i - 1], numbers[i]
			return a, b, if b > a then (at - a) / (b - a) else 1
		end
	end
	return last, last, 0
end

function CutRules.PathTime(numbers: { number }): number
	return math.clamp((numbers[#numbers] - numbers[1]) / FPS, MIN_TIME, MAX_TIME)
end

return CutRules
