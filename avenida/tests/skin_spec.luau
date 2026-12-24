--[[
	O que o estilo novo (StarterPlayerScripts/Skin) veste: cartão com canto redondo e contorno, sim; disco (canto 999), nunca. O marco que flutua em
	cima do alvo (Wayfinder) é um disco num BillboardGui, com o tamanho em escala: vestido como cartão, a moldura esticava umas 27 vezes e uma
	placa amarela tampava a tela inteira. Usa o Lune (@lune/roblox) para as peças de tela de verdade.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local signal = { Connect = function() end }
roblox.implementProperty("Instance", "Destroying", function()
	return signal
end)
roblox.implementMethod("Instance", "GetPropertyChangedSignal", function()
	return signal
end)

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local ids = setmetatable({}, { __index = function(_, name)
		return "rbxassetid://" .. #tostring(name)
	end })
	local shared = { WaitForChild = function(_, name)
		return name
	end }
	local function load(name, extra)
		local env = {
			game = { GetService = function(_, service)
				return if service == "ReplicatedStorage" then { WaitForChild = function()
					return shared
				end } else {}
			end },
			require = function(what)
				return if what == "AssetIds" then ids else Config
			end,
		}
		for _, class in { "Instance", "UDim", "UDim2", "Color3", "Rect", "Enum", "Vector2" } do
			env[class] = (roblox :: any)[class]
		end
		for key, value in extra or {} do
			env[key] = value
		end
		return luau.load(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/" .. name .. ".luau"), { debugName = name, environment = env })()
	end
	local Skin = load("Skin")

	local function frame(radius, size, class)
		local target = roblox.Instance.new(class or "Frame")
		target.Size = size
		local corner = roblox.Instance.new("UICorner")
		corner.CornerRadius = roblox.UDim.new(0, radius)
		corner.Parent = target
		local line = roblox.Instance.new("UIStroke")
		line.ApplyStrokeMode = roblox.Enum.ApplyStrokeMode.Border
		line.Parent = target
		return target
	end
	local function widest(target)
		local most = 0
		for _, child in target:GetChildren() do
			if child:IsA("ImageLabel") then
				most = math.max(most, child.Size.X.Offset, child.SliceScale * 10)
			end
		end
		return most
	end
	local U = roblox.UDim2

	-- cartões, como sempre
	for _, radius in { 8, 12, 18, 30, 44 } do
		t.check(Skin.IsCard(frame(radius, U.fromOffset(300, 120))), "cartão de canto " .. radius)
		t.check(Skin.IsCard(frame(radius, U.fromScale(1, 0.5))), "cartão em escala de canto " .. radius)
	end
	-- discos e pílulas, nunca: com o tamanho em pixels ou em escala
	t.check(not Skin.IsCard(frame(999, U.fromScale(0.8, 0.8))), "o marco do alvo: disco em escala não é cartão")
	t.check(not Skin.IsCard(frame(999, U.fromOffset(60, 60))), "disco em pixels")
	t.check(not Skin.IsCard(frame(99, U.fromScale(0.5, 0.5))), "disco de canto 99")
	t.check(not Skin.IsCard(frame(20, U.fromOffset(200, 40))), "pílula")

	-- e quem veste de propósito nunca recebe uma moldura gigante
	Skin.Enable()
	for _, options in { {}, { Button = true }, { Kind = "aba" }, { Kind = "balao" }, { Kind = "painel" } } do
		local target = frame(999, U.fromScale(0.8, 0.8))
		Skin.Dress(target, options)
		t.check(widest(target) > 0 and widest(target) <= 60, "moldura de " .. widest(target) .. " px num canto 999")
	end
	local card = frame(18, U.fromOffset(300, 120))
	Skin.Dress(card)
	t.check(math.abs(widest(card) - 12) < 0.01, "o cartão de canto 18 continua do mesmo jeito: " .. widest(card))
end
