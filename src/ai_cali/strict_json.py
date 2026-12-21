"""Strict JSON decoding for requests and model answers."""
import json
import math


def unique_object(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON fields.")
    return result


def finite_only(_):
    raise ValueError("Non-finite JSON value.")


def parse_number(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Out-of-range number.")
    return number


def decode(data):
    return json.loads(data, object_pairs_hook=unique_object, parse_constant=finite_only,
                      parse_float=parse_number)
