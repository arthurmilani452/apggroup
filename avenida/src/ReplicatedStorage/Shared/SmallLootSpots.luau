--!strict
-- GERADO pelo avenida/builder/build.py da tabela SHOPS do avenida/builder/small_shops.py: não edite aqui (mude a tabela e
-- rode o build.py; o pytest confere que este arquivo é igual à tabela).
--
-- Os lugares dos itens das lojinhas (Config.SmallShops), no formato do Shared/LootSpots: três por lojinha, sem Lendário. O modelo
-- do Blender de cada item tem o nome do item, sem o "Item" na frente que os das lojas grandes levam.
local LootSpots = require(script.Parent.LootSpots)

local SmallLootSpots: { LootSpots.Spot } = {
	{ ShopId = "Padaria", Slot = 1, Rarity = "Comum", Item = "PaoFrances", Position = { X = 124.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Padaria", Slot = 2, Rarity = "Raro", Item = "BoloMorango", Position = { X = 103.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Padaria", Slot = 3, Rarity = "Epico", Item = "SonhoOuro", Position = { X = 113.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Sorveteria", Slot = 1, Rarity = "Comum", Item = "Picole", Position = { X = 279.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Sorveteria", Slot = 2, Rarity = "Raro", Item = "MilkShake", Position = { X = 258.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Sorveteria", Slot = 3, Rarity = "Epico", Item = "SorveteDiamante", Position = { X = 268.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Brinquedos", Slot = 1, Rarity = "Comum", Item = "Piao", Position = { X = 511.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Brinquedos", Slot = 2, Rarity = "Raro", Item = "RoboCorda", Position = { X = 490.000, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Brinquedos", Slot = 3, Rarity = "Epico", Item = "UrsoGigante", Position = { X = 500.500, Y = 3.400, Z = -48.500 } },
	{ ShopId = "Arcade", Slot = 1, Rarity = "Comum", Item = "FichasArcade", Position = { X = 704.300, Y = 3.400, Z = 37.500 } },
	{ ShopId = "Arcade", Slot = 2, Rarity = "Raro", Item = "CartuchoRaro", Position = { X = 725.300, Y = 3.400, Z = 37.500 } },
	{ ShopId = "Arcade", Slot = 3, Rarity = "Epico", Item = "PeluciaGarra", Position = { X = 714.800, Y = 3.400, Z = 48.500 } },
	{ ShopId = "Relojoaria", Slot = 1, Rarity = "Comum", Item = "Despertador", Position = { X = 915.500, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Relojoaria", Slot = 2, Rarity = "Raro", Item = "RelogioCuco", Position = { X = 894.500, Y = 3.400, Z = -37.500 } },
	{ ShopId = "Relojoaria", Slot = 3, Rarity = "Epico", Item = "RelogioBolso", Position = { X = 905.000, Y = 3.400, Z = -48.500 } },
}

return SmallLootSpots
