local M = {}

-- Convert screen-cell glyphs and highlight groups to Alpha's byte-indexed rows.
function M.to_alpha_rows(canvas)
  local rows = {}
  for y, cells in ipairs(canvas) do
    local text, spans = '', {}
    -- Each cell is { glyph string, highlight group name }; glyph may be empty for a wide-cell continuation.
    for _, cell in ipairs(cells) do
      local start = #text
      text = text .. cell[1]
      spans[#spans + 1] = { cell[2], start, #text }
    end
    rows[y] = { type = 'text', val = text, opts = { position = 'center', hl = spans } }
  end
  return rows
end

return M
