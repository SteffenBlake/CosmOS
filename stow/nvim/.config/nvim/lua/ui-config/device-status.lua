local M = {}
local battery = nil
local wifi_connected = false
local vpn_connected = false
local wifi_query_running = false
local config = nil
local uv = vim.uv
local refreshed_at_ms = nil

local function read_value(path)
  local file = io.open(path)
  if not file then
    return nil
  end
  local value = file:read('*l')
  file:close()
  return value
end

local function read_battery()
  for _, path in ipairs(vim.fn.glob('/sys/class/power_supply/*', false, true)) do
    if read_value(path .. '/type') == 'Battery' then
      local capacity = tonumber(read_value(path .. '/capacity'))
      if capacity then
        return {
          capacity = math.max(0, math.min(100, capacity)),
          charging = read_value(path .. '/status') == 'Charging',
        }
      end
    end
  end
  return nil
end

function M.get_battery()
  local monotonic_time_ms = uv.hrtime() / 1e6
  if not refreshed_at_ms or monotonic_time_ms - refreshed_at_ms >= 10000 then
    battery = read_battery()
    refreshed_at_ms = monotonic_time_ms
  end
  return battery
end

local function update_wifi(result)
  wifi_query_running = false
  local network_states = '\n' .. (result.stdout or '')
  wifi_connected = result.code == 0 and network_states:find('\n802-11-wireless:activated\n', 1, true) ~= nil
  vpn_connected = result.code == 0 and network_states:find('\nvpn:activated\n', 1, true) ~= nil
  require('ui-config.lualine-config').refresh_statusline_and_dashboard()
end

function M.refresh_connectivity()
  if wifi_query_running or vim.fn.executable('nmcli') ~= 1 then
    return
  end
  wifi_query_running = true
  vim.system(
    { 'nmcli', '--colors', 'no', '--terse', '--fields', 'TYPE,STATE', 'connection', 'show', '--active' },
    { text = true, timeout = 5000, env = { LC_ALL = 'C' } },
    vim.schedule_wrap(update_wifi)
  )
end

function M.status_icons()
  local icons = {}
  local current_battery = M.get_battery()
  if current_battery then
    local levels = current_battery.charging and config.charging_icons or config.battery_icons
    local level = math.ceil(current_battery.capacity * 3 / 100) + 1
    table.insert(icons, levels[level])
  end
  table.insert(icons, wifi_connected and config.wifi_connected_icon or config.wifi_disconnected_icon)
  table.insert(icons, vpn_connected and config.vpn_connected_icon or config.vpn_disconnected_icon)
  return table.concat(icons, ' ')
end

function M.setup(context)
  context.device_status = {
    battery_icons = {
      '󱃍', -- nf-md-battery_alert_variant_outline U+F10CD
      '󱊡', -- nf-md-battery_low U+F12A1
      '󱊢', -- nf-md-battery_medium U+F12A2
      '󱊣', -- nf-md-battery_high U+F12A3
    },
    charging_icons = {
      '󰢟', -- nf-md-battery_charging_outline U+F089F
      '󱊤', -- nf-md-battery_charging_low U+F12A4
      '󱊥', -- nf-md-battery_charging_medium U+F12A5
      '󱊦', -- nf-md-battery_charging_high U+F12A6
    },
    wifi_disconnected_icon = '󰤮', -- nf-md-wifi_strength_off_outline U+F092E
    wifi_connected_icon = '󰖩', -- nf-md-wifi U+F05A9
    vpn_disconnected_icon = '󰛵', -- nf-md-help_network U+F06F5
    vpn_connected_icon = '󰒄', -- nf-md-security_network U+F0484
  }
end

function M.run(context)
  config = context.device_status
  M.refresh_connectivity()
end

return M
