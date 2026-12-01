"""Dry-run local MLX training plan; deliberately cannot execute training."""
from dataclasses import dataclass
from pathlib import Path
import re

@dataclass(frozen=True)
class TrainingPlan:
    model: str
    dataset: str
    output: str
    iterations: int
    batch_size: int
    learning_rate: float

def plan_mlx(model,dataset,output,*,iterations=100,batch_size=1,learning_rate=0.0001):
    if not isinstance(model,str) or not model.strip(): raise ValueError('model required')
    model_path=Path(model)
    if not model_path.is_absolute() or not model_path.is_dir():
        raise ValueError('existing absolute local model directory required')
    data=Path(dataset).resolve()
    target=Path(output).resolve()
    if not data.is_dir() or not (data/'train.jsonl').is_file() or not (data/'valid.jsonl').is_file():
        raise ValueError('local training and validation files required')
    if target.exists() or target==data or data in target.parents or target in data.parents:
        raise ValueError('output must be new and separate')
    if type(iterations) is not int or not 1<=iterations<=10000: raise ValueError('invalid iterations')
    if type(batch_size) is not int or not 1<=batch_size<=32: raise ValueError('invalid batch size')
    if type(learning_rate) not in (int,float) or not 0<learning_rate<=0.01: raise ValueError('invalid learning rate')
    return TrainingPlan(str(model_path.resolve()),str(data),str(target),iterations,batch_size,learning_rate)
