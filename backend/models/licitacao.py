from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

class Licitacao(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    medicamento: str
    principio_ativo: Optional[str] = None
    estado: str  # UF
    status: str  # Em Licitação, Contratado, Fornecimento Judicial, etc
    orgao_licitante: str
    modalidade: str  # Pregão Eletrônico, Dispensa, Inexigibilidade
    numero_processo: str
    data_referencia: datetime
    link_origem: str
    tags: List[str] = []  # alto_custo, importado, judicial
    is_mock: bool = False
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
    link_origem: str
    tags: List[str] = []
    is_mock: bool = False

class SearchQuery(BaseModel):
    medicamento: Optional[str] = None
    estado: Optional[str] = None
    tags: Optional[List[str]] = None
    apenas_reais: bool = False
