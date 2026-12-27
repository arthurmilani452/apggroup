--[[
	DisputeLook: a DISPUTA (a coroa, o gato da máquina e o tênis de ouro) em peças simples (bola, bloco e cilindro), para quando o modelo ainda não
	está no jogo (ID 0 no Config.Models). Puro: só números. O quadro, as medidas e os rótulos são os dos modelos do Blender (art/blender/Disputa.py);
	quem monta é o MalaModel, igual às peças do MalaLook.
	  • DisputeLook.Get(name) -> { MalaLook.Piece } ou nil
	CoroaAvenida: a origem no meio do pé, a frente é -Z (a outra máscara olha para trás). CoroaCabeca: a mesma, pequena, para a cabeça.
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
