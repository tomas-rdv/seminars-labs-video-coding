
import numpy as np


# EXERCISE 6 CLASS AND FUNCTIONS:

class DCTCodec:

    @staticmethod
    def dct_matrix():
        matrix = np.zeros((8, 8)) # Create an empty 8x8 matrix

        for k in range(8):
            for n in range(8):
                if k == 0:
                    alpha = np.sqrt(1 / 8)
                else:
                    alpha = np.sqrt(2 / 8)
                matrix[k, n] = alpha * np.cos((2 * n + 1) * k * np.pi / 16) # Calculate the DCT basis function value

        return matrix

    @staticmethod
    def encode(block):
        matrix = DCTCodec.dct_matrix()
        block = block.astype(float) - 128 # Center the pixel values around zero
        # Apply the DCT using matrix multiplication
        result = np.dot(matrix, block)
        coefficients = np.dot(result, matrix.T)

        return coefficients

    @staticmethod
    def decode(coefficients):
        matrix = DCTCodec.dct_matrix()
        # Apply the inverse DCT
        result = np.dot(matrix.T, coefficients)
        block = np.dot(result, matrix)

        return block + 128

    # Quality factor
    # Reference: https://www.cl.cam.ac.uk/teaching/1011/R08/jpeg/acs10-jpeg.pdf
    # We adapt the reference to use a function instead of a fixed qf = 75, allowing to choose the quality factor between 1 and 100
    @staticmethod
    def get_quantization_table(quality, base_table):

        # Only let quality factors between 1 and 100
        if not 1 <= quality <= 100:
            raise ValueError("Quality factor must be between 1 and 100!")

        if quality < 50:        # Calculate the scaling factor according to the quality factor
            scale = np.floor(5000 / quality)
        else:
            scale = 200 - 2 * quality

        table = np.round(base_table * scale / 100)   # Scale the quantization table and keep values within the valid range
        table = np.clip(table, 1, 255)

        return table

    # Quantize DCT coefficients using the quantization table
    @staticmethod
    def quantize(coefficients, table):
        return np.round(coefficients / table)

    # Dequantize coefficients using the quantization table
    @staticmethod
    def dequantize(quantized_coefficients, table):
        return quantized_coefficients * table
