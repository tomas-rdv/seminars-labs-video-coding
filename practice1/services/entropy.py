
import heapq  # Added for ex 7 bonus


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
