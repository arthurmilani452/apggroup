--[[
	A pessoa correndo pela avenida, fora do Roblox: o ModelCull DE VERDADE (ou o texto de outra versão dele) com o mapa de verdade: as âncoras do .rbxlx, no
	lugar e com os atributos delas, e o tamanho, as peças e os triângulos de cada modelo do models.json. A câmera vai 12,5 studs atrás, olhando para a frente.
	Conta o que se vê: quem apareceu (ou sumiu) de um quadro para o outro dentro da vista, e quanto trabalho caiu num quadro só.
	Quem usa: tests/corre_tela_spec.
	  local Correr = require(isto)(readFile, load)      load("Config") = o módulo do Shared
	  local w = Correr.World({ source?, touch, low?, more?, auto?, fps? })
	  w.settle(segundos)               parado, a tela assenta, e a conta começa de novo
	  w.stand(segundos)                parado, contando
	  w.run(ate_x, velocidade)         corre; w.back = true olha para trás enquanto corre; w.z = em que lado da rua
	  w.go(x)                          a câmera pula para lá num quadro só (nasceu, voltou para a base)
	  w.stats()                        o que juntou desde o último w.reset(): veja o fim deste arquivo
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local MODELS = "avenida/art/blender/out/models.json"
local CULL = "avenida/src/StarterPlayer/StarterPlayerScripts/ModelCull.luau"
local BACK, HIGH = 12.5, 8 -- a câmera do jogo atrás da pessoa
local WIDE = math.tan(math.rad(35)) * 16 / 9 -- a metade da largura da vista num computador (70 graus de altura)
local JUMP = 0.34 -- mudou mais que isto num quadro só: aparece (ou some) de repente
local LEAST = 0.5 -- graus: menor que isto (uns 8 pixels num monitor) ninguém nota

type Row = { name: string, attrs: { [string]: any }, x: number, y: number, z: number, folder: string, shop: string?, size: number, parts: number, tris: number }

return function(readFile: (string) -> string, load: (string) -> any): any
	local Correr = {}
	local rows: { Row }? = nil

	-- as âncoras do mapa de verdade
	function Correr.Rows(): { Row }
		if rows then
			return rows
		end
		local models = {}
		for _, row in serde.decode("json", readFile(MODELS)) do
			models[row.name] = row
		end
		local out: { Row } = {}
		local space = roblox.deserializePlace(readFile(PLACE)):GetService("Workspace")
		for _, folder in space:GetChildren() do
			for _, d in folder:GetDescendants() do
				local name = if d.ClassName == "Model" then d:GetAttribute("Model3D") else nil
				local ghost: any, model = name and d:FindFirstChild("Anchor"), models[name]
				if ghost and model then
					local scale = d:GetAttribute("Model3DScale")
					local k: any = if type(scale) == "number" then { scale, scale, scale } elseif scale then { scale.X, scale.Y, scale.Z } else { 1, 1, 1 }
					local p = ghost.CFrame.Position
					table.insert(out, {
						name = d.Name, attrs = d:GetAttributes(), x = p.X, y = p.Y, z = p.Z, folder = folder.Name,
						shop = if d.Parent.Parent == folder then d.Parent.Name else nil,
						size = math.max(model.size[1] * k[1], model.size[2] * k[2], model.size[3] * k[3]), parts = #model.parts, tris = model.drawn,
					})
				end
			end
		end
		rows = out
		return out
	end

	function Correr.World(spec: any): any
		local kit = luau.load(readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
		local V, at = roblox.Vector3.new, roblox.CFrame.new
		local dt = 1 / (spec.fps or 60)
		local w: any = { now = 1000, warns = {}, beat = kit.signal(), x = 60, z = 0, visits = 0, back = false }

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
			elseif class == "Model" then
				node.DescendantAdded = kit.signal()
			end
			if parent then
				node.Parent = parent
			end
			return node
		end

		local space, me = new("Folder", "Workspace"), new("Player", "Player")
		space.DescendantAdded = kit.signal()
		w.space, w.me = space, me
		local holders: { [string]: any } = {}
		local list = {}
		for _, row in Correr.Rows() do
			local folder = holders[row.folder] or new("Folder", row.folder, space)
			holders[row.folder] = folder
			local home = folder
			if row.shop then
				local key = row.folder .. "/" .. row.shop
				home = holders[key] or new("Model", row.shop, folder)
				holders[key] = home
			end
			local a = new("Model", row.name)
			for k, v in row.attrs do
				rawget(a, "marks")[k] = v
			end
			new("Part", "Anchor", a).CFrame = at(row.x, row.y, row.z)
			local clone = new("Model", "Model3D", a)
			rawset(clone, "GetExtentsSize", function() return V(row.size, row.size / 2, 1) end)
			local parts = {}
			for i = 1, row.parts do
				parts[i] = new("Part", "Peca", clone)
			end
			a:SetAttribute("Swapped", true)
			a.Parent = home
			table.insert(list, { row = row, anchor = a, clone = clone, first = parts[1], last = parts[#parts], see = 1 })
		end

		local Rules = load("CullRules")
		local rules = setmetatable({
			Hidden = function(...)
				w.visits += 1
				return Rules.Hidden(...)
			end,
		}, { __index = Rules })
		local env = setmetatable({
			script = nil,
			game = { GetService = function(_, service)
				return ({
					Players = { LocalPlayer = me }, RunService = { Heartbeat = w.beat }, Workspace = space, UserInputService = { TouchEnabled = spec.touch == true },
					ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end },
				} :: any)[service] or error("o corte pediu o serviço " .. service)
			end },
			os = { clock = function() return w.now end }, task = { spawn = function(f, ...) coroutine.wrap(f)(...) end },
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
			require = function(name: string): any return if name == "CullRules" then rules else load(name) end,
		}, { __index = getfenv() })
		-- a primeira varredura espera um quadro de vez em quando: aqui ela vai de uma vez
		rawset(w.beat, "Wait", function() end)

		local sum: any
		function w.reset()
			sum = { seconds = 0, frames = 0, pops = 0, gone = 0, worst = 0, visits = 0, moved = 0, parts = 0, tris = 0, inParts = 0, inTris = 0, mostIn = 0, names = {}, clear = 0, fading = 0 }
		end
		w.reset()

		local function aim()
			local look = if w.back then -1 else 1
			local eye = V(w.x - look * BACK, HIGH, w.z)
			space.CurrentCamera = { CFrame = roblox.CFrame.lookAt(eye, eye + V(look, 0, 0)), ViewportSize = roblox.Vector2.new(1920, 1080) }
			return eye, look
		end
		aim()

		local function frame()
			local eye, look = aim()
			w.now += dt
			w.visits = 0
			w.beat:Fire(dt)
			local moved, parts, tris, inParts, inTris, fading = 0, 0, 0, 0, 0, 0
			for _, one in list do
				local row = one.row
				local on = rawget(one.clone, "props").Parent == one.anchor
				local see = if on then 1 - math.max(one.first.LocalTransparencyModifier, one.last.LocalTransparencyModifier) else 0
				if on ~= one.on then
					moved += if one.on == nil then 0 else row.parts
					one.on = on
				end
				local dx, dz = (row.x - eye.X) * look, math.abs(row.z - eye.Z)
				local far = math.sqrt(dx * dx + dz * dz)
				local seen = dx > 0 and dz <= dx * WIDE + row.size / 2
				local change = see - one.see
				if math.abs(change) > JUMP and seen then
					local wide = math.deg(2 * math.atan(row.size / 2 / far))
					if wide > LEAST then
						if change > 0 then
							sum.pops += 1
							sum.worst = math.max(sum.worst, wide)
							sum.names[row.name] = (sum.names[row.name] or 0) + 1
						else
							sum.gone += 1
						end
					end
				end
				one.see = see
				if on and see > 0 then
					parts += row.parts
					tris += row.tris
					if seen then
						inParts += row.parts
						inTris += row.tris
					end
					if see < 1 then
						fading += row.parts
					end
				end
			end
			sum.frames += 1
			sum.seconds += dt
			sum.visits = math.max(sum.visits, w.visits)
			sum.moved = math.max(sum.moved, moved)
			sum.fading = math.max(sum.fading, fading)
			sum.parts += parts
			sum.tris += tris
			sum.inParts += inParts
			sum.inTris += inTris
			sum.mostIn = math.max(sum.mostIn, inParts)
		end

		function w.stand(seconds: number)
			for _ = 1, math.ceil(seconds / dt) do
				frame()
			end
		end
		function w.settle(seconds: number)
			aim()
			for _ = 1, math.ceil(seconds / dt) do
				w.now += dt
				w.beat:Fire(dt)
			end
			frame()
			w.reset()
		end
		function w.run(x: number, speed: number)
			local way = if x > w.x then 1 else -1
			while (x - w.x) * way > 0 do
				w.x += way * speed * dt
				frame()
			end
		end
		function w.go(x: number)
			w.x = x
			frame()
		end
		function w.find(test: (Row) -> boolean): { any }
			local out = {}
			for _, one in list do
				if test(one.row) then
					table.insert(out, one)
				end
			end
			return out
		end
		-- pops e gone = por segundo, dentro da vista, maiores que LEAST graus; worst = o maior deles, em graus; visits e moved = o pior quadro (âncoras olhadas e
		-- peças postas ou tiradas do mapa); parts e tris = na média, o que a tela tem; inParts e inTris = o que cai dentro da vista; mostIn = o pior quadro disso
		function w.stats(): any
			local n = math.max(1, sum.frames)
			return {
				pops = sum.pops / sum.seconds, gone = sum.gone / sum.seconds, worst = sum.worst, visits = sum.visits, moved = sum.moved, fading = sum.fading,
				parts = sum.parts / n, tris = sum.tris / n, inParts = sum.inParts / n, inTris = sum.inTris / n, mostIn = sum.mostIn, names = sum.names, seconds = sum.seconds,
			}
		end

		if spec.auto then
			me:SetAttribute("LowGfxAuto", true)
		end
		if spec.more then
			me:SetAttribute("LowGfxMore", true)
		end
		if spec.low then
			me:SetAttribute("LowGfx", true)
		end
		w.Cull = luau.load(luau.compile(spec.source or readFile(CULL)), { debugName = "ModelCull", environment = env })()
		w.Cull.Start()
		return w
	end

	return Correr
end
