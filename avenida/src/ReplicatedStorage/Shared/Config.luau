--[[
	Config (ModuleScript em ReplicatedStorage > Shared)
	TODOS os números do Avenida do Assalto ficam aqui. Pra ajustar o jogo, mexa só neste arquivo.
]]

local Config = {}

Config.GameName = "AVENIDA DO ASSALTO"
Config.DataStoreName = "AvenidaDoAssalto_v1" -- nunca mude depois de lançar (apaga o progresso de todo mundo)

---------------------------------------------------------------------
-- JOGADOR
---------------------------------------------------------------------
Config.Player = {
	WalkSpeed = 16,
	JumpPower = 50,
	MaxHealth = 100, -- o Humanoid nunca morre por dano do jogo (Violência Leve)
}

---------------------------------------------------------------------
-- MAPA (GDD 4)
---------------------------------------------------------------------
Config.Map = {
	PlazaRadius = 45,
	PlotRadius = 160, -- GDD diz 140, mas terrenos de 60 a 30 graus se sobrepõem nos cantos de dentro
	PlotWidth = 60, -- tangente (a frente olha a praça)
	PlotDepth = 70,
	PlotAngles = { 90, 120, 150, 180, 210, 240, 270 },
	PlotCount = 7,
	AvenueStartX = 45,
	AvenueLength = 1600,
	AvenueWidth = 36,
	ZoneLength = 200,
	ZoneWidth = 240,
	ZoneCount = 8,
	ActiveZones = 5, -- no teste, só as zonas 1 a 5 funcionam
}

---------------------------------------------------------------------
-- TERRENO (GDD 5)
---------------------------------------------------------------------
-- Casa: Slots = vagas de pistão, Minutes = minutos de renda que o cofre guarda, Cost = preço de chegar no nível
Config.House = {
	[1] = { Name = "Barraco", Slots = 1, Minutes = 5, Cost = 0, Enabled = true },
	[2] = { Name = "Casa de Madeira", Slots = 2, Minutes = 10, Cost = 2000, Enabled = true },
	[3] = { Name = "Casa de Tijolo", Slots = 3, Minutes = 15, Cost = 25000, Enabled = true },
	[4] = { Name = "Sobrado", Slots = 4, Minutes = 20, Cost = 250000, Enabled = true },
	[5] = { Name = "Mansao", Slots = 5, Minutes = 30, Cost = 2500000, Enabled = false },
	[6] = { Name = "Bunker de Luxo", Slots = 6, Minutes = 45, Cost = 25000000, Enabled = false },
}

-- Cercado: Gate = vida do portão, Height = altura em studs
Config.Fence = {
	[0] = { Name = "Sem cerca", Gate = 0, Height = 0, Cost = 0, Enabled = true },
	[1] = { Name = "Cerca de Madeira", Gate = 100, Height = 3, Cost = 1000, Enabled = true },
	[2] = { Name = "Alambrado", Gate = 250, Height = 12, Cost = 15000, Enabled = true },
	[3] = { Name = "Muro de Tijolo", Gate = 600, Height = 12, Cost = 150000, Enabled = true },
	[4] = { Name = "Muro com Arame", Gate = 1500, Height = 14, Cost = 1500000, Enabled = false },
	[5] = { Name = "Muro Eletrico", Gate = 4000, Height = 14, Cost = 15000000, Enabled = false },
}
Config.Gate = {
	OpenFor = 30, -- com a vida zerada, abre por 30 s
	RegenIdle = 10, -- sem golpes por 10 s, começa a recuperar
	RegenPercent = 0.05, -- 5% da vida por segundo
	AlarmEvery = 20, -- no máximo um aviso a cada 20 s
}

Config.Farm = {
	Base = 2, -- renda do nível 1 por segundo
	Growth = 1.6,
	CostBase = 100,
	CostGrowth = 1.9,
	MaxLevel = 10, -- no teste
	MaxLevelFull = 20,
	CollectHold = 0.5, -- segurar E no cofre
}

-- Pistões (5.4)
Config.Pistons = {
	Ferro = { Points = 1, Price = 3000, Enabled = true },
	Aco = { Points = 2, Price = 40000, Enabled = true },
	Blindado = { Points = 3, Price = 500000, Enabled = true },
	Titanio = { Points = 4, Price = 5000000, Enabled = false },
	Quantico = { Points = 6, Price = nil, Enabled = false }, -- só cai no Cofre do Vulcão
}

---------------------------------------------------------------------
-- INVASÃO (GDD 6)
---------------------------------------------------------------------
-- Price = nil: não se compra, só cai
Config.Decoders = {
	Comum = { Points = 1, Price = 5000, Enabled = true },
	Raro = { Points = 2, Price = nil, Enabled = true },
	Epico = { Points = 4, Price = nil, Enabled = true },
	Lendario = { Points = 7, Price = nil, Enabled = false },
}

Config.Invasion = {
	HoldDoor = 1, -- segurar E na porta para encaixar
	SecondsPerPoint = 1.5,
	StayRadius = 10,
	ResetAfter = 45,
	OpenFor = 25,
	StealHold = 3,
	StealCut = 0.4,
	MinVault = 10,
	ProtectAfterSteal = 180,
	NewbieShield = 600,
	NewbieWarnAt = 540,
}

---------------------------------------------------------------------
-- ESTABELECIMENTOS (GDD 7)
---------------------------------------------------------------------
-- Start = distância da borda da praça; Weapon = arma recomendada da zona (placa)
-- Drops: { Kind = "Decoder" | "Piston" | "Parts" | "Blueprint", Id, Chance 0..1, Count }
Config.Shops = {
	Pastelaria = {
		Zone = 1, Start = 150, Hold = 3, Money = 60, Reopen = 20, Weapon = "Soco", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.05, Count = 1 } },
	},
	Quiosque = {
		Zone = 2, Start = 350, Hold = 4, Money = 300, Reopen = 40, Weapon = "Chinelo", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 1 },
		},
	},
	Posto = {
		Zone = 3, Start = 550, Hold = 6, Money = 1500, Reopen = 60, Weapon = "TacoMadeira", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.25, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 2 },
			{ Kind = "Blueprint", Id = "PeDeCabra", Chance = 0.10, Count = 1 },
		},
	},
	Eletronicos = {
		Zone = 4, Start = 750, Hold = 8, Money = 8000, Reopen = 90, Weapon = "PeDeCabra", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Raro", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 3 },
			{ Kind = "Piston", Id = "Aco", Chance = 0.05, Count = 1 },
		},
	},
	Joalheria = {
		Zone = 5, Start = 950, Hold = 10, Money = 40000, Reopen = 120, Weapon = "Estilingue", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Raro", Chance = 0.25, Count = 1 },
			{ Kind = "Decoder", Id = "Epico", Chance = 0.03, Count = 1 },
			{ Kind = "Blueprint", Id = "Pistola", Chance = 0.08, Count = 1 },
		},
	},
	Banco = {
		Zone = 6, Start = 1150, Hold = 12, Money = 200000, Reopen = 180, Weapon = "Pistola", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Epico", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 8 },
			{ Kind = "Piston", Id = "Blindado", Chance = 0.05, Count = 1 },
		},
	},
	Museu = {
		Zone = 7, Start = 1350, Hold = 12, Money = 1000000, Reopen = 240, Weapon = "LancaRede", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Epico", Chance = 0.25, Count = 1 },
			{ Kind = "Decoder", Id = "Lendario", Chance = 0.03, Count = 1 },
			{ Kind = "Blueprint", Id = "BazucaGrana", Chance = 0.05, Count = 1 },
		},
	},
	CofreVulcao = {
		Zone = 8, Start = 1600, Hold = 12, Money = 5000000, Reopen = 360, Weapon = "BazucaGrana", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Lendario", Chance = 0.12, Count = 1 },
			{ Kind = "Piston", Id = "Quantico", Chance = 0.04, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 25 },
		},
	},
}

Config.Alarm = { Duration = 30 }

-- Seguranças (7.3). Damage 0 = só grita (pasteleiro)
Config.Guards = {
	Pasteleiro = { Health = 60, Damage = 0, Cooldown = 1, Speed = 8 },
	SalvaVidas = { Health = 60, Damage = 8, Cooldown = 1.4, Speed = 12 },
	Posto = { Health = 100, Damage = 12, Cooldown = 1.2, Speed = 15 },
	Eletronicos = { Health = 160, Damage = 16, Cooldown = 1.1, Speed = 16 },
	Joalheria = { Health = 260, Damage = 22, Cooldown = 1.0, Speed = 17 },
}
Config.GuardAI = {
	ChaseRadius = 40,
	LeashRadius = 60,
	DownTime = 20, -- nocauteado, fica fora 20 s
}
Config.Cameras = { SeeTime = 2, MaxExtra = 2 } -- 2 s na mira chama reforço (máx. 2 extras)
Config.Lasers = { Period = 2, Damage = 15 } -- liga/desliga a cada 2 s; tira 15 de fôlego

---------------------------------------------------------------------
-- MALOTE (GDD 8)
---------------------------------------------------------------------
Config.Carry = {
	SpeedMult = 0.75,
	DropTime = 20, -- malote caído some/volta em 20 s
	PickHold = 0.5,
	MaxCarry = 180, -- 3 min carregando e cai sozinho
	CheckEvery = 0.15, -- anti-teleporte
	TeleportSpeedMult = 2, -- salto > (vel * 2 + 30) * dt + 8 duas vezes seguidas = cai
	TeleportBase = 30,
	TeleportExtra = 8,
	TeleportStrikes = 2,
	DeliverySlack = 1.3, -- folga de 30% de lag no tempo mínimo de entrega
}

---------------------------------------------------------------------
-- ARMAS (GDD 9)
---------------------------------------------------------------------
Config.Weapons = {
	Soco = { Index = 1, Kind = "Melee", Damage = 5, Range = 5, Cooldown = 0.5, Price = 0, Enabled = true },
	Chinelo = { Index = 2, Kind = "Ranged", Damage = 8, Range = 15, Cooldown = 0.7, Price = 500, Returns = true, Enabled = true },
	TacoMadeira = { Index = 3, Kind = "Melee", Damage = 15, Range = 6, Cooldown = 0.8, Price = 5000, Knockback = 10, Enabled = true },
	PeDeCabra = { Index = 4, Kind = "Melee", Damage = 22, Range = 6, Cooldown = 0.8, Price = 25000, GateMult = 3, Blueprint = true, Enabled = true },
	Estilingue = { Index = 5, Kind = "Ranged", Damage = 18, Range = 60, Cooldown = 0.9, Price = 80000, Enabled = true },
	TacoAluminio = { Index = 6, Kind = "Melee", Damage = 40, Range = 7, Cooldown = 1.0, Price = 250000, Radius = 7, Enabled = true },
	Pistola = { Index = 7, Kind = "Ranged", Damage = 35, Range = 100, Cooldown = 0.4, Price = 700000, Magazine = 8, Reload = 1.5, Blueprint = true, Enabled = true },
	LancaRede = { Index = 8, Kind = "Ranged", Damage = 10, Range = 50, Cooldown = 2.0, Price = 3000000, Root = 2.5, Enabled = false },
	EscopetaEspuma = { Index = 9, Kind = "Ranged", Damage = 70, Range = 20, Cooldown = 1.2, Price = 10000000, Knockback = 30, Enabled = false },
	BazucaGrana = { Index = 10, Kind = "Ranged", Damage = 140, Range = 120, Cooldown = 3.0, Price = 40000000, Radius = 12, Blueprint = true, Enabled = false },
}
Config.Stars = { MaxTest = 3, Max = 5, DamagePerStar = 0.15, PunchPrice = 200, MoneyPct = 0.2, PartsPerStar = 2 }

---------------------------------------------------------------------
-- COMBATE (GDD 10) E PERSONAGEM (GDD 11)
---------------------------------------------------------------------
Config.Combat = {
	Regen = 10, -- fôlego por segundo
	RegenDelay = 4,
	KnockTime = 3,
	GetUpProtect = 2,
	MeleeCone = 70,
	OwnerHomeMult = 0.5,
}

Config.Upgrades = {
	Speed = { Base = 16, Per = 2, Max = 6, CostBase = 500, CostGrowth = 2.2 },
	Stamina = { Base = 100, Per = 20, Max = 5, CostBase = 800, CostGrowth = 2.4 },
}

---------------------------------------------------------------------
-- ZONAS E VISUAL (GDD 13.1, 13.2)
---------------------------------------------------------------------
-- Cores em {r, g, b} (0-255). Light = luz da zona (transição de 1,5 s na tela do jogador)
Config.Zones = {
	{ Name = "Bairro", Biome = "Bairro", Colors = { { 96, 170, 80 }, { 245, 232, 200 }, { 200, 60, 50 } }, Light = { ClockTime = 14.5, Tint = { 248, 244, 255 }, Saturation = 0.25, Bloom = 0.8, Fog = 1 } },
	{ Name = "Praia", Biome = "Praia", Colors = { { 240, 220, 160 }, { 46, 214, 200 }, { 255, 255, 255 } }, Light = { ClockTime = 13, Tint = { 255, 246, 235 }, Saturation = 0.4, Bloom = 0.8, Fog = 1 } },
	{ Name = "Deserto", Biome = "Deserto", Colors = { { 235, 150, 70 }, { 190, 100, 70 }, { 90, 150, 80 } }, Light = { ClockTime = 12, Tint = { 255, 235, 215 }, Saturation = 0.3, Bloom = 0.8, Fog = 1.6 } },
	{ Name = "Cidade Neon", Biome = "Cidade Neon", Colors = { { 22, 22, 32 }, { 163, 91, 255 }, { 46, 230, 214 }, { 255, 111, 181 } }, Light = { ClockTime = 18.5, Tint = { 235, 225, 255 }, Saturation = 0.35, Bloom = 1.4, Fog = 1 } },
	{ Name = "Bairro Nobre", Biome = "Bairro Nobre", Colors = { { 40, 90, 50 }, { 255, 255, 255 }, { 255, 200, 61 } }, Light = { ClockTime = 17, Tint = { 255, 236, 205 }, Saturation = 0.3, Bloom = 0.9, Fog = 1, SunRays = 0.2 } },
	{ Name = "Centro Financeiro", Biome = "Centro Financeiro", Colors = { { 120, 130, 150 }, { 60, 70, 90 } }, Light = { ClockTime = 14, Tint = { 248, 244, 255 }, Saturation = 0.2, Bloom = 0.8, Fog = 1 } },
	{ Name = "Montanha Nevada", Biome = "Montanha Nevada", Colors = { { 240, 245, 255 }, { 140, 170, 210 } }, Light = { ClockTime = 12, Tint = { 235, 245, 255 }, Saturation = 0.1, Bloom = 0.8, Fog = 1.4 } },
	{ Name = "Vulcao", Biome = "Vulcao", Colors = { { 50, 30, 30 }, { 255, 90, 30 } }, Light = { ClockTime = 19, Tint = { 255, 225, 210 }, Saturation = 0.35, Bloom = 1.2, Fog = 1.4 } },
}

Config.Lighting = {
	Technology = "Future",
	Brightness = 3,
	ClockTime = 14.5,
	Ambient = { 110, 120, 145 },
	OutdoorAmbient = { 150, 160, 190 },
	ShadowSoftness = 0.5,
	Atmosphere = { Density = 0.32, Offset = 0, Glare = 0.3, Haze = 1 },
	Bloom = { Intensity = 0.8, Size = 40, Threshold = 1.6 },
	SunRays = { Intensity = 0.05, Spread = 0.6 },
	ColorCorrection = { Contrast = 0.2, Saturation = 0.25, Brightness = 0.02, TintColor = { 248, 244, 255 } },
	ZoneFade = 1.5,
}

-- Paleta do Figma "Avenida do Assalto: UI" (hex)
Config.UI = {
	Colors = {
		Painel = "#16213E", PainelClaro = "#1F2D52", Borda = "#0B1226",
		Texto = "#FFFFFF", TextoSuave = "#B8C4E0",
		Dinheiro = "#FFC83D", Verde = "#3DDC6B", Vermelho = "#FF4757", Azul = "#3D8BFF",
		Ciano = "#2EE6D6", Cinza = "#6B7591", Roxo = "#A35BFF", Laranja = "#FF9F43", Rosa = "#FF6FB5",
		Preto = "#000000", Sombra = "#070B18", Branco = "#FFFFFF",
	},
}

-- IDs de animação (do dono; vazio = usa as padrão do Roblox)
Config.Animations = { GrabCash = "", Carry = "", Dizzy = "", Punch = "", Melee = "", Throw = "", Shoot = "" }

-- Eventos de analytics (GDD 14)
Config.Analytics = {
	FirstHeist = "primeiro_assalto",
	FirstInvasion = "primeira_invasao",
	InvasionEnd = "invasao_fim",
	Heist = "assalto",
	SessionEnd = "sessao_fim",
}

return Config
