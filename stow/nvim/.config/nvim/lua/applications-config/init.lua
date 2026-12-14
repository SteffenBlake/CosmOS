local M = {}
local applications = {
  { flag = 'discord', key = 'd', name = '[d]iscord', command = { 'discordo' } },
  { flag = 'email', key = 'e', name = '[e]mail', command = { 'aerc' } },
  { flag = 'budgeting', key = 'b', name = '[b]udgeting', command = { 'hledger-textual' } },
  { flag = 'calculator', key = 'c', name = '[c]alculator', command = { 'numbat' } },
}
local function prepare_budgeting_journal_and_environment()
  local data_home = vim.env.XDG_DATA_HOME or (vim.env.HOME .. '/.local/share')
  local journal = vim.env.LEDGER_FILE or (data_home .. '/cosmos/budget.journal')
  vim.fn.mkdir(vim.fn.fnamemodify(journal, ':h'), 'p')
  if vim.fn.filereadable(journal) == 0 then
    vim.fn.writefile({}, journal)
  end
  return { env = { LEDGER_FILE = journal } }
end

local function open_application(app)
  local options
  if app.flag == 'budgeting' then
    options = prepare_budgeting_journal_and_environment()
  end
  require('ui-config.terminal').open(app.flag, app.command, options)
end

local function application_mapping(app)
  return {
    '<leader>a' .. app.key,
    function()
      open_application(app)
    end,
    desc = app.name,
  }
end

local function open_lazygit()
  require('ui-config.terminal').open('Lazygit', { 'lazygit' })
end

local function open_shell()
  require('ui-config.terminal').open('Shell', { vim.o.shell }, { split = true })
end

function M.setup(context)
  context.reader = { zen_mode = true }
  context.ledger = {}
  if context.features.budgeting then
    table.insert(context.lazy, { 'falsycat/ledger.nvim', lazy = false })
  end
  if context.features.reader then
    table.insert(context.lazy, {
      'Sang-it/reader.nvim',
      name = 'reader.nvim',
      lazy = false,
    })
  end
  local mappings = {
    {
      '<leader>ag',
      open_lazygit,
      desc = 'Lazy[g]it',
    },
    {
      '<leader>at',
      open_shell,
      desc = '[t]erminal',
    },
  }
  for _, mapping in ipairs(mappings) do
    table.insert(context.which_key.mappings, mapping)
  end
  for _, app in ipairs(applications) do
    if context.features[app.flag] then
      table.insert(context.which_key.mappings, application_mapping(app))
    end
  end
end

function M.run(context)
  if context.features.budgeting then
    require('ledger').setup(context.ledger)
  end
  if context.features.reader then
    require('reader').setup(context.reader)
  end
end
return M
