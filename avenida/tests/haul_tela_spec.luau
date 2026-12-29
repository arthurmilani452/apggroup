--[[
	A ENTREGA PREMIADA na tela e no saco (Shared/HaulBook): o bilhete do próximo prêmio (NextMore), o aviso do roubo (LootTag), o cartão da entrega (DeliveryCard) e o
	fogo nas costas (Shared/HotFire, HotBag no BagLife). As telas são as de verdade, em tools/preview/telas.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function shared(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Book, Rules, More, Strings = shared("Config"), shared("HaulBook"), shared("HaulRules"), shared("NextMore"), shared("Strings")
	local PACE = { Trip = 90, Take = 1200, Rate = 20 }

	-----------------------------------------------------------------
	-- o bilhete: o que falta de verdade, e que cabe nele
	-----------------------------------------------------------------
	local function snap(over: any): any
		local s = { Wallet = 0, Weapons = { Soco = 1, Chinelo = 1 }, Arms = {}, Delivered = 8, Haul = { Mark = 5, Double = false } }
		for key, value in over do
			s[key] = value
		end
		return s
	end
	local one: any = More.Mark(snap({}), PACE)
	t.eq(one.Id .. " " .. one.Key .. " " .. one.N .. " " .. one.Have .. "/" .. one.Need .. " " .. one.Seconds, "Mark10 NEXT_MARKS 2 3/5 180", "faltam duas voltas para a décima")
	t.eq(one.What[1] .. " " .. one.Icon, "MARK_DECODER_RARO decod_raro", "e o que ela dá")
	t.eq(More.Mark(snap({ Delivered = 9 }), PACE).Key, "NEXT_MARK", "falta uma")
	t.eq(More.Mark(snap({ Delivered = 100, Haul = { Mark = 100 } }), PACE), nil, "muito longe: não entra na fila")
	t.eq(More.Mark(snap({ Haul = 7 }), PACE), nil); t.eq(More.Mark(nil, PACE), nil); t.eq(More.Mark({ Delivered = 3 }, PACE), nil)
	t.eq(More.Double(snap({}), PACE), nil, "hoje já saiu")
	one = More.Double(snap({ Haul = { Mark = 5, Double = true } }), PACE)
	t.eq(one.Key .. " " .. one.Seconds .. " " .. tostring(one.Ready), "NEXT_DOUBLE 90 nil", "uma volta, e não é só pegar")
	t.eq(one.Plain, true, "um passo só: o bilhete dele não tem barra")

	local function say(lang: string, key: string, args: any): string
		local text = Strings[lang][key]
		t.check(type(text) == "string", lang .. "." .. key .. " existe")
		return (string.gsub(text or "", "{(%w+)}", function(name)
			return tostring(args[name])
		end))
	end
	local prizes = {}
	for _, list in { Book.Marks.List, Book.Marks.Loop, { Book.Marks.Full } } do
		for _, row in list do
			table.insert(prizes, Rules.Prize(row, nil, {}))
		end
	end
	local AssetIds = shared("AssetIds")
	for _, lang in { "pt", "en" } do
		t.check(utf8.len(say(lang, "NEXT_DOUBLE", {})) :: number <= Config.NextPrize.Letters, "o do dobro cabe")
		for _, prize in prizes do
			local key, n = Rules.Word(prize)
			local name = say(lang, key, { n = n })
			for _, row in { { "NEXT_MARK", 1 }, { "NEXT_MARKS", Book.Marks.Seen } } do
				local text = say(lang, row[1], { n = row[2], name = name })
				t.check(utf8.len(text) :: number <= Config.NextPrize.Letters, ("%s: %q passa de %d letras"):format(lang, text, Config.NextPrize.Letters))
			end
			t.check((AssetIds[Rules.Icon(prize)] or "") ~= "", "o desenho de " .. Rules.Icon(prize) .. " já está no jogo")
		end
	end
	local sources = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/NextSources.luau")
	t.check(string.find(sources, "NextMore.Mark(", 1, true) ~= nil and string.find(sources, "NextMore.Double(", 1, true) ~= nil, "os dois estão na fila do bilhete")

	-----------------------------------------------------------------
	-- as telas
	-----------------------------------------------------------------
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local HOT = { Step = 2, Percent = 20, Extra = 180, Rest = false }
	local function world(size: { number }, lang: string, motion: boolean?): any
		local w = Telas(t.readFile, { lang = lang, motion = motion })
		w.view = roblox.Vector2.new(size[1], size[2])
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		local none = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.ZoneLight, w.fakes.FX, w.fakes.Juice, w.fakes.ShineFX, w.fakes.FriendPanel = none, none, none, none, none
		return w
	end
	for _, size in { { 1280, 720 }, { 844, 390 }, { 390, 844 } } do
		for _, lang in { "pt", "en" } do
			local label = ("%d x %d, %s"):format(size[1], size[2], lang)
			-- o aviso do roubo: com o que o servidor pôs no personagem, e sem nada quando não há nada
			local w = world(size, lang)
			local Tag, Haul, Locale = w.client("LootTag"), w.client("HaulTag"), w.shared("Locale")
			local body = w.make("Model")
			t.eq(Haul.Run(body).Percent, nil); t.eq(Haul.Run(nil).Double, false)
			body:SetAttribute("Hot", 3)
			body:SetAttribute("Twice", true)
			local run = Haul.Run(body)
			t.eq(run.Percent .. " " .. run.Step .. " " .. tostring(run.Double), "30 3 true", label)
			local function tag(with: any?): any
				return Tag.New(w.make("ScreenGui", w.gui), { Word = Locale.T("HEIST_TITLE"), Shop = "Posto", Title = Locale.T("SHOP_Posto"), Money = 3500, Run = with }).Frame
			end
			local arm = tag(run):FindFirstChild("Arm")
			t.eq(arm:FindFirstChild("Hot", true).Text, "+30%", label .. ": quanto a mais")
			t.check(arm:FindFirstChild("Double") ~= nil, label .. ": o selo 2x")
			arm = tag(Haul.Run(w.make("Model"))):FindFirstChild("Arm")
			t.check(arm:FindFirstChild("Hot", true) == nil and arm:FindFirstChild("Double") == nil, label .. ": um saco comum continua como era")
			t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))

			-- o cartão da entrega
			local function card(data: any): any
				local c = world(size, lang)
				local column = c.make("Frame", c.make("ScreenGui", c.gui))
				c.client("UIKit").countTo = function(_, _, to, _, paint) paint(to) end
				local Delivery, Kit = c.client("DeliveryCard"), c.client("PanelKit")
				coroutine.wrap(Delivery.Show)(column, 1, data, function(n) return Kit.Full(n) end)
				c.run(2)
				t.eq(#c.warns, 0, label .. ": " .. tostring(c.warns[1]))
				return column:FindFirstChild("Delivery")
			end
			local D = Config.UI.Delivery
			local plain = card({ amount = 900 })
			t.eq(plain.Size.Y.Offset, D.HeadH, label .. ": sem nada a mais, o cartão de sempre")
			local full = card({ amount = 9000, drops = { Parts = 2 }, run = { Extra = 1080, Twice = 900, Hot = HOT }, mark = { At = 10, Left = 2, Items = { { kind = "Decoder", id = "Raro", amount = 1 } } } })
			for id, more in { Double = "+$900", Hot = "+$180", Mark = "8/10" } do
				local strip = full:FindFirstChild(id)
				t.check(strip ~= nil and strip.More.Text == more, label .. ": a linha " .. id .. " diz de onde veio: " .. tostring(strip and strip.More.Text))
				t.check(strip.Position.Y.Offset + strip.Size.Y.Offset <= full.Size.Y.Offset - D.Pad + 1, label .. ": " .. id .. " cabe na bandeja")
			end
			t.check(string.find(full.Hot.Text.Text, "+20%", 1, true) ~= nil, label .. ": mão quente +20%")
			local won = card({ amount = 60, run = { Extra = 30, Hot = { Step = 5, Percent = 50, Extra = 30, Rest = true } }, mark = { At = 25, Left = 15, Items = {}, Number = 10, Won = { kind = "Decoder", id = "Raro", amount = 1 } } })
			t.check(string.find(won.Mark.Text.Text, "10", 1, true) ~= nil and won.Mark:FindFirstChild("More") == nil, label .. ": a décima entrega")
			t.eq(won.Hot.Text.Text, (string.gsub(Strings[lang].HOT_LAST, "{n}", "50")), label .. ": conta que o fogo vai descansar")
			local far = card({ amount = 60, mark = { At = 50, Left = 20, Items = { { kind = "Decoder", id = "Epico", amount = 1 } } } })
			t.check(far:FindFirstChild("Mark") == nil and far.Size.Y.Offset == D.HeadH, label .. ": longe da marca o cartão não fala dela")
		end
	end

	-- sem os desenhos novos (ainda sem ID): nada de quadrado vazio
	do
		local w = world({ 844, 390 }, "pt")
		w.shared("AssetIds").toy_chama, w.shared("AssetIds").toy_dobro = nil, nil
		local Tag = w.client("LootTag")
		local frame = Tag.New(w.make("ScreenGui", w.gui), { Word = "ASSALTO!", Shop = "Posto", Title = "Posto", Money = 3500, Run = { Percent = 50, Step = 5, Double = true } }).Frame
		t.check(frame:FindFirstChild("Flame") == nil and frame:FindFirstChild("Hot", true).Text == "+50%", "a plaquinha fica, a chama não aparece")
		local seal = frame:FindFirstChild("Double", true)
		t.check(seal:IsA("Frame") and seal:FindFirstChild("Word").Text == "2x", "o selo é feito de peças da tela")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	-----------------------------------------------------------------
	-- o fogo no saco
	-----------------------------------------------------------------
	local Fire, Bag = shared("HotFire"), shared("BagRules")
	t.eq(Fire.Most, #Book.Hot.Steps, "um desenho para cada degrau")
	local before = 0
	for step = 1, Fire.Most do
		local flames = Fire.Flames(step, 1.2)
		t.eq(#flames, step, "o degrau " .. step .. " tem " .. step .. " chamas")
		local top = 0
		for _, flame in flames do
			top = math.max(top, flame.Tall)
			t.check(flame.At.LookVector.Z < 0.2 or step > 3, "a frente dela olha para fora")
		end
		t.check(top > before, "e cresce")
		before = top
	end
	local torso = Vector3.new(1.943, 1.698, 1.004)
	for _, amount in { 60, 3500, 40000 } do -- no pé, a boca do saco; no alto, nunca muito acima da cabeça (o topo dela fica a uns 2 studs do meio do tronco)
		local seat = Bag.Sack(torso, Bag.Weight(amount))
		for _, flame in Fire.Flames(Fire.Most, seat.Size) do
			local foot, tip = seat.C0 * flame.At.Position, seat.C0 * (flame.At * Vector3.new(0, flame.Tall, 0))
			t.check(foot.Z > torso.Z / 2 - 0.35, ("$%d: a chama não nasce dentro do corpo (%.2f)"):format(amount, foot.Z))
			t.check(tip.Y < 3.2, ("$%d: a ponta chega a %.2f"):format(amount, tip.Y))
		end
	end
	for i = 1, 5 do -- o balanço é pequeno, e o vento da corrida deita a chama para trás, sem virar ela
		for time = 0, 6, 0.37 do
			local calm, run = Fire.Sway(i, time, 3, 0), Fire.Sway(i, time, 3, 60)
			t.check(calm.UpVector.Y > 0.95 and calm.Position.Magnitude < 0.05, "parada, só tremula")
			t.check(run.UpVector.Z > 0.2 and run.UpVector.Y > 0.8, "correndo, deita para trás")
		end
	end
	local life = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/BagLife.luau")
	for _, needs in { 'GetAttribute("Hot")', "HotBag.Light,", "HotBag.Step(c.fire", "table.insert(c.cords, part)" } do
		t.check(string.find(life, needs, 1, true) ~= nil, "falta no BagLife: " .. needs)
	end
	local bag = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/HotBag.luau")
	t.check(string.find(bag, "Neon", 1, true) == string.find(bag, "sem Neon", 1, true) + 4 and not string.find(bag, "PointLight", 1, true) and not string.find(bag, "ParticleEmitter", 1, true), "sem brilho, sem luz e sem partícula: leve")
end
