# State of the Art 2025-2026 — C Language (C11/C17/C23) and Inheritable Harness Architecture (`template-c`)

> **Document scope**: Technical reference analysis (2025-2026) to design a strict, inheritable Copier template (`template-c`). It overlays `template-base` and supports specialized child templates (`template-embedded-c`, `template-ebpf-c`, `template-kernel-c`).
>
> **Target scope**: Modern systems, static and shared C libraries, and CLI applications in C11, C17, and C23.
>
> **Conventions**: This report separates **production-ready open-source CLI tools** (verified in Nixpkgs or standard builds) from **commercial, enterprise, and academic research tools**.

---

## 1. Executive Summary

In 2025-2026, the C ecosystem no longer relies only on manual developer discipline. Regulations (the EU Cyber Resilience Act and CISA/NSA/White House memory-safety guidance) and AI code-generation agents require **automated defense in depth**. This defense combines strict modern compilers, complementary static analyzers, binary hardening, sanitizers, continuous fuzzing, and targeted formal verification.

### Maturity by Discipline (2025-2026)

| Discipline | Open-Source Maturity | Nixpkgs Availability | AI Automation Level | Key Finding (2025-2026) |
| :--- | :--- | :--- | :--- | :--- |
| **Build & Reproducibility** | Very high | Full | High (`CMakePresets.json` v10) | CMake 3.31/4.0 + Ninja + Nix lead inheritable architectures. |
| **Compilers & Linting** | Very high | Full | Very high | Dual GCC 15/16 + Clang 20/21 setup; `clang-tidy` stays the semantic core. |
| **Advanced Static Analysis** | High | Very good | High (unified SARIF) | `cppcheck` 2.16+ and GCC 15+ output native SARIF; `CodeChecker` unifies aggregation. |
| **SAST Security & Hardening** | High (Hardening) / Medium (C SAST) | Very good | High | OpenSSF guide (`_FORTIFY_SOURCE=3`, `fstrict-flex-arrays=3`) is mature; Semgrep is limited in pure C. |
| **Dynamic Analysis, Tests & Coverage** | Very high | Full | Very high | ASan/UBSan/TSan + `CMocka` + native MC/DC (GCC 14+ / Clang 18+ / `gcovr` 8+). |
| **Fuzzing & Mutation** | High (Fuzzing) / Medium (Mutation) | Partial | High (Fuzz) / Medium (Mutation) | `libFuzzer` (interface) + `AFL++` (engine); `Mull` is missing from upstream Nixpkgs. |
| **Formal Verification** | High (targeted) | Good (`frama-c`, `cbmc`, `klee`) | Medium (specification cost) | `CBMC` 6.x and `Frama-C` 32-34 prove critical parsers; `Fil-C` and `-fbounds-safety` move fast. |
| **Supply Chain & SBOM** | Medium | Full (`syft`, `trivy`) | High with Nix | C has no standard lockfile; Nix fills this gap for EU CRA compliance. |

### Key Shifts in 2025-2026

1. **Move to C23 (ISO/IEC 9899:2024)**:
   - **GCC 15** (2025) sets `-std=gnu23` as the default standard. **GCC 16** (2026) extends `_BitInt(N)` to RISC-V, ARM, S/390, and LoongArch. It also extends the `counted_by` attribute to dynamic array pointers in structs.
   - **Clang 19 to 22** gives full C23 support. It supports `nullptr`, `constexpr` for objects, `typeof` / `typeof_unqual`, `_BitInt(N)`, `#embed`, `<stdckdint.h>`, native `bool`/`true`/`false` keywords, and `void f()` strictly equal to `void f(void)`.
   - **Template impact**: `template-c` uses **C23 by default**. Projects can set `c17` or `c11` for older embedded child targets.
2. **Growth of `-fanalyzer` and native SARIF**:
   - **GCC 15/16** adds multi-stream output with `-fdiagnostics-add-output=sarif`. This option writes SARIF reports and keeps console text output.
   - **Cppcheck 2.16-2.19** adds native `--output-format=sarif` and `--check-level=reduced|normal|exhaustive`.
   - **LLVM 20-22** stabilizes `clang-tidy` SARIF export (`-sarif-export`), and `CodeChecker` 6.25/6.26 complements it.
3. **Next-generation compiler hardening (OpenSSF)**:
   - Toolchains adopt `-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`, `-fstrict-flex-arrays=3`, `-ftrivial-auto-var-init=zero`, the `counted_by` attribute (shared by Linux, GCC 15/16, and Clang), `-fhardened` (GCC 14+), and upstream **`-fbounds-safety`** in LLVM.
   - Hardware control-flow protection uses `-fcf-protection=full` (Intel CET on x86_64), `-mbranch-protection=standard` (PAC/BTI on AArch64), Clang CFI (`-fsanitize=cfi`), and ShadowCallStack.
4. **Open-source MC/DC coverage**:
   - **GCC 14+** (`-fcondition-coverage`) and **Clang 18+** (`-fcoverage-mcdc`) bring MC/DC coverage to open-source toolchains. **`gcovr` 8+** (`--fail-under-condition`) and `llvm-cov --show-mcdc` read this data directly.
5. **SBOM requirements and EU CRA compliance (2024-2027)**:
   - Products with C code must produce a usable SBOM (CycloneDX), verify binary hardening, and track CVEs end to end.
6. **Harness engineering requirement for AI agents**:
   - Benchmarks from 2025-2026 (`CyberSecEval 4`, `SecVulEval`, `CWEval`, `LLM-CSEC`) show that **12% to 65%** of LLM-generated C code contains security bugs (CWE-120, CWE-190, CWE-416, CWE-476). Text instructions alone do not stop these bugs. Only deterministic verification gates (silent on pass, concise on failure) make an AI agent reliable in C.

---

## 2. Detailed Taxonomy (8 Categories)

### Category 1 — Build Systems, Dependency Management, Nix Reproducibility, and Formatting

#### Build System Comparison (CMake, Meson, and Ninja)

- **CMake (3.31 / 4.0) + Ninja + `CMakePresets.json` (v8/v9/v10)**:
  - *CMake 3.31* adds `$comment` support (Presets v10), a `codegen` target, and TLS verification by default.
  - *CMake 4.0* removes compatibility with policies older than CMake 3.5 and enforces clean, modern `CMakeLists.txt` files.
  - *`CMakePresets.json` v8-v10* supports `$schema` (v8), macro expansion in `include` (v9), `$comment` (v10), multiple inheritance (`inherits`), and modular file inclusion (`include`).
  - **Ninja** acts as the single generator for fast incremental builds and native `compile_commands.json` output (`CMAKE_EXPORT_COMPILE_COMMANDS=ON`).
- **Meson (1.7 / 1.8) + Ninja**:
  - Meson has cleaner declarative syntax than CMake. It creates `compile_commands.json` automatically and supports built-in sanitizers (`-Db_sanitize=address,undefined`) and wraps (`subprojects/`).
  - Meson 1.7/1.8 improves target introspection and Wayland, Android, and Rustdoc integration.
  - **Limits for `template-c` inheritance**: Meson is less mature for vendor bare-metal toolchains (MCU SDKs, CMSIS, Zephyr, complex linker scripts). It also lacks a standard multi-IDE, multi-layer mechanism as flexible as `CMakePresets.json` with `include` to compose parent and child templates.
- **Make + `bear`**:
  - Do not use Make as the primary build system in `template-c`. Header dependencies are fragile and portability is low. Keep `bear` (`pkgs.bear`) only as a fallback to intercept legacy third-party builds and extract `compile_commands.json`.

> **Architecture decision for `template-c`**: Standardize on **CMake (>= 3.31) + Ninja + `CMakePresets.json` (version 10)**. This choice supports direct inheritance for `template-embedded-c` (`CMAKE_TOOLCHAIN_FILE`, ARM/RISC-V cross-compilation) and `template-ebpf-c` (custom `clang -target bpf` targets alongside userspace C). Meson remains a documented option for standalone projects that target only Freedesktop/Linux.

#### Dependency Management

No single universal package manager exists for C. `template-c` applies a strict hierarchy focused on reproducibility:

1. **Priority 1 — Nix + `pkg-config` (`pkgconf`) / CMake `find_package()`**: Declare C dependencies in `flake.nix` (`buildInputs`) and resolve them offline with `pkg-config` or `find_package(Pkg CONFIG REQUIRED)`. This removes network downloads during builds and keeps SBOM tracking accurate.
2. **Priority 2 — Non-Nix consumers**: Keep `CMakeLists.txt` free of Nix coupling by calling only standard `find_package()` and `pkg_check_modules()`. External consumers can use system libraries, **Conan 2**, or **vcpkg** with an untracked `CMakeUserPresets.json` file.
3. **Forbidden by default in the strict harness**: Do not use unpinned network `FetchContent`. It breaks sandboxed Nix builds and offline reproducibility.

#### `compile_commands.json`: Hub for Tools and AI Agents

`compile_commands.json` drives `clangd`, `clang-tidy`, `cppcheck`, `CodeChecker`, and `include-what-you-use`.
- **Golden rule**: Create `compile_commands.json` from a dedicated **Clang** preset (`build/clang-dev/compile_commands.json`). Symlink it or point tools directly to `-p build/clang-dev`.
- **Major pitfall (mixing GCC and Clang)**: GCC builds use flags like `-fanalyzer`, `-fdiagnostics-add-output=sarif`, `-fhardened`, or `-Wlogical-op`. If `compile_commands.json` includes them, `clang-tidy` and `clangd` fail on unknown flags. Always separate build directories by compiler (`build/clang-*` and `build/gcc-*`).

#### Formatting and `treefmt-nix`

- **`clang-format`** (`pkgs.clang-tools`): Standard formatter for `.c` and `.h` files. Store its configuration in `.clang-format` at the repository root.
- **`gersemi`** (`pkgs.gersemi`): Modern, deterministic (*Black*-style) CMake formatter with active maintenance in 2025-2026. It replaces **`cmake-format`** (`pkgs.cmake-format`), which has less maintenance and more verbose configuration.
- **`treefmt-nix`**: Runs `programs.clang-format.enable = true;` and `programs.gersemi.enable = true;` through one entry point (`treefmt --fail-on-change`). `lefthook`, `scripts/verify.sh`, and `nix flake check` all use this entry point.

#### Reproducible Builds and the Nix `cc-wrapper` Pitfall

- **Binary reproducibility**:
  - Enable `-ffile-prefix-map=${CMAKE_SOURCE_DIR}=.` and `-ffile-prefix-map=${CMAKE_BINARY_DIR}=build` (this combines `-fdebug-prefix-map` and `-fmacro-prefix-map`). It removes absolute paths from `__FILE__` and DWARF symbols.
  - Respect `SOURCE_DATE_EPOCH` (set automatically in Nix derivations) to stabilize `__DATE__` and `__TIME__`, or ban these macros with `-Werror=date-time`.
  - Use deterministic static archives (`ar rcD` or `ranlib -D`) and a deterministic build ID (`-Wl,--build-id=sha1` or `none`).
- **Critical Nixpkgs pitfall (`NIX_HARDENING_ENABLE`)**:
  - By default, the `pkgs.stdenv` `cc-wrapper` injects hardening flags, including **`fortify`** (`-O2 -D_FORTIFY_SOURCE=2`).
  - As a result, a debug preset (`-O0`) or sanitizer preset (`ASan`/`UBSan`) fails or behaves incorrectly inside `nix develop` (`_FORTIFY_SOURCE requires compiling with optimization`).
  - **Required fix in `template-c`**: Set `hardeningDisable = [ "fortify" ];` (or `[ "all" ]`) in the `devShell` inside `nix/parts/c.nix`. Control hardening flags explicitly in `cmake/Hardening.cmake` per preset (`dev`/`asan` vs `release-hardened`). In the production Nix derivation (`packages.default`), keep Nix hardening active or aligned with OpenSSF (`_FORTIFY_SOURCE=3`).

---

### Category 2 — Compilers, Strict Flags, and Semantic Linting

#### Dual-Compiler Strategy (Clang and GCC)

A reference C template uses two compilers:
- **Clang (20/21/22)**: Gives clear diagnostics (ideal for AI agents). It is the source of truth for `compile_commands.json`, `clang-tidy`, `libFuzzer`, `MSan`, `RTSan`, `TySan`, `-fsanitize=cfi`, and `-fbounds-safety`.
- **GCC (15/16)**: Reference compiler for Linux and embedded targets. It adds the native C `-fanalyzer` engine, `-fhardened`, glibc `_FORTIFY_SOURCE=3`, `-fcondition-coverage` (MC/DC), and distinct bug checks (`-Wlogical-op`, `-Wduplicated-branches`, `-Wformat-truncation=2`).

#### Recommended Strict Flag Set

| Group | Flags | Safety Effect |
| :--- | :--- | :--- |
| **Common baseline (GCC + Clang)** | `-std=c23 -Wall -Wextra -Wpedantic -Werror` | Enforces strict C23 and turns every warning into an error in CI and strict presets. |
| **Types & conversions** | `-Wconversion -Wsign-conversion -Wdouble-promotion -Wcast-align=strict -Wcast-qual` | Detects silent truncation and signed/unsigned mismatches (`size_t` vs `int`). |
| **Prototypes & scope** | `-Wstrict-prototypes -Wold-style-definition -Wmissing-prototypes -Wshadow -Wundef` | Stops implicit declarations, variable shadowing, and undefined macros. |
| **Memory & strings** | `-Wformat=2 -Werror=format-security -Wnull-dereference -Wvla -Wwrite-strings` | Blocks unsafe format strings, obvious null dereferences, and stack VLAs. |
| **Control flow** | `-Wimplicit-fallthrough -Wswitch-enum -Wswitch-default -Wuninitialized` | Forces complete `switch` handling and stops accidental fallthrough. |
| **GCC-only** | `-Wduplicated-cond -Wduplicated-branches -Wlogical-op -Wformat-overflow=2 -Wformat-truncation=2 -Wtrampolines` | Detects duplicate branches, `&&`/`&` mistakes, and `snprintf` overflows. |
| **Clang-only** | `-Wshorten-64-to-32 -Wcomma -Wconditional-uninitialized -Wthread-safety` | Tightens 64-to-32-bit conversions and enables mutex annotation checks. |
| **Reproducibility** | `-Werror=date-time` | Prevents non-deterministic `__DATE__` and `__TIME__` macros. |

*(Note: For local interactive work, you can expose a CMake option `ENABLE_WERROR=ON`. Developers can turn it off temporarily, but AI agent verification gates and CI must always keep it `ON`.)*

#### `clang-tidy` for Pure C

`clang-tidy` (from `pkgs.clang-tools`) is the primary semantic linter in `template-c`.
- **Recommended check families for pure C**:
  - `bugprone-*`: Finds subtle bugs (`sizeof` on pointers, wrong memory copies, identical branches, Y2038 `time_t` conversions).
  - `cert-*`: Enforces SEI CERT C rules (`cert-err33-c` unchecked return values, `cert-err34-c` bans `atoi`/`atof` in favor of `strtol`, `cert-msc30-c`/`cert-msc50-cpp` bans `rand()`, `cert-env33-c` bans `system()`).
  - `clang-analyzer-*`: Runs the Clang Static Analyzer symbolic engine (null dereference, UAF, memory leaks, division by zero).
  - `misc-*`, `performance-*`, `portability-*`, `readability-*`: Checks code quality, portability, and naming rules (`readability-identifier-naming`).
- **Required exclusions for C**:
  - Exclude noisy or C++-only groups: `-llvmlibc-*`, `-altera-*`, `-fuchsia-*`, `-google-*`, `-objc-*`, `-cppcoreguidelines-*`, `-modernize-*`, and `-hicpp-*`. Also tune or exclude `-readability-magic-numbers` and `-bugprone-easily-swappable-parameters` (it causes many false positives on standard C APIs).
- **Watch out for `.h` headers**: `clang-tidy` can parse a standalone `.h` file as C++ if it is absent from `compile_commands.json`. Set `HeaderFilterRegex: '^(include|src)/'` and run `clang-tidy` on `.c` files from the compilation database.
- **Auto-fix and SARIF**:
  - `clang-tidy` supports `--fix`. Use it carefully on C code because of macros, and never run `--fix` blindly in CI.
  - For SARIF output, use `-sarif-export=<file>` (LLVM 20-22+) or convert with `clang-tidy-sarif` or `CodeChecker`.

#### `include-what-you-use` (IWYU)

- **Strict version lockstep**: IWYU pairs version-for-version with Clang: **IWYU 0.23 = Clang 19**, **IWYU 0.24 = Clang 20**, **IWYU 0.25 = Clang 21**. In Nixpkgs, match `pkgs.include-what-you-use` to the selected `llvmPackages` version.
- **Usage**: Run `iwyu_tool.py -p build/clang-dev` and apply fixes with `fix_includes.py`.
- **Verdict for `template-c`**: Useful to clean public headers in libraries (`project_type == "library"`). It produces false positives on POSIX/glibc headers (`<stdint.h>` vs `<bits/...>`). Include it only as an **optional, advisory gate** (`--iwyu`), never as a default pre-commit blocker.

---

### Category 3 — Advanced Static Analysis, Bug Detection, and Metrics

#### Production-Ready Open-Source Tools

1. **`cppcheck` (2.16-2.19, `pkgs.cppcheck`)**:
   - **Strengths**: Fast bidirectional dataflow analysis that complements Clang and GCC. It does not depend on the LLVM AST.
   - **2025-2026 updates**: Adds native **SARIF output** (`--output-format=sarif` from 2.16) and depth control (`--check-level=exhaustive|normal|reduced`). Version 2.17 adds `staticFunction` checks for C internal linkage, and 2.19 adds union initialization checks.
   - **Recommended command**:
     `cppcheck --project=build/clang-dev/compile_commands.json --enable=warning,style,performance,portability --inconclusive --check-level=normal --inline-suppr --error-exitcode=1 --suppress=missingIncludeSystem`
   - **MISRA and CERT addons**: The open-source `--addon=misra` addon checks many decidable MISRA C rules. It requires an external rule-text file because of MISRA licensing. Full MISRA C:2025 and CERT coverage requires commercial **Cppcheck Premium**.

2. **GCC `-fanalyzer` (GCC 14 / 15 / 16, `pkgs.gcc`)**:
   - **Strengths**: Interprocedural symbolic analysis built specifically for **C**. It detects `malloc`/`fopen`/file-descriptor leaks, double-free, UAF, null dereferences, overflows, and tainted inputs (`-Wanalyzer-tainted-*`).
   - **2025-2026 updates**: In GCC 15/16, `-fdiagnostics-add-output=sarif` writes one `.sarif` file per translation unit during compilation. GCC 16 also improves early C++ support and analyzer accuracy.
   - **Cost**: Increases build time by 2x to 5x. Isolate it in a dedicated CMake preset (`gcc-analyzer`), and run it in the `--security` gate and CI.

3. **Clang Static Analyzer (`scan-build` & `CodeChecker` 6.25/6.26, `pkgs.codechecker`)**:
   - `scan-build` is the legacy quick-capture tool.
   - **`CodeChecker`** (Ericsson, Apache-2.0) is the 2025-2026 standard to run **Clang Static Analyzer + `clang-tidy` + `cppcheck`** on `compile_commands.json`. It deduplicates alerts, compares regressions between commits (`CodeChecker cmd diff`), and exports **SARIF** or HTML without a server (`CodeChecker parse -e sarif`).

4. **Meta `Infer` (`pkgs.infer`)**:
   - Interprocedural analyzer using separation logic and bi-abduction. It finds memory leaks and null dereferences across multiple files well.
   - **Limits**: Heavy footprint (OCaml plus an internal Clang fork) and sensitivity to recent GCC/C23 flags. Keep it for advanced CI audits instead of the lightweight default baseline.

5. **`flawfinder` (`pkgs.flawfinder`) and `splint` (`pkgs.splint`)**:
   - **`flawfinder`**: Fast Python lexical scanner (maps findings to CWE and supports `--sarif`). It does not understand control flow or types, so it creates many false positives and false negatives. Use it only as a secondary hygiene check, or replace it with Semgrep.
   - **`splint`**: **Obsolete and unmaintained**. It does not support C11, C17, C23, or most modern system extensions. **Exclude it from `template-c`**.

6. **Complexity metrics (`lizard`, `pmccabe`)**:
   - **`lizard`** (`pkgs.python3Packages.lizard`): Measures cyclomatic complexity (CCN), lines of code (NLOC), and parameter count without preprocessing or headers. It works well as a guardrail against verbose LLM code (`lizard -C 15 -L 80 -a 6 -w src/`).
   - **`pmccabe`** (`pkgs.pmccabe`): Lightweight C utility for McCabe complexity. It is smaller than `lizard`, but lacks multi-metric limits and multi-language support.

7. **ABI stability (`libabigail` vs `abi-dumper`) — required for `project_type == "library"`**:
   - **`libabigail`** (`pkgs.libabigail`, tools `abidw` and `abidiff`): De facto Linux standard (Red Hat, Fedora, Linux kernel). It extracts an XML ABI description from an ELF library built with DWARF (`-g`). It detects ABI breaks (for example, `struct` size changes, reordered fields, changed signatures, or removed symbols).
   - **`abi-dumper` + `abi-compliance-checker`** (`pkgs.abi-dumper`, `pkgs.abi-compliance-checker`): Mature alternative with detailed HTML reports, but more verbose than `abidiff` in CLI CI jobs.
   - **Verdict**: Use **`libabigail` (`abidw` / `abidiff`)** for the `--abi` gate in `template-c`.

#### Commercial and Enterprise Tools (Outside the Default Open-Source Baseline)

| Tool | Main Strength | Compliance & SARIF | Use Case |
| :--- | :--- | :--- | :--- |
| **PVS-Studio** | Very low false-positive rate; detects subtle logic and copy-paste bugs. | MISRA C, CERT C, CWE, native SARIF. | Industrial C/C++ teams (free license possible for OSS projects). |
| **Black Duck Coverity** (formerly Synopsys) | Massive interprocedural analysis across millions of LOC. | MISRA, CERT, ISO 26262, SARIF. | Enterprise, defense, automotive; free scan for OSS (Coverity Scan). |
| **Parasoft C/C++test** | Integrated suite (SAST, unit tests, coverage, traceability). | MISRA C:2023/2025, CERT, DO-178C, SARIF. | Certified safety-critical systems. |
| **MathWorks Polyspace** / **AbsInt Astrée** | Abstract interpretation that proves the absence of runtime errors (RTE). | DO-178C, ISO 26262, MISRA C:2023/2025. | Aerospace, rail, critical automotive (certified `template-embedded-c` target). |
| **PC-lint Plus** (Vector/Gimpel) | Historical reference for strict MISRA compliance. | MISRA C:2023/2025, CERT, SARIF. | Safety-critical embedded systems. |

---

### Category 4 — SAST Security, Binary Hardening, Policy-as-Code, Secrets, and Supply Chain

#### Compiler and Linker Hardening (OpenSSF 2025-2026 Baseline)

Production builds (`release-hardened`) follow the *OpenSSF Compiler Options Hardening Guide for C and C++*:

- **Memory fortification and flexible arrays**:
  - `-O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`: Enables dynamic object-size checks (`__builtin_dynamic_object_size`) in glibc. Adding `-U` first prevents redefinition conflicts with distro toolchains.
  - `-fstrict-flex-arrays=3`: Treats only `[]` (C99+) as a flexible array member. `[0]` and `[1]` remain strict bounded arrays.
  - `counted_by` attribute (`__attribute__((counted_by(len)))`): Links a flexible array (or a pointer in GCC 16 / Clang `-fbounds-safety`) to its length field for runtime bounds checks.
- **Automatic initialization and stack protection**:
  - `-ftrivial-auto-var-init=zero`: Zero-initializes every uninitialized automatic variable. Typical CPU overhead is under 1%, and it eliminates an entire class of stack info leaks.
  - `-fstack-protector-strong`: Adds stack canaries to at-risk functions.
  - `-fstack-clash-protection`: Probes stack pages to prevent jumps past the guard page.
- **Control Flow Integrity (CFI)**:
  - x86_64: `-fcf-protection=full` (Intel CET: IBT + Shadow Stack).
  - AArch64: `-mbranch-protection=standard` (Pointer Authentication + Branch Target Identification).
  - Advanced Clang (with `-flto`): `-fsanitize=cfi` (fine-grained CFI on indirect calls) and `-fsanitize=shadow-call-stack` (AArch64/RISC-V).
- **Defensive optimizations (evaluate per target)**:
  - `-fno-delete-null-pointer-checks` and `-fno-strict-overflow`: Stop the compiler from removing defensive checks based on assumed UB.
  - `-fno-strict-aliasing`: OpenSSF recommends this for legacy code. For new C23 code tested with `TypeSanitizer` and `UBSan`, weigh performance against pointer-punning tolerance.
- **GCC 14+ umbrella option**: `-fhardened` enables a coherent hardening bundle in one flag. Explicit flags remain better for GCC/Clang parity.
- **Linker flags (Linux ELF)**:
  - `-fPIE -pie` (executables) or `-fPIC` (shared libraries) for full ASLR.
  - `-Wl,-z,relro -Wl,-z,now` (Full RELRO: read-only GOT table at load time).
  - `-Wl,-z,noexecstack` (non-executable stack, NX/DEP).
  - `-Wl,-z,nodlopen` (executables only; stops loading with `dlopen`).
  - `-Wl,--as-needed -Wl,--no-copy-dt-needed-entries` (reduces linked library surface).

#### Post-Build Binary Verification

- **`checksec`** (`pkgs.checksec`): Inspects ELF binaries for RELRO, Stack Canary, NX, PIE, Fortify, RPATH/RUNPATH, and symbols. `--format=json --file=<bin>` supports automated checks with OPA/Conftest or `jq`.
- **`checksec.rs`**: Fast Rust rewrite supporting ELF, PE, and Mach-O. It is **missing from Nixpkgs** under this direct attribute.
- **`hardening-check`**: Debian script (`devscripts`) useful in Debian/Ubuntu pipelines, but **missing from Nixpkgs**. So `template-c` uses **`pkgs.checksec`** with Rego policies.

#### SAST (Semgrep and CodeQL)

- **`Semgrep` (`pkgs.semgrep`)**:
  - **Strengths**: Runs fast without compilation, uses simple YAML rules, and exports native SARIF. It works well to ban **unsafe C APIs** (`gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `strtok`, `atoi`, `rand`, `system`, `mktemp`, `tmpnam`) and enforce local conventions.
  - **Critical limits in C**: The OSS version does not expand complex preprocessor macros, track pointer arithmetic, or follow inter-file (inter-TU) dataflow. In C, Semgrep is a **syntax guardrail**, never a replacement for `clang-tidy`, `-fanalyzer`, or `CodeQL`.
- **`CodeQL` (GitHub)**:
  - **Strengths**: Compiles the project to build a full semantic database with expanded macros and exact types. It then runs deep interprocedural taint analysis with native SARIF output.
  - **License**: Free for public open-source repositories; commercial (GitHub Advanced Security) for private repositories. Add it as an optional CI workflow (GitHub Actions), outside the local Nix loop.

#### Policy-as-Code, Secrets, and Supply Chain (EU CRA)

- **`OPA / Conftest` (`pkgs.conftest`)**: Checks structured project files with Rego policies:
  1. Verifies mandatory hardening flags in `CMakePresets.json`.
  2. Verifies the `checksec` JSON report on the release binary (`full_relro`, `canary`, `nx`, `pie`, `fortify_source`).
  3. Verifies the CycloneDX SBOM (approved licenses and no banned components).
- **`betterleaks` (`pkgs.betterleaks`)**: Modern successor to `gitleaks` (by the same author, Zachary Rice). It runs faster, validates tokens more accurately, and outputs SARIF. Run it in pre-commit (`lefthook`) and the `--security` gate.
- **`syft` (`pkgs.syft`) and `Trivy` (`pkgs.trivy`)**:
  - `syft` creates a **CycloneDX JSON SBOM** from the source tree, container image, or Nix closure. You can pair it with `sbomnix` to capture exact C libraries from `flake.lock`.
  - `trivy` scans the repository, CycloneDX SBOM, and container images for CVEs. It outputs SARIF and fails builds on `HIGH,CRITICAL`.

---

### Category 5 — Dynamic Analysis, Sanitizers, Unit Testing, Mocking, and Coverage

#### Compiler Sanitizers: Coverage and Incompatibility Matrix

Sanitizers instrument binaries at compile time with moderate overhead (1.25x to 4x). They give the highest return on investment against C memory bugs.

- **ASan (`-fsanitize=address`)**: Detects heap, stack, and global overflows, use-after-free, use-after-return (`ASAN_OPTIONS=detect_stack_use_after_return=1:strict_string_checks=1`), and double-free.
- **LSan (`-fsanitize=leak`)**: Detects heap memory leaks. It runs by default with ASan on Linux x86_64 and AArch64.
- **UBSan (`-fsanitize=undefined,integer,nullability` + `-fno-sanitize-recover=all`)**: Detects signed integer overflows, invalid shifts, null pointers, misalignment, and static out-of-bounds access. Clang 20+ adds richer trap reasons for faster debugging.
- **TSan (`-fsanitize=thread`)**: Detects data races and deadlocks in multi-threaded programs.
- **MSan (`-fsanitize=memory`)**: Detects reads of uninitialized memory (Clang only, Linux). **Heavy constraint**: Every linked library (including libc and third-party libraries) must have MSan instrumentation, or false positives appear immediately.
- **New sanitizers (2025-2026)**:
  - **HWASan (`-fsanitize=hwaddress`)**: Low-memory-overhead variant for ARM64 (Top-Byte Ignore).
  - **RealtimeSanitizer (`-fsanitize=realtime`, Clang 20+)**: Detects non-deterministic calls (`malloc`, `free`, `pthread_mutex_lock`, blocking syscalls) inside `[[clang::nonblocking]]` functions. Very useful for audio, real-time, and embedded child templates.
  - **TypeSanitizer (`-fsanitize=type`, Clang 20+)**: Detects strict aliasing (TBAA) violations with dedicated shadow memory.

**Strict sanitizer compatibility matrix**:

| Combination | Compatible? | Execution Rule in `template-c` |
| :--- | :---: | :--- |
| **ASan + LSan + UBSan** | **Yes** | Standard `clang-asan-ubsan` preset (runs on every `--sanitizers` call). |
| **TSan + UBSan** | **Yes** (with care) | Isolated `clang-tsan` preset (when the project uses threads). |
| **TSan + ASan / MSan / LSan** | **No** | Incompatible shadow memory — separate builds are mandatory. |
| **MSan + ASan / TSan** | **No** | Isolated build and instrumented dependencies are mandatory. |
| **TySan + ASan / TSan / UBSan** | **No** | Isolated build dedicated to TBAA audits. |
| **Sanitizers + Valgrind** | **No (never)** | Memory interception conflict — run Valgrind only on an uninstrumented Debug binary. |
| **Sanitizers + Nix `fortify`** | **Frequent conflict** | Disable `fortify` in the `devShell` (`hardeningDisable`). |

#### `Valgrind` (3.24-3.26, `pkgs.valgrind`, licensed under GPLv3 from 3.26.0)

- **Memcheck** remains essential alongside ASan and MSan. It detects **uninitialized memory reads** without recompiling glibc or third-party libraries (working around the practical limit of MSan).
- **Helgrind** and **DRD** detect POSIX (`pthread`) synchronization errors without recompilation, at a higher cost than TSan (20x to 50x).
- **Role in `template-c`**: Run on the uninstrumented `gcc-debug` preset in CI or with `--valgrind`: `valgrind --error-exitcode=1 --leak-check=full --show-leak-kinds=all --track-origins=yes`.

#### Unit Test Frameworks and Mocking Strategies

| Feature | **CMocka** | **Unity** (+ CMock/Ceedling) | **Check** | **Criterion** | **Munit** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Crash isolation (fork)** | No (except CTest per binary) | No | **Yes** (`fork()` per test) | **Yes** (native + timeouts) | Optional (`fork`) |
| **Native mocking** | **Yes** (`will_return`, `expect_*` + `-Wl,--wrap`) | With **CMock** (Ruby generator) | No (pair with FFF) | No (pair with FFF) | No |
| **Built-in leak detection** | **Yes** (`test_malloc`/`test_free`) | No | No | No | No |
| **Bare-metal portability** | Medium (minimal libc) | **Excellent** (pure C, no `malloc`) | Low (POSIX `fork`) | Low (POSIX + extensions) | Good |
| **Boilerplate** | Medium | Medium | High | **Very low** (auto-register) | Low |
| **CI output (JUnit/TAP)** | JUnit XML, TAP, Subunit | TAP (with plugins/scripts) | XML, TAP | JSON, XML, TAP | TAP |
| **Nixpkgs** | `pkgs.cmocka` | `pkgs.unity-test` | `pkgs.check` | `pkgs.criterion` | Missing (2-file vendoring) |
| **`template-c` verdict** | **Recommended default (systems/CLI/libs)** | **Child option (`template-embedded-c`)** | POSIX alternative | Zero-boilerplate alternative | Light prototypes |

**Mocking strategies in C**:
1. **Linker wrapping (`-Wl,--wrap=symbol`) with CMocka**: Intercepts any C function or syscall (`open`, `read`, `malloc`) at test link time. Production code stays clean with no `#ifdef TESTING` blocks.
2. **Dependency injection with function-pointer tables (`struct ops`)**: Recommended for I/O, network, or storage interfaces in clean C libraries.
3. **Fake Function Framework (`FFF`)**: Single header (`fff.h`), useful alongside `Unity` or `Criterion`.

#### Code Coverage and MC/DC

- **GCC ecosystem: `gcov` + `gcovr` 8+ (`pkgs.gcovr`)**:
  - Compile flags: `--coverage -O0 -g` plus **`-fcondition-coverage`** (GCC 14+ for MC/DC).
  - Native blocking thresholds in CI:
    `gcovr --root . --filter 'src/' --txt-metric branch --fail-under-line 90 --fail-under-branch 80 --fail-under-condition 75 --cobertura build/coverage.xml`
  - `lcov` (`pkgs.lcov`) also produces classic HTML views, but `gcovr` is simpler and stricter for CI gates.
- **Clang ecosystem: `llvm-profdata` + `llvm-cov` (`pkgs.llvmPackages.llvm`)**:
  - Compile flags: `-fprofile-instr-generate -fcoverage-mapping -fcoverage-mcdc` (Clang 18+ for MC/DC).
  - Source AST coverage is more accurate than `gcov` on multi-line macros and ternary expressions.
  - Supports JSON/LCOV export and `--show-mcdc` reports.
- **Verdict for `template-c`**: Use **`gcovr` 8+** on the `gcc-coverage` preset as the universal gate (native `--fail-under-line` and `--fail-under-branch` limits). Also include an optional `clang-coverage` (`llvm-cov`) preset for LLVM-only projects.

---

### Category 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing, and Chaos

#### Coverage-Guided Fuzzing

- **`libFuzzer` (built into Clang: `-fsanitize=fuzzer,address,undefined`)**:
  - *2025-2026 status*: LLVM keeps `libFuzzer` in maintenance-only mode, but the `int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)` interface remains the **universal industry contract**.
  - *Role in `template-c`*: Best choice for the fast **`--fuzz` gate** (single-process run and zero external setup). It runs a 15 to 30 second smoke test and replays the `fuzz/corpus/` regression corpus.
- **`AFL++` (4.x, `pkgs.aflplusplus`)**:
  - Leading open-source engine for deep campaigns (nightly or dedicated CI). It adds persistent mode, **CMPLOG**, **LAF-INTEL** (splitting multi-byte comparisons), corpus minimization (`afl-cmin`, `afl-tmin`), and QEMU/Frida binary mode.
  - **Direct compatibility**: Compile any `LLVMFuzzerTestOneInput` harness directly with `afl-clang-fast -fsanitize=fuzzer` with no code changes.
- **`Honggfuzz` (`pkgs.honggfuzz`)**: Strong complement for multi-threaded targets and hardware tracing (Intel PT/BTS).
- **`OSS-Fuzz` / `ClusterFuzzLite`**: `ClusterFuzzLite` runs pull-request differential fuzzing and batch fuzzing in GitHub Actions or GitLab CI with persistent corpora.

#### Property-Based Testing (PBT)

- **`theft`** (QuickCheck for C, with deterministic random generation and automatic counterexample shrinking): Very useful to test encoder/decoder and data-structure invariants. **Missing from Nixpkgs** (add as an optional dependency or controlled vendoring).
- **`DeepState`** (Trail of Bits): Lets you write unified parameterized tests that run with `libFuzzer`, `AFL++`, `Honggfuzz`, or symbolic execution (`angr`/`KLEE`). In practice, it leans toward C++ (GoogleTest-style macros).

#### Mutation Testing

Mutation testing checks that unit tests catch regressions, instead of only running lines without assertions.

- **`Mull`**: Leading C/C++ mutation tool using an LLVM IR compiler plugin (`mull-ir-frontend`). It supports **LLVM 16 through LLVM 23**, injects mutants into a single binary, and evaluates them fast in subprocesses. **Operational limit**: **Missing from upstream Nixpkgs** (requires a custom Nix derivation or CI container).
- **`Dredd`** (recent research/open-source): Scalable source-level mutation for large C/C++ codebases.
- **`dextool mutate`**: Clang AST mutation tool (written in D, heavy setup, missing from Nixpkgs).
- **`universalmutator`** (Trail of Bits): Regex-based Python tool. It is less accurate, but simple to deploy for one-off checks.
- **Verdict for `template-c`**: Exclude from the default local critical path (missing from Nixpkgs). Document it as an optional nightly CI gate (`Mull` container or custom Nix overlay).

#### Fault Injection and Chaos

- **`libfiu`** injects faults into POSIX syscalls and custom points, and **`failmalloc`** makes `malloc` return `NULL`. Both test OOM and I/O resilience, but both are **missing from upstream Nixpkgs**.
- **Recommended 100% Nix-native alternative in `template-c`**: Use **`-Wl,--wrap=malloc,calloc,realloc`** with **`CMocka`** to trigger deterministic allocation failures on the *N*-th call for every public function. This strictly verifies zero leaks and clean state on OOM.

---

### Category 7 — Formal Verification, Contracts, Symbolic Execution, and Research (2022-2026)

#### Open-Source Formal Verification Tools

1. **`Frama-C` (versions 32 Germanium to 34 Selenium in 2025-2026, `pkgs.frama-c`)**:
   - Built by CEA-List and Inria; industrial and academic reference focused only on C.
   - **`Eva` plugin** (abstract interpretation): Proves the absence of runtime errors (array overflows, division by zero, integer overflows, invalid pointers) without full contracts.
   - **`WP` plugin** (deductive verification): Proves C code matches formal **ACSL** (*ANSI/ISO C Specification Language*) specifications using SMT solvers (`Alt-Ergo`, `Z3`, `CVC5`).
   - Versions 32-34 improve C23 parsing and ACSL predicates.
2. **`CBMC` (v6.x, `pkgs.cbmc`)**:
   - Bit-precise Bounded Model Checker used in production on AWS `s2n-tls`, FreeRTOS, and the Linux kernel.
   - Automatically verifies memory bounds, pointers, overflows, and assertions (`__CPROVER_assert`, `__CPROVER_assume`) on critical functions (binary parsers, cryptographic logic, state machines) without heavy tooling.
   - **Verdict**: **Best formal entry point** for the optional `--formal` gate in `template-c` (available in Nixpkgs with a reasonable learning curve).
3. **`ESBMC`**:
   - SMT model checker supporting multi-threaded C and floating-point analysis, with recent *ESBMC-AI* work combining LLMs and invariant generation. **Missing from Nixpkgs**.
4. **`KLEE` (`pkgs.klee`) and `SeaHorn`**:
   - `KLEE` (LLVM IR symbolic execution) generates test cases for deep paths and finds memory bugs. Complex loops can cause path explosion.
   - `SeaHorn` (LLVM verification using Constrained Horn Clauses) remains mostly a research and specialized verification tool (**missing from Nixpkgs**).

#### Memory Safety for C: Research and Compilers (2024-2026)

| Initiative | Technical Approach | 2025-2026 Status | Impact for `template-c` |
| :--- | :--- | :--- | :--- |
| **Clang `-fbounds-safety`** (Apple / LLVM) | C extension with bounds annotations (`__counted_by`, `__sized_by`, `__single`), compiler checks, redundant-check removal (`ConstraintElimination`), and C ABI compatibility. | Upstream integration in progress in LLVM 20-22; strong alignment with GCC 15/16 `counted_by`. | **Priority path**: adopt a portable `COUNTED_BY(n)` macro on flexible array members now. |
| **`Fil-C`** (Filip Pizlo) | Clang 20 fork with invisible capabilities (*InvisiCaps*) and a precise concurrent garbage collector on standard hardware (x86_64/ARM64). | Very active open-source project; builds OpenSSH, CPython, and LibreOffice with almost no changes; noticeable CPU/RAM cost. | Watch as a **high-security test and sandboxing target**; unsuitable for strict bare-metal or real-time work. |
| **`TrapC`** (Robin Rowe) | ISO WG14 N3423 proposal (Feb. 2025): removes UB, `goto`, and `union`; adds `trap`, `alias`, and safe pointers (*MSP*) without GC. | Early compiler implementation; non-standard dialect. | Monitor only — do not couple `template-c` to it. |
| **`Checked C` / `3C`** | Checked pointers (`_Ptr`, `_Array_ptr`) plus the `3C` automatic migration tool. | Stable v1.0 specification, but community momentum shifted to upstream LLVM `-fbounds-safety`. | Monitor only. |

#### Coding Standards (MISRA C and SEI CERT C)

- **MISRA C:2023 and MISRA C:2025**: MISRA C:2023 adds C11/C17 coverage (atomics, threads). **MISRA C:2025** refines rules (for example, *Rule 8.18* on tentative definitions in headers) and prepares for modern C. Apply it primarily in the `template-embedded-c` child template (automotive ISO 26262, medical IEC 62304, avionics DO-178C).
- **SEI CERT C**: Focuses on security (preventing CVEs and CWEs). Use it directly in `template-c` through `clang-tidy` `cert-*` checks and `cppcheck`.

---

### Category 8 — Harness Engineering for AI Agents and Inheritable Architecture (`template-c` -> `template-<techno>-c`)

#### Why C Needs a Deterministic Harness for AI Agents

Benchmarks from 2025-2026 (`CyberSecEval 4`, `SecVulEval`, `CWEval`, `LLM-CSEC`) show four structural weaknesses of AI agents in C:
1. **High memory-vulnerability rate** (12% to 65% depending on the task): `strcpy`/`sprintf` calls, unchecked `malloc` results, and integer overflows in `count * sizeof(T)`.
2. **Interprocedural blindness** (*context starvation*): On `SecVulEval`, even top models peak around ~24% F1 when locating bugs across real multi-file C projects.
3. **Build-system bypass**: Without explicit guardrails, an agent runs `gcc src/foo.c` directly, ignores `CMakePresets.json`, leaves `compile_commands.json` stale, and hides strict-flag errors.
4. **Context bloat**: Verbose output from CMake, `clang-tidy`, or `valgrind` fills the agent context window. Every gate must stay **silent on pass, and print compact, actionable diagnostics on failure**.

#### Layered Verification Gates (Aligned with `template-base`)

Run each gate with `scripts/verify.sh <flag>`, which delegates to modules in `scripts/verify.d/`. On pass, output stays empty or shows one status line. On failure, the script prints the exact file path, line number, rule name, and reproduction command.

| Gate (`verify.sh`) | Tools Run | CMake Preset Used | Target Latency | `lefthook` Hook | Blocking in CI |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `--format` | `treefmt --fail-on-change` (`clang-format`, `gersemi`) | None | < 2 s | `pre-commit` | Yes |
| `--lint` | Clang `-Werror` build, `clang-tidy`, `cppcheck`, `lizard` | `clang-dev` | 5-20 s | `pre-push` (incremental) | Yes |
| `--unit` | `ctest --output-on-failure` (CMocka) + `gcovr` (line/branch limits) | `gcc-coverage` | 5-20 s | `pre-push` | Yes |
| `--sanitizers` | Build + `ctest` with **ASan + UBSan + LSan** (+ `clang-tsan` if threaded) | `clang-asan-ubsan` | 10-30 s | Manual / agent before task end | Yes |
| `--security` | GCC `-fanalyzer` + `gcc-release-hardened` build + `checksec --format=json` + `conftest` + `semgrep` + `betterleaks` + `syft`/`trivy` | `gcc-analyzer` & `gcc-release-hardened` | 20-60 s | `betterleaks` in `pre-commit`, rest in CI | Yes |
| `--fuzz` | Corpus replay + `libFuzzer` smoke run (`-max_total_time=15`) | `clang-fuzz` | 15-45 s | CI PR | Yes (if `enable_fuzzing`) |
| `--abi` | `abidw` + `abidiff` against versioned `.abi` baseline | `gcc-debug` | 2-5 s | CI PR | Yes (if `project_type == library`) |
| `--valgrind` | `valgrind --leak-check=full --track-origins=yes` on `ctest` | `gcc-debug` | 30-120 s | Nightly CI / opt-in | Recommended |
| `--formal` | `cbmc` (or `frama-c -eva`) on declared critical targets | Dedicated | 1-10 min | Nightly CI / opt-in | Opt-in |
| `--all` | Runs `--format`, `--lint`, `--unit`, `--sanitizers`, `--security`, `--fuzz` (if active), `--abi` (if library) | Multi-presets | 1-3 min | Final agent & CI gate | Yes |

#### `.agents/stack-c.md` Rules Against Common LLM Pitfalls

`.agents/stack-c.md` (loaded automatically by `AGENTS.md`) must state verifiable bans and mandatory patterns:
1. **Build only through presets**: Always use `cmake --preset <name>` and `cmake --build --preset <name>`. Never call `gcc` or `clang` directly.
2. **Banned functions (checked by Semgrep and `clang-tidy`)**: `gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `scanf("%s")`, `strncpy` (risk of missing `\0`), `strtok`, `atoi`/`atol`/`atof`, `rand`/`srand`, `system`, `mktemp`, `tmpnam`.
3. **Safe arithmetic and bounds**: Use `size_t` for sizes and indices. Never decrement a `size_t` with `i >= 0`. Use `<stdckdint.h>` (`ckd_mul`, `ckd_add`) in C23 (or `__builtin_mul_overflow`) before any dynamic allocation. Annotate flexible arrays with `COUNTED_BY(field)`.
4. **Zero VLAs and zero uninitialized memory**: Never use variable-length arrays (`-Wvla`). Initialize variables at declaration (`= {0}` or `= {}` in C23). Prefer `calloc` over `malloc` when cost is small.
5. **Deterministic resource cleanup**: Use a single `goto cleanup;` exit path to free memory, file descriptors, and locks. Set pointers to `nullptr` after `free` if they stay in scope. Document ownership in every header.
6. **Symbol visibility (`project_type == library`)**: Mark every internal symbol `static`. Compile with `-fvisibility=hidden` and use an explicit export macro (`MYLIB_API`) only on public APIs in `include/<pkg>/`.
7. **Mandatory agent loop**: After every `.c` or `.h` edit, run `./scripts/verify.sh --format --lint --sanitizers` before moving on. Run `./scripts/verify.sh --all` before finishing.

#### Inheritance Mechanisms (`template-base` -> `template-c` -> `template-<techno>-c`)

Copier inheritance must prevent merge conflicts during `copier update`. `template-c` strictly separates **parent-controlled files** from **child extension points**:

1. **Nix (`flake-parts`) — `nix/parts/c.nix`**:
   - Defines extensible options (`cToolchain.extraPackages`, `cToolchain.hardeningDisable`, `cToolchain.compilerPackages`) instead of a monolithic `flake.nix`.
   - `template-embedded-c` adds `nix/parts/embedded-c.nix` (`gcc-arm-embedded`, `openocd`, `probe-rs`, `unity-test`) and sets `hardeningDisable = [ "all" ]` for bare-metal cross-compilation.
   - `template-ebpf-c` adds `nix/parts/ebpf-c.nix` (`libbpf`, `bpftool`, `llvmPackages.clang-unwrapped` for `-target bpf`).
2. **Modular CMake — `cmake/` and `CMakePresets.json` v10**:
   - The root `CMakePresets.json` imports two files with `"include"`: `cmake/presets/c-base.json` (controlled by `template-c`) and `cmake/presets/local.json` (controlled by the child template or project).
   - `cmake/CompilerWarnings.cmake`, `cmake/Hardening.cmake`, `cmake/Sanitizers.cmake`, and `cmake/Coverage.cmake` define `INTERFACE` targets (`project_warnings`, `project_hardening`, `project_sanitizers`). A child template can extend or override these targets without rewriting `CMakeLists.txt`.
3. **Modular gates — `scripts/verify.d/`**:
   - The `scripts/verify.sh` router (inherited from `template-base`) discovers numbered scripts in `scripts/verify.d/`:
     - `10-c-format.sh`, `20-c-lint.sh`, `30-c-unit.sh`, `40-c-sanitizers.sh`, `50-c-security.sh`, `60-c-fuzz.sh`, `70-c-abi.sh`.
   - A child template inserts `55-embedded-size.sh` (Flash/RAM budget check with `arm-none-eabi-size`) or `55-ebpf-verifier.sh` (BPF load check) without changing parent scripts.
4. **Policy-as-Code — `policy/`**:
   - Each layer adds its own `.rego` files in `policy/` (`c_presets.rego`, `c_hardening.rego`, then `embedded_memory.rego` or `ebpf_caps.rego`). `conftest test` evaluates all of them together.
5. **Copier variables (`copier.yml`)**:
   - `project_type`: `executable` | `library` (enables `include/<pkg>/`, `<pkg>.pc.in`, `-fvisibility=hidden`, the `--abi` gate with `libabigail`, and CMake `install`/`export` targets).
   - `c_standard`: `23` (default) | `17` | `11`.
   - `test_framework`: `cmocka` (default) | `unity`.
   - `enable_threads`: `bool` (enables the `clang-tsan` preset in `--sanitizers`).
   - `enable_fuzzing`: `bool` (creates `fuzz/`, seed corpus, and the `--fuzz` gate).
   - `enable_formal`: `bool` (creates `formal/` with `cbmc` harnesses and the `--formal` gate).

---

## 3. Summary Comparison Matrix

> **Nixpkgs legend**: Verified attribute in upstream Nixpkgs (`pkgs.<attr>`), or `❌ Missing` when unavailable as a standard top-level package (requires a Nix overlay, vendoring, or container).

| Tool | Category | Maturity | Auto-Fix | SARIF | Nixpkgs | Cost / License | `template-c` Verdict |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **CMake (3.31/4.0) + Ninja** | 1 — Build | Production | No | No | `cmake`, `ninja` | Free / BSD-3, Apache-2.0 | **Mandatory core** |
| **Meson (1.7/1.8)** | 1 — Build | Production | No | No | `meson` | Free / Apache-2.0 | Outside-template alternative |
| **`pkgconf`** | 1 — Dependencies | Production | No | No | `pkgconf` | Free / ISC | **Mandatory core** |
| **`clang-format`** | 1 — Formatting | Production | **Yes** | No | `clang-tools` | Free / Apache-2.0 | **Mandatory core** (with `treefmt`) |
| **`gersemi`** | 1 — CMake Formatting | Production | **Yes** | No | `gersemi` | Free / MPL-2.0 | **Mandatory core** (with `treefmt`) |
| **`cmake-format`** | 1 — CMake Formatting | Declining | Yes | No | `cmake-format` | Free / GPL-3.0 | Replaced by `gersemi` |
| **`treefmt-nix`** | 1 — Format Runner | Production | **Yes** | No | Flake (`treefmt-nix`) | Free / MIT | **Mandatory core** |
| **`ccache` / `mold`** | 1 — Speedup | Production | No | No | `ccache`, `mold` | Free / GPL-3.0, MIT | Optional (devShell) |
| **Clang (20/21/22)** | 2 — Compiler | Production | No | Native (`-fdiagnostics-format`) | `llvmPackages_20/21.clang` | Free / Apache-2.0 | **Mandatory core** (dev/lint/fuzz) |
| **GCC (15/16)** | 2 — Compiler | Production | No | Native (`-fdiagnostics-add-output`) | `gcc15` / `gcc` | Free / GPL-3.0 | **Mandatory core** (analyzer/release) |
| **`clang-tidy`** | 2 — Semantic Linter | Production | Partial (`--fix`) | Native (LLVM 20+) / `CodeChecker` | `clang-tools` | Free / Apache-2.0 | **Mandatory core** (`--lint`) |
| **`include-what-you-use`** | 2 — Header Hygiene | Mature (Clang-coupled) | Yes (`fix_includes`) | No | `include-what-you-use` | Free / NCSA | Optional (`--iwyu`, libs) |
| **`cppcheck` (2.16-2.19)** | 3 — Static Analysis | Production | No | **Native** (2.16+) | `cppcheck` | Free / GPL-3.0 (Paid Premium) | **Mandatory core** (`--lint`) |
| **GCC `-fanalyzer`** | 3 — Static Analysis | Production (C) | No | **Native** (GCC 15+) | `gcc` | Free / GPL-3.0 | **Mandatory core** (`--security`) |
| **`CodeChecker` (6.25+)** | 3 — CSA Aggregator | Production | No | **Native** | `codechecker` | Free / Apache-2.0 | Recommended (unified CI SARIF) |
| **Meta `Infer`** | 3 — Static Analysis | Production (heavy) | No | With converter | `infer` | Free / MIT | Optional advanced CI |
| **`flawfinder`** | 3 — Lexical Scanner | Mature (limited) | No | **Native** | `flawfinder` | Free / GPL-2.0 | Secondary (overlaps Semgrep) |
| **`splint`** | 3 — Static Analysis | **Obsolete** | No | No | `splint` | Free / GPL-2.0 | **Ban** (no C11/C23 support) |
| **`lizard`** | 3 — Complexity | Production | No | No | `python3Packages.lizard` | Free / MIT | **Mandatory core** (`--lint`) |
| **`libabigail` (`abidiff`)** | 3 — ABI Stability | Production | No | No | `libabigail` | Free / Apache-2.0 | **Mandatory if `library`** (`--abi`) |
| **PVS-Studio / Coverity** | 3 — Commercial SAST | Enterprise | No | **Native** | ❌ Missing (proprietary) | Commercial (free OSS) | Outside baseline (enterprise option) |
| **Polyspace / Astrée** | 3/7 — Commercial Formal | Critical Enterprise | No | **Native** | ❌ Missing (proprietary) | Commercial | Outside baseline (certified `embedded`) |
| **`checksec`** | 4 — Binary Audit | Production | No | No (JSON -> OPA) | `checksec` | Free / BSD-3 | **Mandatory core** (`--security`) |
| **`checksec.rs` / `hardening-check`** | 4 — Binary Audit | Production | No | No (JSON) | ❌ Missing | Free / BSD / GPL | Replaced by `pkgs.checksec` |
| **`Semgrep`** | 4 — Rule SAST | Production (limited in C) | Partial | **Native** | `semgrep` | Free (LGPL) / Pro | **Mandatory** (banned C APIs) |
| **`CodeQL`** | 4 — Deep SAST | Production | No | **Native** | ❌ Missing (GitHub CLI) | Free OSS / GHAS | Optional CI workflow |
| **`OPA / Conftest`** | 4 — Policy-as-Code | Production | No | With plugin | `conftest` | Free / Apache-2.0 | **Mandatory core** (`--security`) |
| **`betterleaks`** | 4 — Secrets | Production | No | **Native** | `betterleaks` | Free / MIT | **Mandatory core** (pre-commit/CI) |
| **`syft` + `Trivy`** | 4 — SBOM & CVE | Production | No | **Native** (Trivy) | `syft`, `trivy` | Free / Apache-2.0 | **Mandatory core** (`--security`) |
| **ASan / UBSan / LSan / TSan** | 5 — Sanitizers | Production | No | No | Built into Clang/GCC | Free / Apache-2.0, GPL | **Mandatory core** (`--sanitizers`) |
| **MSan / RTSan / TySan** | 5 — Advanced Sanitizers | Production (targeted) | No | No | Built into Clang 20+ | Free / Apache-2.0 | Specialized (RT/TBAA/MSan rebuild) |
| **`Valgrind` (3.24-3.26)** | 5 — Dynamic Analysis | Production | No | No (XML) | `valgrind` | Free / GPL-3.0 (3.26+) | Recommended (`--valgrind`, CI) |
| **`CMocka`** | 5 — Tests & Mocking | Production | No | No (JUnit/TAP) | `cmocka` | Free / Apache-2.0 | **Mandatory default** (`--unit`) |
| **`Unity`** | 5 — Embedded Tests | Production | No | No (TAP) | `unity-test` | Free / MIT | Option for `template-embedded-c` |
| **`Check` / `Criterion`** | 5 — Isolated Tests | Production | No | No (XML/JSON) | `check`, `criterion` | Free / LGPL / MIT | POSIX alternatives |
| **`gcovr` (8+) / `llvm-cov`** | 5 — Coverage & MC/DC | Production | No | No (Cobertura/JSON) | `gcovr`, `llvmPackages.llvm` | Free / BSD / Apache-2.0 | **Mandatory core** (`--unit`) |
| **`libFuzzer`** | 6 — CI Fuzzing | Maintenance (std interface) | No | No | Built into Clang | Free / Apache-2.0 | **Core if `enable_fuzzing`** (`--fuzz`) |
| **`AFL++` (4.x)** | 6 — Deep Fuzzing | Production | No | No | `aflplusplus` | Free / Apache-2.0 | Recommended (long CI runs) |
| **`Honggfuzz`** | 6 — Hardware Fuzzing | Production | No | No | `honggfuzz` | Free / Apache-2.0 | Optional (multi-thread / Intel PT) |
| **`Mull` (LLVM 16-23)** | 6 — Mutation Testing | Mature | No | No | ❌ Missing | Free / Apache-2.0 | Optional CI (container/overlay) |
| **`theft` / `libfiu`** | 6 — PBT / Chaos | Niche / Stable | No | No | ❌ Missing | Free / ISC / Public Domain | Optional (replaced by `--wrap` OOM) |
| **`CBMC` (6.x)** | 7 — Model Checking | Production | No | With JSON/SARIF | `cbmc` | Free / BSD-4 | **Default if `enable_formal`** (`--formal`) |
| **`Frama-C` (32-34)** | 7 — Formal Proof | Production (critical) | No | With plugin | `frama-c` | Free / LGPL-2.1 | Recommended (critical / embedded) |
| **`ESBMC` / `SeaHorn`** | 7 — Formal Verification | Research / Industrial | No | Partial | ❌ Missing | Free / Apache-2.0, BSD | Monitor / specialized |
| **`KLEE`** | 7 — Symbolic Execution | Mature (research+) | No | No | `klee` | Free / NCSA | Optional (test generation) |
| **`Fil-C` / `TrapC`** | 7 — Memory-Safe C | Experimental / Active | No | No | ❌ Missing | BSD/Apache (Fil-C) | 2026 watch list (non-standard) |

---

## 4. Major Blind Spots of the C Ecosystem in 2026

Even with complete state-of-the-art tooling, eight structural weaknesses remain in 2026. `template-c` must address them explicitly:

1. **No standard lockfile or canonical package manager**: Unlike Cargo (`Cargo.lock`), uv (`uv.lock`), or Go (`go.sum`), C has no standard manifest. Vendored libraries in `third_party/` often escape `syft` and `trivy`, creating an EU CRA compliance risk. *Mitigation*: Require dependencies through `flake.lock` (Nix) and ban undeclared vendoring with an SBOM/Conftest policy.
2. **Preprocessor opacity and `#ifdef` explosion**: Static analyzers (`clang-tidy`, `cppcheck`, `-fanalyzer`, `CBMC`) check only the active preprocessed branch. Dead or vulnerable code hidden behind `#ifdef TARGET_ARM` goes unseen on an x86_64 runner. *Mitigation*: Minimize `#ifdef` blocks, use separate implementation files for dependency injection, and test a preset matrix in CI.
3. **`compile_commands.json` split between GCC and Clang**: Modern analysis tools (`clangd`, `clang-tidy`, IWYU) rely on Clang, while Linux/embedded hardening and `-fanalyzer` often rely on GCC. Mixing flags in one compilation database breaks linting. *Mitigation*: Isolate build directories by compiler (`build/clang-*` and `build/gcc-*`).
4. **Dynamic blind spot for uninitialized reads**: ASan does not detect uninitialized memory reads. MSan requires recompiling all linked libraries. `-ftrivial-auto-var-init=zero` hides the logic bug by zeroing memory. Valgrind Memcheck is slow (20x to 50x) and incompatible with ASan. *Mitigation*: Combine `-Wuninitialized`, GCC `-fanalyzer`, and a dedicated `Valgrind` run on an uninstrumented Debug binary.
5. **Hard limits of binary hardening**: `_FORTIFY_SOURCE=3`, Full RELRO, PIE, CET/PAC, and Stack Canaries make exploitation much harder. They do not prove the absence of memory corruption. `-fbounds-safety` progresses in upstream LLVM but has only partial Linux ecosystem adoption. `Fil-C` adds garbage collection and overhead that do not fit strict embedded systems.
6. **Combinatorial cost of mutually exclusive dynamic tools**: You cannot run ASan, TSan, MSan, TySan, Valgrind, and Coverage in the same binary. Full dynamic testing needs 3 to 5 separate builds in CI. Use `ccache`, `mold`, and split gates (`--unit`, `--sanitizers`, `--valgrind`).
7. **Gaps in upstream Nixpkgs for advanced disciplines**: Several useful C tools (`mull`, `esbmc`, `libfiu`, `theft`, `checksec-rs`) lack standard upstream Nixpkgs packages. Using them requires custom derivations or dedicated OCI images in CI.
8. **Undecidable rules and false confidence with AI agents**: Linters check decidable rules (syntax, local types, banned APIs). They miss protocol invariants, complex object lifetimes, and logical races. Without unit tests, fuzzing (`LLVMFuzzerTestOneInput`), and formal checks (`CBMC`) on untrusted parsers, an AI agent can pass compilation and still add an exploitable bug.

---

## 5. Reference Architecture and Concrete Configuration Snippets

### Target Directory Tree of `template-c` (Overlaid on `template-base`)

```text
.
├── AGENTS.md                        # Inherited from template-base; imports .agents/stack-c.md
├── .agents/
│   └── stack-c.md                   # C-specific agent rules, banned APIs, preset workflow
├── .clang-format                    # Deterministic C23 formatting rules
├── .clang-tidy                      # Strict pure-C semantic lint profile
├── .semgrep/
│   └── c-security.yml               # Custom rules banning unsafe C APIs
├── CMakeLists.txt                   # Root project definition (executable or library)
├── CMakePresets.json                # Schema v10 root; includes c-base.json + local.json
├── cmake/
│   ├── CompilerWarnings.cmake       # Strict GCC + Clang warning target
│   ├── Hardening.cmake              # OpenSSF 2025-2026 hardening + reproducible builds
│   ├── Sanitizers.cmake             # ASan/UBSan/LSan/TSan/Fuzz target helpers
│   ├── Coverage.cmake               # GCC gcov/MC/DC & Clang llvm-cov helpers
│   └── presets/
│       ├── c-base.json              # Managed by template-c (do not edit in child)
│       └── local.json               # Extension hook for child templates (embedded/ebpf)
├── nix/
│   └── parts/
│       └── c.nix                    # flake-parts module (devShell, treefmt, checks)
├── policy/
│   ├── c_presets.rego               # Enforces required hardening flags in presets
│   └── c_hardening.rego             # Enforces checksec JSON security properties
├── scripts/
│   ├── verify.sh                    # Inherited dispatcher from template-base
│   └── verify.d/
│       └── c-verify.sh              # C layered gates (--format..--all)
├── include/<pkg>/                   # Public headers (when project_type == library)
├── src/                             # C23 implementation sources
├── tests/                           # CMocka unit & OOM fault-injection tests
├── fuzz/                            # LLVMFuzzerTestOneInput harnesses + seed corpus
└── formal/                          # Optional CBMC / Frama-C proof harnesses
```

---

### 5.1 `.clang-tidy` (Strict Pure-C Profile)

```yaml
# Strict clang-tidy configuration for pure C (C11/C17/C23) projects.
# Exclude C++-only check families to prevent noise and false positives.
Checks: >
  -*,
  bugprone-*,
  cert-*,
  clang-analyzer-*,
  misc-*,
  performance-*,
  portability-*,
  readability-*,
  -bugprone-easily-swappable-parameters,
  -clang-analyzer-osx.*,
  -misc-include-cleaner,
  -readability-identifier-length,
  -readability-magic-numbers

WarningsAsErrors: '*'
HeaderFilterRegex: '^(include|src)/.*'
FormatStyle: file

CheckOptions:
  - key: readability-function-cognitive-complexity.Threshold
    value: '25'
  - key: readability-identifier-naming.FunctionCase
    value: lower_case
  - key: readability-identifier-naming.VariableCase
    value: lower_case
  - key: readability-identifier-naming.MacroDefinitionCase
    value: UPPER_CASE
  - key: readability-identifier-naming.ConstantCase
    value: UPPER_CASE
  - key: readability-identifier-naming.TypedefCase
    value: lower_case
  - key: cert-err33-c.WarnOnUnusedReturnValue
    value: 'true'
```

---

### 5.2 `.clang-format` (Deterministic C23 Formatting)

```yaml
# Deterministic C23 formatting rules based on LLVM style.
BasedOnStyle: LLVM
Language: Cpp
Standard: Latest
IndentWidth: 4
TabWidth: 4
UseTab: Never
ColumnLimit: 100
BreakBeforeBraces: Attach
PointerAlignment: Right
AlignConsecutiveAssignments: None
AlignConsecutiveDeclarations: None
AllowShortFunctionsOnASingleLine: None
AllowShortIfStatementsOnASingleLine: Never
AllowShortLoopsOnASingleLine: false
InsertBraces: true
SortIncludes: CaseSensitive
IncludeBlocks: Regroup
IncludeCategories:
  # Keep the corresponding header first, then system headers, then project headers.
  - Regex: '^<.*\.h>$'
    Priority: 1
  - Regex: '^".*"$'
    Priority: 2
ReflowComments: true
```

---

### 5.3 `CMakePresets.json` (Version 10 with Child Inheritance)

```json
{
  "$schema": "https://cmake.org/cmake/help/latest/_downloads/3e2d73bff478d88a7de0de736ba5e361/schema.json",
  "version": 10,
  "$comment": "Root presets file. Extend presets in cmake/presets/local.json without editing this file.",
  "cmakeMinimumRequired": {
    "major": 3,
    "minor": 31,
    "patch": 0
  },
  "include": [
    "cmake/presets/c-base.json",
    "cmake/presets/local.json"
  ]
}
```

**`cmake/presets/c-base.json`** (controlled by `template-c`):

```json
{
  "version": 10,
  "configurePresets": [
    {
      "name": "base",
      "hidden": true,
      "generator": "Ninja",
      "binaryDir": "${sourceDir}/build/${presetName}",
      "cacheVariables": {
        "CMAKE_C_STANDARD": "23",
        "CMAKE_C_STANDARD_REQUIRED": "ON",
        "CMAKE_C_EXTENSIONS": "OFF",
        "CMAKE_EXPORT_COMPILE_COMMANDS": "ON",
        "ENABLE_WERROR": "ON"
      }
    },
    {
      "name": "clang-dev",
      "inherits": "base",
      "displayName": "Clang Debug (Primary compile_commands.json)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "clang",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "clang-asan-ubsan",
      "inherits": "clang-dev",
      "displayName": "Clang ASan + UBSan + LSan",
      "cacheVariables": {
        "ENABLE_ASAN": "ON",
        "ENABLE_UBSAN": "ON"
      }
    },
    {
      "name": "clang-tsan",
      "inherits": "clang-dev",
      "displayName": "Clang ThreadSanitizer",
      "cacheVariables": {
        "ENABLE_TSAN": "ON"
      }
    },
    {
      "name": "clang-fuzz",
      "inherits": "clang-asan-ubsan",
      "displayName": "Clang libFuzzer + ASan + UBSan",
      "cacheVariables": {
        "ENABLE_FUZZING": "ON"
      }
    },
    {
      "name": "gcc-debug",
      "inherits": "base",
      "displayName": "GCC Debug (Valgrind and ABI target)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "gcc",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "gcc-coverage",
      "inherits": "gcc-debug",
      "displayName": "GCC Coverage + MC/DC",
      "cacheVariables": {
        "ENABLE_COVERAGE": "ON"
      }
    },
    {
      "name": "gcc-analyzer",
      "inherits": "gcc-debug",
      "displayName": "GCC Static Analyzer (-fanalyzer + SARIF)",
      "cacheVariables": {
        "ENABLE_GCC_ANALYZER": "ON"
      }
    },
    {
      "name": "gcc-release-hardened",
      "inherits": "base",
      "displayName": "GCC Hardened Release (OpenSSF baseline)",
      "cacheVariables": {
        "CMAKE_C_COMPILER": "gcc",
        "CMAKE_BUILD_TYPE": "Release",
        "ENABLE_HARDENING": "ON",
        "CMAKE_POSITION_INDEPENDENT_CODE": "ON"
      }
    }
  ],
  "buildPresets": [
    { "name": "clang-dev", "configurePreset": "clang-dev" },
    { "name": "clang-asan-ubsan", "configurePreset": "clang-asan-ubsan" },
    { "name": "clang-tsan", "configurePreset": "clang-tsan" },
    { "name": "clang-fuzz", "configurePreset": "clang-fuzz" },
    { "name": "gcc-debug", "configurePreset": "gcc-debug" },
    { "name": "gcc-coverage", "configurePreset": "gcc-coverage" },
    { "name": "gcc-analyzer", "configurePreset": "gcc-analyzer" },
    { "name": "gcc-release-hardened", "configurePreset": "gcc-release-hardened" }
  ],
  "testPresets": [
    {
      "name": "test-base",
      "hidden": true,
      "output": { "outputOnFailure": true }
    },
    { "name": "clang-dev", "inherits": "test-base", "configurePreset": "clang-dev" },
    {
      "name": "clang-asan-ubsan",
      "inherits": "test-base",
      "configurePreset": "clang-asan-ubsan",
      "environment": {
        "ASAN_OPTIONS": "detect_leaks=1:detect_stack_use_after_return=1:strict_string_checks=1:abort_on_error=1",
        "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1"
      }
    },
    { "name": "clang-tsan", "inherits": "test-base", "configurePreset": "clang-tsan" },
    { "name": "gcc-coverage", "inherits": "test-base", "configurePreset": "gcc-coverage" }
  ]
}
```

---

### 5.4 `cmake/CompilerWarnings.cmake` and `cmake/Hardening.cmake`

```cmake
# cmake/CompilerWarnings.cmake
# Attach strict GCC and Clang compiler warnings to an INTERFACE target.

function(target_set_strict_warnings target_name)
    option(ENABLE_WERROR "Treat compiler warnings as errors" ON)

    set(COMMON_WARNINGS
        -Wall
        -Wextra
        -Wpedantic
        -Wshadow
        -Wconversion
        -Wsign-conversion
        -Wdouble-promotion
        -Wformat=2
        -Werror=format-security
        -Wstrict-prototypes
        -Wold-style-definition
        -Wmissing-prototypes
        -Wnull-dereference
        -Wundef
        -Wvla
        -Wcast-align=strict
        -Wcast-qual
        -Wwrite-strings
        -Wimplicit-fallthrough
        -Wswitch-enum
        -Wuninitialized
        -Werror=date-time
    )

    set(GCC_ONLY_WARNINGS
        -Wduplicated-cond
        -Wduplicated-branches
        -Wlogical-op
        -Wformat-overflow=2
        -Wformat-truncation=2
        -Wtrampolines
    )

    set(CLANG_ONLY_WARNINGS
        -Wshorten-64-to-32
        -Wcomma
        -Wconditional-uninitialized
        -Wthread-safety
    )

    if(ENABLE_WERROR)
        list(APPEND COMMON_WARNINGS -Werror)
    endif()

    target_compile_options(
        ${target_name}
        INTERFACE
            $<$<C_COMPILER_ID:GNU>:${COMMON_WARNINGS} ${GCC_ONLY_WARNINGS}>
            $<$<C_COMPILER_ID:Clang>:${COMMON_WARNINGS} ${CLANG_ONLY_WARNINGS}>
    )
endfunction()
```

```cmake
# cmake/Hardening.cmake
# Apply OpenSSF 2025-2026 hardening flags and reproducible build mappings.

function(target_enable_hardening target_name is_executable)
    # Strip absolute paths from DWARF debug info and __FILE__ macros.
    target_compile_options(
        ${target_name}
        INTERFACE
            "-ffile-prefix-map=${CMAKE_SOURCE_DIR}=."
            "-ffile-prefix-map=${CMAKE_BINARY_DIR}=build"
    )

    if(NOT ENABLE_HARDENING)
        return()
    endif()

    set(HARDEN_COMPILE_FLAGS
        -O2
        -U_FORTIFY_SOURCE
        -D_FORTIFY_SOURCE=3
        -fstrict-flex-arrays=3
        -ftrivial-auto-var-init=zero
        -fstack-protector-strong
        -fstack-clash-protection
        -fno-delete-null-pointer-checks
        -fno-strict-overflow
    )

    if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|AMD64")
        list(APPEND HARDEN_COMPILE_FLAGS -fcf-protection=full)
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
        list(APPEND HARDEN_COMPILE_FLAGS -mbranch-protection=standard)
    endif()

    set(HARDEN_LINK_FLAGS
        -Wl,-z,relro
        -Wl,-z,now
        -Wl,-z,noexecstack
        -Wl,--as-needed
        -Wl,--no-copy-dt-needed-entries
    )

    if(is_executable)
        list(APPEND HARDEN_COMPILE_FLAGS -fPIE)
        list(APPEND HARDEN_LINK_FLAGS -pie -Wl,-z,nodlopen)
    endif()

    target_compile_options(${target_name} INTERFACE ${HARDEN_COMPILE_FLAGS})
    target_link_options(${target_name} INTERFACE ${HARDEN_LINK_FLAGS})
endfunction()
```

---

### 5.5 `nix/parts/c.nix` (Inheritable `flake-parts` Module)

```nix
# nix/parts/c.nix
# Reusable flake-parts module for template-c and child templates.
{ ... }:
{
  perSystem =
    { pkgs, lib, ... }:
    let
      llvm = pkgs.llvmPackages_20;

      # Base C toolchain packages. Child templates can append to this list.
      cBasePackages = with pkgs; [
        # Build and compilation
        cmake
        ninja
        pkgconf
        gcc15
        llvm.clang
        clang-tools
        ccache
        mold

        # Static analysis, metrics, and ABI
        cppcheck
        codechecker
        python3Packages.lizard
        libabigail

        # Testing, coverage, and dynamic analysis
        cmocka
        gcovr
        valgrind
        aflplusplus

        # Security, policy, and supply chain
        checksec
        semgrep
        conftest
        betterleaks
        syft
        trivy

        # Formatting
        gersemi
      ];
    in
    {
      treefmt = {
        projectRootFile = "flake.nix";
        programs = {
          clang-format = {
            enable = true;
            package = pkgs.clang-tools;
          };
          gersemi.enable = true;
        };
      };

      devShells.default = pkgs.mkShell {
        packages = cBasePackages;

        # Disable Nix cc-wrapper fortify in devShell so -O0 debug and ASan presets build cleanly.
        # Production hardening is enforced explicitly by CMake gcc-release-hardened preset.
        hardeningDisable = [ "fortify" ];

        shellHook = ''
          export CMAKE_GENERATOR=Ninja
        '';
      };
    };
}
```

---

### 5.6 `scripts/verify.d/c-verify.sh` (Silent-on-Success Gates)

```bash
#!/usr/bin/env bash
# Silent-on-success verification gate runner for template-c.
# Invoked by template-base scripts/verify.sh with flags:
#   --format | --lint | --unit | --sanitizers | --security | --fuzz | --abi | --all
set -euo pipefail

PROJECT_TYPE="${PROJECT_TYPE:-executable}"
ENABLE_FUZZING="${ENABLE_FUZZING:-false}"
ENABLE_THREADS="${ENABLE_THREADS:-false}"
COV_MIN_LINE="${COV_MIN_LINE:-90}"
COV_MIN_BRANCH="${COV_MIN_BRANCH:-80}"

run_silent() {
    local label="$1"
    shift
    local log_file
    log_file="$(mktemp)"
    if ! "$@" >"${log_file}" 2>&1; then
        printf '[FAIL] %s\n' "${label}" >&2
        cat "${log_file}" >&2
        rm -f "${log_file}"
        return 1
    fi
    rm -f "${log_file}"
}

gate_format() {
    run_silent "format (clang-format + gersemi)" treefmt --fail-on-change
}

gate_lint() {
    run_silent "configure clang-dev" cmake --preset clang-dev
    run_silent "build clang-dev (-Werror)" cmake --build --preset clang-dev
    # Run clang-tidy across all C translation units using Clang compile_commands.json.
    run_silent "clang-tidy" bash -c '
        mapfile -t files < <(find src -type f -name "*.c" | sort)
        [ "${#files[@]}" -eq 0 ] || clang-tidy -p build/clang-dev --quiet "${files[@]}"
    '
    run_silent "cppcheck" cppcheck \
        --project=build/clang-dev/compile_commands.json \
        --enable=warning,style,performance,portability \
        --inconclusive --check-level=normal --inline-suppr \
        --error-exitcode=1 --suppress=missingIncludeSystem --quiet
    run_silent "lizard complexity" lizard -C 15 -L 80 -a 6 -w src/
}

gate_unit() {
    run_silent "configure gcc-coverage" cmake --preset gcc-coverage
    run_silent "build gcc-coverage" cmake --build --preset gcc-coverage
    run_silent "ctest (CMocka)" ctest --preset gcc-coverage
    run_silent "gcovr thresholds" gcovr \
        --root . --filter 'src/' \
        --fail-under-line "${COV_MIN_LINE}" \
        --fail-under-branch "${COV_MIN_BRANCH}" \
        --txt-summary
}

gate_sanitizers() {
    run_silent "configure clang-asan-ubsan" cmake --preset clang-asan-ubsan
    run_silent "build clang-asan-ubsan" cmake --build --preset clang-asan-ubsan
    run_silent "ctest (ASan+UBSan+LSan)" ctest --preset clang-asan-ubsan

    if [ "${ENABLE_THREADS}" = "true" ]; then
        run_silent "configure clang-tsan" cmake --preset clang-tsan
        run_silent "build clang-tsan" cmake --build --preset clang-tsan
        run_silent "ctest (TSan)" ctest --preset clang-tsan
    fi
}

gate_security() {
    run_silent "configure gcc-analyzer" cmake --preset gcc-analyzer
    run_silent "build gcc-analyzer (-fanalyzer)" cmake --build --preset gcc-analyzer

    run_silent "configure gcc-release-hardened" cmake --preset gcc-release-hardened
    run_silent "build gcc-release-hardened" cmake --build --preset gcc-release-hardened

    # Verify compiled binary hardening properties against Rego policy.
    run_silent "checksec + conftest" bash -c '
        bin="$(find build/gcc-release-hardened -maxdepth 2 -type f -executable | head -n 1)"
        [ -n "${bin}" ] || { echo "No hardened binary found"; exit 1; }
        checksec --format=json --file="${bin}" | conftest test -p policy/c_hardening.rego -
    '
    run_silent "conftest CMakePresets policy" conftest test -p policy/c_presets.rego cmake/presets/c-base.json
    run_silent "semgrep C security" semgrep --config .semgrep/c-security.yml --error --quiet src/ include/
    run_silent "betterleaks secrets" betterleaks detect --no-banner --exit-code 1
}

gate_fuzz() {
    [ "${ENABLE_FUZZING}" = "true" ] || return 0
    run_silent "configure clang-fuzz" cmake --preset clang-fuzz
    run_silent "build clang-fuzz" cmake --build --preset clang-fuzz
    run_silent "libFuzzer smoke run" bash -c '
        for fuzzer in build/clang-fuzz/fuzz/fuzz_*; do
            [ -x "${fuzzer}" ] || continue
            "${fuzzer}" fuzz/corpus -max_total_time=15 -rss_limit_mb=2048
        done
    '
}

gate_abi() {
    [ "${PROJECT_TYPE}" = "library" ] || return 0
    [ -f "abi/baseline.abi" ] || return 0
    run_silent "configure gcc-debug (ABI)" cmake --preset gcc-debug
    run_silent "build gcc-debug (ABI)" cmake --build --preset gcc-debug
    run_silent "abidiff check" bash -c '
        so="$(find build/gcc-debug -maxdepth 2 -type f -name "*.so" | head -n 1)"
        abidiff abi/baseline.abi "${so}"
    '
}

for arg in "$@"; do
    case "${arg}" in
        --format) gate_format ;;
        --lint) gate_lint ;;
        --unit) gate_unit ;;
        --sanitizers) gate_sanitizers ;;
        --security) gate_security ;;
        --fuzz) gate_fuzz ;;
        --abi) gate_abi ;;
        --all)
            gate_format
            gate_lint
            gate_unit
            gate_sanitizers
            gate_security
            gate_fuzz
            gate_abi
            ;;
        *)
            printf 'Unknown gate: %s\n' "${arg}" >&2
            exit 2
            ;;
    esac
done
```

---

### 5.7 `policy/c_hardening.rego` (OPA/Conftest Check on `checksec`)

```rego
# policy/c_hardening.rego
# Enforce mandatory ELF binary hardening flags reported by checksec --format=json.
package main

deny[msg] if {
    some bin, props in input
    props.relro != "full"
    msg := sprintf("Binary %s must enable Full RELRO (found: %s)", [bin, props.relro])
}

deny[msg] if {
    some bin, props in input
    props.canary != "yes"
    msg := sprintf("Binary %s must enable Stack Canary (found: %s)", [bin, props.canary])
}

deny[msg] if {
    some bin, props in input
    props.nx != "yes"
    msg := sprintf("Binary %s must enable NX stack (found: %s)", [bin, props.nx])
}

deny[msg] if {
    some bin, props in input
    props.pie != "yes"
    props.pie != "dso"
    msg := sprintf("Binary %s must be PIE or DSO (found: %s)", [bin, props.pie])
}

deny[msg] if {
    some bin, props in input
    props.rpath != "no"
    msg := sprintf("Binary %s must not embed insecure RPATH (found: %s)", [bin, props.rpath])
}
```

---

### 5.8 `.agents/stack-c.md` (Concise Operational Rules for AI Agents)

```markdown
# C Stack Rules (C23 Strict Harness)

## Mandatory Workflow
1. Always configure and build through `CMakePresets.json` (`cmake --preset clang-dev`). Never invoke `gcc` or `clang` directly.
2. Keep `build/clang-dev/compile_commands.json` updated before running `clang-tidy` or `cppcheck`.
3. Run `./scripts/verify.sh --format --lint --sanitizers` after every C code change.
4. Run `./scripts/verify.sh --all` before reporting a task as complete.

## Forbidden C APIs and Constructs
- Never use `gets`, `strcpy`, `strcat`, `sprintf`, `vsprintf`, `strncpy`, `strtok`, `scanf("%s")`, `atoi`, `atol`, `atof`, `rand`, `srand`, `system`, `mktemp`, or `tmpnam`.
- Never use Variable-Length Arrays (VLAs). Use fixed compile-time bounds or checked heap allocation.
- Never use `__DATE__` or `__TIME__` macros.

## Mandatory Safety Patterns
- Use `size_t` for object sizes and array indices. Never write reverse loops with `i >= 0` on unsigned counters.
- Check every multiplication or addition used in allocation sizes with C23 `<stdckdint.h>` (`ckd_mul`, `ckd_add`).
- Initialize every local variable at declaration (`= {0}` or `= {}` in C23).
- Check every return value from `malloc`, `calloc`, `realloc`, `snprintf`, and I/O calls.
- Release resources through a single `goto cleanup;` exit path in every function that acquires heap memory, file descriptors, or locks.
- Mark every internal function and global variable `static`. Export public library symbols only through the project export macro.
- Add CMocka tests covering both nominal paths and failure paths (including allocation failures via `-Wl,--wrap=malloc`).
```
