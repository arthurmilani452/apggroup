--[[
	As duas placas da própria base que vendem o próximo nível dela (Shared/LevelRules): a do lado da máquina de dinheiro (StarterPlayerScripts/MintFX) e a do lado da
	esteira (TreadmillRun), de verdade, em tools/preview/telas; a BaseSign é um dublê que anota o que elas escrevem. As duas pedem a mesma compra do painel, "Level", e
	param no último nível que está aberto. A tela da esteira conta a velocidade com o nível da base.
]]
return function(t)
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Book, Config = t.require("ReplicatedStorage/Shared/LevelBook"), t.require("ReplicatedStorage/Shared/Config")
	local Rules, Tread = t.require("ReplicatedStorage/Shared/LevelRules"), t.require("ReplicatedStorage/Shared/TreadmillRules")
	local Format = t.require("ReplicatedStorage/Shared/Format")
	local function none() end

	local function new(lang: string, open: number?): any
		local w = Telas(t.readFile, { lang = lang })
		if open then
			w.shared("LevelBook").Open = open
		end
		w.services.Debris = { AddItem = none }
		local folder = w.make("Folder", w.workspace)
		w.fakes.FX = setmetatable({ Folder = function() return folder end }, { __index = function() return none end })
		w.fakes.HomeInside = { Shown = function() return true end, Changed = { Connect = none } }
		w.fakes.Juice = { Confetti = none, MoneyPop = none }
		w.fakes.TreadmillFX = { Rolling = none }
		w.fakes.TreadmillGames = { Busy = function() return false end, Hold = none }
		w.fakes.Hud = { Screen = function() return { W = 1280, H = 720, Touch = false, Scale = 1, Inset = 58, Menu = 3, Small = 2, Dock = 62, DockW = 400 } end, Dock = none }
		w.fakes.HudLayout = { Of = function() return { Dock = { X = 0, Y = 0, W = 520, H = 112 } } end }
		w.fakes.BaseSign = { New = function(o)
			w.sign = { Buy = o.Buy, Look = o.Look, Button = w.client("UIKit").button({ Name = "Buy", Parent = w.panels }, "", none) }
			return {
				Folder = w.make("Folder", folder), Button = w.sign.Button, Alert = {}, Drop = none,
				Paint = function(title, gain, price, can)
					w.sign.Says = table.concat({ title, gain, price or "-", if can then "dá" else "não dá" }, " | ")
				end,
			}
		end }
		w.fakes.MintPanel = { Open = function() w.album = true end }
		w.services.UserInputService.JumpRequest = { Connect = none }
		w.player:SetAttribute("HomeIn", 1)
		local plots = w.make("Folder", w.workspace)
		plots.Name = "Plots"
		w.plot = w.make("Model", plots)
		w.plot:SetAttribute("Owner", w.player.UserId)
		w.plot:SetAttribute("Index", 1)
		w.built = w.make("Model", w.plot)
		w.built.Name = "Built"
		return w
	end
	local function part(w: any, name: string, parent: any): any
		local p = w.make("Part", parent)
		p.Name, p.CFrame, p.Size = name, roblox.CFrame.new(0, 0, 0), roblox.Vector3.new(9, 1, 5)
		return p
	end
	local function snap(level: number, more: any?): any
		local s: any = { Wallet = 0, Parts = 0, Farm = level, Treadmill = { Tier = Rules.Gives(level).Tier, Level = 4, Bar = 0 }, Vault = 0, VaultCap = 100, Delivered = 0, MintLook = 0 }
		for key, value in more or {} do
			s[key] = value
		end
		return s
	end
	-- a compra: pede o nível, e só ele
	local function buys(w: any, who: string)
		w.run(1)
		local thread = coroutine.create(w.sign.Buy)
		assert(coroutine.resume(thread, w.sign.Button))
		w.run(0.5)
		t.eq(#w.calls, 1, who .. ": uma compra")
		t.eq(w.calls[1][1] .. " " .. w.calls[1][2], "Buy Level", who .. ": o nível da base")
	end

	---------------------------------------------------------------- a da máquina, no salão
	local w = new("pt")
	local mint = w.make("Model", w.built)
	mint.Name = "Mint"
	mint:SetAttribute("Level", 6)
	part(w, "Anchor", mint)
	local Mint = w.client("MintFX")
	Mint.Update(snap(6, { Wallet = 1000 }))
	coroutine.wrap(Mint.Start)()
	w.run(0.5)
	t.eq(#w.warns, 0, tostring(w.warns[1]))
	t.eq(w.sign.Says, "BASE NÍVEL 7 | $55/s > $100/s | $250K | não dá", "o próximo nível, o que a máquina passa a render e o preço")
	Mint.Update(snap(6, { Wallet = 250000, Bonus = { Farm = 2 } }))
	t.eq(w.sign.Says, "BASE NÍVEL 7 | $110/s > $200/s | $250K | dá", "com o dinheiro e o bônus dele")
	buys(w, "a máquina")
	w.sign.Look()
	t.check(w.album == true, "o segundo botão ainda troca o visual")
	Mint.Update(snap(Book.Open, { Wallet = 1e21 }))
	t.eq(w.sign.Says, "BASE NO TOPO | +$650/s | - | não dá", "no último que está aberto ela não vende")

	---------------------------------------------------------------- a da esteira, na frente da base
	w = new("en")
	local machine = w.make("Model", w.built)
	machine.Name = "Treadmill"
	machine:SetAttribute("Level", 4)
	local belt = part(w, "Belt", machine)
	belt.AssemblyLinearVelocity = roblox.Vector3.new()
	local screen = w.make("ScreenGui", w.gui)
	local Run = w.client("TreadmillRun")
	Run.Update(snap(4, { Wallet = 1000 }))
	coroutine.wrap(Run.Start)(screen)
	w.run(0.5)
	t.eq(#w.warns, 0, tostring(w.warns[1]))
	t.eq(w.sign.Says, "BASE LEVEL 5 | New treadmill at level 6 | $12K | não dá", "em que nível vem a próxima esteira")
	Run.Update(snap(5, { Wallet = 1e9 }))
	t.check(string.match(w.sign.Says, "^BASE LEVEL 6 | %+%d+ > %+%d+ per step | $50K | dá$") ~= nil, "este nível traz a esteira: o que ela muda no treino (" .. w.sign.Says .. ")")
	buys(w, "a esteira")
	Run.Update(snap(Book.Open, { Wallet = 1e21 }))
	t.check(string.match(w.sign.Says, "^BASE AT THE TOP | %+%d+/step | %- | não dá$") ~= nil, "no último que está aberto: " .. w.sign.Says)

	-- a tela dela, com ele em cima da lona: a velocidade é a da base dele
	local function bar(): any
		return w.find("TreadmillBar", screen)
	end
	local body = w.make("Model")
	local root = part(w, "HumanoidRootPart", body)
	root.CFrame, root.Position = roblox.CFrame.new(0, 3, 0), roblox.Vector3.new(0, 3, 0)
	w.player.Character = body
	w.run(0.5)
	t.check(bar().Visible, "a barra aparece")
	t.eq(bar().Speed.Text, Tread.Shown(Tread.Speed(4)) .. " km/h")
	t.check(bar().After.Visible and bar().After.Text == "> " .. Tread.Shown(Tread.Speed(5)), "e a do próximo nível")
	for _, base in { 12, Config.Farm.MaxLevel } do
		w.player:SetAttribute("BaseLevel", base)
		w.run(0.5)
		t.eq(bar().Speed.Text, Format.Digits(Tread.Shown(Tread.Speed(4), base), ",") .. " km/h", "base " .. base)
	end
	t.check(not bar().After.Visible and bar().Speed.Position.X.Offset + bar().Speed.Size.X.Offset <= bar().Goal.Position.X.Offset, "o número comprido fica com o lugar do próximo, sem encostar no recado")
	Run.Level({ level = 5, speed = Tread.Speed(5), from = Tread.Speed(4) })
	local up = w.find("TreadmillUp", screen)
	t.eq(up:FindFirstChild("Speed").Text, "Level 5: " .. Format.Digits(Tread.Shown(Tread.Speed(5), Config.Farm.MaxLevel), ",") .. " km/h", "a festa do nível conta igual")
	t.eq(#w.warns, 0, tostring(w.warns[1]))
end
