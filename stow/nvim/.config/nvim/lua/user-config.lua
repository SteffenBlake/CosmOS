local M = {}
local custom = {}

function M.setup(context)
  local config_home = vim.env.XDG_CONFIG_HOME or (vim.env.HOME .. '/.config')
  local path = config_home .. '/cosmos/nvim.lua'
  if vim.fn.filereadable(path) == 0 then
    return
  end
  custom = dofile(path)
  assert(type(custom) == 'table', path .. ' must return a configuration module')
  if custom.setup then
    custom.setup(context)
  end
end

function M.run(context)
  if custom.run then
    custom.run(context)
  end
end

return M
