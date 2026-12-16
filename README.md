# homebrew-neovim

A Homebrew tap to build Neovim HEAD, which now needs libghostty-vt.

Since [neovim/neovim@0828fb2](https://github.com/neovim/neovim/commit/0828fb2061c76e4998ee35fbad0f9cb19ebcec46), Neovim uses libghostty-vt instead of libvterm for `:terminal`. The formula in homebrew-core builds HEAD with `-DUSE_BUNDLED=OFF`, and Homebrew has no libghostty-vt formula, so the HEAD build fails with `Could NOT find Ghostty`.

This formula is the one in homebrew-core with these changes for HEAD:

- Build the bundled libghostty-vt (`-DUSE_BUNDLED_GHOSTTY=ON`) with `zig`.
- Pass the official dependency tarball of libghostty-vt to `zig build --system`, so the build needs no network access.

Stable builds are the same as in homebrew-core.

## Install

```sh
brew uninstall --ignore-dependencies neovim   # if installed from homebrew/core
brew install --HEAD delphinus/neovim/neovim
```

## Update

```sh
brew upgrade --fetch-HEAD delphinus/neovim/neovim
```

When Neovim bumps libghostty-vt in `cmake.deps/deps.txt`, update the `libghostty-vt-deps` resource to the same version.
