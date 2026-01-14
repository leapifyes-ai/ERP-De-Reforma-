from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Professional Document Engine
from pdf_engine import DocumentConfig, generate_factura_pdf, generate_presupuesto_pdf

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Settings
SECRET_KEY = os.environ.get('JWT_SECRET', 'serama-erp-secret-key-2024')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

app = FastAPI(title="ERP SERAMA - Job Serrano")
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    nombre: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class ClienteBase(BaseModel):
    nombre: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    notas: Optional[str] = None

class ClienteCreate(ClienteBase):
    pass

class Cliente(ClienteBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PresupuestoBase(BaseModel):
    cliente_id: str
    titulo: str
    descripcion: Optional[str] = None
    items: List[dict] = []  # [{descripcion, cantidad, precio_unitario, unidad}] - Legacy support
    partidas: List[dict] = []  # [{nombre, subpartidas: [{descripcion, unidad, cantidad, precio_unitario}]}]
    subtotal: float = 0
    iva_percent: float = 21
    iva_amount: float = 0
    total: float = 0
    estado: str = "borrador"  # borrador, enviado, aceptado, rechazado
    version: int = 1
    notas: Optional[str] = None
    validez_dias: int = 30

class PresupuestoCreate(PresupuestoBase):
    pass

class Presupuesto(PresupuestoBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    numero: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ==================== DOCUMENT CONFIG MODEL ====================

class DocumentConfigModel(BaseModel):
    company_name: str = "SERAMA"
    company_cif: str = "B12345678"
    company_address: str = "Barcelona, España"
    company_phone: str = "+34 600 000 000"
    company_email: str = "info@serama.es"
    primary_color: str = "#1E3A5F"
    accent_color: str = "#2563EB"
    show_logo: bool = False
    logo_url: str = ""
    legal_text: str = "Los trabajos se realizarán conforme a las condiciones indicadas. Presupuesto válido según plazo indicado. Precios sin IVA salvo indicación contraria."
    payment_info: str = "Forma de pago: Transferencia bancaria\nIBAN: ES00 0000 0000 0000 0000 0000\nTitular: SERAMA Reformas S.L."
    show_iva: bool = True
    show_irpf: bool = False
    irpf_percent: float = 15
    iva_percent: float = 21

class ObraBase(BaseModel):
    cliente_id: str
    presupuesto_id: Optional[str] = None
    titulo: str
    direccion: str
    descripcion: Optional[str] = None
    fecha_inicio: Optional[str] = None
    fecha_fin_prevista: Optional[str] = None
    fecha_fin_real: Optional[str] = None
    estado: str = "pendiente"  # pendiente, en_curso, pausada, finalizada, cancelada
    presupuesto_previsto: float = 0
    notas: Optional[str] = None

class ObraCreate(ObraBase):
    pass

class Obra(ObraBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    numero: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class GastoBase(BaseModel):
    obra_id: str
    proveedor: str
    concepto: str
    importe: float
    fecha: str
    categoria: str = "material"  # material, mano_obra, transporte, otros
    factura_proveedor: Optional[str] = None
    notas: Optional[str] = None

class GastoCreate(GastoBase):
    pass

class Gasto(GastoBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FacturaBase(BaseModel):
    obra_id: str
    cliente_id: str
    concepto: str
    items: List[dict] = []  # [{descripcion, cantidad, precio_unitario}]
    subtotal: float = 0
    iva: float = 21
    total: float = 0
    estado: str = "pendiente"  # pendiente, enviada, cobrada, vencida
    fecha_emision: str
    fecha_vencimiento: str
    notas: Optional[str] = None

class FacturaCreate(FacturaBase):
    pass

class Factura(FacturaBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    numero: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PagoProveedorBase(BaseModel):
    proveedor: str
    concepto: str
    importe: float
    fecha_vencimiento: str
    fecha_pago: Optional[str] = None
    estado: str = "pendiente"  # pendiente, pagado
    obra_id: Optional[str] = None
    notas: Optional[str] = None

class PagoProveedorCreate(PagoProveedorBase):
    pass

class PagoProveedor(PagoProveedorBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class IncidenciaBase(BaseModel):
    obra_id: str
    titulo: str
    descripcion: str
    gravedad: str = "media"  # baja, media, alta, critica
    estado: str = "abierta"  # abierta, en_proceso, resuelta
    resolucion: Optional[str] = None
    fecha_resolucion: Optional[str] = None

class IncidenciaCreate(IncidenciaBase):
    pass

class Incidencia(IncidenciaBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PendienteBase(BaseModel):
    titulo: str
    descripcion: Optional[str] = None
    obra_id: Optional[str] = None
    prioridad: str = "media"  # baja, media, alta
    fecha_limite: Optional[str] = None
    completado: bool = False

class PendienteCreate(PendienteBase):
    pass

class Pendiente(PendienteBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ==================== HELPERS ====================

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return user

async def get_next_numero(prefix: str, collection: str) -> str:
    count = await db[collection].count_documents({})
    year = datetime.now().year
    return f"{prefix}-{year}-{str(count + 1).zfill(4)}"

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=Token)
async def register(user: UserCreate):
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email ya registrado")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": user.email,
        "password": get_password_hash(user.password),
        "nombre": user.nombre,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    access_token = create_access_token(data={"sub": user_id})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user={"id": user_id, "email": user.email, "nombre": user.nombre}
    )

@api_router.post("/auth/login", response_model=Token)
async def login(user: UserLogin):
    db_user = await db.users.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    access_token = create_access_token(data={"sub": db_user["id"]})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user={"id": db_user["id"], "email": db_user["email"], "nombre": db_user["nombre"]}
    )

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ==================== CLIENTES ROUTES ====================

@api_router.post("/clientes", response_model=Cliente)
async def create_cliente(cliente: ClienteCreate, user: dict = Depends(get_current_user)):
    cliente_obj = Cliente(**cliente.model_dump())
    doc = cliente_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.clientes.insert_one(doc)
    return cliente_obj

@api_router.get("/clientes", response_model=List[Cliente])
async def get_clientes(user: dict = Depends(get_current_user)):
    clientes = await db.clientes.find({}, {"_id": 0}).to_list(1000)
    for c in clientes:
        if isinstance(c.get('created_at'), str):
            c['created_at'] = datetime.fromisoformat(c['created_at'])
    return clientes

@api_router.get("/clientes/{cliente_id}", response_model=Cliente)
async def get_cliente(cliente_id: str, user: dict = Depends(get_current_user)):
    cliente = await db.clientes.find_one({"id": cliente_id}, {"_id": 0})
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if isinstance(cliente.get('created_at'), str):
        cliente['created_at'] = datetime.fromisoformat(cliente['created_at'])
    return cliente

@api_router.put("/clientes/{cliente_id}", response_model=Cliente)
async def update_cliente(cliente_id: str, cliente: ClienteCreate, user: dict = Depends(get_current_user)):
    result = await db.clientes.update_one(
        {"id": cliente_id},
        {"$set": cliente.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return await get_cliente(cliente_id, user)

@api_router.delete("/clientes/{cliente_id}")
async def delete_cliente(cliente_id: str, user: dict = Depends(get_current_user)):
    result = await db.clientes.delete_one({"id": cliente_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return {"message": "Cliente eliminado"}

# ==================== PRESUPUESTOS ROUTES ====================

@api_router.post("/presupuestos", response_model=Presupuesto)
async def create_presupuesto(presupuesto: PresupuestoCreate, user: dict = Depends(get_current_user)):
    presupuesto_obj = Presupuesto(**presupuesto.model_dump())
    presupuesto_obj.numero = await get_next_numero("PRE", "presupuestos")
    doc = presupuesto_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.presupuestos.insert_one(doc)
    return presupuesto_obj

@api_router.get("/presupuestos", response_model=List[Presupuesto])
async def get_presupuestos(user: dict = Depends(get_current_user)):
    presupuestos = await db.presupuestos.find({}, {"_id": 0}).to_list(1000)
    for p in presupuestos:
        for field in ['created_at', 'updated_at']:
            if isinstance(p.get(field), str):
                p[field] = datetime.fromisoformat(p[field])
    return presupuestos

@api_router.get("/presupuestos/{presupuesto_id}", response_model=Presupuesto)
async def get_presupuesto(presupuesto_id: str, user: dict = Depends(get_current_user)):
    presupuesto = await db.presupuestos.find_one({"id": presupuesto_id}, {"_id": 0})
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    for field in ['created_at', 'updated_at']:
        if isinstance(presupuesto.get(field), str):
            presupuesto[field] = datetime.fromisoformat(presupuesto[field])
    return presupuesto

@api_router.put("/presupuestos/{presupuesto_id}", response_model=Presupuesto)
async def update_presupuesto(presupuesto_id: str, presupuesto: PresupuestoCreate, user: dict = Depends(get_current_user)):
    update_data = presupuesto.model_dump()
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    result = await db.presupuestos.update_one(
        {"id": presupuesto_id},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return await get_presupuesto(presupuesto_id, user)

@api_router.put("/presupuestos/{presupuesto_id}/estado")
async def update_presupuesto_estado(presupuesto_id: str, estado: str, user: dict = Depends(get_current_user)):
    result = await db.presupuestos.update_one(
        {"id": presupuesto_id},
        {"$set": {"estado": estado, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return {"message": "Estado actualizado"}

@api_router.delete("/presupuestos/{presupuesto_id}")
async def delete_presupuesto(presupuesto_id: str, user: dict = Depends(get_current_user)):
    result = await db.presupuestos.delete_one({"id": presupuesto_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return {"message": "Presupuesto eliminado"}

@api_router.post("/presupuestos/{presupuesto_id}/duplicar")
async def duplicar_presupuesto(presupuesto_id: str, user: dict = Depends(get_current_user)):
    """Duplica un presupuesto existente con nuevo número y estado borrador"""
    original = await db.presupuestos.find_one({"id": presupuesto_id}, {"_id": 0})
    if not original:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    
    # Create new presupuesto with same data
    new_id = str(uuid.uuid4())
    new_numero = await get_next_numero("PRE", "presupuestos")
    now = datetime.now(timezone.utc).isoformat()
    
    duplicado = {
        **original,
        "id": new_id,
        "numero": new_numero,
        "estado": "borrador",
        "version": 1,
        "created_at": now,
        "updated_at": now
    }
    
    await db.presupuestos.insert_one(duplicado)
    return {"message": "Presupuesto duplicado", "id": new_id, "numero": new_numero}

# ==================== OBRAS ROUTES ====================

@api_router.post("/obras", response_model=Obra)
async def create_obra(obra: ObraCreate, user: dict = Depends(get_current_user)):
    obra_obj = Obra(**obra.model_dump())
    obra_obj.numero = await get_next_numero("OBR", "obras")
    doc = obra_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.obras.insert_one(doc)
    return obra_obj

@api_router.get("/obras", response_model=List[Obra])
async def get_obras(user: dict = Depends(get_current_user)):
    obras = await db.obras.find({}, {"_id": 0}).to_list(1000)
    for o in obras:
        for field in ['created_at', 'updated_at']:
            if isinstance(o.get(field), str):
                o[field] = datetime.fromisoformat(o[field])
    return obras

@api_router.get("/obras/{obra_id}", response_model=Obra)
async def get_obra(obra_id: str, user: dict = Depends(get_current_user)):
    obra = await db.obras.find_one({"id": obra_id}, {"_id": 0})
    if not obra:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    for field in ['created_at', 'updated_at']:
        if isinstance(obra.get(field), str):
            obra[field] = datetime.fromisoformat(obra[field])
    return obra

@api_router.put("/obras/{obra_id}", response_model=Obra)
async def update_obra(obra_id: str, obra: ObraCreate, user: dict = Depends(get_current_user)):
    update_data = obra.model_dump()
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    result = await db.obras.update_one(
        {"id": obra_id},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    return await get_obra(obra_id, user)

@api_router.put("/obras/{obra_id}/estado")
async def update_obra_estado(obra_id: str, estado: str, user: dict = Depends(get_current_user)):
    result = await db.obras.update_one(
        {"id": obra_id},
        {"$set": {"estado": estado, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    return {"message": "Estado actualizado"}

@api_router.delete("/obras/{obra_id}")
async def delete_obra(obra_id: str, user: dict = Depends(get_current_user)):
    result = await db.obras.delete_one({"id": obra_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    return {"message": "Obra eliminada"}

# ==================== GASTOS ROUTES ====================

@api_router.post("/gastos", response_model=Gasto)
async def create_gasto(gasto: GastoCreate, user: dict = Depends(get_current_user)):
    gasto_obj = Gasto(**gasto.model_dump())
    doc = gasto_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.gastos.insert_one(doc)
    return gasto_obj

@api_router.get("/gastos", response_model=List[Gasto])
async def get_gastos(obra_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"obra_id": obra_id} if obra_id else {}
    gastos = await db.gastos.find(query, {"_id": 0}).to_list(1000)
    for g in gastos:
        if isinstance(g.get('created_at'), str):
            g['created_at'] = datetime.fromisoformat(g['created_at'])
    return gastos

@api_router.get("/gastos/{gasto_id}", response_model=Gasto)
async def get_gasto(gasto_id: str, user: dict = Depends(get_current_user)):
    gasto = await db.gastos.find_one({"id": gasto_id}, {"_id": 0})
    if not gasto:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    if isinstance(gasto.get('created_at'), str):
        gasto['created_at'] = datetime.fromisoformat(gasto['created_at'])
    return gasto

@api_router.put("/gastos/{gasto_id}", response_model=Gasto)
async def update_gasto(gasto_id: str, gasto: GastoCreate, user: dict = Depends(get_current_user)):
    result = await db.gastos.update_one(
        {"id": gasto_id},
        {"$set": gasto.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    return await get_gasto(gasto_id, user)

@api_router.delete("/gastos/{gasto_id}")
async def delete_gasto(gasto_id: str, user: dict = Depends(get_current_user)):
    result = await db.gastos.delete_one({"id": gasto_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    return {"message": "Gasto eliminado"}

# ==================== FACTURAS ROUTES ====================

@api_router.post("/facturas", response_model=Factura)
async def create_factura(factura: FacturaCreate, user: dict = Depends(get_current_user)):
    factura_obj = Factura(**factura.model_dump())
    factura_obj.numero = await get_next_numero("FAC", "facturas")
    doc = factura_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.facturas.insert_one(doc)
    return factura_obj

@api_router.get("/facturas", response_model=List[Factura])
async def get_facturas(user: dict = Depends(get_current_user)):
    facturas = await db.facturas.find({}, {"_id": 0}).to_list(1000)
    for f in facturas:
        if isinstance(f.get('created_at'), str):
            f['created_at'] = datetime.fromisoformat(f['created_at'])
    return facturas

@api_router.get("/facturas/{factura_id}", response_model=Factura)
async def get_factura(factura_id: str, user: dict = Depends(get_current_user)):
    factura = await db.facturas.find_one({"id": factura_id}, {"_id": 0})
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if isinstance(factura.get('created_at'), str):
        factura['created_at'] = datetime.fromisoformat(factura['created_at'])
    return factura

@api_router.put("/facturas/{factura_id}", response_model=Factura)
async def update_factura(factura_id: str, factura: FacturaCreate, user: dict = Depends(get_current_user)):
    result = await db.facturas.update_one(
        {"id": factura_id},
        {"$set": factura.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return await get_factura(factura_id, user)

@api_router.put("/facturas/{factura_id}/estado")
async def update_factura_estado(factura_id: str, estado: str, user: dict = Depends(get_current_user)):
    result = await db.facturas.update_one(
        {"id": factura_id},
        {"$set": {"estado": estado}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return {"message": "Estado actualizado"}

@api_router.delete("/facturas/{factura_id}")
async def delete_factura(factura_id: str, user: dict = Depends(get_current_user)):
    result = await db.facturas.delete_one({"id": factura_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return {"message": "Factura eliminada"}

@api_router.post("/facturas/{factura_id}/duplicar")
async def duplicar_factura(factura_id: str, user: dict = Depends(get_current_user)):
    """Duplica una factura existente con nuevo número y estado borrador"""
    original = await db.facturas.find_one({"id": factura_id}, {"_id": 0})
    if not original:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    # Create new factura with same data
    new_id = str(uuid.uuid4())
    new_numero = await get_next_numero("FAC", "facturas")
    now = datetime.now(timezone.utc).isoformat()
    
    duplicado = {
        **original,
        "id": new_id,
        "numero": new_numero,
        "estado": "borrador",
        "fecha_emision": datetime.now(timezone.utc).strftime('%Y-%m-%d'),
        "created_at": now
    }
    
    await db.facturas.insert_one(duplicado)
    return {"message": "Factura duplicada", "id": new_id, "numero": new_numero}

# ==================== PAGOS PROVEEDORES ROUTES ====================

@api_router.post("/pagos", response_model=PagoProveedor)
async def create_pago(pago: PagoProveedorCreate, user: dict = Depends(get_current_user)):
    pago_obj = PagoProveedor(**pago.model_dump())
    doc = pago_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.pagos.insert_one(doc)
    return pago_obj

@api_router.get("/pagos", response_model=List[PagoProveedor])
async def get_pagos(user: dict = Depends(get_current_user)):
    pagos = await db.pagos.find({}, {"_id": 0}).to_list(1000)
    for p in pagos:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    return pagos

@api_router.get("/pagos/{pago_id}", response_model=PagoProveedor)
async def get_pago(pago_id: str, user: dict = Depends(get_current_user)):
    pago = await db.pagos.find_one({"id": pago_id}, {"_id": 0})
    if not pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    if isinstance(pago.get('created_at'), str):
        pago['created_at'] = datetime.fromisoformat(pago['created_at'])
    return pago

@api_router.put("/pagos/{pago_id}", response_model=PagoProveedor)
async def update_pago(pago_id: str, pago: PagoProveedorCreate, user: dict = Depends(get_current_user)):
    result = await db.pagos.update_one(
        {"id": pago_id},
        {"$set": pago.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return await get_pago(pago_id, user)

@api_router.put("/pagos/{pago_id}/estado")
async def update_pago_estado(pago_id: str, estado: str, fecha_pago: Optional[str] = None, user: dict = Depends(get_current_user)):
    update_data = {"estado": estado}
    if fecha_pago:
        update_data["fecha_pago"] = fecha_pago
    result = await db.pagos.update_one(
        {"id": pago_id},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return {"message": "Estado actualizado"}

@api_router.delete("/pagos/{pago_id}")
async def delete_pago(pago_id: str, user: dict = Depends(get_current_user)):
    result = await db.pagos.delete_one({"id": pago_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return {"message": "Pago eliminado"}

# ==================== INCIDENCIAS ROUTES ====================

@api_router.post("/incidencias", response_model=Incidencia)
async def create_incidencia(incidencia: IncidenciaCreate, user: dict = Depends(get_current_user)):
    incidencia_obj = Incidencia(**incidencia.model_dump())
    doc = incidencia_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.incidencias.insert_one(doc)
    return incidencia_obj

@api_router.get("/incidencias", response_model=List[Incidencia])
async def get_incidencias(obra_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"obra_id": obra_id} if obra_id else {}
    incidencias = await db.incidencias.find(query, {"_id": 0}).to_list(1000)
    for i in incidencias:
        if isinstance(i.get('created_at'), str):
            i['created_at'] = datetime.fromisoformat(i['created_at'])
    return incidencias

@api_router.get("/incidencias/{incidencia_id}", response_model=Incidencia)
async def get_incidencia(incidencia_id: str, user: dict = Depends(get_current_user)):
    incidencia = await db.incidencias.find_one({"id": incidencia_id}, {"_id": 0})
    if not incidencia:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
    if isinstance(incidencia.get('created_at'), str):
        incidencia['created_at'] = datetime.fromisoformat(incidencia['created_at'])
    return incidencia

@api_router.put("/incidencias/{incidencia_id}", response_model=Incidencia)
async def update_incidencia(incidencia_id: str, incidencia: IncidenciaCreate, user: dict = Depends(get_current_user)):
    result = await db.incidencias.update_one(
        {"id": incidencia_id},
        {"$set": incidencia.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
    return await get_incidencia(incidencia_id, user)

@api_router.delete("/incidencias/{incidencia_id}")
async def delete_incidencia(incidencia_id: str, user: dict = Depends(get_current_user)):
    result = await db.incidencias.delete_one({"id": incidencia_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
    return {"message": "Incidencia eliminada"}

# ==================== PENDIENTES ROUTES ====================

@api_router.post("/pendientes", response_model=Pendiente)
async def create_pendiente(pendiente: PendienteCreate, user: dict = Depends(get_current_user)):
    pendiente_obj = Pendiente(**pendiente.model_dump())
    doc = pendiente_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.pendientes.insert_one(doc)
    return pendiente_obj

@api_router.get("/pendientes", response_model=List[Pendiente])
async def get_pendientes(user: dict = Depends(get_current_user)):
    pendientes = await db.pendientes.find({}, {"_id": 0}).to_list(1000)
    for p in pendientes:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    return pendientes

@api_router.put("/pendientes/{pendiente_id}", response_model=Pendiente)
async def update_pendiente(pendiente_id: str, pendiente: PendienteCreate, user: dict = Depends(get_current_user)):
    result = await db.pendientes.update_one(
        {"id": pendiente_id},
        {"$set": pendiente.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pendiente no encontrado")
    updated = await db.pendientes.find_one({"id": pendiente_id}, {"_id": 0})
    if isinstance(updated.get('created_at'), str):
        updated['created_at'] = datetime.fromisoformat(updated['created_at'])
    return updated

@api_router.put("/pendientes/{pendiente_id}/completar")
async def completar_pendiente(pendiente_id: str, user: dict = Depends(get_current_user)):
    result = await db.pendientes.update_one(
        {"id": pendiente_id},
        {"$set": {"completado": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pendiente no encontrado")
    return {"message": "Pendiente completado"}

@api_router.delete("/pendientes/{pendiente_id}")
async def delete_pendiente(pendiente_id: str, user: dict = Depends(get_current_user)):
    result = await db.pendientes.delete_one({"id": pendiente_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Pendiente no encontrado")
    return {"message": "Pendiente eliminado"}

# ==================== DASHBOARD ROUTES ====================

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Cobros pendientes
    facturas_pendientes = await db.facturas.find(
        {"estado": {"$in": ["pendiente", "enviada"]}}, {"_id": 0}
    ).to_list(1000)
    cobros_pendientes = sum(f.get("total", 0) for f in facturas_pendientes)
    
    # Facturas vencidas
    facturas_vencidas = await db.facturas.find(
        {"estado": {"$in": ["pendiente", "enviada"]}, "fecha_vencimiento": {"$lt": today}}, {"_id": 0}
    ).to_list(1000)
    total_vencidas = sum(f.get("total", 0) for f in facturas_vencidas)
    
    # Presupuestos sin respuesta
    presupuestos_enviados = await db.presupuestos.count_documents({"estado": "enviado"})
    
    # Obras activas
    obras_activas = await db.obras.count_documents({"estado": "en_curso"})
    
    # Obras en riesgo (pausadas o con incidencias críticas abiertas)
    obras_pausadas = await db.obras.count_documents({"estado": "pausada"})
    incidencias_criticas = await db.incidencias.count_documents(
        {"estado": {"$in": ["abierta", "en_proceso"]}, "gravedad": "critica"}
    )
    
    # Pagos pendientes esta semana
    next_week = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
    pagos_proximos = await db.pagos.find(
        {"estado": "pendiente", "fecha_vencimiento": {"$lte": next_week}}, {"_id": 0}
    ).to_list(1000)
    total_pagos_proximos = sum(p.get("importe", 0) for p in pagos_proximos)
    
    # Gastos totales del mes
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    gastos_mes = await db.gastos.find(
        {"fecha": {"$regex": f"^{current_month}"}}, {"_id": 0}
    ).to_list(1000)
    total_gastos_mes = sum(g.get("importe", 0) for g in gastos_mes)
    
    # Pendientes activos
    pendientes_activos = await db.pendientes.count_documents({"completado": False})
    
    # Total clientes
    total_clientes = await db.clientes.count_documents({})
    
    return {
        "cobros_pendientes": cobros_pendientes,
        "facturas_vencidas": len(facturas_vencidas),
        "total_vencidas": total_vencidas,
        "presupuestos_sin_respuesta": presupuestos_enviados,
        "obras_activas": obras_activas,
        "obras_en_riesgo": obras_pausadas + (1 if incidencias_criticas > 0 else 0),
        "pagos_proximos": total_pagos_proximos,
        "gastos_mes": total_gastos_mes,
        "pendientes_activos": pendientes_activos,
        "total_clientes": total_clientes
    }

@api_router.get("/dashboard/obras-resumen")
async def get_obras_resumen(user: dict = Depends(get_current_user)):
    obras = await db.obras.find({}, {"_id": 0}).to_list(100)
    resumen = []
    for obra in obras:
        gastos = await db.gastos.find({"obra_id": obra["id"]}, {"_id": 0}).to_list(1000)
        total_gastos = sum(g.get("importe", 0) for g in gastos)
        incidencias = await db.incidencias.count_documents(
            {"obra_id": obra["id"], "estado": {"$in": ["abierta", "en_proceso"]}}
        )
        resumen.append({
            "id": obra["id"],
            "numero": obra.get("numero", ""),
            "titulo": obra["titulo"],
            "estado": obra["estado"],
            "presupuesto_previsto": obra.get("presupuesto_previsto", 0),
            "gastos_reales": total_gastos,
            "margen": obra.get("presupuesto_previsto", 0) - total_gastos,
            "incidencias_abiertas": incidencias,
            "cliente_id": obra.get("cliente_id")
        })
    return resumen

@api_router.get("/dashboard/actividad-reciente")
async def get_actividad_reciente(user: dict = Depends(get_current_user)):
    actividad = []
    
    # Últimas facturas
    facturas = await db.facturas.find({}, {"_id": 0}).sort("created_at", -1).to_list(5)
    for f in facturas:
        actividad.append({
            "tipo": "factura",
            "descripcion": f"Factura {f.get('numero', '')} - {f.get('concepto', '')}",
            "estado": f.get("estado"),
            "fecha": f.get("created_at"),
            "importe": f.get("total", 0)
        })
    
    # Últimas incidencias
    incidencias = await db.incidencias.find({}, {"_id": 0}).sort("created_at", -1).to_list(5)
    for i in incidencias:
        actividad.append({
            "tipo": "incidencia",
            "descripcion": i.get("titulo", ""),
            "estado": i.get("estado"),
            "gravedad": i.get("gravedad"),
            "fecha": i.get("created_at")
        })
    
    return sorted(actividad, key=lambda x: x.get("fecha", ""), reverse=True)[:10]

@api_router.get("/dashboard/tendencias")
async def get_tendencias(user: dict = Depends(get_current_user)):
    """Obtiene datos de tendencias para gráficos (últimos 6 meses)"""
    today = datetime.now(timezone.utc)
    
    # Generar últimos 6 meses
    meses = []
    for i in range(5, -1, -1):
        fecha = today - timedelta(days=i*30)
        meses.append({
            "mes": fecha.strftime("%Y-%m"),
            "nombre": fecha.strftime("%b %Y"),
            "inicio": (fecha.replace(day=1)).strftime("%Y-%m-%d"),
            "fin": ((fecha.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)).strftime("%Y-%m-%d")
        })
    
    tendencias = []
    for mes in meses:
        # Ingresos (facturas cobradas en el mes)
        facturas_mes = await db.facturas.find({
            "estado": "cobrada",
            "fecha_emision": {"$gte": mes["inicio"], "$lte": mes["fin"]}
        }, {"_id": 0}).to_list(1000)
        ingresos = sum(f.get("total", 0) for f in facturas_mes)
        
        # Gastos del mes
        gastos_mes = await db.gastos.find({
            "fecha": {"$gte": mes["inicio"], "$lte": mes["fin"]}
        }, {"_id": 0}).to_list(1000)
        gastos = sum(g.get("importe", 0) for g in gastos_mes)
        
        # Presupuestos aceptados
        presupuestos_mes = await db.presupuestos.count_documents({
            "estado": "aceptado",
            "updated_at": {"$gte": mes["inicio"], "$lte": mes["fin"]}
        })
        
        # Obras finalizadas
        obras_finalizadas = await db.obras.count_documents({
            "estado": "finalizada",
            "fecha_fin_real": {"$gte": mes["inicio"], "$lte": mes["fin"]}
        })
        
        tendencias.append({
            "mes": mes["nombre"],
            "ingresos": ingresos,
            "gastos": gastos,
            "margen": ingresos - gastos,
            "presupuestos_aceptados": presupuestos_mes,
            "obras_finalizadas": obras_finalizadas
        })
    
    return tendencias

@api_router.get("/dashboard/objetivos")
async def get_objetivos(user: dict = Depends(get_current_user)):
    """Obtiene el progreso hacia los objetivos"""
    today = datetime.now(timezone.utc)
    
    # Fechas para cálculos
    year_start = today.replace(month=1, day=1).strftime("%Y-%m-%d")
    month_start = today.replace(day=1).strftime("%Y-%m-%d")
    
    # Calcular trimestre actual
    quarter = (today.month - 1) // 3
    quarter_start_month = quarter * 3 + 1
    quarter_start = today.replace(month=quarter_start_month, day=1).strftime("%Y-%m-%d")
    
    today_str = today.strftime("%Y-%m-%d")
    
    # Obtener objetivos guardados o usar defaults
    objetivos_doc = await db.objetivos.find_one({"year": today.year}, {"_id": 0})
    if not objetivos_doc:
        objetivos_doc = {
            "year": today.year,
            "facturacion_anual": 150000,
            "facturacion_mensual": 12500,
            "facturacion_trimestral": 37500,
            "obras_mes": 3,
            "margen_objetivo": 35  # porcentaje
        }
    
    # Facturación año actual
    facturas_year = await db.facturas.find({
        "estado": "cobrada",
        "fecha_emision": {"$gte": year_start}
    }, {"_id": 0}).to_list(1000)
    facturacion_anual = sum(f.get("total", 0) for f in facturas_year)
    
    # Facturación mes actual
    facturas_mes = await db.facturas.find({
        "estado": "cobrada",
        "fecha_emision": {"$gte": month_start}
    }, {"_id": 0}).to_list(1000)
    facturacion_mensual = sum(f.get("total", 0) for f in facturas_mes)
    
    # Facturación trimestre actual
    facturas_trimestre = await db.facturas.find({
        "estado": "cobrada",
        "fecha_emision": {"$gte": quarter_start}
    }, {"_id": 0}).to_list(1000)
    facturacion_trimestral = sum(f.get("total", 0) for f in facturas_trimestre)
    
    # Obras finalizadas este mes
    obras_mes = await db.obras.count_documents({
        "estado": "finalizada",
        "fecha_fin_real": {"$gte": month_start}
    })
    
    # Margen promedio (ingresos - gastos) / ingresos * 100
    gastos_year = await db.gastos.find({
        "fecha": {"$gte": year_start}
    }, {"_id": 0}).to_list(5000)
    total_gastos = sum(g.get("importe", 0) for g in gastos_year)
    margen_real = ((facturacion_anual - total_gastos) / facturacion_anual * 100) if facturacion_anual > 0 else 0
    
    return {
        "objetivos": {
            "facturacion_anual": objetivos_doc.get("facturacion_anual", 150000),
            "facturacion_mensual": objetivos_doc.get("facturacion_mensual", 12500),
            "facturacion_trimestral": objetivos_doc.get("facturacion_trimestral", 37500),
            "obras_mes": objetivos_doc.get("obras_mes", 3),
            "margen_objetivo": objetivos_doc.get("margen_objetivo", 35)
        },
        "progreso": {
            "facturacion_anual": facturacion_anual,
            "facturacion_mensual": facturacion_mensual,
            "facturacion_trimestral": facturacion_trimestral,
            "obras_mes": obras_mes,
            "margen_real": round(margen_real, 1)
        },
        "porcentajes": {
            "anual": round((facturacion_anual / objetivos_doc.get("facturacion_anual", 150000)) * 100, 1),
            "mensual": round((facturacion_mensual / objetivos_doc.get("facturacion_mensual", 12500)) * 100, 1),
            "trimestral": round((facturacion_trimestral / objetivos_doc.get("facturacion_trimestral", 37500)) * 100, 1),
            "obras": round((obras_mes / objetivos_doc.get("obras_mes", 3)) * 100, 1) if objetivos_doc.get("obras_mes", 3) > 0 else 0
        }
    }

class ObjetivosUpdate(BaseModel):
    facturacion_anual: float = 150000
    facturacion_mensual: float = 12500
    facturacion_trimestral: float = 37500
    obras_mes: int = 3
    margen_objetivo: float = 35

@api_router.put("/dashboard/objetivos")
async def update_objetivos(objetivos: ObjetivosUpdate, user: dict = Depends(get_current_user)):
    """Actualiza los objetivos del año actual"""
    today = datetime.now(timezone.utc)
    
    await db.objetivos.update_one(
        {"year": today.year},
        {"$set": {
            "year": today.year,
            **objetivos.model_dump()
        }},
        upsert=True
    )
    
    return {"message": "Objetivos actualizados"}

# ==================== CALCULADORA ROI ====================

class CalculoROI(BaseModel):
    tipo_trabajo: str  # reforma_bano, reforma_cocina, reforma_integral, pintura, fachada, pladur, otros
    metros_cuadrados: float = 0
    coste_materiales: float = 0
    horas_mano_obra: float = 0
    coste_hora: float = 25
    otros_gastos: float = 0  # transporte, alquiler herramientas, etc.
    precio_cliente: float = 0
    margen_deseado: float = 35  # porcentaje

@api_router.post("/calculadora/roi")
async def calcular_roi(datos: CalculoROI, user: dict = Depends(get_current_user)):
    """Calcula el ROI y métricas para un trabajo de reforma"""
    
    # Precios orientativos por m² según tipo de trabajo SERAMA
    precios_mercado = {
        "reforma_bano": {"min": 800, "max": 1500, "medio": 1100},
        "reforma_cocina": {"min": 600, "max": 1200, "medio": 850},
        "reforma_integral": {"min": 500, "max": 900, "medio": 700},
        "pintura": {"min": 12, "max": 25, "medio": 18},
        "fachada": {"min": 35, "max": 60, "medio": 45},
        "pladur": {"min": 25, "max": 50, "medio": 35},
        "albanileria": {"min": 40, "max": 80, "medio": 55},
        "fontaneria": {"min": 0, "max": 0, "medio": 0},  # por trabajo, no m²
        "electricidad": {"min": 0, "max": 0, "medio": 0},
        "otros": {"min": 30, "max": 70, "medio": 50}
    }
    
    # Calcular costes totales
    coste_mano_obra = datos.horas_mano_obra * datos.coste_hora
    coste_total = datos.coste_materiales + coste_mano_obra + datos.otros_gastos
    
    # Si no se proporciona precio cliente, calcularlo con margen deseado
    if datos.precio_cliente <= 0:
        precio_sugerido = coste_total / (1 - datos.margen_deseado / 100)
    else:
        precio_sugerido = datos.precio_cliente
    
    # Calcular métricas
    beneficio_bruto = precio_sugerido - coste_total
    margen_real = (beneficio_bruto / precio_sugerido * 100) if precio_sugerido > 0 else 0
    roi = (beneficio_bruto / coste_total * 100) if coste_total > 0 else 0
    
    # Precio por m² si aplica
    precio_m2 = precio_sugerido / datos.metros_cuadrados if datos.metros_cuadrados > 0 else 0
    coste_m2 = coste_total / datos.metros_cuadrados if datos.metros_cuadrados > 0 else 0
    
    # Comparación con mercado
    ref_mercado = precios_mercado.get(datos.tipo_trabajo, precios_mercado["otros"])
    comparacion_mercado = ""
    if ref_mercado["medio"] > 0 and datos.metros_cuadrados > 0:
        if precio_m2 < ref_mercado["min"]:
            comparacion_mercado = "bajo"
        elif precio_m2 > ref_mercado["max"]:
            comparacion_mercado = "alto"
        else:
            comparacion_mercado = "competitivo"
    
    # Beneficio por hora trabajada
    beneficio_por_hora = beneficio_bruto / datos.horas_mano_obra if datos.horas_mano_obra > 0 else 0
    
    return {
        "resumen": {
            "coste_total": round(coste_total, 2),
            "precio_sugerido": round(precio_sugerido, 2),
            "beneficio_bruto": round(beneficio_bruto, 2),
            "margen_porcentaje": round(margen_real, 1),
            "roi_porcentaje": round(roi, 1)
        },
        "desglose_costes": {
            "materiales": round(datos.coste_materiales, 2),
            "mano_obra": round(coste_mano_obra, 2),
            "otros": round(datos.otros_gastos, 2)
        },
        "metricas_avanzadas": {
            "precio_m2": round(precio_m2, 2),
            "coste_m2": round(coste_m2, 2),
            "beneficio_por_hora": round(beneficio_por_hora, 2),
            "horas_totales": datos.horas_mano_obra
        },
        "comparacion_mercado": {
            "tipo_trabajo": datos.tipo_trabajo,
            "precio_min_mercado": ref_mercado["min"],
            "precio_max_mercado": ref_mercado["max"],
            "precio_medio_mercado": ref_mercado["medio"],
            "tu_precio_m2": round(precio_m2, 2),
            "posicion": comparacion_mercado
        },
        "recomendaciones": generar_recomendaciones_roi(margen_real, roi, comparacion_mercado, beneficio_por_hora)
    }

def generar_recomendaciones_roi(margen, roi, posicion_mercado, beneficio_hora):
    """Genera recomendaciones basadas en los cálculos"""
    recomendaciones = []
    
    if margen < 20:
        recomendaciones.append({
            "tipo": "warning",
            "mensaje": f"Margen bajo ({margen:.1f}%). Considera aumentar el precio o reducir costes."
        })
    elif margen > 50:
        recomendaciones.append({
            "tipo": "info",
            "mensaje": f"Margen muy alto ({margen:.1f}%). Podrías ser más competitivo."
        })
    else:
        recomendaciones.append({
            "tipo": "success",
            "mensaje": f"Margen saludable ({margen:.1f}%). Buen equilibrio precio-coste."
        })
    
    if roi < 30:
        recomendaciones.append({
            "tipo": "warning",
            "mensaje": f"ROI bajo ({roi:.1f}%). El retorno de inversión es limitado."
        })
    elif roi > 100:
        recomendaciones.append({
            "tipo": "success",
            "mensaje": f"ROI excelente ({roi:.1f}%). Gran rentabilidad del proyecto."
        })
    
    if posicion_mercado == "bajo":
        recomendaciones.append({
            "tipo": "warning",
            "mensaje": "Precio por debajo del mercado. Podrías aumentar sin perder competitividad."
        })
    elif posicion_mercado == "alto":
        recomendaciones.append({
            "tipo": "info",
            "mensaje": "Precio por encima del mercado. Asegúrate de ofrecer valor añadido."
        })
    
    if beneficio_hora < 15:
        recomendaciones.append({
            "tipo": "warning",
            "mensaje": f"Beneficio por hora bajo ({beneficio_hora:.1f}€). Evalúa eficiencia del trabajo."
        })
    elif beneficio_hora > 40:
        recomendaciones.append({
            "tipo": "success",
            "mensaje": f"Excelente beneficio por hora ({beneficio_hora:.1f}€)."
        })
    
    return recomendaciones

@api_router.get("/calculadora/precios-referencia")
async def get_precios_referencia(user: dict = Depends(get_current_user)):
    """Obtiene precios de referencia del mercado para diferentes tipos de trabajo"""
    return {
        "tipos_trabajo": [
            {
                "id": "reforma_bano",
                "nombre": "Reforma Baño Completo",
                "unidad": "€/m²",
                "min": 800,
                "max": 1500,
                "medio": 1100,
                "descripcion": "Incluye sanitarios, alicatado, fontanería"
            },
            {
                "id": "reforma_cocina",
                "nombre": "Reforma Cocina",
                "unidad": "€/m²",
                "min": 600,
                "max": 1200,
                "medio": 850,
                "descripcion": "Incluye mobiliario, encimera, electrodomésticos"
            },
            {
                "id": "reforma_integral",
                "nombre": "Reforma Integral Vivienda",
                "unidad": "€/m²",
                "min": 500,
                "max": 900,
                "medio": 700,
                "descripcion": "Reforma completa incluyendo instalaciones"
            },
            {
                "id": "pintura",
                "nombre": "Pintura",
                "unidad": "€/m²",
                "min": 12,
                "max": 25,
                "medio": 18,
                "descripcion": "Pintura interior paredes y techos"
            },
            {
                "id": "fachada",
                "nombre": "Rehabilitación Fachada",
                "unidad": "€/m²",
                "min": 35,
                "max": 60,
                "medio": 45,
                "descripcion": "Reparación, impermeabilización y pintura"
            },
            {
                "id": "pladur",
                "nombre": "Pladur / Tabiques",
                "unidad": "€/m²",
                "min": 25,
                "max": 50,
                "medio": 35,
                "descripcion": "Tabiques, techos, trasdosados"
            },
            {
                "id": "albanileria",
                "nombre": "Albañilería General",
                "unidad": "€/m²",
                "min": 40,
                "max": 80,
                "medio": 55,
                "descripcion": "Trabajos varios de albañilería"
            }
        ],
        "costes_hora_referencia": {
            "oficial_1a": 22,
            "oficial_2a": 18,
            "peon": 14,
            "especialista": 28
        }
    }

# ==================== DOCUMENT CONFIGURATION ROUTES ====================

async def get_document_config() -> DocumentConfig:
    """Get document configuration from database or return defaults"""
    config_doc = await db.document_config.find_one({}, {"_id": 0})
    if config_doc:
        return DocumentConfig(config_doc)
    return DocumentConfig()

@api_router.get("/document-config")
async def get_config(user: dict = Depends(get_current_user)):
    """Get current document configuration"""
    config_doc = await db.document_config.find_one({}, {"_id": 0})
    if not config_doc:
        # Return defaults
        config_doc = DocumentConfigModel().model_dump()
    return config_doc

@api_router.put("/document-config")
async def update_config(config: DocumentConfigModel, user: dict = Depends(get_current_user)):
    """Update document configuration"""
    await db.document_config.update_one(
        {},
        {"$set": config.model_dump()},
        upsert=True
    )
    return {"message": "Configuración actualizada correctamente"}

# ==================== PROFESSIONAL PDF GENERATION ====================

@api_router.get("/presupuestos/{presupuesto_id}/pdf")
async def generate_presupuesto_pdf_endpoint(presupuesto_id: str, user: dict = Depends(get_current_user)):
    """Generate professional quote PDF"""
    presupuesto = await db.presupuestos.find_one({"id": presupuesto_id}, {"_id": 0})
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    
    cliente = await db.clientes.find_one({"id": presupuesto["cliente_id"]}, {"_id": 0})
    config = await get_document_config()
    
    buffer = generate_presupuesto_pdf(presupuesto, cliente, config)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=presupuesto_{presupuesto.get('numero', presupuesto_id)}.pdf"}
    )

@api_router.get("/facturas/{factura_id}/pdf")
async def generate_factura_pdf_endpoint(factura_id: str, user: dict = Depends(get_current_user)):
    """Generate professional invoice PDF"""
    factura = await db.facturas.find_one({"id": factura_id}, {"_id": 0})
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    cliente = await db.clientes.find_one({"id": factura["cliente_id"]}, {"_id": 0})
    config = await get_document_config()
    
    buffer = generate_factura_pdf(factura, cliente, config)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=factura_{factura.get('numero', factura_id)}.pdf"}
    )

# ==================== EXCEL EXPORT ROUTES ====================

def create_excel_header_style():
    return {
        'font': Font(bold=True, color='FFFFFF'),
        'fill': PatternFill(start_color='0F172A', end_color='0F172A', fill_type='solid'),
        'alignment': Alignment(horizontal='center', vertical='center'),
        'border': Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
    }

def apply_header_style(cell):
    style = create_excel_header_style()
    cell.font = style['font']
    cell.fill = style['fill']
    cell.alignment = style['alignment']
    cell.border = style['border']

@api_router.get("/export/clientes")
async def export_clientes_excel(
    user: dict = Depends(get_current_user),
    search: Optional[str] = None
):
    query = {}
    if search:
        query["$or"] = [
            {"nombre": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]
    
    clientes = await db.clientes.find(query, {"_id": 0}).to_list(1000)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Clientes"
    
    headers = ['Nombre', 'Teléfono', 'Email', 'Dirección', 'Notas', 'Fecha Registro']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    for row, cliente in enumerate(clientes, 2):
        ws.cell(row=row, column=1, value=cliente.get('nombre', ''))
        ws.cell(row=row, column=2, value=cliente.get('telefono', ''))
        ws.cell(row=row, column=3, value=cliente.get('email', ''))
        ws.cell(row=row, column=4, value=cliente.get('direccion', ''))
        ws.cell(row=row, column=5, value=cliente.get('notas', ''))
        ws.cell(row=row, column=6, value=cliente.get('created_at', '')[:10] if cliente.get('created_at') else '')
    
    # Add total row
    ws.cell(row=len(clientes) + 3, column=1, value=f"Total: {len(clientes)} clientes")
    
    for col in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=clientes_serama.xlsx"}
    )

@api_router.get("/export/presupuestos")
async def export_presupuestos_excel(
    user: dict = Depends(get_current_user),
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None,
    estado: Optional[str] = None,
    cliente_id: Optional[str] = None
):
    # Build query with filters
    query = {}
    if estado:
        query["estado"] = estado
    if cliente_id:
        query["cliente_id"] = cliente_id
    
    presupuestos = await db.presupuestos.find(query, {"_id": 0}).to_list(1000)
    
    # Filter by date if provided
    if fecha_desde or fecha_hasta:
        filtered = []
        for p in presupuestos:
            created = p.get('created_at', '')[:10] if p.get('created_at') else ''
            if created:
                if fecha_desde and created < fecha_desde:
                    continue
                if fecha_hasta and created > fecha_hasta:
                    continue
            filtered.append(p)
        presupuestos = filtered
    
    clientes = await db.clientes.find({}, {"_id": 0}).to_list(1000)
    clientes_map = {c['id']: c['nombre'] for c in clientes}
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Presupuestos"
    
    headers = ['Número', 'Título', 'Cliente', 'Estado', 'Subtotal (€)', 'IVA (%)', 'Total (€)', 'Validez (días)', 'Fecha']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    total_sum = 0
    for row, p in enumerate(presupuestos, 2):
        ws.cell(row=row, column=1, value=p.get('numero', ''))
        ws.cell(row=row, column=2, value=p.get('titulo', ''))
        ws.cell(row=row, column=3, value=clientes_map.get(p.get('cliente_id'), 'Desconocido'))
        ws.cell(row=row, column=4, value=p.get('estado', '').upper())
        ws.cell(row=row, column=5, value=p.get('subtotal', p.get('total', 0)))
        ws.cell(row=row, column=6, value=p.get('iva_percent', 21))
        ws.cell(row=row, column=7, value=p.get('total', 0))
        ws.cell(row=row, column=8, value=p.get('validez_dias', 30))
        ws.cell(row=row, column=9, value=p.get('created_at', '')[:10] if p.get('created_at') else '')
        total_sum += p.get('total', 0)
    
    # Add totals row
    total_row = len(presupuestos) + 3
    ws.cell(row=total_row, column=1, value=f"Total: {len(presupuestos)} presupuestos")
    ws.cell(row=total_row, column=7, value=total_sum)
    apply_header_style(ws.cell(row=total_row, column=7))
    
    for col in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=presupuestos_serama.xlsx"}
    )

@api_router.get("/export/obras")
async def export_obras_excel(
    user: dict = Depends(get_current_user),
    estado: Optional[str] = None,
    cliente_id: Optional[str] = None,
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None
):
    query = {}
    if estado:
        query["estado"] = estado
    if cliente_id:
        query["cliente_id"] = cliente_id
    
    obras = await db.obras.find(query, {"_id": 0}).to_list(1000)
    
    # Filter by date
    if fecha_desde or fecha_hasta:
        filtered = []
        for o in obras:
            fecha = o.get('fecha_inicio', '')
            if fecha:
                if fecha_desde and fecha < fecha_desde:
                    continue
                if fecha_hasta and fecha > fecha_hasta:
                    continue
            filtered.append(o)
        obras = filtered
    
    clientes = await db.clientes.find({}, {"_id": 0}).to_list(1000)
    clientes_map = {c['id']: c['nombre'] for c in clientes}
    
    # Calculate real expenses for each obra
    gastos_all = await db.gastos.find({}, {"_id": 0}).to_list(5000)
    gastos_por_obra = {}
    for g in gastos_all:
        obra_id = g.get('obra_id')
        if obra_id:
            gastos_por_obra[obra_id] = gastos_por_obra.get(obra_id, 0) + g.get('importe', 0)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Obras"
    
    headers = ['Número', 'Título', 'Cliente', 'Dirección', 'Estado', 'Presupuesto (€)', 'Gastos Reales (€)', 'Margen (€)', 'Fecha Inicio', 'Fecha Fin Prevista']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    total_presupuesto = 0
    total_gastos = 0
    for row, o in enumerate(obras, 2):
        presupuesto = o.get('presupuesto_previsto', 0)
        gastos = gastos_por_obra.get(o.get('id'), 0)
        margen = presupuesto - gastos
        total_presupuesto += presupuesto
        total_gastos += gastos
        
        ws.cell(row=row, column=1, value=o.get('numero', ''))
        ws.cell(row=row, column=2, value=o.get('titulo', ''))
        ws.cell(row=row, column=3, value=clientes_map.get(o.get('cliente_id'), 'Desconocido'))
        ws.cell(row=row, column=4, value=o.get('direccion', ''))
        ws.cell(row=row, column=5, value=o.get('estado', '').upper())
        ws.cell(row=row, column=6, value=presupuesto)
        ws.cell(row=row, column=7, value=gastos)
        ws.cell(row=row, column=8, value=margen)
        ws.cell(row=row, column=9, value=o.get('fecha_inicio', ''))
        ws.cell(row=row, column=10, value=o.get('fecha_fin_prevista', ''))
    
    # Add totals row
    total_row = len(obras) + 3
    ws.cell(row=total_row, column=1, value=f"Total: {len(obras)} obras")
    ws.cell(row=total_row, column=6, value=total_presupuesto)
    ws.cell(row=total_row, column=7, value=total_gastos)
    ws.cell(row=total_row, column=8, value=total_presupuesto - total_gastos)
    
    for col in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=obras_serama.xlsx"}
    )

@api_router.get("/export/facturas")
async def export_facturas_excel(
    user: dict = Depends(get_current_user),
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None,
    estado: Optional[str] = None,
    cliente_id: Optional[str] = None
):
    query = {}
    if estado:
        query["estado"] = estado
    if cliente_id:
        query["cliente_id"] = cliente_id
    
    facturas = await db.facturas.find(query, {"_id": 0}).to_list(1000)
    
    # Filter by date
    if fecha_desde or fecha_hasta:
        filtered = []
        for f in facturas:
            fecha = f.get('fecha_emision', '')
            if fecha:
                if fecha_desde and fecha < fecha_desde:
                    continue
                if fecha_hasta and fecha > fecha_hasta:
                    continue
            filtered.append(f)
        facturas = filtered
    
    clientes = await db.clientes.find({}, {"_id": 0}).to_list(1000)
    clientes_map = {c['id']: c['nombre'] for c in clientes}
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Facturas"
    
    headers = ['Número', 'Concepto', 'Cliente', 'Estado', 'Subtotal (€)', 'IVA (%)', 'Total (€)', 'Fecha Emisión', 'Fecha Vencimiento']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    total_sum = 0
    for row, f in enumerate(facturas, 2):
        ws.cell(row=row, column=1, value=f.get('numero', ''))
        ws.cell(row=row, column=2, value=f.get('concepto', ''))
        ws.cell(row=row, column=3, value=clientes_map.get(f.get('cliente_id'), 'Desconocido'))
        ws.cell(row=row, column=4, value=f.get('estado', '').upper())
        ws.cell(row=row, column=5, value=f.get('subtotal', 0))
        ws.cell(row=row, column=6, value=f.get('iva', 21))
        ws.cell(row=row, column=7, value=f.get('total', 0))
        ws.cell(row=row, column=8, value=f.get('fecha_emision', ''))
        ws.cell(row=row, column=9, value=f.get('fecha_vencimiento', ''))
        total_sum += f.get('total', 0)
    
    # Add totals row
    total_row = len(facturas) + 3
    ws.cell(row=total_row, column=1, value=f"Total: {len(facturas)} facturas")
    ws.cell(row=total_row, column=7, value=total_sum)
    apply_header_style(ws.cell(row=total_row, column=7))
    
    for col in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=facturas_serama.xlsx"}
    )

@api_router.get("/export/gastos")
async def export_gastos_excel(user: dict = Depends(get_current_user)):
    gastos = await db.gastos.find({}, {"_id": 0}).to_list(5000)
    obras = await db.obras.find({}, {"_id": 0}).to_list(1000)
    obras_map = {o['id']: f"{o.get('numero', '')} - {o.get('titulo', '')}" for o in obras}
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Gastos"
    
    headers = ['Fecha', 'Concepto', 'Proveedor', 'Obra', 'Categoría', 'Importe (€)', 'Nº Factura']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    categorias = {'material': 'Material', 'mano_obra': 'Mano de Obra', 'transporte': 'Transporte', 'otros': 'Otros'}
    
    for row, g in enumerate(gastos, 2):
        ws.cell(row=row, column=1, value=g.get('fecha', ''))
        ws.cell(row=row, column=2, value=g.get('concepto', ''))
        ws.cell(row=row, column=3, value=g.get('proveedor', ''))
        ws.cell(row=row, column=4, value=obras_map.get(g.get('obra_id'), 'Sin obra'))
        ws.cell(row=row, column=5, value=categorias.get(g.get('categoria', ''), g.get('categoria', '')))
        ws.cell(row=row, column=6, value=g.get('importe', 0))
        ws.cell(row=row, column=7, value=g.get('factura_proveedor', ''))
    
    for col in ws.columns:
        max_length = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 50)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=gastos_serama.xlsx"}
    )

@api_router.get("/export/informe-completo")
async def export_informe_completo_excel(user: dict = Depends(get_current_user)):
    """Genera un informe Excel completo con todas las entidades"""
    wb = Workbook()
    
    # Cargar todos los datos
    clientes = await db.clientes.find({}, {"_id": 0}).to_list(1000)
    presupuestos = await db.presupuestos.find({}, {"_id": 0}).to_list(1000)
    obras = await db.obras.find({}, {"_id": 0}).to_list(1000)
    facturas = await db.facturas.find({}, {"_id": 0}).to_list(1000)
    gastos = await db.gastos.find({}, {"_id": 0}).to_list(5000)
    pagos = await db.pagos.find({}, {"_id": 0}).to_list(1000)
    
    clientes_map = {c['id']: c['nombre'] for c in clientes}
    obras_map = {o['id']: f"{o.get('numero', '')} - {o.get('titulo', '')}" for o in obras}
    
    # Hoja Resumen
    ws_resumen = wb.active
    ws_resumen.title = "Resumen"
    
    resumen_data = [
        ['INFORME ERP SERAMA', ''],
        ['Fecha de generación', datetime.now().strftime('%d/%m/%Y %H:%M')],
        ['', ''],
        ['MÉTRICAS GENERALES', ''],
        ['Total Clientes', len(clientes)],
        ['Total Presupuestos', len(presupuestos)],
        ['Total Obras', len(obras)],
        ['Total Facturas', len(facturas)],
        ['Total Gastos Registrados', len(gastos)],
        ['', ''],
        ['FINANZAS', ''],
        ['Facturación Total', sum(f.get('total', 0) for f in facturas)],
        ['Facturas Cobradas', sum(f.get('total', 0) for f in facturas if f.get('estado') == 'cobrada')],
        ['Facturas Pendientes', sum(f.get('total', 0) for f in facturas if f.get('estado') in ['pendiente', 'enviada'])],
        ['Gastos Totales', sum(g.get('importe', 0) for g in gastos)],
        ['Pagos Pendientes', sum(p.get('importe', 0) for p in pagos if p.get('estado') == 'pendiente')],
    ]
    
    for row_idx, (label, value) in enumerate(resumen_data, 1):
        ws_resumen.cell(row=row_idx, column=1, value=label)
        if isinstance(value, (int, float)) and row_idx > 10:
            ws_resumen.cell(row=row_idx, column=2, value=f"{value:,.2f} €")
        else:
            ws_resumen.cell(row=row_idx, column=2, value=value)
    
    ws_resumen.column_dimensions['A'].width = 25
    ws_resumen.column_dimensions['B'].width = 20
    
    # Hoja Clientes
    ws_clientes = wb.create_sheet("Clientes")
    headers = ['Nombre', 'Teléfono', 'Email', 'Dirección']
    for col, header in enumerate(headers, 1):
        cell = ws_clientes.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    for row, c in enumerate(clientes, 2):
        ws_clientes.cell(row=row, column=1, value=c.get('nombre', ''))
        ws_clientes.cell(row=row, column=2, value=c.get('telefono', ''))
        ws_clientes.cell(row=row, column=3, value=c.get('email', ''))
        ws_clientes.cell(row=row, column=4, value=c.get('direccion', ''))
    
    # Hoja Obras
    ws_obras = wb.create_sheet("Obras")
    headers = ['Número', 'Título', 'Cliente', 'Estado', 'Presupuesto', 'Gastos', 'Margen']
    for col, header in enumerate(headers, 1):
        cell = ws_obras.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    
    gastos_por_obra = {}
    for g in gastos:
        obra_id = g.get('obra_id')
        if obra_id:
            gastos_por_obra[obra_id] = gastos_por_obra.get(obra_id, 0) + g.get('importe', 0)
    
    for row, o in enumerate(obras, 2):
        presupuesto = o.get('presupuesto_previsto', 0)
        gasto_obra = gastos_por_obra.get(o.get('id'), 0)
        ws_obras.cell(row=row, column=1, value=o.get('numero', ''))
        ws_obras.cell(row=row, column=2, value=o.get('titulo', ''))
        ws_obras.cell(row=row, column=3, value=clientes_map.get(o.get('cliente_id'), ''))
        ws_obras.cell(row=row, column=4, value=o.get('estado', ''))
        ws_obras.cell(row=row, column=5, value=presupuesto)
        ws_obras.cell(row=row, column=6, value=gasto_obra)
        ws_obras.cell(row=row, column=7, value=presupuesto - gasto_obra)
    
    # Hoja Facturas
    ws_facturas = wb.create_sheet("Facturas")
    headers = ['Número', 'Cliente', 'Concepto', 'Estado', 'Total', 'Vencimiento']
    for col, header in enumerate(headers, 1):
        cell = ws_facturas.cell(row=1, column=col, value=header)
        apply_header_style(cell)
    for row, f in enumerate(facturas, 2):
        ws_facturas.cell(row=row, column=1, value=f.get('numero', ''))
        ws_facturas.cell(row=row, column=2, value=clientes_map.get(f.get('cliente_id'), ''))
        ws_facturas.cell(row=row, column=3, value=f.get('concepto', ''))
        ws_facturas.cell(row=row, column=4, value=f.get('estado', ''))
        ws_facturas.cell(row=row, column=5, value=f.get('total', 0))
        ws_facturas.cell(row=row, column=6, value=f.get('fecha_vencimiento', ''))
    
    # Ajustar anchos
    for ws in [ws_clientes, ws_obras, ws_facturas]:
        for col in ws.columns:
            max_length = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 40)
    
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=informe_completo_serama.xlsx"}
    )

# ==================== SEED DATA ROUTE ====================

@api_router.post("/seed-demo-data")
async def seed_demo_data(user: dict = Depends(get_current_user)):
    """Genera datos de ejemplo para demostración"""
    
    # Check if data already exists
    existing_clientes = await db.clientes.count_documents({})
    if existing_clientes > 0:
        return {"message": "Ya existen datos en el sistema", "clientes": existing_clientes}
    
    today = datetime.now(timezone.utc)
    
    # Clientes de ejemplo
    clientes_data = [
        {
            "id": str(uuid.uuid4()),
            "nombre": "María García López",
            "telefono": "612 345 678",
            "email": "maria.garcia@email.com",
            "direccion": "Calle Mayor 45, 3º A, Barcelona",
            "notas": "Cliente recurrente. Prefiere comunicación por WhatsApp.",
            "created_at": (today - timedelta(days=90)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "nombre": "Carlos Rodríguez Martín",
            "telefono": "634 567 890",
            "email": "carlos.rodriguez@gmail.com",
            "direccion": "Avda. Diagonal 234, 5º B, Barcelona",
            "notas": "Inversor inmobiliario. Tiene 3 pisos para reformar.",
            "created_at": (today - timedelta(days=60)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "nombre": "Ana Martínez Sánchez",
            "telefono": "656 789 012",
            "email": "ana.martinez@outlook.es",
            "direccion": "Calle Aragón 156, 2º, Barcelona",
            "notas": "Recomendada por María García.",
            "created_at": (today - timedelta(days=30)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "nombre": "Comunidad Vecinos Eixample",
            "telefono": "933 456 789",
            "email": "comunidad.eixample@fincas.com",
            "direccion": "Calle Valencia 89, Barcelona",
            "notas": "Comunidad de 24 vecinos. Contactar con el administrador Sr. Pérez.",
            "created_at": (today - timedelta(days=15)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "nombre": "Restaurant La Catalana",
            "telefono": "932 345 678",
            "email": "gerencia@lacatalana.es",
            "direccion": "Rambla Catalunya 78, Barcelona",
            "notas": "Local comercial. Obras preferiblemente de noche.",
            "created_at": (today - timedelta(days=5)).isoformat()
        }
    ]
    
    for c in clientes_data:
        await db.clientes.insert_one(c)
    
    # Presupuestos de ejemplo
    presupuestos_data = [
        {
            "id": str(uuid.uuid4()),
            "numero": "PRE-2025-0001",
            "cliente_id": clientes_data[0]["id"],
            "titulo": "Reforma integral baño principal",
            "descripcion": "Reforma completa del baño principal incluyendo cambio de sanitarios, alicatado y fontanería.",
            "items": [
                {"descripcion": "Demolición y retirada", "cantidad": 1, "precio_unitario": 450},
                {"descripcion": "Fontanería completa", "cantidad": 1, "precio_unitario": 1200},
                {"descripcion": "Alicatado suelo y paredes", "cantidad": 18, "precio_unitario": 65},
                {"descripcion": "Sanitarios (inodoro, lavabo, plato ducha)", "cantidad": 1, "precio_unitario": 1800},
                {"descripcion": "Mampara de cristal", "cantidad": 1, "precio_unitario": 650}
            ],
            "total": 5270,
            "estado": "aceptado",
            "version": 1,
            "validez_dias": 30,
            "notas": "Incluye 2 años de garantía.",
            "created_at": (today - timedelta(days=45)).isoformat(),
            "updated_at": (today - timedelta(days=40)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "PRE-2025-0002",
            "cliente_id": clientes_data[1]["id"],
            "titulo": "Reforma cocina piso Diagonal",
            "descripcion": "Reforma de cocina con cambio de mobiliario, encimera y electrodomésticos.",
            "items": [
                {"descripcion": "Demolición cocina existente", "cantidad": 1, "precio_unitario": 600},
                {"descripcion": "Instalación eléctrica", "cantidad": 1, "precio_unitario": 800},
                {"descripcion": "Fontanería", "cantidad": 1, "precio_unitario": 500},
                {"descripcion": "Mobiliario cocina a medida", "cantidad": 1, "precio_unitario": 4500},
                {"descripcion": "Encimera silestone", "cantidad": 3.5, "precio_unitario": 350},
                {"descripcion": "Alicatado", "cantidad": 12, "precio_unitario": 55}
            ],
            "total": 8285,
            "estado": "aceptado",
            "version": 2,
            "validez_dias": 30,
            "notas": "Segunda versión tras ajuste de mobiliario.",
            "created_at": (today - timedelta(days=30)).isoformat(),
            "updated_at": (today - timedelta(days=25)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "PRE-2025-0003",
            "cliente_id": clientes_data[2]["id"],
            "titulo": "Pintura integral piso",
            "descripcion": "Pintura de todas las estancias del piso (90m²).",
            "items": [
                {"descripcion": "Preparación superficies", "cantidad": 90, "precio_unitario": 4},
                {"descripcion": "Pintura plástica paredes (2 manos)", "cantidad": 90, "precio_unitario": 8},
                {"descripcion": "Pintura techos", "cantidad": 90, "precio_unitario": 6},
                {"descripcion": "Lacado puertas (6 uds)", "cantidad": 6, "precio_unitario": 85}
            ],
            "total": 2130,
            "estado": "enviado",
            "version": 1,
            "validez_dias": 15,
            "notas": "",
            "created_at": (today - timedelta(days=10)).isoformat(),
            "updated_at": (today - timedelta(days=10)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "PRE-2025-0004",
            "cliente_id": clientes_data[3]["id"],
            "titulo": "Rehabilitación fachada edificio",
            "descripcion": "Rehabilitación completa de fachada con andamios, reparación de grietas y pintura.",
            "items": [
                {"descripcion": "Montaje/desmontaje andamios", "cantidad": 1, "precio_unitario": 4500},
                {"descripcion": "Reparación grietas y desperfectos", "cantidad": 1, "precio_unitario": 3200},
                {"descripcion": "Pintura fachada (450m²)", "cantidad": 450, "precio_unitario": 18},
                {"descripcion": "Impermeabilización cornisas", "cantidad": 1, "precio_unitario": 1800}
            ],
            "total": 17600,
            "estado": "enviado",
            "version": 1,
            "validez_dias": 30,
            "notas": "Pendiente de aprobación en junta de vecinos.",
            "created_at": (today - timedelta(days=5)).isoformat(),
            "updated_at": (today - timedelta(days=5)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "PRE-2025-0005",
            "cliente_id": clientes_data[4]["id"],
            "titulo": "Reforma aseos restaurante",
            "descripcion": "Reforma de aseos públicos del restaurante.",
            "items": [
                {"descripcion": "Demolición y preparación", "cantidad": 1, "precio_unitario": 800},
                {"descripcion": "Fontanería", "cantidad": 1, "precio_unitario": 1500},
                {"descripcion": "Alicatado", "cantidad": 35, "precio_unitario": 55},
                {"descripcion": "Sanitarios comerciales", "cantidad": 1, "precio_unitario": 2200},
                {"descripcion": "Instalación eléctrica", "cantidad": 1, "precio_unitario": 600}
            ],
            "total": 7025,
            "estado": "borrador",
            "version": 1,
            "validez_dias": 20,
            "notas": "Trabajos nocturnos (22h-06h).",
            "created_at": today.isoformat(),
            "updated_at": today.isoformat()
        }
    ]
    
    for p in presupuestos_data:
        await db.presupuestos.insert_one(p)
    
    # Obras de ejemplo (basadas en presupuestos aceptados)
    obras_data = [
        {
            "id": str(uuid.uuid4()),
            "numero": "OBR-2025-0001",
            "cliente_id": clientes_data[0]["id"],
            "presupuesto_id": presupuestos_data[0]["id"],
            "titulo": "Reforma baño María García",
            "direccion": "Calle Mayor 45, 3º A, Barcelona",
            "descripcion": "Reforma integral del baño principal.",
            "fecha_inicio": (today - timedelta(days=35)).strftime("%Y-%m-%d"),
            "fecha_fin_prevista": (today - timedelta(days=14)).strftime("%Y-%m-%d"),
            "fecha_fin_real": (today - timedelta(days=12)).strftime("%Y-%m-%d"),
            "estado": "finalizada",
            "presupuesto_previsto": 5270,
            "notas": "Obra completada satisfactoriamente.",
            "created_at": (today - timedelta(days=35)).isoformat(),
            "updated_at": (today - timedelta(days=12)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "OBR-2025-0002",
            "cliente_id": clientes_data[1]["id"],
            "presupuesto_id": presupuestos_data[1]["id"],
            "titulo": "Reforma cocina Diagonal",
            "direccion": "Avda. Diagonal 234, 5º B, Barcelona",
            "descripcion": "Reforma completa de cocina.",
            "fecha_inicio": (today - timedelta(days=20)).strftime("%Y-%m-%d"),
            "fecha_fin_prevista": (today + timedelta(days=10)).strftime("%Y-%m-%d"),
            "estado": "en_curso",
            "presupuesto_previsto": 8285,
            "notas": "En progreso. Mobiliario llegará el viernes.",
            "created_at": (today - timedelta(days=20)).isoformat(),
            "updated_at": (today - timedelta(days=2)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "OBR-2025-0003",
            "cliente_id": clientes_data[1]["id"],
            "titulo": "Pintura piso Gracia",
            "direccion": "Calle Verdi 34, 1º, Barcelona",
            "descripcion": "Pintura completa de piso de 75m².",
            "fecha_inicio": (today - timedelta(days=5)).strftime("%Y-%m-%d"),
            "fecha_fin_prevista": (today + timedelta(days=3)).strftime("%Y-%m-%d"),
            "estado": "en_curso",
            "presupuesto_previsto": 1800,
            "notas": "Segundo piso del mismo cliente.",
            "created_at": (today - timedelta(days=5)).isoformat(),
            "updated_at": (today - timedelta(days=1)).isoformat()
        }
    ]
    
    for o in obras_data:
        await db.obras.insert_one(o)
    
    # Gastos de ejemplo
    gastos_data = [
        # Gastos obra 1 (baño finalizado)
        {"id": str(uuid.uuid4()), "obra_id": obras_data[0]["id"], "proveedor": "Roca Sanitarios", "concepto": "Sanitarios completos", "importe": 1450, "fecha": (today - timedelta(days=30)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "ROCA-2025-1234", "created_at": (today - timedelta(days=30)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[0]["id"], "proveedor": "Porcelanosa", "concepto": "Azulejos y pavimento", "importe": 890, "fecha": (today - timedelta(days=28)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "POR-45678", "created_at": (today - timedelta(days=28)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[0]["id"], "proveedor": "Fontanería Pérez", "concepto": "Material fontanería", "importe": 320, "fecha": (today - timedelta(days=25)).strftime("%Y-%m-%d"), "categoria": "material", "created_at": (today - timedelta(days=25)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[0]["id"], "proveedor": "Operario Juan", "concepto": "Mano de obra fontanería", "importe": 600, "fecha": (today - timedelta(days=20)).strftime("%Y-%m-%d"), "categoria": "mano_obra", "created_at": (today - timedelta(days=20)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[0]["id"], "proveedor": "Cristalería Moderna", "concepto": "Mampara ducha", "importe": 520, "fecha": (today - timedelta(days=15)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "CM-2025-089", "created_at": (today - timedelta(days=15)).isoformat()},
        
        # Gastos obra 2 (cocina en curso)
        {"id": str(uuid.uuid4()), "obra_id": obras_data[1]["id"], "proveedor": "Contenedores BCN", "concepto": "Contenedor escombros", "importe": 180, "fecha": (today - timedelta(days=18)).strftime("%Y-%m-%d"), "categoria": "transporte", "created_at": (today - timedelta(days=18)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[1]["id"], "proveedor": "Electricidad Rápida", "concepto": "Material eléctrico", "importe": 340, "fecha": (today - timedelta(days=15)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "ER-7890", "created_at": (today - timedelta(days=15)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[1]["id"], "proveedor": "Cocinas Modernas SL", "concepto": "Anticipo mobiliario cocina", "importe": 2250, "fecha": (today - timedelta(days=12)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "CMOD-2025-456", "created_at": (today - timedelta(days=12)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[1]["id"], "proveedor": "Operario Miguel", "concepto": "Jornales demolición y albañilería", "importe": 720, "fecha": (today - timedelta(days=10)).strftime("%Y-%m-%d"), "categoria": "mano_obra", "created_at": (today - timedelta(days=10)).isoformat()},
        
        # Gastos obra 3 (pintura)
        {"id": str(uuid.uuid4()), "obra_id": obras_data[2]["id"], "proveedor": "Pinturas Titan", "concepto": "Pintura plástica y esmalte", "importe": 285, "fecha": (today - timedelta(days=4)).strftime("%Y-%m-%d"), "categoria": "material", "factura_proveedor": "TITAN-34521", "created_at": (today - timedelta(days=4)).isoformat()},
        {"id": str(uuid.uuid4()), "obra_id": obras_data[2]["id"], "proveedor": "Ferretería Central", "concepto": "Rodillos, brochas, cinta", "importe": 65, "fecha": (today - timedelta(days=4)).strftime("%Y-%m-%d"), "categoria": "material", "created_at": (today - timedelta(days=4)).isoformat()},
    ]
    
    for g in gastos_data:
        await db.gastos.insert_one(g)
    
    # Facturas de ejemplo
    facturas_data = [
        {
            "id": str(uuid.uuid4()),
            "numero": "FAC-2025-0001",
            "obra_id": obras_data[0]["id"],
            "cliente_id": clientes_data[0]["id"],
            "concepto": "Reforma integral baño - Calle Mayor 45",
            "items": [
                {"descripcion": "Reforma baño según presupuesto PRE-2025-0001", "cantidad": 1, "precio_unitario": 5270}
            ],
            "subtotal": 5270,
            "iva": 21,
            "total": 6376.70,
            "estado": "cobrada",
            "fecha_emision": (today - timedelta(days=10)).strftime("%Y-%m-%d"),
            "fecha_vencimiento": (today + timedelta(days=20)).strftime("%Y-%m-%d"),
            "notas": "",
            "created_at": (today - timedelta(days=10)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "FAC-2025-0002",
            "obra_id": obras_data[1]["id"],
            "cliente_id": clientes_data[1]["id"],
            "concepto": "Anticipo 50% - Reforma cocina Diagonal",
            "items": [
                {"descripcion": "Anticipo 50% obra cocina según PRE-2025-0002", "cantidad": 1, "precio_unitario": 4142.50}
            ],
            "subtotal": 4142.50,
            "iva": 21,
            "total": 5012.43,
            "estado": "cobrada",
            "fecha_emision": (today - timedelta(days=18)).strftime("%Y-%m-%d"),
            "fecha_vencimiento": (today - timedelta(days=3)).strftime("%Y-%m-%d"),
            "notas": "Primer pago de dos.",
            "created_at": (today - timedelta(days=18)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "numero": "FAC-2025-0003",
            "obra_id": obras_data[2]["id"],
            "cliente_id": clientes_data[1]["id"],
            "concepto": "Pintura piso Verdi 34",
            "items": [
                {"descripcion": "Pintura completa piso 75m²", "cantidad": 1, "precio_unitario": 1800}
            ],
            "subtotal": 1800,
            "iva": 21,
            "total": 2178,
            "estado": "enviada",
            "fecha_emision": (today - timedelta(days=2)).strftime("%Y-%m-%d"),
            "fecha_vencimiento": (today + timedelta(days=28)).strftime("%Y-%m-%d"),
            "notas": "",
            "created_at": (today - timedelta(days=2)).isoformat()
        }
    ]
    
    for f in facturas_data:
        await db.facturas.insert_one(f)
    
    # Pagos a proveedores
    pagos_data = [
        {
            "id": str(uuid.uuid4()),
            "proveedor": "Cocinas Modernas SL",
            "concepto": "Resto mobiliario cocina Diagonal",
            "importe": 2250,
            "fecha_vencimiento": (today + timedelta(days=5)).strftime("%Y-%m-%d"),
            "estado": "pendiente",
            "obra_id": obras_data[1]["id"],
            "notas": "Pagar al recibir mobiliario.",
            "created_at": (today - timedelta(days=12)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "proveedor": "Pinturas Titan",
            "concepto": "Factura pintura febrero",
            "importe": 285,
            "fecha_vencimiento": (today + timedelta(days=25)).strftime("%Y-%m-%d"),
            "estado": "pendiente",
            "obra_id": obras_data[2]["id"],
            "created_at": (today - timedelta(days=4)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "proveedor": "Roca Sanitarios",
            "concepto": "Factura sanitarios baño Mayor 45",
            "importe": 1450,
            "fecha_vencimiento": (today - timedelta(days=5)).strftime("%Y-%m-%d"),
            "fecha_pago": (today - timedelta(days=6)).strftime("%Y-%m-%d"),
            "estado": "pagado",
            "obra_id": obras_data[0]["id"],
            "created_at": (today - timedelta(days=30)).isoformat()
        }
    ]
    
    for p in pagos_data:
        await db.pagos.insert_one(p)
    
    # Incidencias de ejemplo
    incidencias_data = [
        {
            "id": str(uuid.uuid4()),
            "obra_id": obras_data[1]["id"],
            "titulo": "Retraso entrega mobiliario",
            "descripcion": "El proveedor de cocinas ha comunicado retraso de 3 días en la entrega del mobiliario por falta de stock de tiradores.",
            "gravedad": "media",
            "estado": "en_proceso",
            "resolucion": "",
            "created_at": (today - timedelta(days=3)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "obra_id": obras_data[0]["id"],
            "titulo": "Fuga detectada en conexión",
            "descripcion": "La cliente reportó una pequeña fuga en la conexión del lavabo 5 días después de finalizar la obra.",
            "gravedad": "alta",
            "estado": "resuelta",
            "resolucion": "Se acudió el mismo día y se reparó la junta defectuosa. Sin coste para el cliente por garantía.",
            "fecha_resolucion": (today - timedelta(days=5)).strftime("%Y-%m-%d"),
            "created_at": (today - timedelta(days=7)).isoformat()
        }
    ]
    
    for i in incidencias_data:
        await db.incidencias.insert_one(i)
    
    # Pendientes de ejemplo
    pendientes_data = [
        {
            "id": str(uuid.uuid4()),
            "titulo": "Llamar a Carlos para confirmar fecha fin cocina",
            "descripcion": "Confirmar si el viernes 10 le viene bien la entrega de llaves.",
            "obra_id": obras_data[1]["id"],
            "prioridad": "alta",
            "fecha_limite": (today + timedelta(days=2)).strftime("%Y-%m-%d"),
            "completado": False,
            "created_at": today.isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "titulo": "Comprar cinta de carrocero",
            "descripcion": "Para la obra de pintura en Verdi.",
            "obra_id": obras_data[2]["id"],
            "prioridad": "media",
            "fecha_limite": today.strftime("%Y-%m-%d"),
            "completado": False,
            "created_at": (today - timedelta(days=1)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "titulo": "Enviar presupuesto fachada a comunidad",
            "descripcion": "Enviar por email antes de la junta del jueves.",
            "prioridad": "alta",
            "fecha_limite": (today + timedelta(days=1)).strftime("%Y-%m-%d"),
            "completado": False,
            "created_at": (today - timedelta(days=2)).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "titulo": "Revisar presupuesto restaurante",
            "descripcion": "Ajustar precios y finalizar borrador.",
            "prioridad": "media",
            "fecha_limite": (today + timedelta(days=3)).strftime("%Y-%m-%d"),
            "completado": False,
            "created_at": today.isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "titulo": "Cobrar factura María García",
            "descripcion": "",
            "prioridad": "baja",
            "completado": True,
            "created_at": (today - timedelta(days=10)).isoformat()
        }
    ]
    
    for t in pendientes_data:
        await db.pendientes.insert_one(t)
    
    return {
        "message": "Datos de demostración creados exitosamente",
        "resumen": {
            "clientes": len(clientes_data),
            "presupuestos": len(presupuestos_data),
            "obras": len(obras_data),
            "gastos": len(gastos_data),
            "facturas": len(facturas_data),
            "pagos": len(pagos_data),
            "incidencias": len(incidencias_data),
            "pendientes": len(pendientes_data)
        }
    }

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
