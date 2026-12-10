GCRA_RATE_LIMIT_LUA = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2]) * 1000

local time_res = redis.call("TIME")
local now_ms = tonumber(time_res[1]) * 1000 + math.floor(tonumber(time_res[2]) / 1000)

local emission_interval = window_ms / limit
local tat_raw = redis.call("GET", key)
local tat = tat_raw and tonumber(tat_raw) or now_ms
if tat < now_ms then
    tat = now_ms
end

local new_tat = tat + emission_interval
local allow_at = new_tat - window_ms

if now_ms < allow_at then
    local retry_after_ms = math.ceil(allow_at - now_ms)
    return {0, 0, retry_after_ms}
end

local ttl_ms = math.ceil(new_tat - now_ms)
if ttl_ms < 1 then
    ttl_ms = 1
end
redis.call("SET", key, tostring(new_tat), "PX", ttl_ms)

local remaining = math.floor((now_ms + window_ms - new_tat) / emission_interval)
if remaining < 0 then
    remaining = 0
end
return {1, remaining, 0}
"""

