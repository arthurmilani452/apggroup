-- O corpo das esteiras com tema (EsteiraTema<n>: o arco, os corrimãos e o enfeite), para os testes dos mini-jogos e do quadro: até que x ele chega, medido nos
-- .fbx das esteiras 1, 2, 3, 5, 6, 7, 11, 12, 13, 14, 15 (as que já existem), a pior de todas em cada casa, dos dois lados. Uma linha por stud de altura, a partir
-- de 1; uma coluna por meio stud para o lado, a partir do meio; onde a linha acaba não tem nada. A lona, os trilhos e o tampo não contam
--   Body.Reach(y, z) -> x                     nada delas passa desse x ali
--   Body.Free(x, y, z) -> boolean             o ponto está fora do corpo delas
--   Body.Hidden(olho, x, y, z, folga?)        a linha do olho { x, y, z } até o ponto passa por dentro dele? folga = o fim da linha, que é a própria coisa;
--                                              um fiapo (menos de 0,3) não conta, porque cada casa da tabela é a pior ponta de meio stud
--                                              os corrimãos ficam de fora: o que eles tapam é medido na forma de verdade, esteira por esteira, no tests/test_minijogos.py
local REACH = {
	{ -4, -4, -3.6, -3.6, 5.2, 5.4, 5.4, 6, 5.6, 5.4, 4.8, 4.4 },
	{ -4.2, -3.6, -3.6, -3.6, 4.6, 5.8, 5.8, 5.8, 5.6, 5.4, 4.4, 0.8 },
	{ -3.8, -3.8, -4, -4, 5.2, 5.8, 5.8, 5.8, 4.6, -1.8, -4, -4.4 },
	{ -4, -4, -4, -4, -4.6, 1.4, 4.8, 4.8, -2.6, -2.6, -4.2, -4.4 },
	{ -4.6, -4.6, -4.6, -4.6, -4.6, -1.8, -1.6, -1.8, -2.6, -2.6, -4, -5.6 },
	{ -4.6, -4.6, -4.6, -4.6, -4.4, -3.4, -3.4, -3.4, -2.8, -2.8, -3.4, -3.4, -3.6, -4, -4.8 },
	{ -3.6, -4, -4, -3.6, -4.2, -3.8, -3.8, -2.4, -2.4, -2.4, -3.4, -3.4, -3.4, -4, -4.6, -5 },
	{ -3.6, -3.6, -3.4, -3.6, -4, -2.4, -2.4, -2.4, -2.4, -2.6, -3.6, -3.8, -4, -4.2, -4.2, -4.4, -5 },
	{ -3.4, -3.4, -2.4, -2.2, -2.4, -2.4, -2.4, -2.4, -3.2, -3.2, -3.6, -4, -4.2, -4, -4, -4.2, -5, -5.2 },
	{ -3.4, -3.6, -2, -1.6, -1.6, -1.6, -2.6, -3.4, -3.4, -3.4, -3.6, -3.8, -3.8, -4.2, -4.2, -4.4 },
	{ -0.8, -0.8, -0.8, -1.2, -1.6, -1.6, -2.2, -2.6, -3.2, -3.6, -3.6, -3.8, -3.8, -3.8, -4.2, -4.6 },
	{ -1.2, -0.8, -0.8, -0.8, -1, -1.2, -1.4, -3, -3.2, -3, -3.2, -4.2, -4, -4, -4, -4.2 },
	{ -2.2, -2.2, -2.2, -1.8, -1.8, -1.4, -1.4, -1.6, -1.6, -2, -3.2, -3, -3, -3, -3, -4.2, -4.6 },
	{ -2.4, -2.4, -2.4, -2.4, -2.4, -0.6, -0.8, -1, -1.6, -2.6, -4.4, -3.8, -3.8, -3, -3, -3, -3 },
	{ -3, 0, -0.2, -0.2, -0.2, -0.4, -2.4, -2.6, -4.2, -3.8, -4, -4.8, -4.8, -4.6, -4.4, -3.8, -3.8 },
	{ -0.2, 0.2, 0.2, -0.2, -1, -1.2, -2.4, -2.4, -2.4, -2.6, -4.8, -5, -5, -4.8, -4.8, -4.8, -4.8 },
}

local Body = {}

function Body.Reach(y, z)
	local row = REACH[math.floor(y)]
	return row and row[math.floor(math.abs(z) * 2) + 1] or -99
end

function Body.Free(x, y, z)
	return x > Body.Reach(y, z)
end

function Body.Hidden(eye, x, y, z, slack)
	local dx, dy, dz = x - eye[1], y - eye[2], z - eye[3]
	local far, inside = math.sqrt(dx * dx + dy * dy + dz * dz), 0
	for s = 0, far - (slack or 0.3), 0.1 do
		local u = s / far
		local py, pz = eye[2] + dy * u, eye[3] + dz * u
		if not (py < 5 and math.abs(pz) >= 2) then -- os corrimãos são finos e aqui contariam como parede
			inside += if eye[1] + dx * u < Body.Reach(py, pz) then 1 else 0
		end
	end
	return inside > 3
end

return Body
