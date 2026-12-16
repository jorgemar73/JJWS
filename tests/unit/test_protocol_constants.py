from jjws.protocol import protocol_constants as pc


def test_frame_layout_covers_all_fourteen_bytes_without_overlap():
    indexes = [0, pc.STATUS_INDEX, pc.WEIGHT_TYPE_INDEX, pc.CR_INDEX, pc.LF_INDEX]
    indexes += list(range(*pc.WEIGHT_SLICE.indices(pc.FRAME_LENGTH)))
    indexes += list(range(*pc.UNIT_SLICE.indices(pc.FRAME_LENGTH)))
    assert sorted(indexes) == list(range(pc.FRAME_LENGTH))


def test_weight_and_unit_field_sizes_match_the_manual():
    assert pc.WEIGHT_SLICE.stop - pc.WEIGHT_SLICE.start == 7
    assert pc.UNIT_SLICE.stop - pc.UNIT_SLICE.start == 2


def test_documented_unit_codes_are_the_described_units_and_have_no_padding():
    assert frozenset(pc.UNIT_DESCRIPTIONS) == pc.DOCUMENTED_UNIT_CODES
    assert all(code == code.strip() for code in pc.DOCUMENTED_UNIT_CODES)
    assert {"kg", "g", "t", "oz", "lb", "kl", "UN", "%", "N", "kN"} == pc.DOCUMENTED_UNIT_CODES


def test_status_and_type_codes_are_the_documented_ones():
    assert {"S", "M", "O", "U"} == pc.VALID_STATUSES
    assert {"G", "N"} == pc.VALID_WEIGHT_TYPES
