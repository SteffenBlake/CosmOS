local M = {}

local function restore_parent_window(session)
  if vim.api.nvim_win_is_valid(session.parent_window) then
    vim.api.nvim_set_current_win(session.parent_window)
  end
end

local function restore_window(session)
  if session.options.split and #vim.api.nvim_list_wins() > 1 then
    vim.api.nvim_win_close(session.window, true)
    restore_parent_window(session)
  elseif vim.api.nvim_buf_is_valid(session.previous_buffer) then
    vim.api.nvim_win_set_buf(session.window, session.previous_buffer)
  elseif session.was_dashboard then
    vim.cmd.Alpha()
  else
    vim.cmd.enew()
  end
end

local function close_session(session)
  if not vim.api.nvim_buf_is_valid(session.buffer) then
    return
  end
  if vim.api.nvim_win_is_valid(session.window) and vim.api.nvim_win_get_buf(session.window) == session.buffer then
    vim.api.nvim_set_current_win(session.window)
    vim.cmd.stopinsert()
    restore_window(session)
  end
  vim.api.nvim_buf_delete(session.buffer, { force = true })
end

local function handle_exit(session, code)
  if not vim.api.nvim_buf_is_valid(session.buffer) then
    return
  end
  if code == 0 and not session.options.hold then
    close_session(session)
    return
  end
  if vim.api.nvim_get_current_buf() == session.buffer then
    vim.cmd.stopinsert()
  end
  local function close()
    close_session(session)
  end
  local mapping_options = { buffer = session.buffer, desc = 'Return to Neovim' }
  vim.keymap.set('n', '<CR>', close, mapping_options)
  vim.keymap.set('n', 'q', close, mapping_options)
  vim.notify(
    session.name .. ' exited with status ' .. code .. '. Enter or q returns to Neovim.',
    code == 0 and vim.log.levels.INFO or vim.log.levels.ERROR
  )
end

local function create_terminal_exit_handler(session)
  local function on_exit(_, code)
    handle_exit(session, code)
  end
  return vim.schedule_wrap(on_exit)
end

local function start_terminal(session, argv)
  return vim.fn.termopen(argv, {
    env = session.options.env,
    on_exit = create_terminal_exit_handler(session),
  })
end

function M.open(name, argv, options)
  if vim.fn.executable(argv[1]) ~= 1 then
    vim.notify(name .. ' is not installed. Run cosmos apply.', vim.log.levels.ERROR)
    return
  end
  local session = {
    name = name,
    options = options or {},
    previous_buffer = vim.api.nvim_get_current_buf(),
    window = vim.api.nvim_get_current_win(),
    was_dashboard = vim.bo.filetype == 'alpha',
  }
  session.parent_window = session.window
  if session.options.split then
    vim.cmd('belowright ' .. math.max(5, math.floor(vim.o.lines / 3)) .. 'split')
    session.window = vim.api.nvim_get_current_win()
  end
  session.buffer = vim.api.nvim_create_buf(false, true)
  vim.api.nvim_win_set_buf(session.window, session.buffer)
  vim.bo[session.buffer].bufhidden = 'hide'
  vim.b[session.buffer].cosmos_application = name
  vim.o.laststatus = 3
  if start_terminal(session, argv) <= 0 then
    close_session(session)
    vim.notify('Could not start ' .. name, vim.log.levels.ERROR)
    return
  end
  vim.cmd.startinsert()
end

return M
