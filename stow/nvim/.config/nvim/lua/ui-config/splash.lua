local M = {}
local brand = require('ui-config.brand')
local header = require('ui-config.header')
local function place_rows(width, height)
  local rows = {}
  for _ = 1, height do
    rows[#rows + 1] = { type = 'text', val = ' ' }
  end
  for i, row in ipairs(header.rows(width)) do
    rows[i] = row
  end
  local logo = width >= 52 and brand.rows()
    or {
      { type = 'text', val = 'CosmOS', opts = { position = 'center', hl = 'Special' } },
    }
  local top = math.max(1, math.floor((height - 8) / 2))
  for i, row in ipairs(logo) do
    rows[top + i - 1] = row
  end
  local action_row = math.max(top + #logo + 1, math.floor(height * 0.7))
  rows[action_row] = {
    type = 'text',
    val = 'Press [Space] to begin',
    opts = { position = 'center', hl = 'Special' },
  }
  local history_row = action_row + 1
  for _, text in ipairs(require('notifications-config').home_lines()) do
    if history_row >= height - 7 then
      break
    end
    rows[history_row] = { type = 'text', val = text, opts = { position = 'center', hl = 'Comment' } }
    history_row = history_row + 1
  end
  rows[math.max(1, height - 7)] = {
    type = 'text',
    val = require('notifications-config').status() .. ' — Space S N for history',
    opts = { position = 'center', hl = 'Comment' },
  }
  local framed = width >= 80 and height >= 27
  local bar_width = framed and width - 8 or width
  for i, row in ipairs(require('ui-config.lualine-config').framed_dashboard_rows(bar_width)) do
    rows[height - (framed and 4 or 3) + i] = row
  end
  return rows
end

local function highlight_at_byte(highlights, byte)
  if type(highlights) ~= 'table' then
    return highlights or 'Normal'
  end
  local group = 'Normal'
  for _, span in ipairs(highlights) do
    if byte >= span[2] and (span[3] == -1 or byte < span[3]) then
      group = span[1]
    end
  end
  return group
end

local function write_character_cells(cells, column, character, highlight)
  local character_width = vim.fn.strdisplaywidth(character)
  cells[column] = { character, highlight }
  for offset = 1, character_width - 1 do
    cells[column + offset] = { '', highlight }
  end
  return column + character_width
end

local function row_cells(row, width)
  local text = row.val or ' '
  local padding = math.max(0, math.floor((width - vim.fn.strdisplaywidth(text)) / 2))
  local cells, byte_offset = {}, 0
  for column = 1, width do
    cells[column] = { ' ', 'Normal' }
  end
  local column = padding + 1
  for index = 0, vim.fn.strchars(text, true) - 1 do
    local character = vim.fn.strcharpart(text, index, 1, true)
    if column + vim.fn.strdisplaywidth(character) - 1 > width then
      break
    end
    local highlight = highlight_at_byte(row.opts and row.opts.hl, byte_offset)
    column = write_character_cells(cells, column, character, highlight)
    byte_offset = byte_offset + #character
  end
  return cells
end

local function create_canvas(rows, width)
  local canvas = {}
  for y, row in ipairs(rows) do
    canvas[y] = row_cells(row, width)
  end
  return canvas
end

local function stroke_canvas(canvas, x, y, text, group)
  local highlight = group or 'CosmosHeader'
  for index = 0, vim.fn.strchars(text) - 1 do
    local character = vim.fn.strcharpart(text, index, 1)
    local cell_width = vim.fn.strdisplaywidth(character)
    canvas[y][x] = { character, highlight }
    for offset = 1, cell_width - 1 do
      canvas[y][x + offset] = { '', highlight }
    end
    x = x + cell_width
  end
end

local function canvas_stroke(canvas)
  return function(x, y, text, group)
    stroke_canvas(canvas, x, y, text, group)
  end
end

local function underline_bottom_border(canvas, width, height)
  -- Underline the existing upper-edge rail: both strokes share one cell row.
  local border = vim.api.nvim_get_hl(0, { name = 'CosmosHeader', link = false }).fg
  for x = 4, width - 3 do
    local cell = canvas[height - 1][x]
    local highlight_group = 'CosmosBorderUnder' .. cell[2]
    local highlight_definition = vim.api.nvim_get_hl(0, { name = cell[2], link = false })
    highlight_definition.underline = true
    highlight_definition.sp = border
    vim.api.nvim_set_hl(0, highlight_group, highlight_definition)
    cell[2] = highlight_group
  end
end

local function draw_frame(width, height, stroke)
  -- Edge-facing eighth blocks leave the full cell available for diagonal joins.
  -- The fold ends at the cell's left edge; bridge to the right-hugging rail.
  stroke(2, 6, '╲')
  for y = 7, height - 2 do
    stroke(2, y, '▕')
  end
  for y = 3, height - 2 do
    stroke(width - 1, y, '▏')
  end
  stroke(3, height - 1, '╲')
  stroke(width - 2, height - 1, '╱')
end

local function draw_dashboard_panels(width, stroke)
  -- Both upper panels share rows 5–18, including their lower rails.
  stroke(3, 5, '╲' .. ('▁'):rep(28))
  stroke(32, 6, '╲')
  stroke(32, 17, '╱')
  stroke(3, 18, '╱' .. ('▔'):rep(28))
  require('ui-config.readout').draw(stroke)
  require('ui-config.system').draw(width, stroke)
  require('ui-config.craft').draw(width, stroke)
  require('ui-config.decoration').draw(width, stroke)
end

function M.layout()
  local height = vim.api.nvim_win_get_height(0)
  local width = math.max(12, vim.api.nvim_win_get_width(0))
  local rows = place_rows(width, height)
  if width < 80 or height < 27 then
    return rows
  end
  local canvas = create_canvas(rows, width)
  local stroke = canvas_stroke(canvas)
  underline_bottom_border(canvas, width, height)
  draw_frame(width, height, stroke)
  draw_dashboard_panels(width, stroke)
  return require('ui-config.canvas').to_alpha_rows(canvas)
end

local function redraw_dashboard()
  if vim.bo.filetype == 'alpha' then
    require('alpha').redraw()
  end
end

local function prepare_dashboard_buffer()
  vim.o.laststatus = 0
  local cursor = vim.o.guicursor
  vim.api.nvim_set_hl(0, 'CosmosHiddenCursor', { fg = 'bg', bg = 'bg' })
  vim.o.guicursor = 'a:block-CosmosHiddenCursor'
  vim.api.nvim_create_autocmd('BufLeave', {
    buffer = 0,
    once = true,
    callback = function()
      vim.o.guicursor = cursor
    end,
  })
  vim.schedule(redraw_dashboard)
  vim.opt_local.fillchars:append({ eob = ' ' })
end

local function refresh_dashboard_highlights()
  brand.register_highlights()
  header.register_highlights()
  require('ui-config.decoration').register_highlights()
  vim.schedule(redraw_dashboard)
end

function M.setup(context)
  table.insert(context.lazy, {
    'goolord/alpha-nvim',
    name = 'alpha-nvim',
    lazy = false,
  })
  context.alpha = {
    layout = { { type = 'group', val = M.layout } },
    opts = { margin = 0, keymap = { press = {}, press_queue = {} } },
  }
end

function M.run(context)
  brand.register_highlights()
  header.register_highlights()
  require('ui-config.decoration').register_highlights()
  local group = vim.api.nvim_create_augroup('CosmosSplash', { clear = true })
  vim.api.nvim_create_autocmd('User', {
    group = group,
    pattern = 'AlphaReady',
    callback = prepare_dashboard_buffer,
  })
  require('alpha').setup(context.alpha)
  vim.api.nvim_create_autocmd('ColorScheme', {
    group = group,
    callback = refresh_dashboard_highlights,
  })
end
return M
