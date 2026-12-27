--[[
	FeedbackPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Painel "Opinião" (abre pelo botão do HUD), no molde dos outros painéis (PanelKit.Shell): o ladrãozinho pergunta e muda de cara
	com a nota, 5 estrelas grandes na prateleira, um bilhete pautado (até Config.Feedback.MaxChars letras) e ENVIAR. Manda ao servidor
	pelo remoto SendFeedback; o servidor confere tudo de novo. Mostra "Valeu pela opinião!" ou o motivo do erro num aviso.
	  • FeedbackPanel.Open(estrelas?)   estrelas = já marcadas (a nota rápida, no "O QUE FALTA?")
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FeedbackPanel = {}

local C = UI.Colors
local F = Config.UI.Feedback
local MAX_CHARS = Config.Feedback.MaxChars
local OUT = 0.6 -- a estrela que ainda não acendeu: só a sombra dela na prateleira
local FACES = { "cara_1", "cara_2", "cara_3", "cara_3", "cara_4" } -- a cara do ladrãozinho em cada nota

function FeedbackPanel.Open(marked: any?)
	local shell = PanelKit.Shell({
		Name = "Feedback",
		Width = F.W,
		Height = F.H,
		Title = Locale.T("FEEDBACK_TITLE"),
		HeaderColor = C.Purple,
	})
	local body = shell.Body

	-- quem pergunta é o ladrãozinho: a cara e a fala mudam com a nota
	local face = PanelKit.Sticker(body, "Face", FACES[3], UDim2.fromOffset(F.Face / 2, F.Face / 2 - 14), F.Face, 6, -4)
	local balloon = UI.create("Frame", {
		Name = "Balloon", Position = UDim2.fromOffset(F.Face + 22, 4), Size = UDim2.new(1, -F.Face - 22, 0, F.BalloonH), BackgroundColor3 = C.Paper, Skin = false, ZIndex = 4, Parent = body,
	}, { UI.corner(16), UI.border(C.Ink, 3) })
	UI.dress(balloon, { Kind = "balao" })
	local speech = UI.create("TextLabel", {
		Name = "Hint", Position = UDim2.fromOffset(16, 6), Size = UDim2.new(1, -32, 1, -14), BackgroundTransparency = 1, Font = UI.NumberFont, TextScaled = true, TextWrapped = true, TextColor3 = C.Ink,
		Text = Locale.T("FEEDBACK_HINT"), ZIndex = 5, Parent = balloon,
	})
	UI.create("UITextSizeConstraint", { MaxTextSize = math.max(34, math.ceil(40 * UI.currentScale())), Parent = speech }) -- (o limite é na tela, não no desenho)

	-- estrelas: tocar na N acende de 1 a N
	local stars = if type(marked) == "number" and marked % 1 == 0 and marked >= 1 and marked <= 5 then marked else 0
	local starButtons: { TextButton } = {}
	local shelf = Toy.Card(body, { Name = "Shelf", Position = UDim2.fromOffset(0, F.Face - 26), Size = UDim2.new(1, 0, 0, F.ShelfH), ZIndex = 4 }, "Noite")
	Toy.Dots(shelf, F.ShelfH * 0.7)
	local starRow = UI.create("Frame", {
		Name = "Stars",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 0, 0.5, -3),
		Size = UDim2.fromOffset(5 * F.StarSize + 4 * F.StarGap, F.StarSize),
		BackgroundTransparency = 1,
		ZIndex = 4,
		Parent = shelf,
	})
	local starImage = AssetIds.kit_i_estrela
	local function paintStars()
		for i, button in starButtons do
			local picture = button:FindFirstChild("Picture") :: ImageLabel?
			if picture then
				picture.ImageTransparency = if i <= stars then 0 else OUT
			else
				button.BackgroundColor3 = if i <= stars then C.Action else C.Gray
			end
		end
		if stars > 0 then
			face.Image = AssetIds[FACES[stars]] or ""
			speech.Text = Locale.T("FEEDBACK_SAY_" .. stars)
		end
	end
	for i = 1, 5 do
		local button, caption = UI.button({
			Name = "Star" .. i,
			Position = UDim2.fromOffset((i - 1) * (F.StarSize + F.StarGap), 0),
			Size = UDim2.fromOffset(F.StarSize, F.StarSize),
			BackgroundColor3 = C.Gray,
			BackgroundTransparency = if starImage then 1 else 0,
			Skin = false,
			ZIndex = 4,
			Parent = starRow,
		}, if starImage then "" else "★", function()
			stars = i
			paintStars()
			for k = 1, i do -- acendem uma depois da outra
				task.delay((k - 1) * 0.045, function()
					local lit = starButtons[k]:FindFirstChild("Picture")
					if lit and stars >= k then
						UI.pulse(lit :: ImageLabel, 0.3)
					end
				end)
			end
			UI.pulse(face, 0.12)
		end)
		caption.Font = UI.Font -- a letra dos botões não tem estrela
		if starImage then
			(button:FindFirstChildOfClass("UIStroke") :: UIStroke).Enabled = false -- só a estrela, sem o quadrado do botão
			button.Lid:Destroy()
			UI.create("ImageLabel", {
				Name = "Picture", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(F.StarZoom, F.StarZoom), Rotation = (i - 3) * 4, BackgroundTransparency = 1,
				Image = starImage, ScaleType = Enum.ScaleType.Fit, ZIndex = 5, Parent = button,
			})
		end
		starButtons[i] = button
	end
	paintStars()

	-- o bilhete: papel pautado, preso com fita
	local paper = UI.create("Frame", {
		Name = "Paper", Position = UDim2.fromOffset(0, F.Face - 26 + F.ShelfH + 22), Size = UDim2.new(1, 0, 0, F.BoxH), BackgroundColor3 = C.Paper, Skin = false, ZIndex = 4, Parent = body,
	}, { UI.corner(10), UI.border(C.Ink, 4) })
	for line = 1, math.floor((F.BoxH - 14) / F.Line) do
		UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(6, 12 + line * F.Line), Size = UDim2.new(1, -12, 0, 2), BackgroundColor3 = Color3.fromHex("#8FB8E8"), BackgroundTransparency = 0.35, BorderSizePixel = 0, ZIndex = 4, Parent = paper })
	end
	UI.create("Frame", { Name = "Edge", Position = UDim2.fromOffset(44, 5), Size = UDim2.new(0, 3, 1, -10), BackgroundColor3 = Color3.fromHex("#FF6A7A"), BackgroundTransparency = 0.35, BorderSizePixel = 0, ZIndex = 4, Parent = paper })
	UI.create("Frame", {
		Name = "Tape", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, -7), Size = UDim2.fromOffset(F.Tape, 25), Rotation = -3, BackgroundColor3 = Color3.fromHex("#FFD75E"), BackgroundTransparency = 0.12, BorderSizePixel = 0, Skin = false, ZIndex = 6, Parent = paper,
	}, { UI.border(C.Ink, 3) })
	local box = UI.create("TextBox", {
		Name = "Text",
		Position = UDim2.fromOffset(58, 15), -- depois da margem vermelha
		Size = UDim2.new(1, -72, 1, -20),
		BackgroundTransparency = 1,
		Font = UI.NumberFont,
		TextSize = F.Text,
		LineHeight = F.Line / (F.Text * 1.16), -- a letra anda junto com as linhas
		TextColor3 = C.Ink,
		PlaceholderText = Locale.T("FEEDBACK_PLACEHOLDER"),
		PlaceholderColor3 = Color3.fromHex("#8A82AB"),
		Text = "",
		TextWrapped = true,
		MultiLine = true,
		ClearTextOnFocus = false,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		ZIndex = 5,
		Parent = paper,
	})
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
		Size = UDim2.fromOffset(F.ButtonW, F.ButtonH),
		BackgroundColor3 = C.Green,
		ZIndex = 4,
		Parent = body,
	}, Locale.T("FEEDBACK_SEND"), function()
		if sending then
			return
		end
		if stars == 0 then
			PanelKit.Toast("FEEDBACK_NEED_STARS", "bad")
			UI.shake(shelf)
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
