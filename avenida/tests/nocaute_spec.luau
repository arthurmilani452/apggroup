--[[
	O fim do nocaute de cada arma (StarterPlayerScripts/KnockFX DE VERDADE, no Lune, com as peças de mentira do telacao): o corpo de sempre termina de pé, tonto, como
	antes; o policial e o segurança feitos no Blender (atributo Body) saem do nocaute quando estão no chão, sem se levantar, porque o tonto deles é sentado.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local SHARED = "ReplicatedStorage/Shared/"
local PATH = "avenida/src/StarterPlayer/StarterPlayerScripts/KnockFX.luau"
local WEAPONS = { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola" }
local LOW = -0.5 -- a raiz do corpo (studs) de quem está no chão, deitado, sentado ou de quatro

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance = kit.Instance
	local HitShow, WeaponMoves = t.require(SHARED .. "HitShow"), t.require(SHARED .. "WeaponMoves")

	-- toca um nocaute inteiro; devolve, a cada quadro, { tempo, peso da pose, altura da raiz } e quando as peças sumiram
	local function play(weapon: string, crafted: boolean): (any, number)
		local rows: { any }, cleared = {}, -1
		local now, weight, high = 0, 0, 0
		local fakes: any = {
			BodyAnim = {
				HasId = function() return false end, Play = function() end,
				Pose = function(_, joints, w)
					weight, high = if joints then w or 1 else 0, if joints and joints.Root then joints.Root.Y else 0
				end,
			},
			FX = { Folder = function() return Instance.new("Folder") end, Template = function() return nil end, Sound = function() end },
			HitPieces = { Board = function() return { Clear = function() cleared = if cleared < 0 then now else cleared end, Draw = function() end } end },
		}
		local env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function() return { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end } end },
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Color3 = roblox.Color3, Enum = roblox.Enum,
			require = function(name) return fakes[name] or t.require(SHARED .. name) end,
		}, { __index = getfenv() }) :: any
		local Knock = luau.load(luau.compile(t.readFile(PATH)), { debugName = "KnockFX", environment = env })()
		local victim = Instance.new("Model")
		for _, name in { "HumanoidRootPart", "Head" } do
			local p = Instance.new("Part")
			p.Name, p.Size, p.CFrame, p.Parent = name, Vector3.new(2, 2, 1), CFrame.new(0, 3, 0), victim
		end
		victim.Head.Size = Vector3.one * 1.2
		local humanoid = Instance.new("Humanoid")
		humanoid.HipHeight, humanoid.RigType, humanoid.Parent = 2, roblox.Enum.HumanoidRigType.R15, victim
		victim:SetAttribute("Knocked", true)
		victim:SetAttribute("Body", if crafted then "Novato" else nil)
		victim.Parent = Instance.new("Folder")
		local job: any = nil
		t.check(Knock.Start({ Victim = victim, Weapon = weapon, From = Vector3.new(4, 3, 7), Pause = 0.08, Light = true, Job = function(fn)
			job = job or {}
			table.insert(job, fn)
		end }), weapon .. ": toca")
		local on = true
		while on and now < 5 do
			on = false
			for _, fn in job do
				on = fn(now) or on
			end
			table.insert(rows, { now, weight, high })
			now += 1 / 60
		end
		t.eq(Knock.Count(), 0, weapon .. ": acaba")
		return rows, cleared
	end

	for _, weapon in WEAPONS do
		local length, floor = WeaponMoves.Moves[weapon .. "KO"].Length + 0.08, HitShow.Floor[weapon]
		t.check(floor and floor < length - 0.2, weapon .. ": o segundo em que está no chão")
		local old, oldEnd = play(weapon, false)
		local new, newEnd = play(weapon, true)
		t.check(math.abs(oldEnd - length) < 0.05 and newEnd > length - 0.05 and newEnd < length + 0.25, weapon .. ": as peças (as estrelas, o buraco) ficam até o fim")
		local stood = false
		for _, row in old do
			stood = stood or (row[1] > floor and row[2] > 0.3 and row[3] > LOW)
		end
		t.check(stood, weapon .. ": o corpo de sempre se levanta, tonto")
		local free = 0
		for i, row in new do
			local before = new[i - 1]
			if row[1] > floor + 0.09 and row[2] > 0.02 then
				t.check(row[3] < LOW, ("%s: aos %.2f s o corpo está no chão (%.2f)"):format(weapon, row[1], row[3]))
			end
			if before and before[1] > 0.2 then
				t.check(math.abs(row[2] - before[2]) < 0.06, weapon .. ": solta aos poucos")
			end
			free = if row[2] > 0.02 then row[1] else free
		end
		t.check(free < floor + 0.6, ("%s: aos %.2f s quem manda é o tonto dele"):format(weapon, free))
	end
end
