# template-c

Strict, reproducible, and inheritable Copier template for modern **ISO C (C23 default, C17/C11 optional)** projects (`executable` or `library`). Designed to overlay cleanly on top of `template-base` with zero file conflicts and to act as a composable parent layer for domain-specific child templates (`template-embedded-c`, `template-ebpf-c`, `template-posix-c`).

## 3-Layer Zero-Conflict Architecture

| Layer | Answers File | Ownership |
| :--- | :--- | :--- |
| 1. `template-base` | `.copier-answers.yml` | Generic harness (`AGENTS.md`, `.gitignore`, `.githooks/`, `lefthook.yml`, `scripts/verify.sh`, worktrees) |
| 2. `template-c` | `.copier-answers.c.yml` | Modular Nix (`flake-parts`), CMake/Ninja presets (`build/clang-*` & `build/gcc-*`), Clang 21 + GCC 15, `clang-tidy`, `cppcheck`, `lizard`, `CMocka` + `--wrap`, `gcovr`, sanitizers, `libFuzzer`, `Valgrind`, OpenSSF hardening + `checksec`, OPA/Semgrep/Syft/Trivy, `libabigail` |
| 3. Child template (e.g. `template-embedded-c`) | `.copier-answers.embedded-c.yml` | `nix/parts/20-*.nix`, child CMake presets inheriting `cmake/presets/c-base.json`, `scripts/verify.d/*/*.sh`, `policy/*.rego`, `policy/semgrep-*.yml`, `.agents/stack-*.md`, `.gitignore.d/20-*.ignore` |

### Inheritability Mechanisms

- **Auto-discovered `flake-parts` modules (`nix/parts/*.nix`)**: `00-harness.nix` defines composable `perSystem.harness.{mkShell,packages,nativeBuildInputs,buildInputs,env,shellHook,hardeningDisable}` options; `10-c.nix` contributes the dual Clang/GCC toolchain and disables Nix `fortify` in the dev shell so `-O0` and ASan presets build cleanly; child layers drop `20-*.nix` without touching `flake.nix`.
- **Composable `CMakePresets.json` (schema v10)**: base hidden and public presets live in `cmake/presets/c-base.json` and strictly separate `build/clang-*` from `build/gcc-*`; root `CMakePresets.json` includes `cmake/presets/c-base.json` so child templates can extend via `"inherits"`.
- **Reusable CMake `INTERFACE` modules**: `cmake/CompilerWarnings.cmake`, `cmake/Hardening.cmake`, `cmake/SanitizerOptions.cmake`, `cmake/Coverage.cmake`.
- **Idempotent ignore fragments (`.gitignore.d/*.ignore`)**: synced into `.git/info/exclude` inside the `00-harness.nix` shell hook so layers never fight over `.gitignore`.
- **Additive verification hooks (`scripts/verify.d/{lint,unit,security,deep}/*.sh`)** and **additive policies (`policy/*.rego`, `policy/semgrep-*.yml`)**.
- **`include_starter_code: false`**: allows child templates to omit `include/`, `src/`, `tests/`, and `fuzz/` cleanly.

## Quality Gates (`./scripts/verify-c.sh`)

All gates enforce silent-on-success (`PASS`/`FAIL`) output and `NIX_ABORT_ON_WARN=true`.

1. **`--lint`**: `nix fmt -- --fail-on-change` (`nixfmt --strict`, `shfmt`, `taplo`, `clang-format`, `gersemi`), `statix`, `deadnix --fail`, `nixf-tidy`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir`, `gitlab-ci` schema, `actionlint`, `zizmor --persona=pedantic`, `clang-debug` configure/build (`-Werror`), `clang-tidy` (`WarningsAsErrors: '*'`), `cppcheck`, `lizard -l c -C 15`, plus `scripts/verify.d/lint/*.sh`.
2. **`--unit`**: `clang-debug` CMocka unit + `-Wl,--wrap=malloc` OOM tests, `gcc-coverage` CMocka + `gcovr` (line >= 80%, branch >= 70%), `gcc-analyzer` (`-fanalyzer -Werror`), plus `scripts/verify.d/unit/*.sh`.
3. **`--security`**: `gcc-release-hardened` (OpenSSF flags), `checksec` JSON validated by `conftest` (`policy/*.rego`), `CMakePresets.json` + `cmake/presets/c-base.json` validated by `conftest`, `semgrep` over all `policy/semgrep-*.yml`, `syft` CycloneDX SBOM (`sbom-c.cdx.json`), `trivy fs` (vuln, secret, misconfig), plus `scripts/verify.d/security/*.sh`.
4. **`--deep`** (and individual aliases `--sanitizers`, `--fuzz`, `--abi`): `clang-asan-ubsan`, `clang-tsan`, `valgrind --leak-check=full`, `libFuzzer` smoke run (`-max_total_time=5`), `abidw` ABI baseline generation when `project_type == library`, plus `scripts/verify.d/deep/*.sh`.
5. **`--all`**: runs `--lint`, `--unit`, `--security`, and `--deep` in order.

## Usage with `template-base`

```bash
# 1. Apply the base agent harness
copier copy gh:to-be-continuous/template-base ./my-c-project \
  -d lint_command="./scripts/verify-c.sh --lint" \
  -d test_command="./scripts/verify-c.sh --unit"

# 2. Overlay template-c (zero file conflicts)
copier copy gh:to-be-continuous/template-c ./my-c-project

# 3. Initialize Git, flake.lock, and hooks
cd ./my-c-project
git init && git add .
nix flake update
nix develop --command lefthook install

# 4. Run quality gates
nix develop --command ./scripts/verify-c.sh --lint
nix develop --command ./scripts/verify-c.sh --unit
nix develop --command ./scripts/verify-c.sh --security
nix develop --command ./scripts/verify-c.sh --deep
```

## Independent Layer Updates

```bash
copier update -a .copier-answers.yml
copier update -a .copier-answers.c.yml
```
