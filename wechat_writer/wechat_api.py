"""Small stdlib client for WeChat Official Account draft APIs."""

from __future__ import annotations

import json
import mimetypes
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


API_BASE = "https://api.weixin.qq.com"
TOKEN_CACHE = Path.home() / ".cache" / "wechat_writer" / "access_token.json"


def get_access_token(app_id: str, app_secret: str) -> str:
    cached = read_cached_token(app_id)
    if cached:
        return cached

    query = urllib.parse.urlencode(
        {
            "grant_type": "client_credential",
            "appid": app_id,
            "secret": app_secret,
        }
    )
    result = get_json(f"{API_BASE}/cgi-bin/token?{query}")
    token = result.get("access_token")
    expires_in = result.get("expires_in")
    if not isinstance(token, str) or not token:
        raise RuntimeError(f"获取 access_token 失败：{json.dumps(result, ensure_ascii=False)}")
    if not isinstance(expires_in, int):
        expires_in = 7200
    write_cached_token(app_id, token, expires_in)
    return token


def read_cached_token(app_id: str) -> str | None:
    try:
        data = json.loads(TOKEN_CACHE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if data.get("app_id") != app_id:
        return None
    if not isinstance(data.get("access_token"), str):
        return None
    if int(data.get("expires_at", 0)) <= int(time.time()) + 300:
        return None
    return data["access_token"]


def write_cached_token(app_id: str, token: str, expires_in: int) -> None:
    TOKEN_CACHE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "app_id": app_id,
        "access_token": token,
        "expires_at": int(time.time()) + max(expires_in - 300, 60),
    }
    TOKEN_CACHE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def upload_cover_image(access_token: str, image_path: Path) -> str:
    url = f"{API_BASE}/cgi-bin/material/add_material?access_token={quote(access_token)}&type=image"
    result = post_multipart(url, "media", image_path)
    media_id = result.get("media_id")
    if not isinstance(media_id, str) or not media_id:
        raise RuntimeError(f"上传封面图失败：{json.dumps(result, ensure_ascii=False)}")
    return media_id


def upload_inline_image(access_token: str, image_path: Path) -> str:
    url = f"{API_BASE}/cgi-bin/media/uploadimg?access_token={quote(access_token)}"
    result = post_multipart(url, "media", image_path)
    image_url = result.get("url")
    if not isinstance(image_url, str) or not image_url:
        raise RuntimeError(f"上传正文图片失败：{json.dumps(result, ensure_ascii=False)}")
    return image_url


def create_draft(
    access_token: str,
    *,
    title: str,
    content: str,
    thumb_media_id: str,
    digest: str = "",
    author: str = "",
    content_source_url: str = "",
    need_open_comment: int = 0,
    only_fans_can_comment: int = 0,
) -> str:
    url = f"{API_BASE}/cgi-bin/draft/add?access_token={quote(access_token)}"
    article = {
        "article_type": "news",
        "title": title,
        "author": author,
        "digest": digest,
        "content": content,
        "content_source_url": content_source_url,
        "thumb_media_id": thumb_media_id,
        "need_open_comment": need_open_comment,
        "only_fans_can_comment": only_fans_can_comment,
    }
    result = post_json(url, {"articles": [article]})
    media_id = result.get("media_id")
    if not isinstance(media_id, str) or not media_id:
        raise RuntimeError(f"创建草稿失败：{json.dumps(result, ensure_ascii=False)}")
    return media_id


def get_json(url: str) -> dict[str, object]:
    request = urllib.request.Request(url, method="GET")
    return read_json_response(request)


def post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return read_json_response(request)


def post_multipart(url: str, field_name: str, file_path: Path) -> dict[str, object]:
    if not file_path.exists():
        raise RuntimeError(f"文件不存在：{file_path}")

    boundary = f"----wechat-writer-{uuid.uuid4().hex}"
    content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    filename = file_path.name
    body = b"".join(
        [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            file_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    return read_json_response(request)


def read_json_response(request: urllib.request.Request) -> dict[str, object]:
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"微信 API 请求失败：HTTP {error.code} {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"微信 API 请求失败：{error.reason}") from error

    try:
        result = json.loads(body)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"微信 API 返回不是 JSON：{body[:500]}") from error
    if not isinstance(result, dict):
        raise RuntimeError(f"微信 API 返回格式异常：{body[:500]}")

    errcode = result.get("errcode")
    if errcode not in (None, 0, "0"):
        message = result.get("errmsg", "")
        if errcode == 40164:
            message = f"{message}。当前公网出口 IP 未加入公众号后台 IP 白名单。"
        raise RuntimeError(f"微信 API 错误 {errcode}：{message}")
    return result


def quote(value: str) -> str:
    return urllib.parse.quote(value, safe="")
