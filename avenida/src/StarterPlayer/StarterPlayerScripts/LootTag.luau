--[[
	LootTag (ModuleScript em StarterPlayer > StarterPlayerScripts): o aviso do roubo. O saco de dinheiro com uma etiqueta de couro costurada, amarrada nele por
	um cordão: numa chapinha vermelha, a palavra; na janela da etiqueta, a foto da loja, o nome dela e quanto está no malote. Pequeno e calmo: a etiqueta balança uma vez, o dinheiro conta até o
	valor, o saco dá uma enchidinha, e tudo some subindo. Nada treme. (Era um estouro de quadrinho com ASSALTO! no meio da tela.)
	  LootTag.New(tela, { Word, Shop?, Icon?, Title?, Money?, Run? }) -> Tag     Word = a palavra da chapinha vermelha (ASSALTO!, ESCAPOU!); Shop = a loja da foto;
	                         Icon = um desenho no lugar dela; Title = o nome da loja; Run = o que a entrega premiada dá a este saco (HaulTag.Run)
	  tag.Fade(segundos)     apaga; quem criou a tela é que a destrói
	O desenho da etiqueta é o toy_ficha (art/telas3d/pecas.py); as medidas, Config.UI.LootTag.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local LootTag = {}

local L = Config.UI.LootTag
local MIDDLE = Vector2.new(0.5, 0.5)

export type Tag = { Frame: Frame, Fade: (number) -> () }

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function LootTag.New(parent: Instance, o: { Word: string, Shop: string?, Icon: string?, Title: string?, Money: number?, Run: any? }): Tag
	local calm = UI.lessMotion()
	local holder = UI.create("Frame", {
		Name = "LootTag", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, L.Y), Size = UDim2.fromOffset(L.Size[1], L.Size[2]), BackgroundTransparency = 1, Parent = parent,
	})
	local camera = Workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else nil
	UI.autoScale(holder, if view and math.min(view.X, view.Y) < L.Below then L.Phone else 1) -- (no celular a escala da tela deixaria a letra miúda demais)

	-- o braço da etiqueta gira em volta do nó do saco, que é o meio dele
	local arm = UI.create("Frame", {
		Name = "Arm", AnchorPoint = MIDDLE, Position = UDim2.fromOffset(L.Knot[1], L.Knot[2]), Size = UDim2.fromOffset(2 * L.Size[1], 2 * L.Size[2]), BackgroundTransparency = 1, Parent = holder,
	})
	local x0, y0 = L.Size[1] + L.Tag[1] - L.Knot[1], L.Size[2] + L.Tag[2] - L.Knot[2] -- o canto da etiqueta, no braço
	local function at(x: number, y: number): UDim2
		return UDim2.fromOffset(x0 + x, y0 + y)
	end
	Toy.Image(arm, "Tag", "toy_ficha", { Position = at(-L.Out[1], -L.Out[2]), Size = UDim2.fromOffset(L.W + L.Out[1] + L.Out[3], L.H + L.Out[2] + L.Out[4]) })
	local W = L.Window
	local left = W[1] + L.Pad
	local picture = if o.Shop then Toy.Photo(o.Shop) else o.Icon
	if picture then
		local P = L.Photo
		local photo = UI.create("Frame", {
			Name = "Photo", AnchorPoint = MIDDLE, Position = at(W[1] + L.Pad + P.W / 2, W[2] + W[4] / 2 + P.Down), Size = UDim2.fromOffset(P.W, P.H), BackgroundTransparency = 1, Rotation = P.Tilt, Parent = arm,
		})
		if o.Shop then
			UI.create("Frame", { Name = "PhotoBack", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, Skin = false, Parent = photo })
		end
		Toy.Image(photo, "Picture", picture, {
			AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = if o.Shop then UDim2.new(1, -2 * P.Rim, 1, -2 * P.Rim) else UDim2.fromScale(1, 1),
			ScaleType = if o.Shop then Enum.ScaleType.Crop else Enum.ScaleType.Fit, ZIndex = 2,
		})
		left += P.W + L.Pad
	end
	local wide = W[1] + W[3] - L.Pad - left
	if o.Title then
		UI.create("TextLabel", {
			Name = "Title", Position = at(left, W[2] + L.Title.Top), Size = UDim2.fromOffset(wide, L.Title.Size), BackgroundTransparency = 1, Font = UI.Font, Text = o.Title, TextScaled = true,
			TextColor3 = rgb(L.Ink), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = arm,
		})
	end
	local plate = L.Plate
	UI.label({
		Name = "Word", AnchorPoint = MIDDLE, Position = at(plate[1] + plate[3] / 2, plate[2] + plate[4] / 2), Size = UDim2.fromOffset(plate[3] - 2 * L.Word.Pad, L.Word.Size), Text = o.Word,
		Font = UI.TitleFont, StrokeThickness = 1.5, ZIndex = 3, Parent = arm,
	})
	local money: TextLabel? = nil
	if o.Money then
		money = UI.label({
			Name = "Money", Position = at(left, W[2] + (if o.Title then L.Money.Top else L.Money.Alone)), Size = UDim2.fromOffset(wide, L.Money.Size), Text = "", Font = UI.TitleFont, TextColor3 = rgb(L.Money.Color),
			TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = L.Money.Edge, ZIndex = 3, Parent = arm,
		})
		local stroke = (money :: TextLabel):FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Color = rgb(L.Money.Dark)
		end
	end
	local bag = Toy.Image(holder, "Bag", "malote", {
		AnchorPoint = MIDDLE, Position = UDim2.fromOffset(L.Bag.X, L.Bag.Y), Size = UDim2.fromOffset(L.Bag.Size, L.Bag.Size), ZIndex = 4,
	})

	if o.Run and (o.Run.Percent or o.Run.Double) then
		local fine, why = pcall((require(script.Parent:WaitForChild("HaulTag")) :: any).Loot, holder, arm, at, o.Run)
		if not fine then
			warn("[LootTag] HaulTag falhou:", why)
		end
	end

	-- tudo o que se vê, e como é quando está inteiro
	local seen: { { Object: any, Field: string } } = {}
	for _, d in holder:GetDescendants() do
		if d:IsA("ImageLabel") then
			table.insert(seen, { Object = d, Field = "ImageTransparency" })
		elseif d:IsA("TextLabel") then
			table.insert(seen, { Object = d, Field = "TextTransparency" })
		elseif d:IsA("UIStroke") then
			table.insert(seen, { Object = d, Field = "Transparency" })
		elseif d.Name == "PhotoBack" or d.Name == "Chip" or d.Name == "Double" or d.Name == "Red" then
			table.insert(seen, { Object = d, Field = "BackgroundTransparency" })
		end
	end
	local function show(on: boolean, seconds: number)
		local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, if on then Enum.EasingDirection.Out else Enum.EasingDirection.In)
		for _, row in seen do
			TweenService:Create(row.Object, info, { [row.Field] = if on then 0 else 1 }):Play()
		end
	end
	for _, row in seen do
		row.Object[row.Field] = 1
	end
	show(true, L.In)
	local home = holder.Position
	if not calm then
		holder.Position = home - UDim2.fromOffset(0, L.Drop)
		TweenService:Create(holder, TweenInfo.new(L.In * 1.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = home }):Play()
		arm.Rotation = L.Swing.From
		TweenService:Create(arm, TweenInfo.new(L.Swing.Time, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Rotation = 0 }):Play()
	end
	if money and o.Money then
		local label = money
		UI.countTo(label, 0, o.Money, L.Count, function(value: number)
			label.Text = PanelKit.Money(value)
		end)
		if not calm then
			task.delay(L.Count, function()
				if bag.Parent then
					UI.pulse(bag, L.Bag.Puff)
				end
			end)
		end
	end
	return {
		Frame = holder,
		Fade = function(seconds: number)
			show(false, seconds)
			if not calm then
				TweenService:Create(holder, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = home - UDim2.fromOffset(0, L.Drop) }):Play()
			end
		end,
	}
end

return LootTag
