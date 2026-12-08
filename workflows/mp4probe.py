"""Read duration, fps, width and height from an MP4/MOV header without ffmpeg.

Universal fallback for machines without ffprobe. Usage: python workflows/mp4probe.py <file>
"""
import json
import struct
import sys

CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}


def _boxes(f, start, end):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        size, kind = struct.unpack(">I4s", f.read(8))
        header = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header:
            return
        yield kind, pos + header, pos + size
        pos += size


def _find(f, start, end, path):
    for kind, body, stop in _boxes(f, start, end):
        if kind == path[0]:
            if len(path) == 1:
                return body, stop
            found = _find(f, body, stop, path[1:])
            if found:
                return found
    return None


def probe(path):
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        moov = _find(f, 0, size, [b"moov"])
        if not moov:
            raise ValueError("no moov box")
        f.seek(moov[0])
        mvhd = _find(f, *moov, [b"mvhd"])
        f.seek(mvhd[0])
        ver = f.read(1)[0]
        f.read(3)
        if ver == 1:
            f.read(16)
            ts, dur = struct.unpack(">IQ", f.read(12))
        else:
            f.read(8)
            ts, dur = struct.unpack(">II", f.read(8))
        info = {"duration": dur / ts, "has_audio": False}
        for kind, body, stop in _boxes(f, *moov):
            if kind != b"trak":
                continue
            hdlr = _find(f, body, stop, [b"mdia", b"hdlr"])
            f.seek(hdlr[0] + 8)
            handler = f.read(4)
            if handler == b"soun":
                info["has_audio"] = True
            if handler != b"vide" or "fps" in info:
                continue
            tkhd = _find(f, body, stop, [b"tkhd"])
            f.seek(tkhd[1] - 44)
            a, b, _, c, d = struct.unpack(">5i", f.read(20))  # display matrix (16.16): phones store portrait as rotated landscape
            f.seek(tkhd[1] - 8)
            w, h = struct.unpack(">II", f.read(8))
            info["width"], info["height"] = w >> 16, h >> 16
            if a == 0 and d == 0 and b:
                info["rotation"] = 90 if b > 0 else -90
                info["width"], info["height"] = info["height"], info["width"]  # as displayed (ffmpeg auto-rotates)
            mdhd = _find(f, body, stop, [b"mdia", b"mdhd"])
            f.seek(mdhd[0])
            v = f.read(1)[0]
            f.read(3 + (16 if v == 1 else 8))
            vts = struct.unpack(">I", f.read(4))[0]
            stts = _find(f, body, stop, [b"mdia", b"minf", b"stbl", b"stts"])
            f.seek(stts[0] + 4)
            n = struct.unpack(">I", f.read(4))[0]
            total_count = total_delta = 0
            for _ in range(n):
                c, d = struct.unpack(">II", f.read(8))
                total_count += c
                total_delta += c * d
            info["fps"] = round(vts * total_count / total_delta, 3) if total_delta else None
        return info


if __name__ == "__main__":
    print(json.dumps(probe(sys.argv[1])))
