
"""
Cross-platform application builder.

Supports Windows, macOS and Linux.

Usage:
    python build.py
    python build.py --debug
    python build.py --dmg
    python build.py --arch arm64
"""

import argparse
import importlib.util
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import config


# ============================================================
# BUILD CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent

BUILD_DIR = config.BUILD_DIR
DIST_DIR = config.DIST_DIR
SPEC_DIR = BUILD_DIR / "spec"

APPLICATION_NAME = config.APPLICATION_NAME
ENTRY_POINT = ROOT_DIR / "main.py"

SYSTEM = platform.system()
ARCHITECTURE = platform.machine()

IS_WINDOWS = SYSTEM == "Windows"
IS_MACOS = SYSTEM == "Darwin"
IS_LINUX = SYSTEM == "Linux"


COLLECT_PACKAGES = [
    "faster_whisper",
    "ctranslate2",
    "llama_cpp",
    "av",
    "tokenizers",
    "huggingface_hub",
    "onnxruntime",
    "reportlab",
]

DIARIZATION_PACKAGES = [
    "pyannote.audio",
    "pyannote.core",
    "torch",
    "torchaudio",
    "torchcodec",
]

HIDDEN_IMPORTS = [
    "services.whisper_service",
    "services.llm_service",
    "services.speaker_service",
    "pyannote.audio.pipelines.speaker_diarization",
    "workers.task_worker",
    "ui.main_window",
    "exporters.pdf_exporter",
]

EXCLUDED_PACKAGES = [
    "pytest",
    "IPython",
    "jupyter",
    "notebook",
    "tkinter",
]


# ============================================================
# UTILITIES
# ============================================================

def print_section(title):

    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def run_command(command):

    print(" ".join(str(value) for value in command))

    subprocess.run(
        [str(value) for value in command],
        cwd=ROOT_DIR,
        check=True,
    )


def package_exists(package):

    try:
        return importlib.util.find_spec(package) is not None

    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def check_environment():

    print_section("Checking build environment")

    if SYSTEM not in ("Windows", "Darwin", "Linux"):
        raise RuntimeError(
            f"Unsupported operating system: {SYSTEM}"
        )

    if not ENTRY_POINT.is_file():
        raise FileNotFoundError(ENTRY_POINT)

    if (IS_WINDOWS or IS_MACOS) and not config.APPLICATION_ICON_PATH.is_file():
        raise FileNotFoundError(config.APPLICATION_ICON_PATH)

    if not package_exists("PyInstaller"):
        raise RuntimeError(
            "PyInstaller is not installed.\n"
            'Run: pip install -e ".[dev,diarization]"'
        )

    required_packages = [
        "PySide6",
        "faster_whisper",
        "llama_cpp",
        "reportlab",
        "pyannote.audio",
    ]

    for package in required_packages:

        if not package_exists(package):
            raise RuntimeError(
                f"Required dependency missing: {package}"
            )

    print(f"Application: {APPLICATION_NAME}")
    print(f"Version: {config.APPLICATION_VERSION}")
    print(f"Operating system: {SYSTEM}")
    print(f"Architecture: {ARCHITECTURE}")
    print(f"Python: {sys.version}")


# ============================================================
# CLEANING
# ============================================================

def clean_build():

    print_section("Cleaning previous builds")

    for directory in (BUILD_DIR, DIST_DIR):

        if directory.exists():
            print(f"Removing {directory}")
            shutil.rmtree(directory)


def prepare_directories():

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    SPEC_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# PYINSTALLER COMMAND
# ============================================================

def create_build_command(args):

    command = [
        sys.executable,
        "-m",
        "PyInstaller",

        "--name",
        APPLICATION_NAME,

        "--onedir",
        "--noconfirm",
        "--clean",
        "--noupx",

        "--distpath",
        str(DIST_DIR),

        "--workpath",
        str(BUILD_DIR / "work"),

        "--specpath",
        str(SPEC_DIR),

        "--paths",
        str(ROOT_DIR),

        # Configuration remains external.
        "--exclude-module",
        "config",
    ]

    # --------------------------------------------------------
    # Debug / production mode
    # --------------------------------------------------------

    if args.debug:

        command.extend([
            "--console",
            "--debug",
            "all",
        ])

    elif IS_WINDOWS or IS_MACOS:

        command.append("--windowed")

    # --------------------------------------------------------
    # PyInstaller converts the shared PNG to ICO or ICNS using Pillow.
    # --------------------------------------------------------

    if IS_WINDOWS or IS_MACOS:
        command.extend([
            "--icon",
            str(config.APPLICATION_ICON_PATH),
        ])

    # --------------------------------------------------------
    # macOS configuration
    # --------------------------------------------------------

    if IS_MACOS:

        command.extend([
            "--osx-bundle-identifier",
            config.APPLICATION_BUNDLE_IDENTIFIER,
        ])

        architecture = args.arch

        if architecture == "native":
            architecture = ARCHITECTURE

        command.extend([
            "--target-arch",
            architecture,
        ])

        if config.MACOS_CODE_SIGN_IDENTITY:

            command.extend([
                "--codesign-identity",
                config.MACOS_CODE_SIGN_IDENTITY,
            ])

    # --------------------------------------------------------
    # Dependency collection
    # --------------------------------------------------------

    for package in COLLECT_PACKAGES:

        if package_exists(package):

            command.extend([
                "--collect-all",
                package,
            ])

    for module in HIDDEN_IMPORTS:

        command.extend([
            "--hidden-import",
            module,
        ])

    for package in EXCLUDED_PACKAGES:

        command.extend([
            "--exclude-module",
            package,
        ])

    for package in DIARIZATION_PACKAGES:
        if package_exists(package):
            command.extend([
                "--collect-all",
                package,
            ])

    command.append(str(ENTRY_POINT))

    return command


def compile_application(args):

    print_section("Compiling application")

    command = create_build_command(args)

    run_command(command)


# ============================================================
# DISTRIBUTION PATHS
# ============================================================

def get_application_bundle(args):

    if IS_MACOS and not args.debug:

        return DIST_DIR / f"{APPLICATION_NAME}.app"

    return DIST_DIR / APPLICATION_NAME


def get_distribution_directory(args):

    if IS_MACOS and not args.debug:

        release_dir = DIST_DIR / f"{APPLICATION_NAME}-macOS"

        release_dir.mkdir(parents=True, exist_ok=True)

        source = get_application_bundle(args)
        destination = release_dir / source.name

        if not source.exists():
            raise FileNotFoundError(source)

        if destination.exists():
            shutil.rmtree(destination)

        shutil.move(str(source), str(destination))

        return release_dir

    return get_application_bundle(args)


# ============================================================
# EXTERNAL RESOURCES
# ============================================================

def verify_model_files(models_dir):
    whisper_dir = config.WHISPER_MODEL_DIR.relative_to(config.MODELS_DIR)
    diarization_dir = config.DIARIZATION_MODEL_DIR.relative_to(config.MODELS_DIR)
    gguf_file = config.resolve_path(config.LLM_MODEL_PATH).relative_to(config.MODELS_DIR)

    required_files = [
        whisper_dir / "config.json",
        whisper_dir / "model.bin",
        whisper_dir / "tokenizer.json",
        diarization_dir / "config.yaml",
        diarization_dir / "embedding/pytorch_model.bin",
        diarization_dir / "segmentation/pytorch_model.bin",
        diarization_dir / "plda/plda.npz",
        diarization_dir / "plda/xvec_transform.npz",
        gguf_file,
    ]

    missing = []
    for relative_path in required_files:
        path = models_dir / relative_path
        if not path.is_file() or path.stat().st_size == 0:
            missing.append(path)
            continue

        with path.open("rb") as model_file:
            if model_file.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
                missing.append(path)

    if missing:
        paths = "\n".join(f"  {path}" for path in missing)
        raise FileNotFoundError(f"Missing or incomplete release model files:\n{paths}")


def get_resource_directory(distribution_dir, args):
    if IS_MACOS and not args.debug:
        return distribution_dir / f"{APPLICATION_NAME}.app" / "Contents" / "Resources"

    return distribution_dir


def copy_release_files(distribution_dir, args):

    print_section("Copying release resources")

    resources = get_resource_directory(distribution_dir, args)
    if not resources.is_dir():
        raise FileNotFoundError(resources)

    shutil.copy2(
        ROOT_DIR / "config.py",
        resources / "config.py",
    )

    if config.ASSETS_DIR.exists():

        shutil.copytree(
            config.ASSETS_DIR,
            resources / "assets",
            dirs_exist_ok=True,
        )

    else:

        (resources / "assets").mkdir(
            exist_ok=True
        )

    print("Copying local AI models...")

    destination_models = resources / "models"
    if destination_models.exists():
        shutil.rmtree(destination_models)

    shutil.copytree(
        config.MODELS_DIR,
        destination_models,
        ignore=shutil.ignore_patterns(".git", ".cache"),
    )

    if IS_MACOS and not args.debug:
        run_command([
            "codesign",
            "--force",
            "--sign",
            config.MACOS_CODE_SIGN_IDENTITY or "-",
            str(resources.parent.parent),
        ])

    readme = ROOT_DIR / "README.md"

    if readme.is_file():

        shutil.copy2(
            readme,
            distribution_dir / "README.md",
        )


# ============================================================
# ZIP PACKAGING
# ============================================================

def create_zip(distribution_dir):

    print_section("Creating ZIP archive")

    archive_name = (
        f"{APPLICATION_NAME}-"
        f"{config.APPLICATION_VERSION}-"
        f"{SYSTEM}-{ARCHITECTURE}"
    )

    archive_path = DIST_DIR / archive_name

    if IS_MACOS:

        # ditto preserves macOS bundle symlinks and metadata.
        zip_path = archive_path.with_suffix(".zip")

        run_command([
            "ditto",
            "-c",
            "-k",
            "--sequesterRsrc",
            "--keepParent",
            distribution_dir,
            zip_path,
        ])

    else:

        zip_path = shutil.make_archive(
            str(archive_path),
            "zip",
            root_dir=distribution_dir.parent,
            base_dir=distribution_dir.name,
        )

    print(f"ZIP archive: {zip_path}")


# ============================================================
# MACOS DMG PACKAGING
# ============================================================

def create_dmg(distribution_dir):

    if not IS_MACOS:
        return

    print_section("Creating macOS DMG installer")

    dmg_name = (
        f"{APPLICATION_NAME}-"
        f"{config.APPLICATION_VERSION}-"
        f"{ARCHITECTURE}.dmg"
    )

    dmg_path = DIST_DIR / dmg_name

    run_command([
        "hdiutil",
        "create",

        "-volname",
        f"{config.APPLICATION_DISPLAY_NAME} Offline",

        "-srcfolder",
        str(distribution_dir),

        "-ov",

        "-format",
        "UDZO",

        str(dmg_path),
    ])

    print(f"DMG created: {dmg_path}")


# ============================================================
# BUILD VERIFICATION
# ============================================================

def verify_build(distribution_dir, args):

    print_section("Verifying application")

    if IS_MACOS and not args.debug:

        executable = (
            distribution_dir
            / f"{APPLICATION_NAME}.app"
            / "Contents"
            / "MacOS"
            / APPLICATION_NAME
        )

    elif IS_WINDOWS:

        executable = (
            distribution_dir
            / f"{APPLICATION_NAME}.exe"
        )

    else:

        executable = (
            distribution_dir
            / APPLICATION_NAME
        )

    if not executable.is_file():

        raise FileNotFoundError(
            f"Executable missing: {executable}"
        )

    resources = get_resource_directory(distribution_dir, args)
    if not (resources / "config.py").is_file():

        raise FileNotFoundError(
            "Release configuration file missing."
        )

    verify_model_files(resources / "models")

    total_size = sum(
        file.stat().st_size
        for file in distribution_dir.rglob("*")
        if file.is_file() and not file.is_symlink()
    )

    print(f"Executable: {executable}")
    print(f"Distribution: {distribution_dir}")
    print(f"Size: {total_size / (1024 ** 2):,.2f} MB")


# ============================================================
# MAIN BUILD PROCESS
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Cross-platform application builder"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
    )

    parser.add_argument(
        "--no-clean",
        action="store_true",
    )

    # Older build invocations can still pass these now-default options.
    parser.add_argument("--diarization", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--include-models", action="store_true", help=argparse.SUPPRESS)

    parser.add_argument(
        "--no-zip",
        action="store_true",
    )

    parser.add_argument(
        "--dmg",
        action="store_true",
    )

    parser.add_argument(
        "--no-dmg",
        action="store_true",
    )

    parser.add_argument(
        "--arch",
        choices=[
            "native",
            "arm64",
            "x86_64",
            "universal2",
        ],
        default=config.MACOS_TARGET_ARCHITECTURE,
    )

    args = parser.parse_args()

    try:

        verify_model_files(config.MODELS_DIR)
        check_environment()

        if not args.no_clean:
            clean_build()

        prepare_directories()

        compile_application(args)

        distribution_dir = get_distribution_directory(args)

        copy_release_files(distribution_dir, args)

        verify_build(
            distribution_dir,
            args,
        )

        if config.BUILD_CREATE_ZIP and not args.no_zip:

            create_zip(distribution_dir)

        if (
            IS_MACOS
            and not args.debug
            and not args.no_dmg
            and (args.dmg or config.BUILD_CREATE_DMG)
        ):

            create_dmg(distribution_dir)

        print_section("BUILD SUCCESSFUL")

        print(f"Application: {APPLICATION_NAME}")
        print(f"Platform: {SYSTEM}")
        print(f"Architecture: {ARCHITECTURE}")
        print(f"Output: {DIST_DIR}")

        return 0

    except Exception as exc:

        print_section("BUILD FAILED")

        print(str(exc))

        return 1


if __name__ == "__main__":

    sys.exit(main())
