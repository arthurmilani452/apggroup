--[[
	RateLimit: limita quantos pedidos por segundo cada jogador pode fazer de cada ação.
	Balde por jogador e ação: enche `perSecond` por segundo (guarda no máximo `perSecond`, pelo menos 1).
	Todo remote do jogador passa por aqui antes de qualquer validação.
]]

local Players = game:GetService("Players")

local RateLimit = {}

type Bucket = { tokens: number, last: number }

local buckets: { [Player]: { [string]: Bucket } } = {}

function RateLimit.Allow(player: Player, action: string, perSecond: number): boolean
	local perPlayer = buckets[player]
	if not perPlayer then
		perPlayer = {}
		buckets[player] = perPlayer
	end
	local now = os.clock()
	local capacity = math.max(1, perSecond)
	local bucket = perPlayer[action]
	if not bucket then
		bucket = { tokens = capacity, last = now }
		perPlayer[action] = bucket
	end
	bucket.tokens = math.min(capacity, bucket.tokens + (now - bucket.last) * perSecond)
	bucket.last = now
	if bucket.tokens < 1 then
		return false
	end
	bucket.tokens -= 1
	return true
end

Players.PlayerRemoving:Connect(function(player)
	buckets[player] = nil
end)

return RateLimit
