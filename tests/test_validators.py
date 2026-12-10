from datetime import datetime

import pytest
from utils.validators import (
    ValidationError,
    extract_number,
    parse_coordinates,
    parse_datetime,
    validate_location_input,
)

def test_valid_coordinates():
    assert parse_coordinates("9.07, 7.40") == (9.07, 7.40)
    assert parse_coordinates("-33.86 151.2") == (-33.86, 151.2)
    assert parse_coordinates("9.07;7.40") == (9.07, 7.40)


def test_out_of_range():
    with pytest.raises(ValidationError):
        parse_coordinates("95, 10")


def test_name_is_not_coordinates():
    assert parse_coordinates("Abuja") is None



def test_place_name_is_cleaned():
    assert validate_location_input("  Abuja,   Nigeria ") == ("name", "Abuja, Nigeria")


def test_coordinates_are_detected():
    assert validate_location_input("9.07, 7.40") == ("coords", (9.07, 7.40))


@pytest.mark.parametrize("bad", ["", "123", "@@@"])
def test_invalid_input(bad):
    with pytest.raises(ValidationError):
        validate_location_input(bad)



def test_extract_number():
    assert extract_number("35.2 µg/m³") == 35.2
    assert extract_number("n/a") is None
    assert extract_number(None) is None


def test_valid_datetime():
    assert parse_datetime("2026-11-03 14:00") == datetime(2026, 11, 3, 14, 0)


@pytest.mark.parametrize("bad", ["02/11/2026", "2026-13-40"])
def test_bad_datetime(bad):
    with pytest.raises(ValidationError):
        parse_datetime(bad)