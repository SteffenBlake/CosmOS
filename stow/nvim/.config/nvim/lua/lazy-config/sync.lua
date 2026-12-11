local M = {}

function M.run()
  require('lazy').install({ wait = true, show = false })
  if vim.v.errmsg ~= '' then
    vim.cmd('cquit')
  end
  for name, plugin in pairs(require('lazy.core.config').plugins) do
    if require('lazy.core.plugin').has_errors(plugin) then
      vim.api.nvim_err_writeln('Lazy could not install or build ' .. name)
      vim.cmd('cquit')
    end
  end
end

return M
