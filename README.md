# homebrew-neovim

A Homebrew tap to build Neovim HEAD, which now needs libghostty-vt.

> [!NOTE]
> This is a personal tap and a stopgap until homebrew-core builds Neovim HEAD with libghostty-vt. It is tested only on macOS on Apple Silicon (GitHub Actions `macos-latest`). There is no support.

Since [neovim/neovim@0828fb2](https://github.com/neovim/neovim/commit/0828fb2061c76e4998ee35fbad0f9cb19ebcec46), Neovim uses libghostty-vt instead of libvterm for `:terminal`. The formula in homebrew-core builds HEAD with `-DUSE_BUNDLED=OFF`, and Homebrew has no libghostty-vt formula, so the HEAD build fails with `Could NOT find Ghostty`.

This formula is the one in homebrew-core with these changes for HEAD:

- Build the bundled libghostty-vt (`-DUSE_BUNDLED_GHOSTTY=ON`) with `zig`.
- Pass the official dependency tarball of libghostty-vt to `zig build --system`, so the build needs no network access.

Stable builds are the same as in homebrew-core.

## Install

```sh
brew uninstall --ignore-dependencies neovim   # if installed from homebrew/core
brew trust delphinus/neovim
brew install --HEAD delphinus/neovim/neovim
```

## Update

```sh
brew upgrade --fetch-HEAD delphinus/neovim/neovim
```

## How the formula is kept up to date

Every day, [a workflow](.github/workflows/update.yml) runs [`scripts/generate.py`](scripts/generate.py) to regenerate `Formula/neovim.rb` from the latest homebrew-core formula and the libghostty-vt version in Neovim's [`cmake.deps/deps.txt`](https://github.com/neovim/neovim/blob/master/cmake.deps/deps.txt). It builds and tests Neovim HEAD with the result, and pushes the formula only if they pass.

When homebrew-core starts handling libghostty-vt itself, the workflow opens an issue instead. Then switch back to homebrew-core:

```sh
brew uninstall --ignore-dependencies neovim
brew install --HEAD neovim
brew untap delphinus/neovim
```

## License

BSD 2-Clause, the same as homebrew-core, from which the formula is derived. See [LICENSE](LICENSE).
