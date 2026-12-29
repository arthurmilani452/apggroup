--[[
	Formulas (ModuleScript em ReplicatedStorage > Shared)
	Regras numéricas puras (sem serviços do Roblox). Todo número vem do Config.
	Dinheiro é arredondado com math.floor(x + 0.5).
]]

local Config = require(script.Parent.Config)
local LevelBook = require(script.Parent.LevelBook)
local LevelRules = require(script.Parent.LevelRules)
local TreadmillRules = require(script.Parent.TreadmillRules)

local Formulas = {}

local BY_LEVEL = { House = true, Fence = true, Farm = true, Treadmill = true }

local function round(x: number): number
	return math.floor(x + 0.5)
end

-- renda por segundo do nível N
function Formulas.FarmIncome(level: number): number
	local income = Config.Farm.Income
	return income[math.clamp(level, 1, #income)]
end

-- custo para chegar ao nível N (0 no nível 1)
function Formulas.FarmCost(level: number): number
	local costs = Config.Farm.Costs
	return costs[math.clamp(level, 1, #costs)]
end

function Formulas.VaultCap(houseLevel: number, farmLevel: number): number
	local house = Config.House[houseLevel] or Config.House[1]
	return round(house.Minutes * 60 * Formulas.FarmIncome(farmLevel))
end

-- custo do próximo nível; nil se passa do máximo do teste (ou nível desligado)
function Formulas.UpgradeCost(kind: string, nextLevel: number): number?
	if kind == "Level" then -- o nível da base (LevelBook): sobe casa, prédio, muro, máquina e esteira de uma vez
		local up, price = LevelRules.Next(nextLevel - 1)
		return if up == nextLevel then price else nil
	elseif LevelBook.On and BY_LEVEL[kind] then
		return nil -- estes não se compram mais um por um
	elseif kind == "House" or kind == "Fence" then
		local row = (Config :: any)[kind][nextLevel]
		if row == nil or not row.Enabled or (kind == "Fence" and nextLevel < 1) then
			return nil
		end
		return row.Cost
	elseif kind == "Farm" then
		if nextLevel < 2 or nextLevel > Config.Farm.MaxLevel then
			return nil
		end
		return Formulas.FarmCost(nextLevel)
	elseif kind == "Treadmill" then
		-- o "nível" da esteira no painel é o tier (1 a 5); a 1 vem com a base
		if nextLevel < 2 then
			return nil
		end
		return TreadmillRules.TierPrice(nextLevel)
	end
	local u = (Config.Upgrades :: any)[kind]
	if u == nil or nextLevel < 1 or nextLevel > u.Max then
		return nil
	end
	return round(u.CostBase * u.CostGrowth ^ (nextLevel - 1))
end

-- velocidade de andar pelo nível da esteira (parte D: a esteira substitui a melhoria Velocidade)
function Formulas.WalkSpeed(treadmillLevel: number): number
	return TreadmillRules.Speed(treadmillLevel)
end

function Formulas.MaxStamina(staminaLevel: number): number
	local u = Config.Upgrades.Stamina
	return u.Base + u.Per * staminaLevel
end

-- soma dos melhores pistões que cabem nas vagas
function Formulas.Security(pistons: { [string]: number }, slots: number): number
	local list = {}
	for id, count in pistons do
		local def = Config.Pistons[id]
		if def and type(count) == "number" and count > 0 then
			-- só as vagas contam: um número enorme (save estragado) não vira um laço gigante
			for _ = 1, math.min(math.floor(count), slots) do
				table.insert(list, def.Points)
			end
		end
	end
	table.sort(list, function(a, b)
		return a > b
	end)
	local total = 0
	for i = 1, math.min(slots, #list) do
		total += list[i]
	end
	return total
end

-- custo (dinheiro, peças) de chegar à estrela toStar
function Formulas.StarCost(weaponId: string, toStar: number): (number, number)
	local w = Config.Weapons[weaponId]
	local steps = toStar - 1
	local price = if w.Price > 0 then w.Price else Config.Stars.PunchPrice
	return round(price * Config.Stars.MoneyPct * steps), Config.Stars.PartsPerStar * steps * w.Index
end

function Formulas.WeaponDamage(weaponId: string, star: number): number
	local w = Config.Weapons[weaponId]
	return w.Damage * (1 + Config.Stars.DamagePerStar * (star - 1))
end

function Formulas.StealAmount(vault: number): number
	if vault < Config.Invasion.MinVault then
		return 0
	end
	return round(vault * Config.Invasion.StealCut)
end

-- cofre ao voltar: relógio estranho nunca tira dinheiro nem passa do tamanho
function Formulas.OfflineVault(vault: number, income: number, cap: number, lastSeen: number, now: number): number
	if lastSeen <= 0 or now <= lastSeen then
		return vault
	end
	return math.max(vault, math.min(cap, vault + income * (now - lastSeen)))
end

-- Trampolim: a velocidade para cima que sobe `height` studs com a gravidade `gravity` (v = raiz(2 g h)); 0 se não der
function Formulas.BounceSpeed(height: number, gravity: number): number
	if height ~= height or gravity ~= gravity or height <= 0 or gravity <= 0 then
		return 0
	end
	return math.sqrt(2 * gravity * height)
end

-- a altura do pulo do trampolim: com malote só o pulinho
function Formulas.BounceHeight(carrying: boolean): number
	local t = Config.Trampoline
	return if carrying then t.CarryHeight else t.Height
end

-- O pulo do trampolim vai do servidor à tela de quem pulou (Remotes.Event "Launch", o remoto confiável): o cliente é dono do
-- corpo dele e é ele quem põe a velocidade, como no Knockback do Combat. LaunchData monta a mensagem; LaunchSpeed a lê na
-- tela e confere: um número de verdade, acima de 0 e no máximo a velocidade do pulo mais alto nessa gravidade (nil se não vale)
function Formulas.LaunchData(speed: number): { speed: number }
	return { speed = speed }
end

function Formulas.LaunchSpeed(data: any, gravity: number): number?
	if type(data) ~= "table" then
		return nil
	end
	local speed = data.speed
	if type(speed) ~= "number" or speed ~= speed or speed <= 0 then
		return nil
	end
	local t = Config.Trampoline
	local top = Formulas.BounceSpeed(math.max(t.Height, t.CarryHeight), gravity)
	if speed > top * (1 + 1e-6) then
		return nil
	end
	return speed
end

-- quanto a lona está afundada (studs) t segundos depois do pulo: desce Dip até DownTime e volta com mola (passa um pouco
-- do ponto: valor negativo = a lona sobe acima de parada) até DipTime
function Formulas.PadDip(t: number): number
	local c = Config.Trampoline
	if t ~= t or t <= 0 or t >= c.DipTime then
		return 0
	end
	if t < c.DownTime then
		return c.Dip * math.sin(t / c.DownTime * math.pi / 2)
	end
	local u = (t - c.DownTime) / (c.DipTime - c.DownTime)
	return c.Dip * (1 - u) ^ 2 * math.cos(u * 2.5 * math.pi)
end

return Formulas
