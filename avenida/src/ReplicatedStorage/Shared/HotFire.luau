--[[
	HotFire (ModuleScript em ReplicatedStorage > Shared): onde fica e como se mexe o fogo da MÃO QUENTE no saco das costas (Shared/HaulBook). Puro: só números, CFrame e
	Vector3 (o Lune testa com o @lune/roblox). Quem desenha é o StarterPlayerScripts/HotBag, dentro do BagLife; as fotos de estudo usam a mesma conta.
	Cada degrau põe mais uma chama em volta da boca do saco, e todas crescem. A frente de cada uma (+Z do modelo FogoSaco) olha para fora.
	  HotFire.Flames(degrau, tamanho, item?) -> { { At = o pé dela, visto da junta do saco (BagJoint), Tall = a altura em studs } }   tamanho = a escala do saco (Seat.Size)
	  HotFire.Sway(i, t, semente, passo)     -> CFrame   o balanço da chama i no segundo t; passo = a velocidade de quem leva: correndo, o vento a deita para trás
]]

local HotFire = {}

export type Flame = { At: CFrame, Tall: number }

-- o lugar de cada uma em volta da boca: graus a partir das costas (0 = para quem vem atrás), e quanto ela mede perto da maior
local RINGS = {
	{ { 0, 1 } },
	{ { -40, 1 }, { 46, 0.86 } },
	{ { 0, 1 }, { -78, 0.8 }, { 78, 0.72 } },
	{ { -30, 1 }, { 38, 0.88 }, { -104, 0.74 }, { 108, 0.68 } },
	{ { 0, 1 }, { -62, 0.86 }, { 62, 0.8 }, { -126, 0.7 }, { 126, 0.66 } },
} :: { { { number } } }
local TALL = { 0.72, 0.88, 1.04, 1.22, 1.42 } -- a altura da maior em cada degrau (studs, num saco do tamanho 1)
local WIDE, DEEP = 0.23, 0.18 -- a boca do saco, meio achatada (studs, no tamanho 1)
local FRONT = 0.22 -- as que ficam do lado do corpo nascem mais alto: em cima do ombro, não dentro dele
local GROW = 0.4 -- quanto do tamanho do saco o fogo acompanha: no saco enorme ele não tapa a cabeça de quem leva

HotFire.Most = #RINGS

function HotFire.Flames(step: number, size: number, item: boolean?): { Flame }
	local n = math.clamp(math.floor(step), 1, #RINGS)
	local tall = TALL[n] * (1 + (size - 1) * GROW) * (if item then 0.8 else 1)
	-- a boca do saco, vista da junta (BagRules: a corda e o pescoço dele); no item, o alto dele, entre as duas cordas
	local mouth = if item then Vector3.new(0, -0.12, 0) else Vector3.new(0, -0.2 + 0.11 * size, 0)
	local wide, deep = if item then 0.34 else WIDE * size, if item then 0.12 else DEEP * size
	local out = {}
	for _, row in RINGS[n] do
		local a = math.rad(row[1])
		out[#out + 1] = {
			At = CFrame.new(mouth + Vector3.new(math.sin(a) * wide, math.max(0, -math.cos(a)) * FRONT, math.cos(a) * deep)) * CFrame.Angles(0, a, 0) * CFrame.Angles(math.rad(9), 0, 0), -- abre um tantinho para fora
			Tall = tall * row[2],
		}
	end
	return out
end

function HotFire.Sway(i: number, t: number, seed: number, pace: number): CFrame
	local k = seed + i * 1.9
	local wind = math.clamp(pace / 45, 0, 1)
	return CFrame.new(0, 0.025 * math.sin(t * 9.3 + k), 0)
		* CFrame.Angles(math.rad(24 * wind), 0, 0)
		* CFrame.Angles(math.rad(4 * math.sin(t * 6.1 + k * 1.3)), math.rad(7 * math.sin(t * 3.7 + k)), math.rad(7 * math.sin(t * 5.2 + k * 0.7)))
end

return HotFire
