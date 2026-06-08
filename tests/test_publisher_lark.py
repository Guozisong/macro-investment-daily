from macro_daily.publisher_lark import build_lark_payload


def test_build_lark_payload_uses_post_message():
    payload = build_lark_payload("# 日报\n\n内容")

    assert payload["msg_type"] == "post"
    assert payload["content"]["post"]["zh_cn"]["title"] == "全球宏观与中国重点日报"
    assert payload["content"]["post"]["zh_cn"]["content"][0][0]["tag"] == "text"
