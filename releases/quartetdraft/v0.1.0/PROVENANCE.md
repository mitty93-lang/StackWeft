# QuartetDraft source and reproducibility

Authentic notation comes from the [OpenScore String Quartets](https://github.com/OpenScore/StringQuartets/tree/2614b0b2958dd1ce3f52e172a43e5f4d0e29570f) corpus, prepared by the [OpenScore volunteers and Four Score and More](https://fourscoreandmore.org/openscore/). The repository's [CC0 1.0 license](https://github.com/OpenScore/StringQuartets/blob/2614b0b2958dd1ce3f52e172a43e5f4d0e29570f/LICENSE.txt) applies to these digitized scores. All selected composers died by 1904. We use the first up to three lexicographic `String_Quartet*` MusicXML editions for each prespecified composer. Exact works, filenames, byte sizes, checksums, split assignments, and the source commit are in [the manifest](source-manifest.json). The source scores are not bundled.

Pitch conversion follows the [W3C MusicXML 4.0 documentation](https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/). The local renderer writes a [Standard MIDI File](https://midi.org/standard-midi-files) with one tempo, instrument choice, note-on and note-off events. It writes MIDI data only, without contacting any device.

```sh
python fetch_scores.py upstream-scores
python quartetdraft.py train upstream-scores replay
cmp verified-run/weights.json replay/weights.json
cmp verified-run/evaluation.json replay/evaluation.json
cmp verified-run/example.json replay/example.json
cmp verified-run/example-result.json replay/example-result.json
```

Use empty destination names for both source retrieval and training output. Fetching checks the individual SHA-256 of each pinned source; training verifies it again before parsing. All training contains transcribed score observations only, never generated training sequences. The seeded output draft is generated exclusively at inference and is not used to fit the model.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
