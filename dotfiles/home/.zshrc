HISTFILE=~/.zsh_history
HISTSIZE=50000
SAVEHIST=50000
setopt SHARE_HISTORY HIST_IGNORE_DUPS AUTO_CD

# Commands installed for this user only (pip --user, cargo, ...). Written as `export PATH=`: installers that add this line
# themselves see it and leave this file (part of the repo) alone.
typeset -U path
export PATH="$HOME/.local/bin:$PATH"

autoload -Uz compinit && compinit

alias ls='eza --icons=auto'
alias ll='eza -l --icons=auto --git'
alias cat='bat --paging=never'
alias update='paru -Syu'

# System info. In kitty the logo is a picture in the theme colors (drawn by
# arch-theme); other terminals and the TTY get the text logo from the config.
# The picture is sent to kitty first (.kitty-image), then printed as kitty
# placeholder text (.kitty), not placed over the screen: that way it moves with
# the text when kitty rewraps it (resizing the window) instead of ending up on
# top of the prompt. 34x17 cells: FASTFETCH_LOGO_CELLS in themes/arch-theme.
ff() {
  local logo=~/.local/state/arch-snrs/fastfetch-logo.kitty
  if [[ -n $KITTY_WINDOW_ID && -f $logo && -f $logo-image ]]; then
    print -rn -- "$(<$logo-image)"
    fastfetch --logo-type file-raw --logo "$logo" --logo-width 34 --logo-height 17 \
      --logo-padding-left 2 --logo-padding-right 3 "$@"
  else
    fastfetch "$@"
  fi
}

export EDITOR=nano
export STARSHIP_CONFIG=~/.config/starship/starship.toml

eval "$(starship init zsh)"
eval "$(zoxide init zsh)"
source <(fzf --zsh)

source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

# System info at the top of every new kitty window and tab (not again in shells
# started inside it, nor in other terminals such as VS Code's).
if [[ -o interactive && -n $KITTY_WINDOW_ID && $ARCH_SNRS_FF_SHOWN != "$KITTY_PID-$KITTY_WINDOW_ID" ]]; then
  export ARCH_SNRS_FF_SHOWN="$KITTY_PID-$KITTY_WINDOW_ID"
  ff
fi
