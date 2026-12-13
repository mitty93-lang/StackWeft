# Data provenance and licences

LocaleLens trains on authentic GSD text collected and annotated in the Universal Dependencies project, release r2.17:

- [Spanish GSD](https://universaldependencies.org/treebanks/es_gsd/), revision [7a746870bae10db79821752c30a876b2dc0ae6a9](https://github.com/UniversalDependencies/UD_Spanish-GSD/tree/7a746870bae10db79821752c30a876b2dc0ae6a9). Contributors include Miguel Ballesteros, Héctor Martínez Alonso, Ryan McDonald, Elena Pascual, Natalia Silveira, Daniel Zeman, Joakim Nivre and John Bauer.
- [French GSD](https://universaldependencies.org/treebanks/fr_gsd/), revision [b40dc639c6eff162075d1e576d59fa8506c5a402](https://github.com/UniversalDependencies/UD_French-GSD/tree/b40dc639c6eff162075d1e576d59fa8506c5a402). Contributors include Marie-Catherine de Marneffe, Bruno Guillaume, Ryan McDonald, Alane Suhr, Joakim Nivre, Matias Grioni, Carly Dickerson and Guy Perrier.
- [Portuguese GSD](https://universaldependencies.org/treebanks/pt_gsd/), revision [f8a0b62a7aa4990576bf123f259ffb4df25e5e69](https://github.com/UniversalDependencies/UD_Portuguese-GSD/tree/f8a0b62a7aa4990576bf123f259ffb4df25e5e69). Contributors include Alexandre Rademaker, Ryan McDonald, Joakim Nivre, Daniel Zeman, Fabricio Chalub, Carlos Ramisch, Juan Belieni, Vanessa Berwanger Wille and Rodrigo Pintucci.

All three treebanks list [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); the model weights and tiny transformed test samples preserve that licence. Corpuswide underlying text rights are not reassigned. The complete upstream corpora are not bundled. Each bundled brief example is traceable to the public source sentence ID and revision in [example-attribution.json](verified-run/example-attribution.json). Nine split SHA-256 digests are in [evaluation.json](verified-run/evaluation.json). Project code and independent documentation are [MIT](LICENSE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
