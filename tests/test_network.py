import importlib.util
import json
import pathlib
import unittest

_p = pathlib.Path(__file__).parent.parent / "custom_components/metro_santiago/network.py"
_spec = importlib.util.spec_from_file_location("network", _p)
network = importlib.util.module_from_spec(_spec)
import sys

sys.modules["network"] = network
_spec.loader.exec_module(network)


def station(code, estado="1", **kw):
    return {"nombre": code, "codigo": code, "estado": estado, "combinacion": kw.get("comb", ""),
            "descripcion": kw.get("desc", "Estación Operativa"),
            "descripcion_app": kw.get("desc_app", "Habilitada"), "mensaje": kw.get("msg", "")}


def payload(line_estado="1", stations=None):
    return {"l1": {"estado": line_estado, "mensaje": "", "mensaje_app": "Línea disponible",
                   "estaciones": stations if stations is not None else [station("SP", comb="L5, L2"), station("NP")]}}


class ParseNetworkTest(unittest.TestCase):
    def test_all_ok(self):
        lines = network.parse_network(payload())
        self.assertEqual(lines["l1"].state, network.STATE_OPERATIONAL)
        self.assertEqual(lines["l1"].name, "Línea 1")
        self.assertEqual(lines["l1"].stations[0].transfers, ("l5", "l2"))

    def test_affected_station_marks_line_issues(self):
        lines = network.parse_network(payload(stations=[station("SP"), station("NP", "2", desc="Cerrada")]))
        self.assertEqual(lines["l1"].state, network.STATE_ISSUES)
        self.assertEqual([s.code for s in lines["l1"].affected_stations], ["NP"])

    def test_station_description_app(self):
        lines = network.parse_network(payload(stations=[station("NP", desc_app="Cierre temporal")]))
        self.assertEqual(lines["l1"].stations[0].description_app, "Cierre temporal")
        self.assertEqual(network.parse_network(payload())["l1"].stations[0].description_app, "Habilitada")

    def test_unknown_line_code_is_issues(self):
        self.assertEqual(network.parse_network(payload(line_estado="9"))["l1"].state, network.STATE_ISSUES)

    def test_integer_status_still_ok(self):
        p = payload()
        p["l1"]["estado"] = 1
        self.assertEqual(network.parse_network(p)["l1"].state, network.STATE_OPERATIONAL)

    def test_line_message_falls_back_to_app_message(self):
        self.assertEqual(network.parse_network(payload())["l1"].message, "Línea disponible")

    def test_ignores_unknown_top_level_keys(self):
        p = payload()
        p["meta"] = "x"
        self.assertEqual(list(network.parse_network(p)), ["l1"])

    def test_malformed_raises(self):
        for bad in (None, [], {}, {"x": 1}, "str"):
            with self.assertRaises(network.NetworkParseError):
                network.parse_network(bad)

    def test_real_shape_roundtrip(self):
        raw = json.loads(json.dumps(payload()))
        self.assertEqual(len(network.parse_network(raw)["l1"].stations), 2)


if __name__ == "__main__":
    unittest.main()
