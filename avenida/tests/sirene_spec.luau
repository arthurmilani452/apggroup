-- Viatura da polícia (fase 3, parte C, Task 3): a conta pura do giroflex que pisca (WorldLife, atributo Siren) no
-- Shared/WorldLifeRules: qual dos dois (atributo Color 1 vermelho, 2 azul) está aceso no instante t, trocando a cada
-- Config.Police.Post.Flash s, e as cores do Config.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WorldLifeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P = Config.Police.Post

	t.eq(P.Flash, 0.5, "troca a cada meio segundo")
	t.eq(P.Light, 6, "alcance da luz")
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
	t.eq(R.SirenLit(3, 0), 1, "Flash zero não divide por zero")
end
