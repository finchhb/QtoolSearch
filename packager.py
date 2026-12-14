#!/usr/bin/env python3
"""
QtoolSearch Deployment Packager
Creates a self-contained distribution archive for easy deployment on any Windows PC.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path


class Packager:
    def __init__(self, src_dir: Path, out_dir: Path, version: str = None):
        self.src_dir = Path(src_dir).resolve()
        self.out_dir = Path(out_dir).resolve()
        self.version = version or self._detect_version()
        self.dist_name = f"QtoolSearch-{self.version}"
        self.dist_dir = self.out_dir / self.dist_name
        self.archive_path = self.out_dir / f"{self.dist_name}.zip"
        self.checksums = {}

    def _detect_version(self) -> str:
        """Detect version from installer.iss or git."""
        iss_file = self.src_dir / "installer.iss"
        if iss_file.exists():
            content = iss_file.read_text(encoding="utf-8")
            for line in content.splitlines():
                if line.strip().startswith("#define MyAppVersion"):
                    return line.split('"')[1]
        # Fallback to git tag
        try:
            result = subprocess.run(
                ["git", "describe", "--tags", "--always"],
                cwd=self.src_dir, capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().lstrip('v')
        except Exception:
            pass
        return "5.0.0"

    def _should_include(self, rel_path: str) -> bool:
        """Determine if a file should be included in the distribution."""
        exclude_patterns = [
            "__pycache__",
            ".pyc",
            ".pyo",
            ".pyd",
            ".git",
            ".gitignore",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            ".coverage",
            "htmlcov",
            "dist",
            "build",
            "installer_output",
            "*.pyc",
            "*.pyo",
            "*.pyd",
            ".DS_Store",
            "Thumbs.db",
            "*.log",
            "*.tmp",
            "*.temp",
            "*.bak",
            "*.swp",
            "*.swo",
            "*.orig",
            ".env",
            "*.egg-info",
            "node_modules",
            "venv",
            ".venv",
            "python_embed",
            "py_embed.zip",
        ]
        import fnmatch
        for pattern in exclude_patterns:
            if fnmatch.fnmatch(rel_path, pattern) or any(fnmatch.fnmatch(part, pattern) for part in rel_path.split(os.sep)):
                return False
        return True

    def collect_files(self) -> int:
        """Collect all required files into distribution directory."""
        if self.dist_dir.exists():
            shutil.rmtree(self.dist_dir)
        self.dist_dir.mkdir(parents=True)

        # Core files to include (relative paths from src_dir)
        include_dirs = [
            "src",
            "data",
            "deploy",
            "tests",
        ]

        include_files = [
            "app.py",
            "api.py",
            "streamlit_app.py",
            "launcher.py",
            "run.bat",
            "start_qtool.bat",
            "build_exe.bat",
            "build_installer.bat",
            "QtoolSearch.spec",
            "QtoolAPI.spec",
            "installer.iss",
            "requirements.txt",
            "requirements-dev.txt",
            "README.md",
            "DEVELOPER_GUIDE.md",
            "LICENSE",
            ".env.example",
            "build_catalog.py",
            "src.7z",
        ]

        file_count = 0

        # Copy directories
        for dir_name in include_dirs:
            src = self.src_dir / dir_name
            dst = self.dist_dir / dir_name
            if src.exists():
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", "*.pyo", ".git", ".pytest_cache",
                    ".mypy_cache", ".ruff_cache", "*.log", "*.tmp"
                ))
                file_count += sum(1 for _ in dst.rglob("*") if _.is_file())

        # Copy individual files
        for file_name in include_files:
            src = self.src_dir / file_name
            dst = self.dist_dir / file_name
            if src.exists():
                if src.is_dir():
                    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                    file_count += sum(1 for _ in dst.rglob("*") if _.is_file())
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    file_count += 1

        # Remove excluded files from copied directories
        for root, dirs, files in os.walk(self.dist_dir, topdown=False):
            # Remove excluded directories
            dirs[:] = [d for d in dirs if self._should_include(os.path.relpath(os.path.join(root, d), self.dist_dir))]
            # Remove excluded files
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), self.dist_dir)
                if not self._should_include(rel):
                    os.remove(os.path.join(root, f))
                else:
                    file_count += 1

        print(f"[OK] Collected {file_count} files into {self.dist_dir}")
        return file_count

    def create_archive(self) -> Path:
        """Create ZIP archive of distribution directory."""
        if self.archive_path.exists():
            self.archive_path.unlink()

        with zipfile.ZipFile(self.archive_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for file_path in self.dist_dir.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(self.out_dir)
                    zf.write(file_path, arcname)

        size_mb = self.archive_path.stat().st_size / (1024 * 1024)
        print(f"[OK] Created archive: {self.archive_path} ({size_mb:.1f} MB)")
        return self.archive_path

    def generate_checksums(self) -> Path:
        """Generate SHA256 checksums for all files in archive."""
        checksums = {}
        with zipfile.ZipFile(self.archive_path, "r") as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    with zf.open(info) as f:
                        content = f.read()
                        sha256 = hashlib.sha256(content).hexdigest()
                        checksums[info.filename] = sha256

        checksums_file = self.out_dir / f"{self.dist_name}-SHA256SUMS.txt"
        with open(checksums_file, "w", encoding="utf-8") as f:
            for filename, sha256 in sorted(checksums.items()):
                f.write(f"{sha256}  {filename}\n")

        print(f"[OK] Generated checksums: {checksums_file}")
        return checksums_file

    def build_exe(self) -> bool:
        """Run build_exe.bat to create .exe files."""
        print("[INFO] Building .exe files with PyInstaller...")
        build_script = self.src_dir / "build_exe.bat"
        if not build_script.exists():
            print("[WARN] build_exe.bat not found, skipping .exe build")
            return False

        try:
            result = subprocess.run(
                ["cmd", "/c", str(build_script)],
                cwd=self.src_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            if result.returncode == 0:
                print("[OK] .exe build successful")
                # Copy built exe files to dist
                dist_qtool = self.src_dir / "dist" / "QtoolSearch"
                dist_api = self.src_dir / "dist" / "QtoolAPI"
                if dist_qtool.exists():
                    shutil.copytree(dist_qtool, self.dist_dir / "dist" / "QtoolSearch", dirs_exist_ok=True)
                if dist_api.exists():
                    shutil.copytree(dist_api, self.dist_dir / "dist" / "QtoolAPI", dirs_exist_ok=True)
                return True
            else:
                print(f"[ERROR] .exe build failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            print("[ERROR] .exe build timed out")
            return False
        except Exception as e:
            print(f"[ERROR] .exe build error: {e}")
            return False

    def build_installer(self) -> bool:
        """Run build_installer.bat to create installer."""
        print("[INFO] Building installer with Inno Setup...")
        build_script = self.src_dir / "build_installer.bat"
        if not build_script.exists():
            print("[WARN] build_installer.bat not found, skipping installer build")
            return False

        try:
            result = subprocess.run(
                ["cmd", "/c", str(build_script)],
                cwd=self.src_dir,
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                print("[OK] Installer build successful")
                # Copy installer to dist
                installer_out = self.src_dir / "installer_output"
                if installer_out.exists():
                    shutil.copytree(installer_out, self.dist_dir / "installer_output", dirs_exist_ok=True)
                return True
            else:
                print(f"[ERROR] Installer build failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            print("[ERROR] Installer build timed out")
            return False
        except Exception as e:
            print(f"[ERROR] Installer build error: {e}")
            return False

    def create_manifest(self) -> Path:
        """Create distribution manifest with metadata."""
        manifest = {
            "name": "QtoolSearch",
            "version": self.version,
            "created": datetime.utcnow().isoformat() + "Z",
            "source_dir": str(self.src_dir),
            "archive": self.archive_path.name,
            "checksums_file": f"{self.dist_name}-SHA256SUMS.txt",
            "contents": {
                "core_files": ["app.py", "api.py", "streamlit_app.py", "launcher.py"],
                "launchers": ["run.bat", "start_qtool.bat"],
                "build_scripts": ["build_exe.bat", "build_installer.bat"],
                "specs": ["QtoolSearch.spec", "QtoolAPI.spec", "installer.iss"],
                "requirements": ["requirements.txt", "requirements-dev.txt"],
                "docs": ["README.md", "DEVELOPER_GUIDE.md", "LICENSE"],
                "config": [".env.example"],
                "directories": ["src/", "data/", "deploy/", "tests/"],
            }
        }

        manifest_file = self.out_dir / f"{self.dist_name}-manifest.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        print(f"[OK] Created manifest: {manifest_file}")
        return manifest_file

    def run(self, build_exe: bool = False, build_installer: bool = False) -> bool:
        """Run the full packaging process."""
        print(f"=== QtoolSearch Packager v{self.version} ===")
        print(f"Source: {self.src_dir}")
        print(f"Output: {self.out_dir}")
        print(f"Version: {self.version}")

        try:
            # Collect files
            self.collect_files()

            # Optionally build executables
            if build_exe:
                self.build_exe()

            # Optionally build installer
            if build_installer:
                self.build_installer()

            # Create archive
            self.create_archive()

            # Generate checksums
            self.generate_checksums()

            # Create manifest
            self.create_manifest()

            print(f"\n=== Packaging Complete ===")
            print(f"Archive: {self.archive_path}")
            print(f"Checksums: {self.out_dir / f'{self.dist_name}-SHA256SUMS.txt'}")
            print(f"Manifest: {self.out_dir / f'{self.dist_name}-manifest.json'}")
            return True

        except Exception as e:
            print(f"\n[ERROR] Packaging failed: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    parser = argparse.ArgumentParser(description="QtoolSearch Deployment Packager")
    parser.add_argument("--src", default=".", help="Source directory (default: current)")
    parser.add_argument("--out", default="dist", help="Output directory (default: dist)")
    parser.add_argument("--version", help="Version string (default: auto-detect from installer.iss)")
    parser.add_argument("--build-exe", action="store_true", help="Build .exe files with PyInstaller")
    parser.add_argument("--build-installer", action="store_true", help="Build installer with Inno Setup")
    parser.add_argument("--clean", action="store_true", help="Clean output directory before packaging")

    args = parser.parse_args()

    src_dir = Path(args.src).resolve()
    out_dir = Path(args.out).resolve()

    if not src_dir.exists():
        print(f"[ERROR] Source directory not found: {src_dir}")
        return 1

    if args.clean and out_dir.exists():
        shutil.rmtree(out_dir)
        print(f"[INFO] Cleaned output directory: {out_dir}")

    packager = Packager(src_dir, out_dir, args.version)
    success = packager.run(build_exe=args.build_exe, build_installer=args.build_installer)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())