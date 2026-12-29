--[[
	A placa de melhorar que fica do lado de fora do muro (BaseSign: a da esteira) aceita o toque por trás da parede invisível de cima do muro. O Roblox não
	deixa o toque passar por uma peça que segura o corpo; ele chega como um toque no mundo, e a placa vê sozinha em que botão caiu.
	BaseSign de verdade; a tela, a câmera e o raio são de mentira.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local CFrame, Vector2, Vector3 = roblox.CFrame, roblox.Vector2, roblox.Vector3

return function(t)
	local function signal()
		local s = { list = {} }
		function s:Connect(fn)
			s.list[fn] = true
			return { Disconnect = function() s.list[fn] = nil end }
		end
		function s:Fire(...)
			for fn in table.clone(s.list) do fn(...) end
		end
		return s
	end
	-- uma peça de mentira: aceita qualquer coisa
	local function thing(kind: string): any
		return setmetatable({ Kind = kind }, { __index = function() return nil end })
	end
	local function world(look: boolean): any
		local w: any = { now = 100, later = {}, bought = 0, looked = 0, wall = {}, buttons = {} }
		local tap, input = signal(), signal()
		local screen: any
		local UIKit = {
			Colors = setmetatable({}, { __index = function() return 0 end }), TitleFont = 0, lessMotion = function() return true end, label = function() return thing("TextLabel") end,
			button = function(props, _, press)
				local b = { Name = props.Name, Visible = true, Active = true, Press = press, GetAttribute = function() return nil end, FindFirstChildOfClass = function() return nil end,
					AbsolutePosition = if props.Name == "Buy" then Vector2.new(60, 150) else Vector2.new(400, 150), AbsoluteSize = Vector2.new(200, 80) }
				w.buttons[props.Name] = b
				return b
			end,
		}
		local services: any = {
			Players = { LocalPlayer = { WaitForChild = function() return {} end } }, TweenService = {},
			UserInputService = { TouchTapInWorld = tap, InputBegan = input, GetMouseLocation = function() return Vector2.new(5, 5) end },
			Workspace = {
				CurrentCamera = { ViewportPointToRay = function(_, x, y) return { Origin = Vector3.new(x, y, -20), Direction = Vector3.new(0, 0, 1) } end },
				Raycast = function(_, _, _, params) -- as peças no caminho, da mais perto à placa
					for _, row in w.wall do
						if not table.find(params.Out, row.Instance) then return row end
					end
					return nil
				end,
			},
			ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, name) return name end } end },
		}
		local modules: any = {
			CombatRules = { Passes = function(part) return part.Clear == true end }, Locale = { T = function(key) return key end },
			FX = { Folder = function() return {} end }, UIKit = UIKit,
		}
		local Sign = luau.load(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/BaseSign.luau"), {
			debugName = "BaseSign",
			environment = setmetatable({
				game = { GetService = function(_, name) return services[name] end }, script = { Parent = { WaitForChild = function(_, name) return name end } },
				require = function(name) return modules[name] end, CFrame = CFrame, Vector2 = Vector2, Vector3 = Vector3, Enum = roblox.Enum, UDim2 = roblox.UDim2,
				RaycastParams = { new = function() return { Out = {}, AddToFilter = function(self, part) table.insert(self.Out, part) end } end },
				os = { clock = function() return w.now end }, task = { delay = function(_, fn) table.insert(w.later, fn) end },
				Instance = { new = function(kind)
					local made = thing(kind)
					rawset(made, "Destroy", function() end)
					if kind == "SurfaceGui" then
						screen = made
						rawset(made, "Enabled", true)
						rawset(made, "AbsoluteSize", Vector2.new(600, 300))
					end
					return made
				end },
			}, { __index = getfenv() }) :: any,
		})()
		w.Spot = Sign.Spot
		w.sign = Sign.New({ Name = "Placa", Frame = CFrame.new(0, 0, 0), Size = { W = 10, H = 5, Up = 1, Far = 40 }, Buy = function() w.bought += 1 end, Look = if look then function() w.looked += 1 end else nil })
		local board = (screen :: any).Adornee
		w.sky = { Clear = true }
		-- o toque cai no ponto (x, y) da chapa, de frente, depois de `...` peças
		function w.touch(x, y, processed, ...)
			w.wall = {}
			for _, part in { ... } do table.insert(w.wall, { Instance = part, Normal = Vector3.new(0, 0, -1), Position = Vector3.zero }) end
			table.insert(w.wall, { Instance = board, Normal = board.CFrame:VectorToWorldSpace(Vector3.new(0, 0, -1)), Position = board.CFrame * Vector3.new(x, y, -0.15) })
			tap:Fire(Vector2.new(5, 5), processed)
			for _, fn in w.later do fn() end
			w.later = {}
		end
		w.input = input
		return w
	end

	local w = world(true)
	-- a chapa de 10 x 5 numa tela de 600 x 300: a direita de quem lê é o -X
	t.eq(w.Spot(Vector3.new(5, 2.5, 0), 10, 5, Vector2.new(600, 300)), Vector2.new(0, 0), "o canto de cima à esquerda")
	t.eq(w.Spot(Vector3.new(-5, -2.5, 0), 10, 5, Vector2.new(600, 300)), Vector2.new(600, 300), "o de baixo à direita")
	-- o botão do preço vai de (60, 150) a (260, 230): o meio dele é (160, 190); o do visual, (500, 190)
	local bx, by = (0.5 - 160 / 600) * 10, (0.5 - 190 / 300) * 5
	local lx = (0.5 - 500 / 600) * 10
	w.touch(bx, by, false, w.sky)
	t.eq(w.bought .. "," .. w.looked, "1,0", "atravessa a parede invisível e compra")
	w.touch(lx, by, false, w.sky, { Clear = true })
	t.eq(w.bought .. "," .. w.looked, "1,0", "um dedo só não aperta duas vezes seguidas")
	w.now += 1
	w.touch(lx, by, false, w.sky, { Clear = true })
	t.eq(w.bought .. "," .. w.looked, "1,1", "o outro botão")
	w.now += 1
	w.touch(0, 2, false, w.sky)
	t.eq(w.bought .. "," .. w.looked, "1,1", "fora dos botões: nada")
	w.touch(bx, by, false, { Clear = false })
	t.eq(w.bought, 1, "com uma parede de verdade na frente: nada")
	w.touch(bx, by, true, w.sky)
	t.eq(w.bought, 1, "a tela já usou esse toque: nada")
	w.buttons.Buy.Press() -- o botão recebeu o toque do jeito dele
	w.touch(bx, by, false)
	t.eq(w.bought, 2, "um toque, uma compra")
	w.now += 1
	w.buttons.Buy.Visible = false
	w.touch(bx, by, false, w.sky)
	t.eq(w.bought, 2, "no último nível o botão some, e o lugar dele não compra")
	w.buttons.Buy.Visible = true
	w.sign.Drop()
	w.touch(bx, by, false, w.sky)
	t.eq(w.bought, 2, "placa desfeita não ouve mais")
end
