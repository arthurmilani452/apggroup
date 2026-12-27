--[[
	A fila das contas dos clipes (StarterPlayerScripts/ClipCook): quem tem mais pressa vai primeiro, o trabalho cabe no tempo de cada quadro, e nem um pedido nem um
	clipe com defeito seguram os outros. O relógio aqui só anda dentro das contas.
]]
local luau = require("@lune/luau")

return function(t)
	local SHARED = "ReplicatedStorage/Shared/"
	local BodyClips, ClipRig, Config = t.require(SHARED .. "BodyClips"), t.require(SHARED .. "ClipRig"), t.require(SHARED .. "Config")
	local now, frames, warns, waiting = 0, 0, {}, nil :: any
	-- (o pcall do Lune não deixa a corrotina esperar dentro dele, como o do Roblox deixa)
	local function guarded(f: any, ...: any): ...any
		local co = coroutine.create(f)
		local result = table.pack(coroutine.resume(co, ...))
		while coroutine.status(co) == "suspended" do
			coroutine.yield()
			result = table.pack(coroutine.resume(co))
		end
		return table.unpack(result, 1, result.n)
	end
	local env = setmetatable({
		script = { Parent = {} }, pcall = guarded,
		game = { GetService = function() return { WaitForChild = function() return { WaitForChild = function(_, name) return name end } end } end },
		require = function(name) return t.require(SHARED .. name) end,
		os = { clock = function() return now end },
		task = {
			spawn = function(f)
				local co = coroutine.create(f)
				assert(coroutine.resume(co))
				waiting = if coroutine.status(co) == "suspended" then co else nil
			end,
			wait = function() coroutine.yield() end,
		},
		warn = function(...) table.insert(warns, table.concat({ ... } :: any, " ")) end,
	}, { __index = getfenv() }) :: any
	local path = "avenida/src/StarterPlayer/StarterPlayerScripts/ClipCook.luau"
	local Cook = luau.load(luau.compile(t.readFile(path)), { debugName = "ClipCook", environment = env })()

	-- cada pose custa COST; o quadro só vira quando a fila espera
	local COST, longest, began, done = 0.0004, 0, 0, {}
	local function clip(name: string, poses: number, broken: boolean?): any
		local c = ClipRig.Lazy(function() return ClipRig.New({ Scale = { 1, 1 } }) end, { Length = 1, Count = poses, Priority = 1, In = 0, Out = 0 }, function(b, u)
			now += COST
			longest = math.max(longest, now - began)
			if broken then
				error("conta com defeito")
			end
			b.pose.Neck = { 10 * u, 0, 0 }
			if u == 1 then
				table.insert(done, name)
			end
		end)
		return c
	end
	local function run(limit: number?)
		for _ = 1, limit or 4000 do
			if not waiting then
				return
			end
			frames += 1
			began = now
			local co = waiting
			waiting = nil
			assert(coroutine.resume(co))
			if coroutine.status(co) == "suspended" then
				waiting = co
			end
		end
	end

	-- dois pedidos: quem está perto primeiro, mas o clipe raro de quem está perto espera pelo de todo dia de quem está logo ali
	local function ask(list: { any }, far: () -> number): () -> (any, number?)
		local at = 1
		return function()
			local left = Cook.Next(list, at)
			at = left or #list + 1
			return if left then list[left] else nil, far() + Config.BodyAnim.Rank * at
		end
	end
	local near, away = { clip("perto1", 20), clip("perto2", 20), clip("perto3", 20) }, { clip("longe1", 20), clip("longe2", 20) }
	local distance = 30
	Cook.Add(function() error("pedido com defeito") end)
	Cook.Add(ask(away, function() return distance end))
	Cook.Add(ask(near, function() return 0 end))
	t.check(Cook.Busy(), "a fila está andando")
	run()
	-- (longe1 começou antes de o pedido de quem está perto chegar)
	t.eq(table.concat(done, " "), "longe1 perto1 perto2 longe2 perto3", "a pressa de cada um")
	t.check(not Cook.Busy(), "e acaba")
	t.eq(#warns, 1, "o pedido com defeito sai da fila e avisa uma vez só")
	for _, list in { near, away } do
		for _, c in list do
			t.check(c.Make == nil and c.Keys == nil and math.abs(BodyClips.Sample(c, 1).Neck[1] - math.rad(10)) < 1e-6, "pronto e no bloco")
		end
	end
	t.check(longest <= Config.BodyAnim.Cook + 2 * COST, ("cada quadro trabalha só a parte dele (%.1f ms)"):format(longest * 1000))
	t.check(frames >= 100 * COST / (Config.BodyAnim.Cook + COST) - 1, "em muitos quadros")

	-- quem chega depois acorda a fila; um clipe com defeito não segura os outros
	local more = { clip("quebrado", 5, true), clip("depois", 5) }
	Cook.Add(ask(more, function() return 0 end))
	t.check(Cook.Busy() or #done == 6)
	run()
	t.eq(done[#done], "depois")
	t.check(not Cook.Busy() and more[1].Make == nil, "o defeituoso é largado")
	t.check(next(BodyClips.Sample(more[1], 0.5)) == nil, "e quem o toca fica parado")
end
