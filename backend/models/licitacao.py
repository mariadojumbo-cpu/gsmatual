from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

class Licitacao(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    medicamento: str
    principio_ativo: Optional[str] = None
    estado: str  # UF
    status: str  # Em Licitação, Contratado, Fornecimento Judicial, FUTURA
    orgao_licitante: str
    modalidade: str  # Pregão Eletrônico, Dispensa, Inexigibilidade
    numero_processo: str
    data_referencia: datetime
    data_abertura: Optional[datetime] = None  # NOVO: Data de abertura/limite proposta
    link_origem: str
    link_documento: Optional[str] = None  # NOVO: Link direto para PDF
    tags: List[str] = []  # alto_custo, importado, judicial
    is_mock: bool = False
    fonte: str = 'estadual'  # NOVO: 'estadual' ou 'PNCP'
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class LicitacaoCreate(BaseModel):
    medicamento: str
    principio_ativo: Optional[str] = None
    estado: str
    status: str
    orgao_licitante: str
    modalidade: str
    numero_processo: str
    data_referencia: datetime
    data_abertura: Optional[datetime] = None
    link_origem: str
    link_documento: Optional[str] = None
    tags: List[str] = []
    is_mock: bool = False
    fonte: str = 'estadual'

class SearchQuery(BaseModel):
    medicamento: Optional[str] = None
    estado: Optional[str] = None
    tags: Optional[List[str]] = None
    apenas_reais: bool = False
    apenas_futuras: bool = False  # Filtrar apenas licitações futuras
    lista_id: Optional[str] = None  # NOVO: Filtrar por lista customizada
