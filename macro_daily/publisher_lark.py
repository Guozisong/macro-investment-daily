from __future__ import annotations

import requests


def build_lark_payload(markdown_text: str) -> dict:
    return {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": "全球宏观与中国重点日报",
                    "content": [[{"tag": "text", "text": markdown_text}]],
                }
            }
        },
    }


def publish_to_lark(webhook_url: str, markdown_text: str) -> None:
    if not webhook_url:
        raise ValueError("LARK_WEBHOOK_URL is required")
    response = requests.post(webhook_url, json=build_lark_payload(markdown_text), timeout=20)
    response.raise_for_status()
