--[[
	O corte dos modelos de longe, na tela: o ModelCull DE VERDADE (com o CullRules, o GfxRules e o Config) num mundo de mentira. Aqui, o que some junto
	com um modelo, para nada ficar solto no ar: os letreiros dele e, com a fachada de uma loja, a loja inteira. E tudo volta como estava.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local SHARED = "ReplicatedStorage/Shared/"

return function(t)
	local Config = t.require(SHARED .. "Config")
	local L, D = Config.LowGfx, Config.Details
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local V, at = roblox.Vector3.new, roblox.CFrame.new

	-- uma Instance de mentira com o que o corte usa a mais que as do telacao
	local function new(class: string, name: string, parent: any?): any
		local node = kit.Instance.new(class)
		node.Name = name
		rawset(node, "GetAttributes", function(self) return table.clone(rawget(self, "marks")) end)
		rawset(node, "IsDescendantOf", function(self, other)
			local up = self.Parent
			while up and up ~= other do
				up = up.Parent
			end
			return up ~= nil
		end)
		if class == "Part" then
			node.LocalTransparencyModifier = 0
		elseif class == "SurfaceGui" then
			node.MaxDistance = 1000
		elseif class == "Model" then
			node.DescendantAdded = kit.signal()
		end
		if parent then
			node.Parent = parent
		end
		return node
	end
	-- uma âncora em (x, 0, z), já com o modelo do Blender (uma peça) de `size` studs
	local function anchor(parent: any, name: string, x: number, z: number, size: number, marks: { [string]: any }?): any
		local a = new("Model", name)
		a:SetAttribute("Model3D", name)
		for k, v in marks or {} do
			a:SetAttribute(k, v)
		end
		new("Part", "Anchor", a).CFrame = at(x, 0, z)
		local clone = new("Model", "Model3D", a)
		rawset(clone, "GetExtentsSize", function() return V(size, size / 2, 1) end)
		new("Part", "Corpo", clone)
		a.Parent = parent
		return a
	end

	local function World(): any
		local w: any = { warns = {}, now = 0, beat = kit.signal() }
		local space, me = new("Folder", "Workspace"), new("Player", "Player")
		w.space, w.me = space, me
		space.DescendantAdded = kit.signal()
		space.CurrentCamera = { CFrame = at(0, 10, 0) }
		local shops, map = new("Folder", "SmallShops", space), new("Folder", "Map", space)
		w.shop = new("Model", "Padaria", shops)
		w.front = anchor(w.shop, "Fachada", 100, 0, 36)
		w.sign = new("SurfaceGui", "Nome", w.front.Anchor)
		local hall = new("Model", "Hall", w.shop)
		w.wall, w.ghost = new("Part", "WallL", hall), new("Part", "Porta", hall)
		w.ghost.LocalTransparencyModifier = 1 -- outro script já a tinha apagado
		w.board = new("SurfaceGui", "Cardapio", w.wall)
		w.board.MaxDistance = 90
		w.item = anchor(w.shop, "LootItem", 104, 8, 3, { Pivot_Item = true }) -- gira na vitrine: nunca sai do mapa sozinho
		w.room = anchor(w.shop, "Sala", 100, 10, 34, { CullAt = 150 })
		w.plate = anchor(map, "Placa", 90, 20, 8)
		w.letters = new("SurfaceGui", "Texto", w.plate.Anchor)
		w.letters.MaxDistance = 0
		w.tower = anchor(map, "Torre", 110, -20, 14, { CullSize = 100 })
		w.other = anchor(map, "Fachada", 100, 40, 36) -- o nome igual, fora das pastas das lojas
		w.loose = new("Part", "Muro", map)
		local env = setmetatable({
			script = nil,
			game = { GetService = function(_, service)
				return ({
					Players = { LocalPlayer = me }, RunService = { Heartbeat = w.beat }, Workspace = space,
					ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end },
				} :: any)[service] or error("o corte pediu o serviço " .. service)
			end },
			os = { clock = function() return w.now end }, task = { spawn = function(f, ...) f(...) end },
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
			require = function(name: string): any return t.require(SHARED .. name) end,
		}, { __index = getfenv() })
		w.Cull = luau.load(luau.compile(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ModelCull.luau")), { debugName = "ModelCull", environment = env })()
		function w.look(x: number, z: number?)
			space.CurrentCamera.CFrame = at(x, 10, z or 0)
			for _ = 1, 3 do
				w.now += 1 / 60
				w.beat:Fire(1 / 60)
			end
		end
		function w.on(a: any): boolean
			return a:FindFirstChild("Model3D") ~= nil
		end
		-- uma coisa chega na loja agora (o modelo que o servidor pôs atrasado): o motor avisa por ela e por tudo o que ela traz
		function w.arrive(node: any, parent: any)
			node.Parent = parent
			for _, d in { node, table.unpack(node:GetDescendants()) } do
				w.shop.DescendantAdded:Fire(d)
				space.DescendantAdded:Fire(d)
			end
		end
		w.Cull.Start()
		return w
	end

	-- gráficos normais: de longe, só o que é de dentro da loja some; a loja e os letreiros ficam
	local w = World()
	w.look(100 + 900)
	t.check(w.on(w.front) and w.on(w.plate) and w.on(w.tower) and not w.on(w.room), "sem gráficos leves, de longe só a sala some")
	t.check(w.wall.LocalTransparencyModifier == 0 and w.board.MaxDistance == 90 and w.letters.MaxDistance == 0 and w.shop:GetAttribute("Folded") == nil, "nada mais muda")

	-- gráficos leves: a fachada leva a loja inteira, e a placa leva a letra
	local model, item = w.front.Model3D, w.item.Model3D
	w.me:SetAttribute("LowGfx", true)
	w.look(110 + 100 * L.SizeFactor - 5)
	t.check(not w.on(w.front) and not w.on(w.plate), "longe demais: a fachada e a placa somem")
	t.check(w.wall.LocalTransparencyModifier == 1 and w.sign.MaxDistance > 0 and w.sign.MaxDistance < 1, "a parede e o letreiro da loja também")
	t.check(w.board.MaxDistance < 1 and w.board.MaxDistance > 0, "e o letreiro que estava na parede (0 seria sem limite)")
	t.check(w.on(w.item) and w.item.Model3D.Corpo.LocalTransparencyModifier == 1, "o item da vitrine se apaga sem sair do mapa: quem o gira não nota")
	t.check(w.letters.MaxDistance > 0 and w.letters.MaxDistance < 1, "a letra da placa apaga com ela")
	t.eq(w.shop:GetAttribute("Folded"), true, "quem esconde peça da loja sabe que ela está apagada")
	t.check(w.loose.LocalTransparencyModifier == 0, "o que não é da loja não muda")
	t.check(not w.on(w.other), "outra fachada, fora das lojas, some sozinha")
	t.check(w.on(w.tower), "a torre conta como se tivesse 100 studs: fica com o cabo dela")

	-- de volta: o mesmo modelo, e tudo como estava
	w.look(150)
	t.check(w.front.Model3D == model and w.item.Model3D == item and w.on(w.plate) and w.on(w.room), "perto: os mesmos modelos voltam")
	t.check(w.wall.LocalTransparencyModifier == 0 and w.item.Model3D.Corpo.LocalTransparencyModifier == 0, "a parede e o item voltam")
	t.eq(w.ghost.LocalTransparencyModifier, 1, "o que outro script apagou continua apagado")
	t.check(w.sign.MaxDistance == 1000 and w.board.MaxDistance == 90 and w.letters.MaxDistance == 0, "cada letreiro com a distância dele")
	t.eq(w.shop:GetAttribute("Folded"), nil, "e a loja avisa que voltou")

	-- num servidor novo os modelos chegam aos poucos: o que chega com a loja já apagada não fica solto no ar
	w.look(900)
	local door, banner = new("Model", "PortaNova"), new("SurfaceGui", "Faixa")
	local leaf = new("Part", "Folha", door)
	banner.MaxDistance, banner.Parent = 60, leaf
	w.arrive(door, w.shop)
	t.check(leaf.LocalTransparencyModifier == 1 and banner.MaxDistance > 0 and banner.MaxDistance < 1, "a porta e a faixa que chegam atrasadas se apagam também")
	local chair = new("Part", "Cadeira")
	w.arrive(chair, w.room)
	t.eq(chair.LocalTransparencyModifier, 0, "o que chega numa sala com corte próprio é com ela")
	w.arrive(door, w.shop) -- saiu e voltou com a loja apagada
	w.look(150)
	t.check(leaf.LocalTransparencyModifier == 0 and banner.MaxDistance == 60, "de perto, aparecem como são")
	local bench = new("Part", "Banco")
	w.arrive(bench, w.shop)
	t.eq(bench.LocalTransparencyModifier, 0, "com a loja à vista, o que chega aparece")

	-- o que outro script muda enquanto a loja está apagada fica como ele deixou
	w.look(900)
	w.wall.LocalTransparencyModifier, w.board.MaxDistance = 0.4, 33
	w.look(150)
	t.check(w.wall.LocalTransparencyModifier == 0.4 and w.board.MaxDistance == 33, "o que mudou no meio do caminho fica")
	w.wall.LocalTransparencyModifier = 0

	-- a torre: some na distância dela, e o segundo degrau encurta a dos outros
	w.look(110 + 100 * L.SizeFactor + L.CullMargin + 5)
	t.check(not w.on(w.tower), "bem mais longe, a torre também some")
	w.look(100 + L.More.ModelCullRange + L.More.CullMargin + 5)
	t.check(w.on(w.front) and w.wall.LocalTransparencyModifier == 0, "no primeiro degrau a loja ainda aparece aqui")
	w.me:SetAttribute("LowGfxMore", true)
	w.look(100 + L.More.ModelCullRange + L.More.CullMargin + 5)
	t.check(not w.on(w.front) and w.wall.LocalTransparencyModifier == 1, "no segundo, some inteira")

	-- desligou longe: tudo na hora
	w.me:SetAttribute("LowGfx", false)
	t.check(w.on(w.front) and w.wall.LocalTransparencyModifier == 0 and w.sign.MaxDistance == 1000 and w.shop:GetAttribute("Folded") == nil, "desligado: a loja volta na hora")

	-- aos poucos, quando foi o jogo que ligou: primeiro o mais longe
	w = World()
	w.me:SetAttribute("LowGfxAuto", true)
	w.look(700)
	w.me:SetAttribute("LowGfx", true)
	w.look(700)
	t.check(w.on(w.front) and w.wall.LocalTransparencyModifier == 0, "acabou de ligar: ainda está tudo lá")
	w.now += L.Ease.Time + 1
	w.look(700)
	w.look(700)
	t.check(not w.on(w.front) and w.wall.LocalTransparencyModifier == 1, "no fim, a loja longe sumiu inteira")

	-- a loja que sai do mapa enquanto está apagada volta a ficar como era
	w.shop.Parent = nil
	w.look(700)
	t.check(w.wall.LocalTransparencyModifier == 0 and w.sign.MaxDistance == 1000 and w.front.Model3D ~= nil, "saiu do mapa: devolve tudo")
	t.eq(#w.warns, 0, "nenhum aviso: " .. table.concat(w.warns, " | "))
	t.check(D.CullMargin > 0, "a folga do miúdo")
end
