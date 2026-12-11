"""Orchard's block stream and its map -> the ext4 image: STREAM MAP IMAGE."""
import json
import subprocess
import sys

stream, map_file, image = sys.argv[1:]
with open(map_file) as f:
    layout = json.load(f)
block = layout['block_size']
zstd = subprocess.Popen(['zstd', '-dcq', '--long=27', stream], stdout=subprocess.PIPE)
with open(image, 'wb') as out:
    out.truncate(layout['blocks'] * block)
    for start, count in layout['ranges']:
        out.seek(start * block)
        left = count * block
        while left:
            data = zstd.stdout.read(min(left, 1 << 20))
            if not data:
                sys.exit('the stream is shorter than its map')
            out.write(data)
            left -= len(data)
if zstd.stdout.read(1) or zstd.wait():
    sys.exit('the stream is longer than its map, or damaged')
