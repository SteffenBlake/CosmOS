local M = {}
local options
local history_path

local function read_history()
  if vim.fn.filereadable(history_path) == 0 then
    return {}
  end
  return vim.json.decode(table.concat(vim.fn.readfile(history_path), '\n'))
end

local function remember_project(directory)
  local path = vim.fs.normalize(directory)
  local history = read_history()
  history[path] = os.time()
  vim.fn.mkdir(vim.fs.dirname(history_path), 'p')
  vim.fn.writefile({ vim.json.encode(history) }, history_path)
end

local function remember_current_project()
  local project = vim.fs.root(vim.fn.getcwd(), '.git')
  if project then
    remember_project(project)
  end
end

local function open_project(directory)
  vim.api.nvim_set_current_dir(directory)
  remember_project(directory)
  require('telescope.builtin').find_files({ cwd = directory })
end

local function scan_project_root(root, projects)
  local directory = vim.fn.expand(root)
  if vim.fn.isdirectory(directory) == 0 then
    return
  end
  for name, kind in vim.fs.dir(directory) do
    local path = vim.fs.joinpath(directory, name)
    if kind == 'directory' and vim.uv.fs_stat(path .. '/.git') then
      projects[path] = projects[path] or 0
    end
  end
end

local function discover_projects()
  local projects = read_history()
  for _, root in ipairs(options.roots) do
    scan_project_root(root, projects)
  end
  local directories = vim.tbl_keys(projects)
  table.sort(directories, function(left, right)
    return projects[left] > projects[right] or (projects[left] == projects[right] and left < right)
  end)
  return vim.tbl_filter(function(directory)
    return vim.fn.isdirectory(directory) == 1
  end, directories)
end

local function open_selected_project(buffer)
  local selection = require('telescope.actions.state').get_selected_entry()
  require('telescope.actions').close(buffer)
  if selection then
    open_project(selection.value)
  end
end

local function attach_project_mappings(buffer)
  require('telescope.actions').select_default:replace(function()
    open_selected_project(buffer)
  end)
  return true
end

local function select_project()
  require('telescope.pickers').new({}, {
    prompt_title = 'Projects',
    finder = require('telescope.finders').new_table({ results = discover_projects() }),
    sorter = require('telescope.config').values.generic_sorter({}),
    attach_mappings = attach_project_mappings,
  }):find()
end

local function add_project()
  vim.ui.input({ prompt = 'Project directory: ', completion = 'dir' }, function(path)
    if path and vim.fn.isdirectory(vim.fn.expand(path)) == 1 then
      open_project(vim.fn.fnamemodify(vim.fn.expand(path), ':p'))
    end
  end)
end

function M.setup(context)
  context.projects = { roots = { '~', '~/Projects' } }
  table.insert(context.which_key.mappings, { '<leader>fo', select_project, desc = '[o]pen project' })
  table.insert(context.which_key.mappings, { '<leader>fa', add_project, desc = '[a]dd project' })
end

function M.run(context)
  options = context.projects
  history_path = vim.fn.stdpath('state') .. '/cosmos/projects.json'
  vim.api.nvim_create_autocmd({ 'DirChanged', 'VimLeavePre' }, {
    group = vim.api.nvim_create_augroup('CosmosProjects', { clear = true }),
    callback = remember_current_project,
  })
  remember_current_project()
end

return M
