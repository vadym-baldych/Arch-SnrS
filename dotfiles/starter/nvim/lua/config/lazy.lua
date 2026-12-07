-- lazy.nvim, the plugin manager LazyVim runs on. Its first start fetches it
-- from GitHub at the release pinned here, and checks the commit before using
-- it. LazyVim and its plugins come next, at the commits in lazy-lock.json; after
-- that you update them yourself with :Lazy update, as with VS Code's extensions.
-- Newer lazy.nvim release: put its tag and commit here
-- (git ls-remote https://github.com/folke/lazy.nvim refs/tags/vX.Y.Z).
local lazy_tag = "v11.17.5"
local lazy_commit = "85c7ff3711b730b4030d03144f6db6375044ae82"

local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not (vim.uv or vim.loop).fs_stat(lazypath) then
  -- Cloned next to it and moved into place only once checked, so a failed
  -- or wrong download never ends up where the next start would use it.
  local tmp = lazypath .. ".download"
  local function fail(msg)
    vim.fn.delete(tmp, "rf")
    vim.api.nvim_echo({ { msg, "ErrorMsg" }, { "\nPress any key to exit..." } }, true, {})
    vim.fn.getchar()
    os.exit(1)
  end
  vim.fn.delete(tmp, "rf")
  -- No background maintenance: Git would go on writing into the folder after
  -- it has been moved (or deleted on a failed check).
  local out = vim.fn.system({
    "git", "-c", "maintenance.auto=false", "clone", "--filter=blob:none", "--branch=" .. lazy_tag,
    "https://github.com/folke/lazy.nvim.git", tmp,
  })
  if vim.v.shell_error ~= 0 then
    fail("Failed to clone lazy.nvim:\n" .. out)
  end
  local head = vim.trim(vim.fn.system({ "git", "-C", tmp, "rev-parse", "HEAD" }))
  if head ~= lazy_commit then
    fail("lazy.nvim " .. lazy_tag .. " is at commit " .. head .. ", expected " .. lazy_commit .. "; not using it.")
  end
  if vim.fn.rename(tmp, lazypath) ~= 0 then
    fail("Could not move lazy.nvim into " .. lazypath)
  end
end
vim.opt.rtp:prepend(lazypath)

require("lazy").setup({
  spec = {
    { "LazyVim/LazyVim", import = "lazyvim.plugins" },
    { import = "plugins" },
  },
  defaults = {
    lazy = false,
    -- LazyVim's advice: the latest commits (pinned by lazy-lock.json), since
    -- many plugins' tagged releases are old.
    version = false,
  },
  install = { colorscheme = { "tokyonight", "habamax" } },
  checker = { enabled = true, notify = false }, -- shows available updates in :Lazy
  performance = {
    rtp = {
      disabled_plugins = { "gzip", "tarPlugin", "tohtml", "tutor", "zipPlugin" },
    },
  },
})
