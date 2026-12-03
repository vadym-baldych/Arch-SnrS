-- NVIDIA-specific environment. Copied to ~/.config/hypr/conf/nvidia.lua by
-- the dotfiles step when the drivers step detected an NVIDIA GPU.
hl.env("LIBVA_DRIVER_NAME", "nvidia")          -- hardware video decode (libva-nvidia-driver)
hl.env("__GLX_VENDOR_LIBRARY_NAME", "nvidia")
hl.env("NVD_BACKEND", "direct")
