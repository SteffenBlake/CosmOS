local M = {}

-- Nerd Fonts Powerline Extra glyphs used by the generated emblem:
--  nf-ple-lower_right_triangle U+E0BA;  nf-ple-upper_left_triangle U+E0BC
--  nf-ple-lower_left_triangle U+E0B8;  nf-ple-upper_right_triangle U+E0BE
-- Emblem coordinates are one-based within its ten-column canvas.
local emblem = {
  { column = 3, row = 1, glyph = '', highlight = 'CosmosEmblem' },
  { column = 4, row = 1, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 5, row = 1, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 6, row = 1, glyph = '█', highlight = 'CosmosEmblemInverse' },
  { column = 2, row = 2, glyph = '', highlight = 'CosmosEmblem' },
  { column = 3, row = 2, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 4, row = 2, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 5, row = 2, glyph = '█', highlight = 'CosmosEmblemInverse' },
  { column = 6, row = 2, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 7, row = 2, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 8, row = 2, glyph = '', highlight = 'CosmosEmblem' },
  { column = 2, row = 3, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 3, row = 3, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 4, row = 3, glyph = '', highlight = 'CosmosEmblem' },
  { column = 6, row = 3, glyph = '', highlight = 'CosmosEmblem' },
  { column = 7, row = 3, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 8, row = 3, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 9, row = 3, glyph = '█', highlight = 'CosmosEmblemInverse' },
  { column = 3, row = 4, glyph = '█', highlight = 'CosmosEmblemInverse' },
  { column = 4, row = 4, glyph = '█', highlight = 'CosmosEmblemInverse' },
  { column = 5, row = 4, glyph = '', highlight = 'CosmosEmblem' },
  { column = 6, row = 4, glyph = '█', highlight = 'CosmosEmblem' },
  { column = 7, row = 4, glyph = '', highlight = 'CosmosEmblemInverse' },
  { column = 8, row = 4, glyph = '█', highlight = 'CosmosEmblemInverse' },
}
local wordmark = {
  [=[   ______                     ____  _____]=],
  [=[  / ____/___  _________ ___  / __ \/ ___/]=],
  [=[ / /   / __ \/ ___/ __ `__ \/ / / /\__ \]=],
  [=[/ /___/ /_/ (__  ) / / / / / /_/ /___/ /]=],
  [=[\____/\____/____/_/ /_/ /_/\____//____/]=],
}

function M.register_highlights()
  local accent = vim.api.nvim_get_hl(0, { name = 'DiagnosticError', link = false }).fg
    or vim.api.nvim_get_hl(0, { name = 'Special', link = false }).fg
  vim.api.nvim_set_hl(0, 'CosmosEmblem', { fg = accent, bg = 'bg' })
  vim.api.nvim_set_hl(0, 'CosmosEmblemInverse', { fg = 'bg', bg = accent })
  vim.api.nvim_set_hl(0, 'CosmosWordmark', { link = 'Special' })
end
local function emblem_row_cells(y)
  local characters, groups = {}, {}
  for x = 0, 9 do
    characters[x + 1] = ' '
    groups[x + 1] = 'Normal'
  end
  for _, cell in ipairs(emblem) do
    if cell.row == y then
      characters[cell.column] = cell.glyph
      groups[cell.column] = cell.highlight
    end
  end
  return characters, groups
end

function M.rows()
  local rows = {}
  local width = 0
  for _, row in ipairs(wordmark) do
    width = math.max(width, 10 + vim.fn.strdisplaywidth(row))
  end
  for y = 0, 4 do
    local chars, groups = emblem_row_cells(y)
    local text, spans = '', {}
    for x = 1, 10 do
      local start = #text
      text = text .. chars[x]
      spans[#spans + 1] = { groups[x], start, #text }
    end
    spans[#spans + 1] = { 'CosmosWordmark', #text, -1 }
    text = text .. (wordmark[y + 1] or '')
    -- Alpha centers each text row independently: pad to one shared canvas width.
    text = text .. string.rep(' ', width - vim.fn.strdisplaywidth(text))
    rows[#rows + 1] = { type = 'text', val = text, opts = { position = 'center', hl = spans } }
  end
  return rows
end
return M
