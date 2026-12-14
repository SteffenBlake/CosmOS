local M = {}
local device_status = require('ui-config.device-status')
local icons = {
  file = '', -- nf-fa-file U+F15B
  branch = '', -- nf-oct-git_branch U+F418
  os = '', -- nf-dev-solidity U+E8A6
}
local function format_cursor_position()
  local line_character_count = vim.fn.strchars(vim.api.nvim_get_current_line())
  local character_column = line_character_count == 0 and 0 or vim.fn.charcol('.')
  return ('L%d/%d|C%d/%d'):format(
    vim.fn.line('.'),
    vim.api.nvim_buf_line_count(0),
    character_column,
    line_character_count
  )
end
local function is_document_buffer()
  return vim.bo.buftype == '' and vim.bo.filetype ~= 'alpha'
end
local function escaped_project_name()
  local buffer_path = vim.api.nvim_buf_get_name(0)
  local search_directory = vim.fn.getcwd()
  if is_document_buffer() and buffer_path ~= '' then
    search_directory = vim.fs.dirname(buffer_path)
  end
  local project_root = vim.fs.root(search_directory, '.git') or vim.fn.getcwd()
  return vim.fs.basename(project_root):gsub('%%', '%%%%')
end
function M.refresh_statusline_and_dashboard()
  require('lualine').refresh({ place = { 'statusline' } })
  if vim.bo.filetype == 'alpha' then
    require('alpha').redraw()
  end
end
local function build_lualine_theme()
  local normal = vim.api.nvim_get_hl(0, { name = 'Normal', link = false })
  local foreground = '#ffffff'
  if normal.fg then
    foreground = ('#%06x'):format(normal.fg)
  end
  local background = '#ffffff'
  if vim.o.background == 'dark' then
    background = '#000000'
  end
  if normal.bg then
    background = ('#%06x'):format(normal.bg)
  end
  local color = { fg = foreground, bg = background }
  local sections = { a = color, b = color, c = color }
  return {
    normal = sections,
    insert = sections,
    visual = sections,
    replace = sections,
    command = sections,
    inactive = sections,
  }
end
local function get_os_icon()
  return icons.os
end

local function format_clock_time()
  return os.date('%I:%M %p')
end

local function update_statusline_visibility()
  vim.o.laststatus = vim.bo.filetype == 'alpha' and 0 or 3
end

function M.setup(context)
  device_status.setup(context)
  table.insert(context.lazy, {
    'nvim-lualine/lualine.nvim',
    name = 'lualine.nvim',
    lazy = false,
  })
  context.lualine = {
    options = {
      theme = build_lualine_theme,
      icons_enabled = false,
      globalstatus = true,
      component_separators = { left = '▕ ▏', right = '▕ ▏' },
      section_separators = { left = '▕ ▏', right = '▕ ▏' },
    },
    sections = {
      lualine_a = {},
      lualine_b = {},
      lualine_c = {
        {
          get_os_icon,
          padding = { left = 1, right = 1 },
        },
        {
          format_clock_time,
        },
        { device_status.status_icons },
        { require('notifications-config').status },
        { escaped_project_name },
        { 'branch', icon = icons.branch, icons_enabled = true },
      },
      lualine_x = {
        {
          'filename',
          cond = is_document_buffer,
          path = 1,
          icon = icons.file,
          icons_enabled = true,
          symbols = { modified = '[+]', readonly = '[RO]', unnamed = '[New document]' },
        },
        { format_cursor_position, cond = is_document_buffer },
      },
      lualine_y = {},
      lualine_z = {},
    },
  }
  context.statusline = { refresh_interval_ms = 10000 }
end

local function create_timer_cleanup_handler(timer)
  return function()
    timer:stop()
    timer:close()
  end
end

local function refresh_device_status_and_dashboard()
  device_status.refresh_connectivity()
  M.refresh_statusline_and_dashboard()
end

function M.run(context)
  device_status.run(context)
  require('lualine').setup(context.lualine)
  vim.o.laststatus = 3
  local group = vim.api.nvim_create_augroup('CosmosStatusline', { clear = true })
  vim.api.nvim_create_autocmd({ 'BufEnter', 'FileType' }, {
    group = group,
    callback = vim.schedule_wrap(update_statusline_visibility),
  })
  local timer = vim.uv.new_timer()
  timer:start(
    (10 - tonumber(os.date('%S')) % 10) * 1000,
    context.statusline.refresh_interval_ms,
    vim.schedule_wrap(refresh_device_status_and_dashboard)
  )
  vim.api.nvim_create_autocmd('VimLeavePre', {
    once = true,
    callback = create_timer_cleanup_handler(timer),
  })
end
local function statusline_highlight_spans(evaluated_statusline, prefix)
  local spans = { { 'Special', 0, -1 } }
  for i, current_highlight_span in ipairs(evaluated_statusline.highlights) do
    local next_highlight_span = evaluated_statusline.highlights[i + 1]
    spans[#spans + 1] = {
      current_highlight_span.group,
      #prefix + current_highlight_span.start,
      next_highlight_span and #prefix + next_highlight_span.start or #prefix + #evaluated_statusline.str,
    }
  end
  return spans
end

local function dashboard_border_rows(width, statusline_text)
  local top, bottom = {}, {}
  for i = 1, width - 4 do
    top[i] = '▁'
    bottom[i] = '▔'
  end
  local search_from_byte = 1
  while true do
    local divider_start_byte, divider_end_byte = statusline_text:find('▕ ▏', search_from_byte, true)
    if not divider_start_byte then
      break
    end
    local gap = vim.fn.strdisplaywidth(statusline_text:sub(1, divider_start_byte - 1)) + 2
    top[gap] = ' '
    bottom[gap] = ' '
    search_from_byte = divider_end_byte + 1
  end
  return top, bottom
end

-- Render lualine's actual components inside the dashboard's three-row outline.
function M.framed_dashboard_rows(width)
  local status = require('lualine').statusline(true) or ''
  local evaluated_statusline = vim.api.nvim_eval_statusline(status, {
    winid = 0,
    maxwidth = width - 4,
    highlights = true,
    fillchar = ' ',
  })
  local prefix = '' -- nf-pl-right_soft_divider U+E0B3
  local spans = statusline_highlight_spans(evaluated_statusline, prefix)
  local top, bottom = dashboard_border_rows(width, evaluated_statusline.str)
  return {
    { type = 'text', val = ' ' .. table.concat(top) .. ' ', opts = { hl = 'Special', position = 'center' } },
    {
      type = 'text',
      val = prefix .. evaluated_statusline.str .. '', -- nf-pl-left_soft_divider U+E0B1
      opts = { hl = spans, position = 'center' },
    },
    { type = 'text', val = ' ' .. table.concat(bottom) .. ' ', opts = { hl = 'Special', position = 'center' } },
  }
end
return M
