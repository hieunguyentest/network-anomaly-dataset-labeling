import pandas as pd
import glob
import os

LABEL_MAP = {
    "normal_01_raw.csv": "normal",
    "portscan_01_raw.csv": "port_scan",
    "portscan_02_raw.csv": "port_scan",
    "sshbrute_01_raw.csv": "ssh_bruteforce",
    "sshbrute_02_raw.csv": "ssh_bruteforce",
    "flood_01_raw.csv": "flood",
    "flood_02_raw.csv": "flood",
}

RAW_DIR = "data/raw"
OUT_FILE = "data/labeled_flows.csv"

def load_and_label():
    frames = []
    for fname, label in LABEL_MAP.items():
        path = os.path.join(RAW_DIR, fname)
        if not os.path.exists(path):
            print(f"WARNING: missing {path}, skipping")
            continue
        df = pd.read_csv(path)
        df["label"] = label
        df["source_file"] = fname
        frames.append(df)
        print(f"{fname}: {len(df)} packets, label={label}")
    return pd.concat(frames, ignore_index=True)

def build_flow_key(row):
    sport = row["tcp.srcport"] if pd.notna(row["tcp.srcport"]) else row["udp.srcport"]
    dport = row["tcp.dstport"] if pd.notna(row["tcp.dstport"]) else row["udp.dstport"]
    sport = sport if pd.notna(sport) else -1
    dport = dport if pd.notna(dport) else -1
    return (row["ip.src"], row["ip.dst"], sport, dport, row["ip.proto"])

def main():
    df = load_and_label()
    print(f"\nTotal packets loaded: {len(df)}")

    df["flow_key"] = df.apply(build_flow_key, axis=1)

    rows = []
    for (flow_key, label, source_file), group in df.groupby(["flow_key", "label", "source_file"]):
        group = group.sort_values("frame.time_epoch")
        duration = group["frame.time_epoch"].max() - group["frame.time_epoch"].min()
        duration = max(duration, 0.001)
        total_bytes = group["frame.len"].sum()
        packet_count = len(group)

        syn_count = group["tcp.flags"].astype(str).str.contains("0x002|0x012", na=False).sum()

        rows.append({
            "src_ip": flow_key[0],
            "dst_ip": flow_key[1],
            "src_port": flow_key[2],
            "dst_port": flow_key[3],
            "proto": flow_key[4],
            "packet_count": packet_count,
            "total_bytes": total_bytes,
            "duration_sec": duration,
            "packets_per_sec": packet_count / duration,
            "bytes_per_sec": total_bytes / duration,
            "avg_packet_size": total_bytes / packet_count,
            "syn_count": syn_count,
            "label": label,
            "source_file": source_file,
        })

    flows = pd.DataFrame(rows)
    flows.to_csv(OUT_FILE, index=False)
    print(f"\nSaved {len(flows)} flows to {OUT_FILE}")
    print("\nLabel distribution:")
    print(flows["label"].value_counts())

if __name__ == "__main__":
    main()