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
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import cm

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
    items: List[dict] = []  # [{descripcion, cantidad, precio_unitario}]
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

# ==================== PDF GENERATION ====================

@api_router.get("/presupuestos/{presupuesto_id}/pdf")
async def generate_presupuesto_pdf(presupuesto_id: str, user: dict = Depends(get_current_user)):
    presupuesto = await db.presupuestos.find_one({"id": presupuesto_id}, {"_id": 0})
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    
    cliente = await db.clientes.find_one({"id": presupuesto["cliente_id"]}, {"_id": 0})
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, spaceAfter=20)
    normal_style = styles['Normal']
    
    elements = []
    
    # Header
    elements.append(Paragraph("SERAMA - Presupuesto", title_style))
    elements.append(Paragraph(f"<b>Número:</b> {presupuesto.get('numero', '')}", normal_style))
    elements.append(Paragraph(f"<b>Fecha:</b> {presupuesto.get('created_at', '')[:10]}", normal_style))
    elements.append(Paragraph(f"<b>Validez:</b> {presupuesto.get('validez_dias', 30)} días", normal_style))
    elements.append(Spacer(1, 20))
    
    # Cliente
    if cliente:
        elements.append(Paragraph("<b>Cliente:</b>", normal_style))
        elements.append(Paragraph(f"{cliente.get('nombre', '')}", normal_style))
        if cliente.get('direccion'):
            elements.append(Paragraph(f"{cliente.get('direccion')}", normal_style))
        if cliente.get('telefono'):
            elements.append(Paragraph(f"Tel: {cliente.get('telefono')}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Descripción
    elements.append(Paragraph(f"<b>Concepto:</b> {presupuesto.get('titulo', '')}", normal_style))
    if presupuesto.get('descripcion'):
        elements.append(Paragraph(presupuesto.get('descripcion'), normal_style))
    elements.append(Spacer(1, 20))
    
    # Items
    if presupuesto.get('items'):
        data = [['Descripción', 'Cantidad', 'Precio Unit.', 'Total']]
        for item in presupuesto['items']:
            total_item = item.get('cantidad', 1) * item.get('precio_unitario', 0)
            data.append([
                item.get('descripcion', ''),
                str(item.get('cantidad', 1)),
                f"{item.get('precio_unitario', 0):.2f} €",
                f"{total_item:.2f} €"
            ])
        
        table = Table(data, colWidths=[8*cm, 2*cm, 3*cm, 3*cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0'))
        ]))
        elements.append(table)
    
    elements.append(Spacer(1, 20))
    elements.append(Paragraph(f"<b>TOTAL: {presupuesto.get('total', 0):.2f} €</b>", title_style))
    
    if presupuesto.get('notas'):
        elements.append(Spacer(1, 20))
        elements.append(Paragraph(f"<b>Notas:</b> {presupuesto.get('notas')}", normal_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=presupuesto_{presupuesto.get('numero', presupuesto_id)}.pdf"}
    )

@api_router.get("/facturas/{factura_id}/pdf")
async def generate_factura_pdf(factura_id: str, user: dict = Depends(get_current_user)):
    factura = await db.facturas.find_one({"id": factura_id}, {"_id": 0})
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    cliente = await db.clientes.find_one({"id": factura["cliente_id"]}, {"_id": 0})
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, spaceAfter=20)
    normal_style = styles['Normal']
    
    elements = []
    
    # Header
    elements.append(Paragraph("SERAMA - Factura", title_style))
    elements.append(Paragraph(f"<b>Número:</b> {factura.get('numero', '')}", normal_style))
    elements.append(Paragraph(f"<b>Fecha emisión:</b> {factura.get('fecha_emision', '')}", normal_style))
    elements.append(Paragraph(f"<b>Fecha vencimiento:</b> {factura.get('fecha_vencimiento', '')}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Cliente
    if cliente:
        elements.append(Paragraph("<b>Cliente:</b>", normal_style))
        elements.append(Paragraph(f"{cliente.get('nombre', '')}", normal_style))
        if cliente.get('direccion'):
            elements.append(Paragraph(f"{cliente.get('direccion')}", normal_style))
        if cliente.get('telefono'):
            elements.append(Paragraph(f"Tel: {cliente.get('telefono')}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Concepto
    elements.append(Paragraph(f"<b>Concepto:</b> {factura.get('concepto', '')}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Items
    if factura.get('items'):
        data = [['Descripción', 'Cantidad', 'Precio Unit.', 'Total']]
        for item in factura['items']:
            total_item = item.get('cantidad', 1) * item.get('precio_unitario', 0)
            data.append([
                item.get('descripcion', ''),
                str(item.get('cantidad', 1)),
                f"{item.get('precio_unitario', 0):.2f} €",
                f"{total_item:.2f} €"
            ])
        
        table = Table(data, colWidths=[8*cm, 2*cm, 3*cm, 3*cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0'))
        ]))
        elements.append(table)
    
    elements.append(Spacer(1, 20))
    
    # Totales
    elements.append(Paragraph(f"<b>Subtotal:</b> {factura.get('subtotal', 0):.2f} €", normal_style))
    elements.append(Paragraph(f"<b>IVA ({factura.get('iva', 21)}%):</b> {factura.get('subtotal', 0) * factura.get('iva', 21) / 100:.2f} €", normal_style))
    elements.append(Paragraph(f"<b>TOTAL: {factura.get('total', 0):.2f} €</b>", title_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=factura_{factura.get('numero', factura_id)}.pdf"}
    )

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
