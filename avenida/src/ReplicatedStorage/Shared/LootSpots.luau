--!strict
-- GERADO pelo avenida/builder/build.py da tabela LOOT do avenida/builder/interiors.py: não edite aqui (mude a tabela
-- e rode o build.py; o pytest confere que este arquivo é igual à tabela).
--
-- Os lugares dos itens das vitrines das lojas (fase 3, Tasks 18 e 18b; o roubo é a parte D): 5 por loja (6 na
-- Joalheria), um para cada item da lista do dono, cada um em cima de um pedestal com vidro e o anel de luz na cor da
-- raridade; o Lendário fica na sala dos fundos. Na loja, a pasta LootSpots tem uma peça fantasma LootSpot em cada
-- lugar, com os mesmos atributos (ShopId, Slot, Rarity, Item), e a pasta LootItems tem o item de cada lugar (o Model
-- LootItem, com os mesmos atributos: a âncora do modelo "Item" .. Item, que gira devagar).
export type Rarity = "Comum" | "Raro" | "Epico" | "Lendario"
export type Spot = {
	ShopId: string, -- a loja (o Model em Workspace.Shops)
	Slot: number, -- 1 a N dentro da loja
	Rarity: Rarity,
	Item: string, -- o item da spec A.10; o modelo do Blender dele é "Item" .. Item (Task 18b)
	Position: { X: number, Y: number, Z: number }, -- no mundo: o meio do tampo do pedestal, onde o item fica
}

local LootSpots: { Spot } = {
	{ ShopId = "Pastelaria", Slot = 1, Rarity = "Comum", Item = "Coxinha", Position = { X = 161.000, Y = 4.200, Z = 77.500 } },
	{ ShopId = "Pastelaria", Slot = 2, Rarity = "Comum", Item = "PastelQueijo", Position = { X = 174.000, Y = 4.200, Z = 77.500 } },
	{ ShopId = "Pastelaria", Slot = 3, Rarity = "Raro", Item = "PastelGigante", Position = { X = 187.000, Y = 4.200, Z = 80.500 } },
	{ ShopId = "Pastelaria", Slot = 4, Rarity = "Epico", Item = "CaldoCana", Position = { X = 203.000, Y = 4.200, Z = 83.000 } },
	{ ShopId = "Pastelaria", Slot = 5, Rarity = "Lendario", Item = "TachoOuro", Position = { X = 162.000, Y = 4.600, Z = 98.000 } },
	{ ShopId = "Quiosque", Slot = 1, Rarity = "Comum", Item = "Coco", Position = { X = 441.000, Y = 4.200, Z = -66.000 } },
	{ ShopId = "Quiosque", Slot = 2, Rarity = "Comum", Item = "Chinelo", Position = { X = 477.000, Y = 4.200, Z = -66.000 } },
	{ ShopId = "Quiosque", Slot = 3, Rarity = "Raro", Item = "Prancha", Position = { X = 499.000, Y = 4.200, Z = -66.000 } },
	{ ShopId = "Quiosque", Slot = 4, Rarity = "Epico", Item = "BoiaFlamingo", Position = { X = 448.500, Y = 4.200, Z = -66.000 } },
	{ ShopId = "Quiosque", Slot = 5, Rarity = "Lendario", Item = "CocoDourado", Position = { X = 443.000, Y = 4.600, Z = -80.500 } },
	{ ShopId = "Posto", Slot = 1, Rarity = "Comum", Item = "Galao", Position = { X = 693.000, Y = 4.200, Z = 76.000 } },
	{ ShopId = "Posto", Slot = 2, Rarity = "Comum", Item = "Pneu", Position = { X = 707.000, Y = 4.200, Z = 80.000 } },
	{ ShopId = "Posto", Slot = 3, Rarity = "Raro", Item = "PneuCromado", Position = { X = 721.000, Y = 4.200, Z = 80.000 } },
	{ ShopId = "Posto", Slot = 4, Rarity = "Epico", Item = "MotorTurbo", Position = { X = 735.000, Y = 4.200, Z = 76.000 } },
	{ ShopId = "Posto", Slot = 5, Rarity = "Lendario", Item = "GalaoDourado", Position = { X = 723.000, Y = 4.600, Z = 101.400 } },
	{ ShopId = "Eletronicos", Slot = 1, Rarity = "Comum", Item = "Fone", Position = { X = 919.000, Y = 4.200, Z = -75.000 } },
	{ ShopId = "Eletronicos", Slot = 2, Rarity = "Comum", Item = "Celular", Position = { X = 931.000, Y = 4.200, Z = -75.500 } },
	{ ShopId = "Eletronicos", Slot = 3, Rarity = "Raro", Item = "Videogame", Position = { X = 955.000, Y = 4.200, Z = -75.500 } },
	{ ShopId = "Eletronicos", Slot = 4, Rarity = "Epico", Item = "NotebookGamer", Position = { X = 985.000, Y = 4.200, Z = -75.000 } },
	{ ShopId = "Eletronicos", Slot = 5, Rarity = "Lendario", Item = "RoboOuro", Position = { X = 922.000, Y = 4.600, Z = -97.000 } },
	{ ShopId = "Joalheria", Slot = 1, Rarity = "Comum", Item = "AnelPrata", Position = { X = 1161.000, Y = 4.200, Z = 78.000 } },
	{ ShopId = "Joalheria", Slot = 2, Rarity = "Raro", Item = "ColarPerolas", Position = { X = 1229.000, Y = 4.200, Z = 78.000 } },
	{ ShopId = "Joalheria", Slot = 3, Rarity = "Raro", Item = "RelogioOuro", Position = { X = 1178.000, Y = 4.200, Z = 78.000 } },
	{ ShopId = "Joalheria", Slot = 4, Rarity = "Epico", Item = "Cetro", Position = { X = 1212.000, Y = 4.200, Z = 78.000 } },
	{ ShopId = "Joalheria", Slot = 5, Rarity = "Epico", Item = "Coroa", Position = { X = 1195.000, Y = 4.200, Z = 78.000 } },
	{ ShopId = "Joalheria", Slot = 6, Rarity = "Lendario", Item = "DiamanteGigante", Position = { X = 1203.000, Y = 4.600, Z = 98.000 } },
}

return LootSpots
