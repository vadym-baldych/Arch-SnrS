HISTFILE=~/.zsh_history
HISTSIZE=50000
SAVEHIST=50000
setopt SHARE_HISTORY HIST_IGNORE_DUPS AUTO_CD

# Commands installed for this user only (Strata's `strata`, pip --user, ...)
typeset -U path
path=(~/.local/bin $path)

autoload -Uz compinit && compinit

alias ls='eza --icons=auto'
alias ll='eza -l --icons=auto --git'
alias cat='bat --paging=never'
alias update='paru -Syu'

# System info. In kitty the logo is a picture in the theme colors (drawn by
# arch-theme); other terminals and the TTY get the text logo from the config.
ff() {
  local logo=~/.local/state/arch-snrs/fastfetch-logo.png
  if [[ -n $KITTY_WINDOW_ID && -f $logo ]]; then
    fastfetch --logo-type kitty-direct --logo "$logo" --logo-width 34 --logo-height 17 \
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

# Autostart Hyprland on tty1 when not using a display manager.
# (SDDM is enabled by default, so this is a fallback only.)
if [[ -z $DISPLAY && -z $WAYLAND_DISPLAY && $XDG_VTNR -eq 1 && -z $SDDM_SESSION ]] && command -v uwsm >/dev/null && uwsm check may-start 2>/dev/null; then
  : # exec uwsm start hyprland.desktop
fi
