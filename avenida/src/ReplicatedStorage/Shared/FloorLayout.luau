--[[
	FloorLayout (ModuleScript em ReplicatedStorage > Shared): as salas dos ANDARES POR DENTRO (Shared/FloorBook). Puro, só números: é o CONTRATO entre o cenário
	(Blender), o servidor (Game/Floors, a colisão) e a tela (HomeInside, FloorLift, FloorPile).

	O MODELO DE CADA ANDAR (opcional: sem ele a tela monta a sala simples do Shared/FloorRooms): AndarDentro2 (Pedra), AndarDentro3 (Ferro), AndarDentro4 (Aço),
	AndarDentro5 (Ouro), AndarDentro6 (Esmeralda), AndarDentro7 (Rubi) e AndarDentro8 (Diamante). O número é o do minério no LevelBook.Ores.
	  • 1 unidade = 1 stud, Y para cima, com a peça Pivot na ORIGEM: o meio do vão da porta do elevador, no piso, na face de dentro da parede da frente (z = 0). A sala
	    vai para -Z: quem sai do elevador olha para -Z. X = os lados. É o mesmo jeito do CasaDentro<n>.
	  • Room = as faces de dentro das paredes, do piso (y = 0) e do teto (y = H). A colisão é a do servidor, reta: enfeite pode encostar nas paredes até Deep studs, mas
	    nada pode ficar entre o elevador e o pedestal, nem a menos de Around studs do meio dele.
	  • A parede da frente (z de 0 para fora) tem um buraco de Lift.W x Lift.H, do piso para cima, no meio (x = 0): ali a tela põe o elevador, igual em todos os andares.
	  • Pedestal: a tela põe o monte (que cresce) em cima dele e a plaquinha com o nome e quanto está cheio na frente (+Z), então o modelo NÃO traz o monte nem a placa. O
	    pedestal é do modelo: redondo, raio até R, tampo em y = Top. Fica no meio da sala.
	  • Nomes que a tela conhece (os mesmos do CasaDentro): Frente_ (a parede do elevador, que some com a câmera atrás dela), Gira_, Girax_, Giraz_, Balanca_ e Pisca_ (se
	    mexem), Luz_ (lâmpada: apaga na invasão), Ceu_ (nunca some). As outras paredes e o teto somem sozinhos, pelo lugar.
	  • Janela, nicho e cúpula podem ir até 9 studs para fora da sala (a casca escura fica a Shell). O que é chapado e olha para dentro (Casca_, no AndaresDentro.py) pode
	    ser uma malha só na sala inteira: por trás não se desenha.
	  • Cores: o tom do minério (LevelBook.Ores[n].Tone) com neutros. Nada estourado: _Neon só em lâmpada pequena. Até umas 6.000 faces por sala (celular fraco).
	  • As lâmpadas de verdade são as de Lights, aqui; o modelo só tem o desenho delas. Mudou o modelo de lugar, mude aqui.
]]
return {
	-- onde fica cada sala, no quadro do salão da mesma casa (Shared/HomeLayout): (0, First + (andar - 2) x Step, Z). Bem acima do teto do salão (20) e do céu pintado dele,
	-- com 46 studs livres entre um andar e outro: ninguém vê ninguém. O X e o Z continuam dentro do terreno (a zona, a distância até a base)
	First = 120, Step = 60, Z = -8,
	Room = { X0 = -18, X1 = 18, Z0 = -28, Z1 = 0, H = 14 },
	Deep = 2.4, Around = 5.5,
	Enter = { 0, -4.6 }, -- { x, z } de quem saiu do elevador, olhando para -Z (e, no salão, a mesma distância da porta dele)
	-- o elevador, no quadro dele: a origem no meio do vão, no piso; -Z = para onde a porta olha (a sala); +Z = a cabine. No andar o quadro é o da sala. No salão é o do
	-- HomeLayout.Lift. W, H = a moldura; D = a fundura da cabine; Door = o vão; Leaf = onde fica a folha da porta (z) e a grossura dela; Front = quanto o friso sai da parede
	Lift = { W = 6, H = 10.6, D = 3.3, Door = { W = 4, H = 8 }, Leaf = { 0.5, 0.3 }, Front = 0.2 },
	-- o pedestal do monte: o meio dele, o raio, a altura do tampo e as caixas que seguram o corpo { largura, fundo } (uma cruz: ele é redondo). Tall = até onde elas sobem
	Pedestal = { X = 0, Z = -15, R = 3.4, Top = 1.5, Tall = 7, Body = { { 6, 4.2 }, { 4.2, 6 } } },
	-- as lâmpadas, sem sombra: { x, y, z, alcance, brilho }. A cor é a do minério misturada com a luz quente (FloorRooms.Lights)
	Lights = { { 0, 10.5, -13.5, 28, 1.15 }, { -13, 8.6, -8, 18, 0.7 }, { 13, 8.6, -8, 18, 0.7 }, { -12, 8.6, -22, 18, 0.7 }, { 12, 8.6, -22, 18, 0.7 }, { 0, 7, -3, 14, 0.6 } },
	-- a luz do dia lá dentro, a mesma em todos os andares: noite calma, para o monte ser o que mais aparece (o formato do Config.Home.Worlds)
	World = {
		Clock = 22.4, Brightness = 0.9, Ambient = { 124, 120, 128 }, Outdoor = { 92, 92, 104 }, Shift = { 255, 232, 200 },
		Air = { Density = 0.2, Haze = 0, Glare = 0, Offset = 0, Color = { 60, 60, 78 }, Decay = { 30, 30, 44 } },
		Grade = { Tint = { 255, 250, 242 }, Saturation = 0.1, Contrast = 0.08, Brightness = 0 }, Bloom = 0.15, Glow = 0.7,
		Lamp = { 255, 226, 180 }, Sound = "som_nobre", Volume = 0.3, Speed = 0.8, Muffle = { -20, -8 },
	},
	Shell = 26, -- a casca escura em volta da sala, tantos studs para fora: com a câmera atrás de uma parede, no lugar do céu aparece ela
	Zoom = 20, -- lá em cima a câmera não passa de tantos studs
}
