import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os

logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'        
)
logging.info("Starting RAG system with Ollama and Nomic Embed Text model")

csv_path= r"C:\Users\User\Downloads\metacritic_tv_shows.csv"

if not os.path.exists(csv_path):
    logging.error(f"CSV file not found at path: {csv_path}")
    exit(1)
else:
    logging.info(f"Loading CSV file from path: {csv_path}") 

df = pd.read_csv(csv_path,low_memory= False)
df = df.fillna("N/A")
ic(df.shape)
df.info()

selected_columns=['title', 'description']
df['document']= df[selected_columns].apply( lambda row: f"Title: {row['title']}, Description: {row['description']}", axis=1)

documents= df['document'].tolist()

batch_embeddings = ollama.embed(model="nomic-embed-text", input=documents)['embeddings']

embeddings = batch_embeddings
query = "A show about nature and the ocean"

query_embedding = ollama.embed(model = "nomic-embed-text", input= query)['embeddings'][0]

similarities = np.array([np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)) for emb in embeddings])
top_k = 2
top_indices = np.argsort(similarities)[-top_k:][::-1]
print("\n=== Top Retrieved Documents ===")
for i, idx in enumerate(top_indices):
      print(f"Document {i+1} (Similarity: {similarities[idx]:.4f}):\n{documents[idx]}\n")