local M = {}

local function toggle_spellcheck()
  vim.opt_local.spell = not vim.opt_local.spell:get()
end

local function add_dictionary_word()
  vim.fn.mkdir(vim.fn.fnamemodify(vim.opt.spellfile:get()[1], ':h'), 'p')
  vim.cmd.normal({ 'zg', bang = true })
end

local function enable_spellcheck()
  vim.opt_local.spell = true
end

function M.setup(context)
  table.insert(context.lazy, {
    'dbmrq/vim-ditto',
    name = 'vim-ditto',
    cmd = { 'ToggleDitto', 'DittoOn', 'DittoOff' },
  })
  context.editor.globals.ditto_dir = vim.fn.stdpath('data') .. '/cosmos/ditto'
  context.editor.globals.ditto_mode = 'paragraph'
  context.editor.options.spelllang = 'en_us'
  context.editor.options.spellfile = vim.fn.stdpath('config') .. '/spell/en.utf-8.add'
  context.prose = { filetypes = { 'text', 'markdown', 'mail', 'gitcommit' } }
  for _, mapping in ipairs({
    { '<leader>pr', '<cmd>ToggleDitto<CR>', desc = '[r]epeated words toggle' },
    {
      '<leader>ps',
      toggle_spellcheck,
      desc = '[s]pellcheck toggle',
    },
    { '<leader>pc', 'z=', desc = '[c]orrect spelling' },
    { '<leader>pn', ']s', desc = '[n]ext spelling error' },
    { '<leader>pp', '[s', desc = '[p]revious spelling error' },
    {
      '<leader>pa',
      add_dictionary_word,
      desc = '[a]dd word to dictionary',
    },
  }) do
    table.insert(context.which_key.mappings, mapping)
  end
end

function M.run(context)
  vim.api.nvim_create_autocmd('FileType', {
    group = vim.api.nvim_create_augroup('CosmosProse', { clear = true }),
    pattern = context.prose.filetypes,
    callback = enable_spellcheck,
  })
end

return M
