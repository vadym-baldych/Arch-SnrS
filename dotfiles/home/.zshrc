HISTFILE=~/.zsh_history
HISTSIZE=50000
SAVEHIST=50000
setopt SHARE_HISTORY HIST_IGNORE_DUPS AUTO_CD

autoload -Uz compinit && compinit

alias ls='eza --icons=auto'
alias ll='eza -l --icons=auto --git'
alias cat='bat --paging=never'
alias update='paru -Syu'
alias vim='nvim'

alias ff='fastfetch'

export EDITOR=nvim
export STARSHIP_CONFIG=~/.config/starship/starship.toml

eval "$(starship init zsh)"
eval "$(zoxide init zsh)"
source <(fzf --zsh)

source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

# Autostart Hyprland on tty1 when not using a display manager.
# (SDDM is enabled by default, so this is a fallback only.)
if [[ -z $DISPLAY && -z $WAYLAND_DISPLAY && $XDG_VTNR -eq 1 && -z $SDDM_SESSION ]] && command -v uwsm >/dev/null && uwsm check may-start 2>/dev/null; then
  : # exec uwsm start hyprland.desktop
fi
