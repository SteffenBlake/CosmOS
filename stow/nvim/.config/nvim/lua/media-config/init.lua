local M = {}

local function toggle_zen()
  require('snacks').zen()
end

local function play_video(path)
  if not path or path == '' then
    return
  end
  vim.fn.jobstart({ 'mpv', '--', vim.fn.expand(path) }, { detach = true })
end

local function play_audio(path)
  if not path or path == '' then
    return
  end
  require('ui-config.terminal').open('Audio', { 'mpv', '--no-video', '--', vim.fn.expand(path) })
end

local function choose_video()
  vim.ui.input({ prompt = 'Video file or URL: ', completion = 'file' }, play_video)
end

local function choose_audio()
  vim.ui.input({ prompt = 'Audio file or URL: ', completion = 'file' }, play_audio)
end

function M.setup(context)
  context.snacks = {
    image = { enabled = true },
    zen = { enabled = true, toggles = { dim = false, git_signs = false } },
  }
  table.insert(context.lazy, { 'folke/snacks.nvim', name = 'snacks.nvim', lazy = false, priority = 1000 })
  table.insert(context.which_key.mappings, { '<leader>pz', toggle_zen, desc = '[z]en writing' })
  table.insert(context.which_key.mappings, { '<leader>av', choose_video, desc = '[v]ideo' })
  table.insert(context.which_key.mappings, { '<leader>aa', choose_audio, desc = '[a]udio player' })
end

function M.run(context)
  require('snacks').setup(context.snacks)
end

return M
