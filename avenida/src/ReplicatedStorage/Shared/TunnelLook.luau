--[[
	TunnelLook: a obra do Doutor Tatu (Config.Tunnel) em peças simples (bola, bloco e cilindro), para quando o modelo ainda não está no jogo (ID 0 no
	Config.Models). Puro: só números. O quadro e os rótulos são os dos modelos do Blender; quem monta é o MalaModel, igual às peças do MalaLook.
	  • TunnelLook.Get(name) -> { MalaLook.Piece } ou nil
	Alcapao: a origem no piso, no meio; a dobradiça da Tampa e a placa em pé atrás, em -Z; a frente é +Z. Rótulos Moldura, Tampa, Escada, Lanterna, Placa.
	DoutorTatu: a origem no chão, entre os pés; a frente é -Z. Rótulos Corpo, Cabeca, Capacete, Oculos, BracoE, BracoD, Pa, Rabo.
	Carrinho e CarrinhoOuro: a origem no trilho; a frente é -Z. Rótulos Caixa, RodaF, RodaT. TunelTrecho: 12 de comprimento em Z, encaixa um no outro;
	rótulos Terra, Trilho, Lampiao. MapaLinhas: a tábua do mapa, a origem no meio dela; a face é +Z.
]]
local MalaLook = require(script.Parent.MalaLook)

local TunnelLook = {}

local METAL, NEON, WOOD = "Metal", "Neon", "Wood"
local INK, WHITE, CREAM, GOLD, STEEL, IRON = 0x2B2D48, 0xFFFFFF, 0xFFF4E2, 0xFFC634, 0xC9D1E4, 0x59617A
local EARTH, SOIL, CLAY, HOLE = 0x8A5530, 0x6B3F22, 0xA66A3C, 0x140B08
local PLANK = { 0xB9773A, 0xA96A33, 0xC48445, 0xB06F36, 0xBE7E40 }

local built: { [string]: (any) -> () } = {}

-- o lampião da obra, pendurado pela argola em (x, y, z)
local function lantern(put: any, x: number, y: number, z: number, k: number)
	put.Rod(IRON, { x, y - 0.06 * k, z }, "Z", 0.07 * k, 0.24 * k, METAL)
	put.Ball(IRON, { x, y - 0.24 * k, z }, { 0.56 * k, 0.24 * k, 0.56 * k }, nil, METAL)
	put.Ball(0xFFD978, { x, y - 0.56 * k, z }, { 0.46 * k, 0.58 * k, 0.46 * k }, nil, NEON)
	put.Rod(IRON, { x, y - 0.86 * k, z }, "Y", 0.14 * k, 0.54 * k, METAL)
	for _, s in { -1, 1 } do
		put.Rod(IRON, { x + s * 0.25 * k, y - 0.56 * k, z }, "Y", 0.6 * k, 0.06 * k, METAL)
		put.Rod(IRON, { x, y - 0.56 * k, z + s * 0.25 * k }, "Y", 0.6 * k, 0.06 * k, METAL)
	end
end

---------------------------------------------------------------------
-- O alçapão
---------------------------------------------------------------------

built.Alcapao = function(put)
	-- a boca: quatro toras com as quinas de ferro, e o buraco escurecendo para o meio
	put.On("Moldura")
	put.Box(SOIL, { 0, 0.06, 0 }, { 3.7, 0.08, 3.7 })
	put.Rod(0x3F2414, { 0, 0.085, 0 }, "Y", 0.07, 3.5)
	put.Rod(HOLE, { 0, 0.11, 0 }, "Y", 0.06, 2.9)
	for i, s in { -1, 1 } do
		put.Rod(PLANK[i], { 0, 0.2, s * 1.96 }, "X", 4.1, 0.5, WOOD)
		put.Rod(PLANK[i + 2], { s * 1.96, 0.2, 0 }, "Z", 4.1, 0.5, WOOD)
		for _, z in { -1.96, 1.96 } do
			put.Ball(IRON, { s * 1.96, 0.22, z }, { 0.74, 0.62, 0.74 }, nil, METAL)
			put.Ball(GOLD, { s * 1.96, 0.5, z }, { 0.2, 0.16, 0.2 }, nil, METAL)
		end
	end
	-- a escada, do lado direito de quem olha (a terra voa para o outro)
	put.On("Escada")
	for _, s in { -1, 1 } do
		put.Rod(0xD9A45C, { 1.34, 0.72, s * 0.5 }, "Y", 1.5, 0.19, WOOD)
		put.Ball(0xD9A45C, { 1.34, 1.48, s * 0.5 }, { 0.25, 0.25, 0.25 })
	end
	for i = 0, 2 do
		put.Rod(0xE7B872, { 1.34, 0.32 + i * 0.44, 0 }, "Z", 1.1, 0.16, WOOD)
	end
	-- a tampa: as tábuas de ponta redonda, as duas cintas de ferro, a alça de corda e a ponta listrada de obra
	put.On("Tampa")
	for i = -2, 2 do
		put.Box(PLANK[i + 3], { i * 0.79, 0.56, -0.02 }, { 0.76, 0.2, 3.9 }, nil, WOOD)
		put.Rod(PLANK[i + 3], { i * 0.79, 0.56, -1.97 }, "X", 0.76, 0.2, WOOD)
	end
	for _, z in { -1.2, 1.12 } do
		put.Rod(IRON, { 0, 0.64, z }, "X", 3.98, 0.12, METAL, 0.36)
		for _, x in { -1.72, -0.58, 0.58, 1.72 } do
			put.Ball(STEEL, { x, 0.7, z }, { 0.18, 0.12, 0.18 }, nil, METAL)
		end
	end
	for i = 0, 5 do
		put.Rod(if i % 2 == 0 then GOLD else INK, { -1.65 + i * 0.66, 0.56, 1.98 }, "X", 0.67, 0.32)
	end
	for _, s in { -1, 1 } do
		put.Ball(CREAM, { s * 0.42, 0.72, 1.56 }, { 0.2, 0.2, 0.2 })
		put.Rod(CREAM, { s * 0.42, 0.84, 1.56 }, "Y", 0.22, 0.13)
		put.Rod(STEEL, { s * 1.3, 0.54, -2.06 }, "X", 0.6, 0.3, METAL)
	end
	put.Rod(CREAM, { 0, 0.95, 1.56 }, "X", 0.94, 0.15)
	-- a marca da obra, pintada na tampa: um tatu dentro da roda amarela
	put.Rod(INK, { 0, 0.655, -0.04 }, "Y", 0.03, 1.74)
	put.Rod(GOLD, { 0, 0.67, -0.04 }, "Y", 0.03, 1.56)
	put.Ball(0x8A4A28, { 0.1, 0.68, -0.08 }, { 0.98, 0.08, 0.74 })
	for _, x in { -0.08, 0.1, 0.28 } do
		put.Rod(GOLD, { x, 0.725, -0.08 }, "Z", 0.6, 0.05)
	end
	put.Ball(0x8A4A28, { -0.46, 0.68, 0.1 }, { 0.44, 0.08, 0.32 })
	put.Ball(0x8A4A28, { 0.62, 0.68, 0.18 }, { 0.3, 0.07, 0.1 }, { 0, -24, 0 })
	-- a placa em pé: dois postes, o quadro amarelo com o nome e o visor escuro da contagem
	put.On("Placa")
	for _, s in { -1, 1 } do
		put.Rod(PLANK[2], { s * 1.62, 1.5, -2.5 }, "Y", 3, 0.3, WOOD)
		put.Ball(EARTH, { s * 1.62, 0.1, -2.5 }, { 0.72, 0.34, 0.6 })
	end
	put.Pad(INK, { 0, 2.06, -2.36 }, { 4.02, 1.92, 0.16 }, 0.3, true, true)
	put.Pad(GOLD, { 0, 2.06, -2.29 }, { 3.84, 1.74, 0.16 }, 0.24, true, true)
	put.Pad(0x1D2140, { 0, 1.72, -2.22 }, { 3.5, 0.82, 0.12 }, 0.16, true, true)
	for _, s in { -1, 1 } do
		put.Ball(INK, { s * 1.72, 2.7, -2.19 }, { 0.14, 0.14, 0.08 })
	end
	-- o lampião, num poste de ferro ao lado: a tampa aberta fica em pé na frente da placa, e ele continua à vista
	put.On("Moldura")
	put.Rod(IRON, { -2.44, 1.75, -2.3 }, "Y", 3.4, 0.16, METAL)
	put.Ball(IRON, { -2.44, 0.12, -2.3 }, { 0.56, 0.3, 0.56 }, nil, METAL)
	put.Ball(GOLD, { -2.44, 3.5, -2.3 }, { 0.24, 0.24, 0.24 }, nil, METAL)
	put.Rod(IRON, { -2.44, 3.36, -1.98 }, "Z", 0.76, 0.13, METAL)
	put.Ball(IRON, { -2.44, 3.36, -1.6 }, { 0.17, 0.17, 0.17 }, nil, METAL)
	put.On("Lanterna")
	lantern(put, -2.44, 3.32, -1.68, 1)
end

---------------------------------------------------------------------
-- O Doutor Tatu
---------------------------------------------------------------------

built.DoutorTatu = function(put)
	local SKIN, PINK, SHELL, BAND, LIGHT = 0xE3A47F, 0xF5C4A6, 0xB5673A, 0x86462A, 0xCC8250
	local VEST, REFLEX, JEANS, BOOT = 0xFF7424, 0xFFF36B, 0x3F63B8, 0x8A5426
	put.On("Corpo")
	for _, s in { -1, 1 } do
		put.Ball(INK, { s * 0.33, 0.07, -0.12 }, { 0.54, 0.14, 0.78 })
		put.Ball(BOOT, { s * 0.33, 0.2, -0.12 }, { 0.5, 0.36, 0.72 })
		put.Rod(0xC98A4B, { s * 0.33, 0.36, 0.02 }, "Y", 0.14, 0.44)
		put.Ball(JEANS, { s * 0.3, 0.52, 0.02 }, { 0.56, 0.56, 0.6 })
	end
	-- a carapaça nas costas, com as três cintas de tatu-bola
	put.Ball(SHELL, { 0, 1.06, 0.2 }, { 1.52, 1.4, 1.24 })
	for i, y in { 0.76, 1.04, 1.32 } do
		local w = ({ 1.44, 1.56, 1.42 })[i]
		put.Rod(BAND, { 0, y, 0.24 }, "Y", 0.07, w, nil, w * 0.8)
		put.Rod(LIGHT, { 0, y + 0.1, 0.22 }, "Y", 0.1, w - 0.03, nil, w * 0.8)
	end
	-- a barriga, a gravata de doutor e o colete de obra
	put.Ball(PINK, { 0, 0.98, -0.12 }, { 1.24, 1.2, 1.06 })
	put.Ball(WHITE, { 0, 1.26, -0.2 }, { 0.92, 0.62, 0.9 })
	for _, s in { -1, 1 } do
		put.Ball(VEST, { s * 0.42, 1.04, -0.12 }, { 0.66, 1.08, 1.06 })
		put.Box(REFLEX, { s * 0.33, 1.02, -0.6 }, { 0.36, 0.12, 0.1 }, { 0, s * -22, 0 })
		put.Rod(REFLEX, { s * 0.44, 1.02, -0.12 }, "Y", 0.12, 0.7, nil, 1.02)
	end
	put.Ball(0xE8362B, { 0, 1.3, -0.65 }, { 0.2, 0.17, 0.14 })
	put.Ball(0xE8362B, { 0, 1.04, -0.68 }, { 0.24, 0.46, 0.12 })
	-- o cinto de ferramentas, com a trena
	put.Rod(0x6B4020, { 0, 0.68, -0.04 }, "Y", 0.17, 1.26, nil, 1.12)
	put.Pad(GOLD, { 0, 0.68, -0.6 }, { 0.26, 0.2, 0.08 }, 0.05, true, true, METAL)
	put.Rod(0xFFD84A, { 0.46, 0.64, -0.46 }, "Z", 0.2, 0.32)
	put.Rod(INK, { 0.46, 0.64, -0.5 }, "Z", 0.18, 0.18)

	put.On("Rabo")
	for i, v in { { 0.44, 0.74, 0.44 }, { 0.34, 0.99, 0.37 }, { 0.28, 1.21, 0.3 }, { 0.28, 1.4, 0.22 }, { 0.33, 1.55, 0.15 } } do
		put.Ball(if i % 2 == 0 then BAND else SHELL, { 0, v[1], v[2] }, { v[3], v[3], v[3] })
	end

	for _, s in { -1, 1 } do
		put.On(if s < 0 then "BracoE" else "BracoD")
		put.Ball(WHITE, { s * 0.66, 1.34, -0.08 }, { 0.4, 0.42, 0.42 })
		put.Ball(SKIN, { s * 0.8, 1.12, -0.18 }, { 0.3, 0.46, 0.32 }, { 24, 0, s * 14 })
		put.Ball(0xC98A4B, { s * 0.86, 0.92, -0.32 }, { 0.38, 0.36, 0.38 }) -- a luva de obra
		put.Rod(0xFFF4E2, { s * 0.84, 1.03, -0.27 }, "Y", 0.1, 0.36)
		for i = -1, 1 do
			put.Ball(CREAM, { s * 0.86 + i * 0.11, 0.8, -0.42 }, { 0.1, 0.18, 0.13 })
		end
	end

	put.On("Cabeca")
	put.Ball(SKIN, { 0, 1.8, -0.06 }, { 1.14, 0.88, 1.0 })
	put.Ball(SKIN, { 0, 1.62, -0.58 }, { 0.62, 0.48, 0.9 }) -- o focinho comprido
	put.Ball(PINK, { 0, 1.6, -0.84 }, { 0.5, 0.42, 0.5 })
	put.Ball(0x5A2A33, { 0, 1.72, -1.08 }, { 0.28, 0.21, 0.2 })
	put.Ball(WHITE, { -0.06, 1.77, -1.16 }, { 0.08, 0.06, 0.05 })
	put.Ball(0x8E2436, { 0, 1.43, -0.84 }, { 0.32, 0.15, 0.3 }) -- a boca, os dois dentões e o bigode
	put.Box(WHITE, { -0.06, 1.44, -0.99 }, { 0.1, 0.14, 0.05 })
	put.Box(WHITE, { 0.06, 1.44, -0.99 }, { 0.1, 0.14, 0.05 })
	for _, s in { -1, 1 } do
		put.Ball(0x6B3A1E, { s * 0.17, 1.56, -1.02 }, { 0.4, 0.17, 0.19 }, { 0, s * -22, s * -16 })
		put.Ball(0xF28A78, { s * 0.45, 1.6, -0.4 }, { 0.26, 0.17, 0.16 })
		put.Ball(SKIN, { s * 0.74, 1.88, 0.12 }, { 0.62, 0.34, 0.2 }, { 0, s * 14, s * 24 })
		put.Ball(PINK, { s * 0.77, 1.89, 0.05 }, { 0.44, 0.21, 0.12 }, { 0, s * 14, s * 24 })
	end
	put.Rod(0xFFB52E, { 0.63, 2.03, -0.2 }, "Z", 0.62, 0.09) -- o lápis atrás da orelha
	put.Ball(0xF28AA0, { 0.63, 2.03, 0.13 }, { 0.11, 0.11, 0.12 })
	put.Ball(INK, { 0.63, 2.03, -0.52 }, { 0.07, 0.07, 0.1 })

	-- os óculos de fundo de garrafa: anéis de vidro, cada um mais fundo, e o olhão lá dentro
	put.On("Oculos")
	for _, s in { -1, 1 } do
		put.Rod(0xE23B2E, { s * 0.28, 1.86, -0.56 }, "Z", 0.2, 0.58)
		put.Rod(0xF2FDFF, { s * 0.28, 1.86, -0.59 }, "Z", 0.2, 0.49)
		put.Rod(0xA9DFF5, { s * 0.28, 1.86, -0.61 }, "Z", 0.2, 0.41)
		put.Ball(WHITE, { s * 0.28, 1.86, -0.66 }, { 0.36, 0.36, 0.2 })
		put.Ball(INK, { s * 0.25, 1.85, -0.75 }, { 0.17, 0.2, 0.08 })
		put.Ball(WHITE, { s * 0.25 - 0.05, 1.9, -0.79 }, { 0.07, 0.08, 0.04 })
		put.Rod(0xE23B2E, { s * 0.55, 1.88, -0.3 }, "Z", 0.5, 0.08)
	end
	put.Rod(0xE23B2E, { 0, 1.9, -0.6 }, "X", 0.16, 0.1)

	put.On("Capacete")
	put.Ball(0xFFC421, { 0, 2.2, -0.02 }, { 1.3, 0.8, 1.32 })
	put.Rod(0xF2A512, { 0, 2.14, -0.02 }, "Y", 0.09, 1.44, nil, 1.44)
	put.Ball(0xFFC421, { 0, 2.15, -0.62 }, { 0.98, 0.1, 0.62 })
	put.Ball(0xFFDB6A, { 0, 2.24, -0.02 }, { 0.22, 0.78, 1.36 })
	for _, s in { -1, 1 } do
		put.Ball(0xFFDB6A, { s * 0.3, 2.21, -0.02 }, { 0.12, 0.76, 1.22 })
	end
	put.Rod(INK, { 0, 2.33, -0.62 }, "Z", 0.2, 0.36)
	put.Ball(0xFFF6C4, { 0, 2.33, -0.72 }, { 0.28, 0.28, 0.14 }, nil, NEON)

	put.On("Pa")
	put.Rod(0xD9A45C, { 0.86, 1.18, -0.36 }, "Y", 1.5, 0.11, WOOD)
	put.Rod(0xE8452F, { 0.86, 1.98, -0.36 }, "X", 0.36, 0.13)
	for _, s in { -1, 1 } do
		put.Rod(0xE8452F, { 0.86 + s * 0.13, 1.89, -0.36 }, "Y", 0.2, 0.08)
	end
	put.Ball(STEEL, { 0.86, 0.27, -0.39 }, { 0.5, 0.56, 0.14 }, nil, METAL)
	put.Rod(STEEL, { 0.86, 0.46, -0.38 }, "X", 0.46, 0.12, METAL)
	put.Rod(IRON, { 0.86, 0.54, -0.36 }, "Y", 0.24, 0.17, METAL)
end

---------------------------------------------------------------------
-- O carrinho de mina (o de ouro é o de quem tem as seis paradas)
---------------------------------------------------------------------

-- skin = { caixa, caixa clara, faixa, ferragem, roda, miolo da roda, banco }
local function cart(put: any, skin: { number }, rich: boolean)
	local body, light, stripe, trim, wheel, hub, seat = skin[1], skin[2], skin[3], skin[4], skin[5], skin[6], skin[7]
	local material = if rich then METAL else nil
	put.On("Caixa")
	put.Box(IRON, { 0, 0.62, 0 }, { 1.5, 0.22, 3.1 }, nil, METAL)
	put.Box(0x3A2A2E, { 0, 0.82, 0 }, { 1.9, 0.12, 3.0 })
	for _, s in { -1, 1 } do
		put.Box(body, { s * 1.06, 1.24, 0 }, { 0.16, 0.98, 3.2 }, { 0, 0, s * -9 }, material)
		put.Rod(body, { s * 0.98, 0.78, 0 }, "Z", 3.2, 0.24, material)
		put.Rod(trim, { s * 1.14, 1.74, 0 }, "Z", 3.36, 0.24, METAL)
		put.Rod(stripe, { s * 1.1, 1.22, 0 }, "Z", 3.1, 0.12)
		for _, z in { -1.05, 0, 1.05 } do
			put.Box(light, { s * 1.12, 1.24, z }, { 0.16, 0.96, 0.22 }, { 0, 0, s * -9 }, material)
			put.Ball(trim, { s * 1.24, 1.5, z }, { 0.14, 0.16, 0.16 }, nil, METAL)
			put.Ball(trim, { s * 1.17, 0.98, z }, { 0.14, 0.16, 0.16 }, nil, METAL)
		end
		put.Box(body, { 0, 1.24, s * 1.6 }, { 2.1, 0.98, 0.16 }, { s * 9, 0, 0 }, material)
		put.Rod(body, { 0, 0.78, s * 1.52 }, "X", 2.0, 0.24, material)
		put.Rod(trim, { 0, 1.74, s * 1.68 }, "X", 2.36, 0.24, METAL)
		put.Rod(IRON, { s * 0.6, 0.62, -1.68 }, "Z", 0.3, 0.3, METAL) -- os para-choques
		put.Rod(IRON, { s * 0.6, 0.62, 1.68 }, "Z", 0.3, 0.3, METAL)
		for _, z in { -1.68, 1.68 } do
			put.Ball(trim, { s * 1.14, 1.75, z }, { 0.32, 0.32, 0.32 }, nil, METAL)
		end
	end
	-- o banco de almofada e o farol
	put.Ball(seat, { 0, 0.98, 0.86 }, { 1.6, 0.42, 0.9 })
	put.Ball(seat, { 0, 1.42, 1.32 }, { 1.6, 0.8, 0.34 })
	put.Rod(INK, { 0, 1.3, -1.76 }, "Z", 0.3, 0.66)
	put.Rod(trim, { 0, 1.3, -1.86 }, "Z", 0.18, 0.72, METAL)
	put.Ball(0xFFF3B0, { 0, 1.3, -1.93 }, { 0.54, 0.54, 0.2 }, nil, NEON)
	if rich then -- a coroa em cima do farol
		put.Rod(0xFFE27A, { 0, 1.98, -1.7 }, "Y", 0.18, 0.7, METAL)
		for i = 0, 4 do
			local a = math.rad(i * 72 + 90)
			put.Ball(0xFFE27A, { math.cos(a) * 0.3, 2.16, -1.7 - math.sin(a) * 0.3 }, { 0.16, 0.34, 0.16 }, nil, METAL)
			put.Ball(if i % 2 == 0 then 0xFF4F7B else 0x4FC3FF, { math.cos(a) * 0.3, 2.36, -1.7 - math.sin(a) * 0.3 }, { 0.14, 0.14, 0.14 }, nil, NEON)
		end
	end
	for _, one in { { "RodaF", -1.0 }, { "RodaT", 1.0 } } do
		put.On(one[1])
		local z = one[2] :: number
		put.Rod(IRON, { 0, 0.4, z }, "X", 2.1, 0.16, METAL)
		for _, s in { -1, 1 } do
			put.Rod(wheel, { s * 1.0, 0.4, z }, "X", 0.2, 0.8, METAL)
			put.Rod(IRON, { s * 0.88, 0.4, z }, "X", 0.08, 0.94, METAL)
			put.Rod(0x23253A, { s * 1.07, 0.4, z }, "X", 0.1, 0.6)
			for i = 0, 2 do
				put.Box(wheel, { s * 1.1, 0.4, z }, { 0.09, 0.62, 0.1 }, { i * 60, 0, 0 }, METAL)
			end
			put.Ball(hub, { s * 1.15, 0.4, z }, { 0.16, 0.26, 0.26 }, nil, METAL)
		end
	end
end

built.Carrinho = function(put)
	cart(put, { 0xD8452F, 0xB93523, 0xFFC634, 0xAEB7CC, 0x8E97AE, 0xFFC634, 0x3F63B8 }, false)
end

built.CarrinhoOuro = function(put)
	cart(put, { 0xFFC634, 0xF2A81C, 0xFFF4E2, 0xFFE27A, 0xFFC634, 0xE0314F, 0xC4224A }, true)
end

---------------------------------------------------------------------
-- Um pedaço do túnel: 12 studs, de -6 a 6
---------------------------------------------------------------------

built.TunelTrecho = function(put)
	put.On("Terra")
	put.Box(SOIL, { 0, -0.32, 0 }, { 8, 0.6, 12.04 })
	for _, s in { -1, 1 } do -- por fora, a terra é maciça: nenhuma fresta mostra o céu
		put.Box(HOLE, { s * 6, 3, 0 }, { 0.6, 13, 12.04 })
	end
	put.Box(HOLE, { 0, 8.9, 0 }, { 12.6, 0.6, 12.04 })
	-- as paredes: rolos de terra em volta, um pouco para dentro, um pouco para fora
	for i = 0, 10 do
		local a = math.rad(-14 + i * 20.8)
		local far = ({ 0, 0.16, -0.1, 0.1, -0.06, 0.14, -0.08, 0.12, -0.12, 0.1, 0 })[i + 1]
		local x, y = math.cos(a) * (4.45 + far), 2.1 + math.sin(a) * (5.1 + far)
		put.Rod(({ SOIL, EARTH, 0x7A4828, CLAY, 0x7F4C2B })[i % 5 + 1], { x, y, 0 }, "Z", 12.04, 2.5)
	end
	-- pedras, cristais e um osso esquecido
	for _, v in { { -3.1, 0.3, -4.2, 1.3, 0x7C8093 }, { 3.2, 0.25, 2.2, 1.1, 0x8A8EA3 }, { 3.0, 2.9, -2.6, 0.9, 0x7C8093 }, { -3.0, 3.6, 3.2, 0.8, 0x9A7B5C }, { 1.4, 5.9, 4.4, 0.8, 0x8A8EA3 } } do
		put.Ball(v[5], { v[1], v[2], v[3] }, { v[4], v[4] * 0.8, v[4] * 1.1 })
	end
	for _, v in { { -3.05, 2.3, 4.9, 28, 0x55E3FF }, { -2.95, 2.0, 4.5, 58, 0x8FF0FF }, { 3.05, 1.6, -5.0, -34, 0xFF7BD5 }, { 2.95, 1.35, -4.6, -64, 0xFFA3E4 } } do
		put.Ball(v[5], { v[1], v[2], v[3] }, { 0.32, 1.0, 0.32 }, { 0, 0, v[4] }, NEON)
	end
	-- torrões e raízes: a parede não é lisa
	for i, v in { { -3.35, 1.3, 1.6, 1.5 }, { 3.4, 4.3, 3.6, 1.4 }, { -3.0, 4.7, -3.4, 1.3 }, { 3.35, 1.0, -1.4, 1.5 }, { -1.2, 6.1, 2.4, 1.6 }, { 1.9, 5.9, -2.2, 1.4 }, { -3.3, 3.0, -0.9, 1.1 } } do
		put.Ball(({ CLAY, EARTH, 0x7A4828 })[i % 3 + 1], { v[1], v[2], v[3] }, { v[4], v[4] * 0.86, v[4] * 1.5 })
	end
	for i, v in { { -2.3, 5.6, 3.9, 24 }, { 2.5, 5.3, 1.9, -30 }, { 0.6, 6.0, -4.6, 8 } } do
		put.Ball(0xC99A62, { v[1], v[2], v[3] }, { 0.17, 1.2 + 0.25 * i, 0.17 }, { 14, 0, v[4] })
	end
	put.Rod(CREAM, { 3.12, 3.7, 0.9 }, "Z", 0.9, 0.17)
	for _, z in { 0.4, 1.4 } do
		put.Ball(CREAM, { 3.12, 3.82, z }, { 0.26, 0.26, 0.26 })
		put.Ball(CREAM, { 3.12, 3.58, z }, { 0.26, 0.26, 0.26 })
	end
	-- a escora de madeira
	for _, s in { -1, 1 } do
		put.Rod(PLANK[2], { s * 2.92, 2.25, 0 }, "Y", 4.6, 0.5, WOOD)
		put.Ball(EARTH, { s * 2.95, 0.12, 0 }, { 1.1, 0.5, 1.1 })
		put.Rod(IRON, { s * 2.92, 3.9, 0 }, "Y", 0.2, 0.6, METAL)
		put.Ball(PLANK[4], { s * 2.35, 3.88, 0 }, { 0.34, 1.5, 0.34 }, { 0, 0, s * 40 }, WOOD)
	end
	put.Rod(PLANK[3], { 0, 4.53, 0 }, "X", 6.7, 0.54, WOOD)

	put.On("Trilho")
	for i = 0, 5 do
		put.Rod(PLANK[i % 5 + 1], { 0, -0.02, -5 + i * 2 }, "X", 3.1, 0.4, WOOD)
	end
	for _, s in { -1, 1 } do
		put.Rod(STEEL, { s * 1.0, 0.24, 0 }, "Z", 12.04, 0.2, METAL)
		put.Rod(0x8E97AE, { s * 1.0, 0.14, 0 }, "Z", 12.04, 0.1, METAL, 0.3)
	end

	put.On("Lampiao")
	lantern(put, -1.9, 4.24, 0, 1.25)
end

---------------------------------------------------------------------
-- A tábua do mapa das linhas (4,6 x 2,6), pregada na parede da porta do salão; a folha com a linha é do TunnelHole (TunnelMap.Paper)
---------------------------------------------------------------------

built.MapaLinhas = function(put)
	put.On("Tabua")
	for _, x in { -1.7, 1.7 } do
		put.Box(PLANK[2], { x, 0, -0.12 }, { 0.36, 2.5, 0.14 }, nil, WOOD)
	end
	for i = 0, 3 do
		local y, w = 0.975 - i * 0.65, ({ 4.2, 4.3, 4.24, 4.16 })[i + 1]
		put.Box(PLANK[(i * 2) % 5 + 1], { 0, y, 0 }, { w, 0.62, 0.16 }, nil, WOOD)
		for _, s in { -1, 1 } do
			put.Rod(PLANK[(i * 2) % 5 + 1], { s * w / 2, y, 0 }, "Z", 0.16, 0.62, WOOD)
			put.Ball(STEEL, { s * 1.7, y, 0.09 }, { 0.14, 0.14, 0.08 }, nil, METAL)
		end
	end
end

local cache: { [string]: { MalaLook.Piece } } = {}

function TunnelLook.Get(name: string): { MalaLook.Piece }?
	if not cache[name] and built[name] then
		local out, put = MalaLook.Maker()
		built[name](put)
		cache[name] = out
	end
	return cache[name]
end

function TunnelLook.Names(): { string }
	local out = {}
	for name in built do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

return TunnelLook
