"""Inventory local Xbox 360 XL/Empires roster assets without launching a game."""
from pathlib import Path
import struct
import hashlib
import json
from inspect_ui_archive import ROOT, lzp2

OUT = Path(__file__).resolve().parent / 'xl-roster'
OUT.mkdir(exist_ok=True)

class Archive:
    def __init__(self, game):
        self.game = game
        if game == 'empires':
            sections = ROOT / 'tools/offline-xex/empires'
            self.rbase, self.dbase = 0x82000600, 0x82500000
            folder = ROOT / 'game_files/data'
        else:
            sections = ROOT / 'tools/offline-xex/xl-sections'
            self.rbase, self.dbase = 0x88000600, 0x884A0000
            packages = ROOT / 'sw2xl-recomp-main/userdata/0000000000000000/4B4F07D5/00000002'
            folder = next(packages.glob('*/data/sw2xl_us'))
        self.rdata = (sections / f'{self.rbase:08X}_.rdata.bin').read_bytes()
        self.data = (sections / f'{self.dbase:08X}_.data.bin').read_bytes()
        self.idx = (folder / 'LINKDATA_BNS.IDX').read_bytes()
        self.path = folder / 'LINKDATA_BNS.LNK'
        self.count = struct.unpack_from('>I', self.idx, 4)[0]
        target = self.rbase + self.rdata.index(b'/PackedDataA/Action/yukimura_act.pac')
        address = self.data.index(struct.pack('>I', target))
        def valid(at):
            pointer = struct.unpack_from('>I', self.data, at)[0] - self.rbase
            return 0 <= pointer < len(self.rdata) and self.rdata[pointer:pointer + 1] == b'/'
        start, end = address, address
        while valid(start - 4): start -= 4
        while valid(end + 4): end += 4
        self.catalog_address = self.dbase + start
        names = []
        for at in range(start, end + 1, 4):
            pointer = struct.unpack_from('>I', self.data, at)[0] - self.rbase
            names.append(self.rdata[pointer:self.rdata.index(0, pointer)].decode('ascii'))
        self.catalog_skip = len(names) - self.count
        self.names = names[self.catalog_skip:]
        assert self.names[0].endswith('.g1s')
        assert len(self.idx) == 16 + self.count * 16

    def get(self, index):
        sector, sectors, size, flags = struct.unpack_from('>4I', self.idx, 16 + index * 16)
        assert flags == 0
        with self.path.open('rb') as stream:
            stream.seek(sector * 2048)
            data = stream.read(size)
        assert len(data) == size
        return lzp2(data)

def describe(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'header': data[:48].hex(' ')}

def inventory():
    report = {}
    for game in ['empires', 'xl']:
        archive = Archive(game)
        records = []
        for index, name in enumerate(archive.names):
            if any(char in name.lower() for char in ['kojiro', 'katsuie', 'toshiie', 'motochika', 'garasha', 'gracia', 'yoshimoto']):
                record = {'id': index, 'name': name}
                if '/Action/' in name or '/Player/' in name:
                    data = archive.get(index)
                    record.update(describe(data))
                    (OUT / f'{game}-{index}.bin').write_bytes(data)
                records.append(record)
        report[game] = {'archive_entries': archive.count, 'catalog': hex(archive.catalog_address),
                        'audio_prefix_count': archive.catalog_skip, 'assets': records}
    (OUT / 'inventory.json').write_text(json.dumps(report, indent=2))
    for game, info in report.items():
        print(game, info['archive_entries'], info['catalog'], info['audio_prefix_count'])
        for asset in info['assets']:
            if 'bytes' in asset:
                print(asset['id'], asset['name'], asset['bytes'], asset['header'][:100])

if __name__ == '__main__':
    inventory()
