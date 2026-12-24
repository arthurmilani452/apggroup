-- Viatura da polícia (fase 3, parte C, Task 3): a conta pura do giroflex que pisca (WorldLife, atributo Siren) no
-- Shared/WorldLifeRules: qual dos dois (atributo Color 1 vermelho, 2 azul) está aceso no instante t, trocando a cada
-- Config.Police.Post.Flash s, e as cores do Config.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WorldLifeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P = Config.Police.Post

	t.eq(P.Flash, 0.5, "troca a cada meio segundo")
	t.eq(P.Light, 9, "alcance da luz")
	t.eq(#P.Colors, 2, "vermelho e azul")
	t.eq(P.Colors[1][1], 255, "o 1 é vermelho")
	t.eq(P.Colors[2][3], 255, "o 2 é azul")

	t.eq(R.SirenLit(0, P.Flash), 1, "começa no 1")
	t.eq(R.SirenLit(0.49, P.Flash), 1, "o 1 até 0,5 s")
	t.eq(R.SirenLit(0.5, P.Flash), 2, "o 2 aos 0,5 s")
	t.eq(R.SirenLit(0.99, P.Flash), 2, "o 2 até 1 s")
	t.eq(R.SirenLit(1, P.Flash), 1, "volta ao 1")
	t.eq(R.SirenLit(1000.25, P.Flash), 1, "o tempo do servidor é grande: a conta é pelo resto")
	t.eq(R.SirenLit(1000.75, P.Flash), 2, "idem, na outra metade")
	t.eq(R.SirenLit(-0.25, P.Flash), 2, "antes do zero: a metade de antes")
	-- de que lado é a peça: o atributo Color (os blocos) ou o sufixo do nome (o modelo do Blender)
	t.eq(R.SirenSide("Giroflex", 1), 1, "blocos: Color 1")
	t.eq(R.SirenSide("Giroflex", 2), 2, "blocos: Color 2")
	t.eq(R.SirenSide("Giroflex_FF2828", nil), 1, "modelo: vermelho é o 1")
	t.eq(R.SirenSide("Giroflex_285AFF", nil), 2, "modelo: azul é o 2")
	t.eq(R.SirenSide("Giroflex_285AFF_Neon", nil), 2, "modelo: com o material depois")
	t.eq(R.SirenSide("Giroflex_285AFF", 1), 1, "o atributo vale mais que o nome")
	t.eq(R.SirenSide("Giroflex", nil), nil, "sem cor nenhuma: ignora")
	t.eq(R.SirenSide("Giroflex_00FF00", nil), nil, "cor desconhecida: ignora")
	t.eq(R.SirenSide("Giroflexa", 1), 1, "prefixo Giroflex")
	t.eq(R.SirenSide("CarBody", 1), nil, "outra peça: ignora")
	t.eq(R.SirenLit(3, 0), 1, "Flash zero não divide por zero")
end
