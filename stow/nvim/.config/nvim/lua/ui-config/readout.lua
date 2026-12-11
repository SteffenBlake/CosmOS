local M = {}
-- Fictional startup telemetry for the dashboard.
M.channels = {
  'Signal lattice',
  'Ghost bus',
  'Phase cache',
  'Neural link',
  'Cipher mesh',
  'Echo buffer',
  '軌道 uplink',
  '電脳 core',
  'Night protocol',
}
function M.draw(stroke)
  for i, label in ipairs(M.channels) do
    local dots = ('.'):rep(18 - vim.fn.strdisplaywidth(label))
    local indicator = require('ui-config.motion').pending[i] and '[..]' or '[OK]'
    stroke(4, 5 + i, '> ' .. label .. ' ' .. dots .. ' ' .. indicator, 'CosmosHeaderStripe16')
  end
  stroke(4, 16, '> CosmOS // 覚醒 ONLINE', 'CosmosHeader')
end
return M
