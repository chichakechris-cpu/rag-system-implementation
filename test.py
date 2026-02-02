import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os
import time
from concurrent.futures import ThreadPoolExecutor,as_completed
import cProfile
import pstats

def run(n)->int:
    doc.append(n)
    return n * n

doc = []
for i in range(10):
    run(i)