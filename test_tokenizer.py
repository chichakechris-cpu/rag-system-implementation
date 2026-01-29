from transformers import AutoTokenizer

def test_tokenizer():
    # The model you used in your RAG system
    model_name = "nomic-ai/nomic-embed-text-v1.5"
    
    print(f"Attempting to load tokenizer: {model_name}...")
    
    try:
        # Load the tokenizer (requires internet if not cached)
        tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        
        # Sample text to test
        sample_text = "A show about nature and the ocean"
        
        # Encode the text into IDs
        token_ids = tokenizer.encode(sample_text)
        
        # Convert IDs back to human-readable tokens
        token_strings = tokenizer.convert_ids_to_tokens(token_ids)
        
        print("\n✅ Tokenizer loaded successfully!")
        print("-" * 30)
        print(f"Input Text:    {sample_text}")
        print(f"Token IDs:     {token_ids}")
        print(f"Token Strings: {token_strings}")
        print(f"Total Count:   {len(token_ids)} tokens")
        print("-" * 30)
        
    except Exception as e:
        print("\n❌ Failed to load tokenizer.")
        print(f"Error Type: {type(e).__name__}")
        print(f"Details: {e}")
        print("\nCheck if you are connected to the internet and if Hugging Face is accessible.")

if __name__ == "__main__":
    test_tokenizer()