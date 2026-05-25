from app.services.csv_parser import validate_csv, parse_csv

VALID = b"name,address,phone\nGeneral Hospital,123 Main St,555-1234\nCity Clinic,456 Oak Ave,\n"


def test_valid_csv_no_errors():
    assert validate_csv(VALID) == []


def test_phone_is_optional():
    assert validate_csv(b"name,address\nGeneral Hospital,123 Main St\n") == []


def test_missing_address_column():
    errors = validate_csv(b"name,phone\nGeneral Hospital,555-1234\n")
    assert any("address" in e for e in errors)


def test_exceeds_max_rows():
    rows = "\n".join(f"Hospital {i},{i} Main St" for i in range(21))
    errors = validate_csv(f"name,address\n{rows}".encode())
    assert any("20" in e for e in errors)


def test_empty_name_in_row():
    errors = validate_csv(b"name,address\n,123 Main St\n")
    assert any("Row 1" in e for e in errors)


def test_parse_maps_rows_correctly():
    hospitals = parse_csv(VALID)
    assert len(hospitals) == 2
    assert hospitals[0].name == "General Hospital"
    assert hospitals[0].phone == "555-1234"
    assert hospitals[1].phone is None
