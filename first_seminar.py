import numpy as np
import subprocess # Added for ex 4
import heapq # Added for ex 7 bonus
import pywt  # Added for ex 9


################################
# CLASSES AND FUNCTIONS
################################

# THIS CLASS IS USED FOR EXERCISE 2, 4 AND 5!
class ColorTranslator:

    # EXERCISE 2 FUNCTIONS:
    # rgb2yuv and yuv2rgb based on https://gist.github.com/awoimbee/83c0a409e8aeb1700d999505a5ee9bf7
    # Coefficients taken from OpenCV https://github.com/opencv/opencv

    @staticmethod
    def rgb2yuv(rgb):

        # RGB to YUV conversion matrix based on BT.601
        m = np.array([
            [0.29900, -0.147108,  0.614777],
            [0.58700, -0.288804, -0.514799],
            [0.11400,  0.435912, -0.099978]
        ])

        yuv = np.dot(rgb, m) # Convert RGB to YUV multiplying with the conversion matrix
        yuv[..., 1:] += 0.5 # Shift U and V to center chroma values around 0.5

        return yuv

    
    @staticmethod
    def yuv2rgb(yuv):

        # YUV to RGB conversion matrix based on BT.601 (Inverse conversion matrix)
        m = np.array([
            [1.000,  1.000, 1.000],
            [0.000, -0.394, 2.032],
            [1.140, -0.581, 0.000]
        ])

        yuv = np.array(yuv, dtype=float, copy=True) # Create a copy of the input array to avoid modifying the original data
        yuv[..., 1:] -= 0.5 # Remove offset from U and V channels to center chroma values again around 0
        rgb = np.dot(yuv, m) # Convert YUV to RGB multiplying with the conversion matrix

        return rgb

    # EXERCISE 4 FUNCTION (resize automation using FFmpeg):
    @staticmethod
    def resize(input_image, output_image, factor):

        # Resize the image using FFmpeg (same as in the terminal: e.g. ffmpeg -y -i input.jpeg -vf "scale=iw/2:ih/2" half.png)
        subprocess.run(["ffmpeg", "-y", "-i", input_image, "-vf", f"scale=iw/{factor}:ih/{factor}", output_image], check=True)

    # EXERCISE 5 FUNCTIONS (Zigzag: we got the code idea/template from https://www.geeksforgeeks.org/python/python-program-for-print-matrix-in-zag-zag-fashion/):
    @staticmethod
    def zigzag(matrix):
        rows = 8
        columns = 8
        solution = [[] for i in range(rows + columns - 1)] # Create an empty list for each diagonal

        for i in range(rows):
            for j in range(columns):
                d = i + j
                # Alternate the direction of each diagonal
                if d % 2 == 0:
                    # Add at beginning
                    solution[d].insert(0, matrix[i][j].item())
                else:
                    # Add at end of the list
                    solution[d].append(matrix[i][j].item())

        # Combine all diagonals into a single list
        result = []

        for diagonal in solution:
            result.extend(diagonal)

        return result

    @staticmethod
    def inverse_zigzag(values): # Inverse process to ZigZag. Follows the same logic, but instead of reading the values in a zigzag order, we place them back in their original positions in the matrix.

        rows = 8
        columns = 8
        matrix = np.zeros((rows, columns)) # Create an empty matrix
        solution = [[] for i in range(rows + columns - 1)]  # Store the positions of each diagonal

        for i in range(rows):
            for j in range(columns):
                d = i + j
                if d % 2 == 0:
                    solution[d].insert(0, (i, j))
                else:
                    solution[d].append((i, j))

        # Place each value back in its original position
        index = 0
        for diagonal in solution:
            for i, j in diagonal:
                matrix[i, j] = values[index]
                index += 1

        return matrix
    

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



# EXERCISE 7 CLASS AND FUNCTIONS (Run-length encoding):

# RLE
# Implemented ourselves using the RLE principle explained in the theory

class RLECodec:

    @staticmethod
    def encode_rle(values):

        if len(values) == 0: # Empty sequence
            return []

        encoded = []
        current_value = values[0] # Start with the first value
        count = 1 # Counter

        # Go through all the values
        for value in values[1:]:
            if value == current_value:
                count += 1 # Increase the count if the value is repeated
            else:
                encoded.append((current_value, count)) # Store the value and its count
                current_value = value
                count = 1

        # Store the results
        encoded.append((current_value, count))

        return encoded


    @staticmethod
    def decode_rle(encoded):

        # Reconstruct the sequence by repeating each value according to its count
        decoded = []
        for value, count in encoded:
            decoded.extend([value] * count)

        return decoded


# EXERCISE 7 BONUS (Huffman coding)
# Copied and adapted from: https://www.geeksforgeeks.org/dsa/huffman-coding-in-python/
# Calculate the frequency of each symbol directly from our RLE output,
# instead of providing the characters and frequencies manually as in the original code

class Node:
    def __init__(self, symbol=None, frequency=None):
        self.symbol = symbol
        self.frequency = frequency
        self.left = None
        self.right = None

    def __lt__(self, other):
        return self.frequency < other.frequency

def build_huffman_tree(chars, freq):

    # Create a priority queue of nodes
    priority_queue = [Node(char, f) for char, f in zip(chars, freq)]
    heapq.heapify(priority_queue)

    # Build the Huffman tree
    while len(priority_queue) > 1:
        left_child = heapq.heappop(priority_queue)
        right_child = heapq.heappop(priority_queue)
        merged_node = Node(frequency=left_child.frequency + right_child.frequency)
        merged_node.left = left_child
        merged_node.right = right_child
        heapq.heappush(priority_queue, merged_node)

    return priority_queue[0]

def generate_huffman_codes(node, code="", huffman_codes=None):
    if huffman_codes is None:
        huffman_codes = {}

    if node is not None:
        if node.symbol is not None:
            huffman_codes[node.symbol] = code
        generate_huffman_codes(node.left, code + "0", huffman_codes)
        generate_huffman_codes(node.right, code + "1", huffman_codes)

    return huffman_codes


# Added! We calculate the frequencies of the RLE values directly from the RLE output
def huffman_encoding(rle_values):

    frequencies = {}
    for value in rle_values:
        if value in frequencies:
            frequencies[value] += 1
        else:
            frequencies[value] = 1

    chars = list(frequencies.keys())
    freq = list(frequencies.values())

    # Build the Huffman tree
    root = build_huffman_tree(chars, freq)

    # Generate Huffman codes
    huffman_codes = generate_huffman_codes(root)

    # Encode the RLE output
    encoded = "".join(huffman_codes[value] for value in rle_values)

    return encoded, huffman_codes, root

# Added to reconstruct the RLE sequence from the encoded binary string!
def huffman_decoding(encoded, root):

    decoded = []
    node = root

    # Decode the binary sequence
    for bit in encoded:
        if bit == "0":
            node = node.left
        else:
            node = node.right

        if node.symbol is not None:
            decoded.append(node.symbol)
            node = root

    return decoded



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
    


# EXERCISE 9: DWT CODEC:

# Reference: https://pywavelets.readthedocs.io/en/stable/ref/2d-dwt-and-idwt.html
class DWTCodec:

    def encode(self, image):   
        LL, (LH, HL, HH) = pywt.dwt2(image, "haar") # Apply a single-level DWT using the Haar wavelet
        return LL, LH, HL, HH
    
    def decode(self, LL, LH, HL, HH):
        reconstructed = pywt.idwt2((LL, (LH, HL, HH)), "haar")
        return reconstructed



""""
################################################################################
# HERE START THE TESTS and RESULTS!
##############################################################################
"""

################################
# EXERCISE 2: RGB ↔ YUV
################################
  
# Round trip test: RGB → YUV → RGB
# We use hardcoded RGB values as input to test the color conversion and evaluate the reconstruction error.

rgb = np.array([100, 150, 200]) / 255 # Normalize RGB values
yuv = ColorTranslator.rgb2yuv(rgb) # RGB to YUV
reconstructed_rgb = ColorTranslator.yuv2rgb(yuv) # YUV to RGB
error = np.abs(rgb - reconstructed_rgb) # Calculate reconstruction error

print("Original RGB:", rgb)
print("YUV:", yuv)
print("Reconstructed RGB:", reconstructed_rgb)
print("Error:", error)
print("Exactly equal:", np.array_equal(rgb, reconstructed_rgb))

# Conclusion (Do you get exactly the same values? If not, why not?):
# The reconstructed RGB values are not exactly the same as the original ones: Original RGB: [0.39215686 0.58823529 0.78431373] vs. Reconstructed RGB: [0.39219202 0.58834564 0.78425424]
# The error is very small, but not zero: Error: [3.52000000e-05 1.10588235e-04 5.88235294e-05]
# We assumed that this differences are caused by a limited precision of the BT.601 transformation coefficients and small rounding errors during the conversion.
# However, since the reconstruction error is very small, we can state that the original and reconstructed values are approximately equal.


################################
# EXERCISE 3: The chroma lie
################################

# 1) With FFmpeg, export the same image in 4:4:4, 4:2:2, 4:2:0 and 4:1:1 (-pix_fmt yuv444p, yuv422p, yuv420p, yuv411p). Compare the file sizes

# We do this from the terminal using "ffmpeg -i input.jpeg -pix_fmt yuv444p yuv444p.yuv" for each pixel format.
# The file sizes will vary based on the chroma subsampling used, with 4:4:4 being the largest and 4:1:1 being the smallest; we will check that in the output of the terminal.

# The terminal input used to export the same 1214x864 image using FFmpeg:
# ffmpeg -i input.jpeg -pix_fmt yuv444p yuv444p.yuv
# ffmpeg -i input.jpeg -pix_fmt yuv422p yuv422p.yuv
# ffmpeg -i input.jpeg -pix_fmt yuv420p yuv420p.yuv
# ffmpeg -i input.jpeg -pix_fmt yuv411p yuv411p.yuv

# File sizes obtained from Terminal and FFmpeg:
# Original JPEG: 344358 bytes (1214x864)
# yuv444p: 3073 KiB
# yuv422p: 2049 KiB
# yuv420p: 1536 KiB
# yuv411p: 1537 KiB

# The original JPEG is smaller because it is already compressed.
# Compared to 4:4:4, reducing chroma resolution saves up to 50% of the file size while keeping the same luma resolution.
# The small size difference between 4:2:0 and 4:1:1 is caused by the image width not being divisible by 4.

# 2) Experiment: blur only the chroma (U, V) heavily. Then blur only the luma (Y). Hint: FFmpeg extractplanes / mergeplanes

# Firstly, we extract the Y, U and V channels using extractplanes and following FFmpeg commands (from the official website):
# ffmpeg -i input.jpeg -vf "format=yuv444p,extractplanes=y" Y.png
# ffmpeg -i input.jpeg -vf "format=yuv444p,extractplanes=u" U.png
# ffmpeg -i input.jpeg -vf "format=yuv444p,extractplanes=v" V.png

# Then, we blur only the chroma channels using the following FFmpeg commands (applying a Gaussian blur with a sigma of 25 to the U and V channels):
# ffmpeg -i U.png -vf "gblur=sigma=25" U_blur.png
# ffmpeg -i V.png -vf "gblur=sigma=25" V_blur.png
# Finally, we merge the blurred U and V channels with the original Y channel using mergeplanes and the following FFmpeg command:
# ffmpeg -i Y.png -i U_blur.png -i V_blur.png -filter_complex "mergeplanes=0x001020:yuv444p,scale=in_range=full" chroma_blur.png

# After, we blur only the luma channel using the following FFmpeg command (applying, as done before, a Gaussian blur with a sigma of 25 to the Y channel):
# ffmpeg -i Y.png -vf "gblur=sigma=25" Y_blur.png
# Finally, we merge the blurred Y channel with the original U and V channels using mergeplanes and the following FFmpeg command:
# ffmpeg -i Y_blur.png -i U.png -i V.png -filter_complex "mergeplanes=0x001020:yuv444p,scale=in_range=full" luma_blur.png

# Conclusion:
# The luma blur is much more noticeable than the chroma blur.
# We are more sensitive to brightness details than color details, so JPEG and every video codec reduce chroma (less noticeable) resolution to save space without losing much visual quality.

# References for all commands used:
# https://ffmpeg.org/ffmpeg.html
# https://ffmpeg.org/ffmpeg-filters.html#extractplanes
# https://ffmpeg.org/ffmpeg-filters.html#mergeplanes
# https://ffmpeg.org/ffmpeg-filters.html#gblur


################################
# EXERCISE 4: Resize with FFmpeg
################################

# Exercise 4: Resize with FFmpeg

ColorTranslator.resize("input.jpeg", "half.png", 2)
ColorTranslator.resize("input.jpeg", "quarter.png", 4)
ColorTranslator.resize("input.jpeg", "eighth.png", 8)

# According to the official FFmpeg documentation, bicubic is the default scaling algorithm (ref: https://ffmpeg.org/ffmpeg-scaler.html). We also tested nearest neighbor using -sws_flags in the Terminal: 
# ffmpeg -i input.jpeg -vf "scale=iw/8:ih/8" -sws_flags bicubic bicubic.png
# ffmpeg -i input.jpeg -vf "scale=iw/8:ih/8" -sws_flags neighbor neighbor.png

# From the output images, we can clearly see that bicubic produces smoother edges, while nearest neighbor produces harsher edges since it selects the closest pixel.


################################
# EXERCISE 5: Zigzag
################################
matrix = np.arange(64).reshape(8, 8) # Create an 8x8 matrix with values from 0 to 63
zigzag_list = ColorTranslator.zigzag(matrix) # Convert the matrix into a zigzag list
reconstructed_matrix = ColorTranslator.inverse_zigzag(zigzag_list) # Reconstruct the original matrix

print("Original matrix:")
print(matrix)

print("Zigzag list:")
print(zigzag_list)

print("Reconstructed matrix:")
print(reconstructed_matrix)

print("Exactly equal:", np.array_equal(matrix, reconstructed_matrix))

# Why this order? Zigzag places the most important image information first and groups the zeros towards the end, making the data easier to compress.

# output: Original matrix:
# [[ 0  1  2  3  4  5  6  7]
#  [ 8  9 10 11 12 13 14 15]
#  [16 17 18 19 20 21 22 23]
#  [24 25 26 27 28 29 30 31]
#  [32 33 34 35 36 37 38 39]
#  [40 41 42 43 44 45 46 47]
#  [48 49 50 51 52 53 54 55]
#  [56 57 58 59 60 61 62 63]]
# Zigzag list:
# [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]
# Reconstructed matrix:
# [[ 0.  1.  2.  3.  4.  5.  6.  7.]
#  [ 8.  9. 10. 11. 12. 13. 14. 15.]
#  [16. 17. 18. 19. 20. 21. 22. 23.]
#  [24. 25. 26. 27. 28. 29. 30. 31.]
#  [32. 33. 34. 35. 36. 37. 38. 39.]
#  [40. 41. 42. 43. 44. 45. 46. 47.]
#  [48. 49. 50. 51. 52. 53. 54. 55.]
#  [56. 57. 58. 59. 60. 61. 62. 63.]]
# Exactly equal: True --> The method works correctly, as the original and reconstructed matrices are exactly equal.


################################
# EXERCISE 6: DCT + quantization
################################

# JPEG luminance quantization table
# Source: https://www.researchgate.net/figure/Standard-quantization-table-provided-by-JPEG-a-standard-luminance-quantization-table_fig2_373615577
quantization_table = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99]
    ])

# Test quality-scaled tables
for quality in [10, 50, 90]:
    scaled_table = DCTCodec.get_quantization_table(quality, quantization_table)
    print(f"\nQuantization table for quality {quality}:")
    print(scaled_table)


# DCT coefficients and quantization test

# Extract an 8x8 grayscale block from input.jpeg using FFmpeg
# Equivalent terminal command: ffmpeg -i input.jpeg -vf "format=gray,crop=8:8:0:0" -f rawvideo -pix_fmt gray pipe:1
result = subprocess.run(
    ["ffmpeg", "-i", "input.jpeg", "-vf", "format=gray,crop=8:8:0:0", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    check=True
)

block = np.frombuffer(result.stdout, dtype=np.uint8).reshape(8, 8) # Convert the raw pixel data into an 8x8 NumPy block

# Calculate the DCT coefficients of the extracted block
coefficients = DCTCodec.encode(block)
print("\nDCT coefficients:")
print(np.round(coefficients, 2))

# Compare quantized DCT coefficients at different quality levels
for quality in [90, 50, 10]:
    table = DCTCodec.get_quantization_table(quality, quantization_table)     # Generate the JPEG quantization table for the selected quality factor
    quantized_coefficients = DCTCodec.quantize(coefficients, table)  # Quantize the DCT coefficients using the table
    print(f"\nQuantized DCT coefficients (Quality {quality}):")
    print(quantized_coefficients)

# Question: Show what happens to the high-frequency coefficients when the quality goes down
"""
Output: 

Quantized DCT coefficients (Quality 90):
[[-148.    2.    6.   -2.   -0.   -0.    0.    0.]
 [  -5.   -3.    4.    0.    0.   -0.    0.    0.]
 [   2.    0.   -0.   -0.    0.    0.   -0.    0.]
 [   0.   -0.   -0.   -0.    0.    0.    0.    0.]
 [  -0.   -0.    0.   -0.    0.   -0.   -0.    0.]
 [   0.   -0.    0.    0.   -0.    0.   -0.   -0.]
 [  -0.    0.    0.   -0.    0.    0.   -0.   -0.]
 [  -0.    0.   -0.    0.   -0.    0.    0.    0.]]

Quantized DCT coefficients (Quality 50):
[[-28.   0.   1.  -0.  -0.  -0.   0.   0.]
 [ -1.  -0.   1.   0.   0.  -0.   0.   0.]
 [  0.   0.  -0.  -0.   0.   0.  -0.   0.]
 [  0.  -0.  -0.  -0.   0.   0.   0.   0.]
 [ -0.  -0.   0.  -0.   0.  -0.  -0.   0.]
 [  0.  -0.   0.   0.  -0.   0.  -0.  -0.]
 [ -0.   0.   0.  -0.   0.   0.  -0.  -0.]
 [ -0.   0.  -0.   0.  -0.   0.   0.   0.]]

Quantized DCT coefficients (Quality 10):
[[-6.  0.  0. -0. -0. -0.  0.  0.]
 [-0. -0.  0.  0.  0. -0.  0.  0.]
 [ 0.  0. -0. -0.  0.  0. -0.  0.]
 [ 0. -0. -0. -0.  0.  0.  0.  0.]
 [-0. -0.  0. -0.  0. -0. -0.  0.]
 [ 0. -0.  0.  0. -0.  0. -0. -0.]
 [-0.  0.  0. -0.  0.  0. -0. -0.]
 [-0.  0. -0.  0. -0.  0.  0.  0.]]

Conclusion: 
As the quality factor decreases from 90 to 50 and then to 10, the high-frequency (bottom-right)
coefficients progressively become zero due to stronger quantization. This removes more image detail,
reducing the amount of information needed to represent the image.
At Quality 10 only one coefficient remains non-zero (the DC coefficient).

"""


################################
# EXERCISE 7: Run-length encoding
################################

# Test RLE
test_values = [0, 0, 0, 5, 5, 2, 0, 0, 2, 2]

rle_values = RLECodec.encode_rle(test_values)
decoded_rle = RLECodec.decode_rle(rle_values)

print("\n--- RLE TEST ---")
print("Original:", test_values)
print("Encoded:", rle_values)
print("Decoded:", decoded_rle)


# Test Huffman coding using the RLE output
encoded_huffman, huffman_codes, root = huffman_encoding(rle_values)
decoded_huffman = huffman_decoding(encoded_huffman, root)

print("\n--- HUFFMAN TEST ---")
print("RLE input:", rle_values)
print("Huffman codes:", huffman_codes)
print("Encoded:", encoded_huffman)
print("Decoded:", decoded_huffman)

"""
Output:

--- RLE TEST ---
Original: [0, 0, 0, 5, 5, 2, 0, 0, 2, 2]
Encoded: [(0, 3), (5, 2), (2, 1), (0, 2), (2, 2)]
Decoded: [0, 0, 0, 5, 5, 2, 0, 0, 2, 2]

--- HUFFMAN TEST ---
RLE input: [(0, 3), (5, 2), (2, 1), (0, 2), (2, 2)]
Huffman codes: {(5, 2): '00', (0, 2): '01', (2, 2): '10', (2, 1): '110', (0, 3): '111'}
Encoded: 111001100110
Decoded: [(0, 3), (5, 2), (2, 1), (0, 2), (2, 2)]

Conclusion: 
Both RLE and Huffman encoding successfully encoded and decoded the sequences, reproducing the original data correctly.
Original and Decoded are the same.

"""


################################
# EXERCISE 8: Mini-JPEG TEST
################################

# Test at different quality factors as before
for quality in [90, 50, 10]:

    original, reconstructed, compressed_size = MiniJPEG.encode_image("input.jpeg", quality, quantization_table)

    # Calculate PSNR with the formula
    mse = np.mean((original.astype(float) - reconstructed) ** 2)
    psnr = 10 * np.log10(255 ** 2 / mse) if mse != 0 else float("inf")

    print(f"\n--- Mini-JPEG Q{quality} ---")
    print("Size (RLE symbols):", compressed_size)
    print("PSNR:", psnr)

    # Save the reconstructed image
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{original.shape[1]}x{original.shape[0]}", "-i", "pipe:0", f"EX 8/mini_jpeg_Q{quality}.png"],
        input=np.clip(reconstructed, 0, 255).astype(np.uint8).tobytes(),
        check=True
    )

"""
Output:
--- Mini-JPEG Q90 ---
Size (RLE symbols): 485034
PSNR: 52.31572423905149 

--- Mini-JPEG Q50 ---
Size (RLE symbols): 300548
PSNR: 29.260724492756758 

--- Mini-JPEG Q10 ---
Size (RLE symbols): 138460
PSNR: 24.003030321154107


COMPARISON WITH FFMPEG (in the terminal):
We used the recommended command format from the seminar: ffmpeg -i img.png -q:v N out.jpg

Generate a grayscale JPEG with high compression (Q31):
Terminal: ffmpeg -y -i input.jpeg -vf format=gray -q:v 31 "EX 8/ffmpeg_hard_compression.jpg"

Generate a grayscale JPEG using Q10 for comparison:
Terminal: ffmpeg -y -i input.jpeg -vf format=gray -q:v 10 -update 1 "EX 8/ffmpeg_Q10.jpg"

Calculate the PSNR between the original and FFmpeg Q10 images.
Terminal: ffmpeg -i input.jpeg -i "EX 8/ffmpeg_Q10.jpg" -lavfi "[0:v]format=gray[a];[1:v]format=gray[b];[a][b]psnr" -f null -
Output:
PSNR: 30.936900 dB

Compare the actual file sizes:
Terminal:
ls -lh "EX 8/ffmpeg_Q10.jpg" "EX 8/mini_jpeg_Q10.png"
Output:
-rw-r--r--@ 1 erikverdiermontero staff 176K 29 nov 20:40 EX 8/ffmpeg_Q10.jpg
-rw-r--r--@ 1 erikverdiermontero staff 845K 29 nov 20:26 EX 8/mini_jpeg_Q10.png

Conclusion:
The Mini-JPEG implementation achieves approximately a PSNR of 24 dB (at quality 10),
while FFmpeg achieves a PSNR of 31 (also Q10).
FFmpeg preserves more image fidelity in this comparison and visually
preserves the letters and finer details better. 

The Mini-JPEG output is 845 KB, while the FFmpeg Q10 output is 176 KB.
The FFmpeg output is considerably smaller and achieves a higher PSNR in
this comparison.

"""


################################
# EXERCISE 9: DWT: JPEG vs JPEG2000 battle
################################

# Load the image in grayscale using FFmpeg
width, height = map(int, subprocess.check_output(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x",
     "input.jpeg"]
).decode().strip().split("x"))

original = np.frombuffer(subprocess.check_output(
    ["ffmpeg", "-v", "error", "-i", "input.jpeg",
     "-vf", "format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
), dtype=np.uint8).reshape(height, width).astype(float)

# Apply the DWT
codec = DWTCodec()
LL, LH, HL, HH = codec.encode(original)

# Reconstruct 
reconstructed = codec.decode(LL, LH, HL, HH)

# Save the reconstructed image (terminal command equivalent: ffmpeg -y -v error -f rawvideo -pix_fmt gray -s WIDTHxHEIGHT -i pipe:0 EX 9/dwt_reconstructed.png)
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
     "-pix_fmt", "gray", "-s", f"{width}x{height}",
     "-i", "pipe:0", "EX 9/dwt_reconstructed.png"],
    input=np.clip(reconstructed, 0, 255).astype(np.uint8).tobytes(),
    check=True
)

# Normalize the subbands to visualize them
def normalize_band(band):
    band = band.astype(float)
    band = band - band.min()
    if band.max() != 0:
        band = band / band.max()
    return (band * 255).astype(np.uint8)


# Create a 2x2 image showing the four subbands
subbands = np.block([
    [normalize_band(LL), normalize_band(LH)],
    [normalize_band(HL), normalize_band(HH)]
])

# Save the subband visualization 
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
     "-pix_fmt", "gray", "-s", f"{subbands.shape[1]}x{subbands.shape[0]}",
     "-i", "pipe:0", "EX 9/dwt_subbands.png"],
    input=subbands.tobytes(),
    check=True
)



"""
All the results saved in the folder "EX 9" (no output for this part)


COMPARISON (terminal commands) between JPEG and JPEG2000 using FFmpeg:

Generate a grayscale JPEG with Q10:
ffmpeg -y -i input.jpeg -vf format=gray -q:v 10 "EX 9/jpeg.jpg"

We tried different layer_rates values to obtain a JPEG2000 file with a similar size to the JPEG file,
to compare the image quality at approximately the same compression size
(6 is the chosen value)
ffmpeg -y -i input.jpeg -vf format=gray -c:v jpeg2000 -layer_rates 6 "EX 9/jpeg2000.jp2"


# PSNR
Terminal: ffmpeg -i input.jpeg -i "EX 9/jpeg.jpg" -lavfi "[0:v]format=gray[a];[1:v]format=gray[b];[a][b]psnr" -f null -
Output: PSNR: 30.936900 

Terminal: ffmpeg -i input.jpeg -i "EX 9/jpeg2000.jp2" -lavfi "[0:v]format=gray[a];[1:v]format=gray[b];[a][b]psnr" -f null -
Output: PSNR: 31.172626

# SSIM 
Termimal: ffmpeg -i input.jpeg -i "EX 9/jpeg.jpg" -lavfi "[0:v]format=gray[a];[1:v]format=gray[b];[a][b]ssim" -f null -
Out: SSIM: 0.953062

Terminal: ffmpeg -i input.jpeg -i "EX 9/jpeg2000.jp2" -lavfi "[0:v]format=gray[a];[1:v]format=gray[b];[a][b]ssim" -f null -
Out: SSIM: 0.953917


Conclusion:
JPEG2000 slightly outperformed JPEG in both quality metrics,
suggesting better compression efficiency

Question: if JPEG2000 wins… why is the whole world still using JPEG?
JPEG remained the industry standard because it was already deeply integrated into devices,
software and digital workflows worldwide, making widespread adoption of JPEG2000 difficult
despite its technical improvements.


"""


