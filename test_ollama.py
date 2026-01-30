import ollama

response = ollama.generate(model="myollama",prompt="how are you")['response']  

print(response)