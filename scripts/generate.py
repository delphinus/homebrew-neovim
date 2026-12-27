#!/usr/bin/env python3
"""Generate Formula/neovim.rb from the homebrew-core formula.

Fetches the latest neovim formula from homebrew-core and the libghostty-vt
version that Neovim HEAD pins, then rewrites the formula so that HEAD builds
the bundled libghostty-vt from its dependency tarball.

Exit status:
  0  Formula/neovim.rb is written (it may be unchanged).
  3  homebrew-core already handles libghostty-vt. Nothing is written.
  1  Anything else, e.g. homebrew-core changed in a way this script does not
     understand. Update the replacements below.
"""

import hashlib
import re
import sys
import urllib.request
from pathlib import Path

CORE_URL = "https://raw.githubusercontent.com/Homebrew/homebrew-core/HEAD/Formula/n/neovim.rb"
DEPS_URL = "https://raw.githubusercontent.com/neovim/neovim/master/cmake.deps/deps.txt"
GHOSTTY_DEPS_URL = "https://release.files.ghostty.org/libghostty-vt/{0}/libghostty-vt-{0}-deps.tar.gz"
FORMULA = Path(__file__).resolve().parent.parent / "Formula" / "neovim.rb"

EXIT_CORE_SUPPORTS_GHOSTTY = 3


def fetch(url: str) -> bytes:
    # release.files.ghostty.org refuses the default User-Agent of urllib.
    req = urllib.request.Request(url, headers={"User-Agent": "homebrew-neovim-generate"})
    with urllib.request.urlopen(req, timeout=120) as res:
        return res.read()


def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected exactly one match, found {count}:\n{old}")
    return text.replace(old, new, 1)


def head_block(version: str, sha256: str) -> str:
    return f'''  head do
    url "https://github.com/neovim/neovim.git", branch: "master"

    # libghostty-vt has no formula, so build the bundled one.
    depends_on "zig" => :build

    # Zig packages that libghostty-vt needs. Keep the version in sync with:
    # https://github.com/neovim/neovim/blob/master/cmake.deps/deps.txt
    resource "libghostty-vt-deps" do
      url "{GHOSTTY_DEPS_URL.format(version)}"
      sha256 "{sha256}"
    end
  end

'''


def generate(core: str, version: str, sha256: str) -> str:
    s = core

    # Bottles in homebrew-core are built from its own formula, not this one.
    s, n = re.subn(r"\n  bottle do\n.*?\n  end\n", "\n", s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("bottle block not found")
    s = s.replace("\n\n\n", "\n\n")

    s = replace_once(s, '  head "https://github.com/neovim/neovim.git", branch: "master"\n', "")
    s = s.replace("compatibility_version 1\n\n\n", "compatibility_version 1\n\n")

    # brew style wants `head` right after `livecheck`.
    m = re.search(r"\n  livecheck do\n.*?\n  end\n\n", s, flags=re.S)
    if not m:
        raise SystemExit("livecheck block not found")
    s = s[: m.end()] + head_block(version, sha256) + s[m.end() :]

    s = replace_once(
        s,
        "    resources.each do |r|\n",
        '    resources.each do |r|\n      next unless r.name.start_with?("tree-sitter-")\n\n',
    )

    s = replace_once(
        s,
        '    use_existing_source = build.stable? ? "ON" : "OFF"\n',
        '''    if build.head?
      # Build libghostty-vt from the Zig packages in its dependency tarball,
      # as the build has no network access.
      ghostty_deps = buildpath/"libghostty-vt-deps"
      resource("libghostty-vt-deps").stage(ghostty_deps)
      # Zig resolves the packages wrongly through a symlinked path.
      ghostty_deps = ghostty_deps.realpath
      # Without an explicit app version, Ghostty reads the Git tags of the
      # Neovim checkout around it and panics on `nightly`. libghostty-vt has
      # its own version and does not use this one.
      ghostty_flags = "-Dversion-string=0.0.0 --system #{ghostty_deps}"
      inreplace "cmake.deps/cmake/BuildGhostty.cmake",
                "set(GHOSTTY_ZIG_BUILD_FLAGS -Dcpu=baseline)",
                "set(GHOSTTY_ZIG_BUILD_FLAGS -Dcpu=baseline #{ghostty_flags})"
    end

    use_existing_source = build.stable? ? "ON" : "OFF"
    bundled_ghostty = build.head? ? "ON" : "OFF"
''',
    )

    s = replace_once(
        s,
        '"-DUSE_EXISTING_SRC_DIR=#{use_existing_source}",\n',
        '"-DUSE_EXISTING_SRC_DIR=#{use_existing_source}",\n'
        '                    "-DUSE_BUNDLED_GHOSTTY=#{bundled_ghostty}",\n',
    )

    s = replace_once(
        s,
        "  def install\n",
        "  def install\n"
        "    # `zig build --system` needs an empty global cache.\n"
        '    ENV["ZIG_GLOBAL_CACHE_DIR"] = buildpath/"zig-cache" if build.head?\n\n',
    )

    s = replace_once(
        s,
        '    system "cmake", "-S", ".", "-B", "build",\n',
        '    system "cmake", "-S", ".", "-B", "build",\n'
        '                    "-DDEPS_PREFIX=#{buildpath}/deps-build/usr",\n',
    )
    return s


def main() -> int:
    core = fetch(CORE_URL).decode()
    if "ghostty" in core.lower():
        print("homebrew-core already handles libghostty-vt", file=sys.stderr)
        return EXIT_CORE_SUPPORTS_GHOSTTY

    deps = fetch(DEPS_URL).decode()
    m = re.search(r"^GHOSTTY_URL \S+/libghostty-vt-([0-9.]+)\.tar\.gz$", deps, flags=re.M)
    if not m:
        raise SystemExit("GHOSTTY_URL not found in deps.txt")
    version = m.group(1)

    # Reuse the checksum when the version is unchanged, to avoid a download.
    current = FORMULA.read_text() if FORMULA.exists() else ""
    url = GHOSTTY_DEPS_URL.format(version)
    m = re.search(rf'url "{re.escape(url)}"\n\s+sha256 "([0-9a-f]{{64}})"', current)
    sha256 = m.group(1) if m else hashlib.sha256(fetch(url)).hexdigest()

    FORMULA.write_text(generate(core, version, sha256))
    print(f"libghostty-vt {version}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
