"""Usage: python c09_verify.py RUN_DIRECTORY TSHARK_PATH"""
import csv
import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from engine.ipv4 import decode_ipv4, fragment_packet

POINTS = ["pc1-eth0", "r1-in0", "r1-out0", "r2-in0", "r2-out0", "pc2-eth0"]
FIELDS = ["frame.number", "ip.id", "ip.len", "ip.frag_offset", "ip.flags.mf",
          "ip.flags.df", "ip.ttl", "ip.checksum", "ip.checksum.status"]


def require(ok, context):
    if not ok:
        raise ValueError(context)


def verify(directory, tshark):
    directory = Path(directory)
    rows = json.loads((directory / "results.json").read_text())
    require(len(rows) == 7 and all(r["ok"] for r in rows), "Incomplete run")
    output = Path(__file__).resolve().parent / "docs" / "C09-evidence"
    output.mkdir(exist_ok=True)
    jobs = []
    for mtu, df, second in [(m,d,False) for m in (576,1500,9000) for d in (0,1)] + [(1500,0,True)]:
        case = f"mtu{mtu}-df{df}" + ("-r1-576" if second else "")
        result, = [r for r in rows if r["case"] == case]
        blocked = df and mtu < 4020
        expected = ("EMSGSIZE", "") if blocked else ("3992","3992")
        require((result["sent"], result["received"]) == expected, case)
        raw = (Path(__file__).parent / "cases/ipv4/large.bin").read_bytes()
        parts = [] if blocked else fragment_packet(raw, mtu)
        for index, point in enumerate(POINTS):
            if index == 2 and second:
                parts = [q for p in parts for q in fragment_packet(p, 576)]
            require(len(parts) == result["frames"][index], case + point)
            jobs.append((case, index, df, parts))

    def inspect(job):
        case, index, df, parts = job
        name = case + "-" + POINTS[index] + ".pcap"
        source = directory / name
        cmd = [tshark, "-n", "-r", str(source), "-o", "ip.check_checksum:TRUE",
               "-o", "ip.defragment:FALSE", "-T", "fields"]
        for field in FIELDS:
            cmd.extend(["-e", field])
        lines = subprocess.check_output(cmd, text=True).splitlines()
        require(len(lines) == len(parts), name)
        data = bytearray(source.read_bytes())
        require(data[:4] == bytes.fromhex("d4c3b2a1") and struct.unpack_from("<I",data,20)[0] == 1, name)
        pos = 24
        records, chunks = [], {}
        expected = {decode_ipv4(p)[0]["fragment_offset"]: len(p) for p in parts}
        for number,line in enumerate(lines,1):
            _,_,cap,wire = struct.unpack_from("<IIII", data, pos)
            start = pos + 16
            require(cap == wire and data[start+12:start+14] == b"\x08\x00", name)
            raw = bytes(data[start+14:start+cap])
            h, payload = decode_ipv4(raw)
            off = h["fragment_offset"]
            require(h["src_ip"] == "192.168.1.2" and h["dst_ip"] == "192.168.3.2"
                    and h["protocol"] == 17 and h["df"] == df, name)
            require(expected.pop(off) == len(raw) and h["ttl"] == 64-index//2
                    and h["mf"] == (off*8+len(payload) < 4000), name)
            fields = line.split("\t")
            require(fields == [str(number), f"0x{h['identification']:04x}", str(len(raw)), str(off),
                               str(h["mf"]), str(h["df"]), str(h["ttl"]), f"0x{h['checksum']:04x}", "1"], line)
            chunks[off] = payload
            records.append([name]+fields)
            # Only the lab IP packets are retained. Replace both MACs and absolute times.
            struct.pack_into("<II", data, pos, 0, number)
            data[start:start+12] = bytes([2,0,0,0,0,2+index//2*2,2,0,0,0,0,1+index//2*2])
            pos = start + cap
        require(pos == len(data) and not expected, name)
        udp = b"".join(chunks[k] for k in sorted(chunks))
        if parts:
            require(struct.unpack("!HHH",udp[:6]) == (39009,39010,4000)
                    and udp[8:] == bytes(range(256))*15 + bytes(range(152)),name)
        return name, records, data, udp

    with ThreadPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(inspect, jobs))
    for i in range(0,len(jobs),6):
        group = checked[i:i+6]
        require(len({item[3] for item in group}) == 1 and
                len({row[2] for item in group for row in item[1]}) <= 1, group[0][0])
    with (output/"frames.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pcap"]+FIELDS)
        for name, records, data, _ in checked:
            writer.writerows(records)
            (output/name).write_bytes(data)
    (output/"results.json").write_text(json.dumps(rows,indent=2), encoding="utf8")
    print(len(checked), "captures,",sum(len(item[1]) for item in checked),"frames verified")


if __name__ == "__main__":
    verify(*sys.argv[1:])
