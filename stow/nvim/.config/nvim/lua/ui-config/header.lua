local M = {}
local function read_release_version()
  local file = io.open('/etc/cosmos-release')
  if not file then
    return 'dev'
  end
  local line = file:read('*l') or ''
  file:close()
  return line:match('^CosmOS%s+(.+)') or 'dev'
end
local release = read_release_version()
local gradient_step_count = 16
function M.register_highlights()
  local start_color = vim.api.nvim_get_hl(0, { name = 'DiagnosticError', link = false }).fg
    or vim.api.nvim_get_hl(0, { name = 'Special', link = false }).fg
  local end_color = vim.api.nvim_get_hl(0, { name = 'DiagnosticWarn', link = false }).fg or start_color
  vim.api.nvim_set_hl(0, 'CosmosHeader', { fg = start_color, bg = 'bg' })
  vim.api.nvim_set_hl(0, 'CosmosHeaderInverse', { fg = 'bg', bg = start_color })
  for i = 1, gradient_step_count do
    local color = 0
    for channel = 0, 2 do
      local channel_multiplier = 256 ^ channel
      local start_channel = math.floor(start_color / channel_multiplier) % 256
      local end_channel = math.floor(end_color / channel_multiplier) % 256
      local interpolated_channel = start_channel + (end_channel - start_channel) * (i - 1) / (gradient_step_count - 1)
      color = color + math.floor(interpolated_channel + 0.5) * channel_multiplier
    end
    vim.api.nvim_set_hl(0, 'CosmosHeaderStripe' .. i, { fg = color, bg = 'bg' })
  end
end
-- Coordinates are one-based; each Unicode character occupies one canvas cell.
local function write_canvas_text(canvas, x, y, text, group)
  for index = 0, vim.fn.strchars(text) - 1 do
    if canvas[y][x + index] then
      canvas[y][x + index] = { vim.fn.strcharpart(text, index, 1), group or 'CosmosHeader' }
    end
  end
end

local function create_canvas_text_writer(canvas)
  return function(x, y, text, group)
    write_canvas_text(canvas, x, y, text, group)
  end
end

local function draw_title_box(write_text, x, text)
  write_text(x + 1, 1, ('▁'):rep(#text + 3))
  write_text(x, 2, ' ' .. text .. ' ╱') -- nf-pl-right_soft_divider U+E0B3; nf-pl-left_soft_divider U+E0B1
  write_text(x + 1, 3, ('▔'):rep(#text + 2))
  return x + #text + 4
end

local function draw_fold(write_text)
  -- Filled left-hand fold, extending below the inset title frame.
  local fold = {
    { column = 1, row = 1, glyph = '', highlight = 'CosmosHeader' },
    { column = 2, row = 1, glyph = '█', highlight = 'CosmosHeader' },
    { column = 3, row = 1, glyph = '', highlight = 'CosmosHeaderInverse' },
    { column = 1, row = 2, glyph = '█', highlight = 'CosmosHeader' },
    { column = 2, row = 2, glyph = '', highlight = 'CosmosHeaderInverse' },
    { column = 3, row = 2, glyph = '█', highlight = 'CosmosHeaderInverse' },
    { column = 1, row = 3, glyph = '█', highlight = 'CosmosHeader' },
    { column = 2, row = 3, glyph = '', highlight = 'CosmosHeader' },
    { column = 1, row = 4, glyph = '█', highlight = 'CosmosHeader' },
    { column = 2, row = 4, glyph = '', highlight = 'CosmosHeaderInverse' },
    { column = 3, row = 4, glyph = '█', highlight = 'CosmosHeaderInverse' },
  }
  for _, cell in ipairs(fold) do
    write_text(cell.column, cell.row, cell.glyph, cell.highlight)
  end
  -- The title and fold share their left boundary.
  write_text(1, 1, '▁▁▁▁')
  write_text(4, 2, ' ')
  write_text(2, 3, '▔▔▔')
  write_text(1, 5, '') -- nf-ple-upper_left_triangle U+E0BC: terminal point of the fold.
end

local function draw_header(write_text, canvas_width)
  local title = 'CosmOS ' .. release .. ' / POCKET TERMINAL'
  local panel_end = math.max(#title + 8, math.floor(canvas_width / 2))
  local title_end = draw_title_box(write_text, 4, title .. string.rep(' ', panel_end - #title - 8))
  local right = canvas_width - 9
  write_text(right + 1, 1, ('▁'):rep(canvas_width - right))
  write_text(right, 2, '╱ OPS-01 ▏')
  write_text(right, 3, ('▔'):rep(canvas_width - right + 1))
  -- Paired triangles form each diagonal stripe.
  --  nf-ple-lower_right_triangle U+E0BA;  nf-ple-upper_left_triangle U+E0BC.
  local stride = 4
  local count = math.floor((right - title_end - 2) / stride)
  for i = 1, count do
    local shade = math.floor((i - 1) * (gradient_step_count - 1) / math.max(1, count - 1)) + 1
    write_text(title_end + 1 + (i - 1) * stride, 2, '', 'CosmosHeaderStripe' .. shade)
  end
  draw_fold(write_text)
end

function M.rows(width)
  if width < 65 then
    return {
      {
        type = 'text',
        val = 'CosmOS ' .. release .. ' / POCKET TERMINAL',
        opts = { position = 'center', hl = 'CosmosHeader' },
      },
    }
  end
  local canvas_width = width - 2
  local canvas = {}
  for y = 1, 5 do
    canvas[y] = {}
    for x = 1, canvas_width do
      canvas[y][x] = { ' ', 'Normal' }
    end
  end
  draw_header(create_canvas_text_writer(canvas), canvas_width)
  return require('ui-config.canvas').to_alpha_rows(canvas)
end
return M
