# VowelFacet v0.1.0 model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

VowelFacet classifies one of eleven fixed British English vowel classes from ten historical LPC-derived acoustic features. The weights contain the complete variance vector and the eight learned per-class mean prototypes. Speaker IDs help enforce disjoint splits and define prototypes during fit; neither speaker ID nor sex is a prediction feature or output.

The official held-out split contains 462 recordings from seven entirely different speakers. VowelFacet placed 239/462 correctly (51.7%). The single standardized centroid per class scored 168/462 (36.4%); fixed class 0 scored 42/462 (9.1%). Leave-one-training-speaker-out recipe selection chose per-speaker prototypes using 528 original measurements from eight training speakers. The held-out split did not select the model. This small historical corpus is not a general speech-recognition benchmark. Use the source's class codes and feature extraction procedure; do not repurpose distances as probabilities.

[Data and reproducibility](PROVENANCE.md)
