--[[
	FriendPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a telinha do CHAMAR AMIGO (Config.UI.Friends). Quatro rodas: a pessoa e até três
	amigos que estão no servidor, cada um com o quanto ele soma; a vaga é um vulto com o "+", e tocar nela também chama. Embaixo, a regra, os biscoitos do
	amigo novo e o botão, que abre a janela de convite do próprio Roblox. Quem dá o bônus e os biscoitos é o servidor (Game/Friends).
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

local function draw()
	drawn = mark()
	local body = shell.Body :: Frame
	local old = body:FindFirstChild("Page")
	if old then
		old:Destroy()
	end
	local w, h = shell.Room()
	local page = UI.create("Frame", { Name = "Page", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = body })
	local cell = w / (Config.Friends.Max + 1)
	local side = math.floor(math.min(F.Seat, cell - 14))
	local each = "+" .. Rules.Percent(1) .. "%"
	for i = 0, Config.Friends.Max do
		local id = if i == 0 then player.UserId else ids[i]
		local x, y = (i + 0.5) * cell, F.Top + side / 2
		local wheel = FriendPanel.Wheel(page, "Seat" .. i, UDim2.fromOffset(x, y), side, 5, id)
		local friend = if id then Players:GetPlayerByUserId(id) else nil
		UI.label({
			Name = "Name" .. i, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromOffset(x, F.Top + side + 2), Size = UDim2.fromOffset(cell - 10, F.NameH), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 6, Parent = page,
			Text = if i == 0 then Locale.T("FRIEND_YOU") elseif friend then friend.DisplayName else Locale.T("FRIEND_SEAT"), TextColor3 = if i == 0 then C.Action elseif id then C.White else HOLE:Lerp(C.White, 0.55),
		})
		if i > 0 then
			if not id then
				UI.label({ Name = "Plus", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.71, 0.74), Size = UDim2.fromScale(0.5, 0.5), Text = "+", Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 5, ZIndex = 9, Parent = wheel })
				UI.bare({ Name = "Call" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(side, side), Selectable = false, ZIndex = 10, Parent = page }, "", FriendPanel.Invite)
			end
			local tag = UI.create("Frame", {
				Name = "Tag" .. i, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x + side * 0.36, y - side * 0.38), Size = UDim2.fromOffset(F.TagW, F.TagH), Rotation = 7, Skin = false, ZIndex = 11,
				BackgroundColor3 = if id then C.Buy else C.White, Parent = page,
			}, { UI.corner(F.TagH // 2), UI.border(C.Ink, 3) })
			UI.label({
				Name = "Text", Position = UDim2.fromOffset(5, 3), Size = UDim2.new(1, -10, 1, -6), Text = each, Font = UI.TitleFont, TextColor3 = if id then C.White else C.Ink, StrokeThickness = if id then 2.5 else 0, ZIndex = 12, Parent = tag,
			})
		end
	end

	-- a regra, num papel; com amigo aqui, quanto a pessoa está ganhando
	local top = F.Top + side + F.NameH + 14
	local paper = UI.create("Frame", { Name = "Paper", Position = UDim2.fromOffset(0, top), Size = UDim2.fromOffset(w, F.PaperH), Rotation = -0.5, BackgroundColor3 = C.White, Skin = false, ZIndex = 5, Parent = page }, { UI.corner(16), UI.border(C.Ink, 3) })
	local function words(parent: Instance, name: string, text: string, at: UDim2, size: UDim2, most: number, align: Enum.TextXAlignment)
		local label = UI.create("TextLabel", {
			Name = name, Position = at, Size = size, BackgroundTransparency = 1, Font = UI.NumberFont, TextScaled = true, TextWrapped = true, TextColor3 = C.Ink, Text = text, TextXAlignment = align, ZIndex = 6, Parent = parent,
		})
		UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(most * math.max(1, UI.currentScale())), Parent = label }) -- o limite é em pixels da tela: na TV cresce com o resto
	end
	local n = #ids
	words(paper, "Rule", Locale.T(if n == 0 then "FRIEND_RULE" elseif n == 1 then "FRIEND_NOW_ONE" else "FRIEND_NOW", { n = n, p = Rules.Percent(math.max(n, 1)) }), UDim2.fromOffset(16, 5), UDim2.new(1, -32, 1, -10), 29, Enum.TextXAlignment.Center)
	-- o amigo novo no jogo
	top += F.PaperH + F.Gap
	PanelKit.Sticker(page, "Cookie", "biscoito_ouro", UDim2.fromOffset(F.Cookie / 2 + 2, top + F.Cookie / 2), F.Cookie, 6, -8)
	words(page, "New", Locale.T("FRIEND_NEW", { n = Config.Friends.Cookies }), UDim2.fromOffset(F.Cookie + 16, top), UDim2.fromOffset(w - F.Cookie - 18, F.Cookie), 26, Enum.TextXAlignment.Left)
	-- o botão, com os dois ladrõezinhos saindo dele
	local call = UI.button({
		Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromOffset(w / 2 + 18, h - 2), Size = UDim2.fromOffset(F.ButtonW, F.ButtonH), BackgroundColor3 = if can == false then C.Off else C.Buy, Radius = 20, ZIndex = 6, Parent = page,
	}, Locale.T("FRIEND_SEAT"), FriendPanel.Invite)
	PanelKit.Sticker(call, "Icon", "amigo_mais", UDim2.new(0, 2, 0.5, -8), F.ButtonH * 1.36, 8, -7)
end

function FriendPanel.Open()
	if shell then
		return
	end
	shell = PanelKit.Shell({
		Name = "Friends", Width = F.W, Height = F.H, Title = Locale.T("FRIEND_TITLE"), HeaderColor = C.Blue,
		OnClose = function()
			shell = nil
		end,
	})
	draw()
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
