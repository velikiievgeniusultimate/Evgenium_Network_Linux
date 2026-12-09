"""Synthetic /etc/os-release and /etc/arch-release fixture matrix (10 distros + negatives)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DistroFixture:
    name: str
    distro_id: str
    id_like: str
    expected_install_distro: str
    expected_pkg_mgr: str
    has_arch_release: bool
    os_release_text: str
    requires_cli_only: bool = False


POSITIVE_DISTROS: tuple[DistroFixture, ...] = (
    DistroFixture(
        name="Arch Linux",
        distro_id="arch",
        id_like="",
        expected_install_distro="arch",
        expected_pkg_mgr="pacman",
        has_arch_release=True,
        os_release_text='NAME="Arch Linux"\nPRETTY_NAME="Arch Linux"\nID=arch\nBUILD_ID=rolling\n',
    ),
    DistroFixture(
        name="EndeavourOS",
        distro_id="endeavouros",
        id_like="arch",
        expected_install_distro="arch",
        expected_pkg_mgr="pacman",
        has_arch_release=False,
        os_release_text='NAME="EndeavourOS"\nPRETTY_NAME="EndeavourOS"\nID=endeavouros\nID_LIKE=arch\n',
    ),
    DistroFixture(
        name="CachyOS",
        distro_id="cachyos",
        id_like="arch",
        expected_install_distro="arch",
        expected_pkg_mgr="pacman",
        has_arch_release=False,
        os_release_text='NAME="CachyOS"\nPRETTY_NAME="CachyOS Linux"\nID=cachyos\nID_LIKE=arch\n',
    ),
    DistroFixture(
        name="Manjaro",
        distro_id="manjaro",
        id_like="arch",
        expected_install_distro="arch",
        expected_pkg_mgr="pacman",
        has_arch_release=False,
        os_release_text='NAME="Manjaro Linux"\nPRETTY_NAME="Manjaro Linux"\nID=manjaro\nID_LIKE=arch\n',
    ),
    DistroFixture(
        name="Fedora",
        distro_id="fedora",
        id_like="",
        expected_install_distro="fedora",
        expected_pkg_mgr="dnf",
        has_arch_release=False,
        os_release_text='NAME="Fedora Linux"\nVERSION="41 (Workstation Edition)"\nID=fedora\n',
    ),
    DistroFixture(
        name="Nobara",
        distro_id="nobara",
        id_like="fedora",
        expected_install_distro="fedora",
        expected_pkg_mgr="dnf",
        has_arch_release=False,
        os_release_text='NAME="Nobara Linux"\nVERSION="41"\nID=nobara\nID_LIKE=fedora\n',
    ),
    DistroFixture(
        name="Debian",
        distro_id="debian",
        id_like="",
        expected_install_distro="debian",
        expected_pkg_mgr="apt-get",
        has_arch_release=False,
        os_release_text='PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nNAME="Debian GNU/Linux"\nID=debian\n',
        requires_cli_only=True,
    ),
    DistroFixture(
        name="Ubuntu",
        distro_id="ubuntu",
        id_like="debian",
        expected_install_distro="debian",
        expected_pkg_mgr="apt-get",
        has_arch_release=False,
        os_release_text='NAME="Ubuntu"\nVERSION="24.04 LTS"\nID=ubuntu\nID_LIKE=debian\n',
        requires_cli_only=True,
    ),
    DistroFixture(
        name="Linux Mint",
        distro_id="linuxmint",
        id_like="ubuntu debian",
        expected_install_distro="debian",
        expected_pkg_mgr="apt-get",
        has_arch_release=False,
        os_release_text='NAME="Linux Mint"\nVERSION="22"\nID=linuxmint\nID_LIKE="ubuntu debian"\n',
        requires_cli_only=True,
    ),
    DistroFixture(
        name="Pop!_OS",
        distro_id="pop",
        id_like="ubuntu debian",
        expected_install_distro="debian",
        expected_pkg_mgr="apt-get",
        has_arch_release=False,
        os_release_text='NAME="Pop!_OS"\nVERSION="22.04 LTS"\nID=pop\nID_LIKE="ubuntu debian"\n',
        requires_cli_only=True,
    ),
)

NEGATIVE_DISTROS: tuple[tuple[str, str], ...] = (
    ("alpine", 'NAME="Alpine Linux"\nID=alpine\nVERSION_ID=3.20.0\n'),
    ("void", 'NAME="Void Linux"\nID="void"\n'),
    ("empty", ""),
    ("missing_id", 'NAME="Custom Linux"\nPRETTY_NAME="Custom"\n'),
)
