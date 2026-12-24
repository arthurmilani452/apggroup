--[[
	As cenas curtas em números, para o cenas.py montar as fotos e o filme de estudo fora do Roblox: as mesmas contas do jogo.
	  lune run avenida/tools/preview/cenas entrada.json saida.json     (rode da pasta do repositório)
	entrada: { kind = a peça (Config.BaseUp.Kinds), times = { segundos da festa }, floor = o chão, contado de onde as notas saem }
	saída:   { B = Config.BaseUp, row = a peça, drop, land, total, rows = por instante { old = { size, x, z, rx, ry, rz }, new = { lift, tall, wide },
	         notes = { { x, y, z, giro, tombo, tamanho } } } }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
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
		local env = setmetatable({ script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local Rules, B = load("BaseUpRules"), load("Config").BaseUp
local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local row = B.Kinds[ask.kind]

math.randomseed(7)
local lucks = {}
for i = 1, row.Notes do
	lucks[i] = { math.random(), math.random(), math.random(), math.random(), math.random(), math.random() }
end

local rows = {}
for _, t in ask.times do
	local o, n = Rules.Old(t), t * 34
	local one = {
		old = {
			size = o.size, x = math.noise(n, 1) * B.Jolt * 2 * o.shake, z = math.noise(n, 7) * B.Jolt * 2 * o.shake,
			rx = math.noise(n, 3) * B.Tilt * o.shake, ry = math.noise(n, 11) * B.Tilt * o.shake, rz = math.noise(n, 5) * B.Tilt * o.shake,
		},
		new = if t >= Rules.Drop() then Rules.New(t, row.Height, row.Hop, row.Spread) else nil,
		notes = {} :: { any },
	}
	for i, luck in if t >= Rules.Land() then lucks else {} do
		local x, y, z, yaw, tilt, left = Rules.Note(B.Note, luck, t - Rules.Land(), ask.floor + 0.08 + i * 0.004)
		if left > 0 then
			table.insert(one.notes, { x, y, z, yaw, tilt, left })
		end
	end
	table.insert(rows, one)
end
fs.writeFile(process.args[2], serde.encode("json", { B = B, row = row, drop = Rules.Drop(), land = Rules.Land(), total = Rules.Total(), rows = rows }))
