--[[
	A entrega do presente (Shared/GiftActs) em números, para o presente.py montar as fotos e os filmes de estudo fora do Roblox: as mesmas contas do jogo.
	  lune run avenida/tools/preview/presente entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { n = a embalagem (1 a 12), t = o segundo, lado? = 1 a 6: a GiftActs.Stages } ]
	saída, na mesma ordem: { bird? = { at, moves }, pack = { name, at, scale, moves, loose }, rope? = { 6 números }, prize? = { at, scale, wide }, glow? = { at, size, alpha }, cam,
	  bits = { { kind, shape, at, size, color, alpha } }, rays = { { 6 números, largura, largura no fim, cor, transparência, no fim } } }
	  (moves: rótulo -> os 12 números, já com o estica e amassa da piada; false = escondido)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local parent = setmetatable({}, {
			__index = function(_, k: string)
				return k
			end,
		})
		local env = setmetatable({ CFrame = roblox.CFrame, Vector3 = roblox.Vector3, script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local GiftActs, GiftLook = load("GiftActs"), load("GiftLook")

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end
local function vec(v: any): { number }
	return { v.X, v.Y, v.Z }
end

-- o rótulo esticado a partir da junta dele: a posição e as três colunas da matriz
local function stretched(cf: any, joint: { number }, k: any): { number }
	local x, y, z, a, b, c, d, e, f, g, h, i = cf:GetComponents()
	local sx, sy, sz = k.X, k.Y, k.Z
	local px, py, pz = joint[1] * (1 - sx), joint[2] * (1 - sy), joint[3] * (1 - sz)
	return { x + a * px + b * py + c * pz, y + d * px + e * py + f * pz, z + g * px + h * py + i * pz, a * sx, b * sy, c * sz, d * sx, e * sy, f * sz, g * sx, h * sy, i * sz }
end

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local stage = GiftActs.Stages[ask.lado or 1]
	local row, look = GiftActs.At(ask.n, ask.t, stage), GiftLook.Packs[ask.n]
	local moves = {}
	for label, joint in look.Joints do
		local cf = row.Pack.Frames[label]
		if cf ~= nil then
			moves[label] = if cf == false then false elseif row.Pack.Stretch[label] then stretched(cf, joint, row.Pack.Stretch[label]) else nums(cf)
		end
	end
	local eye, aim, lens = GiftActs.Cam(ask.n, ask.t, stage)
	local one: any = {
		pack = { name = look.Name, at = nums(row.Pack.At), scale = vec(row.Pack.Scale), moves = moves, loose = row.Pack.Loose },
		cam = { eye.X, eye.Y, eye.Z, aim.X, aim.Y, aim.Z, lens },
	}
	if row.Bird then
		one.bird = { at = nums(row.Bird.At), moves = {} }
		for label, cf in row.Bird.Frames do
			one.bird.moves[label] = nums(cf)
		end
	end
	if row.Rope then
		one.rope = { row.Rope[1].X, row.Rope[1].Y, row.Rope[1].Z, row.Rope[2].X, row.Rope[2].Y, row.Rope[2].Z }
	end
	if row.Prize then
		one.prize = { at = vec(row.Prize.At), scale = row.Prize.Scale, wide = row.Prize.Wide }
	end
	if row.Glow then
		one.glow = { at = vec(row.Glow.At), size = row.Glow.Size, alpha = row.Glow.Alpha }
	end
	one.bits = {}
	for _, b in GiftActs.Bits(ask.n, ask.t, stage) do
		table.insert(one.bits, { kind = b.Kind, shape = b.Shape, at = nums(b.At), size = vec(b.Size), color = b.Color, alpha = b.Alpha })
	end
	one.rays = {}
	for _, r in GiftActs.Rays(ask.n, ask.t, stage) do
		table.insert(one.rays, { r[1].X, r[1].Y, r[1].Z, r[2].X, r[2].Y, r[2].Z, r[3], r[4], r[5], r[6], r[7] })
	end
	table.insert(out, one)
end
local mouths = {}
for _, look in GiftLook.Packs do
	table.insert(mouths, look.Mouth)
end
fs.writeFile(process.args[2], serde.encode("json", { mouths = mouths, rows = out, beats = GiftActs.Beats(1), length = GiftActs.Length(1), puffs = GiftActs.Puffs }))
