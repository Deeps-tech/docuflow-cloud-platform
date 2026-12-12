import os, re, uuid, io
from datetime import datetime, timedelta, timezone
from typing import Optional

import fitz
import pytesseract
from PIL import Image
from pdf2image import convert_from_bytes
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from supabase import create_client

DATABASE_URL=os.environ['DATABASE_URL'].replace('postgres://','postgresql://',1)
if DATABASE_URL.startswith('postgresql://') and '+psycopg' not in DATABASE_URL:
    DATABASE_URL=DATABASE_URL.replace('postgresql://','postgresql+psycopg://',1)
engine=create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={'sslmode':'require'})
Session=sessionmaker(bind=engine)
supabase=create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_SERVICE_ROLE_KEY'])
BUCKET=os.getenv('SUPABASE_BUCKET','documents')
JWT_SECRET=os.environ['JWT_SECRET']; MAX_MB=int(os.getenv('MAX_UPLOAD_MB','15'))
ALGO='HS256'; pwd=CryptContext(schemes=['bcrypt'], deprecated='auto')

with engine.begin() as c:
    c.execute(text("CREATE TABLE IF NOT EXISTS users (id UUID PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now())"))
    c.execute(text("CREATE TABLE IF NOT EXISTS documents (id UUID PRIMARY KEY, user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, filename TEXT NOT NULL, storage_path TEXT NOT NULL, content_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'QUEUED', document_type TEXT, extracted_text TEXT, fields JSONB DEFAULT '{}'::jsonb, error TEXT, created_at TIMESTAMPTZ DEFAULT now(), updated_at TIMESTAMPTZ DEFAULT now())"))

app=FastAPI(title='DocuFlow API', version='1.0.0', description='Cloud-native OCR and intelligent document processing')
origins=[x.strip() for x in os.getenv('CORS_ORIGINS','*').split(',') if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=['*'], allow_headers=['*'])

class Credentials(BaseModel):
    email: EmailStr
    password: str

def token_for(uid):
    return jwt.encode({'sub':str(uid),'exp':datetime.now(timezone.utc)+timedelta(days=7)},JWT_SECRET,algorithm=ALGO)
from fastapi import Header
def get_user(authorization: str=Header(default='')):
    if not authorization.startswith('Bearer '): raise HTTPException(401,'Sign in required')
    try: return str(jwt.decode(authorization[7:],JWT_SECRET,algorithms=[ALGO])['sub'])
    except (JWTError,KeyError): raise HTTPException(401,'Invalid or expired session')

@app.get('/health')
def health(): return {'status':'ok','service':'docuflow-api'}
@app.get('/')
def home(): return {'name':'DocuFlow API','docs':'/docs','health':'/health'}

@app.post('/api/v1/auth/register')
def register(data: Credentials):
    if len(data.password)<8: raise HTTPException(400,'Password must contain at least 8 characters')
    uid=str(uuid.uuid4())
    try:
        with engine.begin() as c: c.execute(text('INSERT INTO users(id,email,password_hash) VALUES(:id,:email,:pw)'),{'id':uid,'email':data.email.lower(),'pw':pwd.hash(data.password)})
    except Exception: raise HTTPException(409,'An account with this email already exists')
    return {'message':'Account created'}

@app.post('/api/v1/auth/login')
def login(data: Credentials):
    with engine.begin() as c: row=c.execute(text('SELECT id,password_hash FROM users WHERE email=:email'),{'email':data.email.lower()}).mappings().first()
    if not row or not pwd.verify(data.password,row['password_hash']): raise HTTPException(401,'Incorrect email or password')
    return {'access_token':token_for(row['id']),'token_type':'bearer'}

def extract_document(data: bytes, content_type: str):
    if content_type=='application/pdf':
        doc=fitz.open(stream=data,filetype='pdf'); txt='\n'.join(p.get_text() for p in doc)
        if len(txt.strip())<20:
            pages=convert_from_bytes(data, dpi=180, first_page=1, last_page=min(10,doc.page_count))
            txt='\n'.join(pytesseract.image_to_string(p) for p in pages)
    else: txt=pytesseract.image_to_string(Image.open(io.BytesIO(data)))
    low=txt.lower()
    dtype='invoice' if 'invoice' in low else 'receipt' if 'receipt' in low else 'purchase_order' if 'purchase order' in low else 'unknown'
    def match(pattern):
        m=re.search(pattern,txt,re.I); return m.group(1).strip() if m else None
    fields={'reference_number':match(r'(?:invoice|receipt|order)\s*(?:no|number|#)\s*[:#-]?\s*([A-Z0-9/-]+)'),
            'date':match(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'),
            'total':match(r'(?:grand\s+total|total\s+due|total)\s*[:$₹ ]+([0-9,]+\.?[0-9]{0,2})'),
            'currency':'INR' if '₹' in txt or 'INR' in txt else 'USD' if '$' in txt else None}
    return txt,dtype,fields

def process_doc(doc_id: str):
    with Session() as db:
        row=db.execute(text('SELECT * FROM documents WHERE id=:id'),{'id':doc_id}).mappings().first()
        if not row: return
        db.execute(text("UPDATE documents SET status='PROCESSING', updated_at=now() WHERE id=:id"),{'id':doc_id}); db.commit()
    try:
        data=supabase.storage.from_(BUCKET).download(row['storage_path'])
        txt,dtype,fields=extract_document(data,row['content_type'])
        with Session() as db:
            db.execute(text("UPDATE documents SET status='COMPLETED', document_type=:t, extracted_text=:x, fields=CAST(:f AS jsonb), updated_at=now() WHERE id=:id"),{'t':dtype,'x':txt,'f':__import__('json').dumps(fields),'id':doc_id}); db.commit()
    except Exception as e:
        with Session() as db:
            db.execute(text("UPDATE documents SET status='FAILED', error=:e, updated_at=now() WHERE id=:id"),{'e':str(e)[:500],'id':doc_id}); db.commit()

@app.post('/api/v1/documents/upload')
async def upload(background: BackgroundTasks, file: UploadFile=File(...), uid: str=Depends(get_user)):
    allowed={'application/pdf','image/png','image/jpeg'}
    if file.content_type not in allowed: raise HTTPException(400,'Only PDF, PNG and JPEG files are supported')
    data=await file.read()
    if not data: raise HTTPException(400,'File is empty')
    if len(data)>MAX_MB*1024*1024: raise HTTPException(413,f'Maximum upload size is {MAX_MB} MB')
    if file.content_type=='application/pdf' and not data.startswith(b'%PDF'): raise HTTPException(400,'Invalid PDF file')
    if file.content_type=='image/png' and not data.startswith(b'\x89PNG'): raise HTTPException(400,'Invalid PNG file')
    if file.content_type=='image/jpeg' and not data.startswith(b'\xff\xd8\xff'): raise HTTPException(400,'Invalid JPEG file')
    did=str(uuid.uuid4()); path=f'{uid}/{did}_{file.filename.replace("/","_").replace(chr(92),"_")}'
    try: supabase.storage.from_(BUCKET).upload(path,data,{'content-type':file.content_type,'upsert':'false'})
    except Exception as e: raise HTTPException(502,'Cloud storage upload failed: '+str(e)[:180])
    with engine.begin() as c: c.execute(text("INSERT INTO documents(id,user_id,filename,storage_path,content_type,status) VALUES(:id,:uid,:fn,:p,:ct,'QUEUED')"),{'id':did,'uid':uid,'fn':file.filename,'p':path,'ct':file.content_type})
    background.add_task(process_doc,did)
    return {'id':did,'status':'QUEUED','message':'Upload accepted; processing started'}

@app.get('/api/v1/documents')
def list_docs(uid: str=Depends(get_user)):
    with engine.begin() as c: rows=c.execute(text('SELECT id,filename,content_type,status,document_type,fields,error,created_at,updated_at FROM documents WHERE user_id=:uid ORDER BY created_at DESC'),{'uid':uid}).mappings().all()
    return [dict(r) for r in rows]
@app.get('/api/v1/documents/{did}')
def get_doc(did: str, uid: str=Depends(get_user)):
    with engine.begin() as c: r=c.execute(text('SELECT id,filename,content_type,status,document_type,extracted_text,fields,error,created_at,updated_at FROM documents WHERE id=:id AND user_id=:uid'),{'id':did,'uid':uid}).mappings().first()
    if not r: raise HTTPException(404,'Document not found')
    return dict(r)
@app.post('/api/v1/documents/{did}/reprocess')
def retry(did: str, background: BackgroundTasks, uid: str=Depends(get_user)):
    with engine.begin() as c:
        r=c.execute(text('SELECT id FROM documents WHERE id=:id AND user_id=:uid'),{'id':did,'uid':uid}).first()
        if not r: raise HTTPException(404,'Document not found')
        c.execute(text("UPDATE documents SET status='QUEUED',error=NULL WHERE id=:id"),{'id':did})
    background.add_task(process_doc,did); return {'status':'QUEUED'}
@app.delete('/api/v1/documents/{did}')
def delete_doc(did: str, uid: str=Depends(get_user)):
    with engine.begin() as c: r=c.execute(text('SELECT storage_path FROM documents WHERE id=:id AND user_id=:uid'),{'id':did,'uid':uid}).first()
    if not r: raise HTTPException(404,'Document not found')
    try: supabase.storage.from_(BUCKET).remove([r[0]])
    except Exception: pass
    with engine.begin() as c: c.execute(text('DELETE FROM documents WHERE id=:id AND user_id=:uid'),{'id':did,'uid':uid})
    return {'message':'Document deleted'}
