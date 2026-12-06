# (c) 2026 Gabriel Bustillo del Cuvillo <dev@gabuscuv.dev>
# SPDX-License-Identifier: GPL-2.0-or-later

import logging
import os
import os.path
import typing
import re

from ecleankernel.bootloader.lilo import LILO

protocol_re = re.compile(
    r'(?m)^[ \t]*protocol:\s*linux\s*$'
)

path_re = re.compile(
    r'(?m)^[ \t]*path:\s*(?P<path>\S+)'
)

class Limine(LILO):
    name = 'Limine'
    kernel_re = (
        r'(?ms)^[ \t]*/[^\n]*\n'
        r'(?P<entry>.*?)'
        r'(?=^[ \t]*/[^\n]*\n|\Z)'
    )

    def_path = (os.environ.get("Limine_CFG"),
                '/boot/limine.conf',
                '/boot/efi/limine.conf',
                )

def _get_kernels(
    self,
    content: str
) -> typing.Iterable[str]:
    logging.debug('Limine: searching for boot entries...')

    for entry_index, entry in enumerate(self.kernel_re.finditer(content)):
        entry_content = entry.group('entry')
        entry_title = entry.group(0).splitlines()[0].strip()

        logging.debug(f'Limine: found entry #{entry_index}: {entry_title}')

        protocol_match = self.protocol_re.search(entry_content)

        if not protocol_match:
            logging.debug(
                f'Limine: skipping entry #{entry_index}, '
                'no Linux protocol found'
            )
            continue

        logging.debug(
            f'Limine: entry #{entry_index} uses Linux protocol'
        )

        path_match = self.path_re.search(entry_content)

        if not path_match:
            logging.debug(
                f'Limine: skipping entry #{entry_index}, '
                'no path directive found'
            )
            continue

        path = path_match.group('path')

        logging.debug(f'Limine: extracted path: {path}')

        if path.startswith('boot():'):
            path = path.removeprefix('boot():')
            logging.debug(f'Limine: removed boot() prefix: {path}')

        if '#' in path:
            path = path.split('#', 1)[0]
            logging.debug(f'Limine: removed checksum: {path}')

        relative_path = os.path.relpath(path, '/boot')

        if relative_path.startswith('..'):
            path = os.path.join('/boot', os.path.relpath(path, '/'))
            logging.debug(f'Limine: appended /boot, path now: {path}')

        logging.debug(f'Limine: yielding kernel: {path}')
        yield path

    logging.debug('Limine: finished searching boot entries')