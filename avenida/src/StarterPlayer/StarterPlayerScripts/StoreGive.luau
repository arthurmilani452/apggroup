--[[
	StoreGive (ModuleScript em StarterPlayer > StarterPlayerScripts)
	DAR DE PRESENTE, dentro da janela da LOJA (StorePanel): à esquerda, o que se dá; à direita, quem está no servidor, com a foto e o nome. Quem não pode receber
	aparece apagado, com o motivo. Tocou numa pessoa: a pergunta, com as duas fotos, o preço em Robux e VOLTAR. Só depois do DAR o Roblox abre a compra dele.
	O item que tem dois degraus (2x e 4x) mostra os dois, para escolher qual. O presente que já foi pago e ficou guardado usa as mesmas páginas, sem preço.
	Só mostra e pede: quem diz se pode, cobra e entrega é o servidor (Game/StoreGifts).
	  StoreGive.Open(janela, chave, guardado?, voltar)   guardado = já está pago; voltar() = redesenha a página da loja
	  StoreGive.Kit    as peças do StorePanel que estas páginas usam (ele põe)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local StoreGive = {}
StoreGive.Kit = nil :: any

local C = UI.Colors
local L = Config.UI.Store
local S = Config.Store
local LEFT = Enum.TextXAlignment.Left
local HEAD, ROW, FACE = 44, 104, 72 -- a altura do PARA QUEM?, a de cada pessoa e o lado da foto dela
local BIG = 128 -- a foto na pergunta
local TAGS = { GIFT_HAS = "GIFT_HAS_TAG", GIFT_FULL = "GIFT_FULL_TAG" } -- o motivo, na linha da pessoa; os outros passam sozinhos: ENTRANDO

type Person = { Id: number, Name: string, Why: string?, Amount: number? }

-- os degraus desse assunto que se podem dar: o 2x e o 4x
local function steps(key: string): { string }
	local item = S.Items[key]
	local root = item.Over or key
	local list = {}
	for _, one in { root, StoreRules.Step(S, { [root] = true }, root) } do
		if StoreRules.GiftKey(S, one) and not table.find(list, one) then
			table.insert(list, one)
		end
	end
	return list
end

function StoreGive.Open(open: PanelKit.PanelShell, key: string, paid: boolean, back: () -> ())
	local K = StoreGive.Kit
	K.Clear(open)
	K.Note(open)
	local item = S.Items[key]
	local product = StoreRules.GiftKey(S, key)

	-- o que se dá
	local left = Toy.Card(open.Body, { Name = "Stage", ZIndex = 4 }, L.Tones[key] or "Evento")
	Toy.Rays(left, 0.28)
	Toy.Dots(left, 130)
	UI.label({ Name = "PickName", Position = UDim2.fromOffset(12, 10), Size = UDim2.new(1, -24, 0, 42), Text = Locale.T("STORE_" .. key), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 8, Parent = left })
	local area = UI.create("Frame", { Name = "Area", BackgroundTransparency = 1, ZIndex = 5, Parent = left })
	K.Picture(area, key, open)
	local tells = UI.label({ Name = "What", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -12), Size = UDim2.new(1, -28, 0, 56), Text = if item.Minutes then Locale.T("GIFT_CASH") else K.What(key), TextWrapped = true, StrokeThickness = 3, ZIndex = 8, Parent = left })
	UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(24 * math.max(1, UI.currentScale())), Parent = tells })
	local choices = if paid then {} else steps(key)
	if #choices > 1 then
		tells.Position -= UDim2.fromOffset(0, 58)
		for i, one in choices do
			UI.button({
				Name = "Step" .. i, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new((i - 1) / #choices, if i == 1 then 16 else 6, 1, -14), Size = UDim2.new(1 / #choices, -22, 0, 46), Tone = if one == key then "Lendario" else "Noite", ZIndex = 8, Parent = left,
			}, S.Items[one].Train and S.Items[one].Train .. "x" or S.Items[one].Rob .. "x", function()
				if one ~= key then
					StoreGive.Open(open, one, false, back)
				end
			end)
		end
	end

	local right = UI.create("Frame", { Name = "Side", BackgroundTransparency = 1, ZIndex = 4, Parent = open.Body })
	local people: { Person }? = nil
	local wide, high = 0, 0
	local asked: Person? = nil -- a pessoa da pergunta que está na tela
	local draw: () -> ()

	local function price(): string
		return if product then K.Price(product) else ""
	end
	-- o que essa pessoa ganha, embaixo da pergunta
	local function gains(who: Person): string
		return if who.Amount then Locale.T("GIFT_GETS", { amount = PanelKit.Money(who.Amount) }) elseif item.Kind == "Pass" then Locale.T("GIFT_KEEPS") else K.What(key)
	end

	local function load()
		task.spawn(function()
			local ok, list = K.Ask(nil, "Who", key)
			if not right.Parent then
				return
			end
			people = if ok and type(list) == "table" then list else {}
			draw()
		end)
	end

	local function rows()
		UI.label({ Name = "Head", Position = UDim2.fromOffset(6, 2), Size = UDim2.new(1, -12, 0, HEAD - 10), Text = Locale.T("GIFT_WHO"), Font = UI.TitleFont, TextColor3 = C.Action, TextXAlignment = LEFT, StrokeThickness = 4, ZIndex = 5, Parent = right })
		local list = PanelKit.Scroller({ Name = "People", Position = UDim2.fromOffset(-6, HEAD), Size = UDim2.new(1, 12, 1, -HEAD - L.ButtonH - 12), ZIndex = 4, Parent = right }, {
			UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 5), PaddingRight = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }),
		})
		local here = people or {}
		if people and #here == 0 then
			UI.label({ Name = "Alone", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.new(1, -40, 0, 34), Text = Locale.T("GIFT_ALONE"), TextColor3 = C.Paper, StrokeThickness = 3, ZIndex = 5, Parent = right })
		end
		local cols = if wide > 560 and #here > 1 then 2 else 1
		local w = (wide - (cols - 1) * L.Gap) // cols
		local frames = {}
		for i, who in here do
			local can = who.Why == nil
			local row = Toy.Card(list, {
				Name = "Person" .. i, Position = UDim2.fromOffset((i - 1) % cols * (w + L.Gap), (i - 1) // cols * (ROW + L.Gap)), Size = UDim2.fromOffset(w, ROW), ZIndex = 5,
			}, if can then "Noite" else "Comum", function()
				if can then
					asked = who
					draw()
				else
					PanelKit.Toast(who.Why :: string, "info", { name = who.Name })
				end
			end)
			PanelKit.Face(row, who.Id, UDim2.fromOffset(12, (ROW - FACE) // 2 - 4), FACE, 6, 18)
			local x = FACE + 26
			UI.label({ Name = "Name", Position = UDim2.fromOffset(x, if can and not who.Amount then 29 else 16), Size = UDim2.new(1, -x - 12, 0, 34), Text = who.Name, TextXAlignment = LEFT, StrokeThickness = 3, ZIndex = 6, Parent = row })
			local under = if not can then Locale.T(TAGS[who.Why :: string] or "GIFT_WAIT_TAG") elseif who.Amount then Locale.T("GIFT_GETS", { amount = PanelKit.Money(who.Amount) }) else ""
			UI.label({ Name = "Say", Position = UDim2.fromOffset(x, 53), Size = UDim2.new(1, -x - 12, 0, 25), Text = under, TextColor3 = if can then C.Gain else C.Paper, TextXAlignment = LEFT, StrokeThickness = 2.5, ZIndex = 6, Parent = row })
			frames[i] = row
		end
		UI.queue(frames, 0.03)
		UI.button({ Name = "Back", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(0.36, -8, 0, L.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = right }, Locale.T("STORE_BACK"), back)
	end

	local function question(who: Person)
		local box = Toy.Card(right, { Name = "Ask", Position = UDim2.fromOffset(0, 0), Size = UDim2.new(1, -4, 1, -L.ButtonH - 16), ZIndex = 4 }, "Noite")
		local middle = math.floor((high - L.ButtonH - 16) * 0.34)
		local far = math.min(150, wide * 0.27)
		-- quem dá, o presente e quem recebe
		for i, id in { game:GetService("Players").LocalPlayer.UserId, who.Id } do
			local side = if i == 1 then BIG - 34 else BIG
			PanelKit.Face(box, id, UDim2.new(0.5, (if i == 1 then -far else far) - side // 2, 0, middle - side // 2), side, 6, 26).Name = "Face" .. i
		end
		PanelKit.Sticker(box, "Gift", "presente", UDim2.new(0.5, -8, 0, middle), 84, 7, -7)
		local y = middle + BIG // 2 + 14
		local function sure(): string
			return Locale.T(if paid then "GIFT_SURE" else "GIFT_SURE_FOR", { what = Locale.T("STORE_" .. key), name = who.Name, price = string.gsub(price(), " ", "\194\160") })
		end
		local ask = UI.label({
			Name = "Sure", Position = UDim2.fromOffset(18, y), Size = UDim2.new(1, -36, 0, 72), Text = sure(), TextWrapped = true, StrokeThickness = 3.5, ZIndex = 6, Parent = box,
		})
		UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(34 * math.max(1, UI.currentScale())), Parent = ask })
		UI.label({ Name = "Gains", Position = UDim2.fromOffset(18, y + 78), Size = UDim2.new(1, -36, 0, 28), Text = gains(who), TextColor3 = if who.Amount then C.Gain else C.Action, StrokeThickness = 3, ZIndex = 6, Parent = box })
		if paid then
			UI.label({ Name = "Paid", Position = UDim2.fromOffset(18, y + 108), Size = UDim2.new(1, -36, 0, 25), Text = Locale.T("GIFT_PAID"), TextColor3 = C.Paper, StrokeThickness = 2.5, ZIndex = 6, Parent = box })
		end
		UI.popIn(box)
		UI.button({ Name = "Back", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(0.36, -8, 0, L.ButtonH), BackgroundColor3 = C.Gray, ZIndex = 5, Parent = right }, Locale.T("STORE_BACK"), function()
			asked = nil
			draw()
		end)
		local function words(): string
			return if paid then Locale.T("GIFT_HAND") else Locale.T("GIFT_GIVE") .. "  " .. price()
		end
		local give: TextButton, text: TextLabel
		give, text = UI.button({ Name = "Primary", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromScale(1, 1), Size = UDim2.new(0.64, 0, 0, L.ButtonH), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = right }, words(), function()
			local ok = K.Ask(give, if paid then "Hand" else "Gift", key, who.Id, who.Name)
			if not right.Parent then
				return
			elseif ok then
				back() -- a compra do Roblox (ou o aviso de que chegou) fica por cima da loja
			else
				people, asked = nil, nil -- saiu, ou já ganhou de outro: a lista de novo
				draw()
				load()
			end
		end)
		if product and not paid then
			K.Price(product, function() -- o preço de verdade chegou
				if text.Parent then
					text.Text, ask.Text = words(), sure()
				end
			end)
		end
	end

	function draw()
		right:ClearAllChildren()
		if asked then
			question(asked)
		else
			rows()
		end
	end

	local function place()
		local head, foot = L.Top, L.NoteH - L.NoteLow + 6
		wide, high = open.Room()
		high -= head + foot
		if open.Panel.Size.X.Offset < L.NarrowW then -- em pé: o que se dá em cima, as pessoas embaixo
			left.Position, left.Size = UDim2.fromOffset(0, head), UDim2.new(1, 0, 0, L.StageTall)
			head += L.StageTall + L.Gap
			high -= L.StageTall + L.Gap
			right.Position, right.Size = UDim2.fromOffset(0, head), UDim2.new(1, 0, 0, high)
		else
			left.Position, left.Size = UDim2.fromOffset(0, head), UDim2.fromOffset(L.StageW, high)
			right.Position, right.Size = UDim2.fromOffset(L.StageW + L.Gap, head), UDim2.new(1, -L.StageW - L.Gap, 0, high)
			wide -= L.StageW + L.Gap
		end
		area.Position, area.Size = UDim2.fromOffset(4, 44), UDim2.new(1, -8, 1, if #choices > 1 then -178 else -120)
		draw()
	end
	place()
	local fitted = open.Fitted.Event:Connect(place)
	right.Destroying:Once(function()
		fitted:Disconnect()
	end)
	load()
end

return StoreGive
