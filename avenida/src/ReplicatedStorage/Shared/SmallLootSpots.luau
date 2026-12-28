--!strict
-- GERADO pelo avenida/builder/build.py da tabela SHOPS do avenida/builder/small_shops.py: não edite aqui (mude a tabela e
-- rode o build.py; o pytest confere que este arquivo é igual à tabela).
--
-- Os lugares dos itens das lojinhas (Config.SmallShops), no formato do Shared/LootSpots: três por lojinha, sem Lendário. O modelo
-- do Blender de cada item tem o nome do item, sem o "Item" na frente que os das lojas grandes levam.
local LootSpots = require(script.Parent.LootSpots)

local SmallLootSpots: { LootSpots.Spot } = {
	{ ShopId = "Padaria", Slot = 1, Rarity = "Comum", Item = "PaoFrances", Position = { X = 124.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Padaria", Slot = 2, Rarity = "Raro", Item = "BoloMorango", Position = { X = 103.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Padaria", Slot = 3, Rarity = "Epico", Item = "SonhoOuro", Position = { X = 113.500, Y = 3.400, Z = -59.500 } },
	{ ShopId = "Sorveteria", Slot = 1, Rarity = "Comum", Item = "Picole", Position = { X = 319.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Sorveteria", Slot = 2, Rarity = "Raro", Item = "MilkShake", Position = { X = 298.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Sorveteria", Slot = 3, Rarity = "Epico", Item = "SorveteDiamante", Position = { X = 308.500, Y = 3.400, Z = -59.500 } },
	{ ShopId = "Brinquedos", Slot = 1, Rarity = "Comum", Item = "Piao", Position = { X = 631.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Brinquedos", Slot = 2, Rarity = "Raro", Item = "RoboCorda", Position = { X = 610.000, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Brinquedos", Slot = 3, Rarity = "Epico", Item = "UrsoGigante", Position = { X = 620.500, Y = 3.400, Z = -59.500 } },
	{ ShopId = "Arcade", Slot = 1, Rarity = "Comum", Item = "FichasArcade", Position = { X = 824.300, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Arcade", Slot = 2, Rarity = "Raro", Item = "CartuchoRaro", Position = { X = 845.300, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Arcade", Slot = 3, Rarity = "Epico", Item = "PeluciaGarra", Position = { X = 834.800, Y = 3.400, Z = 59.500 } },
	{ ShopId = "Relojoaria", Slot = 1, Rarity = "Comum", Item = "Despertador", Position = { X = 1115.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Relojoaria", Slot = 2, Rarity = "Raro", Item = "RelogioCuco", Position = { X = 1094.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Relojoaria", Slot = 3, Rarity = "Epico", Item = "RelogioBolso", Position = { X = 1105.000, Y = 3.400, Z = -59.500 } },
	{ ShopId = "PetShop", Slot = 1, Rarity = "Comum", Item = "Coleira", Position = { X = 230.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "PetShop", Slot = 2, Rarity = "Raro", Item = "AquarioBravo", Position = { X = 209.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "PetShop", Slot = 3, Rarity = "Epico", Item = "OssoOuro", Position = { X = 220.000, Y = 3.400, Z = -59.500 } },
	{ ShopId = "Surf", Slot = 1, Rarity = "Comum", Item = "PeDePato", Position = { X = 484.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Surf", Slot = 2, Rarity = "Raro", Item = "PranchaTubarao", Position = { X = 505.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Surf", Slot = 3, Rarity = "Epico", Item = "ConchaPerola", Position = { X = 495.000, Y = 3.400, Z = 59.500 } },
	{ ShopId = "Fosseis", Slot = 1, Rarity = "Comum", Item = "DenteDino", Position = { X = 751.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Fosseis", Slot = 2, Rarity = "Raro", Item = "OvoRachado", Position = { X = 730.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Fosseis", Slot = 3, Rarity = "Epico", Item = "CranioCristal", Position = { X = 741.000, Y = 3.400, Z = -59.500 } },
	{ ShopId = "Tenis", Slot = 1, Rarity = "Comum", Item = "CadarcoNeon", Position = { X = 964.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Tenis", Slot = 2, Rarity = "Raro", Item = "TenisFoguete", Position = { X = 985.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Tenis", Slot = 3, Rarity = "Epico", Item = "TenisDiamante", Position = { X = 975.000, Y = 3.400, Z = 59.500 } },
	{ ShopId = "Antiquario", Slot = 1, Rarity = "Comum", Item = "VasoRachado", Position = { X = 1116.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Antiquario", Slot = 2, Rarity = "Raro", Item = "QuadroCapivara", Position = { X = 1137.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Antiquario", Slot = 3, Rarity = "Epico", Item = "CoroaRei", Position = { X = 1127.000, Y = 3.400, Z = 59.500 } },
	{ ShopId = "Cambio", Slot = 1, Rarity = "Comum", Item = "Cofrinho", Position = { X = 1322.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Cambio", Slot = 2, Rarity = "Raro", Item = "BarraOuro", Position = { X = 1343.500, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Cambio", Slot = 3, Rarity = "Epico", Item = "MoedaGigante", Position = { X = 1333.000, Y = 3.400, Z = 59.500 } },
}

return SmallLootSpots
