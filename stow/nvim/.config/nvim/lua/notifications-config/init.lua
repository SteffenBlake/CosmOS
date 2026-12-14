local M = {}
local history = {}
local active_session_path
local socket_path
local previous_session

local function redraw()
  require('ui-config.lualine-config').refresh_statusline_and_dashboard()
end

local function load_history(result)
  if result.code ~= 0 then
    return
  end
  history = vim.json.decode(result.stdout)
  redraw()
end

function M.refresh()
  vim.system({ 'cosmos-notifications', 'history' }, { text = true }, vim.schedule_wrap(load_history))
end

function M.receive(notification)
  require('notify')(notification.body, vim.log.levels.INFO, { title = notification.summary })
  M.refresh()
  return true
end

function M.unread_count()
  local unread = 0
  for _, record in ipairs(history) do
    unread = unread + (record.unread == 1 and 1 or 0)
  end
  return unread
end

function M.home_lines()
  local lines = {}
  for index = 1, math.min(3, #history) do
    local record = history[index]
    local text = record.app .. ': ' .. record.summary
    table.insert(lines, vim.fn.strcharpart(text:gsub('[\r\n]', ' '), 0, 55))
  end
  return lines
end

function M.status()
  return 'Notifications: ' .. M.unread_count()
end

local function mark_read(record)
  vim.system({ 'cosmos-notifications', 'read', tostring(record.id) }, {}, vim.schedule_wrap(M.refresh))
  require('notify')(record.body, vim.log.levels.INFO, { title = record.summary, timeout = false })
end

local function open_selected_notification(buffer)
  local selection = require('telescope.actions.state').get_selected_entry()
  require('telescope.actions').close(buffer)
  if selection then
    mark_read(selection.value)
  end
end

local function attach_history_mappings(buffer)
  require('telescope.actions').select_default:replace(function()
    open_selected_notification(buffer)
  end)
  return true
end

local function notification_entry(record)
  local display = string.format('%s %s — %s', record.unread == 1 and '*' or ' ', record.app, record.summary)
  return { value = record, display = display, ordinal = display .. ' ' .. record.body }
end

function M.show_history()
  require('telescope.pickers').new({}, {
    prompt_title = 'Notification history',
    finder = require('telescope.finders').new_table({ results = history, entry_maker = notification_entry }),
    sorter = require('telescope.config').values.generic_sorter({}),
    attach_mappings = attach_history_mappings,
  }):find()
end

local function activate_session()
  vim.fn.writefile({ socket_path }, active_session_path)
  M.refresh()
end

local function close_session()
  if vim.fn.filereadable(active_session_path) == 0 then
    return
  end
  if vim.fn.readfile(active_session_path)[1] ~= socket_path then
    return
  end
  if previous_session and vim.uv.fs_stat(previous_session) then
    vim.fn.writefile({ previous_session }, active_session_path)
  else
    vim.fn.delete(active_session_path)
  end
end

function M.setup(context)
  context.notifications = { notify = { stages = 'static', timeout = 5000, background_colour = 'Normal' } }
  table.insert(context.lazy, { 'rcarriga/nvim-notify', name = 'nvim-notify', lazy = false })
  table.insert(context.which_key.mappings, { '<leader>sn', M.show_history, desc = '[n]otification history' })
end

function M.run(context)
  require('notify').setup(context.notifications.notify)
  vim.notify = require('notify')
  local runtime_directory = vim.env.XDG_RUNTIME_DIR
  if not runtime_directory then
    return
  end
  vim.fn.mkdir(runtime_directory .. '/cosmos', 'p', '0700')
  active_session_path = runtime_directory .. '/cosmos/active-nvim'
  if vim.fn.filereadable(active_session_path) == 1 then
    previous_session = vim.fn.readfile(active_session_path)[1]
  end
  socket_path = runtime_directory .. '/cosmos/nvim-' .. vim.fn.getpid() .. '.sock'
  vim.fn.serverstart(socket_path)
  local group = vim.api.nvim_create_augroup('CosmosNotifications', { clear = true })
  vim.api.nvim_create_autocmd('FocusGained', { group = group, callback = activate_session })
  vim.api.nvim_create_autocmd('VimLeavePre', { group = group, callback = close_session })
  activate_session()
end

return M
