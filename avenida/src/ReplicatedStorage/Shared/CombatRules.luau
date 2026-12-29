-- Regras do combate (GDD 10). Puro: sem serviços do Roblox.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)

local CombatRules = {}

-- a, v = { Id, Knocked, ProtectedUntil, InPlaza, Carrying, Training, Chased }
-- Training: correndo na PRÓPRIA esteira (Treadmill.Training), que fica do lado de fora do muro. Quem treina não bate, e ninguém bate em
-- quem treina, menos em quem está com o malote nas costas ou foi visto roubando (Chased): a esteira não é esconderijo.
function CombatRules.CanHit(a, v, now: number): boolean
	if a.Id == v.Id or a.Knocked or a.Carrying or a.Training then
		return false
	end
	if v.Training and not v.Carrying and not v.Chased then
		return false
	end
	if v.Knocked or now < (v.ProtectedUntil or 0) then
		return false
	end
	if v.InPlaza and not v.Carrying then
		return false
	end
	return true
end

-- está na praça? O círculo dela e a vaga do Ferro-Velho, que fica encostada do lado de fora: quem compra no balcão também está protegido
function CombatRules.InPlaza(x: number, z: number): boolean
	if math.sqrt(x * x + z * z) <= Config.Map.PlazaRadius then
		return true
	end
	for _, slab in Config.Map.ShopBay do
		local turn, dx, dz = math.rad(slab.Yaw), x - slab.X, z - slab.Z
		local c, s = math.cos(turn), math.sin(turn)
		if math.abs(dx * c - dz * s) <= slab.W / 2 and math.abs(dx * s + dz * c) <= slab.D / 2 then
			return true
		end
	end
	return false
end

-- targetKind: "player" | "guard" | "gate"
function CombatRules.Damage(weaponId: string, star: number, victimIsOwnerAtHome: boolean, targetKind: string): number
	local dmg = Formulas.WeaponDamage(weaponId, star)
	if targetKind == "gate" then
		return dmg * (Config.Weapons[weaponId].GateMult or 1)
	elseif targetKind == "player" and victimIsOwnerAtHome then
		return dmg * Config.Combat.OwnerHomeMult
	end
	return dmg
end

-- Linha de visão do combate (Combat.castSolid): a peça que o raio acertou deixa o golpe/tiro passar?
-- p = { IsPart, Gate (tem atributo GatePlot), Transparency, CanCollide, Character (dentro de personagem/segurança),
--       Hitbox (a peça se chama Hitbox) }
-- - portão (GatePlot), personagem e segurança: sempre obstáculo (o portão é alvo, mesmo invisível);
-- - Hitbox que colide: obstáculo, mesmo invisível. É a colisão de cada modelo 3D do mapa (carro, casa, prédio, árvore, marco,
--   barco) e dos móveis grandes da casa das bases: as peças do modelo que se vê não entram em consulta, então quem segura o
--   golpe e o tiro é a Hitbox, como o bloco visível de antes da troca (quem se esconde atrás de um carro fica coberto);
-- - peça invisível (Transparency >= Config.Combat.SeeThrough) ou sem colisão: passa. Isso inclui, DE PROPÓSITO, as
--   caixas de colisão invisíveis da cerca de madeira (1) e do alambrado (2) do PlotBuilder (não se chamam Hitbox): dá para
--   atirar pelos vãos das ripas e da tela, como se vê; o muro de tijolo (3) é visível e segura (é o upgrade de cobertura).
--   O plotbuilder_spec e o combat_spec prendem esse acordo;
-- - o resto (paredes, muro, a casca das lojas em Config.Combat.WallModelAlpha): obstáculo.
function CombatRules.SeeThrough(p: { IsPart: boolean, Gate: boolean, Transparency: number, CanCollide: boolean, Character: boolean, Hitbox: boolean? }): boolean
	if not p.IsPart or p.Gate or p.Character then
		return false
	end
	if p.Hitbox and p.CanCollide then
		return false
	end
	return p.Transparency >= Config.Combat.SeeThrough or not p.CanCollide
end

function CombatRules.InCone(origin, look, target, range: number, coneDeg: number): boolean
	local dx, dy, dz = target.X - origin.X, target.Y - origin.Y, target.Z - origin.Z
	local dist = math.sqrt(dx * dx + dy * dy + dz * dz)
	if dist > range then
		return false
	end
	if dist == 0 then
		return true
	end
	local ll = math.sqrt(look.X * look.X + look.Y * look.Y + look.Z * look.Z)
	if ll == 0 then
		return false
	end
	local cos = (dx * look.X + dy * look.Y + dz * look.Z) / (dist * ll)
	return cos >= math.cos(math.rad(coneDeg / 2))
end

return CombatRules
