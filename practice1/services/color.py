
import numpy as np
import subprocess  # Added for ex 4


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
