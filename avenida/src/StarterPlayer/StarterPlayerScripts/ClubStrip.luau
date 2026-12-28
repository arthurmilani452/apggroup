--[[
	ClubStrip (ModuleScript em StarterPlayer > StarterPlayerScripts): a faixa PRESENTE DA COMUNIDADE, na janela PRESENTES (Shared/ClubLook). Mostra o que
	vem (os biscoitos de ouro e os 5% das lojas) e o botão ENTRAR; para quem já é do grupo, PEGAR; depois, quieta, o carimbo RECEBIDO e o selo do bônus. Só
	desenha: quem sabe o que mostrar é o Club, e quem paga é o servidor.
	  ClubStrip.Build(pai) -> { Place(largura, altura, y), Paint() }, ou nil = sem faixa (desligada, ou na lição)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local ClubLook = require(Shared:WaitForChild("ClubLook"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local Rules = require(Shared:WaitForChild("ClubRules"))
local Club = require(script.Parent:WaitForChild("Club"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ClubStrip = {}

export type Strip = { Place: (number, number, number) -> (), Paint: () -> () }

local C = UI.Colors
local S = ClubLook.Strip
local LOOKS = ClubLook.Looks
local LEFT, CENTER = Enum.TextXAlignment.Left, Vector2.new(0.5, 0.5)
local STAMP = Color3.fromHex("#1F9E52") -- o carimbo de RECEBIDO é verde: o vermelho é o do que já foi

local function long(text: string, letter: number): number
	return TextService:GetTextSize(text, letter, UI.TitleFont, Vector2.new(4000, 400)).X + 6
end

function ClubStrip.Build(parent: Instance): Strip?
	if not Club.View() then
		return nil
	end
	local strip = Toy.Card(parent, { Name = "Club", ZIndex = 5 }, S.Tone)
	local dots = Toy.Dots(strip, 60)
	local art = UI.create("ImageLabel", {
		Name = "Art", AnchorPoint = CENTER, Rotation = -6, BackgroundTransparency = 1, Image = MenuRules.Picture(LOOKS.Club.Icons), ScaleType = Enum.ScaleType.Fit, ZIndex = 7, Parent = strip,
	})
	local title = UI.label({ Name = "Title", Text = Locale.T("CLUB_STRIP"), Font = UI.TitleFont, TextColor3 = C.Paper, TextXAlignment = LEFT, StrokeThickness = 3.5, ZIndex = 6, Parent = strip })
	-- o que vem: os biscoitos (uma vez) e o bônus das lojas
	local prize = UI.create("Frame", { Name = "Prize", BackgroundTransparency = 1, ZIndex = 6, Parent = strip })
	local cookie = PanelKit.Sticker(prize, "Cookie", "biscoito_ouro", UDim2.new(), S.Chip, 6, -8)
	local count = UI.label({ Name = "Count", Text = "x" .. Config.Club.Cookies, Font = UI.TitleFont, TextColor3 = C.Action, TextXAlignment = LEFT, StrokeThickness = 3.5, ZIndex = 7, Parent = prize })
	local shops = UI.label({ Name = "Shops", Text = Locale.T("CLUB_SHOPS", { p = Rules.Percent() }), Font = UI.TitleFont, TextColor3 = C.Gain, TextXAlignment = LEFT, StrokeThickness = 3.5, ZIndex = 7, Parent = prize })
	local go, words = UI.button({ Name = "Go", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -S.Side, 0.5, -3), BackgroundColor3 = C.Buy, ZIndex = 7, Parent = strip }, "", Club.Press)
	-- recebido: o carimbo e o selo do bônus, no lugar do botão
	local stamp = UI.create("Frame", { Name = "Stamp", AnchorPoint = CENTER, Rotation = -4, BackgroundColor3 = C.White, Skin = false, Visible = false, ZIndex = 7, Parent = strip }, { UI.corner(10), UI.border(STAMP, 4) })
	UI.label({ Name = "Text", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -14, 0.72, 0), Text = Locale.T("CLUB_GOT"), Font = UI.TitleFont, TextColor3 = STAMP, StrokeThickness = 0, ZIndex = 8, Parent = stamp })
	local seal = UI.create("Frame", { Name = "Seal", AnchorPoint = CENTER, BackgroundTransparency = 1, Visible = false, ZIndex = 7, Parent = strip })
	if AssetIds.kit_estouro then
		UI.create("ImageLabel", { Name = "Burst", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), Rotation = 6, BackgroundTransparency = 1, Image = AssetIds.kit_estouro, ScaleType = Enum.ScaleType.Fit, ZIndex = 7, Parent = seal })
	end
	UI.label({ Name = "Text", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.62, 0.42), Rotation = -5, Text = "+" .. Rules.Percent() .. "%", Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 8, Parent = seal })

	local wide, high, look, had = 0, 0, "", false
	local self = {} :: any

	-- os dois pedaços do prêmio, um depois do outro; os biscoitos só para quem ainda não ganhou
	local function chips(x: number, y: number, room: number)
		local letter = S.Letter
		local first = if had then S.Chip + long(count.Text, letter) + S.ChipGap else 0
		cookie.Visible, count.Visible = had, had
		cookie.Position = UDim2.new(0, S.Chip / 2, 0.5, 0)
		count.Position, count.Size = UDim2.new(0, S.Chip - 1, 0.5, -letter / 2), UDim2.fromOffset(long(count.Text, letter), letter)
		shops.Position, shops.Size = UDim2.new(0, first, 0.5, -letter / 2), UDim2.fromOffset(math.min(room - first, long(shops.Text, letter)), letter)
		prize.Position, prize.Size = UDim2.fromOffset(x, y - S.Chip / 2), UDim2.fromOffset(room, S.Chip)
	end

	local function lay()
		local narrow = wide < S.TwoLines
		local two = narrow and look ~= "Got" -- no celular em pé, o título em cima e o prêmio embaixo
		local middle = high / 2 - 3
		local x = S.Side + S.Art
		local right = wide - S.Side - (if look == "Got" then S.StampW + S.SealW else S.ButtonW) - 10
		art.Size, art.Position = UDim2.fromOffset(S.Art, S.Art), UDim2.fromOffset(S.Side + S.Art / 2 - 6, middle - 1)
		go.Size = UDim2.fromOffset(S.ButtonW, math.min(S.ButtonH, high - 12))
		stamp.Position, stamp.Size = UDim2.fromOffset(wide - S.Side - S.StampW / 2, middle), UDim2.fromOffset(S.StampW, S.StampH)
		seal.Position, seal.Size = UDim2.fromOffset(wide - S.Side - S.StampW - S.SealW / 2 + 2, middle), UDim2.fromOffset(S.SealW, S.SealW * 0.72)
		local head = if narrow then S.Letter else S.Head
		local name = math.min(long(title.Text, head), right - x)
		title.Position, title.Size = UDim2.fromOffset(x, (if two then high * 0.28 else middle) - head / 2), UDim2.fromOffset(name, head)
		prize.Visible = look ~= "Got"
		if two then
			chips(x, high * 0.66, right - x)
		else
			chips(x + name + S.ChipGap, middle, right - x - name - S.ChipGap)
		end
	end

	function self.Place(w: number, h: number, y: number)
		wide, high = w, h
		strip.Position, strip.Size = UDim2.fromOffset(0, y), UDim2.fromOffset(w, h)
		lay()
	end

	function self.Paint()
		local view = Club.View()
		if not view or (view.Look == look and view.Prize == had) then
			return
		end
		local before = look
		look, had = view.Look, view.Prize
		local got, take = look == "Got", look == "Take"
		Skin.Tone(strip, if got then "Noite" else S.Tone)
		dots.Visible, go.Visible, stamp.Visible, seal.Visible = not got, not got, got, got
		words.Text = Locale.T(if take then "GIFTS_TAKE" else "CLUB_JOIN")
		if wide > 0 then
			lay()
		end
		if got and before ~= "" then -- acabou de receber
			UI.pulse(stamp, 0.5)
			UI.pulse(seal, 0.35)
		end
	end
	self.Paint()
	return self
end

return ClubStrip
