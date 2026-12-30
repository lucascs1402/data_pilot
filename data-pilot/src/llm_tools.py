import json
import os
import requests
import pandas as pd

from src.metrics import (
    get_receita_total,
    get_total_pedidos,
    get_ticket_medio,
    get_clientes_unicos,
    get_taxa_cancelamento,
    get_receita_media_por_cliente,
)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_receita_total",
            "description": "Retorna a receita total (faturamento) apenas de pedidos concluídos. Use para perguntas sobre receita, faturamento ou vendas totais.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional do produto."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD opcional."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD opcional."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_total_pedidos",
            "description": "Retorna a quantidade de pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_ticket_medio",
            "description": "Retorna o ticket médio POR PEDIDO concluído (receita_total / total_pedidos). NÃO use para média por cliente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clientes_unicos",
            "description": "Retorna o número de clientes únicos com pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_taxa_cancelamento",
            "description": "Retorna a taxa de cancelamento em percentual sobre todos os pedidos do recorte.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_receita_media_por_cliente",
            "description": "Retorna a receita média POR CLIENTE (receita_total / clientes_unicos) em pedidos concluídos. Use quando perguntarem quanto cada cliente gera ou gasta em média.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
]

TOOL_REGISTRY = {
    "get_receita_total": get_receita_total,
    "get_total_pedidos": get_total_pedidos,
    "get_ticket_medio": get_ticket_medio,
    "get_clientes_unicos": get_clientes_unicos,
    "get_taxa_cancelamento": get_taxa_cancelamento,
    "get_receita_media_por_cliente": get_receita_media_por_cliente,
}


def execute_tool(name: str, arguments: dict, df: pd.DataFrame):
    fn = TOOL_REGISTRY.get(name)
    if not fn:
        return {"error": f"Ferramenta desconhecida: {name}"}
    safe_args = {
        k: v
        for k, v in (arguments or {}).items()
        if k in {"category", "start_date", "end_date"} and v is not None
    }
    value = fn(df, **safe_args)
    return {"tool": name, "args": safe_args, "result": value}


def ask_data_pilot(question: str, df: pd.DataFrame) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()

    if not api_key:
        return "Configure a variável OPENROUTER_API_KEY no arquivo .env."

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    messages = [
        {
            "role": "system",
            "content": (
                "Você é o assistente do Data Pilot. Responda em português. "
                "Nunca calcule métricas de cabeça: sempre chame a ferramenta adequada. "
                "Use apenas os números retornados pela ferramenta."
            ),
        },
        {"role": "user", "content": question},
    ]

    payload = {
        "model": model,
        "messages": messages,
        "tools": TOOLS_SCHEMA,
        "tool_choice": "auto",
    }

    try:
        resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        return f"Falha ao consultar o OpenRouter (modelo gratuito pode estar instável): {exc}"

    choice = (data.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    tool_calls = message.get("tool_calls") or []

    if not tool_calls:
        return message.get("content") or "Não consegui selecionar uma ferramenta para essa pergunta."

    messages.append(message)

    for call in tool_calls:
        call_id = call.get("id", "")
        fn_info = call.get("function") or {}
        fn_name = fn_info.get("name", "")
        raw_args = fn_info.get("arguments") or "{}"
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
        except json.JSONDecodeError:
            args = {}

        result = execute_tool(fn_name, args, df)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": call_id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )

    followup_payload = {"model": model, "messages": messages}
    try:
        resp2 = requests.post(OPENROUTER_URL, headers=headers, json=followup_payload, timeout=45)
        resp2.raise_for_status()
        data2 = resp2.json()
        return (data2.get("choices") or [{}])[0].get("message", {}).get("content", "")
    except Exception as exc:
        return f"Ferramenta executada, mas falhou ao gerar a resposta final: {exc}"