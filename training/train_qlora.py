#!/usr/bin/env python3
"""Small, explicit QLoRA SFT runner. It never downloads data or starts by itself."""
import argparse
import os
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=os.getenv("MODEL_ID"))
    parser.add_argument("--data", default=os.getenv("DATA_PATH"))
    parser.add_argument("--output", default="./runs/susu-ai-sft-pilot")
    parser.add_argument("--max-length", type=int, default=2048)
    parser.add_argument("--max-steps", type=int, default=200)
    parser.add_argument("--epochs", type=float, default=1)
    args = parser.parse_args()

    if not args.model or not args.data:
        parser.error("Set MODEL_ID and DATA_PATH, or pass --model and --data.")
    data_path = Path(args.data)
    if not data_path.is_file():
        parser.error(f"Training data file not found: {data_path}")

    try:
        import torch
        from datasets import load_dataset
        from transformers import (
            AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
            DataCollatorForLanguageModeling, Trainer, TrainingArguments,
        )
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    except ImportError as exc:
        raise SystemExit(
            f"Missing training dependency: {exc}. Install training/requirements-qlora.txt "
            "after installing a CUDA-compatible PyTorch build."
        )

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU not detected. Refusing to start this QLoRA run.")
    if not torch.cuda.is_bf16_supported():
        compute_dtype = torch.float16
    else:
        compute_dtype = torch.bfloat16

    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=quant,
        device_map="auto",
        torch_dtype=compute_dtype,
        trust_remote_code=False,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model)
    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    dataset = load_dataset("json", data_files=str(data_path), split="train")
    if "text" not in dataset.column_names:
        raise SystemExit("JSONL dataset must contain a 'text' field.")
    dataset = dataset.filter(lambda row: isinstance(row["text"], str) and bool(row["text"].strip()))
    if len(dataset) < 2:
        raise SystemExit("At least two non-empty examples are required.")
    split = dataset.train_test_split(test_size=min(0.05, max(1 / len(dataset), 0.01)), seed=42)
    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=args.max_length)
    tokenized = split.map(tokenize, batched=True, remove_columns=split["train"].column_names)

    training_args = TrainingArguments(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=2e-4,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=8,
        gradient_checkpointing=True,
        optim="paged_adamw_8bit",
        logging_steps=10,
        save_steps=100,
        eval_strategy="steps",
        eval_steps=100,
        save_total_limit=2,
        bf16=(compute_dtype == torch.bfloat16),
        fp16=(compute_dtype == torch.float16),
        report_to="none",
        remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["test"],
        data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False),
    )
    trainer.train()
    trainer.save_model(args.output)
    tokenizer.save_pretrained(args.output)
    print(f"Adapter checkpoint saved to: {args.output}")
    print("This is an adapter checkpoint, not a complete standalone model or approved release.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
