--[[
	ScaffoldRules (ModuleScript em ReplicatedStorage > Shared): as contas do PRÓXIMO ANDAR À VISTA, sem Roblox (o Lune testa). No alto da base há sempre a obra do próximo
	nível: um andaime que se enche de tijolos conforme a carteira chega perto do preço. O servidor só publica a etapa, de 0 a Steps, no atributo NextFloor do terreno
	(Game/Plots.SetSignAttributes, a cada segundo, junto do Flow e do BaseLevel): nada do dinheiro de ninguém. Quem desenha é a tela (StarterPlayerScripts/ScaffoldFX).
	  ScaffoldRules.Stage(save) -> number?       a etapa: uma fileira por sexto do preço; a última só com o dinheiro todo. nil = não há próximo nível
	  ScaffoldRules.Place(nível) -> Place?       onde fica a obra, no quadro do terreno (a âncora Anchors; +Z = a praça): o meio e o alto do que já está de pé, quanto ela
	                                             encolhe, e quantos lances de andaime vão embaixo (o barraco, que ainda não tem onde apoiar)
	  ScaffoldRules.Tones(nível) -> Tones?       as cores: o minério do próximo nível, a fita e os canos
	  ScaffoldRules.Crown(nível) -> number       quanto a coroa da avenida (CrownFX.Seat) sobe em cima da obra: do meio da praça, a parede pronta não tapa o pé dela
	  ScaffoldRules.Row(i) -> (altura, virada?)  a fileira i, de baixo para cima, no quadro da obra
	  ScaffoldRules.Drop(t) -> number            a fileira nova chegando: quanto ela está acima do lugar aos t segundos (cai, dá um pulinho e assenta)
	  ScaffoldRules.Pop(t) -> number             o tamanho de quem aparece (o laço, a obra nova): passa um pouco do certo e volta
	  ScaffoldRules.Far(leve?) -> number         de que distância da câmera para a frente ela não aparece
]]

local Book = require(script.Parent.LevelBook)
local LevelRules = require(script.Parent.LevelRules)

local ScaffoldRules = {
	Steps = 6, -- as etapas: as fileiras de tijolo. Com a última vem a fita de inauguração
	High = 1.8, -- a altura de uma fileira
	-- a mesma obra de perto, só para o dono: o palete de tijolos do lado da porta. O giro (graus), o tamanho, a altura de uma camada, e quanto da queda da fileira ela cai
	Pallet = { X = 13.4, Z = -1.5, Yaw = -14, Scale = 0.9, Layer = 0.62, Lift = 0.6 },
	Heart = 5.2, -- a altura do laço, no meio da frente
	-- a Madeira: a obra é menor e fica em cima do puxadinho, que é torto para um lado. Y = a altura dela em cada nível; no 1, em cima de outro lance de andaime, meio enterrado
	Shack = { X = 3.9, Z = -30.8, Scale = 0.66, Y = { 12.2, 12.2, 17.5 } },
	Foot = -5.6, Top = 13.2, -- de onde até onde vai um poste (art/blender/Andaime.py)
	Fall = { High = 3.2, Time = 0.3, Hop = 0.45, Rest = 0.22, Gap = 0.16 }, -- a fileira nova: de onde cai, em quanto tempo, o pulinho, e o intervalo entre uma e outra (s)
	Grow = 0.42, -- quem aparece crescendo (s)
	See = { 620, 320 }, -- de mais longe que isto não se vê nada dela (studs): no normal e nos gráficos leves
	Plaza = { Far = 160, Eye = 6, Deep = 14.5, Gap = 1.2 }, -- quem está no meio da praça: a distância até o terreno e a altura do olho; o fundo da parede até a coroa, e quanto ela já paira
	Ribbon = { { 228, 48, 62 }, { 168, 26, 46 } }, -- a fita e o nó
	Tube = { 247, 190, 44 },
	Extra = { "Balde", "Corda", "Listra", "Ferro", "Tijolo", "Claro" }, -- o que é só do lance de cima (os debaixo não têm carga nem guincho)
}

export type Place = { X: number, Y: number, Z: number, Scale: number, Lifts: number }
export type Tones = { Body: { number }, Other: { number }, Ribbon: { number }, Knot: { number }, Tube: { number } }

-- no meio de tijolo da mesma cor a fita e os canos sumiriam: no cobre do Ferro e no Rubi a fita é creme, no Ouro os canos são azuis
local CREAM = { { 255, 226, 150 }, { 226, 168, 58 } }
local INSTEAD: { [string]: any } = {
	Ferro = { Ribbon = CREAM },
	Ouro = { Tube = { 58, 108, 214 } },
	Rubi = { Ribbon = CREAM },
}

function ScaffoldRules.Stage(save: any): number?
	if type(save) ~= "table" then
		return nil
	end
	local _, cost = LevelRules.Next(LevelRules.Level(save))
	local wallet = tonumber(save.Wallet)
	if not cost or not wallet or wallet ~= wallet then
		return nil
	elseif wallet >= cost then
		return ScaffoldRules.Steps
	end
	return math.clamp(math.floor(ScaffoldRules.Steps * wallet / cost), 0, ScaffoldRules.Steps - 1)
end

function ScaffoldRules.Place(level: number): Place?
	if not LevelRules.Next(level) then
		return nil
	elseif LevelRules.IsTower(level) then
		local floors = LevelRules.Floors(level)
		local last = floors[#floors]
		return { X = 0, Y = last.Y + LevelRules.Tall(last), Z = Book.Tower.Z, Scale = 1, Lifts = 0 }
	end
	local S = ScaffoldRules.Shack
	return { X = S.X, Y = S.Y[level], Z = S.Z, Scale = S.Scale, Lifts = if level == 1 then 1 else 0 }
end

function ScaffoldRules.Tones(level: number): Tones?
	local up = LevelRules.Next(level)
	if not up then
		return nil
	end
	local ore = LevelRules.Ore(up)
	local other = INSTEAD[ore.Id] or {}
	local ribbon = other.Ribbon or ScaffoldRules.Ribbon
	-- o tijolo novo é o tom claro do minério, com um ou outro no tom da parede: assim a obra se destaca do andar de baixo, que quase sempre é do mesmo
	return { Body = ore.Tone[2], Other = ore.Tone[1], Ribbon = ribbon[1], Knot = ribbon[2], Tube = other.Tube or ScaffoldRules.Tube }
end

function ScaffoldRules.Crown(level: number): number
	local at = ScaffoldRules.Place(level)
	if not at or not LevelRules.IsTower(level) then
		return 0 -- (no barraco ela fica na frente da obra)
	end
	local W, wall = ScaffoldRules.Plaza, at.Y + ScaffoldRules.Steps * ScaffoldRules.High
	local sight = wall + W.Deep * (wall - W.Eye) / (W.Far - at.Z - W.Deep) -- a linha do olho por cima da parede, até o meio do prédio
	return math.max(0, sight - LevelRules.Roof(level) - W.Gap)
end

function ScaffoldRules.Row(i: number): (number, boolean)
	return (i - 1) * ScaffoldRules.High, i % 2 == 0
end

function ScaffoldRules.Drop(t: number): number
	local F = ScaffoldRules.Fall
	if t < F.Time then
		return F.High * (1 - (math.max(0, t) / F.Time) ^ 2)
	end
	local u = (t - F.Time) / F.Rest
	return if u < 1 then F.Hop * 4 * u * (1 - u) else 0
end

function ScaffoldRules.Pop(t: number): number
	local k = math.clamp(t / ScaffoldRules.Grow, 0, 1)
	return if k < 1 then math.max(0.02, 1 + 2.7 * (k - 1) ^ 3 + 1.7 * (k - 1) ^ 2) else 1
end

function ScaffoldRules.Far(low: boolean?): number
	return ScaffoldRules.See[if low then 2 else 1]
end

return ScaffoldRules
