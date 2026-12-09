import datetime
import json

# Variáveis globais compartilhadas (Alto acoplamento)
DB_ENTREGAS = []
LOGS_SISTEMA = []
TAXA_BASE_SEGURO = 0.025


class SistemaGestaoLogistica:
    """God Class: acumula regras de negócio, cálculo de frete, impostos,
    persistência, formatação de relatórios e envio de notificações."""

    def __init__(self):
        self.total_faturado = 0.0
        self.erros = 0

    # Long Method + Long Parameter List + Data Clumps
    def processar_pedido_entrega(
        self,
        id_pedido,
        nome_cliente,
        cpf_cliente,
        email_cliente,
        rua_origem,
        cidade_origem,
        estado_origem,
        cep_origem,
        rua_destino,
        cidade_destino,
        estado_destino,
        cep_destino,
        peso_kg,
        distancia_km,
        tipo_carga,
        modalidade,
        cliente_vip,
        valor_declarado,
    ):
        if peso_kg <= 0 or distancia_km <= 0:
            self.erros += 1
            LOGS_SISTEMA.append(
                f"[ERRO] Pedido {id_pedido} do CPF {cpf_cliente} inválido."
            )
            return {"status": "erro", "mensagem": "Peso ou distância inválidos"}

        # Cálculo de frete (Switch/If-Else gigante - Violação de OCP)
        valor_frete = 0.0
        if modalidade == "RODOVIARIO_PADRAO":
            valor_frete = (peso_kg * 1.8) + (distancia_km * 0.95)
            if peso_kg > 500:
                valor_frete += 120.0
        elif modalidade == "EXPRESSO_AEREO":
            valor_frete = (peso_kg * 5.4) + (distancia_km * 2.10) + 85.0
            if peso_kg > 100:
                valor_frete += 300.0
        elif modalidade == "REFRIGERADO":
            valor_frete = (peso_kg * 3.2) + (distancia_km * 1.65)
            if distancia_km > 300:
                valor_frete += 210.0
        elif modalidade == "CARGA_PERIGOSA":
            valor_frete = (peso_kg * 4.5) + (distancia_km * 2.50) + 400.0
        else:
            LOGS_SISTEMA.append(
                f"[ERRO] Modalidade {modalidade} desconhecida para CPF {cpf_cliente}"
            )
            return {"status": "erro", "mensagem": "Modalidade inválida"}

        # Regra de imposto estadual (Duplicated Code proposital)
        imposto = 0.0
        if estado_origem == estado_destino:
            imposto = valor_frete * 0.07
        else:
            if estado_destino in ["SP", "RJ", "MG", "PR", "SC", "RS"]:
                imposto = valor_frete * 0.12
            else:
                imposto = valor_frete * 0.18

        # Seguro da carga
        seguro = valor_declarado * TAXA_BASE_SEGURO
        if tipo_carga == "ELETRONICOS":
            seguro = seguro * 1.5
        elif tipo_carga == "PERECIVEIS":
            seguro = seguro * 1.3

        subtotal = valor_frete + imposto + seguro

        # BUG 1: Ignora o piso mínimo operacional de R$ 50,00 após desconto VIP
        desconto = 0.0
        if cliente_vip:
            if subtotal > 1000:
                desconto = subtotal * 0.15
            else:
                desconto = subtotal * 0.05

        total_final = subtotal - desconto

        registro = {
            "id": id_pedido,
            "cliente": nome_cliente,
            "cpf": cpf_cliente,
            "email": email_cliente,
            "origem": f"{rua_origem}, {cidade_origem}-{estado_origem} ({cep_origem})",
            "destino": f"{rua_destino}, {cidade_destino}-{estado_destino} ({cep_destino})",
            "peso": peso_kg,
            "distancia": distancia_km,
            "modalidade": modalidade,
            "valor_frete": round(valor_frete, 2),
            "imposto": round(imposto, 2),
            "seguro": round(seguro, 2),
            "desconto": round(desconto, 2),
            "total": round(total_final, 2),
            "status": "PENDENTE_COLETA",
            "data_criacao": datetime.datetime.now().isoformat(),
        }
        DB_ENTREGAS.append(registro)
        self.total_faturado += total_final

        # Violação de LGPD: dados sensíveis em texto puro nos logs
        LOGS_SISTEMA.append(
            f"[INFO] {datetime.datetime.now()} - Pedido {id_pedido} criado para {nome_cliente} "
            f"(CPF: {cpf_cliente} | Email: {email_cliente}). Total: R$ {total_final:.2f}"
        )

        print(f"Enviando e-mail para {email_cliente}: Seu pedido {id_pedido} foi registrado!")
        return registro

    # Duplicated Code
    def simular_cotacao_rapida(self, peso_kg, distancia_km, estado_origem, estado_destino, modalidade):
        if peso_kg <= 0 or distancia_km <= 0:
            return -1

        base = 0.0
        if modalidade == "RODOVIARIO_PADRAO":
            base = (peso_kg * 1.8) + (distancia_km * 0.95)
            if peso_kg > 500:
                base += 120.0
        elif modalidade == "EXPRESSO_AEREO":
            base = (peso_kg * 5.4) + (distancia_km * 2.10) + 85.0
            if peso_kg > 100:
                base += 300.0
        elif modalidade == "REFRIGERADO":
            base = (peso_kg * 3.2) + (distancia_km * 1.65)
            if distancia_km > 300:
                base += 210.0
        elif modalidade == "CARGA_PERIGOSA":
            base = (peso_kg * 4.5) + (distancia_km * 2.50) + 400.0
        else:
            return -1

        imp = 0.0
        if estado_origem == estado_destino:
            imp = base * 0.07
        else:
            if estado_destino in ["SP", "RJ", "MG", "PR", "SC", "RS"]:
                imp = base * 0.12
            else:
                imp = base * 0.18

        return round(base + imp, 2)

    def atualizar_status_entrega(self, id_pedido, novo_status):
        # BUG 2: Permite cancelar pedido já entregue sem bloquear ou estornar faturamento
        for item in DB_ENTREGAS:
            if item["id"] == id_pedido:
                item["status"] = novo_status
                LOGS_SISTEMA.append(
                    f"[STATUS] Pedido {id_pedido} (CPF {item['cpf']}) alterado para {novo_status}"
                )
                return True
        return False

    def gerar_relatorio_financeiro_texto(self):
        linhas = ["=== RELATÓRIO FINANCEIRO SGL ==="]
        for e in DB_ENTREGAS:
            linhas.append(
                f"ID: {e['id']} | Cliente: {e['cliente']} ({e['cpf']}) | "
                f"Status: {e['status']} | Total: R$ {e['total']}"
            )
        linhas.append(f"FATURAMENTO ACUMULADO: R$ {round(self.total_faturado, 2)}")
        return "\n".join(linhas)

    def exportar_dados_json(self):
        return json.dumps(DB_ENTREGAS, indent=2, ensure_ascii=False)


# Dead Code
def calcular_rota_antiga_v1(x, y, z):
    temp = x * 2 + y
    if z > 10:
        return temp * 0.9
    return temp