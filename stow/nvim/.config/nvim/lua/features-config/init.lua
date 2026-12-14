local M = {}

function M.setup(context)
  context.features = {}
  for _, name in ipairs({ 'discord', 'email', 'reader', 'budgeting', 'calculator', 'sms' }) do
    context.features[name] = vim.env['COSMOS_ENABLE_' .. name:upper()] == '1'
  end
  local path = vim.fn.stdpath('config') .. '/../cosmos/environment'
  if vim.fn.filereadable(path) == 0 then
    return
  end
  for _, line in ipairs(vim.fn.readfile(path)) do
    local name, value = line:match('^COSMOS_ENABLE_([A-Z_]+)=([01])$')
    if name then
      context.features[name:lower()] = value == '1'
    end
  end
end

function M.run(context)
  for name, enabled in pairs(context.features) do
    vim.env['COSMOS_ENABLE_' .. name:upper()] = enabled and '1' or '0'
  end
end

return M
