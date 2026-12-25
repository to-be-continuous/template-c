# Implementation Plan — `template-c`

> This plan uses the state-of-the-art analysis in [docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md), the harness engineering base (`template-base`), and the conventions from `template-ansible` and `nix-template`.

## 1. Goal and Inheritance Contract (3 Layers)

`template-c` is a strict Copier template for modern C projects (**C23 by default**, with **C17** and **C11** as options). It supports `executable` and `library` projects:

- **Inherits from `template-base`**: It overlays `template-base` with Copier, without Git submodules and with **zero file conflicts**. It never changes `AGENTS.md`, `.gitignore`, `.githooks/*`, `lefthook.yml`, `scripts/verify.sh`, or `.copier-answers.yml`.
- **Supports specialized child templates**: Child templates (for example, `template-embedded-c`, `template-ebpf-c`, and `template-posix-c`) extend it through additive extension points.

| Layer | Copier Answers File | Role |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Generic harness (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-c` | `.copier-answers.c.yml` | CMake/Ninja toolchain, Nix `flake-parts`, Clang/GCC, sanitizers, SAST, fuzzing |
| 3. `template-<techno>-c` | `.copier-answers.<techno>-c.yml` | Domain extensions (for example, embedded cross-toolchain, eBPF, Unity, domain policies) |

### Core Inheritance Mechanisms
1. **Modular Nix `flake-parts` (`nix/parts/`)**: `flake.nix` imports all `nix/parts/*.nix` files in lexicographical order (`00-harness.nix`, `10-c.nix`, then `20-<techno>.nix` from a child template). `00-harness.nix` defines `perSystem.harness.{mkShell,packages,nativeBuildInputs,buildInputs,env,shellHook,hardeningDisable}`.
2. **Composable `CMakePresets.json`**: `template-c` controls `cmake/presets/c-base.json` (hidden and public `clang-*` and `gcc-*` presets). The root `CMakePresets.json` includes it with `"include": ["cmake/presets/c-base.json"]`. A child template can add its own presets (for example, cross-compilation) with `"inherits"`.
3. **Reusable CMake `INTERFACE` targets**: `cmake/CompilerWarnings.cmake`, `cmake/Hardening.cmake`, `cmake/Sanitizers.cmake`, and `cmake/Coverage.cmake`.
4. **Additive verification hooks (`scripts/verify.d/`)**: `scripts/verify-c.sh` runs its own gates, then runs each executable script in `scripts/verify.d/{lint,unit,security,deep}/*.sh`.
5. **Extensible policies and SAST (`policy/`)**: `conftest` loads `policy/*.rego` recursively, and `semgrep` loads all `policy/semgrep-*.yml` files.
6. **Conflict-free agent rules and ignore files**: `.agents/stack-c.md` works alongside `.agents/stack-<techno>.md`. `shellHook` updates `.git/info/exclude` from `.gitignore.d/10-c.ignore` without duplicates.
7. **`include_starter_code` option** (`bool`, default `true`): A child template can exclude the starter code (`src/`, `include/`, `tests/`, `fuzz/`). It can then add its own project skeleton without overwriting files.

## 2. Copier Variables (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.c.yml`
- `project_type`: `executable` | `library` (default `executable`)
- `project_name`: `str`, checked against `^[a-z][a-z0-9_-]*$`
- `c_identifier`: derived and checked against `^[a-z][a-z0-9_]*$` (C prefix, include directory, and CMake target name)
- `project_description`: `str`
- `author`: `str` (default `Pythonpoison48`)
- `license`: `str` (default `MIT`)
- `default_branch`: `str` (default `main`)
- `c_standard`: `"23"` | `"17"` | `"11"` (default `"23"`)
- `include_starter_code`: `bool` (default `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (default `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (default `cachix`)

## 3. Repository Tree and Generated Files

```text
template-c/
├── copier.yml
├── LICENSE
├── PLAN.md
├── README.md
├── docs/STATE_OF_THE_ART.md
├── .gitignore
├── .github/
│   ├── workflows/test-template.yml
│   └── zizmor.yml
├── tests/test_template.py
└── template/
    ├── {{ _copier_conf.answers_file }}.jinja
    ├── .agents/stack-c.md.jinja
    ├── .clang-format
    ├── .clang-tidy.jinja
    ├── .envrc
    ├── .gitignore.d/10-c.ignore
    ├── .yamllint.yml
    ├── CMakeLists.txt.jinja
    ├── CMakePresets.json.jinja
    ├── LICENSE.jinja
    ├── README.md.jinja
    ├── statix.toml
    ├── flake.nix.jinja
    ├── nix/parts/
    │   ├── 00-harness.nix
    │   └── 10-c.nix.jinja
    ├── cmake/
    │   ├── CompilerWarnings.cmake
    │   ├── Coverage.cmake
    │   ├── Hardening.cmake
    │   ├── SanitizerOptions.cmake
    │   ├── pkgconfig.pc.in.jinja          (if project_type == library)
    │   └── presets/c-base.json.jinja
    ├── include/{{ c_identifier }}/core.h.jinja   (if include_starter_code)
    ├── src/
    │   ├── core.c.jinja                          (if include_starter_code)
    │   └── main.c.jinja                          (if include_starter_code && executable)
    ├── tests/
    │   ├── CMakeLists.txt.jinja                  (if include_starter_code)
    │   └── test_core.c.jinja                     (if include_starter_code, CMocka + --wrap)
    ├── fuzz/
    │   ├── CMakeLists.txt.jinja                  (if include_starter_code)
    │   └── fuzz_core.c.jinja                     (if include_starter_code, libFuzzer)
    ├── policy/
    │   ├── c.rego.jinja
    │   └── semgrep-c.yml
    ├── scripts/
    │   ├── check-nixf.sh
    │   ├── verify-c.sh.jinja
    │   └── verify.d/{lint,unit,security,deep}/.gitkeep
    ├── .github/                                  (if ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-c/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep}-c.yml.jinja
    └── .gitlab-ci.yml + .gitlab/ci/c-*.yml       (if ci_provider in [gitlab, both])
```

## 4. Quality Gate Layers (`./scripts/verify-c.sh`)

All gates follow the **silent-on-success rule** (`PASS [label]`, or `FAIL [label]` with diagnostic output) and set `NIX_ABORT_ON_WARN=true`.

1. **`--lint`** (fast local loop, pre-commit, and CI):
   - Nix, shell, YAML, and CI checks: `nix fmt -- --fail-on-change` (`nixfmt --strict`, `shfmt`, `taplo`, `clang-format`, `gersemi`), `statix check .`, `deadnix --fail .`, `scripts/check-nixf.sh`, `flake-checker --fail-mode`, `shellcheck --severity=style`, `yamllint -s .`, `betterleaks dir . --redact`, and CI checks (`check-jsonschema --builtin-schema gitlab-ci`, `actionlint`, `zizmor --persona=pedantic`).
   - C static checks: produce `build/clang-debug/compile_commands.json`, then run `clang-tidy` (`WarningsAsErrors: '*'`), `cppcheck --project=build/clang-debug/compile_commands.json --enable=warning,style,performance,portability --error-exitcode=1`, `lizard -l c -C 15` (cyclomatic complexity), and hooks in `scripts/verify.d/lint/*.sh`.
2. **`--unit`** (unit tests, coverage, and GCC analyzer):
   - Build and run `ctest` with the `clang-debug` preset (`CMocka`, including unit tests and mock/OOM tests).
   - Build and run `ctest` with the `gcc-coverage` preset and `gcovr` (line coverage >= 80% and branch coverage >= 70% on `src/`).
   - Build with the `gcc-analyzer` preset (`-fanalyzer -Werror` in `build/gcc-analyzer`, separate from Clang `compile_commands.json`).
   - Run hooks in `scripts/verify.d/unit/*.sh`.
3. **`--security`** (SAST, ELF hardening, OPA, SBOM, and CVEs):
   - Build the OpenSSF hardened preset (`gcc-release-hardened`: `-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`, `-fstack-protector-strong`, `-fstack-clash-protection`, `-ftrivial-auto-var-init=zero`, `-fstrict-flex-arrays=3`, `-fPIE -pie`, `-Wl,-z,relro,-z,now,-z,noexecstack`).
   - Audit ELF binaries with `checksec --format=json --file=...` and check them with `conftest test --policy policy` (checks Full RELRO, NX, PIE, and Canary).
   - Run `semgrep` with all `policy/semgrep-*.yml` files (bans unsafe APIs: `gets`, `strcpy`, `sprintf`, `strcat`, `scanf %s`, and `system`).
   - Run `conftest test --policy policy` on `CMakePresets.json` and `checksec` results.
   - Run `syft dir:. -o cyclonedx-json=sbom-c.cdx.json` and `trivy fs` (checks vulnerabilities, secrets, and misconfigurations).
   - Run hooks in `scripts/verify.d/security/*.sh`.
4. **`--deep`** (aliases: `--sanitizers`, `--fuzz`, `--abi`):
   - Run the `clang-asan-ubsan` preset (`-fsanitize=address,undefined -fno-sanitize-recover=all`, `ASAN_OPTIONS=detect_leaks=1:strict_string_checks=1`, `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1`).
   - Run the `clang-tsan` preset (`-fsanitize=thread`).
   - Run `valgrind --leak-check=full --error-exitcode=1` on tests from the `clang-debug` preset to detect uninitialized reads.
   - Run `libFuzzer` smoke fuzzing (`-max_total_time=10` on `fuzz_core`).
   - If `project_type == library`, create an ABI baseline with `abidw` (`libabigail`).
   - Run hooks in `scripts/verify.d/deep/*.sh`.
5. **`--all`**: Runs `--lint`, `--unit`, `--security`, and `--deep`.

## 5. Verified Nix Packages (`nixos-unstable`)

- `00-harness.nix`: `actionlint`, `betterleaks`, `check-jsonschema`, `conftest`, `deadnix`, `flake-checker`, `jq`, `lefthook`, `nixf`, `nixfmt`, `semgrep`, `shellcheck`, `shfmt`, `statix`, `taplo`, `trivy`, `yamllint`, `zizmor`.
- `10-c.nix`: `cmake`, `ninja`, `pkgconf`, `gcc15`, `llvmPackages_21.clang`, `clang-tools`, `gersemi`, `cppcheck`, `cmocka`, `gcovr`, `python3Packages.lizard`, `valgrind`, `checksec`, `libabigail`, `syft`, `cbmc`. It sets `harness.hardeningDisable = [ "fortify" ];` in the `devShell` to keep `-O0` and ASan builds working.
- `treefmt`: `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, `programs.clang-format`, `settings.formatter.gersemi`.

## 6. Test and Verification Plan (`tests/test_template.py`)

1. Render an `executable` project (`ci_provider=both`, `c_standard=23`) and check the full file tree.
2. Render a `library` project (`ci_provider=none`, `c_standard=17`). Check that `pkgconfig.pc.in` and `include/` exist, and that `src/main.c` and CI directories do not exist.
3. Render with `include_starter_code=false` and check that starter files do not exist.
4. **Two-layer overlay test**: Apply `template-base` and `template-c` with zero conflicts. Check that both `.copier-answers.yml` and `.copier-answers.c.yml` exist.
5. **Three-layer inheritance test**: Add a sample child layer (`nix/parts/20-embedded.nix`, `scripts/verify.d/lint/50-embedded.sh`, `policy/embedded.rego`, `.agents/stack-embedded.md`, `.gitignore.d/20-embedded.ignore`). Verify the result with `nix flake update`, `nix flake check`, and `./scripts/verify-c.sh --lint`, `--unit`, `--security`, and `--deep`.
