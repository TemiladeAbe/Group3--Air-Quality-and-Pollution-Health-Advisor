import pytest
from utils.validators import ValidationError, parse_coordinates


def test_valid_coordinates():
    assert parse_coordinates("9.07, 7.40") == (9.07, 7.40)
    assert parse_coordinates("-33.86 151.2") == (-33.86, 151.2)
    assert parse_coordinates("9.07;7.40") == (9.07, 7.40)


def test_out_of_range():
    with pytest.raises(ValidationError):
        parse_coordinates("95, 10")


def test_name_is_not_coordinates():
    assert parse_coordinates("Abuja") is None