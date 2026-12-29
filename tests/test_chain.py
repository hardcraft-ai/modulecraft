# SPDX-License-Identifier: Apache-2.0
"""The chain port is one standard: the port's sheet and the card node's have the same parts, joined the same way,
and the isolated port differs from the plain one only by its transceiver and what stands on the board's side of it."""
import os
import tomllib
import unittest

MODULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modules")


def load(mid):
    with open(os.path.join(MODULES, mid, "module.toml"), "rb") as f:
        return tomllib.load(f)


class ChainTest(unittest.TestCase):
    port, node = load("hardcraft-can-port"), load("hardcraft-can-node")

    def test_parts(self):
        node = {p["ref"]: p for p in self.node["circuit"]["parts"]}
        for p in self.port["circuit"]["parts"]:
            n = dict(node[p["ref"]], footprint=node[p["ref"]]["footprint"].replace("hardcraft-can-node:", "hardcraft-can-port:"))
            self.assertEqual(p, n)

    def test_nets(self):
        refs = {p["ref"] for p in self.port["circuit"]["parts"]}
        port = {n["net"]: set(n["pins"]) for n in self.port["circuit"]["nets"]}
        node = {n["net"]: {p for p in n["pins"] if p.split(".")[0] in refs} for n in self.node["circuit"]["nets"]}
        self.assertEqual(port, {k: v for k, v in node.items() if v})

    def test_connectors(self):
        pins = [[c["pins"] for c in m["connector"]] for m in (self.port, self.node)]
        self.assertEqual(*pins)


class IsolatedPortTest(unittest.TestCase):
    """The isolated port is the plain port with another U2: the chain's side has the same parts on the same nets."""
    port, iso = load("hardcraft-can-port"), load("hardcraft-can-port-iso")
    own = {"U2", "R3", "C8"}            # the isolated transceiver, its pull-up, the place across the gap

    def test_parts(self):
        port = {p["ref"]: p for p in self.port["circuit"]["parts"]}
        iso = {p["ref"]: p for p in self.iso["circuit"]["parts"]}
        self.assertEqual(set(iso) - set(port), self.own - {"U2"})
        self.assertEqual(set(port) - set(iso), set())
        for ref, p in port.items():
            if ref not in self.own:
                self.assertEqual(dict(p, footprint=p["footprint"].replace("hardcraft-can-port:", "hardcraft-can-port-iso:")), iso[ref])

    def test_nets(self):
        # on the plain port the chain's ground and 5 V are the board's; here they are nets of their own
        same = {"GND_CHAIN": "GND", "5V_BUS": "5V"}
        def nets(m, rename={}):
            out = {}
            for n in m["circuit"]["nets"]:
                pins = {p for p in n["pins"] if p.split(".")[0] not in self.own}
                if pins:
                    out.setdefault(rename.get(n["net"], n["net"]), set()).update(pins)
            return out
        self.assertEqual(nets(self.iso, same), nets(self.port))

    def test_two_grounds(self):
        # only U2 and the place C8 may have pins on both grounds
        nets = {n["net"]: {p.split(".")[0] for p in n["pins"]} for n in self.iso["circuit"]["nets"]}
        self.assertEqual(nets["GND"] & nets["GND_CHAIN"], {"U2", "C8"})
        chain = set().union(*(refs for name, refs in nets.items() if name not in ("GND", "3V3", "CAN_TX", "CAN_RX")))
        board = nets["GND"] | nets["3V3"] | nets["CAN_TX"] | nets["CAN_RX"]
        self.assertEqual(chain & board, {"U2", "C8"})

    def test_connectors(self):
        pins = [[c["pins"] for c in m["connector"]] for m in (self.port, self.iso)]
        self.assertEqual(*pins)


if __name__ == "__main__":
    unittest.main()
