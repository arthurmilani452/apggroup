--[[
	O que o estilo das telas (StarterPlayerScripts/Skin) veste: cartão com canto redondo e contorno, sim; disco (canto 999), nunca. O marco que flutua em
	cima do alvo (Wayfinder) é um disco num BillboardGui, com o tamanho em escala: vestido como cartão, a moldura esticava umas 27 vezes e uma
	placa amarela tampava a tela inteira. O vestido do estilo "Calçadão" é feito de quadros do tamanho do objeto: nada passa dele, nem num canto 999.
	Usa o Lune (@lune/roblox) para as peças de tela de verdade.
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
		for _, class in { "Instance", "UDim", "UDim2", "Color3", "ColorSequence", "NumberSequence", "Rect", "Enum", "Vector2" } do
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

	-- e quem veste de propósito nunca recebe uma camada maior que ele (só o balão de fala é imagem, e a dele passa um pouco)
	Skin.Enable()
	local function layers(target)
		local found = {}
		for _, child in target:GetChildren() do
			if string.sub(child.Name, 1, 4) == "Skin" then
				found[child.Name] = child
			end
		end
		return found
	end
	for _, options in { {}, { Button = true }, { Kind = "painel" } } do
		local target = frame(999, U.fromScale(0.8, 0.8))
		Skin.Dress(target, options)
		for name, layer in layers(target) do
			t.check(layer:IsA("Frame") and layer.Size.X.Scale <= 1 and layer.Size.X.Offset <= 0 and layer.Size.Y.Scale <= 1, name .. " passa do objeto num canto 999")
		end
	end
	local speech = frame(999, U.fromScale(0.8, 0.8))
	Skin.Dress(speech, { Kind = "balao" })
	t.check(widest(speech) > 0 and widest(speech) <= 60, "moldura de " .. widest(speech) .. " px num canto 999")

	-- o cartão e o botão: a beirada escura embaixo, o corpo por cima dela e o brilho no alto. A cor continua no objeto
	local color = roblox.Color3.fromRGB(79, 226, 102)
	local card, button = frame(14, U.fromOffset(300, 120)), frame(14, U.fromOffset(200, 50), "TextButton")
	for _, target in { card, button } do
		target.BackgroundColor3 = color
		Skin.Dress(target, { Button = target == button })
		local made = layers(target)
		t.check(made.SkinFoot ~= nil and made.SkinFill ~= nil and made.SkinLight ~= nil, "faltou camada em " .. target.ClassName)
		t.eq(made.SkinFill.Size, U.new(1, 0, 1, if target == button then -5 else -6), "o corpo deixa a beirada de fora")
		t.eq(target.BackgroundTransparency, 1, "o fundo do objeto dá lugar ao vestido")
		t.eq(target.BackgroundColor3, color, "e a cor pedida continua nele")
		local _, _, bright = made.SkinFill.UIGradient.Color.Keypoints[1].Value:ToHSV()
		local _, _, dark = made.SkinFoot.BackgroundColor3:ToHSV()
		t.check(bright > dark + 0.2, "a beirada é bem mais escura que o corpo")
	end
	t.eq(Skin.Lip(button), 5, "o botão desce a altura da beirada")
	t.eq(Skin.Lip(card), nil, "o cartão não afunda")
	t.check(Skin.HasFoot(button) and not Skin.HasFoot(card), "só o botão tem onde afundar")

	-- os tons do estilo: as duas cores exatas; a transparência vale para todas as camadas
	for name, pair in Config.UI.Kit.Tones do
		local target = frame(14, U.fromOffset(300, 120))
		Skin.Dress(target, { Tone = name })
		local colors = layers(target).SkinFill.UIGradient.Color.Keypoints
		t.eq(colors[1].Value:ToHex(), roblox.Color3.fromHex(pair[1]):ToHex(), name .. ", em cima")
		t.eq(colors[#colors].Value:ToHex(), roblox.Color3.fromHex(pair[2]):ToHex(), name .. ", embaixo")
	end
	Skin.Fade(card, 0.4)
	for name, layer in layers(card) do
		t.check(math.abs(layer.BackgroundTransparency - 0.4) < 0.001, name .. " não clareou")
	end
	-- cinza (indisponível): sem o brilho
	local off = frame(14, U.fromOffset(200, 50), "TextButton")
	off.BackgroundColor3 = roblox.Color3.fromHex(Config.UI.Colors.Desligado)
	Skin.Dress(off, { Button = true })
	t.check(not layers(off).SkinLight.Visible, "o botão desligado não brilha")
end
