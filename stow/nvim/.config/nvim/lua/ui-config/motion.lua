local M = { ready = true, online = true, levels = { 4, 2, 3 }, pending = {} }
local uv = vim.uv or vim.loop
local playback_rate = 0.5 -- Shared playback rate for blinks, meters, and readout changes.
local channel_deadlines_ms = {}
local animation_started_at_ms = nil
local animation_active = false
local animation = nil
local function scaled_animation_time_ms()
  return uv.hrtime() / 1e6 * playback_rate
end
local function random(low, high)
  return low + vim.fn.rand() % (high - low + 1)
end
local function is_dashboard_visible()
  return vim.bo.filetype == 'alpha'
end
local function update_channel(channel, deadline_ms, time_ms, busy_channels)
  if time_ms < deadline_ms then
    return busy_channels
  end
  if M.pending[channel] then
    M.pending[channel] = false
    channel_deadlines_ms[channel] = time_ms + random(1800, 7000)
    return busy_channels - 1
  end
  if busy_channels >= 2 then
    return busy_channels
  end
  M.pending[channel] = true
  channel_deadlines_ms[channel] = time_ms + random(350, 850)
  return busy_channels + 1
end

local function update_animation_and_redraw_dashboard()
  local animation_time_ms = scaled_animation_time_ms()
  local elapsed_ms = animation_time_ms - animation_started_at_ms
  M.ready = math.floor(elapsed_ms / 800) % 2 == 0
  M.online = math.floor(elapsed_ms / 600) % 2 == 0
  for i, period_ms in ipairs({ 3200, 4700, 5900 }) do
    M.levels[i] = math.floor(3 + 2 * math.sin(elapsed_ms * 2 * math.pi / period_ms + (i - 1) * 2.1) + 0.5)
  end
  local busy_channel_count = 0
  for _, pending in pairs(M.pending) do
    if pending then
      busy_channel_count = busy_channel_count + 1
    end
  end
  for channel, deadline_ms in ipairs(channel_deadlines_ms) do
    busy_channel_count = update_channel(channel, deadline_ms, animation_time_ms, busy_channel_count)
  end
  require('alpha').redraw()
end
function M.stop()
  animation_active = false
  if animation then
    animation:finish()
  end
end
function M.start()
  if animation_active or not is_dashboard_visible() then
    return
  end
  animation_active = true
  if not animation_started_at_ms then
    animation_started_at_ms = scaled_animation_time_ms()
    for i = 1, #require('ui-config.readout').channels do
      channel_deadlines_ms[i] = animation_started_at_ms + random(700, 6500)
    end
  end
  animation:run()
end
local function restart_animation_if_dashboard_visible()
  if animation_active and is_dashboard_visible() then
    animation:run()
  end
end

local function animate_frame(fraction)
  if not animation_active or not is_dashboard_visible() then
    M.stop()
    return true
  end
  update_animation_and_redraw_dashboard()
  if fraction == 1 then
    vim.schedule(restart_animation_if_dashboard_visible)
  end
end

function M.setup(context)
  table.insert(context.lazy, {
    'anuvyklack/middleclass',
    name = 'middleclass',
    lazy = false,
  })
  table.insert(context.lazy, {
    'anuvyklack/animation.nvim',
    name = 'animation.nvim',
    lazy = false,
    dependencies = { 'middleclass' },
  })
  context.motion = { speed = 0.5, duration_ms = 60000, frames_per_second = 8 }
end

local function update_dashboard_animation()
  if is_dashboard_visible() then
    M.start()
  else
    M.stop()
  end
end

function M.run(context)
  playback_rate = context.motion.speed
  M.stop()
  -- animation.nvim supplies scheduling and compensates for delayed frames.
  animation = require('animation')(
    context.motion.duration_ms,
    context.motion.frames_per_second,
    require('animation.easing').line,
    animate_frame
  )
  local group = vim.api.nvim_create_augroup('CosmosSplashMotion', { clear = true })
  vim.api.nvim_create_autocmd('User', { group = group, pattern = 'AlphaReady', callback = M.start })
  vim.api.nvim_create_autocmd('BufEnter', {
    group = group,
    callback = update_dashboard_animation,
  })
  vim.api.nvim_create_autocmd({ 'BufLeave', 'VimLeavePre' }, { group = group, callback = M.stop })
end
return M
