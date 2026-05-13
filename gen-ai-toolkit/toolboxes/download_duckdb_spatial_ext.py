#!/usr/bin/env python3
"""
DuckDB Extension Downloader.
Downloads DuckDB extensions for the current platform and DuckDB version.

https: // duckdb.org / docs / stable / extensions / installing_extensions.html
https: // duckdb.org / docs / stable / extensions / advanced_installation_methods

~/.duckdb/extensions/duckdb_version/platform_name/
"""

import gzip
import os
import platform
import shutil
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlretrieve

try:
    import duckdb
except ImportError:
    print("Error: DuckDB is not installed. Install it with: pip install duckdb")
    sys.exit(1)


def get_platform_info():
    """Determine the platform string used by DuckDB extensions."""
    system = platform.system().lower()
    machine = platform.machine().lower()

    # Normalize architecture names
    if machine in ["x86_64", "amd64"]:
        arch = "amd64"
    elif machine in ["aarch64", "arm64"]:
        arch = "arm64"
    else:
        arch = machine

    # Map to DuckDB platform strings
    if system == "linux":
        return f"linux_{arch}"
    elif system == "darwin":  # macOS
        return f"osx_{arch}"
    elif system == "windows":
        return f"windows_{arch}"
    else:
        raise ValueError(f"Unsupported platform: {system}")


def is_gzipped(
    file_path: str,
) -> bool:
    """Check if a file is gzipped by reading its magic number."""
    try:
        with open(file_path, "rb") as f:
            return f.read(2) == b"\x1f\x8b"
    except Exception:
        return False


def unzip_extension(
    extension_file: str,
    remove_gz: bool = False,
) -> str:
    """
    Unzip a gzipped extension file.

    Args:
        extension_file (str): Path to the extension file.
        remove_gz (bool): Remove the gzipped extension file.

    Returns:
        str: Path to the unzipped file, or original path if not gzipped
    """
    extension_path = Path(extension_file)

    if not is_gzipped(extension_file):
        print("✓ Extension is not gzipped, no extraction needed")
        return str(extension_file)

    # Create unzipped filename
    unzipped_path = extension_path.with_suffix("")
    if unzipped_path.suffix != ".duckdb_extension":
        unzipped_path = (
            extension_path.parent / f"{extension_path.stem}.duckdb_extension"
        )

    try:
        print("Extracting gzipped extension...")
        with gzip.open(extension_file, "rb") as gz_file:
            with open(unzipped_path, "wb") as out_file:
                shutil.copyfileobj(gz_file, out_file)

        print(f"✓ Extension extracted to: {unzipped_path}")

        if remove_gz:
            os.remove(extension_file)
            print(f"✓ Removed gzipped file: {extension_file}")

        return str(unzipped_path)

    except Exception as e:
        print(f"✗ Error extracting extension: {e}")
        return str(extension_file)


def download_extension(
    extension_name: str,
    output_dir: Path | None = None,
    version: str | None = None,
    unzip: bool = False,
    remove_gz: bool = False,
) -> str | None:
    """
    Download a DuckDB extension for the current platform.

    Args:
        extension_name (str): Name of the extension (e.g., 'spatial', 'httpfs')
        output_dir (str): Directory to save the extension (default: current directory)
        version (str): DuckDB version (default: current installed version)
        unzip (bool): Whether to unzip the extension if it's gzipped (default: False)
        remove_gz (bool): Whether to remove the gzipped extension (default: False)

    Returns:
        str: Path to the downloaded extension file (unzipped if requested)
    """
    # Get DuckDB version
    if version is None:
        version = duckdb.__version__

    # Get platform info
    try:
        platform_str = get_platform_info()
    except ValueError as e:
        print(f"Error: {e}")
        return None

    # Set output directory
    if output_dir is None:
        output_dir = Path.cwd()
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Construct URL
    base_url = "http://extensions.duckdb.org"
    extension_url = (
        f"{base_url}/v{version}/{platform_str}/{extension_name}.duckdb_extension.gz"
    )

    # Output file path
    output_file = output_dir / f"{extension_name}.duckdb_extension.gz"

    print(f"DuckDB Version: {version}")
    print(f"Platform: {platform_str}")
    print(f"Extension: {extension_name}")
    print(f"Download URL: {extension_url}")
    print(f"Output file: {output_file}")
    user_path = os.path.expanduser(f"~/.duckdb/extensions/v{version}/{platform_str}")
    print(f"User path: {user_path}")

    try:
        print("Downloading extension...")
        _ = urlretrieve(extension_url, output_file)
        print(f"✓ Successfully downloaded to: {output_file}")

        # Check if the file is gzipped and unzip if requested
        if unzip:
            output_file = unzip_extension(str(output_file), remove_gz=remove_gz)
        elif is_gzipped(str(output_file)):
            print(
                "ℹ  Note: Extension appears to be gzipped. Use --unzip flag to extract it."
            )

        return str(output_file)

    except HTTPError as e:
        if e.code == 404:
            print("✗ Extension not found. Possible issues:")
            print(f"  - Extension '{extension_name}' doesn't exist")
            print(f"  - Platform '{platform_str}' not supported")
            print(f"  - Version '{version}' not available")
        else:
            print(f"✗ HTTP Error {e.code}: {e.reason}")
        return None

    except URLError as e:
        print(f"✗ Network error: {e.reason}")
        return None

    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return None


def install_extension(
    extension_file,
    conn=None,
):
    """
    Install the downloaded extension in DuckDB.

    Args:
        extension_file (str): Path to the extension file
        conn: DuckDB connection (optional, creates new if None)

    Returns:
        bool: True if successful, False otherwise
    """
    if conn is None:
        conn = duckdb.connect()

    try:
        # Set extension directory to the directory containing the file
        extension_dir = str(Path(extension_file).parent).replace("'", "''")
        conn.execute(f"SET extension_directory = '{extension_dir}'")

        # Install the extension
        safe_file = str(extension_file).replace("'", "''")
        conn.execute(f"INSTALL '{safe_file}'")

        # Load the extension — validate stem is a simple identifier
        extension_name = Path(extension_file).stem
        if not extension_name.isidentifier():
            raise ValueError(f"Invalid extension name: {extension_name!r}")
        conn.execute(f"LOAD {extension_name}")

        print(f"✓ Extension '{extension_name}' installed and loaded successfully.")
        return True

    except Exception as e:
        print(f"✗ Error installing extension: {e}")
        return False


def main():
    """Main function for command-line usage."""
    import argparse

    parser = argparse.ArgumentParser(description="Download DuckDB extensions")
    parser.add_argument(
        "extension", help="Extension name to download (e.g., spatial, httpfs)"
    )
    parser.add_argument(
        "-o", "--output", help="Output directory (default: current directory)"
    )
    parser.add_argument(
        "-v", "--version", help="DuckDB version (default: current installed version)"
    )
    parser.add_argument(
        "--unzip", action="store_true", help="Unzip the extension if it's gzipped"
    )
    parser.add_argument(
        "--install", action="store_true", help="Install the extension after downloading"
    )
    parser.add_argument(
        "--remove", action="store_true", help="Remove gzip file after downloading"
    )

    args = parser.parse_args()

    # Download extension
    extension_file = download_extension(
        args.extension,
        args.output,
        args.version,
        args.unzip,
        args.remove,
    )

    if extension_file and args.install:
        install_extension(extension_file)


if __name__ == "__main__":
    # Example usage when run directly
    if len(sys.argv) == 1:
        print("Example usage:")
        print("  python download_extension.py spatial")
        print("  python download_extension.py spatial --install")
        print("  python download_extension.py spatial --unzip --remove")
        print("  python download_extension.py httpfs -o ./extensions --unzip")
        print()

        # Interactive mode
        _extension_name = input("Enter extension name (e.g., spatial): ").strip()
        if _extension_name:
            unzip_choice = input("Unzip if gzipped? (y/n): ").strip().lower()
            unzip = unzip_choice in ["y", "yes"]

            remove_gz_choice = input("Remove downloaded gzip? (y/n): ").strip().lower()
            remove_gz = unzip_choice in ["y", "yes"]

            _extension_file = download_extension(
                _extension_name, unzip=unzip, remove_gz=remove_gz
            )
            if _extension_file:
                install = input("Install the extension now? (y/n): ").strip().lower()
                if install in ["y", "yes"]:
                    install_extension(_extension_file)
    else:
        main()
