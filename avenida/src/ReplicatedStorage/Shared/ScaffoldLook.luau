--[[
	ScaffoldLook: a obra do próximo nível em peças simples (bloco, bola e cilindro), para quando o modelo ainda não está no jogo (ID 0 no Config.Models). Puro: só números.
	O quadro, as medidas e os rótulos são os dos modelos do Blender (art/blender/Andaime.py): AndaimeBase, AndaimeFileira e AndaimeLaco com a origem no meio do prédio, no
	alto dele, a frente (a praça) em +Z; o AndaimePalete com a origem no chão. Quem monta é o MalaModel; quem pinta o que é do minério, o ScaffoldFX.
	  ScaffoldLook.Get(nome) -> { MalaLook.Piece } ou nil
]]
local MalaLook = require(script.Parent.MalaLook)
local Rules = require(script.Parent.ScaffoldRules)

local ScaffoldLook = {
	Post = { 18, 16.2 }, -- o meio dos postes dos cantos (x, z)
	Wall = { 16.5, 14.5 }, -- a parede de tijolo por fora (x, z)
	Thick = 2.2, -- a grossura dela
	Deck = -3.5, -- a altura do passadiço
}

local TUBE, JOINT, PLANK, DARK, ROPE, IRON, PAIL = 0xF7BE2C, 0xE97426, 0xD69E60, 0xBC8048, 0xF0E0B8, 0x4A5062, 0xE23A38
local STONE, PALE, RIBBON, KNOT, CREAM = 0xC8CDD6, 0x8E94A0, 0xE4303E, 0xA81A2E, 0xF8F6F0

local built: { [string]: (any, (number, { number }, { number }, number) -> ()) -> () } = {}

built.AndaimeBase = function(put, bar)
	local X, Z = ScaffoldLook.Post[1], ScaffoldLook.Post[2]
	local foot, top, deck = Rules.Foot, Rules.Top, ScaffoldLook.Deck
	put.On("Tubo")
	local posts = { { -X, 0 }, { X, 0 } }
	for _, s in { -1, 1 } do
		for _, x in { -X, -6.4, 6.4, X } do
			table.insert(posts, { x, s * Z })
		end
	end
	for _, p in posts do
		put.Rod(TUBE, { p[1], (foot + top) / 2, p[2] }, "Y", top - foot, 0.84)
	end
	for _, y in { deck - 0.42, top - 1.25 } do
		for _, s in { -1, 1 } do
			put.Rod(TUBE, { 0, y, s * (Z + 0.3) }, "X", 2 * X + 1.8, 0.64)
			put.Rod(TUBE, { s * (X + 0.3), y, 0 }, "Z", 2 * Z + 1.8, 0.64)
		end
	end
	for _, s in { -1, 1 } do -- os X dos dois vãos de fora, na frente
		bar(TUBE, { s * X, deck + 0.5, Z }, { s * 6.4, top - 1.6, Z }, 0.48)
		bar(TUBE, { s * X, top - 1.6, Z }, { s * 6.4, deck + 0.5, Z }, 0.48)
	end
	put.On("Junta")
	for _, p in posts do
		put.Ball(JOINT, { p[1], top + 0.1, p[2] }, { 1.3, 1.1, 1.3 })
	end
	put.On("Tabua")
	for _, s in { -1, 1 } do
		put.Box(PLANK, { 0, deck, s * (ScaffoldLook.Wall[2] + 1.45) }, { 2 * X + 2.4, 0.46, 2.7 })
		put.Box(DARK, { s * (ScaffoldLook.Wall[1] + 1.35), deck - 0.02, 0 }, { 2.5, 0.46, 2 * ScaffoldLook.Wall[2] })
	end
	put.On("Faixa")
	for _, s in { -1, 1 } do
		put.Box(CREAM, { 0, deck - 0.05, s * (ScaffoldLook.Wall[2] + 2.95) }, { 2 * X + 1, 0.85, 0.24 })
		put.Box(CREAM, { s * (ScaffoldLook.Wall[1] + 2.85), deck - 0.05, 0 }, { 0.24, 0.85, 2 * Z + 0.6 })
	end
	for _, one in { { -13.2, 0, "Tijolo" }, { -10.6, 0, "Claro" }, { -12, 1, "Tijolo" } } do
		put.On(one[3])
		put.Box(if one[3] == "Claro" then PALE else STONE, { one[1], deck + 0.75 + one[2] * 1.02, ScaffoldLook.Wall[2] + 1.45 }, { 2.4, 1, 1.7 })
	end
	-- o guincho, no poste da frente à direita: o braço, a polia, a corda e o balde
	local px, py, pz = X + 4.3, top + 1.3, Z + 1
	put.On("Tubo")
	put.Rod(TUBE, { X, top - 0.5, Z }, "Y", 4.2, 0.84)
	bar(TUBE, { X - 1.4, py + 0.1, Z }, { px + 0.5, py + 0.1, Z }, 0.64)
	put.On("Ferro")
	put.Rod(IRON, { px, py - 0.75, pz }, "Z", 0.42, 1.9)
	put.On("Corda")
	put.Rod(ROPE, { px + 0.92, (py - 0.75 + 0.9) / 2, pz }, "Y", py - 0.75 - 0.9, 0.26)
	put.On("Balde")
	put.Rod(PAIL, { px + 0.92, -1.6, pz }, "Y", 2.1, 2.5)
	put.On("Listra")
	put.Rod(CREAM, { px + 0.92, -1.6, pz }, "Y", 0.5, 2.56)
end

built.AndaimeFileira = function(put)
	local X, Z, thick, high = ScaffoldLook.Wall[1], ScaffoldLook.Wall[2], ScaffoldLook.Thick, Rules.High - 0.08
	put.On("Tijolo")
	for _, s in { -1, 1 } do
		put.Box(STONE, { 0, high / 2, s * (Z - thick / 2) }, { 2 * X, high, thick })
		put.Box(STONE, { s * (X - thick / 2), high / 2, 0 }, { thick, high, 2 * (Z - thick) - 0.04 })
	end
	put.On("Claro") -- um ou outro tijolo no tom da parede: desencontrados, porque uma fileira sim outra não vai virada
	for _, one in { { -9.4, 1 }, { 9.4, 1 }, { -4.7, -1 } } do
		put.Box(PALE, { one[1], high / 2, one[2] * (Z - thick / 2) }, { 4.6, high + 0.03, thick + 0.12 })
	end
end

built.AndaimeLaco = function(put)
	local X, Z, y = ScaffoldLook.Wall[1], ScaffoldLook.Wall[2], Rules.Heart
	put.On("Fita")
	for _, s in { -1, 1 } do
		put.Box(RIBBON, { 0, y, s * (Z + 0.06) }, { 2 * X + 0.4, 2.3, 0.3 })
		put.Box(RIBBON, { s * (X + 0.06), y, 0 }, { 0.3, 2.3, 2 * Z })
		put.Ball(RIBBON, { s * 4.4, y + 1.4, Z + 1.2 }, { 8, 4.8, 2 }, { 0, 0, s * 24 })
		put.Box(RIBBON, { s * 2.6, y - 2.6, Z + 1.05 }, { 2.3, 5.6, 0.55 }, { 0, 0, s * 26 })
		local tall = Rules.Top + (if s < 0 then 5.6 else 6.6)
		put.Box(RIBBON, { s * ScaffoldLook.Post[1] + 2, tall - 1.4, ScaffoldLook.Post[2] }, { 3.6, 2, 0.26 })
		put.On("Mastro")
		put.Rod(CREAM, { s * ScaffoldLook.Post[1], (Rules.Top + tall) / 2, ScaffoldLook.Post[2] }, "Y", tall - Rules.Top, 0.34)
		put.On("Fita")
	end
	put.On("FitaEscura")
	put.Ball(KNOT, { 0, y + 0.5, Z + 1.5 }, { 3.6, 3.8, 3 })
end

built.AndaimePalete = function(put)
	local layer, floor, side = Rules.Pallet.Layer, 0.62, 3.9
	put.On("Tabua")
	for _, x in { -1.75, 0, 1.75 } do
		put.Box(DARK, { x, 0.17, 0 }, { 0.62, 0.34, 4.3 })
	end
	for i = 1, 5 do
		put.Box(PLANK, { 0, 0.48, -1.78 + (i - 1) * 0.89 }, { 4.6, 0.28, 0.74 })
	end
	for n = 1, Rules.Steps do
		local y, across = floor + layer * (n - 0.5), n % 2 == 0
		put.On("Tijolo" .. n)
		for i = 0, 2 do
			local u = side / 3 * (i - 1)
			put.Box(STONE, { if across then u else 0, y, if across then 0 else u }, { if across then side / 3 - 0.06 else side, layer - 0.04, if across then side else side / 3 - 0.06 })
		end
		put.On("Claro" .. n)
		put.Box(PALE, { if across then side / 3 else side / 4, y, if across then side / 4 else side / 3 }, { if across then side / 3 else side / 2, layer - 0.02, if across then side / 2 else side / 3 })
	end
	local top = floor + Rules.Steps * layer
	put.On("Fita")
	for _, turn in { 0, 90 } do
		put.Box(RIBBON, { 0, top + 0.05, 0 }, { if turn == 0 then 0.62 else side + 0.2, 0.14, if turn == 0 then side + 0.2 else 0.62 })
		for _, s in { -1, 1 } do
			put.Box(RIBBON, { if turn == 0 then 0 else s * (side / 2 + 0.05), (top + floor) / 2 + 0.05, if turn == 0 then s * (side / 2 + 0.05) else 0 }, { if turn == 0 then 0.62 else 0.14, top - floor + 0.12, if turn == 0 then 0.14 else 0.62 })
		end
	end
	for _, s in { -1, 1 } do
		put.Ball(RIBBON, { s * 1.05, top + 0.72, 0.1 }, { 2.2, 1.3, 0.8 }, { 0, 0, s * 26 })
	end
	put.On("FitaEscura")
	put.Ball(KNOT, { 0, top + 0.6, 0.12 }, { 0.92, 0.88, 0.88 })
end

local cache: { [string]: { MalaLook.Piece } } = {}

function ScaffoldLook.Get(name: string): { MalaLook.Piece }?
	if not cache[name] and built[name] then
		local out, put = MalaLook.Maker()
		-- um cano de um ponto ao outro, de frente (os dois no mesmo Z)
		local function bar(color: number, a: { number }, b: { number }, thick: number)
			local dx, dy = b[1] - a[1], b[2] - a[2]
			put.Rod(color, { (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, a[3] }, "X", math.sqrt(dx * dx + dy * dy), thick)
			out[#out].Turn = { 0, 0, math.deg(math.atan2(dy, dx)) }
		end
		built[name](put, bar)
		cache[name] = out
	end
	return cache[name]
end

function ScaffoldLook.Names(): { string }
	return { "AndaimeBase", "AndaimeFileira", "AndaimePalete", "AndaimeLaco" }
end

return ScaffoldLook
