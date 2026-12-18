import unittest
from radar import CONFIG, report
from engine import rank, terms


class RadarTests(unittest.TestCase):
    def test_new_name_and_history(self):
        docs=[dict(title="ZephyrMesh "+s,source=s,group="research",url="https://"+s+".org",stars=None,summary="") for s in ["alpha","beta"]]
        first=rank(docs,{}, {},CONFIG)
        self.assertIsNone(first["zephyrmesh"]["growth"])
        self.assertIsNone(first["zephyrmesh"]["star_change"])
        docs.append(dict(docs[0],title="ZephyrMesh gamma",url="https://gamma.org"))
        second=rank(docs,first,{},CONFIG)
        self.assertEqual(second["zephyrmesh"]["growth"],1)
        self.assertIn("https://gamma.org",report(second,"sample")[0])
    def test_empty(self):
        self.assertEqual(rank([],{}, {},CONFIG),{})
        self.assertIn("Insufficient evidence",report({},"sample")[0])
    def test_phrase(self):
        self.assertIn("photonic mesh",terms("A photonic mesh for inference"))
