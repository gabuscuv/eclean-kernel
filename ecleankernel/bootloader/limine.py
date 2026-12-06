# (c) 2011-2020 Michał Górny <mgorny@gentoo.org>
# SPDX-License-Identifier: GPL-2.0-or-later

import logging
import os
import os.path
import typing

from ecleankernel.bootloader.lilo import LILO


class Limine(LILO):
    name = 'Limine'
    kernel_re = r'^\s*(kernel|module)\s*(\([^)]+\))?(?P<path>\S+)'
    def_path = (os.environ.get("Limine_CFG"),
                '/boot/limine.conf',
                '/boot/efi/limine.conf',
                )

    def _get_kernels(self,
                     content: str
                     ) -> typing.Iterable[str]:
        for path in LILO._get_kernels(self, content):
            if os.path.relpath(path, '/boot').startswith('..'):
                path = os.path.join('/boot', os.path.relpath(path, '/'))
                logging.debug(f'appending /boot, path now: {path}')
            yield path
