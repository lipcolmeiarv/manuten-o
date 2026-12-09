"""Implementação concreta do repositório de pedidos em SQLite (Ticket #107)."""

from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from typing import Iterator, List, Optional

from sgl.domain.excecoes import PedidoDuplicadoError, PedidoNaoEncontradoError
from sgl.domain.modelos import (
    Carga,
    Cliente,
    Endereco,
    OrcamentoFrete,
    Pedido,
    StatusPedido,
)
from sgl.domain.repositorios import PedidoRepository


_DDL_TABELA_PEDIDOS = """
CREATE TABLE IF NOT EXISTS pedidos (
    id_pedido TEXT PRIMARY KEY,
    cliente_nome TEXT NOT NULL,
    cliente_cpf TEXT NOT NULL,
    cliente_email TEXT NOT NULL,
    cliente_vip INTEGER NOT NULL,
    origem_rua TEXT NOT NULL,
    origem_cidade TEXT NOT NULL,
    origem_estado TEXT NOT NULL,
    origem_cep TEXT NOT NULL,
    destino_rua TEXT NOT NULL,
    destino_cidade TEXT NOT NULL,
    destino_estado TEXT NOT NULL,
    destino_cep TEXT NOT NULL,
    peso_kg REAL NOT NULL,
    distancia_km REAL NOT NULL,
    tipo_carga TEXT NOT NULL,
    modalidade TEXT NOT NULL,
    valor_declarado REAL NOT NULL,
    valor_frete REAL NOT NULL,
    imposto REAL NOT NULL,
    seguro REAL NOT NULL,
    desconto REAL NOT NULL,
    total REAL NOT NULL,
    prazo_dias_uteis INTEGER NOT NULL,
    status TEXT NOT NULL,
    data_criacao TEXT NOT NULL
)
"""


class SqlitePedidoRepository(PedidoRepository):
    """Persistência durável em SQLite com queries parametrizadas."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        destino = db_path or os.environ.get("SGL_DB_PATH") or "data/sgl.db"
        self._em_memoria = str(destino) == ":memory:"
        self._db_path = ":memory:" if self._em_memoria else Path(destino)
        self._conn_memoria: Optional[sqlite3.Connection] = None

        if not self._em_memoria:
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        else:
            self._conn_memoria = sqlite3.connect(":memory:")

        self._inicializar_esquema()

    @contextmanager
    def _conexao_transacional(self) -> Iterator[sqlite3.Connection]:
        """Fornece conexão SQLite com commit/rollback automático."""
        if self._em_memoria:
            assert self._conn_memoria is not None
            conn = self._conn_memoria
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        else:
            conn = sqlite3.connect(str(self._db_path))
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _inicializar_esquema(self) -> None:
        with self._conexao_transacional() as conn:
            conn.execute(_DDL_TABELA_PEDIDOS)

    def fechar(self) -> None:
        """Fecha a conexão persistente quando operando em memória."""
        if self._conn_memoria is not None:
            self._conn_memoria.close()
            self._conn_memoria = None

    def salvar(self, pedido: Pedido) -> None:
        sql = """
        INSERT INTO pedidos (
            id_pedido, cliente_nome, cliente_cpf, cliente_email, cliente_vip,
            origem_rua, origem_cidade, origem_estado, origem_cep,
            destino_rua, destino_cidade, destino_estado, destino_cep,
            peso_kg, distancia_km, tipo_carga, modalidade, valor_declarado,
            valor_frete, imposto, seguro, desconto, total, prazo_dias_uteis,
            status, data_criacao
        ) VALUES (
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?, ?
        )
        """
        parametros = (
            str(pedido.id_pedido),
            pedido.cliente.nome,
            pedido.cliente.cpf,
            pedido.cliente.email,
            int(pedido.cliente.vip),
            pedido.origem.rua,
            pedido.origem.cidade,
            pedido.origem.estado,
            pedido.origem.cep,
            pedido.destino.rua,
            pedido.destino.cidade,
            pedido.destino.estado,
            pedido.destino.cep,
            pedido.carga.peso_kg,
            pedido.carga.distancia_km,
            pedido.carga.tipo_carga,
            pedido.carga.modalidade,
            pedido.carga.valor_declarado,
            pedido.orcamento.valor_frete,
            pedido.orcamento.imposto,
            pedido.orcamento.seguro,
            pedido.orcamento.desconto,
            pedido.orcamento.total,
            pedido.orcamento.prazo_dias_uteis,
            pedido.status.value,
            pedido.data_criacao,
        )
        try:
            with self._conexao_transacional() as conn:
                conn.execute(sql, parametros)
        except sqlite3.IntegrityError as exc:
            raise PedidoDuplicadoError(
                f"Pedido '{pedido.id_pedido}' já está cadastrado."
            ) from exc

    def buscar_por_id(self, id_pedido: object) -> Optional[Pedido]:
        sql = "SELECT * FROM pedidos WHERE id_pedido = ?"
        with self._conexao_transacional() as conn:
            conn.row_factory = sqlite3.Row
            linha = conn.execute(sql, (str(id_pedido),)).fetchone()
        if linha is None:
            return None
        return self._linha_para_pedido(linha)

    def listar_todos(self) -> List[Pedido]:
        sql = "SELECT * FROM pedidos ORDER BY rowid ASC"
        with self._conexao_transacional() as conn:
            conn.row_factory = sqlite3.Row
            linhas = conn.execute(sql).fetchall()
        return [self._linha_para_pedido(linha) for linha in linhas]

    def atualizar_status(
        self, id_pedido: object, novo_status: StatusPedido
    ) -> None:
        sql = "UPDATE pedidos SET status = ? WHERE id_pedido = ?"
        with self._conexao_transacional() as conn:
            cursor = conn.execute(sql, (novo_status.value, str(id_pedido)))
            if cursor.rowcount == 0:
                raise PedidoNaoEncontradoError(
                    f"Pedido '{id_pedido}' não encontrado."
                )

    def calcular_total_faturado(self) -> float:
        sql = (
            "SELECT COALESCE(ROUND(SUM(total), 2), 0.0) AS total "
            "FROM pedidos WHERE status != ?"
        )
        with self._conexao_transacional() as conn:
            linha = conn.execute(
                sql, (StatusPedido.CANCELADO.value,)
            ).fetchone()
        return float(linha[0]) if linha else 0.0

    @staticmethod
    def _linha_para_pedido(linha: sqlite3.Row) -> Pedido:
        cliente = Cliente(
            nome=linha["cliente_nome"],
            cpf=linha["cliente_cpf"],
            email=linha["cliente_email"],
            vip=bool(linha["cliente_vip"]),
        )
        origem = Endereco(
            rua=linha["origem_rua"],
            cidade=linha["origem_cidade"],
            estado=linha["origem_estado"],
            cep=linha["origem_cep"],
        )
        destino = Endereco(
            rua=linha["destino_rua"],
            cidade=linha["destino_cidade"],
            estado=linha["destino_estado"],
            cep=linha["destino_cep"],
        )
        carga = Carga(
            peso_kg=linha["peso_kg"],
            distancia_km=linha["distancia_km"],
            tipo_carga=linha["tipo_carga"],
            modalidade=linha["modalidade"],
            valor_declarado=linha["valor_declarado"],
        )
        orcamento = OrcamentoFrete(
            modalidade=linha["modalidade"],
            valor_frete=linha["valor_frete"],
            imposto=linha["imposto"],
            seguro=linha["seguro"],
            desconto=linha["desconto"],
            total=linha["total"],
            prazo_dias_uteis=linha["prazo_dias_uteis"],
        )
        return Pedido(
            id_pedido=linha["id_pedido"],
            cliente=cliente,
            origem=origem,
            destino=destino,
            carga=carga,
            orcamento=orcamento,
            status=StatusPedido(linha["status"]),
            data_criacao=linha["data_criacao"],
        )
