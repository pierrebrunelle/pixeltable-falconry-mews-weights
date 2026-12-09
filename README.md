<!-- pixeltable-example-app: 20261209-falconry-mews-weights -->
# falconry mews weights audit trail built with Pixeltable

![falconry mews weights audit trail built with Pixeltable](.github/social-preview.png)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-falconry-mews-weights?quickstart=1)
[![Built with Pixeltable](https://img.shields.io/badge/built%20with-Pixeltable-5b4bff)](https://pixeltable.com)
[![PyPI - pixeltable](https://img.shields.io/pypi/v/pixeltable?label=pixeltable)](https://pypi.org/project/pixeltable/)
[![GitHub stars](https://img.shields.io/github/stars/pixeltable/pixeltable?style=social)](https://github.com/pixeltable/pixeltable)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

A falconer weighs every bird before it flies and keeps it near its flying weight. This app keeps the weigh-ins in a Pixeltable table: a UDF parses the raw scale reading ('712 g', '25.1 oz') into grams, an expression gives the percentage of the bird's target, and a second UDF bands it ('sharp', 'flying weight', 'high'). A garbled reading is stored with its error instead of failing the batch, `audit.py errors` lists those cells and `audit.py fix` corrects them with update(), which recomputes the dependent columns. Every write is a table version: `audit.py pin` remembers a version for the vet's review, `show` reads the rows of that version with pxt.get_table('mews/weigh_ins:N'), `diff` lists the rows added, removed and changed between two versions, and `undo` reverts a bad batch (a scale left in pound mode). A revert frees the version number and the next write reuses it, so a pin keeps the version's creation time and `show` refuses a pin whose number now holds other rows. A named snapshot freezes the rows for the monthly report, and blocks a revert that would remove them. The same app.py and audit.py run against a local database and a Pixeltable Cloud database.

[Pixeltable](https://pixeltable.com) is open-source, Python-native **multimodal AI data infrastructure**: tables, incremental computed columns, UDFs, indexes and serving in one library, running locally or on Pixeltable Cloud.

> ⭐ **Like this example?** Star [pixeltable/pixeltable](https://github.com/pixeltable/pixeltable) on GitHub. It helps other developers find it.

## What this example shows

- **Incremental computed columns** powered by plain Python UDFs (`@pxt.udf`)
- **B-tree indexes** declared on the model (`__indexes__`) back the lookup queries
- **Versioning**: table history, snapshots and revert for an auditable trail
- **Importable UDF module**: UDFs live in `udfs.py`; tables and queries live in `app.py` (Pixeltable resolves UDFs by module path)
- **`pixeltable.toml`** declares a local database and a **Pixeltable Cloud** database, so the same code deploys with `pxt db update`



## What's inside

| File | What it is |
|------|------------|
| `.devcontainer/devcontainer.json` | GitHub Codespaces / Dev Container config: Python 3.12, installs `requirements.txt` |
| `.github/social-preview.png` | Social preview image (1280x640) |
| `CITATION.cff` | Citation metadata (authors, license, release date, keywords) |
| `app.py` | Tables declared as Python classes and `@pxt.query` functions |
| `audit.py` | Falconry mews weight log: an audit trail built on table versions |
| `data/birds.csv` | Sample data |
| `data/corrections.json` | Sample data |
| `data/weigh_ins_bad_batch.csv` | Sample data |
| `data/weigh_ins_dec08.csv` | Sample data |
| `data/weigh_ins_week1_2.csv` | Sample data |
| `pixeltable.toml` | Project config: the local database plus a Pixeltable Cloud database (sizing, deploy excludes) |
| `run_audit_demo.sh` | Sample data |
| `udfs.py` | Pixeltable UDFs (`@pxt.udf`) in their own importable module, imported by `app.py` |
| `requirements.txt` / `pyproject.toml` | Dependencies (`pixeltable>=0.7.27`) |

**Tables**

| Table | Stored columns | Computed columns |
|-------|---------|------------------|
| `birds` | `bird_id`, `species`, `name`, `hatch_year`, `sex`, `flying_weight_g` | - |
| `weigh_ins` | `bird_id`, `weighed_at`, `raw_reading`, `target_g`, `food_g`, `handler`, `note` | `id`, `weight_g`, `band` |

## Run in your browser (GitHub Codespaces)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-falconry-mews-weights?quickstart=1)

1. Click **Open in GitHub Codespaces** above (or [this link](https://codespaces.new/pierrebrunelle/pixeltable-falconry-mews-weights?quickstart=1)). The dev container installs Python 3.12 and `pixeltable>=0.7.27` from `requirements.txt`.
2. In the codespace terminal, create the tables, seed them and run the app:

   ```bash
   pxt schema update app.py mews
   pxt schema update app.py mews
   python audit.py seed                 # 3 birds + 14 days of weigh-ins; 2 unreadable readings keep their errors
   python audit.py errors               # the cells that failed to parse
   python audit.py fix                  # corrections from data/corrections.json via update(); blank readings deleted
   python audit.py pin vet-review       # remember the current version for the vet
   python audit.py import data/weigh_ins_bad_batch.csv   # a scale left in pound mode
   python audit.py diff 3 4             # rows added by the bad batch
   python audit.py undo                 # revert it
   python audit.py import data/weigh_ins_dec08.csv       # the next write reuses the reverted version number
   python audit.py show vet-review      # rows of the pinned version
   python audit.py snapshot vet_dec08   # a named read-only copy for the monthly report
   python audit.py history && python audit.py report     # timeline + output/audit.md
   ./run_audit_demo.sh                  # all of the above, in order
   MEWS_NS=pxt://<your-org>:<your-db>/mews python audit.py seed   # the same audit on Pixeltable Cloud, after: pxt schema update app.py pxt://<your-org>:<your-db>/mews
   ```


## Quickstart

Requires Python 3.11+ and `pixeltable>=0.7.27`.

```bash
git clone https://github.com/pierrebrunelle/pixeltable-falconry-mews-weights.git
cd pixeltable-falconry-mews-weights
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Create the tables in a local catalog directory named `mews`
pxt schema update app.py mews

pxt schema update app.py mews
python audit.py seed                 # 3 birds + 14 days of weigh-ins; 2 unreadable readings keep their errors
python audit.py errors               # the cells that failed to parse
python audit.py fix                  # corrections from data/corrections.json via update(); blank readings deleted
python audit.py pin vet-review       # remember the current version for the vet
python audit.py import data/weigh_ins_bad_batch.csv   # a scale left in pound mode
python audit.py diff 3 4             # rows added by the bad batch
python audit.py undo                 # revert it
python audit.py import data/weigh_ins_dec08.csv       # the next write reuses the reverted version number
python audit.py show vet-review      # rows of the pinned version
python audit.py snapshot vet_dec08   # a named read-only copy for the monthly report
python audit.py history && python audit.py report     # timeline + output/audit.md
./run_audit_demo.sh                  # all of the above, in order
MEWS_NS=pxt://<your-org>:<your-db>/mews python audit.py seed   # the same audit on Pixeltable Cloud, after: pxt schema update app.py pxt://<your-org>:<your-db>/mews
```

## Deploy to Pixeltable Cloud

The same `app.py` runs on [Pixeltable Cloud](https://pixeltable.com). Sign in (or get a free trial database with `pxt new`), point the second database entry in `pixeltable.toml` at your own database, then deploy:

```bash
pxt login                       # or: export PIXELTABLE_API_KEY=<your-api-key>
# edit pixeltable.toml: name = 'pxt://<your-org>:<your-db>'
pxt db update pxt://<your-org>:<your-db>                 # build the image and upload the project
pxt schema update app.py pxt://<your-org>:<your-db>       # create the tables at the database root (no per-app folder)
```

Keep keys in environment variables or `pxt secret set`, never in code.

## Code walkthrough

**1. Business logic is plain Python, in `udfs.py`.** A `@pxt.udf` function can be used as a column expression. Pixeltable records UDFs by module path (`udfs.parse_weight_g`), so they live in their own importable module rather than inline in the app: the daemon, serving workers and Pixeltable Cloud import it again by that path.

```python
# udfs.py
@pxt.udf
def parse_weight_g(raw: str) -> float:
    """'712 g', '25.1 oz' or '1.57 lb' -> grams. A garbled reading raises, so the cell keeps the error."""
    m = _READING.match(raw)
    if m is None:
        raise ValueError(f'unreadable scale reading: {raw!r}')
    return round(float(m.group(1)) * GRAMS_PER_UNIT[m.group(2).lower()], 1)
```

**2. Tables are Python classes (`app.py`).** Annotated attributes are stored columns; attributes assigned an expression are **computed columns** (`id`, `weight_g`, `band`), evaluated incrementally on every insert or update and recomputed when their inputs change. Indexes live next to the columns.

```python
# app.py
class WeighIns(TableModel, name='weigh_ins'):
    id = pxt.Column(value=pxtf.uuid.uuid7(), primary_key=True)
    bird_id: pxt.String
    weighed_at: pxt.Timestamp
    raw_reading: pxt.String
    target_g: pxt.Float
    food_g: pxt.Int | None
    handler: pxt.String
    note: pxt.String | None
    weight_g = parse_weight_g(raw_reading)
    pct_of_target = weight_g / target_g * 100.0
    band = condition_band(pct_of_target)
    __indexes__ = [pxt.BtreeIndex(bird_id)]
```

**3. Queries are functions (`app.py`).** `@pxt.query` wraps a Pixeltable query so it can be called from Python or exposed as a route:

```python
# app.py
@pxt.query
def bird_log(bird: str):
    return (
        WeighIns.where(WeighIns.bird_id == bird)
        .order_by(WeighIns.weighed_at)
        .select(WeighIns.weighed_at, WeighIns.weight_g, WeighIns.pct_of_target, WeighIns.band, WeighIns.handler)
    )
```

## Learn more

- 🌐 Website: https://pixeltable.com
- 📚 Docs: https://docs.pixeltable.com
- 💻 Source: https://github.com/pixeltable/pixeltable (⭐ star it if Pixeltable is useful to you)
- 📦 PyPI: https://pypi.org/project/pixeltable/
- 🧩 More example apps: https://pierrebrunelle.github.io/awesome-pixeltable-apps/

**[More Pixeltable example apps →](https://pierrebrunelle.github.io/awesome-pixeltable-apps/)**

---

<sub>Built as part of a daily series of Pixeltable example apps · Pixeltable 0.7.27 · Python, incremental computed columns · Licensed under Apache-2.0.</sub>
