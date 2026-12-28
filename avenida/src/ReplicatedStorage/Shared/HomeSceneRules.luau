--[[
	HomeSceneRules (ModuleScript em ReplicatedStorage > Shared): as contas da cena de ENTRAR e SAIR de casa (Config.Home.Scene) e do salão na tela
	(Config.Home.Worlds). Puro: sem serviços do Roblox. Quem desenha é o StarterPlayerScripts/HomeScene (a porta, a câmera e a passagem) e o
	HomeInside (o salão); o estudo de composição usa as mesmas contas (tools/preview/casa.luau).
	Tempos em partes do tempo de andar (o `time` que o servidor manda): 0 = o pedido aceito, 1 = o teleporte. Quadro da porta: a origem no chão, no
	meio da porta da rua; +Z para a rua; +X à direita de quem olha da rua. Quadro do salão: o do HomeLayout.
	  Rules.Span(faixa, u)              quanto da faixa { começa, acaba } já passou (0 a 1)
	  Rules.Lock(def, u, k, n)          a trava k de n: 0 = trancada, 1 = recolhida (com o tranco para a frente)
	  Rules.Door(def, u)                a porta: 0 = fechada, 1 = escancarada (passa do ponto e volta); a do ladrão range aos trancos
	  Rules.Walk(def, u, x, z)          onde o corpo deve estar, saindo de (x, z): encosta na porta, espera e passa
	  Rules.Eye(def, u)                 a câmera de fora: x, y, z, alvo x, y, z, lente, tombo
	  Rules.Plate(p, porta, w, h)       a passagem se fechando: x, y do meio, largura, altura e opacidade da porta de luz
	  Rules.Ring(t, i, n, def)          o corredor de portas dentro dela: o tamanho da porta i de n (1 = o da passagem) e o quanto já veio (0 a 1)
	  Rules.Hole(p, w, h)               a passagem se abrindo: x, y do meio, largura e altura do buraco em forma de porta
	  Rules.Torch(p, w, h)              a do ladrão: x, y e raio do círculo da lanterna
	  Rules.Fly(def, t)                 o voo da primeira visita no quadro do salão: x, y, z, alvo x, y, z, lente
	  Rules.Behind(x, z, back, tilt)    a câmera de sempre, atrás de quem acabou de entrar (olhando para -Z)
	  Rules.Free(casa, telhado, cabeca, camera, def)   na rua: até onde a câmera pode ir da cabeça sem entrar na casa (studs). casa = HouseLayout.Shell;
	                                    telhado = o quanto ele sobe das paredes; os pontos { x, y, z } no quadro da porta; def = Config.Home.Scene.Eye
	  Rules.Follow(antes, livre, inteira, dt, def)     a distância da câmera neste quadro e a que se guarda para o outro (nil: já é a de sempre): chega
	                                    perto na hora e se afasta aos poucos
	  Rules.Pile(vault, cap, steps)     o tamanho das pilhas de dinheiro: 0 a #steps
	  Rules.Heroes(lista, n)            os troféus na ordem dos pedestais: o que mais vale no do meio
	  Rules.Hop(t, def)                 o pulinho da pilha: quanto sobe e o amassado (escala em Y)
	  Rules.Dusk(r, g, b, ceu, def)     a cor (0 a 1) do céu pintado, ou do neon do cenário, de madrugada: na casa invadida
	  Rules.Place(level, name, raid)    a chave do nome do lugar e o que entra nela
]]

local Rules = {}

local function unit(v: number): number
	return math.clamp(v, 0, 1)
end

local function smooth(t: number): number
	return t * t * (3 - 2 * t)
end

local function mix(a: number, b: number, t: number): number
	return a + (b - a) * t
end

function Rules.Span(range: { number }, u: number): number
	return unit((u - range[1]) / math.max(range[2] - range[1], 1e-3))
end

---------------------------------------------------------------------
-- Do lado de fora
---------------------------------------------------------------------

-- em fila, uma por cima da outra: cada uma leva LockFor da faixa. Um tranco para a frente e recolhe perdendo força
function Rules.Lock(def: any, u: number, k: number, count: number): number
	local range = def.Locks
	if not range then
		return 1 -- quem invade já soltou todas
	end
	local whole = Rules.Span(range, u)
	local own = if count > 1 then def.LockFor else 1
	local t = unit((whole - (1 - own) * (k - 1) / math.max(count - 1, 1)) / own)
	if t <= 0 then
		return 0
	elseif t < 0.2 then
		return -0.05 * math.sin(math.pi * t / 0.2)
	end
	local v = (t - 0.2) / 0.8
	return 1 - (1 - v) ^ 3
end

function Rules.Door(def: any, u: number): number
	local t = Rules.Span(def.Door, u)
	if def.Creak then -- a dobradiça velha: aos trancos, cada um menor que o de antes
		local step = 1 / def.Creak
		local n = math.min(math.floor(t / step), def.Creak - 1)
		local inside = unit((t - n * step) / step)
		return def.Open * (n + smooth(unit(inside * 1.7))) / def.Creak
	end
	-- pesada: demora a sair do lugar, embala, passa um tico do ponto e volta
	local s = if t < 0.72 then (t / 0.72) ^ 2 * (3 - 2 * t / 0.72) else 1
	local over = if t > 0.72 then math.sin(math.pi * (t - 0.72) / 0.28) * 0.07 else 0
	return def.Open * (s + over)
end

function Rules.Walk(def: any, u: number, x: number, z: number): (number, number)
	local step, past = def.Step, def.Past
	local come = smooth(unit(u / math.max(def.Walk[1], 1e-3)))
	if u <= def.Walk[1] then
		return mix(x, step[1], come), mix(z, step[2], come)
	end
	local go = Rules.Span(def.Walk, u)
	return mix(step[1], past[1], go), mix(step[2], past[2], go)
end

---------------------------------------------------------------------
-- A passagem (pixels da tela)
---------------------------------------------------------------------

-- porta = { x, y, largura, altura } da porta na tela, o x e o y do meio. No fim ela cobre a tela com folga
function Rules.Plate(p: number, door: { number }, w: number, h: number): (number, number, number, number, number)
	local k = unit(p) ^ 1.8
	local x, y = mix(door[1], w / 2, k), mix(door[2], h / 2, k)
	local wide, tall = math.max(door[3], 8), math.max(door[4], 12)
	-- cresce na mesma proporção a cada instante, como quem chega perto
	local goalW, goalH = math.max(w * 1.5, h * 1.2), math.max(h * 1.6, w * 0.9)
	return x, y, wide * (goalW / wide) ^ k, tall * (goalH / tall) ^ k, unit(p / 0.3)
end

-- uma porta dentro da outra, vindo do fundo sem parar: o olho lê um corredor, e a espera pelo teleporte nunca fica parada
function Rules.Ring(t: number, i: number, n: number, def: any): (number, number)
	local come = (i / n + t * def.Speed) % 1
	return def.From ^ (1 - come), come
end

-- a última porta do corredor, que é de verdade: cresce na mesma toada das outras
function Rules.Hole(p: number, w: number, h: number): (number, number, number, number)
	local k = unit(p) ^ 0.8
	local tall, goal = h * 0.16, math.max(h * 1.9, w * 1.5)
	local wide, goalW = h * 0.1, math.max(w * 1.5, h * 1.3)
	return w / 2, h / 2, wide * (goalW / wide) ^ k, tall * (goal / tall) ^ k
end

function Rules.Torch(p: number, w: number, h: number): (number, number, number)
	local k = unit(p)
	local sweep = smooth(unit(k / 0.6)) -- varre da esquerda até o cofre e só então abre
	local open = unit((k - 0.55) / 0.45) ^ 2
	return mix(w * 0.22, w * 0.5, sweep), mix(h * 0.62, h * 0.47, sweep), mix(math.min(h * 0.17, w * 0.21), math.sqrt(w * w + h * h) * 0.62, open)
end

---------------------------------------------------------------------
-- Do lado de dentro
---------------------------------------------------------------------

-- uma curva só que passa por todas as chaves (Catmull-Rom com os tempos delas), saindo e chegando devagar
local function curve(keys: { any }, t: number, slot: number, axis: number): number
	local n = #keys
	if t <= keys[1][1] then
		return keys[1][slot][axis]
	elseif t >= keys[n][1] then
		return keys[n][slot][axis]
	end
	local i = 1
	while t > keys[i + 1][1] do
		i += 1
	end
	local a, b = keys[i], keys[i + 1]
	local long = b[1] - a[1]
	local function slope(j: number): number
		local before, after = keys[j - 1], keys[j + 1]
		if not before or not after then
			return 0
		end
		return (after[slot][axis] - before[slot][axis]) / (after[1] - before[1])
	end
	local s = (t - a[1]) / long
	local s2, s3 = s * s, s * s * s
	return (2 * s3 - 3 * s2 + 1) * a[slot][axis] + (s3 - 2 * s2 + s) * long * slope(i) + (3 * s2 - 2 * s3) * b[slot][axis] + (s3 - s2) * long * slope(i + 1)
end

-- keys = { { segundo, { x, y, z }, { alvo }, lente }, ... }; a última pode vir sem lugar: é a câmera de sempre (`last`)
function Rules.Fly(keys: { any }, t: number): (number, number, number, number, number, number, number)
	local n, lens = #keys, keys[1][4]
	for i = 1, n - 1 do
		local a, b = keys[i], keys[i + 1]
		if t >= a[1] then
			lens = mix(a[4], b[4], smooth(unit((t - a[1]) / (b[1] - a[1]))))
		end
	end
	return curve(keys, t, 2, 1), curve(keys, t, 2, 2), curve(keys, t, 2, 3), curve(keys, t, 3, 1), curve(keys, t, 3, 2), curve(keys, t, 3, 3), lens
end

-- a câmera de fora: as mesmas chaves do voo, com o tempo em partes do tempo de andar, e o tombo (graus) na quinta casa
function Rules.Eye(def: any, u: number): (number, number, number, number, number, number, number, number)
	local keys, roll = def.Eye, 0
	for i = 1, #keys - 1 do
		if u >= keys[i][1] then
			roll = mix(keys[i][5] or 0, keys[i + 1][5] or 0, smooth(unit((u - keys[i][1]) / (keys[i + 1][1] - keys[i][1]))))
		end
	end
	local x, y, z, tx, ty, tz, lens = Rules.Fly(keys, u)
	return x, y, z, tx, ty, tz, lens, roll
end

-- olhando para -Z, `tilt` graus para baixo; o foco é a cabeça (o do Roblox: 1,5 acima do meio do boneco, que fica a 3 do chão)
function Rules.Behind(x: number, z: number, back: number, tilt: number): ({ number }, { number })
	local a = math.rad(tilt)
	local head = 4.5
	return { x, head + math.sin(a) * back, z + math.cos(a) * back }, { x, head, z }
end

function Rules.Free(shell: any, rise: number, head: { number }, eye: { number }, def: any): number
	local low, high = { -shell.W / 2, 0, shell.Back }, { shell.W / 2, shell.H + rise, shell.Front }
	local full = math.sqrt((eye[1] - head[1]) ^ 2 + (eye[2] - head[2]) ^ 2 + (eye[3] - head[3]) ^ 2)
	local from, to = 0, 1 -- em que parte do caminho da cabeça à câmera a casa começa e acaba
	for axis = 1, 3 do
		local a, way = head[axis], eye[axis] - head[axis]
		if math.abs(way) < 1e-6 then
			if a <= low[axis] or a >= high[axis] then
				return full
			end
		else
			local u, v = (low[axis] - a) / way, (high[axis] - a) / way
			from, to = math.max(from, math.min(u, v)), math.min(to, math.max(u, v))
		end
	end
	if from >= to or from <= 0 then
		return full -- a casa não está no caminho, ou a pessoa está dentro dela
	end
	return math.min(full, math.max(def.Least, from * full - def.Gap))
end

function Rules.Follow(before: number?, free: number, full: number, dt: number, def: any): (number, number?)
	local now = math.min(free, if before then before + def.Speed * dt else full)
	return now, if now < full - 0.01 then now else nil
end

function Rules.Pile(vault: number, cap: number, steps: { number }): number
	local share = if cap > 0 then vault / cap else 0
	local size = 0
	for i, from in steps do
		if vault > 0 and share >= from then
			size = i
		end
	end
	return size
end

-- a lista vem do que mais vale para o que menos vale; os pedestais são { de trás, do meio, da frente }
function Rules.Heroes(list: { any }): { [number]: any }
	return { [2] = list[1], [1] = list[2], [3] = list[3] }
end

function Rules.Hop(t: number, def: any): (number, number)
	if t >= def.Time or t < 0 then
		return 0, 1
	end
	local k = t / def.Time
	local up = math.sin(math.pi * k) * def.High
	return up, 1 + def.Squash * math.sin(2 * math.pi * k) * (1 - k)
end

-- o céu pintado das casas não é a luz do Roblox que faz (é neon): de madrugada ele escurece aqui, e o sol, que é o mais claro, vira a lua
function Rules.Dusk(r: number, g: number, b: number, sky: boolean, def: any): (number, number, number)
	if not sky then
		return r * def.Glow, g * def.Glow, b * def.Glow
	end
	local k = (0.3 * r + 0.59 * g + 0.11 * b) ^ def.Curve
	local function one(c: number, i: number): number
		return mix(mix(def.Low[i], def.High[i], k) / 255, c * 0.5, def.Keep)
	end
	return one(r, 1), one(g, 2), one(b, 3)
end

function Rules.Place(level: number, owner: string?, raid: boolean): (string, { [string]: any }?)
	if raid then
		return "HOME_OF", { name = owner or "?" }
	end
	return "HOME_NAME_" .. math.clamp(math.floor(level), 1, 4), nil
end

return Rules
