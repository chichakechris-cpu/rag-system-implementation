import os
import pandas as pd
import logging 
import ollama 
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
logging.info('Program started')
tvshows = r"C:\Users\User\projects\rag retrieval projects\tvshows.csv"

class inputprocessor :
    def __init__(self, csv_path):
        self.csv_path = tvshows
        self.metrics = {}
        logger.info(f"InputProcessor initialized with CSV path: {csv_path}")
        
    def load_dataset(self):
        if not os.path.isfile(self.csv_path):
            raise FileNotFoundError(f"TV shows file not found: {self.csv_path}")
	   





