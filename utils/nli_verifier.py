"""
nli_verifier.py — Local DeBERTa NLI inference. Zero API calls.
Model: cross-encoder/nli-deberta-v3-base (~180MB, downloaded on first use).
"""

import torch
import numpy as np
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from config.settings import NLI_MODEL
from utils.logging_utils import get_logger

logger = get_logger("nli_verifier")

_tokenizer = None
_model = None
_device = None

def _load():
    global _tokenizer, _model, _device
    if _model is None:
        logger.info(f"Loading local NLI model: '{NLI_MODEL}'...")
        _tokenizer = AutoTokenizer.from_pretrained(NLI_MODEL)
        _model = AutoModelForSequenceClassification.from_pretrained(NLI_MODEL)
        _device = "cuda" if torch.cuda.is_available() else "cpu"
        _model.to(_device)
        _model.eval()
        logger.info(f"Successfully loaded NLI model on device: {_device}")

def score_entailment(premise: str, hypothesis: str) -> dict:
    """Returns {'entailment': float, 'neutral': float, 'contradiction': float}."""
    _load()
    inputs = _tokenizer(premise, hypothesis, return_tensors="pt",
                        truncation=True, max_length=512)
    
    # Move inputs to device
    inputs = {k: v.to(_device) for k, v in inputs.items()}
    
    with torch.no_grad():
        logits = _model(**inputs).logits
        
    probs = torch.softmax(logits, dim=-1).squeeze().tolist()
    
    # cross-encoder/nli-deberta-v3-base label order:
    # contradiction=0, neutral=1, entailment=2
    if isinstance(probs, float):
        probs = [probs]
        
    while len(probs) < 3:
        probs.append(0.0)
        
    return {
        "contradiction": float(probs[0]),
        "neutral": float(probs[1]),
        "entailment": float(probs[2])
    }
