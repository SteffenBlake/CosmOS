local M = {}
function M.register_highlights()
  local accent = vim.api.nvim_get_hl(0, { name = 'CosmosHeader', link = false }).fg
  local background = vim.api.nvim_get_hl(0, { name = 'Normal', link = false }).bg or 0
  local dim = 0
  for channel = 0, 2 do
    local channel_multiplier = 256 ^ channel
    local foreground_channel = math.floor(accent / channel_multiplier) % 256
    local background_channel = math.floor(background / channel_multiplier) % 256
    dim = dim + math.floor(background_channel + (foreground_channel - background_channel) * 0.4) * channel_multiplier
  end
  vim.api.nvim_set_hl(0, 'CosmosDecoration', { fg = dim, bg = 'bg' })
  vim.api.nvim_set_hl(0, 'CosmosDecorationInverse', { fg = 'bg', bg = dim })
end

function M.draw(width, stroke)
  if width < 120 then
    return
  end
  local left, right = width - 36, width - 5
  --  nf-ple-lower_right_triangle U+E0BA: reversed colors form the opposite edge.
  -- Decorative telemetry and striped armor.
  stroke(left + 3, 19, '' .. ('▀'):rep(12), 'CosmosHeader') -- nf-ple-lower_right_triangle U+E0BA
  stroke(left + 16, 19, ('⎺'):rep(width - left - 18), 'CosmosDecoration')
  stroke(width - 2, 18, '╱', 'CosmosDecoration')
  stroke(left + 2, 20, '▕', 'CosmosHeader')
  stroke(left + 4, 20, 'SYS-CTRL', 'CosmosHeader')
  local levels = require('ui-config.motion').levels
  for i, level in ipairs(levels) do
    stroke(left + 2, 20 + i, '▕', 'CosmosDecoration')
    stroke(left + 4, 20 + i, ('A-0%d '):format(i), 'CosmosHeader')
    stroke(left + 9, 20 + i, ('▰'):rep(level) .. ('▱'):rep(5 - level), 'CosmosHeader')
  end
  for y = 20, 25 do
    local edge = right - 7 - (y - 20)
    stroke(edge, y, '', 'CosmosDecoration')
    stroke(edge + 1, y, ('█'):rep(right - 1 - edge), 'CosmosDecoration')
    stroke(right, y, '▏', 'CosmosHeader')
  end
  -- The widest decal's rising leg follows the large panel, preserving
  -- the same diagonal channel between the two filled shapes.
  for y = 20, 24 do
    local edge = right - 7 - (y - 20)
    stroke(edge - 2, y, '', 'CosmosDecoration')
    stroke(edge - 1, y, '', 'CosmosDecorationInverse')
  end
  -- Meet at the upper-right cell corner: vertical above, rail to the right,
  -- and a diagonal continuing down-left into the next row.
  stroke(left + 2, 24, '╱', 'CosmosHeader')
  stroke(left + 3, 24, ('▔'):rep(15), 'CosmosDecoration')
  do
    local y, x = 25, left + 2
    stroke(x - 1, y, '╱', 'CosmosHeader')
    for _, span in ipairs({ 3, 4, 10 }) do
      stroke(x, y, '' .. ('█'):rep(span - 2), 'CosmosDecoration')
      stroke(x + span - 1, y, '', 'CosmosDecorationInverse')
      x = x + span
    end
  end
end
return M
