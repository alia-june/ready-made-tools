from hashlib import sha256
import unittest

from bitmap_regions import region_digest
from review_sampling import select


class PreviewTests(unittest.TestCase):
    def test_bitmap_region(self):
        actual = region_digest(b"abcdef", image_width=3, image_height=2,
                               x=1, y=0, width=1, height=2, bytes_per_pixel=1)
        self.assertEqual(actual, sha256(b"be").hexdigest())

    def test_sample_order_invariance(self):
        records = [("a", "first"), ("a", "second"), ("b", "third")]
        result = select(records, seed="fixture", maximum_per_stratum=1)
        self.assertEqual(result, select(reversed(records), seed="fixture", maximum_per_stratum=1))
        self.assertEqual(result["populations"], {"a": 2, "b": 1})
        self.assertEqual(len(result["selected"]), 2)
