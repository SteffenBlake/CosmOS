local sections = {
  require('editor-config'),
  require('features-config'),
  require('lazy-config'),
  require('which-key-config'),
  require('ui-config'),
  require('applications-config'),
  require('system-config'),
  require('codex-config'),
  require('prose-config'),
  require('projects-config'),
  require('media-config'),
  require('notifications-config'),
  require('books-config'),
  require('user-config'),
}
-- Every setup mutates the shared context before any run consumes the completed configuration.
local context = {}
for _, section in ipairs(sections) do
  section.setup(context)
end
for _, section in ipairs(sections) do
  section.run(context)
end
