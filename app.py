"""Falconry mews weight log: tables and queries (audit.py drives the audit trail)."""

import pixeltable as pxt
import pixeltable.functions as pxtf

from udfs import condition_band, parse_weight_g

TableModel = pxt.model_base()


class Birds(TableModel, name='birds'):
    bird_id = pxt.Column(type=pxt.String, primary_key=True)
    species: pxt.String
    name: pxt.String
    hatch_year: pxt.Int
    sex: pxt.String
    flying_weight_g: pxt.Float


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


@pxt.query
def bird_log(bird: str):
    return (
        WeighIns.where(WeighIns.bird_id == bird)
        .order_by(WeighIns.weighed_at)
        .select(WeighIns.weighed_at, WeighIns.weight_g, WeighIns.pct_of_target, WeighIns.band, WeighIns.handler)
    )
