local M = {}
-- 工力 (craft power) rendered as terminal lettering.
local art = {
  '            %',
  '  %########@@#    #@@#',
  "  '   %@@#     @@@@@@@@@@@@",
  '      %@@#        %@%  @@@',
  '      %@@#       #@@#  @@@',
  " #####%@@##%@%  #@@' %%@@%",
  "  '            @#    #@%#",
}
function M.draw(width, stroke)
  if width < 120 then
    return
  end
  for i, line in ipairs(art) do
    stroke(4, 18 + i, line, 'CosmosHeader')
  end
  -- Labels sit alongside the seven-row mark to leave the status bar clear.
  stroke(33, 23, 'OPS MODE', 'CosmosHeader')
  -- nf-fa-square U+F0C8
  local online_marker = require('ui-config.motion').online and '' or ' '
  stroke(33, 24, 'ONLINE ' .. online_marker, 'CosmosHeader')
end
return M
