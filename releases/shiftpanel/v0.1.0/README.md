# ShiftPanel v0.1.0

ShiftPanel builds a system of model-backed controls that can be opened as a single local HTML file and used without Python running in the browser. The example lets an operations analyst compare a learned daily order-volume estimate with the previous observed value. A declarative panel file controls the heading, explanatory text and form labels; the generator binds these fields to the same validated model inputs as the command line. It emits no server, network dependency, or externally callable service.

This original workflow addresses the application-framework capability in StackWeft SW-10-03, represented by [Streamlit SWO-0072](https://docs.streamlit.io/develop/concepts/architecture/widget-behavior). ShiftPanel's scope is an offline panel compiler with one typed forecast contract, not full Streamlit compatibility.

## Open or rebuild the form

Open verified-run/board.html in a browser and enter a weekday code, prior observed volume, and the median of the preceding five observed volumes. Use Python 3.10+ and the standard library to reproduce the tools:

    python shiftpanel.py estimate verified-run/weights.json verified-run/example.json estimate.json
    python shiftpanel.py render verified-run/weights.json panel.json verified-run/example.json board.html
    python shiftpanel.py train data/orders.csv rebuilt
    python -m unittest discover -v

Use code 2 for Monday through 6 for Friday. The first held-out example returns 258.341 source-scale archive units. The HTML also supports the documented reproduction URL suffix ?example=archive to load that example, or ?example=invalid to show a validation error. The CLI rejects out-of-range values without writing an output. Existing outputs are not overwritten. Edit panel.json to relabel the same three forecast fields for your workbench. No code is accepted from the panel spec.

[Model card](MODEL-CARD.md) · [Measured data and rights](PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
