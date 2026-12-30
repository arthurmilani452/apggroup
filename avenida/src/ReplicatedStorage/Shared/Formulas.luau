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

-- custo do próximo nível da base ("Level") ou do fôlego; nil no último que está aberto. base = o nível da base de quem compra: o preço do fôlego a acompanha
function Formulas.UpgradeCost(kind: string, nextLevel: number, base: number?): number?
	if kind == "Level" then -- o nível da base (LevelBook): sobe casa, prédio, muro, máquina e esteira de uma vez
		local up, price = LevelRules.Next(nextLevel - 1)
		return if up == nextLevel then price else nil
	end
	local u = (Config.Upgrades :: any)[kind]
	if u == nil or nextLevel < 1 or nextLevel > u.Max then
		return nil
	end
	return LevelRules.Price(round(u.CostBase * u.CostGrowth ^ (nextLevel - 1)), base or 1)
end

-- velocidade de andar pelo nível da esteira (parte D: a esteira substitui a melhoria Velocidade)
function Formulas.WalkSpeed(treadmillLevel: number): number
	return TreadmillRules.Speed(treadmillLevel)
end

-- a vida de quem comprou tantos treinos e tem a base neste nível (sem dizer: 1)
function Formulas.MaxStamina(staminaLevel: number, baseLevel: number?): number
	local u = Config.Upgrades.Stamina
	return u.Base + u.Per * staminaLevel + u.Level * math.max(0, (baseLevel or 1) - 1)
end

-- quanto tira o golpe de quem não é gente em quem tem esta vida: até a dos treinos, o de sempre; daí em diante, acompanha uma parte dela
function Formulas.Blow(amount: number, maxStamina: number): number
	local u = Config.Upgrades.Stamina
	local old = u.Base + u.Per * u.Max
	return amount * (1 + u.Follow * math.max(0, maxStamina / old - 1))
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

-- até que degrau de arma está à venda: o do minério mais alto que o jogo já abriu, nunca menos que os três de sempre. O servidor e as telas perguntam aqui
function Formulas.TopStar(): number
	local _, ore = LevelRules.Ore(LevelBook.Open)
	return math.max(Config.Stars.Old, ore)
end

-- o minério do degrau (Id, From, Tone) e quantos degraus existem
function Formulas.StarOre(star: number): LevelRules.Ore
	return (LevelBook.Ores :: any)[math.clamp(math.floor(star), 1, #LevelBook.Ores)]
end

function Formulas.Stars(): number
	return #LevelBook.Ores
end

-- custo (dinheiro, peças) de chegar à estrela toStar
function Formulas.StarCost(weaponId: string, toStar: number): (number, number)
	local w, S = Config.Weapons[weaponId], Config.Stars
	local steps = toStar - 1
	local price = if (w.Worth or w.Price) > 0 then (w.Worth or w.Price) else S.PunchPrice
	local money = round(price * S.MoneyPct * steps)
	if toStar > S.Old then
		local minutes = S.Minutes[1] + (S.Minutes[2] - S.Minutes[1]) * (w.Index - 1) / 9
		local machine = Formulas.FarmIncome(Formulas.StarOre(toStar).From) * 60 * minutes
		local unit = 10 ^ (math.floor(math.log10(machine)) - 1) -- dois algarismos: $1,7M, e não $1.656.000
		money = math.max(money, round(machine / unit) * unit)
	end
	return money, S.PartsPerStar * steps * w.Index
end

-- quantas vezes a força da primeira
function Formulas.StarForce(star: number): number
	local S = Config.Stars
	local n = math.clamp(star, 1, #LevelBook.Ores)
	return 1 + S.DamagePerStar * (math.min(n, S.Old) - 1) + S.DamagePerOre * math.max(0, n - S.Old)
end

-- que parte da espera da arma sobra no degrau: 1 até o Ferro, e WaitPerOre a menos em cada minério depois dele
function Formulas.StarWait(star: number): number
	local S = Config.Stars
	return 1 - S.WaitPerOre * math.max(0, math.clamp(star, 1, #LevelBook.Ores) - S.Old)
end

-- a espera entre um golpe e o seguinte (s): o servidor, a mira, a barra das armas, o gesto do golpe e a loja perguntam aqui
function Formulas.WeaponWait(weaponId: string, star: number): number
	return Config.Weapons[weaponId].Cooldown * Formulas.StarWait(star)
end

-- quanto demora para encher o pente (só a Pistola tem): encurta igual, senão o ritmo dela mudaria menos que o das outras
function Formulas.WeaponReload(weaponId: string, star: number): number
	return (Config.Weapons[weaponId].Reload or 0) * Formulas.StarWait(star)
end

function Formulas.WeaponDamage(weaponId: string, star: number): number
	return Config.Weapons[weaponId].Damage * Formulas.StarForce(star)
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
