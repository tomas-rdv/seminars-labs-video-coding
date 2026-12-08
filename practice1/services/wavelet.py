
import pywt  # Added for ex 9


# EXERCISE 9: DWT CODEC:

# Reference: https://pywavelets.readthedocs.io/en/stable/ref/2d-dwt-and-idwt.html
class DWTCodec:

    def encode(self, image):
        LL, (LH, HL, HH) = pywt.dwt2(image, "haar") # Apply a single-level DWT using the Haar wavelet
        return LL, LH, HL, HH

    def decode(self, LL, LH, HL, HH):
        reconstructed = pywt.idwt2((LL, (LH, HL, HH)), "haar")
        return reconstructed
