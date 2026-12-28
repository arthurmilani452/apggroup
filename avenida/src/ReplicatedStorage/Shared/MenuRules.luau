--[[
	MenuRules (ModuleScript em ReplicatedStorage > Shared): as contas do MENU (StarterPlayerScripts/MenuPanel e o botão dele no Hud), sem serviços do
	Roblox (o Lune testa: menu_spec). Aqui nada inventa novidade: só conta o que o servidor mandou.
	  MenuRules.Tiles                  os doze ladrilhos, na ordem (a LOJA não é um deles: ela tem o botão dela, do lado do MENU)
	  MenuRules.Grid(nomes, colunas)   onde fica cada um: { { Name, Col, Row, Of } } e quantas linhas. Cada um tem a linha dele. Falta algum (um jogo sem
	                                   garagem)? Os outros da linha (Of = quantos são) ficam mais largos
	  MenuRules.Waiting(state, mais?)  o que está esperando a pessoa ir buscar: { [ladrilho ou "Store"] = quantos } e a soma do que está dentro do MENU,
	                                   que é a bolinha dele. `mais` = o que só a tela sabe (os presentes que o tempo já abriu, a mala destrancada, a
	                                   parada do túnel)
	  MenuRules.Mark(n)                o texto da bolinha: "1" a "9", "9+" ou "" (nada)
	  MenuRules.Better(state)          dá para melhorar alguma coisa da base agora: a setinha verde. É um convite, não uma novidade: fica fora da soma
	  MenuRules.Locked(state)          { [ladrilho] = true }: os que esperam o fim da lição
	  MenuRules.Bag(state)             a mochila: { { Id, Icon, Count } }. Os decodificadores, as peças e o biscoito aparecem mesmo com zero
	  MenuRules.Decoders(state)        só os decodificadores que a pessoa tem, do melhor para o comum: a bolsinha do cinto
	  MenuRules.Picture(nomes)         o primeiro desenho da lista que já tem ID ("" = nenhum): o novo e, enquanto ele não chega, o de antes
	  MenuRules.May(tela)              o MENU pode abrir agora? `tela` = { [motivo] = true }: os do ScreenTurn.Busy, Scene (uma cena), Hands (as mãos
	                                   ocupadas: um cofre, uma gambiarra, a cela) e Fight (levou uma pancada há pouco). Na lição e andando com o
	                                   malote, pode
]]

local AssetIds = require(script.Parent.AssetIds) :: { [string]: string }
local ClubRules = require(script.Parent.ClubRules)
local Config = require(script.Parent.Config)
local PurchaseRules = require(script.Parent.PurchaseRules)

local MenuRules = {}

export type Cell = { Name: string, Col: number, Row: number, Of: number }
export type Pocket = { Id: string, Icon: string, Count: number } -- Icon = o nome do desenho

MenuRules.Tiles = { "Base", "Heists", "Dispute", "Gifts", "Missions", "Album", "Gang", "Friends", "Card", "Garage", "Dance", "Settings" }

local UPGRADES = { "House", "Fence", "Farm", "Treadmill", "Stamina" }
local DECODERS = { "Comum", "Raro", "Epico" } -- do comum para o melhor
local LESSON = { "Base", "Heists", "Dance", "Settings" } -- os que já funcionam na lição
local STOPS = { "Title", "Cinema", "Comic", "Museum", "Scene", "Chased", "Fight", "Knocked", "Alarm", "Hidden", "Hands", "Holding", "Racing", "Dead" }

local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

local function box(value: any): any
	return if type(value) == "table" then value else {}
end

function MenuRules.Grid(names: { string }, cols: number): ({ Cell }, number)
	local cells: { Cell }, rows = {}, 0
	for first = 1, #MenuRules.Tiles, cols do
		local line = {}
		for i = first, math.min(first + cols - 1, #MenuRules.Tiles) do
			if table.find(names, MenuRules.Tiles[i]) then
				table.insert(line, MenuRules.Tiles[i])
			end
		end
		rows += if #line > 0 then 1 else 0
		for col, name in line do
			table.insert(cells, { Name = name, Col = col, Row = rows, Of = #line })
		end
	end
	return cells, rows
end

function MenuRules.Waiting(state: any, more: { [string]: number }?): ({ [string]: number }, number)
	local counts: { [string]: number } = {}
	local total = 0
	local locked = MenuRules.Locked(state)
	local function add(name: string, count: number)
		if count > 0 and not locked[name] then
			counts[name] = (counts[name] or 0) + count
			total += if table.find(MenuRules.Tiles, name) then count else 0
		end
	end
	for name, count in box(more) do
		add(name, number(count))
	end
	local s = box(state)
	local missions = box(s.Missions)
	for _, mission in box(missions.List) do
		local m = box(mission)
		if number(m.Goal) > 0 and number(m.Have) >= m.Goal and m.Paid ~= true then
			add("Missions", 1)
		end
	end
	if missions.Kit == "ready" then
		add("Missions", 1)
	end
	if type(s.Night) == "table" then
		add("Base", 1) -- o cofre da noite
	end
	add("Album", number(box(s.Album).Wait)) -- os prêmios das páginas fechadas do álbum
	add("Gifts", ClubRules.Waits(s.Club)) -- é da comunidade e ainda não pegou o presente dela (quem não é nunca ganha bolinha: não é cobrança)
	return counts, total
end

function MenuRules.Mark(count: number): string
	return if count <= 0 then "" elseif count > 9 then "9+" else tostring(math.floor(count))
end

function MenuRules.Better(state: any): boolean
	for _, kind in UPGRADES do
		local ok, valid = pcall(PurchaseRules.Validate, state, kind, nil)
		if ok and valid == true then
			return true
		end
	end
	return false
end

function MenuRules.Locked(state: any): { [string]: boolean }
	local locked: { [string]: boolean } = {}
	local step = box(state).Tutorial
	if type(step) == "number" and step <= Config.Tutorial.Steps then
		for _, name in MenuRules.Tiles do
			if not table.find(LESSON, name) then
				locked[name] = true
			end
		end
	end
	return locked
end

function MenuRules.Bag(state: any): { Pocket }
	local s = box(state)
	local decoders, looks, escape = box(s.Decoders), box(s.Looks), box(s.Escape)
	local bag: { Pocket } = {
		{ Id = "Comum", Icon = "decod_comum", Count = number(decoders.Comum) },
		{ Id = "Raro", Icon = "decod_raro", Count = number(decoders.Raro) },
		{ Id = "Epico", Icon = "decod_epico", Count = number(decoders.Epico) },
		{ Id = "Parts", Icon = "pecas", Count = number(s.Parts) },
		{ Id = "Cookies", Icon = "biscoito_ouro", Count = number(looks.Cookies) },
		{ Id = "Smoke", Icon = "fumaca", Count = number(escape.Smoke) },
		{ Id = "Banana", Icon = "casca_banana", Count = number(escape.Banana) },
	}
	-- a planta achada numa vitrine espera a arma dela ser comprada
	local plans, own = 0, box(s.Weapons)
	for id, has in box(s.Blueprints) do
		if has == true and number(own[id]) == 0 then
			plans += 1
		end
	end
	if plans > 0 then
		table.insert(bag, { Id = "Plan", Icon = "planta", Count = plans })
	end
	return bag
end

function MenuRules.Decoders(state: any): { Pocket }
	local list: { Pocket } = {}
	local decoders = box(box(state).Decoders)
	for i = #DECODERS, 1, -1 do
		local count = number(decoders[DECODERS[i]])
		if count > 0 then
			table.insert(list, { Id = DECODERS[i], Icon = "decod_" .. string.lower(DECODERS[i]), Count = count })
		end
	end
	return list
end

function MenuRules.Picture(names: { string }): string
	for _, name in names do
		if (AssetIds[name] or "") ~= "" then
			return AssetIds[name]
		end
	end
	return ""
end

function MenuRules.May(screen: { [string]: any }): boolean
	for _, reason in STOPS do
		if screen[reason] then
			return false
		end
	end
	return true
end

return MenuRules
