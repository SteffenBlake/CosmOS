local M = {}
function M.setup(context)
  context.editor.globals.loaded_netrw = 1
  context.editor.globals.loaded_netrwPlugin = 1
  table.insert(context.lazy, {
    'nvim-tree/nvim-web-devicons',
    name = 'nvim-web-devicons',
    lazy = true,
  })
  table.insert(context.lazy, {
    'nvim-tree/nvim-tree.lua',
    name = 'nvim-tree.lua',
    lazy = false,
    dependencies = { 'nvim-web-devicons' },
  })
  context.nvim_tree = {
    sort = { sorter = 'case_sensitive' },
    view = { width = 30 },
    renderer = { group_empty = true },
    filters = { dotfiles = true },
    sync_root_with_cwd = true,
    update_focused_file = { enable = true, update_root = false },
  }
  table.insert(context.which_key.mappings, {
    '<leader>ft',
    function()
      require('nvim-tree.api').tree.toggle()
    end,
    desc = '[t]oggle file tree',
  })
end

function M.run(context)
  require('nvim-tree').setup(context.nvim_tree)
  local api = require('nvim-tree.api')
  api.events.subscribe(api.events.Event.FileCreated, function(file)
    vim.api.nvim_cmd({ cmd = 'edit', args = { file.fname } }, {})
  end)
end
return M
