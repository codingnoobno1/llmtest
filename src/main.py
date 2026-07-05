import argparse
from model import DistilBertRunner

def main():
    parser = argparse.ArgumentParser(description="Run DistilBERT with a prompt.")
    parser.add_argument(
        "--prompt", 
        type=str, 
        default="I really enjoy using this machine learning model!", 
        help="The prompt text to feed to the model."
    )
    parser.add_argument(
        "--task",
        type=str,
        choices=["sentiment-analysis", "fill-mask"],
        default="sentiment-analysis",
        help="The task to perform (e.g., sentiment-analysis, fill-mask)."
    )
    
    args = parser.parse_args()

    # Adjust the default prompt if the user chose fill-mask but didn't provide a custom prompt
    prompt = args.prompt
    if args.task == "fill-mask" and prompt == "I really enjoy using this machine learning model!":
        prompt = "I really enjoy using this [MASK] learning model!"

    print(f"--- DistilBERT Runner ---")
    print(f"Task: {args.task}")
    print(f"Prompt: '{prompt}'\n")

    # Initialize the runner
    runner = DistilBertRunner(task=args.task)
    
    try:
        # Get the results from the model
        results = runner.run_prompt(prompt)
        print("Results:")
        
        # Format and display the output
        if isinstance(results, list):
            for res in results:
                print(f"- {res}")
        else:
            print(results)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
