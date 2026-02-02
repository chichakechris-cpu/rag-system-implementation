# cProfile Implementation and Usage for `rag_system.py`

Perfect! Now I'll present how to implement `cProfile` for Feature 1 (time measurement) and how to read its output. This file contains the step-by-step explanation and the code shown earlier.

---

## What is cProfile?

`cProfile` is Python's built-in performance profiling tool. It tracks:
- How many times each function is called
- How long each function takes to execute
- Where your program spends most of its time

It's like having a detective that watches your code and reports which parts are slow.

---

## How to Read cProfile Output

When cProfile runs, it produces a table with these columns:

- `ncalls`: Number of times the function was called (e.g., `5` or `10/2` for recursions)
- `tottime`: Total time spent IN this function (excluding subfunctions) (e.g., `2.450` seconds)
- `percall` (tottime/ncalls): Time per call for `tottime`
- `cumtime`: Total time INCLUDING subfunctions it calls (e.g., `5.230` seconds)
- `percall` (cumtime/ncalls): Cumtime per call
- `filename:lineno(function)`: Where the function is defined

### Key Things to Understand

1. `tottime` vs `cumtime`:
   - `tottime` = time the function itself uses
   - `cumtime` = time the function uses + all functions it calls

2. What to look for:
   - Functions with **high cumtime** are bottlenecks
   - Functions with **many ncalls** might need optimization
   - Functions with **high tottime** are doing heavy work

3. Example interpretation:
```
ncalls  tottime  cumtime  filename:lineno(function)
1       0.050    10.230   rag_system.py:20(process_document)
100     8.500    8.500    {ollama.generate}
```
This means: `ollama.generate` was called 100 times and took 8.5 seconds total.

---

## Step-by-step Implementation (10 steps)

### Step 1: Import the cProfile module

Code:
```python
import cProfile
```

Beginner explanation:
- A module is a file containing reusable Python code written by others.
- `cProfile` is a standard Python module (comes with Python installation).
- It provides tools to measure how long each function in your program takes to run.
- This line makes the `cProfile` module available for use.
- This line does not return a value; it only prepares functionality.

### Step 2: Import the pstats module for formatting profiler results

Code:
```python
import pstats
```

Beginner explanation:
- `pstats` stands for "profile statistics".
- This module works together with `cProfile` to format and display profiling results.
- It allows you to sort, filter, and prettify the output from `cProfile`.
- This line does not return a value; it only imports the module.

### Step 3: Create a profiler object

Code:
```python
profiler = cProfile.Profile()
```

Beginner explanation:
- An object is a thing created from a class blueprint.
- `cProfile.Profile()` creates a profiler object.
- This object will track and record function execution times.
- `profiler` is a variable that stores this object so we can use it later.
- This line returns a profiler object.

### Step 4: Start profiling (begin recording)

Code:
```python
profiler.enable()
```

Beginner explanation:
- `.enable()` is a method that belongs to the profiler object.
- A method is a function that operates on an object.
- This method tells the profiler to start recording function calls and timing.
- From this point forward, every function call will be tracked.
- This line does not return a value; it changes the profiler's state.

### Step 5: Place your existing code here (the code you want to profile)

Code:
```python
# Your RAG system code runs here
```

Beginner explanation:
- This is a comment (starts with #), not executable code.
- It serves as a placeholder indicating where your existing code should be.
- All code between `profiler.enable()` and `profiler.disable()` will be profiled.
- The profiler will measure every function called in this section.

### Step 6: Stop profiling (stop recording)

Code:
```python
profiler.disable()
```

Beginner explanation:
- `.disable()` is a method of the profiler object.
- This tells the profiler to stop recording function calls.
- After this line, function calls are no longer tracked.
- This line does not return a value; it changes the profiler's state.

### Step 7: Create a Stats object from the profiler data

Code:
```python
stats = pstats.Stats(profiler)
```

Beginner explanation:
- `pstats.Stats()` is a function that creates a statistics object.
- It takes the profiler object as input to access recorded data.
- The `stats` object contains all the timing information collected.
- This object provides methods to format and display the results.
- This line returns a Stats object.

### Step 8: Sort results by cumulative time (slowest first)

Code:
```python
stats.sort_stats('cumulative')
```

Beginner explanation:
- `.sort_stats()` is a method of the Stats object.
- `'cumulative'` is a string parameter that specifies the sorting criterion.
- This sorts all profiled functions by cumulative time (highest to lowest).
- Cumulative time includes the time spent in subfunctions.
- This helps identify the biggest bottlenecks in your code.
- This line returns the stats object (modified).

### Step 9: Print the top 20 slowest functions

Code:
```python
stats.print_stats(20)
```

Beginner explanation:
- `.print_stats()` is a method that displays profiling results.
- `20` is a number parameter limiting output to the top 20 functions.
- This prints a formatted table to the console showing timing information.
- Each row shows: number of calls, time taken, and function name.
- This line does not return a value; it prints to the screen.

### Step 10: Save detailed profiling results to a file

Code:
```python
profiler.dump_stats('profile_results.prof')
```

Beginner explanation:
- `.dump_stats()` is a method that saves profiling data to a file.
- `'profile_results.prof'` is a string filename where data will be saved.
- The `.prof` extension is a convention for profiler output files.
- This file can be analyzed later using other tools or scripts.
- This line does not return a value; it writes data to disk.

---

## Complete Implementation Example (integration into `rag_system.py`)

Below is the placement example showing how to wrap your existing RAG system code with profiling calls. Insert your real code where indicated.

```python
import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os
import time
from concurrent.futures import ThreadPoolExecutor
import cProfile  # Step 1
import pstats   # Step 2

# existing helper definitions...

def timer_decorator(func):
    def wrapper(*args, **kwargs):
         start_time = time.perf_counter()
         result = func(*args,**kwargs)
         end_time = time.perf_counter()
         logging.info(f"Function '{func.__name__}' took {end_time - start_time:.4f} seconds to complete")
         return result
    return wrapper

# ... other functions like process_document() ...

# Step 3: Create profiler object
profiler = cProfile.Profile()

# Step 4: Start profiling
profiler.enable()

# ==========================================
# ALL YOUR EXISTING RAG SYSTEM CODE GOES HERE
# ==========================================

logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'        
)
logging.info("Starting RAG system with Ollama and Nomic Embed Text model")

# (rest of your code: load CSV, build documents, embed, retrieval...)

# ==========================================
# END OF RAG SYSTEM CODE
# ==========================================

# Step 6: Stop profiling
profiler.disable()

# Step 7: Create Stats object
stats = pstats.Stats(profiler)

# Step 8: Sort by cumulative time
stats.sort_stats('cumulative')

# Step 9: Print top 20 results
print("\n" + "="*60)
print("PROFILING RESULTS - Top 20 Slowest Functions")
print("="*60)
stats.print_stats(20)

# Step 10: Save to file
profiler.dump_stats('profile_results.prof')
print("\nFull profiling data saved to 'profile_results.prof'")
```

---

## How to Read Your Results (example)

When you run the code, you'll see output like this:

```
============================================================
PROFILING RESULTS - Top 20 Slowest Functions
============================================================
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.002    0.002   45.230   45.230 rag_system.py:1(<module>)
      100   35.450    0.355   35.450    0.355 {ollama.generate}
        1    5.230    5.230    5.230    5.230 {ollama.embed}
     5000    2.100    0.000    2.100    0.000 {tokenizer.encode}
        1    0.850    0.850    0.850    0.850 {pandas.read_csv}
```

**What this tells you:**
- Your total program took ~45 seconds (`cumtime` of `<module>`)
- `ollama.generate` was called 100 times and took 35 seconds total (BOTTLENECK!)
- `ollama.embed` took 5 seconds (second bottleneck)
- Tokenizer was called 5000 times but only took 2 seconds total
- Loading the CSV took less than 1 second

### Action Items After Reading Results:

1. Identify bottlenecks: Functions with highest `cumtime`
2. Prioritize optimization: Focus on functions that take the most time
3. Check call counts: If `ncalls` is very high, consider caching or batching

---

File created: `cprofile_instructions.md` (this document)
