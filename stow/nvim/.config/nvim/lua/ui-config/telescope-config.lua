local M = {}
local function find_recent_files()
  require('telescope.builtin').oldfiles()
end

local function search_current_buffer()
  require('telescope.builtin').current_buffer_fuzzy_find()
end

local function find_files_in_cwd()
  require('telescope.builtin').find_files({ cwd = vim.fn.getcwd() })
end

local function find_open_buffers()
  require('telescope.builtin').buffers()
end

function M.setup(context)
  for _, repository in ipairs({ 'nvim-lua/plenary.nvim', 'nvim-telescope/telescope-ui-select.nvim' }) do
    table.insert(context.lazy, { repository, lazy = true })
  end
  table.insert(context.lazy, { 'nvim-telescope/telescope-fzf-native.nvim', build = 'make', lazy = true })
  table.insert(context.lazy, {
    'nvim-telescope/telescope.nvim',
    name = 'telescope.nvim',
    lazy = false,
    dependencies = { 'plenary.nvim', 'nvim-web-devicons', 'telescope-ui-select.nvim', 'telescope-fzf-native.nvim' },
  })
  context.telescope = {
    defaults = {
      layout_strategy = 'vertical',
      layout_config = {
        vertical = { width = 0.95, height = 0.95, preview_cutoff = 1, prompt_position = 'top' },
      },
      mappings = { i = { ['<C-u>'] = false, ['<C-d>'] = false } },
    },
    extensions = {
      ['ui-select'] = function()
        return require('telescope.themes').get_dropdown({})
      end,
    },
  }
  for _, mapping in ipairs({
    {
      '<leader>fh',
      find_recent_files,
      desc = 'File [h]istory',
    },
    {
      '<leader>fr',
      search_current_buffer,
      desc = 'G[r]ep current buffer',
    },
    {
      '<leader>fs',
      find_files_in_cwd,
      desc = '[s]earch files in CWD',
    },
    {
      '<leader>fb',
      find_open_buffers,
      desc = 'Open [b]uffers',
    },
  }) do
    table.insert(context.which_key.mappings, mapping)
  end
end

function M.run(context)
  local telescope = require('telescope')
  local options = vim.deepcopy(context.telescope)
  for name, extension in pairs(options.extensions) do
    if type(extension) == 'function' then
      options.extensions[name] = extension()
    end
  end
  telescope.setup(options)
  telescope.load_extension('fzf')
  telescope.load_extension('ui-select')
end
return M
