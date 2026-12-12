# Network Traffic Anomaly Detection

A small project combining networking and AI: build a virtual lab,
capture and label network traffic, train anomaly-detection models,
and evaluate LLM answers on networking questions.

## Status
Work in progress (started 5 Dec 2026).

## Planned structure
- `pcap/`      raw captures (small samples only)
- `data/`      labeled CSV files
- `notebooks/` analysis and training
- `docs/`      network diagram, annotation guideline, rubric
- `scripts/`   traffic generation and feature extraction

## Results and Error Analysis

### Train/test split (per capture file, to avoid data leakage)

| Label          | Train flows | Test flows |
|----------------|------------:|-----------:|
| port_scan      | 135,091     | 4,001      |
| flood          | 90,809      | 38,917     |
| normal         | 380         | 163        |
| ssh_bruteforce | 10          | 18         |

Port scan and SSH brute-force use file 1 for training and file 2 for
testing. Normal and flood only had one file with meaningful volume, so
that file was split (70/30) instead, ordered by source port in the
absence of a timestamp column in the flow table — a known limitation,
noted below.

### Model comparison

| Model | Accuracy | Macro F1 | Notes |
|---|---|---|---|
| Random Forest (class_weight=balanced) | 0.98 | 0.97 | Strong on all classes |
| Logistic Regression (class_weight=balanced) | 0.93 | 0.72 | Near-perfect recall but 0.01 precision on ssh_bruteforce |

The Logistic Regression result is a useful illustration of a common
pitfall: with class weighting alone, a linear model can reach perfect
recall on a rare class by over-predicting it, at the cost of massive
false positives (precision 0.01 despite recall 1.00 on
ssh_bruteforce). Random Forest handled the imbalance far better.

### Random Forest confusion matrix

Rows = true label, columns = predicted label
(flood, normal, port_scan, ssh_bruteforce):

```
[[38097     0   820     0]
 [    0   163     0     0]
 [    3     0  3998     0]
 [    0     1     0    17]]
```

### Feature importance (Random Forest)

| Feature | Importance |
|---|---|
| avg_packet_size | 0.257 |
| total_bytes | 0.171 |
| duration_sec | 0.170 |
| bytes_per_sec | 0.129 |
| packets_per_sec | 0.119 |
| packet_count | 0.105 |
| syn_count | 0.049 |

### Error analysis: flood misclassified as port_scan

All 820 misclassified flood flows share identical feature values:
exactly 1 packet, 60 bytes, 1 SYN flag, 1000 packets/sec (the flow
duration floor). This is a direct consequence of hping3 randomizing
the source port on every packet during the SYN flood: each packet
becomes its own single-packet flow, which is statistically
indistinguishable from a single-packet port-scan probe at the
per-flow level. The difference between a SYN flood and a port scan
only becomes visible at a higher level — e.g. the rate of new flows
per second from one source, or how many distinct destination ports
versus how many distinct source ports are involved — which per-flow
features alone cannot capture. This is a known limitation of flow-based
detection against randomized-source-port floods, not a dataset or
labeling error.

### Known limitations
- Severe class imbalance (port_scan and flood flows vastly outnumber
  normal and ssh_bruteforce), driven by how each tool generates
  traffic rather than by real-world prevalence.
- The flow table has no timestamp column, so the train/test split for
  normal and flood used source port as an ordering proxy instead of
  time — a reasonable approximation here, but not equivalent to a true
  time-based split.
- Single-packet SYN-flood flows are indistinguishable from port-scan
  probes using per-flow features alone; a production system would need
  flow-rate or host-level aggregate features to separate them.