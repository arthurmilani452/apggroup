-- Rua com mais detalhe (fase 3, Task 32; spec A.9 item 8): a conta pura do semáforo da Vida no mapa (WorldLife, atributo
-- Traffic) no Shared/WorldLifeRules: que lâmpada está acesa no instante t. Cada fase (o "anda" e o "para") dura Phase s
-- (Config.WorldLife.Traffic: troca a cada 6 s) e os últimos Yellow s do "anda" são o amarelo (2 s): verde 4 s, amarelo 2 s,
-- vermelho 6 s. Os dois semáforos de uma faixa (um em cada lado da avenida, cada um olhando o trânsito que chega nele) ficam
-- na mesma fase (o mesmo Traffic): numa faixa no meio da quadra, os carros dos dois sentidos param juntos para o pedestre
-- atravessar. A fase 1 é a 0 meio ciclo depois (uma faixa pode andar desencontrada de outra).
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WorldLifeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local T = Config.WorldLife.Traffic

	-- o Config: troca a cada 6 s, com 2 s de amarelo (o brief)
	t.check(T ~= nil, "Config.WorldLife.Traffic")
	t.eq(T.Phase, 6, "cada fase dura 6 s")
	t.eq(T.Yellow, 2, "2 s de amarelo")
	t.check(T.Dim > 0 and T.Dim < 0.5, "a lâmpada apagada fica escura, mas ainda se vê a cor")

	-- a sequência do semáforo 0: verde, amarelo, vermelho e de novo
	local function at(s, half)
		return R.TrafficLamp(s, half, T)
	end
	t.eq(at(0, 0), "Verde", "começa no verde")
	t.eq(at(3.99, 0), "Verde", "verde até 4 s")
	t.eq(at(4, 0), "Amarelo", "amarelo aos 4 s")
	t.eq(at(5.99, 0), "Amarelo", "amarelo até 6 s")
	t.eq(at(6, 0), "Vermelho", "vermelho aos 6 s")
	t.eq(at(11.99, 0), "Vermelho", "vermelho até 12 s")
	t.eq(at(12, 0), "Verde", "o ciclo de 12 s recomeça no verde")
	t.eq(at(12 * 1000 + 5, 0), "Amarelo", "o tempo do servidor é grande: a conta é pelo resto do ciclo")
	t.eq(at(-1, 0), "Vermelho", "antes do zero: o fim do ciclo de antes")

	-- quanto tempo cada cor fica acesa no ciclo, contando de 0,01 em 0,01 s
	local count = { Verde = 0, Amarelo = 0, Vermelho = 0 }
	local changes, last = 0, at(0, 0)
	for i = 0, 1199 do
		local lamp = at(i / 100, 0)
		count[lamp] += 1
		if lamp ~= last then
			changes += 1
			last = lamp
		end
	end
	t.eq(count.Verde, 400, "verde 4 s")
	t.eq(count.Amarelo, 200, "amarelo 2 s")
	t.eq(count.Vermelho, 600, "vermelho 6 s")
	t.eq(changes, 2, "dentro de um ciclo: verde -> amarelo -> vermelho")

	-- os dois da faixa, na mesma fase, mostram a mesma cor o tempo todo (os carros dos dois sentidos param juntos)
	for i = 0, 2399 do
		local s = i / 100
		t.eq(at(s, 0), at(s, 0 + 2), "a mesma fase, a mesma cor (" .. s .. " s)")
	end
	-- a fase 1 é a 0 meio ciclo (Phase s) depois: anda quando a 0 para
	for i = 0, 2399 do
		local s = i / 100
		t.eq(at(s, 1), at(s + T.Phase, 0), "a fase 1 é a 0 deslocada de Phase (" .. s .. " s)")
		t.check((at(s, 0) == "Vermelho") ~= (at(s, 1) == "Vermelho"), "fases 0 e 1: uma anda, a outra para (" .. s .. " s)")
	end
	t.eq(at(0, 1), "Vermelho", "a fase 1 começa no vermelho")
	t.eq(at(6, 1), "Verde", "e abre quando a 0 fecha")

	-- só uma lâmpada por vez, sempre uma das três
	for i = 0, 300 do
		local lamp = at(i * 0.137, i % 2)
		t.check(lamp == "Verde" or lamp == "Amarelo" or lamp == "Vermelho", "uma das três")
	end
end
