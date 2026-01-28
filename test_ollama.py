import ollama

response = ollama.embed(model="nomic-embed-text" ,input="hello world")   

print(response.embedding.shape)