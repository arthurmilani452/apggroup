--[[
	AdminNote (ModuleScript em StarterPlayer > StarterPlayerScripts): o RECADO DO DONO na tela de todo mundo (o aviso "OwnerSay" do servidor; o texto já veio
	filtrado pelo Roblox). Um cartão curto na coluna dos avisos do alto, com a coroa e o selo DONO: não tapa botão nenhum, não segura o dedo e some sozinho.
	Espera a vez dele: nada por cima da lição, de uma cena, de uma fuga, de uma janela aberta ou de um cartão grande. Se uma delas começa com ele na
	tela antes de dar para ler, ele sai da frente e volta depois. Passou de Config.Admin.Note.Wait segundos esperando, não aparece mais.
	  AdminNote.Start({ Host = a coluna dos avisos, Order = o próximo lugar nela })
	  AdminNote.Say(texto)           põe na fila (o aviso do servidor chama)
	  AdminNote.Build(pai, texto) -> Frame   só o desenho
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AdminRules = require(Shared:WaitForChild("AdminRules"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local AdminNote = {}

local N = Config.Admin.Note
local C = UI.Colors
local GOLD = Color3.fromHex(N.Rim) -- o aro do cartão
local READ = 0.7 -- desta parte do tempo em diante já deu para ler: interrompido aí, ele não volta

local host: Instance? = nil
local order: () -> number = function()
	return 0
end
local line: { { Text: string, Until: number } } = {}
local working = false

local function free(inside: boolean?): boolean
	return not ScreenTurn.PanelOpen() and not ScreenTurn.Prize() and AdminRules.Free(ScreenTurn.Busy(), inside)
end

function AdminNote.Build(parent: Instance, text: string): Frame
	local wide = math.min(N.W, math.floor(UI.viewport().X / UI.currentScale()) - 2 * N.Air) -- o celular em pé é mais estreito que o cartão
	local left = N.Art + 22
	local room = wide - left - N.Pad
	local tall = TextService:GetTextSize(text, N.Letter, UI.NumberFont, Vector2.new(room - 24, 4000)).Y
	local lines = math.clamp(math.ceil(tall / N.Letter - 0.35), 1, N.Lines)
	local height = math.max(N.Head + lines * N.Line + N.Foot, N.Art + 8)
	local box = UI.create("Frame", { Name = "OwnerNote", Size = UDim2.fromOffset(wide, height + N.Seal / 2), BackgroundTransparency = 1, Parent = parent })
	local card = Toy.Card(box, { Name = "Card", Position = UDim2.fromOffset(0, N.Seal / 2), Size = UDim2.new(1, 0, 0, height), Radius = 20, Edge = 4, ZIndex = 2 }, "Noite")
	UI.create("Frame", { Name = "Rim", Position = UDim2.fromOffset(6, 6), Size = UDim2.new(1, -12, 1, -14), BackgroundTransparency = 1, Skin = false, ZIndex = 2, Parent = card }, { UI.corner(15), UI.border(GOLD, 3) })
	PanelKit.Sticker(card, "Crown", "dis_coroa", UDim2.new(0, 16 + N.Art / 2, 0.5, -4), N.Art, 4, -7)
	Bits.Tag(box, "Seal", Locale.T("ADM_SEAL"), "Lendario", UDim2.new(0.5, 0, 0, N.Seal / 2 + 2), N.Seal, 6, -2)
	UI.create("TextLabel", {
		Name = "Text", Position = UDim2.fromOffset(left, N.Head - 8), Size = UDim2.new(0, room, 1, -(N.Head - 8) - N.Foot + 6), BackgroundTransparency = 1, Font = UI.NumberFont, TextSize = N.Letter, TextWrapped = true,
		TextColor3 = C.White, Text = text, ZIndex = 5, Parent = card,
	}, { UI.create("UIStroke", { Color = C.Ink, Thickness = 2.5 }) })
	return box
end

local function show(one: { Text: string, Until: number })
	local parent = host :: Instance
	local box = AdminNote.Build(parent, one.Text)
	box.LayoutOrder = order()
	UI.popIn(box)
	UISound.Play("UiOpen")
	local stay = AdminRules.Stay(one.Text)
	local from = os.clock()
	while os.clock() - from < stay do
		task.wait(N.Check)
		if not free(true) then
			if os.clock() - from < stay * READ then
				table.insert(line, 1, one) -- não deu para ler: volta quando a tela ficar livre
			end
			break
		end
	end
	UI.popOut(box, N.Out)
	task.wait(N.Out)
end

local function work()
	while #line > 0 do
		local one = line[1]
		if os.clock() > one.Until then
			table.remove(line, 1)
		elseif free() then
			table.remove(line, 1)
			show(one)
			task.wait(N.Check)
		else
			task.wait(N.Check)
		end
	end
end

function AdminNote.Say(text: any)
	if type(text) ~= "string" or text == "" or not host then
		return
	end
	if #line >= N.Most then
		table.remove(line, 1) -- o mais antigo dá lugar
	end
	table.insert(line, { Text = text, Until = os.clock() + N.Wait })
	if not working then
		working = true
		task.spawn(function()
			local ok, err = pcall(work)
			working = false
			if not ok then
				table.clear(line)
				warn("[AdminNote] " .. tostring(err))
			end
		end)
	end
end

function AdminNote.Start(opts: { Host: Instance, Order: () -> number })
	host, order = opts.Host, opts.Order
	ScreenTurn.Start()
	ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "OwnerSay" and type(data) == "table" then
			AdminNote.Say(data.Text)
		end
	end)
end

return AdminNote
