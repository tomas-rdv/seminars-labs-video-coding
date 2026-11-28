import numpy as np
import subprocess # Added for ex 4

################################
# EXERCISE 2: RGB ↔ YUV
################################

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

    # Exercise 4 resize automation using FFmpeg
    @staticmethod
    def resize(input_image, output_image, factor):

        # Resize the image using FFmpeg (same as in the terminal: e.g. ffmpeg -y -i input.jpeg -vf "scale=iw/2:ih/2" half.png)
        subprocess.run(["ffmpeg", "-y", "-i", input_image, "-vf", f"scale=iw/{factor}:ih/{factor}", output_image], check=True)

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

# File sizes obtained from Finder and FFmpeg:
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