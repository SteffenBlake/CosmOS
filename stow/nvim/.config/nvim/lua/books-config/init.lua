local M = {}
local config
local open_catalog

local function run_book_command(arguments, callback)
  local command = vim.list_extend({ 'cosmos-books' }, arguments)
  local function completed(result)
    if result.code ~= 0 then
      vim.notify(result.stderr, vim.log.levels.ERROR)
      return
    end
    callback(vim.json.decode(result.stdout))
  end
  vim.system(command, { text = true, timeout = 120000 }, vim.schedule_wrap(completed))
end

local function open_reader(path)
  vim.api.nvim_cmd({ cmd = 'Reader', args = { path } }, {})
end

local function open_record(record)
  if record.path then
    open_reader(record.path)
  elseif record.kind == 'catalog' then
    open_catalog(record.url)
  else
    run_book_command({ 'download', record.url, record.title }, open_reader)
  end
end

local function show_cover(record)
  if not record.cover or record.cover == '' then
    vim.notify('This catalog entry has no cover.')
    return
  end
  run_book_command({ 'cover', record.cover }, function(path)
    vim.cmd.vsplit(vim.fn.fnameescape(path))
  end)
end

local function book_picker(records, title)
  local actions = require('telescope.actions')
  local state = require('telescope.actions.state')
  local function choose(buffer)
    local selection = state.get_selected_entry()
    actions.close(buffer)
    if selection then
      open_record(selection.value)
    end
  end
  local function preview_cover()
    local selection = state.get_selected_entry()
    if selection then
      show_cover(selection.value)
    end
  end
  local function attach(buffer, map)
    actions.select_default:replace(function()
      choose(buffer)
    end)
    map('i', '<C-p>', preview_cover)
    map('n', '<C-p>', preview_cover)
    return true
  end
  local function entry_maker(record)
    local display = record.title .. ' — ' .. (record.author or '')
    return { value = record, display = display, ordinal = display, record = record }
  end
  local previewer = require('telescope.previewers').new_buffer_previewer({
    define_preview = function(self, entry)
      local record = entry.record
      local text = table.concat({
        record.title, record.author or '', '', record.summary or '', '', 'Ctrl+P: cover preview',
      }, '\n')
      vim.api.nvim_buf_set_lines(self.state.bufnr, 0, -1, false, vim.split(text, '\n', { plain = true }))
    end,
  })
  require('telescope.pickers').new({}, {
    prompt_title = title,
    finder = require('telescope.finders').new_table({ results = records, entry_maker = entry_maker }),
    sorter = require('telescope.config').values.generic_sorter({}),
    previewer = previewer,
    attach_mappings = attach,
  }):find()
end

open_catalog = function(url)
  run_book_command({ 'catalog', url }, function(records)
    book_picker(records, 'OPDS catalog')
  end)
end

local function choose_local_file()
  vim.ui.input({ prompt = 'Book: ', completion = 'file' }, function(path)
    if path and path ~= '' then
      open_reader(vim.fn.expand(path))
    end
  end)
end

local function choose_source_action(choice)
  if choice == 'Local library' then
    run_book_command({ 'library' }, function(records)
      book_picker(records, 'Library')
    end)
  elseif choice == 'Calibre catalog' then
    if config.calibre_url == '' then
      vim.notify('Set the Calibre OPDS URL in cosmos config → Services.', vim.log.levels.WARN)
      return
    end
    open_catalog(config.calibre_url)
  elseif choice == 'Open local file' then
    choose_local_file()
  end
end

local function choose_source()
  vim.ui.select({ 'Local library', 'Calibre catalog', 'Open local file' }, { prompt = 'Reader' }, choose_source_action)
end

function M.setup(context)
  context.books = {}
  if context.features.reader then
    table.insert(context.which_key.mappings, { '<leader>ar', choose_source, desc = '[r]eader' })
  end
end

function M.run(context)
  config = vim.deepcopy(context.books)
  local path = (vim.env.XDG_CONFIG_HOME or (vim.env.HOME .. '/.config')) .. '/cosmos/reader.json'
  if vim.fn.filereadable(path) == 1 then
    config = vim.tbl_extend('keep', config, vim.json.decode(table.concat(vim.fn.readfile(path), '\n')))
  end
  config.calibre_url = config.calibre_url or ''
end

return M
