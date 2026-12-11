local M = {}
local uv = vim.uv or vim.loop
local function read_entire_file(path)
  local file = io.open(path)
  if not file then
    return nil
  end
  local data = file:read('*a')
  file:close()
  return data
end
local function format_battery(path)
  if not (read_entire_file(path .. '/type') or ''):match('Battery') then
    return nil
  end
  local percent = tonumber(read_entire_file(path .. '/capacity'))
  if not percent then
    return nil
  end
  percent = math.max(0, math.min(100, percent))
  local filled = math.floor(percent * 6 / 100 + 0.5)
  return ('%3d%% %s%s'):format(percent, ('▊'):rep(filled), ('░'):rep(6 - filled))
end

local function format_battery_status()
  for _, path in ipairs(vim.fn.glob('/sys/class/power_supply/*', false, true)) do
    local formatted = format_battery(path)
    if formatted then
      return formatted
    end
  end
  return 'AC / no battery'
end
local function format_memory_usage(total_memory_kib, available_memory_kib)
  if not total_memory_kib or not available_memory_kib then
    return 'unavailable'
  end
  local used_gib = (total_memory_kib - available_memory_kib) / 1048576
  local total_gib = total_memory_kib / 1048576
  return ('%.1f/%.1f GiB'):format(used_gib, total_gib)
end
local cached_statistics = nil
local statistics_refreshed_at_ms = 0
function M.get_statistics_with_cache_refresh()
  local monotonic_time_ms = uv.hrtime() / 1e6
  if cached_statistics and monotonic_time_ms - statistics_refreshed_at_ms < 10000 then
    return cached_statistics
  end
  local memory = read_entire_file('/proc/meminfo') or ''
  local total_memory_kib = tonumber(memory:match('MemTotal:%s+(%d+)'))
  local available_memory_kib = tonumber(memory:match('MemAvailable:%s+(%d+)'))
  local module_file_contents = read_entire_file('/proc/modules')
  local loaded_module_count = 0
  if module_file_contents then
    for _ in module_file_contents:gmatch('[^\n]+') do
      loaded_module_count = loaded_module_count + 1
    end
  end
  local disk = uv.fs_statfs(vim.env.HOME or '/')
  cached_statistics = {
    { 'KERNEL', uv.os_uname().release },
    { 'MODULES', module_file_contents and tostring(loaded_module_count) .. ' loaded' or 'unavailable' },
    { 'MEM', format_memory_usage(total_memory_kib, available_memory_kib) },
    { 'STORAGE', disk and ('%.1f GiB free'):format(disk.bavail * disk.bsize / 1073741824) or 'unavailable' },
    { 'POWER', format_battery_status() },
    { 'STATUS', ' READY ' },
  }
  statistics_refreshed_at_ms = monotonic_time_ms
  return cached_statistics
end
function M.draw(width, stroke)
  -- Keep the panel beyond the wordmark at the measured 128-column phone width.
  if width < 120 then
    return
  end
  local left, right = width - 35, width - 5
  stroke(left + 2, 5, ('▁'):rep(right - left - 3))
  stroke(left + 1, 6, '╱')
  stroke(right - 1, 6, '╲')
  for y = 7, 16 do
    stroke(left, y, '▕')
    stroke(right, y, '▏')
  end
  stroke(left + 1, 17, '╲')
  stroke(right - 1, 17, '╱')
  stroke(left + 2, 18, ('▔'):rep(right - left - 3))
  for i, entry in ipairs(M.get_statistics_with_cache_refresh()) do
    local y = 4 + i * 2
    stroke(left + 2, y, ('[%s]'):format(entry[1]), 'CosmosHeaderStripe16')
    local value = entry[2]
    local value_width_columns = right - left - 14
    if vim.fn.strdisplaywidth(value) > value_width_columns then
      value = vim.fn.strcharpart(value, 0, value_width_columns - 1) .. '…'
    end
    local group = entry[1] == 'STATUS' and 'CosmosHeaderInverse' or 'CosmosHeaderStripe16'
    if entry[1] == 'STATUS' and not require('ui-config.motion').ready then
      value = (' '):rep(#value)
      group = 'Normal'
    end
    stroke(left + 12, y, value, group)
  end
end
return M
