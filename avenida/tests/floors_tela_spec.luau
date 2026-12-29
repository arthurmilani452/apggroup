--[[
	Os andares por dentro da base na tela: a janela do elevador (FloorPanel), o elevador e o monte em 3D (FloorLift e FloorPile), a viagem (FloorRide) e a cola (Floors), com o
	HomeInside de verdade trocando o salão pela sala, tudo em tools/preview/telas (o Roblox de mentira). O servidor é de mentira: as regras estão no floors_spec.luau. O desenho em
	si é conferido por foto (tools/preview/andares.py).
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Book = t.require("ReplicatedStorage/Shared/FloorBook")
	local LevelBook = t.require("ReplicatedStorage/Shared/LevelBook")
	local NOW = 1798500000

	-------------------------------------------------------------------
	-- as peças (Shared/FloorRooms), sem tela
	-------------------------------------------------------------------
	do
		local w = Telas(t.readFile)
		local Rooms, L, Hall = w.shared("FloorRooms"), w.shared("FloorLayout"), w.shared("HomeLayout")
		local function sound(list: { any }, what: string, most: number)
			t.check(#list <= most, ("%s: %d peças, no máximo %d"):format(what, #list, most))
			for _, p in list do
				t.check(p.Kind == "Block" or p.Kind == "Ball" or p.Kind == "Cylinder", what .. ": a forma")
				t.check(p.Size[1] > 0 and p.Size[2] > 0 and p.Size[3] > 0 and p.Color >= 0 and p.Color <= 0xFFFFFF and p.Color == math.floor(p.Color), what .. ": " .. p.Name)
				t.check(p.Material ~= "Neon" or string.sub(p.Name, 1, 4) == "Luz_", what .. ": só lâmpada brilha (" .. p.Name .. ")")
				if p.Material == "Neon" then
					t.check(math.max(p.Size[1], p.Size[2], p.Size[3]) <= 2 and math.max(p.Color // 65536, p.Color // 256 % 256, p.Color % 256) < 250, what .. ": e pouco (" .. p.Name .. ")")
				end
			end
		end
		sound(Rooms.Lift(), "o elevador", 40)
		local slides = 0
		for _, p in Rooms.Lift() do
			local half = p.Size[1] / 2
			if p.Slide then
				slides += 1
				local open = p.At[1] + p.Slide
				t.check(math.abs(open) - half >= L.Lift.Door.W / 2 - 1e-6 and math.abs(open) + half <= L.Lift.W / 2 + 1e-6, "aberta, a folha some dentro da moldura e deixa o vão livre")
			end
			t.check(p.At[3] + p.Size[3] / 2 <= L.Lift.D + 0.01 or p.Turn ~= nil, p.Name .. ": não atravessa a parede de trás")
		end
		t.check(slides >= 4, "porta dupla")
		for floor = 2, 8 do
			sound(Rooms.Room(floor), "a sala " .. floor, 130)
			local reds = {}
			for size = 0, 5 do
				local list = Rooms.Pile(floor, size)
				sound(list, ("o monte %d da sala %d"):format(size, floor), 70)
				local top, wide = 0, 0
				for _, p in list do
					top, wide = math.max(top, p.At[2] + p.Size[2] / 2), math.max(wide, math.sqrt(p.At[1] ^ 2 + p.At[3] ^ 2))
				end
				reds[size] = { #list, top }
				t.check(size == 0 and #list == 0 or size > 0 and #list > reds[size - 1][1] and top > reds[size - 1][2], "cada tamanho tem mais e é mais alto que o de antes")
				t.check(wide < L.Pedestal.R - 0.2 and top < 5.5, ("cabe no pedestal (%.1f de %.1f)"):format(wide, L.Pedestal.R))
			end
			t.check(#Rooms.Lights(floor) <= Config.Home.Inside.Lamps, "poucas luzes")
			for _, light in Rooms.Lights(floor) do
				t.check(light[5] <= 1.2 and light[4] <= 30, "e mansas")
			end
		end
		t.eq(Rooms.Kind(2) .. Rooms.Kind(3) .. Rooms.Kind(5) .. Rooms.Kind(6) .. Rooms.Kind(8), "StoneBarBarGemGem")
		for _, p in Rooms.Room(5) do -- nada no caminho do elevador ao monte, nem nas costas de quem chega
			local low, near = p.At[2] - p.Size[2] / 2, math.abs(p.At[1]) - p.Size[1] / 2 < 2 and p.At[3] - p.Size[3] / 2 < -1 and p.At[3] + p.Size[3] / 2 > L.Pedestal.Z + L.Around
			t.check(not near or low > 8 or p.At[2] + p.Size[2] / 2 < 0.3 or p.Turn ~= nil or p.Size[3] < 1, "o caminho livre: " .. p.Name)
		end
		t.check(math.abs(Hall.Lift.X - L.Lift.D - Hall.Room.X0) < 1e-6)
	end

	-------------------------------------------------------------------
	-- um mundo com a casa de pé
	-------------------------------------------------------------------
	local function new(given: any?): any
		local x = given or {}
		local w = Telas(t.readFile, { lang = x.lang or "pt", motion = x.motion })
		w.view = roblox.Vector2.new(table.unpack(x.size or { 844, 390 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.services.Workspace.GetServerTimeNow = function() return NOW + w.now end
		w.services.Workspace.BulkMoveTo = function(_, parts, frames)
			for i, part in parts do
				part.CFrame = frames[i]
			end
		end
		w.services.RunService.BindToRenderStep = function(_, name) w.bound = name end
		w.services.RunService.UnbindFromRenderStep = function() w.bound = nil end
		local M = w.methods
		function M:PivotTo(at) self.WorldPivot = at end
		function M:GetPivot() return self.WorldPivot or CFrame.new() end
		function M:ScaleTo() end
		function M:GetScale() return 1 end
		function M:GetBoundingBox() return CFrame.new(), Vector3.new(2, 2, 2) end
		-- a base 1, no meio do mapa, com o salão e as salas do servidor
		local plots, plot, anchors = w.make("Folder", w.workspace), nil, nil
		plots.Name = "Plots"
		plot = w.make("Model", plots)
		plot.Name = "Plot1"
		plot:SetAttribute("Owner", x.owner or 1)
		plot:SetAttribute("Floors", table.concat(x.floors or { NOW - Book.Full * 2, NOW - Book.Full / 2 + 100 }, ","))
		anchors = w.make("Part", plot)
		anchors.Name, anchors.CFrame = "Anchors", CFrame.new(100, 0, 0)
		local homes = w.make("Folder", w.workspace)
		homes.Name = "Homes"
		w.home = w.make("Model", homes)
		w.home.Name = "Home1"
		w.home:SetAttribute("Level", 2)
		w.home:SetAttribute("Floors", x.top or 3)
		w.leaf = {}
		for floor = 1, x.top or 3 do
			local room = w.make("Model", w.home)
			room.Name = "Floor" .. floor
			local leaf = w.make("Part", room)
			leaf.Name, leaf.CanCollide = "LiftDoor", true
			w.leaf[floor] = leaf
			local point = w.make("Part", room)
			point.Name, point.CFrame = "LiftPoint", CFrame.new(0, 0, 0)
			local prompt = w.make("ProximityPrompt", point)
			prompt:SetAttribute("ObjectKey", "LIFT")
			w.leaf["prompt" .. floor] = prompt
		end
		for _, name in { "Atmosphere", "ColorCorrectionEffect", "BloomEffect", "SunRaysEffect" } do
			w.make(name, w.services.Lighting)
		end
		w.player.FindFirstChildOfClass, w.player.CameraMaxZoomDistance = function() return w.gui end, 60
		w.heard = {}
		local quiet = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.Ambience, w.fakes.NightLights, w.fakes.Wayfinder, w.fakes.Weather, w.fakes.ZoneLight = quiet, quiet, quiet, quiet, quiet
		w.fakes.Cutscenes = { Busy = function() return false end }
		w.fakes.FX = { Sound = function(name, _, volume) table.insert(w.heard, name) t.check((volume or 1) <= 0.6, "som baixo: " .. name) end, Prop = function() return nil end, Made = function() return nil end }
		local body = w.make("Model", w.workspace)
		local root = w.make("Part", body)
		root.Name, root.CFrame = "HumanoidRootPart", CFrame.new(0, 3, 0)
		w.make("Humanoid", body).Move = function() end
		w.body, w.root, w.player.Character = body, root, body
		w.player:SetAttribute("BaseLevel", x.level or 7)
		-- o servidor: aceita e leva `time` depois (server = o que ele faz)
		w.rides = {}
		w.answer = function(name, what, floor)
			t.check(name == "Floors" and what == "Ride", "só este pedido")
			table.insert(w.rides, floor)
			if x.refuse then
				return false, x.refuse
			end
			local time = 1.7
			table.insert(w.later, { w.now + time, function()
				if w.stay then
					w.Floors.Signal({ step = "stay", plot = 1, by = 1 })
				else
					w.player:SetAttribute("HomeFloor", if floor > 1 then floor else nil)
				end
			end })
			w.Floors.Signal({ step = "lift", plot = 1, from = w.player:GetAttribute("HomeFloor") or 1, to = floor, by = 1, time = time })
			return true, nil, time
		end
		w.Inside, w.Floors, w.Panel, w.Ride = w.client("HomeInside"), w.client("Floors"), w.client("FloorPanel"), w.client("FloorRide")
		w.shared("Locale")
		w.env = {}
		local function start(fn) table.insert(w.later, { w.now, fn }) end
		start(w.Inside.Start)
		start(w.Floors.Start)
		w.run(0.3)
		function w.enter(floor: number?)
			w.player:SetAttribute("HomeFloor", floor)
			w.player:SetAttribute("HomeIn", 1)
			w.run(0.5)
		end
		function w.call(floor: number?) -- aperta o botão do elevador
			w.triggered:Fire(w.leaf["prompt" .. (floor or 1)], w.player)
			w.run(0.3)
		end
		function w.scene(): any return w.workspace:FindFirstChild("AvenidaHome") end
		function w.stuff(): any return w.workspace:FindFirstChild("AvenidaFloors") end
		function w.button(floor: number): any
			local shell = w.find("FloorPanel")
			for _, d in if shell then shell:GetDescendants() else {} do
				if d:GetAttribute("Floor") == floor then
					return d
				end
			end
			return nil
		end
		return w
	end
	local function clean(w: any, what: string)
		t.eq(#w.warns, 0, what .. ": " .. tostring(w.warns[1]))
	end

	-------------------------------------------------------------------
	-- entrou em casa: o elevador no salão; só o que se vê está no mundo
	-------------------------------------------------------------------
	local w = new()
	t.check(w.stuff() == nil and w.scene() == nil, "na rua não há nada")
	w.enter()
	clean(w, "entrou")
	t.check(w.scene() ~= nil and w.Inside.Now() == 1 and w.Inside.Floor() == nil, "o salão na tela")
	local lift = w.stuff():FindFirstChild("Elevador")
	t.check(lift ~= nil and #w.stuff():GetChildren() == 1, "com o elevador, e nenhum monte")
	t.check(lift:FindFirstChild("Luz_Andar3") ~= nil and lift:FindFirstChild("Luz_Andar4") == nil, "uma luzinha por andar que a base tem")
	t.check(lift.Luz_Andar1.Material == roblox.Enum.Material.Neon and lift.Luz_Andar2.Material ~= roblox.Enum.Material.Neon, "a cabine está no salão")
	-- a base subiu com a pessoa dentro
	w.home:SetAttribute("Floors", 4); w.run(1)
	t.check(w.stuff():FindFirstChild("Elevador"):FindFirstChild("Luz_Andar4") ~= nil, "o andar novo ganha a luzinha na hora"); w.home:SetAttribute("Floors", 3); w.run(1)

	-------------------------------------------------------------------
	-- a janela, no celular deitado
	-------------------------------------------------------------------
	w.call()
	clean(w, "a janela")
	t.check(w.Panel.Shown() and w.button(3) ~= nil and w.button(2) ~= nil and w.button(1) ~= nil and w.button(4) == nil, "os andares da base e o salão")
	local scale = math.max(844 / 1280, 390 / 720, 0) -- (a escala da tela: a menor das duas, com o piso do Config)
	scale = math.clamp(math.min(844 / 1280, 390 / 720), Config.UI.Scale.Min, Config.UI.Scale.Max)
	for floor = 1, 3 do
		local size = w.button(floor).Size
		t.check(size.Y.Offset * scale >= 44 and size.X.Offset * scale >= 44, ("o botão %d tem %.0f px de altura, o dedo pede 44"):format(floor, size.Y.Offset * scale))
	end
	local function text(floor: number, name: string): string
		local label = w.button(floor):FindFirstChild(name, true)
		return if label then label.Text else ""
	end
	t.eq(text(2, "FloorName"), "PEDRA"); t.eq(text(3, "FloorName"), "FERRO"); t.eq(text(1, "FloorName"), "SALÃO")
	t.eq(text(2, "Text"), "CHEIO", "o que está cheio"); t.check(string.match(text(3, "Text"), "^%d+%%$") ~= nil, "e quanto: " .. text(3, "Text")); t.eq(text(1, "Here"), "VOCÊ ESTÁ AQUI"); t.eq(text(2, "Here"), "")
	w.press(w.button(1)); w.run(0.2)
	t.check(w.Panel.Shown() and #w.rides == 0, "tocar no andar em que já está não faz nada")

	-- subir: a janela fecha, o corpo entra, as folhas cobrem, a sala troca atrás delas
	w.press(w.button(3)); w.run(0.1)
	t.check(not w.Panel.Shown() and w.rides[1] == 3, "pediu ao servidor"); t.check(w.leaf[1].CanCollide == false and w.bound ~= nil, "a folha deixa passar só aqui, e o corpo anda para a cabine")
	w.run(0.9)
	t.check(w.Ride.Closed() and w.gui:FindFirstChild("AvenidaLift").Where.Name_ == nil and w.gui.AvenidaLift:FindFirstChild("Name", true).Text == "FERRO", "as folhas fecharam: indo para o Ferro")
	t.check(w.Inside.Now() == 1, "o salão ainda é o que está atrás")
	w.run(1)
	clean(w, "a viagem")
	t.check(w.Inside.Floor() == 3 and w.Inside.Now() == nil and not w.Inside.Shown(1), "a sala do Ferro no lugar do salão: quem ouve o salão sabe que ele saiu")
	local count = 0
	for _, kid in w.workspace:GetChildren() do
		count += if kid.Name == "AvenidaHome" then 1 else 0
	end
	t.eq(count, 1, "só uma sala no mundo por vez")
	t.check(w.leaf[1].CanCollide == true and w.bound == nil, "a folha voltou a ser parede e o corpo é da pessoa")
	w.run(1)
	t.check(not w.Ride.Busy() and w.gui:FindFirstChild("AvenidaLift") == nil, "e as folhas abriram")
	t.check(w.stuff():FindFirstChild("Elevador") ~= nil and w.stuff():FindFirstChild("Monte") ~= nil, "lá em cima: o elevador e o monte")
	t.check(w.stuff().Elevador.Luz_Andar3.Material == roblox.Enum.Material.Neon, "a luz diz onde a cabine está")
	-- a câmera mais perto, e a casca escura em volta da sala
	t.check(w.scene():FindFirstChild("Ceu_Casca") ~= nil, "nada do mapa aparece atrás das paredes")

	-------------------------------------------------------------------
	-- o monte cresce, e a plaquinha conta quanto vale para quem olha
	-------------------------------------------------------------------
	w.Floors.SetSnapshot({ Floors = { Worth = { 4000, 4800 }, Zone = 3 } }); w.run(0.6)
	local pile = w.stuff().Monte
	t.eq(pile:FindFirstChild("Title", true).Text, "FERRO"); t.check(pile:FindFirstChild("Tamanho2") ~= nil or pile:FindFirstChild("Tamanho3") ~= nil, "meio cheio, meio monte")
	t.check(string.find(pile:FindFirstChild("Full", true).Text, "%%  %$2") ~= nil, "o dono: metade do que o cheio paga (" .. pile:FindFirstChild("Full", true).Text .. ")")
	w.workspace.Plots.Plot1:SetAttribute("Floors", (NOW - 9e4) .. "," .. (NOW - 9e4)); w.run(1)
	t.check(pile:FindFirstChild("Tamanho5") ~= nil and pile:FindFirstChild("Tamanho3") == nil and pile:FindFirstChild("Full", true).Text == "CHEIO  $4.8K", "encheu: " .. pile:FindFirstChild("Full", true).Text)
	w.workspace.Plots.Plot1:SetAttribute("Floors", (NOW - 9e4) .. "," .. math.floor(NOW + w.now)); w.run(1)
	t.check(pile:FindFirstChild("Full", true).Text == "VAZIO" and #pile:FindFirstChild("Tamanho0"):GetChildren() == 0 and table.find(w.heard, "Notas") ~= nil, "levaram: vazio, com o tilintar")
	clean(w, "o monte")

	-- de malote nas costas, o botão desce direto
	w.body:SetAttribute("Carrying", 500); w.call(3)
	t.check(not w.Panel.Shown() and w.rides[2] == 1, "quem está carregando não escolhe: desce")
	w.run(3)
	t.check(w.Inside.Now() == 1 and w.Inside.Floor() == nil and w.stuff():FindFirstChild("Monte") == nil, "de volta ao salão, sem o monte"); clean(w, "a descida")
	w.body:SetAttribute("Carrying", 0); w.call()
	t.check(w.Panel.Shown(), "no salão o botão sempre abre a janela"); w.root.CFrame = CFrame.new(60, 3, 0); w.run(0.8); t.check(not w.Panel.Shown(), "foi embora da porta: ela se fecha"); w.root.CFrame = CFrame.new(0, 3, 0)

	-------------------------------------------------------------------
	-- quando não dá certo
	-------------------------------------------------------------------
	w.stay = true; w.call(); w.press(w.button(2)); w.run(1)
	t.check(w.Ride.Closed(), "as folhas fecham do mesmo jeito"); w.run(2)
	t.check(not w.Ride.Busy() and w.Inside.Now() == 1 and w.leaf[1].CanCollide == true and w.bound == nil, "derrubado na porta: elas abrem no salão, e nada fica preso"); w.stay = false
	-- a casa fechou no meio da viagem: posto na rua
	w.call(); w.press(w.button(2)); w.run(1)
	w.player:SetAttribute("HomeIn", nil); w.Floors.Signal({ step = "out", plot = 1, by = 1 }); w.run(1)
	t.check(not w.Ride.Busy() and w.scene() == nil and #(if w.stuff() then w.stuff():GetChildren() else {}) == 0 and w.leaf[1].CanCollide, "na rua: a tela abre, sem sala nem elevador")
	clean(w, "posto para fora"); w.run(3); w.player:SetAttribute("HomeFloor", nil); w.run(1)
	local no = new({ refuse = "LIFT_NONE" })
	no.enter(); no.call(); no.press(no.button(2)); no.run(1)
	t.check(not no.Ride.Busy() and no.toasts[1].text == "Esse andar ainda não existe" and no.leaf[1].CanCollide, "o servidor recusou: só o aviso"); clean(no, "recusado")

	-------------------------------------------------------------------
	-- quem invade, quem só vê, e quem não tem elevador
	-------------------------------------------------------------------
	local thief = new({ owner = 99, level = 7 })
	thief.enter(2); thief.Floors.SetSnapshot({ Floors = { Worth = {}, Zone = 3 } }); thief.run(1)
	local want = t.require("ReplicatedStorage/Shared/FloorRules").Bag(2, 3, 1)
	t.check(string.find(thief.stuff().Monte:FindFirstChild("Full", true).Text, "8.75K", 1, true) ~= nil and want.Amount == 8750, "o ladrão lê quanto leva, na escala dele: " .. thief.stuff().Monte:FindFirstChild("Full", true).Text)
	t.check(thief.scene():FindFirstChild("HomeLantern") ~= nil or thief.root:FindFirstChild("HomeTorch") ~= nil, "a lanterna sobe com ele"); clean(thief, "o ladrão")
	-- alguém sobe na frente de quem está no salão: a porta abre, fecha, e a luz muda
	local seen = new(); seen.enter()
	local before = #seen.heard
	seen.Floors.Signal({ step = "lift", plot = 1, from = 1, to = 2, by = 7, time = 1.7 }); seen.run(0.6)
	local open = false
	for _, part in seen.stuff().Elevador:GetChildren() do
		open = open or (part.Name == "Porta" and math.abs(seen.Inside.Frame(1):PointToObjectSpace(part.CFrame.Position).Z + 11.8) > 2.2)
	end
	t.check(open and #seen.heard == before + 1, "a porta abre para quem subiu"); seen.run(2.5)
	t.check(seen.stuff().Elevador.Luz_Andar2.Material == roblox.Enum.Material.Neon and not seen.Ride.Busy(), "a luz mostra onde ele foi, e a minha tela não muda"); clean(seen, "quem vê")
	seen.Floors.Signal({ step = "lift", plot = 4, from = 1, to = 2, by = 7, time = 1 }); seen.Floors.Signal("x"); seen.Floors.Signal({}); seen.run(2); clean(seen, "sinal de outra base, ou torto")
	local wood = new({ top = 1 }); wood.enter()
	t.check(wood.scene() ~= nil and wood.stuff() == nil, "base de madeira: o salão de sempre"); clean(wood, "madeira")

	-------------------------------------------------------------------
	-- a base completa, em inglês e no celular em pé
	-------------------------------------------------------------------
	for _, x in { { size = { 844, 390 } }, { size = { 390, 844 } }, { size = { 1280, 720 } }, { size = { 667, 375 }, lang = "en" } } do
		local full = new({ top = 8, floors = { 1, 2, 3, 4, 5, 6, 7 }, size = x.size, lang = x.lang })
		full.enter(); full.call()
		local k = math.clamp(math.min(x.size[1] / 1280, x.size[2] / 720), Config.UI.Scale.Min, Config.UI.Scale.Max)
		if x.size[2] > x.size[1] then
			k = 0 -- em pé a escala é a do UIKit; ali só importa caber
		end
		local shell = full.find("FloorPanel")
		local room = shell.Body.Size
		for floor = 1, 8 do
			local one = full.button(floor)
			t.check(one ~= nil and one.Position.X.Offset + one.Size.X.Offset <= room.X.Offset + 0.5 and one.Position.Y.Offset + one.Size.Y.Offset <= room.Y.Offset + 0.5, ("%dx%d: o botão %d cabe na janela, sem rolar"):format(x.size[1], x.size[2], floor))
			t.check(k == 0 or one.Size.Y.Offset * k >= 44, ("%dx%d: %.0f px para o dedo"):format(x.size[1], x.size[2], one.Size.Y.Offset * k))
		end
		if x.lang == "en" then
			t.eq(full.button(8):FindFirstChild("FloorName", true).Text, "DIAMOND")
		end
		clean(full, "a base completa")
	end

	-------------------------------------------------------------------
	-- menos movimento: nada corre, e a viagem é um escurecer
	-------------------------------------------------------------------
	local calm = new(); calm.player:SetAttribute("LessMotion", true)
	calm.enter(); calm.call(); calm.press(calm.button(2)); calm.run(1.2)
	t.check(calm.Ride.Closed() and not calm.gui.AvenidaLift.Left.Beam.Visible, "sem a luz passando"); calm.run(3)
	t.check(calm.Inside.Floor() == 2 and not calm.Ride.Busy(), "chega igual"); clean(calm, "menos movimento")

	-------------------------------------------------------------------
	-- desligado: nada disto existe
	-------------------------------------------------------------------
	local off = Telas(t.readFile)
	off.shared("FloorBook").On = false
	off.fakes.HomeInside = { Changed = { Connect = function() error("não devia ouvir") end } }
	off.fakes.Cutscenes, off.fakes.FX = {}, {}
	off.client("Floors").Start()
	t.check(off.shared("FloorRules").Top(30) == 1 and #off.warns == 0, "FloorBook.On = false: o Floors nem começa")

	-- os textos cabem e existem nas duas línguas
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for _, lang in { "pt", "en" } do
		for _, key in { "LIFT", "LIFT_CALL", "LIFT_TITLE", "LIFT_HALL", "LIFT_HERE", "LIFT_NONE", "FLOOR_TAKE", "FLOOR_STEAL", "FLOOR_FULL_TAG", "FLOOR_EMPTY_TAG", "FLOOR_EMPTY", "FLOOR_LOCKED", "FLOOR_LIMIT", "FLOOR_ROBBED", "FLOOR_BACK", "FLOOR_LATE", "ROBBING_FLOOR" } do
			local words = Strings[lang][key]
			t.check(type(words) == "string" and (utf8.len(words) :: number) <= 56, lang .. "." .. key .. ": curto")
		end
		for floor = 2, 8 do
			t.check(Strings[lang]["ORE_" .. LevelBook.Ores[floor].Id] ~= nil, "o nome do andar " .. floor)
		end
	end
end
