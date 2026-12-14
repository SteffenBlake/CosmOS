local M = {}
local actions = {
  { key = 'p', desc = '[p]ackages', command = { 'sudo', 'aptitude' } },
  { key = 'c', desc = '[c]onfig', command = { 'cosmos', 'config' } },
  { key = 'a', desc = '[a]pply config', command = { 'cosmos', 'apply' } },
  { key = 'v', desc = '[v]ersion', command = { 'cosmos', 'version' } },
  { key = 'w', desc = '[w]i-Fi', command = { 'nmtui' } },
  { key = 't', desc = '[t]est hardware', command = { 'cosmos', 'test' } },
  { key = 'o', desc = '[o]penVPN toggle', command = { 'cosmos', 'vpn' } },
  { key = 'm', desc = 'Audio [m]ixer', command = { 'alsamixer' } },
  { key = 's', desc = '[s]hutdown', command = { 'cosmos', 'shutdown' } },
  { key = 'r', desc = '[r]eboot', command = { 'cosmos', 'reboot' } },
}
local function create_action_mapping(action)
  local function open_action()
    require('ui-config.terminal').open(action.desc:gsub('[%[%]]', ''), action.command, { hold = true })
  end
  return { '<leader>s' .. action.key, open_action, desc = action.desc }
end

function M.setup(context)
  context.system = { actions = vim.deepcopy(actions) }
  for _, action in ipairs(context.system.actions) do
    table.insert(context.which_key.mappings, create_action_mapping(action))
  end
end

-- System actions are consumed by which-key; their commands run when selected.
function M.run(_) end
return M
