# SPDX-License-Identifier: Apache-2.0
"""The chain port is one standard: the port's sheet and the card node's have the same parts, joined the same way."""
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


if __name__ == "__main__":
    unittest.main()
