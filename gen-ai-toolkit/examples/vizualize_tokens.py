#
# Visualize tokenization of a sentence using SentenceTransformer and Tiktoken.
#
import tiktoken
from sentence_transformers import SentenceTransformer

# Define a palette of background colors (RGB format)
COLORS_LIST = [
    '102;194;165',  # Teal
    '252;141;98',  # Orange
    '141;160;203',  # Blue
    '231;138;195',  # Pink
    '166;216;84',  # Green
    '255;217;47'  # Yellow
]


def print_colored_token(
        token_str,
        index,
):
    """Helper to print a token with a background color."""
    color_code = COLORS_LIST[index % len(COLORS_LIST)]
    # \x1b[0;30... sets text to black (30) and background to RGB (48;2;R;G;B)
    print(f'\x1b[0;30;48;2;{color_code}m{token_str}\x1b[0m', end='')


# --- Method 1: Using SentenceTransformer ---
def visualize_sentence_transformer(
        sentence,
        model_name='all-MiniLM-L6-v2',
):
    print(f"\n--- Visualization: SentenceTransformer ({model_name}) ---")

    # 1. Load the model
    model = SentenceTransformer(model_name)

    # 2. Access the underlying tokenizer directly
    tokenizer = model.tokenizer

    # 3. Get Token IDs
    # We use add_special_tokens=True to see the CLS and SEP tokens usually hidden
    token_ids = tokenizer.encode(sentence, add_special_tokens=True)

    # 4. Visualize
    for idx, t_id in enumerate(token_ids):
        # Decode individual ID back to string
        token_str = tokenizer.decode([t_id])
        print_colored_token(token_str, idx)
    print("\n")


# --- Method 2: Using Tiktoken (OpenAI) ---
def visualize_tiktoken(
        sentence,
        encoding_name='cl100k_base',
):
    print(f"\n--- Visualization: Tiktoken ({encoding_name}) ---")

    # 1. Load encoding
    encoder = tiktoken.get_encoding(encoding_name)

    # 2. Get Token IDs
    token_ids = encoder.encode(sentence)

    # 3. Visualize
    for idx, t_id in enumerate(token_ids):
        # Tiktoken requires decode_single_token_bytes handling
        token_bytes = encoder.decode_single_token_bytes(t_id)
        try:
            token_str = token_bytes.decode('utf-8')
        except UnicodeDecodeError:
            # Fallback for weird bytes
            token_str = str(token_bytes)

        print_colored_token(token_str, idx)
    print("\n")


if __name__ == "__main__":
    # text = "Show all wells with depth > 350 meters and are within 4 miles of an in service pipeline"
    text = "Showing all depots with part CP-DX80-k9= that are within 100 km of SAP customer"

    # Run SentenceTransformer version
    visualize_sentence_transformer(text, model_name='multi-qa-mpnet-base-cos-v1')

    # Run OpenAI/Tiktoken version
    visualize_tiktoken(text)
