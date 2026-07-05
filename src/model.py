import os
os.environ["HF_HOME"] = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models", ".hf_cache")
os.environ["TRANSFORMERS_CACHE"] = os.environ["HF_HOME"]
os.environ["HF_DATASETS_CACHE"] = os.environ["HF_HOME"]

from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer, AutoModelForSequenceClassification, AutoModelForMaskedLM

MODEL_MAP = {
    "sentiment-analysis":       ("distilbert-base-uncased-finetuned-sst-2-english", AutoModelForSequenceClassification),
    "fill-mask":                ("distilbert-base-uncased",                          AutoModelForMaskedLM),
    "code-generation":          ("bigcode/tiny_starcoder_py",                        AutoModelForCausalLM),
    "code-generation-codegen":  ("Salesforce/codegen-350M-mono",                     AutoModelForCausalLM),
    "code-generation-qwen":     ("Qwen/Qwen2.5-Coder-0.5B",                          AutoModelForCausalLM),
    "code-generation-phi":      ("microsoft/phi-1_5",                                AutoModelForCausalLM),
    "code-generation-deepseek": ("deepseek-ai/deepseek-coder-1.3b-base",             AutoModelForCausalLM),
    "code-generation-starcoder2":("bigcode/starcoder2-3b",                           AutoModelForCausalLM),
}

CODE_TASKS = set(k for k in MODEL_MAP if k.startswith("code-"))

class DistilBertRunner:
    def __init__(self, task="sentiment-analysis"):
        self.task = task
        base_dir = os.path.dirname(os.path.dirname(__file__))
        self.local_model_dir = os.path.join(base_dir, "models", task)

        if task not in MODEL_MAP:
            raise ValueError(f"Unknown task: {task}")

        model_name, model_class = MODEL_MAP[task]

        # Download directly into models/<task>/ — no global HF cache
        if not os.path.exists(self.local_model_dir):
            print(f"Downloading '{model_name}' -> {self.local_model_dir}")
            os.makedirs(self.local_model_dir, exist_ok=True)
            try:
                tokenizer = AutoTokenizer.from_pretrained(
                    model_name,
                    cache_dir=self.local_model_dir,
                    local_files_only=False,
                    trust_remote_code=True,
                )
                model = model_class.from_pretrained(
                    model_name,
                    cache_dir=self.local_model_dir,
                    local_files_only=False,
                    trust_remote_code=True,
                )
                tokenizer.save_pretrained(self.local_model_dir)
                model.save_pretrained(self.local_model_dir)
                print("Download complete.")
            except Exception as e:
                import shutil
                shutil.rmtree(self.local_model_dir, ignore_errors=True)
                raise e

        print(f"Loading '{task}' from {self.local_model_dir}...")
        pipe_task = "text-generation" if task in CODE_TASKS else task
        self.pipe = pipeline(
            pipe_task,
            model=self.local_model_dir,
            tokenizer=self.local_model_dir,
            trust_remote_code=True,
        )
        print(f"Model '{task}' loaded.\n")

    def run_prompt(self, prompt: str):
        if self.task == "fill-mask" and "[MASK]" not in prompt:
            raise ValueError("Prompt must contain '[MASK]' for fill-mask task.")

        if self.task in CODE_TASKS:
            results = self.pipe(
                prompt,
                max_new_tokens=150,
                num_return_sequences=1,
                temperature=0.2,
                do_sample=True,
                repetition_penalty=1.3,
                pad_token_id=self.pipe.tokenizer.eos_token_id,
            )
            full = results[0]['generated_text']
            generated = full[len(prompt):].strip()
            return generated if generated else ""

        return self.pipe(prompt)
