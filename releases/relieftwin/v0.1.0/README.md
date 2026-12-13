# ReliefTwin v0.1.0

ReliefTwin turns ordered longitude and latitude samples into an exploratory elevation profile. It uses an aggregated surface fitted to archived laser-survey-derived Danish road elevations. An engineering or environmental analyst can compare measured route samples with a model, see where local training support is missing, and export a rough grade profile for a simulation. It does not provide directions, current road conditions or survey-grade measurements.

```sh
python relieftwin.py profile verified-run/example.json
python -m unittest discover -v
``

Use Python 3.10 or later in the extracted release. Supply a JSON object with an ordered list of pairs, `{"points":[[longitude,latitude],...]}`, in geographic degrees as represented in the data. Use existing check points from the area covered by the model. Outputs include estimated elevation in metres, support cell counts, cumulative distance along the supplied points and approximate transition grade. No grade is returned when either point lacks support or when the segment is shorter than 10 m or longer than 3 km. Nearby fitted support is required; the tool never stretches the model outside its training area. Four real source coordinates are included to demonstrate the command.

[Model card](MODEL-CARD.md) · [Exact data and training](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-24-04 Simulation and digital twins.
