--[[
	GiftLook: as medidas do pombo-correio e das doze embalagens dos presentes do dia (os modelos do art/blender/Pacotes.py). ESCRITO PELO
	art/blender/pacotes_juntas.py: não mexa à mão. Puro: só números, no quadro do modelo (a origem no chão; a frente para -Z; a esquerda dele em -X; studs e graus).
	  Packs[n]: Name = o modelo · Joints = onde cada rótulo gira · Open (e Open2, a segunda aba) = { eixo x, y, z, graus }: a dobradiça · Fly = a tampa voa e
	  Rest = onde ela cai { x, y, z, graus em X, Y e Z } · Swap = a trouxa: a Tampa some e o Dentro (o pano aberto) aparece no lugar · Hook = o alto do laço da
	  corda · Mouth = de onde sai o prêmio · Top = onde o pombo pousa · Joke = até onde a piada (o Dentro) sobe · Box = a caixa dela
	  Bird: Joints, Fold e Salute = os giros da asa guardada e da continência, na ordem { eixo, graus } · Jaw, Lids = o bico e as pálpebras abertos · Grip = onde os pés seguram
	  GiftLook.Get(nome) -> peças simples (como as do MalaLook), para quando o modelo não está no jogo
]]
local GiftLook = {}

GiftLook.Bird = {
	Name = "PomboCorreio", Jaw = -34, Lids = 64, Grip = { 0, 0.02, -0.06 },
	Joints = {
		AsaD = { 0.496, 1.04, -0.192 }, AsaE = { -0.496, 1.04, -0.192 }, Bico = { 0, 1.416, -0.824 }, Cabeca = { 0, 1.264, -0.448 },
		Corpo = { 0, 0.76, 0 }, OlhoD = { 0.134, 1.584, -0.604 }, OlhoE = { -0.137, 1.585, -0.608 }, PeD = { 0.232, 0.336, 0.016 },
		PeE = { -0.232, 0.336, 0.016 }, PontaD = { 1.04, 1.088, -0.16 }, PontaE = { -1.04, 1.088, -0.16 }, Rabo = { 0, 0.88, 0.64 },
		Solto = { -0.544, 0.784, -0.416 },
	},
	Fold = {
		AsaD = { { "Y", -6 }, { "X", -23 }, { "Z", -68 } },
		AsaE = { { "Y", 6 }, { "X", -23 }, { "Z", 68 } },
		PontaD = { { "X", 16 }, { "Z", -7 }, { "Y", -84 } },
		PontaE = { { "X", 16 }, { "Z", 7 }, { "Y", 84 } },
	},
	Salute = { AsaD = { { "Y", 45 }, { "X", 18 }, { "Z", 19 } }, PontaD = { { "X", 26 }, { "Z", 49 }, { "Y", 101 } } },
	Simple = {
		{ "Corpo", 0x7F97C6, "Ball", { 0, 0.738, 0.191 }, { 1.31, 0.882, 1.186 } },
		{ "Corpo", 0xE3E9F6, "Ball", { 0, 0.597, -0.121 }, { 1.31, 0.821, 1.329 } },
		{ "Corpo", 0x8B5BCB, "Ball", { 0, 0.916, -0.492 }, { 1.061, 0.609, 0.692 } },
		{ "Corpo", 0x2DB48C, "Ball", { 0, 1.101, -0.491 }, { 0.889, 0.326, 0.694 } },
		{ "Cabeca", 0x7F97C6, "Ball", { 0, 1.58, -0.432 }, { 0.991, 0.824, 1.088 } },
		{ "Cabeca", 0x243873, "Ball", { 0.049, 1.964, -0.43 }, { 1.175, 0.587, 1.076 } },
		{ "Cabeca", 0xFF8B2B, "Ball", { -0.001, 1.551, -1.052 }, { 0.734, 0.39, 0.424 } },
		{ "Cabeca", 0xFFF8EC, "Ball", { -0.002, 1.617, -0.894 }, { 0.833, 0.395, 0.315 } },
		{ "AsaE", 0x7F97C6, "Ball", { -0.788, 1.056, -0.088 }, { 0.776, 0.256, 0.503 } },
		{ "AsaD", 0x7F97C6, "Ball", { 0.788, 1.056, -0.088 }, { 0.776, 0.256, 0.503 } },
		{ "PontaE", 0x46568A, "Ball", { -1.385, 1.119, -0.011 }, { 0.618, 0.182, 0.543 } },
		{ "PontaD", 0x46568A, "Ball", { 1.385, 1.119, -0.011 }, { 0.618, 0.182, 0.543 } },
		{ "PeE", 0xFF8B2B, "Ball", { -0.232, 0.203, -0.064 }, { 0.364, 0.394, 0.547 } },
		{ "PeD", 0xFF8B2B, "Ball", { 0.232, 0.203, -0.064 }, { 0.364, 0.394, 0.547 } },
		{ "Rabo", 0x46568A, "Ball", { 0, 0.997, 0.959 }, { 1.052, 0.252, 0.641 } },
		{ "Bico", 0xFF8B2B, "Ball", { 0, 1.375, -1 }, { 0.335, 0.094, 0.4 } },
		{ "Solto", 0xB56E3B, "Block", { -0.564, 0.563, -0.435 }, { 0.486, 0.417, 0.493 } },
	},
}

GiftLook.Packs = {
	{
		Name = "PacPao", Open = { 1, 0, 0, 122 },
		Hook = { 0, 2.6, 0.02 }, Mouth = { 0, 1.8, 0 }, Top = 2.174, Joke = 2.135, Box = { 1.8, 2.2, 1.3 },
		Joints = { Corda = { 0, 2.6, 0.02 }, Dentro = { 0, 1.2, 0 }, Tampa = { 0, 1.8, 0.4 } },
		Simple = {
			{ "Corpo", 0xE0A35A, "Block", { -0.009, 0.938, -0.007 }, { 1.745, 1.877, 1.271 } },
			{ "Corpo", 0xDD8F35, "Ball", { 0.46, 1.929, -0.043 }, { 0.583, 0.615, 0.958 } },
			{ "Tampa", 0xF0C084, "Block", { -0.25, 1.65, -0.12 }, { 0.94, 0.635, 1.04 } },
			{ "Dentro", 0xDD8F35, "Ball", { -0.152, 1.66, 0.013 }, { 0.896, 0.95, 0.659 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.08, 0.02 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.38, 0.02 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacSapato", Fly = true, Rest = { 0.95, 0.62, 1.12, -72, 14, 4 },
		Hook = { 0, 1.62, 0 }, Mouth = { 0, 1, 0 }, Top = 1.02, Joke = 2.277, Box = { 2.45, 1.05, 1.6 },
		Joints = { Corda = { 0, 1.62, 0 }, Dentro = { 0, 0.1, 0 }, Tampa = { 0, 1, 0 } },
		Simple = {
			{ "Corpo", 0x12A79E, "Block", { 0, 0.44, 0 }, { 2.2, 0.88, 1.38 } },
			{ "Tampa", 0xFF7A2F, "Block", { 0, 0.85, 0 }, { 2.389, 0.34, 1.591 } },
			{ "Dentro", 0xF7C53A, "Ball", { 0.311, 1.16, 0.099 }, { 0.795, 1.535, 0.747 } },
			{ "Dentro", 0xA6E34B, "Ball", { 0.088, 1.552, -0.003 }, { 2.125, 1.449, 0.459 }, 0, "Glass" },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.1, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.4, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacBiscoito", Fly = true, Rest = { 1.24, 0.56, 1.06, -66, 24, 8 },
		Hook = { 0, 1.6, 0 }, Mouth = { 0, 0.95, 0 }, Top = 1.013, Joke = 1.326, Box = { 2.1, 1, 2.1 },
		Joints = { Corda = { 0, 1.6, 0 }, Dentro = { 0, 0.2, 0 }, Tampa = { 0, 0.88, 0 } },
		Simple = {
			{ "Corpo", 0x2657D0, "Cylinder", { 0, 0.438, 0 }, { 0.565, 1.93, 1.91 }, 90 },
			{ "Tampa", 0x2657D0, "Cylinder", { 0, 0.727, 0 }, { 0.315, 2.06, 2.039 }, 90 },
			{ "Tampa", 0xFFC634, "Cylinder", { 0, 0.83, 0 }, { 0.11, 2.11, 2.089 }, 90, "Metal" },
			{ "Dentro", 0xF4553A, "Ball", { 0.36, 0.6, 0.107 }, { 0.673, 0.54, 0.666 } },
			{ "Dentro", 0xEF3B52, "Ball", { -0.318, 0.908, -0.248 }, { 0.618, 0.768, 0.394 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.08, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.38, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacSorvete", Fly = true, Rest = { 1.1, 0.68, 1.02, -78, -10, -6 },
		Hook = { 0, 2.12, 0 }, Mouth = { 0, 1.35, 0 }, Top = 1.385, Joke = 2.205, Box = { 2, 1.55, 1.5 },
		Joints = { Corda = { 0, 2.12, 0 }, Dentro = { 0, 0.9, 0 }, Tampa = { 0, 1.4, 0 } },
		Simple = {
			{ "Corpo", 0x6E3B22, "Block", { 0, 0.452, -0.042 }, { 1.62, 0.904, 1.184 } },
			{ "Corpo", 0xFF7FA6, "Block", { 0, 0.744, -0.015 }, { 1.71, 0.679, 1.211 } },
			{ "Corpo", 0xFFE8B8, "Block", { 0, 0.933, -0.002 }, { 1.8, 0.654, 1.264 } },
			{ "Tampa", 0xF2336A, "Block", { 0, 1.285, -0.09 }, { 1.96, 0.29, 1.6 } },
			{ "Dentro", 0x93472A, "Ball", { 0.035, 1.18, -0.039 }, { 1.644, 0.1, 1.065 } },
			{ "Dentro", 0xE0A05A, "Ball", { 0.343, 1.611, 0.125 }, { 0.864, 1.187, 0.669 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.6, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.9, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacPizza", Open = { 1, 0, 0, 108 },
		Hook = { 0, 1.12, 0 }, Mouth = { 0, 0.5, 0 }, Top = 0.561, Joke = 1.321, Box = { 2.45, 0.5, 2.45 },
		Joints = { Corda = { 0, 1.12, 0 }, Dentro = { 0, 0.1, 0 }, Tampa = { 0, 0.4, 1.12 } },
		Simple = {
			{ "Corpo", 0x27A05A, "Block", { 0, 0.18, 0 }, { 2.34, 0.36, 2.34 } },
			{ "Tampa", 0xE5392E, "Block", { 0, 0.414, -0.06 }, { 2.42, 0.228, 2.54 } },
			{ "Tampa", 0xFFCB45, "Cylinder", { 0.012, 0.536, -0.012 }, { 0.08, 1.522, 1.564 }, 90 },
			{ "Dentro", 0xFFC93C, "Ball", { -0.08, 0.753, 0.216 }, { 1.17, 0.817, 0.664 } },
			{ "Dentro", 0xD98832, "Ball", { -0.075, 1.093, 0.424 }, { 1.349, 0.455, 0.424 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 0.6, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 0.9, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacMarmita", Swap = true,
		Hook = { 0, 2.18, 0 }, Mouth = { 0, 0.9, 0 }, Top = 1.55, Joke = 0.829, Box = { 2.1, 1.75, 1.7 },
		Joints = { Corda = { 0, 2.18, 0 }, Dentro = { 0, 0.05, 0 }, Tampa = { 0, 1.1, 0 } },
		Simple = {
			{ "Corpo", 0xC4CEDD, "Block", { 0, 0.295, 0 }, { 1.75, 0.49, 1.25 }, 0, "Metal" },
			{ "Tampa", 0xE03A35, "Ball", { 0, 0.868, 0 }, { 2.163, 1.736, 1.59 } },
			{ "Dentro", 0xE03A35, "Block", { 0, 0.04, 0 }, { 3.1, 0.08, 2.56 } },
			{ "Dentro", 0xFFF6E4, "Ball", { -0.374, 0.56, 0.04 }, { 0.867, 0.26, 0.953 } },
			{ "Dentro", 0x5E2C1C, "Ball", { 0.406, 0.535, 0.14 }, { 0.788, 0.21, 0.794 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.66, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.96, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacFragil", Open = { 0, 0, 1, 118 }, Open2 = { 0, 0, 1, -128 },
		Hook = { 0.06, 2.14, 0 }, Mouth = { 0.05, 1.3, 0 }, Top = 1.542, Joke = 2.157, Box = { 2.1, 1.75, 1.9 },
		Joints = { Corda = { 0.06, 2.14, 0 }, Dentro = { 0, 0.15, 0 }, Tampa = { -0.86, 1.44, 0 }, Tampa2 = { 1, 1.44, 0 } },
		Simple = {
			{ "Corpo", 0xC58B4F, "Block", { 0.058, 0.705, 0.027 }, { 1.971, 1.41, 1.765 } },
			{ "Tampa", 0xDDA96A, "Block", { -0.356, 1.374, 0.018 }, { 0.977, 0.285, 1.654 } },
			{ "Tampa2", 0xDDA96A, "Block", { 0.562, 1.293, 0.021 }, { 0.973, 0.448, 1.637 } },
			{ "Dentro", 0x1FA7A0, "Ball", { -0.068, 0.871, 0.1 }, { 1.021, 1.463, 1.02 } },
			{ "Dentro", 0xE986B4, "Ball", { -0.749, 1.541, -0.171 }, { 0.626, 0.362, 0.622 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0.06, 1.62, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0.06, 1.92, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacIsopor", Fly = true, Rest = { -1, 0.7, 1.12, -74, -14, 3 },
		Hook = { 0, 1.96, 0 }, Mouth = { 0, 1.05, 0 }, Top = 1.19, Joke = 2.234, Box = { 2.6, 1.4, 1.6 },
		Joints = { Corda = { 0, 1.96, 0 }, Dentro = { 0, 0.6, 0 }, Tampa = { 0, 1.24, 0 } },
		Simple = {
			{ "Corpo", 0xB9D2E8, "Block", { 0, 0.522, 0 }, { 2.16, 1.045, 1.4 } },
			{ "Corpo", 0xFF8A1F, "Ball", { -0.55, 0.52, -0.672 }, { 0.695, 0.695, 0.08 } },
			{ "Tampa", 0xB9D2E8, "Block", { 0, 1.09, 0 }, { 2.3, 0.3, 1.54 } },
			{ "Dentro", 0x9BDCF7, "Block", { 0.012, 0.8, 0.043 }, { 1.896, 0.565, 1.03 }, 0, "Glass" },
			{ "Dentro", 0xFF7A3C, "Ball", { 0.052, 1.261, 0.01 }, { 0.817, 1.328, 0.604 } },
			{ "Dentro", 0xF2453D, "Ball", { 0.08, 1.629, -0.012 }, { 1.593, 1.21, 0.154 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.44, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.74, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacFerramenta", Open = { 0, 0, 1, 158 }, Open2 = { 0, 0, 1, -158 },
		Hook = { 0, 2.1, 0 }, Mouth = { 0, 0.85, 0 }, Top = 1.646, Joke = 1.952, Box = { 1.95, 1.7, 1.25 },
		Joints = { Corda = { 0, 2.1, 0 }, Dentro = { 0, 0.3, 0 }, Tampa = { -0.93, 0.8, 0 }, Tampa2 = { 0.93, 0.8, 0 } },
		Simple = {
			{ "Corpo", 0xE23A2E, "Block", { 0, 0.4, -0.006 }, { 1.9, 0.8, 1.171 } },
			{ "Tampa", 0xE23A2E, "Block", { -0.477, 1.08, 0 }, { 0.946, 0.56, 1.16 } },
			{ "Tampa2", 0xE23A2E, "Block", { 0.477, 1.08, 0 }, { 0.946, 0.56, 1.16 } },
			{ "Dentro", 0xFFD21F, "Ball", { 0.31, 1.002, 0.009 }, { 0.821, 1.015, 0.949 } },
			{ "Dentro", 0x2F6FE0, "Ball", { 0.225, 1.507, -0.175 }, { 0.75, 0.323, 0.75 } },
			{ "Dentro", 0x2D74D6, "Block", { -0.567, 0.883, 0.174 }, { 0.439, 0.98, 0.233 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.58, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.88, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacBau", Open = { 1, 0, 0, 106 },
		Hook = { 0, 2.12, 0 }, Mouth = { 0, 0.95, 0 }, Top = 1.488, Joke = 2.003, Box = { 2.3, 1.6, 1.5 },
		Joints = { Corda = { 0, 2.12, 0 }, Dentro = { 0, 0.6, 0 }, Tampa = { 0, 0.86, 0.66 } },
		Simple = {
			{ "Corpo", 0x9A5528, "Block", { 0, 0.43, 0 }, { 2.2, 0.86, 1.36 } },
			{ "Tampa", 0x864619, "Block", { 0, 1.18, 0 }, { 2.33, 0.62, 1.42 } },
			{ "Tampa", 0xF2B93B, "Ball", { 0, 0.51, -0.795 }, { 0.42, 0.36, 0.23 }, 0, "Metal" },
			{ "Dentro", 0xF09A1A, "Ball", { 0, 0.71, 0 }, { 2, 0.34, 1.12 } },
			{ "Dentro", 0xE8483F, "Ball", { -0.006, 1.409, -0.051 }, { 1.315, 1.187, 0.625 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.6, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 1.9, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacCofre", Open = { 1, 0, 0, -88 },
		Hook = { 0, 2.56, 0 }, Mouth = { 0, 1.05, -0.7 }, Top = 1.97, Joke = 1.4, Box = { 2, 2, 1.8 },
		Joints = { Corda = { 0, 2.56, 0 }, Dentro = { 0, 0.45, 0 }, Tampa = { 0, 0.42, -0.72 } },
		Simple = {
			{ "Corpo", 0x5A5C9E, "Block", { 0, 1.06, 0.061 }, { 1.92, 1.82, 1.498 } },
			{ "Tampa", 0x8C97D2, "Block", { 0, 1.06, -0.734 }, { 1.2, 1.1, 0.252 } },
			{ "Tampa", 0xF4B63A, "Ball", { 0, 1.06, -0.948 }, { 0.99, 0.89, 0.18 }, 0, "Metal" },
			{ "Dentro", 0x5A5C9E, "Block", { 0.003, 0.96, -0.149 }, { 0.99, 0.88, 0.826 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.04, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.34, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
	{
		Name = "PacDourado", Fly = true, Rest = { 1, 0.86, 1.72, -62, 16, 6 },
		Hook = { 0, 2.98, 0 }, Mouth = { 0, 1.5, 0 }, Top = 2.267, Joke = 2.857, Box = { 2.3, 2.9, 2.3 },
		Joints = { Corda = { 0, 2.98, 0 }, Dentro = { 0, 0.3, 0 }, Tampa = { 0, 1.52, 0 } },
		Simple = {
			{ "Corpo", 0xF9B729, "Block", { 0, 0.945, 0 }, { 1.85, 1.11, 1.85 } },
			{ "Tampa", 0xFFD25E, "Block", { 0, 1.65, 0 }, { 2.13, 0.3, 2.13 }, 0, "Metal" },
			{ "Tampa", 0xA8163F, "Ball", { -0.62, 2.22, 0 }, { 1.15, 0.66, 0.62 } },
			{ "Tampa", 0xA8163F, "Ball", { 0.62, 2.22, 0 }, { 1.15, 0.66, 0.62 } },
			{ "Dentro", 0xF9B729, "Ball", { -0.018, 2.283, -0.003 }, { 1.144, 1.148, 0.444 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.46, 0 }, { 0.34, 0.26, 0.3 } },
			{ "Corda", 0xEBCF8E, "Ball", { 0, 2.76, 0 }, { 0.42, 0.6, 0.12 } },
		},
	},
}

function GiftLook.Get(name: string): { any }?
	local look: any = if name == GiftLook.Bird.Name then GiftLook.Bird else nil
	for _, pack in GiftLook.Packs do
		look = if pack.Name == name then pack else look
	end
	if not look then
		return nil
	end
	local out = {}
	for _, p in look.Simple do
		table.insert(out, { Label = p[1], Color = p[2], Shape = p[3], At = p[4], Size = p[5], Turn = { 0, 0, p[6] or 0 }, Material = p[7] })
	end
	return out
end

return GiftLook
