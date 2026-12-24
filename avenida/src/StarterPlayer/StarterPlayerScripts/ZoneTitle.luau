--[[
	ZoneTitle (ModuleScript em StarterPlayer > StarterPlayerScripts): o nome da zona, bem grande, com uma frase engraçada num papel de caderno, na primeira vez
	que a pessoa entra nela nesta visita. Dura Config.ZoneTitle.Hold segundos e não trava nada: nem câmera, nem controle, nem toque. Com alguém
	atrás, malote na mão, cena ou alarme, espera a próxima vez.
	  ZoneTitle.Start()      olha a zona (ZoneLight.Current) a cada Check segundos (o Scenes chama)
	  ZoneTitle.Show(zona)   mostra agora: true se apareceu
	  ZoneTitle.Build(pai, zona) -> Frame   só o desenho (o estudo de composição usa)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local ZoneTitle = {}

local Z = Config.ZoneTitle
local rgb = SceneKit.Color
local HAND = Enum.Font.PermanentMarker
local seen: { [number]: boolean } = {}
local started = false
local serial = 0

-- a planta que as lojas da zona dão (a primeira loja ligada dela; o soco todo mundo já tem)
local function weaponOf(zone: number): string?
	for _, shop in Config.Shops do
		if type(shop) == "table" and shop.Zone == zone and shop.Enabled and shop.Weapon and shop.Weapon ~= "Soco" then
			return shop.Weapon
		end
	end
	return nil
end

function ZoneTitle.Build(parent: Instance, zone: number): Frame
	local box = UI.create("Frame", { Name = "ZoneTitle", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, Z.Y), Size = UDim2.fromOffset(Z.W, 210), Rotation = Z.Tilt, BackgroundTransparency = 1, Parent = parent })
	local fit = UI.autoScale(box)
	fit.Name = "Fit"
	local wide = math.min(Z.W, UI.viewport().X / fit.Scale - 28) -- o celular em pé é mais estreito que o letreiro
	box.Size = UDim2.fromOffset(wide, 210)
	local name = string.gsub(Locale.T("ZONE_" .. zone), "^%d+%s*·%s*", "")
	UI.create("TextLabel", {
		Name = "Name", Size = UDim2.new(1, 0, 0, 112), BackgroundTransparency = 1, Font = UI.TitleFont, Text = name, TextScaled = true, TextColor3 = rgb(Z.Colors[zone] or Z.Colors[1]), ZIndex = 3, Parent = box,
	}, { UI.create("UIStroke", { Color = UI.Colors.Shadow, Thickness = 7 }), UI.create("UITextSizeConstraint", { MaxTextSize = Z.Name, MinTextSize = 22 }) })
	-- o papel rasgado do caderno, com a letra de canetão
	local paper = UI.create("Frame", { Name = "Paper", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 104), Size = UDim2.fromOffset(math.min(620, wide), 54), Rotation = -Z.Tilt * 0.6, BackgroundColor3 = rgb(Z.Paper), BorderSizePixel = 0, ZIndex = 4, Parent = box }, { UI.corner(5), UI.border(UI.Colors.Shadow, 4) })
	UI.create("TextLabel", { Name = "Joke", Position = UDim2.fromOffset(16, 4), Size = UDim2.new(1, -32, 1, -8), BackgroundTransparency = 1, Font = HAND, Text = Locale.T("ZONE_JOKE_" .. zone), TextScaled = true, TextColor3 = rgb(Z.Ink), ZIndex = 5, Parent = paper }, {
		UI.create("UITextSizeConstraint", { MaxTextSize = Z.Joke, MinTextSize = 22 }),
	})
	local weapon = weaponOf(zone)
	if weapon then
		UI.create("TextLabel", {
			Name = "Tip", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 166), Size = UDim2.new(1, 0, 0, 32), BackgroundTransparency = 1, Font = UI.NumberFont, Text = Locale.T("ZONE_TIP", { weapon = Locale.T("WEAPON_" .. weapon) }), TextSize = Z.Tip,
			TextColor3 = UI.Colors.White, ZIndex = 4, Parent = box,
		}, { UI.create("UIStroke", { Color = UI.Colors.Shadow, Thickness = 3 }) })
	end
	return box
end

function ZoneTitle.Show(zone: number): boolean
	local playerGui = Players.LocalPlayer:FindFirstChild("PlayerGui")
	if not playerGui or not Z.Colors[zone] then
		return false
	end
	serial += 1
	local mine = serial
	local old = playerGui:FindFirstChild("AvenidaZoneTitle")
	if old then
		old:Destroy()
	end
	local gui = UI.create("ScreenGui", { Name = "AvenidaZoneTitle", DisplayOrder = Z.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, Parent = playerGui })
	local group = UI.create("CanvasGroup", { Name = "Group", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, GroupTransparency = 1, Parent = gui })
	local box = ZoneTitle.Build(group, zone)
	local still = SceneKit.Still()
	local rest = box.Position
	if not still then -- entra escorregando de lado, como quem chega atrasado
		box.Position = rest + UDim2.fromScale(-0.12, 0)
	end
	TweenService:Create(group, TweenInfo.new(Z.In), { GroupTransparency = 0 }):Play()
	TweenService:Create(box, TweenInfo.new(if still then 0 else Z.In * 1.6, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = rest }):Play()
	FX.Sound("UiOpen", nil, 0.5)
	task.delay(Z.In + Z.Hold, function()
		if mine ~= serial then
			return
		end
		TweenService:Create(group, TweenInfo.new(Z.Out), { GroupTransparency = 1 }):Play()
		if not still then
			TweenService:Create(box, TweenInfo.new(Z.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = rest + UDim2.fromScale(0.1, 0) }):Play()
		end
		task.delay(Z.Out + 0.05, function()
			gui:Destroy()
		end)
	end)
	return true
end

function ZoneTitle.Start()
	if started then
		return
	end
	started = true
	while true do
		task.wait(Z.Check)
		local zone = ZoneLight.Current()
		if zone and zone > 0 and not seen[zone] and Z.Colors[zone] and SceneKit.Calm() and not SceneKit.Busy() then
			seen[zone] = true
			ZoneTitle.Show(zone)
		end
	end
end

return ZoneTitle
