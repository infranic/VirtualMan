from __future__ import annotations

import asyncio
import os
import subprocess
import uuid
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel


TOKEN = os.environ.get("GATEWAY_TOKEN", "")
if not TOKEN:
    raise RuntimeError("GATEWAY_TOKEN is required")
PUBLIC_RESULTS = os.environ.get("PUBLIC_RESULTS", "false").lower() in {"1", "true", "yes"}
TARGETS = {
    "tts": os.environ.get("TTS_URL", "http://duix-avatar-tts:8080"),
    "f2f": os.environ.get("F2F_URL", "http://duix-avatar-gen-video:8383"),
    "asr": os.environ.get("ASR_URL", "http://duix-avatar-asr:10095"),
}
TEMP_DIR = Path(os.environ.get("DUIX_TEMP_DIR", "/duix-data/face2face/temp"))
RESULT_DIR = Path(os.environ.get("DUIX_RESULT_DIR", "/duix-data/face2face/result"))
VOICE_ORIGIN_DIR = Path(os.environ.get("VOICE_ORIGIN_DIR", "/duix-data/voice/data/origin_audio"))
TTS_ORIGIN_AUDIO_PREFIX = os.environ.get("TTS_ORIGIN_AUDIO_PREFIX", "origin_audio")
MAX_AUDIO_BYTES = int(os.environ.get("MAX_AUDIO_DOWNLOAD_MB", "100")) * 1024 * 1024
MAX_VIDEO_BYTES = int(os.environ.get("MAX_VIDEO_DOWNLOAD_MB", "500")) * 1024 * 1024

ALLOWED_AUDIO_TYPES = {
    ".wav": {"audio/wav", "audio/x-wav", "audio/wave", "audio/vnd.wave"},
    ".mp3": {"audio/mpeg", "audio/mp3"},
    ".m4a": {"audio/mp4", "audio/x-m4a", "audio/m4a"},
}
ALLOWED_VIDEO_TYPES = {
    ".mp4": {"video/mp4"},
    ".mov": {"video/quicktime", "video/mov"},
}
PREVIEW_MEDIA_TYPES = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
}
PREVIEW_DIRS = {
    "temp": TEMP_DIR,
    "result": RESULT_DIR,
}

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}

app = FastAPI(title="Duix Local Gateway", docs_url=None, redoc_url=None)


class VideoFromUrlRequest(BaseModel):
    audio_url: str
    video_url: str
    code: Optional[str] = None
    chaofen: int = 0
    watermark_switch: int = 0
    pn: int = 1


def require_auth(request: Request) -> None:
    if not TOKEN:
        return
    expected = f"Bearer {TOKEN}"
    if request.headers.get("authorization") != expected:
        raise HTTPException(status_code=401, detail="Missing or invalid bearer token")


def require_auth_or_query_token(request: Request) -> None:
    if not TOKEN:
        return
    if request.query_params.get("token") == TOKEN:
        return
    require_auth(request)


async def tcp_probe(url: str, timeout: float = 1.5) -> bool:
    parsed = urlparse(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(parsed.hostname, port),
            timeout=timeout,
        )
        writer.close()
        await writer.wait_closed()
        return True
    except Exception:
        return False


def require_http_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="URL must be http or https")


def suffix_for_url(url: str, allowed_types: dict[str, set[str]]) -> str:
    return suffix_for_name(urlparse(url).path, allowed_types)


def suffix_for_name(name: str, allowed_types: dict[str, set[str]]) -> str:
    suffix = Path(name).suffix.lower()
    if suffix not in allowed_types:
        allowed = ", ".join(sorted(allowed_types))
        raise HTTPException(status_code=400, detail=f"Unsupported file extension. Allowed: {allowed}")
    return suffix


def preview_filename(raw_filename: str) -> str:
    filename = raw_filename.rstrip("/")
    path = Path(filename)
    if not filename or path.name != filename or filename in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid preview filename")
    if path.suffix.lower() not in PREVIEW_MEDIA_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported preview file extension")
    return filename


def preview_file_path(area: str, raw_filename: str) -> Path:
    base_dir = PREVIEW_DIRS.get(area)
    if base_dir is None:
        raise HTTPException(status_code=404, detail="Unknown preview area")
    filename = preview_filename(raw_filename)
    path = base_dir / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Preview file not found")
    return path


def preview_response(path: Path) -> FileResponse:
    return FileResponse(
        path,
        media_type=PREVIEW_MEDIA_TYPES[path.suffix.lower()],
        filename=path.name,
    )


def iter_string_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from iter_string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from iter_string_values(child)


def find_result_file(job_id: str, duix_result: dict) -> Optional[str]:
    candidates = []
    for value in iter_string_values(duix_result):
        name = Path(urlparse(value).path).name
        if Path(name).suffix.lower() in {".mp4", ".mov"}:
            candidates.append(name)

    candidates.extend((f"{job_id}.mp4", f"{job_id}.mov"))
    for name in candidates:
        if name and (RESULT_DIR / name).is_file():
            return name

    if RESULT_DIR.is_dir():
        for path in RESULT_DIR.iterdir():
            if path.is_file() and path.stem == job_id and path.suffix.lower() in {".mp4", ".mov"}:
                return path.name
    return None


def content_type_matches(content_type: str, suffix: str, allowed_types: dict[str, set[str]]) -> bool:
    media_type = content_type.split(";", 1)[0].strip().lower()
    return media_type in allowed_types[suffix]


async def download_remote_file(
    client: httpx.AsyncClient,
    url: str,
    allowed_types: dict[str, set[str]],
    max_bytes: int,
    temp_dir: Path,
) -> str:
    require_http_url(url)
    suffix = suffix_for_url(url, allowed_types)
    temp_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    destination = temp_dir / filename

    try:
        async with client.stream("GET", url, follow_redirects=True) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if not content_type_matches(content_type, suffix, allowed_types):
                raise HTTPException(status_code=400, detail="Remote file content type is not allowed")

            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > max_bytes:
                raise HTTPException(status_code=413, detail="Remote file is too large")

            downloaded = 0
            with destination.open("wb") as file:
                async for chunk in response.aiter_bytes():
                    downloaded += len(chunk)
                    if downloaded > max_bytes:
                        raise HTTPException(status_code=413, detail="Remote file is too large")
                    file.write(chunk)
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    except httpx.HTTPError as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=502, detail=f"Failed to download remote file: {exc}") from exc

    return filename


def upload_rules(kind: str) -> Tuple[dict[str, set[str]], int]:
    if kind == "audio":
        return ALLOWED_AUDIO_TYPES, MAX_AUDIO_BYTES
    if kind == "video":
        return ALLOWED_VIDEO_TYPES, MAX_VIDEO_BYTES
    raise HTTPException(status_code=400, detail="kind must be audio or video")


def tts_origin_audio_path(filename: str) -> str:
    return f"{TTS_ORIGIN_AUDIO_PREFIX.rstrip('/')}/{filename}"


async def save_uploaded_file(
    upload: UploadFile,
    allowed_types: dict[str, set[str]],
    max_bytes: int,
    temp_dir: Path,
) -> Tuple[str, int]:
    suffix = suffix_for_name(upload.filename or "", allowed_types)
    if not content_type_matches(upload.content_type or "", suffix, allowed_types):
        raise HTTPException(status_code=400, detail="Uploaded file content type is not allowed")

    temp_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    destination = temp_dir / filename
    uploaded = 0

    try:
        with destination.open("wb") as target:
            while chunk := await upload.read(1024 * 1024):
                uploaded += len(chunk)
                if uploaded > max_bytes:
                    raise HTTPException(status_code=413, detail="Uploaded file is too large")
                target.write(chunk)
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()

    return filename, uploaded


def extract_reference_audio(video_path: Path, audio_path: Path) -> None:
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        str(audio_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        audio_path.unlink(missing_ok=True)
        detail = result.stderr.strip() or "ffmpeg failed to extract reference audio"
        raise HTTPException(status_code=400, detail=detail)


def preprocess_value(data: dict, keys: Tuple[str, ...]) -> Optional[str]:
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def unwrap_data(value: dict) -> dict:
    data = value.get("data")
    if isinstance(data, dict):
        return data
    return value


def raise_for_tts_error(value: dict) -> None:
    code = value.get("code")
    if isinstance(code, int) and code != 0:
        message = value.get("msg") or value.get("message") or "unknown error"
        raise HTTPException(status_code=502, detail=f"TTS preprocessing failed: {message}")


async def generate_tts_audio(
    client: httpx.AsyncClient,
    text: str,
    reference_audio: str,
    reference_text: str,
    output_path: Path,
) -> int:
    response = await client.post(
        f"{TARGETS['tts'].rstrip('/')}/v1/invoke",
        json={
            "speaker": "gateway-reference",
            "text": text,
            "format": "wav",
            "topP": 0.7,
            "max_new_tokens": 1024,
            "chunk_length": 100,
            "repetition_penalty": 1.2,
            "temperature": 0.7,
            "need_asr": False,
            "streaming": False,
            "is_fixed_seed": 0,
            "is_norm": 1,
            "reference_audio": reference_audio,
            "reference_text": reference_text,
        },
    )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=response.text)

    if len(response.content) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Generated audio is too large")

    output_path.write_bytes(response.content)
    return len(response.content)


async def submit_f2f_job(
    client: httpx.AsyncClient,
    audio_file: str,
    video_file: str,
    code: str,
    chaofen: int,
    watermark_switch: int,
    pn: int,
) -> dict:
    upstream = await client.post(
        f"{TARGETS['f2f'].rstrip('/')}/easy/submit",
        json={
            "audio_url": audio_file,
            "video_url": video_file,
            "code": code,
            "chaofen": chaofen,
            "watermark_switch": watermark_switch,
            "pn": pn,
        },
    )
    if upstream.status_code >= 400:
        raise HTTPException(status_code=502, detail=upstream.text)

    try:
        return upstream.json()
    except ValueError:
        return {"raw": upstream.text}


async def query_f2f_job(client: httpx.AsyncClient, job_id: str) -> dict:
    upstream = await client.get(
        f"{TARGETS['f2f'].rstrip('/')}/easy/query",
        params={"code": job_id},
    )
    if upstream.status_code >= 400:
        raise HTTPException(status_code=502, detail=upstream.text)

    try:
        return upstream.json()
    except ValueError:
        return {"raw": upstream.text}


@app.get("/health")
async def health(request: Request):
    require_auth(request)
    probes = await asyncio.gather(
        *(tcp_probe(url) for url in TARGETS.values()),
    )
    checks = dict(zip(TARGETS.keys(), probes))
    status = "ok" if all(checks.values()) else "degraded" if any(checks.values()) else "starting"
    return {"status": status, "ready": all(checks.values()), "targets": checks}


@app.get("/preview/{area}/{filename:path}")
async def preview_media(area: str, filename: str, request: Request):
    if area != "result" or not PUBLIC_RESULTS:
        require_auth_or_query_token(request)
    return preview_response(preview_file_path(area, filename))


@app.get("/preview/{filename:path}")
async def preview_media_by_name(filename: str, request: Request):
    require_auth_or_query_token(request)
    clean_filename = preview_filename(filename)
    for area in ("result", "temp"):
        path = PREVIEW_DIRS[area] / clean_filename
        if path.is_file():
            return preview_response(path)
    raise HTTPException(status_code=404, detail="Preview file not found")


@app.get("/jobs/{job_id}")
async def query_job(job_id: str, request: Request):
    require_auth(request)
    async with httpx.AsyncClient(timeout=None) as client:
        duix_result = await query_f2f_job(client, job_id)
    result_file = find_result_file(job_id, duix_result)
    result_url = f"/preview/result/{result_file}" if result_file else None
    return {
        "job_id": job_id,
        "duix": duix_result,
        "result_file": result_file,
        "result_url": result_url,
    }


@app.post("/jobs/video-from-url")
async def video_from_url(payload: VideoFromUrlRequest, request: Request):
    require_auth(request)
    code = payload.code or uuid.uuid4().hex

    async with httpx.AsyncClient(timeout=None) as client:
        audio_file = await download_remote_file(
            client,
            payload.audio_url,
            ALLOWED_AUDIO_TYPES,
            MAX_AUDIO_BYTES,
            TEMP_DIR,
        )
        video_file = await download_remote_file(
            client,
            payload.video_url,
            ALLOWED_VIDEO_TYPES,
            MAX_VIDEO_BYTES,
            TEMP_DIR,
        )
        duix_result = await submit_f2f_job(
            client,
            audio_file,
            video_file,
            code,
            payload.chaofen,
            payload.watermark_switch,
            payload.pn,
        )

    return {
        "job_id": code,
        "code": code,
        "audio_file": audio_file,
        "video_file": video_file,
        "duix": duix_result,
    }


@app.post("/files/upload")
async def upload_file(
    request: Request,
    kind: str = Form(...),
    file: UploadFile = File(...),
):
    require_auth(request)
    allowed_types, max_bytes = upload_rules(kind)
    filename, size = await save_uploaded_file(file, allowed_types, max_bytes, TEMP_DIR)
    return {
        "kind": kind,
        "filename": filename,
        "size": size,
    }


@app.post("/jobs/talking-head-from-text")
async def talking_head_from_text(
    request: Request,
    text: str = Form(...),
    video: UploadFile = File(...),
    code: Optional[str] = Form(None),
    lang: str = Form("zh"),
    reference_text: Optional[str] = Form(None),
    chaofen: int = Form(0),
    watermark_switch: int = Form(0),
    pn: int = Form(1),
):
    require_auth(request)
    if not text.strip():
        raise HTTPException(status_code=400, detail="text is required")

    job_code = code or uuid.uuid4().hex
    video_file, _ = await save_uploaded_file(video, ALLOWED_VIDEO_TYPES, MAX_VIDEO_BYTES, TEMP_DIR)
    video_path = TEMP_DIR / video_file

    reference_filename = f"{uuid.uuid4().hex}.wav"
    reference_audio_path = VOICE_ORIGIN_DIR / reference_filename
    VOICE_ORIGIN_DIR.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(extract_reference_audio, video_path, reference_audio_path)

    generated_audio_file = f"{uuid.uuid4().hex}.wav"
    generated_audio_path = TEMP_DIR / generated_audio_file

    async with httpx.AsyncClient(timeout=None) as client:
        preprocess = await client.post(
            f"{TARGETS['tts'].rstrip('/')}/v1/preprocess_and_tran",
            json={
                "format": "wav",
                "reference_audio": tts_origin_audio_path(reference_filename),
                "lang": lang,
            },
        )
        if preprocess.status_code >= 400:
            raise HTTPException(status_code=502, detail=preprocess.text)

        try:
            preprocess_json = preprocess.json()
        except ValueError as exc:
            raise HTTPException(status_code=502, detail="TTS preprocessing response is not JSON") from exc
        raise_for_tts_error(preprocess_json)
        preprocess_result = unwrap_data(preprocess_json)
        prepared_reference_audio = preprocess_value(
            preprocess_result,
            ("asr_format_audio_url", "audio_url", "reference_audio"),
        )
        prepared_reference_text = reference_text or preprocess_value(
            preprocess_result,
            ("reference_audio_text", "reference_text", "text", "asr_text"),
        )
        if not prepared_reference_audio or not prepared_reference_text:
            raise HTTPException(status_code=502, detail="TTS preprocessing response is missing reference audio or text")

        generated_audio_size = await generate_tts_audio(
            client,
            text,
            prepared_reference_audio,
            prepared_reference_text,
            generated_audio_path,
        )
        duix_result = await submit_f2f_job(
            client,
            generated_audio_file,
            video_file,
            job_code,
            chaofen,
            watermark_switch,
            pn,
        )

    return {
        "job_id": job_code,
        "code": job_code,
        "video_file": video_file,
        "audio_file": generated_audio_file,
        "audio_size": generated_audio_size,
        "reference_audio": tts_origin_audio_path(reference_filename),
        "duix": duix_result,
    }


@app.post("/jobs/talking-head-from-audio")
async def talking_head_from_audio(
    request: Request,
    audio: UploadFile = File(...),
    video: UploadFile = File(...),
    code: Optional[str] = Form(None),
    chaofen: int = Form(0),
    watermark_switch: int = Form(0),
    pn: int = Form(1),
):
    require_auth(request)
    job_code = code or uuid.uuid4().hex
    audio_file, audio_size = await save_uploaded_file(audio, ALLOWED_AUDIO_TYPES, MAX_AUDIO_BYTES, TEMP_DIR)
    video_file, video_size = await save_uploaded_file(video, ALLOWED_VIDEO_TYPES, MAX_VIDEO_BYTES, TEMP_DIR)

    async with httpx.AsyncClient(timeout=None) as client:
        duix_result = await submit_f2f_job(
            client,
            audio_file,
            video_file,
            job_code,
            chaofen,
            watermark_switch,
            pn,
        )

    return {
        "job_id": job_code,
        "code": job_code,
        "audio_file": audio_file,
        "video_file": video_file,
        "audio_size": audio_size,
        "video_size": video_size,
        "duix": duix_result,
    }


@app.api_route(
    "/{service}/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)
async def proxy(service: str, path: str, request: Request):
    require_auth(request)
    if service not in TARGETS:
        raise HTTPException(status_code=404, detail="Unknown upstream service")

    base_url = TARGETS[service].rstrip("/")
    target_url = f"{base_url}/{path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
    }

    body = await request.body()
    async with httpx.AsyncClient(timeout=None) as client:
        upstream = await client.request(
            request.method,
            target_url,
            content=body,
            headers=headers,
        )

    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
    }
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=response_headers,
        media_type=upstream.headers.get("content-type"),
    )
