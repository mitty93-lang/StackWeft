# StackWeft catalogue v0.1.27 and SnapshotLoom

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**About.** The catalogue tracks primary sources for 616 named offerings in 30 AI domains and 181 categories. This release adds 30 sourced records, one per domain, and SnapshotLoom for SW-04-04 dataset versioning. SnapshotLoom independently audits local keyed CSV snapshots for additions, removals, changes and structural differences. Historical releases remain intact.

**Quick start.** Python 3.10+, standard library only.

```sh
python stackweft.py --category SW-04-04 --offerings --format json
python snapshot_loom.py compare snapshot-before.csv snapshot-after.csv --key id
python -m unittest discover -v
```

The catalogue query includes Dolt version-controlled SQL tables. The SnapshotLoom example shows one addition, one removal, one changed record and a new column. See [SnapshotLoom usage](SNAPSHOTLOOM.md) and [round 18 records](cross-domain-round18.json). This release implements dataset version comparison; a market listing does not imply implementation across that domain.
