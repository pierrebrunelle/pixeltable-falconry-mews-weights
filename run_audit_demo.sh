#!/usr/bin/env bash
# The full audit story, in order. Assumes: pxt schema update app.py "${MEWS_NS:-mews}"
set -u
PY=${PYTHON:-python}
step() { echo; echo "\$ python audit.py $*"; $PY audit.py "$@"; }
step seed
step errors
step fix
step pin vet-review
step import data/weigh_ins_bad_batch.csv
step pin after-bad-batch
step diff 3 4
step undo
step import data/weigh_ins_dec08.csv
step show after-bad-batch      # refused: v4 now holds the Dec 8 batch, not the pinned rows
step show vet-review
step snapshot vet_dec08
step undo                      # refused while the snapshot needs the current version
step history
step report
