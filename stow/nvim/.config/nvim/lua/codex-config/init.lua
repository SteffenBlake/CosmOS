local M = {}
local buffer
local job
local previous_window
local previous_buffer
local previous_was_dashboard
local function valid_buffer(buf)
  return buf and vim.api.nvim_buf_is_valid(buf)
end
local function windows_displaying_buffer(buf)
  local result = {}
  if not valid_buffer(buf) then
    return result
  end
  for _, win in ipairs(vim.api.nvim_list_wins()) do
    if vim.api.nvim_win_get_buf(win) == buf then
      result[#result + 1] = win
    end
  end
  return result
end
local function restore_previous_buffer_or_dashboard(win)
  if valid_buffer(previous_buffer) then
    vim.api.nvim_win_set_buf(win, previous_buffer)
    return
  end
  vim.api.nvim_set_current_win(win)
  if previous_was_dashboard then
    vim.cmd.Alpha()
  else
    vim.cmd.enew()
  end
end
local function count_normal_windows(tab)
  local count = 0
  for _, window in ipairs(vim.api.nvim_tabpage_list_wins(tab)) do
    if vim.api.nvim_win_get_config(window).relative == '' then
      count = count + 1
    end
  end
  return count
end

local function hide_session_windows(buf)
  local focused = vim.api.nvim_get_current_buf() == buf
  for _, win in ipairs(windows_displaying_buffer(buf)) do
    local tab = vim.api.nvim_win_get_tabpage(win)
    local normal_windows = count_normal_windows(tab)
    if normal_windows > 1 then
      vim.api.nvim_win_close(win, true)
    else
      restore_previous_buffer_or_dashboard(win)
    end
  end
  if focused and previous_window and vim.api.nvim_win_is_valid(previous_window) then
    vim.api.nvim_set_current_win(previous_window)
  end
end
local function is_session_process_running()
  return valid_buffer(buffer) and job and vim.fn.jobwait({ job }, 0)[1] == -1
end
local function finish_session(session_buffer, code)
  if buffer ~= session_buffer then
    return
  end
  -- A process exit ends the session, whether its panel is shown or hidden.
  hide_session_windows(session_buffer)
  buffer, job = nil, nil
  if valid_buffer(session_buffer) then
    vim.api.nvim_buf_delete(session_buffer, { force = true })
  end
  if code ~= 0 and code ~= 130 then
    vim.notify('Codex exited with status ' .. code, vim.log.levels.WARN)
  end
end

local function create_session_exit_handler(session_buffer)
  local function on_exit(_, code)
    finish_session(session_buffer, code)
  end
  return vim.schedule_wrap(on_exit)
end

local function start_session(session_buffer, options)
  return vim.fn.termopen(options.command, {
    on_exit = create_session_exit_handler(session_buffer),
  })
end

local function open_session_panel(options)
  previous_window = vim.api.nvim_get_current_win()
  previous_buffer = vim.api.nvim_get_current_buf()
  previous_was_dashboard = vim.bo.filetype == 'alpha'
  vim.cmd('botright vsplit')
  local panel = vim.api.nvim_get_current_win()
  vim.api.nvim_win_set_width(panel, math.max(1, math.floor(vim.o.columns * options.width_fraction)))
  vim.wo[panel].winfixwidth = true
  return panel
end

local function create_session_buffer()
  buffer = vim.api.nvim_create_buf(false, true)
  vim.bo[buffer].bufhidden = 'hide'
  vim.b[buffer].cosmos_application = 'Codex'
end

function M.toggle(options)
  if #windows_displaying_buffer(buffer) > 0 then
    vim.cmd.stopinsert()
    hide_session_windows(buffer)
    return
  end
  if not is_session_process_running() then
    if valid_buffer(buffer) then
      vim.api.nvim_buf_delete(buffer, { force = true })
    end
    buffer, job = nil, nil
    if vim.fn.executable(options.command[1]) ~= 1 then
      vim.notify('Codex CLI is not installed. Run cosmos apply.', vim.log.levels.ERROR)
      return
    end
  end
  local panel = open_session_panel(options)
  local needs_session_buffer = not valid_buffer(buffer)
  if needs_session_buffer then
    create_session_buffer()
  end
  vim.api.nvim_win_set_buf(panel, buffer)
  vim.o.laststatus = 3
  if needs_session_buffer then
    job = start_session(buffer, options)
    if job <= 0 then
      hide_session_windows(buffer)
      vim.api.nvim_buf_delete(buffer, { force = true })
      buffer, job = nil, nil
      vim.notify('Could not start Codex CLI', vim.log.levels.ERROR)
      return
    end
  end
  vim.cmd.startinsert()
end
function M.setup(context)
  context.codex = { command = { 'codex' }, width_fraction = 0.4 }
  table.insert(context.which_key.mappings, {
    '<leader>ct',
    function()
      M.toggle(context.codex)
    end,
    desc = '[t]oggle',
  })
end

-- The panel consumes its context settings when the user toggles it.
function M.run(_) end
return M
