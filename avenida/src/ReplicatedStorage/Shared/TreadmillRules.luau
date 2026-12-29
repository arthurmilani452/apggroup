--[[
	TreadmillRules (ModuleScript em ReplicatedStorage > Shared)
	Regras puras da esteira de velocidade de cada base (parte D; decisões D-1 e D-2 do plano). Sem serviços do Roblox:
	testadas no Lune (tests/treadmill_spec). Todo número vem do Config.Treadmill. O servidor decide; a tela só mostra.
	O save guarda data.Treadmill = { Tier (1 a 5: a esteira comprada), Level (0 a MaxLevel), Bar (barra do próximo nível) }.

	  TreadmillRules.Need(level)          barra para ir de level a level + 1 (o nível n pede NeedBase × NeedGrowth^n, então
	                                      Need(level) = NeedBase × NeedGrowth^(level + 1)); nil no máximo
	  TreadmillRules.Speed(level)         WalkSpeed = Base + Per × level, com o nível entre 0 e MaxLevel
	  TreadmillRules.Shown(speed, base?)  a velocidade que as telas mostram: km/h inteiros (WalkSpeed × Kmh; cada nível dá +2). Toda tela que
	                                      mostra velocidade passa por aqui. base = o nível da base de quem corre (o atributo BaseLevel): do 11 em
	                                      diante o número cresce com ela (LevelRules.Kmh). Sem ele, o número puro: é o da corrida, em que todos
	                                      medem igual. Quem escreve usa o Format.Digits
	  TreadmillRules.Add(state, amount)   soma amount na barra de state ({ Level, Bar }) e sobe quantos níveis couberem;
	                                      devolve quantos subiu. No máximo a barra fica vazia; quantidade ruim não faz nada
	  TreadmillRules.TierPrice(tier)      preço da esteira tier (0 na 1); nil se não existe
	  TreadmillRules.Rate(tier)           quanto a esteira tier multiplica o enchimento (tier ruim: o mais perto que existe)
	  TreadmillRules.TierOf(data)         o tier do save (1 se falta ou está estragado)
	  TreadmillRules.LevelOf(data)        o nível do save (0 se falta ou está estragado)
	  TreadmillRules.Migrate(data)        D-1: quem tinha a melhoria Velocidade (data.Speed = s > 0) ganha 10 × s níveis da
	                                      esteira (nunca mais devagar que antes: 10 × 0,6 = 6, e 1 nível antigo dava 2) e Speed vai a 0. Só com
	                                      Speed > 0: rodar de novo não muda nada. Devolve true se migrou.
	  TreadmillRules.Running(move, onBelt, isOwner)
	                                      a barra enche agora? Só o dono (isOwner == true), em cima da lona (onBelt == true) e
	                                      andando: move (o tamanho do Humanoid.MoveDirection) de pelo menos MinMove (Task 6)
	  TreadmillRules.Fill(tier, seconds)  quanto a barra enche correndo `seconds` na esteira `tier`: seconds × FillPerSecond ×
	                                      Rate(tier); tempo ruim (negativo, NaN, infinito) não enche nada
	  TreadmillRules.Progress(level, bar) a fração da barra do nível de agora (0 a 1) que a tela do painel mostra; 1 no máximo
	  TreadmillRules.Near(x, y, z)        a pessoa está perto da própria esteira? (x, y, z) = o lugar dela no frame da lona. A esteira fica do
	                                      lado de fora do muro, mas do portão até ela o painel da base abre e as compras valem
]]

local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)

local TreadmillRules = {}

local T = Config.Treadmill
local LEVELS_PER_OLD_SPEED = 10 -- D-1: 1 nível da Velocidade antiga (+2) = 10 níveis da esteira (que na época davam +0,2 cada)

local function finite(x: any): boolean
	return type(x) == "number" and x == x and x ~= math.huge and x ~= -math.huge
end

-- nível inteiro entre 0 e MaxLevel (número ruim conta como 0)
local function cleanLevel(level: any): number
	if not finite(level) then
		return 0
	end
	return math.clamp(math.floor(level), 0, T.MaxLevel)
end

function TreadmillRules.Need(level: number): number?
	local l = cleanLevel(level)
	if l >= T.MaxLevel then
		return nil
	end
	return T.NeedBase * T.NeedGrowth ^ (l + 1)
end

function TreadmillRules.Speed(level: number): number
	-- arredonda nos centésimos: 24 + 0,6 × 3 dá 25,8 (e não 25,799999999999997)
	return math.floor((T.Base + T.Per * cleanLevel(level)) * 100 + 0.5) / 100
end

function TreadmillRules.Shown(speed: number, base: number?): number
	if not finite(speed) or speed <= 0 then
		return 0
	end
	return math.floor(LevelRules.Kmh(speed * T.Kmh, base or 1) + 0.5)
end

function TreadmillRules.Add(state: { Level: number, Bar: number }, amount: number): number
	if not finite(amount) or amount <= 0 then
		return 0
	end
	local level = cleanLevel(state.Level)
	local bar = if finite(state.Bar) and state.Bar > 0 then state.Bar else 0
	bar += amount
	local gained = 0
	local need = TreadmillRules.Need(level)
	while need and bar >= need do
		bar -= need
		level += 1
		gained += 1
		need = TreadmillRules.Need(level)
	end
	state.Level = level
	state.Bar = if need == nil then 0 else bar
	return gained
end

function TreadmillRules.TierPrice(tier: number): number?
	local row = T.Tiers[tier]
	return if row then row.Price else nil
end

local function cleanTier(tier: any): number
	if not finite(tier) then
		return 1
	end
	return math.clamp(math.floor(tier), 1, #T.Tiers)
end

function TreadmillRules.Rate(tier: number): number
	return T.Tiers[cleanTier(tier)].Rate
end

function TreadmillRules.TierOf(data: any): number
	local tread = if type(data) == "table" then data.Treadmill else nil
	return cleanTier(if type(tread) == "table" then tread.Tier else nil)
end

function TreadmillRules.LevelOf(data: any): number
	local tread = if type(data) == "table" then data.Treadmill else nil
	return cleanLevel(if type(tread) == "table" then tread.Level else nil)
end

function TreadmillRules.Running(move: number, onBelt: boolean, isOwner: boolean): boolean
	return isOwner == true and onBelt == true and finite(move) and move >= T.MinMove
end

function TreadmillRules.Near(x: number, y: number, z: number): boolean
	local N = Config.PlotLook.Treadmill.Near
	return finite(x) and finite(y) and finite(z) and x * x + z * z <= N.Radius * N.Radius and y >= -N.Down and y <= N.Up
end

function TreadmillRules.Fill(tier: number, seconds: number): number
	if not finite(seconds) or seconds <= 0 then
		return 0
	end
	return seconds * T.FillPerSecond * TreadmillRules.Rate(tier)
end

function TreadmillRules.Progress(level: number, bar: number): number
	local need = TreadmillRules.Need(level)
	if need == nil then
		return 1
	end
	if not finite(bar) or bar <= 0 then
		return 0
	end
	return math.min(1, bar / need)
end

function TreadmillRules.Migrate(data: any): boolean
	local speed = data.Speed
	if not finite(speed) or speed <= 0 then
		return false
	end
	local tread = data.Treadmill
	if type(tread) ~= "table" then
		tread = { Tier = 1, Level = 0, Bar = 0 }
		data.Treadmill = tread
	end
	-- soma (e não troca): se um servidor antigo vendeu Velocidade depois da migração, ninguém perde a compra
	tread.Level = math.min(T.MaxLevel, TreadmillRules.LevelOf(data) + math.floor(LEVELS_PER_OLD_SPEED * speed + 0.5))
	data.Speed = 0
	return true
end

return TreadmillRules
