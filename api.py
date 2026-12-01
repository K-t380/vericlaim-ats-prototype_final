"""Optional loopback-only research API for a trusted ATS integration."""
import os
import hmac
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from core import DEMO, MAX_TEXT, process_excerpt

app = FastAPI(title='VeriClaim AI – Qualification Preparation API', version='1.0')

class PreparationRequest(BaseModel):
    reference: str = Field(min_length=1, max_length=40)
    language: Literal['English','Deutsch','Français']
    permission: bool
    excerpt_reviewed: bool = False
    qualification_excerpt: str = Field(default='', max_length=MAX_TEXT)

@app.get('/health')
def health():
    return {'service':'qualification preparation','mode':'demo' if DEMO else 'local'}

@app.post('/prepare')
def prepare(request: PreparationRequest, x_api_key: str = Header(default='')):
    expected = os.getenv('VERICLAIM_API_KEY','')
    if not expected or not hmac.compare_digest(expected, x_api_key):
        raise HTTPException(status_code=401, detail='A configured research API key is required.')
    if DEMO:
        raise HTTPException(status_code=403, detail='API processing is disabled in public demonstration mode.')
    if not request.permission:
        return {'status':'Manual Processing','records':[]}
    if not request.excerpt_reviewed:
        raise HTTPException(status_code=400, detail='The qualification-only excerpt must be reviewed first.')
    try:
        return process_excerpt(request.qualification_excerpt, request.language, request.permission, request.reference)
    except Exception:
        raise HTTPException(status_code=422, detail='Processing unavailable; manual review required.') from None
