import hashlib
import re

import pytest

from edgebench import dataset


def test_determinista_y_sensible_a_la_semilla():
    assert dataset.generate_order(1, 5) == dataset.generate_order(1, 5)
    assert dataset.generate_order(1, 5) != dataset.generate_order(2, 5)
    assert dataset.generate_order(1, 5)["order_id"] == "ORD-0000005"


def test_importes_exactos_sin_float_ni_exponentes():
    line = dataset.dumps(dataset.generate_order(3, 10))
    assert not re.search(r"\d[eE][+-]?\d", line)
    assert all(re.fullmatch(r"\d+\.\d{2}", m) for m in re.findall(r'"(?:price|subtotal|tax|final_total)":([-\d.]+)', line))


def test_pago_coherente_con_items():
    for i in range(50):
        d = dataset.generate_order(9, i)
        sub = sum(it["qty"] * int(it["price"].replace(".", "")) for it in d["items"])
        p = d["payment"]
        assert int(p["subtotal"].replace(".", "")) == sub
        assert int(p["final_total"].replace(".", "")) == sub + int(p["tax"].replace(".", ""))


def test_prefijos_anidados_y_manifiesto(tmp_path):
    path = tmp_path / "m.jsonl"
    m = dataset.build(path, 7, 300, (100, 300))
    lines = path.read_bytes().splitlines(keepends=True)
    assert m["prefixes"]["100"]["sha256"] == hashlib.sha256(b"".join(lines[:100])).hexdigest()
    assert m["prefixes"]["300"]["sha256"] == m["sha256"]
    assert m["documents"] == 300 and m["items"] == m["prefixes"]["300"]["items"]
    assert dataset.verify(path, m) == []
    assert list(dataset.iter_lines(path, 100)) == [l.decode().rstrip("\n") for l in lines[:100]]


def test_verify_detecta_alteracion(tmp_path):
    path = tmp_path / "m.jsonl"
    m = dataset.build(path, 7, 120, (100,))
    raw = bytearray(path.read_bytes())
    raw[50] ^= 0x01
    path.write_bytes(bytes(raw))
    assert dataset.verify(path, m)


def test_no_sobrescribe(tmp_path):
    path = tmp_path / "m.jsonl"
    dataset.build(path, 1, 5, ())
    with pytest.raises(FileExistsError):
        dataset.build(path, 1, 5, ())


def test_media_de_items_cercana_a_tres_y_cobertura(tmp_path):
    m = dataset.build(tmp_path / "m.jsonl", 11, 2000, ())
    assert abs(m["items"] / m["documents"] - 3.0) < 0.15
    assert m["countries"] == 12 and m["categories"] == 8
    assert set(m["status_counts"]) == set(dataset.STATUSES)
