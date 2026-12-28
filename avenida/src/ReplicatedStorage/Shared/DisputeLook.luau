--[[
	DisputeLook: a DISPUTA (a coroa, o gato da máquina e o tênis de ouro) em peças simples (bola, bloco e cilindro), para quando o modelo ainda não
	está no jogo (ID 0 no Config.Models). Puro: só números. O quadro, as medidas e os rótulos são os dos modelos do Blender (art/blender/Disputa.py);
	quem monta é o MalaModel, igual às peças do MalaLook.
	  • DisputeLook.Get(name) -> { MalaLook.Piece } ou nil
	CoroaAvenida: a origem no meio do pé, a frente é -Z (a outra máscara olha para trás). CoroaCabeca: a mesma, pequena, para a cabeça.
	GatoMaquina: em pé no chão, olhando para -Z; os rótulos são os das juntas do Config.TapLook.Cat. CaixaGato e PataGato: a origem no meio das costas (a
	parede), a frente é -Z. NotaFio: a origem no meio do fio, que anda no Z. TenisAsa: a origem no meio da sola, o bico é -Z. PegadaOuro: no chão, o bico é -Z.
]]
local MalaLook = require(script.Parent.MalaLook)

local DisputeLook = {}

local GOLD, LIGHT, DEEP, CREAM, NIGHT, WHITE = 0xFFC22E, 0xFFE07A, 0xE0901C, 0xFFF6E2, 0x181E3E, 0xFFFFFF
local VELVET, WINE, RUBY, SAPPHIRE, EMERALD = 0xC8264A, 0x8E1A38, 0xE8304A, 0x2F7FF0, 0x1FB866

local built: { [string]: (any) -> () } = {}

-- o giro de uma peça que olha para o ângulo `yaw` em volta do meio e depois deita `pitch` e tomba `roll` (graus), na ordem do CFrame.Angles
local function turn(yaw: number, pitch: number, roll: number?): { number }
	local y, p, r = math.rad(yaw), math.rad(pitch), math.rad(roll or 0)
	local m00 = math.cos(y) * math.cos(r) + math.sin(y) * math.sin(p) * math.sin(r)
	local m01 = -math.cos(y) * math.sin(r) + math.sin(y) * math.sin(p) * math.cos(r)
	local m02 = math.sin(y) * math.cos(p)
	return { math.deg(math.atan2(math.sin(p), math.cos(y) * math.cos(p))), math.deg(math.asin(math.clamp(m02, -1, 1))), math.deg(math.atan2(-m01, m00)) }
end
DisputeLook.Turn = turn

-- o ponto a `a` graus da frente (-Z), para o lado do +X
local function around(a: number, r: number, y: number): { number }
	return { r * math.sin(math.rad(a)), y, -r * math.cos(math.rad(a)) }
end

-- a coroa: k = o tamanho perto da grande; points = quantas pontas; faces = os ângulos das máscaras
local function crown(put: any, k: number, points: number, waves: number, faces: { number })
	put.On("Ouro")
	put.Rod(GOLD, { 0, 0.45 * k, 0 }, "Y", 0.9 * k, 10.5 * k)
	put.Rod(GOLD, { 0, 2.65 * k, 0 }, "Y", 0.75 * k, 10.4 * k)
	put.Rod(GOLD, { 0, 3.35 * k, 0 }, "Y", 0.9 * k, 10 * k)
	put.On("Forro")
	put.Rod(WINE, { 0, 0.02 * k, 0 }, "Y", 0.1 * k, 8.4 * k)
	put.Ball(VELVET, { 0, 3.5 * k, 0 }, { 9 * k, 4 * k, 9 * k })
	put.On("Onda")
	put.Rod(CREAM, { 0, 1.6 * k, 0 }, "Y", 1.7 * k, 9.9 * k)
	for i = 1, waves do -- a onda do calçadão: gomos escuros, um subindo e o outro descendo
		local a = i * 360 / waves
		put.Ball(NIGHT, around(a, 4.86 * k, 1.6 * k), { 31 / waves * 1.12 * k, 0.62 * k, 0.5 * k }, turn(-a, 0, if i % 2 == 0 then 24 else -24))
	end
	for i = 1, points do
		local a = (i - 1) * 360 / points
		put.On("Ouro")
		put.Ball(GOLD, around(a, 5.1 * k, 4.9 * k), { 21 / points * k, 6.2 * k, 0.9 * k }, turn(-a, 9.5))
		put.On("Bola")
		put.Ball(LIGHT, around(a, 5.6 * k, 7.95 * k), { 1.75 * k, 1.75 * k, 1.75 * k })
		local plain = table.find(faces, a) == nil
		put.On("Pedra")
		put.Ball(DEEP, around(a, 5.45 * k, (if plain then 4.7 else 5.7) * k), { 1.5 * k, 1.8 * k, 0.7 * k }, turn(-a, 9.5))
		put.Ball(if not plain then RUBY elseif i % 2 == 0 then SAPPHIRE else EMERALD, around(a, 5.6 * k, (if plain then 4.72 else 5.72) * k), { 1.1 * k, 1.4 * k, 0.8 * k }, turn(-a, 9.5))
	end
	for _, a in faces do
		for _, s in { -1, 1 } do
			local b = a + s * 16
			put.On("Mascara")
			put.Ball(NIGHT, around(b, 5.1 * k, 3.4 * k), { 3.8 * k, 2.3 * k, 1.3 * k }, turn(-b, 0, s * 9))
			put.On("Olho")
			put.Ball(WHITE, around(b, 5.68 * k, 3.4 * k), { 1.5 * k, 1.05 * k, 0.36 * k }, turn(-b, 0, -s * 14))
			put.On("Mascara")
			put.Ball(NIGHT, around(b - s * 1.6, 5.84 * k, 3.34 * k), { 0.72 * k, 0.78 * k, 0.24 * k }, turn(-b, 0))
			put.Ball(NIGHT, around(b, 5.66 * k, 3.98 * k), { 2 * k, 0.72 * k, 0.6 * k }, turn(-b, 0, s * 14)) -- a pálpebra caída para o nariz
		end
	end
end

built.CoroaAvenida = function(put)
	crown(put, 1, 6, 18, { 0, 180 })
end

built.CoroaCabeca = function(put)
	crown(put, 0.158, 5, 10, { 0 })
end

local LATA, ORANGE, STEEL, GRAY = 0xFFE9C4, 0xFF7A1A, 0xC6CAD2, 0x858B99
local LAMP, PINK, YELLOW, BOARD, GREEN, PALE = 0x8BF060, 0xFF7F96, 0xFFD23A, 0xAEB6C2, 0x2FB457, 0xD9F5C4

built.GatoMaquina = function(put)
	put.On("Corpo") -- a lata, as listras, a cinta e o pescoço de mola
	put.Ball(LATA, { 0, 0.8, 0.04 }, { 0.92, 0.86, 1.24 })
	put.Ball(ORANGE, { 0, 0.83, 0.3 }, { 0.87, 0.82, 0.14 })
	put.Ball(ORANGE, { 0, 0.83, -0.22 }, { 0.9, 0.85, 0.13 })
	put.Rod(STEEL, { 0, 0.8, 0.085 }, "Z", 0.12, 0.96, nil, 0.92)
	put.Ball(GRAY, { 0, 1.06, -0.5 }, { 0.46, 0.4, 0.44 })
	for _, s in { -1, 1 } do
		put.Ball(YELLOW, { s * 0.4, 0.86, 0.42 }, { 0.12, 0.24, 0.24 })
	end
	for _, leg in { { "PataFE", -1, -0.31 }, { "PataFD", 1, -0.31 }, { "PataTE", -1, 0.36 }, { "PataTD", 1, 0.36 } } do
		local s, z = leg[2] :: number, leg[3] :: number
		put.On(leg[1])
		put.Ball(LATA, { s * 0.315, 0.36, z }, { 0.27, 0.72, 0.3 })
		put.Ball(LATA, { s * 0.315, 0.15, z - 0.05 }, { 0.37, 0.24, 0.48 })
		put.Ball(NIGHT, { s * 0.315, 0.06, z - 0.05 }, { 0.38, 0.13, 0.49 })
		put.Ball(STEEL, { s * 0.42, 0.54, z }, { 0.12, 0.26, 0.26 })
	end
	put.On("Cabeca") -- a cabeça, a máscara, os faróis, o focinho e as presas de tomada
	put.Ball(LATA, { 0, 1.52, -0.66 }, { 1.5, 1.14, 1.16 })
	put.Ball(NIGHT, { 0, 1.57, -0.68 }, { 1.56, 0.6, 1.2 })
	put.Ball(ORANGE, { 0, 1.98, -0.82 }, { 0.16, 0.24, 0.42 }, { 28, 0, 0 })
	for _, s in { -1, 1 } do
		put.Ball(ORANGE, { s * 0.25, 1.95, -0.76 }, { 0.09, 0.2, 0.36 }, { 26, 0, s * -14 })
		put.Ball(LATA, { s * 0.5, 2.1, -0.6 }, { 0.5, 0.74, 0.2 }, { 0, 0, s * -20 })
		put.Ball(ORANGE, { s * 0.5, 2.09, -0.66 }, { 0.3, 0.52, 0.16 }, { 0, 0, s * -20 })
		put.Ball(STEEL, { s * 0.34, 1.57, -1.12 }, { 0.52, 0.52, 0.26 }, { 0, s * -20, 0 })
		put.Ball(LAMP, { s * 0.345, 1.57, -1.16 }, { 0.42, 0.42, 0.26 }, { 0, s * -20, 0 })
		put.Ball(NIGHT, { s * 0.31, 1.55, -1.25 }, { 0.17, 0.32, 0.14 }, { 0, s * -20, 0 })
		put.Ball(WHITE, { s * 0.14, 1.33, -1.17 }, { 0.38, 0.28, 0.3 })
		put.Rod(GOLD, { s * 0.125, 1.14, -1.23 }, "Y", 0.22, 0.09)
		put.Rod(0xD0702E, { s * 0.6, 1.38, -1.17 }, "X", 0.52, 0.03)
	end
	put.Ball(PINK, { 0, 1.43, -1.31 }, { 0.2, 0.13, 0.11 })
	put.Ball(NIGHT, { 0, 1.62, -0.06 }, { 0.5, 0.18, 0.14 }, { 0, 0, 12 }) -- o nó da máscara
	put.On("Queixo")
	put.Ball(WHITE, { 0, 1.165, -1.075 }, { 0.37, 0.18, 0.34 })
	for _, s in { -1, 1 } do
		put.On("Astuto") -- a pálpebra de quem está aprontando
		put.Ball(NIGHT, { s * 0.35, 1.74, -1.17 }, { 0.5, 0.2, 0.32 }, { 0, s * -20, s * -14 })
		put.On("Pisca")
		put.Ball(NIGHT, { s * 0.35, 1.57, -1.19 }, { 0.48, 0.48, 0.28 }, { 0, s * -20, 0 })
	end
	put.On("Rabo") -- o fio de extensão, com a tomada na ponta
	put.Ball(NIGHT, { 0, 0.84, 0.6 }, { 0.24, 0.24, 0.24 })
	put.Ball(ORANGE, { 0, 0.97, 0.82 }, { 0.18, 0.18, 0.5 }, { -42, 0, 0 })
	put.Ball(ORANGE, { 0, 1.33, 0.95 }, { 0.18, 0.64, 0.18 })
	put.Ball(ORANGE, { 0, 1.74, 0.94 }, { 0.18, 0.5, 0.2 }, { 12, 0, 0 })
	put.Ball(NIGHT, { 0, 1.97, 1.2 }, { 0.3, 0.3, 0.42 })
	for _, s in { -1, 1 } do
		put.Rod(GOLD, { s * 0.065, 2, 1.45 }, "Z", 0.22, 0.06)
	end
	put.On("Chave")
	put.Rod(GOLD, { 0, 1.38, 0.085 }, "Y", 0.3, 0.1)
	for _, s in { -1, 1 } do
		put.Ball(GOLD, { s * 0.2, 1.65, 0.085 }, { 0.44, 0.46, 0.12 })
	end
end

built.CaixaGato = function(put)
	put.On("Caixa")
	put.Box(GRAY, { 0, 0, -0.04 }, { 2.24, 2.34, 0.08 })
	for _, s in { -1, 1 } do
		put.Box(GRAY, { s * 1.05, 0, -0.36 }, { 0.14, 2.3, 0.6 })
		put.Box(GRAY, { 0, s * 1.1, -0.36 }, { 2.2, 0.14, 0.6 })
	end
	put.Box(GRAY, { 0, 1.24, -0.52 }, { 2.62, 0.14, 1.12 }, { -8, 0, 0 }) -- a telhinha
	put.Rod(STEEL, { -0.55, 1.62, -0.34 }, "Y", 0.9, 0.28)
	put.Rod(NIGHT, { 1.16, -0.5, -0.35 }, "X", 0.24, 0.4)
	put.On("Fundo")
	put.Box(NIGHT, { 0, 0, -0.1 }, { 1.98, 2.08, 0.08 })
	for i, color in { 0xE8304A, 0x2F7FF0, GOLD } do
		put.Rod(color, { -0.66 + 0.42 * i, 0, -0.18 }, "Y", 1.7, 0.1)
	end
	put.On("Porta") -- quatro tábuas em volta do buraco, com o aro cor de laranja
	for _, s in { -1, 1 } do
		put.Box(BOARD, { s * 0.99, 0, -0.78 }, { 0.32, 2.4, 0.18 })
	end
	put.Box(BOARD, { 0, 1.08, -0.78 }, { 1.68, 0.24, 0.18 })
	put.Box(BOARD, { 0, -0.94, -0.78 }, { 1.68, 0.52, 0.18 })
	for i = 1, 14 do
		local a = i * 2 * math.pi / 14
		put.Ball(ORANGE, { 0.86 * math.cos(a), 0.17 + 0.86 * math.sin(a), -0.87 }, { 0.42, 0.2, 0.2 }, { 0, 0, math.deg(a) + 90 })
	end
	put.Ball(WHITE, { -0.72, -0.84, -0.88 }, { 0.38, 0.38, 0.12 })
	put.Ball(YELLOW, { 0.72, -0.84, -0.88 }, { 0.38, 0.36, 0.1 })
	for _, y in { -0.72, 0.72 } do
		put.Rod(STEEL, { 1.14, y, -0.7 }, "Y", 0.34, 0.15)
	end
end

built.PataGato = function(put)
	put.On("Pata")
	put.Ball(CREAM, { 0, -0.2, 0 }, { 1.16, 0.96, 0.2 })
	put.Ball(NIGHT, { 0, -0.2, -0.1 }, { 0.98, 0.8, 0.26 })
	for _, toe in { { -0.5, 0.2, 24 }, { -0.19, 0.48, 8 }, { 0.19, 0.48, -8 }, { 0.5, 0.2, -24 } } do
		put.Ball(CREAM, { toe[1], toe[2], 0 }, { 0.4, 0.5, 0.2 }, { 0, 0, toe[3] })
		put.Ball(NIGHT, { toe[1], toe[2], -0.09 }, { 0.27, 0.36, 0.24 }, { 0, 0, toe[3] })
	end
	for i = 1, 10 do
		local a = i * 2 * math.pi / 10
		put.Ball(ORANGE, { 0.26 * math.cos(a), -0.2 + 0.26 * math.sin(a), -0.225 }, { 0.2, 0.13, 0.12 }, { 0, 0, math.deg(a) + 90 })
	end
end

built.NotaFio = function(put)
	put.On("Nota")
	put.Ball(ORANGE, { 0, 0, 0 }, { 0.98, 0.98, 1.9 })
	for _, s in { -1, 1 } do
		put.Ball(ORANGE, { 0, 0, s * 0.72 }, { 0.6, 0.6, 0.9 })
		put.Box(GREEN, { s * 0.5, -0.1, 0 }, { 0.08, 0.16, 1.12 })
	end
	put.Rod(GREEN, { 0, 0.04, 0 }, "Z", 1.12, 1.08)
	put.Rod(PALE, { 0, 0.06, 0 }, "Z", 0.8, 1.09)
	put.Rod(GOLD, { 0, 0.58, 0 }, "Y", 0.08, 0.44)
end

built.TenisAsa = function(put)
	put.On("Tenis")
	put.Box(CREAM, { 0, 0.24, -0.12 }, { 1.5, 0.48, 2.9 }) -- a sola, redonda nas pontas
	put.Rod(CREAM, { 0, 0.24, -1.26 }, "Y", 0.5, 1.6)
	put.Rod(CREAM, { 0, 0.24, 0.82 }, "Y", 0.5, 1.42)
	for i = 0, 5 do -- a onda da avenida, em volta dela
		for _, s in { -1, 1 } do
			put.Ball(NIGHT, { s * 0.74, 0.26, -1.4 + 0.5 * i }, { 0.16, 0.16, 0.56 }, { if i % 2 == 0 then 20 else -20, 0, 0 })
		end
	end
	put.Ball(LIGHT, { 0, 0.62, -1.24 }, { 1.5, 0.96, 1.4 }) -- a biqueira
	put.Ball(GOLD, { 0, 0.86, -0.42 }, { 1.46, 1.3, 2.2 })
	put.Ball(GOLD, { 0, 0.96, 0.5 }, { 1.4, 1.5, 1.8 })
	put.Ball(DEEP, { 0, 0.72, 1.02 }, { 1.24, 0.8, 0.84 })
	put.Rod(GOLD, { 0, 1.62, 0.44 }, "Y", 1, 1.26)
	put.Ball(LIGHT, { 0, 2.26, 0.44 }, { 1.52, 0.4, 1.9 }) -- a gola fofa
	put.Ball(NIGHT, { 0, 2.36, 0.46 }, { 1.06, 0.28, 1.4 })
	put.Ball(GOLD, { 0, 2.36, -0.62 }, { 0.92, 1.24, 0.3 }, { 14, 0, 0 }) -- a língua, com a máscara
	put.Ball(NIGHT, { 0, 2.6, -0.78 }, { 0.72, 0.32, 0.16 }, { 14, 0, 0 })
	for _, s in { -1, 1 } do
		put.Ball(WHITE, { s * 0.16, 2.6, -0.85 }, { 0.17, 0.12, 0.08 })
		put.Ball(WHITE, { s * 0.3, 2.06, -0.86 }, { 0.5, 0.26, 0.16 }, { 0, 0, s * 14 }) -- o laço
		for i = 0, 2 do -- a onda gorda do lado
			put.Ball(NIGHT, { s * (0.7 - 0.02 * i), 0.94 + 0.06 * i, -0.66 + 0.62 * i }, { 0.16, 0.2, 0.74 }, { if i % 2 == 0 then 20 else -20, 0, 0 })
		end
	end
	for i = 0, 3 do
		put.Rod(WHITE, { 0, 1.22 + 0.2 * i, -1.2 + 0.2 * i }, "X", 0.84, 0.15)
	end
	for _, side in { { "AsaE", -1 }, { "AsaD", 1 } } do
		local s = side[2] :: number
		put.On(side[1] :: string)
		for _, feather in { { 58, 2.3 }, { 39, 2.1 }, { 20, 1.75 }, { 1, 1.3 } } do
			local a, long = math.rad(feather[1]), feather[2]
			put.Ball(WHITE, { s * (0.7 + 0.15 * long), 1.62 + math.sin(a) * long * 0.55, 0.62 + math.cos(a) * long * 0.55 }, { 0.16, 0.52, long }, { -feather[1], s * 15, 0 })
		end
		put.Ball(LIGHT, { s * 0.78, 1.64, 0.64 }, { 0.26, 0.48, 0.48 })
	end
end

built.PegadaOuro = function(put)
	put.On("Pegada")
	for _, s in { -1, 1 } do -- dois gomos na frente e um no calcanhar
		put.Ball(GOLD, { s * 0.2, -0.015, -0.32 }, { 0.36, 0.11, 0.84 }, { 0, s * -7, 0 })
	end
	put.Ball(GOLD, { 0, -0.015, -0.34 }, { 0.44, 0.11, 1 })
	put.Ball(GOLD, { 0, -0.015, 0.5 }, { 0.5, 0.11, 0.52 })
	for _, z in { -0.52, -0.24, 0.5 } do
		put.Ball(LIGHT, { 0, 0.05, z }, { 0.42, 0.04, 0.09 })
	end
end

local cache: { [string]: { MalaLook.Piece } } = {}

function DisputeLook.Get(name: string): { MalaLook.Piece }?
	if not cache[name] and built[name] then
		local out, put = MalaLook.Maker()
		built[name](put)
		cache[name] = out
	end
	return cache[name]
end

function DisputeLook.Names(): { string }
	local out = {}
	for name in built do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

return DisputeLook
