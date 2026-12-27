--[[
	Os clipes calculados (ClipRig) guardados num bloco só de números (BodyClips.Pack): a pose de cada instante tem de ser a mesma de antes, e as tabelas de
	quadros vão embora. Quem tem junta só em alguns quadros continua em tabelas.
]]
return function(t)
	local SHARED = "ReplicatedStorage/Shared/"
	local BodyClips, ClipRig, RivalClips, Config = t.require(SHARED .. "BodyClips"), t.require(SHARED .. "ClipRig"), t.require(SHARED .. "RivalClips"), t.require(SHARED .. "Config")

	-- a mesma pose, em muitos instantes: nos quadros, entre eles e fora do clipe
	local function same(name: string, clip: any): (number, number)
		local twin = table.clone(clip)
		BodyClips.Pack(twin)
		local worst, n, one, two = 0, 0, {}, {}
		local when = { -1, 0, clip.Length, clip.Length + 1, clip.HoldAt or 0, (clip.HoldAt or 0) + 1e-4 }
		for _, key in clip.Keys do
			table.insert(when, key.T)
		end
		for k = 0, 60 do
			table.insert(when, clip.Length * (k + 0.37) / 61)
		end
		for _, at in when do
			BodyClips.Sample(clip, at, one)
			BodyClips.Sample(twin, at, two)
			for joint, v in one do
				for k = 1, 6 do
					worst = math.max(worst, math.abs(v[k] - two[joint][k]))
				end
			end
			for joint in two do
				t.check(one[joint] ~= nil, name .. ": junta a mais, " .. joint)
			end
			n += 1
		end
		return worst, n
	end

	local all: { [string]: any } = {}
	RivalClips.Register(all, Config.RivalLook)
	local count, off, packed = 0, 0, 0
	for name, clip in all do
		ClipRig.Warm(clip)
		local worst = same(name, clip)
		off = math.max(off, worst)
		t.check(worst < 2e-5, ("%s: a pose mudou %.6f"):format(name, worst))
		local twin = table.clone(clip)
		BodyClips.Pack(twin)
		count += 1
		packed += if twin.Keys == nil then 1 else 0
	end
	t.check(count > 40 and packed == count, ("todos os clipes calculados vão para o bloco (%d de %d)"):format(packed, count))
	print(("    %d clipes: a maior diferença, %.7f"):format(count, off))

	-- os casos de canto: dois quadros, laço de três, Linear no meio, espera fora dos quadros
	local function key(at: number, x: number, ease: string?, py: number?): any
		return { T = at, Ease = ease, Pose = { Root = { x, -x, x / 2, 0, py or 0, 0 }, Neck = { x * 2, 0, 0 } } }
	end
	local base = { Length = 1, Priority = 1, In = 0, Out = 0 }
	local function clip(more: any): any
		local c = table.clone(base) :: any
		for k, v in more do
			c[k] = v
		end
		return c
	end
	local cases = {
		dois = clip({ Keys = { key(0, 10, "Spline"), key(1, 50, "Spline", 1) } }),
		laco = clip({ Looped = true, Keys = { key(0, 10, "Spline"), key(0.3, 60, "Spline", 0.5), key(1, 10, "Spline") } }),
		curto = clip({ Looped = true, Keys = { key(0, 10, "Spline"), key(1, 10, "Spline") } }),
		linear = clip({ Keys = { key(0, 10, "Spline"), key(0.2, 60, "Linear", 0.5), key(0.5, 0, "Spline"), key(1, 90) } }),
		espera = clip({ HoldAt = 0.35, Keys = { key(0, 10, "Spline"), key(0.2, 60, "Spline", 0.5), key(0.5, 0, "Spline"), key(1, 90, "Spline") } }),
		um = clip({ Keys = { key(0, 33, "Spline") } }),
	}
	for name, c in cases do
		local worst = same(name, c)
		t.check(worst < 2e-6, ("%s: a pose mudou %.7f"):format(name, worst))
	end

	-- quem tem junta só em alguns quadros, ou outro jeito de chegar, fica como era
	local loose = clip({ Keys = { key(0, 10), { T = 0.5, Pose = { Neck = { 5, 0, 0 } } }, key(1, 20) } })
	BodyClips.Pack(loose)
	t.check(loose.Keys ~= nil, "junta em alguns quadros só: continua em tabelas")
	t.check(math.abs(BodyClips.Sample(loose, 0.5).Neck[1] - math.rad(5)) < 1e-9)
	local eased = clip({ Keys = { key(0, 10), key(1, 20, "OutBack") } })
	BodyClips.Pack(eased)
	t.check(eased.Keys ~= nil and BodyClips.Sample(eased, 0.5).Root ~= nil)

	-- e o Pack faz as contas de quem ainda não fez
	local lazy = clip({ Make = function() return { key(0, 10, "Spline"), key(1, 50, "Spline") } end })
	BodyClips.Pack(lazy)
	t.check(lazy.Make == nil and lazy.Keys == nil and math.abs(BodyClips.Sample(lazy, 1).Root[1] - math.rad(50)) < 1e-6)
end
