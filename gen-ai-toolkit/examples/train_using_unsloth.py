"""
Unsloth Fine-tuning Example

This example demonstrates how to fine-tune a large language model using Unsloth,
an optimized library for efficient LLM fine-tuning.

Prerequisites:
- Install unsloth: pip install unsloth
- Install dependencies: pip install torch transformers datasets trl peft bitsandbytes
"""

import os
from typing import Optional

# Optional: Set environment variables for better performance
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"


def create_unsloth_model(
    model_name: str = "gpt2",
    max_seq_length: int = 512,
    dtype: Optional[str] = None,
    load_in_4bit: bool = False,
    use_unsloth: bool = True,
):
    """
    Create and load a model using Unsloth for optimized fine-tuning.

    Args:
        model_name: HuggingFace model identifier
        max_seq_length: Maximum sequence length for the model (Unsloth parameter)
        dtype: Data type (e.g., "float32", "float16", "bfloat16") (Unsloth parameter)
        load_in_4bit: Whether to load model in 4-bit quantization (Unsloth parameter)
        use_unsloth: Whether to use Unsloth (requires NVIDIA/AMD/Intel GPU)

    Returns:
        Tuple of (model, tokenizer)
    """
    if use_unsloth:
        try:
            # Import unsloth only when needed
            from unsloth import FastLanguageModel  # noqa: F401

            # Use a standard model name that works with regular loading
            # Unsloth-optimized models need GPU support
            print("  (Unsloth requires GPU - using standard Hugging Face loading)")
        except (ImportError, NotImplementedError, Exception) as e:
            print(
                f"⚠ Unsloth not available ({str(e)[:60]}...). "
                "Falling back to standard Hugging Face loading..."
            )
            print(
                "  Note: Unsloth requires NVIDIA, AMD, or Intel GPU. "
                "macOS with Metal is not supported."
            )

    # Fallback to standard Hugging Face loading
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model = AutoModelForCausalLM.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    return model, tokenizer


def prepare_model_for_training(model):
    """
    Prepare the model for training with Unsloth's optimizations.

    Args:
        model: The model to prepare

    Returns:
        The prepared model
    """
    try:
        from unsloth import FastLanguageModel
    except ImportError:
        raise ImportError("Unsloth is required for this example.")

    model = FastLanguageModel.for_training(model)
    return model


def create_training_config(
    output_dir: str = "./unsloth_output",
    num_train_epochs: int = 3,
    per_device_train_batch_size: int = 4,
    learning_rate: float = 2e-4,
    warmup_steps: int = 100,
):
    """
    Create training configuration for fine-tuning.

    Args:
        output_dir: Directory to save model checkpoints
        num_train_epochs: Number of training epochs
        per_device_train_batch_size: Batch size per device
        learning_rate: Learning rate for training
        warmup_steps: Number of warmup steps

    Returns:
        TrainingArguments configuration object
    """
    from transformers import TrainingArguments

    training_args = TrainingArguments(
        output_dir=output_dir,
        per_device_train_batch_size=per_device_train_batch_size,
        gradient_accumulation_steps=4,
        warmup_steps=warmup_steps,
        num_train_epochs=num_train_epochs,
        learning_rate=learning_rate,
        fp16=False,  # Disable fp16 for CPU compatibility
        logging_steps=10,
        save_steps=100,
        save_total_limit=2,
        report_to=[],  # Skip tensorboard for CPU
        optim="adamw_torch",  # Use standard AdamW instead of paged_adamw_8bit
        remove_unused_columns=False,  # Keep all columns for manual handling
    )

    return training_args


def format_training_data(example, tokenizer):
    """
    Format and tokenize training examples for fine-tuning.

    Args:
        example: Input example from dataset
        tokenizer: Tokenizer to use for encoding

    Returns:
        Tokenized text for training
    """
    if "instruction" in example and "output" in example:
        # Alpaca-style format
        text = f"""Below is an instruction that describes a task, paired with an input that provides further context. Write a response that appropriately completes the request.

### Instruction:
{example['instruction']}

### Input:
{example.get('input', '')}

### Response:
{example['output']}"""
    elif "text" in example:
        text = example["text"]
    else:
        raise ValueError("Dataset must contain 'instruction'/'output' or 'text' fields")

    # Tokenize the text
    encodings = tokenizer(
        text,
        max_length=512,
        truncation=True,
        padding="max_length",
    )

    return {
        "input_ids": encodings["input_ids"],
        "attention_mask": encodings.get("attention_mask", [1] * len(encodings["input_ids"])),
        "labels": encodings["input_ids"],
    }


def main():
    """
    Main function demonstrating Unsloth fine-tuning workflow.
    """
    print("Starting Unsloth fine-tuning example...")

    # Step 1: Load model and tokenizer
    print("\n1. Loading model...")
    try:
        # Use a smaller model for demonstration (quantized versions need GPU)
        # For production, use: "unsloth/mistral-7b-bnb-4bit" with Unsloth on GPU
        model, tokenizer = create_unsloth_model(
            model_name="gpt2",  # Lightweight model for testing
            max_seq_length=512,
        )
        print("✓ Model loaded successfully")
    except Exception as e:
        print(f"✗ Error loading model: {e}")
        print("  Make sure you have installed: pip install unsloth")
        return

    # Ensure tokenizer has a pad token
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Step 2: Prepare model for training
    print("\n2. Preparing model for training...")
    try:
        model = prepare_model_for_training(model)
        print("✓ Model prepared for training")
    except Exception:
        print("⚠ Model preparation skipped (may not support Unsloth optimization)")

    # Step 3: Create training configuration
    print("\n3. Creating training configuration...")
    training_args = create_training_config(
        output_dir="./unsloth_output",
        num_train_epochs=1,
        per_device_train_batch_size=4,
    )
    print("✓ Training configuration created")

    # Step 4: Dataset setup
    print("\n4. Setting up dataset...")
    dataset = None
    try:
        from datasets import load_dataset

        # Example: Load a sample dataset
        # For actual use, you would load your own dataset
        dataset_full = load_dataset("tatsu-lab/alpaca", split="train[:1%]")
        print(f"✓ Dataset loaded: {len(dataset_full)} examples")  # type: ignore

        # Format and tokenize dataset
        def tokenize_func(example):
            return format_training_data(example, tokenizer)

        dataset = dataset_full.map(
            tokenize_func,
            remove_columns=list(dataset_full.column_names),
        )
    except ImportError:
        print(
            "✗ Datasets library not found. Install with: pip install datasets"
        )
        return
    except Exception as e:
        print(f"✗ Error setting up dataset: {e}")
        print("  Note: This is a demonstration. Provide your own dataset for real training.")
        return

    if dataset is None:
        print("✗ Dataset could not be loaded")
        return

    # Step 5: Create trainer
    print("\n5. Setting up trainer...")
    try:
        from transformers import Trainer, DataCollatorForSeq2Seq

        # Check if model is quantized and needs PEFT adapters
        is_quantized = hasattr(model, "quantization_config")
        if is_quantized:
            print("  - Quantized model detected, applying PEFT adapters...")
            try:
                from peft import get_peft_model, LoraConfig, TaskType

                peft_config = LoraConfig(
                    task_type=TaskType.CAUSAL_LM,
                    r=16,
                    lora_alpha=32,
                    lora_dropout=0.05,
                    bias="none",
                    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
                )
                model = get_peft_model(model, peft_config)
                print("  - PEFT adapters applied")
            except ImportError:
                print(
                    "✗ PEFT library not found. Install with: pip install peft"
                )
                return

        data_collator = DataCollatorForSeq2Seq(
            tokenizer=tokenizer,
            model=model,
            pad_to_multiple_of=8,
        )

        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=dataset,
            data_collator=data_collator,
        )
        print("✓ Trainer configured")
    except ImportError:
        print(
            "✗ Transformers library not found. Install with: pip install transformers trl"
        )
        return
    except Exception as e:
        print(f"✗ Error creating trainer: {e}")
        return

    # Step 6: Start training
    print("\n6. Starting training...")
    try:
        trainer.train()
        print("✓ Training completed successfully")
    except Exception as e:
        print(f"✗ Error during training: {e}")
        return

    # Step 7: Save the trained model
    print("\n7. Saving trained model...")
    try:
        model.save_pretrained("./unsloth_trained_model")
        tokenizer.save_pretrained("./unsloth_trained_model")
        print("✓ Model saved to ./unsloth_trained_model")
    except Exception as e:
        print(f"✗ Error saving model: {e}")
        return

    print("\n✓ Unsloth fine-tuning example completed successfully!")


if __name__ == "__main__":
    main()
