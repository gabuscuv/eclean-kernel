# (c) 2011-2020 Michał Górny <mgorny@gentoo.org>
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import os.path
import typing

from pathlib import Path

from ecleankernel.file import GenericFile, KernelImage


class WriteAccessError(Exception):
    def __init__(self,
                 path: Path
                 ) -> None:
        self.path = path
        Exception.__init__(
            self, f'{path} not writable, refusing to proceed.')

    @property
    def friendly_desc(self) -> str:
        return f'''The following file is not writable:
  {self.path}

This usually indicates that you have insufficient permissions to run
eclean-kernel. The program needs to be able to remove all the files
associated with removed kernels. Lack of write access to some of them
will result in orphan files and therefore the program will refuse
to proceed.'''


class Kernel(object):
    """ An object representing a single kernel version. """

    all_files: typing.List[GenericFile]
    version: str
    layout: str

    def __init__(self,
                 version: str,
                 layout: str = "other",
                 ) -> None:
        self.all_files = []
        self.layout = layout
        self.version = version

    @property
    def real_kv(self) -> typing.Optional[str]:
        """Obtain the internal KV from kernel"""
        for f in self.all_files:
            if isinstance(f, KernelImage):
                return f.internal_version
        return None

    @property
    def mtime(self) -> float:
        """Get mtime for the oldest file in the set"""
        return min(os.path.getmtime(f.path) for f in self.all_files)

    def check_writable(self) -> None:
        """Check whether all files in the set are writable"""
        for f in self.all_files:
            if not os.access(f.path, os.W_OK):
                raise WriteAccessError(f.path)

    def __eq__(self,
               other: object
               ) -> bool:
        if not isinstance(other, Kernel):
            return False
        return (self.version == other.version
                and self.all_files == other.all_files
                and self.layout == other.layout)

    def __hash__(self) -> int:
        return hash((self.version, self.layout))

    def __repr__(self) -> str:
        return f'Kernel(version={repr(self.version)}, ' \
            f'layout={repr(self.layout)})'

def deduplicate_kernels(
    kernels: typing.Iterable[Kernel],
) -> typing.List[Kernel]:
    result: typing.List[Kernel] = []

    for kernel in kernels:
        kernel_images = {
            f.path.resolve()
            for f in kernel.all_files
            if isinstance(f, KernelImage)
        }

        match = None

        for existing in result:
            existing_images = {
                f.path.resolve()
                for f in existing.all_files
                if isinstance(f, KernelImage)
            }

            # Actual kernel image is our strongest identity.
            if kernel_images and kernel_images & existing_images:
                match = existing
                break

            # Modules-only entries can be deduplicated by their
            # actual module file paths.
            if not kernel_images and not existing_images:
                kernel_files = {
                    f.path.resolve() for f in kernel.all_files
                }
                existing_files = {
                    f.path.resolve() for f in existing.all_files
                }

                if kernel_files and kernel_files & existing_files:
                    match = existing
                    break

        if match is None:
            result.append(kernel)
            continue

        existing_paths = {
            f.path.resolve() for f in match.all_files
        }

        match.all_files.extend(
            f for f in kernel.all_files
            if f.path.resolve() not in existing_paths
        )

    return result

def find_kernels(
    layouts: typing.Iterable[Layout],
    exclusions: typing.Container[KernelFileType] = (),
) -> typing.List[Kernel]:

    kernels: typing.List[Kernel] = []

    for layout in layouts:
        logging.debug('Discovering kernels using %s', layout)

        kernels.extend(
            layout.find_kernels(exclusions=exclusions)
        )

    return deduplicate_kernels(kernels)

def merge_module_kernels(
    kernels: typing.List[Kernel],
) -> typing.List[Kernel]:

    result = [
        k for k in kernels
        if k.layout != "modules-only"
    ]

    modules_only = [
        k for k in kernels
        if k.layout == "modules-only"
    ]

    for module_kernel in modules_only:
        matches = [
            k for k in result
            if k.real_kv == module_kernel.version
        ]

        if matches:
            for kernel in matches:
                existing = {
                    f.path.resolve()
                    for f in kernel.all_files
                }

                kernel.all_files.extend(
                    f for f in module_kernel.all_files
                    if f.path.resolve() not in existing
                )
        else:
            result.append(module_kernel)

    return result

