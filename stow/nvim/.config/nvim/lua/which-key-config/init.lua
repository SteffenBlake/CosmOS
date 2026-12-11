local M = {}

function M.setup(context)
  table.insert(context.lazy, {
    'folke/which-key.nvim',
    name = 'which-key.nvim',
    lazy = false,
  })
  context.which_key = {
    options = { delay = 0, triggers = { { '<leader>', mode = 'n' } } },
    mappings = {
      { '<leader>s', group = '[s]ystem' },
      { '<leader>f', group = '[f]iles' },
      { '<leader>c', group = '[c]odex' },
      { '<leader>p', group = '[p]rose' },
      { '<leader>a', group = '[a]pplications' },
    },
  }
end

function M.run(context)
  local which_key = require('which-key')
  which_key.setup(context.which_key.options)
  which_key.add(context.which_key.mappings)
end

return M
