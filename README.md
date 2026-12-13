# VURS snow packs

Small files of ski runs and lifts, used by [VURS](https://vurs.com) to name the
runs on your ski and snowboard days. Served at `https://snow.vurs.com/v1/`.

- One JSON file per 0.25° map square, named by its south-west corner:
  `v1/<lat>_<lon>.json` (e.g. `v1/43.50_-114.50.json`).
- Each file lists downhill runs (name, run number, difficulty and its
  convention, line) and lifts (name, type, line). Lines are 1e-5° integers,
  delta-encoded, simplified to about 10 m.
- The app downloads only the square it needs, after a ski or snowboard session
  is saved, and keeps it on the phone. Nothing about the user is sent.
- Rebuilt from OpenSkiData with `tools/build_packs.py`.

## Data, credit and licence

Data from OpenSkiData / OpenSkiMap.org, © OpenStreetMap contributors (ODbL),
Skimap.org, Who's On First, © Mapterhorn.

These packs are a derived database of OpenStreetMap data and are made
available under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
See `LICENSE`. Corrections belong in OpenStreetMap; they flow into these packs
on the next rebuild.
