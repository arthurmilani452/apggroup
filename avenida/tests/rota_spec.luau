--[[
	O caminho a pé dos bonecos do servidor (Game/Route), sem mundo: o PathfindingService e as paredes são de mentira.
	- quem volta para o lugar dele não pula móvel: dá a volta; não havendo, o caminho de lá para cá, ao contrário; de um passo ao lado; por onde veio; e só então pulando;
	- de NEAR studs de um ponto só passa ao seguinte se o corpo vai reto até ele; as marcas esquecem as voltas.
	(No mundo inteiro, com a polícia e os seguranças de verdade: volta_spec; no mapa do jogo: tools/smoke/volta_check.py.)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local Vector3, Enum = roblox.Vector3, roblox.Enum
local GAME = "avenida/src/ServerScriptService/Game/"

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local function at(x: number, z: number): any
		return Vector3.new(x, 3.2, z)
	end

	---------------------------------------------------------------- o PathfindingService de mentira: `finds(de onde, pulando, para onde)` diz se acha
	local finds: any = nil
	local asked: { any } = {}
	local service = { CreatePath = function(_, cfg: any): any
		local path: any = { Status = Enum.PathStatus.NoPath }
		local from, to = nil, nil
		function path:ComputeAsync(a: any, b: any)
			from, to = a, b
			table.insert(asked, { From = a, To = b, Jump = cfg.AgentCanJump, Radius = cfg.AgentRadius })
			path.Status = if finds(a, cfg.AgentCanJump, b) then Enum.PathStatus.Success else Enum.PathStatus.NoPath
		end
		function path:GetWaypoints(): { any }
			return { { Position = from, Tag = cfg.AgentCanJump }, { Position = to, Tag = cfg.AgentCanJump } }
		end
		return path
	end }
	local Route = luau.load(fs.readFile(GAME .. "Route.luau"), { debugName = "Route", environment = setmetatable({
		game = { GetService = function(_, name: string): any
			return if name == "PathfindingService" then service else { Shared = { Config = "Config" } }
		end },
		require = function(): any
			return Config
		end,
		Vector3 = Vector3, Enum = Enum, PathWaypoint = { new = function(p: any): any
			return { Position = p, Tag = "volta" }
		end },
	}, { __index = _G }) :: any })()

	-- as paredes: caixas { x0, z0, x1, z1, altura }; a linha para na primeira, com a folga de 1,5 do clearLine
	local walls: { any } = {}
	local function clear(a: any, b: any): boolean
		local delta = b - a
		for i = 0, 200 do
			local p = a + delta * (i / 200)
			if (b - p).Magnitude < 1.5 then
				return true
			end
			for _, w in walls do
				if p.X > w[1] and p.X < w[3] and p.Z > w[2] and p.Z < w[4] and p.Y < w[5] then
					return false
				end
			end
		end
		return true
	end

	---------------------------------------------------------------- a ordem
	local from, to = at(0, 0), at(40, 0)
	local back = { { Position = from, Tag = "volta" } }
	local function find(leap: boolean, trail: any?): any
		asked = {}
		return Route.Find(from, to, leap, clear, trail)
	end
	finds = function(): boolean
		return true
	end
	t.eq(find(false)[1].Tag, false, "de volta para o lugar dele: sem pular os móveis")
	t.eq(#asked, 1, "um pedido só")
	t.eq(asked[1].Radius, Config.GuardAI.AgentRadius, "do tamanho do segurança")
	t.eq(find(true)[1].Tag, true, "atrás de alguém: pulando, como sempre")
	finds = function(_, jump: boolean): boolean
		return jump
	end
	t.eq(find(false, back), back, "sem volta a dar nem de um passo ao lado: por onde veio, antes de sair pulando")
	t.eq(find(false)[1].Tag, true, "sem ter por onde voltar, aí pula")
	finds = function(p: any, _, q: any): boolean -- um canto fora da malha: para cá de x = 3 não se parte nem se chega
		return p.X > 3 and q.X > 3
	end
	local way = find(false)
	t.check(way ~= nil and way[1].Position == way[2].Position and (way[2].Position - at(3.5, 0)).Magnitude < 0.01, "encostado num canto: um passo para dentro, e dali")
	t.eq(find(false, back)[2].Tag, false, "e isso antes de por onde veio, que é mais comprido")
	t.eq(find(true), nil, "atrás de alguém, não: segue reto, como sempre")
	t.eq(#asked, 1, "e sem gastar mais contas com isso")
	asked = {}
	t.eq(Route.Find(from, to, false), nil, "nem no passeio, em que o lugar pode ser dentro de um móvel")
	t.eq(#asked, 2, "aí são duas contas: andando e pulando")
	finds = function(p: any, _, q: any): boolean
		return p.X > 6 and q.X > 6
	end
	way = find(false)
	t.check(way ~= nil and (way[2].Position - at(7, 0)).Magnitude < 0.01, "um passo não chega: dois")
	walls = { { 1.5, -9, 2.5, 9, 3 } } -- um balcão, mais baixo que o meio do corpo
	t.eq(find(false), nil, "através de um balcão não há passo que sirva")
	walls = { { 1.5, 0.5, 2.5, 9, 3 } } -- a linha do meio passa rente à quina; o ombro não
	t.eq(find(false), nil, "nem raspando numa quina")
	walls = { { 1.5, 1.2, 2.5, 9, 3 } }
	t.check(find(false) ~= nil, "com a quina mais longe, passa")

	---------------------------------------------------------------- a quina de mão única: dela o Roblox não acha saída (nem de um passo, nem de dois), e até ela acha caminho
	walls = {}
	finds = function(p: any): boolean
		return p.X > 12
	end
	way = find(false, back)
	t.check(way ~= nil and way[1].Position == from and way[#way].Position == to and way[1].Tag == false, "numa quina de mão única: o caminho de lá para cá, ao contrário, sem pular")
	t.eq(#asked, 2, "com duas contas: a ida, e a volta")
	t.check(asked[2].From == to and asked[2].To == from, "a segunda é de lá para cá")
	t.eq(find(true), nil, "atrás de alguém, não: segue reto, como sempre")
	t.eq(#asked, 1, "e com uma conta só")
	t.eq(Route.Find(from, to, false), nil, "no passeio também não")

	---------------------------------------------------------------- o ponto seguinte
	walls = {}
	local path = { { Position = at(0, 0) }, { Position = at(10, 0) }, { Position = at(10, 10) } }
	t.eq(Route.Next(path, 2, at(6, 0), clear), 2, "ainda longe do ponto")
	t.eq(Route.Next(path, 2, at(7.5, 0), clear), 3, "de perto, e dá para ir reto ao seguinte: já vai")
	walls = { { 0, 2, 8.9, 12, 9 } }
	t.eq(Route.Next(path, 2, at(7.5, 0), clear), 2, "com a quina no meio, primeiro chega no ponto")
	t.eq(Route.Next(path, 2, at(9, 0), clear), 3, "chegou")
	t.eq(Route.Next(path, 3, at(10, 7.5), clear), 4, "o último: acabou")
	t.eq(Route.Next(path, 4, at(10, 10), clear), 4, "e fica nisso")

	---------------------------------------------------------------- as marcas
	local trail: { any } = {}
	local function walk(list: { any })
		for _, p in list do
			Route.Mark(trail, at(p[1], p[2]))
		end
	end
	walk({ { 0, 0 }, { 2, 0 }, { 4, 0 }, { 5, 0 }, { 8, 0 } })
	t.eq(#trail, 3, "uma marca a cada 4 studs")
	walk({ { 12, 0 }, { 12, 4 }, { 12, 8 }, { 8, 8 }, { 4, 8 }, { 4, 4 }, { 4.5, 1 } })
	t.eq(#trail, 2, "deu a volta e passou de novo por ali: a volta não fica")
	walk({ { 4, -4 }, { 4, -8 } })
	local home = Route.Back(trail, at(5, -9))
	local text = {}
	for _, p in home do
		table.insert(text, ("%d,%d"):format(p.Position.X, p.Position.Z))
	end
	t.eq(table.concat(text, " "), "5,-9 4,-8 4,-4 4,0 0,0", "de volta, da última marca à primeira")
	t.eq(Route.Back({ at(0, 0) }, at(0, 0)), nil, "sem caminho andado não há por onde voltar")
end
