--[[
	FriendPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a janela do CHAMAR AMIGO (Config.UI.Friends). Quatro cadeiras de praia na areia: a
	da pessoa e as de até três amigos que estão no servidor. A vaga é a cadeira apagada com o "+", e tocar nela também chama. Embaixo, a barra do bônus, que
	enche um pedaço por amigo, os biscoitos do amigo novo e o botão, que abre a janela de convite do próprio Roblox. Quem dá o bônus e os biscoitos é o
	servidor (Game/Friends).
	  FriendPanel.Open()           abre
	  FriendPanel.Update(ids, can) os amigos que estão aqui (UserId) e se o Roblox deixa a pessoa convidar (nil = ainda não respondeu); aberta, se redesenha quando
	                             muda o que se vê
	  FriendPanel.Invite()         confere com o Roblox e abre a janela dele (o botão do Bando usa a mesma)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SocialService = game:GetService("SocialService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("FriendRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FriendPanel = {}

local C = UI.Colors
local F = Config.UI.Friends
local HOLE = Color3.fromHex("#9DB2DA") -- o fundo da vaga
local PHOTO = 0.76 -- o que a foto ocupa da roda (dentro do aro branco)
-- a praia, de cima para baixo: o céu, o mar, a espuma e a areia
local BEACH = { { 0, "#3FA9E8" }, { 0.36, "#8AD3F2" }, { 0.361, "#1C86C9" }, { 0.53, "#2FA9DC" }, { 0.531, "#E9F7F4" }, { 0.552, "#E9F7F4" }, { 0.553, "#EFCB8A" }, { 1, "#D9A55F" } }
local WOOD, CREAM = Color3.fromHex("#B9773F"), Color3.fromHex("#FFF1D2")
local CLOTH = { "#FFB020", "#FF4F64", "#2FBF6E", "#8A5BFF" } -- o pano de cada cadeira
local STRIPES = 5

local player = Players.LocalPlayer
local ids: { number } = {}
local can: boolean? = nil
local shell: any = nil
local drawn = ""
local asking = false

function FriendPanel.Invite()
	if asking then
		return
	end
	asking = true
	task.spawn(function()
		local ok, allowed = pcall(function()
			return SocialService:CanSendGameInviteAsync(player)
		end)
		asking = false
		if not ok or allowed ~= true then
			PanelKit.Toast("FRIEND_CANT", "bad")
			return
		end
		local opened, problem = pcall(function()
			local options = Instance.new("ExperienceInviteOptions")
			options.PromptMessage = Locale.T("FRIEND_PROMPT", { p = Rules.Percent(1) }) -- curto: o Roblox não mostra um texto que não caiba
			SocialService:PromptGameInvite(player, options)
		end)
		if not opened then
			warn("[FriendPanel] o convite falhou:", problem)
		end
	end)
end

-- a roda: o botão redondo escuro com o aro branco e, dentro, a foto (ou o fundo da vaga). O lugar do lado do dinheiro (FriendSeat) usa a mesma
function FriendPanel.Wheel(parent: Instance, name: string, center: UDim2, side: number, z: number, id: number?): ImageLabel
	local wheel = Toy.Image(parent, name, "toy_botao", { AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(side, side), ScaleType = Enum.ScaleType.Fit, ZIndex = z })
	local inside = math.floor(side * PHOTO)
	local at = UDim2.fromOffset((side - inside) / 2, (side - inside) / 2)
	if id then
		PanelKit.Face(wheel, id, at, inside, z + 1, inside // 2)
	else
		UI.create("Frame", { Name = "Hole", Position = at, Size = UDim2.fromOffset(inside, inside), BackgroundColor3 = HOLE, Skin = false, ZIndex = z + 1, Parent = wheel }, { UI.corner(inside // 2), UI.border(C.Ink, 3) })
		local shape = PanelKit.Sticker(wheel, "Shape", "cara_3", UDim2.fromScale(0.5, 0.52), side * 0.64, z + 2)
		shape.ImageColor3, shape.ImageTransparency = Color3.new(), 0.5
	end
	return wheel
end

-- o que se vê nela: quem está aqui, com que nome, e se dá para convidar. O State chega a toda hora (o dinheiro sobe): sem isto as rodas e o botão seriam
-- refeitos debaixo do dedo
local function mark(): string
	local parts = { tostring(can) }
	for _, id in ids do
		local who = Players:GetPlayerByUserId(id)
		table.insert(parts, id .. " " .. (if who then who.DisplayName else ""))
	end
	return table.concat(parts, "|")
end

-- um degradê que troca de cor de uma vez: { quanto, cor }
local function steps(marks: { { any } }, turn: number): UIGradient
	local keys = {}
	for _, stop in marks do
		table.insert(keys, ColorSequenceKeypoint.new(stop[1], if type(stop[2]) == "string" then Color3.fromHex(stop[2]) else stop[2]))
	end
	return UI.create("UIGradient", { Color = ColorSequence.new(keys), Rotation = turn })
end

-- o pano listrado
local function cloth(parent: Instance, name: string, position: UDim2, size: UDim2, color: Color3, shade: number, z: number)
	local marks = {}
	for i = 0, STRIPES - 1 do
		local tint = (if i % 2 == 0 then color else CREAM):Lerp(Color3.new(), shade)
		table.insert(marks, { if i == 0 then 0 else i / STRIPES + 0.001, tint })
		table.insert(marks, { (i + 1) / STRIPES, tint })
	end
	UI.create("Frame", { Name = name, Position = position, Size = size, BackgroundColor3 = C.White, Skin = false, ZIndex = z, Parent = parent }, { UI.corner(14), UI.border(C.Ink, 2.5), steps(marks, 0) })
end

local function stick(parent: Instance, name: string, x: number, y: number, w: number, h: number, z: number)
	UI.create("Frame", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = WOOD, Skin = false, ZIndex = z, Parent = parent }, { UI.corner(6), UI.border(C.Ink, 2.5) })
end

-- a cadeira de praia, de frente: o encosto de pano largo, os braços de madeira, o assento e quem está nela (ou o vulto da vaga)
local function chair(parent: Instance, i: number, center: UDim2, w: number, id: number?): Frame
	local color = Color3.fromHex(CLOTH[i + 1])
	local h, side = F.SeatH, F.Face
	local seat = UI.create("Frame", { Name = "Seat" .. i, AnchorPoint = Vector2.new(0.5, 1), Position = center, Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, ZIndex = 3, Parent = parent })
	UI.create("Frame", { Name = "Shadow", Position = UDim2.fromOffset(-6, h - 15), Size = UDim2.fromOffset(w + 12, 20), BackgroundColor3 = Color3.fromHex("#6B4318"), BackgroundTransparency = 0.6, Skin = false, ZIndex = 1, Parent = seat }, { UI.corner(99) })
	for _, x in { 12, w - 23 } do -- as pernas
		stick(seat, "Leg", x, h - 40, 11, 38, 1)
	end
	cloth(seat, "Back", UDim2.fromOffset(12, 0), UDim2.fromOffset(w - 24, h - 40), color, if id then 0 else 0.35, 2)
	cloth(seat, "Lap", UDim2.fromOffset(6, h - 56), UDim2.fromOffset(w - 12, 30), color, if id then 0.14 else 0.45, 3)
	for _, x in { 0, w - 15 } do -- os braços
		stick(seat, "Arm", x, h - 82, 15, 54, 4)
	end
	stick(seat, "Front", 0, h - 34, w, 13, 5)
	-- quem senta: a foto dentro de um aro branco; a vaga é um vulto
	local at = UDim2.fromOffset((w - side) / 2, F.FaceY)
	local rim = F.Rim
	UI.create("Frame", { Name = "Ring", Position = at - UDim2.fromOffset(rim, rim), Size = UDim2.fromOffset(side + 2 * rim, side + 2 * rim), BackgroundColor3 = if id then C.White else Color3.fromHex("#6F82BE"), Skin = false, ZIndex = 5, Parent = seat }, { UI.corner(99), UI.border(C.Ink, 3) })
	if id then
		PanelKit.Face(seat, id, at, side, 6, side // 2)
	else
		UI.create("Frame", { Name = "Hole", Position = at, Size = UDim2.fromOffset(side, side), BackgroundColor3 = Color3.fromHex("#2B3566"), Skin = false, ZIndex = 6, Parent = seat }, { UI.corner(99) })
		local shape = PanelKit.Sticker(seat, "Shape", "cara_3", at + UDim2.fromOffset(side / 2, side * 0.52), side * 0.84, 7)
		shape.ImageColor3, shape.ImageTransparency = Color3.new(), 0.45
	end
	return seat
end

local function draw(first: boolean?)
	drawn = mark()
	local body = shell.Body :: Frame
	local old = body:FindFirstChild("Page")
	if old then
		old:Destroy()
	end
	local w, h = shell.Room()
	local page = UI.create("Frame", { Name = "Page", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = body })
	local n, most = #ids, Config.Friends.Max
	local cell = w / (most + 1)
	local wideSeat = math.floor(math.min(F.SeatW, cell - 18))
	-- a praia com as cadeiras
	UI.create("Frame", { Name = "Beach", Size = UDim2.fromOffset(w, F.BeachH), BackgroundColor3 = C.White, Skin = false, ZIndex = 1, Parent = page }, { UI.corner(16), UI.border(C.Ink, 4), steps(BEACH, 90) })
	local seats = {}
	for i = 0, most do
		local id = if i == 0 then player.UserId else ids[i]
		local x = (i + 0.5) * cell
		local seat = chair(page, i, UDim2.fromOffset(x, F.BeachH - 38), wideSeat, id)
		table.insert(seats, seat)
		local friend = if id then Players:GetPlayerByUserId(id) else nil
		UI.label({
			Name = "Name" .. i, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(x, F.BeachH - 5), Size = UDim2.fromOffset(cell - 14, F.NameH), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 6, Parent = page,
			Text = if i == 0 then Locale.T("FRIEND_YOU") elseif friend then friend.DisplayName else Locale.T("FRIEND_SEAT"), TextColor3 = if i == 0 then C.Action else C.White,
		})
		if i > 0 and not id then
			local plus = Toy.Card(seat, { Name = "Plus", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(wideSeat / 2 + F.Face * 0.4, F.FaceY + F.Face * 0.86), Size = UDim2.fromOffset(46, 46), Radius = 16, ZIndex = 9 }, "Dinheiro")
			for _, turn in { 0, 90 } do
				UI.create("Frame", { Name = "Arm", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.fromOffset(26, 8), Rotation = turn, BackgroundColor3 = C.White, Skin = false, ZIndex = 2, Parent = plus }, { UI.corner(4) })
			end
			UI.bare({ Name = "Call" .. i, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(x, F.BeachH - 4), Size = UDim2.fromOffset(cell - 12, F.BeachH - 10), Selectable = false, ZIndex = 10, Parent = page }, "", FriendPanel.Invite)
		end
	end
	if first then
		UI.queue(seats, 0.08)
	end

	-- a regra, com o que a pessoa ganha agora; e a barra, com o que cada amigo soma
	local top = F.BeachH + 12
	UI.label({
		Name = "Rule", Position = UDim2.fromOffset(4, top), Size = UDim2.fromOffset(w - 8, F.RuleH), TextColor3 = C.Paper, StrokeThickness = 2.5, ZIndex = 6, Parent = page,
		Text = Locale.T(if n == 0 then "FRIEND_RULE" elseif n == 1 then "FRIEND_NOW_ONE" else "FRIEND_NOW", { n = n, p = Rules.Percent(math.max(n, 1)) }),
	})
	top += F.RuleH + 6
	local bar, fill = Toy.Tube(page, { Name = "Bonus", Position = UDim2.fromOffset(0, top), Size = UDim2.fromOffset(w, F.BarH), ZIndex = 3 }, C.Buy)
	fill(0)
	fill(n / most, nil, if first then 0.5 else nil)
	for i = 1, most do
		local on = i <= n
		local plate = Toy.Card(bar, {
			Name = "Mark" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(i / most, if i == most then -F.MarkW / 2 + 2 else 0, 0.5, 0), Size = UDim2.fromOffset(F.MarkW, F.BarH + 8), Radius = 14, ZIndex = 8,
		}, if on then "Lendario" else "Noite")
		UI.label({ Name = "Text", Position = UDim2.fromOffset(6, 7), Size = UDim2.new(1, -12, 1, -18), Text = "+" .. Rules.Percent(i) .. "%", Font = UI.TitleFont, TextColor3 = if on then C.White else C.Mute, StrokeThickness = 3, ZIndex = 9, Parent = plate })
	end

	-- o amigo novo no jogo: os biscoitos de cada um. Com o celular em pé o botão desce para baixo dele
	top += F.BarH + 16
	local narrow = w < F.NarrowW
	local tall = if narrow then (h - top - 14) // 2 else h - top
	local wide = if narrow then w else F.ButtonW
	local gift = Toy.Card(page, { Name = "Gift", Position = UDim2.fromOffset(0, top), Size = UDim2.fromOffset(if narrow then w else w - wide - 14, tall), ZIndex = 3 }, "Epico")
	PanelKit.Sticker(gift, "Cookie", "biscoito_ouro", UDim2.new(0, 52, 0.5, -4), F.Cookie, 6, -8)
	UI.label({ Name = "Count", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0, 76, 1, -8), Size = UDim2.fromOffset(60, 36), Text = "x" .. Config.Friends.Cookies, Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 4, ZIndex = 7, Parent = gift })
	UI.label({ Name = "Head", Position = UDim2.new(0, 112, 0.5, -42), Size = UDim2.new(1, -124, 0, 31), Text = Locale.T("FRIEND_NEW_HEAD"), Font = UI.TitleFont, TextColor3 = C.Action, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 6, Parent = gift })
	UI.label({ Name = "New", Position = UDim2.new(0, 112, 0.5, -8), Size = UDim2.new(1, -124, 0, 50), Text = Locale.T("FRIEND_NEW", { n = Config.Friends.Cookies }), TextXAlignment = Enum.TextXAlignment.Left, TextYAlignment = Enum.TextYAlignment.Top, TextWrapped = true, StrokeThickness = 2.5, ZIndex = 6, Parent = gift })
	-- o botão, com os dois ladrõezinhos saindo dele
	local call = UI.button({
		Name = "Primary", Position = UDim2.fromOffset(w - wide, h - tall), Size = UDim2.fromOffset(wide, tall), BackgroundColor3 = if can == false then C.Off else C.Buy, Radius = 18, ZIndex = 6, Parent = page,
	}, Locale.T("FRIEND_SEAT"), FriendPanel.Invite)
	local text = call:FindFirstChildOfClass("TextLabel") :: TextLabel
	text.AnchorPoint, text.Position, text.Size = Vector2.new(0, 0.5), UDim2.new(0, F.Icon + 2, 0.5, -3), UDim2.new(1, -F.Icon - 16, 0, 54)
	PanelKit.Sticker(call, "Icon", "amigo_mais", UDim2.new(0, F.Icon / 2 - 8, 0.5, -8), F.Icon + 14, 8, -7)
end

function FriendPanel.Open()
	if shell then
		return
	end
	shell = PanelKit.Shell({
		Name = "Friends", Width = F.W, Height = F.H, TallHeight = F.TallH, Title = Locale.T("FRIEND_TITLE"),
		OnClose = function()
			shell = nil
		end,
	})
	draw(true)
	shell.Fitted.Event:Connect(function()
		if shell then
			draw()
		end
	end)
end

function FriendPanel.Update(here: { number }, allowed: boolean?)
	ids, can = here, allowed
	if shell and mark() ~= drawn then
		draw()
	end
end

return FriendPanel
