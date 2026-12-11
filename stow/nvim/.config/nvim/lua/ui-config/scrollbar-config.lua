local M = {}

function M.setup(context)
  table.insert(context.lazy, {
    'lewis6991/gitsigns.nvim',
    name = 'gitsigns.nvim',
    lazy = false,
  })
  table.insert(context.lazy, {
    'petertriho/nvim-scrollbar',
    name = 'nvim-scrollbar',
    lazy = false,
    dependencies = { 'gitsigns.nvim' },
  })
  context.gitsigns = {
    signs = {
      add = { text = '+' },
      change = { text = '~' },
      delete = { text = '_' },
      topdelete = { text = '‾' },
      changedelete = { text = '~' },
    },
  }
  context.editor.options.signcolumn = 'yes'
  context.scrollbar = {
    scrollbar = {
      thumb = {
        text = '┃',
        blend = 100,
        highlight = 'Comment',
        hide_if_all_visible = true,
      },
    },
    marks = {
      Cursor = { text = '█', highlight = 'Title' },
      GitAdd = { text = '▌' },
      GitChange = { text = '▌' },
      GitDelete = { text = '▁' },
    },
    exclude = {
      buftypes = { 'terminal', 'nofile', 'prompt', 'quickfix' },
      filetypes = { 'alpha', 'NvimTree', 'TelescopePrompt', 'TelescopeResults', 'lazy', 'which-key' },
    },
    providers = { gitsigns = true },
  }
end

function M.run(context)
  require('gitsigns').setup(context.gitsigns)
  require('scrollbar').setup(context.scrollbar)
end

return M
