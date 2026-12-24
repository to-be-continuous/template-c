#!/usr/bin/env python3
"""Render template-c variants and validate 2-layer and 3-layer inheritance."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_BASE_ROOT = TEMPLATE_ROOT.parent / "template-base"

TEMPLATE_BASE_OWNED_FILES = {
    ".agents/goal-template.md",
    ".agents/subagent-common.md",
    ".copier-answers.yml",
    ".githooks/pre-commit",
    ".githooks/pre-push",
    ".gitignore",
    ".worktreeinclude",
    "AGENTS.md",
    "agent-state/issues.json",
    "lefthook.yml",
    "scripts/new-worktree.sh",
    "scripts/verify.sh",
}

GUIX_HOST_C_VARS = (
    "CMAKE_PREFIX_PATH",
    "C_INCLUDE_PATH",
    "CPLUS_INCLUDE_PATH",
    "LIBRARY_PATH",
    "OBJC_INCLUDE_PATH",
    "OBJCPLUS_INCLUDE_PATH",
)


def clean_env_for(cmd: list[str]) -> dict[str, str]:
    """Strip Guix host LD_LIBRARY_PATH and C search paths when invoking Nix."""
    env = os.environ.copy()
    if cmd and cmd[0] == "nix":
        if "/gnu/store/" in env.get("LD_LIBRARY_PATH", ""):
            env.pop("LD_LIBRARY_PATH", None)
        for var in GUIX_HOST_C_VARS:
            if "guix" in env.get(var, "").lower():
                env.pop(var, None)
    return env


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and raise with stdout/stderr on failure."""
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        env=clean_env_for(cmd),
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}) in {cwd}: {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def snapshot_files(root: Path) -> dict[str, bytes]:
    """Return relative paths and raw bytes of all non-.git files under root."""
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        result[rel] = path.read_bytes()
    return result


def is_git_dirty(repo: Path) -> bool:
    """Return True if repo has uncommitted or untracked changes."""
    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def render_template(
    src: Path, dest: Path, data: dict[str, str], *, force: bool = True
) -> None:
    """Copy a Copier template from src into dest using explicit answers."""
    cmd = ["copier", "copy", "--defaults"]
    if not is_git_dirty(src):
        cmd.append("--vcs-ref=HEAD")
    if force:
        cmd.append("--force")
    for key, val in data.items():
        cmd.extend(["-d", f"{key}={val}"])
    cmd.extend([str(src), str(dest)])
    run(cmd, cwd=src)


def assert_no_template_base_collisions(root: Path) -> None:
    """Ensure template-c alone never creates any template-base owned file."""
    rendered = set(snapshot_files(root))
    collisions = rendered & TEMPLATE_BASE_OWNED_FILES
    assert not collisions, (
        f"template-c collided with template-base files: {sorted(collisions)}"
    )


def assert_executable_both_layout(root: Path) -> None:
    """Verify Variant 1: executable + c_standard=23 + ci_provider=both."""
    required = [
        ".agents/stack-c.md",
        ".clang-format",
        ".clang-tidy",
        ".copier-answers.c.yml",
        ".envrc",
        ".github/actions/setup-nix-c/action.yml",
        ".github/workflows/ci-c.yml",
        ".github/workflows/deep-c.yml",
        ".github/workflows/lint-c.yml",
        ".github/workflows/security-c.yml",
        ".github/workflows/unit-c.yml",
        ".github/zizmor.yml",
        ".gitignore.d/10-c.ignore",
        ".gitlab-ci.yml",
        ".gitlab/ci/c-base.yml",
        ".gitlab/ci/c-deep.yml",
        ".gitlab/ci/c-lint.yml",
        ".gitlab/ci/c-security.yml",
        ".gitlab/ci/c-unit.yml",
        ".yamllint.yml",
        "CMakeLists.txt",
        "CMakePresets.json",
        "LICENSE",
        "README.md",
        "cmake/CompilerWarnings.cmake",
        "cmake/Coverage.cmake",
        "cmake/Hardening.cmake",
        "cmake/SanitizerOptions.cmake",
        "cmake/presets/c-base.json",
        "flake.nix",
        "fuzz/CMakeLists.txt",
        "fuzz/fuzz_core.c",
        "include/demo_cli/core.h",
        "nix/parts/00-harness.nix",
        "nix/parts/10-c.nix",
        "policy/c.rego",
        "policy/semgrep-c.yml",
        "scripts/check-nixf.sh",
        "scripts/verify-c.sh",
        "scripts/verify.d/deep/.gitkeep",
        "scripts/verify.d/lint/.gitkeep",
        "scripts/verify.d/security/.gitkeep",
        "scripts/verify.d/unit/.gitkeep",
        "src/core.c",
        "src/main.c",
        "statix.toml",
        "tests/CMakeLists.txt",
        "tests/test_core.c",
        "tests/test_core_oom.c",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing executable file: {rel}"
    assert not (root / "cmake/pkgconfig.pc.in").exists(), (
        "pkgconfig.pc.in must not exist for executable"
    )
    assert os.access(root / "scripts/verify-c.sh", os.X_OK), (
        "verify-c.sh not executable"
    )
    assert os.access(root / "scripts/check-nixf.sh", os.X_OK), (
        "check-nixf.sh not executable"
    )
    presets = (root / "cmake/presets/c-base.json").read_text(encoding="utf-8")
    assert '"CMAKE_C_STANDARD": "23"' in presets
    assert_no_template_base_collisions(root)


def assert_library_none_layout(root: Path) -> None:
    """Verify Variant 2: library + c_standard=17 + ci_provider=none."""
    required = [
        ".agents/stack-c.md",
        ".clang-format",
        ".clang-tidy",
        ".copier-answers.c.yml",
        ".gitignore.d/10-c.ignore",
        "CMakeLists.txt",
        "CMakePresets.json",
        "cmake/CompilerWarnings.cmake",
        "cmake/Coverage.cmake",
        "cmake/Hardening.cmake",
        "cmake/SanitizerOptions.cmake",
        "cmake/pkgconfig.pc.in",
        "cmake/presets/c-base.json",
        "flake.nix",
        "fuzz/CMakeLists.txt",
        "fuzz/fuzz_core.c",
        "include/demo_lib/core.h",
        "nix/parts/00-harness.nix",
        "nix/parts/10-c.nix",
        "policy/c.rego",
        "policy/semgrep-c.yml",
        "scripts/verify-c.sh",
        "src/core.c",
        "tests/CMakeLists.txt",
        "tests/test_core.c",
        "tests/test_core_oom.c",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing library file: {rel}"
    assert not (root / "src/main.c").exists(), "src/main.c must not exist for library"
    assert not (root / ".github").exists(), (
        ".github/ must not exist when ci_provider=none"
    )
    assert not (root / ".gitlab").exists(), (
        ".gitlab/ must not exist when ci_provider=none"
    )
    assert not (root / ".gitlab-ci.yml").exists(), (
        ".gitlab-ci.yml must not exist when ci_provider=none"
    )
    presets = (root / "cmake/presets/c-base.json").read_text(encoding="utf-8")
    assert '"CMAKE_C_STANDARD": "17"' in presets
    assert_no_template_base_collisions(root)


def assert_no_starter_gitlab_layout(root: Path) -> None:
    """Verify Variant 3: executable + include_starter_code=false + ci_provider=gitlab."""
    required = [
        ".agents/stack-c.md",
        ".copier-answers.c.yml",
        ".gitlab-ci.yml",
        ".gitlab/ci/c-base.yml",
        ".gitlab/ci/c-deep.yml",
        ".gitlab/ci/c-lint.yml",
        ".gitlab/ci/c-security.yml",
        ".gitlab/ci/c-unit.yml",
        "CMakeLists.txt",
        "CMakePresets.json",
        "cmake/presets/c-base.json",
        "flake.nix",
        "nix/parts/00-harness.nix",
        "nix/parts/10-c.nix",
        "policy/c.rego",
        "policy/semgrep-c.yml",
        "scripts/verify-c.sh",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing no-starter file: {rel}"
    for absent in ("src", "include", "tests", "fuzz", ".github"):
        assert not (root / absent).exists(), f"{absent}/ must not exist in Variant 3"
    assert_no_template_base_collisions(root)


def apply_simulated_embedded_child(root: Path) -> None:
    """Overlay a simulated 3rd-layer template-embedded-c child with zero conflicts."""
    (root / "nix/parts/20-embedded.nix").write_text(
        "{\n"
        "  perSystem = { pkgs, ... }: {\n"
        "    harness = {\n"
        "      packages = [ pkgs.file ];\n"
        "      env = {\n"
        '        EMBEDDED_TARGET = "cortex-m4";\n'
        "      };\n"
        "    };\n"
        "  };\n"
        "}\n",
        encoding="utf-8",
    )

    hook_path = root / "scripts/verify.d/lint/50-embedded.sh"
    hook_path.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "\n"
        'if [[ ${EMBEDDED_TARGET:-} != "cortex-m4" ]]; then\n'
        '  echo "Missing EMBEDDED_TARGET from nix/parts/20-embedded.nix"\n'
        "  exit 1\n"
        "fi\n"
        "command -v file >/dev/null\n"
        'echo "embedded-hook-ok"\n',
        encoding="utf-8",
    )
    hook_path.chmod(
        hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
    )

    (root / "policy/embedded.rego").write_text(
        "package main\n"
        "\n"
        "import rego.v1\n"
        "\n"
        "deny contains msg if {\n"
        "\tinput.configurePresets\n"
        "\tnot preset_by_name[\"gcc-release-hardened\"]\n"
        '\tmsg := "Embedded child requires parent gcc-release-hardened preset."\n'
        "}\n",
        encoding="utf-8",
    )

    (root / "policy/semgrep-embedded.yml").write_text(
        "rules:\n"
        "  - id: embedded-no-alloca\n"
        "    languages: [c]\n"
        "    severity: ERROR\n"
        "    message: Do not use alloca() on constrained embedded stacks.\n"
        "    pattern: alloca(...)\n"
        "    paths:\n"
        "      exclude:\n"
        '        - "build/"\n'
        '        - ".direnv/"\n'
        '        - "policy/"\n',
        encoding="utf-8",
    )

    (root / ".agents/stack-embedded.md").write_text(
        "# Stack Rules — Embedded Child Layer\n\n"
        "- Never bypass parent C rules in `.agents/stack-c.md`.\n",
        encoding="utf-8",
    )

    (root / ".gitignore.d/20-embedded.ignore").write_text(
        "# Managed by simulated template-embedded-c\n*.elf\n*.hex\n*.map\n",
        encoding="utf-8",
    )


def init_git_and_nix(target: Path) -> None:
    """Initialize git repo, generate flake.lock, and run nix flake check."""
    run(["git", "init", "-b", "main"], cwd=target)
    run(["git", "config", "user.name", "CI"], cwd=target)
    run(["git", "config", "user.email", "ci@example.invalid"], cwd=target)
    run(["git", "add", "."], cwd=target)
    run(["nix", "flake", "update"], cwd=target)
    run(["git", "add", "flake.lock"], cwd=target)
    run(["nix", "flake", "check"], cwd=target)


def audit_ci_variants(tmp_path: Path, nix_env_repo: Path) -> None:
    """Audit root .github and all binary_cache CI variants with actionlint/zizmor/yamllint/schema."""
    # Audit root template-c .github/
    run(
        [
            "nix",
            "develop",
            str(nix_env_repo),
            "--command",
            "actionlint",
            str(TEMPLATE_ROOT / ".github/workflows/test-template.yml"),
        ],
        cwd=TEMPLATE_ROOT,
    )
    run(
        [
            "nix",
            "develop",
            str(nix_env_repo),
            "--command",
            "zizmor",
            "--persona=pedantic",
            str(TEMPLATE_ROOT / ".github"),
        ],
        cwd=TEMPLATE_ROOT,
    )
    print("PASS [audit-root-github-ci]")

    for cache in ("cachix", "attic", "harmonia", "niks3", "none"):
        cache_dir = tmp_path / f"cache-{cache}"
        render_template(
            TEMPLATE_ROOT,
            cache_dir,
            {
                "project_type": "executable",
                "project_name": f"cache-{cache}",
                "c_identifier": f"cache_{cache}",
                "project_description": f"Binary cache {cache} CI check",
                "c_standard": "23",
                "ci_provider": "both",
                "binary_cache": cache,
            },
        )
        run(["git", "init", "-b", "main"], cwd=cache_dir)
        run(
            ["nix", "develop", str(nix_env_repo), "--command", "actionlint"],
            cwd=cache_dir,
        )
        run(
            [
                "nix",
                "develop",
                str(nix_env_repo),
                "--command",
                "zizmor",
                "--persona=pedantic",
                ".github",
            ],
            cwd=cache_dir,
        )
        run(
            ["nix", "develop", str(nix_env_repo), "--command", "yamllint", "-s", "."],
            cwd=cache_dir,
        )
        run(
            [
                "nix",
                "develop",
                str(nix_env_repo),
                "--command",
                "check-jsonschema",
                "--builtin-schema",
                "gitlab-ci",
                ".gitlab-ci.yml",
                ".gitlab/ci/c-base.yml",
                ".gitlab/ci/c-lint.yml",
                ".gitlab/ci/c-unit.yml",
                ".gitlab/ci/c-security.yml",
                ".gitlab/ci/c-deep.yml",
            ],
            cwd=cache_dir,
        )
        print(f"PASS [audit-ci-binary-cache-{cache}]")


def main() -> int:
    """Render and validate all variants plus 2-layer and 3-layer inheritance."""
    with tempfile.TemporaryDirectory(prefix="template-c-test-") as tmp:
        tmp_path = Path(tmp)

        # 1. Variant 1: executable + c_standard=23 + ci_provider=both
        exe_dir = tmp_path / "demo-cli"
        render_template(
            TEMPLATE_ROOT,
            exe_dir,
            {
                "project_type": "executable",
                "project_name": "demo-cli",
                "c_identifier": "demo_cli",
                "project_description": "Demo strict C23 executable",
                "c_standard": "23",
                "ci_provider": "both",
            },
        )
        assert_executable_both_layout(exe_dir)
        print("PASS [render-variant-1-executable-c23-both]")

        # 2. Variant 2: library + c_standard=17 + ci_provider=none
        lib_dir = tmp_path / "demo-lib"
        render_template(
            TEMPLATE_ROOT,
            lib_dir,
            {
                "project_type": "library",
                "project_name": "demo-lib",
                "c_identifier": "demo_lib",
                "project_description": "Demo strict C17 shared library",
                "c_standard": "17",
                "ci_provider": "none",
            },
        )
        assert_library_none_layout(lib_dir)
        print("PASS [render-variant-2-library-c17-none]")

        # 3. Variant 3: executable + include_starter_code=false + ci_provider=gitlab
        empty_dir = tmp_path / "demo-empty"
        render_template(
            TEMPLATE_ROOT,
            empty_dir,
            {
                "project_type": "executable",
                "project_name": "demo-empty",
                "c_identifier": "demo_empty",
                "project_description": "Demo strict C project without starter code",
                "c_standard": "23",
                "include_starter_code": "false",
                "ci_provider": "gitlab",
            },
        )
        assert_no_starter_gitlab_layout(empty_dir)
        print("PASS [render-variant-3-no-starter-gitlab]")

        # 4. 2-layer overlay test (template-base + template-c, zero conflicts)
        layered_dir = tmp_path / "demo-layered"
        if TEMPLATE_BASE_ROOT.is_dir():
            render_template(
                TEMPLATE_BASE_ROOT,
                layered_dir,
                {
                    "project_name": "demo-cli",
                    "project_description": "Demo 3-layer strict C project",
                    "lint_command": "./scripts/verify-c.sh --lint",
                    "test_command": "./scripts/verify-c.sh --unit",
                },
            )
            base_snapshot = snapshot_files(layered_dir)
            render_template(
                TEMPLATE_ROOT,
                layered_dir,
                {
                    "project_type": "executable",
                    "project_name": "demo-cli",
                    "c_identifier": "demo_cli",
                    "project_description": "Demo 3-layer strict C project",
                    "c_standard": "23",
                    "ci_provider": "both",
                },
                force=False,
            )
            after_snapshot = snapshot_files(layered_dir)
            for rel, content in base_snapshot.items():
                assert after_snapshot.get(rel) == content, (
                    f"2-layer conflict: template-c modified template-base file {rel}"
                )
            assert (layered_dir / "AGENTS.md").is_file()
            assert (layered_dir / "scripts/verify.sh").is_file()
            assert (layered_dir / ".gitignore").is_file()
            assert (layered_dir / ".copier-answers.c.yml").is_file()
            assert (layered_dir / ".agents/stack-c.md").is_file()
            print("PASS [overlay-2-layer-zero-conflict]")
        else:
            shutil.copytree(exe_dir, layered_dir)
            print("PASS [overlay-2-layer-static-check-only]")

        # 5. 3-layer simulated template-embedded-c child inheritance
        apply_simulated_embedded_child(layered_dir)
        print("PASS [overlay-3-layer-simulated-embedded-child]")

        if shutil.which("nix"):
            # Real Nix verification on 3-layer executable overlay
            init_git_and_nix(layered_dir)

            lint_proc = run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--lint"],
                cwd=layered_dir,
            )
            assert "PASS [hook:lint:50-embedded]" in lint_proc.stdout, lint_proc.stdout

            # Verify shellHook synced both .gitignore.d fragments into .git/info/exclude
            exclude_text = (layered_dir / ".git/info/exclude").read_text(
                encoding="utf-8"
            )
            assert "# from .gitignore.d/10-c.ignore" in exclude_text
            assert "# from .gitignore.d/20-embedded.ignore" in exclude_text
            assert "*.elf" in exclude_text
            print("PASS [gitignore-d-sync-idempotent]")

            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--unit"],
                cwd=layered_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--security"],
                cwd=layered_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--deep"],
                cwd=layered_dir,
            )
            if (layered_dir / "scripts/verify.sh").is_file():
                run(
                    ["nix", "develop", "--command", "./scripts/verify.sh"],
                    cwd=layered_dir,
                )
            print("PASS [gates-3-layer-executable-c23]")

            # Real Nix verification on Variant 2 (library + c_standard=17 + pkgconfig + abidw)
            init_git_and_nix(lib_dir)
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--lint"],
                cwd=lib_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--unit"],
                cwd=lib_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--security"],
                cwd=lib_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--deep"],
                cwd=lib_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--abi"],
                cwd=lib_dir,
            )
            pc_file = lib_dir / "build/clang-debug/demo-lib.pc"
            assert pc_file.is_file(), "Generated pkg-config file demo-lib.pc missing"
            assert "-ldemo_lib" in pc_file.read_text(encoding="utf-8")
            abi_file = lib_dir / "abi/current.abi"
            assert abi_file.is_file(), "Generated libabigail ABI file missing"
            abi_text = abi_file.read_text(encoding="utf-8")
            assert "demo_lib_checked_add" in abi_text
            assert "demo_lib_buffer_create" in abi_text
            print("PASS [gates-variant-2-library-c17-pkgconfig-abidw]")

            # Real Nix verification on Variant 3 (no starter code + gitlab)
            init_git_and_nix(empty_dir)
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--lint"],
                cwd=empty_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-c.sh", "--security"],
                cwd=empty_dir,
            )
            print("PASS [gates-variant-3-no-starter-gitlab]")

            # Audit root .github and all binary_cache CI variants
            audit_ci_variants(tmp_path, layered_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())
