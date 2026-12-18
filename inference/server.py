import os,hmac,threading
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,Header,HTTPException
from pydantic import BaseModel,Field
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
MODEL_DIR=os.getenv('MODEL_DIR',str(Path(__file__).resolve().parent.parent))
API_KEY=os.getenv('INFERENCE_API_KEY','')
lock=threading.Lock()
model=None
tokenizer=None
@asynccontextmanager
async def lifespan(app):
    global model,tokenizer
    if not API_KEY: raise RuntimeError('INFERENCE_API_KEY required')
    tokenizer=AutoTokenizer.from_pretrained(MODEL_DIR,local_files_only=True)
    dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    model=AutoModelForCausalLM.from_pretrained(MODEL_DIR,torch_dtype=dtype,device_map='auto',local_files_only=True)
    model.eval()
    yield
app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
class Message(BaseModel):
    role:str
    content:str=Field(min_length=1,max_length=4000)
class ChatRequest(BaseModel):
    messages:list[Message]=Field(min_length=1,max_length=7)
    max_tokens:int=Field(default=256,ge=1,le=512)
@app.get('/health')
def health(): return {'ready':model is not None}
@app.post('/v1/chat/completions')
def complete(body:ChatRequest,authorization:str=Header(default='')):
    if not API_KEY or not hmac.compare_digest(authorization,'Bearer '+API_KEY): raise HTTPException(status_code=401,detail='Unauthorized')
    if any(m.role not in ('user','assistant') for m in body.messages) or body.messages[-1].role!='user': raise HTTPException(status_code=400,detail='Invalid roles')
    messages=[m.model_dump() for m in body.messages]
    with lock:
        inputs=tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_tensors='pt').to(model.device)
        if inputs.shape[-1]>2048: raise HTTPException(status_code=400,detail='Conversation too long; use /reset')
        with torch.inference_mode():
            out=model.generate(inputs,max_new_tokens=body.max_tokens,do_sample=True,temperature=0.7,top_p=0.9,pad_token_id=tokenizer.eos_token_id)
        content=tokenizer.decode(out[0][inputs.shape[-1]:],skip_special_tokens=True).strip()
    return {'choices':[{'message':{'role':'assistant','content':content}}]}
