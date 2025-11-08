from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

import os
import logging
import httpx
import requests
import base64
import json
import re
import io
import time
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from PIL import Image
import oracledb
from contextlib import contextmanager

# =========================================================
# SETUP
# =========================================================

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR.parent / ".env")
load_dotenv(ROOT_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("server")

# Oracle config
ORACLE_DSN = os.getenv("ORACLE_DSN")  # e.g. "host:1521/ORCL"
ORACLE_USER = os.getenv("ORACLE_USER")
ORACLE_PASSWORD = os.getenv("ORACLE_PASSWORD")

if not (ORACLE_DSN and ORACLE_USER and ORACLE_PASSWORD):
    raise RuntimeError("ORACLE_DSN, ORACLE_USER, ORACLE_PASSWORD zorunlu.")

# Instant Client path
ORACLE_INSTANT_CLIENT_PATH = os.getenv("ORACLE_INSTANT_CLIENT_PATH", "/data/instantclient_19_27")

if not os.path.isdir(ORACLE_INSTANT_CLIENT_PATH):
    raise RuntimeError(f"Oracle Instant Client dizini bulunamadi: {ORACLE_INSTANT_CLIENT_PATH}")

try:
    oracledb.init_oracle_client(lib_dir=ORACLE_INSTANT_CLIENT_PATH)
    logger.info(f"Oracle Instant Client initialized at {ORACLE_INSTANT_CLIENT_PATH}")
except oracledb.ProgrammingError:
    logger.info("Oracle client zaten initialize edilmis, devam ediliyor.")

# Test pool
try:
    oracle_pool = oracledb.create_pool(
        user=ORACLE_USER,
        password=ORACLE_PASSWORD,
        dsn=ORACLE_DSN,
        min=2,
        max=10,
        increment=1,
    )
    with oracle_pool.acquire() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM DUAL")
            logger.info(f"Oracle connection OK, test result: {cur.fetchone()}")
except Exception as e:
    logger.error(f"Oracle pool olusturulamadi: {e}")
    raise SystemExit(e)

# In-memory processing status
processing_expenses: Dict[str, Dict[str, Any]] = {}

# =========================================================
# UTILS
# =========================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def ensure_utc_datetime(dt):
    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt
    return dt

@contextmanager
def get_db():
    conn = oracle_pool.acquire()
    try:
        yield conn
    finally:
        conn.close()

# =========================================================
# MODELS
# =========================================================

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    picture: Optional[str] = None
    created_at: Optional[datetime] = None

class Session(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime

class Workflow(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    name: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

class Expense(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    workflow_id: str
    filename: str
    receipt_type: str = "kasa"
    ettn: Optional[str] = None
    vendor: Optional[str] = None
    invoice_no: Optional[str] = None
    date: Optional[str] = None
    currency: Optional[str] = "TRY"
    items: List[Dict[str, Any]] = []
    totals: Dict[str, float] = {}
    status: str = "pending"
    sap_transferred: bool = False
    matched_with_einvoice: bool = False
    oracle_expense_id: Optional[int] = None
    created_at: datetime
    processed_at: Optional[datetime] = None

class ExpenseDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    expense_id: str
    categories: List[str] = []
    gpt_analysis: Optional[str] = None
    image_base64: Optional[str] = None
    created_at: datetime

class Approval(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    expense_id: str
    requester_id: str
    approver_id: str
    status: str
    comments: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    session_id: str
    role: str
    content: str
    created_at: datetime

# =========================================================
# AUTH HELPERS
# =========================================================

async def get_current_user(request: Request) -> Optional[User]:
    session_token = request.cookies.get("session_token")
    if not session_token:
        return None

    try:
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT USER_ID, EXPIRES_AT FROM SESSIONS WHERE SESSION_TOKEN = :t",
                {"t": session_token},
            )
            row = cur.fetchone()
            if not row:
                return None

            expires_at = ensure_utc_datetime(row[1])
            if expires_at < utc_now():
                return None

            user_id = row[0]
            cur.execute(
                "SELECT ID, EMAIL, NAME, PICTURE, CREATED_AT FROM USERS WHERE ID = :uid",
                {"uid": user_id},
            )
            u = cur.fetchone()
            if not u:
                return None

            return User(
                id=u[0],
                email=u[1],
                name=u[2],
                picture=u[3],
                created_at=u[4],
            )
    except Exception as e:
        logger.error(f"get_current_user error: {e}")
        return None

# =========================================================
# FASTAPI APP
# =========================================================

app = FastAPI(title="Expense Workflow API - Oracle Only")
api_router = APIRouter(prefix="/api")

# =========================================================
# AUTH ENDPOINTS
# =========================================================

@api_router.get("/auth/me", response_model=User)
async def get_me(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

@api_router.post("/auth/login")
async def demo_login(response: Response, name: str = Form("Demo User"), email: str = Form("demo@example.com")):
    """Basit login (Oracle USERS + SESSIONS kullanir)"""
    try:
        now = utc_now()
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT ID FROM USERS WHERE EMAIL = :e", {"e": email})
            row = cur.fetchone()
            if row:
                user_id = row[0]
            else:
                user_id = str(uuid.uuid4())
                cur.execute(
                    "INSERT INTO USERS (ID, EMAIL, NAME, PICTURE, CREATED_AT) VALUES (:id, :e, :n, :p, :c)",
                    {"id": user_id, "e": email, "n": name, "p": None, "c": now},
                )

            session_token = str(uuid.uuid4())
            expires_at = now + timedelta(days=7)
            cur.execute(
                "INSERT INTO SESSIONS (ID, USER_ID, SESSION_TOKEN, EXPIRES_AT, CREATED_AT) "
                "VALUES (:id, :uid, :token, :exp, :c)",
                {
                    "id": str(uuid.uuid4()),
                    "uid": user_id,
                    "token": session_token,
                    "exp": expires_at,
                    "c": now,
                },
            )
            conn.commit()

        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=True,
            samesite="none",
            max_age=7 * 24 * 60 * 60,
            path="/",
        )
        return {"message": "Login successful", "user": {"id": user_id, "email": email, "name": name}}
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("session_token")
    if token:
        try:
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    "DELETE FROM SESSIONS WHERE SESSION_TOKEN = :t",
                    {"t": token},
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Logout error: {e}")
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out"}

# =========================================================
# WORKFLOWS
# =========================================================

@api_router.get("/workflows", response_model=List[Workflow])
async def list_workflows(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT ID, USER_ID, NAME, NODES_JSON, EDGES_JSON, CREATED_AT, UPDATED_AT
               FROM WORKFLOWS WHERE USER_ID = :uid ORDER BY UPDATED_AT DESC""",
            {"uid": user.id},
        )
        rows = cur.fetchall()
        workflows = []
        for r in rows:
            nodes = json.loads(r[3].read() if hasattr(r[3], "read") else r[3] or "[]")
            edges = json.loads(r[4].read() if hasattr(r[4], "read") else r[4] or "[]")
            workflows.append(
                Workflow(
                    id=r[0],
                    user_id=r[1],
                    name=r[2],
                    nodes=nodes,
                    edges=edges,
                    created_at=r[5],
                    updated_at=r[6],
                )
            )
        return workflows

@api_router.post("/workflows", response_model=Workflow)
async def create_workflow(
    request: Request,
    name: str = Form(...),
    nodes: str = Form(...),
    edges: str = Form(...),
):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)
    wf_id = str(uuid.uuid4())
    now = utc_now()
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO WORKFLOWS
               (ID, USER_ID, NAME, NODES_JSON, EDGES_JSON, CREATED_AT, UPDATED_AT)
               VALUES (:id, :uid, :n, :nodes, :edges, :c, :u)""",
            {
                "id": wf_id,
                "uid": user.id,
                "n": name,
                "nodes": nodes,
                "edges": edges,
                "c": now,
                "u": now,
            },
        )
        conn.commit()
    return Workflow(
        id=wf_id,
        user_id=user.id,
        name=name,
        nodes=json.loads(nodes),
        edges=json.loads(edges),
        created_at=now,
        updated_at=now,
    )

# (get_workflow, update_workflow, delete_workflow benzer sekilde Oracle üzerinden; istersen ekleyebilirim.)

# =========================================================
# IMAGE + LLM HELPERS
# =========================================================

def compress_image_base64(image_b64: str, max_size: int = 800) -> str:
    try:
        data = base64.b64decode(image_b64)
        img = Image.open(io.BytesIO(data))
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")

        w, h = img.size
        if w > max_size or h > max_size:
            if w >= h:
                nw = max_size
                nh = int(h * (max_size / w))
            else:
                nh = max_size
                nw = int(w * (max_size / h))
            img = img.resize((nw, nh), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.warning(f"Image compression failed: {e}")
        return image_b64

def compute_totals(items: List[Dict]) -> Dict[str, float]:
    net = sum(float(i.get("qty", 1)) * float(i.get("unit_price", 0)) for i in items)
    vat = sum(
        float(i.get("qty", 1))
        * float(i.get("unit_price", 0))
        * float(i.get("vat_rate", 18))
        / 100
        for i in items
    )
    return {"net": net, "vat": vat, "gross": net + vat}

async def process_with_llm(provider: str, model: str, prompt: str, image_b64: Optional[str]) -> Dict[str, Any]:
    OLLAMA_URL = os.getenv("OLLAMA_URL")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:latest")

    if image_b64:
        image_b64 = compress_image_base64(image_b64, max_size=1024)

    start = time.time()
    response_text = ""

    # Try Ollama if configured
    if OLLAMA_URL:
        try:
            payload = {
                "model": OLLAMA_MODEL,
                "prompt": f"You are an expert at extracting structured data from invoice images. Always return valid JSON only.\n\n{prompt}",
                "stream": False,
                "format": "json",
            }
            if image_b64:
                payload["images"] = [image_b64]

            async with httpx.AsyncClient(timeout=120.0) as client:
                r = await client.post(OLLAMA_URL, json=payload)
                r.raise_for_status()
                data = r.json()
                response_text = data.get("response", "")
                logger.info(f"Ollama done in {time.time()-start:.2f}s")
        except Exception as e:
            logger.warning(f"Ollama failed: {e}")

    # Fallback OpenAI
    if not response_text:
        from openai import AsyncOpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise Exception("OPENAI_API_KEY not set")

        client = AsyncOpenAI(api_key=api_key)

        if image_b64:
            messages = [
                {
                    "role": "system",
                    "content": "You are an expert at extracting structured data from invoice images. Always return valid JSON only.",
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                        },
                    ],
                },
            ]
        else:
            messages = [
                {
                    "role": "system",
                    "content": "You are an expert at extracting structured data from invoice images. Always return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ]

        resp = await client.chat.completions.create(
            model=model,
            messages=messages,
            max_completion_tokens=2000,
        )
        if resp.choices:
            response_text = resp.choices[0].message.content or ""
        logger.info(f"OpenAI done in {time.time()-start:.2f}s")

    # Extract JSON
    try:
        m = re.search(r"\{[\s\S]*\}", response_text)
        if not m:
            return {"success": False, "error": "No JSON found", "raw": response_text}
        data = json.loads(m.group(0))
        return {"success": True, "data": data, "raw": response_text}
    except Exception as e:
        return {"success": False, "error": str(e), "raw": response_text}

# =========================================================
# BACKGROUND EXPENSE PROCESSOR
# =========================================================

async def process_expense_background(
    exp_id: str,
    user_id: str,
    workflow_id: str,
    filename: str,
    image_b64: str,
    receipt_type: Optional[str],
    provider: str,
    model: str,
):
    try:
        processing_expenses[exp_id] = {
            "status": "processing",
            "progress": 10,
            "message": "AI isleme basladi",
        }

        base_prompt = """Analyze this invoice image and extract all fields as strict JSON:
- receipt_type ("kasa" or "bilgi")
- vendor
- invoice_no
- date (YYYY-MM-DD)
- currency
- ettn (if bilgi)
- items [desc, qty, unit_price, vat_rate, category]
Return only JSON.
"""
        result = await process_with_llm(provider, model, base_prompt, image_b64)

        if result.get("success"):
            data = result["data"]
        else:
            # fallback minimal
            data = {
                "receipt_type": "kasa",
                "vendor": None,
                "invoice_no": None,
                "date": utc_now().strftime("%Y-%m-%d"),
                "currency": "TRY",
                "items": [],
            }

        items = data.get("items", [])
        totals = compute_totals(items)
        now = utc_now()

        detected_receipt_type = data.get("receipt_type") or "kasa"
        if receipt_type:
            detected_receipt_type = receipt_type

        ettn = data.get("ettn") if detected_receipt_type == "bilgi" else None

        with get_db() as conn:
            cur = conn.cursor()
            cur.execute(
                """UPDATE EXPENSES SET
                   RECEIPT_TYPE = :rt,
                   ETTN = :ettn,
                   VENDOR = :vendor,
                   INVOICE_NO = :inv,
                   INVOICE_DATE = TO_DATE(:d, 'YYYY-MM-DD'),
                   CURRENCY = :cur,
                   ITEMS_JSON = :items,
                   TOTALS_JSON = :totals,
                   STATUS = :st,
                   PROCESSED_AT = :p
                   WHERE ID = :id""",
                {
                    "rt": detected_receipt_type,
                    "ettn": ettn,
                    "vendor": data.get("vendor"),
                    "inv": data.get("invoice_no"),
                    "d": data.get("date") or utc_now().strftime("%Y-%m-%d"),
                    "cur": data.get("currency", "TRY"),
                    "items": json.dumps(items),
                    "totals": json.dumps(totals),
                    "st": "completed",
                    "p": now,
                    "id": exp_id,
                },
            )

            categories = list(
                {i.get("category", "Diger") for i in items}
            )
            cur.execute(
                """INSERT INTO EXPENSE_DETAILS
                   (ID, EXPENSE_ID, CATEGORIES_JSON, GPT_ANALYSIS, IMAGE_BASE64, CREATED_AT)
                   VALUES (:did, :eid, :cats, :gpt, :img, :c)""",
                {
                    "did": f"{exp_id}_details",
                    "eid": exp_id,
                    "cats": json.dumps(categories),
                    "gpt": json.dumps(data),
                    "img": image_b64,
                    "c": now,
                },
            )
            conn.commit()

        processing_expenses[exp_id] = {
            "status": "completed",
            "progress": 100,
            "message": "Islem tamamlandi",
            "expense_id": exp_id,
        }
    except Exception as e:
        logger.error(f"Background LLM error: {e}")
        processing_expenses[exp_id] = {
            "status": "failed",
            "progress": 0,
            "message": str(e),
        }

# =========================================================
# EXPENSE ENDPOINTS
# =========================================================

@api_router.post("/expenses/upload")
async def upload_expense(
    background_tasks: BackgroundTasks,
    request: Request,
    workflow_id: str = Form(...),
    file: UploadFile = File(...),
    receipt_type: Optional[str] = Form(None),
    provider: str = Form("openai"),
    model: str = Form("gpt-4o"),
):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)

    content = await file.read()
    image_b64 = base64.b64encode(content).decode("utf-8")
    exp_id = str(uuid.uuid4())
    now = utc_now()

    # Placeholder kayit
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO EXPENSES
               (ID, USER_ID, WORKFLOW_ID, FILENAME, RECEIPT_TYPE, VENDOR, INVOICE_NO,
                INVOICE_DATE, CURRENCY, ITEMS_JSON, TOTALS_JSON, STATUS,
                SAP_TRANSFERRED, MATCHED_WITH_EINVOICE, CREATED_AT)
               VALUES
               (:id, :uid, :wid, :fn, :rt, :vendor, :inv,
                TO_DATE(:d,'YYYY-MM-DD'), :cur, :items, :totals, :st,
                0, 0, :c)""",
            {
                "id": exp_id,
                "uid": user.id,
                "wid": workflow_id,
                "fn": file.filename,
                "rt": "kasa",
                "vendor": "AI isliyor...",
                "inv": "Isleniyor...",
                "d": now.strftime("%Y-%m-%d"),
                "cur": "TRY",
                "items": json.dumps([]),
                "totals": json.dumps({"net": 0, "vat": 0, "gross": 0}),
                "st": "processing",
                "c": now,
            },
        )
        conn.commit()

    processing_expenses[exp_id] = {
        "status": "queued",
        "progress": 0,
        "message": "Siraya alindi",
    }

    background_tasks.add_task(
        process_expense_background,
        exp_id,
        user.id,
        workflow_id,
        file.filename,
        image_b64,
        receipt_type,
        provider,
        model,
    )

    return {
        "expense_id": exp_id,
        "status": "processing",
        "message": "Fatura arka planda isleniyor.",
    }

@api_router.get("/expenses/status/{expense_id}")
async def get_expense_status_api(expense_id: str, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)
    return processing_expenses.get(
        expense_id,
        {"status": "unknown", "progress": 0, "message": "Durum bulunamadi"},
    )

@api_router.get("/expenses", response_model=List[Expense])
async def list_expenses(request: Request, status: Optional[str] = None):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)

    with get_db() as conn:
        cur = conn.cursor()
        query = """SELECT ID, USER_ID, WORKFLOW_ID, FILENAME, RECEIPT_TYPE, ETTN,
                          VENDOR, INVOICE_NO, INVOICE_DATE, CURRENCY, ITEMS_JSON,
                          TOTALS_JSON, STATUS, SAP_TRANSFERRED, ORACLE_EXPENSE_ID,
                          CREATED_AT, PROCESSED_AT
                   FROM EXPENSES
                   WHERE USER_ID = :uid"""
        params = {"uid": user.id}
        if status:
            query += " AND STATUS = :st"
            params["st"] = status
        query += " ORDER BY CREATED_AT DESC"
        cur.execute(query, params)
        rows = cur.fetchall()

        expenses: List[Expense] = []
        for r in rows:
            items = json.loads(r[10].read() if hasattr(r[10], "read") else r[10] or "[]")
            totals = json.loads(r[11].read() if hasattr(r[11], "read") else r[11] or "{}")
            expenses.append(
                Expense(
                    id=r[0],
                    user_id=r[1],
                    workflow_id=r[2],
                    filename=r[3],
                    receipt_type=r[4],
                    ettn=r[5],
                    vendor=r[6],
                    invoice_no=r[7],
                    date=r[8].strftime("%Y-%m-%d") if r[8] else None,
                    currency=r[9],
                    items=items,
                    totals=totals,
                    status=r[12],
                    sap_transferred=bool(r[13]),
                    oracle_expense_id=r[14],
                    created_at=r[15],
                    processed_at=r[16],
                )
            )
        return expenses

@api_router.get("/expenses/{expense_id}", response_model=Expense)
async def get_expense(expense_id: str, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)

    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT ID, USER_ID, WORKFLOW_ID, FILENAME, RECEIPT_TYPE, ETTN,
                      VENDOR, INVOICE_NO, INVOICE_DATE, CURRENCY, ITEMS_JSON,
                      TOTALS_JSON, STATUS, SAP_TRANSFERRED, ORACLE_EXPENSE_ID,
                      CREATED_AT, PROCESSED_AT
               FROM EXPENSES
               WHERE ID = :id AND USER_ID = :uid""",
            {"id": expense_id, "uid": user.id},
        )
        r = cur.fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Expense not found")

        items = json.loads(r[10].read() if hasattr(r[10], "read") else r[10] or "[]")
        totals = json.loads(r[11].read() if hasattr(r[11], "read") else r[11] or "{}")

        return Expense(
            id=r[0],
            user_id=r[1],
            workflow_id=r[2],
            filename=r[3],
            receipt_type=r[4],
            ettn=r[5],
            vendor=r[6],
            invoice_no=r[7],
            date=r[8].strftime("%Y-%m-%d") if r[8] else None,
            currency=r[9],
            items=items,
            totals=totals,
            status=r[12],
            sap_transferred=bool(r[13]),
            oracle_expense_id=r[14],
            created_at=r[15],
            processed_at=r[16],
        )

@api_router.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, request: Request):
    """Sadece SAP'ye aktarilmamis faturalar silinir."""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401)

    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT SAP_TRANSFERRED FROM EXPENSES WHERE ID = :id AND USER_ID = :uid",
            {"id": expense_id, "uid": user.id},
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Expense not found")
        if row[0] == 1:
            raise HTTPException(status_code=400, detail="SAP'ye gonderilmis fatura silinemez")

        cur.execute("DELETE FROM EXPENSE_DETAILS WHERE EXPENSE_ID = :id", {"id": expense_id})
        cur.execute("DELETE FROM EXPENSES WHERE ID = :id AND USER_ID = :uid", {"id": expense_id, "uid": user.id})
        conn.commit()

    return {"success": True, "message": "Fatura silindi"}

# (bulk-sap-transfer, sap-status, approvals, chat, voice -> ayni mantikla Oracle üzerinden çalisir;
# gerekirse ayni tarzda temizleyip ekleriz.)

# =========================================================
# MOUNT + CORS + SHUTDOWN
# =========================================================

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db():
    try:
        oracle_pool.close()
        logger.info("Oracle pool closed")
    except Exception as e:
        logger.error(f"Error closing Oracle pool: {e}")
