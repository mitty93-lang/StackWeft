# Data provenance

TraceBench was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Lopes, L. and Camarinha-Matos, L. (1998), [Robot Execution Failures](https://archive.ics.uci.edu/dataset/138/robot%2Bexecution%2Bfailures), UCI Machine Learning Repository, [DOI 10.24432/C5M89N](https://doi.org/10.24432/C5M89N), CC BY 4.0.
- [Original archive](https://archive.ics.uci.edu/static/public/138/robot+execution+failures.zip), SHA-256 `cdfbe0b260f4a21c5249fe0da4b1baf4041959663a9182253885ee1f41a4568e`. Loader reads only `lp1.data` through `lp5.data`; binaries and original software are neither extracted nor run on training or shipped below.
- Five historical measured examples are converted to JSON with independently derived case IDs and the original phase codes and numeric samples. No raw executable archive member belongs to the software bundle.
- Engineering context: [NIST monitoring, diagnostics and prognostics for manufacturing operations](https://www.nist.gov/programs-projects/monitoring-diagnostics-and-prognostics-manufacturing-operations). The NIST work supports external context only; this tool does not implement NIST test certification or control systems.
