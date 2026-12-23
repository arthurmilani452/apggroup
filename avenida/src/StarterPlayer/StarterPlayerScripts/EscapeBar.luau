--[[
	EscapeBar (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os botões da fuga (Game/Escape no servidor): bomba de fumaça, casca de banana e skate, no canto de baixo à direita (no celular,
	entre o ATACAR e o pulo). Só aparece o que o jogador tem; o que acabou fica apagado com o 0. Escondido, os três dão lugar a um
	botão SAIR com os segundos que faltam. Teclas do Config.Escape.Keys e, no controle, Config.Escape.Pad.
	  EscapeBar.Start(screenGui)
	  EscapeBar.Update(snapshot)   recebe o State do servidor (Escape = { Smoke, Banana, Skate })
	O servidor decide tudo; aqui só se pede e se mostra. A recusa vira aviso na tela e uma tremida no botão.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local EscapeRules = require(Shared:WaitForChild("EscapeRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local EscapeBar = {}

local C = UI.Colors
local E = Config.Escape
local L = Config.UI.Escape
local player = Players.LocalPlayer
local ICON = { Smoke = "fumaca", Banana = "casca_banana", Skate = "skate" }

local remote: RemoteFunction? = nil
local row: Frame? = nil
local leave: TextButton? = nil
local leaveText: TextLabel? = nil
local slots: { [string]: { Button: TextButton, Icon: any, On: Frame, Count: TextLabel? } } = {}
local own: { [string]: any } = {}
local seen: { [string]: boolean } = {} -- já teve nesta partida: continua na barra com o 0
local busy = false
local hideUntil = 0

local function character(): Model?
	return player.Character
end

local function flag(name: string): boolean
	local body = character()
	return body ~= nil and body:GetAttribute(name) == true
end

-- dentro de um bueiro ninguém sai no meio: o botão SAIR é só dos esconderijos
local function hidePlace(): string?
	local place = player:GetAttribute("HidePlace")
	if type(place) ~= "string" then
		return nil
	end
	local map = workspace:FindFirstChild("Map")
	local sewers = map and map:FindFirstChild("Sewers")
	return if sewers and sewers:FindFirstChild(place) then nil else place
end

local function countOf(kind: string): number
	local v = own[kind]
	return if v == true then 1 else tonumber(v) or 0
end

local function refresh()
	local bar, out = row, leave
	if not bar or not out then
		return
	end
	local hidden = flag("Hidden")
	local knocked = flag("Knocked")
	for _, kind in E.Order do
		local slot = slots[kind]
		local n = countOf(kind)
		local ready = EscapeRules.CanUse(kind, n, knocked, hidden)
		slot.Button.Visible = seen[kind] == true
		slot.Icon.ImageColor3, slot.Icon.ImageTransparency = if ready then C.White else C.Gray, if ready then 0 else 0.35
		if slot.Count then
			slot.Count.Text = "x" .. n
			slot.Count.TextColor3 = if n > 0 then C.White else C.Red
		end
		slot.On.Visible = kind == "Skate" and flag("Skate")
	end
	bar.Visible = not hidden and next(seen) ~= nil
	out.Visible = hidden and hidePlace() ~= nil
end

local function ask(action: string, from: GuiObject)
	local fn = remote
	if busy or not fn then
		return
	end
	busy = true
	local called, ok, reason = pcall(function()
		return fn:InvokeServer(action)
	end)
	busy = false
	if called and ok ~= true and type(reason) == "string" then
		PanelKit.Toast(reason, "bad")
		UI.shake(from)
	elseif not called then
		warn("[EscapeBar] pedido falhou:", ok)
	end
	refresh()
end

local function press(kind: string)
	local slot = slots[kind]
	if slot and slot.Button.Visible and row and row.Visible then
		ask(kind, slot.Button)
	end
end

local function place(object: GuiObject)
	if not UserInputService.TouchEnabled then
		object.Position = UDim2.new(1, -L.Right, 1, -L.Bottom)
		return
	end
	-- o botão de pulo do Roblox: pequeno nas telas de até 500 px (a barra cabe em cima dele), grande nas maiores (fica à esquerda)
	local view = UI.viewport()
	local at = if math.min(view.X, view.Y) <= L.SmallScreen then L.TouchSmall else L.TouchBig
	object.Position = UDim2.new(1, -at[1], 1, -at[2])
end

local function build(gui: ScreenGui)
	local n = #E.Order
	local bar: Frame = UI.create("Frame", {
		Name = "EscapeBar",
		AnchorPoint = Vector2.new(1, 1),
		Size = UDim2.fromOffset(L.Size * n + L.Gap * (n - 1), L.Size),
		BackgroundTransparency = 1,
		Visible = false,
		Parent = gui,
	}, {
		UI.create("UIListLayout", {
			FillDirection = Enum.FillDirection.Horizontal,
			HorizontalAlignment = Enum.HorizontalAlignment.Right,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, L.Gap),
		}),
	})
	row = bar
	for i, kind in E.Order do
		local button, text
		button, text = UI.bare({ Name = kind, LayoutOrder = i, Size = UDim2.fromOffset(L.Size, L.Size), Visible = false, Parent = bar }, "", function()
			press(kind)
		end)
		text.Visible = false
		button:SetAttribute("PressSound", "") -- quem faz barulho é a fumaça, a casca ou o skate
		-- a roda verde atrás do skate enquanto ele está em cima dele
		local on = UI.create("Frame", { Name = "On", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.96, 0.96), BackgroundColor3 = C.Buy, BackgroundTransparency = 0.35, Skin = false, Visible = false, Parent = button }, {
			UI.corner(L.Size), UI.border(C.White, 3),
		})
		local icon = UI.icon({
			Name = "Icon", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromScale(0.94, 0.94), StrokeThickness = 1.5, ZIndex = 2, Parent = button,
		}, AssetIds[ICON[kind]] or AssetIds["kit_i_" .. ICON[kind]], Locale.T("ESCAPE_" .. kind))
		local count = nil
		if kind ~= "Skate" then
			count = UI.label({
				Name = "Count",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, 2, 1, 4),
				Size = UDim2.fromOffset(L.CountW, L.CountH),
				Font = UI.TitleFont,
				StrokeThickness = 3.5,
				TextXAlignment = Enum.TextXAlignment.Right,
				Text = "x0",
				ZIndex = 3,
				Parent = button,
			})
		end
		if UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled then
			UI.label({ Name = "Key", Position = UDim2.fromOffset(0, -4), Size = UDim2.fromOffset(L.KeySize, L.KeySize), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5, Text = E.Keys[kind], ZIndex = 3, Parent = button })
		end
		slots[kind] = { Button = button, Icon = icon, On = on, Count = count }
	end
	local out, label = UI.button({
		Name = "EscapeLeave",
		AnchorPoint = Vector2.new(1, 1),
		Size = UDim2.fromOffset(L.Size * n + L.Gap * (n - 1), L.Size),
		BackgroundColor3 = C.Red,
		Visible = false,
		Parent = gui,
	}, Locale.T("HIDE_LEAVE"), function()
		local button = leave
		if button then
			ask("Leave", button)
		end
	end)
	leave, leaveText = out, label
	for _, object in { bar :: GuiObject, out :: GuiObject } do
		UI.autoScale(object, if UserInputService.TouchEnabled then L.TouchMul else 1)
		place(object)
	end
end

-- os segundos que faltam dentro do esconderijo (o servidor tira sozinho no fim; aqui é só o número)
local function watchHide()
	if hidePlace() == nil then
		hideUntil = 0
		refresh()
		return
	end
	hideUntil = os.clock() + E.Hide.Max
	local mine = hideUntil
	refresh()
	task.spawn(function()
		while hideUntil == mine and os.clock() < mine do
			if leaveText then
				leaveText.Text = Locale.T("HIDE_LEAVE") .. " (" .. math.ceil(mine - os.clock()) .. ")"
			end
			task.wait(0.25)
		end
	end)
end

local function watchCharacter(body: Model)
	for _, name in { "Hidden", "Knocked", "Skate" } do
		body:GetAttributeChangedSignal(name):Connect(refresh)
	end
	refresh()
end

function EscapeBar.Update(snapshot: any)
	local data = if type(snapshot) == "table" then snapshot.Escape else nil
	own = if type(data) == "table" then data else {}
	for _, kind in E.Order do
		if countOf(kind) > 0 then
			seen[kind] = true
		end
	end
	refresh()
end

function EscapeBar.Start(gui: ScreenGui)
	build(gui)
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Escape", 20) :: any
	player:GetAttributeChangedSignal("HidePlace"):Connect(watchHide)
	player.CharacterAdded:Connect(watchCharacter)
	if player.Character then
		watchCharacter(player.Character)
	end
	UserInputService.InputBegan:Connect(function(input: InputObject, taken: boolean)
		if taken or UserInputService:GetFocusedTextBox() ~= nil then
			return
		end
		local key = input.KeyCode.Name
		for _, kind in E.Order do
			if key == E.Keys[kind] or (key == E.Pad[kind] and GuiService.SelectedObject == nil) then
				press(kind)
			end
		end
	end)
	local camera = workspace.CurrentCamera
	if camera and UserInputService.TouchEnabled then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(function()
			for _, object in { row :: GuiObject?, leave :: GuiObject? } do
				if object then
					place(object)
				end
			end
		end)
	end
	refresh()
end

return EscapeBar
