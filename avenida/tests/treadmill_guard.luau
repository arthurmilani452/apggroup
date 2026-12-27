-- O corpo dos guardiões das esteiras (EsteiraGuarda<n>, atrás do arco), para os testes dos mini-jogos e do quadro: até que x ele chega, medido nas dez
-- primeiras, a pior de todas em cada casa. Uma linha por stud de altura, a partir de 1; uma coluna por meio stud para o lado, a partir do meio (de 0 a 1,
-- em 8 a 10, é o focinho do Boitatá). O tucano olha para a esquerda dele: o bico passa de tudo, só daquele lado, de 8 a 13 de altura
--   Guard.Reach(y, z) -> x                     nada do guardião passa desse x ali
--   Guard.Free(x, y, z) -> boolean             o ponto está fora do corpo dele
--   Guard.Hidden(olho, x, y, z, folga?, sem bico?)   a linha do olho { x, y, z } até o ponto passa por dentro dele? folga = o fim da linha, que é a
--                                              própria coisa; um fiapo (menos de 0,3) não conta, porque cada casa da tabela é a pior ponta de meio stud;
--                                              sem bico = todos menos o tucano (só para o que fica à esquerda dele)
local GUARD = {
	{ -4, -4, -4, -4, -4, 5, 5, 5, 4.6, 4.2, 4, 0 },
	{ -4.8, -3.8, -3.8, -3.8, -4.8, 4.4, 4.4, 4.4, 3.4, 3.2, -4, -99 },
	{ -3.8, -3.8, -3.8, -4, -4.8, 3.2, 3.4, 3.4, 2, 1.6, -5, -99 },
	{ -3.8, -4, -4, -4, -1.8, 1, 1.2, 1.2, 0.4, -0.2, -5.2, -99 },
	{ -4.6, -4.6, -4.6, -4.6, -4.6, -1, -0.8, -0.6, -0.8, -1.4, -3.8, -99 },
	{ -4.6, -4.6, -4.6, -4.6, -4.4, -2.4, -2.2, -2, -2.2, -2.4, -3.8, -99 },
	{ -0.6, -0.6, -1.8, -3.2, -3.6, -3.4, -3, -3, -3, -3.2, -4.4, -99 },
	{ 0.8, -0.4, -0.6, -0.8, -2, -2.4, -2.6, -3, -3.2, -3.2, -3.6, -4.2 },
	{ 1.6, 1.8, -0.2, -0.8, -2.2, -2.2, -2.4, -2.6, -3.2, -3.2, -3.6, -4 },
	{ 0.2, 0.2, -0.2, -1, -2.2, -2.2, -2.6, -3, -3.4, -3.4, -3.8, -4.4 },
	{ -0.8, -1.2, -1.4, -1.8, -2.4, -2.6, -3, -4.2, -4.2, -4.2, -6.6, -6.8 },
	{ -2.2, -1.6, -1.6, -2, -2.6, -2.8, -3.8, -4.4, -4.6, -4.6, -4.8, -6.8 },
	{ -2.8, -2.8, -3.2, -3.8, -3.4, -3.6, -4, -4.2, -4.6, -4.6, -4.8, -6.8 },
	{ -2.8, -3.6, -3.4, -4.2, -4.6, -4.6, -4.8, -4.8, -4.8, -4.8, -6, -6 },
	{ -4.6, -3.8, -4, -5.8, -5.6, -6.6, -5.8, -5.8, -5.4, -5.2, -6.2, -6 },
}
local BEAK = {
	[8] = { 0.8, -0.4, -0.6, -0.8, -0.8, 0, 0.6, 1.4, 1.8, 1.8, -3.6, -4.2 }, [9] = { 1.6, 1.8, -0.2, -0.8, -0.4, 0.4, 1.2, 2, 2.2, 2.6, 2.6, -4 }, [10] = { 0.2, 0.2, -0.2, -0.2, 0.4, 1, 1.4, 2, 2.2, 2.4, 2.4, -4.4 },
	[11] = { -0.8, -1.2, -0.8, -0.2, 0.4, 1, 1.6, 2, 2.2, 2.2, 1.8, -6.8 }, [12] = { -2.2, -1.4, -1, -0.2, 0.2, 0.6, 0.8, 1, 0.8, -4.6, -4.8, -6.8 }, [13] = { -2.8, -2.8, -2.4, -1.6, -1.6, -1.8, -4, -4.2, -4.6, -4.6, -4.8, -6.8 },
}

local Guard = {}

function Guard.Reach(y, z)
	local high = math.floor(y)
	local row = if z > 0 then BEAK[high] or GUARD[high] else GUARD[high]
	return row and row[math.floor(math.abs(z) * 2) + 1] or -99
end

-- esse ponto está fora do corpo de todos? Para os lados ele vai até 5,6; de 8 de altura para cima (as asas e os galhos), até 7,2
function Guard.Free(x, y, z)
	return x > Guard.Reach(y, z) or math.abs(z) > (if y < 8 then 5.6 else 7.2)
end

function Guard.Hidden(eye, x, y, z, slack, beakless)
	local dx, dy, dz = x - eye[1], y - eye[2], z - eye[3]
	local far, inside = math.sqrt(dx * dx + dy * dy + dz * dz), 0
	for s = 0, far - (slack or 0.3), 0.1 do
		local u = s / far
		inside += if eye[1] + dx * u < Guard.Reach(eye[2] + dy * u, (eye[3] + dz * u) * (if beakless then -1 else 1)) then 1 else 0
	end
	return inside > 3
end

return Guard
