"""Install the Terraform CLI into /usr/local/bin. Used by Dockerfile.dev.

Usage: python dev/install_terraform.py <version>
Downloads the official zip from HashiCorp and checks it against the published SHA256SUMS.
"""

import hashlib
import io
import os
import platform
import sys
import urllib.request
import zipfile

ARCH = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}


def fetch(url):
    with urllib.request.urlopen(url, timeout=180) as response:
        return response.read()


def main(version):
    arch = ARCH[platform.machine().lower()]
    base = f"https://releases.hashicorp.com/terraform/{version}"
    name = f"terraform_{version}_linux_{arch}.zip"
    data = fetch(f"{base}/{name}")
    sums = fetch(f"{base}/terraform_{version}_SHA256SUMS").decode()
    expected = next(line.split()[0] for line in sums.splitlines() if line.endswith(name))
    if hashlib.sha256(data).hexdigest() != expected:
        sys.exit(f"Checksum mismatch for {name}")
    zipfile.ZipFile(io.BytesIO(data)).extract("terraform", "/usr/local/bin")
    os.chmod("/usr/local/bin/terraform", 0o755)
    print(f"Installed Terraform {version} ({arch})")


if __name__ == "__main__":
    main(sys.argv[1])
