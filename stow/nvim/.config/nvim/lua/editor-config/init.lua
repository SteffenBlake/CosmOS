local M = {}

function M.setup(context)
  context.editor = {
    globals = { mapleader = ' ', maplocalleader = ' ' },
    options = {
      termguicolors = true,
      number = false,
      ruler = false,
      wrap = true,
      linebreak = true,
      mouse = 'a',
      undofile = true,
      clipboard = 'unnamedplus',
    },
  }
  local path = vim.fn.stdpath('config') .. '/../cosmos/preferences.lua'
  if vim.fn.filereadable(path) == 1 then
    context.editor.options.background = dofile(path).background
  end
end

function M.run(context)
  for name, value in pairs(context.editor.globals) do
    vim.g[name] = value
  end
  for name, value in pairs(context.editor.options) do
    vim.opt[name] = value
  end
end

return M
