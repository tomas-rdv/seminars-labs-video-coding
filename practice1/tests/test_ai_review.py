# SAME BUT ADAPTED TO PRACTICE 1 
import numpy as np

from services.color import ColorTranslator
from services.entropy import RLECodec
from services.transforms import DCTCodec


def test_zigzag_round_trip():

    matrix = np.arange(64).reshape(8, 8)

    result = ColorTranslator.inverse_zigzag(ColorTranslator.zigzag(matrix))

    assert np.array_equal(result, matrix)


def test_rle_round_trip():

    values = [0, 0, 0, 5, 5, 2, 0, 0, 2, 2]

    encoded = RLECodec.encode_rle(values)

    decoded = RLECodec.decode_rle(encoded)

    assert decoded == values


def test_dct_round_trip():

    block = np.arange(64).reshape(8, 8).astype(float)

    encoded = DCTCodec.encode(block)

    decoded = DCTCodec.decode(encoded)

    assert np.allclose(decoded, block, atol=1e-10)
