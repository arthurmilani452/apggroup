--!strict
--[[
	CrowdRules (ModuleScript em ReplicatedStorage.Shared): as contas do povo reagindo ao alarme (StarterPlayerScripts/Crowd). Lógica pura (sem
	Roblox), testada no Lune.
	  CrowdRules.Spots(counter, register, away, feet, C)  onde o atendente pode aparecer, do melhor para o pior, no espaço do balcão: a lista de
	      { x, z, yaw, lift }. counter = { x, y, z } (o tamanho do balcão), register = { x, z, w, d } (o caixa, contado do meio do balcão, e o tamanho
	      dele), away = { x, z } (para longe da porta da rua), feet = a altura do chão da loja, contada do meio do balcão, C = Config.Crowd.Clerk.
	      lift = quanto ele sobe do chão (o balcão alto pede engradado)
	  CrowdRules.Crates(lift, H)    quantos engradados cabem em lift studs, e a altura de cada um
	  CrowdRules.Up(t, C)           0 (abaixado atrás do balcão) a 1 (de pé), com um passinho a mais na subida
	  CrowdRules.Jump(t, D)         a altura do pulo do cachorro latindo
	  CrowdRules.Phrase(n, roll, last)  qual das n falas (nunca a mesma duas vezes seguidas); roll de 0 a 1
]]

local CrowdRules = {}

export type Spot = { x: number, z: number, yaw: number, lift: number }

function CrowdRules.Spots(counter: { number }, register: { number }, away: { number }, feet: number, C: any): { Spot }
	local alongX = math.abs(away[1]) > math.abs(away[2])
	local sign = if alongX then (if away[1] < 0 then -1 else 1) else (if away[2] < 0 then -1 else 1)
	local halfDeep, halfWide = (if alongX then counter[1] else counter[3]) / 2, (if alongX then counter[3] else counter[1]) / 2
	local mid, halfReg = if alongX then register[2] else register[1], (if alongX then register[4] else register[3]) / 2
	local deep = sign * (halfDeep + C.Gap)
	local lift = math.max(0, counter[2] / 2 - feet - C.Show)
	local limit = halfWide - C.Edge
	local yaw = if alongX then math.atan2(sign, 0) else math.atan2(0, sign)
	local out: { Spot } = {}
	for _, step in { 0, 2.6, 5.2 } do
		for _, side in { 1, -1 } do
			local wide = mid + side * (halfReg + C.Beside + step)
			if math.abs(wide) <= limit then
				table.insert(out, { x = if alongX then deep else wide, z = if alongX then wide else deep, yaw = yaw, lift = lift })
			end
		end
	end
	return out
end

function CrowdRules.Crates(lift: number, H: number): (number, number)
	if lift < 0.3 then
		return 0, 0
	end
	local n = math.max(1, math.floor(lift / H + 0.5))
	return n, lift / n
end

function CrowdRules.Up(t: number, C: any): number
	if t <= 0 or t >= C.Time then
		return 0
	elseif t < C.Rise then
		local u = 1 - t / C.Rise
		return 1 - u * u * u + C.Over * math.sin(math.pi * (1 - u)) * (1 - u)
	elseif t > C.Time - C.Drop then
		local u = (C.Time - t) / C.Drop
		return u * u
	end
	return 1
end

function CrowdRules.Jump(t: number, D: any): number
	if t <= 0 or t >= D.Time then
		return 0
	end
	return D.Jump * math.abs(math.sin(math.pi * D.Rate * t)) * math.min(1, (D.Time - t) * 2)
end

function CrowdRules.Phrase(n: number, roll: number, last: number?): number
	local pick = math.clamp(1 + math.floor(roll * n), 1, n)
	if pick == last and n > 1 then
		pick = pick % n + 1
	end
	return pick
end

return CrowdRules
