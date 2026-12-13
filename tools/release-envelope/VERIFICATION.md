# Release envelope verification

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The offline command-line entry points were exercised using the exact immutable StackWeft v0.1.29 inputs linked in the README. The source ZIP SHA-256 values and all 31 listed internal file hashes matched. Independent assembly produced the same 75,784-byte output and matched all three hashes in the output ZIP's manifest.

| Evidence | SHA-256 |
| --- | --- |
| RateLedger and catalogue ZIP | `464e263696c801f4829696f46a3f0a7b7492edfc939448beb137f8f4c2b6a74e` |
| CycleMark ZIP | `5a0d0c1d90b632b0e3e509075b56dbe67a9783c9d690d479d9c7a40acb17e2ea` |
| Output bundle | `a2d00fe4205a900d902ec9a687cc14af8c405c6f455ddb64fa02d5adfd392702` |
| Request object, canonical bytes | `78d4f85fcf1ea5b5c6a0d945bf4d3452bafae965e6c903a350ac5d1f8f44fc64` |
| Pending receipt body, excluding its digest field | `d907f4030575ce697f302207e6a760c1d47fb492ce55b66f194dda0a1d366975` |
| Local acknowledgment receipt body, excluding its digest field | `a492022c2954c0dfbdae05ceffefcf2aed4cf45f53658b7a5a8a043356c40657` |

Reordering request keys returned identical receipt bytes. Repeating acknowledgment returned the same receipt. Nine negative checks rejected an unknown operation, unrecognized field, duplicate field, malformed JSON, altered input ZIP, acknowledgment attached to another request, altered pending receipt, incorrect acknowledgment digest and altered output ZIP.

The implementation verifies local bytes and receipt consistency. It does not authenticate actors, communicate over a transport, or attest to remote receipt or deployment.
