-- Regras do combate (GDD 10). Puro: sem serviços do Roblox.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)

local CombatRules = {}

-- a, v = { Id, Knocked, ProtectedUntil, InPlaza, Carrying, Training, Chased, Learning }
-- Training: correndo na PRÓPRIA esteira (Treadmill.Training), que fica do lado de fora do muro. Quem treina não bate, e ninguém bate em
-- quem treina, menos em quem está com o malote nas costas ou foi visto roubando (Chased): a esteira não é esconderijo.
-- Learning: a primeira entrega de quem é novo (CombatRules.Learning). Com o malote nas costas ele não pode revidar: ninguém bate nele, e ele não bate em ninguém.
function CombatRules.CanHit(a, v, now: number): boolean
	if a.Id == v.Id or a.Knocked or a.Carrying or a.Training or a.Learning or v.Learning then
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

-- ainda está na primeira volta da lição, da loja até a primeira entrega? step = o atributo Tutorial (nil = ninguém disse: não). Quem leva o que é de outra
-- pessoa (o cofre, um andar ou um tesouro dela) não está aprendendo: leva pancada como todo ladrão
function CombatRules.Learning(step: any, bagKind: string?): boolean
	return type(step) == "number" and step <= Config.Start.Steps and bagKind ~= "invasion" and bagKind ~= "treasure"
end

-- a arma já pode bater? times = quando cada uma bateu pela última vez (segundos, por arma). A mesma espera o Cooldown dela; outra, o Config.Combat.SwapWait
-- desde o último golpe: a mão é uma só, e trocar de arma não deixa derrubar mais rápido que a melhor delas. part = a parte da espera que vale (a folga da rede);
-- star = o degrau da arma (sem ele, o primeiro)
function CombatRules.Ready(times: { [string]: number }, weaponId: string, now: number, part: number?, star: number?): boolean
	for id, at in times do
		local wait = if id == weaponId then Formulas.WeaponWait(id, star or 1) else Config.Combat.SwapWait
		if now - at < wait * (part or 1) then
			return false
		end
	end
	return true
end

-- o degrau da arma que está na mão deste boneco: o da ferramenta, ou o do punho (o atributo Fist)
function CombatRules.Star(character: any, weaponId: string): number
	local tool = character:FindFirstChildOfClass("Tool")
	local star = if tool and tool:GetAttribute("WeaponId") == weaponId then tool:GetAttribute("Star") elseif weaponId == "Soco" then character:GetAttribute("Fist") else nil
	return tonumber(star) or 1
end

-- quando o golpe entra no policial, no segurança ou no cachorro: a mão mais ligeira dos degraus de minério é para a briga com gente, e neles vale o ritmo de antes (a espera
-- inteira da arma), para ninguém ficar mais fácil nem mais difícil. last = o golpe de antes desta pessoa no mesmo corpo. Até o Ferro, é na hora
export type Beat = { Weapon: string, At: number }
function CombatRules.Land(last: Beat?, weaponId: string, star: number, now: number): number
	if star <= Config.Stars.Old or not last or last.Weapon ~= weaponId then
		return now
	end
	return math.max(now, last.At + Config.Weapons[weaponId].Cooldown)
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

-- targetKind: "player" | "guard" | "gate" | "truck" (o carro-forte e o DELEGADO ROBÔ). O portão tem a conta dele (Gate), e nele e nos chefões a estrela só conta até a 3:
-- os degraus de minério são para a briga de rua, e não deixam nada disso mais fácil
function CombatRules.Damage(weaponId: string, star: number, victimIsOwnerAtHome: boolean, targetKind: string): number
	if targetKind == "gate" or targetKind == "truck" then
		local def = Config.Weapons[weaponId]
		local force = Formulas.StarForce(math.min(star, Config.Stars.Old))
		return if targetKind == "gate" then def.Gate * force * Formulas.StarWait(star) else def.Damage * force -- (quem bate mais vezes por segundo no portão tira menos de cada vez; nos chefões quem desconta é o Strike deles)
	end
	local dmg = Formulas.WeaponDamage(weaponId, star)
	if targetKind == "player" and victimIsOwnerAtHome then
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

-- a peça é de uma pessoa ou de um segurança?
function CombatRules.Body(part: any): boolean
	local model = part:FindFirstAncestorOfClass("Model")
	while model do
		if model:FindFirstChildOfClass("Humanoid") or model:GetAttribute("IsGuard") == true then
			return true
		end
		model = model:FindFirstAncestorOfClass("Model")
	end
	return false
end

-- o SeeThrough de uma peça do mundo: o tiro do servidor (Combat.castSolid) e a mira da tela (AttackInput) perguntam a mesma coisa
function CombatRules.Passes(part: any): boolean
	if not part:IsA("BasePart") then
		return false
	end
	return CombatRules.SeeThrough({
		IsPart = true,
		Gate = part:GetAttribute("GatePlot") ~= nil or part:GetAttribute("ArmoredTruck") == true or part:GetAttribute("Robo") == true, -- invisíveis, e sempre alvo
		Transparency = part.Transparency,
		CanCollide = part.CanCollide,
		Character = CombatRules.Body(part),
		Hitbox = part.Name == "Hitbox",
	})
end

-- A Lança-Rede: preso por def.Root s, e depois livre por def.Free s (nenhuma rede pega de novo). last = o que o último Net devolveu para este corpo.
-- nil = desta vez ela não prende (só dá a pancadinha)
export type Net = { Until: number, Free: number }
function CombatRules.Net(last: Net?, def: any, now: number): Net?
	if not def.Root or (last and now < last.Free) then
		return nil
	end
	return { Until = now + def.Root, Free = now + def.Root + def.Free }
end

-- o leque da Escopeta de Espuma, visto de cima: o alvo está a até `range` e dentro de `degrees` para onde se mirou? Colado no corpo pega de qualquer lado da frente
function CombatRules.InFan(origin, look, target, range: number, degrees: number): boolean
	local dx, dz = target.X - origin.X, target.Z - origin.Z
	local dist = math.sqrt(dx * dx + dz * dz)
	if dist > range or math.abs(target.Y - origin.Y) > 8 then
		return false
	end
	local ll = math.sqrt(look.X * look.X + look.Z * look.Z)
	if ll == 0 or dist == 0 then
		return dist == 0
	end
	local cos = (dx * look.X + dz * look.Z) / (dist * ll)
	return cos >= math.cos(math.rad(if dist < 5 then math.max(degrees, 100) / 2 else degrees / 2))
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
