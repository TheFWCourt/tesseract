# Experiment: NetworkIO row-copy indexing

Base: upstream main a924623e6fde8a75bbbec4c642c9eea509b231e1. Replace repeated StrideMap index advances in two inner loops with arithmetic over contiguous source rows and packed destination strides. Original upstream copyright and Apache-2.0 license retained.

## Results — not an overall OCR speedup

Isolated C++ harness used actual upstream StrideMap and extracted old/new methods with a mocked contiguous NetworkIO memcpy implementation. Apple silicon: 2,400 exact byte comparisons, 36 configurations, 1.55x–3.16x isolated loop speedups. ASan/UBSan passed in the isolated harness. This does not measure the whole OCR engine.

The full upstream and candidate native builds also completed. 18 generated pages, matching text for PSM 3 and 6. Linux CI median wall clock:

| PSM | Baseline (s) | Candidate (s) | Ratio baseline/candidate |
|---|---:|---:|---:|
| 3 | 12.7174 | 12.8052 | 0.9931x |
| 6 | 8.9969 | 9.0470 | 0.9945x |

No proven end-to-end speed improvement; around 0.6–0.7% slower in this run, potentially within noise. Do not merge this experiment or present its microbenchmark as OCR throughput. The first CI TSV comparison was invalid (same output hash as text because the config was unavailable). A separate run validated PSM 3 plain text, but did not finish TSV validation. Need actual output files, TSV headers and independent parity before any upstream proposal.

Next: profile the complete recognizer on representative scans to identify significant hotspots, benchmark baseline/candidate in alternating order, repeat with controlled thread settings and hardware, compare complete text and TSV layout, then propose only meaningful and reproducible improvements upstream. No Squint code or data used.
