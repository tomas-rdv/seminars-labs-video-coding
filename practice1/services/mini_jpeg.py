
import numpy as np
import subprocess

from .color import ColorTranslator
from .transforms import DCTCodec
from .entropy import RLECodec


# EXERCISE 8: Mini-JPEG:

class MiniJPEG:

    @staticmethod
    def encode_image(image_path, quality, quantization_table):

        # Load image in grayscale using FFmpeg
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", image_path, "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"],
            stdout=subprocess.PIPE,
            check=True
        )

        # Image dimensions FFmpeg
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", image_path],
            capture_output=True,
            text=True,
            check=True
        )
        width, height = map(int, probe.stdout.strip().split("x"))   # Convert the image dimensions from text into integers
        image = np.frombuffer(result.stdout, dtype=np.uint8).reshape(height, width)  # Convert the raw pixel bytes into a NumPy array and reshape it into the image matrix

        # Pad the image because our DCT function only works with 8×8 blocks
        padded_height = (height + 7) // 8 * 8
        padded_width = (width + 7) // 8 * 8
        padded_image = np.pad(image, ((0, padded_height - height), (0, padded_width - width)), mode="edge")

        # Get the quantization table for the selected quality
        table = DCTCodec.get_quantization_table(quality, quantization_table)
        reconstructed = np.zeros_like(padded_image, dtype=float)

        rle_data = []

        # Compress and decompress the image block by block..
        for i in range(0, padded_height, 8):
            for j in range(0, padded_width, 8):

                block = padded_image[i:i+8, j:j+8]

                # DCT and quantization
                coefficients = DCTCodec.encode(block)
                quantized = DCTCodec.quantize(coefficients, table)

                # Zigzag and RLE
                zigzag_values = ColorTranslator.zigzag(quantized)
                rle_values = RLECodec.encode_rle(zigzag_values)
                rle_data.append(rle_values)

                # Decode the block
                decoded_zigzag = RLECodec.decode_rle(rle_values)
                decoded_quantized = ColorTranslator.inverse_zigzag(decoded_zigzag)

                # Dequantization and inverse DCT
                dequantized = DCTCodec.dequantize(decoded_quantized, table)
                reconstructed_block = DCTCodec.decode(dequantized)

                reconstructed[i:i+8, j:j+8] = reconstructed_block

        reconstructed = reconstructed[:height, :width]     # Remove padding

        compressed_size = sum(len(block) for block in rle_data)     # Count the RLE symbols

        return image, reconstructed, compressed_size
