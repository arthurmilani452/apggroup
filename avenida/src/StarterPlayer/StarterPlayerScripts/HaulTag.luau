--[[
	HaulTag (ModuleScript em StarterPlayer > StarterPlayerScripts): a ENTREGA PREMIADA nas telas que já existem (as medidas no Shared/HaulBook.Look). Só mostra: quem
	decide e paga é o servidor (Game/Haul).
	  HaulTag.Run(personagem)                   - o que este saco leva, dos atributos que o servidor pôs: { Percent?, Step?, Double? }
	  HaulTag.Loot(aviso, braço, canto, run)    - no aviso do roubo (LootTag): a chama atrás do saco, o +20% no pé da etiqueta e o selo 2x no canto dela
	  HaulTag.Rows(dados)                       - as linhas do cartão da entrega, do "Delivered" do servidor (run e mark): o dobro, a mão quente e a marca
	  HaulTag.Height(linhas)                    - quanto elas ocupam na bandeja
	  HaulTag.Draw(cartão, alto, linhas, ainda) - desenha; ainda() = o cartão continua na tela?
	Os desenhos toy_chama e toy_dobro (art/telas3d/pecas.py) podem não ter ID ainda: sem eles a chama não aparece e o selo é feito de peças da tela.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Book = require(Shared:WaitForChild("HaulBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("HaulRules"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local HaulTag = {}

local C = UI.Colors
local L = Book.Look
local MIDDLE = Vector2.new(0.5, 0.5)
local EMBER, GOLD, CREAM = Color3.fromHex(L.Ember), Color3.fromHex(L.Gold), Color3.fromHex("#FFF3D6")

export type Run = { Percent: number?, Step: number?, Double: boolean? }
export type Row = { Id: string, Icon: string?, Seal: boolean?, Text: string, More: string, Won: boolean? }

local function drawn(image: string): boolean
	return (AssetIds[image] or "") ~= ""
end

function HaulTag.Run(character: Instance?): Run
	local step = if character then tonumber(character:GetAttribute("Hot")) else nil
	local percent = Rules.Percent(step)
	return { Percent = if percent > 0 then percent else nil, Step = step, Double = character ~= nil and character:GetAttribute("Twice") == true }
end

-- o selo 2x: o desenho, ou o mesmo lacre feito de dois círculos e a letra
local function seal(parent: Instance, center: UDim2, size: number, tilt: number, z: number): GuiObject
	if drawn("toy_dobro") then
		return Toy.Image(parent, "Double", "toy_dobro", { AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size, size), Rotation = tilt, ZIndex = z })
	end
	local round = UI.create("Frame", { Name = "Double", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size * 0.88, size * 0.88), Rotation = tilt, BackgroundColor3 = GOLD, Skin = false, ZIndex = z, Parent = parent }, {
		UI.corner(99), UI.border(C.Ink, 3),
	})
	UI.create("Frame", { Name = "Red", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.78, 0.78), BackgroundColor3 = Color3.fromHex("#D91F33"), Skin = false, ZIndex = z, Parent = round }, { UI.corner(99) })
	UI.label({ Name = "Word", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.7, 0.52), Text = "2x", Font = UI.TitleFont, TextColor3 = CREAM, StrokeThickness = 1.5, ZIndex = z + 1, Parent = round })
	return round
end

function HaulTag.Loot(holder: GuiObject, arm: GuiObject, at: (number, number) -> UDim2, run: Run)
	if run.Percent then
		if drawn("toy_chama") then
			local F = L.Flame
			local size = F.Size + F.Each * ((run.Step or 1) - 1)
			Toy.Image(holder, "Flame", "toy_chama", {
				AnchorPoint = Vector2.new(0.5, 0.62), Position = UDim2.fromOffset(F.X, F.Y), Size = UDim2.fromOffset(size, size * 1.13), Rotation = -6, ZIndex = 3,
			})
		end
		local x, y, w, h = table.unpack(L.Chip)
		local chip = UI.create("Frame", { Name = "Chip", Position = at(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = EMBER, Skin = false, ZIndex = 4, Parent = arm }, { UI.corner(h // 2), UI.border(C.Ink, 3) })
		UI.label({
			Name = "Hot", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -12, 1, -6), Text = "+" .. run.Percent .. "%", Font = UI.TitleFont, TextColor3 = CREAM, StrokeThickness = 1.5, ZIndex = 5, Parent = chip,
		})
	end
	if run.Double then
		seal(arm, at(L.Seal[1], L.Seal[2]), L.Seal[3], L.Seal[4], 5)
	end
end

local function named(prize: Rules.Prize): string
	local key, n = Rules.Word(prize)
	return Locale.T(key, { n = n })
end

function HaulTag.Rows(data: any): { Row }
	local rows: { Row } = {}
	local run, mark = if type(data.run) == "table" then data.run else nil, if type(data.mark) == "table" then data.mark else nil
	if run and type(run.Twice) == "number" then
		table.insert(rows, { Id = "Double", Seal = true, Text = Locale.T("DOUBLE_CARD"), More = "+" .. PrizeWords.Money(run.Twice) })
	end
	local hot = if run and type(run.Hot) == "table" then run.Hot else nil
	if hot then
		table.insert(rows, { Id = "Hot", Icon = "toy_chama", Text = Locale.T(if hot.Rest then "HOT_LAST" else "HOT_CARD", { n = hot.Percent }), More = "+" .. PrizeWords.Money(tonumber(hot.Extra) or 0) })
	end
	if mark and mark.Won then
		table.insert(rows, { Id = "Mark", Icon = Rules.Icon(mark.Won), Text = UI.upper(Locale.T("MARK_WON", { n = mark.Number, name = named(mark.Won) })), More = "", Won = true })
	elseif mark and type(mark.Left) == "number" and mark.Left <= Book.Marks.Near and type(mark.Items) == "table" and mark.Items[1] then
		table.insert(rows, {
			Id = "Mark", Icon = Rules.Icon(mark.Items[1]), Text = Locale.T(if mark.Left == 1 then "MARK_LEFT_1" else "MARK_LEFT", { n = mark.Left, name = named(mark.Items[1]) }), More = (mark.At - mark.Left) .. "/" .. mark.At,
		})
	end
	return rows
end

local function tall(row: Row): number
	return if row.Won then L.Won else L.Row
end

function HaulTag.Height(rows: { Row }): number
	local sum = if #rows > 0 then L.Gap else 0
	for _, row in rows do
		sum += tall(row) + L.Gap
	end
	return sum
end

function HaulTag.Draw(card: GuiObject, top: number, rows: { Row }, alive: () -> boolean)
	local y = top + L.Gap
	for i, row in rows do
		local h = tall(row)
		-- a linha: uma tira escura e redonda; a da marca que saiu é uma placa de ouro
		local strip: any
		local spot = { Name = row.Id, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, y), Size = UDim2.new(1, -2 * (14 + L.Side), 0, h), ZIndex = 4 } :: { [string]: any }
		if row.Won then
			spot.Radius, spot.Edge = 14, 3
			strip = Toy.Card(card, spot, GOLD)
		else
			spot.BackgroundColor3, spot.BackgroundTransparency, spot.Skin, spot.Parent = C.Ink, 0.45, false, card
			strip = UI.create("Frame", spot, { UI.corner(h // 2) })
		end
		local ink = if row.Won then C.Ink else CREAM
		local side, center = L.Icon * h / L.Row, UDim2.new(0, L.Icon * 0.55, 0.5, if row.Won then -3 else -2)
		if row.Seal then
			seal(strip, center, side, -8, 6)
		else
			Toy.Image(strip, "Icon", if row.Icon and drawn(row.Icon) then row.Icon else "malote", { AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(side, side), ScaleType = Enum.ScaleType.Fit, Rotation = -4, ZIndex = 6 })
		end
		local left, right = L.Icon * 0.55 + side / 2 + 8, if row.More ~= "" then 150 else 16
		UI.create("TextLabel", {
			Name = "Text", Position = UDim2.fromOffset(left, if row.Won then 8 else 6), Size = UDim2.new(1, -left - right, 1, if row.Won then -20 else -12), BackgroundTransparency = 1, Font = if row.Won then UI.TitleFont else UI.NumberFont, Text = row.Text, TextScaled = true,
			TextColor3 = ink, TextXAlignment = if row.Won then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left, ZIndex = 5, Parent = strip,
		})
		if row.More ~= "" then
			UI.label({
				Name = "More", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -16, 0, 5), Size = UDim2.new(0, 130, 1, -10), Text = row.More, Font = UI.TitleFont, TextColor3 = if row.Id == "Mark" then CREAM else C.Gain, StrokeThickness = 2.5,
				TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 5, Parent = strip,
			})
		end
		y += h + L.Gap
		if not UI.lessMotion() then
			strip.Visible = false
			task.delay(0.45 + i * 0.16, function()
				if alive() then
					strip.Visible = true
					UI.popIn(strip)
					UISound.Play(if row.Won then "UiBuy" else "UiTab")
				end
			end)
		end
	end
end

return HaulTag
