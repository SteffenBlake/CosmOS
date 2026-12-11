local M = {}

function M.setup(context)
  context.lazy = {}
  context.lazy_options = {
    install = { missing = true },
    checker = { enabled = false },
    change_detection = { enabled = false },
    headless = { process = false, task = false, log = true },
    lockfile = vim.fn.stdpath('state') .. '/lazy-lock.json',
  }
  context.lazy_bootstrap = {
    path = vim.fn.stdpath('data') .. '/lazy/lazy.nvim',
    url = 'https://github.com/folke/lazy.nvim.git',
  }
end

function M.run(context)
  local bootstrap = context.lazy_bootstrap
  if not vim.uv.fs_stat(bootstrap.path) then
    local output = vim.fn.system({
      'git',
      'clone',
      '--filter=blob:none',
      '--branch=stable',
      bootstrap.url,
      bootstrap.path,
    })
    if vim.v.shell_error ~= 0 then
      error('Failed to install lazy.nvim:\n' .. output)
    end
  end
  vim.opt.rtp:prepend(bootstrap.path)
  vim.fn.mkdir(vim.fn.fnamemodify(context.lazy_options.lockfile, ':h'), 'p')
  require('lazy').setup(context.lazy, context.lazy_options)
end

return M
