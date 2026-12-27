--[[
	gesto: quem está com o dedo num botão, quadro a quadro, para as fotos e o filme de estudo (gesto.py). Aqui roda o jogo de verdade (RobberyFX, RobHands,
	RobStage, BodyAnim, Shops, Loot, Hands) no mundo de mentira do telamaos, com o chão no Y = 0; o que sai é onde está cada pedaço do corpo e cada peça.
	    lune run avenida/tools/preview/gesto ida.json volta.json        (da pasta do repositório)
	ida   = { fps, antes = a pasta com os módulos de outra época?, outro = visto por outra pessoa?, lugares = { {
	          chave, segurar, raridade?, loja?, tamanho = { x, y, z }, em = o CFrame da peça do botão (12 números), solto? (o botão mora num Attachment),
	          pessoa = { x, z, giro }, anda? = { vx, vz }, espera = s antes de apertar, depois = s depois do fim, solta? = s em que o dedo sai,
	          roda? = onde fica a roda no cofre (do meio dele), leva? (é um malote: no fim ele está nas costas), segue? = { clipe, segundos } (o que outro módulo toca quando completa) } } }
	volta = para cada lugar, os quadros: { t (0 = apertou), cheio (0 a 1, ou nada), corpo, pecas, modelos, numeros, baforadas, costas, roda (graus), mao (as duas ocupadas?), sons }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local ask: any = serde.decode("json", fs.readFile(process.args[1]))

local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local shelf = setmetatable({}, { __index = function(_, k) return k end })
		local env = setmetatable({ script = { Parent = shelf }, require = function(n) return load(n) end, CFrame = CFrame, Vector3 = Vector3 }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")), { debugName = name, environment = env })()
	end
	return cache[name]
end
local function old(path: string): string? -- o mesmo módulo, da outra época
	local name = string.match(path, "([%w_]+)%.luau$")
	return if ask.antes and name then ask.antes .. "/" .. name .. ".luau" else nil
end
local function readFile(path: string): string
	local other = old(path)
	return fs.readFile(if other and fs.isFile(other) then other else path)
end
local function exists(path: string): boolean
	local name = string.match(path, "([%w_]+)%.luau$")
	return fs.isFile(path) and not (ask.antes and name == "Hands") -- o aviso do servidor nasceu com o conserto
end
local make = luau.load(fs.readFile("avenida/tools/preview/telamaos.luau"), { debugName = "telamaos" })()
local shapes: { [string]: any } = {}
for _, m in serde.decode("json", fs.readFile("avenida/art/blender/out/models.json")) :: any do
	shapes[m.name] = m
end

local function round(cf: any): { number }
	local out = { cf:GetComponents() }
	for i, v in out do
		out[i] = math.floor(v * 1e4 + 0.5) / 1e4
	end
	return out
end
local SHAPES = { Ball = 0, Block = 1, Cylinder = 2, Wedge = 3 }

local function film(place: any): { any }
	local w = make(readFile, exists, load, { lag = 0.1, stride = true })
	local size = Vector3.new(table.unpack(place.tamanho))
	local at = CFrame.new(table.unpack(place.em))
	local person = place.pessoa
	local me = if ask.outro then w.person("Outra", 40, 40) else nil
	local thief = w.person("Ladrao", person[1], person[2], { turn = person[3] })
	local _ = me
	local prompt: any, item: any = nil, nil
	if place.chave == "PROMPT_ROB" then
		local shop = w.shop(place.loja, 0, 0, 0)
		shop.Register.Size, shop.Register.CFrame = size, at
		item = shop
	elseif place.chave == "PROMPT_GRAB" then
		item = w.item(w.shop(place.loja, 60, 0, 60), place.raridade, at.Position.X, at.Position.Y - 0.8, at.Position.Z)
	else
		prompt = w.thing("Coisa", place.chave, place.segurar, size, at, place.solto)
	end
	local wheel, axle = nil :: any, nil :: any
	if place.roda then -- o cofre do salão: a tela o desenha numa pasta dela, e o gesto gira a roda dele
		local safe = w.new("Model", w.new("Folder", w.space))
		safe.Name, safe.WorldPivot = "Cofre", at
		wheel = w.new("Part", safe)
		wheel.Name, wheel.Size, axle = "Wheel_Aco_Metal", Vector3.new(1.4, 1.4, 0.4), at * CFrame.new(place.roda[1], place.roda[2], place.roda[3])
		wheel.CFrame = axle
	end
	for _, wall in place.paredes or {} do
		table.insert(w.walls, { Vector3.new(wall[1], wall[2], wall[3]), Vector3.new(wall[4], wall[5], wall[6]) })
	end
	w.start()
	prompt = prompt or item.Prompt
	if place.segurar then
		prompt.HoldDuration = place.segurar
	end
	local hold = prompt.HoldDuration
	-- o que o kit não desenha: os modelos (uma peça vazia do tamanho certo guarda o lugar), os números e as baforadas
	local made, puffs = w.client.made, {}
	made.FX.Prop = function(name: string): any
		local shape = shapes[name]
		if not shape then
			return nil
		end
		local model, part = w.new("Model"), w.new("Part")
		model.Name, model.Scale, model.WorldPivot = "Modelo_" .. name, 1, CFrame.new()
		part.Size, part.CFrame, part.Name = Vector3.new(table.unpack(shape.size)), CFrame.new(table.unpack(shape.center)), "Vazia"
		part.Parent = model
		return model
	end
	made.FX.Puff = function(where: any, kind: any, share: number?)
		table.insert(puffs, { t = w.now, em = round(where), cor = kind.Color, conta = kind.Count, tamanho = kind.Size, vida = kind.Life, alfa = kind.Alpha, brilho = kind.Glow, vai = kind.Speed, abre = kind.Spread, parte = share or 1 })
	end
	made.UIKit.label = function(props: any): any
		local label = w.new("TextLabel")
		label.Parent = props.Parent
		return label
	end

	local frames, began, heard = {}, nil :: number?, 0
	local fps = ask.fps or 24
	local total = place.espera + (place.solta or hold) + place.depois
	local step = math.max(1, math.floor(60 / fps + 0.5))
	local count, given = 0, false
	if place.anda then
		w.walk(thief, place.anda[1], place.anda[2])
	end
	w.play(total + 0.02, function(now)
		if not began and now >= place.espera then
			began = w.now
			w.press(prompt, thief)
		end
		local since = if began then w.now - began else -(place.espera - now)
		if place.solta and since >= place.solta and w.holding(thief) then
			w.release(prompt, thief)
		end
		local just = false -- no jogo o malote chega antes de a tela desenhar o quadro; aqui, depois
		if not given and not place.solta and since >= hold + 0.1 then
			given, just = true, true
			if place.leva then
				thief.Character:SetAttribute("Carrying", 500)
			end
			if place.segue then
				w.client.require("BodyAnim").Play(thief.Character, place.segue[1], { seconds = place.segue[2], looped = true })
			end
		end
		if given and place.leva and not thief.Character:FindFirstChild("MaloteBack") then
			local back = w.new("Model", thief.Character)
			back.Name = "MaloteBack"
			w.new("Part", back)
		end
		count += 1
		if (count - 1) % step ~= 0 then
			return
		end
		local f: any = { t = since, corpo = {}, pecas = {}, modelos = {}, numeros = {}, baforadas = {}, sons = {} }
		f.cheio = if began and since >= 0 and since <= (place.solta or hold) then since / hold else nil
		local where = w.where(thief)
		for name, limb in thief.limbs do
			if where[limb] then
				f.corpo[name] = round(where[limb])
			end
		end
		if wheel then
			local turned = axle:ToObjectSpace(wheel.CFrame).RightVector
			f.roda = math.floor(math.deg(math.atan2(turned.Y, turned.X)) * 10 + 0.5) / 10
		end
		f.mao = thief.Character:GetAttribute("HandsBusy") == true
		local folder = made.FX.Folder()
		for _, one in folder:GetChildren() do
			local name = string.match(one.Name, "^Modelo_(.+)")
			if name then
				table.insert(f.modelos, { nome = name, em = round(one:GetPivot()), escala = one.Scale })
			end
		end
		for _, d in w.props() do
			if d.Name ~= "Vazia" and d.Name ~= "RobKey" then
				local shape = if d.Shape then SHAPES[(d.Shape :: any).Name] or 1 else 1
				table.insert(f.pecas, { shape, round(d.CFrame), { d.Size.X, d.Size.Y, d.Size.Z }, d.Color:ToHex(), if d.Material.Name == "Neon" then "Neon" else "SmoothPlastic", d.Transparency })
			end
		end
		for _, d in folder:GetChildren() do
			if d.Name == "RobKey" and d.CFrame.Position.Y < 1000 then
				local gui = d:FindFirstChildOfClass("BillboardGui")
				local label = gui and gui:FindFirstChildOfClass("TextLabel")
				if label then
					table.insert(f.numeros, { round(d.CFrame), label.Text, label.TextTransparency })
				end
			end
		end
		for _, p in puffs do
			if w.now - p.t < p.vida then
				local row = table.clone(p) :: any
				row.t = w.now - p.t
				table.insert(f.baforadas, row)
			end
		end
		while heard < #w.sounds do
			heard += 1
			table.insert(f.sons, w.sounds[heard].name)
		end
		local back = thief.Character:FindFirstChild("MaloteBack")
		local cover = back and back:FindFirstChildOfClass("Part")
		f.costas = cover ~= nil and not just and (cover.LocalTransparencyModifier or 0) < 1
		table.insert(frames, f)
	end)
	for _, warning in w.warns do
		print("AVISO", place.chave, warning)
	end
	return frames
end

local out = {}
for i, place in ask.lugares do
	out[i] = film(place)
end
fs.writeFile(process.args[2], serde.encode("json", out))
