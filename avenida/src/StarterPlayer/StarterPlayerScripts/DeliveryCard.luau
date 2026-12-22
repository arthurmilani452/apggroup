-- Uma entrega substitui a anterior, inclusive se a câmera ainda estiver em órbita.
local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Tweens = game:GetService("TweenService")
local Config = require(Shared.Config)
local Locale = require(Shared.Locale)
local UI = require(script.Parent.UIKit)
local Sound = require(script.Parent.UISound)
local Card = {}
local D = Config.UI.Delivery
local palette = Config.UI.Comic
local ink = Color3.fromHex(palette.Ink)
local paper = Color3.fromHex(palette.Paper)
local gold = Color3.fromHex(palette.Action)
local green = Color3.fromHex(palette.Gain)
local serial = 0
local current: ScreenGui? = nil

local function rewards(drops)
	local rows = {}
	local function group(items, key, nameFor)
		local ids = {}
		for id in items or {} do
			table.insert(ids, id)
		end
		table.sort(ids)
		for _, id in ids do
			table.insert(rows, Locale.T(key, { name = nameFor(id), count = items[id] }))
		end
	end
	if type(drops) == "table" then
		group(drops.Decoders, "DROP_Decoder", function(id) return Locale.T("HUD_DEC_" .. id) end)
		group(drops.Pistons, "DROP_Piston", function(id) return Locale.T("HUD_PIS_" .. id) end)
		if type(drops.Parts) == "number" and drops.Parts > 0 then
			table.insert(rows, Locale.T("DROP_Parts", { count = drops.Parts }))
		end
		group(drops.Blueprints, "DROP_Blueprint", function(id) return Locale.T("WEAPON_" .. id) end)
	end
	return rows
end

local function dismiss()
	if current then
		current:Destroy()
		current = nil
	end
end

local function draw(gui, amount, rows, formatMoney)
	local screen = UI.create("ScreenGui", {
		Name = "AvenidaDelivery", ResetOnSpawn = false, DisplayOrder = Config.UI.Panel.ToastDisplayOrder,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = gui,
	})
	current = screen
	local lines = math.ceil(#rows / 2)
	local card = UI.create("TextButton", {
		Name = "Receipt", BackgroundColor3 = Color3.fromHex(palette.Panel), AutoButtonColor = false,
		Text = "", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.18),
		Size = UDim2.new(0.56, 0, 0, 76 + lines * 32), Parent = screen, Selectable = false,
	}, { UI.corner(15), UI.border(ink, 4), UI.create("UISizeConstraint", { MaxSize = Vector2.new(484, 1000) }) })
	local function label(name, pos, size, text, color, font, max)
		return UI.create("TextLabel", {
			Name = name, Position = pos, Size = size, Text = text, Font = font,
			TextColor3 = color, TextScaled = true, BackgroundTransparency = 1, Parent = card,
		}, { UI.create("UITextSizeConstraint", { MinTextSize = 12, MaxTextSize = max }) })
	end
	local badge = label("Title", UDim2.fromOffset(9, 10), UDim2.new(0.44, -8, 0, 52), Locale.T("DELIVERY_TITLE"), ink, Enum.Font.Bangers, 29)
	badge.BackgroundTransparency = 0
	badge.BackgroundColor3 = gold
	badge.Rotation = -3
	UI.corner(8).Parent = badge
	local value = label("Amount", UDim2.new(0.46, 0, 0, 7), UDim2.new(0.54, -10, 0, 56), "", green, Enum.Font.BuilderSansExtraBold, 38)
	local reduced = UI.reduced()
	local function paint(n)
		value.Text = "+$" .. formatMoney(n)
	end
	paint(if reduced then amount else 0)
	if not reduced then
		local counter = UI.create("NumberValue", { Parent = card })
		counter.Changed:Connect(paint)
		Tweens:Create(counter, TweenInfo.new(D.Count, Enum.EasingStyle.Quad), { Value = amount }):Play()
	end
	for i, text in rows do
		local column = (i - 1) % 2
		local full = i == #rows and column == 0
		local row = label("Prize" .. i, UDim2.new(column * 0.5, 8, 0, 69 + math.floor((i - 1) / 2) * 32),
			UDim2.new(if full then 1 else 0.5, -16, 0, 27), text, paper, Enum.Font.BuilderSansExtraBold, 17)
		row.BackgroundTransparency = 0
		row.BackgroundColor3 = Color3.fromHex(palette.Slot)
		UI.corner(6).Parent = row
		if not reduced then
			row.Visible = false
			task.delay(D.Count + (i - 1) * D.Step, function()
				if current == screen then
					row.Visible = true
					if not UI.reduced() then
						local size = row.Size
						row.Size = UDim2.new(size.X.Scale, size.X.Offset, 0, 1)
						Tweens:Create(row, TweenInfo.new(D.Step), { Size = size }):Play()
					end
				end
			end)
		end
	end
	local function close()
		if current == screen then
			dismiss()
		end
	end
	card.Activated:Connect(function()
		Sound.Play("UiPress")
		close()
	end)
	task.delay(D.Life, close)
end

function Card.Show(gui, amount, drops, formatMoney)
	serial += 1
	local ticket = serial
	dismiss()
	-- Orbit é assíncrona. O personagem pode levar até 0,6 s para ficar livre.
	local deadline = os.clock() + (if ticket == 1 then D.OrbitGrace else 0)
	repeat
		task.wait()
		if ticket ~= serial then
			return
		end
	until not gui:FindFirstChild("AvenidaCinema") and os.clock() >= deadline
	local ok, err = pcall(draw, gui, amount, rewards(drops), formatMoney)
	if not ok then
		dismiss()
		error(err)
	end
end

return Card
