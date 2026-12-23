--[[
	FeedbackPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "Opinião" (abre pelo botão do HUD), no molde dos outros painéis (PanelKit.Shell): 5 estrelas, um campo de
	texto (até Config.Feedback.MaxChars letras) e ENVIAR. Manda ao servidor pelo remoto SendFeedback; o servidor
	confere tudo de novo. Mostra "Valeu pela opinião!" ou o motivo do erro num aviso.
	  • FeedbackPanel.Open()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FeedbackPanel = {}

local C = UI.Colors
local F = Config.UI.Feedback
local MAX_CHARS = Config.Feedback.MaxChars

function FeedbackPanel.Open()
	local shell = PanelKit.Shell({
		Name = "Feedback",
		Width = F.W,
		Height = F.H,
		Title = Locale.T("FEEDBACK_TITLE"),
		HeaderColor = C.Purple,
	})
	local body = shell.Body

	UI.label({
		Name = "Hint",
		Size = UDim2.new(1, 0, 0, 30),
		Text = Locale.T("FEEDBACK_HINT"),
		TextColor3 = C.TextSoft,
		StrokeThickness = 1,
		ZIndex = 4,
		Parent = body,
	})

	-- estrelas: tocar na N pinta de 1 a N
	local stars = 0
	local starButtons: { TextButton } = {}
	local rowWidth = 5 * F.StarSize + 4 * F.StarGap
	local starRow = UI.create("Frame", {
		Name = "Stars",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 40),
		Size = UDim2.fromOffset(rowWidth, F.StarSize),
		BackgroundTransparency = 1,
		ZIndex = 4,
		Parent = body,
	})
	local starImage = AssetIds.kit_i_estrela
	local function paintStars()
		for i, button in starButtons do
			button.BackgroundColor3 = if i <= stars then C.Purple else C.Gray
			local picture = button:FindFirstChild("Picture")
			if picture and picture:IsA("ImageLabel") then
				picture.ImageColor3 = if i <= stars then C.White else C.NightRow
			end
		end
	end
	for i = 1, 5 do
		local button, caption = UI.button({
			Name = "Star" .. i,
			Position = UDim2.fromOffset((i - 1) * (F.StarSize + F.StarGap), 0),
			Size = UDim2.fromOffset(F.StarSize, F.StarSize),
			BackgroundColor3 = C.Gray,
			ZIndex = 4,
			Parent = starRow,
		}, if starImage then "" else "★", function()
			stars = i
			paintStars()
		end)
		caption.Font = UI.Font -- a letra dos botões não tem estrela
		if starImage then
			UI.create("ImageLabel", {
				Name = "Picture", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.fromScale(0.78, 0.78), BackgroundTransparency = 1,
				Image = starImage, ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = button,
			})
		end
		starButtons[i] = button
	end
	paintStars()

	-- texto
	local paper = UI.create("Frame", {
		Name = "Paper",
		Position = UDim2.fromOffset(0, 40 + F.StarSize + 14),
		Size = UDim2.new(1, 0, 0, F.BoxH),
		BackgroundColor3 = C.NightRow,
		ZIndex = 4,
		Parent = body,
	}, { UI.corner(14), UI.border(C.Ink, 2) })
	local box = UI.create("TextBox", {
		Name = "Text",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Font = UI.Font,
		TextSize = 22,
		TextColor3 = C.White,
		PlaceholderText = Locale.T("FEEDBACK_PLACEHOLDER"),
		PlaceholderColor3 = C.TextSoft,
		Text = "",
		TextWrapped = true,
		MultiLine = true,
		ClearTextOnFocus = false,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		ZIndex = 5,
		Parent = paper,
	}, { UI.create("UIPadding", {
		PaddingLeft = UDim.new(0, 12),
		PaddingRight = UDim.new(0, 12),
		PaddingTop = UDim.new(0, 8),
		PaddingBottom = UDim.new(0, 8),
	}) })
	box:GetPropertyChangedSignal("Text"):Connect(function()
		local length = utf8.len(box.Text)
		if length == nil or length > MAX_CHARS then
			local cut = if length == nil then #box.Text else utf8.offset(box.Text, MAX_CHARS + 1) - 1
			box.Text = string.sub(box.Text, 1, cut)
		end
	end)

	-- enviar
	local sending = false
	local sendButton, sendText
	sendButton, sendText = UI.button({
		Name = "Send",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, 0),
		Size = UDim2.fromOffset(240, F.ButtonH),
		BackgroundColor3 = C.Green,
		ZIndex = 4,
		Parent = body,
	}, Locale.T("FEEDBACK_SEND"), function()
		if sending then
			return
		end
		if stars == 0 then
			PanelKit.Toast("FEEDBACK_NEED_STARS", "bad")
			UI.shake(starRow)
			return
		end
		sending = true
		sendButton.BackgroundColor3 = C.Gray
		local text = box.Text
		local picked = stars
		task.spawn(function()
			local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("SendFeedback", 5)
			local ok, sent, reason = false, false, "FEEDBACK_FAIL"
			if remote then
				ok, sent, reason = pcall(function()
					return remote:InvokeServer(picked, text)
				end)
			end
			if ok and sent == true then
				PanelKit.Toast("FEEDBACK_THANKS", "good")
				shell.Close()
				return
			end
			-- o painel pode ter sido fechado enquanto esperava
			PanelKit.Toast(if ok and type(reason) == "string" then reason else "FEEDBACK_FAIL", "bad")
			sending = false
			if sendButton.Parent then
				sendButton.BackgroundColor3 = C.Green
			end
		end)
	end)
	sendText.TextColor3 = C.White
end

return FeedbackPanel
