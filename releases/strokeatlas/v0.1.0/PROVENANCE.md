# Provenance

StrokeAtlas was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Dias, D., Peres, S., and Bóscaro, H. (2009), [Libras Movement](https://archive.ics.uci.edu/dataset/181/libras%2Bmovement), [DOI 10.24432/C5GC82](https://doi.org/10.24432/C5GC82), CC BY 4.0. Original experiment reference [DOI 10.1109/IJCNN.2009.5178917](https://doi.org/10.1109/IJCNN.2009.5178917).
- [Exact source ZIP](https://archive.ics.uci.edu/static/public/181/libras+movement.zip), SHA-256 `486f22f63919002a991be4042d7c7489a56cbd5f40f2930a24f80744c93e7105`. Training reads only `movement_libras.data`, not related archives of subsets.
- The original researchers sampled 45 times from each authentic recorded hand movement, normalized coordinates and retained a movement-class label. The archive has 360 rows from four performers over two sessions. It does not provide per-row individual/session labels; the exact-trajectory split cannot establish cross-performer or cross-session generalization.
- The example includes four held-out normalized paths without video, names, or other participant details. Open data credit is preserved; the tool does not interpret these patterns as words or full signs.
