import ollama, pandas as pd
import numpy as np
from transformers import AutoTokenizer
import logging
from icecream import ic
import os
from ragutility import load_tvshow_dataset, log_dataset_profile, sample_representative_rows, format_sample_rows, logger

csv_path= r"C:\Users\User\Downloads\metacritic_tv_shows.csv"

class InputProcessor:
    

