#!/usr/bin/env python3
"""
Testa a entrega de game pass comprado dentro do jogo (Economy.luau), sem o Roblox.

  python3 tests/gamepass_test.py [caminho do executável luau]

Pega o código REAL do PromptGamePassPurchaseFinished em Economy.luau e roda com um
MarketplaceService de mentira e um relógio de mentira.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
source = open(os.path.join(ROOT, "src/ServerScriptService/Game/Economy.luau"), encoding="utf-8").read()
start = source.index("\tMarketplaceService.PromptGamePassPurchaseFinished:Connect(")
handler = source[start : source.index("\nend\n\nreturn Economy", start)]
delays = [line for line in source.splitlines() if line.startswith("local PASS_CHECK_DELAYS")]

PRELUDE = r"""
local function warn(_) end
local function run(name, opts, check)
	local clock, granted, grantedAt, notes = 0, 0, nil, {}
	local player = { UserId = 1, Parent = true }
	local owned = {}
	local task = {
		spawn = function(f) f() end,
		wait = function(t)
			clock += t
			if opts.leaveAt and clock >= opts.leaveAt then player.Parent = nil end
			if opts.otherGrantAt and clock >= opts.otherGrantAt then owned.VIP = true end
		end,
	}
	local onEvent
	local MarketplaceService = {
		PromptGamePassPurchaseFinished = { Connect = function(_, f) onEvent = f end },
		UserOwnsGamePassAsync = function(_, _, _)
			if opts.apiError then error("roblox down") end
			return opts.ownsAt ~= nil and clock >= opts.ownsAt
		end,
	}
	local Config = { GamePasses = { VIP = 77, Hidden = 0 }, GamePassInfo = { VIP = { Name = "VIP" } } }
	local Registry = { Remotes = { Notify = function(_, text) table.insert(notes, text) end } }
	local Economy = { HasPass = function(_, pass) return owned[pass] == true end }
	local function onPassOwned(_, pass) owned[pass] = true; granted += 1; grantedAt = clock end
	--HANDLER--
	onEvent(player, opts.passId or 77, opts.purchased ~= false)
	local ok = check({ granted = granted, at = grantedAt, clock = clock, notes = notes })
	print((if ok then "ok   " else "FAIL ") .. name)
	return ok
end
local all = true
local function t(...) all = run(...) and all end
t("entrega na hora", { ownsAt = 0 }, function(r) return r.granted == 1 and r.at == 0 end)
t("entrega quando o Roblox demora 10 s", { ownsAt = 10 }, function(r) return r.granted == 1 end)
t("entrega quando o Roblox demora 60 s", { ownsAt = 60 }, function(r) return r.granted == 1 end)
t("nunca confirmado: nao entrega e avisa o jogador", {}, function(r) return r.granted == 0 and #r.notes >= 1 end)
t("compra cancelada: nada", { ownsAt = 0, purchased = false }, function(r) return r.granted == 0 and #r.notes == 0 end)
t("outro pass: nada", { ownsAt = 0, passId = 5 }, function(r) return r.granted == 0 end)
t("Roblox fora do ar: entrega (como antes)", { apiError = true }, function(r) return r.granted == 1 end)
t("saiu do jogo: para de tentar", { ownsAt = 60, leaveAt = 3 }, function(r) return r.granted == 0 and r.clock < 10 end)
t("nao entrega duas vezes", { ownsAt = 60, otherGrantAt = 3 }, function(r) return r.granted == 0 end)
if not all then error("testes falharam") end
print("TODOS PASSARAM")
"""

with tempfile.NamedTemporaryFile("w", suffix=".luau", delete=False, encoding="utf-8") as f:
    f.write("\n".join(delays) + PRELUDE.replace("--HANDLER--", handler))
try:
    raise SystemExit(subprocess.run([sys.argv[1] if len(sys.argv) > 1 else "luau", f.name]).returncode)
finally:
    os.unlink(f.name)
