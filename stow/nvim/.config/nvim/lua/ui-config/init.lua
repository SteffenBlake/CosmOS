local M = {}

local sections = {
  require('ui-config.telescope-config'),
  require('ui-config.nvim-tree-config'),
  require('ui-config.scrollbar-config'),
  require('ui-config.lualine-config'),
  require('ui-config.motion'),
  require('ui-config.splash'),
}

function M.setup(context)
  for _, section in ipairs(sections) do
    section.setup(context)
  end
  context.ui = { yank_highlight = { higroup = 'IncSearch', timeout = 200 } }
  table.insert(context.which_key.mappings, { '<leader>h', '<cmd>Alpha<CR>', desc = '[h]ome' })
end

function M.run(context)
  for _, section in ipairs(sections) do
    section.run(context)
  end
  vim.api.nvim_create_autocmd('TextYankPost', {
    group = vim.api.nvim_create_augroup('CosmosYankHighlight', { clear = true }),
    callback = function()
      vim.highlight.on_yank(context.ui.yank_highlight)
    end,
  })
end

return M
