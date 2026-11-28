import numpy as np

class ColorTranslator:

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
